# A-S3's review of A-S2's plausibility bound (amendment 47)

Written by A-S3 on 3 December 2026 (UTC, each time read from a command), from about 18:50 to about 19:04, at the advising session's message that names A-S3 as the reviewer (47.3; the message came before amendment 48 and is not the word for the reruns).

**The bound (`a89539b` the tests, `2bad324` the code, `90b4bd2` the version's test): NO BLOCKER. No should-fix. One nit, optional.**

**The version's rise (`b62be8b`): no changed line beyond the four pins of Haochen's word. It must not go into a build as it stands: a fifth frozen test pins the search id at the current version and fails with the rise (A-S2's own STOP of 18:52, open). Once that one line is ruled, A-S3 re-reads the amended commit.**

**Re-read at about 19:08: `72a19b0` replaces `b62be8b` and adds that one line only. NO BLOCKER: Haochen's word covers it (SETTLED at about 19:21; the last section of this file). A-S2 reports it run and green, and the nit is closed.**

**Addendum at about 00:07 on 4 December: A-S1's summary line (`973c517` the tests, `4ffb645` the line): NO BLOCKER. No should-fix. It closes the dependency under (3) once a build holds both the line and the bound (the last section of this file).**

## What was read, and how

- A-S2's local branch `sprint/a-s2-bound-local`, read with `git show` and `git diff`: `a89539b` (tests), `2bad324` (code), `90b4bd2` (the version's test) and `b62be8b` (the rise), on top of A-S2's note commit `37971fa`.
- Amendment 47 at the tip of `origin/sprint/dec7` (`0041fd9`).
- A-S2's note at `87ef219` on `origin/sprint/a-s2-screening-capex`, section "E1's plausibility bound, K = 100".
- A-S2's review file and patch in the advising session's notes folder were not read (`RULES.md`, section 3, rule 15). A-S2's review file was not yet in the repository when this was written.
- No test was run. The checks are `ast` and text scripts in A-S3's scratch folder (`b47\`), on files taken from git.
- The gate build `b8e6c0f` holds the same `evaluator.py` as `37971fa`, byte for byte. So `2bad324`'s `evaluator.py` is the gate build's file with the bound added.

## The advising session's eight points

**(1) A point above K times the base's energy per tonne becomes a failed row, with a label of its own and the ratio, and with no objective values.** HOLDS.
- `Evaluator._energy_bound` compares the point's `metrics.energy_GJ_t` (E2's output) with the stored base row's. It fails the point when `value > K x base`, so a point at exactly K times the base is kept.
- The failed row has gate `status` `failed`, `failure_label` `implausible_energy`, and a block `energy_bound` with:
  - K and the quantity;
  - the point's value, the base's value and the base's eval id;
  - the ratio, which is null only if the division overflows.
