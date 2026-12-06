# FIX-AGENTS progress (amendment 205, 205.3; branch `sprint/fix-agents`, cut from the ruled commit `9a0297f`)

## RESUME (Sun 6 Dec, about 19:45 UTC; rewritten at every step)

- DONE (about 19:45 UTC): task 5, the advising session's order of about 19:15 UTC: two commits, each with its tests first (section "Task 5" at the end).
  - BASE: this branch was brought to integration 3 by `git merge --ff-only 1f0c3088` (the advising session's order). That commit holds my `8f7a0dad`, FIX-D0E's reflux raise and the others' later mends.
  - A, commit `0d23b664`, pushed: `SAME_STOP_LIMIT` from 8 to 18 (rule 24: three times the measured need of 6). It changes the constant, its docstring and its tests, nothing else. The changed tests at 8: 11 failed, 3 passed. At 18: 14 passed. The files of my area: 327 passed.
  - B, the commit that holds this line, pushed: the start rule runs once more in part `column` or `column_start` after a builder's write that makes the column's feed known, where the part's fixed action stopped with `column_feed_unknown`. Files: `free_rounds.py`, `stage.py` (the places the order names) and the new `test_fix_agents_start_again.py`. Haochen has not approved B: the advising session merges it only into a trial integration. Its new tests at commit A: 11 failed, 1 passed. After the change: 12 passed. With B, every `test_spec_loop_*.py` (41 files) and every `test_fix_*.py` (10) in one process: 1397 passed, 1 skipped, 0 failed, in 237 s.
  - One addition of mine in B: the event `column_feed_again`, logged only on the new branch (section "Task 5", B.2).
  - FIX-D0E works at the same time in `column_step.py` and in other places of `stage.py` (`cap_range`, `column_raise_cap`, the calls of `check_params` and `flat_help`). I touched none of them. Only part `column`'s `Part(...)` in `part_of` is now one argument per line.
- DONE (about 18:15 UTC): task 4, the free rounds' own end when the builder's calls of the column stop the same way again and again (section "Task 4" at the end).
  - `SAME_STOP_LIMIT = 8` (18 since task 5, commit A) in `free_rounds.py`, the one code file. Commits `e3c0836f` (stand-in tests) and `93d2893b` (the change), both pushed.
  - The new reason comes out as the call limit does: unsolved, exit 12, class `limit_reached`. Nothing outside `free_rounds.py` changed.
  - No existing test meets the new end; none was touched.
  - Another action between two such calls leaves the count, as the advising session proposed.
  - Tests at `93d2893b`, one process: 327 passed in 162 s, 0 failed. These are the new file and `test_spec_loop_free_rounds.py`, `test_spec_loop_call_limit.py`, `test_spec_loop_stage.py`, plus the two other files whose builders call steps (`test_spec_loop_free_rounds_history.py`, `test_spec_loop_long_order.py`).
- DONE (about 16:45 UTC): the advising session's three facts are answered (section "The advising session's three facts" at the end). In short:
  - One or two variables: no stop while A1 answers from the model.
  - A condenser near the cooling water's limit: rows can go unsized, with exit 8 at more than one row in ten, or at an unsized base row.
  - A pump below zero head: no stop in our code; HYSYS's behaviour needs the quick test.

  No mend is built.

- DONE: task 1, a request timeout of the transport waits as a connection error does (A1, A2, A3). Commits `c4035d5a` (stand-in tests) and `39db9875` (the change), both pushed.
- PARKED: task 2, the report on a second start of the same command on a finished folder whose A3 took its fallback (section "Task 2" below). The advising session's word: build nothing for it.
- DONE: task 3, the eight sets walked through the agents' side (section "Task 3" below). No place in my files refuses or errs for any of the eight. No mend is committed. Three points are reported: a stage-range risk for NT1, an origin label, and the input files.
- DONE: the whole of `tests/optim`, once, at `d0afb6bd` (no code changed since `39db9875`), in one process. It ran from about 16:31 to 17:38 UTC: 25 failed, 12396 passed, 5 skipped, no error.
  - 24 of the 25 are the known `test_m2_*`, in the same five files: `deferred_run3` 3, `first_e1_attempt3` 1, `first_e1_attestation` 5, `first_e1_driver` 7, `run6_evidence` 8.
  - The 25th is `tests/optim/test_scenario_observation.py::test_physical_claim_requires_the_measured_saved_state[Peng-Robinson-reporting-component_order]`. Its file is outside my area and imports none of the changed code: no agent and no `_harness.py`. It runs on `tmp_path` with the fake HYSYS and the observation's own `threading` deadlines. The run printed no reason (`--tb=no`).
  - I did not run it again, because it is not a test file of my area (205.3, item 4). The advising session's run of the merged tree shows whether it repeats. The machine ran other sessions' suites and quick tests beside mine. Amendment 61.2 records a 25th failure on machine A that did not repeat.
  - The totals against amendment 204.2 (24 failed, 12663 passed, 6 skipped at `9a0297f`): this branch adds 17 tests and drops 1 row, so `tests/optim` at `9a0297f` held about 12410 tests. 204.2's count of 12693 then most probably also covers the 283 tests outside `tests/optim`, with their one skip. That is my reading of the counts.
- NEXT: the advising session's word on B (Haochen's approval) and its quick tests with HYSYS, if it names me a run folder to read. Its run of the merged tree shows whether the failure in `test_scenario_observation.py` repeats.
- Commits: `c4035d5a`, `39db9875`, `e3c0836f`, `93d2893b`, task 5's `0d23b664` (A) and commit B (the one that holds this line), and the commits of this note (`c403beee` to `8f7a0dad`).
- Test counts (machine A, one process, `PYTHONPATH` = this worktree):
  - `c4035d5a` on the harness of `9a0297f`: 9 failed (the new tests, for the fault alone), 46 passed (`test_fix_agents_timeout_waits.py` with `test_agents_waits.py`).
  - `39db9875`: 120 passed (`test_fix_agents_timeout_waits.py`, `test_agents_waits.py`, `test_agents_harness.py`).
  - The area at `39db9875` (every `test_agents_*.py`, `test_fix_agents_*.py` and `test_run_search*.py`): 1030 passed, 0 failed, in 367 s.
  - The whole of `tests/optim` at `d0afb6bd`: 25 failed (the 24 known `test_m2_*` and one in `test_scenario_observation.py`, outside my area), 12396 passed, 5 skipped. See the DONE line above.
  - Task 4: `e3c0836f` on the free rounds of `9a0297f`: 5 failed (the new end's tests), 9 passed (the guards). `93d2893b`: 14 passed; the files of the task, see section "Task 4", item 5. The whole of `tests/optim` not run again (the task's word).
  - Task 5, commit A: the changed `test_fix_agents_same_stop.py` at the old limit of 8: 11 failed, 3 passed (`two_codes_in_turn`, the menu with the agents off, and step `reaction`). At 18: 14 passed. The files of my area: 327 passed, 0 failed (section "Task 5", item A.4).
  - Task 5, commit B: the new `test_fix_agents_start_again.py` at commit A: 11 failed, 1 passed; after the change, 12 passed. Every `test_spec_loop_*.py` and `test_fix_*.py` with B: 1397 passed, 1 skipped, 0 failed (section "Task 5", item B.5).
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

