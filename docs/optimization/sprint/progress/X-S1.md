# X-S1 progress: the two switches of the engine for C10 and C11 (machine A)

**WHERE X-S1 STANDS (Tuesday 8 December, about 05:30 UTC):** amendment 240, 240.5, items 2 to 6, and amendment 244, 244.5, item 1 are done; the switches are pushed with this note, and one line went to the advising session. The ultracode review (a workflow of read-only agents, started 05:15) still reads at this commit: its result, and any mend as a new commit, follow in one more line. X-S1 then waits: no run starts on the branch before its check and an amendment (240.5, item 7).

- **Branch:** `sprint/exp-switches`, from `9f6b2e6e18f30a5f19e6930f5e36d706ce04a71a`, in the worktree `C:\work\Sketch2Simulation_FYR_fork\.claude\worktrees\exp-switches-af6854`. Never merged without Haochen's word; no run of record uses it (240.5, item 1).
- **Order:** amendment 240 of `origin/sprint/dec7` (pushed 04:01 UTC), sections 240.5, 240.4 item 2 and the walls of 240.3 item 10; amendment 244 (`69861240`), 244.5, items 1 and 2. The design is section 5 of the paper session's proposal `C:\work\s2s_exp_inputs\PROPOSAL_engine_group_2026-12-08.md` (read whole; nothing else of that folder opened; `C:\work\s2s_experiments` never opened).
- **Mode:** ultracode, by the advising session's message (Haochen's standing rule for code that later runs on HYSYS). Besides the three reviewers of 240.5, item 6, a workflow of read-only agents reads the final diff: four finders (the engine; the launcher; the run on HYSYS: crash, restart, deadline, resume, F1, the chain base; the tests and the default path), each followed by a skeptic who tries to refute its findings.
- **Python:** `C:\work\Sketch2Simulation_FYR_fork\.venv\Scripts\python.exe`, started from the top of the worktree; before the runs a one-line check printed `sketch2sim.__file__` inside the worktree. Nothing installed.
- **244.5, item 2** (the run names of C10 and C11 carry each machine's seed) asks nothing of this branch: the switch names no run, and the run folder and its name are the operator's.

## Events (UTC, Tuesday 8 December)

- 04:03 fetched `origin`; read amendment 240 from its heading to the end, and the proposal.
- 04:05 made `sprint/exp-switches` at `9f6b2e6`.
- 04:07 sent the answer of 240.5, item 2 to the advising session (one message). The first version of this note said 04:33; the app's record of the message says 04:07. Commit `797a4fa`.
- 04:15:31 to 04:15:42 wrote the fixture `tests/optim/fixtures/x_s1_default_search.json` with `write_fixture` of `tests/optim/x_s1_helpers.py` (python from the top of the worktree, not pytest) at the code of `9f6b2e6` plus this note only: each stand-in ran twice, the two runs were equal, and the file holds them. Commit `dcf702c` (04:15:50).
- 04:16 to 04:38 built the switch in the engine and the launcher, and the two test files.
- 04:34 to 04:57 pytest, one process at a time (the table below).
- 04:39 to 04:52 the review by three agents of X-S1's own (read only; the section below).
- 04:54 to 04:56 mended `run_search.py` by that review: the lock-out of a run folder, the plan's warnings, the switch in the last JSON line.
- 04:57 to 05:10 wrote the tests the review asked for. From 05:02:58 to 05:09:31 the switch and these tests stood outside the worktree (the 244.5 runs, below) and were put back unchanged.
- 05:02 read amendment 244 (`69861240`), 244.5.
- 05:03 to 05:08 the one test of 244.5 (its section below); 05:04 its failure text to the advising session; 05:07 the diagnostic to it; 05:09 pushed with this note at `8a284de`, one line to the advising session.
- 05:09 to 05:26 pytest again, on the final code (the table below); 05:22 to 05:23 added the test of the deadline with each switch.
- 05:15 started the workflow review (ultracode; the section below); it still reads at this commit.
- about 05:30 committed and pushed; one line to the advising session.

## What the switch does (240.5, items 3 and 4)

One optional engine setting, `ablation`, with two values; off (left out, or None) it is not there at all.

- **`no_backbone` (C10).** Phase 2 never starts. Right after the frozen boundary, `_prefix_frame` (`engine/loop.py:1265`) reads the rows of phases 0 and 1 back from E1's ledger the way `run_backbone` reads them, and phase 3 gets `archive_frame` and `required_slack_ids` of those rows (with the base row) as its frame and its required slacks (`loop.py:1585-1590`), with the rest of the budget. No backbone event is written, so `backbone_runs` is empty. The launcher's initial design rule acts as before.
- **`no_initial_design` (C11).** Phase 1 never starts (`loop.py:1582`). `_freeze_boundary` freezes the reference point and the frame from the base row and the Morris rows, and verifies eps pairs for the converged rows among them. The backbone keeps the code's own rule for its starts. **Finding:** the Morris rows are never starts (the eligible origins are base, init, backbone and densify), so the first backbone run starts from the base row; the proposal's "best of the base and the Morris rows" does not hold, and a test pins the base row. On a resume `_check_history` does not ask for the Sobol design (`loop.py:1082`). In the launcher the initial design rule does not act: no record of it, no override of `sobol_factor`, none of its lines.
- **Record.** `optimizer_config.json` holds `"ablation": "<value>"` only when the switch is set (`AblatedConfig`, `engine/config.py:537`; `build_config`, `config.py:603`). The launcher writes the key `ablation` only when the switch is set: in its record of the invocation in `run_manifest.json`, in the pin `launcher_search.json`, in the engine's keywords, in `paper_summary.json` and in the last JSON line. `LAUNCHER_VERSION` stays `a-s1-7`.
- **Resume.** The same command, with its `--ablation`. `_check_replay` (`loop.py:561-616`) refuses a stored switch that differs from the given one ("disagrees on the ablation switch"), before any evaluation.
- **The search folder takes one switch.** The pin refuses at step 5 a start whose settings differ from the pinned ones in the switch alone (exit 4; C0 has recorded the start), with the words `refused: this search folder was run with --ablation X, not no --ablation: give its switch again (the same command), as the pin <path> holds it` (`run_search.py:3949`; `_same_but_the_switch` and `_switch_words`, `776-788`). The folder stays open to its own command. A dry run writes the pin too.
- **F1.** `inspect_search_history` (`loop.py:1770`, the pre-read at `1804-1805`) takes the switch from the stored configuration, so neither copy of F1 changes. F1's calibration subjects are then the base row, the Morris rows and, unless C11, the Sobol rows.
- **Launcher refusals** (`run_search.py:3371-3398`, step 0, exit 2, nothing written): the switch with `--try-of-record`; with an arm other than the engine; `no_initial_design` with `--crash-drill-after init2`; a value not known; an engine without the keyword. On the command line the switch given twice is refused (exit 2) before `run` (`4799`).
- **Dry run and budget lines.** `ablation_lines` (`run_search.py:791`) prints what is removed, and how many rows come before the last phase and remain for it; for C10 the initial design rule's lines stay and the budget lines of the backbone give way to these. Warnings: a budget below the rows before the frozen boundary (the search ends before it, with no eps pair and no front); no row left for the last phase (item 7 of record_check then finds no densify row); for C11, fewer base and Morris rows than F1's 20 usable pairs (F1 then ends with `insufficient_calibration`), or fewer than the 42 subjects of the initial design rule's margin (F1 may).

## Why this way (240.5, item 5)

The smaller change of the tested code is the better one.

1. **A new launcher option and an engine keyword, not an `--optimizer` key.** An optimizer key would need a row in the settings workbook and would enter the frozen settings and the search identity of every run. The option leaves the workbook, the frozen settings, the settings hash and the search identity of a default run as they were.
2. **A subclass `AblatedConfig`, not a new field of `OptimizerConfig`.** A field, even one that defaults to None, writes `"ablation": null` into every default `optimizer_config.json`, and `test_engine_models_harness.py:460` holds the default file's keys equal to the model's fields. The subclass leaves the default file byte for byte, and the old test passes unchanged.
3. **No check of the run folder's earlier records.** The first version refused a switched start before A1 and C0 when an earlier invocation of the run folder had another switch or none. The review found that C0 records an invocation before the pin can refuse it, so one start without the switch (a resume typed without `--ablation`, a dry run) closed the folder to its own switch for good: a C10 run at exit 6 could never be finished. That check is gone. The search folder is guarded by the pin (step 5) and by the engine's replay check, which both leave the folder open to its own command; the pin's words now name the switch to give.
4. **F1 reads the switch from the record.** The two copies of F1 (held equal by a test of their text) need no change, and no F1 caller passes anything new.
5. **The backbone block of `run()` is re-indented under an `else`, not rewritten.** `git diff -w 9f6b2e6e -- sketch2sim/optim/engine/loop.py` shows it unchanged.

## The diff against 9f6b2e6 (`git diff 9f6b2e6e -- sketch2sim tests`)

- `sketch2sim/optim/engine/config.py` (+54, -3): `Ablation`, `NO_BACKBONE`, `NO_INITIAL_DESIGN`, `ABLATIONS`, `check_ablation`, `AblatedConfig`; `build_config(..., ablation=None)` returns the same `OptimizerConfig` as before when the switch is off.
- `sketch2sim/optim/engine/loop.py` (+59, -2 with `-w`; +119, -62 without, from the re-indentation): `Search.__init__`, `_config` and `_preflight` carry the switch; `_check_replay` reads a stored file with the key as `AblatedConfig` and compares the switch; `_check_history` skips the Sobol design for C11; `_prefix_frame`; the two branches in `run()`; `inspect_search_history` and `run_search` take it.
- `sketch2sim/optim/run_search.py` (+208, -5): the usage line, the import, `__all__`, `ABLATION_KEYWORD`, `_same_but_the_switch`, `_switch_words`, `ablation_lines`, the keyword of `run`, the step-0 refusals, the init rule and the budget lines, the pin's words for another switch, the five records (launcher record, pin, engine keywords, summary, last JSON line), `--ablation` in the parser and the refusal of two in `main`.
- `tests/optim/x_s1_helpers.py` and `tests/optim/fixtures/x_s1_default_search.json` (commit `dcf702c`, before the switch): a seeded four-phase search through the engine (two synthetic variables, real COBYQA, phase 3 scripted) and an engine-arm launcher run on A-S1's stand-in; the fixture holds what the unchanged code wrote.
- `tests/optim/test_engine_ablation.py` and `tests/optim/test_run_search_ablation.py`: new, beside the engine and launcher tests.
- `tests/optim/test_run_search.py`: the one test of 244.5 (commit `8a284de`), added; no old line changed.

## Tests (240.5, item 6)

New tests of the engine, `tests/optim/test_engine_ablation.py` (17 cases):

| test | what it shows |
|---|---|
| `test_without_the_switch_the_engine_writes_what_the_unchanged_code_wrote` | switch left out, and given as None: the same rows in the same order, the same files, events, stop and phase-3 calls as the fixture written at 9f6b2e6 |
| `test_no_backbone_densifies_on_the_frame_of_phases_0_and_1` | C10: phases 0 and 1 and the eps pairs as the default's; no backbone row or event; phase 3's frame and required slacks are those of the base, Morris and Sobol rows; the config differs only by the key |
| `test_no_initial_design_freezes_the_boundary_after_phase_0` | C11: no Sobol row; eps pairs only for converged base and Morris rows; the reference point and frame from those rows; the first backbone start is the base row |
| `test_f1s_replay_reads_the_switch_from_the_record` (none, C10, C11) | `inspect_search_history` replays each record; its calibration subjects are base + Morris (+ Sobol unless C11) |
| `test_a_stopped_search_is_entered_again_only_with_its_own_switch` (C10, C11) | the same switch returns the stored stop with no evaluation; left out, None, or the other switch: refused, the files unchanged |
| `test_a_search_without_the_switch_is_never_entered_with_one` | a default record with a switch given: refused |
| `test_an_unfinished_no_backbone_search_goes_on_without_a_backbone` | a C10 search stopped by its budget goes on with a larger one, on the first leg's frame, still with no backbone; without the switch it is refused |
| `test_an_unfinished_no_initial_design_search_goes_on_without_an_initial_design` | a C11 search stopped inside its backbone goes on with a larger budget; its search rows equal those of an unbroken C11 search; without the switch it is refused |
| `test_an_interrupted_search_goes_on_with_its_switch_only` (C10 in densify, C11 in the backbone) | an error at the third request after the frozen boundary leaves no stop; refused without its switch or with the other; with it the search goes on (C10: the same frame; C11: the rows of an unbroken search) |
| `test_a_stored_switch_of_no_known_value_is_no_four_phase_configuration` (a value not known, null) | refused for a resume with or without a switch, and by F1's replay; the files unchanged |
| `test_the_engine_refuses_a_switch_of_no_known_value_before_any_evaluation` | refused before E1 is called |
| `test_build_config_writes_the_switch_only_where_one_is_set` | off: `OptimizerConfig` with no key; on: `AblatedConfig` with the key |

New tests of the launcher, `tests/optim/test_run_search_ablation.py` (23 cases):

| test | what it shows |
|---|---|
| `test_without_the_switch_the_launcher_writes_what_the_unchanged_code_wrote` | the launcher's rows and order as the fixture, left out and None; no key `ablation` in record, pin, config, summary or last line; no ablation line |
| `test_no_backbone_through_the_launcher` | C10 end to end: 10 rows before phase 3 and 30 of it, none of phase 2; each phase-3 call has the frame and the (non-empty) required slacks of the prefix rows; the key in the launcher record, the pin, the configuration, the summary and the last line; `backbone_runs` empty; the two plan lines |
| `test_no_initial_design_through_the_launcher_and_the_rule_does_not_act` | C11 with the rule on: no Sobol row, no rule record, `sobol_factor` as given, no rule line; eps pairs exactly for the converged base and Morris rows; F1 ends `insufficient_calibration`, as the warning says; the plan lines; the key in the records |
| `test_no_backbone_keeps_the_rule_s_design_but_not_its_backbone_lines` | C10 dry run with the rule: the rule's lines stay, the backbone budget lines give way to the plan line |
| `test_the_launcher_refuses_at_step_0` (5 cases) | random and lhs arms, `--try-of-record`, `init2` with C11, a value not known: exit 2, the words, nothing written |
| `test_an_engine_without_the_keyword_is_refused_at_step_0` | an engine whose signature has no `ablation`: exit 2, nothing written |
| `test_a_search_folder_takes_one_switch_and_a_wrong_one_closes_nothing` (none, C10, C11 first) | each other start: exit 4 with the pin's words, its invocation recorded; then the first command again: exit 0 (the lock-out the review found) |
| `test_the_same_command_again_keeps_the_stopped_search` (C10, C11) | a start without the switch between two of the same command: exit 4, no row changed; the same command goes on in the same search |
| `test_a_chain_base_takes_the_switch_through_f1_and_the_chain_report` (C10, C11) | the experiments' path: a base the chain made, the agents off, the chain's F1 and report: exit 0, `front.report` = `chain`, the report's files written, the skipped phase absent |
| `test_a_crash_in_the_phase_left_is_restarted_and_the_search_goes_on` (C10 after 15 rows, C11 after 10) | the crash drill inside densify (C10) or the backbone (C11): one crash, one restart, the search fills its budget with no row of the skipped phase, exit 0 |
| `test_the_deadline_in_the_phase_left_and_the_same_command_goes_on` (C10 in densify, C11 in the backbone) | the wall deadline after 13 search rows: exit 6, resumable; the same command with its switch: exit 0, the first leg's rows kept as they were, the search rows of an unbroken run, no row of the skipped phase |
| `test_the_plan_lines_over_the_variables_that_a2_may_keep` | `ablation_lines` alone: C10's range over the 6 to 8 variables A2 may keep, the words for more, the warnings below and at the rows before the frozen boundary; C11's two warnings on F1's pairs |
| `test_the_command_line_takes_the_switch_once` | two values, or the same one twice: exit 2; a value not known: argparse exit 2; `--ablation no_backbone --dry-run`: exit 0 with the plan line and the key in the record |

pytest runs on machine A (240.4, item 2; one process at a time, single files or tests by their paths, in this worktree; the full suite never):

| start (UTC) | end (UTC) | file | code | outcome |
|---|---|---|---|---|
| 04:34:00 | 04:34:27 | `tests/optim/test_engine_ablation.py` (with `-x`) | first | 1 failed, 3 passed: F1's replay test; the stand-in screens on its own metrics and the replay on the default ones; fixed in the test (a fixture sets the stand-in's screening metrics; a case without the switch is the control) |
| 04:34:46 | 04:35:04 | `tests/optim/test_engine_ablation.py` | first | 13 passed |
| 04:36:13 | 04:37:25 | `tests/optim/test_run_search_ablation.py` | first | 15 passed |
| 04:37:52 | 04:37:56 | `tests/optim/test_engine_config.py` | final engine | 165 passed |
| 04:37:56 | 04:38:03 | `tests/optim/test_engine_loop.py` | final engine | 84 passed |
| 04:38:03 | 04:38:39 | `tests/optim/test_engine_four_phase.py` | final engine | 89 passed, 1 warning (botorch: no ninja, the fused kernel falls back to Python; the environment, not the change) |
| 04:38:39 | 04:38:50 | `tests/optim/test_engine_models_harness.py` | final engine | 30 passed |
| 04:42:14 | 04:42:41 | `tests/optim/test_run_search_ablation.py` | first | 15 passed |
| 04:43:34 | 04:49:05 | `tests/optim/test_run_search.py` | first | 248 passed, 46 warnings |
| 04:49:05 | 04:51:27 | `tests/optim/test_pareto_verification.py` | first | 193 passed |
| 04:51:27 | 04:54:19 | `tests/optim/test_a4_correction.py` | first | 263 passed |
| 04:54:19 | 04:54:27 | `tests/optim/test_agents_a2.py` | mends begun | 21 passed |
| 04:54:27 | 04:54:33 | `tests/optim/test_engine_backbone.py` | mends begun | 87 passed |
| 04:54:33 | 04:54:46 | `tests/optim/test_engine_densify_models.py` | mends begun | 61 passed |
| 04:54:46 | 04:55:29 | `tests/optim/test_engine_harness_comparison.py` | mends begun | 1 failed, 67 passed (below) |
| 04:55:29 | 04:55:31 | `tests/optim/test_engine_loop_guard.py` | mends begun | 12 passed |
| 04:55:52 | 04:56:11 | `tests/optim/test_engine_harness_comparison.py::test_two_arms_share_the_paid_prefix_and_optimize_in_selected_leaf` alone | final | 1 passed |
| 04:56:17 | 04:57:02 | `tests/optim/test_engine_harness_comparison.py` | final | 68 passed |
| 05:03:14 | 05:08:35 | the one test of 244.5, three runs | `9f6b2e6` | its section below |
| 05:09:36 | 05:09:59 | `tests/optim/test_engine_ablation.py` | final | 2 failed: a KeyError in the test's own helper (`_search_rows` asked search rows for `verifies`, which only check rows hold); fixed in the test |
| 05:10:06 | 05:10:29 | `tests/optim/test_engine_ablation.py` | final | 17 passed |
| 05:10:34 | 05:11:15 | `tests/optim/test_run_search_ablation.py` | final | 21 passed |
| 05:15:34 | 05:21:48 | `tests/optim/test_run_search.py` | final | 249 passed, 56 warnings |
| 05:23:21 | 05:23:35 | `tests/optim/test_run_search_ablation.py::test_the_deadline_in_the_phase_left_and_the_same_command_goes_on` | final | 2 passed |
| 05:24:57 | 05:25:48 | `tests/optim/test_run_search_ablation.py` | final | 23 passed |

