# FIX-AGENTS progress (amendment 205, 205.3; branch `sprint/fix-agents`, cut from the ruled commit `9a0297f`)

## RESUME (Sun 6 Dec, about 16:25 UTC; rewritten at every step)

- DONE: task 1, a request timeout of the transport waits as a connection error does (A1, A2, A3). Commits `c4035d5a` (stand-in tests) and `39db9875` (the change), both pushed.
- DONE: task 2, the report on a second start of the same command on a finished folder whose A3 took its fallback (section "Task 2" below). No code; a change waits for the advising session's word.
- NOW: task 3, the eight sets walked through the agents' side (section "Task 3" below; reading, no mend committed yet).
- NEXT: the mends of task 3 that are small and general (tests first), then the whole of `tests/optim` once at the last commit.
- Commits: `c4035d5a`, `39db9875`, and the commits of this note.
- Test counts (machine A, one process, `PYTHONPATH` = this worktree):
  - `c4035d5a` on the harness of `9a0297f`: 9 failed (the new tests, for the fault alone), 46 passed (`test_fix_agents_timeout_waits.py` with `test_agents_waits.py`).
  - `39db9875`: 120 passed (`test_fix_agents_timeout_waits.py`, `test_agents_waits.py`, `test_agents_harness.py`).
  - The area at `39db9875` (every `test_agents_*.py`, `test_fix_agents_*.py` and `test_run_search*.py`): 1030 passed, 0 failed, in 367 s.
  - The whole of `tests/optim`: not run yet (once, at the last commit).
- No HYSYS started, no live model call, nothing installed. No set's label or value is in the code, a test or this note.

## Task 1: a request timeout of the transport gets the waits of a connection error