Read only: no live call, no HYSYS. Each set is named by its folder and by features of its drawing, never by a value. Lines are those of `9a0297f`; task 1 changed `_harness.py` alone.

THE RESULT. On reading the code, no place in the agents or the launcher refuses or errs for any of the eight sheets as they stand in the opened folder (NT1 to NT6, T2, ES22). So no mend is committed for task 3. Three points follow at the end (a risk for NT1, an origin label, and the input files).

1. THE BASIS AGENT (`sketch2sim/optim/agents/basis_agent.py`).
   - THE SHEET LOADS (`load_sheet`, 600-634). Each sheet has the format `s2s-answers-1`, a component list with a name in every entry, and `columns` and `values` as lists.
   - THE PACKAGE. Every sheet gives "not given", which is a text and not an entry. `given()` (915-930) then returns nothing, and the agent is asked; nothing is resolved against the package list.
   - THE COLUMN.
     - Each sheet holds one column entry. It is the column's entry even where its label differs from the fork's (`sheet_column`, 845-857).
     - The fork record must hold one column (2401-2402); each drawing has one.
   - A GIVEN STAGE COUNT (ES22). Its stages and its feed stage are both given, both entries state the theoretical basis, and the count lies above the agent's own range. What happens to it:
     - It is copied as given (amendment 199; 946-1013): no `stage_range` stop, since its tray section holds far more than 2 trays.
     - The feed stage lies below the count, and both counts share one basis.
     - The prompt names no range for it (1162-1168).
     - A1 holds it with `1 <= lower < base < upper` and no upper cap (`a1_variables.py`, 1231-1235).
   - COUNTS NOT GIVEN (the other seven sets). The agent is asked, and its own count must lie in the range of `spec_loop/defaults.csv`, rows `COLUMN-STAGES-MIN` and `COLUMN-STAGES-MAX` (2076-2082). See point (a) below.
   - A PARTIAL CONDENSER (NT3, given in its sheet).
     - `partial` comes from the seam's `condenser_type` (2512; `spec_loop/d0_driver.py`, 1605-1616, FIX-D0D's). It is used only in the conversion to trays (876-895, 2088).
     - T2's condenser type is "not given". The seam then reads it from the fork's build: an overhead vapour product means partial.
   - ROWS OF SOURCE DEFAULT WITH NO VALUE (T2, ES22).
     - No basis code reads the value of a `values` row, except a composition held as a mapping (`sheet_species`, 671-676).
     - `sheet_for_prompt` (550-579) passes such a row into the prompt with its null value. No refusal.
   - PRESSURES AT THE FEED AND AT THE COLUMN TOP (every set; gauge pressures in two sets). The basis agent reads no pressure. They reach the model only inside the sheet's JSON.
   - UNIT TYPES (the named stop `unit_type`, 2374-2399). The chain builds the types of the templates (`spec_loop/templates.py`, 195-302): heater, cooler, pump, compressor, valve, flash drum, tank, mixer, tee and column.
     - Every kind in the case table is among them, as long as the fork reads each unit as one of these types.
     - A unit read as an air cooler, an exchanger or an expander would stop the stage by name. That is the fork's reading, not the agents'.
