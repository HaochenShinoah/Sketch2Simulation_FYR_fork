# X-S1 progress: the two switches of the engine for C10 and C11 (machine A)

**WHERE X-S1 STANDS (Tuesday 8 December, about 05:10 UTC):** the answer of amendment 240, 240.5, item 2 is sent (about 04:07 UTC) and stands below: yes, with no mend. Amendment 244, 244.5, item 1, ONE TEST FIRST: written, run alone, passed at its second run (the section below); pushed with this note. The switches (240.5, items 3 to 7) are built in the worktree and in their tests and review; nothing of them is pushed yet.

- **Branch:** `sprint/exp-switches`, from `9f6b2e6e18f30a5f19e6930f5e36d706ce04a71a`, in the worktree `C:\work\Sketch2Simulation_FYR_fork\.claude\worktrees\exp-switches-af6854`. Never merged without Haochen's word; no run of record uses it (240.5, item 1).
- **Order:** amendment 240 of `origin/sprint/dec7` (pushed 04:01 UTC), sections 240.5, 240.4 item 2 and the walls of 240.3 item 10; the design is section 5 of the paper session's proposal `C:\work\s2s_exp_inputs\PROPOSAL_engine_group_2026-12-08.md` (read whole; nothing else of that folder opened).

## Events (UTC, Tuesday 8 December)

- 04:03 fetched `origin`; read amendment 240 from its heading to the end, and the proposal.
- 04:05 made `sprint/exp-switches` at `9f6b2e6`.
- 04:07 sent the answer of 240.5, item 2 to the advising session (one message). The first version of this note said 04:33; the app's record of the message says 04:07.
- 04:15:31 to 04:15:42 wrote the fixture `tests/optim/fixtures/x_s1_default_search.json` with `write_fixture` of `tests/optim/x_s1_helpers.py` (python from the top of the worktree, not pytest) at the code of `9f6b2e6` plus this note only; commit `dcf702c` (04:15:50).
- 05:02 read amendment 244 (`origin/sprint/dec7` at `69861240`), 244.5.
- 05:03 to 05:08 the one test of 244.5 (the section below); 05:04 its failure text to the advising session; 05:15 (its time) its word for one diagnostic run; 05:07 the diagnostic to it.

## 240.5, item 2: can an agents-off engine run at 9f6b2e6 finish F1 and the chain's report for a base the chain made, with no record of A3?

YES, by reading alone; no mend proposed.

- With `--agents off` the hooks stay None (`run_search.py:3254-3256`): A2's chooser is not passed (`4159`), and A3 is called only where `hooks is not None` (`4328`), so never.
- Step 9 runs for the engine arm at exit 0 (`4223`). A base with `handover.json` takes the chain module's F1 copy, `finish_chain_search(..., bench_report=False)` (`4224-4260`); with `--verify-front` F1 opens a second HYSYS session for the cold verification (`4239-4253`). Then `write_chain_report` (`4286-4305`), with `chain_basis(base)` from `handover.json` (`1724-1745`).
- F1's copy (`chain_report.py:530-647`) reads the run manifest, the frozen settings, `search.json` (its `e4` block, which E4's default writes as A2 would), the ledger and the search folder's `variables.json` (written in both modes, `run_search.py:3738-3744`). The report (`chain_report.py:2172-2267`) reads `search.json`, the ledger, `screening.json`, `pareto_front.json` and the basis. Neither reads `agents/` or a file of A3. The audit at the end never raises (`run_search.py:412-426`).
- For EXP-A to watch (lines only): (1) a failed chain report keeps exit 0; the last JSON line then has `front.report` = `chain report failed: <error>` in place of `chain` (`4304-4317`), so exit 0 alone does not prove the report; (2) F1's failure is exit 9 with `front.error` (`4321-4325`); the deadline before the cold verification is exit 6, resumable (`4229-4238`); (3) a base without `handover.json` is refused at step 0 with exit 2, before any HYSYS (`3364-3367`); the dry run shows it.
- Tests with a stand-in (agents off is `Case.run`'s default), in `tests/optim/test_run_search.py`: `test_a_chain_base_gets_f2s_report_without_the_two_hand_written_files` (line 1022), `test_the_chain_report_names_each_unit_built_adiabatic` (3793), `test_the_chain_report_holds_the_summary_s_front_counts` (5374), `test_a_chain_run_keeps_the_chains_label_and_loads_no_strict_module_to_its_end` (3647); and `tests/optim/test_chain_report.py::test_both_copies_of_f1_and_of_the_chain_report_write_the_same_files` (300).
- Not covered by a test: all of these run F1 without `--verify-front` (its zero-solve path); none puts a chain base, agents off and the cold verification together. The cold-verification branch is the same code for a bench base, tested with `verify_front=True`, agents off and the real F1 (`test_a_restart_that_hysys_refuses_in_f1_ends_9_and_the_same_command_continues`, 2963; `test_a_save_that_wrote_no_file_in_f1_ends_0_and_a_second_start_solves_nothing`, 3057); only the F1 function differs, and `test_each_copy_equals_its_original_by_ast_and_by_its_text` holds the chain copy equal to `pareto_run`'s. cs4_A1 took the same F1 and chain report with agents on; A3 came after them.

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