- `metrics` and `derived` are null, so the row has no objective value.
- The raw reads, the scale factor, `e2_breakdown` and `e2_flags` are kept as evidence, as for a sizing failure (`_row`'s `kept` test).
  - Every reader of `e2_breakdown` keeps only rows with gate `ok` or front rows (`nominal_report.py`, `pareto_run.py`, `pareto_delivery.py`), or treats a failed row with a breakdown as it treats a sizing failure today (`m2_invocation.match_register`).
- The test at the boundary is strict: exactly K times the base is kept, and the next float above it fails.

**(2) K is a named constant, not a workbook key.** HOLDS.
- `evaluator.ENERGY_PLAUSIBILITY_K = 100.0`.
- `git grep` finds it nowhere outside `evaluator.py`, and no settings or workbook read touches it.

**(3) The label is not `sizing_failed`, the one-in-ten stop does not count it, and it has a count of its own.** HOLDS, with one dependency outside A-S2's file.
- `IMPLAUSIBLE_ENERGY = "implausible_energy"` is its own constant.
- The stop, `run_search.unsized_share`, counts only `failure_label == SIZING_FAILED` (read at the gate build). `engine_view` leaves a row that is not `ok` as it is.
- A point that is both unpriceable and above the bound takes the bound's label and keeps its `sizing_failure` block, so the stop does not count it.
- The count is the pure function `energy_bound_record(rows, base_case_id)`: K, the label, the quantity, the base row, on or off with the reason, and the failed rows (all of them, and the search rows among them) with their eval ids.
- DEPENDENCY: the count and the off reason reach the run's record only with A-S1's one line in `run_search.py`'s summary. A-S2 requested it at about 18:28, and the request is still open. Until that line is in a build, the count can be derived from the ledger but is written nowhere. 47.2, items 4 and 5, say "in the run's record". Whether the build of Fri 12:00 needs A-S1's line is the advising session's to rule. RULED at about 19:09: the build of Fri 12:00 needs it. A-S1 builds it, tests first, and pushes it by Fri 10:00. A-S3 reads it as a short addendum here when A-S1 names its commit. A build that takes the bound before that line is marked so in its row. CLOSED at about 00:07 on 4 December by `4ffb645`, read in the addendum at the end of this file; the next build holds both (59.5, item 4).

**(4) The base row is exempt, and the bound is off when the base has no energy use.** HOLDS.
- The base row is exempt by its origin.
  - The test stands in a stored base value far below the base row's own, so the base row would fail if it were not exempt by origin.
  - A verify row of the base row is compared like any other row.
- The bound is off when no base row is stored, or when the base row's `energy_GJ_t` is missing, not finite, zero or below. `energy_bound_record` then gives `on` false, with the reason (see (3) for where that is written).

**(5) It holds for every origin, bench and chain.** HOLDS.
- There is one call, in `Evaluator._solve`. Every evaluation that is not served from the ledger goes through it. It covers every origin but `base`:
  - the search origins screening, init, backbone and densify;
  - the checks verify, eps_pair and drift_check.
- There is no other `Evaluator` class and no other `_solve` in `evaluator.py`, so the cold verification's checker runs the same code.
- Both engines give `metrics.energy_GJ_t`: `cost_engine.py` (the chain's) and `metrics_engine.py` (the bench's), read at the gate build.
- The base value is read from the search's own ledger at each point. So a resumed E1 and a check take it too (the resume test).
- A row served from the ledger is returned as stored; its bound acted when it was written. By the ruling of 18:29, no search begun without the bound is resumed with it.

**(6) The change in `evaluator.py` is additive and outside the crash path.** HOLDS. A-S3 checked it its own way: an `ast` comparison of every top-level and class-level definition between the gate build `b8e6c0f` and `2bad324` (`ast_cmp.py`).
- New definitions: 9. These are the five constants, `_energy_value`, `_energy_bound_base`, `energy_bound_record` and `Evaluator._energy_bound`. Nothing is gone.
- Changed definitions:
  - `Evaluator._solve`: one statement is added, and every old statement is kept, in order.
  - `Evaluator._row`: one statement, the `kept` test, is widened from `== SIZING_FAILED` to `in (SIZING_FAILED, IMPLAUSIBLE_ENERGY)`. Every existing label behaves as before, which is "additive" in the sense of the advising session's ruling of about 17:45 on proposal 2.
  - `__all__` gains six names.
- The crash path: `_raise_if_crashed`, `_recover_crash` and `_restart_base` have the same `ast` and the same source.
  - `_solve`'s `try` statement has the same `ast`. Its handler sends a `_SessionCrash` to `_recover_crash` and returns.
  - The new call stands after that `try`, so a crash row never meets the bound. An `EvaluatorError` leaves E1 `dirty` and is raised before the call, as before.
- The new method raises on no input that A-S3 can find:
  - each read is type-checked;
  - it divides only by a base value above 0;
  - an overflow gives a null ratio.

**(7) The tests would fail without the code.** HOLDS, by reading, and A-S2's failing-first runs show it: 18 failed before `2bad324`, and `90b4bd2`'s test failed before the rise. Each test has an assertion that a missing or wrong bound breaks:
- the boundary test: a `>=` in place of `>`, or no bound, fails it;
- the base test: a bound that is not exempt by origin fails the base row against the stand-in value;
- the ladder test: its ladder raises if called. A bound placed before the ladder would hand the failed point to it, because `_ladder_applies` does not leave out the new label;
- the reference-rows, origin, resume and record tests: each needs the failed row.
The test of the bound being off passes with no bound at all, by design. The tests above carry the cases where the bound is on.

**(8) A bench search keeps its label; nothing changes in the label rule or in `metrics_engine`.** HOLDS.
- `_evaluation_code_version` gives the registered costing's label when it labels the workbook, and E1's constant otherwise.
  - `metrics_engine._search_label` gives `FULL_STUDY_VERSION` for the full study and `SCOPED_VERSION` for a workbook that holds `capex_inputs`. For any other workbook it gives None, and then the identity takes E1's constant.
  - The crash smoke's resolved settings of this morning hold `capex_inputs`, so tonight's bench searches carry `SCOPED_VERSION`, and the rise leaves their ids as they are.
  - A workbook that `metrics_engine` does not label takes E1's constant, bench or chain, and its id moves with the rise. The procedural rule of 18:29 covers both cases.
- None of the four commits touches `metrics_engine.py` or the label rule.
- `90b4bd2`'s test shows that a chain search's id moves with the constant.

## The version's rise, `b62be8b`

- `git diff 90b4bd2 b62be8b`: 4 files, 5 insertions, 4 deletions, and these are exactly the four places of Haochen's word:
  - `evaluator.py`, `EVALUATION_CODE_VERSION` from "3" to "4";
  - `test_evaluator.py`, line 1519 (`TestSearchIdentity::test_verified_result_identifies_which_constituent_changed`) and line 4273 (`TestPortR4Construction::test_k24_the_code_version_is_pinned_and_moves_the_id`), "3" to "4";
  - `test_capex_evaluator_integration.py`, line 90 (`test_bound_costing_changes_only_the_scoped_identity`), "3" to "4". The `"3" * 64` on line 847 is not a version pin and is untouched.
  - `test_recovery.py`, `PINS` gains `("1", "4")` with the digest of the three entries before it.
- No other line of a frozen file changes.
- THE FIFTH PIN (A-S2's STOP, asked at 18:52, open):
  - `test_evaluator.py`, `TestSearchIdentity::test_verified_components_match_the_preexisting_search_id`, asserts the search id at the current version as a literal digest (line 1472). It fails at "4": A-S2's run gave 1 failed and 576 passed.
  - The rest of that test pins the old identity under a monkeypatched version and is not affected.
  - A-S3 scanned every test file at `b62be8b` for a 64-hex literal within six lines of a search id, the identity or the version (`pin_scan.py`). It finds no other such pin: the other hits are that old identity (lines 1479, 1480 and 1487) and `test_recovery.py`'s `PINS`. No fixture under `tests` holds a search id or a version.
  - So the rise is complete with that one line and nothing else. Without it, `b62be8b` brings a failing frozen test into the build.
  - If the line is not allowed, the bound can go without the rise: the procedural rule keeps an older search from resuming on the new build, bench or chain.

## A-S2's points for A-S3 (its review file at `8821a24`, read from git at about 19:01)

1. **The order: right.**
   - The bound acts after the timeout retry and the ladder. So a point the ladder cures, which the engine then costs, is compared too.
   - The ladder never meets a point the bound fails. Placed before the ladder, the bound would hand such a point to it, because `_ladder_applies` does not leave out the new label; the ladder test would catch that.
2. **The crash path: confirmed** under (6), against the gate build `b8e6c0f`, which is `37971fa`'s file. A crash returns from `_solve`'s `try` before the call.
3. **E1's state: agreed.**
   - A failed row leaves E1 `dirty`, so the next point reopens the base case.
   - A failed drift check gets `warm_start_noise` true, so E1 goes cold.
   - Both follow `_solve` and `_row` as they stood before the bound.
4. **The ratio: agreed.** Only a base value near the smallest float can overflow the division, and the label and both values stay.
5. **The record: agreed.** The open dependency is under (3): A-S1's line in the launcher's summary.
6. **The launcher test: agreed.** It runs on a build that holds `run_search.py`. The advising session's suite on the build that takes the bound runs it.
7. **Before the base row is stored, and after a resume: agreed, from the code.**
   - The bound reads the base value only from the ledger. Before the base row is stored it finds none and returns, so it can fail nothing then.
   - A resumed E1 reads the stored base row (the resume test).

## Nit (optional; it does not block)

1. A verify re-solve that the bound fails has already saved its case.
   - `_attempt` saves `verified/<eval_id>.hsc` once the record is `ok` after the costing. `_solve` applies the bound afterwards.
   - Delivery copies a case only for a point with a successful verify row (`pareto_delivery.py`), so the file is a leftover, not a fault.
   - If wanted: say so in the note. Or apply the bound to the check origins in `_attempt`, right after `_cost_attempt` and before the save. The ladder runs for search origins only, so it would not see that call.
   - The advising session (about 19:09): the nit is A-S2's to take or leave with its push, and it holds nothing back.
   - CLOSED at about 19:21. A-S2 states it in its note with no code change (`bde3a9d`, then `d19c511`, bullet "A-S3's review"; read by A-S3 from git) as a leftover, not a fault. It names the readers at `b8e6c0f` that meet such a file:
     - F1's verification pins a saved case only for a successful verify row, and asks for a new verify only for a subject with no verify row;
     - delivery copies only front points;
     - the scenario observation lists such a file in its inventory and does not refuse it.

## Re-read of `72a19b0`, the rise with the fifth pin (A-S2's message of about 19:06; read from git at about 19:07)

- `72a19b0` replaces `b62be8b` on A-S2's local branch, and its parent is `90b4bd2`.
- `git diff b62be8b 72a19b0` changes one line: `test_evaluator.py`, line 1472, the search id at the current version, from the digest at "3" to a new digest.
- `git diff 90b4bd2 72a19b0` gives 4 files, 6 insertions and 5 deletions: the four pins of Haochen's word and line 1472. No other line of a frozen file changes.
- Verdict: NO BLOCKER if Haochen's word covers line 1472. A-S3 has that word only from A-S2's message (about 19:01). The advising session's word on the rise is still to come: its message of about 19:05 says it will tell A-S3 when the rise is settled.
- Only a run checks the new digest's value: A-S2's, at the first window without a marker, and the suite on the build that takes the rise. A-S3 ran nothing, because R-S1's marker stands.
- `90b4bd2` goes only with `72a19b0`: its test asserts that `EVALUATION_CODE_VERSION` is "4". The bound's two commits, `a89539b` and `2bad324`, stand without both.
- The advising session's later message (about 19:09): it has Haochen's yes on line 1472 only through A-S2's report so far, checks it at its source, and writes A-S3 one line when it is settled. Until that line, this verdict stays conditional.
- SETTLED at about 19:21 (the advising session's message). It read A-S2's session record, in which Haochen allowed line 1472 only, at about 19:01. So `72a19b0` has NO BLOCKER as far as the frozen files go. What stays open is the run: `72a19b0` goes into a build only after A-S2's four files are green on it, and `90b4bd2` only together with it.
- The run, reported GREEN by A-S2 (its message of about 19:20; A-S3 ran nothing). Each file ran alone on an export of `72a19b0`'s tree, from 19:13:27 to 19:15:02, after A-S3's marker was gone:
  - `test_evaluator.py`: 577 passed, so the new digest's value is checked;
  - `test_screening_engine.py`: 113 passed, 2 skipped (the same two as before);
  - `test_recovery.py`: 234 passed;
  - `test_capex_evaluator_integration.py`: 22 passed.

## Addendum: A-S1's summary line (amendment 49, 49.5, item 5; read from git at about 00:07 on 4 December)

Written by A-S3 at the advising session's message received at about 00:03 on 4 December (amendment 59, 59.5, item 4: A-S3 reads it before Fri 10:00).
- **How it was read.** By git only (`git show`, `git diff`), at four commits: `973c517` (the tests), `4ffb645` (the line), `1552ec5` (the night build of Thu 3 Dec, which holds A-S2's bound) and `origin/sprint/int-gen-1`. Nothing was run.
- **Line numbers.** Those of `sketch2sim/optim/run_search.py` and `tests/optim/test_run_search.py` are at `4ffb645`; those of `sketch2sim/optim/evaluator.py` are at `1552ec5`.

**Verdict: NO BLOCKER. No should-fix. The dependency under (3) is closed once a build holds both this line and the bound.**

1. **The line.** `run_search.py` 2600 adds `"energy_bound": e1.energy_bound_record(rows, base_case_id)` to the summary, beside `sizing_failed`. `paper_log.write_summary` writes it into `paper_summary.json` (2661).
   - 47.2, item 4, asks for a count of its own in the run's record: that is the record's `failed` and `failed_search_rows`, with the eval ids.
   - Item 5 asks that the record says when the bound is off: that is `on` and `off_reason`.
   - The one-in-ten stop is unchanged. `unsized_share` (434 to 442) and the summary's `sizing_failed` (2583) count `sizing_failed` only.
2. **The record reads the run as E1 does.** E1 finds its base with `_energy_bound_base(self.ledger.rows, self.base_case_id)` (`evaluator.py` 3616). The record calls the same function (1146) on the summary's rows.
   - **The id.** `base_case_id` is set once, at 2055, at the top level of the run and before any path that writes the summary. It is the id that E1 is given (`e1.Evaluator(..., base_case_id=...)`, 2259). The early stops return through `stop` (1921 to 1923) and write no summary.
   - **The rows.** The summary's rows pass through `view` (2152 to 2158). `view` changes only a row whose gate status is "ok" (`unsized`, 381 to 388).
     - An `implausible_energy` row has the status "failed" and passes unchanged.
     - A base row that the view changes keeps its origin, its base case id and its metrics (`engine_view`, 416 to 431, a deep copy).
     - So the record equals the one from the raw ledger, as A-S1's message says.
3. **It cannot break the summary.** `energy_bound_record` (`evaluator.py` 1139 to 1175) skips anything that is not a mapping and reads the gate only when it is a mapping. An empty ledger gives "off, no base row".
   - It returns only JSON values: K, strings, a bool, finite floats or None (`_energy_value`, 1108 to 1116), integers and a list of eval ids.
4. **The tests (`973c517`, three nodes).**
   - `test_the_summary_holds_e1s_record_of_the_plausibility_bound` (the engine and random arms):
     - one point of twelve, at 1000 times the energy, fails as `implausible_energy`;
     - the summary's record equals `energy_bound_record` of the ledger's rows with the base row's own `base_case_id`, so a launcher id that differed from the ledger's would fail it;
     - each field is also asserted on its own, and `sizing_failed` stays 0.
   - `test_the_summary_says_when_the_plausibility_bound_was_off`: a base row with no energy use. The bound is off with its reason, and no row fails, even at 1000 times.
   - A-S1 reports them failing first (a KeyError on `energy_bound`) and then green, on an export (R2). A-S3 ran nothing.
   - No test is missing for 49.5, item 5. The reason "no base row" cannot come from a launcher run, which stores its base row first; it stays with A-S2's own tests of the function.
5. **Remarks (no action asked).**
   - **R1. A-S1's branch does not hold the bound.** `a8f367c` is not an ancestor of `4ffb645`.
     - On that branch alone, the summary line would raise at the end of every run, and the two new tests skip (their `skipif` on `energy_bound_record`).
     - The bound is in `1552ec5` and in `origin/sprint/int-gen-1`. The merge of A-S1's head brings only its note, the line and the tests (`git diff --stat origin/sprint/int-gen-1...origin/sprint/a-s1-launcher`). So the next build holds both.
     - Once it does, the skip guards nothing and could go. The row of that build says that it holds the line (59.5, item 4).
   - **R2. A-S1's runs were on an export, not on `1552ec5`.** The export was `d9b1d79` with `58f1232`, `6945d79` and the line laid over.
     - `evaluator.py` at `6945d79` is the same as at `1552ec5`. `run_search.py` at `4ffb645` differs from `1552ec5`'s by this one line only.
     - The run that shows it together with everything else is the suite of the build that takes it.