2. A1 (`a1_slots.py`, `a1_variables.py`).
   - THE SLOT RULES (`slots_for`, 268-348).
     - A heater or a cooler gets its outlet temperature (C); a pump or a compressor its outlet pressure (kPa). Each slot sits on the unit's one product stream.
     - A tee gets its split.
     - A column gets its top pressure, its specs of recovery or reflux type, and its stage count (held).
     - A valve, a flash drum and a mixer have no slot rule. They are listed in `no_slot`, which is not an error.
   - THE ONLY TWO REFUSALS.
     - No candidate slot at all (`a1_slots.py`, 347).
     - No candidate offered (`candidate_list`, 1029-1034).

     Neither is met: every set has a column, and the column's template always writes the top pressure in kPa, so each set has at least that slot. The physical rules (982-992) never leave a positive pressure out.
   - WITH THE HAND-OVER NOTE, a slot is offered only on a value that the note logs in the slot's own unit (`base_of`, 183-191). That is kPa or C, as the templates write them.
   - THE REGISTRY (`REGISTRY_USE`, 225-237; `registry_problems`, 686-696). The stream handles map to `material_stream` `Pressure.SetValue` and `Temperature.SetValue`. Both stand in `hysys/hysys_com_facts.json`.
   - THE HANDBOOK (`handbook_heuristics.csv`).
     - It holds no row for a pump.
     - The compressor's one row is in C, not kPa. It is shown with the slot but cannot be cited (`fits`, 276-278).

     A1 then gives "guess" bounds there, and in a fallback such a variable is held at its base (K8). No refusal.