The column "code": "first" is the switch before the review's mends of `run_search.py`; "mends begun" ran while those mends were being written (04:54 to 04:56); "final engine" is the engine as it is now (`config.py` and `loop.py` have not changed since the first run of 04:34); "final" is the code of this commit. The mends after the review changed `run_search.py` only, and only on paths where a switch is given (the pin's words compare two pins that differ in the key `ablation` alone; `ablation_lines` and the last line's key are reached only with a switch). The default paths of the files marked "first" and "mends begun" are therefore those of this commit; `tests/optim/test_run_search.py` ran again on the final code. All warnings come from the libraries (torch, botorch, linear_operator, pymoo); between the two runs of `test_run_search.py` the only test added is that of 244.5, and with it the ten more warnings.

**The one failure of `test_engine_harness_comparison.py` (04:54:46 to 04:55:29):** `test_two_arms_share_the_paid_prefix_and_optimize_in_selected_leaf` failed once in the whole file and passed alone (04:55:52) and in the whole file again (04:56:17); its traceback was not kept. With the switch off, its path calls nothing the change touches with a value (the comparison harness calls `Search.__init__` without the switch, and `_SingleObjectiveHarness` has its own `_config`). Not proven: the cause is unknown; it is listed below.

**Old test lines changed: none.** Every old test file above ran as it is at 9f6b2e6; `tests/optim/test_run_search.py` has only the added test of 244.5.

