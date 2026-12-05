# C-R's patch document for amendment 180, 180.5, item 4: the restart pair of a test's search line

STATUS (5 December, 19:55 UTC): BUILT. Amendment 181, 181.3, item 1 takes this document as the change, as it stands, with F 125 (`STAGE_CAP_MIN['search']` 1785, so a test's search line 1800 and the least deadline of a development chain through search 2160; the pair enters F1's arming and the chain's wait alone): commit f6e203ff on `sprint/c-r-rehearsal`, pushed at 19:52:07 UTC, and, with the readers' changes of amendment 184, 184.1, commit 737bd4bc on top of it, pushed at 20:00:51 UTC. Its tests are written and not run on machine C while C-R's marker stands; machine A runs them on the build first. The text below is the document as it was pushed at about 19:32 UTC.

NOT BUILT AND NOT ON THE BRANCH'S CODE FILES; ITS TESTS HAVE NOT RUN (written 5 December, about 19:32 UTC, while step (b)'s search runs under C-R's marker). It enters a build only after Haochen's answers to the stop time's page, points 6 and 9 (180.5, item 4).

## The change

`tools/sprint/run_case.py`: `SEARCH_RESTART_LIMIT = 42`, `SEARCH_RESTART_WAIT_STEP_S = 30.0` and `SEARCH_RESTART` (`--restart-limit 42 --restart-wait-step-s 30`), one pair of constants beside `SEARCH_FIXED`, with its docstring; `search_restart(args)`, the pair on a test's line and None on a development line; the search child's line takes `SEARCH_RESTART` after A4's caps, on a test's line alone; `LAUNCHER_SCRIPT` takes the line's limit and wait step after the limit of one evaluation and counts the launcher's `overrun_s` at them with the session's longest wait (without them at `session_restart_defaults()`, as before); `read_launcher_wait(eval_timeout_s, timeout_s, *, restart=None, root=REPO)` passes them; `Chain.search_wait` asks at `search_restart(self.args)` and names the pair in its record's source; `Hooks.launcher_reader` is called with `restart=`; the module docstring's line of the search child and its paragraph on the search child's wait (at 61ca97d 255 and 31 minutes for a development line, the chain waiting 291 minutes after the deadline, and 255 and 461 for a test's line, 721). `tests/optim/test_run_case.py`: the whole line of a test's search child gains the two flags; a new test pins the pair and holds it once on a test's search line, after the fixed flags and A4's caps, on no other child's line and on no development line; the `--search-only` line, its stop record and a retry carry it beside A4's caps; the wait's reader is asked at the pair and the wait's source names `SEARCH_RESTART` (the three other stand-in readers take `restart=`); the figures read in a child process from a stand-in launcher's own functions, at its defaults and at (42, 30), and a development line without either flag; and the test of the launcher of the tree: its parser takes the two flags, and its figures at the pair name the pair and give a longer overrun than at the defaults.

## Why on a test's line alone

180.5, item 4 names the line that the chain builds for a test's search. Today the chain passes no restart flag to it, so a test's search runs at the code's own values, 3 and no wait, and its F1 ends at the third failing point in a row (180.3, items 3 and 4). A development chain's search line passes neither flag, as it passes no A4 cap (`TEST_A4_CAPS`), and its search runs at the session's defaults, so its wait is counted at them.

## The numbers (180.5, item 4)

By the count of 179.8, item 5: the search stage's cap three times the sum of 36 (A1's call in a test's search stage), T 396.5 (the longer T of amendment 179 by A-S1's count, 396.54), F and 37 (A3 with F2 and the audit), rounded up to 5; a test's search line the cap and the audit's reserve of 15 (`TEST_SEARCH_DEADLINE_MIN`); the least `--deadline-min` of a development chain through search the cap and 375 (checks 5, fork 95, basis 30, d0 50, loop 90, accept 30 with the reviewer's 15, export 10, dry_run 10, the reserve 15 and the grace of 5 for fork, d0, loop, accept and search); `WATCH_F1_MIN` three times F (A-S1's, 180.5, item 3); the overrun by the launcher's `overrun_s` at 61ca97d (`eval_timeout_s` 120 with one retry, then for each restart in a row the session's limits of 300, 120, 90 and 30 s, and before each restart after the first the wait of 30 s times (n - 1), at most the session's longest wait of 120 s): 461 minutes at (42, 30), 131 at (12, 30), 31 at the session's defaults (3, no wait); F1's arming `WATCH_F1_MIN` and the overrun at the pair; the chain's wait after the search child's deadline that and the grace of 5; the stage at most, its cap and that wait. In minutes:

| pair | F | overrun | cap | test line | least, development | `WATCH_F1_MIN` | F1's arming | the chain's wait | the stage at most | (B) cap | (B) test line | (B) least |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| (42, 30) | 125 | 461 | 1785 | 1800 | 2160 | 375 | 836 | 841 | 2626 | 2245 | 2260 | 2620 |
| (42, 30) | 115 | 461 | 1755 | 1770 | 2130 | 345 | 806 | 811 | 2566 | 2215 | 2230 | 2590 |
| (42, 30) | 85 | 461 | 1665 | 1680 | 2040 | 255 | 716 | 721 | 2386 | 2125 | 2140 | 2500 |
| (12, 30) | 125 | 131 | 1785 | 1800 | 2160 | 375 | 506 | 511 | 2296 | 1915 | 1930 | 2290 |
| (12, 30) | 115 | 131 | 1755 | 1770 | 2130 | 345 | 476 | 481 | 2236 | 1885 | 1900 | 2260 |
| (12, 30) | 85 | 131 | 1665 | 1680 | 2040 | 255 | 386 | 391 | 2056 | 1795 | 1810 | 2170 |

A development line passes no pair, so its search runs at the session's defaults and the chain's wait after its deadline is `WATCH_F1_MIN`, 31 and 5: 411, 381 or 291 minutes at F 125, 115 or 85.

By the count above, which is the code's, the pair enters F1's arming and the chain's wait after the deadline, not the cap, the test line or the least deadline of a development chain, which follow from F alone (by 3 minutes for each minute of F). If 180.5, item 4 means the cap to hold F1's overrun as well (three times the sum, plus the overrun at the pair, rounded up to 5), the cap, the test line and the least deadline are those of the columns (B); C-R asks which reading is meant, and nothing waits for the answer before Haochen's answers to the page's points 6 and 9.

## Not changed by this patch

The pair's constants are (42, 30), the first of the two pairs that 180.5, item 4 names (42 is the limit that rule 24 gives by A-S1's reading, 180.3, item 7 (c)); on Haochen's answer to the page's point 6 they take his pair, with the literals of the tests that name it; `STAGE_CAP_MIN['search']` stays 1665 (F 85) in the patch, and with it `TEST_SEARCH_DEADLINE_MIN` 1680, which the code counts from it, and the least deadline of a development chain through search, 2040; on Haochen's answer to the page's point 9 the cap takes the table's number for his F, with every text of `run_case.py` and every literal of the tests that names the old number, as in 2bfe270 (179.8, item 8); `WATCH_F1_MIN` is A-S1's (180.5, item 3); the launcher and the HYSYS session are not touched; if a T measured under the start rule takes the place of 396.5 (Haochen's, 179.8, item 6), the cap moves by 3 minutes for each minute of T.

## The files

The base: `tools/sprint/run_case.py` blob 61f2b3d9, SHA-256 bc9d8fab4be6aa088ef7cc398180a2aa6c5d6b6da241e9fb549a78db0ed9493b, and `tests/optim/test_run_case.py` blob ebe3e7b3, SHA-256 37f71a32558a2c14cc331aa1dd18469bd4bf69d1a510eae264db0bc0b92e873f, as 2bfe2709 left them on `sprint/c-r-rehearsal` (unchanged at c877173e); after the patch (LF line ends): SHA-256 6aa0a6e5af013956347e14a7cc0a8764265ff91d61566a464e160ad928e05db2 and 0393b57c8448b89194255ccc96d709a3617da0477c370845286958856650ad12; `run_case.diff` (12 hunks, 72 lines in, 24 out) and `test_run_case.diff` (10 hunks, 61 in, 11 out). Both diffs apply with `git apply` from the repository's root while the two files stand as 2bfe2709 left them.

## The checks done

No pytest on machine C while C-R's marker stands (180.5, item 4): both patched files compile; `ruff check` 0.17.4 with the repository's `pyproject.toml` passes on both (the repository does not hold its files to `ruff format`, and neither base file is formatted by it); a light check outside pytest, which starts no HYSYS, loads the patched module, finds the pair and `search_restart` by kind, and reads a made-up launcher with 61ca97d's session limits through `read_launcher_wait`: 31.0 minutes at the session's defaults, 461.0 at (42, 30) and 131.0 at (12, 30); `git apply --check` takes both diffs at c877173e.

## Owed

The test file once after step (b)'s search has ended and C-R's marker is gone: the patch applied in the note's worktree with `git apply`, `tests/optim/test_run_case.py` run with pytest, the patch taken out again with `git apply -R`, and the result written into this document and the note's section; the patch then waits for Haochen's answers to the page's points 6 and 9 before it enters the branch's code files, since the builds merge this branch (180.5, item 4).