3. A2 (`a2_strategy.py`). It works from variable ids, bounds and the screening's numbers alone, and never raises in a run (`choose_e4`, 293). With 6 or fewer searched variables, as in a column-only case, every variable stays active.
4. A3 (`a3_tradeoff.py`). Its refusals concern its own files: the front missing or without a verified point, or a stored answer (223-229, 874-877). Its tables come from the front's metrics, not from unit kinds.
5. THE REVIEWER (`reviewer.py`). It refuses only on its own files: the acceptance, the hashes, or a second review (235-306). The stage's exit is the checker's. Its origin counts take any source label (`origin_counts`, 219).
6. THE LAUNCHER (`run_search.py`). Beds and the sheet's limits are read only where a reactor and `reactions.json` exist (1593-1610, 2390-2570). No set has either, just as the separation section of cs4 has neither.

THREE POINTS (reported; nothing for me to mend in my files):

- (a) A RISK FOR NT1: a close-boiling split whose stage count the agent picks.
  - The agent's own count is held to the range of `spec_loop/defaults.csv`, rows 14 and 15 (B-S1's file; the check is at `basis_agent.py`, 2081-2082).
  - The instruction asks for about twice Fenske's minimum (`instructions/basis.md`, line 31).
  - For a pair whose relative volatility is close to 1, at the purity its sheet gives, twice the minimum can lie above the range's top. The agent must then answer at the top or below (at worst after one feedback try), and the loop may need a high reflux, or miss the purity, at that count.
  - ES22 is the same pair of components, and its drawing gives a count above the range.
  - The row's own book text names "more than 100 equilibrium stages" for difficult separations.
  - A change of the row is a change of a declared default, in a file that is not mine.
- (b) AN ORIGIN LABEL. `copy_from_sheet` labels every entry that it copies from the sheet "answer" (917-922) and does not carry the entry's own `source` (ES22's two counts say "drawing"). This is not a refusal; the reviewer's and the record check's counts of origins see "answer".
- (c) INPUT FILES (for the advising session).
  - ES22's folder holds two settings workbooks (`_v2` and `_v3`), so a command must name one of them.
  - T2 and ES22 hold no `drawing.json` (amendment 205.6, item 3).

## The advising session's three facts (its message of about 16:38 UTC): does the search take each without a stop?

These answers come from reading the code (no HYSYS, no live call). No mend is built: under the rule of that message, none of the three would leave cs4, Oracle 2 and Oracle 3 unchanged inside my files.

1. ONE OR TWO SEARCHED VARIABLES (a base of one column: the top pressure, plus the active spec of reflux or recovery type if there is one; the stage count is held). Taken without a stop while A1 answers from the model.
   - A1. Its check asks for at least one kept variable (`a1_variables.py`, 1139). A model that holds the lone variable is told so, and its next try keeps it; this costs one try at worst.
   - A2. With 6 or fewer searched variables, every variable stays active (`a2_strategy.py`; `KEEP_DEFAULT` = 6).
   - The engine.
     - The trust region takes d >= 1 (`engine/trust_region.py`, 118).
     - The initial design rule gives `sobol_factor` 20 for d = 1 and 13 for d = 2, which gives the 42 pair subjects (`record_check.py`, 212-240).
     - The budget's lines are warnings only (`run_search.py`, 707-755).
   - IF A1 FALLS BACK, the search does not run, and this holds for every case, cs4 included.
     - The fallback holds every variable that no handbook row of the variable's own quantity bounds (`fallback_file`, 1250-1275). No row of `handbook_heuristics.csv` has a slot's own quantity, so every variable is held.
     - The file then has no searched variable, and `SearchSpec` refuses it ("no candidate is searched", `engine/space.py`, 205-206). The launcher ends with exit 2 before HYSYS (`run_search.py`, 3515-3524).
     - Under `--try-of-record`, exit 11 comes first (3507-3511).