1. THE FAULT (amendment 203). On a search of about 7 hours, A3 got three request timeouts of about 87 s in a row (the SDK's `APITimeoutError`), took its fallback, and the try of record ended with exit 11. The harness waited 120 s and 240 s only after a try whose recorded class was `APIConnectionError`, matched by name. In the SDK, `APITimeoutError` is a subclass of `APIConnectionError` with a name of its own, so it got no wait.
2. THE MEND (`sketch2sim/optim/agents/_harness.py`).
   - It adds `TIMEOUT_ERROR_CLASS = "APITimeoutError"` and `WAIT_ERROR_CLASSES = (CONNECTION_ERROR_CLASS, TIMEOUT_ERROR_CLASS)`.
   - After a try that ended `llm_error` with a class of `WAIT_ERROR_CLASSES`, an agent of `CONNECTION_WAITS_S` (A1, A2 and A3) waits by its schedule, and its next try sends the same message again.
   - Unchanged:
     - `CONNECTION_ERROR_CLASS` and the table `CONNECTION_WAITS_S`;
     - the deadline per try, `MAX_TRIES` and the record's fields;
     - `HARNESS_VERSION` (`b-s2-1`), so the pin of an existing run folder still holds;
     - every other outcome's path: an `LLMError` that only carries a timeout as its cause, the harness's own deadline, a builtin `TimeoutError`, and the basis agent, the reviewer, A4, the builder and the reader, which have no schedule.
3. THE TESTS. The new file is `tests/optim/test_fix_agents_timeout_waits.py`. It covers:
   - A1, A2 and A3 waiting 120 s, then 240 s, after a timeout, with the same message each time;
   - three timeouts ending in the fallback as before, with A3's deadline per try;
   - a timeout and a connection error sharing one schedule, in either order;
   - the wait being counted in a budget;
   - an agent without a schedule never waiting;
   - an empty schedule;
   - an `LLMError` caused by a timeout, and a builtin `TimeoutError`, getting no wait.

   Every value is made up.
4. AN EXISTING TEST CHANGED, FOR THE FAULT ITSELF. In `tests/optim/test_agents_waits.py`, `test_every_other_outcome_keeps_its_path` loses its row `APITimeoutError`, and the file loses that row's helper `timeout_error()`. Both pinned the fault (no wait after a timeout). The row now lives in the new file as a timeout that waits. No other existing pin moved. `fake_hysys.py`, `conftest.py` and `fixtures/` are unchanged.
5. WHAT COULD CHANGE FOR CS4, ITS SEPARATION SECTION AND ORACLE 3. Only a call of A1, A2 or A3 that ends with `APITimeoutError` changes. It now waits 120 s, then 240 s (at most about 6 more minutes per call) and resends the same message, where before it retried at once.
   - A3 runs after the launcher's watchdog is cancelled, so its waits are not cut.
   - The chain's search-stage cap is the outer net.
   - A run with no timeout is unchanged byte for byte in its records.
6. A GAP THAT STAYS (reported, not mended):
   - An outage that starts while a background response is being polled ends in the fork's model layer as `LLMError` with the transport error as its cause (`sketch2sim/llm.py`, after 30 failed polls). It gets no wait, as before.
   - The harness's own deadline per try gets no wait, as before.

## Task 2: a finished search whose last agent step (A3) failed

The question: what does a second start of the same command (line A: `--agents on --live-llm --try-of-record --verify-front`, and the rest as before) do today on a finished run folder whose A3 took its fallback?

1. WHAT IT DOES TODAY, IN ORDER (`sketch2sim/optim/run_search.py` at `9a0297f`):
   1. The checks of the arguments and of the gate pass.
   2. A1's stored answer is read back with the hash of `variables.json` and is not asked again (3427-3470).
   3. C0 begins a new invocation with a new run id in `run_manifest.json` (`begin_invocation`, 3623). It copies the workbook again and freezes the same settings, with no comparison of commits. `base.hsc` is copied into `work/<new run id>`, and the engine is built.
   4. The search pins match, and A2's stored `e4` is read back (3784-3797).
   5. The marker is written and HYSYS starts for the search session. The engine finds the stopped search and does not enter it again; the backbone's runs are read back.
   6. With `--verify-front`, a second HYSYS session starts for F1. F1 reads its stored checks and solves nothing. F2's chain report is written again. The gate closes.
   7. `a3_step` (4079-4119) finds `a3_tradeoff.json` and reads `source: fallback` back as stored. It does not ask A3. Under `--try-of-record` it writes the invocation's `ended` as "stop: try of record: A3 took its fallback (llm_error; stored); the run is a step" and returns exit 11 (`EXIT_NOT_OF_RECORD`).
   8. The audit, the paper summary (exit 11) and the agents' counts follow.

   The net result: two HYSYS starts, no solve, no model call, and exit 11 again. Without `--try-of-record` the same start ends 0, with the stored fallback in the record (a step). This is what amendment 203.2, item 1 says, and the launcher's own tests pin it (`tests/optim/test_run_search.py`: a second start of the same command ends 0 and solves nothing, and `test_a_resumed_try_of_record_judges_each_stored_answer`).
2. THE SMALLEST GENERAL CHANGE (proposed, not built). It touches only `a3_step` in `run_search.py`, with stand-in tests first.
   - WHEN A3 IS ASKED AGAIN. Only where the stored `a3_tradeoff.json` says `source: fallback` AND every try of its call ended with no answer of the model. "No answer" means the outcome `deadline`, or `llm_error` with an `error_class` of `WAIT_ERROR_CLASSES`, read from `agents/llm_calls.jsonl` by the file's `call_id`.
   - HOW. The stored pair is set aside and kept: it is renamed `a3_tradeoff.fallback_<call_id>.json` and `.md`. A3 is then asked again through the same `hooks.write_tradeoff`, with the same harness, the same pin and the same tables (from the stored ledger and the stored front, with no HYSYS).
   - THE RECORD SAYS SO. `state["agents"]["A3"]` gains `"again": {"earlier_call_id", "earlier_fallback_reason", "kept_as"}`. That reaches `paper_summary.json` and the invocation's `ended`.
   - NEVER ASKED AGAIN:
     - a stored fallback in which the model did answer (`rejected_3`, `pin_not_kept`);
     - `llm_disabled`, `agent_error` or an unreadable file;
     - a stored answer of the model.
   - COST. The same two HYSYS starts with no solve as today, plus one A3 call. A form that also skips both HYSYS starts (F1 as a read with no solve) is more code and is not proposed.
   - TWO FORMS:
     - automatic on the same command, so Haochen's line stays unchanged (my recommendation);
     - an explicit flag.
3. WHAT LIES OUTSIDE MY FILES.
   - `sketch2sim/optim/record_check.py` (A-S1's), item 5 (1003-1027), asks for exactly one A3 record of source llm (`f.records_of("A3")` equal to `["llm"]`, and that record's `call_id` equal to the file's). After a second call the folder holds two A3 records (`fallback`, then `llm`), so item 5 would fail.
     - It would have to accept an earlier A3 record of source fallback where `state`'s `again` names it as set aside and its tries ended with no answer.
     - That change is outside my files and is reported here, not built.
   - Counting such a run as of record is a ruled change after the tag (amendment 203.2, item 6), on Haochen's word. Today 203.2, item 1 says a resume ends with exit 11.

## Task 3: the eight sets, walked through the agents' side

Read only so far; the findings follow when the walk is done. Each set is named by its folder and by features of its drawing, never by a value.
