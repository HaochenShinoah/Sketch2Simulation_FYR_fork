# FIX-AGENTS, branch `sprint/ahead-rule-again`: the start rule again after a write that makes the column's feed known (task 5, B; not approved by Haochen)

## RESUME (Sun 6 Dec, about 19:50 UTC; rewritten at every step)

- This branch holds B only. It was cut from integration 3 (`1f0c3088`), on the advising session's order made exact after amendment 206. It is not a fix branch: Haochen has not approved B, and the advising session merges it only into a trial integration.
- Commits: `c1232801` (stand-in tests, commit 1 of 2), `4c6b5288` (the change, commit 2 of 2), and this note. Pushed together, when the tests and the change were both there.
- The new tests at `c1232801`, on `1f0c3088`: 11 failed, 1 passed (T5, a guard). With the change: 12 passed. With the change, every `test_spec_loop_*.py` (41 files) and every `test_fix_*.py` (10) in one process: 1397 passed, 1 skipped, 0 failed, in 198 s.
- `SAME_STOP_LIMIT` stays 8 on this branch. Commit A (18) is withdrawn: amendment 206, 206.7, item 5 (b), says the number is open for Haochen.
- History: B was first built and pushed on `sprint/fix-agents` as `47096297`, on top of A (`0d23b664`), before the changed order was read. Both are taken back there by revert commits: `66eaf3c7` reverts B and `e771c396` reverts A. That branch's content is `1f0c3088`'s again; its note, `FIX-AGENTS.md`, records task 5.
- This note is a file of its own, so that a merge of this branch beside `sprint/fix-agents` meets no conflict in `FIX-AGENTS.md`.
- No HYSYS started, no live model call, nothing installed. No set's label or value is in the code, a test or this note.

## B: what was built

1. THE FAULT (general). In part `column` or `column_start` the part's fixed action, the start rule, runs once. Where it stops with `column_feed_unknown`, a builder's write can make the feed known, but nothing runs the rule again. The builder then starts the column with goals and a cap of its own.
2. THE CHANGE, as the judges gave it.
   - `free_rounds.py`:
     - `Part` gets the field `again: Callable[[], bool] | None = None`.
     - A new method, `FreeRounds.start_again(part)`, acts where `part.again` is given and says yes, and the time left before `deadline_at` is above 0 and holds `round_hysys_s(part, "fixed")`. Then it runs `part.action()` once, tests the part, calls `remember("start", ...)` and writes one line `fixed` by `code`. It returns the verdict and detail, else None. A short time raises no stop.
     - In `run`, mode `on` only, `start_again` runs after the builder's write that did not pass. It comes after the write's pass test, its `remember`, its round line and the same-stop count, so the rule's step is never recorded under the builder's write. Its verdict becomes the round's.
     - One sentence in the head text and one in `Part`'s docstring.
   - `stage.py` (FIX-LOOP's file; the advising session's leave covers these places only):
     - a dict `feed_stop` beside `first_column_stops`;
     - `column_action(part)` removes its part's entry in its first line;
     - `cannot_start` sets the part's entry (the feed's name) when the code is `COLUMN_FEED_UNKNOWN`;
     - a new function `column_again(part)` returns False at once when no entry is kept (no HYSYS read). Otherwise it reads the feed with `read_feed` and returns True only when the flow, z and the fractions are known. That is `column_action`'s own test, turned into a yes;
     - `part_of` gives `again` to the parts `column` and `column_start` only.
   - ONE ADDITION OF MINE: when `column_again` reads the feed, it logs an event `column_feed_again` (part, stream, flow, z, fractions, known). A quick test then shows the read and what it found. It is no stop and no row, and it is logged only on the new branch. Removing it takes out one call.
   - Unchanged: `SAME_STOP_LIMIT`, `builder.md`, every prompt, `column_step.py`, `values_agent.py` and `defaults.csv`. No new named stop and no new row.
   - FIX-D0E's places are untouched: `cap_range`, the body of `column_raise_cap`, and the calls of `check_params` and `flat_help`. In `part_of`, ruff now writes part `column`'s `Part(...)` one argument per line, so its `raise_cap=column_raise_cap()` stands on a line of its own. A merge that changes that call meets a conflict there.
3. WHAT HOLDS.
   - The extra call is by `rule`, with no model call. `count_same_stop` reads only the builder's answers, so the call neither counts nor starts the count again (T7).
   - An extra call that ends with `case_changed` sets the engine's `changed`. The next round's undo resets the case to the last checkpoint, as today. The entry was removed when the rule started, so after the builder's next write `column_again` returns False without a read (the undo test).
   - A run that never stops with `column_feed_unknown` is unchanged: `feed_stop` stays empty, `column_again` returns False with no read and no log, and `start_again` adds nothing. Parts other than `column` and `column_start` have no `again`. Modes `off` and `switched_back` never ask it.
4. THE TESTS (`tests/optim/test_fix_agents_start_again.py`, 12 tests; no value, name or number of a set).
   - Engine, in the stand-in world of `test_spec_loop_free_rounds.py`:
     - T1: `again` says yes after a write: the action ran twice; the lines are fixed, write, fixed, passed; one model call; both step records by `rule`; the history reads start, write, start.
     - T2: three cases give the lines, result and calls of the same run without `again`: `again` says no after a write; the answer is `call_step`; or the write passes the part. `again` is asked only in the first.
     - T3: the time is short (40 s left, 50 s needed): no second action, and today's stop text.
     - T7, on two codes: the rule's extra call between the builder's equal stops neither counts nor starts the count again. The end comes at the builder's call that reaches `SAME_STOP_LIMIT`, read from the module, so the test holds at any limit.
     - With the agents off, `again` is never asked.
   - Stage, the neutral case through the command, agents on:
     - T4: a stand-in `read_feed` gives the feed no flow until the builder's write. Step 1 is by `rule` with `column_feed_unknown`. Step 2 is by `rule`, with the parameters of the rule's call in a run whose feed is known at once (the start goals) and the cap of row `COLUMN-CAP-START`. No step is by the builder; exit 0. The feed is read three times: the part's start, the read after the write, the rule's own.
     - T5: the stop is `no_top_pressure` (a stand-in of `filled_top_pressure`) and the builder writes: no second step by `rule`, and no read of the feed after the write.
     - T6: the feed has no flow before and after the write: one read after the write, and nothing added.
     - The undo: the rule's extra call ends with `case_changed` (a stand-in of `column_step.run`). The reset for `case_changed` follows. After the builder's next write there is no read and no third step.
5. THE EXISTING TESTS. No existing test was touched, and none meets the new branch. With B, in one process: every `test_spec_loop_*.py` (41 files: the stage, the free rounds, the call limit, the long order, the general and neutral cases, the named stops, the start rules) and every `test_fix_*.py` (10 files, the four fix sessions', mine among them). Result: 1397 passed, 1 skipped, 0 failed, in 198 s. The skip is `test_spec_loop_command.py:571`, which cannot run on an integrated tree. The whole of `tests/optim` was not run.
6. WHAT COULD CHANGE FOR cs4 AND THE ORACLES. Only a run in which a column part's start rule stops with `column_feed_unknown` and the builder then writes. The advising session says that C-R's three committed loop logs of the development cases hold neither `column_feed_unknown` nor `column_cannot_start`. I read no run folder. In every other run the record is today's: no read, no log, no line.