2. A CONDENSER A FEW KELVIN ABOVE THE COOLING WATER'S LIMIT. The agents take it: no agent reads a temperature. A1 shows the handbook row TW-01 beside the top pressure, but does not check bounds against it. The search does not switch the utility, and can stop with exit 8 in two ways.
   - THE UTILITY IS FIXED FOR THE WHOLE SEARCH. D0 chooses it once, at the base: cooling water when the outlet lies at least `dT_min` above the water's supply temperature, refrigeration otherwise (`spec_loop/d0_driver.py`, 997-1006, FIX-D0D's). The costing keeps that utility for every row (`metrics_engine.py`, the resolved utilities).
   - A ROW WHOSE TOP TEMPERATURE FALLS TO OR BELOW THE WATER'S RETURN TEMPERATURE.
     - Its condenser gets no area: a terminal difference at or below 0 (`screening_sizing.py`, 961-965). Its CapEx is then None (1980-1987).
     - The launcher counts such a row as a failed row of class `sizing_failed` (`run_search.py`, 507-522): no stop for one row.
     - An approach between 0 and `dT_min` gives a flag only (967-971).
   - STOP 1. If more than one search row in ten is unsized, counted from ten search rows on, the search stops with exit 8 and asks Haochen (`TooManyUnsized`; `run_search.py`, 225-228, 258-260 and 4011-4016). A range of the top pressure that reaches well below the base can do this.
   - STOP 2. There is a band between the water's supply temperature plus `dT_min` (where D0 already picks cooling water) and the water's return temperature (where the costing can first size the condenser). A base whose top temperature lies in that band is itself unsized, and the search stops at its base row with exit 8 (`BaseUnsized`, 262-265).
     - Whether such a band exists depends on the settings workbook's cooling-water row.
     - The quick test, or the workbook's cooling-water row beside the base's top temperature, shows it.
   - Nothing for me to mend. The utility choice is D0's (FIX-D0D's file). The area rule is the costing's (A-S2's files). The two stops are Haochen's rule of 1 Dec.
3. A PUMP WHOSE OUTLET PRESSURE EQUALS THE COLUMN'S PRESSURE, so that a searched top pressure can drive its head below zero. Our code takes it without a stop; HYSYS's own answer needs the quick test.
   - A1 offers the pump's outlet pressure and the column's top pressure as two independent slots. No rule links two slots.
   - The costing sizes and prices a pump by the magnitude of its power (`screening_sizing.py`, 1541-1545). OpEx, energy and CO2e count a negative duty or power by its magnitude, with a flag (`opex.py`, its point 5; `energy_co2e.py`).
   - If HYSYS solves a pump whose outlet lies below its inlet, the row is priced as if the pump did that work. That is a risk to the front's meaning, not a stop. If HYSYS does not solve it, the row fails its gate and the search goes on.

## Task 4: the free rounds end at the same stop again and again (`SAME_STOP_LIMIT`)

The advising session's task of about 17:45 UTC, on Haochen's approval of 17:38 UTC: one code file, tests first.

Since task 5's commit A the limit is 18 (section "Task 5"). The text below gives the build of `93d2893b`, with 8.