**ruff** (0.17.4), `ruff check`: `engine/config.py`, `engine/loop.py`, the two new test files and `x_s1_helpers.py` are clean. `run_search.py` has three findings I001 (import order), the same three at 9f6b2e6: `ruff check --select I001 --diff` gives the same fix for the file at 9f6b2e6 and now. `tests/optim/test_run_search.py` has one I001 at line 288, the same at 9f6b2e6. Left as they were. `ruff format` is not kept by the repo (`run_search.py` at 9f6b2e6 and `tests/optim/test_run_search.py` would be rewrapped to 88 columns too); the new files follow the files beside them.

## Not covered, and what EXP-A should know

- **No HYSYS run.** Every test runs a stand-in: the engine's (two synthetic variables, real COBYQA) and A-S1's (the fake HYSYS); in the launcher tests phase 3 is scripted (no model is fitted). No test gives the switch with the agents on or with `--verify-front`: the launcher only adds the keyword to A2's chooser, and F1's cold check is the same code for any search (the 244.5 test covers it on a chain base with the agents off, without a switch).
- **One run folder per ablation run.** The pin guards a search folder. A start with another seed, other `--optimizer` keys or other variables has another search identity, so another search folder in the same run folder, where nothing stops it. In such a mixed run folder a later start with the initial design rule after a C11 run says that the folder's earlier invocations ran "before the rule", which is not what happened. Keep each ablation run in a run folder of its own.
- **The search identity** (`evaluator.search_id`: the manifest's sha, the variables, the settings) does not hold the switch. A C10 run and a C11 run with otherwise the same command have the same identity: in one run folder the pin keeps them apart (exit 4); in two run folders they are two searches with one identity.
- **Before E4** the switch stands in no file of the engine (E4 writes `optimizer_config.json`): the engine alone would let a search stopped in phase 0 be entered again with another switch or none (its phase-0 rows are the same in every mode). Through the launcher the pin covers this from step 5.
- **record_check** reads an ablation run as a try that is not complete: item 1 fails (not a try of record); item 7 names the skipped phase ("no rows in the phase(s) backbone" for C10, "init" for C11); for C11 its initial design check blames "a launcher before the initial design rule"; its keys of "the same command" have no `ablation`. Expected, not faults of the run.
- **Where the switch is not written:** the search identity; the chain report and the nominal report; F1's files (`SearchHistory` and F1's result have no field for it); `tools/paper/load_run.py`'s summary of a run (it reads an ablation run as an engine run; its rows per phase show the missing phase). It is written in the launcher's record of each invocation in `run_manifest.json`, `launcher_search.json`, `optimizer_config.json` (from E4 on), `paper_summary.json` and the last JSON line.
- **The configuration lists four phases**, and its `engine` text says "the one fixed sequence"; the key `ablation` at its end is the only sign of the skipped phase. A C10 configuration with that key cut out by hand would replay as a default one (nothing looks for backbone rows); a C11 one would be refused (no Sobol design).
- **C11:** the backbone's first start is the base row (Morris rows are never starts); a base row that fails leaves the backbone no start, and the search then ends with no front. F1's calibration has the base and Morris rows only: below 20 usable pairs it ends with `insufficient_calibration` (the dry run warns; the stand-in run shows it); below 42 subjects it may.
- **C10** uses no vehicle witness and no `densify_after_unresolved` (both belong to the backbone); the launcher reaches neither with a switch today.
- **M2** (`m2_driver`, `m2_invocation`; the launcher does not call it) passes no switch: M2 on the folder of an ablation run is refused by the engine's replay check after M2 has written its "measuring" account.
- **The fixture** holds exact floats of real COBYQA runs on this machine (numpy and BLAS as installed here); on another machine the two "unchanged code" tests may fail with nothing wrong in the code.
- **Not in this change:** `design_budget_lines` (the initial design rule's budget lines, older than the switch) warns at a budget equal to the rows before the boundary, where the search still reaches it (`<=`); `ablation_lines` uses `<`. `LAUNCHER_VERSION` is not raised (`a-s1-7`).
- **Not proven:** the one failure of `test_engine_harness_comparison.py` at 04:54 (above).

## The reviews

### The three reviewers of 240.5, item 6 (04:39 to 04:52, read only)

Three agents of X-S1's own, each on one part: the engine (`config.py`, `loop.py`), the launcher (`run_search.py` and what reads its files), the tests. They ran nothing and changed nothing.

- **Engine (04:38:56 to 04:51:53): no bug in `config.py` and `loop.py`.** Its risks and nits, all in the list above: F1 and M2 take an ablated record with no mark of it (`SearchHistory` has no field); record_check's item 7; C10 leaves the vehicle witness and `densify_after_unresolved` aside; the switch is in the engine's files only from E4 on; the configuration lists four phases. One text changes with the switch off: a stored configuration valid but for a key `ablation` was refused at 9f6b2e6 as "not a valid four-phase configuration" and is now refused as one that "disagrees on the ablation switch"; the old code never wrote such a file. Checked clean: the default path (`build_config` returns the same `OptimizerConfig`, `run()` and `_check_history` reduce to the old code, `_preflight`'s errors and their order unchanged); `_prefix_frame` mirrors `run_backbone`'s frame; the plateau proof of phase 3 holds for C10 and C11; C11's boundary, eps pairs and replay; `_check_replay` in both directions; the subclasses of `Search`.
- **Launcher (04:39:08 to 04:51:02).** (1) **A bug: a resume without the switch closed the run folder for good.** C0 records each invocation before the pin can refuse it, and the first version's check of the run folder's earlier records (`_check_earlier_ablation`) refused every later `--ablation X` because of that record: a C10 run at exit 6, resumed once without `--ablation`, could never be finished. **Mended:** the check is gone (see "Why this way", item 3); the pin's words name the switch to give; `test_a_search_folder_takes_one_switch_and_a_wrong_one_closes_nothing` gives the first command again after each refusal. (2) The claim "one run folder never holds two kinds of search" held only for one search identity: gone with the check; the advice of one run folder per ablation run is in the list above. (3) `ablation_lines` warned at a budget equal to the rows before the boundary, where the search still reaches it, and its "no row may remain" could never print for C10. **Mended** (`<`; the "no row may remain" warning now prints for C10 at that equality); with it the words "(more if it keeps under-sampled ones)" for more than 8 searched variables, the docstring, and C11's second warning (below 42 subjects). (4) C11 with `--optimizer sobol_factor=X` changes the search identity and takes no row: **the C11 line now says so**. (5) What reads the launcher's files (record_check, `load_run.py`, the reports, M2): in the list above; **the last JSON line now names the switch.** Checked clean: the default path (every new branch gated on a given switch), the step-0 refusals and their place, the pin and the replay for a resume, the dry run, the initial design rule (C10 keeps it, C11 drops it), the crash drill, the agents on (the keyword reaches the engine through the guarded search), `--verify-front`, a chain base, the command line.
- **Tests (04:39:19 to 04:49:39).** (1) The lock-out above: **mended, with the test.** (2) The chain base path never ran with a switch: **added** `test_a_chain_base_takes_the_switch_through_f1_and_the_chain_report`. (3) C10's required slacks were only ever empty in the engine's stand-in: **the launcher's C10 test now checks** each phase-3 call's frame and (non-empty) required slacks against the prefix rows. (4) C11 through the launcher: **the eps pairs are now checked to be exactly** those of the converged base and Morris rows, fewer than 20, and F1's `insufficient_calibration`, the pin and the summary. (5) The resumed C10 search's frame: **now compared** with the first leg's. (6) The fixture's floats may differ on another machine: in the list above. (7) No C11 re-entry and no interrupted resume: **added** `test_an_unfinished_no_initial_design_search_goes_on_without_an_initial_design`, `test_an_interrupted_search_goes_on_with_its_switch_only` (both switches), the crash drill with each switch and the deadline with each switch through the launcher. (8) `ablation_lines` only with two variables: **added** `test_the_plan_lines_over_the_variables_that_a2_may_keep`. (9) Nits: **added** the lhs arm, the same value twice, a stored null, "nothing written" for the engine without the keyword, C11's pin and summary; the switch with the agents on or `--verify-front` is not tested (above). Its checks of the default tests and of the `__kwdefaults__` patch in F1's replay test: sound.

### The workflow review (ultracode; started 05:15, read only)

Four finders, each with its own skeptic, on the diff of this commit: the engine; the launcher; the run on HYSYS (crash and restart in the phase left, the deadline and the resume, A4, F1 with `--verify-front`, the chain base, `inspect_search_history` and its callers); the tests and the default path, hunk by hunk. They run no program but git's read commands, and open nothing outside the worktree. Still reading at this commit; its result follows here, with any mend as a new commit.

## 244.5, item 1: one test first (a base that the chain made, the agents off, the cold check on)

The test: `tests/optim/test_run_search.py::test_a_chain_base_with_the_agents_off_ends_its_cold_check_and_the_chains_report`, beside `test_a_chain_base_gets_f2s_report_without_the_two_hand_written_files`. It is an added test; no old line of the file changed. Each run was of that test alone (240.4, item 2), with the code of `sketch2sim` equal to `9f6b2e6e`: the uncommitted work of the switches was taken out of the worktree for each run (saved outside it and put back after).

| start (UTC) | end (UTC) | run | outcome |
|---|---|---|---|
| 05:03:14 | 05:03:44 | first, as written (the stand-in's base with its reactor, written at the chain's stage) | 1 failed: exit 0 and `front.report` = `chain` held; the assert that the cold check left verify rows in the ledger failed (none) |
| 05:06:07 | 05:06:37 | diagnostic, by the advising session's word: the same test with prints only, removed after | `front.verification` = `diagnostic_no_feasible`, `finished` true, no point; no feasible row on that stand-in base, so no cold check was due |
| 05:08:05 | 05:08:35 | second, the set-up changed in the test file alone (by the word's rule (b)) | 1 passed |

- **What the diagnostic showed:** the launcher gives the chain's copy of F1 the cold evaluator with `--verify-front` (`run_search.py:4239-4253` at `9f6b2e6`), and that copy calls `verify_front` with it; the stand-in's base with the reactor gives no feasible row for the default variables, so F1 had no point to verify. The code leaves nothing out in this configuration.
- **The set-up now:** the flat stand-in (the pieces of `h.write_flat_base`) written at the chain's stage, so that `h.write_base` adds the chain's `handover.json` and `acceptance.json`; the flat variables and the initial design rule, as in the two cold-check tests of a bench base; each verified save writes its file. The asserts: exit 0; `front.report` = `chain`; `front.verification` = `verified_front` with at least one verified point; verify rows in the ledger (the cold check solved); `report.md` written.
- **ruff:** the file has one finding I001 at line 288 (inside `Case.run`), the same at `9f6b2e6`; the test adds none.
- With the switches, this test ran again in the whole file at 05:15:34 to 05:21:48 (the table above).

## 240.5, item 2: can an agents-off engine run at 9f6b2e6 finish F1 and the chain's report for a base the chain made, with no record of A3?

YES, by reading alone; no mend proposed.

- With `--agents off` the hooks stay None (`run_search.py:3254-3256`): A2's chooser is not passed (`4159`), and A3 is called only where `hooks is not None` (`4328`), so never.
- Step 9 runs for the engine arm at exit 0 (`4223`). A base with `handover.json` takes the chain module's F1 copy, `finish_chain_search(..., bench_report=False)` (`4224-4260`); with `--verify-front` F1 opens a second HYSYS session for the cold verification (`4239-4253`). Then `write_chain_report` (`4286-4305`), with `chain_basis(base)` from `handover.json` (`1724-1745`).
- F1's copy (`chain_report.py:530-647`) reads the run manifest, the frozen settings, `search.json` (its `e4` block, which E4's default writes as A2 would), the ledger and the search folder's `variables.json` (written in both modes, `run_search.py:3738-3744`). The report (`chain_report.py:2172-2267`) reads `search.json`, the ledger, `screening.json`, `pareto_front.json` and the basis. Neither reads `agents/` or a file of A3. The audit at the end never raises (`run_search.py:412-426`).
- For EXP-A to watch (lines only): (1) a failed chain report keeps exit 0; the last JSON line then has `front.report` = `chain report failed: <error>` in place of `chain` (`4304-4317`), so exit 0 alone does not prove the report; (2) F1's failure is exit 9 with `front.error` (`4321-4325`); the deadline before the cold verification is exit 6, resumable (`4229-4238`); (3) a base without `handover.json` is refused at step 0 with exit 2, before any HYSYS (`3364-3367`); the dry run shows it.
- Tests with a stand-in (agents off is `Case.run`'s default), in `tests/optim/test_run_search.py`: `test_a_chain_base_gets_f2s_report_without_the_two_hand_written_files` (line 1022), `test_the_chain_report_names_each_unit_built_adiabatic` (3793), `test_the_chain_report_holds_the_summary_s_front_counts` (5374), `test_a_chain_run_keeps_the_chains_label_and_loads_no_strict_module_to_its_end` (3647); and `tests/optim/test_chain_report.py::test_both_copies_of_f1_and_of_the_chain_report_write_the_same_files` (300).
- Not covered by a test at 9f6b2e6: all of these run F1 without `--verify-front` (its zero-solve path); none puts a chain base, agents off and the cold verification together (the test of 244.5, item 1, above, now does). The cold-verification branch is the same code for a bench base, tested with `verify_front=True`, agents off and the real F1 (`test_a_restart_that_hysys_refuses_in_f1_ends_9_and_the_same_command_continues`, 2963; `test_a_save_that_wrote_no_file_in_f1_ends_0_and_a_second_start_solves_nothing`, 3057); only the F1 function differs, and `test_each_copy_equals_its_original_by_ast_and_by_its_text` holds the chain copy equal to `pareto_run`'s. cs4_A1 took the same F1 and chain report with agents on; A3 came after them.
- The line numbers of this section are those of 9f6b2e6 (and of the test file before the 244.5 test); on the branch `run_search.py` has grown, and its lines after 209 move by up to about 200.