1. WHAT STOOD. In `free_rounds.py`, `run`, the loop `while not ok:` ended only at `self.limit()` (the wall deadline less the end reserve, or the call limit of 110), at the builder's `stop`, or at the fixed menu's end. A builder whose calls of the column stopped the same way again and again went on to the call limit or the deadline.
2. THE MEND (`sketch2sim/optim/spec_loop/free_rounds.py` only; commit `93d2893b`).
   - `SAME_STOP_LIMIT = 8` (line 103), a module constant after `CALL_LIMIT` and `CALL_LIMIT_ENV`, with its docstring and a sentence in the module's head text. No row of `defaults.csv`.
   - In mode `on`, after the round's line of the builder's action, `count_same_stop` (722) counts a call of step `column` whose step record fails under an error code. It counts one more if the builder's previous call of step `column` in the part failed under the same code, else it starts at 1.
   - `stop_code` (1724) reads the code as `last_result` shows it to the builder: the record's own error, else R-S1's under its `result`.
   - The count empties at a pass, at a call of step `column` with another code or none (a call that raised; a call whose record passes while the part does not), and at each part's start (the field `same_stop`, emptied at 1303).
   - MY CHOICE ON OTHER ACTIONS: the advising session's proposal, taken; the code made it easy. A write, a reset (the builder's, or code's reset for `case_changed`), a change of the cap, or a call of another step between two such calls leaves the count as it is.
   - At the limit, the round's line is written as today, then `raise Stop("the same stop 8 times in a row on part <part>: step column, <code>")` (1407). The `except Stop` logs `free_rounds_stop` and gives the unsolved result.
   - Modes `off` and `switched_back` count nothing: there every call is code's.
   - Unchanged: the prompt (`instructions/builder.md`, the payload of `ask` and `remember`), `CALL_LIMIT`, `CALLS_PER_PART`, the end reserve and the fixed menu.
3. HOW THE STAGE READS IT. No change outside `free_rounds.py` is needed.
   - `stage.run_loop_stage` returns `"unsolved"` for every unsolved result of the free rounds, whatever its reason. It writes `loop_result.json` with `stop_reason` and logs `loop_unsolved` (`stage.py`, 4927-4937).
   - The command maps `"unsolved"` to exit 12 (`spec_loop/__main__.py`: `EXIT`, 157; `return EXIT[outcome]`, 1216).
   - The launcher maps exit 12 of stage `loop` to the class `limit_reached` (`tools/sprint/run_case.py`: `SPEC_LOOP_EXITS`, 899; `error_class_and_code`, 1777 and 1807). It does so where it finds no Python traceback in the child's error output or in the run's `spec_loop_log.jsonl` (3786). The `except Stop` logs no traceback, as for the call limit.
   - No file under `sketch2sim` or `tools` reads the words of a stop reason.
4. THE TESTS (`tests/optim/test_fix_agents_same_stop.py`, commit `e3c0836f`; 14 tests).
   - T1, on two codes (`purity_ramp_stopped`, and one made up, since the rule names none): 8 calls of the column by the builder, each stopping under the same code, end the build unsolved with the new reason. `free_rounds_stop` is logged, 8 model calls of the 110 are made, and the 8th round's line is written.
   - T2: the neutral case of `test_spec_loop_general_case.py` through the command, stage `loop`, agents on. `column_step.run` is a stand-in that stops every call, and the builder repeats the rule's parameters in its flat form. Shown: exit 12, the reason in `loop_result.json`, and the launcher's class `limit_reached` (`run_case.error_class_and_code` on the run's log).
   - T3: a write, a reset and a call of step `reaction` between two such calls leave the count; the stop comes after 11 model calls.
   - The guards, each giving the record of today:
     - G1: seven such calls, then a pass: solved.
     - G2: two codes in turn (16 stops); and seven stops, one call between, seven stops, where the call between has another code, raised, or has a record that passes: solved.
     - G3: mode `off` (a fixed menu of nine resets and runs, every call stopping the same way) and mode `switched_back` (seven builder calls, then its fallback, then the menu's two calls): the fixed menu's end.
     - G4: nine calls of step `reaction`, each stopping under the ramp's code, then the column: solved.
     - G5: seven such calls and a write that passes a first part, then seven more and a pass in the next part: solved.
   - At `e3c0836f` (before the change): 5 failed and 9 passed (the guards). The 5 were T1 twice, T2, T3 and the constant's test. T1 and T3 ended at the fixed menu's end; T2 at "call limit: 110 of 110 model calls used", exit 12 already.
   - At `93d2893b`: 14 passed.
5. THE EXISTING TESTS: none meets the new end (item 6 of the task), so no test was touched.
   - Four test files have a stand-in builder that calls a step: `test_spec_loop_free_rounds.py`, `test_spec_loop_free_rounds_history.py`, `test_spec_loop_long_order.py` and `test_spec_loop_stage.py`.
   - A read-only probe ran these four and `test_spec_loop_call_limit.py` at the old code. It was a pytest plugin in my scratchpad that wraps `apply` and `remember`, counts as the rule does, and changes no behaviour.
   - Result: 313 passed. 15 tests have a builder's call of the column. The longest run of same-code stops in one part is 1 (`test_a_builders_start_call_that_did_not_converge_drives_no_rules_call`, code `made_up_stop` in part `recycle:RCY-1`).
   - At `93d2893b`, in one process: the new file and the five files of the probe. That is the three files the task names, plus `test_spec_loop_free_rounds_history.py` and `test_spec_loop_long_order.py`. Result: 327 passed in 162 s (14 new and the same 313), 0 failed. The whole of `tests/optim` was not run again.
6. WHAT COULD CHANGE FOR cs4 AND THE ORACLES. Only a run in which the builder's calls of the column stop 8 times in a row under one code in one part changes.
   - Today such a run goes on, to a 9th call or more, up to the call limit or the wall deadline.
   - With the mend it ends at the 8th: unsolved, exit 12, class `limit_reached`, earlier and with the new reason.
   - Every other run gets the same slots, writes and results.
   - I read no run folder, so I cannot say whether a run of cs4 or the Oracles ever reached 8 such stops in a row. Under the rule of 16:38 this is the one point to weigh: a 9th call that would have converged is now not made. The task asked for the end as it stands.

## Task 5: the same stop's limit at 18 (A), and the start rule again after a write that makes the feed known (B)

The advising session's order of about 19:15 UTC: two commits, each with its tests first. The base is integration 3 (`1f0c3088`), reached by `git merge --ff-only` on the advising session's word.

A. THE LIMIT AT 18.
1. THE GROUND. Rule 24 of `RULES.md`: a limit is at least three times the need measured on the development cases. The advising session's second review measured the need in the committed logs of solved development runs. The longest row of equal stops of the builder on a column is 2 at a build of today's family, and 6 in the seventh try of the whole case at an older build. Three times 6 is 18.
2. THE CHANGE (`free_rounds.py`). `SAME_STOP_LIMIT = 18`. Its docstring gives the ground, and that it was 8 when first built. The head text names no number. Nothing else changed.
3. THE TESTS (`test_fix_agents_same_stop.py`). Every number of the limit is now `LIMIT = 18`, or `BELOW = 17` for one fewer. T1: 18 calls, 18 model calls, the 18th round's line. T2: 18 builder calls, exit 12, `limit_reached`. T3: 21 model calls. G1: 17 stops, then a pass. G2: 36 stops in turn, or 17, one call between, and 17. G3: a menu of 19 resets and runs; 17 builder calls, then the fallback. G4: 19 calls of step `reaction`. G5: 17 and a write, then 17 and a pass. At the old 8: 11 failed, 3 passed. At 18: 14 passed.
4. THE FILES OF MY AREA at commit A, in one process: the new file, `test_spec_loop_free_rounds.py`, `test_spec_loop_call_limit.py`, `test_spec_loop_stage.py`, `test_spec_loop_free_rounds_history.py` and `test_spec_loop_long_order.py`. Result: 327 passed in 124 s, 0 failed. A higher limit cannot bring the end to an existing test (the probe's longest row was 1).

B. THE START RULE AGAIN AFTER A WRITE THAT MAKES THE FEED KNOWN. Haochen has not approved it: it stays on this branch, and the advising session merges it only into a trial integration.
1. THE FAULT (general). In part `column` or `column_start` the part's fixed action, the start rule, runs once. Where it stops with `column_feed_unknown`, a builder's write can make the feed known, but nothing runs the rule again. The builder then starts the column with goals and a cap of its own.
2. THE CHANGE, as the judges gave it.
   - `free_rounds.py`:
     - `Part` gets the field `again: Callable[[], bool] | None = None`.
     - A new method, `FreeRounds.start_again(part)`, acts where `part.again` is given and says yes, and the time left before `deadline_at` is above 0 and holds `round_hysys_s(part, "fixed")`. Then it runs `part.action()` once, tests the part, calls `remember("start", ...)` and writes one line `fixed` by `code`. It returns the verdict and detail, else None. A short time raises no stop.
     - In `run`, mode `on` only, `start_again` runs after the builder's write that did not pass. It comes after the write's pass test, its `remember`, its round line and the same-stop count. Its verdict becomes the round's.
     - One sentence in the head text and one in `Part`'s docstring.
   - `stage.py` (FIX-LOOP's file; the advising session's leave covers these places only):
     - a dict `feed_stop` beside `first_column_stops`;
     - `column_action(part)` removes its part's entry in its first line;
     - `cannot_start` sets the part's entry (the feed's name) when the code is `COLUMN_FEED_UNKNOWN`;
     - a new function `column_again(part)` returns False at once when no entry is kept (no HYSYS read). Otherwise it reads the feed with `read_feed` and returns True only when the flow, z and the fractions are known. That is `column_action`'s own test, turned into a yes;
     - `part_of` gives `again` to the parts `column` and `column_start` only.
   - ONE ADDITION OF MINE: when `column_again` reads the feed, it logs an event `column_feed_again` (part, stream, flow, z, fractions, known). A quick test then shows the read and what it found. It is no stop and no row, and it is logged only on the new branch. Removing it takes out one call.
   - Unchanged: `builder.md`, every prompt, `column_step.py`, `values_agent.py` and `defaults.csv`. No new named stop and no new row.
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
     - T7, on two codes: the rule's extra call between the builder's equal stops neither counts nor starts the count again. The end comes at the builder's 18th, after 19 model calls.
     - With the agents off, `again` is never asked.
   - Stage, the neutral case through the command, agents on:
     - T4: a stand-in `read_feed` gives the feed no flow until the builder's write. Step 1 is by `rule` with `column_feed_unknown`. Step 2 is by `rule`, with the parameters of the rule's call in a run whose feed is known at once (the start goals) and the cap of row `COLUMN-CAP-START`. No step is by the builder; exit 0. The feed is read three times: the part's start, the read after the write, the rule's own.
     - T5: the stop is `no_top_pressure` (a stand-in of `filled_top_pressure`) and the builder writes: no second step by `rule`, and no read of the feed after the write.
     - T6: the feed has no flow before and after the write: one read after the write, and nothing added.
     - The undo: the rule's extra call ends with `case_changed` (a stand-in of `column_step.run`). The reset for `case_changed` follows. After the builder's next write there is no read and no third step.
   - At commit A (before the change): 11 failed, 1 passed (T5, a guard). The 8 engine tests fail at `Part(..., again=...)` (no such field). T4, T6 and the undo test fail on the missing extra call or read.
   - After the change: 12 passed.
5. THE EXISTING TESTS. No existing test was touched, and none meets the new branch. With B, in one process: every `test_spec_loop_*.py` (41 files: the stage, the free rounds, the call limit, the long order, the general and neutral cases, the named stops, the start rules) and every `test_fix_*.py` (10 files, the four fix sessions', mine among them). Result: 1397 passed, 1 skipped, 0 failed, in 237 s. The whole of `tests/optim` was not run again.
6. WHAT COULD CHANGE FOR cs4 AND THE ORACLES. Only a run in which a column part's start rule stops with `column_feed_unknown` and the builder then writes. The advising session's note says that C-R's three committed loop logs of the development cases hold neither `column_feed_unknown` nor `column_cannot_start`. I read no run folder. In every other run the record is today's: no read, no log, no line.
