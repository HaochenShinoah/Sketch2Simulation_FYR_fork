# SUITES_C: the suite runner on machine C

STATE (2026-12-04 10:32 UTC): running: the suites on b40eb5d, the night build of Fri 10:23 (86.3), since 10:29:03 UTC; by the last runs the run ends at about 11:17 UTC; its entry of "running" is below. 86.3, item 1: "the runner takes it next". C-R's marker was absent at 10:28:54 and 10:29:03 UTC, before the start, and at the looks of 10:31 and 10:32 UTC. At the start another session's pytest ran on machine C (`python.exe -m pytest tests/optim/test_run_case.py tests/optim/test_status.py tests/optim/test_web_wrapper.py tests/optim/test_endpoint_check.py tests/optim/test_draw_oracle3.py tests/optim/test_run_case_freeze_tag.py -q -p no:cacheprovider -rfEs --basetemp` in another session's scratchpad); it is written in the entry and does not hold the round back. A-S1's bench resume runs on machine A since 10:01:14, and the hold on pytest on machine A stands until its marker is gone (86.4). Last commit tested: 9824c1c, the night build of Fri 09:37 (84.2) (with `-rfEs --no-fold-skipped --tb=line`: 10772 passed, 123 failed, 6 skipped, 6 errors; ended 10:28:29 UTC; against cb9f1fd, this runner's last result before it: New failures: none. New errors: none. Gone: none; 69 tests more, all passed; against da2e270, as 85.1, item 2, names: New failures: none. New errors: none. Gone: none; against 458b060's entry: 2 failed tests beyond it, the two that 31.1, item 4, names, each ending in `FileNotFoundError` [Errno 2] on a path of 260 characters under pytest's temp folder `pytest-173`). The fifth try of whole cs4 starts from 9824c1c on the three conditions of 85.1, item 2, one of which is this runner's entry on 9824c1c (86.2, item 1). cb9f1fd, the build for the fourth try of whole cs4 (81.1, item 1), b9885b6, the night build of Fri 07:43 (78.2), da2e270, the build of Fri 06:56 for the third try of whole cs4 (76.1; 77.1), 6da4cf3, a build of Fri 00:49 that amendment 61 names and the build of C-R's timing search (62.2, item 1; 77.7, item 1), b7c9242, the build of B-S1's run for NG3 (60.2, item 1), 1552ec5, the build of B-S1's first try of whole cs4 (54.3), 0e9d433, "the build of about 22:15" brought forward (52.6), and d9b1d79, the build of Thu 20:00 on which gate NG1 is met (51.1), have their suite entries below. Next: the entry on b40eb5d when the run ends, against 9824c1c and against 458b060's entry; then the newest head.

The stop of 3 Dec, 12:03 to 16:28 UTC (43.1, item 4; 44.2, item 4; 45.6, item 2): the round of about 12:09 on 0b94350 did not run, because Windows restarted machine C for updates. Machine C's System log (read at 16:28 and 16:31 UTC): MoUsoCoreWorker.exe started a restart at 12:03:05 UTC (reason "Service Pack", planned), TrustedInstaller.exe a second one at 12:07:33 UTC (reason "Upgrade", planned), and the machine has been up since 12:07:57 UTC, with no sleep or standby event after it (none of Kernel-Power or Power-Troubleshooter up to 16:31 UTC). The restart ended this runner's wait before the round (its timer process ended with exit code 4), and the runner took no step after it until a message from C-R's session, at about 16:27 UTC, pointed it to amendments 43 and 44. It went on at 16:28 UTC: fetch, amendments 43 and 44 read, and the round on the head of `sprint/int-gen-1`, 2ee713c, from 16:29:14 UTC.

## For Haochen

Requests that wait for a word of the advising session or of Haochen: none (3 Dec, 19:04 UTC). The request of 06:18 (`--no-fold-skipped`) is answered: yes (amendment 31, 31.1, item 7).

1. Long paths on machine C are still off: `LongPathsEnabled` under `HKLM:\SYSTEM\CurrentControlSet\Control\FileSystem` read 0 at 02:58, 03:43, 04:59, 06:17 and 07:37 UTC on 3 Dec, and again at 16:30 UTC, after the restart of 12:03 (read only; this runner changes nothing on machine C, 22.10, item 2). Amendment 44, 44.1, item 4: on machine A the advising session's run of the whole suites at 0b94350 passed 104 of the 129 failed and erring tests of this note's entry on 8503fe8, "92 fail there with WinError 3, 6 with Errno 2, 2 with another path-length error and 4 with an assertion error"; the other 25 failed there too. Amendment 22, 22.10, item 3: "long paths on laptop C may be turned on. It is an admin setting and his own action; no session changes it." On 748bc54, efd0b15 and afccab1, the same 103 failed or erring tests (of 127, 129 and 131) end in a `FileNotFoundError`, or in an `AssertionError` that quotes WinError 3: 37 in `test_nominal_report.py`, 29 in `test_scenario_run.py`, 17 in `test_pareto_run.py`, 11 in `test_capex_gap_reporting.py`, 8 in `test_scenario_evidence.py`, 1 in `test_m2_run6_evidence.py`. 102 of them name a path of 251 to 568 characters; the one in `test_m2_run6_evidence.py` is a WinError 3 whose message names no path (corrected on 3 Dec at 07:39 UTC: this line said before that all 103 name a path; see the entry of 11c0149). On 325d136 (night build 5) the same 103 do, on paths 1 or 2 characters longer (pytest's temp folder is `pytest-107` there, `pytest-99` on 748bc54), and 2 tests more: the two new failures of `test_scenario_evidence.py`, each on a path of 260 characters. On 11c0149 (night build 6) the same 105 do, on paths of the same lengths as on 325d136 (temp folder `pytest-113`). On machine C no run has shown whether they pass with long paths on. On machine A, which has long paths on, the advising session ran these files at 3fc8dc1 (35.2; 37.2, item 4): the ten of `test_scenario_evidence.py` passed, and `test_nominal_report.py`, `test_scenario_run.py` and `test_capex_gap_reporting.py` had no failure; `test_pareto_run.py` had one failure there, and the WinError 3 of `test_m2_run6_evidence.py` at `m2_invocation.py:76` failed there too. The 103 stand in the entry of 458b060, against which 24.3, item 2, and 24.5, item 6, read a build; the 2 others do not, and 31.1, item 4, names them with their cause. No step of this runner waits on it. If the setting changes, the next entry says so and compares as before. Amendment 26, 26.10, item 4, carries this line into the advising session's list for him, and amendment 31, 31.1, item 6, and 31.6 put it there again under "His hands". Amendment 37, 37.2, names what the setting hides: two tests of `test_pareto_run.py` that fail on machine A at 11c0149 for another cause fail on machine C for the path's length both before and after the change that broke them, so no entry of this note could show it; 37.2, item 6, and 37.7 put the setting on his list again, "with more weight than before".
2. Windows Update restarted machine C twice on 3 Dec, at 12:03:05 and 12:07:33 UTC (planned: "Service Pack", then "Upgrade"), and the suite runner's round of about 12:09 did not run (the line on the stop, under the state line; 43.4 and 44.3 put machine C on his list). At 16:28 UTC no further restart is pending: `RebootRequired` under `HKLM:\SOFTWARE\Microsoft\Windows\CurrentVersion\WindowsUpdate\Auto Update` and `RebootPending` under `...\Component Based Servicing` are absent (read only). Whether updates are paused on machine C until the sprint ends (Mon 7 Dec, 08:00), or its active hours are set, is his setting; no session changes it. A restart during a round ends the run, and its entry then comes only at the next round. Amendment 45, 45.9, reads the stop as sleep ("Machine C slept for four hours today. Whether its power setting changes is his to decide."); the System log shows the two restarts for updates and, after them, no sleep or standby event up to 16:31 UTC (read only). Amendment 48, 48.8, items 1 and 2, reads the stop as the two planned restarts, "No sleep event is in its log", and says that Haochen paused Windows Update on machines A, B and C at about 18:25 UTC. Read on machine C at 19:03 UTC (read only), under `HKLM:\SOFTWARE\Microsoft\WindowsUpdate\UX\Settings`: `PauseUpdatesStartTime` 2026-12-03T17:50:53Z; `PauseUpdatesExpiryTime`, `PauseFeatureUpdatesEndTime` and `PauseQualityUpdatesEndTime` 2026-12-12T17:50:50Z, after the sprint ends; `ActiveHoursStart` 16 and `ActiveHoursEnd` 8. Nothing on this item waits for him now.

The suite runner of amendment 16C. It runs `tests\optim` and `tests\paper` on each new head of `sprint/int-gen-1` and writes only this note. It starts no HYSYS, makes no model call, installs nothing and judges nothing: a failed test is a line here.

## Working folder and branch

- Note: `C:\work\wt_c_suites`, branch `sprint/c-suites`, pushed as `origin/sprint/c-suites`.
- Code: `C:\work\wt_c_suites_run`, a detached worktree of the main checkout, made on 2 Dec at about 17:55 UTC with `git -C C:\work\Sketch2Simulation_FYR_fork worktree add --detach C:\work\wt_c_suites_run origin/sprint/int-gen-1`. Nothing is edited or committed there. Each round detaches it at the commit under test.
- Command, started in the background from inside `C:\work\wt_c_suites_run`: `$env:PYTHONPATH = 'C:\work\wt_c_suites_run'; C:\work\Sketch2Simulation_FYR_fork\.venv\Scripts\python.exe -m pytest tests\optim tests\paper -q -p no:cacheprovider`. Since 5da8789's run 2 (20:07 UTC), on the advising session's word through Haochen (see "Decisions received"), the same command ends with `-rfE --tb=line`. Since 325d136's run (3 Dec, 05:32 UTC), by amendment 29, 29.1, item 4, it ends with `-rfEs --tb=line`; pytest's summary then gives the skipped tests too, with their reasons. 5da8789's run 2 and 02ebc53's run 1 also had `--basetemp=C:\work\t_c`; no run has had it since 02ebc53's run 2 (22:01 UTC). Its output goes to `logs\suites_<commit>.log` (a second run of one commit: `logs\suites_<commit>_run2.log`). The same command line reads the clock (UTC) before and after the run into `logs\suites_<commit>.clock.txt`, with pytest's exit code. The list below is also kept as `logs\suites_<commit>.fails.tsv`. These files are git-ignored and stay on machine C.
- Temp folder: `C:\work\t_c`, made empty on 2 Dec at 20:07 UTC for pytest's `--basetemp` and used for nothing else. Before that, `Test-Path` showed at 20:06:53 UTC that it did not exist (21A.2, point 7). It is on the drive of the run folder and inside no checkout, worktree or run folder. pytest removes it and makes it again at the start of each run. Before each later run the runner checks that it holds only the test folders of its own last run (at 21:21 UTC: 4683 folders, all made after 20:07 UTC, no file). No run has used it since 02ebc53's run 1 (ended 22:01:22 UTC). It stays as that run left it (`Test-Path` true at 22:43 UTC); this runner does not delete it unless told to.
- With that `PYTHONPATH`, `sketch2sim` resolves to `C:\work\wt_c_suites_run\sketch2sim\__init__.py` (checked with `importlib.util.find_spec`, without importing the package, on 2 Dec at 17:57 UTC). Python 3.13.17.
- This session was opened on `C:\work\Sketch2Simulation_FYR_fork` (C-R's checkout), not on `C:\work\wt_c_suites` as the startup file says. It works there only by absolute paths into the two folders above and the temp folder, edits, switches and commits nothing in C-R's checkout, and reads and writes no auto-memory.

## Second pass on the pages at ea83504 (amendment 22)

Haochen's word in this session (2 Dec, about 23:15 UTC): "Amendment 22 is pushed (ea83504). Make your second pass on the pages at that commit." ea83504 is the head of `origin/sprint/dec7` (fetched at 23:16 UTC). The pages of the startup prompt's first reading were read again at that commit:
- `RULES.md`, sections 3, 5, 6, 7 and 9, and the runner's row of section 4;
- `TIMELINE.md`, section 5;
- `PARTS.md`, section 5;
- amendment 22: 22.10 to 22.13 in full, and in 22.1 to 22.9 the lines that name the suite runner, machine C, pytest, the suites or 458b060.

Nothing of `FREEZE.md` and no older version of a page was read.

- What the pages now ask of the suite runner:
  - 22.10, item 2, and 22.12, item 10: after 02ebc53 run 2, run 458b060 with `-rfE --tb=line` and no `--basetemp`; write for 458b060 against 02ebc53 run 2 the new failures and the ones gone; run nothing else; change nothing on machine C. Started at 23:17:05 UTC (entry "458b060" below).
  - 22.7, item 8: 458b060 becomes the build for part tests once that run shows no new failure against 02ebc53 run 2. The run (ended 23:57:54 UTC) shows none: see the entry "458b060".
  - 22.10, item 1: `--basetemp` is not used again. This runner has not used it since 02ebc53 run 2.
  - 22.10, item 3: long paths on machine C may be turned on, by Haochen himself; no session changes it. This runner changes nothing.
  - `RULES.md`: the runner's row of section 4 is unchanged (this note and its temporary test folder). The new rule of section 6 (no pytest while a marker stands; 22.7, item 1) is for machine A; on machine C the runner keeps amendment 16C's rule on C-R's marker. Sections 3, 5, 7 and 9 and `TIMELINE.md`, section 5, change nothing in its round.
- The counts that the pages quote from this note, checked against the runner's own lists (`logs\suites_*.fails.tsv`):
  - `PARTS.md`, section 5, row 7446ff5: all match.
    - 180 failed and 6 errors, all in `tests\optim`.
    - 24 failed in five `test_m2_*` files.
    - `test_run_search.py` 51, `test_a4_correction.py` 7, `test_agents_e2e.py` 1.
    - 97 failed and 6 errors in the five files named; 99 of these 103 are `FileNotFoundError`, on paths of 251 to 568 characters.
    - 4 `AssertionError` in `test_scenario_run.py`.
  - Row 5da8789 and 22.10: all match.
    - 65 gone (33, 15, 12, 3, 1 and 1 in the files named).
    - 192 new, 185 of them in seven `test_m2_*` files, all 192 with the text "M2 test reached a protected original".
    - 212 tests with that text in run 2.
    - 37 `FileNotFoundError`, 36 of them naming a path of 272 to 554 characters.
  - Row 02ebc53 and 22.10's table: run 1 matches. Both give run 2 as running (they quote 9613b10); its result is in this note since ecdc988: 9598 passed, 123 failed, 4 skipped, 6 errors (22:01:39 to 22:41:05 UTC).
  - 22.10's table, 458b060 "none yet": run from 23:17:05 to 23:57:54 UTC (entry "458b060").
- Facts of the runs that the pages do not hold (data only):
  - `tests/optim/test_run_search.py::test_a_flat_plain_base_end_to_end_through_f1_and_f2[True]` is the one test of group (b) that failed in 5da8789 run 1 and passed in its run 2 (22.2, item 6, and the row of 5da8789). It failed in every run without `--basetemp`: 7446ff5, 5da8789 run 1, and 02ebc53 run 2, where its text names a path under pytest's default temp folder (Q6 of that entry). It passed in the two runs with `--basetemp`: 5da8789 run 2 and 02ebc53 run 1.
  - `tests/optim/test_m2_run6_evidence.py::test_exact_run6_planner_editions[study-catalogue-study-capex-first_e1]`: the row of c75d50c names it as one more known failure that comes with A-S2's b03957b. On machine C it failed already on 7446ff5 and on 5da8789 run 1 (`MissingSource`), and neither holds b03957b (`git merge-base --is-ancestor`). It failed or erred in every later run.
  - 02ebc53 run 2 has 24 failures in `test_m2_*` files, in five files: `test_m2_deferred_run3.py` 3, `test_m2_first_e1_attempt3.py` 1, `test_m2_first_e1_attestation.py` 5, `test_m2_first_e1_driver.py` 7, `test_m2_run6_evidence.py` 8. That is the count of the 24 known M2 failures of machine A (`TIMELINE.md`, section 5, point 5; 22.10, item 1). Whether they are the same tests was not compared.
- Requests to the suite runner (`RULES.md`, section 7). They were looked for in the progress notes of the other branches and in `REHEARSALS.md`, at their heads after the fetch of 23:16 UTC: every line that names the suite runner or this note, 52 lines.
  - `REVIEW_C.md` on `sprint/c-review` at 182f17f, line 284 (finding R36): "The suite runner of machine C (21A.2): run `test_agents_basis.py` on 02ebc53 and record the result." Done without a run of its own:
    - The file ran on 02ebc53 in both full runs (the entries at 9613b10 and ecdc988).
    - In each run, one of its tests failed, `test_until_the_fold_is_built_each_return_found_stops_by_d0s_name` (`AttributeError` at `sketch2sim\optim\spec_loop\reflux_fold.py:335`), and no other test of the file failed or erred.
    - Nothing was run for it alone (22.10, item 2: run nothing else).
  - `A-S1.md` on `sprint/a-s1-launcher` at 2b376b6, row WB, asks for a run on the next build that holds df2065f, by the suite runner or by A-S1: `test_run_search.py` and `test_record_check.py`, and, for their own failures of 7446ff5 if any, `test_plain_base.py`, `test_plain_base_bench.py` and `test_base_lookup.py`. Done by the full runs:
    - 5da8789, 02ebc53 and 458b060 hold df2065f; 7446ff5 does not.
    - `test_record_check.py` has no failure or error in any run.
    - `test_run_search.py` has 51 failures on 7446ff5. Since then it has one, the test `[True]` above, in the runs without `--basetemp`, and none in the runs with it.
    - The three other files had no failure on 7446ff5 and have had none since.
  - No other of those lines asks the suite runner for anything.

## Results (newest first)

### b40eb5d (with `-rfEs --no-fold-skipped --tb=line`): running

- Commit: b40eb5d92338587abdade3e11031be05edb7c34e, the head of `sprint/int-gen-1` since the look of 10:27 UTC on Fri 4 Dec (at the look of 10:22 it was still 9824c1c) and still at 10:32 UTC after the fetch: the night build of Fri 10:23, made at 10:23:59 UTC and pushed at 10:24:19 (86.3, item 1). Amendment 86 (10:25) names it: "Cut in `C:\work\wt_int_gen` on 9824c1c, committed at 10:23:59 and pushed at 10:24:19, while the suite runner's round on 9824c1c ran: the runner takes it next" (86.3, item 1), and "It is the build for no HYSYS run until the runner's entry on it is in, my readers have read it (...) and an amendment names it" (86.3, item 3). It is nine merges on 9824c1c, committed 10:23:55 to 10:23:59 UTC, of `sprint/dec7` at 5bc0965 and of `sprint/a-s1-launcher` at 617a61b, `sprint/a-s2-screening-capex` at b86794b, `sprint/a-s3-correction` at 4307e0b, `sprint/b-s1-spec-loop` at 677244a, `sprint/b-s2-agents` at e2300a2, `sprint/p-s1-paper-tools` at 72529b0, `sprint/c-r-rehearsal` at 792515f and `sprint/r-s1-steps` at 1dfd7b7; their messages begin "Night build of Fri 4 Dec, about 10:23" and say "merge only; no test on machine A while a marker stands; the suites of this build run on machine C". It holds 9824c1c, this runner's last result, and what 86.3, item 2, names: R-S1's (q1), 134ba29 and fa08727, its (q2), 4c79b6e and bf1a8ea, and de1e4f4, the named stop for a case without beds; A-S3's 01df8e9, A4's stop withheld at a cluster in the engine's last phase; and A-S1's 8db6ec8 (`record_check`, item 1) and 6828210 (`paper_summary.json`) (`git merge-base --is-ancestor`), with 32 commits since 9824c1c that are not merges. 27 files differ from 9824c1c (3 added, 24 changed): 15 under `docs/optimization` (3 of them added, under `progress/`: `B-S1_try4_20261204T0942Z/use_beside_limits.json`, `B-S1_try4_20261204T0942Z_sha256.json` and `B-S2_b-s2_basis_6_sha256.json`); 7 under `sketch2sim/optim`, all changed: `agents/a4_correction.py`, `monitor.py`, `reaction_step.py`, `record_check.py`, `recycle_step.py`, `run_search.py` and `step_defaults.csv`; 5 under `tests/optim`, all changed: `test_a4_correction.py`, `test_reaction_step.py`, `test_record_check.py`, `test_recycle_step.py` and `test_run_search.py` (`git diff --name-status 9824c1c b40eb5d`). It adds no test file, and nothing under `tools` or `tests/paper` changes. `git status` of the run folder before the run: detached at that commit and clean.
- Flags: `-rfEs --no-fold-skipped --tb=line`, without `--basetemp`.
- Read before the run (fetch at 10:28:54 UTC): `sprint/dec7` at 4a03374, with amendment 86 (10:25) as the last, which does not tell the suite runner to stop. 86.3, item 2: of A-S3's 01df8e9, "eight test files are owed to the runner", and of A-S1's 68282106, "its tests are owed to the runner"; this round runs every file under `tests\optim` and `tests\paper`, as each round does, and no file alone. This entry compares with 9824c1c, this runner's last reading, whose entry is below, and with 458b060's entry.
- C-R's marker `logs\notes_C\HYSYS_IN_USE_C-R.md`: absent at 10:28:54 and 10:29:03 UTC, before the start, and at the looks of 10:31 and 10:32 UTC during the run. When the run started, another session's pytest ran on machine C (the command line's own look at 10:29:03 UTC: 4 processes whose name holds python, none whose name holds hysys): process 29000 and its child 29380, both `C:\work\Sketch2Simulation_FYR_fork\.venv\Scripts\python.exe -m pytest tests/optim/test_run_case.py tests/optim/test_status.py tests/optim/test_web_wrapper.py tests/optim/test_endpoint_check.py tests/optim/test_draw_oracle3.py tests/optim/test_run_case_freeze_tag.py -q -p no:cacheprovider -rfEs --basetemp C:/Users/JSP/AppData/Local/Temp/claude/s/631102341928/scratchpad/pt_81`, started at 10:28:32 UTC, 3 seconds after the round on 9824c1c ended; and two `python.exe` (19560 and 25984) whose command line the look did not show, gone at the look of 10:31:40 UTC, when that pytest still ran, with a child that runs `tests\optim\c_r_helpers.py`. This runner did not touch them; by the rule of "Resume", another session's Python process at a round's start is written in the entry and does not hold the round back. (81.2, item 3: C-R's own tests run on machine C "outside the suite runner's round".)
- `tools\bench\cs4_settings\optim_settings.xlsx`: it exists in the run folder, and git tracks it at this commit (checked at 10:28 UTC).
- Start: 2026-12-04 10:29:03 UTC, read from the clock by the command line. End: running; by the last runs (45 to 49 minutes), at about 11:17 UTC.

### 9824c1c (with `-rfEs --no-fold-skipped --tb=line`): 10772 passed, 123 failed, 6 skipped, 6 errors

- Commit: 9824c1c51043f9a6fd02d5fca1b45329b3322986, the night build of Fri 09:37, made at 09:37:39 UTC: the head of `sprint/int-gen-1` from the fetch of 09:39:58 UTC on Fri 4 Dec, after the round on cb9f1fd had ended (at the fetch of 09:21:22 it was still e72795e), to the look of 10:22 UTC, and so at the start; at the look of 10:27 UTC the head was b40eb5d, the night build of 10:23 that 86.3 names. Amendment 84 (09:45) names it: "Made in `C:\work\wt_int_gen` on e72795e, committed at 09:37:39 and pushed at 09:38:01, while the runner's round on cb9f1fd still ran: the runner takes it next. So e72795e gets no round on machine C" (84.2, item 1). It is the cut that 82.5, item 1, sets "at about 09:35, a few minutes before the suite runner's round on cb9f1fd ends, so that the runner takes it at once", made on top of e72795e: "I cut again on top, and the runner takes the newest head" (83.1, item 3). It is twelve merges on cb9f1fd: the five of e72795e, committed 09:12:02 to 09:12:04 UTC (the night build of Fri 09:12; 83.1, item 1), and seven more, committed 09:37:35 to 09:37:39 UTC, of `sprint/dec7` at d80e015 and of `sprint/a-s1-launcher` at 21c29a9, `sprint/a-s2-screening-capex` at 9f32d06, `sprint/b-s1-spec-loop` at 2ef79a6, `sprint/p-s1-paper-tools` at 625c3fa, `sprint/c-r-rehearsal` at f0c3677 and `sprint/r-s1-steps` at 19b5047; their messages begin "Night build of Fri 4 Dec, about 09:37" and say "merge only; no test on machine A while a marker stands; the suites of this build run on machine C". It holds cb9f1fd, this runner's last result, and e72795e, which "gets no round on machine C" (84.2, item 1); with them A-S1's 2de0a96 and B-S2's acbaa5f, which 83.1, item 2, names, and what 84.2, item 2, names beyond e72795e: B-S1's 932f1d9, "the ramp of the purity goal (80.3, item 3), reviewed", R-S1's six commits, "12121a82 to 19b5047", and P-S1's 9aa2a81 (83.4) (`git merge-base --is-ancestor`), with 31 commits since cb9f1fd that are not merges. 35 files differ from cb9f1fd (1 added, 34 changed): 11 under `docs/optimization` (1 of them added: `progress/B-S1_try3_20261204T0743Z/use_beside_limits.json`); 13 under `sketch2sim/optim`, all changed: `agents/basis_agent.py`, `agents/instructions/basis.md`, `reaction_step.py`, `record_check.py`, `recycle_step.py`, `run_search.py`, `step_defaults.csv` and, under `spec_loop/`, `column_step.py`, `defaults.csv`, `free_rounds.py`, `instructions/builder.md`, `stage.py` and `templates.py`; 9 under `tests/optim`, all changed: `test_agents_basis.py`, `test_reaction_step.py`, `test_record_check.py`, `test_recycle_step.py`, `test_run_search.py`, `test_spec_loop_call_limit.py`, `test_spec_loop_column_step.py`, `test_spec_loop_long_order.py` and `test_spec_loop_stage.py`; and `tests/paper/test_audit_no_cs4.py` and `tools/paper/audit_no_cs4.py`, both changed (`git diff --name-status cb9f1fd 9824c1c`). It adds no test file. pytest used its default temp folder, `C:\Users\JSP\AppData\Local\Temp\pytest-of-JSP\pytest-173` as the messages show. `git status` of the run folder: detached at that commit and clean, before and after the run.
- Flags: `-rfEs --no-fold-skipped --tb=line`, without `--basetemp`.
- Read before the run (fetch at 09:39:58 UTC): `sprint/dec7` at d80e015, with amendment 83 (09:13) as the last, which does not tell the suite runner to stop. Of a night build, 82.5, item 3, and 83.1, item 4, say: "It is the build for no HYSYS run until the runner's entry on it is in and an amendment names it." Read during the run (fetch at 09:46 UTC): `sprint/dec7` at 2b4cba4, with amendment 84 (09:45), which does not tell the suite runner to stop and names this build: "It is the build for no HYSYS run until the runner's entry on it is in, my readers have read it and an amendment names it" (84.2, item 4). Read during the run (fetch at 10:10 UTC): `sprint/dec7` at 5bc0965, with amendment 85 (10:02), which does not tell the suite runner to stop: a fifth try of whole cs4 may start from 9824c1c without a further amendment when, among three conditions, "the suite runner's entry on 9824c1c is complete and names no failed and no erring test beyond its entry on da2e270" (85.1, item 2). This entry compares with cb9f1fd, this runner's last reading, whose entry is below; with da2e270, whose entry is further below (85.1, item 2); and with 458b060's entry. At the fetch after the run (10:28 UTC), `sprint/dec7` was at 4a03374, with amendment 86 (10:25): the fifth try of whole cs4 "starts from 9824c1c on the three conditions of 85.1, item 2" (86.2, item 1), and the night build b40eb5d, of which "the runner takes it next" (86.3, item 1).
- C-R's marker `logs\notes_C\HYSYS_IN_USE_C-R.md`: absent at 09:39:57 and 09:40:12 UTC, before the start, at each look during the run (09:42, 09:47, 09:50, 10:00, 10:10, 10:11, 10:12, 10:17, 10:22 and 10:27 UTC), and at 10:28:54 and 10:29:03 UTC, after the run. No Python process and no HYSYS process was running on machine C when the run started (the command line's own look at 09:40:12 UTC: 0 processes whose name holds python or hysys).
- `tools\bench\cs4_settings\optim_settings.xlsx`: it exists in the run folder, and git tracks it at this commit (checked at 09:40 and 09:45 UTC).
- Start: 2026-12-04 09:40:12 UTC. End: 2026-12-04 10:28:29 UTC. Both read from the clock by the command line.
- pytest's last line: `123 failed, 10772 passed, 6 skipped, 257 warnings, 6 errors in 2891.58s (0:48:11)`. Exit code 1. Tests counted: 10907, against 10838 in cb9f1fd: 69 more, as many as the test cases that the changed test files declare beyond cb9f1fd (see "Test files" below); passed rose by 69, and failed, skipped and errors are unchanged. The run shows no xfailed, xpassed or deselected test.
- Against the last result, cb9f1fd (the build for the fourth try of whole cs4 (81.1, item 1); the build before):
  - New failures: none.
  - New errors: none.
  - Gone: none.
  - Changed: none. The 129 are the same tests as in cb9f1fd, with the same status and exception class. One `AssertionError` text differs from cb9f1fd only in the address of an object, which changes from run to run: Q9.
  - So no test fails or errs here that did not fail or err on cb9f1fd.
- Against da2e270 (the build of Fri 06:56 for the third try of whole cs4 (76.1; 77.1), with 123 failed and 6 errors in its entry), the comparison that 85.1, item 2, names:
  - New failures: none.
  - New errors: none.
  - Gone: none.
  - Changed: none. The 129 (123 failed, 6 errors) are the same tests as in da2e270, with the same status and exception class.
  - So no failed and no erring test name stands here beyond those of the entry on da2e270.
- Against 458b060's entry and the two tests of 31.1, item 4 (24.5, item 6; 31.1, item 4). This is this runner's comparison of the lists; it judges nothing and reads no `PARTS.md`.
  - Failed or erring here and not in 458b060's entry: 2 failed tests, the two that 31.1, item 4, names; no error. How each ends: `tests/optim/test_scenario_evidence.py::test_scoped_tray_receipt_replays_the_verified_e1_configuration[C0-0.2]`: `FileNotFoundError: [Errno 2] No such file or directory`, raised at `tempfile.py:255` of Python 3.13; the path it names is 260 characters long and lies under pytest's temp folder, `C:\Users\JSP\AppData\Local\Temp\pytest-of-JSP\pytest-173\`. `[C0-0.3]`: the same error, raised at the same place; its path is 260 characters long, under the same temp folder.
  - In 458b060's entry and neither failed nor erring here: 2, the same two as on efd0b15 to cb9f1fd: `tests/optim/test_agents_basis.py::test_until_the_fold_is_built_each_return_found_stops_by_d0s_name` and `tests/optim/test_run_search.py::test_a_flat_plain_base_end_to_end_through_f1_and_f2[True]`.
- Skipped: 6, the same 6 tests as on cb9f1fd, b9885b6 and da2e270, with the same reasons. Their list follows the list of failed and erring tests, at the end of this entry.
- Test files: this build changes nine test files under `tests/optim` and one under `tests/paper`, and adds none (all ten named under "Commit" above; `git diff --name-status cb9f1fd 9824c1c -- tests`). Read from the diffs' text, they add 67 test functions and remove 3: `test_agents_basis.py` adds 11 and removes 3 (B-S2's acbaa5f); `test_reaction_step.py` adds 19 (R-S1's 12121a8, 33dee6f and 1082ce9; R-S1's 19b5047 changes it with no test added or removed); `test_recycle_step.py` adds 6 (R-S1's 0c76c2b and f5791f0); `test_record_check.py` adds 2 and `test_run_search.py` 8 (both A-S1's 2de0a96); `test_spec_loop_column_step.py` adds 15, `test_spec_loop_long_order.py` 3 and `test_spec_loop_stage.py` 1, and `test_spec_loop_call_limit.py` changes with no test added or removed (all B-S1's 932f1d9); and `tests/paper/test_audit_no_cs4.py` adds 2 (P-S1's 9aa2a81). Counted with their `parametrize` lists, from the files' text at both commits (by the same script of this runner's, which parses the text and imports nothing), they declare 69 test cases more than at cb9f1fd: 21 more in `test_reaction_step.py`, where two tests take their cases from the keys of `CASES` and of `SEARCH_END`, and in each of the two the key "a budget of one, raised to three" is added and the key "the bracket on the budget's one trial, in the band" becomes "the bracket on the budget's last trial, in the band"; 18 more in `test_spec_loop_column_step.py` (one added test takes four cases, the values of its list `value`); and in each of the others as many as its count of test functions changed by. Two tests of `test_run_search.py` take their cases from `rs.ARMS`, which the script does not count; that tuple, `("engine", "random", "lhs")` in `sketch2sim/optim/run_search.py`, is the same at both commits. The count rose by 69. No test of these ten files failed, erred or was skipped, here or in cb9f1fd, and no removed test is in a list of cb9f1fd. With no test new, gone or changed against cb9f1fd, and failed, skipped and errors unchanged, every added test passed; pytest's `-q` prints no names of passed tests, so this entry does not name them. This runner ran no file alone.
- Where they are. All 129 failed and erring tests (123 failed, 6 errors) are in `tests\optim`; none is in `tests\paper`. Of the 6 skipped, 5 are in `tests\optim` and 1 in `tests\paper`.

| File | cb9f1fd: failed | cb9f1fd: errors | 9824c1c: failed | 9824c1c: errors |
|---|---|---|---|---|
| tests/optim/test_capex_gap_reporting.py | 5 | 6 | 5 | 6 |
| tests/optim/test_m2_deferred_run3.py | 3 |  | 3 |  |
| tests/optim/test_m2_first_e1_attempt3.py | 1 |  | 1 |  |
| tests/optim/test_m2_first_e1_attestation.py | 5 |  | 5 |  |
| tests/optim/test_m2_first_e1_driver.py | 7 |  | 7 |  |
| tests/optim/test_m2_run6_evidence.py | 8 |  | 8 |  |
| tests/optim/test_nominal_report.py | 37 |  | 37 |  |
| tests/optim/test_pareto_run.py | 17 |  | 17 |  |
| tests/optim/test_scenario_evidence.py | 10 |  | 10 |  |
| tests/optim/test_scenario_run.py | 30 |  | 30 |  |
| Total | 123 | 6 | 123 | 6 |

- The exception at the end: `FileNotFoundError` 102 (96 failed, 6 errors); `AssertionError` 15; `sketch2sim.optim.m2_invocation.MissingSource` 12. The `FileNotFoundError` codes:
  - WinError 3: 94 (the paths named are 266 to 570 characters long; one message names no path);
  - Errno 2: 6 (four paths of 260 characters, two of 262);
  - WinError 206: 2 (252 characters).
- 105 of the 129 end in a `FileNotFoundError` or in an `AssertionError` that quotes WinError 3: the same 105 tests as on cb9f1fd, b9885b6, da2e270, 6da4cf3, b7c9242, 1552ec5, 0e9d433, edd73ed, d9b1d79, b8e6c0f, 2ee713c, 8503fe8, 9c49c86, 3fc8dc1, 11c0149 and 325d136. 104 of them name a path of 252 to 570 characters; one names no path (`tests/optim/test_m2_run6_evidence.py::test_verified_host_declarations_do_not_import_historical_science_into_m2`, WinError 3 at `sketch2sim\optim\m2_invocation.py:76`).
- The `AssertionError` texts. They are numbered within this entry, cut at the first 200 characters and taken from the E lines of the final exception; `\n` stands for a line break.

```text
Q1 (4: 1 failed at tests\optim\test_m2_first_e1_attestation.py:451, 1 failed at tests\optim\test_m2_first_e1_attestation.py:610, 1 failed at tests\optim\test_m2_first_e1_attestation.py:633, 1 failed at tests\optim\test_m2_first_e1_attestation.py:696): AssertionError: first-e1: Run 6 historical acceptance is retained; unqualified M2 planning source: sketch2sim/optim/completion_exec.py
Q2 (3: 3 failed at tests\optim\test_m2_deferred_run3.py:231): AssertionError: Traceback (most recent call last):\n  File "C:\work\wt_c_suites_run\tests\optim\test_m2_deferred_run3.py", line 15, in <module>\n    import pytest\nModuleNotFoundError: No module named
Q3 (2: 1 failed at tests\optim\test_m2_run6_evidence.py:678, 1 failed at tests\optim\test_m2_run6_evidence.py:694): AssertionError: Regex pattern did not match.\nExpected regex: 'unqualified M2 planning source: sketch2sim/optim/spec_manifest.py'\nActual message: 'Run 6 historical acceptance is retained; unqualified
Q4 (1: 1 failed at tests\optim\test_m2_first_e1_attestation.py:549): AssertionError: assert 'fresh paid evaluation on an empty ledger' in 'first-e1: Run 6 historical acceptance is retained; unqualified M2 planning source: sketch2sim/optim/completion_exec.py\n'\n+  wher
Q5 (1: 1 failed at tests\optim\test_m2_run4_evidence.py:1061): AssertionError: assert 'D15 accepted-base identity' in 'first-e1: Run 6 historical acceptance is retained; unqualified M2 planning source: sketch2sim/optim/completion_exec.py\n'\n+  where 'first-e1: R
Q6 (1: 1 failed at tests\optim\test_scenario_run.py:402): AssertionError: Regex pattern did not match.\nExpected regex: 'fixture interruption'\nActual message: "[WinError 3] 系统找不到指定的路径。: 'C:\\\\Users\\\\JSP\\\\AppData\\\\Local\\\\Temp\\\\pytest-of-JSP\\\\pyt
Q7 (1: 1 failed at tests\optim\test_scenario_run.py:724): AssertionError: Regex pattern did not match.\nExpected regex: 'did not return'\nActual message: "[WinError 3] 系统找不到指定的路径。: 'C:\\\\Users\\\\JSP\\\\AppData\\\\Local\\\\Temp\\\\pytest-of-JSP\\\\pytest-17
Q8 (1: 1 failed at tests\optim\test_scenario_run.py:829): AssertionError: Regex pattern did not match.\nExpected regex: 'completion time'\nActual message: "[WinError 3] 系统找不到指定的路径。: 'C:\\\\Users\\\\JSP\\\\AppData\\\\Local\\\\Temp\\\\pytest-of-JSP\\\\pytest-1
Q9 (1: 1 failed at tests\optim\test_scenario_run.py:867): assert False\n+  where False = wait(timeout=15)\n+    where wait = <threading.Event at 0x270f28d1430: unset>.wait
```

- Every failed test and every error, by its full name, with its exception and the quote of an `AssertionError`. "new" marks a test that did not fail or err in cb9f1fd; no line here has it. "not in 458b060's entry" marks a test that 458b060's entry does not hold, with the amendment that names it.

```text
FAILED tests/optim/test_capex_gap_reporting.py::test_f2_and_w9_identify_the_same_search_register_and_replay_it | FileNotFoundError (WinError 3; path length 486)
FAILED tests/optim/test_capex_gap_reporting.py::test_later_gap_in_an_unpinned_run_root_cannot_establish_search_evidence | FileNotFoundError (WinError 3; path length 518)
FAILED tests/optim/test_capex_gap_reporting.py::test_legacy_no_gap_still_reports_and_refuses_a_later_addition | FileNotFoundError (WinError 3; path length 486)
FAILED tests/optim/test_capex_gap_reporting.py::test_legacy_w9_replays_a_sealed_assessment_after_a_later_gap | FileNotFoundError (WinError 3; path length 266)
FAILED tests/optim/test_capex_gap_reporting.py::test_a_gap_present_at_the_original_search_survives_w9_only_recovery | FileNotFoundError (WinError 3; path length 266)
FAILED tests/optim/test_m2_deferred_run3.py::test_fresh_process_import_boundary[first-e1] | AssertionError [Q2]
FAILED tests/optim/test_m2_deferred_run3.py::test_fresh_process_import_boundary[verify-first] | AssertionError [Q2]
FAILED tests/optim/test_m2_deferred_run3.py::test_fresh_process_import_boundary[producer-first] | AssertionError [Q2]
FAILED tests/optim/test_m2_first_e1_attempt3.py::test_third_science_and_m2_spend_the_same_c0_point_only_once | sketch2sim.optim.m2_invocation.MissingSource
FAILED tests/optim/test_m2_first_e1_attestation.py::test_public_one_paid_first_only_and_cross_study_import_and_repeat_refused | AssertionError [Q1]
FAILED tests/optim/test_m2_first_e1_attestation.py::test_ledger_inserted_after_preflight_is_rejected_under_its_lease | AssertionError [Q4]
FAILED tests/optim/test_m2_first_e1_attestation.py::test_unrelated_input_name_preserves_ordinary_run6_public_evaluation | AssertionError [Q1]
FAILED tests/optim/test_m2_first_e1_attestation.py::test_paid_comparison_uses_freshly_audited_readings | AssertionError [Q1]
FAILED tests/optim/test_m2_first_e1_attestation.py::test_ordinary_c0_writer_cannot_enter_during_paid_evaluation_or_terminal_accounting | AssertionError [Q1]
FAILED tests/optim/test_m2_first_e1_driver.py::test_first_e1_public_owner_pays_once_and_separate_terminal_can_only_read | sketch2sim.optim.m2_invocation.MissingSource
FAILED tests/optim/test_m2_first_e1_driver.py::test_stale_or_foreign_context_and_tampered_producer_do_not_reach_a_session | sketch2sim.optim.m2_invocation.MissingSource
FAILED tests/optim/test_m2_first_e1_driver.py::test_fixed_structure_refusal_keeps_no_paid_call | sketch2sim.optim.m2_invocation.MissingSource
FAILED tests/optim/test_m2_first_e1_driver.py::test_recovery_cap_evidence_identifies_the_observed_reset_event | sketch2sim.optim.m2_invocation.MissingSource
FAILED tests/optim/test_m2_first_e1_driver.py::test_session_must_be_the_registered_object_before_open_or_spend | sketch2sim.optim.m2_invocation.MissingSource
FAILED tests/optim/test_m2_first_e1_driver.py::test_similar_material_objects_cannot_replace_the_single_authorized_grant | sketch2sim.optim.m2_invocation.MissingSource
FAILED tests/optim/test_m2_first_e1_driver.py::test_measured_heater_duty_difference_preserves_the_negative_paid_row | sketch2sim.optim.m2_invocation.MissingSource
FAILED tests/optim/test_m2_run6_evidence.py::test_only_producer_base_and_registered_inputs_can_supply_the_study | sketch2sim.optim.m2_invocation.MissingSource
FAILED tests/optim/test_m2_run6_evidence.py::test_two_public_standin_purposes_preserve_d15_and_paid_accounting | AssertionError [Q5]
FAILED tests/optim/test_m2_run6_evidence.py::test_verified_host_declarations_do_not_import_historical_science_into_m2 | FileNotFoundError (WinError 3)
FAILED tests/optim/test_m2_run6_evidence.py::test_historical_verdict_is_independent_of_downstream_plan_compatibility | sketch2sim.optim.m2_invocation.MissingSource
FAILED tests/optim/test_m2_run6_evidence.py::test_exact_run6_planner_editions[old-catalogue-old-capex-first_e1] | sketch2sim.optim.m2_invocation.MissingSource
FAILED tests/optim/test_m2_run6_evidence.py::test_exact_run6_planner_editions[study-catalogue-study-capex-first_e1] | sketch2sim.optim.m2_invocation.MissingSource
FAILED tests/optim/test_m2_run6_evidence.py::test_changed_run6_planner_source_prevents_reconstruction[e1_wrong_source] | AssertionError [Q3]
FAILED tests/optim/test_m2_run6_evidence.py::test_a_later_unqualified_source_keeps_its_historical_verdict | AssertionError [Q3]
FAILED tests/optim/test_nominal_report.py::test_f1_to_f2_finished_report_with_measured_pairs[0] | FileNotFoundError (WinError 3; path length 486)
FAILED tests/optim/test_nominal_report.py::test_f1_to_f2_finished_report_with_measured_pairs[1] | FileNotFoundError (WinError 3; path length 486)
FAILED tests/optim/test_nominal_report.py::test_f1_to_f2_finished_report_with_measured_pairs[2] | FileNotFoundError (WinError 3; path length 486)
FAILED tests/optim/test_nominal_report.py::test_pre_phase_one_no_reference | FileNotFoundError (WinError 3; path length 486)
FAILED tests/optim/test_nominal_report.py::test_stale_f1_delivery_or_changed_ledger_cannot_replace_report | FileNotFoundError (WinError 3; path length 486)
FAILED tests/optim/test_nominal_report.py::test_report_only_finance_rerender_costs_no_solve_or_change_to_f1 | FileNotFoundError (WinError 3; path length 486)
FAILED tests/optim/test_nominal_report.py::test_foreign_cold_metrics_cannot_be_rendered_with_true_index | FileNotFoundError (WinError 3; path length 486)
FAILED tests/optim/test_nominal_report.py::test_w9_matrix_is_content_addressed_and_weight_rerender_preserves_it | FileNotFoundError (WinError 3; path length 486)
FAILED tests/optim/test_nominal_report.py::test_aggregate_only_historical_report_uses_f1_producing_identity | FileNotFoundError (WinError 3; path length 486)
FAILED tests/optim/test_nominal_report.py::test_reopened_terminal_with_no_new_rows_cannot_publish_a_finished_report | FileNotFoundError (WinError 3; path length 486)
FAILED tests/optim/test_nominal_report.py::test_external_candidate_attempt_and_selection_retrievable_from_published_receipt | FileNotFoundError (WinError 206; path length 252)
FAILED tests/optim/test_nominal_report.py::test_unknown_verified_emission_breakdown_remains_unknown_in_published_report | FileNotFoundError (WinError 3; path length 486)
FAILED tests/optim/test_nominal_report.py::test_unresolved_fronts_retain_the_actual_e3_pair_evidence[insufficient_calibration] | FileNotFoundError (WinError 3; path length 486)
FAILED tests/optim/test_nominal_report.py::test_unresolved_fronts_retain_the_actual_e3_pair_evidence[estimator_sensitive] | FileNotFoundError (WinError 3; path length 486)
FAILED tests/optim/test_nominal_report.py::test_unresolved_fronts_retain_the_actual_e3_pair_evidence[incomplete_evidence] | FileNotFoundError (WinError 3; path length 486)
FAILED tests/optim/test_nominal_report.py::test_report_status_distinguishes_an_old_intact_bundle_from_new_front_and_retry | FileNotFoundError (WinError 3; path length 486)
FAILED tests/optim/test_nominal_report.py::test_bound_prior_sources_survive_a_later_base_and_reject_unrelated_current_inputs | FileNotFoundError (WinError 3; path length 486)
FAILED tests/optim/test_nominal_report.py::test_direct_historical_source_bytes_require_independent_producing_pins | FileNotFoundError (WinError 3; path length 486)
FAILED tests/optim/test_nominal_report.py::test_rendered_native_conventions_from_a_real_f1_front_and_stored_w9_attempts[-2.5-True] | FileNotFoundError (Errno 2; path length 260)
FAILED tests/optim/test_nominal_report.py::test_rendered_native_conventions_from_a_real_f1_front_and_stored_w9_attempts[200.0-False] | FileNotFoundError (Errno 2; path length 260)
FAILED tests/optim/test_nominal_report.py::test_recheck_only_relevant_c0_claims_at_the_report_commit[producer_base_key] | FileNotFoundError (WinError 3; path length 486)
FAILED tests/optim/test_nominal_report.py::test_recheck_only_relevant_c0_claims_at_the_report_commit[selected_snapshot] | FileNotFoundError (WinError 3; path length 486)
FAILED tests/optim/test_nominal_report.py::test_recheck_only_relevant_c0_claims_at_the_report_commit[unrelated_invocation] | FileNotFoundError (WinError 3; path length 486)
FAILED tests/optim/test_nominal_report.py::test_c0_can_replace_its_manifest_while_f2_reads_the_open_generation | FileNotFoundError (WinError 3; path length 486)
FAILED tests/optim/test_nominal_report.py::test_archived_legacy_sources_remain_available_on_a_frozen_weight_only_presentation | FileNotFoundError (WinError 3; path length 486)
FAILED tests/optim/test_nominal_report.py::test_report_status_rechecks_original_case_with_intact_delivered_copies[replaced] | FileNotFoundError (WinError 3; path length 486)
FAILED tests/optim/test_nominal_report.py::test_report_status_rechecks_original_case_with_intact_delivered_copies[missing] | FileNotFoundError (WinError 3; path length 486)
FAILED tests/optim/test_nominal_report.py::test_report_status_rechecks_original_case_with_intact_delivered_copies[earlier_receipt] | FileNotFoundError (WinError 3; path length 486)
FAILED tests/optim/test_nominal_report.py::test_actual_report_names_weight_convention_and_arithmetic_coverage | FileNotFoundError (WinError 3; path length 486)
FAILED tests/optim/test_nominal_report.py::test_regular_report_lists_every_linear_only_subject_and_affected_objective | FileNotFoundError (WinError 3; path length 486)
FAILED tests/optim/test_nominal_report.py::test_cold_negative_slack_keeps_its_sign_and_units_at_zero_official_width | FileNotFoundError (WinError 3; path length 486)
FAILED tests/optim/test_nominal_report.py::test_report_and_basis_show_the_estimate_bound_to_the_stored_study | FileNotFoundError (WinError 3; path length 486)
FAILED tests/optim/test_nominal_report.py::test_reactor_shell_pair_survives_missing_plant_capex_and_no_front[representative] | FileNotFoundError (WinError 3; path length 500)
FAILED tests/optim/test_nominal_report.py::test_reactor_shell_pair_survives_missing_plant_capex_and_no_front[historical] | FileNotFoundError (WinError 3; path length 500)
FAILED tests/optim/test_nominal_report.py::test_reactor_shell_pair_survives_missing_plant_capex_and_no_front[gap_source] | FileNotFoundError (WinError 3; path length 500)
FAILED tests/optim/test_nominal_report.py::test_reactor_shell_pair_survives_missing_plant_capex_and_no_front[wrong_ratio] | FileNotFoundError (WinError 3; path length 500)
FAILED tests/optim/test_nominal_report.py::test_reactor_shell_pair_survives_missing_plant_capex_and_no_front[hydraulic_source] | FileNotFoundError (WinError 3; path length 500)
FAILED tests/optim/test_pareto_run.py::test_finish_and_repeat_stopped_e3[0] | FileNotFoundError (WinError 3; path length 496)
FAILED tests/optim/test_pareto_run.py::test_finish_and_repeat_stopped_e3[1] | FileNotFoundError (WinError 3; path length 496)
FAILED tests/optim/test_pareto_run.py::test_finish_and_repeat_stopped_e3[2] | FileNotFoundError (WinError 3; path length 496)
FAILED tests/optim/test_pareto_run.py::test_cli_reports_the_estimate_used_by_f2[None] | FileNotFoundError (WinError 3; path length 496)
FAILED tests/optim/test_pareto_run.py::test_cli_reports_the_estimate_used_by_f2[verified] | FileNotFoundError (WinError 3; path length 496)
FAILED tests/optim/test_pareto_run.py::test_cli_reports_the_estimate_used_by_f2[research] | FileNotFoundError (WinError 3; path length 496)
FAILED tests/optim/test_pareto_run.py::test_early_budget_and_reopened_search_are_distinct | FileNotFoundError (WinError 3; path length 496)
FAILED tests/optim/test_pareto_run.py::test_weight_only_cli_uses_named_c0_snapshot_for_legacy_record | FileNotFoundError (WinError 3; path length 496)
FAILED tests/optim/test_pareto_run.py::test_missing_f2_source_retains_verified_f1_and_retries | FileNotFoundError (WinError 3; path length 496)
FAILED tests/optim/test_pareto_run.py::test_reads_d12_edits_from_the_producing_base_only | FileNotFoundError (WinError 3; path length 496)
FAILED tests/optim/test_pareto_run.py::test_interrupted_f2_report_can_be_retried_from_the_same_costed_ledger | FileNotFoundError (WinError 3; path length 496)
FAILED tests/optim/test_pareto_run.py::test_concurrent_c0_registration_and_paid_completion_survive | FileNotFoundError (WinError 3; path length 496)
FAILED tests/optim/test_pareto_run.py::test_newer_root_basis_cannot_replace_historical_case[True-True] | FileNotFoundError (WinError 3; path length 496)
FAILED tests/optim/test_pareto_run.py::test_interrupted_weight_rerender_identifies_old_report_and_realigns | FileNotFoundError (WinError 3; path length 496)
FAILED tests/optim/test_pareto_run.py::test_first_historical_report_uses_checked_m2_source_paths | FileNotFoundError (WinError 3; path length 496)
FAILED tests/optim/test_pareto_run.py::test_old_report_keeps_its_front_identity_when_source_archive_is_unavailable | FileNotFoundError (WinError 3; path length 496)
FAILED tests/optim/test_pareto_run.py::test_d12_stage_count_uses_the_declared_typed_column_member | FileNotFoundError (WinError 3; path length 496)
FAILED tests/optim/test_scenario_evidence.py::test_receipt_pins_matrix_and_reloads_without_new_assessment | FileNotFoundError (WinError 3; path length 546)
FAILED tests/optim/test_scenario_evidence.py::test_distinct_source_and_target_receipt_survives_replacement | FileNotFoundError (WinError 3; path length 566)
FAILED tests/optim/test_scenario_evidence.py::test_all_three_tolerances_change_observed_feasibility_and_report_choices | FileNotFoundError (WinError 3; path length 564)
FAILED tests/optim/test_scenario_evidence.py::test_previous_native_receipt_is_retrievable_without_inheriting_old_acceptance | FileNotFoundError (WinError 3; path length 566)
FAILED tests/optim/test_scenario_evidence.py::test_qualified_study_keeps_its_original_bytes_through_portable_w9_receipt | FileNotFoundError (WinError 3; path length 570)
FAILED tests/optim/test_scenario_evidence.py::test_scoped_tray_receipt_replays_the_verified_e1_configuration[C0-0.2] | FileNotFoundError (Errno 2; path length 260) | not in 458b060's entry; named in 31.1, item 4
FAILED tests/optim/test_scenario_evidence.py::test_scoped_tray_receipt_replays_the_verified_e1_configuration[C0-0.3] | FileNotFoundError (Errno 2; path length 260) | not in 458b060's entry; named in 31.1, item 4
FAILED tests/optim/test_scenario_evidence.py::test_genuine_lost_cold_save_reports_only_its_ledger_subtotal_through_f2 | FileNotFoundError (WinError 3; path length 518)
FAILED tests/optim/test_scenario_evidence.py::test_received_legacy_time_binds_original_pre_run_code_and_ledger[567b0d5feb8dc8adca0cbb40ed920888e5f6ad1a663f281afb2d5a375b7ae637-0.4-e1_candidate-True] | FileNotFoundError (Errno 2; path length 262)
FAILED tests/optim/test_scenario_evidence.py::test_received_legacy_time_binds_original_pre_run_code_and_ledger[d9b81af864a84f755e9ea381429b651daef2faf0b21241f0310b3c1b2eb75cf9-0.4-e1_candidate-True] | FileNotFoundError (Errno 2; path length 262)
FAILED tests/optim/test_scenario_run.py::test_recost_from_reported_case_then_reuse_without_another_calculation | FileNotFoundError (WinError 3; path length 266)
FAILED tests/optim/test_scenario_run.py::test_unfunded_e2_is_deferred_without_new_attempt_or_solve[absent] | FileNotFoundError (WinError 3; path length 266)
FAILED tests/optim/test_scenario_run.py::test_unfunded_e2_is_deferred_without_new_attempt_or_solve[reserved] | FileNotFoundError (WinError 3; path length 266)
FAILED tests/optim/test_scenario_run.py::test_unfunded_e2_is_deferred_without_new_attempt_or_solve[wrong_readiness] | FileNotFoundError (WinError 3; path length 266)
FAILED tests/optim/test_scenario_run.py::test_unfunded_e2_is_deferred_without_new_attempt_or_solve[stop] | FileNotFoundError (WinError 3; path length 266)
FAILED tests/optim/test_scenario_run.py::test_altered_or_wrong_case_packet_cannot_supply_a_stage_result | FileNotFoundError (WinError 3; path length 498)
FAILED tests/optim/test_scenario_run.py::test_normal_native_import_and_persistent_consumer_without_a_native_allowance | FileNotFoundError (WinError 3; path length 266)
FAILED tests/optim/test_scenario_run.py::test_conflicting_attempt_and_foreign_or_unknown_request_preserve_history | FileNotFoundError (WinError 3; path length 266)
FAILED tests/optim/test_scenario_run.py::test_all_missing_stage_data_are_visible_and_changed_generation_refuses | FileNotFoundError (WinError 3; path length 498)
FAILED tests/optim/test_scenario_run.py::test_old_front_refuses_a_newly_installed_presentation | FileNotFoundError (WinError 3; path length 266)
FAILED tests/optim/test_scenario_run.py::test_recover_interrupted_import_and_keep_first_observation | AssertionError [Q6]
FAILED tests/optim/test_scenario_run.py::test_elapsed_work_can_spend_the_reserved_interval_before_recost | FileNotFoundError (WinError 3; path length 266)
FAILED tests/optim/test_scenario_run.py::test_subject_from_other_case_and_substituted_economics_are_not_reused | FileNotFoundError (WinError 3; path length 266)
FAILED tests/optim/test_scenario_run.py::test_time_release_covers_all_unassessed_tied_candidates | FileNotFoundError (WinError 3; path length 266)
FAILED tests/optim/test_scenario_run.py::test_busy_source_and_replaced_relevant_register_cannot_publish | FileNotFoundError (WinError 3; path length 266)
FAILED tests/optim/test_scenario_run.py::test_empty_verified_cohort_costs_nothing | FileNotFoundError (WinError 3; path length 498)
FAILED tests/optim/test_scenario_run.py::test_an_authenticated_read_of_the_wrong_stage_count_cannot_be_admitted | FileNotFoundError (WinError 3; path length 266)
FAILED tests/optim/test_scenario_run.py::test_matching_numerics_cannot_admit_a_substituted_first_economic_plan | FileNotFoundError (WinError 3; path length 266)
FAILED tests/optim/test_scenario_run.py::test_scoped_e2_reuse_needs_no_design_basis_or_second_assessment | FileNotFoundError (WinError 3; path length 266)
FAILED tests/optim/test_scenario_run.py::test_unproved_historical_register_keeps_a_missing_source_record | FileNotFoundError (WinError 3; path length 498)
FAILED tests/optim/test_scenario_run.py::test_native_packet_cannot_become_two_measurements_and_distinct_run_is_retained | FileNotFoundError (WinError 3; path length 266)
FAILED tests/optim/test_scenario_run.py::test_interrupted_e2_has_item_time_and_only_unfinished_cost_on_retry | AssertionError [Q7]
FAILED tests/optim/test_scenario_run.py::test_pinned_packet_restoration_and_private_snapshot_survive_external_disappearance | FileNotFoundError (WinError 3; path length 266)
FAILED tests/optim/test_scenario_run.py::test_last_physical_recheck_preserves_sealed_attempt_after_replacement | FileNotFoundError (WinError 3; path length 266)
FAILED tests/optim/test_scenario_run.py::test_sealed_e2_with_interrupted_timing_keeps_its_charge_and_unknown_duration | AssertionError [Q8]
FAILED tests/optim/test_scenario_run.py::test_overlapping_native_import_retries_one_measured_source | AssertionError [Q9]
FAILED tests/optim/test_scenario_run.py::test_f2_and_offline_reuse_keep_an_unproven_old_e2_attempt_unassessed | FileNotFoundError (WinError 206; path length 252)
FAILED tests/optim/test_scenario_run.py::test_real_observer_through_phase_one_f1_native_inventory_w9_and_f2 | FileNotFoundError (WinError 3; path length 518)
FAILED tests/optim/test_scenario_run.py::test_dispatcher_reconstructs_full_study_binding_from_signed_tray_control | FileNotFoundError (WinError 3; path length 276)
FAILED tests/optim/test_scenario_run.py::test_full_study_register_dispatches_only_the_free_condenser_comparison | FileNotFoundError (WinError 3; path length 498)
ERROR tests/optim/test_capex_gap_reporting.py::test_w9_and_first_f2_refuse_c0_reassignment_after_a_proven_scope[same-bytes-another-path] | FileNotFoundError (WinError 3; path length 266)
ERROR tests/optim/test_capex_gap_reporting.py::test_w9_and_first_f2_refuse_c0_reassignment_after_a_proven_scope[different-bytes-and-path] | FileNotFoundError (WinError 3; path length 266)
ERROR tests/optim/test_capex_gap_reporting.py::test_first_f2_and_w9_read_relocated_w9_register_under_its_original_identity[all] | FileNotFoundError (WinError 3; path length 266)
ERROR tests/optim/test_capex_gap_reporting.py::test_first_f2_and_w9_read_relocated_w9_register_under_its_original_identity[digest] | FileNotFoundError (WinError 3; path length 266)
ERROR tests/optim/test_capex_gap_reporting.py::test_first_f2_and_w9_read_relocated_w9_register_under_its_original_identity[neither] | FileNotFoundError (WinError 3; path length 266)
ERROR tests/optim/test_capex_gap_reporting.py::test_unrelated_w9_scope_does_not_supply_register_evidence | FileNotFoundError (WinError 3; path length 266)
```

- The skipped tests (29.1, item 4; 31.1, item 7), as pytest 9.2.0 prints them with `-rs --no-fold-skipped`: one line per test, its full name, then ` - ` and its reason, which pytest begins with `Skipped: `.

```text
SKIPPED tests/optim/test_full_study_store_regression_receipt.py::test_historical_science_is_preserved_and_the_one_use_account_stays_ineligible - Skipped: archived first-E1 receipt is absent from this checkout
SKIPPED tests/optim/test_nominal_report.py::test_local_renderer_brushes_linked_subjects_and_resets - Skipped: the optional Node CLI is needed to exercise the client-side brushes
SKIPPED tests/optim/test_nominal_report.py::test_reactor_shell_pair_survives_missing_plant_capex_and_no_front[qualified_staging] - Skipped: additional integration case requires the locally staged qualification register
SKIPPED tests/optim/test_screening_engine.py::test_the_chain_engine_equals_the_bench_engine_on_the_stored_bench_point - Skipped: the stored bench point (row S1 and run 6's base folder) is not on this machine
SKIPPED tests/optim/test_spec_loop_command.py::test_agents_on_without_the_harness_is_refused_before_any_stage - Skipped: B-S2's harness is on this tree (an integrated tree): the refusal it tests cannot happen here (amendment 12, 12.3, B-S1, item 7)
SKIPPED tests/paper/test_pack_run.py::test_a_link_inside_the_folder_is_refused - Skipped: this machine does not let the test make a symbolic link
```

### cb9f1fd (with `-rfEs --no-fold-skipped --tb=line`): 10703 passed, 123 failed, 6 skipped, 6 errors

- Commit: cb9f1fdc8ccbc85218d3c7e17d929bf050e9988b, the night build of Fri 08:35, made at 08:35:54 UTC: the head of `sprint/int-gen-1` from the look of 08:40 UTC on Fri 4 Dec (at the look of 08:35 it was still b9885b6) to the look of 09:10 UTC, and so at the fetch of 08:50 UTC before the start; at the look of 09:20 UTC the head was e72795e (83.1), and at the fetch of 09:39 UTC 9824c1c, the night build of 09:37. Amendment 81 (08:42) names it: "It is cb9f1fd", the build for the fourth try of whole cs4 (81.1, item 1), a night build: "The suite runner on machine C takes it when its round on b9885b6 has ended" (81.1, item 2). It is six merges on b9885b6, committed 08:35:49 to 08:35:54 UTC, of `sprint/dec7` at 8a8de7a and of `sprint/a-s1-launcher` at 19d01c8, `sprint/b-s1-spec-loop` at 8f09e10, `sprint/b-s2-agents` at 73f41aa, `sprint/c-r-rehearsal` at b56b436 and `sprint/r-s1-steps` at 9e260a5; their messages begin "Night build of Fri 4 Dec, about 08:35" and say "merge only; no test on machine A while a marker stands; the suites of this build run on machine C". It holds b9885b6, this runner's last result; R-S1's 9e260a5, which 80.4, item 1, names, with R-S1's reverts of 70728b5 and 5e60483 (651ca51 and 0d70919; 79.2, item 2); and B-S1's 48735c9 and bbe4423, whose messages name 80.3, items 1 and 2 (`git merge-base --is-ancestor`), with 23 commits since b9885b6 that are not merges. 26 files differ from b9885b6 (4 added, 22 changed): 12 under `docs/optimization` (3 of them added, under `progress/`: the lists of SHA-256 values `B-S1_try3_20261204T0743Z_sha256.json` and `B-S2_b-s2_basis_5_sha256.json`, and `B-S1_ng4_20261204T0743Z/spec_loop_log.jsonl`); 5 under `sketch2sim/optim`, all changed: `reaction_step.py` and, under `spec_loop/`, `column_step.py`, `free_rounds.py`, `instructions/builder.md` and `stage.py`; 9 under `tests/optim`: `test_reaction_step.py`, `test_run_case.py`, `test_spec_loop_bottom_start.py`, `test_spec_loop_column_step.py`, `test_spec_loop_free_rounds.py`, `test_spec_loop_general_case.py`, `test_spec_loop_long_order.py`, `test_spec_loop_stage.py` and the added `test_run_case_freeze_tag.py` (`git diff --name-status b9885b6 cb9f1fd`). It adds one test file, and nothing under `tools` or `tests/paper` changes. pytest used its default temp folder, `C:\Users\JSP\AppData\Local\Temp\pytest-of-JSP\pytest-172` as the messages show. `git status` of the run folder: detached at that commit and clean, before and after the run.
- Flags: `-rfEs --no-fold-skipped --tb=line`, without `--basetemp`.
- Read before the run (fetch at 08:50 UTC): `sprint/dec7` at e63bfcb, with amendment 81 (08:42), which does not tell the suite runner to stop. 81.1, item 4: B-S1 starts the fourth try without a further amendment when "(i) the suite runner's entry on cb9f1fd (`SUITES_C.md` on `sprint/c-suites`) is complete and holds no failed and no erring test name beyond those of its entry on da2e270 (123 failed, 6 errors there): either the entry says so against da2e270 itself, or it says so against b9885b6 and the entry on b9885b6 says so against da2e270", and (ii) no later amendment holds it. This entry compares with b9885b6, this runner's last reading, whose entry is below; with da2e270, whose entry is below that one (81.1, item 4); and with 458b060's entry. At the fetch after the run (09:39 UTC), `sprint/dec7` was at d80e015, with amendment 82 (08:54): "No blocker" in this build (82.1, item 1), "The try starts as 81.1, item 4, says.", and the next night build is cut so that this runner takes it at once (82.5, item 1); and amendment 83 (09:13): the night build e72795e, which this runner takes after this round, or the newest head (83.1, items 1 and 3).
- C-R's marker `logs\notes_C\HYSYS_IN_USE_C-R.md`: absent at the look of 08:45 UTC and at 08:50:18, 08:50:23 and 08:50:47 UTC, before the start, at each look during the run, every 10 minutes from 09:00 to 09:20 UTC, and at 09:39:57 UTC, after the run. Another session's pytest ran on machine C from 08:50:22 UTC (`python.exe -m pytest tests/optim/test_run_case_freeze_tag.py -q -p no:cacheprovider -rfEs`, with a `--basetemp` of its own); this runner did not touch it and waited for its end: at 08:50:44 UTC no Python process ran pytest and no HYSYS process ran (looks every 10 seconds). No Python process and no HYSYS process was running on machine C when the run started (process list with command lines, read at 08:50:47 UTC, before the start).
- `tools\bench\cs4_settings\optim_settings.xlsx`: it exists in the run folder, and git tracks it at this commit (checked at 08:50 UTC).
- Start: 2026-12-04 08:50:53 UTC. End: 2026-12-04 09:39:35 UTC. Both read from the clock by the command line.
- pytest's last line: `123 failed, 10703 passed, 6 skipped, 257 warnings, 6 errors in 2916.76s (0:48:36)`. Exit code 1. Tests counted: 10838, against 10822 in b9885b6: 16 more, as many as the test cases that the changed test files declare beyond b9885b6 (see "Test files" below); passed rose by 16, and failed, skipped and errors are unchanged. The run shows no xfailed, xpassed or deselected test.
- Against the last result, b9885b6 (the night build of Fri 07:43 (78.2), "the build for no HYSYS run" (78.2, item 2; 79.6, item 1); the build before):
  - New failures: none.
  - New errors: none.
  - Gone: none.
  - Changed: none. The 129 are the same tests as in b9885b6, with the same status and exception class. One `AssertionError` text differs from b9885b6 only in the address of an object, which changes from run to run: Q9.
  - So no test fails or errs here that did not fail or err on b9885b6.
- Against da2e270 (the build of Fri 06:56 for the third try of whole cs4 (76.1; 77.1), with 123 failed and 6 errors in its entry), the comparison that 81.1, item 4 (i), names:
  - New failures: none.
  - New errors: none.
  - Gone: none.
  - Changed: none. The 129 (123 failed, 6 errors) are the same tests as in da2e270, with the same status and exception class.
  - So no failed and no erring test name stands here beyond those of the entry on da2e270.
- Against 458b060's entry and the two tests of 31.1, item 4 (24.5, item 6; 31.1, item 4). This is this runner's comparison of the lists; it judges nothing and reads no `PARTS.md`.
  - Failed or erring here and not in 458b060's entry: 2 failed tests, the two that 31.1, item 4, names; no error. How each ends: `tests/optim/test_scenario_evidence.py::test_scoped_tray_receipt_replays_the_verified_e1_configuration[C0-0.2]`: `FileNotFoundError: [Errno 2] No such file or directory`, raised at `tempfile.py:255` of Python 3.13; the path it names is 260 characters long and lies under pytest's temp folder, `C:\Users\JSP\AppData\Local\Temp\pytest-of-JSP\pytest-172\`. `[C0-0.3]`: the same error, raised at the same place; its path is 260 characters long, under the same temp folder.
  - In 458b060's entry and neither failed nor erring here: 2, the same two as on efd0b15 to b9885b6: `tests/optim/test_agents_basis.py::test_until_the_fold_is_built_each_return_found_stops_by_d0s_name` and `tests/optim/test_run_search.py::test_a_flat_plain_base_end_to_end_through_f1_and_f2[True]`.
- Skipped: 6, the same 6 tests as on b9885b6, da2e270 and 6da4cf3, with the same reasons. Their list follows the list of failed and erring tests, at the end of this entry.
- Test files: this build changes eight test files under `tests/optim` and adds one, `test_run_case_freeze_tag.py` (all nine named under "Commit" above; `git diff --name-status b9885b6 cb9f1fd -- tests`). Read from the diffs' text, they add 22 test functions and remove 10: `test_reaction_step.py` removes 9 (R-S1's reverts 651ca51 and 0d70919 of 70728b5 and 5e60483; 79.2, item 2); `test_run_case.py` adds 2 and the added `test_run_case_freeze_tag.py` holds 5 (both C-R's b56b436); `test_spec_loop_column_step.py` adds 1 (B-S1's bbe4423); `test_spec_loop_free_rounds.py` adds 2, `test_spec_loop_general_case.py` 5 and `test_spec_loop_long_order.py` 6, and `test_spec_loop_stage.py` adds 1 and removes `test_a_case_basis_error_in_the_start_pair_is_a_named_stop` (all B-S1's 48735c9); `test_spec_loop_bottom_start.py` changes in 48735c9 too, with no test added or removed. Counted with their `parametrize` lists, from the files' text at both commits (by the same script of this runner's, which parses the text and imports nothing), they declare 16 test cases more than at b9885b6: 3 more in `test_run_case.py` (one added test takes two cases), 8 more in `test_spec_loop_general_case.py` (one added test takes four, the keys of `RULE_STOPS`), and in each of the others as many as its count of test functions changed by. One list in `test_run_case.py`, `SEAM_CHILDREN`, is built from `run_case.CHILD_MODULE`, which the script does not count; neither that line nor `sketch2sim/optim/run_case.py` changes in this build. The count rose by 16. No test of these nine files failed, erred or was skipped, here or in b9885b6, and no removed test is in a list of b9885b6. With no test new, gone or changed against b9885b6, and failed, skipped and errors unchanged, every added test passed; pytest's `-q` prints no names of passed tests, so this entry does not name them. This runner ran no file alone.
- Where they are. All 129 failed and erring tests (123 failed, 6 errors) are in `tests\optim`; none is in `tests\paper`. Of the 6 skipped, 5 are in `tests\optim` and 1 in `tests\paper`.

| File | b9885b6: failed | b9885b6: errors | cb9f1fd: failed | cb9f1fd: errors |
|---|---|---|---|---|
| tests/optim/test_capex_gap_reporting.py | 5 | 6 | 5 | 6 |
| tests/optim/test_m2_deferred_run3.py | 3 |  | 3 |  |
| tests/optim/test_m2_first_e1_attempt3.py | 1 |  | 1 |  |
| tests/optim/test_m2_first_e1_attestation.py | 5 |  | 5 |  |
| tests/optim/test_m2_first_e1_driver.py | 7 |  | 7 |  |
| tests/optim/test_m2_run6_evidence.py | 8 |  | 8 |  |
| tests/optim/test_nominal_report.py | 37 |  | 37 |  |
| tests/optim/test_pareto_run.py | 17 |  | 17 |  |
| tests/optim/test_scenario_evidence.py | 10 |  | 10 |  |
| tests/optim/test_scenario_run.py | 30 |  | 30 |  |
| Total | 123 | 6 | 123 | 6 |

- The exception at the end: `FileNotFoundError` 102 (96 failed, 6 errors); `AssertionError` 15; `sketch2sim.optim.m2_invocation.MissingSource` 12. The `FileNotFoundError` codes:
  - WinError 3: 94 (the paths named are 266 to 570 characters long; one message names no path);
  - Errno 2: 6 (four paths of 260 characters, two of 262);
  - WinError 206: 2 (252 characters).
- 105 of the 129 end in a `FileNotFoundError` or in an `AssertionError` that quotes WinError 3: the same 105 tests as on b9885b6, da2e270, 6da4cf3, b7c9242, 1552ec5, 0e9d433, edd73ed, d9b1d79, b8e6c0f, 2ee713c, 8503fe8, 9c49c86, 3fc8dc1, 11c0149 and 325d136. 104 of them name a path of 252 to 570 characters; one names no path (`tests/optim/test_m2_run6_evidence.py::test_verified_host_declarations_do_not_import_historical_science_into_m2`, WinError 3 at `sketch2sim\optim\m2_invocation.py:76`).
- The `AssertionError` texts. They are numbered within this entry, cut at the first 200 characters and taken from the E lines of the final exception; `\n` stands for a line break.

```text
Q1 (4: 1 failed at tests\optim\test_m2_first_e1_attestation.py:451, 1 failed at tests\optim\test_m2_first_e1_attestation.py:610, 1 failed at tests\optim\test_m2_first_e1_attestation.py:633, 1 failed at tests\optim\test_m2_first_e1_attestation.py:696): AssertionError: first-e1: Run 6 historical acceptance is retained; unqualified M2 planning source: sketch2sim/optim/completion_exec.py
Q2 (3: 3 failed at tests\optim\test_m2_deferred_run3.py:231): AssertionError: Traceback (most recent call last):\n  File "C:\work\wt_c_suites_run\tests\optim\test_m2_deferred_run3.py", line 15, in <module>\n    import pytest\nModuleNotFoundError: No module named
Q3 (2: 1 failed at tests\optim\test_m2_run6_evidence.py:678, 1 failed at tests\optim\test_m2_run6_evidence.py:694): AssertionError: Regex pattern did not match.\nExpected regex: 'unqualified M2 planning source: sketch2sim/optim/spec_manifest.py'\nActual message: 'Run 6 historical acceptance is retained; unqualified
Q4 (1: 1 failed at tests\optim\test_m2_first_e1_attestation.py:549): AssertionError: assert 'fresh paid evaluation on an empty ledger' in 'first-e1: Run 6 historical acceptance is retained; unqualified M2 planning source: sketch2sim/optim/completion_exec.py\n'\n+  wher
Q5 (1: 1 failed at tests\optim\test_m2_run4_evidence.py:1061): AssertionError: assert 'D15 accepted-base identity' in 'first-e1: Run 6 historical acceptance is retained; unqualified M2 planning source: sketch2sim/optim/completion_exec.py\n'\n+  where 'first-e1: R
Q6 (1: 1 failed at tests\optim\test_scenario_run.py:402): AssertionError: Regex pattern did not match.\nExpected regex: 'fixture interruption'\nActual message: "[WinError 3] 系统找不到指定的路径。: 'C:\\\\Users\\\\JSP\\\\AppData\\\\Local\\\\Temp\\\\pytest-of-JSP\\\\pyt
Q7 (1: 1 failed at tests\optim\test_scenario_run.py:724): AssertionError: Regex pattern did not match.\nExpected regex: 'did not return'\nActual message: "[WinError 3] 系统找不到指定的路径。: 'C:\\\\Users\\\\JSP\\\\AppData\\\\Local\\\\Temp\\\\pytest-of-JSP\\\\pytest-17
Q8 (1: 1 failed at tests\optim\test_scenario_run.py:829): AssertionError: Regex pattern did not match.\nExpected regex: 'completion time'\nActual message: "[WinError 3] 系统找不到指定的路径。: 'C:\\\\Users\\\\JSP\\\\AppData\\\\Local\\\\Temp\\\\pytest-of-JSP\\\\pytest-1
Q9 (1: 1 failed at tests\optim\test_scenario_run.py:867): assert False\n+  where False = wait(timeout=15)\n+    where wait = <threading.Event at 0x1ae13e42b10: unset>.wait
```

- Every failed test and every error, by its full name, with its exception and the quote of an `AssertionError`. "new" marks a test that did not fail or err in b9885b6; no line here has it. "not in 458b060's entry" marks a test that 458b060's entry does not hold, with the amendment that names it.

```text
FAILED tests/optim/test_capex_gap_reporting.py::test_f2_and_w9_identify_the_same_search_register_and_replay_it | FileNotFoundError (WinError 3; path length 486)
FAILED tests/optim/test_capex_gap_reporting.py::test_later_gap_in_an_unpinned_run_root_cannot_establish_search_evidence | FileNotFoundError (WinError 3; path length 518)
FAILED tests/optim/test_capex_gap_reporting.py::test_legacy_no_gap_still_reports_and_refuses_a_later_addition | FileNotFoundError (WinError 3; path length 486)
FAILED tests/optim/test_capex_gap_reporting.py::test_legacy_w9_replays_a_sealed_assessment_after_a_later_gap | FileNotFoundError (WinError 3; path length 266)
FAILED tests/optim/test_capex_gap_reporting.py::test_a_gap_present_at_the_original_search_survives_w9_only_recovery | FileNotFoundError (WinError 3; path length 266)
FAILED tests/optim/test_m2_deferred_run3.py::test_fresh_process_import_boundary[first-e1] | AssertionError [Q2]
FAILED tests/optim/test_m2_deferred_run3.py::test_fresh_process_import_boundary[verify-first] | AssertionError [Q2]
FAILED tests/optim/test_m2_deferred_run3.py::test_fresh_process_import_boundary[producer-first] | AssertionError [Q2]
FAILED tests/optim/test_m2_first_e1_attempt3.py::test_third_science_and_m2_spend_the_same_c0_point_only_once | sketch2sim.optim.m2_invocation.MissingSource
FAILED tests/optim/test_m2_first_e1_attestation.py::test_public_one_paid_first_only_and_cross_study_import_and_repeat_refused | AssertionError [Q1]
FAILED tests/optim/test_m2_first_e1_attestation.py::test_ledger_inserted_after_preflight_is_rejected_under_its_lease | AssertionError [Q4]
FAILED tests/optim/test_m2_first_e1_attestation.py::test_unrelated_input_name_preserves_ordinary_run6_public_evaluation | AssertionError [Q1]
FAILED tests/optim/test_m2_first_e1_attestation.py::test_paid_comparison_uses_freshly_audited_readings | AssertionError [Q1]
FAILED tests/optim/test_m2_first_e1_attestation.py::test_ordinary_c0_writer_cannot_enter_during_paid_evaluation_or_terminal_accounting | AssertionError [Q1]
FAILED tests/optim/test_m2_first_e1_driver.py::test_first_e1_public_owner_pays_once_and_separate_terminal_can_only_read | sketch2sim.optim.m2_invocation.MissingSource
FAILED tests/optim/test_m2_first_e1_driver.py::test_stale_or_foreign_context_and_tampered_producer_do_not_reach_a_session | sketch2sim.optim.m2_invocation.MissingSource
FAILED tests/optim/test_m2_first_e1_driver.py::test_fixed_structure_refusal_keeps_no_paid_call | sketch2sim.optim.m2_invocation.MissingSource
FAILED tests/optim/test_m2_first_e1_driver.py::test_recovery_cap_evidence_identifies_the_observed_reset_event | sketch2sim.optim.m2_invocation.MissingSource
FAILED tests/optim/test_m2_first_e1_driver.py::test_session_must_be_the_registered_object_before_open_or_spend | sketch2sim.optim.m2_invocation.MissingSource
FAILED tests/optim/test_m2_first_e1_driver.py::test_similar_material_objects_cannot_replace_the_single_authorized_grant | sketch2sim.optim.m2_invocation.MissingSource
FAILED tests/optim/test_m2_first_e1_driver.py::test_measured_heater_duty_difference_preserves_the_negative_paid_row | sketch2sim.optim.m2_invocation.MissingSource
FAILED tests/optim/test_m2_run6_evidence.py::test_only_producer_base_and_registered_inputs_can_supply_the_study | sketch2sim.optim.m2_invocation.MissingSource
FAILED tests/optim/test_m2_run6_evidence.py::test_two_public_standin_purposes_preserve_d15_and_paid_accounting | AssertionError [Q5]
FAILED tests/optim/test_m2_run6_evidence.py::test_verified_host_declarations_do_not_import_historical_science_into_m2 | FileNotFoundError (WinError 3)
FAILED tests/optim/test_m2_run6_evidence.py::test_historical_verdict_is_independent_of_downstream_plan_compatibility | sketch2sim.optim.m2_invocation.MissingSource
FAILED tests/optim/test_m2_run6_evidence.py::test_exact_run6_planner_editions[old-catalogue-old-capex-first_e1] | sketch2sim.optim.m2_invocation.MissingSource
FAILED tests/optim/test_m2_run6_evidence.py::test_exact_run6_planner_editions[study-catalogue-study-capex-first_e1] | sketch2sim.optim.m2_invocation.MissingSource
FAILED tests/optim/test_m2_run6_evidence.py::test_changed_run6_planner_source_prevents_reconstruction[e1_wrong_source] | AssertionError [Q3]
FAILED tests/optim/test_m2_run6_evidence.py::test_a_later_unqualified_source_keeps_its_historical_verdict | AssertionError [Q3]
FAILED tests/optim/test_nominal_report.py::test_f1_to_f2_finished_report_with_measured_pairs[0] | FileNotFoundError (WinError 3; path length 486)
FAILED tests/optim/test_nominal_report.py::test_f1_to_f2_finished_report_with_measured_pairs[1] | FileNotFoundError (WinError 3; path length 486)
FAILED tests/optim/test_nominal_report.py::test_f1_to_f2_finished_report_with_measured_pairs[2] | FileNotFoundError (WinError 3; path length 486)
FAILED tests/optim/test_nominal_report.py::test_pre_phase_one_no_reference | FileNotFoundError (WinError 3; path length 486)
FAILED tests/optim/test_nominal_report.py::test_stale_f1_delivery_or_changed_ledger_cannot_replace_report | FileNotFoundError (WinError 3; path length 486)
FAILED tests/optim/test_nominal_report.py::test_report_only_finance_rerender_costs_no_solve_or_change_to_f1 | FileNotFoundError (WinError 3; path length 486)
FAILED tests/optim/test_nominal_report.py::test_foreign_cold_metrics_cannot_be_rendered_with_true_index | FileNotFoundError (WinError 3; path length 486)
FAILED tests/optim/test_nominal_report.py::test_w9_matrix_is_content_addressed_and_weight_rerender_preserves_it | FileNotFoundError (WinError 3; path length 486)
FAILED tests/optim/test_nominal_report.py::test_aggregate_only_historical_report_uses_f1_producing_identity | FileNotFoundError (WinError 3; path length 486)
FAILED tests/optim/test_nominal_report.py::test_reopened_terminal_with_no_new_rows_cannot_publish_a_finished_report | FileNotFoundError (WinError 3; path length 486)
FAILED tests/optim/test_nominal_report.py::test_external_candidate_attempt_and_selection_retrievable_from_published_receipt | FileNotFoundError (WinError 206; path length 252)
FAILED tests/optim/test_nominal_report.py::test_unknown_verified_emission_breakdown_remains_unknown_in_published_report | FileNotFoundError (WinError 3; path length 486)
FAILED tests/optim/test_nominal_report.py::test_unresolved_fronts_retain_the_actual_e3_pair_evidence[insufficient_calibration] | FileNotFoundError (WinError 3; path length 486)
FAILED tests/optim/test_nominal_report.py::test_unresolved_fronts_retain_the_actual_e3_pair_evidence[estimator_sensitive] | FileNotFoundError (WinError 3; path length 486)
FAILED tests/optim/test_nominal_report.py::test_unresolved_fronts_retain_the_actual_e3_pair_evidence[incomplete_evidence] | FileNotFoundError (WinError 3; path length 486)
FAILED tests/optim/test_nominal_report.py::test_report_status_distinguishes_an_old_intact_bundle_from_new_front_and_retry | FileNotFoundError (WinError 3; path length 486)
FAILED tests/optim/test_nominal_report.py::test_bound_prior_sources_survive_a_later_base_and_reject_unrelated_current_inputs | FileNotFoundError (WinError 3; path length 486)
FAILED tests/optim/test_nominal_report.py::test_direct_historical_source_bytes_require_independent_producing_pins | FileNotFoundError (WinError 3; path length 486)
FAILED tests/optim/test_nominal_report.py::test_rendered_native_conventions_from_a_real_f1_front_and_stored_w9_attempts[-2.5-True] | FileNotFoundError (Errno 2; path length 260)
FAILED tests/optim/test_nominal_report.py::test_rendered_native_conventions_from_a_real_f1_front_and_stored_w9_attempts[200.0-False] | FileNotFoundError (Errno 2; path length 260)
FAILED tests/optim/test_nominal_report.py::test_recheck_only_relevant_c0_claims_at_the_report_commit[producer_base_key] | FileNotFoundError (WinError 3; path length 486)
FAILED tests/optim/test_nominal_report.py::test_recheck_only_relevant_c0_claims_at_the_report_commit[selected_snapshot] | FileNotFoundError (WinError 3; path length 486)
FAILED tests/optim/test_nominal_report.py::test_recheck_only_relevant_c0_claims_at_the_report_commit[unrelated_invocation] | FileNotFoundError (WinError 3; path length 486)
FAILED tests/optim/test_nominal_report.py::test_c0_can_replace_its_manifest_while_f2_reads_the_open_generation | FileNotFoundError (WinError 3; path length 486)
FAILED tests/optim/test_nominal_report.py::test_archived_legacy_sources_remain_available_on_a_frozen_weight_only_presentation | FileNotFoundError (WinError 3; path length 486)
FAILED tests/optim/test_nominal_report.py::test_report_status_rechecks_original_case_with_intact_delivered_copies[replaced] | FileNotFoundError (WinError 3; path length 486)
FAILED tests/optim/test_nominal_report.py::test_report_status_rechecks_original_case_with_intact_delivered_copies[missing] | FileNotFoundError (WinError 3; path length 486)
FAILED tests/optim/test_nominal_report.py::test_report_status_rechecks_original_case_with_intact_delivered_copies[earlier_receipt] | FileNotFoundError (WinError 3; path length 486)
FAILED tests/optim/test_nominal_report.py::test_actual_report_names_weight_convention_and_arithmetic_coverage | FileNotFoundError (WinError 3; path length 486)
FAILED tests/optim/test_nominal_report.py::test_regular_report_lists_every_linear_only_subject_and_affected_objective | FileNotFoundError (WinError 3; path length 486)
FAILED tests/optim/test_nominal_report.py::test_cold_negative_slack_keeps_its_sign_and_units_at_zero_official_width | FileNotFoundError (WinError 3; path length 486)
FAILED tests/optim/test_nominal_report.py::test_report_and_basis_show_the_estimate_bound_to_the_stored_study | FileNotFoundError (WinError 3; path length 486)
FAILED tests/optim/test_nominal_report.py::test_reactor_shell_pair_survives_missing_plant_capex_and_no_front[representative] | FileNotFoundError (WinError 3; path length 500)
FAILED tests/optim/test_nominal_report.py::test_reactor_shell_pair_survives_missing_plant_capex_and_no_front[historical] | FileNotFoundError (WinError 3; path length 500)
FAILED tests/optim/test_nominal_report.py::test_reactor_shell_pair_survives_missing_plant_capex_and_no_front[gap_source] | FileNotFoundError (WinError 3; path length 500)
FAILED tests/optim/test_nominal_report.py::test_reactor_shell_pair_survives_missing_plant_capex_and_no_front[wrong_ratio] | FileNotFoundError (WinError 3; path length 500)
FAILED tests/optim/test_nominal_report.py::test_reactor_shell_pair_survives_missing_plant_capex_and_no_front[hydraulic_source] | FileNotFoundError (WinError 3; path length 500)
FAILED tests/optim/test_pareto_run.py::test_finish_and_repeat_stopped_e3[0] | FileNotFoundError (WinError 3; path length 496)
FAILED tests/optim/test_pareto_run.py::test_finish_and_repeat_stopped_e3[1] | FileNotFoundError (WinError 3; path length 496)
FAILED tests/optim/test_pareto_run.py::test_finish_and_repeat_stopped_e3[2] | FileNotFoundError (WinError 3; path length 496)
FAILED tests/optim/test_pareto_run.py::test_cli_reports_the_estimate_used_by_f2[None] | FileNotFoundError (WinError 3; path length 496)
FAILED tests/optim/test_pareto_run.py::test_cli_reports_the_estimate_used_by_f2[verified] | FileNotFoundError (WinError 3; path length 496)
FAILED tests/optim/test_pareto_run.py::test_cli_reports_the_estimate_used_by_f2[research] | FileNotFoundError (WinError 3; path length 496)
FAILED tests/optim/test_pareto_run.py::test_early_budget_and_reopened_search_are_distinct | FileNotFoundError (WinError 3; path length 496)
FAILED tests/optim/test_pareto_run.py::test_weight_only_cli_uses_named_c0_snapshot_for_legacy_record | FileNotFoundError (WinError 3; path length 496)
FAILED tests/optim/test_pareto_run.py::test_missing_f2_source_retains_verified_f1_and_retries | FileNotFoundError (WinError 3; path length 496)
FAILED tests/optim/test_pareto_run.py::test_reads_d12_edits_from_the_producing_base_only | FileNotFoundError (WinError 3; path length 496)
FAILED tests/optim/test_pareto_run.py::test_interrupted_f2_report_can_be_retried_from_the_same_costed_ledger | FileNotFoundError (WinError 3; path length 496)
FAILED tests/optim/test_pareto_run.py::test_concurrent_c0_registration_and_paid_completion_survive | FileNotFoundError (WinError 3; path length 496)
FAILED tests/optim/test_pareto_run.py::test_newer_root_basis_cannot_replace_historical_case[True-True] | FileNotFoundError (WinError 3; path length 496)
FAILED tests/optim/test_pareto_run.py::test_interrupted_weight_rerender_identifies_old_report_and_realigns | FileNotFoundError (WinError 3; path length 496)
FAILED tests/optim/test_pareto_run.py::test_first_historical_report_uses_checked_m2_source_paths | FileNotFoundError (WinError 3; path length 496)
FAILED tests/optim/test_pareto_run.py::test_old_report_keeps_its_front_identity_when_source_archive_is_unavailable | FileNotFoundError (WinError 3; path length 496)
FAILED tests/optim/test_pareto_run.py::test_d12_stage_count_uses_the_declared_typed_column_member | FileNotFoundError (WinError 3; path length 496)
FAILED tests/optim/test_scenario_evidence.py::test_receipt_pins_matrix_and_reloads_without_new_assessment | FileNotFoundError (WinError 3; path length 546)
FAILED tests/optim/test_scenario_evidence.py::test_distinct_source_and_target_receipt_survives_replacement | FileNotFoundError (WinError 3; path length 566)
FAILED tests/optim/test_scenario_evidence.py::test_all_three_tolerances_change_observed_feasibility_and_report_choices | FileNotFoundError (WinError 3; path length 564)
FAILED tests/optim/test_scenario_evidence.py::test_previous_native_receipt_is_retrievable_without_inheriting_old_acceptance | FileNotFoundError (WinError 3; path length 566)
FAILED tests/optim/test_scenario_evidence.py::test_qualified_study_keeps_its_original_bytes_through_portable_w9_receipt | FileNotFoundError (WinError 3; path length 570)
FAILED tests/optim/test_scenario_evidence.py::test_scoped_tray_receipt_replays_the_verified_e1_configuration[C0-0.2] | FileNotFoundError (Errno 2; path length 260) | not in 458b060's entry; named in 31.1, item 4
FAILED tests/optim/test_scenario_evidence.py::test_scoped_tray_receipt_replays_the_verified_e1_configuration[C0-0.3] | FileNotFoundError (Errno 2; path length 260) | not in 458b060's entry; named in 31.1, item 4
FAILED tests/optim/test_scenario_evidence.py::test_genuine_lost_cold_save_reports_only_its_ledger_subtotal_through_f2 | FileNotFoundError (WinError 3; path length 518)
FAILED tests/optim/test_scenario_evidence.py::test_received_legacy_time_binds_original_pre_run_code_and_ledger[567b0d5feb8dc8adca0cbb40ed920888e5f6ad1a663f281afb2d5a375b7ae637-0.4-e1_candidate-True] | FileNotFoundError (Errno 2; path length 262)
FAILED tests/optim/test_scenario_evidence.py::test_received_legacy_time_binds_original_pre_run_code_and_ledger[d9b81af864a84f755e9ea381429b651daef2faf0b21241f0310b3c1b2eb75cf9-0.4-e1_candidate-True] | FileNotFoundError (Errno 2; path length 262)
FAILED tests/optim/test_scenario_run.py::test_recost_from_reported_case_then_reuse_without_another_calculation | FileNotFoundError (WinError 3; path length 266)
FAILED tests/optim/test_scenario_run.py::test_unfunded_e2_is_deferred_without_new_attempt_or_solve[absent] | FileNotFoundError (WinError 3; path length 266)
FAILED tests/optim/test_scenario_run.py::test_unfunded_e2_is_deferred_without_new_attempt_or_solve[reserved] | FileNotFoundError (WinError 3; path length 266)
FAILED tests/optim/test_scenario_run.py::test_unfunded_e2_is_deferred_without_new_attempt_or_solve[wrong_readiness] | FileNotFoundError (WinError 3; path length 266)
FAILED tests/optim/test_scenario_run.py::test_unfunded_e2_is_deferred_without_new_attempt_or_solve[stop] | FileNotFoundError (WinError 3; path length 266)
FAILED tests/optim/test_scenario_run.py::test_altered_or_wrong_case_packet_cannot_supply_a_stage_result | FileNotFoundError (WinError 3; path length 498)
FAILED tests/optim/test_scenario_run.py::test_normal_native_import_and_persistent_consumer_without_a_native_allowance | FileNotFoundError (WinError 3; path length 266)
FAILED tests/optim/test_scenario_run.py::test_conflicting_attempt_and_foreign_or_unknown_request_preserve_history | FileNotFoundError (WinError 3; path length 266)
FAILED tests/optim/test_scenario_run.py::test_all_missing_stage_data_are_visible_and_changed_generation_refuses | FileNotFoundError (WinError 3; path length 498)
FAILED tests/optim/test_scenario_run.py::test_old_front_refuses_a_newly_installed_presentation | FileNotFoundError (WinError 3; path length 266)
FAILED tests/optim/test_scenario_run.py::test_recover_interrupted_import_and_keep_first_observation | AssertionError [Q6]
FAILED tests/optim/test_scenario_run.py::test_elapsed_work_can_spend_the_reserved_interval_before_recost | FileNotFoundError (WinError 3; path length 266)
FAILED tests/optim/test_scenario_run.py::test_subject_from_other_case_and_substituted_economics_are_not_reused | FileNotFoundError (WinError 3; path length 266)
FAILED tests/optim/test_scenario_run.py::test_time_release_covers_all_unassessed_tied_candidates | FileNotFoundError (WinError 3; path length 266)
FAILED tests/optim/test_scenario_run.py::test_busy_source_and_replaced_relevant_register_cannot_publish | FileNotFoundError (WinError 3; path length 266)
FAILED tests/optim/test_scenario_run.py::test_empty_verified_cohort_costs_nothing | FileNotFoundError (WinError 3; path length 498)
FAILED tests/optim/test_scenario_run.py::test_an_authenticated_read_of_the_wrong_stage_count_cannot_be_admitted | FileNotFoundError (WinError 3; path length 266)
FAILED tests/optim/test_scenario_run.py::test_matching_numerics_cannot_admit_a_substituted_first_economic_plan | FileNotFoundError (WinError 3; path length 266)
FAILED tests/optim/test_scenario_run.py::test_scoped_e2_reuse_needs_no_design_basis_or_second_assessment | FileNotFoundError (WinError 3; path length 266)
FAILED tests/optim/test_scenario_run.py::test_unproved_historical_register_keeps_a_missing_source_record | FileNotFoundError (WinError 3; path length 498)
FAILED tests/optim/test_scenario_run.py::test_native_packet_cannot_become_two_measurements_and_distinct_run_is_retained | FileNotFoundError (WinError 3; path length 266)
FAILED tests/optim/test_scenario_run.py::test_interrupted_e2_has_item_time_and_only_unfinished_cost_on_retry | AssertionError [Q7]
FAILED tests/optim/test_scenario_run.py::test_pinned_packet_restoration_and_private_snapshot_survive_external_disappearance | FileNotFoundError (WinError 3; path length 266)
FAILED tests/optim/test_scenario_run.py::test_last_physical_recheck_preserves_sealed_attempt_after_replacement | FileNotFoundError (WinError 3; path length 266)
FAILED tests/optim/test_scenario_run.py::test_sealed_e2_with_interrupted_timing_keeps_its_charge_and_unknown_duration | AssertionError [Q8]
FAILED tests/optim/test_scenario_run.py::test_overlapping_native_import_retries_one_measured_source | AssertionError [Q9]
FAILED tests/optim/test_scenario_run.py::test_f2_and_offline_reuse_keep_an_unproven_old_e2_attempt_unassessed | FileNotFoundError (WinError 206; path length 252)
FAILED tests/optim/test_scenario_run.py::test_real_observer_through_phase_one_f1_native_inventory_w9_and_f2 | FileNotFoundError (WinError 3; path length 518)
FAILED tests/optim/test_scenario_run.py::test_dispatcher_reconstructs_full_study_binding_from_signed_tray_control | FileNotFoundError (WinError 3; path length 276)
FAILED tests/optim/test_scenario_run.py::test_full_study_register_dispatches_only_the_free_condenser_comparison | FileNotFoundError (WinError 3; path length 498)
ERROR tests/optim/test_capex_gap_reporting.py::test_w9_and_first_f2_refuse_c0_reassignment_after_a_proven_scope[same-bytes-another-path] | FileNotFoundError (WinError 3; path length 266)
ERROR tests/optim/test_capex_gap_reporting.py::test_w9_and_first_f2_refuse_c0_reassignment_after_a_proven_scope[different-bytes-and-path] | FileNotFoundError (WinError 3; path length 266)
ERROR tests/optim/test_capex_gap_reporting.py::test_first_f2_and_w9_read_relocated_w9_register_under_its_original_identity[all] | FileNotFoundError (WinError 3; path length 266)
ERROR tests/optim/test_capex_gap_reporting.py::test_first_f2_and_w9_read_relocated_w9_register_under_its_original_identity[digest] | FileNotFoundError (WinError 3; path length 266)
ERROR tests/optim/test_capex_gap_reporting.py::test_first_f2_and_w9_read_relocated_w9_register_under_its_original_identity[neither] | FileNotFoundError (WinError 3; path length 266)
ERROR tests/optim/test_capex_gap_reporting.py::test_unrelated_w9_scope_does_not_supply_register_evidence | FileNotFoundError (WinError 3; path length 266)
```

- The skipped tests (29.1, item 4; 31.1, item 7), as pytest 9.2.0 prints them with `-rs --no-fold-skipped`: one line per test, its full name, then ` - ` and its reason, which pytest begins with `Skipped: `.

```text
SKIPPED tests/optim/test_full_study_store_regression_receipt.py::test_historical_science_is_preserved_and_the_one_use_account_stays_ineligible - Skipped: archived first-E1 receipt is absent from this checkout
SKIPPED tests/optim/test_nominal_report.py::test_local_renderer_brushes_linked_subjects_and_resets - Skipped: the optional Node CLI is needed to exercise the client-side brushes
SKIPPED tests/optim/test_nominal_report.py::test_reactor_shell_pair_survives_missing_plant_capex_and_no_front[qualified_staging] - Skipped: additional integration case requires the locally staged qualification register
SKIPPED tests/optim/test_screening_engine.py::test_the_chain_engine_equals_the_bench_engine_on_the_stored_bench_point - Skipped: the stored bench point (row S1 and run 6's base folder) is not on this machine
SKIPPED tests/optim/test_spec_loop_command.py::test_agents_on_without_the_harness_is_refused_before_any_stage - Skipped: B-S2's harness is on this tree (an integrated tree): the refusal it tests cannot happen here (amendment 12, 12.3, B-S1, item 7)
SKIPPED tests/paper/test_pack_run.py::test_a_link_inside_the_folder_is_refused - Skipped: this machine does not let the test make a symbolic link
```

### b9885b6 (with `-rfEs --no-fold-skipped --tb=line`): 10687 passed, 123 failed, 6 skipped, 6 errors

- Commit: b9885b652e26ffea5993db240f1b6aa773655f6b, the night build of Fri 07:43, made at 07:43:12 UTC and pushed at 07:49 (78.2, item 1): the head of `sprint/int-gen-1` from the look of 07:51 UTC on Fri 4 Dec (at the look of 07:46 it was still da2e270) to the look of 08:35 UTC, and so at the fetch of 08:04 UTC before the start; at the look of 08:40 UTC the head was cb9f1fd, the build for the fourth try of whole cs4 (81.1, item 1). Amendment 78 (07:50) names it: "It is a night build (`RULES.md`, section 6): the build for no HYSYS run" (78.2, item 2), and "The suite runner on machine C takes it by itself after its round on da2e270" (78.2, item 3). It is six merges on da2e270, committed 07:43:09 to 07:43:12 UTC, of `sprint/dec7` at b08fc3b and of `sprint/a-s1-launcher` at f975b29, `sprint/b-s1-spec-loop` at b8f5d79, `sprint/b-s2-agents` at 0c5e79a, `sprint/c-r-rehearsal` at 148ebe0 and `sprint/r-s1-steps` at 40e6db2; their messages say "merge only; no test on machine A while a marker stands; the suites of this build run on machine C". It holds da2e270, this runner's last result, and the commits that 78.2, item 1, names: B-S2's 8bdf6f2, R-S1's 08ecfde, 3b4000a, 70728b5 and 5e60483, and B-S1's eac6ac0 and 497ad19 (`git merge-base --is-ancestor`), with 21 commits since da2e270 that are not merges. 26 files differ from da2e270 (3 added, 23 changed): 11 under `docs/optimization` (2 of them added, under `progress/`: the lists of SHA-256 values `B-S2_b-s2_basis_4_sha256.json` and `C-R_c_oracle3_timing_1_sha256.json`); 8 under `sketch2sim/optim`, all changed: `agents/basis_agent.py`, `agents/instructions/basis.md`, `reaction_step.py`, `recycle_step.py` and, under `spec_loop/`, `free_rounds.py`, `instructions/builder.md`, `stage.py` and `writer.py`; 7 under `tests/optim`: the helper `fake_spec_flowsheet.py`, `test_agents_basis.py`, `test_reaction_step.py`, `test_recycle_step.py`, `test_spec_loop_free_rounds_history.py`, `test_spec_loop_stage.py` and the added `test_spec_loop_tee_order.py` (`git diff --name-status da2e270 b9885b6`). It adds one test file, and nothing under `tools` or `tests/paper` changes. pytest used its default temp folder, `C:\Users\JSP\AppData\Local\Temp\pytest-of-JSP\pytest-171` as the messages show. `git status` of the run folder: detached at that commit and clean, before and after the run.
- Flags: `-rfEs --no-fold-skipped --tb=line`, without `--basetemp`.
- Read before the run (fetch at 08:04 UTC): `sprint/dec7` at ab92ea3, with amendment 79 (08:01), which does not tell the suite runner to stop and gives it no task. 79.1, item 3, and 79.2, item 1: the advising session's readers of this build find one blocker, in R-S1's 70728b5 and 5e60483, which this build holds ("a reactor in which no bed reacts passes all three reaction parts"), and R-S1 reverts both on its branch (79.2, item 2); 79.6, item 1: "b9885b6 holds the blocker of 79.2 and stays the build for no HYSYS run." 78.2, items 2 and 3: this build is "the build for no HYSYS run", and this runner takes it after its round on da2e270, whose entry is below (pushed at 07:57:55 UTC in aedb97a). At the fetch after the run (08:50 UTC), `sprint/dec7` was at e63bfcb, with amendment 80 (08:18): the third try of whole cs4 from da2e270 "ended unsolved at part `column_final`, the eighth of ten, on the limit of 40 model calls" (80.1, item 1), and the build for the fourth try is cut at B-S1's push (80.4, item 1); and amendment 81 (08:42): that build "is cb9f1fd" (81.1, item 1), which this runner takes when this round has ended (81.1, item 2), and B-S1 starts the fourth try when this runner's entry on cb9f1fd holds no failed and no erring test name beyond those of its entry on da2e270, said against da2e270 itself, or against b9885b6 with this entry saying so against da2e270 (81.1, item 4 (i)).
- C-R's marker `logs\notes_C\HYSYS_IN_USE_C-R.md`: absent at the look of 07:57 UTC, at 07:58:02 UTC and at 08:04:18 and 08:04:40 UTC, before the start, and at each look during the run, every 10 minutes from 08:15 and every 5 minutes from 08:30 to 08:45 UTC. Another session's pytest ran on machine C from 07:56:22 UTC (`python.exe -m pytest tests/optim/test_run_case_freeze_tag.py tests/optim/test_run_case.py -q -p no:cacheprovider -rfEs`, with a `--basetemp` of its own, started by a `bash.exe`), in a folder that is not this runner's: `test_run_case_freeze_tag.py` is in no pushed branch and not in the run folder. This runner did not touch it and waited for its end: at 08:04:13 UTC no Python process ran pytest and no HYSYS process ran (looks every 15 seconds from about 07:59). No Python process and no HYSYS process was running on machine C when the run started (process list with command lines, read at 08:04:40 UTC, before the start).
- `tools\bench\cs4_settings\optim_settings.xlsx`: it exists in the run folder, and git tracks it at this commit (checked at 07:58 UTC).
- Start: 2026-12-04 08:04:46 UTC. End: 2026-12-04 08:49:58 UTC. Both read from the clock by the command line.
- pytest's last line: `123 failed, 10687 passed, 6 skipped, 257 warnings, 6 errors in 2707.23s (0:45:07)`. Exit code 1. Tests counted: 10822, against 10789 in da2e270: 33 more, as many as the test cases that the changed test files declare beyond da2e270 (see "Test files" below); passed rose by 33, and failed, skipped and errors are unchanged. The run shows no xfailed, xpassed or deselected test.
- Against the last result, da2e270 (the build of Fri 06:56 for the third try of whole cs4 (76.1; 77.1); the build before):
  - New failures: none.
  - New errors: none.
  - Gone: none.
  - Changed: none. The 129 are the same tests as in da2e270, with the same status and exception class. One `AssertionError` text differs from da2e270 only in the address of an object, which changes from run to run: Q9.
  - So no test fails or errs here that did not fail or err on da2e270.
- Against 458b060's entry and the two tests of 31.1, item 4 (24.5, item 6; 31.1, item 4). This is this runner's comparison of the lists; it judges nothing and reads no `PARTS.md`.
  - Failed or erring here and not in 458b060's entry: 2 failed tests, the two that 31.1, item 4, names; no error. How each ends: `tests/optim/test_scenario_evidence.py::test_scoped_tray_receipt_replays_the_verified_e1_configuration[C0-0.2]`: `FileNotFoundError: [Errno 2] No such file or directory`, raised at `tempfile.py:255` of Python 3.13; the path it names is 260 characters long and lies under pytest's temp folder, `C:\Users\JSP\AppData\Local\Temp\pytest-of-JSP\pytest-171\`. `[C0-0.3]`: the same error, raised at the same place; its path is 260 characters long, under the same temp folder.
  - In 458b060's entry and neither failed nor erring here: 2, the same two as on efd0b15 to da2e270: `tests/optim/test_agents_basis.py::test_until_the_fold_is_built_each_return_found_stops_by_d0s_name` and `tests/optim/test_run_search.py::test_a_flat_plain_base_end_to_end_through_f1_and_f2[True]`.
- Skipped: 6, the same 6 tests as on da2e270, b7c9242 and 1552ec5, with the same reasons. Their list follows the list of failed and erring tests, at the end of this entry.
- Test files: this build changes six files under `tests/optim` and adds one, `test_spec_loop_tee_order.py` (all seven named under "Commit" above; `git diff --name-status da2e270 b9885b6 -- tests`). Read from the diffs' text, they add 38 test functions and remove 5: `test_agents_basis.py` adds 9 and removes 5 (B-S2's 8bdf6f2: `test_a_tear_before_the_compressor_on_the_recycle_line_is_accepted`, `test_a_cycle_whose_every_stream_is_once_through_takes_the_waiver`, `test_a_walk_that_reaches_its_cap_refuses_nothing_and_is_recorded`, `test_a_stream_that_takes_no_recycle_is_no_way_out_of_its_cycle` and `test_a_stream_into_a_replaced_unit_is_no_way_out_of_its_cycle`); `test_reaction_step.py` adds 9 (R-S1's 70728b5 and 5e60483); `test_recycle_step.py` adds 6 (R-S1's 08ecfde and 3b4000a); `test_spec_loop_free_rounds_history.py` adds 3 (B-S1's 497ad19); `test_spec_loop_stage.py` adds 1 and the added `test_spec_loop_tee_order.py` holds 10 (both B-S1's eac6ac0); `fake_spec_flowsheet.py`, a helper that holds no test, changes in eac6ac0 too. Counted with their `parametrize` lists, from the files' text at both commits (by the same script of this runner's, which parses the text and imports nothing), they declare 33 test cases more than at da2e270, one for each test function more: no `parametrize` list changes. The count rose by 33. No test of these seven files failed, erred or was skipped, here or in da2e270, and no removed test is in a list of da2e270. With no test new, gone or changed against da2e270, and failed, skipped and errors unchanged, every added test passed; pytest's `-q` prints no names of passed tests, so this entry does not name them. This runner ran no file alone.
- Where they are. All 129 failed and erring tests (123 failed, 6 errors) are in `tests\optim`; none is in `tests\paper`. Of the 6 skipped, 5 are in `tests\optim` and 1 in `tests\paper`.

| File | da2e270: failed | da2e270: errors | b9885b6: failed | b9885b6: errors |
|---|---|---|---|---|
| tests/optim/test_capex_gap_reporting.py | 5 | 6 | 5 | 6 |
| tests/optim/test_m2_deferred_run3.py | 3 |  | 3 |  |
| tests/optim/test_m2_first_e1_attempt3.py | 1 |  | 1 |  |
| tests/optim/test_m2_first_e1_attestation.py | 5 |  | 5 |  |
| tests/optim/test_m2_first_e1_driver.py | 7 |  | 7 |  |
| tests/optim/test_m2_run6_evidence.py | 8 |  | 8 |  |
| tests/optim/test_nominal_report.py | 37 |  | 37 |  |
| tests/optim/test_pareto_run.py | 17 |  | 17 |  |
| tests/optim/test_scenario_evidence.py | 10 |  | 10 |  |
| tests/optim/test_scenario_run.py | 30 |  | 30 |  |
| Total | 123 | 6 | 123 | 6 |

- The exception at the end: `FileNotFoundError` 102 (96 failed, 6 errors); `AssertionError` 15; `sketch2sim.optim.m2_invocation.MissingSource` 12. The `FileNotFoundError` codes:
  - WinError 3: 94 (the paths named are 266 to 570 characters long; one message names no path);
  - Errno 2: 6 (four paths of 260 characters, two of 262);
  - WinError 206: 2 (252 characters).
- 105 of the 129 end in a `FileNotFoundError` or in an `AssertionError` that quotes WinError 3: the same 105 tests as on da2e270, 6da4cf3, b7c9242, 1552ec5, 0e9d433, edd73ed, d9b1d79, b8e6c0f, 2ee713c, 8503fe8, 9c49c86, 3fc8dc1, 11c0149 and 325d136. 104 of them name a path of 252 to 570 characters; one names no path (`tests/optim/test_m2_run6_evidence.py::test_verified_host_declarations_do_not_import_historical_science_into_m2`, WinError 3 at `sketch2sim\optim\m2_invocation.py:76`).
- The `AssertionError` texts. They are numbered within this entry, cut at the first 200 characters and taken from the E lines of the final exception; `\n` stands for a line break.

```text
Q1 (4: 1 failed at tests\optim\test_m2_first_e1_attestation.py:451, 1 failed at tests\optim\test_m2_first_e1_attestation.py:610, 1 failed at tests\optim\test_m2_first_e1_attestation.py:633, 1 failed at tests\optim\test_m2_first_e1_attestation.py:696): AssertionError: first-e1: Run 6 historical acceptance is retained; unqualified M2 planning source: sketch2sim/optim/completion_exec.py
Q2 (3: 3 failed at tests\optim\test_m2_deferred_run3.py:231): AssertionError: Traceback (most recent call last):\n  File "C:\work\wt_c_suites_run\tests\optim\test_m2_deferred_run3.py", line 15, in <module>\n    import pytest\nModuleNotFoundError: No module named
Q3 (2: 1 failed at tests\optim\test_m2_run6_evidence.py:678, 1 failed at tests\optim\test_m2_run6_evidence.py:694): AssertionError: Regex pattern did not match.\nExpected regex: 'unqualified M2 planning source: sketch2sim/optim/spec_manifest.py'\nActual message: 'Run 6 historical acceptance is retained; unqualified
Q4 (1: 1 failed at tests\optim\test_m2_first_e1_attestation.py:549): AssertionError: assert 'fresh paid evaluation on an empty ledger' in 'first-e1: Run 6 historical acceptance is retained; unqualified M2 planning source: sketch2sim/optim/completion_exec.py\n'\n+  wher
Q5 (1: 1 failed at tests\optim\test_m2_run4_evidence.py:1061): AssertionError: assert 'D15 accepted-base identity' in 'first-e1: Run 6 historical acceptance is retained; unqualified M2 planning source: sketch2sim/optim/completion_exec.py\n'\n+  where 'first-e1: R
Q6 (1: 1 failed at tests\optim\test_scenario_run.py:402): AssertionError: Regex pattern did not match.\nExpected regex: 'fixture interruption'\nActual message: "[WinError 3] 系统找不到指定的路径。: 'C:\\\\Users\\\\JSP\\\\AppData\\\\Local\\\\Temp\\\\pytest-of-JSP\\\\pyt
Q7 (1: 1 failed at tests\optim\test_scenario_run.py:724): AssertionError: Regex pattern did not match.\nExpected regex: 'did not return'\nActual message: "[WinError 3] 系统找不到指定的路径。: 'C:\\\\Users\\\\JSP\\\\AppData\\\\Local\\\\Temp\\\\pytest-of-JSP\\\\pytest-17
Q8 (1: 1 failed at tests\optim\test_scenario_run.py:829): AssertionError: Regex pattern did not match.\nExpected regex: 'completion time'\nActual message: "[WinError 3] 系统找不到指定的路径。: 'C:\\\\Users\\\\JSP\\\\AppData\\\\Local\\\\Temp\\\\pytest-of-JSP\\\\pytest-1
Q9 (1: 1 failed at tests\optim\test_scenario_run.py:867): assert False\n+  where False = wait(timeout=15)\n+    where wait = <threading.Event at 0x215f0909cd0: unset>.wait
```

- Every failed test and every error, by its full name, with its exception and the quote of an `AssertionError`. "new" marks a test that did not fail or err in da2e270; no line here has it. "not in 458b060's entry" marks a test that 458b060's entry does not hold, with the amendment that names it.

```text
FAILED tests/optim/test_capex_gap_reporting.py::test_f2_and_w9_identify_the_same_search_register_and_replay_it | FileNotFoundError (WinError 3; path length 486)
FAILED tests/optim/test_capex_gap_reporting.py::test_later_gap_in_an_unpinned_run_root_cannot_establish_search_evidence | FileNotFoundError (WinError 3; path length 518)
FAILED tests/optim/test_capex_gap_reporting.py::test_legacy_no_gap_still_reports_and_refuses_a_later_addition | FileNotFoundError (WinError 3; path length 486)
FAILED tests/optim/test_capex_gap_reporting.py::test_legacy_w9_replays_a_sealed_assessment_after_a_later_gap | FileNotFoundError (WinError 3; path length 266)
FAILED tests/optim/test_capex_gap_reporting.py::test_a_gap_present_at_the_original_search_survives_w9_only_recovery | FileNotFoundError (WinError 3; path length 266)
FAILED tests/optim/test_m2_deferred_run3.py::test_fresh_process_import_boundary[first-e1] | AssertionError [Q2]
FAILED tests/optim/test_m2_deferred_run3.py::test_fresh_process_import_boundary[verify-first] | AssertionError [Q2]
FAILED tests/optim/test_m2_deferred_run3.py::test_fresh_process_import_boundary[producer-first] | AssertionError [Q2]
FAILED tests/optim/test_m2_first_e1_attempt3.py::test_third_science_and_m2_spend_the_same_c0_point_only_once | sketch2sim.optim.m2_invocation.MissingSource
FAILED tests/optim/test_m2_first_e1_attestation.py::test_public_one_paid_first_only_and_cross_study_import_and_repeat_refused | AssertionError [Q1]
FAILED tests/optim/test_m2_first_e1_attestation.py::test_ledger_inserted_after_preflight_is_rejected_under_its_lease | AssertionError [Q4]
FAILED tests/optim/test_m2_first_e1_attestation.py::test_unrelated_input_name_preserves_ordinary_run6_public_evaluation | AssertionError [Q1]
FAILED tests/optim/test_m2_first_e1_attestation.py::test_paid_comparison_uses_freshly_audited_readings | AssertionError [Q1]
FAILED tests/optim/test_m2_first_e1_attestation.py::test_ordinary_c0_writer_cannot_enter_during_paid_evaluation_or_terminal_accounting | AssertionError [Q1]
FAILED tests/optim/test_m2_first_e1_driver.py::test_first_e1_public_owner_pays_once_and_separate_terminal_can_only_read | sketch2sim.optim.m2_invocation.MissingSource
FAILED tests/optim/test_m2_first_e1_driver.py::test_stale_or_foreign_context_and_tampered_producer_do_not_reach_a_session | sketch2sim.optim.m2_invocation.MissingSource
FAILED tests/optim/test_m2_first_e1_driver.py::test_fixed_structure_refusal_keeps_no_paid_call | sketch2sim.optim.m2_invocation.MissingSource
FAILED tests/optim/test_m2_first_e1_driver.py::test_recovery_cap_evidence_identifies_the_observed_reset_event | sketch2sim.optim.m2_invocation.MissingSource
FAILED tests/optim/test_m2_first_e1_driver.py::test_session_must_be_the_registered_object_before_open_or_spend | sketch2sim.optim.m2_invocation.MissingSource
FAILED tests/optim/test_m2_first_e1_driver.py::test_similar_material_objects_cannot_replace_the_single_authorized_grant | sketch2sim.optim.m2_invocation.MissingSource
FAILED tests/optim/test_m2_first_e1_driver.py::test_measured_heater_duty_difference_preserves_the_negative_paid_row | sketch2sim.optim.m2_invocation.MissingSource
FAILED tests/optim/test_m2_run6_evidence.py::test_only_producer_base_and_registered_inputs_can_supply_the_study | sketch2sim.optim.m2_invocation.MissingSource
FAILED tests/optim/test_m2_run6_evidence.py::test_two_public_standin_purposes_preserve_d15_and_paid_accounting | AssertionError [Q5]
FAILED tests/optim/test_m2_run6_evidence.py::test_verified_host_declarations_do_not_import_historical_science_into_m2 | FileNotFoundError (WinError 3)
FAILED tests/optim/test_m2_run6_evidence.py::test_historical_verdict_is_independent_of_downstream_plan_compatibility | sketch2sim.optim.m2_invocation.MissingSource
FAILED tests/optim/test_m2_run6_evidence.py::test_exact_run6_planner_editions[old-catalogue-old-capex-first_e1] | sketch2sim.optim.m2_invocation.MissingSource
FAILED tests/optim/test_m2_run6_evidence.py::test_exact_run6_planner_editions[study-catalogue-study-capex-first_e1] | sketch2sim.optim.m2_invocation.MissingSource
FAILED tests/optim/test_m2_run6_evidence.py::test_changed_run6_planner_source_prevents_reconstruction[e1_wrong_source] | AssertionError [Q3]
FAILED tests/optim/test_m2_run6_evidence.py::test_a_later_unqualified_source_keeps_its_historical_verdict | AssertionError [Q3]
FAILED tests/optim/test_nominal_report.py::test_f1_to_f2_finished_report_with_measured_pairs[0] | FileNotFoundError (WinError 3; path length 486)
FAILED tests/optim/test_nominal_report.py::test_f1_to_f2_finished_report_with_measured_pairs[1] | FileNotFoundError (WinError 3; path length 486)
FAILED tests/optim/test_nominal_report.py::test_f1_to_f2_finished_report_with_measured_pairs[2] | FileNotFoundError (WinError 3; path length 486)
FAILED tests/optim/test_nominal_report.py::test_pre_phase_one_no_reference | FileNotFoundError (WinError 3; path length 486)
FAILED tests/optim/test_nominal_report.py::test_stale_f1_delivery_or_changed_ledger_cannot_replace_report | FileNotFoundError (WinError 3; path length 486)
FAILED tests/optim/test_nominal_report.py::test_report_only_finance_rerender_costs_no_solve_or_change_to_f1 | FileNotFoundError (WinError 3; path length 486)
FAILED tests/optim/test_nominal_report.py::test_foreign_cold_metrics_cannot_be_rendered_with_true_index | FileNotFoundError (WinError 3; path length 486)
FAILED tests/optim/test_nominal_report.py::test_w9_matrix_is_content_addressed_and_weight_rerender_preserves_it | FileNotFoundError (WinError 3; path length 486)
FAILED tests/optim/test_nominal_report.py::test_aggregate_only_historical_report_uses_f1_producing_identity | FileNotFoundError (WinError 3; path length 486)
FAILED tests/optim/test_nominal_report.py::test_reopened_terminal_with_no_new_rows_cannot_publish_a_finished_report | FileNotFoundError (WinError 3; path length 486)
FAILED tests/optim/test_nominal_report.py::test_external_candidate_attempt_and_selection_retrievable_from_published_receipt | FileNotFoundError (WinError 206; path length 252)
FAILED tests/optim/test_nominal_report.py::test_unknown_verified_emission_breakdown_remains_unknown_in_published_report | FileNotFoundError (WinError 3; path length 486)
FAILED tests/optim/test_nominal_report.py::test_unresolved_fronts_retain_the_actual_e3_pair_evidence[insufficient_calibration] | FileNotFoundError (WinError 3; path length 486)
FAILED tests/optim/test_nominal_report.py::test_unresolved_fronts_retain_the_actual_e3_pair_evidence[estimator_sensitive] | FileNotFoundError (WinError 3; path length 486)
FAILED tests/optim/test_nominal_report.py::test_unresolved_fronts_retain_the_actual_e3_pair_evidence[incomplete_evidence] | FileNotFoundError (WinError 3; path length 486)
FAILED tests/optim/test_nominal_report.py::test_report_status_distinguishes_an_old_intact_bundle_from_new_front_and_retry | FileNotFoundError (WinError 3; path length 486)
FAILED tests/optim/test_nominal_report.py::test_bound_prior_sources_survive_a_later_base_and_reject_unrelated_current_inputs | FileNotFoundError (WinError 3; path length 486)
FAILED tests/optim/test_nominal_report.py::test_direct_historical_source_bytes_require_independent_producing_pins | FileNotFoundError (WinError 3; path length 486)
FAILED tests/optim/test_nominal_report.py::test_rendered_native_conventions_from_a_real_f1_front_and_stored_w9_attempts[-2.5-True] | FileNotFoundError (Errno 2; path length 260)
FAILED tests/optim/test_nominal_report.py::test_rendered_native_conventions_from_a_real_f1_front_and_stored_w9_attempts[200.0-False] | FileNotFoundError (Errno 2; path length 260)
FAILED tests/optim/test_nominal_report.py::test_recheck_only_relevant_c0_claims_at_the_report_commit[producer_base_key] | FileNotFoundError (WinError 3; path length 486)
FAILED tests/optim/test_nominal_report.py::test_recheck_only_relevant_c0_claims_at_the_report_commit[selected_snapshot] | FileNotFoundError (WinError 3; path length 486)
FAILED tests/optim/test_nominal_report.py::test_recheck_only_relevant_c0_claims_at_the_report_commit[unrelated_invocation] | FileNotFoundError (WinError 3; path length 486)
FAILED tests/optim/test_nominal_report.py::test_c0_can_replace_its_manifest_while_f2_reads_the_open_generation | FileNotFoundError (WinError 3; path length 486)
FAILED tests/optim/test_nominal_report.py::test_archived_legacy_sources_remain_available_on_a_frozen_weight_only_presentation | FileNotFoundError (WinError 3; path length 486)
FAILED tests/optim/test_nominal_report.py::test_report_status_rechecks_original_case_with_intact_delivered_copies[replaced] | FileNotFoundError (WinError 3; path length 486)
FAILED tests/optim/test_nominal_report.py::test_report_status_rechecks_original_case_with_intact_delivered_copies[missing] | FileNotFoundError (WinError 3; path length 486)
FAILED tests/optim/test_nominal_report.py::test_report_status_rechecks_original_case_with_intact_delivered_copies[earlier_receipt] | FileNotFoundError (WinError 3; path length 486)
FAILED tests/optim/test_nominal_report.py::test_actual_report_names_weight_convention_and_arithmetic_coverage | FileNotFoundError (WinError 3; path length 486)
FAILED tests/optim/test_nominal_report.py::test_regular_report_lists_every_linear_only_subject_and_affected_objective | FileNotFoundError (WinError 3; path length 486)
FAILED tests/optim/test_nominal_report.py::test_cold_negative_slack_keeps_its_sign_and_units_at_zero_official_width | FileNotFoundError (WinError 3; path length 486)
FAILED tests/optim/test_nominal_report.py::test_report_and_basis_show_the_estimate_bound_to_the_stored_study | FileNotFoundError (WinError 3; path length 486)
FAILED tests/optim/test_nominal_report.py::test_reactor_shell_pair_survives_missing_plant_capex_and_no_front[representative] | FileNotFoundError (WinError 3; path length 500)
FAILED tests/optim/test_nominal_report.py::test_reactor_shell_pair_survives_missing_plant_capex_and_no_front[historical] | FileNotFoundError (WinError 3; path length 500)
FAILED tests/optim/test_nominal_report.py::test_reactor_shell_pair_survives_missing_plant_capex_and_no_front[gap_source] | FileNotFoundError (WinError 3; path length 500)
FAILED tests/optim/test_nominal_report.py::test_reactor_shell_pair_survives_missing_plant_capex_and_no_front[wrong_ratio] | FileNotFoundError (WinError 3; path length 500)
FAILED tests/optim/test_nominal_report.py::test_reactor_shell_pair_survives_missing_plant_capex_and_no_front[hydraulic_source] | FileNotFoundError (WinError 3; path length 500)
FAILED tests/optim/test_pareto_run.py::test_finish_and_repeat_stopped_e3[0] | FileNotFoundError (WinError 3; path length 496)
FAILED tests/optim/test_pareto_run.py::test_finish_and_repeat_stopped_e3[1] | FileNotFoundError (WinError 3; path length 496)
FAILED tests/optim/test_pareto_run.py::test_finish_and_repeat_stopped_e3[2] | FileNotFoundError (WinError 3; path length 496)
FAILED tests/optim/test_pareto_run.py::test_cli_reports_the_estimate_used_by_f2[None] | FileNotFoundError (WinError 3; path length 496)
FAILED tests/optim/test_pareto_run.py::test_cli_reports_the_estimate_used_by_f2[verified] | FileNotFoundError (WinError 3; path length 496)
FAILED tests/optim/test_pareto_run.py::test_cli_reports_the_estimate_used_by_f2[research] | FileNotFoundError (WinError 3; path length 496)
FAILED tests/optim/test_pareto_run.py::test_early_budget_and_reopened_search_are_distinct | FileNotFoundError (WinError 3; path length 496)
FAILED tests/optim/test_pareto_run.py::test_weight_only_cli_uses_named_c0_snapshot_for_legacy_record | FileNotFoundError (WinError 3; path length 496)
FAILED tests/optim/test_pareto_run.py::test_missing_f2_source_retains_verified_f1_and_retries | FileNotFoundError (WinError 3; path length 496)
FAILED tests/optim/test_pareto_run.py::test_reads_d12_edits_from_the_producing_base_only | FileNotFoundError (WinError 3; path length 496)
FAILED tests/optim/test_pareto_run.py::test_interrupted_f2_report_can_be_retried_from_the_same_costed_ledger | FileNotFoundError (WinError 3; path length 496)
FAILED tests/optim/test_pareto_run.py::test_concurrent_c0_registration_and_paid_completion_survive | FileNotFoundError (WinError 3; path length 496)
FAILED tests/optim/test_pareto_run.py::test_newer_root_basis_cannot_replace_historical_case[True-True] | FileNotFoundError (WinError 3; path length 496)
FAILED tests/optim/test_pareto_run.py::test_interrupted_weight_rerender_identifies_old_report_and_realigns | FileNotFoundError (WinError 3; path length 496)
FAILED tests/optim/test_pareto_run.py::test_first_historical_report_uses_checked_m2_source_paths | FileNotFoundError (WinError 3; path length 496)
FAILED tests/optim/test_pareto_run.py::test_old_report_keeps_its_front_identity_when_source_archive_is_unavailable | FileNotFoundError (WinError 3; path length 496)
FAILED tests/optim/test_pareto_run.py::test_d12_stage_count_uses_the_declared_typed_column_member | FileNotFoundError (WinError 3; path length 496)
FAILED tests/optim/test_scenario_evidence.py::test_receipt_pins_matrix_and_reloads_without_new_assessment | FileNotFoundError (WinError 3; path length 546)
FAILED tests/optim/test_scenario_evidence.py::test_distinct_source_and_target_receipt_survives_replacement | FileNotFoundError (WinError 3; path length 566)
FAILED tests/optim/test_scenario_evidence.py::test_all_three_tolerances_change_observed_feasibility_and_report_choices | FileNotFoundError (WinError 3; path length 564)
FAILED tests/optim/test_scenario_evidence.py::test_previous_native_receipt_is_retrievable_without_inheriting_old_acceptance | FileNotFoundError (WinError 3; path length 566)
FAILED tests/optim/test_scenario_evidence.py::test_qualified_study_keeps_its_original_bytes_through_portable_w9_receipt | FileNotFoundError (WinError 3; path length 570)
FAILED tests/optim/test_scenario_evidence.py::test_scoped_tray_receipt_replays_the_verified_e1_configuration[C0-0.2] | FileNotFoundError (Errno 2; path length 260) | not in 458b060's entry; named in 31.1, item 4
FAILED tests/optim/test_scenario_evidence.py::test_scoped_tray_receipt_replays_the_verified_e1_configuration[C0-0.3] | FileNotFoundError (Errno 2; path length 260) | not in 458b060's entry; named in 31.1, item 4
FAILED tests/optim/test_scenario_evidence.py::test_genuine_lost_cold_save_reports_only_its_ledger_subtotal_through_f2 | FileNotFoundError (WinError 3; path length 518)
FAILED tests/optim/test_scenario_evidence.py::test_received_legacy_time_binds_original_pre_run_code_and_ledger[567b0d5feb8dc8adca0cbb40ed920888e5f6ad1a663f281afb2d5a375b7ae637-0.4-e1_candidate-True] | FileNotFoundError (Errno 2; path length 262)
FAILED tests/optim/test_scenario_evidence.py::test_received_legacy_time_binds_original_pre_run_code_and_ledger[d9b81af864a84f755e9ea381429b651daef2faf0b21241f0310b3c1b2eb75cf9-0.4-e1_candidate-True] | FileNotFoundError (Errno 2; path length 262)
FAILED tests/optim/test_scenario_run.py::test_recost_from_reported_case_then_reuse_without_another_calculation | FileNotFoundError (WinError 3; path length 266)
FAILED tests/optim/test_scenario_run.py::test_unfunded_e2_is_deferred_without_new_attempt_or_solve[absent] | FileNotFoundError (WinError 3; path length 266)
FAILED tests/optim/test_scenario_run.py::test_unfunded_e2_is_deferred_without_new_attempt_or_solve[reserved] | FileNotFoundError (WinError 3; path length 266)
FAILED tests/optim/test_scenario_run.py::test_unfunded_e2_is_deferred_without_new_attempt_or_solve[wrong_readiness] | FileNotFoundError (WinError 3; path length 266)
FAILED tests/optim/test_scenario_run.py::test_unfunded_e2_is_deferred_without_new_attempt_or_solve[stop] | FileNotFoundError (WinError 3; path length 266)
FAILED tests/optim/test_scenario_run.py::test_altered_or_wrong_case_packet_cannot_supply_a_stage_result | FileNotFoundError (WinError 3; path length 498)
FAILED tests/optim/test_scenario_run.py::test_normal_native_import_and_persistent_consumer_without_a_native_allowance | FileNotFoundError (WinError 3; path length 266)
FAILED tests/optim/test_scenario_run.py::test_conflicting_attempt_and_foreign_or_unknown_request_preserve_history | FileNotFoundError (WinError 3; path length 266)
FAILED tests/optim/test_scenario_run.py::test_all_missing_stage_data_are_visible_and_changed_generation_refuses | FileNotFoundError (WinError 3; path length 498)
FAILED tests/optim/test_scenario_run.py::test_old_front_refuses_a_newly_installed_presentation | FileNotFoundError (WinError 3; path length 266)
FAILED tests/optim/test_scenario_run.py::test_recover_interrupted_import_and_keep_first_observation | AssertionError [Q6]
FAILED tests/optim/test_scenario_run.py::test_elapsed_work_can_spend_the_reserved_interval_before_recost | FileNotFoundError (WinError 3; path length 266)
FAILED tests/optim/test_scenario_run.py::test_subject_from_other_case_and_substituted_economics_are_not_reused | FileNotFoundError (WinError 3; path length 266)
FAILED tests/optim/test_scenario_run.py::test_time_release_covers_all_unassessed_tied_candidates | FileNotFoundError (WinError 3; path length 266)
FAILED tests/optim/test_scenario_run.py::test_busy_source_and_replaced_relevant_register_cannot_publish | FileNotFoundError (WinError 3; path length 266)
FAILED tests/optim/test_scenario_run.py::test_empty_verified_cohort_costs_nothing | FileNotFoundError (WinError 3; path length 498)
FAILED tests/optim/test_scenario_run.py::test_an_authenticated_read_of_the_wrong_stage_count_cannot_be_admitted | FileNotFoundError (WinError 3; path length 266)
FAILED tests/optim/test_scenario_run.py::test_matching_numerics_cannot_admit_a_substituted_first_economic_plan | FileNotFoundError (WinError 3; path length 266)
FAILED tests/optim/test_scenario_run.py::test_scoped_e2_reuse_needs_no_design_basis_or_second_assessment | FileNotFoundError (WinError 3; path length 266)
FAILED tests/optim/test_scenario_run.py::test_unproved_historical_register_keeps_a_missing_source_record | FileNotFoundError (WinError 3; path length 498)
FAILED tests/optim/test_scenario_run.py::test_native_packet_cannot_become_two_measurements_and_distinct_run_is_retained | FileNotFoundError (WinError 3; path length 266)
FAILED tests/optim/test_scenario_run.py::test_interrupted_e2_has_item_time_and_only_unfinished_cost_on_retry | AssertionError [Q7]
FAILED tests/optim/test_scenario_run.py::test_pinned_packet_restoration_and_private_snapshot_survive_external_disappearance | FileNotFoundError (WinError 3; path length 266)
FAILED tests/optim/test_scenario_run.py::test_last_physical_recheck_preserves_sealed_attempt_after_replacement | FileNotFoundError (WinError 3; path length 266)
FAILED tests/optim/test_scenario_run.py::test_sealed_e2_with_interrupted_timing_keeps_its_charge_and_unknown_duration | AssertionError [Q8]
FAILED tests/optim/test_scenario_run.py::test_overlapping_native_import_retries_one_measured_source | AssertionError [Q9]
FAILED tests/optim/test_scenario_run.py::test_f2_and_offline_reuse_keep_an_unproven_old_e2_attempt_unassessed | FileNotFoundError (WinError 206; path length 252)
FAILED tests/optim/test_scenario_run.py::test_real_observer_through_phase_one_f1_native_inventory_w9_and_f2 | FileNotFoundError (WinError 3; path length 518)
FAILED tests/optim/test_scenario_run.py::test_dispatcher_reconstructs_full_study_binding_from_signed_tray_control | FileNotFoundError (WinError 3; path length 276)
FAILED tests/optim/test_scenario_run.py::test_full_study_register_dispatches_only_the_free_condenser_comparison | FileNotFoundError (WinError 3; path length 498)
ERROR tests/optim/test_capex_gap_reporting.py::test_w9_and_first_f2_refuse_c0_reassignment_after_a_proven_scope[same-bytes-another-path] | FileNotFoundError (WinError 3; path length 266)
ERROR tests/optim/test_capex_gap_reporting.py::test_w9_and_first_f2_refuse_c0_reassignment_after_a_proven_scope[different-bytes-and-path] | FileNotFoundError (WinError 3; path length 266)
ERROR tests/optim/test_capex_gap_reporting.py::test_first_f2_and_w9_read_relocated_w9_register_under_its_original_identity[all] | FileNotFoundError (WinError 3; path length 266)
ERROR tests/optim/test_capex_gap_reporting.py::test_first_f2_and_w9_read_relocated_w9_register_under_its_original_identity[digest] | FileNotFoundError (WinError 3; path length 266)
ERROR tests/optim/test_capex_gap_reporting.py::test_first_f2_and_w9_read_relocated_w9_register_under_its_original_identity[neither] | FileNotFoundError (WinError 3; path length 266)
ERROR tests/optim/test_capex_gap_reporting.py::test_unrelated_w9_scope_does_not_supply_register_evidence | FileNotFoundError (WinError 3; path length 266)
```

- The skipped tests (29.1, item 4; 31.1, item 7), as pytest 9.2.0 prints them with `-rs --no-fold-skipped`: one line per test, its full name, then ` - ` and its reason, which pytest begins with `Skipped: `.

```text
SKIPPED tests/optim/test_full_study_store_regression_receipt.py::test_historical_science_is_preserved_and_the_one_use_account_stays_ineligible - Skipped: archived first-E1 receipt is absent from this checkout
SKIPPED tests/optim/test_nominal_report.py::test_local_renderer_brushes_linked_subjects_and_resets - Skipped: the optional Node CLI is needed to exercise the client-side brushes
SKIPPED tests/optim/test_nominal_report.py::test_reactor_shell_pair_survives_missing_plant_capex_and_no_front[qualified_staging] - Skipped: additional integration case requires the locally staged qualification register
SKIPPED tests/optim/test_screening_engine.py::test_the_chain_engine_equals_the_bench_engine_on_the_stored_bench_point - Skipped: the stored bench point (row S1 and run 6's base folder) is not on this machine
SKIPPED tests/optim/test_spec_loop_command.py::test_agents_on_without_the_harness_is_refused_before_any_stage - Skipped: B-S2's harness is on this tree (an integrated tree): the refusal it tests cannot happen here (amendment 12, 12.3, B-S1, item 7)
SKIPPED tests/paper/test_pack_run.py::test_a_link_inside_the_folder_is_refused - Skipped: this machine does not let the test make a symbolic link
```

### da2e270 (with `-rfEs --no-fold-skipped --tb=line`): 10654 passed, 123 failed, 6 skipped, 6 errors

- Commit: da2e270a0b5f499a6e4fcaf20aa90e5e55032fa7, a build of Fri 06:56, made at 06:56:01 UTC: the head of `sprint/int-gen-1` from the look of 06:58 UTC on Fri 4 Dec (at the look of 06:48 it was still d84b70b) to the look of 07:46 UTC, and so at the fetch of 07:08 UTC before the start; at the look of 07:51 UTC the head was b9885b6, the night build of 07:43 (78.2, item 1). Amendment 76 (06:57) names it, the build for the third try of whole cs4 (76.1, item 1: "No marker stood on machine A, so it is no night build."). C-R's marker named its timing search from 02:05 UTC; this round waited for the marker's end (62.4, items 4 and 7). It is ten merges on d84b70b, committed 06:48:57 to 06:56:01 UTC, of `sprint/dec7` at 587582d and of `sprint/a-s1-launcher` at ba34ce1, `sprint/a-s2-screening-capex` at be88332, `sprint/a-s3-correction` at 79bda2f, `sprint/b-s1-spec-loop` at bb98565 and at 4a87a1f, `sprint/b-s2-agents` at 7572d6d and at ad1ecf2, `sprint/p-s1-paper-tools` at 5cc67bf and `sprint/r-s1-steps` at c8e98ab; their messages say the suites of this build run on machine C. It holds d84b70b and a34da17, the two heads that got no round here, 6da4cf3, this runner's last result, and the commits that 76.1 names, R-S1's c8e98ab, B-S1's 3a8fd44 and 8fac9da and B-S2's ad1ecf2 (`git merge-base --is-ancestor`), with 143 commits since 6da4cf3 that are not merges (37 since d84b70b). 64 files differ from 6da4cf3 (23 added, 41 changed): 35 under `docs/optimization` (21 of them added: `briefs/FIRST_ATTEMPT_RISKS.md` and, under `progress/`, ten lists of SHA-256 values, eight of B-S1's, one of A-S1's and one of B-S2's, and ten byte copies of files from B-S1's two runs for NG3, five from `B-S1_ng3_20261204T0101Z` and five from `B-S1_ng3_20261204T0257Z`); 14 under `sketch2sim/optim`, all changed: `agents/basis_agent.py`, `agents/instructions/basis.md`, `evaluator.py`, `hysys/session.py`, `reaction_step.py`, `record_check.py`, `step_defaults.csv` and, under `spec_loop/`, `answers.py`, `case.py`, `d0_driver.py`, `free_rounds.py`, `instructions/builder.md`, `stage.py` and `values_agent.py`; 15 under `tests/optim`: `test_a4_correction.py`, `test_agents_basis.py`, `test_reaction_step.py`, `test_record_check.py`, `test_screening_engine.py`, `test_spec_loop_answers_check.py`, `test_spec_loop_case.py`, `test_spec_loop_composition_wiring.py`, `test_spec_loop_d0_driver.py`, `test_spec_loop_free_rounds.py`, `test_spec_loop_long_order.py`, `test_spec_loop_stage.py`, `test_spec_loop_values_agent.py` and the added `test_run_search_recycle.py` and `test_spec_loop_free_rounds_history.py` (`git diff --name-status 6da4cf3 da2e270`). It adds two test files, and nothing under `tools` or `tests/paper` changes. pytest used its default temp folder, `C:\Users\JSP\AppData\Local\Temp\pytest-of-JSP\pytest-170` as the messages show. `git status` of the run folder: detached at that commit and clean, before and after the run.
- Flags: `-rfEs --no-fold-skipped --tb=line`, without `--basetemp`.
- Read before the run (fetch at 07:08 UTC): `sprint/dec7` at 00d8829, with amendment 76 (06:57), which does not tell the suite runner to stop and gives it no task. 76.1, item 4: the advising session's full suite of this build runs on machine A since 06:56:30 and ends at about 07:38; "The next amendment gives its reading against d84b70b". This entry compares with 6da4cf3, this runner's last result, and with 458b060's entry. At the fetch after the run (07:56 UTC), `sprint/dec7` was at 957399b, with amendment 77 (07:39): the advising session's full suite of this build on machine A, 06:56:30 to 07:38:01, "10759 passed, 24 failed, 6 skipped, no error", and against its suite of d84b70b "no new failure, no new error, the same 24 names, 47 tests more, all passed" (77.1); the third try of whole cs4 from this build is released (77.2) and started on machine B at 07:43:10 (78.1, item 2). Amendment 78 (07:50) names the night build b9885b6, which this runner takes after this round (78.2, item 3).
- C-R's marker `logs\notes_C\HYSYS_IN_USE_C-R.md`: it still stood at the look of 06:58 UTC; absent at the look of 07:08 UTC and again at 07:08:14 UTC, before the start, and at each look during the run, every 5 minutes from 07:16 to 07:51 UTC. No Python process and no HYSYS process was running on machine C when the run started (process list with command lines, read at 07:08:14 UTC, before the start).
- `tools\bench\cs4_settings\optim_settings.xlsx`: it exists in the run folder, and git tracks it at this commit (checked at 07:08 UTC).
- Start: 2026-12-04 07:08:29 UTC. End: 2026-12-04 07:55:59 UTC. Both read from the clock by the command line.
- pytest's last line: `123 failed, 10654 passed, 6 skipped, 257 warnings, 6 errors in 2841.74s (0:47:21)`. Exit code 1. Tests counted: 10789, against 10629 in 6da4cf3: 160 more, as many as the test cases that the fifteen changed test files declare beyond 6da4cf3 (see "Test files" below); passed rose by 160, and failed, skipped and errors are unchanged. The run shows no xfailed, xpassed or deselected test.
- Against the last result, 6da4cf3 (a build of Fri 00:49 that amendment 61 names; a34da17 and d84b70b, the builds between, got no round here):
  - New failures: none.
  - New errors: none.
  - Gone: none.
  - Changed: none. The 129 are the same tests as in 6da4cf3, with the same status and exception class. Two `AssertionError` texts differ from 6da4cf3, each only in a part that changes from run to run: Q7 in the temp folder's number (its quote, cut at 200 characters, ends in `pytest-16` there, of `pytest-169`, and in `pytest-17` here, of `pytest-170`), and Q9 in the address of an object.
  - So no test fails or errs here that did not fail or err on 6da4cf3.
- Against 458b060's entry and the two tests of 31.1, item 4 (24.5, item 6; 31.1, item 4). This is this runner's comparison of the lists; it judges nothing and reads no `PARTS.md`.
  - Failed or erring here and not in 458b060's entry: 2 failed tests, the two that 31.1, item 4, names; no error. How each ends: `tests/optim/test_scenario_evidence.py::test_scoped_tray_receipt_replays_the_verified_e1_configuration[C0-0.2]`: `FileNotFoundError: [Errno 2] No such file or directory`, raised at `tempfile.py:255` of Python 3.13; the path it names is 260 characters long and lies under pytest's temp folder, `C:\Users\JSP\AppData\Local\Temp\pytest-of-JSP\pytest-170\`. `[C0-0.3]`: the same error, raised at the same place; its path is 260 characters long, under the same temp folder.
  - In 458b060's entry and neither failed nor erring here: 2, the same two as on efd0b15 to 6da4cf3: `tests/optim/test_agents_basis.py::test_until_the_fold_is_built_each_return_found_stops_by_d0s_name` and `tests/optim/test_run_search.py::test_a_flat_plain_base_end_to_end_through_f1_and_f2[True]`.
- Skipped: 6, the same 6 tests as on 6da4cf3, b7c9242 and 1552ec5, with the same reasons. Their list follows the list of failed and erring tests, at the end of this entry.
- Test files: this build changes thirteen test files under `tests/optim` and adds two, `test_run_search_recycle.py` and `test_spec_loop_free_rounds_history.py` (all fifteen named under "Commit" above; `git diff --name-status 6da4cf3 da2e270 -- tests`). Read from the diffs' text, the fifteen add 98 test functions and remove 2: `test_a4_correction.py` adds 16 (A-S3's 1d9459f); `test_agents_basis.py` adds 9 (B-S2's ad1ecf2); `test_reaction_step.py` adds 28 and removes `test_an_unreachable_limit_is_not_met_and_no_error` (R-S1's 4c701b6, 39f3714 and 23041be); `test_record_check.py` adds 1 and the added `test_run_search_recycle.py` holds 3 (both A-S1's 6ece0e7); `test_screening_engine.py` adds 7 (A-S2's 9d0381f); `test_spec_loop_answers_check.py` adds 5, `test_spec_loop_d0_driver.py` 2 and `test_spec_loop_long_order.py` 3 (all B-S1's 8fac9da); `test_spec_loop_case.py` adds 4 (B-S1's 3a8fd44 and 8fac9da); `test_spec_loop_composition_wiring.py` adds 1 and `test_spec_loop_stage.py` 3 (both B-S1's a080676); `test_spec_loop_free_rounds.py` adds 3 and removes `test_set_cap_out_of_range_costs_a_try_and_in_range_is_written` (B-S1's a080676, 09f3dda, bf9fd1e and 3a8fd44); the added `test_spec_loop_free_rounds_history.py` holds 10 (B-S1's 09f3dda); `test_spec_loop_values_agent.py` adds 3 (B-S1's a080676 and 3a8fd44). Counted with their `parametrize` lists, from the files' text at both commits (by a script of this runner's that parses the text and imports nothing), the fifteen declare 160 test cases more than at 6da4cf3: 76 more in `test_reaction_step.py`, 28 in `test_a4_correction.py`, 9 in `test_screening_engine.py`, 4 in `test_spec_loop_long_order.py`, and in each of the other eleven as many as its test functions rose by. The count rose by 160. No test of these fifteen files failed or erred, here or in 6da4cf3, and neither removed test is in a list of 6da4cf3; one test of `test_screening_engine.py`, `test_the_chain_engine_equals_the_bench_engine_on_the_stored_bench_point`, is skipped here as in 6da4cf3, with the same reason. With no test new, gone or changed against 6da4cf3, and failed, skipped and errors unchanged, every added test passed; pytest's `-q` prints no names of passed tests, so this entry does not name them. This runner ran no file alone.
- Where they are. All 129 failed and erring tests (123 failed, 6 errors) are in `tests\optim`; none is in `tests\paper`. Of the 6 skipped, 5 are in `tests\optim` and 1 in `tests\paper`.

| File | 6da4cf3: failed | 6da4cf3: errors | da2e270: failed | da2e270: errors |
|---|---|---|---|---|
| tests/optim/test_capex_gap_reporting.py | 5 | 6 | 5 | 6 |
| tests/optim/test_m2_deferred_run3.py | 3 |  | 3 |  |
| tests/optim/test_m2_first_e1_attempt3.py | 1 |  | 1 |  |
| tests/optim/test_m2_first_e1_attestation.py | 5 |  | 5 |  |
| tests/optim/test_m2_first_e1_driver.py | 7 |  | 7 |  |
| tests/optim/test_m2_run6_evidence.py | 8 |  | 8 |  |
| tests/optim/test_nominal_report.py | 37 |  | 37 |  |
| tests/optim/test_pareto_run.py | 17 |  | 17 |  |
| tests/optim/test_scenario_evidence.py | 10 |  | 10 |  |
| tests/optim/test_scenario_run.py | 30 |  | 30 |  |
| Total | 123 | 6 | 123 | 6 |

- The exception at the end: `FileNotFoundError` 102 (96 failed, 6 errors); `AssertionError` 15; `sketch2sim.optim.m2_invocation.MissingSource` 12. The `FileNotFoundError` codes:
  - WinError 3: 94 (the paths named are 266 to 570 characters long; one message names no path);
  - Errno 2: 6 (four paths of 260 characters, two of 262);
  - WinError 206: 2 (252 characters).
- 105 of the 129 end in a `FileNotFoundError` or in an `AssertionError` that quotes WinError 3: the same 105 tests as on 6da4cf3, b7c9242, 1552ec5, 0e9d433, edd73ed, d9b1d79, b8e6c0f, 2ee713c, 8503fe8, 9c49c86, 3fc8dc1, 11c0149 and 325d136. 104 of them name a path of 252 to 570 characters; one names no path (`tests/optim/test_m2_run6_evidence.py::test_verified_host_declarations_do_not_import_historical_science_into_m2`, WinError 3 at `sketch2sim\optim\m2_invocation.py:76`).
- The `AssertionError` texts. They are numbered within this entry, cut at the first 200 characters and taken from the E lines of the final exception; `\n` stands for a line break.

```text
Q1 (4: 1 failed at tests\optim\test_m2_first_e1_attestation.py:451, 1 failed at tests\optim\test_m2_first_e1_attestation.py:610, 1 failed at tests\optim\test_m2_first_e1_attestation.py:633, 1 failed at tests\optim\test_m2_first_e1_attestation.py:696): AssertionError: first-e1: Run 6 historical acceptance is retained; unqualified M2 planning source: sketch2sim/optim/completion_exec.py
Q2 (3: 3 failed at tests\optim\test_m2_deferred_run3.py:231): AssertionError: Traceback (most recent call last):\n  File "C:\work\wt_c_suites_run\tests\optim\test_m2_deferred_run3.py", line 15, in <module>\n    import pytest\nModuleNotFoundError: No module named
Q3 (2: 1 failed at tests\optim\test_m2_run6_evidence.py:678, 1 failed at tests\optim\test_m2_run6_evidence.py:694): AssertionError: Regex pattern did not match.\nExpected regex: 'unqualified M2 planning source: sketch2sim/optim/spec_manifest.py'\nActual message: 'Run 6 historical acceptance is retained; unqualified
Q4 (1: 1 failed at tests\optim\test_m2_first_e1_attestation.py:549): AssertionError: assert 'fresh paid evaluation on an empty ledger' in 'first-e1: Run 6 historical acceptance is retained; unqualified M2 planning source: sketch2sim/optim/completion_exec.py\n'\n+  wher
Q5 (1: 1 failed at tests\optim\test_m2_run4_evidence.py:1061): AssertionError: assert 'D15 accepted-base identity' in 'first-e1: Run 6 historical acceptance is retained; unqualified M2 planning source: sketch2sim/optim/completion_exec.py\n'\n+  where 'first-e1: R
Q6 (1: 1 failed at tests\optim\test_scenario_run.py:402): AssertionError: Regex pattern did not match.\nExpected regex: 'fixture interruption'\nActual message: "[WinError 3] 系统找不到指定的路径。: 'C:\\\\Users\\\\JSP\\\\AppData\\\\Local\\\\Temp\\\\pytest-of-JSP\\\\pyt
Q7 (1: 1 failed at tests\optim\test_scenario_run.py:724): AssertionError: Regex pattern did not match.\nExpected regex: 'did not return'\nActual message: "[WinError 3] 系统找不到指定的路径。: 'C:\\\\Users\\\\JSP\\\\AppData\\\\Local\\\\Temp\\\\pytest-of-JSP\\\\pytest-17
Q8 (1: 1 failed at tests\optim\test_scenario_run.py:829): AssertionError: Regex pattern did not match.\nExpected regex: 'completion time'\nActual message: "[WinError 3] 系统找不到指定的路径。: 'C:\\\\Users\\\\JSP\\\\AppData\\\\Local\\\\Temp\\\\pytest-of-JSP\\\\pytest-1
Q9 (1: 1 failed at tests\optim\test_scenario_run.py:867): assert False\n+  where False = wait(timeout=15)\n+    where wait = <threading.Event at 0x2e0ca922450: unset>.wait
```

- Every failed test and every error, by its full name, with its exception and the quote of an `AssertionError`. "new" marks a test that did not fail or err in 6da4cf3; no line here has it. "not in 458b060's entry" marks a test that 458b060's entry does not hold, with the amendment that names it.

```text
FAILED tests/optim/test_capex_gap_reporting.py::test_f2_and_w9_identify_the_same_search_register_and_replay_it | FileNotFoundError (WinError 3; path length 486)
FAILED tests/optim/test_capex_gap_reporting.py::test_later_gap_in_an_unpinned_run_root_cannot_establish_search_evidence | FileNotFoundError (WinError 3; path length 518)
FAILED tests/optim/test_capex_gap_reporting.py::test_legacy_no_gap_still_reports_and_refuses_a_later_addition | FileNotFoundError (WinError 3; path length 486)
FAILED tests/optim/test_capex_gap_reporting.py::test_legacy_w9_replays_a_sealed_assessment_after_a_later_gap | FileNotFoundError (WinError 3; path length 266)
FAILED tests/optim/test_capex_gap_reporting.py::test_a_gap_present_at_the_original_search_survives_w9_only_recovery | FileNotFoundError (WinError 3; path length 266)
FAILED tests/optim/test_m2_deferred_run3.py::test_fresh_process_import_boundary[first-e1] | AssertionError [Q2]
FAILED tests/optim/test_m2_deferred_run3.py::test_fresh_process_import_boundary[verify-first] | AssertionError [Q2]
FAILED tests/optim/test_m2_deferred_run3.py::test_fresh_process_import_boundary[producer-first] | AssertionError [Q2]
FAILED tests/optim/test_m2_first_e1_attempt3.py::test_third_science_and_m2_spend_the_same_c0_point_only_once | sketch2sim.optim.m2_invocation.MissingSource
FAILED tests/optim/test_m2_first_e1_attestation.py::test_public_one_paid_first_only_and_cross_study_import_and_repeat_refused | AssertionError [Q1]
FAILED tests/optim/test_m2_first_e1_attestation.py::test_ledger_inserted_after_preflight_is_rejected_under_its_lease | AssertionError [Q4]
FAILED tests/optim/test_m2_first_e1_attestation.py::test_unrelated_input_name_preserves_ordinary_run6_public_evaluation | AssertionError [Q1]
FAILED tests/optim/test_m2_first_e1_attestation.py::test_paid_comparison_uses_freshly_audited_readings | AssertionError [Q1]
FAILED tests/optim/test_m2_first_e1_attestation.py::test_ordinary_c0_writer_cannot_enter_during_paid_evaluation_or_terminal_accounting | AssertionError [Q1]
FAILED tests/optim/test_m2_first_e1_driver.py::test_first_e1_public_owner_pays_once_and_separate_terminal_can_only_read | sketch2sim.optim.m2_invocation.MissingSource
FAILED tests/optim/test_m2_first_e1_driver.py::test_stale_or_foreign_context_and_tampered_producer_do_not_reach_a_session | sketch2sim.optim.m2_invocation.MissingSource
FAILED tests/optim/test_m2_first_e1_driver.py::test_fixed_structure_refusal_keeps_no_paid_call | sketch2sim.optim.m2_invocation.MissingSource
FAILED tests/optim/test_m2_first_e1_driver.py::test_recovery_cap_evidence_identifies_the_observed_reset_event | sketch2sim.optim.m2_invocation.MissingSource
FAILED tests/optim/test_m2_first_e1_driver.py::test_session_must_be_the_registered_object_before_open_or_spend | sketch2sim.optim.m2_invocation.MissingSource
FAILED tests/optim/test_m2_first_e1_driver.py::test_similar_material_objects_cannot_replace_the_single_authorized_grant | sketch2sim.optim.m2_invocation.MissingSource
FAILED tests/optim/test_m2_first_e1_driver.py::test_measured_heater_duty_difference_preserves_the_negative_paid_row | sketch2sim.optim.m2_invocation.MissingSource
FAILED tests/optim/test_m2_run6_evidence.py::test_only_producer_base_and_registered_inputs_can_supply_the_study | sketch2sim.optim.m2_invocation.MissingSource
FAILED tests/optim/test_m2_run6_evidence.py::test_two_public_standin_purposes_preserve_d15_and_paid_accounting | AssertionError [Q5]
FAILED tests/optim/test_m2_run6_evidence.py::test_verified_host_declarations_do_not_import_historical_science_into_m2 | FileNotFoundError (WinError 3)
FAILED tests/optim/test_m2_run6_evidence.py::test_historical_verdict_is_independent_of_downstream_plan_compatibility | sketch2sim.optim.m2_invocation.MissingSource
FAILED tests/optim/test_m2_run6_evidence.py::test_exact_run6_planner_editions[old-catalogue-old-capex-first_e1] | sketch2sim.optim.m2_invocation.MissingSource
FAILED tests/optim/test_m2_run6_evidence.py::test_exact_run6_planner_editions[study-catalogue-study-capex-first_e1] | sketch2sim.optim.m2_invocation.MissingSource
FAILED tests/optim/test_m2_run6_evidence.py::test_changed_run6_planner_source_prevents_reconstruction[e1_wrong_source] | AssertionError [Q3]
FAILED tests/optim/test_m2_run6_evidence.py::test_a_later_unqualified_source_keeps_its_historical_verdict | AssertionError [Q3]
FAILED tests/optim/test_nominal_report.py::test_f1_to_f2_finished_report_with_measured_pairs[0] | FileNotFoundError (WinError 3; path length 486)
FAILED tests/optim/test_nominal_report.py::test_f1_to_f2_finished_report_with_measured_pairs[1] | FileNotFoundError (WinError 3; path length 486)
FAILED tests/optim/test_nominal_report.py::test_f1_to_f2_finished_report_with_measured_pairs[2] | FileNotFoundError (WinError 3; path length 486)
FAILED tests/optim/test_nominal_report.py::test_pre_phase_one_no_reference | FileNotFoundError (WinError 3; path length 486)
FAILED tests/optim/test_nominal_report.py::test_stale_f1_delivery_or_changed_ledger_cannot_replace_report | FileNotFoundError (WinError 3; path length 486)
FAILED tests/optim/test_nominal_report.py::test_report_only_finance_rerender_costs_no_solve_or_change_to_f1 | FileNotFoundError (WinError 3; path length 486)
FAILED tests/optim/test_nominal_report.py::test_foreign_cold_metrics_cannot_be_rendered_with_true_index | FileNotFoundError (WinError 3; path length 486)
FAILED tests/optim/test_nominal_report.py::test_w9_matrix_is_content_addressed_and_weight_rerender_preserves_it | FileNotFoundError (WinError 3; path length 486)
FAILED tests/optim/test_nominal_report.py::test_aggregate_only_historical_report_uses_f1_producing_identity | FileNotFoundError (WinError 3; path length 486)
FAILED tests/optim/test_nominal_report.py::test_reopened_terminal_with_no_new_rows_cannot_publish_a_finished_report | FileNotFoundError (WinError 3; path length 486)
FAILED tests/optim/test_nominal_report.py::test_external_candidate_attempt_and_selection_retrievable_from_published_receipt | FileNotFoundError (WinError 206; path length 252)
FAILED tests/optim/test_nominal_report.py::test_unknown_verified_emission_breakdown_remains_unknown_in_published_report | FileNotFoundError (WinError 3; path length 486)
FAILED tests/optim/test_nominal_report.py::test_unresolved_fronts_retain_the_actual_e3_pair_evidence[insufficient_calibration] | FileNotFoundError (WinError 3; path length 486)
FAILED tests/optim/test_nominal_report.py::test_unresolved_fronts_retain_the_actual_e3_pair_evidence[estimator_sensitive] | FileNotFoundError (WinError 3; path length 486)
FAILED tests/optim/test_nominal_report.py::test_unresolved_fronts_retain_the_actual_e3_pair_evidence[incomplete_evidence] | FileNotFoundError (WinError 3; path length 486)
FAILED tests/optim/test_nominal_report.py::test_report_status_distinguishes_an_old_intact_bundle_from_new_front_and_retry | FileNotFoundError (WinError 3; path length 486)
FAILED tests/optim/test_nominal_report.py::test_bound_prior_sources_survive_a_later_base_and_reject_unrelated_current_inputs | FileNotFoundError (WinError 3; path length 486)
FAILED tests/optim/test_nominal_report.py::test_direct_historical_source_bytes_require_independent_producing_pins | FileNotFoundError (WinError 3; path length 486)
FAILED tests/optim/test_nominal_report.py::test_rendered_native_conventions_from_a_real_f1_front_and_stored_w9_attempts[-2.5-True] | FileNotFoundError (Errno 2; path length 260)
FAILED tests/optim/test_nominal_report.py::test_rendered_native_conventions_from_a_real_f1_front_and_stored_w9_attempts[200.0-False] | FileNotFoundError (Errno 2; path length 260)
FAILED tests/optim/test_nominal_report.py::test_recheck_only_relevant_c0_claims_at_the_report_commit[producer_base_key] | FileNotFoundError (WinError 3; path length 486)
FAILED tests/optim/test_nominal_report.py::test_recheck_only_relevant_c0_claims_at_the_report_commit[selected_snapshot] | FileNotFoundError (WinError 3; path length 486)
FAILED tests/optim/test_nominal_report.py::test_recheck_only_relevant_c0_claims_at_the_report_commit[unrelated_invocation] | FileNotFoundError (WinError 3; path length 486)
FAILED tests/optim/test_nominal_report.py::test_c0_can_replace_its_manifest_while_f2_reads_the_open_generation | FileNotFoundError (WinError 3; path length 486)
FAILED tests/optim/test_nominal_report.py::test_archived_legacy_sources_remain_available_on_a_frozen_weight_only_presentation | FileNotFoundError (WinError 3; path length 486)
FAILED tests/optim/test_nominal_report.py::test_report_status_rechecks_original_case_with_intact_delivered_copies[replaced] | FileNotFoundError (WinError 3; path length 486)
FAILED tests/optim/test_nominal_report.py::test_report_status_rechecks_original_case_with_intact_delivered_copies[missing] | FileNotFoundError (WinError 3; path length 486)
FAILED tests/optim/test_nominal_report.py::test_report_status_rechecks_original_case_with_intact_delivered_copies[earlier_receipt] | FileNotFoundError (WinError 3; path length 486)
FAILED tests/optim/test_nominal_report.py::test_actual_report_names_weight_convention_and_arithmetic_coverage | FileNotFoundError (WinError 3; path length 486)
FAILED tests/optim/test_nominal_report.py::test_regular_report_lists_every_linear_only_subject_and_affected_objective | FileNotFoundError (WinError 3; path length 486)
FAILED tests/optim/test_nominal_report.py::test_cold_negative_slack_keeps_its_sign_and_units_at_zero_official_width | FileNotFoundError (WinError 3; path length 486)
FAILED tests/optim/test_nominal_report.py::test_report_and_basis_show_the_estimate_bound_to_the_stored_study | FileNotFoundError (WinError 3; path length 486)
FAILED tests/optim/test_nominal_report.py::test_reactor_shell_pair_survives_missing_plant_capex_and_no_front[representative] | FileNotFoundError (WinError 3; path length 500)
FAILED tests/optim/test_nominal_report.py::test_reactor_shell_pair_survives_missing_plant_capex_and_no_front[historical] | FileNotFoundError (WinError 3; path length 500)
FAILED tests/optim/test_nominal_report.py::test_reactor_shell_pair_survives_missing_plant_capex_and_no_front[gap_source] | FileNotFoundError (WinError 3; path length 500)
FAILED tests/optim/test_nominal_report.py::test_reactor_shell_pair_survives_missing_plant_capex_and_no_front[wrong_ratio] | FileNotFoundError (WinError 3; path length 500)
FAILED tests/optim/test_nominal_report.py::test_reactor_shell_pair_survives_missing_plant_capex_and_no_front[hydraulic_source] | FileNotFoundError (WinError 3; path length 500)
FAILED tests/optim/test_pareto_run.py::test_finish_and_repeat_stopped_e3[0] | FileNotFoundError (WinError 3; path length 496)
FAILED tests/optim/test_pareto_run.py::test_finish_and_repeat_stopped_e3[1] | FileNotFoundError (WinError 3; path length 496)
FAILED tests/optim/test_pareto_run.py::test_finish_and_repeat_stopped_e3[2] | FileNotFoundError (WinError 3; path length 496)
FAILED tests/optim/test_pareto_run.py::test_cli_reports_the_estimate_used_by_f2[None] | FileNotFoundError (WinError 3; path length 496)
FAILED tests/optim/test_pareto_run.py::test_cli_reports_the_estimate_used_by_f2[verified] | FileNotFoundError (WinError 3; path length 496)
FAILED tests/optim/test_pareto_run.py::test_cli_reports_the_estimate_used_by_f2[research] | FileNotFoundError (WinError 3; path length 496)
FAILED tests/optim/test_pareto_run.py::test_early_budget_and_reopened_search_are_distinct | FileNotFoundError (WinError 3; path length 496)
FAILED tests/optim/test_pareto_run.py::test_weight_only_cli_uses_named_c0_snapshot_for_legacy_record | FileNotFoundError (WinError 3; path length 496)
FAILED tests/optim/test_pareto_run.py::test_missing_f2_source_retains_verified_f1_and_retries | FileNotFoundError (WinError 3; path length 496)
FAILED tests/optim/test_pareto_run.py::test_reads_d12_edits_from_the_producing_base_only | FileNotFoundError (WinError 3; path length 496)
FAILED tests/optim/test_pareto_run.py::test_interrupted_f2_report_can_be_retried_from_the_same_costed_ledger | FileNotFoundError (WinError 3; path length 496)
FAILED tests/optim/test_pareto_run.py::test_concurrent_c0_registration_and_paid_completion_survive | FileNotFoundError (WinError 3; path length 496)
FAILED tests/optim/test_pareto_run.py::test_newer_root_basis_cannot_replace_historical_case[True-True] | FileNotFoundError (WinError 3; path length 496)
FAILED tests/optim/test_pareto_run.py::test_interrupted_weight_rerender_identifies_old_report_and_realigns | FileNotFoundError (WinError 3; path length 496)
FAILED tests/optim/test_pareto_run.py::test_first_historical_report_uses_checked_m2_source_paths | FileNotFoundError (WinError 3; path length 496)
FAILED tests/optim/test_pareto_run.py::test_old_report_keeps_its_front_identity_when_source_archive_is_unavailable | FileNotFoundError (WinError 3; path length 496)
FAILED tests/optim/test_pareto_run.py::test_d12_stage_count_uses_the_declared_typed_column_member | FileNotFoundError (WinError 3; path length 496)
FAILED tests/optim/test_scenario_evidence.py::test_receipt_pins_matrix_and_reloads_without_new_assessment | FileNotFoundError (WinError 3; path length 546)
FAILED tests/optim/test_scenario_evidence.py::test_distinct_source_and_target_receipt_survives_replacement | FileNotFoundError (WinError 3; path length 566)
FAILED tests/optim/test_scenario_evidence.py::test_all_three_tolerances_change_observed_feasibility_and_report_choices | FileNotFoundError (WinError 3; path length 564)
FAILED tests/optim/test_scenario_evidence.py::test_previous_native_receipt_is_retrievable_without_inheriting_old_acceptance | FileNotFoundError (WinError 3; path length 566)
FAILED tests/optim/test_scenario_evidence.py::test_qualified_study_keeps_its_original_bytes_through_portable_w9_receipt | FileNotFoundError (WinError 3; path length 570)
FAILED tests/optim/test_scenario_evidence.py::test_scoped_tray_receipt_replays_the_verified_e1_configuration[C0-0.2] | FileNotFoundError (Errno 2; path length 260) | not in 458b060's entry; named in 31.1, item 4
FAILED tests/optim/test_scenario_evidence.py::test_scoped_tray_receipt_replays_the_verified_e1_configuration[C0-0.3] | FileNotFoundError (Errno 2; path length 260) | not in 458b060's entry; named in 31.1, item 4
FAILED tests/optim/test_scenario_evidence.py::test_genuine_lost_cold_save_reports_only_its_ledger_subtotal_through_f2 | FileNotFoundError (WinError 3; path length 518)
FAILED tests/optim/test_scenario_evidence.py::test_received_legacy_time_binds_original_pre_run_code_and_ledger[567b0d5feb8dc8adca0cbb40ed920888e5f6ad1a663f281afb2d5a375b7ae637-0.4-e1_candidate-True] | FileNotFoundError (Errno 2; path length 262)
FAILED tests/optim/test_scenario_evidence.py::test_received_legacy_time_binds_original_pre_run_code_and_ledger[d9b81af864a84f755e9ea381429b651daef2faf0b21241f0310b3c1b2eb75cf9-0.4-e1_candidate-True] | FileNotFoundError (Errno 2; path length 262)
FAILED tests/optim/test_scenario_run.py::test_recost_from_reported_case_then_reuse_without_another_calculation | FileNotFoundError (WinError 3; path length 266)
FAILED tests/optim/test_scenario_run.py::test_unfunded_e2_is_deferred_without_new_attempt_or_solve[absent] | FileNotFoundError (WinError 3; path length 266)
FAILED tests/optim/test_scenario_run.py::test_unfunded_e2_is_deferred_without_new_attempt_or_solve[reserved] | FileNotFoundError (WinError 3; path length 266)
FAILED tests/optim/test_scenario_run.py::test_unfunded_e2_is_deferred_without_new_attempt_or_solve[wrong_readiness] | FileNotFoundError (WinError 3; path length 266)
FAILED tests/optim/test_scenario_run.py::test_unfunded_e2_is_deferred_without_new_attempt_or_solve[stop] | FileNotFoundError (WinError 3; path length 266)
FAILED tests/optim/test_scenario_run.py::test_altered_or_wrong_case_packet_cannot_supply_a_stage_result | FileNotFoundError (WinError 3; path length 498)
FAILED tests/optim/test_scenario_run.py::test_normal_native_import_and_persistent_consumer_without_a_native_allowance | FileNotFoundError (WinError 3; path length 266)
FAILED tests/optim/test_scenario_run.py::test_conflicting_attempt_and_foreign_or_unknown_request_preserve_history | FileNotFoundError (WinError 3; path length 266)
FAILED tests/optim/test_scenario_run.py::test_all_missing_stage_data_are_visible_and_changed_generation_refuses | FileNotFoundError (WinError 3; path length 498)
FAILED tests/optim/test_scenario_run.py::test_old_front_refuses_a_newly_installed_presentation | FileNotFoundError (WinError 3; path length 266)
FAILED tests/optim/test_scenario_run.py::test_recover_interrupted_import_and_keep_first_observation | AssertionError [Q6]
FAILED tests/optim/test_scenario_run.py::test_elapsed_work_can_spend_the_reserved_interval_before_recost | FileNotFoundError (WinError 3; path length 266)
FAILED tests/optim/test_scenario_run.py::test_subject_from_other_case_and_substituted_economics_are_not_reused | FileNotFoundError (WinError 3; path length 266)
FAILED tests/optim/test_scenario_run.py::test_time_release_covers_all_unassessed_tied_candidates | FileNotFoundError (WinError 3; path length 266)
FAILED tests/optim/test_scenario_run.py::test_busy_source_and_replaced_relevant_register_cannot_publish | FileNotFoundError (WinError 3; path length 266)
FAILED tests/optim/test_scenario_run.py::test_empty_verified_cohort_costs_nothing | FileNotFoundError (WinError 3; path length 498)
FAILED tests/optim/test_scenario_run.py::test_an_authenticated_read_of_the_wrong_stage_count_cannot_be_admitted | FileNotFoundError (WinError 3; path length 266)
FAILED tests/optim/test_scenario_run.py::test_matching_numerics_cannot_admit_a_substituted_first_economic_plan | FileNotFoundError (WinError 3; path length 266)
FAILED tests/optim/test_scenario_run.py::test_scoped_e2_reuse_needs_no_design_basis_or_second_assessment | FileNotFoundError (WinError 3; path length 266)
FAILED tests/optim/test_scenario_run.py::test_unproved_historical_register_keeps_a_missing_source_record | FileNotFoundError (WinError 3; path length 498)
FAILED tests/optim/test_scenario_run.py::test_native_packet_cannot_become_two_measurements_and_distinct_run_is_retained | FileNotFoundError (WinError 3; path length 266)
FAILED tests/optim/test_scenario_run.py::test_interrupted_e2_has_item_time_and_only_unfinished_cost_on_retry | AssertionError [Q7]
FAILED tests/optim/test_scenario_run.py::test_pinned_packet_restoration_and_private_snapshot_survive_external_disappearance | FileNotFoundError (WinError 3; path length 266)
FAILED tests/optim/test_scenario_run.py::test_last_physical_recheck_preserves_sealed_attempt_after_replacement | FileNotFoundError (WinError 3; path length 266)
FAILED tests/optim/test_scenario_run.py::test_sealed_e2_with_interrupted_timing_keeps_its_charge_and_unknown_duration | AssertionError [Q8]
FAILED tests/optim/test_scenario_run.py::test_overlapping_native_import_retries_one_measured_source | AssertionError [Q9]
FAILED tests/optim/test_scenario_run.py::test_f2_and_offline_reuse_keep_an_unproven_old_e2_attempt_unassessed | FileNotFoundError (WinError 206; path length 252)
FAILED tests/optim/test_scenario_run.py::test_real_observer_through_phase_one_f1_native_inventory_w9_and_f2 | FileNotFoundError (WinError 3; path length 518)
FAILED tests/optim/test_scenario_run.py::test_dispatcher_reconstructs_full_study_binding_from_signed_tray_control | FileNotFoundError (WinError 3; path length 276)
FAILED tests/optim/test_scenario_run.py::test_full_study_register_dispatches_only_the_free_condenser_comparison | FileNotFoundError (WinError 3; path length 498)
ERROR tests/optim/test_capex_gap_reporting.py::test_w9_and_first_f2_refuse_c0_reassignment_after_a_proven_scope[same-bytes-another-path] | FileNotFoundError (WinError 3; path length 266)
ERROR tests/optim/test_capex_gap_reporting.py::test_w9_and_first_f2_refuse_c0_reassignment_after_a_proven_scope[different-bytes-and-path] | FileNotFoundError (WinError 3; path length 266)
ERROR tests/optim/test_capex_gap_reporting.py::test_first_f2_and_w9_read_relocated_w9_register_under_its_original_identity[all] | FileNotFoundError (WinError 3; path length 266)
ERROR tests/optim/test_capex_gap_reporting.py::test_first_f2_and_w9_read_relocated_w9_register_under_its_original_identity[digest] | FileNotFoundError (WinError 3; path length 266)
ERROR tests/optim/test_capex_gap_reporting.py::test_first_f2_and_w9_read_relocated_w9_register_under_its_original_identity[neither] | FileNotFoundError (WinError 3; path length 266)
ERROR tests/optim/test_capex_gap_reporting.py::test_unrelated_w9_scope_does_not_supply_register_evidence | FileNotFoundError (WinError 3; path length 266)
```

- The skipped tests (29.1, item 4; 31.1, item 7), as pytest 9.2.0 prints them with `-rs --no-fold-skipped`: one line per test, its full name, then ` - ` and its reason, which pytest begins with `Skipped: `.

```text
SKIPPED tests/optim/test_full_study_store_regression_receipt.py::test_historical_science_is_preserved_and_the_one_use_account_stays_ineligible - Skipped: archived first-E1 receipt is absent from this checkout
SKIPPED tests/optim/test_nominal_report.py::test_local_renderer_brushes_linked_subjects_and_resets - Skipped: the optional Node CLI is needed to exercise the client-side brushes
SKIPPED tests/optim/test_nominal_report.py::test_reactor_shell_pair_survives_missing_plant_capex_and_no_front[qualified_staging] - Skipped: additional integration case requires the locally staged qualification register
SKIPPED tests/optim/test_screening_engine.py::test_the_chain_engine_equals_the_bench_engine_on_the_stored_bench_point - Skipped: the stored bench point (row S1 and run 6's base folder) is not on this machine
SKIPPED tests/optim/test_spec_loop_command.py::test_agents_on_without_the_harness_is_refused_before_any_stage - Skipped: B-S2's harness is on this tree (an integrated tree): the refusal it tests cannot happen here (amendment 12, 12.3, B-S1, item 7)
SKIPPED tests/paper/test_pack_run.py::test_a_link_inside_the_folder_is_refused - Skipped: this machine does not let the test make a symbolic link
```

### 6da4cf3 (with `-rfEs --no-fold-skipped --tb=line`): 10494 passed, 123 failed, 6 skipped, 6 errors

- Commit: 6da4cf33481fed40e4c49299eb769021ac95dc8a, the head of `sprint/int-gen-1` at the fetch of 00:55 UTC on Fri 4 Dec, the first fetch after the run on b7c9242 had ended, and still at 01:45 UTC: a build of Fri 00:49, made at 00:49:59 UTC. Amendment 60 (00:48), 60.1, item 6, announces the next build: "it holds 202a9a3 and 79eb409, and amendment 61 names it"; at 00:58 no amendment names 6da4cf3. It is seven merges, committed 00:49:54 to 00:49:59 UTC, of `sprint/dec7` at 5b33608 and of `sprint/a-s1-launcher` at eb4d168, `sprint/a-s3-correction` at 6120dfe, `sprint/b-s1-spec-loop` at f53aa73, `sprint/b-s2-agents` at 9e07c2f, `sprint/c-r-rehearsal` at bdfa25b and `sprint/r-s1-steps` at 64d7c02; their messages say the suites of this build run on machine C. It holds b7c9242, this runner's last result, and 202a9a3 and 79eb409 (`git merge-base --is-ancestor`), with 19 commits since b7c9242 that are not merges. 22 files differ from b7c9242 (2 added, 20 changed): 14 under `docs/optimization` (one of them added, `progress/A-S1_cs4_min_smoke_2_sha256.json`); 4 under `sketch2sim/optim`: `agents/_harness.py`, `reaction_step.py`, `spec_loop/free_rounds.py` and `spec_loop/values_agent.py`; 4 under `tests/optim`: `test_agents_harness.py`, `test_reaction_step.py`, `test_spec_loop_values_agent.py` and the added `test_spec_loop_composition_wiring.py` (`git diff --name-status b7c9242 6da4cf3`). It adds one test file, and nothing under `tools` or `tests/paper` changes. pytest used its default temp folder, `C:\Users\JSP\AppData\Local\Temp\pytest-of-JSP\pytest-169` as the messages show. `git status` of the run folder: detached at that commit and clean, before and after the run.
- Flags: `-rfEs --no-fold-skipped --tb=line`, without `--basetemp`.
- Read before the run (fetch at 00:58 UTC): `sprint/dec7` at 5b33608, with amendment 60 (00:48), which does not tell the suite runner to stop. 60.2, items 1 and 2: the run for NG3 starts from b7c9242 once B-S1 reads this runner's entry on b7c9242 with "New failures: none." and "New errors: none." against 1552ec5 (that entry is below, pushed at 00:56:07 UTC in 88e5c6e). 60.6: one timing search on machine C, after the suite runner's entry on tonight's build; its start waits for amendment 61 or 62. At the fetch after the run (01:45 UTC), `sprint/dec7` was at c4d3efa: amendment 61 (01:02) names this build and reads this entry against b7c9242 for chain runs from it (61.4, (b)); ca37b33 (01:19) changes `FREEZE.md` alone, and this runner did not read it (rule 15); amendment 62 (01:44) lets the timing search of C-R start from 6da4cf3 once this entry is pushed (62.2, item 1; 62.4, item 2 (a)).
- C-R's marker `logs\notes_C\HYSYS_IN_USE_C-R.md`: absent at 00:58 UTC. No Python process was running on machine C when the run started (process list with command lines, read after the fetch of 00:58:08 UTC and before the start).
- `tools\bench\cs4_settings\optim_settings.xlsx`: it exists in the run folder, and git tracks it at this commit (checked at 00:59 UTC).
- Start: 2026-12-04 00:59:12 UTC. End: 2026-12-04 01:45:29 UTC. Both read from the clock by the command line.
- pytest's last line: `123 failed, 10494 passed, 6 skipped, 257 warnings, 6 errors in 2771.44s (0:46:11)`. Exit code 1. Tests counted: 10629, against 10597 in b7c9242: 32 more, all of them passed; failed, skipped and errors are unchanged. The run shows no xfailed, xpassed or deselected test.
- Against the last result, b7c9242 (a build of Fri 00:07, named for the run for NG3 by 60.2, item 1; the build before):
  - New failures: none.
  - New errors: none.
  - Gone: none.
  - Changed: none. The 129 are the same tests as in b7c9242, with the same status and exception class. One `AssertionError` text differs from b7c9242 only in the address of an object, which changes from run to run: Q9.
  - So no test fails or errs here that did not fail or err on b7c9242.
- Against 458b060's entry and the two tests of 31.1, item 4 (24.5, item 6; 31.1, item 4). This is this runner's comparison of the lists; it judges nothing and reads no `PARTS.md`.
  - Failed or erring here and not in 458b060's entry: 2 failed tests, the two that 31.1, item 4, names; no error. How each ends: `tests/optim/test_scenario_evidence.py::test_scoped_tray_receipt_replays_the_verified_e1_configuration[C0-0.2]`: `FileNotFoundError: [Errno 2] No such file or directory`, raised at `tempfile.py:255` of Python 3.13; the path it names is 260 characters long and lies under pytest's temp folder, `C:\Users\JSP\AppData\Local\Temp\pytest-of-JSP\pytest-169\`. `[C0-0.3]`: the same error, raised at the same place; its path is 260 characters long, under the same temp folder.
  - In 458b060's entry and neither failed nor erring here: 2, the same two as on efd0b15 to b7c9242: `tests/optim/test_agents_basis.py::test_until_the_fold_is_built_each_return_found_stops_by_d0s_name` and `tests/optim/test_run_search.py::test_a_flat_plain_base_end_to_end_through_f1_and_f2[True]`.
- Skipped: 6, the same 6 tests as on b7c9242, 1552ec5 and 0e9d433, with the same reasons. Their list follows the list of failed and erring tests, at the end of this entry.
- Test files: this build changes three test files under `tests/optim` and adds one, `test_spec_loop_composition_wiring.py` (named under "Commit" above; `git diff --name-status b7c9242 6da4cf3 -- tests`). Read from the diffs' text, the four add 27 test functions and remove none: `test_agents_harness.py` adds 17 (and two `parametrize` lines; B-S2's 202a9a3), `test_reaction_step.py` adds 5 (and one `parametrize` line; R-S1's 4cae3c5), `test_spec_loop_values_agent.py` adds 4 (B-S1's daf0f90), and the added `test_spec_loop_composition_wiring.py` holds 1 (B-S1's 79eb409). No test of these four files failed, erred or was skipped. The 32 tests more all passed; pytest's `-q` prints no names of passed tests, so this entry does not name them. This runner ran no file alone.
- Where they are. All 129 failed and erring tests (123 failed, 6 errors) are in `tests\optim`; none is in `tests\paper`. Of the 6 skipped, 5 are in `tests\optim` and 1 in `tests\paper`.

| File | b7c9242: failed | b7c9242: errors | 6da4cf3: failed | 6da4cf3: errors |
|---|---|---|---|---|
| tests/optim/test_capex_gap_reporting.py | 5 | 6 | 5 | 6 |
| tests/optim/test_m2_deferred_run3.py | 3 |  | 3 |  |
| tests/optim/test_m2_first_e1_attempt3.py | 1 |  | 1 |  |
| tests/optim/test_m2_first_e1_attestation.py | 5 |  | 5 |  |
| tests/optim/test_m2_first_e1_driver.py | 7 |  | 7 |  |
| tests/optim/test_m2_run6_evidence.py | 8 |  | 8 |  |
| tests/optim/test_nominal_report.py | 37 |  | 37 |  |
| tests/optim/test_pareto_run.py | 17 |  | 17 |  |
| tests/optim/test_scenario_evidence.py | 10 |  | 10 |  |
| tests/optim/test_scenario_run.py | 30 |  | 30 |  |
| Total | 123 | 6 | 123 | 6 |

- The exception at the end: `FileNotFoundError` 102 (96 failed, 6 errors); `AssertionError` 15; `sketch2sim.optim.m2_invocation.MissingSource` 12. The `FileNotFoundError` codes:
  - WinError 3: 94 (the paths named are 266 to 570 characters long; one message names no path);
  - Errno 2: 6 (four paths of 260 characters, two of 262);
  - WinError 206: 2 (252 characters).
- 105 of the 129 end in a `FileNotFoundError` or in an `AssertionError` that quotes WinError 3: the same 105 tests as on b7c9242, 1552ec5, 0e9d433, edd73ed, d9b1d79, b8e6c0f, 2ee713c, 8503fe8, 9c49c86, 3fc8dc1, 11c0149 and 325d136. 104 of them name a path of 252 to 570 characters; one names no path (`tests/optim/test_m2_run6_evidence.py::test_verified_host_declarations_do_not_import_historical_science_into_m2`, WinError 3 at `sketch2sim\optim\m2_invocation.py:76`).
- The `AssertionError` texts. They are numbered within this entry, cut at the first 200 characters and taken from the E lines of the final exception; `\n` stands for a line break.

```text
Q1 (4: 1 failed at tests\optim\test_m2_first_e1_attestation.py:451, 1 failed at tests\optim\test_m2_first_e1_attestation.py:610, 1 failed at tests\optim\test_m2_first_e1_attestation.py:633, 1 failed at tests\optim\test_m2_first_e1_attestation.py:696): AssertionError: first-e1: Run 6 historical acceptance is retained; unqualified M2 planning source: sketch2sim/optim/completion_exec.py
Q2 (3: 3 failed at tests\optim\test_m2_deferred_run3.py:231): AssertionError: Traceback (most recent call last):\n  File "C:\work\wt_c_suites_run\tests\optim\test_m2_deferred_run3.py", line 15, in <module>\n    import pytest\nModuleNotFoundError: No module named
Q3 (2: 1 failed at tests\optim\test_m2_run6_evidence.py:678, 1 failed at tests\optim\test_m2_run6_evidence.py:694): AssertionError: Regex pattern did not match.\nExpected regex: 'unqualified M2 planning source: sketch2sim/optim/spec_manifest.py'\nActual message: 'Run 6 historical acceptance is retained; unqualified
Q4 (1: 1 failed at tests\optim\test_m2_first_e1_attestation.py:549): AssertionError: assert 'fresh paid evaluation on an empty ledger' in 'first-e1: Run 6 historical acceptance is retained; unqualified M2 planning source: sketch2sim/optim/completion_exec.py\n'\n+  wher
Q5 (1: 1 failed at tests\optim\test_m2_run4_evidence.py:1061): AssertionError: assert 'D15 accepted-base identity' in 'first-e1: Run 6 historical acceptance is retained; unqualified M2 planning source: sketch2sim/optim/completion_exec.py\n'\n+  where 'first-e1: R
Q6 (1: 1 failed at tests\optim\test_scenario_run.py:402): AssertionError: Regex pattern did not match.\nExpected regex: 'fixture interruption'\nActual message: "[WinError 3] 系统找不到指定的路径。: 'C:\\\\Users\\\\JSP\\\\AppData\\\\Local\\\\Temp\\\\pytest-of-JSP\\\\pyt
Q7 (1: 1 failed at tests\optim\test_scenario_run.py:724): AssertionError: Regex pattern did not match.\nExpected regex: 'did not return'\nActual message: "[WinError 3] 系统找不到指定的路径。: 'C:\\\\Users\\\\JSP\\\\AppData\\\\Local\\\\Temp\\\\pytest-of-JSP\\\\pytest-16
Q8 (1: 1 failed at tests\optim\test_scenario_run.py:829): AssertionError: Regex pattern did not match.\nExpected regex: 'completion time'\nActual message: "[WinError 3] 系统找不到指定的路径。: 'C:\\\\Users\\\\JSP\\\\AppData\\\\Local\\\\Temp\\\\pytest-of-JSP\\\\pytest-1
Q9 (1: 1 failed at tests\optim\test_scenario_run.py:867): assert False\n+  where False = wait(timeout=15)\n+    where wait = <threading.Event at 0x1f2af8585f0: unset>.wait
```

- Every failed test and every error, by its full name, with its exception and the quote of an `AssertionError`. "new" marks a test that did not fail or err in b7c9242; no line here has it. "not in 458b060's entry" marks a test that 458b060's entry does not hold, with the amendment that names it.

```text
FAILED tests/optim/test_capex_gap_reporting.py::test_f2_and_w9_identify_the_same_search_register_and_replay_it | FileNotFoundError (WinError 3; path length 486)
FAILED tests/optim/test_capex_gap_reporting.py::test_later_gap_in_an_unpinned_run_root_cannot_establish_search_evidence | FileNotFoundError (WinError 3; path length 518)
FAILED tests/optim/test_capex_gap_reporting.py::test_legacy_no_gap_still_reports_and_refuses_a_later_addition | FileNotFoundError (WinError 3; path length 486)
FAILED tests/optim/test_capex_gap_reporting.py::test_legacy_w9_replays_a_sealed_assessment_after_a_later_gap | FileNotFoundError (WinError 3; path length 266)
FAILED tests/optim/test_capex_gap_reporting.py::test_a_gap_present_at_the_original_search_survives_w9_only_recovery | FileNotFoundError (WinError 3; path length 266)
FAILED tests/optim/test_m2_deferred_run3.py::test_fresh_process_import_boundary[first-e1] | AssertionError [Q2]
FAILED tests/optim/test_m2_deferred_run3.py::test_fresh_process_import_boundary[verify-first] | AssertionError [Q2]
FAILED tests/optim/test_m2_deferred_run3.py::test_fresh_process_import_boundary[producer-first] | AssertionError [Q2]
FAILED tests/optim/test_m2_first_e1_attempt3.py::test_third_science_and_m2_spend_the_same_c0_point_only_once | sketch2sim.optim.m2_invocation.MissingSource
FAILED tests/optim/test_m2_first_e1_attestation.py::test_public_one_paid_first_only_and_cross_study_import_and_repeat_refused | AssertionError [Q1]
FAILED tests/optim/test_m2_first_e1_attestation.py::test_ledger_inserted_after_preflight_is_rejected_under_its_lease | AssertionError [Q4]
FAILED tests/optim/test_m2_first_e1_attestation.py::test_unrelated_input_name_preserves_ordinary_run6_public_evaluation | AssertionError [Q1]
FAILED tests/optim/test_m2_first_e1_attestation.py::test_paid_comparison_uses_freshly_audited_readings | AssertionError [Q1]
FAILED tests/optim/test_m2_first_e1_attestation.py::test_ordinary_c0_writer_cannot_enter_during_paid_evaluation_or_terminal_accounting | AssertionError [Q1]
FAILED tests/optim/test_m2_first_e1_driver.py::test_first_e1_public_owner_pays_once_and_separate_terminal_can_only_read | sketch2sim.optim.m2_invocation.MissingSource
FAILED tests/optim/test_m2_first_e1_driver.py::test_stale_or_foreign_context_and_tampered_producer_do_not_reach_a_session | sketch2sim.optim.m2_invocation.MissingSource
FAILED tests/optim/test_m2_first_e1_driver.py::test_fixed_structure_refusal_keeps_no_paid_call | sketch2sim.optim.m2_invocation.MissingSource
FAILED tests/optim/test_m2_first_e1_driver.py::test_recovery_cap_evidence_identifies_the_observed_reset_event | sketch2sim.optim.m2_invocation.MissingSource
FAILED tests/optim/test_m2_first_e1_driver.py::test_session_must_be_the_registered_object_before_open_or_spend | sketch2sim.optim.m2_invocation.MissingSource
FAILED tests/optim/test_m2_first_e1_driver.py::test_similar_material_objects_cannot_replace_the_single_authorized_grant | sketch2sim.optim.m2_invocation.MissingSource
FAILED tests/optim/test_m2_first_e1_driver.py::test_measured_heater_duty_difference_preserves_the_negative_paid_row | sketch2sim.optim.m2_invocation.MissingSource
FAILED tests/optim/test_m2_run6_evidence.py::test_only_producer_base_and_registered_inputs_can_supply_the_study | sketch2sim.optim.m2_invocation.MissingSource
FAILED tests/optim/test_m2_run6_evidence.py::test_two_public_standin_purposes_preserve_d15_and_paid_accounting | AssertionError [Q5]
FAILED tests/optim/test_m2_run6_evidence.py::test_verified_host_declarations_do_not_import_historical_science_into_m2 | FileNotFoundError (WinError 3)
FAILED tests/optim/test_m2_run6_evidence.py::test_historical_verdict_is_independent_of_downstream_plan_compatibility | sketch2sim.optim.m2_invocation.MissingSource
FAILED tests/optim/test_m2_run6_evidence.py::test_exact_run6_planner_editions[old-catalogue-old-capex-first_e1] | sketch2sim.optim.m2_invocation.MissingSource
FAILED tests/optim/test_m2_run6_evidence.py::test_exact_run6_planner_editions[study-catalogue-study-capex-first_e1] | sketch2sim.optim.m2_invocation.MissingSource
FAILED tests/optim/test_m2_run6_evidence.py::test_changed_run6_planner_source_prevents_reconstruction[e1_wrong_source] | AssertionError [Q3]
FAILED tests/optim/test_m2_run6_evidence.py::test_a_later_unqualified_source_keeps_its_historical_verdict | AssertionError [Q3]
FAILED tests/optim/test_nominal_report.py::test_f1_to_f2_finished_report_with_measured_pairs[0] | FileNotFoundError (WinError 3; path length 486)
FAILED tests/optim/test_nominal_report.py::test_f1_to_f2_finished_report_with_measured_pairs[1] | FileNotFoundError (WinError 3; path length 486)
FAILED tests/optim/test_nominal_report.py::test_f1_to_f2_finished_report_with_measured_pairs[2] | FileNotFoundError (WinError 3; path length 486)
FAILED tests/optim/test_nominal_report.py::test_pre_phase_one_no_reference | FileNotFoundError (WinError 3; path length 486)
FAILED tests/optim/test_nominal_report.py::test_stale_f1_delivery_or_changed_ledger_cannot_replace_report | FileNotFoundError (WinError 3; path length 486)
FAILED tests/optim/test_nominal_report.py::test_report_only_finance_rerender_costs_no_solve_or_change_to_f1 | FileNotFoundError (WinError 3; path length 486)
FAILED tests/optim/test_nominal_report.py::test_foreign_cold_metrics_cannot_be_rendered_with_true_index | FileNotFoundError (WinError 3; path length 486)
FAILED tests/optim/test_nominal_report.py::test_w9_matrix_is_content_addressed_and_weight_rerender_preserves_it | FileNotFoundError (WinError 3; path length 486)
FAILED tests/optim/test_nominal_report.py::test_aggregate_only_historical_report_uses_f1_producing_identity | FileNotFoundError (WinError 3; path length 486)
FAILED tests/optim/test_nominal_report.py::test_reopened_terminal_with_no_new_rows_cannot_publish_a_finished_report | FileNotFoundError (WinError 3; path length 486)
FAILED tests/optim/test_nominal_report.py::test_external_candidate_attempt_and_selection_retrievable_from_published_receipt | FileNotFoundError (WinError 206; path length 252)
FAILED tests/optim/test_nominal_report.py::test_unknown_verified_emission_breakdown_remains_unknown_in_published_report | FileNotFoundError (WinError 3; path length 486)
FAILED tests/optim/test_nominal_report.py::test_unresolved_fronts_retain_the_actual_e3_pair_evidence[insufficient_calibration] | FileNotFoundError (WinError 3; path length 486)
FAILED tests/optim/test_nominal_report.py::test_unresolved_fronts_retain_the_actual_e3_pair_evidence[estimator_sensitive] | FileNotFoundError (WinError 3; path length 486)
FAILED tests/optim/test_nominal_report.py::test_unresolved_fronts_retain_the_actual_e3_pair_evidence[incomplete_evidence] | FileNotFoundError (WinError 3; path length 486)
FAILED tests/optim/test_nominal_report.py::test_report_status_distinguishes_an_old_intact_bundle_from_new_front_and_retry | FileNotFoundError (WinError 3; path length 486)
FAILED tests/optim/test_nominal_report.py::test_bound_prior_sources_survive_a_later_base_and_reject_unrelated_current_inputs | FileNotFoundError (WinError 3; path length 486)
FAILED tests/optim/test_nominal_report.py::test_direct_historical_source_bytes_require_independent_producing_pins | FileNotFoundError (WinError 3; path length 486)
FAILED tests/optim/test_nominal_report.py::test_rendered_native_conventions_from_a_real_f1_front_and_stored_w9_attempts[-2.5-True] | FileNotFoundError (Errno 2; path length 260)
FAILED tests/optim/test_nominal_report.py::test_rendered_native_conventions_from_a_real_f1_front_and_stored_w9_attempts[200.0-False] | FileNotFoundError (Errno 2; path length 260)
FAILED tests/optim/test_nominal_report.py::test_recheck_only_relevant_c0_claims_at_the_report_commit[producer_base_key] | FileNotFoundError (WinError 3; path length 486)
FAILED tests/optim/test_nominal_report.py::test_recheck_only_relevant_c0_claims_at_the_report_commit[selected_snapshot] | FileNotFoundError (WinError 3; path length 486)
FAILED tests/optim/test_nominal_report.py::test_recheck_only_relevant_c0_claims_at_the_report_commit[unrelated_invocation] | FileNotFoundError (WinError 3; path length 486)
FAILED tests/optim/test_nominal_report.py::test_c0_can_replace_its_manifest_while_f2_reads_the_open_generation | FileNotFoundError (WinError 3; path length 486)
FAILED tests/optim/test_nominal_report.py::test_archived_legacy_sources_remain_available_on_a_frozen_weight_only_presentation | FileNotFoundError (WinError 3; path length 486)
FAILED tests/optim/test_nominal_report.py::test_report_status_rechecks_original_case_with_intact_delivered_copies[replaced] | FileNotFoundError (WinError 3; path length 486)
FAILED tests/optim/test_nominal_report.py::test_report_status_rechecks_original_case_with_intact_delivered_copies[missing] | FileNotFoundError (WinError 3; path length 486)
FAILED tests/optim/test_nominal_report.py::test_report_status_rechecks_original_case_with_intact_delivered_copies[earlier_receipt] | FileNotFoundError (WinError 3; path length 486)
FAILED tests/optim/test_nominal_report.py::test_actual_report_names_weight_convention_and_arithmetic_coverage | FileNotFoundError (WinError 3; path length 486)
FAILED tests/optim/test_nominal_report.py::test_regular_report_lists_every_linear_only_subject_and_affected_objective | FileNotFoundError (WinError 3; path length 486)
FAILED tests/optim/test_nominal_report.py::test_cold_negative_slack_keeps_its_sign_and_units_at_zero_official_width | FileNotFoundError (WinError 3; path length 486)
FAILED tests/optim/test_nominal_report.py::test_report_and_basis_show_the_estimate_bound_to_the_stored_study | FileNotFoundError (WinError 3; path length 486)
FAILED tests/optim/test_nominal_report.py::test_reactor_shell_pair_survives_missing_plant_capex_and_no_front[representative] | FileNotFoundError (WinError 3; path length 500)
FAILED tests/optim/test_nominal_report.py::test_reactor_shell_pair_survives_missing_plant_capex_and_no_front[historical] | FileNotFoundError (WinError 3; path length 500)
FAILED tests/optim/test_nominal_report.py::test_reactor_shell_pair_survives_missing_plant_capex_and_no_front[gap_source] | FileNotFoundError (WinError 3; path length 500)
FAILED tests/optim/test_nominal_report.py::test_reactor_shell_pair_survives_missing_plant_capex_and_no_front[wrong_ratio] | FileNotFoundError (WinError 3; path length 500)
FAILED tests/optim/test_nominal_report.py::test_reactor_shell_pair_survives_missing_plant_capex_and_no_front[hydraulic_source] | FileNotFoundError (WinError 3; path length 500)
FAILED tests/optim/test_pareto_run.py::test_finish_and_repeat_stopped_e3[0] | FileNotFoundError (WinError 3; path length 496)
FAILED tests/optim/test_pareto_run.py::test_finish_and_repeat_stopped_e3[1] | FileNotFoundError (WinError 3; path length 496)
FAILED tests/optim/test_pareto_run.py::test_finish_and_repeat_stopped_e3[2] | FileNotFoundError (WinError 3; path length 496)
FAILED tests/optim/test_pareto_run.py::test_cli_reports_the_estimate_used_by_f2[None] | FileNotFoundError (WinError 3; path length 496)
FAILED tests/optim/test_pareto_run.py::test_cli_reports_the_estimate_used_by_f2[verified] | FileNotFoundError (WinError 3; path length 496)
FAILED tests/optim/test_pareto_run.py::test_cli_reports_the_estimate_used_by_f2[research] | FileNotFoundError (WinError 3; path length 496)
FAILED tests/optim/test_pareto_run.py::test_early_budget_and_reopened_search_are_distinct | FileNotFoundError (WinError 3; path length 496)
FAILED tests/optim/test_pareto_run.py::test_weight_only_cli_uses_named_c0_snapshot_for_legacy_record | FileNotFoundError (WinError 3; path length 496)
FAILED tests/optim/test_pareto_run.py::test_missing_f2_source_retains_verified_f1_and_retries | FileNotFoundError (WinError 3; path length 496)
FAILED tests/optim/test_pareto_run.py::test_reads_d12_edits_from_the_producing_base_only | FileNotFoundError (WinError 3; path length 496)
FAILED tests/optim/test_pareto_run.py::test_interrupted_f2_report_can_be_retried_from_the_same_costed_ledger | FileNotFoundError (WinError 3; path length 496)
FAILED tests/optim/test_pareto_run.py::test_concurrent_c0_registration_and_paid_completion_survive | FileNotFoundError (WinError 3; path length 496)
FAILED tests/optim/test_pareto_run.py::test_newer_root_basis_cannot_replace_historical_case[True-True] | FileNotFoundError (WinError 3; path length 496)
FAILED tests/optim/test_pareto_run.py::test_interrupted_weight_rerender_identifies_old_report_and_realigns | FileNotFoundError (WinError 3; path length 496)
FAILED tests/optim/test_pareto_run.py::test_first_historical_report_uses_checked_m2_source_paths | FileNotFoundError (WinError 3; path length 496)
FAILED tests/optim/test_pareto_run.py::test_old_report_keeps_its_front_identity_when_source_archive_is_unavailable | FileNotFoundError (WinError 3; path length 496)
FAILED tests/optim/test_pareto_run.py::test_d12_stage_count_uses_the_declared_typed_column_member | FileNotFoundError (WinError 3; path length 496)
FAILED tests/optim/test_scenario_evidence.py::test_receipt_pins_matrix_and_reloads_without_new_assessment | FileNotFoundError (WinError 3; path length 546)
FAILED tests/optim/test_scenario_evidence.py::test_distinct_source_and_target_receipt_survives_replacement | FileNotFoundError (WinError 3; path length 566)
FAILED tests/optim/test_scenario_evidence.py::test_all_three_tolerances_change_observed_feasibility_and_report_choices | FileNotFoundError (WinError 3; path length 564)
FAILED tests/optim/test_scenario_evidence.py::test_previous_native_receipt_is_retrievable_without_inheriting_old_acceptance | FileNotFoundError (WinError 3; path length 566)
FAILED tests/optim/test_scenario_evidence.py::test_qualified_study_keeps_its_original_bytes_through_portable_w9_receipt | FileNotFoundError (WinError 3; path length 570)
FAILED tests/optim/test_scenario_evidence.py::test_scoped_tray_receipt_replays_the_verified_e1_configuration[C0-0.2] | FileNotFoundError (Errno 2; path length 260) | not in 458b060's entry; named in 31.1, item 4
FAILED tests/optim/test_scenario_evidence.py::test_scoped_tray_receipt_replays_the_verified_e1_configuration[C0-0.3] | FileNotFoundError (Errno 2; path length 260) | not in 458b060's entry; named in 31.1, item 4
FAILED tests/optim/test_scenario_evidence.py::test_genuine_lost_cold_save_reports_only_its_ledger_subtotal_through_f2 | FileNotFoundError (WinError 3; path length 518)
FAILED tests/optim/test_scenario_evidence.py::test_received_legacy_time_binds_original_pre_run_code_and_ledger[567b0d5feb8dc8adca0cbb40ed920888e5f6ad1a663f281afb2d5a375b7ae637-0.4-e1_candidate-True] | FileNotFoundError (Errno 2; path length 262)
FAILED tests/optim/test_scenario_evidence.py::test_received_legacy_time_binds_original_pre_run_code_and_ledger[d9b81af864a84f755e9ea381429b651daef2faf0b21241f0310b3c1b2eb75cf9-0.4-e1_candidate-True] | FileNotFoundError (Errno 2; path length 262)
FAILED tests/optim/test_scenario_run.py::test_recost_from_reported_case_then_reuse_without_another_calculation | FileNotFoundError (WinError 3; path length 266)
FAILED tests/optim/test_scenario_run.py::test_unfunded_e2_is_deferred_without_new_attempt_or_solve[absent] | FileNotFoundError (WinError 3; path length 266)
FAILED tests/optim/test_scenario_run.py::test_unfunded_e2_is_deferred_without_new_attempt_or_solve[reserved] | FileNotFoundError (WinError 3; path length 266)
FAILED tests/optim/test_scenario_run.py::test_unfunded_e2_is_deferred_without_new_attempt_or_solve[wrong_readiness] | FileNotFoundError (WinError 3; path length 266)
FAILED tests/optim/test_scenario_run.py::test_unfunded_e2_is_deferred_without_new_attempt_or_solve[stop] | FileNotFoundError (WinError 3; path length 266)
FAILED tests/optim/test_scenario_run.py::test_altered_or_wrong_case_packet_cannot_supply_a_stage_result | FileNotFoundError (WinError 3; path length 498)
FAILED tests/optim/test_scenario_run.py::test_normal_native_import_and_persistent_consumer_without_a_native_allowance | FileNotFoundError (WinError 3; path length 266)
FAILED tests/optim/test_scenario_run.py::test_conflicting_attempt_and_foreign_or_unknown_request_preserve_history | FileNotFoundError (WinError 3; path length 266)
FAILED tests/optim/test_scenario_run.py::test_all_missing_stage_data_are_visible_and_changed_generation_refuses | FileNotFoundError (WinError 3; path length 498)
FAILED tests/optim/test_scenario_run.py::test_old_front_refuses_a_newly_installed_presentation | FileNotFoundError (WinError 3; path length 266)
FAILED tests/optim/test_scenario_run.py::test_recover_interrupted_import_and_keep_first_observation | AssertionError [Q6]
FAILED tests/optim/test_scenario_run.py::test_elapsed_work_can_spend_the_reserved_interval_before_recost | FileNotFoundError (WinError 3; path length 266)
FAILED tests/optim/test_scenario_run.py::test_subject_from_other_case_and_substituted_economics_are_not_reused | FileNotFoundError (WinError 3; path length 266)
FAILED tests/optim/test_scenario_run.py::test_time_release_covers_all_unassessed_tied_candidates | FileNotFoundError (WinError 3; path length 266)
FAILED tests/optim/test_scenario_run.py::test_busy_source_and_replaced_relevant_register_cannot_publish | FileNotFoundError (WinError 3; path length 266)
FAILED tests/optim/test_scenario_run.py::test_empty_verified_cohort_costs_nothing | FileNotFoundError (WinError 3; path length 498)
FAILED tests/optim/test_scenario_run.py::test_an_authenticated_read_of_the_wrong_stage_count_cannot_be_admitted | FileNotFoundError (WinError 3; path length 266)
FAILED tests/optim/test_scenario_run.py::test_matching_numerics_cannot_admit_a_substituted_first_economic_plan | FileNotFoundError (WinError 3; path length 266)
FAILED tests/optim/test_scenario_run.py::test_scoped_e2_reuse_needs_no_design_basis_or_second_assessment | FileNotFoundError (WinError 3; path length 266)
FAILED tests/optim/test_scenario_run.py::test_unproved_historical_register_keeps_a_missing_source_record | FileNotFoundError (WinError 3; path length 498)
FAILED tests/optim/test_scenario_run.py::test_native_packet_cannot_become_two_measurements_and_distinct_run_is_retained | FileNotFoundError (WinError 3; path length 266)
FAILED tests/optim/test_scenario_run.py::test_interrupted_e2_has_item_time_and_only_unfinished_cost_on_retry | AssertionError [Q7]
FAILED tests/optim/test_scenario_run.py::test_pinned_packet_restoration_and_private_snapshot_survive_external_disappearance | FileNotFoundError (WinError 3; path length 266)
FAILED tests/optim/test_scenario_run.py::test_last_physical_recheck_preserves_sealed_attempt_after_replacement | FileNotFoundError (WinError 3; path length 266)
FAILED tests/optim/test_scenario_run.py::test_sealed_e2_with_interrupted_timing_keeps_its_charge_and_unknown_duration | AssertionError [Q8]
FAILED tests/optim/test_scenario_run.py::test_overlapping_native_import_retries_one_measured_source | AssertionError [Q9]
FAILED tests/optim/test_scenario_run.py::test_f2_and_offline_reuse_keep_an_unproven_old_e2_attempt_unassessed | FileNotFoundError (WinError 206; path length 252)
FAILED tests/optim/test_scenario_run.py::test_real_observer_through_phase_one_f1_native_inventory_w9_and_f2 | FileNotFoundError (WinError 3; path length 518)
FAILED tests/optim/test_scenario_run.py::test_dispatcher_reconstructs_full_study_binding_from_signed_tray_control | FileNotFoundError (WinError 3; path length 276)
FAILED tests/optim/test_scenario_run.py::test_full_study_register_dispatches_only_the_free_condenser_comparison | FileNotFoundError (WinError 3; path length 498)
ERROR tests/optim/test_capex_gap_reporting.py::test_w9_and_first_f2_refuse_c0_reassignment_after_a_proven_scope[same-bytes-another-path] | FileNotFoundError (WinError 3; path length 266)
ERROR tests/optim/test_capex_gap_reporting.py::test_w9_and_first_f2_refuse_c0_reassignment_after_a_proven_scope[different-bytes-and-path] | FileNotFoundError (WinError 3; path length 266)
ERROR tests/optim/test_capex_gap_reporting.py::test_first_f2_and_w9_read_relocated_w9_register_under_its_original_identity[all] | FileNotFoundError (WinError 3; path length 266)
ERROR tests/optim/test_capex_gap_reporting.py::test_first_f2_and_w9_read_relocated_w9_register_under_its_original_identity[digest] | FileNotFoundError (WinError 3; path length 266)
ERROR tests/optim/test_capex_gap_reporting.py::test_first_f2_and_w9_read_relocated_w9_register_under_its_original_identity[neither] | FileNotFoundError (WinError 3; path length 266)
ERROR tests/optim/test_capex_gap_reporting.py::test_unrelated_w9_scope_does_not_supply_register_evidence | FileNotFoundError (WinError 3; path length 266)
```

- The skipped tests (29.1, item 4; 31.1, item 7), as pytest 9.2.0 prints them with `-rs --no-fold-skipped`: one line per test, its full name, then ` - ` and its reason, which pytest begins with `Skipped: `.

```text
SKIPPED tests/optim/test_full_study_store_regression_receipt.py::test_historical_science_is_preserved_and_the_one_use_account_stays_ineligible - Skipped: archived first-E1 receipt is absent from this checkout
SKIPPED tests/optim/test_nominal_report.py::test_local_renderer_brushes_linked_subjects_and_resets - Skipped: the optional Node CLI is needed to exercise the client-side brushes
SKIPPED tests/optim/test_nominal_report.py::test_reactor_shell_pair_survives_missing_plant_capex_and_no_front[qualified_staging] - Skipped: additional integration case requires the locally staged qualification register
SKIPPED tests/optim/test_screening_engine.py::test_the_chain_engine_equals_the_bench_engine_on_the_stored_bench_point - Skipped: the stored bench point (row S1 and run 6's base folder) is not on this machine
SKIPPED tests/optim/test_spec_loop_command.py::test_agents_on_without_the_harness_is_refused_before_any_stage - Skipped: B-S2's harness is on this tree (an integrated tree): the refusal it tests cannot happen here (amendment 12, 12.3, B-S1, item 7)
SKIPPED tests/paper/test_pack_run.py::test_a_link_inside_the_folder_is_refused - Skipped: this machine does not let the test make a symbolic link
```

### b7c9242 (with `-rfEs --no-fold-skipped --tb=line`): 10462 passed, 123 failed, 6 skipped, 6 errors

- Commit: b7c9242c9fcf8322b70ff4aaec57608cfb4e2b06, the head of `sprint/int-gen-1` at the look of 00:09 UTC on Fri 4 Dec (at the look of 00:03 it was still 1552ec5) and still at 00:55 UTC: a build of Fri 00:07, made at 00:07:24 UTC. Amendment 59 (00:02), 59.1, item 5, announces the next build and says that amendment 60 names it; at 00:09 no amendment names b7c9242. It is nine merges, committed 00:07:19 to 00:07:24 UTC, of `sprint/dec7` at f85287d and of `sprint/a-s1-launcher` at ac2d962, `sprint/a-s2-screening-capex` at 8152b14, `sprint/a-s3-correction` at 8c75795, `sprint/b-s1-spec-loop` at 3d90492, `sprint/b-s2-agents` at 3361dbd, `sprint/p-s1-paper-tools` at 0b99c46, `sprint/c-r-rehearsal` at 65bfc03 and `sprint/r-s1-steps` at a83ea83; their messages say the suites of this build run on machine C. It holds 1552ec5, this runner's last result (`git merge-base --is-ancestor`), with 75 commits since then that are not merges. 34 files differ from 1552ec5 (4 added, 30 changed): 20 under `docs/optimization` (the 4 added files among them, lists of SHA-256 values under `progress/`); 6 under `sketch2sim/optim`: `agents/a3_tradeoff.py`, `run_search.py`, `spec_loop/free_rounds.py`, `spec_loop/instructions/builder.md`, `spec_loop/stage.py` and `spec_loop/values_agent.py`; 7 under `tests/optim`: `b_s2_helpers.py`, `c_r_helpers.py`, `test_agents_a3.py`, `test_run_case.py`, `test_run_search.py`, `test_spec_loop_free_rounds.py` and `test_spec_loop_values_agent.py`; and `tools/sprint/run_case.py` (`git diff --name-status 1552ec5 b7c9242`). It adds no test file. pytest used its default temp folder, `C:\Users\JSP\AppData\Local\Temp\pytest-of-JSP\pytest-168` as the messages show. `git status` of the run folder: detached at that commit and clean, before and after the run.
- Flags: `-rfEs --no-fold-skipped --tb=line`, without `--basetemp`.
- Read before the run (fetch at 00:09 UTC): `sprint/dec7` at f85287d, with amendment 59 (00:02), which does not tell the suite runner to stop. 59.1, item 6: B-S1's second try of whole cs4 from the build that amendment 60 names needs "machine C's entry on that build shows no new failure and no new error against 1552ec5". At the fetch after the run (00:55 UTC), `sprint/dec7` was at 5b33608.
- C-R's marker `logs\notes_C\HYSYS_IN_USE_C-R.md`: absent at 00:09 UTC. No Python process was running on machine C when the run started (process list with command lines, read at 00:09:15 UTC).
- `tools\bench\cs4_settings\optim_settings.xlsx`: it exists in the run folder, and git tracks it at this commit (checked at 00:09 UTC).
- Start: 2026-12-04 00:09:46 UTC. End: 2026-12-04 00:55:15 UTC. Both read from the clock by the command line.
- pytest's last line: `123 failed, 10462 passed, 6 skipped, 257 warnings, 6 errors in 2723.88s (0:45:23)`. Exit code 1. Tests counted: 10597, against 10574 in 1552ec5: 23 more, all of them passed; failed, skipped and errors are unchanged. The run shows no xfailed, xpassed or deselected test.
- Against the last result, 1552ec5 (the build of Thu 21:49, the build of B-S1's first try of whole cs4 (53.1; 54.3); the build before):
  - New failures: none.
  - New errors: none.
  - Gone: none.
  - Changed: none. The 129 are the same tests as in 1552ec5, with the same status and exception class. One `AssertionError` text differs from 1552ec5 only in the address of an object, which changes from run to run: Q9.
  - So no test fails or errs here that did not fail or err on 1552ec5.
- Against 458b060's entry and the two tests of 31.1, item 4 (24.5, item 6; 31.1, item 4). This is this runner's comparison of the lists; it judges nothing and reads no `PARTS.md`.
  - Failed or erring here and not in 458b060's entry: 2 failed tests, the two that 31.1, item 4, names; no error. How each ends: `tests/optim/test_scenario_evidence.py::test_scoped_tray_receipt_replays_the_verified_e1_configuration[C0-0.2]`: `FileNotFoundError: [Errno 2] No such file or directory`, raised at `tempfile.py:255` of Python 3.13; the path it names is 260 characters long and lies under pytest's temp folder, `C:\Users\JSP\AppData\Local\Temp\pytest-of-JSP\pytest-168\`. `[C0-0.3]`: the same error, raised at the same place; its path is 260 characters long, under the same temp folder.
  - In 458b060's entry and neither failed nor erring here: 2, the same two as on efd0b15 to 1552ec5: `tests/optim/test_agents_basis.py::test_until_the_fold_is_built_each_return_found_stops_by_d0s_name` and `tests/optim/test_run_search.py::test_a_flat_plain_base_end_to_end_through_f1_and_f2[True]`.
- Skipped: 6, the same 6 tests as on 1552ec5, 0e9d433 and edd73ed, with the same reasons. Their list follows the list of failed and erring tests, at the end of this entry.
- Test files: this build changes seven files under `tests/optim` and adds none (named under "Commit" above; `git diff --name-status 1552ec5 b7c9242 -- tests`). Read from the diffs' text, five of them add 20 test functions and remove 1: `test_agents_a3.py` adds 9 (and two `parametrize` lines), `test_run_case.py` adds 4 and removes `test_basis_and_the_reviewer_get_the_client_limit_from_the_harness_pin` (and adds one `parametrize` line), `test_run_search.py` adds 2 (and one `parametrize` line), `test_spec_loop_free_rounds.py` adds 1 and `test_spec_loop_values_agent.py` adds 4; `b_s2_helpers.py` and `c_r_helpers.py` add or remove no test function. No test of these seven files failed, erred or was skipped. The 23 tests more all passed; pytest's `-q` prints no names of passed tests, so this entry does not name them. This runner ran no file alone.
- Where they are. All 129 failed and erring tests (123 failed, 6 errors) are in `tests\optim`; none is in `tests\paper`. Of the 6 skipped, 5 are in `tests\optim` and 1 in `tests\paper`.

| File | 1552ec5: failed | 1552ec5: errors | b7c9242: failed | b7c9242: errors |
|---|---|---|---|---|
| tests/optim/test_capex_gap_reporting.py | 5 | 6 | 5 | 6 |
| tests/optim/test_m2_deferred_run3.py | 3 |  | 3 |  |
| tests/optim/test_m2_first_e1_attempt3.py | 1 |  | 1 |  |
| tests/optim/test_m2_first_e1_attestation.py | 5 |  | 5 |  |
| tests/optim/test_m2_first_e1_driver.py | 7 |  | 7 |  |
| tests/optim/test_m2_run6_evidence.py | 8 |  | 8 |  |
| tests/optim/test_nominal_report.py | 37 |  | 37 |  |
| tests/optim/test_pareto_run.py | 17 |  | 17 |  |
| tests/optim/test_scenario_evidence.py | 10 |  | 10 |  |
| tests/optim/test_scenario_run.py | 30 |  | 30 |  |
| Total | 123 | 6 | 123 | 6 |

- The exception at the end: `FileNotFoundError` 102 (96 failed, 6 errors); `AssertionError` 15; `sketch2sim.optim.m2_invocation.MissingSource` 12. The `FileNotFoundError` codes:
  - WinError 3: 94 (the paths named are 266 to 570 characters long; one message names no path);
  - Errno 2: 6 (four paths of 260 characters, two of 262);
  - WinError 206: 2 (252 characters).
- 105 of the 129 end in a `FileNotFoundError` or in an `AssertionError` that quotes WinError 3: the same 105 tests as on 1552ec5, 0e9d433, edd73ed, d9b1d79, b8e6c0f, 2ee713c, 8503fe8, 9c49c86, 3fc8dc1, 11c0149 and 325d136. 104 of them name a path of 252 to 570 characters; one names no path (`tests/optim/test_m2_run6_evidence.py::test_verified_host_declarations_do_not_import_historical_science_into_m2`, WinError 3 at `sketch2sim\optim\m2_invocation.py:76`).
- The `AssertionError` texts. They are numbered within this entry, cut at the first 200 characters and taken from the E lines of the final exception; `\n` stands for a line break.

```text
Q1 (4: 1 failed at tests\optim\test_m2_first_e1_attestation.py:451, 1 failed at tests\optim\test_m2_first_e1_attestation.py:610, 1 failed at tests\optim\test_m2_first_e1_attestation.py:633, 1 failed at tests\optim\test_m2_first_e1_attestation.py:696): AssertionError: first-e1: Run 6 historical acceptance is retained; unqualified M2 planning source: sketch2sim/optim/completion_exec.py
Q2 (3: 3 failed at tests\optim\test_m2_deferred_run3.py:231): AssertionError: Traceback (most recent call last):\n  File "C:\work\wt_c_suites_run\tests\optim\test_m2_deferred_run3.py", line 15, in <module>\n    import pytest\nModuleNotFoundError: No module named
Q3 (2: 1 failed at tests\optim\test_m2_run6_evidence.py:678, 1 failed at tests\optim\test_m2_run6_evidence.py:694): AssertionError: Regex pattern did not match.\nExpected regex: 'unqualified M2 planning source: sketch2sim/optim/spec_manifest.py'\nActual message: 'Run 6 historical acceptance is retained; unqualified
Q4 (1: 1 failed at tests\optim\test_m2_first_e1_attestation.py:549): AssertionError: assert 'fresh paid evaluation on an empty ledger' in 'first-e1: Run 6 historical acceptance is retained; unqualified M2 planning source: sketch2sim/optim/completion_exec.py\n'\n+  wher
Q5 (1: 1 failed at tests\optim\test_m2_run4_evidence.py:1061): AssertionError: assert 'D15 accepted-base identity' in 'first-e1: Run 6 historical acceptance is retained; unqualified M2 planning source: sketch2sim/optim/completion_exec.py\n'\n+  where 'first-e1: R
Q6 (1: 1 failed at tests\optim\test_scenario_run.py:402): AssertionError: Regex pattern did not match.\nExpected regex: 'fixture interruption'\nActual message: "[WinError 3] 系统找不到指定的路径。: 'C:\\\\Users\\\\JSP\\\\AppData\\\\Local\\\\Temp\\\\pytest-of-JSP\\\\pyt
Q7 (1: 1 failed at tests\optim\test_scenario_run.py:724): AssertionError: Regex pattern did not match.\nExpected regex: 'did not return'\nActual message: "[WinError 3] 系统找不到指定的路径。: 'C:\\\\Users\\\\JSP\\\\AppData\\\\Local\\\\Temp\\\\pytest-of-JSP\\\\pytest-16
Q8 (1: 1 failed at tests\optim\test_scenario_run.py:829): AssertionError: Regex pattern did not match.\nExpected regex: 'completion time'\nActual message: "[WinError 3] 系统找不到指定的路径。: 'C:\\\\Users\\\\JSP\\\\AppData\\\\Local\\\\Temp\\\\pytest-of-JSP\\\\pytest-1
Q9 (1: 1 failed at tests\optim\test_scenario_run.py:867): assert False\n+  where False = wait(timeout=15)\n+    where wait = <threading.Event at 0x290548703b0: unset>.wait
```

- Every failed test and every error, by its full name, with its exception and the quote of an `AssertionError`. "new" marks a test that did not fail or err in 1552ec5; no line here has it. "not in 458b060's entry" marks a test that 458b060's entry does not hold, with the amendment that names it.

```text
FAILED tests/optim/test_capex_gap_reporting.py::test_f2_and_w9_identify_the_same_search_register_and_replay_it | FileNotFoundError (WinError 3; path length 486)
FAILED tests/optim/test_capex_gap_reporting.py::test_later_gap_in_an_unpinned_run_root_cannot_establish_search_evidence | FileNotFoundError (WinError 3; path length 518)
FAILED tests/optim/test_capex_gap_reporting.py::test_legacy_no_gap_still_reports_and_refuses_a_later_addition | FileNotFoundError (WinError 3; path length 486)
FAILED tests/optim/test_capex_gap_reporting.py::test_legacy_w9_replays_a_sealed_assessment_after_a_later_gap | FileNotFoundError (WinError 3; path length 266)
FAILED tests/optim/test_capex_gap_reporting.py::test_a_gap_present_at_the_original_search_survives_w9_only_recovery | FileNotFoundError (WinError 3; path length 266)
FAILED tests/optim/test_m2_deferred_run3.py::test_fresh_process_import_boundary[first-e1] | AssertionError [Q2]
FAILED tests/optim/test_m2_deferred_run3.py::test_fresh_process_import_boundary[verify-first] | AssertionError [Q2]
FAILED tests/optim/test_m2_deferred_run3.py::test_fresh_process_import_boundary[producer-first] | AssertionError [Q2]
FAILED tests/optim/test_m2_first_e1_attempt3.py::test_third_science_and_m2_spend_the_same_c0_point_only_once | sketch2sim.optim.m2_invocation.MissingSource
FAILED tests/optim/test_m2_first_e1_attestation.py::test_public_one_paid_first_only_and_cross_study_import_and_repeat_refused | AssertionError [Q1]
FAILED tests/optim/test_m2_first_e1_attestation.py::test_ledger_inserted_after_preflight_is_rejected_under_its_lease | AssertionError [Q4]
FAILED tests/optim/test_m2_first_e1_attestation.py::test_unrelated_input_name_preserves_ordinary_run6_public_evaluation | AssertionError [Q1]
FAILED tests/optim/test_m2_first_e1_attestation.py::test_paid_comparison_uses_freshly_audited_readings | AssertionError [Q1]
FAILED tests/optim/test_m2_first_e1_attestation.py::test_ordinary_c0_writer_cannot_enter_during_paid_evaluation_or_terminal_accounting | AssertionError [Q1]
FAILED tests/optim/test_m2_first_e1_driver.py::test_first_e1_public_owner_pays_once_and_separate_terminal_can_only_read | sketch2sim.optim.m2_invocation.MissingSource
FAILED tests/optim/test_m2_first_e1_driver.py::test_stale_or_foreign_context_and_tampered_producer_do_not_reach_a_session | sketch2sim.optim.m2_invocation.MissingSource
FAILED tests/optim/test_m2_first_e1_driver.py::test_fixed_structure_refusal_keeps_no_paid_call | sketch2sim.optim.m2_invocation.MissingSource
FAILED tests/optim/test_m2_first_e1_driver.py::test_recovery_cap_evidence_identifies_the_observed_reset_event | sketch2sim.optim.m2_invocation.MissingSource
FAILED tests/optim/test_m2_first_e1_driver.py::test_session_must_be_the_registered_object_before_open_or_spend | sketch2sim.optim.m2_invocation.MissingSource
FAILED tests/optim/test_m2_first_e1_driver.py::test_similar_material_objects_cannot_replace_the_single_authorized_grant | sketch2sim.optim.m2_invocation.MissingSource
FAILED tests/optim/test_m2_first_e1_driver.py::test_measured_heater_duty_difference_preserves_the_negative_paid_row | sketch2sim.optim.m2_invocation.MissingSource
FAILED tests/optim/test_m2_run6_evidence.py::test_only_producer_base_and_registered_inputs_can_supply_the_study | sketch2sim.optim.m2_invocation.MissingSource
FAILED tests/optim/test_m2_run6_evidence.py::test_two_public_standin_purposes_preserve_d15_and_paid_accounting | AssertionError [Q5]
FAILED tests/optim/test_m2_run6_evidence.py::test_verified_host_declarations_do_not_import_historical_science_into_m2 | FileNotFoundError (WinError 3)
FAILED tests/optim/test_m2_run6_evidence.py::test_historical_verdict_is_independent_of_downstream_plan_compatibility | sketch2sim.optim.m2_invocation.MissingSource
FAILED tests/optim/test_m2_run6_evidence.py::test_exact_run6_planner_editions[old-catalogue-old-capex-first_e1] | sketch2sim.optim.m2_invocation.MissingSource
FAILED tests/optim/test_m2_run6_evidence.py::test_exact_run6_planner_editions[study-catalogue-study-capex-first_e1] | sketch2sim.optim.m2_invocation.MissingSource
FAILED tests/optim/test_m2_run6_evidence.py::test_changed_run6_planner_source_prevents_reconstruction[e1_wrong_source] | AssertionError [Q3]
FAILED tests/optim/test_m2_run6_evidence.py::test_a_later_unqualified_source_keeps_its_historical_verdict | AssertionError [Q3]
FAILED tests/optim/test_nominal_report.py::test_f1_to_f2_finished_report_with_measured_pairs[0] | FileNotFoundError (WinError 3; path length 486)
FAILED tests/optim/test_nominal_report.py::test_f1_to_f2_finished_report_with_measured_pairs[1] | FileNotFoundError (WinError 3; path length 486)
FAILED tests/optim/test_nominal_report.py::test_f1_to_f2_finished_report_with_measured_pairs[2] | FileNotFoundError (WinError 3; path length 486)
FAILED tests/optim/test_nominal_report.py::test_pre_phase_one_no_reference | FileNotFoundError (WinError 3; path length 486)
FAILED tests/optim/test_nominal_report.py::test_stale_f1_delivery_or_changed_ledger_cannot_replace_report | FileNotFoundError (WinError 3; path length 486)
FAILED tests/optim/test_nominal_report.py::test_report_only_finance_rerender_costs_no_solve_or_change_to_f1 | FileNotFoundError (WinError 3; path length 486)
FAILED tests/optim/test_nominal_report.py::test_foreign_cold_metrics_cannot_be_rendered_with_true_index | FileNotFoundError (WinError 3; path length 486)
FAILED tests/optim/test_nominal_report.py::test_w9_matrix_is_content_addressed_and_weight_rerender_preserves_it | FileNotFoundError (WinError 3; path length 486)
FAILED tests/optim/test_nominal_report.py::test_aggregate_only_historical_report_uses_f1_producing_identity | FileNotFoundError (WinError 3; path length 486)
FAILED tests/optim/test_nominal_report.py::test_reopened_terminal_with_no_new_rows_cannot_publish_a_finished_report | FileNotFoundError (WinError 3; path length 486)
FAILED tests/optim/test_nominal_report.py::test_external_candidate_attempt_and_selection_retrievable_from_published_receipt | FileNotFoundError (WinError 206; path length 252)
FAILED tests/optim/test_nominal_report.py::test_unknown_verified_emission_breakdown_remains_unknown_in_published_report | FileNotFoundError (WinError 3; path length 486)
FAILED tests/optim/test_nominal_report.py::test_unresolved_fronts_retain_the_actual_e3_pair_evidence[insufficient_calibration] | FileNotFoundError (WinError 3; path length 486)
FAILED tests/optim/test_nominal_report.py::test_unresolved_fronts_retain_the_actual_e3_pair_evidence[estimator_sensitive] | FileNotFoundError (WinError 3; path length 486)
FAILED tests/optim/test_nominal_report.py::test_unresolved_fronts_retain_the_actual_e3_pair_evidence[incomplete_evidence] | FileNotFoundError (WinError 3; path length 486)
FAILED tests/optim/test_nominal_report.py::test_report_status_distinguishes_an_old_intact_bundle_from_new_front_and_retry | FileNotFoundError (WinError 3; path length 486)
FAILED tests/optim/test_nominal_report.py::test_bound_prior_sources_survive_a_later_base_and_reject_unrelated_current_inputs | FileNotFoundError (WinError 3; path length 486)
FAILED tests/optim/test_nominal_report.py::test_direct_historical_source_bytes_require_independent_producing_pins | FileNotFoundError (WinError 3; path length 486)
FAILED tests/optim/test_nominal_report.py::test_rendered_native_conventions_from_a_real_f1_front_and_stored_w9_attempts[-2.5-True] | FileNotFoundError (Errno 2; path length 260)
FAILED tests/optim/test_nominal_report.py::test_rendered_native_conventions_from_a_real_f1_front_and_stored_w9_attempts[200.0-False] | FileNotFoundError (Errno 2; path length 260)
FAILED tests/optim/test_nominal_report.py::test_recheck_only_relevant_c0_claims_at_the_report_commit[producer_base_key] | FileNotFoundError (WinError 3; path length 486)
FAILED tests/optim/test_nominal_report.py::test_recheck_only_relevant_c0_claims_at_the_report_commit[selected_snapshot] | FileNotFoundError (WinError 3; path length 486)
FAILED tests/optim/test_nominal_report.py::test_recheck_only_relevant_c0_claims_at_the_report_commit[unrelated_invocation] | FileNotFoundError (WinError 3; path length 486)
FAILED tests/optim/test_nominal_report.py::test_c0_can_replace_its_manifest_while_f2_reads_the_open_generation | FileNotFoundError (WinError 3; path length 486)
FAILED tests/optim/test_nominal_report.py::test_archived_legacy_sources_remain_available_on_a_frozen_weight_only_presentation | FileNotFoundError (WinError 3; path length 486)
FAILED tests/optim/test_nominal_report.py::test_report_status_rechecks_original_case_with_intact_delivered_copies[replaced] | FileNotFoundError (WinError 3; path length 486)
FAILED tests/optim/test_nominal_report.py::test_report_status_rechecks_original_case_with_intact_delivered_copies[missing] | FileNotFoundError (WinError 3; path length 486)
FAILED tests/optim/test_nominal_report.py::test_report_status_rechecks_original_case_with_intact_delivered_copies[earlier_receipt] | FileNotFoundError (WinError 3; path length 486)
FAILED tests/optim/test_nominal_report.py::test_actual_report_names_weight_convention_and_arithmetic_coverage | FileNotFoundError (WinError 3; path length 486)
FAILED tests/optim/test_nominal_report.py::test_regular_report_lists_every_linear_only_subject_and_affected_objective | FileNotFoundError (WinError 3; path length 486)
FAILED tests/optim/test_nominal_report.py::test_cold_negative_slack_keeps_its_sign_and_units_at_zero_official_width | FileNotFoundError (WinError 3; path length 486)
FAILED tests/optim/test_nominal_report.py::test_report_and_basis_show_the_estimate_bound_to_the_stored_study | FileNotFoundError (WinError 3; path length 486)
FAILED tests/optim/test_nominal_report.py::test_reactor_shell_pair_survives_missing_plant_capex_and_no_front[representative] | FileNotFoundError (WinError 3; path length 500)
FAILED tests/optim/test_nominal_report.py::test_reactor_shell_pair_survives_missing_plant_capex_and_no_front[historical] | FileNotFoundError (WinError 3; path length 500)
FAILED tests/optim/test_nominal_report.py::test_reactor_shell_pair_survives_missing_plant_capex_and_no_front[gap_source] | FileNotFoundError (WinError 3; path length 500)
FAILED tests/optim/test_nominal_report.py::test_reactor_shell_pair_survives_missing_plant_capex_and_no_front[wrong_ratio] | FileNotFoundError (WinError 3; path length 500)
FAILED tests/optim/test_nominal_report.py::test_reactor_shell_pair_survives_missing_plant_capex_and_no_front[hydraulic_source] | FileNotFoundError (WinError 3; path length 500)
FAILED tests/optim/test_pareto_run.py::test_finish_and_repeat_stopped_e3[0] | FileNotFoundError (WinError 3; path length 496)
FAILED tests/optim/test_pareto_run.py::test_finish_and_repeat_stopped_e3[1] | FileNotFoundError (WinError 3; path length 496)
FAILED tests/optim/test_pareto_run.py::test_finish_and_repeat_stopped_e3[2] | FileNotFoundError (WinError 3; path length 496)
FAILED tests/optim/test_pareto_run.py::test_cli_reports_the_estimate_used_by_f2[None] | FileNotFoundError (WinError 3; path length 496)
FAILED tests/optim/test_pareto_run.py::test_cli_reports_the_estimate_used_by_f2[verified] | FileNotFoundError (WinError 3; path length 496)
FAILED tests/optim/test_pareto_run.py::test_cli_reports_the_estimate_used_by_f2[research] | FileNotFoundError (WinError 3; path length 496)
FAILED tests/optim/test_pareto_run.py::test_early_budget_and_reopened_search_are_distinct | FileNotFoundError (WinError 3; path length 496)
FAILED tests/optim/test_pareto_run.py::test_weight_only_cli_uses_named_c0_snapshot_for_legacy_record | FileNotFoundError (WinError 3; path length 496)
FAILED tests/optim/test_pareto_run.py::test_missing_f2_source_retains_verified_f1_and_retries | FileNotFoundError (WinError 3; path length 496)
FAILED tests/optim/test_pareto_run.py::test_reads_d12_edits_from_the_producing_base_only | FileNotFoundError (WinError 3; path length 496)
FAILED tests/optim/test_pareto_run.py::test_interrupted_f2_report_can_be_retried_from_the_same_costed_ledger | FileNotFoundError (WinError 3; path length 496)
FAILED tests/optim/test_pareto_run.py::test_concurrent_c0_registration_and_paid_completion_survive | FileNotFoundError (WinError 3; path length 496)
FAILED tests/optim/test_pareto_run.py::test_newer_root_basis_cannot_replace_historical_case[True-True] | FileNotFoundError (WinError 3; path length 496)
FAILED tests/optim/test_pareto_run.py::test_interrupted_weight_rerender_identifies_old_report_and_realigns | FileNotFoundError (WinError 3; path length 496)
FAILED tests/optim/test_pareto_run.py::test_first_historical_report_uses_checked_m2_source_paths | FileNotFoundError (WinError 3; path length 496)
FAILED tests/optim/test_pareto_run.py::test_old_report_keeps_its_front_identity_when_source_archive_is_unavailable | FileNotFoundError (WinError 3; path length 496)
FAILED tests/optim/test_pareto_run.py::test_d12_stage_count_uses_the_declared_typed_column_member | FileNotFoundError (WinError 3; path length 496)
FAILED tests/optim/test_scenario_evidence.py::test_receipt_pins_matrix_and_reloads_without_new_assessment | FileNotFoundError (WinError 3; path length 546)
FAILED tests/optim/test_scenario_evidence.py::test_distinct_source_and_target_receipt_survives_replacement | FileNotFoundError (WinError 3; path length 566)
FAILED tests/optim/test_scenario_evidence.py::test_all_three_tolerances_change_observed_feasibility_and_report_choices | FileNotFoundError (WinError 3; path length 564)
FAILED tests/optim/test_scenario_evidence.py::test_previous_native_receipt_is_retrievable_without_inheriting_old_acceptance | FileNotFoundError (WinError 3; path length 566)
FAILED tests/optim/test_scenario_evidence.py::test_qualified_study_keeps_its_original_bytes_through_portable_w9_receipt | FileNotFoundError (WinError 3; path length 570)
FAILED tests/optim/test_scenario_evidence.py::test_scoped_tray_receipt_replays_the_verified_e1_configuration[C0-0.2] | FileNotFoundError (Errno 2; path length 260) | not in 458b060's entry; named in 31.1, item 4
FAILED tests/optim/test_scenario_evidence.py::test_scoped_tray_receipt_replays_the_verified_e1_configuration[C0-0.3] | FileNotFoundError (Errno 2; path length 260) | not in 458b060's entry; named in 31.1, item 4
FAILED tests/optim/test_scenario_evidence.py::test_genuine_lost_cold_save_reports_only_its_ledger_subtotal_through_f2 | FileNotFoundError (WinError 3; path length 518)
FAILED tests/optim/test_scenario_evidence.py::test_received_legacy_time_binds_original_pre_run_code_and_ledger[567b0d5feb8dc8adca0cbb40ed920888e5f6ad1a663f281afb2d5a375b7ae637-0.4-e1_candidate-True] | FileNotFoundError (Errno 2; path length 262)
FAILED tests/optim/test_scenario_evidence.py::test_received_legacy_time_binds_original_pre_run_code_and_ledger[d9b81af864a84f755e9ea381429b651daef2faf0b21241f0310b3c1b2eb75cf9-0.4-e1_candidate-True] | FileNotFoundError (Errno 2; path length 262)
FAILED tests/optim/test_scenario_run.py::test_recost_from_reported_case_then_reuse_without_another_calculation | FileNotFoundError (WinError 3; path length 266)
FAILED tests/optim/test_scenario_run.py::test_unfunded_e2_is_deferred_without_new_attempt_or_solve[absent] | FileNotFoundError (WinError 3; path length 266)
FAILED tests/optim/test_scenario_run.py::test_unfunded_e2_is_deferred_without_new_attempt_or_solve[reserved] | FileNotFoundError (WinError 3; path length 266)
FAILED tests/optim/test_scenario_run.py::test_unfunded_e2_is_deferred_without_new_attempt_or_solve[wrong_readiness] | FileNotFoundError (WinError 3; path length 266)
FAILED tests/optim/test_scenario_run.py::test_unfunded_e2_is_deferred_without_new_attempt_or_solve[stop] | FileNotFoundError (WinError 3; path length 266)
FAILED tests/optim/test_scenario_run.py::test_altered_or_wrong_case_packet_cannot_supply_a_stage_result | FileNotFoundError (WinError 3; path length 498)
FAILED tests/optim/test_scenario_run.py::test_normal_native_import_and_persistent_consumer_without_a_native_allowance | FileNotFoundError (WinError 3; path length 266)
FAILED tests/optim/test_scenario_run.py::test_conflicting_attempt_and_foreign_or_unknown_request_preserve_history | FileNotFoundError (WinError 3; path length 266)
FAILED tests/optim/test_scenario_run.py::test_all_missing_stage_data_are_visible_and_changed_generation_refuses | FileNotFoundError (WinError 3; path length 498)
FAILED tests/optim/test_scenario_run.py::test_old_front_refuses_a_newly_installed_presentation | FileNotFoundError (WinError 3; path length 266)
FAILED tests/optim/test_scenario_run.py::test_recover_interrupted_import_and_keep_first_observation | AssertionError [Q6]
FAILED tests/optim/test_scenario_run.py::test_elapsed_work_can_spend_the_reserved_interval_before_recost | FileNotFoundError (WinError 3; path length 266)
FAILED tests/optim/test_scenario_run.py::test_subject_from_other_case_and_substituted_economics_are_not_reused | FileNotFoundError (WinError 3; path length 266)
FAILED tests/optim/test_scenario_run.py::test_time_release_covers_all_unassessed_tied_candidates | FileNotFoundError (WinError 3; path length 266)
FAILED tests/optim/test_scenario_run.py::test_busy_source_and_replaced_relevant_register_cannot_publish | FileNotFoundError (WinError 3; path length 266)
FAILED tests/optim/test_scenario_run.py::test_empty_verified_cohort_costs_nothing | FileNotFoundError (WinError 3; path length 498)
FAILED tests/optim/test_scenario_run.py::test_an_authenticated_read_of_the_wrong_stage_count_cannot_be_admitted | FileNotFoundError (WinError 3; path length 266)
FAILED tests/optim/test_scenario_run.py::test_matching_numerics_cannot_admit_a_substituted_first_economic_plan | FileNotFoundError (WinError 3; path length 266)
FAILED tests/optim/test_scenario_run.py::test_scoped_e2_reuse_needs_no_design_basis_or_second_assessment | FileNotFoundError (WinError 3; path length 266)
FAILED tests/optim/test_scenario_run.py::test_unproved_historical_register_keeps_a_missing_source_record | FileNotFoundError (WinError 3; path length 498)
FAILED tests/optim/test_scenario_run.py::test_native_packet_cannot_become_two_measurements_and_distinct_run_is_retained | FileNotFoundError (WinError 3; path length 266)
FAILED tests/optim/test_scenario_run.py::test_interrupted_e2_has_item_time_and_only_unfinished_cost_on_retry | AssertionError [Q7]
FAILED tests/optim/test_scenario_run.py::test_pinned_packet_restoration_and_private_snapshot_survive_external_disappearance | FileNotFoundError (WinError 3; path length 266)
FAILED tests/optim/test_scenario_run.py::test_last_physical_recheck_preserves_sealed_attempt_after_replacement | FileNotFoundError (WinError 3; path length 266)
FAILED tests/optim/test_scenario_run.py::test_sealed_e2_with_interrupted_timing_keeps_its_charge_and_unknown_duration | AssertionError [Q8]
FAILED tests/optim/test_scenario_run.py::test_overlapping_native_import_retries_one_measured_source | AssertionError [Q9]
FAILED tests/optim/test_scenario_run.py::test_f2_and_offline_reuse_keep_an_unproven_old_e2_attempt_unassessed | FileNotFoundError (WinError 206; path length 252)
FAILED tests/optim/test_scenario_run.py::test_real_observer_through_phase_one_f1_native_inventory_w9_and_f2 | FileNotFoundError (WinError 3; path length 518)
FAILED tests/optim/test_scenario_run.py::test_dispatcher_reconstructs_full_study_binding_from_signed_tray_control | FileNotFoundError (WinError 3; path length 276)
FAILED tests/optim/test_scenario_run.py::test_full_study_register_dispatches_only_the_free_condenser_comparison | FileNotFoundError (WinError 3; path length 498)
ERROR tests/optim/test_capex_gap_reporting.py::test_w9_and_first_f2_refuse_c0_reassignment_after_a_proven_scope[same-bytes-another-path] | FileNotFoundError (WinError 3; path length 266)
ERROR tests/optim/test_capex_gap_reporting.py::test_w9_and_first_f2_refuse_c0_reassignment_after_a_proven_scope[different-bytes-and-path] | FileNotFoundError (WinError 3; path length 266)
ERROR tests/optim/test_capex_gap_reporting.py::test_first_f2_and_w9_read_relocated_w9_register_under_its_original_identity[all] | FileNotFoundError (WinError 3; path length 266)
ERROR tests/optim/test_capex_gap_reporting.py::test_first_f2_and_w9_read_relocated_w9_register_under_its_original_identity[digest] | FileNotFoundError (WinError 3; path length 266)
ERROR tests/optim/test_capex_gap_reporting.py::test_first_f2_and_w9_read_relocated_w9_register_under_its_original_identity[neither] | FileNotFoundError (WinError 3; path length 266)
ERROR tests/optim/test_capex_gap_reporting.py::test_unrelated_w9_scope_does_not_supply_register_evidence | FileNotFoundError (WinError 3; path length 266)
```

- The skipped tests (29.1, item 4; 31.1, item 7), as pytest 9.2.0 prints them with `-rs --no-fold-skipped`: one line per test, its full name, then ` - ` and its reason, which pytest begins with `Skipped: `.

```text
SKIPPED tests/optim/test_full_study_store_regression_receipt.py::test_historical_science_is_preserved_and_the_one_use_account_stays_ineligible - Skipped: archived first-E1 receipt is absent from this checkout
SKIPPED tests/optim/test_nominal_report.py::test_local_renderer_brushes_linked_subjects_and_resets - Skipped: the optional Node CLI is needed to exercise the client-side brushes
SKIPPED tests/optim/test_nominal_report.py::test_reactor_shell_pair_survives_missing_plant_capex_and_no_front[qualified_staging] - Skipped: additional integration case requires the locally staged qualification register
SKIPPED tests/optim/test_screening_engine.py::test_the_chain_engine_equals_the_bench_engine_on_the_stored_bench_point - Skipped: the stored bench point (row S1 and run 6's base folder) is not on this machine
SKIPPED tests/optim/test_spec_loop_command.py::test_agents_on_without_the_harness_is_refused_before_any_stage - Skipped: B-S2's harness is on this tree (an integrated tree): the refusal it tests cannot happen here (amendment 12, 12.3, B-S1, item 7)
SKIPPED tests/paper/test_pack_run.py::test_a_link_inside_the_folder_is_refused - Skipped: this machine does not let the test make a symbolic link
```

### 1552ec5 (with `-rfEs --no-fold-skipped --tb=line`): 10439 passed, 123 failed, 6 skipped, 6 errors

- Commit: 1552ec5083ff8090a7d2feb64ff9ef043c896c29, the head of `sprint/int-gen-1` at the look of 22:05 UTC on 3 Dec (at the fetch of 21:33 it was 0e9d433) and still at 23:07 UTC: the build of Thu 21:49 (53.1), made at 21:49:10 UTC. It is eight merges, committed 21:49:02 to 21:49:10 UTC, of `sprint/dec7` at 6e5fbd1 and of `sprint/a-s1-launcher` at cea5a73, `sprint/a-s2-screening-capex` at c3147ec, `sprint/a-s3-correction` at 564d8e3, `sprint/b-s1-spec-loop` at aa175c5, `sprint/b-s2-agents` at 7923673, `sprint/c-r-rehearsal` at 36a3120 and `sprint/r-s1-steps` at ff2e101; their messages say the suites of this build run on machine C. It holds 0e9d433, this runner's last result (`git merge-base --is-ancestor`), with 14 commits since then that are not merges. 12 files differ from 0e9d433, all changed and none added: 10 under `docs/optimization`, and `sketch2sim/optim/spec_loop/column_step.py` and `tests/optim/test_spec_loop_column_step.py`, both by B-S1's 35288a7 (`git diff --name-status 0e9d433 1552ec5`). pytest used its default temp folder, `C:\Users\JSP\AppData\Local\Temp\pytest-of-JSP\pytest-167` as the messages show. `git status` of the run folder: detached at that commit and clean, before and after the run.
- Flags: `-rfEs --no-fold-skipped --tb=line`, without `--basetemp`.
- Read before the run (fetch at 22:20 UTC, after the run on 0e9d433, and again at 22:21 UTC): `sprint/dec7` at 8b34b75, with amendment 54 (22:20), which does not tell the suite runner to stop. 53.1, item 4: "The suite runner takes 1552ec5 after its round on 0e9d433". 54.3, item 1 (b): B-S1's try of whole cs4 on machine B starts from 1552ec5 only when this entry shows, against 0e9d433, "New failures: none." and "New errors: none.". The entry on 0e9d433 was pushed at 22:21:17 UTC, and this round started at once. At the fetch after the run (23:07 UTC), `sprint/dec7` was at 6120fb4.
- C-R's marker `logs\notes_C\HYSYS_IN_USE_C-R.md`: absent at 22:21 UTC. No Python process was running on machine C when the run started (process list with command lines, read at 22:21:49 UTC).
- `tools\bench\cs4_settings\optim_settings.xlsx`: it exists in the run folder, and git tracks it at this commit (checked at 22:21 UTC).
- Start: 2026-12-03 22:22:00 UTC. End: 2026-12-03 23:07:11 UTC. Both read from the clock by the command line.
- pytest's last line: `123 failed, 10439 passed, 6 skipped, 257 warnings, 6 errors in 2705.68s (0:45:05)`. Exit code 1. Tests counted: 10574, against 10573 in 0e9d433: 1 more, and it passed; failed, skipped and errors are unchanged. The run shows no xfailed, xpassed or deselected test.
- Against the last result, 0e9d433 (the build of Thu 21:28, "the build of about 22:15", brought forward (52.6); the build before):
  - New failures: none.
  - New errors: none.
  - Gone: none.
  - Changed: none. The 129 are the same tests as in 0e9d433, with the same status and exception class. One `AssertionError` text differs from 0e9d433 only in the address of an object, which changes from run to run: Q9.
  - So no test fails or errs here that did not fail or err on 0e9d433.
- Against 458b060's entry and the two tests of 31.1, item 4 (24.5, item 6; 31.1, item 4). This is this runner's comparison of the lists; it judges nothing and reads no `PARTS.md`.
  - Failed or erring here and not in 458b060's entry: 2 failed tests, the two that 31.1, item 4, names; no error. How each ends: `tests/optim/test_scenario_evidence.py::test_scoped_tray_receipt_replays_the_verified_e1_configuration[C0-0.2]`: `FileNotFoundError: [Errno 2] No such file or directory`, raised at `tempfile.py:255` of Python 3.13; the path it names is 260 characters long and lies under pytest's temp folder, `C:\Users\JSP\AppData\Local\Temp\pytest-of-JSP\pytest-167\`. `[C0-0.3]`: the same error, raised at the same place; its path is 260 characters long, under the same temp folder.
  - In 458b060's entry and neither failed nor erring here: 2, the same two as on efd0b15 to 0e9d433: `tests/optim/test_agents_basis.py::test_until_the_fold_is_built_each_return_found_stops_by_d0s_name` and `tests/optim/test_run_search.py::test_a_flat_plain_base_end_to_end_through_f1_and_f2[True]`.
- Skipped: 6, the same 6 tests as on 0e9d433, edd73ed and d9b1d79, with the same reasons. Their list follows the list of failed and erring tests, at the end of this entry.
- Test files: this build changes one test file, `tests/optim/test_spec_loop_column_step.py` (B-S1's 35288a7; `git diff --name-status 0e9d433 1552ec5 -- tests`), and adds none. The change adds one test function and removes none: `test_the_column_that_the_prompt_shows_may_come_back_as_a_parameter` (read from the diff's text). It is in neither list, and the count rose by 1 with failed, skipped and errors unchanged: so the one test more is `tests/optim/test_spec_loop_column_step.py::test_the_column_that_the_prompt_shows_may_come_back_as_a_parameter`, and it passed. No test of that file failed, erred or was skipped. This runner ran no file alone.
- Where they are. All 129 failed and erring tests (123 failed, 6 errors) are in `tests\optim`; none is in `tests\paper`. Of the 6 skipped, 5 are in `tests\optim` and 1 in `tests\paper`.

| File | 0e9d433: failed | 0e9d433: errors | 1552ec5: failed | 1552ec5: errors |
|---|---|---|---|---|
| tests/optim/test_capex_gap_reporting.py | 5 | 6 | 5 | 6 |
| tests/optim/test_m2_deferred_run3.py | 3 |  | 3 |  |
| tests/optim/test_m2_first_e1_attempt3.py | 1 |  | 1 |  |
| tests/optim/test_m2_first_e1_attestation.py | 5 |  | 5 |  |
| tests/optim/test_m2_first_e1_driver.py | 7 |  | 7 |  |
| tests/optim/test_m2_run6_evidence.py | 8 |  | 8 |  |
| tests/optim/test_nominal_report.py | 37 |  | 37 |  |
| tests/optim/test_pareto_run.py | 17 |  | 17 |  |
| tests/optim/test_scenario_evidence.py | 10 |  | 10 |  |
| tests/optim/test_scenario_run.py | 30 |  | 30 |  |
| Total | 123 | 6 | 123 | 6 |

- The exception at the end: `FileNotFoundError` 102 (96 failed, 6 errors); `AssertionError` 15; `sketch2sim.optim.m2_invocation.MissingSource` 12. The `FileNotFoundError` codes:
  - WinError 3: 94 (the paths named are 266 to 570 characters long; one message names no path);
  - Errno 2: 6 (four paths of 260 characters, two of 262);
  - WinError 206: 2 (252 characters).
- 105 of the 129 end in a `FileNotFoundError` or in an `AssertionError` that quotes WinError 3: the same 105 tests as on 0e9d433, edd73ed, d9b1d79, b8e6c0f, 2ee713c, 8503fe8, 9c49c86, 3fc8dc1, 11c0149 and 325d136. 104 of them name a path of 252 to 570 characters; one names no path (`tests/optim/test_m2_run6_evidence.py::test_verified_host_declarations_do_not_import_historical_science_into_m2`, WinError 3 at `sketch2sim\optim\m2_invocation.py:76`).
- The `AssertionError` texts. They are numbered within this entry, cut at the first 200 characters and taken from the E lines of the final exception; `\n` stands for a line break.

```text
Q1 (4: 1 failed at tests\optim\test_m2_first_e1_attestation.py:451, 1 failed at tests\optim\test_m2_first_e1_attestation.py:610, 1 failed at tests\optim\test_m2_first_e1_attestation.py:633, 1 failed at tests\optim\test_m2_first_e1_attestation.py:696): AssertionError: first-e1: Run 6 historical acceptance is retained; unqualified M2 planning source: sketch2sim/optim/completion_exec.py
Q2 (3: 3 failed at tests\optim\test_m2_deferred_run3.py:231): AssertionError: Traceback (most recent call last):\n  File "C:\work\wt_c_suites_run\tests\optim\test_m2_deferred_run3.py", line 15, in <module>\n    import pytest\nModuleNotFoundError: No module named
Q3 (2: 1 failed at tests\optim\test_m2_run6_evidence.py:678, 1 failed at tests\optim\test_m2_run6_evidence.py:694): AssertionError: Regex pattern did not match.\nExpected regex: 'unqualified M2 planning source: sketch2sim/optim/spec_manifest.py'\nActual message: 'Run 6 historical acceptance is retained; unqualified
Q4 (1: 1 failed at tests\optim\test_m2_first_e1_attestation.py:549): AssertionError: assert 'fresh paid evaluation on an empty ledger' in 'first-e1: Run 6 historical acceptance is retained; unqualified M2 planning source: sketch2sim/optim/completion_exec.py\n'\n+  wher
Q5 (1: 1 failed at tests\optim\test_m2_run4_evidence.py:1061): AssertionError: assert 'D15 accepted-base identity' in 'first-e1: Run 6 historical acceptance is retained; unqualified M2 planning source: sketch2sim/optim/completion_exec.py\n'\n+  where 'first-e1: R
Q6 (1: 1 failed at tests\optim\test_scenario_run.py:402): AssertionError: Regex pattern did not match.\nExpected regex: 'fixture interruption'\nActual message: "[WinError 3] 系统找不到指定的路径。: 'C:\\\\Users\\\\JSP\\\\AppData\\\\Local\\\\Temp\\\\pytest-of-JSP\\\\pyt
Q7 (1: 1 failed at tests\optim\test_scenario_run.py:724): AssertionError: Regex pattern did not match.\nExpected regex: 'did not return'\nActual message: "[WinError 3] 系统找不到指定的路径。: 'C:\\\\Users\\\\JSP\\\\AppData\\\\Local\\\\Temp\\\\pytest-of-JSP\\\\pytest-16
Q8 (1: 1 failed at tests\optim\test_scenario_run.py:829): AssertionError: Regex pattern did not match.\nExpected regex: 'completion time'\nActual message: "[WinError 3] 系统找不到指定的路径。: 'C:\\\\Users\\\\JSP\\\\AppData\\\\Local\\\\Temp\\\\pytest-of-JSP\\\\pytest-1
Q9 (1: 1 failed at tests\optim\test_scenario_run.py:867): assert False\n+  where False = wait(timeout=15)\n+    where wait = <threading.Event at 0x1b2c6322ff0: unset>.wait
```

- Every failed test and every error, by its full name, with its exception and the quote of an `AssertionError`. "new" marks a test that did not fail or err in 0e9d433; no line here has it. "not in 458b060's entry" marks a test that 458b060's entry does not hold, with the amendment that names it.

```text
FAILED tests/optim/test_capex_gap_reporting.py::test_f2_and_w9_identify_the_same_search_register_and_replay_it | FileNotFoundError (WinError 3; path length 486)
FAILED tests/optim/test_capex_gap_reporting.py::test_later_gap_in_an_unpinned_run_root_cannot_establish_search_evidence | FileNotFoundError (WinError 3; path length 518)
FAILED tests/optim/test_capex_gap_reporting.py::test_legacy_no_gap_still_reports_and_refuses_a_later_addition | FileNotFoundError (WinError 3; path length 486)
FAILED tests/optim/test_capex_gap_reporting.py::test_legacy_w9_replays_a_sealed_assessment_after_a_later_gap | FileNotFoundError (WinError 3; path length 266)
FAILED tests/optim/test_capex_gap_reporting.py::test_a_gap_present_at_the_original_search_survives_w9_only_recovery | FileNotFoundError (WinError 3; path length 266)
FAILED tests/optim/test_m2_deferred_run3.py::test_fresh_process_import_boundary[first-e1] | AssertionError [Q2]
FAILED tests/optim/test_m2_deferred_run3.py::test_fresh_process_import_boundary[verify-first] | AssertionError [Q2]
FAILED tests/optim/test_m2_deferred_run3.py::test_fresh_process_import_boundary[producer-first] | AssertionError [Q2]
FAILED tests/optim/test_m2_first_e1_attempt3.py::test_third_science_and_m2_spend_the_same_c0_point_only_once | sketch2sim.optim.m2_invocation.MissingSource
FAILED tests/optim/test_m2_first_e1_attestation.py::test_public_one_paid_first_only_and_cross_study_import_and_repeat_refused | AssertionError [Q1]
FAILED tests/optim/test_m2_first_e1_attestation.py::test_ledger_inserted_after_preflight_is_rejected_under_its_lease | AssertionError [Q4]
FAILED tests/optim/test_m2_first_e1_attestation.py::test_unrelated_input_name_preserves_ordinary_run6_public_evaluation | AssertionError [Q1]
FAILED tests/optim/test_m2_first_e1_attestation.py::test_paid_comparison_uses_freshly_audited_readings | AssertionError [Q1]
FAILED tests/optim/test_m2_first_e1_attestation.py::test_ordinary_c0_writer_cannot_enter_during_paid_evaluation_or_terminal_accounting | AssertionError [Q1]
FAILED tests/optim/test_m2_first_e1_driver.py::test_first_e1_public_owner_pays_once_and_separate_terminal_can_only_read | sketch2sim.optim.m2_invocation.MissingSource
FAILED tests/optim/test_m2_first_e1_driver.py::test_stale_or_foreign_context_and_tampered_producer_do_not_reach_a_session | sketch2sim.optim.m2_invocation.MissingSource
FAILED tests/optim/test_m2_first_e1_driver.py::test_fixed_structure_refusal_keeps_no_paid_call | sketch2sim.optim.m2_invocation.MissingSource
FAILED tests/optim/test_m2_first_e1_driver.py::test_recovery_cap_evidence_identifies_the_observed_reset_event | sketch2sim.optim.m2_invocation.MissingSource
FAILED tests/optim/test_m2_first_e1_driver.py::test_session_must_be_the_registered_object_before_open_or_spend | sketch2sim.optim.m2_invocation.MissingSource
FAILED tests/optim/test_m2_first_e1_driver.py::test_similar_material_objects_cannot_replace_the_single_authorized_grant | sketch2sim.optim.m2_invocation.MissingSource
FAILED tests/optim/test_m2_first_e1_driver.py::test_measured_heater_duty_difference_preserves_the_negative_paid_row | sketch2sim.optim.m2_invocation.MissingSource
FAILED tests/optim/test_m2_run6_evidence.py::test_only_producer_base_and_registered_inputs_can_supply_the_study | sketch2sim.optim.m2_invocation.MissingSource
FAILED tests/optim/test_m2_run6_evidence.py::test_two_public_standin_purposes_preserve_d15_and_paid_accounting | AssertionError [Q5]
FAILED tests/optim/test_m2_run6_evidence.py::test_verified_host_declarations_do_not_import_historical_science_into_m2 | FileNotFoundError (WinError 3)
FAILED tests/optim/test_m2_run6_evidence.py::test_historical_verdict_is_independent_of_downstream_plan_compatibility | sketch2sim.optim.m2_invocation.MissingSource
FAILED tests/optim/test_m2_run6_evidence.py::test_exact_run6_planner_editions[old-catalogue-old-capex-first_e1] | sketch2sim.optim.m2_invocation.MissingSource
FAILED tests/optim/test_m2_run6_evidence.py::test_exact_run6_planner_editions[study-catalogue-study-capex-first_e1] | sketch2sim.optim.m2_invocation.MissingSource
FAILED tests/optim/test_m2_run6_evidence.py::test_changed_run6_planner_source_prevents_reconstruction[e1_wrong_source] | AssertionError [Q3]
FAILED tests/optim/test_m2_run6_evidence.py::test_a_later_unqualified_source_keeps_its_historical_verdict | AssertionError [Q3]
FAILED tests/optim/test_nominal_report.py::test_f1_to_f2_finished_report_with_measured_pairs[0] | FileNotFoundError (WinError 3; path length 486)
FAILED tests/optim/test_nominal_report.py::test_f1_to_f2_finished_report_with_measured_pairs[1] | FileNotFoundError (WinError 3; path length 486)
FAILED tests/optim/test_nominal_report.py::test_f1_to_f2_finished_report_with_measured_pairs[2] | FileNotFoundError (WinError 3; path length 486)
FAILED tests/optim/test_nominal_report.py::test_pre_phase_one_no_reference | FileNotFoundError (WinError 3; path length 486)
FAILED tests/optim/test_nominal_report.py::test_stale_f1_delivery_or_changed_ledger_cannot_replace_report | FileNotFoundError (WinError 3; path length 486)
FAILED tests/optim/test_nominal_report.py::test_report_only_finance_rerender_costs_no_solve_or_change_to_f1 | FileNotFoundError (WinError 3; path length 486)
FAILED tests/optim/test_nominal_report.py::test_foreign_cold_metrics_cannot_be_rendered_with_true_index | FileNotFoundError (WinError 3; path length 486)
FAILED tests/optim/test_nominal_report.py::test_w9_matrix_is_content_addressed_and_weight_rerender_preserves_it | FileNotFoundError (WinError 3; path length 486)
FAILED tests/optim/test_nominal_report.py::test_aggregate_only_historical_report_uses_f1_producing_identity | FileNotFoundError (WinError 3; path length 486)
FAILED tests/optim/test_nominal_report.py::test_reopened_terminal_with_no_new_rows_cannot_publish_a_finished_report | FileNotFoundError (WinError 3; path length 486)
FAILED tests/optim/test_nominal_report.py::test_external_candidate_attempt_and_selection_retrievable_from_published_receipt | FileNotFoundError (WinError 206; path length 252)
FAILED tests/optim/test_nominal_report.py::test_unknown_verified_emission_breakdown_remains_unknown_in_published_report | FileNotFoundError (WinError 3; path length 486)
FAILED tests/optim/test_nominal_report.py::test_unresolved_fronts_retain_the_actual_e3_pair_evidence[insufficient_calibration] | FileNotFoundError (WinError 3; path length 486)
FAILED tests/optim/test_nominal_report.py::test_unresolved_fronts_retain_the_actual_e3_pair_evidence[estimator_sensitive] | FileNotFoundError (WinError 3; path length 486)
FAILED tests/optim/test_nominal_report.py::test_unresolved_fronts_retain_the_actual_e3_pair_evidence[incomplete_evidence] | FileNotFoundError (WinError 3; path length 486)
FAILED tests/optim/test_nominal_report.py::test_report_status_distinguishes_an_old_intact_bundle_from_new_front_and_retry | FileNotFoundError (WinError 3; path length 486)
FAILED tests/optim/test_nominal_report.py::test_bound_prior_sources_survive_a_later_base_and_reject_unrelated_current_inputs | FileNotFoundError (WinError 3; path length 486)
FAILED tests/optim/test_nominal_report.py::test_direct_historical_source_bytes_require_independent_producing_pins | FileNotFoundError (WinError 3; path length 486)
FAILED tests/optim/test_nominal_report.py::test_rendered_native_conventions_from_a_real_f1_front_and_stored_w9_attempts[-2.5-True] | FileNotFoundError (Errno 2; path length 260)
FAILED tests/optim/test_nominal_report.py::test_rendered_native_conventions_from_a_real_f1_front_and_stored_w9_attempts[200.0-False] | FileNotFoundError (Errno 2; path length 260)
FAILED tests/optim/test_nominal_report.py::test_recheck_only_relevant_c0_claims_at_the_report_commit[producer_base_key] | FileNotFoundError (WinError 3; path length 486)
FAILED tests/optim/test_nominal_report.py::test_recheck_only_relevant_c0_claims_at_the_report_commit[selected_snapshot] | FileNotFoundError (WinError 3; path length 486)
FAILED tests/optim/test_nominal_report.py::test_recheck_only_relevant_c0_claims_at_the_report_commit[unrelated_invocation] | FileNotFoundError (WinError 3; path length 486)
FAILED tests/optim/test_nominal_report.py::test_c0_can_replace_its_manifest_while_f2_reads_the_open_generation | FileNotFoundError (WinError 3; path length 486)
FAILED tests/optim/test_nominal_report.py::test_archived_legacy_sources_remain_available_on_a_frozen_weight_only_presentation | FileNotFoundError (WinError 3; path length 486)
FAILED tests/optim/test_nominal_report.py::test_report_status_rechecks_original_case_with_intact_delivered_copies[replaced] | FileNotFoundError (WinError 3; path length 486)
FAILED tests/optim/test_nominal_report.py::test_report_status_rechecks_original_case_with_intact_delivered_copies[missing] | FileNotFoundError (WinError 3; path length 486)
FAILED tests/optim/test_nominal_report.py::test_report_status_rechecks_original_case_with_intact_delivered_copies[earlier_receipt] | FileNotFoundError (WinError 3; path length 486)
FAILED tests/optim/test_nominal_report.py::test_actual_report_names_weight_convention_and_arithmetic_coverage | FileNotFoundError (WinError 3; path length 486)
FAILED tests/optim/test_nominal_report.py::test_regular_report_lists_every_linear_only_subject_and_affected_objective | FileNotFoundError (WinError 3; path length 486)
FAILED tests/optim/test_nominal_report.py::test_cold_negative_slack_keeps_its_sign_and_units_at_zero_official_width | FileNotFoundError (WinError 3; path length 486)
FAILED tests/optim/test_nominal_report.py::test_report_and_basis_show_the_estimate_bound_to_the_stored_study | FileNotFoundError (WinError 3; path length 486)
FAILED tests/optim/test_nominal_report.py::test_reactor_shell_pair_survives_missing_plant_capex_and_no_front[representative] | FileNotFoundError (WinError 3; path length 500)
FAILED tests/optim/test_nominal_report.py::test_reactor_shell_pair_survives_missing_plant_capex_and_no_front[historical] | FileNotFoundError (WinError 3; path length 500)
FAILED tests/optim/test_nominal_report.py::test_reactor_shell_pair_survives_missing_plant_capex_and_no_front[gap_source] | FileNotFoundError (WinError 3; path length 500)
FAILED tests/optim/test_nominal_report.py::test_reactor_shell_pair_survives_missing_plant_capex_and_no_front[wrong_ratio] | FileNotFoundError (WinError 3; path length 500)
FAILED tests/optim/test_nominal_report.py::test_reactor_shell_pair_survives_missing_plant_capex_and_no_front[hydraulic_source] | FileNotFoundError (WinError 3; path length 500)
FAILED tests/optim/test_pareto_run.py::test_finish_and_repeat_stopped_e3[0] | FileNotFoundError (WinError 3; path length 496)
FAILED tests/optim/test_pareto_run.py::test_finish_and_repeat_stopped_e3[1] | FileNotFoundError (WinError 3; path length 496)
FAILED tests/optim/test_pareto_run.py::test_finish_and_repeat_stopped_e3[2] | FileNotFoundError (WinError 3; path length 496)
FAILED tests/optim/test_pareto_run.py::test_cli_reports_the_estimate_used_by_f2[None] | FileNotFoundError (WinError 3; path length 496)
FAILED tests/optim/test_pareto_run.py::test_cli_reports_the_estimate_used_by_f2[verified] | FileNotFoundError (WinError 3; path length 496)
FAILED tests/optim/test_pareto_run.py::test_cli_reports_the_estimate_used_by_f2[research] | FileNotFoundError (WinError 3; path length 496)
FAILED tests/optim/test_pareto_run.py::test_early_budget_and_reopened_search_are_distinct | FileNotFoundError (WinError 3; path length 496)
FAILED tests/optim/test_pareto_run.py::test_weight_only_cli_uses_named_c0_snapshot_for_legacy_record | FileNotFoundError (WinError 3; path length 496)
FAILED tests/optim/test_pareto_run.py::test_missing_f2_source_retains_verified_f1_and_retries | FileNotFoundError (WinError 3; path length 496)
FAILED tests/optim/test_pareto_run.py::test_reads_d12_edits_from_the_producing_base_only | FileNotFoundError (WinError 3; path length 496)
FAILED tests/optim/test_pareto_run.py::test_interrupted_f2_report_can_be_retried_from_the_same_costed_ledger | FileNotFoundError (WinError 3; path length 496)
FAILED tests/optim/test_pareto_run.py::test_concurrent_c0_registration_and_paid_completion_survive | FileNotFoundError (WinError 3; path length 496)
FAILED tests/optim/test_pareto_run.py::test_newer_root_basis_cannot_replace_historical_case[True-True] | FileNotFoundError (WinError 3; path length 496)
FAILED tests/optim/test_pareto_run.py::test_interrupted_weight_rerender_identifies_old_report_and_realigns | FileNotFoundError (WinError 3; path length 496)
FAILED tests/optim/test_pareto_run.py::test_first_historical_report_uses_checked_m2_source_paths | FileNotFoundError (WinError 3; path length 496)
FAILED tests/optim/test_pareto_run.py::test_old_report_keeps_its_front_identity_when_source_archive_is_unavailable | FileNotFoundError (WinError 3; path length 496)
FAILED tests/optim/test_pareto_run.py::test_d12_stage_count_uses_the_declared_typed_column_member | FileNotFoundError (WinError 3; path length 496)
FAILED tests/optim/test_scenario_evidence.py::test_receipt_pins_matrix_and_reloads_without_new_assessment | FileNotFoundError (WinError 3; path length 546)
FAILED tests/optim/test_scenario_evidence.py::test_distinct_source_and_target_receipt_survives_replacement | FileNotFoundError (WinError 3; path length 566)
FAILED tests/optim/test_scenario_evidence.py::test_all_three_tolerances_change_observed_feasibility_and_report_choices | FileNotFoundError (WinError 3; path length 564)
FAILED tests/optim/test_scenario_evidence.py::test_previous_native_receipt_is_retrievable_without_inheriting_old_acceptance | FileNotFoundError (WinError 3; path length 566)
FAILED tests/optim/test_scenario_evidence.py::test_qualified_study_keeps_its_original_bytes_through_portable_w9_receipt | FileNotFoundError (WinError 3; path length 570)
FAILED tests/optim/test_scenario_evidence.py::test_scoped_tray_receipt_replays_the_verified_e1_configuration[C0-0.2] | FileNotFoundError (Errno 2; path length 260) | not in 458b060's entry; named in 31.1, item 4
FAILED tests/optim/test_scenario_evidence.py::test_scoped_tray_receipt_replays_the_verified_e1_configuration[C0-0.3] | FileNotFoundError (Errno 2; path length 260) | not in 458b060's entry; named in 31.1, item 4
FAILED tests/optim/test_scenario_evidence.py::test_genuine_lost_cold_save_reports_only_its_ledger_subtotal_through_f2 | FileNotFoundError (WinError 3; path length 518)
FAILED tests/optim/test_scenario_evidence.py::test_received_legacy_time_binds_original_pre_run_code_and_ledger[567b0d5feb8dc8adca0cbb40ed920888e5f6ad1a663f281afb2d5a375b7ae637-0.4-e1_candidate-True] | FileNotFoundError (Errno 2; path length 262)
FAILED tests/optim/test_scenario_evidence.py::test_received_legacy_time_binds_original_pre_run_code_and_ledger[d9b81af864a84f755e9ea381429b651daef2faf0b21241f0310b3c1b2eb75cf9-0.4-e1_candidate-True] | FileNotFoundError (Errno 2; path length 262)
FAILED tests/optim/test_scenario_run.py::test_recost_from_reported_case_then_reuse_without_another_calculation | FileNotFoundError (WinError 3; path length 266)
FAILED tests/optim/test_scenario_run.py::test_unfunded_e2_is_deferred_without_new_attempt_or_solve[absent] | FileNotFoundError (WinError 3; path length 266)
FAILED tests/optim/test_scenario_run.py::test_unfunded_e2_is_deferred_without_new_attempt_or_solve[reserved] | FileNotFoundError (WinError 3; path length 266)
FAILED tests/optim/test_scenario_run.py::test_unfunded_e2_is_deferred_without_new_attempt_or_solve[wrong_readiness] | FileNotFoundError (WinError 3; path length 266)
FAILED tests/optim/test_scenario_run.py::test_unfunded_e2_is_deferred_without_new_attempt_or_solve[stop] | FileNotFoundError (WinError 3; path length 266)
FAILED tests/optim/test_scenario_run.py::test_altered_or_wrong_case_packet_cannot_supply_a_stage_result | FileNotFoundError (WinError 3; path length 498)
FAILED tests/optim/test_scenario_run.py::test_normal_native_import_and_persistent_consumer_without_a_native_allowance | FileNotFoundError (WinError 3; path length 266)
FAILED tests/optim/test_scenario_run.py::test_conflicting_attempt_and_foreign_or_unknown_request_preserve_history | FileNotFoundError (WinError 3; path length 266)
FAILED tests/optim/test_scenario_run.py::test_all_missing_stage_data_are_visible_and_changed_generation_refuses | FileNotFoundError (WinError 3; path length 498)
FAILED tests/optim/test_scenario_run.py::test_old_front_refuses_a_newly_installed_presentation | FileNotFoundError (WinError 3; path length 266)
FAILED tests/optim/test_scenario_run.py::test_recover_interrupted_import_and_keep_first_observation | AssertionError [Q6]
FAILED tests/optim/test_scenario_run.py::test_elapsed_work_can_spend_the_reserved_interval_before_recost | FileNotFoundError (WinError 3; path length 266)
FAILED tests/optim/test_scenario_run.py::test_subject_from_other_case_and_substituted_economics_are_not_reused | FileNotFoundError (WinError 3; path length 266)
FAILED tests/optim/test_scenario_run.py::test_time_release_covers_all_unassessed_tied_candidates | FileNotFoundError (WinError 3; path length 266)
FAILED tests/optim/test_scenario_run.py::test_busy_source_and_replaced_relevant_register_cannot_publish | FileNotFoundError (WinError 3; path length 266)
FAILED tests/optim/test_scenario_run.py::test_empty_verified_cohort_costs_nothing | FileNotFoundError (WinError 3; path length 498)
FAILED tests/optim/test_scenario_run.py::test_an_authenticated_read_of_the_wrong_stage_count_cannot_be_admitted | FileNotFoundError (WinError 3; path length 266)
FAILED tests/optim/test_scenario_run.py::test_matching_numerics_cannot_admit_a_substituted_first_economic_plan | FileNotFoundError (WinError 3; path length 266)
FAILED tests/optim/test_scenario_run.py::test_scoped_e2_reuse_needs_no_design_basis_or_second_assessment | FileNotFoundError (WinError 3; path length 266)
FAILED tests/optim/test_scenario_run.py::test_unproved_historical_register_keeps_a_missing_source_record | FileNotFoundError (WinError 3; path length 498)
FAILED tests/optim/test_scenario_run.py::test_native_packet_cannot_become_two_measurements_and_distinct_run_is_retained | FileNotFoundError (WinError 3; path length 266)
FAILED tests/optim/test_scenario_run.py::test_interrupted_e2_has_item_time_and_only_unfinished_cost_on_retry | AssertionError [Q7]
FAILED tests/optim/test_scenario_run.py::test_pinned_packet_restoration_and_private_snapshot_survive_external_disappearance | FileNotFoundError (WinError 3; path length 266)
FAILED tests/optim/test_scenario_run.py::test_last_physical_recheck_preserves_sealed_attempt_after_replacement | FileNotFoundError (WinError 3; path length 266)
FAILED tests/optim/test_scenario_run.py::test_sealed_e2_with_interrupted_timing_keeps_its_charge_and_unknown_duration | AssertionError [Q8]
FAILED tests/optim/test_scenario_run.py::test_overlapping_native_import_retries_one_measured_source | AssertionError [Q9]
FAILED tests/optim/test_scenario_run.py::test_f2_and_offline_reuse_keep_an_unproven_old_e2_attempt_unassessed | FileNotFoundError (WinError 206; path length 252)
FAILED tests/optim/test_scenario_run.py::test_real_observer_through_phase_one_f1_native_inventory_w9_and_f2 | FileNotFoundError (WinError 3; path length 518)
FAILED tests/optim/test_scenario_run.py::test_dispatcher_reconstructs_full_study_binding_from_signed_tray_control | FileNotFoundError (WinError 3; path length 276)
FAILED tests/optim/test_scenario_run.py::test_full_study_register_dispatches_only_the_free_condenser_comparison | FileNotFoundError (WinError 3; path length 498)
ERROR tests/optim/test_capex_gap_reporting.py::test_w9_and_first_f2_refuse_c0_reassignment_after_a_proven_scope[same-bytes-another-path] | FileNotFoundError (WinError 3; path length 266)
ERROR tests/optim/test_capex_gap_reporting.py::test_w9_and_first_f2_refuse_c0_reassignment_after_a_proven_scope[different-bytes-and-path] | FileNotFoundError (WinError 3; path length 266)
ERROR tests/optim/test_capex_gap_reporting.py::test_first_f2_and_w9_read_relocated_w9_register_under_its_original_identity[all] | FileNotFoundError (WinError 3; path length 266)
ERROR tests/optim/test_capex_gap_reporting.py::test_first_f2_and_w9_read_relocated_w9_register_under_its_original_identity[digest] | FileNotFoundError (WinError 3; path length 266)
ERROR tests/optim/test_capex_gap_reporting.py::test_first_f2_and_w9_read_relocated_w9_register_under_its_original_identity[neither] | FileNotFoundError (WinError 3; path length 266)
ERROR tests/optim/test_capex_gap_reporting.py::test_unrelated_w9_scope_does_not_supply_register_evidence | FileNotFoundError (WinError 3; path length 266)
```

- The skipped tests (29.1, item 4; 31.1, item 7), as pytest 9.2.0 prints them with `-rs --no-fold-skipped`: one line per test, its full name, then ` - ` and its reason, which pytest begins with `Skipped: `.

```text
SKIPPED tests/optim/test_full_study_store_regression_receipt.py::test_historical_science_is_preserved_and_the_one_use_account_stays_ineligible - Skipped: archived first-E1 receipt is absent from this checkout
SKIPPED tests/optim/test_nominal_report.py::test_local_renderer_brushes_linked_subjects_and_resets - Skipped: the optional Node CLI is needed to exercise the client-side brushes
SKIPPED tests/optim/test_nominal_report.py::test_reactor_shell_pair_survives_missing_plant_capex_and_no_front[qualified_staging] - Skipped: additional integration case requires the locally staged qualification register
SKIPPED tests/optim/test_screening_engine.py::test_the_chain_engine_equals_the_bench_engine_on_the_stored_bench_point - Skipped: the stored bench point (row S1 and run 6's base folder) is not on this machine
SKIPPED tests/optim/test_spec_loop_command.py::test_agents_on_without_the_harness_is_refused_before_any_stage - Skipped: B-S2's harness is on this tree (an integrated tree): the refusal it tests cannot happen here (amendment 12, 12.3, B-S1, item 7)
SKIPPED tests/paper/test_pack_run.py::test_a_link_inside_the_folder_is_refused - Skipped: this machine does not let the test make a symbolic link
```

### 0e9d433 (with `-rfEs --no-fold-skipped --tb=line`): 10438 passed, 123 failed, 6 skipped, 6 errors

- Commit: 0e9d4335167d314241e6ef9d1a7c8a4172751d37, the head of `sprint/int-gen-1` at the fetch of 21:33 UTC on 3 Dec, after the run on edd73ed (at the look of 21:19 it was still edd73ed), and still at 22:20 UTC: a build of Thu 21:28, made at 21:28:14 UTC. It is five merges, committed 21:28:11 to 21:28:14 UTC, of `sprint/dec7` at 6e9292d and of `sprint/a-s1-launcher` at 84a6b2c, `sprint/a-s2-screening-capex` at e3a53ca, `sprint/b-s1-spec-loop` at 006584d and `sprint/c-r-rehearsal` at cd468b3; their messages say the suites of this build run on machine C. Amendment 51 does not name it. It holds edd73ed, this runner's last result (`git merge-base --is-ancestor`), with 12 commits since then that are not merges. 10 files differ from edd73ed, all changed and none added: 8 under `docs/optimization`, and `sketch2sim/optim/spec_loop/stage.py` and `tests/optim/test_spec_loop_pressure_record.py`, both by B-S1's df07552 (`git diff --name-status edd73ed 0e9d433`). pytest used its default temp folder, `C:\Users\JSP\AppData\Local\Temp\pytest-of-JSP\pytest-166` as the messages show. `git status` of the run folder: detached at that commit and clean, before and after the run.
- Flags: `-rfEs --no-fold-skipped --tb=line`, without `--basetemp`.
- Read before the run (fetch at 21:33 UTC, after the run on edd73ed): `sprint/dec7` at 6e9292d, with amendment 51 (21:26), which does not tell the suite runner to stop and gives it no task. The entry on edd73ed was pushed at 21:34:31 UTC, and this round started at once (50.2, item 1). At the fetch after the run (22:20 UTC), `sprint/dec7` was at 8b34b75.
- C-R's marker `logs\notes_C\HYSYS_IN_USE_C-R.md`: absent at 21:35 UTC. No Python process was running on machine C when the run started (process list, read at 21:35:03 UTC).
- `tools\bench\cs4_settings\optim_settings.xlsx`: it exists in the run folder, and git tracks it at this commit (checked at 21:35 UTC).
- Start: 2026-12-03 21:35:11 UTC. End: 2026-12-03 22:20:39 UTC. Both read from the clock by the command line.
- pytest's last line: `123 failed, 10438 passed, 6 skipped, 257 warnings, 6 errors in 2722.69s (0:45:22)`. Exit code 1. Tests counted: 10573, against 10572 in edd73ed: 1 more, and it passed; failed, skipped and errors are unchanged. The run shows no xfailed, xpassed or deselected test.
- Against the last result, edd73ed (the build of Thu 20:16 with the released code; the build before):
  - New failures: none.
  - New errors: none.
  - Gone: none.
  - Changed: none. The 129 are the same tests as in edd73ed, with the same status and exception class. One `AssertionError` text differs from edd73ed only in the address of an object, which changes from run to run: Q9.
  - So no test fails or errs here that did not fail or err on edd73ed.
- Against 458b060's entry and the two tests of 31.1, item 4 (24.5, item 6; 31.1, item 4). This is this runner's comparison of the lists; it judges nothing and reads no `PARTS.md`.
  - Failed or erring here and not in 458b060's entry: 2 failed tests, the two that 31.1, item 4, names; no error. How each ends: `tests/optim/test_scenario_evidence.py::test_scoped_tray_receipt_replays_the_verified_e1_configuration[C0-0.2]`: `FileNotFoundError: [Errno 2] No such file or directory`, raised at `tempfile.py:255` of Python 3.13; the path it names is 260 characters long and lies under pytest's temp folder, `C:\Users\JSP\AppData\Local\Temp\pytest-of-JSP\pytest-166\`. `[C0-0.3]`: the same error, raised at the same place; its path is 260 characters long, under the same temp folder.
  - In 458b060's entry and neither failed nor erring here: 2, the same two as on efd0b15 to edd73ed: `tests/optim/test_agents_basis.py::test_until_the_fold_is_built_each_return_found_stops_by_d0s_name` and `tests/optim/test_run_search.py::test_a_flat_plain_base_end_to_end_through_f1_and_f2[True]`.
- Skipped: 6, the same 6 tests as on edd73ed, d9b1d79 and b8e6c0f, with the same reasons. Their list follows the list of failed and erring tests, at the end of this entry.
- Test files: this build changes one test file, `tests/optim/test_spec_loop_pressure_record.py` (B-S1's df07552; `git diff --name-status edd73ed 0e9d433 -- tests`), and adds none. The change adds one test function and removes none: `test_a_top_product_the_case_does_not_hold_is_null_with_why` (read from the diff's text). It is in neither list, and the count rose by 1 with failed, skipped and errors unchanged: so the one test more is `tests/optim/test_spec_loop_pressure_record.py::test_a_top_product_the_case_does_not_hold_is_null_with_why`, and it passed. No test of that file failed, erred or was skipped. This runner ran no file alone.
- Where they are. All 129 failed and erring tests (123 failed, 6 errors) are in `tests\optim`; none is in `tests\paper`. Of the 6 skipped, 5 are in `tests\optim` and 1 in `tests\paper`.

| File | edd73ed: failed | edd73ed: errors | 0e9d433: failed | 0e9d433: errors |
|---|---|---|---|---|
| tests/optim/test_capex_gap_reporting.py | 5 | 6 | 5 | 6 |
| tests/optim/test_m2_deferred_run3.py | 3 |  | 3 |  |
| tests/optim/test_m2_first_e1_attempt3.py | 1 |  | 1 |  |
| tests/optim/test_m2_first_e1_attestation.py | 5 |  | 5 |  |
| tests/optim/test_m2_first_e1_driver.py | 7 |  | 7 |  |
| tests/optim/test_m2_run6_evidence.py | 8 |  | 8 |  |
| tests/optim/test_nominal_report.py | 37 |  | 37 |  |
| tests/optim/test_pareto_run.py | 17 |  | 17 |  |
| tests/optim/test_scenario_evidence.py | 10 |  | 10 |  |
| tests/optim/test_scenario_run.py | 30 |  | 30 |  |
| Total | 123 | 6 | 123 | 6 |

- The exception at the end: `FileNotFoundError` 102 (96 failed, 6 errors); `AssertionError` 15; `sketch2sim.optim.m2_invocation.MissingSource` 12. The `FileNotFoundError` codes:
  - WinError 3: 94 (the paths named are 266 to 570 characters long; one message names no path);
  - Errno 2: 6 (four paths of 260 characters, two of 262);
  - WinError 206: 2 (252 characters).
- 105 of the 129 end in a `FileNotFoundError` or in an `AssertionError` that quotes WinError 3: the same 105 tests as on edd73ed, d9b1d79, b8e6c0f, 2ee713c, 8503fe8, 9c49c86, 3fc8dc1, 11c0149 and 325d136. 104 of them name a path of 252 to 570 characters; one names no path (`tests/optim/test_m2_run6_evidence.py::test_verified_host_declarations_do_not_import_historical_science_into_m2`, WinError 3 at `sketch2sim\optim\m2_invocation.py:76`).
- The `AssertionError` texts. They are numbered within this entry, cut at the first 200 characters and taken from the E lines of the final exception; `\n` stands for a line break.

```text
Q1 (4: 1 failed at tests\optim\test_m2_first_e1_attestation.py:451, 1 failed at tests\optim\test_m2_first_e1_attestation.py:610, 1 failed at tests\optim\test_m2_first_e1_attestation.py:633, 1 failed at tests\optim\test_m2_first_e1_attestation.py:696): AssertionError: first-e1: Run 6 historical acceptance is retained; unqualified M2 planning source: sketch2sim/optim/completion_exec.py
Q2 (3: 3 failed at tests\optim\test_m2_deferred_run3.py:231): AssertionError: Traceback (most recent call last):\n  File "C:\work\wt_c_suites_run\tests\optim\test_m2_deferred_run3.py", line 15, in <module>\n    import pytest\nModuleNotFoundError: No module named
Q3 (2: 1 failed at tests\optim\test_m2_run6_evidence.py:678, 1 failed at tests\optim\test_m2_run6_evidence.py:694): AssertionError: Regex pattern did not match.\nExpected regex: 'unqualified M2 planning source: sketch2sim/optim/spec_manifest.py'\nActual message: 'Run 6 historical acceptance is retained; unqualified
Q4 (1: 1 failed at tests\optim\test_m2_first_e1_attestation.py:549): AssertionError: assert 'fresh paid evaluation on an empty ledger' in 'first-e1: Run 6 historical acceptance is retained; unqualified M2 planning source: sketch2sim/optim/completion_exec.py\n'\n+  wher
Q5 (1: 1 failed at tests\optim\test_m2_run4_evidence.py:1061): AssertionError: assert 'D15 accepted-base identity' in 'first-e1: Run 6 historical acceptance is retained; unqualified M2 planning source: sketch2sim/optim/completion_exec.py\n'\n+  where 'first-e1: R
Q6 (1: 1 failed at tests\optim\test_scenario_run.py:402): AssertionError: Regex pattern did not match.\nExpected regex: 'fixture interruption'\nActual message: "[WinError 3] 系统找不到指定的路径。: 'C:\\\\Users\\\\JSP\\\\AppData\\\\Local\\\\Temp\\\\pytest-of-JSP\\\\pyt
Q7 (1: 1 failed at tests\optim\test_scenario_run.py:724): AssertionError: Regex pattern did not match.\nExpected regex: 'did not return'\nActual message: "[WinError 3] 系统找不到指定的路径。: 'C:\\\\Users\\\\JSP\\\\AppData\\\\Local\\\\Temp\\\\pytest-of-JSP\\\\pytest-16
Q8 (1: 1 failed at tests\optim\test_scenario_run.py:829): AssertionError: Regex pattern did not match.\nExpected regex: 'completion time'\nActual message: "[WinError 3] 系统找不到指定的路径。: 'C:\\\\Users\\\\JSP\\\\AppData\\\\Local\\\\Temp\\\\pytest-of-JSP\\\\pytest-1
Q9 (1: 1 failed at tests\optim\test_scenario_run.py:867): assert False\n+  where False = wait(timeout=15)\n+    where wait = <threading.Event at 0x1ab86955eb0: unset>.wait
```

- Every failed test and every error, by its full name, with its exception and the quote of an `AssertionError`. "new" marks a test that did not fail or err in edd73ed; no line here has it. "not in 458b060's entry" marks a test that 458b060's entry does not hold, with the amendment that names it.

```text
FAILED tests/optim/test_capex_gap_reporting.py::test_f2_and_w9_identify_the_same_search_register_and_replay_it | FileNotFoundError (WinError 3; path length 486)
FAILED tests/optim/test_capex_gap_reporting.py::test_later_gap_in_an_unpinned_run_root_cannot_establish_search_evidence | FileNotFoundError (WinError 3; path length 518)
FAILED tests/optim/test_capex_gap_reporting.py::test_legacy_no_gap_still_reports_and_refuses_a_later_addition | FileNotFoundError (WinError 3; path length 486)
FAILED tests/optim/test_capex_gap_reporting.py::test_legacy_w9_replays_a_sealed_assessment_after_a_later_gap | FileNotFoundError (WinError 3; path length 266)
FAILED tests/optim/test_capex_gap_reporting.py::test_a_gap_present_at_the_original_search_survives_w9_only_recovery | FileNotFoundError (WinError 3; path length 266)
FAILED tests/optim/test_m2_deferred_run3.py::test_fresh_process_import_boundary[first-e1] | AssertionError [Q2]
FAILED tests/optim/test_m2_deferred_run3.py::test_fresh_process_import_boundary[verify-first] | AssertionError [Q2]
FAILED tests/optim/test_m2_deferred_run3.py::test_fresh_process_import_boundary[producer-first] | AssertionError [Q2]
FAILED tests/optim/test_m2_first_e1_attempt3.py::test_third_science_and_m2_spend_the_same_c0_point_only_once | sketch2sim.optim.m2_invocation.MissingSource
FAILED tests/optim/test_m2_first_e1_attestation.py::test_public_one_paid_first_only_and_cross_study_import_and_repeat_refused | AssertionError [Q1]
FAILED tests/optim/test_m2_first_e1_attestation.py::test_ledger_inserted_after_preflight_is_rejected_under_its_lease | AssertionError [Q4]
FAILED tests/optim/test_m2_first_e1_attestation.py::test_unrelated_input_name_preserves_ordinary_run6_public_evaluation | AssertionError [Q1]
FAILED tests/optim/test_m2_first_e1_attestation.py::test_paid_comparison_uses_freshly_audited_readings | AssertionError [Q1]
FAILED tests/optim/test_m2_first_e1_attestation.py::test_ordinary_c0_writer_cannot_enter_during_paid_evaluation_or_terminal_accounting | AssertionError [Q1]
FAILED tests/optim/test_m2_first_e1_driver.py::test_first_e1_public_owner_pays_once_and_separate_terminal_can_only_read | sketch2sim.optim.m2_invocation.MissingSource
FAILED tests/optim/test_m2_first_e1_driver.py::test_stale_or_foreign_context_and_tampered_producer_do_not_reach_a_session | sketch2sim.optim.m2_invocation.MissingSource
FAILED tests/optim/test_m2_first_e1_driver.py::test_fixed_structure_refusal_keeps_no_paid_call | sketch2sim.optim.m2_invocation.MissingSource
FAILED tests/optim/test_m2_first_e1_driver.py::test_recovery_cap_evidence_identifies_the_observed_reset_event | sketch2sim.optim.m2_invocation.MissingSource
FAILED tests/optim/test_m2_first_e1_driver.py::test_session_must_be_the_registered_object_before_open_or_spend | sketch2sim.optim.m2_invocation.MissingSource
FAILED tests/optim/test_m2_first_e1_driver.py::test_similar_material_objects_cannot_replace_the_single_authorized_grant | sketch2sim.optim.m2_invocation.MissingSource
FAILED tests/optim/test_m2_first_e1_driver.py::test_measured_heater_duty_difference_preserves_the_negative_paid_row | sketch2sim.optim.m2_invocation.MissingSource
FAILED tests/optim/test_m2_run6_evidence.py::test_only_producer_base_and_registered_inputs_can_supply_the_study | sketch2sim.optim.m2_invocation.MissingSource
FAILED tests/optim/test_m2_run6_evidence.py::test_two_public_standin_purposes_preserve_d15_and_paid_accounting | AssertionError [Q5]
FAILED tests/optim/test_m2_run6_evidence.py::test_verified_host_declarations_do_not_import_historical_science_into_m2 | FileNotFoundError (WinError 3)
FAILED tests/optim/test_m2_run6_evidence.py::test_historical_verdict_is_independent_of_downstream_plan_compatibility | sketch2sim.optim.m2_invocation.MissingSource
FAILED tests/optim/test_m2_run6_evidence.py::test_exact_run6_planner_editions[old-catalogue-old-capex-first_e1] | sketch2sim.optim.m2_invocation.MissingSource
FAILED tests/optim/test_m2_run6_evidence.py::test_exact_run6_planner_editions[study-catalogue-study-capex-first_e1] | sketch2sim.optim.m2_invocation.MissingSource
FAILED tests/optim/test_m2_run6_evidence.py::test_changed_run6_planner_source_prevents_reconstruction[e1_wrong_source] | AssertionError [Q3]
FAILED tests/optim/test_m2_run6_evidence.py::test_a_later_unqualified_source_keeps_its_historical_verdict | AssertionError [Q3]
FAILED tests/optim/test_nominal_report.py::test_f1_to_f2_finished_report_with_measured_pairs[0] | FileNotFoundError (WinError 3; path length 486)
FAILED tests/optim/test_nominal_report.py::test_f1_to_f2_finished_report_with_measured_pairs[1] | FileNotFoundError (WinError 3; path length 486)
FAILED tests/optim/test_nominal_report.py::test_f1_to_f2_finished_report_with_measured_pairs[2] | FileNotFoundError (WinError 3; path length 486)
FAILED tests/optim/test_nominal_report.py::test_pre_phase_one_no_reference | FileNotFoundError (WinError 3; path length 486)
FAILED tests/optim/test_nominal_report.py::test_stale_f1_delivery_or_changed_ledger_cannot_replace_report | FileNotFoundError (WinError 3; path length 486)
FAILED tests/optim/test_nominal_report.py::test_report_only_finance_rerender_costs_no_solve_or_change_to_f1 | FileNotFoundError (WinError 3; path length 486)
FAILED tests/optim/test_nominal_report.py::test_foreign_cold_metrics_cannot_be_rendered_with_true_index | FileNotFoundError (WinError 3; path length 486)
FAILED tests/optim/test_nominal_report.py::test_w9_matrix_is_content_addressed_and_weight_rerender_preserves_it | FileNotFoundError (WinError 3; path length 486)
FAILED tests/optim/test_nominal_report.py::test_aggregate_only_historical_report_uses_f1_producing_identity | FileNotFoundError (WinError 3; path length 486)
FAILED tests/optim/test_nominal_report.py::test_reopened_terminal_with_no_new_rows_cannot_publish_a_finished_report | FileNotFoundError (WinError 3; path length 486)
FAILED tests/optim/test_nominal_report.py::test_external_candidate_attempt_and_selection_retrievable_from_published_receipt | FileNotFoundError (WinError 206; path length 252)
FAILED tests/optim/test_nominal_report.py::test_unknown_verified_emission_breakdown_remains_unknown_in_published_report | FileNotFoundError (WinError 3; path length 486)
FAILED tests/optim/test_nominal_report.py::test_unresolved_fronts_retain_the_actual_e3_pair_evidence[insufficient_calibration] | FileNotFoundError (WinError 3; path length 486)
FAILED tests/optim/test_nominal_report.py::test_unresolved_fronts_retain_the_actual_e3_pair_evidence[estimator_sensitive] | FileNotFoundError (WinError 3; path length 486)
FAILED tests/optim/test_nominal_report.py::test_unresolved_fronts_retain_the_actual_e3_pair_evidence[incomplete_evidence] | FileNotFoundError (WinError 3; path length 486)
FAILED tests/optim/test_nominal_report.py::test_report_status_distinguishes_an_old_intact_bundle_from_new_front_and_retry | FileNotFoundError (WinError 3; path length 486)
FAILED tests/optim/test_nominal_report.py::test_bound_prior_sources_survive_a_later_base_and_reject_unrelated_current_inputs | FileNotFoundError (WinError 3; path length 486)
FAILED tests/optim/test_nominal_report.py::test_direct_historical_source_bytes_require_independent_producing_pins | FileNotFoundError (WinError 3; path length 486)
FAILED tests/optim/test_nominal_report.py::test_rendered_native_conventions_from_a_real_f1_front_and_stored_w9_attempts[-2.5-True] | FileNotFoundError (Errno 2; path length 260)
FAILED tests/optim/test_nominal_report.py::test_rendered_native_conventions_from_a_real_f1_front_and_stored_w9_attempts[200.0-False] | FileNotFoundError (Errno 2; path length 260)
FAILED tests/optim/test_nominal_report.py::test_recheck_only_relevant_c0_claims_at_the_report_commit[producer_base_key] | FileNotFoundError (WinError 3; path length 486)
FAILED tests/optim/test_nominal_report.py::test_recheck_only_relevant_c0_claims_at_the_report_commit[selected_snapshot] | FileNotFoundError (WinError 3; path length 486)
FAILED tests/optim/test_nominal_report.py::test_recheck_only_relevant_c0_claims_at_the_report_commit[unrelated_invocation] | FileNotFoundError (WinError 3; path length 486)
FAILED tests/optim/test_nominal_report.py::test_c0_can_replace_its_manifest_while_f2_reads_the_open_generation | FileNotFoundError (WinError 3; path length 486)
FAILED tests/optim/test_nominal_report.py::test_archived_legacy_sources_remain_available_on_a_frozen_weight_only_presentation | FileNotFoundError (WinError 3; path length 486)
FAILED tests/optim/test_nominal_report.py::test_report_status_rechecks_original_case_with_intact_delivered_copies[replaced] | FileNotFoundError (WinError 3; path length 486)
FAILED tests/optim/test_nominal_report.py::test_report_status_rechecks_original_case_with_intact_delivered_copies[missing] | FileNotFoundError (WinError 3; path length 486)
FAILED tests/optim/test_nominal_report.py::test_report_status_rechecks_original_case_with_intact_delivered_copies[earlier_receipt] | FileNotFoundError (WinError 3; path length 486)
FAILED tests/optim/test_nominal_report.py::test_actual_report_names_weight_convention_and_arithmetic_coverage | FileNotFoundError (WinError 3; path length 486)
FAILED tests/optim/test_nominal_report.py::test_regular_report_lists_every_linear_only_subject_and_affected_objective | FileNotFoundError (WinError 3; path length 486)
FAILED tests/optim/test_nominal_report.py::test_cold_negative_slack_keeps_its_sign_and_units_at_zero_official_width | FileNotFoundError (WinError 3; path length 486)
FAILED tests/optim/test_nominal_report.py::test_report_and_basis_show_the_estimate_bound_to_the_stored_study | FileNotFoundError (WinError 3; path length 486)
FAILED tests/optim/test_nominal_report.py::test_reactor_shell_pair_survives_missing_plant_capex_and_no_front[representative] | FileNotFoundError (WinError 3; path length 500)
FAILED tests/optim/test_nominal_report.py::test_reactor_shell_pair_survives_missing_plant_capex_and_no_front[historical] | FileNotFoundError (WinError 3; path length 500)
FAILED tests/optim/test_nominal_report.py::test_reactor_shell_pair_survives_missing_plant_capex_and_no_front[gap_source] | FileNotFoundError (WinError 3; path length 500)
FAILED tests/optim/test_nominal_report.py::test_reactor_shell_pair_survives_missing_plant_capex_and_no_front[wrong_ratio] | FileNotFoundError (WinError 3; path length 500)
FAILED tests/optim/test_nominal_report.py::test_reactor_shell_pair_survives_missing_plant_capex_and_no_front[hydraulic_source] | FileNotFoundError (WinError 3; path length 500)
FAILED tests/optim/test_pareto_run.py::test_finish_and_repeat_stopped_e3[0] | FileNotFoundError (WinError 3; path length 496)
FAILED tests/optim/test_pareto_run.py::test_finish_and_repeat_stopped_e3[1] | FileNotFoundError (WinError 3; path length 496)
FAILED tests/optim/test_pareto_run.py::test_finish_and_repeat_stopped_e3[2] | FileNotFoundError (WinError 3; path length 496)
FAILED tests/optim/test_pareto_run.py::test_cli_reports_the_estimate_used_by_f2[None] | FileNotFoundError (WinError 3; path length 496)
FAILED tests/optim/test_pareto_run.py::test_cli_reports_the_estimate_used_by_f2[verified] | FileNotFoundError (WinError 3; path length 496)
FAILED tests/optim/test_pareto_run.py::test_cli_reports_the_estimate_used_by_f2[research] | FileNotFoundError (WinError 3; path length 496)
FAILED tests/optim/test_pareto_run.py::test_early_budget_and_reopened_search_are_distinct | FileNotFoundError (WinError 3; path length 496)
FAILED tests/optim/test_pareto_run.py::test_weight_only_cli_uses_named_c0_snapshot_for_legacy_record | FileNotFoundError (WinError 3; path length 496)
FAILED tests/optim/test_pareto_run.py::test_missing_f2_source_retains_verified_f1_and_retries | FileNotFoundError (WinError 3; path length 496)
FAILED tests/optim/test_pareto_run.py::test_reads_d12_edits_from_the_producing_base_only | FileNotFoundError (WinError 3; path length 496)
FAILED tests/optim/test_pareto_run.py::test_interrupted_f2_report_can_be_retried_from_the_same_costed_ledger | FileNotFoundError (WinError 3; path length 496)
FAILED tests/optim/test_pareto_run.py::test_concurrent_c0_registration_and_paid_completion_survive | FileNotFoundError (WinError 3; path length 496)
FAILED tests/optim/test_pareto_run.py::test_newer_root_basis_cannot_replace_historical_case[True-True] | FileNotFoundError (WinError 3; path length 496)
FAILED tests/optim/test_pareto_run.py::test_interrupted_weight_rerender_identifies_old_report_and_realigns | FileNotFoundError (WinError 3; path length 496)
FAILED tests/optim/test_pareto_run.py::test_first_historical_report_uses_checked_m2_source_paths | FileNotFoundError (WinError 3; path length 496)
FAILED tests/optim/test_pareto_run.py::test_old_report_keeps_its_front_identity_when_source_archive_is_unavailable | FileNotFoundError (WinError 3; path length 496)
FAILED tests/optim/test_pareto_run.py::test_d12_stage_count_uses_the_declared_typed_column_member | FileNotFoundError (WinError 3; path length 496)
FAILED tests/optim/test_scenario_evidence.py::test_receipt_pins_matrix_and_reloads_without_new_assessment | FileNotFoundError (WinError 3; path length 546)
FAILED tests/optim/test_scenario_evidence.py::test_distinct_source_and_target_receipt_survives_replacement | FileNotFoundError (WinError 3; path length 566)
FAILED tests/optim/test_scenario_evidence.py::test_all_three_tolerances_change_observed_feasibility_and_report_choices | FileNotFoundError (WinError 3; path length 564)
FAILED tests/optim/test_scenario_evidence.py::test_previous_native_receipt_is_retrievable_without_inheriting_old_acceptance | FileNotFoundError (WinError 3; path length 566)
FAILED tests/optim/test_scenario_evidence.py::test_qualified_study_keeps_its_original_bytes_through_portable_w9_receipt | FileNotFoundError (WinError 3; path length 570)
FAILED tests/optim/test_scenario_evidence.py::test_scoped_tray_receipt_replays_the_verified_e1_configuration[C0-0.2] | FileNotFoundError (Errno 2; path length 260) | not in 458b060's entry; named in 31.1, item 4
FAILED tests/optim/test_scenario_evidence.py::test_scoped_tray_receipt_replays_the_verified_e1_configuration[C0-0.3] | FileNotFoundError (Errno 2; path length 260) | not in 458b060's entry; named in 31.1, item 4
FAILED tests/optim/test_scenario_evidence.py::test_genuine_lost_cold_save_reports_only_its_ledger_subtotal_through_f2 | FileNotFoundError (WinError 3; path length 518)
FAILED tests/optim/test_scenario_evidence.py::test_received_legacy_time_binds_original_pre_run_code_and_ledger[567b0d5feb8dc8adca0cbb40ed920888e5f6ad1a663f281afb2d5a375b7ae637-0.4-e1_candidate-True] | FileNotFoundError (Errno 2; path length 262)
FAILED tests/optim/test_scenario_evidence.py::test_received_legacy_time_binds_original_pre_run_code_and_ledger[d9b81af864a84f755e9ea381429b651daef2faf0b21241f0310b3c1b2eb75cf9-0.4-e1_candidate-True] | FileNotFoundError (Errno 2; path length 262)
FAILED tests/optim/test_scenario_run.py::test_recost_from_reported_case_then_reuse_without_another_calculation | FileNotFoundError (WinError 3; path length 266)
FAILED tests/optim/test_scenario_run.py::test_unfunded_e2_is_deferred_without_new_attempt_or_solve[absent] | FileNotFoundError (WinError 3; path length 266)
FAILED tests/optim/test_scenario_run.py::test_unfunded_e2_is_deferred_without_new_attempt_or_solve[reserved] | FileNotFoundError (WinError 3; path length 266)
FAILED tests/optim/test_scenario_run.py::test_unfunded_e2_is_deferred_without_new_attempt_or_solve[wrong_readiness] | FileNotFoundError (WinError 3; path length 266)
FAILED tests/optim/test_scenario_run.py::test_unfunded_e2_is_deferred_without_new_attempt_or_solve[stop] | FileNotFoundError (WinError 3; path length 266)
FAILED tests/optim/test_scenario_run.py::test_altered_or_wrong_case_packet_cannot_supply_a_stage_result | FileNotFoundError (WinError 3; path length 498)
FAILED tests/optim/test_scenario_run.py::test_normal_native_import_and_persistent_consumer_without_a_native_allowance | FileNotFoundError (WinError 3; path length 266)
FAILED tests/optim/test_scenario_run.py::test_conflicting_attempt_and_foreign_or_unknown_request_preserve_history | FileNotFoundError (WinError 3; path length 266)
FAILED tests/optim/test_scenario_run.py::test_all_missing_stage_data_are_visible_and_changed_generation_refuses | FileNotFoundError (WinError 3; path length 498)
FAILED tests/optim/test_scenario_run.py::test_old_front_refuses_a_newly_installed_presentation | FileNotFoundError (WinError 3; path length 266)
FAILED tests/optim/test_scenario_run.py::test_recover_interrupted_import_and_keep_first_observation | AssertionError [Q6]
FAILED tests/optim/test_scenario_run.py::test_elapsed_work_can_spend_the_reserved_interval_before_recost | FileNotFoundError (WinError 3; path length 266)
FAILED tests/optim/test_scenario_run.py::test_subject_from_other_case_and_substituted_economics_are_not_reused | FileNotFoundError (WinError 3; path length 266)
FAILED tests/optim/test_scenario_run.py::test_time_release_covers_all_unassessed_tied_candidates | FileNotFoundError (WinError 3; path length 266)
FAILED tests/optim/test_scenario_run.py::test_busy_source_and_replaced_relevant_register_cannot_publish | FileNotFoundError (WinError 3; path length 266)
FAILED tests/optim/test_scenario_run.py::test_empty_verified_cohort_costs_nothing | FileNotFoundError (WinError 3; path length 498)
FAILED tests/optim/test_scenario_run.py::test_an_authenticated_read_of_the_wrong_stage_count_cannot_be_admitted | FileNotFoundError (WinError 3; path length 266)
FAILED tests/optim/test_scenario_run.py::test_matching_numerics_cannot_admit_a_substituted_first_economic_plan | FileNotFoundError (WinError 3; path length 266)
FAILED tests/optim/test_scenario_run.py::test_scoped_e2_reuse_needs_no_design_basis_or_second_assessment | FileNotFoundError (WinError 3; path length 266)
FAILED tests/optim/test_scenario_run.py::test_unproved_historical_register_keeps_a_missing_source_record | FileNotFoundError (WinError 3; path length 498)
FAILED tests/optim/test_scenario_run.py::test_native_packet_cannot_become_two_measurements_and_distinct_run_is_retained | FileNotFoundError (WinError 3; path length 266)
FAILED tests/optim/test_scenario_run.py::test_interrupted_e2_has_item_time_and_only_unfinished_cost_on_retry | AssertionError [Q7]
FAILED tests/optim/test_scenario_run.py::test_pinned_packet_restoration_and_private_snapshot_survive_external_disappearance | FileNotFoundError (WinError 3; path length 266)
FAILED tests/optim/test_scenario_run.py::test_last_physical_recheck_preserves_sealed_attempt_after_replacement | FileNotFoundError (WinError 3; path length 266)
FAILED tests/optim/test_scenario_run.py::test_sealed_e2_with_interrupted_timing_keeps_its_charge_and_unknown_duration | AssertionError [Q8]
FAILED tests/optim/test_scenario_run.py::test_overlapping_native_import_retries_one_measured_source | AssertionError [Q9]
FAILED tests/optim/test_scenario_run.py::test_f2_and_offline_reuse_keep_an_unproven_old_e2_attempt_unassessed | FileNotFoundError (WinError 206; path length 252)
FAILED tests/optim/test_scenario_run.py::test_real_observer_through_phase_one_f1_native_inventory_w9_and_f2 | FileNotFoundError (WinError 3; path length 518)
FAILED tests/optim/test_scenario_run.py::test_dispatcher_reconstructs_full_study_binding_from_signed_tray_control | FileNotFoundError (WinError 3; path length 276)
FAILED tests/optim/test_scenario_run.py::test_full_study_register_dispatches_only_the_free_condenser_comparison | FileNotFoundError (WinError 3; path length 498)
ERROR tests/optim/test_capex_gap_reporting.py::test_w9_and_first_f2_refuse_c0_reassignment_after_a_proven_scope[same-bytes-another-path] | FileNotFoundError (WinError 3; path length 266)
ERROR tests/optim/test_capex_gap_reporting.py::test_w9_and_first_f2_refuse_c0_reassignment_after_a_proven_scope[different-bytes-and-path] | FileNotFoundError (WinError 3; path length 266)
ERROR tests/optim/test_capex_gap_reporting.py::test_first_f2_and_w9_read_relocated_w9_register_under_its_original_identity[all] | FileNotFoundError (WinError 3; path length 266)
ERROR tests/optim/test_capex_gap_reporting.py::test_first_f2_and_w9_read_relocated_w9_register_under_its_original_identity[digest] | FileNotFoundError (WinError 3; path length 266)
ERROR tests/optim/test_capex_gap_reporting.py::test_first_f2_and_w9_read_relocated_w9_register_under_its_original_identity[neither] | FileNotFoundError (WinError 3; path length 266)
ERROR tests/optim/test_capex_gap_reporting.py::test_unrelated_w9_scope_does_not_supply_register_evidence | FileNotFoundError (WinError 3; path length 266)
```

- The skipped tests (29.1, item 4; 31.1, item 7), as pytest 9.2.0 prints them with `-rs --no-fold-skipped`: one line per test, its full name, then ` - ` and its reason, which pytest begins with `Skipped: `.

```text
SKIPPED tests/optim/test_full_study_store_regression_receipt.py::test_historical_science_is_preserved_and_the_one_use_account_stays_ineligible - Skipped: archived first-E1 receipt is absent from this checkout
SKIPPED tests/optim/test_nominal_report.py::test_local_renderer_brushes_linked_subjects_and_resets - Skipped: the optional Node CLI is needed to exercise the client-side brushes
SKIPPED tests/optim/test_nominal_report.py::test_reactor_shell_pair_survives_missing_plant_capex_and_no_front[qualified_staging] - Skipped: additional integration case requires the locally staged qualification register
SKIPPED tests/optim/test_screening_engine.py::test_the_chain_engine_equals_the_bench_engine_on_the_stored_bench_point - Skipped: the stored bench point (row S1 and run 6's base folder) is not on this machine
SKIPPED tests/optim/test_spec_loop_command.py::test_agents_on_without_the_harness_is_refused_before_any_stage - Skipped: B-S2's harness is on this tree (an integrated tree): the refusal it tests cannot happen here (amendment 12, 12.3, B-S1, item 7)
SKIPPED tests/paper/test_pack_run.py::test_a_link_inside_the_folder_is_refused - Skipped: this machine does not let the test make a symbolic link
```

### edd73ed (with `-rfEs --no-fold-skipped --tb=line`): 10437 passed, 123 failed, 6 skipped, 6 errors

- Commit: edd73ed85c0ef71aa9cb7c844722094a9a40200a, the head of `sprint/int-gen-1` at the look of 20:35 UTC on 3 Dec (at 20:04 it was d9b1d79) and still at 21:33 UTC: the build of Thu 20:16 with the released code (50.1), made at 20:16:51 UTC. It is seven merges, committed 20:16:48 to 20:16:51 UTC, of `sprint/dec7` at 0afa794 and of `sprint/a-s1-launcher` at b6a5d4c, `sprint/a-s2-screening-capex` at 1dc9a06, `sprint/b-s1-spec-loop` at e85892e, `sprint/b-s2-agents` at 9893a89, `sprint/c-r-rehearsal` at 087d7b9 and `sprint/r-s1-steps` at e2ca072; their messages say the suites of this build run on machine C. It holds d9b1d79, this runner's last result (`git merge-base --is-ancestor`), with 36 commits since then that are not merges. 37 files differ from d9b1d79 (6 added, 31 changed): 10 under `docs/optimization`, 10 under `sketch2sim/optim` (one new, `chain_report.py`), 16 under `tests/optim` and `tools/bench/run_search_strict.py` (`git diff --name-status d9b1d79 edd73ed`). Under `tests/optim` it adds `test_chain_report.py`, `test_r_s1_package_write.py`, `test_spec_loop_bottom_start.py`, `test_spec_loop_feed_ids.py` and `test_spec_loop_pressure_record.py`, and changes `a_s1_fresh_run.py`, `test_capex_evaluator_integration.py`, `test_evaluator.py`, `test_pareto_run.py`, `test_plain_base.py`, `test_recovery.py`, `test_run_search.py`, `test_run_search_strict.py`, `test_screening_engine.py`, `test_spec_loop_call_limit.py` and `test_spec_loop_stage.py`. pytest used its default temp folder, `C:\Users\JSP\AppData\Local\Temp\pytest-of-JSP\pytest-165` as the messages show. `git status` of the run folder: detached at that commit and clean, before and after the run.
- Flags: `-rfEs --no-fold-skipped --tb=line`, without `--basetemp`.
- Read before the run (fetch at 20:48 UTC, after the run on d9b1d79): `sprint/dec7` at 529cdbc, with amendment 50 (20:19), which does not tell the suite runner to stop: "take edd73ed as your next round, at once after your entry on d9b1d79" (50.2, item 1). The entry on d9b1d79 was pushed at 20:48:57 UTC, and this round started at once. At the fetch after the run (21:33 UTC), `sprint/dec7` was at 6e9292d.
- C-R's marker `logs\notes_C\HYSYS_IN_USE_C-R.md`: absent at 20:49 UTC. No Python process was running on machine C when the run started (process list, read at 20:49:07 UTC).
- `tools\bench\cs4_settings\optim_settings.xlsx`: it exists in the run folder, and git tracks it at this commit (checked at 20:49 UTC).
- Start: 2026-12-03 20:49:15 UTC. End: 2026-12-03 21:33:39 UTC. Both read from the clock by the command line.
- pytest's last line: `123 failed, 10437 passed, 6 skipped, 257 warnings, 6 errors in 2659.54s (0:44:19)`. Exit code 1. Tests counted: 10572, against 10489 in d9b1d79: 83 more, all of them passed; failed, skipped and errors are unchanged. The run shows no xfailed, xpassed or deselected test.
- Against the last result, d9b1d79 (the build of Thu 20:00; the build before):
  - New failures: none.
  - New errors: none.
  - Gone: none.
  - Changed: none. The 129 are the same tests as in d9b1d79, with the same status and exception class. One `AssertionError` text differs from d9b1d79 only in the address of an object, which changes from run to run: Q9.
  - So no test fails or errs here that did not fail or err on d9b1d79.
- Against 458b060's entry and the two tests of 31.1, item 4 (24.5, item 6; 31.1, item 4). This is this runner's comparison of the lists; it judges nothing and reads no `PARTS.md`.
  - Failed or erring here and not in 458b060's entry: 2 failed tests, the two that 31.1, item 4, names; no error. How each ends: `tests/optim/test_scenario_evidence.py::test_scoped_tray_receipt_replays_the_verified_e1_configuration[C0-0.2]`: `FileNotFoundError: [Errno 2] No such file or directory`, raised at `tempfile.py:255` of Python 3.13; the path it names is 260 characters long and lies under pytest's temp folder, `C:\Users\JSP\AppData\Local\Temp\pytest-of-JSP\pytest-165\`. `[C0-0.3]`: the same error, raised at the same place; its path is 260 characters long, under the same temp folder.
  - In 458b060's entry and neither failed nor erring here: 2, the same two as on efd0b15 to d9b1d79: `tests/optim/test_agents_basis.py::test_until_the_fold_is_built_each_return_found_stops_by_d0s_name` and `tests/optim/test_run_search.py::test_a_flat_plain_base_end_to_end_through_f1_and_f2[True]`.
- Skipped: 6, the same 6 tests as on d9b1d79, b8e6c0f, 2ee713c and 8503fe8, with the same reasons. Their list follows the list of failed and erring tests, at the end of this entry.
- Test files: this build adds five test files under `tests/optim` and changes eleven files there (named under "Commit" above; `git diff --name-status d9b1d79 edd73ed -- tests`). Of the failed and erring tests, 17 lie in one of these files, `test_pareto_run.py`: the same 17 tests as on d9b1d79, each ending in `FileNotFoundError` [WinError 3] on a path of 496 characters. Of the skipped tests, 1 lies in `test_screening_engine.py`: `tests/optim/test_screening_engine.py::test_the_chain_engine_equals_the_bench_engine_on_the_stored_bench_point`, skipped on d9b1d79 too, with the same reason. No test of the other fourteen files failed, erred or was skipped. The 83 tests more all passed; pytest's `-q` prints no names of passed tests, so this entry does not name them. This runner ran no file alone.
- Where they are. All 129 failed and erring tests (123 failed, 6 errors) are in `tests\optim`; none is in `tests\paper`. Of the 6 skipped, 5 are in `tests\optim` and 1 in `tests\paper`.

| File | d9b1d79: failed | d9b1d79: errors | edd73ed: failed | edd73ed: errors |
|---|---|---|---|---|
| tests/optim/test_capex_gap_reporting.py | 5 | 6 | 5 | 6 |
| tests/optim/test_m2_deferred_run3.py | 3 |  | 3 |  |
| tests/optim/test_m2_first_e1_attempt3.py | 1 |  | 1 |  |
| tests/optim/test_m2_first_e1_attestation.py | 5 |  | 5 |  |
| tests/optim/test_m2_first_e1_driver.py | 7 |  | 7 |  |
| tests/optim/test_m2_run6_evidence.py | 8 |  | 8 |  |
| tests/optim/test_nominal_report.py | 37 |  | 37 |  |
| tests/optim/test_pareto_run.py | 17 |  | 17 |  |
| tests/optim/test_scenario_evidence.py | 10 |  | 10 |  |
| tests/optim/test_scenario_run.py | 30 |  | 30 |  |
| Total | 123 | 6 | 123 | 6 |

- The exception at the end: `FileNotFoundError` 102 (96 failed, 6 errors); `AssertionError` 15; `sketch2sim.optim.m2_invocation.MissingSource` 12. The `FileNotFoundError` codes:
  - WinError 3: 94 (the paths named are 266 to 570 characters long; one message names no path);
  - Errno 2: 6 (four paths of 260 characters, two of 262);
  - WinError 206: 2 (252 characters).
- 105 of the 129 end in a `FileNotFoundError` or in an `AssertionError` that quotes WinError 3: the same 105 tests as on d9b1d79, b8e6c0f, 2ee713c, 8503fe8, 9c49c86, 3fc8dc1, 11c0149 and 325d136. 104 of them name a path of 252 to 570 characters; one names no path (`tests/optim/test_m2_run6_evidence.py::test_verified_host_declarations_do_not_import_historical_science_into_m2`, WinError 3 at `sketch2sim\optim\m2_invocation.py:76`).
- The `AssertionError` texts. They are numbered within this entry, cut at the first 200 characters and taken from the E lines of the final exception; `\n` stands for a line break.

```text
Q1 (4: 1 failed at tests\optim\test_m2_first_e1_attestation.py:451, 1 failed at tests\optim\test_m2_first_e1_attestation.py:610, 1 failed at tests\optim\test_m2_first_e1_attestation.py:633, 1 failed at tests\optim\test_m2_first_e1_attestation.py:696): AssertionError: first-e1: Run 6 historical acceptance is retained; unqualified M2 planning source: sketch2sim/optim/completion_exec.py
Q2 (3: 3 failed at tests\optim\test_m2_deferred_run3.py:231): AssertionError: Traceback (most recent call last):\n  File "C:\work\wt_c_suites_run\tests\optim\test_m2_deferred_run3.py", line 15, in <module>\n    import pytest\nModuleNotFoundError: No module named
Q3 (2: 1 failed at tests\optim\test_m2_run6_evidence.py:678, 1 failed at tests\optim\test_m2_run6_evidence.py:694): AssertionError: Regex pattern did not match.\nExpected regex: 'unqualified M2 planning source: sketch2sim/optim/spec_manifest.py'\nActual message: 'Run 6 historical acceptance is retained; unqualified
Q4 (1: 1 failed at tests\optim\test_m2_first_e1_attestation.py:549): AssertionError: assert 'fresh paid evaluation on an empty ledger' in 'first-e1: Run 6 historical acceptance is retained; unqualified M2 planning source: sketch2sim/optim/completion_exec.py\n'\n+  wher
Q5 (1: 1 failed at tests\optim\test_m2_run4_evidence.py:1061): AssertionError: assert 'D15 accepted-base identity' in 'first-e1: Run 6 historical acceptance is retained; unqualified M2 planning source: sketch2sim/optim/completion_exec.py\n'\n+  where 'first-e1: R
Q6 (1: 1 failed at tests\optim\test_scenario_run.py:402): AssertionError: Regex pattern did not match.\nExpected regex: 'fixture interruption'\nActual message: "[WinError 3] 系统找不到指定的路径。: 'C:\\\\Users\\\\JSP\\\\AppData\\\\Local\\\\Temp\\\\pytest-of-JSP\\\\pyt
Q7 (1: 1 failed at tests\optim\test_scenario_run.py:724): AssertionError: Regex pattern did not match.\nExpected regex: 'did not return'\nActual message: "[WinError 3] 系统找不到指定的路径。: 'C:\\\\Users\\\\JSP\\\\AppData\\\\Local\\\\Temp\\\\pytest-of-JSP\\\\pytest-16
Q8 (1: 1 failed at tests\optim\test_scenario_run.py:829): AssertionError: Regex pattern did not match.\nExpected regex: 'completion time'\nActual message: "[WinError 3] 系统找不到指定的路径。: 'C:\\\\Users\\\\JSP\\\\AppData\\\\Local\\\\Temp\\\\pytest-of-JSP\\\\pytest-1
Q9 (1: 1 failed at tests\optim\test_scenario_run.py:867): assert False\n+  where False = wait(timeout=15)\n+    where wait = <threading.Event at 0x18906410290: unset>.wait
```

- Every failed test and every error, by its full name, with its exception and the quote of an `AssertionError`. "new" marks a test that did not fail or err in d9b1d79; no line here has it. "not in 458b060's entry" marks a test that 458b060's entry does not hold, with the amendment that names it.

```text
FAILED tests/optim/test_capex_gap_reporting.py::test_f2_and_w9_identify_the_same_search_register_and_replay_it | FileNotFoundError (WinError 3; path length 486)
FAILED tests/optim/test_capex_gap_reporting.py::test_later_gap_in_an_unpinned_run_root_cannot_establish_search_evidence | FileNotFoundError (WinError 3; path length 518)
FAILED tests/optim/test_capex_gap_reporting.py::test_legacy_no_gap_still_reports_and_refuses_a_later_addition | FileNotFoundError (WinError 3; path length 486)
FAILED tests/optim/test_capex_gap_reporting.py::test_legacy_w9_replays_a_sealed_assessment_after_a_later_gap | FileNotFoundError (WinError 3; path length 266)
FAILED tests/optim/test_capex_gap_reporting.py::test_a_gap_present_at_the_original_search_survives_w9_only_recovery | FileNotFoundError (WinError 3; path length 266)
FAILED tests/optim/test_m2_deferred_run3.py::test_fresh_process_import_boundary[first-e1] | AssertionError [Q2]
FAILED tests/optim/test_m2_deferred_run3.py::test_fresh_process_import_boundary[verify-first] | AssertionError [Q2]
FAILED tests/optim/test_m2_deferred_run3.py::test_fresh_process_import_boundary[producer-first] | AssertionError [Q2]
FAILED tests/optim/test_m2_first_e1_attempt3.py::test_third_science_and_m2_spend_the_same_c0_point_only_once | sketch2sim.optim.m2_invocation.MissingSource
FAILED tests/optim/test_m2_first_e1_attestation.py::test_public_one_paid_first_only_and_cross_study_import_and_repeat_refused | AssertionError [Q1]
FAILED tests/optim/test_m2_first_e1_attestation.py::test_ledger_inserted_after_preflight_is_rejected_under_its_lease | AssertionError [Q4]
FAILED tests/optim/test_m2_first_e1_attestation.py::test_unrelated_input_name_preserves_ordinary_run6_public_evaluation | AssertionError [Q1]
FAILED tests/optim/test_m2_first_e1_attestation.py::test_paid_comparison_uses_freshly_audited_readings | AssertionError [Q1]
FAILED tests/optim/test_m2_first_e1_attestation.py::test_ordinary_c0_writer_cannot_enter_during_paid_evaluation_or_terminal_accounting | AssertionError [Q1]
FAILED tests/optim/test_m2_first_e1_driver.py::test_first_e1_public_owner_pays_once_and_separate_terminal_can_only_read | sketch2sim.optim.m2_invocation.MissingSource
FAILED tests/optim/test_m2_first_e1_driver.py::test_stale_or_foreign_context_and_tampered_producer_do_not_reach_a_session | sketch2sim.optim.m2_invocation.MissingSource
FAILED tests/optim/test_m2_first_e1_driver.py::test_fixed_structure_refusal_keeps_no_paid_call | sketch2sim.optim.m2_invocation.MissingSource
FAILED tests/optim/test_m2_first_e1_driver.py::test_recovery_cap_evidence_identifies_the_observed_reset_event | sketch2sim.optim.m2_invocation.MissingSource
FAILED tests/optim/test_m2_first_e1_driver.py::test_session_must_be_the_registered_object_before_open_or_spend | sketch2sim.optim.m2_invocation.MissingSource
FAILED tests/optim/test_m2_first_e1_driver.py::test_similar_material_objects_cannot_replace_the_single_authorized_grant | sketch2sim.optim.m2_invocation.MissingSource
FAILED tests/optim/test_m2_first_e1_driver.py::test_measured_heater_duty_difference_preserves_the_negative_paid_row | sketch2sim.optim.m2_invocation.MissingSource
FAILED tests/optim/test_m2_run6_evidence.py::test_only_producer_base_and_registered_inputs_can_supply_the_study | sketch2sim.optim.m2_invocation.MissingSource
FAILED tests/optim/test_m2_run6_evidence.py::test_two_public_standin_purposes_preserve_d15_and_paid_accounting | AssertionError [Q5]
FAILED tests/optim/test_m2_run6_evidence.py::test_verified_host_declarations_do_not_import_historical_science_into_m2 | FileNotFoundError (WinError 3)
FAILED tests/optim/test_m2_run6_evidence.py::test_historical_verdict_is_independent_of_downstream_plan_compatibility | sketch2sim.optim.m2_invocation.MissingSource
FAILED tests/optim/test_m2_run6_evidence.py::test_exact_run6_planner_editions[old-catalogue-old-capex-first_e1] | sketch2sim.optim.m2_invocation.MissingSource
FAILED tests/optim/test_m2_run6_evidence.py::test_exact_run6_planner_editions[study-catalogue-study-capex-first_e1] | sketch2sim.optim.m2_invocation.MissingSource
FAILED tests/optim/test_m2_run6_evidence.py::test_changed_run6_planner_source_prevents_reconstruction[e1_wrong_source] | AssertionError [Q3]
FAILED tests/optim/test_m2_run6_evidence.py::test_a_later_unqualified_source_keeps_its_historical_verdict | AssertionError [Q3]
FAILED tests/optim/test_nominal_report.py::test_f1_to_f2_finished_report_with_measured_pairs[0] | FileNotFoundError (WinError 3; path length 486)
FAILED tests/optim/test_nominal_report.py::test_f1_to_f2_finished_report_with_measured_pairs[1] | FileNotFoundError (WinError 3; path length 486)
FAILED tests/optim/test_nominal_report.py::test_f1_to_f2_finished_report_with_measured_pairs[2] | FileNotFoundError (WinError 3; path length 486)
FAILED tests/optim/test_nominal_report.py::test_pre_phase_one_no_reference | FileNotFoundError (WinError 3; path length 486)
FAILED tests/optim/test_nominal_report.py::test_stale_f1_delivery_or_changed_ledger_cannot_replace_report | FileNotFoundError (WinError 3; path length 486)
FAILED tests/optim/test_nominal_report.py::test_report_only_finance_rerender_costs_no_solve_or_change_to_f1 | FileNotFoundError (WinError 3; path length 486)
FAILED tests/optim/test_nominal_report.py::test_foreign_cold_metrics_cannot_be_rendered_with_true_index | FileNotFoundError (WinError 3; path length 486)
FAILED tests/optim/test_nominal_report.py::test_w9_matrix_is_content_addressed_and_weight_rerender_preserves_it | FileNotFoundError (WinError 3; path length 486)
FAILED tests/optim/test_nominal_report.py::test_aggregate_only_historical_report_uses_f1_producing_identity | FileNotFoundError (WinError 3; path length 486)
FAILED tests/optim/test_nominal_report.py::test_reopened_terminal_with_no_new_rows_cannot_publish_a_finished_report | FileNotFoundError (WinError 3; path length 486)
FAILED tests/optim/test_nominal_report.py::test_external_candidate_attempt_and_selection_retrievable_from_published_receipt | FileNotFoundError (WinError 206; path length 252)
FAILED tests/optim/test_nominal_report.py::test_unknown_verified_emission_breakdown_remains_unknown_in_published_report | FileNotFoundError (WinError 3; path length 486)
FAILED tests/optim/test_nominal_report.py::test_unresolved_fronts_retain_the_actual_e3_pair_evidence[insufficient_calibration] | FileNotFoundError (WinError 3; path length 486)
FAILED tests/optim/test_nominal_report.py::test_unresolved_fronts_retain_the_actual_e3_pair_evidence[estimator_sensitive] | FileNotFoundError (WinError 3; path length 486)
FAILED tests/optim/test_nominal_report.py::test_unresolved_fronts_retain_the_actual_e3_pair_evidence[incomplete_evidence] | FileNotFoundError (WinError 3; path length 486)
FAILED tests/optim/test_nominal_report.py::test_report_status_distinguishes_an_old_intact_bundle_from_new_front_and_retry | FileNotFoundError (WinError 3; path length 486)
FAILED tests/optim/test_nominal_report.py::test_bound_prior_sources_survive_a_later_base_and_reject_unrelated_current_inputs | FileNotFoundError (WinError 3; path length 486)
FAILED tests/optim/test_nominal_report.py::test_direct_historical_source_bytes_require_independent_producing_pins | FileNotFoundError (WinError 3; path length 486)
FAILED tests/optim/test_nominal_report.py::test_rendered_native_conventions_from_a_real_f1_front_and_stored_w9_attempts[-2.5-True] | FileNotFoundError (Errno 2; path length 260)
FAILED tests/optim/test_nominal_report.py::test_rendered_native_conventions_from_a_real_f1_front_and_stored_w9_attempts[200.0-False] | FileNotFoundError (Errno 2; path length 260)
FAILED tests/optim/test_nominal_report.py::test_recheck_only_relevant_c0_claims_at_the_report_commit[producer_base_key] | FileNotFoundError (WinError 3; path length 486)
FAILED tests/optim/test_nominal_report.py::test_recheck_only_relevant_c0_claims_at_the_report_commit[selected_snapshot] | FileNotFoundError (WinError 3; path length 486)
FAILED tests/optim/test_nominal_report.py::test_recheck_only_relevant_c0_claims_at_the_report_commit[unrelated_invocation] | FileNotFoundError (WinError 3; path length 486)
FAILED tests/optim/test_nominal_report.py::test_c0_can_replace_its_manifest_while_f2_reads_the_open_generation | FileNotFoundError (WinError 3; path length 486)
FAILED tests/optim/test_nominal_report.py::test_archived_legacy_sources_remain_available_on_a_frozen_weight_only_presentation | FileNotFoundError (WinError 3; path length 486)
FAILED tests/optim/test_nominal_report.py::test_report_status_rechecks_original_case_with_intact_delivered_copies[replaced] | FileNotFoundError (WinError 3; path length 486)
FAILED tests/optim/test_nominal_report.py::test_report_status_rechecks_original_case_with_intact_delivered_copies[missing] | FileNotFoundError (WinError 3; path length 486)
FAILED tests/optim/test_nominal_report.py::test_report_status_rechecks_original_case_with_intact_delivered_copies[earlier_receipt] | FileNotFoundError (WinError 3; path length 486)
FAILED tests/optim/test_nominal_report.py::test_actual_report_names_weight_convention_and_arithmetic_coverage | FileNotFoundError (WinError 3; path length 486)
FAILED tests/optim/test_nominal_report.py::test_regular_report_lists_every_linear_only_subject_and_affected_objective | FileNotFoundError (WinError 3; path length 486)
FAILED tests/optim/test_nominal_report.py::test_cold_negative_slack_keeps_its_sign_and_units_at_zero_official_width | FileNotFoundError (WinError 3; path length 486)
FAILED tests/optim/test_nominal_report.py::test_report_and_basis_show_the_estimate_bound_to_the_stored_study | FileNotFoundError (WinError 3; path length 486)
FAILED tests/optim/test_nominal_report.py::test_reactor_shell_pair_survives_missing_plant_capex_and_no_front[representative] | FileNotFoundError (WinError 3; path length 500)
FAILED tests/optim/test_nominal_report.py::test_reactor_shell_pair_survives_missing_plant_capex_and_no_front[historical] | FileNotFoundError (WinError 3; path length 500)
FAILED tests/optim/test_nominal_report.py::test_reactor_shell_pair_survives_missing_plant_capex_and_no_front[gap_source] | FileNotFoundError (WinError 3; path length 500)
FAILED tests/optim/test_nominal_report.py::test_reactor_shell_pair_survives_missing_plant_capex_and_no_front[wrong_ratio] | FileNotFoundError (WinError 3; path length 500)
FAILED tests/optim/test_nominal_report.py::test_reactor_shell_pair_survives_missing_plant_capex_and_no_front[hydraulic_source] | FileNotFoundError (WinError 3; path length 500)
FAILED tests/optim/test_pareto_run.py::test_finish_and_repeat_stopped_e3[0] | FileNotFoundError (WinError 3; path length 496)
FAILED tests/optim/test_pareto_run.py::test_finish_and_repeat_stopped_e3[1] | FileNotFoundError (WinError 3; path length 496)
FAILED tests/optim/test_pareto_run.py::test_finish_and_repeat_stopped_e3[2] | FileNotFoundError (WinError 3; path length 496)
FAILED tests/optim/test_pareto_run.py::test_cli_reports_the_estimate_used_by_f2[None] | FileNotFoundError (WinError 3; path length 496)
FAILED tests/optim/test_pareto_run.py::test_cli_reports_the_estimate_used_by_f2[verified] | FileNotFoundError (WinError 3; path length 496)
FAILED tests/optim/test_pareto_run.py::test_cli_reports_the_estimate_used_by_f2[research] | FileNotFoundError (WinError 3; path length 496)
FAILED tests/optim/test_pareto_run.py::test_early_budget_and_reopened_search_are_distinct | FileNotFoundError (WinError 3; path length 496)
FAILED tests/optim/test_pareto_run.py::test_weight_only_cli_uses_named_c0_snapshot_for_legacy_record | FileNotFoundError (WinError 3; path length 496)
FAILED tests/optim/test_pareto_run.py::test_missing_f2_source_retains_verified_f1_and_retries | FileNotFoundError (WinError 3; path length 496)
FAILED tests/optim/test_pareto_run.py::test_reads_d12_edits_from_the_producing_base_only | FileNotFoundError (WinError 3; path length 496)
FAILED tests/optim/test_pareto_run.py::test_interrupted_f2_report_can_be_retried_from_the_same_costed_ledger | FileNotFoundError (WinError 3; path length 496)
FAILED tests/optim/test_pareto_run.py::test_concurrent_c0_registration_and_paid_completion_survive | FileNotFoundError (WinError 3; path length 496)
FAILED tests/optim/test_pareto_run.py::test_newer_root_basis_cannot_replace_historical_case[True-True] | FileNotFoundError (WinError 3; path length 496)
FAILED tests/optim/test_pareto_run.py::test_interrupted_weight_rerender_identifies_old_report_and_realigns | FileNotFoundError (WinError 3; path length 496)
FAILED tests/optim/test_pareto_run.py::test_first_historical_report_uses_checked_m2_source_paths | FileNotFoundError (WinError 3; path length 496)
FAILED tests/optim/test_pareto_run.py::test_old_report_keeps_its_front_identity_when_source_archive_is_unavailable | FileNotFoundError (WinError 3; path length 496)
FAILED tests/optim/test_pareto_run.py::test_d12_stage_count_uses_the_declared_typed_column_member | FileNotFoundError (WinError 3; path length 496)
FAILED tests/optim/test_scenario_evidence.py::test_receipt_pins_matrix_and_reloads_without_new_assessment | FileNotFoundError (WinError 3; path length 546)
FAILED tests/optim/test_scenario_evidence.py::test_distinct_source_and_target_receipt_survives_replacement | FileNotFoundError (WinError 3; path length 566)
FAILED tests/optim/test_scenario_evidence.py::test_all_three_tolerances_change_observed_feasibility_and_report_choices | FileNotFoundError (WinError 3; path length 564)
FAILED tests/optim/test_scenario_evidence.py::test_previous_native_receipt_is_retrievable_without_inheriting_old_acceptance | FileNotFoundError (WinError 3; path length 566)
FAILED tests/optim/test_scenario_evidence.py::test_qualified_study_keeps_its_original_bytes_through_portable_w9_receipt | FileNotFoundError (WinError 3; path length 570)
FAILED tests/optim/test_scenario_evidence.py::test_scoped_tray_receipt_replays_the_verified_e1_configuration[C0-0.2] | FileNotFoundError (Errno 2; path length 260) | not in 458b060's entry; named in 31.1, item 4
FAILED tests/optim/test_scenario_evidence.py::test_scoped_tray_receipt_replays_the_verified_e1_configuration[C0-0.3] | FileNotFoundError (Errno 2; path length 260) | not in 458b060's entry; named in 31.1, item 4
FAILED tests/optim/test_scenario_evidence.py::test_genuine_lost_cold_save_reports_only_its_ledger_subtotal_through_f2 | FileNotFoundError (WinError 3; path length 518)
FAILED tests/optim/test_scenario_evidence.py::test_received_legacy_time_binds_original_pre_run_code_and_ledger[567b0d5feb8dc8adca0cbb40ed920888e5f6ad1a663f281afb2d5a375b7ae637-0.4-e1_candidate-True] | FileNotFoundError (Errno 2; path length 262)
FAILED tests/optim/test_scenario_evidence.py::test_received_legacy_time_binds_original_pre_run_code_and_ledger[d9b81af864a84f755e9ea381429b651daef2faf0b21241f0310b3c1b2eb75cf9-0.4-e1_candidate-True] | FileNotFoundError (Errno 2; path length 262)
FAILED tests/optim/test_scenario_run.py::test_recost_from_reported_case_then_reuse_without_another_calculation | FileNotFoundError (WinError 3; path length 266)
FAILED tests/optim/test_scenario_run.py::test_unfunded_e2_is_deferred_without_new_attempt_or_solve[absent] | FileNotFoundError (WinError 3; path length 266)
FAILED tests/optim/test_scenario_run.py::test_unfunded_e2_is_deferred_without_new_attempt_or_solve[reserved] | FileNotFoundError (WinError 3; path length 266)
FAILED tests/optim/test_scenario_run.py::test_unfunded_e2_is_deferred_without_new_attempt_or_solve[wrong_readiness] | FileNotFoundError (WinError 3; path length 266)
FAILED tests/optim/test_scenario_run.py::test_unfunded_e2_is_deferred_without_new_attempt_or_solve[stop] | FileNotFoundError (WinError 3; path length 266)
FAILED tests/optim/test_scenario_run.py::test_altered_or_wrong_case_packet_cannot_supply_a_stage_result | FileNotFoundError (WinError 3; path length 498)
FAILED tests/optim/test_scenario_run.py::test_normal_native_import_and_persistent_consumer_without_a_native_allowance | FileNotFoundError (WinError 3; path length 266)
FAILED tests/optim/test_scenario_run.py::test_conflicting_attempt_and_foreign_or_unknown_request_preserve_history | FileNotFoundError (WinError 3; path length 266)
FAILED tests/optim/test_scenario_run.py::test_all_missing_stage_data_are_visible_and_changed_generation_refuses | FileNotFoundError (WinError 3; path length 498)
FAILED tests/optim/test_scenario_run.py::test_old_front_refuses_a_newly_installed_presentation | FileNotFoundError (WinError 3; path length 266)
FAILED tests/optim/test_scenario_run.py::test_recover_interrupted_import_and_keep_first_observation | AssertionError [Q6]
FAILED tests/optim/test_scenario_run.py::test_elapsed_work_can_spend_the_reserved_interval_before_recost | FileNotFoundError (WinError 3; path length 266)
FAILED tests/optim/test_scenario_run.py::test_subject_from_other_case_and_substituted_economics_are_not_reused | FileNotFoundError (WinError 3; path length 266)
FAILED tests/optim/test_scenario_run.py::test_time_release_covers_all_unassessed_tied_candidates | FileNotFoundError (WinError 3; path length 266)
FAILED tests/optim/test_scenario_run.py::test_busy_source_and_replaced_relevant_register_cannot_publish | FileNotFoundError (WinError 3; path length 266)
FAILED tests/optim/test_scenario_run.py::test_empty_verified_cohort_costs_nothing | FileNotFoundError (WinError 3; path length 498)
FAILED tests/optim/test_scenario_run.py::test_an_authenticated_read_of_the_wrong_stage_count_cannot_be_admitted | FileNotFoundError (WinError 3; path length 266)
FAILED tests/optim/test_scenario_run.py::test_matching_numerics_cannot_admit_a_substituted_first_economic_plan | FileNotFoundError (WinError 3; path length 266)
FAILED tests/optim/test_scenario_run.py::test_scoped_e2_reuse_needs_no_design_basis_or_second_assessment | FileNotFoundError (WinError 3; path length 266)
FAILED tests/optim/test_scenario_run.py::test_unproved_historical_register_keeps_a_missing_source_record | FileNotFoundError (WinError 3; path length 498)
FAILED tests/optim/test_scenario_run.py::test_native_packet_cannot_become_two_measurements_and_distinct_run_is_retained | FileNotFoundError (WinError 3; path length 266)
FAILED tests/optim/test_scenario_run.py::test_interrupted_e2_has_item_time_and_only_unfinished_cost_on_retry | AssertionError [Q7]
FAILED tests/optim/test_scenario_run.py::test_pinned_packet_restoration_and_private_snapshot_survive_external_disappearance | FileNotFoundError (WinError 3; path length 266)
FAILED tests/optim/test_scenario_run.py::test_last_physical_recheck_preserves_sealed_attempt_after_replacement | FileNotFoundError (WinError 3; path length 266)
FAILED tests/optim/test_scenario_run.py::test_sealed_e2_with_interrupted_timing_keeps_its_charge_and_unknown_duration | AssertionError [Q8]
FAILED tests/optim/test_scenario_run.py::test_overlapping_native_import_retries_one_measured_source | AssertionError [Q9]
FAILED tests/optim/test_scenario_run.py::test_f2_and_offline_reuse_keep_an_unproven_old_e2_attempt_unassessed | FileNotFoundError (WinError 206; path length 252)
FAILED tests/optim/test_scenario_run.py::test_real_observer_through_phase_one_f1_native_inventory_w9_and_f2 | FileNotFoundError (WinError 3; path length 518)
FAILED tests/optim/test_scenario_run.py::test_dispatcher_reconstructs_full_study_binding_from_signed_tray_control | FileNotFoundError (WinError 3; path length 276)
FAILED tests/optim/test_scenario_run.py::test_full_study_register_dispatches_only_the_free_condenser_comparison | FileNotFoundError (WinError 3; path length 498)
ERROR tests/optim/test_capex_gap_reporting.py::test_w9_and_first_f2_refuse_c0_reassignment_after_a_proven_scope[same-bytes-another-path] | FileNotFoundError (WinError 3; path length 266)
ERROR tests/optim/test_capex_gap_reporting.py::test_w9_and_first_f2_refuse_c0_reassignment_after_a_proven_scope[different-bytes-and-path] | FileNotFoundError (WinError 3; path length 266)
ERROR tests/optim/test_capex_gap_reporting.py::test_first_f2_and_w9_read_relocated_w9_register_under_its_original_identity[all] | FileNotFoundError (WinError 3; path length 266)
ERROR tests/optim/test_capex_gap_reporting.py::test_first_f2_and_w9_read_relocated_w9_register_under_its_original_identity[digest] | FileNotFoundError (WinError 3; path length 266)
ERROR tests/optim/test_capex_gap_reporting.py::test_first_f2_and_w9_read_relocated_w9_register_under_its_original_identity[neither] | FileNotFoundError (WinError 3; path length 266)
ERROR tests/optim/test_capex_gap_reporting.py::test_unrelated_w9_scope_does_not_supply_register_evidence | FileNotFoundError (WinError 3; path length 266)
```

- The skipped tests (29.1, item 4; 31.1, item 7), as pytest 9.2.0 prints them with `-rs --no-fold-skipped`: one line per test, its full name, then ` - ` and its reason, which pytest begins with `Skipped: `.

```text
SKIPPED tests/optim/test_full_study_store_regression_receipt.py::test_historical_science_is_preserved_and_the_one_use_account_stays_ineligible - Skipped: archived first-E1 receipt is absent from this checkout
SKIPPED tests/optim/test_nominal_report.py::test_local_renderer_brushes_linked_subjects_and_resets - Skipped: the optional Node CLI is needed to exercise the client-side brushes
SKIPPED tests/optim/test_nominal_report.py::test_reactor_shell_pair_survives_missing_plant_capex_and_no_front[qualified_staging] - Skipped: additional integration case requires the locally staged qualification register
SKIPPED tests/optim/test_screening_engine.py::test_the_chain_engine_equals_the_bench_engine_on_the_stored_bench_point - Skipped: the stored bench point (row S1 and run 6's base folder) is not on this machine
SKIPPED tests/optim/test_spec_loop_command.py::test_agents_on_without_the_harness_is_refused_before_any_stage - Skipped: B-S2's harness is on this tree (an integrated tree): the refusal it tests cannot happen here (amendment 12, 12.3, B-S1, item 7)
SKIPPED tests/paper/test_pack_run.py::test_a_link_inside_the_folder_is_refused - Skipped: this machine does not let the test make a symbolic link
```

### d9b1d79 (with `-rfEs --no-fold-skipped --tb=line`): 10354 passed, 123 failed, 6 skipped, 6 errors

- Commit: d9b1d79b52b04bb07a8c6f2ef89bb1bf46efebed, the head of `sprint/int-gen-1` at the look of 20:04 UTC on 3 Dec (at 19:59 it was still b8e6c0f) and still at 20:48 UTC: the build of Thu 20:00 (42.2, item 4; 49.1), made at 20:00:44 UTC. It is nine merges, committed 20:00:39 to 20:00:44 UTC, of `sprint/dec7` at f905eaf and of `sprint/a-s1-launcher` at cc82b3c, `sprint/a-s2-screening-capex` at ac31d29, `sprint/a-s3-correction` at e960cee, `sprint/b-s1-spec-loop` at 07949b8, `sprint/b-s2-agents` at cc5203b, `sprint/c-r-rehearsal` at 553a5cd, `sprint/r-s1-steps` at 3e62d0c and `sprint/custodian-cs4-sheet` at a77cb76; their messages say the suites of this build run on machine C. It holds b8e6c0f, this runner's last result (`git merge-base --is-ancestor`), with 56 commits since then that are not merges. 28 files differ from b8e6c0f, and every one lies under `docs/optimization/sprint/progress/` or `docs/optimization/sprint/briefs/`, or is `docs/optimization/sprint/PARTS.md`; no file under `sketch2sim`, `tools` or `tests` differs (`git diff --name-only b8e6c0f d9b1d79`). pytest used its default temp folder, `C:\Users\JSP\AppData\Local\Temp\pytest-of-JSP\pytest-164` as the messages show. `git status` of the run folder: detached at that commit and clean, before and after the run.
- Flags: `-rfEs --no-fold-skipped --tb=line`, without `--basetemp`.
- Read before the run (fetch at 20:04 UTC): `sprint/dec7` at 0afa794, with amendment 49 (20:01), which does not tell the suite runner to stop: "Machine C's entry on d9b1d79 is this build's suite entry" (49.1, item 4). At the fetch after the run (20:48 UTC), `sprint/dec7` was at 529cdbc.
- C-R's marker `logs\notes_C\HYSYS_IN_USE_C-R.md`: absent at 20:04 UTC. No Python process was running on machine C when the run started (process list, read at 20:04:40 UTC).
- `tools\bench\cs4_settings\optim_settings.xlsx`: it exists in the run folder, and git tracks it at this commit (checked at 20:04 UTC).
- Start: 2026-12-03 20:04:56 UTC. End: 2026-12-03 20:48:16 UTC. Both read from the clock by the command line.
- pytest's last line: `123 failed, 10354 passed, 6 skipped, 257 warnings, 6 errors in 2594.87s (0:43:14)`. Exit code 1. Tests counted: 10489, against 10489 in b8e6c0f: the same number; failed, skipped and errors are the same too. The run shows no xfailed, xpassed or deselected test.
- Against the last result, b8e6c0f (the gate build of NG1, 48.1; the build before):
  - New failures: none.
  - New errors: none.
  - Gone: none.
  - Changed: none. The 129 are the same tests as in b8e6c0f, with the same status and exception class. One `AssertionError` text differs from b8e6c0f only in the address of an object, which changes from run to run: Q9.
  - So no test fails or errs here that did not fail or err on b8e6c0f.
- Against 458b060's entry and the two tests of 31.1, item 4 (24.5, item 6; 31.1, item 4). This is this runner's comparison of the lists; it judges nothing and reads no `PARTS.md`.
  - Failed or erring here and not in 458b060's entry: 2 failed tests, the two that 31.1, item 4, names; no error. How each ends: `tests/optim/test_scenario_evidence.py::test_scoped_tray_receipt_replays_the_verified_e1_configuration[C0-0.2]`: `FileNotFoundError: [Errno 2] No such file or directory`, raised at `tempfile.py:255` of Python 3.13; the path it names is 260 characters long and lies under pytest's temp folder, `C:\Users\JSP\AppData\Local\Temp\pytest-of-JSP\pytest-164\`. `[C0-0.3]`: the same error, raised at the same place; its path is 260 characters long, under the same temp folder.
  - In 458b060's entry and neither failed nor erring here: 2, the same two as on efd0b15 to b8e6c0f: `tests/optim/test_agents_basis.py::test_until_the_fold_is_built_each_return_found_stops_by_d0s_name` and `tests/optim/test_run_search.py::test_a_flat_plain_base_end_to_end_through_f1_and_f2[True]`.
- Skipped: 6, the same 6 tests as on b8e6c0f, 2ee713c and 8503fe8, with the same reasons. Their list follows the list of failed and erring tests, at the end of this entry.
- Test files: No file under `tests` differs from b8e6c0f (`git diff --name-only b8e6c0f d9b1d79 -- tests/` prints nothing). This runner ran no file alone.
- Where they are. All 129 failed and erring tests (123 failed, 6 errors) are in `tests\optim`; none is in `tests\paper`. Of the 6 skipped, 5 are in `tests\optim` and 1 in `tests\paper`.

| File | b8e6c0f: failed | b8e6c0f: errors | d9b1d79: failed | d9b1d79: errors |
|---|---|---|---|---|
| tests/optim/test_capex_gap_reporting.py | 5 | 6 | 5 | 6 |
| tests/optim/test_m2_deferred_run3.py | 3 |  | 3 |  |
| tests/optim/test_m2_first_e1_attempt3.py | 1 |  | 1 |  |
| tests/optim/test_m2_first_e1_attestation.py | 5 |  | 5 |  |
| tests/optim/test_m2_first_e1_driver.py | 7 |  | 7 |  |
| tests/optim/test_m2_run6_evidence.py | 8 |  | 8 |  |
| tests/optim/test_nominal_report.py | 37 |  | 37 |  |
| tests/optim/test_pareto_run.py | 17 |  | 17 |  |
| tests/optim/test_scenario_evidence.py | 10 |  | 10 |  |
| tests/optim/test_scenario_run.py | 30 |  | 30 |  |
| Total | 123 | 6 | 123 | 6 |

- The exception at the end: `FileNotFoundError` 102 (96 failed, 6 errors); `AssertionError` 15; `sketch2sim.optim.m2_invocation.MissingSource` 12. The `FileNotFoundError` codes:
  - WinError 3: 94 (the paths named are 266 to 570 characters long; one message names no path);
  - Errno 2: 6 (four paths of 260 characters, two of 262);
  - WinError 206: 2 (252 characters).
- 105 of the 129 end in a `FileNotFoundError` or in an `AssertionError` that quotes WinError 3: the same 105 tests as on b8e6c0f, 2ee713c, 8503fe8, 9c49c86, 3fc8dc1, 11c0149 and 325d136. 104 of them name a path of 252 to 570 characters; one names no path (`tests/optim/test_m2_run6_evidence.py::test_verified_host_declarations_do_not_import_historical_science_into_m2`, WinError 3 at `sketch2sim\optim\m2_invocation.py:76`).
- The `AssertionError` texts. They are numbered within this entry, cut at the first 200 characters and taken from the E lines of the final exception; `\n` stands for a line break.

```text
Q1 (4: 1 failed at tests\optim\test_m2_first_e1_attestation.py:451, 1 failed at tests\optim\test_m2_first_e1_attestation.py:610, 1 failed at tests\optim\test_m2_first_e1_attestation.py:633, 1 failed at tests\optim\test_m2_first_e1_attestation.py:696): AssertionError: first-e1: Run 6 historical acceptance is retained; unqualified M2 planning source: sketch2sim/optim/completion_exec.py
Q2 (3: 3 failed at tests\optim\test_m2_deferred_run3.py:231): AssertionError: Traceback (most recent call last):\n  File "C:\work\wt_c_suites_run\tests\optim\test_m2_deferred_run3.py", line 15, in <module>\n    import pytest\nModuleNotFoundError: No module named
Q3 (2: 1 failed at tests\optim\test_m2_run6_evidence.py:678, 1 failed at tests\optim\test_m2_run6_evidence.py:694): AssertionError: Regex pattern did not match.\nExpected regex: 'unqualified M2 planning source: sketch2sim/optim/spec_manifest.py'\nActual message: 'Run 6 historical acceptance is retained; unqualified
Q4 (1: 1 failed at tests\optim\test_m2_first_e1_attestation.py:549): AssertionError: assert 'fresh paid evaluation on an empty ledger' in 'first-e1: Run 6 historical acceptance is retained; unqualified M2 planning source: sketch2sim/optim/completion_exec.py\n'\n+  wher
Q5 (1: 1 failed at tests\optim\test_m2_run4_evidence.py:1061): AssertionError: assert 'D15 accepted-base identity' in 'first-e1: Run 6 historical acceptance is retained; unqualified M2 planning source: sketch2sim/optim/completion_exec.py\n'\n+  where 'first-e1: R
Q6 (1: 1 failed at tests\optim\test_scenario_run.py:402): AssertionError: Regex pattern did not match.\nExpected regex: 'fixture interruption'\nActual message: "[WinError 3] 系统找不到指定的路径。: 'C:\\\\Users\\\\JSP\\\\AppData\\\\Local\\\\Temp\\\\pytest-of-JSP\\\\pyt
Q7 (1: 1 failed at tests\optim\test_scenario_run.py:724): AssertionError: Regex pattern did not match.\nExpected regex: 'did not return'\nActual message: "[WinError 3] 系统找不到指定的路径。: 'C:\\\\Users\\\\JSP\\\\AppData\\\\Local\\\\Temp\\\\pytest-of-JSP\\\\pytest-16
Q8 (1: 1 failed at tests\optim\test_scenario_run.py:829): AssertionError: Regex pattern did not match.\nExpected regex: 'completion time'\nActual message: "[WinError 3] 系统找不到指定的路径。: 'C:\\\\Users\\\\JSP\\\\AppData\\\\Local\\\\Temp\\\\pytest-of-JSP\\\\pytest-1
Q9 (1: 1 failed at tests\optim\test_scenario_run.py:867): assert False\n+  where False = wait(timeout=15)\n+    where wait = <threading.Event at 0x2d9e4cca210: unset>.wait
```

- Every failed test and every error, by its full name, with its exception and the quote of an `AssertionError`. "new" marks a test that did not fail or err in b8e6c0f; no line here has it. "not in 458b060's entry" marks a test that 458b060's entry does not hold, with the amendment that names it.

```text
FAILED tests/optim/test_capex_gap_reporting.py::test_f2_and_w9_identify_the_same_search_register_and_replay_it | FileNotFoundError (WinError 3; path length 486)
FAILED tests/optim/test_capex_gap_reporting.py::test_later_gap_in_an_unpinned_run_root_cannot_establish_search_evidence | FileNotFoundError (WinError 3; path length 518)
FAILED tests/optim/test_capex_gap_reporting.py::test_legacy_no_gap_still_reports_and_refuses_a_later_addition | FileNotFoundError (WinError 3; path length 486)
FAILED tests/optim/test_capex_gap_reporting.py::test_legacy_w9_replays_a_sealed_assessment_after_a_later_gap | FileNotFoundError (WinError 3; path length 266)
FAILED tests/optim/test_capex_gap_reporting.py::test_a_gap_present_at_the_original_search_survives_w9_only_recovery | FileNotFoundError (WinError 3; path length 266)
FAILED tests/optim/test_m2_deferred_run3.py::test_fresh_process_import_boundary[first-e1] | AssertionError [Q2]
FAILED tests/optim/test_m2_deferred_run3.py::test_fresh_process_import_boundary[verify-first] | AssertionError [Q2]
FAILED tests/optim/test_m2_deferred_run3.py::test_fresh_process_import_boundary[producer-first] | AssertionError [Q2]
FAILED tests/optim/test_m2_first_e1_attempt3.py::test_third_science_and_m2_spend_the_same_c0_point_only_once | sketch2sim.optim.m2_invocation.MissingSource
FAILED tests/optim/test_m2_first_e1_attestation.py::test_public_one_paid_first_only_and_cross_study_import_and_repeat_refused | AssertionError [Q1]
FAILED tests/optim/test_m2_first_e1_attestation.py::test_ledger_inserted_after_preflight_is_rejected_under_its_lease | AssertionError [Q4]
FAILED tests/optim/test_m2_first_e1_attestation.py::test_unrelated_input_name_preserves_ordinary_run6_public_evaluation | AssertionError [Q1]
FAILED tests/optim/test_m2_first_e1_attestation.py::test_paid_comparison_uses_freshly_audited_readings | AssertionError [Q1]
FAILED tests/optim/test_m2_first_e1_attestation.py::test_ordinary_c0_writer_cannot_enter_during_paid_evaluation_or_terminal_accounting | AssertionError [Q1]
FAILED tests/optim/test_m2_first_e1_driver.py::test_first_e1_public_owner_pays_once_and_separate_terminal_can_only_read | sketch2sim.optim.m2_invocation.MissingSource
FAILED tests/optim/test_m2_first_e1_driver.py::test_stale_or_foreign_context_and_tampered_producer_do_not_reach_a_session | sketch2sim.optim.m2_invocation.MissingSource
FAILED tests/optim/test_m2_first_e1_driver.py::test_fixed_structure_refusal_keeps_no_paid_call | sketch2sim.optim.m2_invocation.MissingSource
FAILED tests/optim/test_m2_first_e1_driver.py::test_recovery_cap_evidence_identifies_the_observed_reset_event | sketch2sim.optim.m2_invocation.MissingSource
FAILED tests/optim/test_m2_first_e1_driver.py::test_session_must_be_the_registered_object_before_open_or_spend | sketch2sim.optim.m2_invocation.MissingSource
FAILED tests/optim/test_m2_first_e1_driver.py::test_similar_material_objects_cannot_replace_the_single_authorized_grant | sketch2sim.optim.m2_invocation.MissingSource
FAILED tests/optim/test_m2_first_e1_driver.py::test_measured_heater_duty_difference_preserves_the_negative_paid_row | sketch2sim.optim.m2_invocation.MissingSource
FAILED tests/optim/test_m2_run6_evidence.py::test_only_producer_base_and_registered_inputs_can_supply_the_study | sketch2sim.optim.m2_invocation.MissingSource
FAILED tests/optim/test_m2_run6_evidence.py::test_two_public_standin_purposes_preserve_d15_and_paid_accounting | AssertionError [Q5]
FAILED tests/optim/test_m2_run6_evidence.py::test_verified_host_declarations_do_not_import_historical_science_into_m2 | FileNotFoundError (WinError 3)
FAILED tests/optim/test_m2_run6_evidence.py::test_historical_verdict_is_independent_of_downstream_plan_compatibility | sketch2sim.optim.m2_invocation.MissingSource
FAILED tests/optim/test_m2_run6_evidence.py::test_exact_run6_planner_editions[old-catalogue-old-capex-first_e1] | sketch2sim.optim.m2_invocation.MissingSource
FAILED tests/optim/test_m2_run6_evidence.py::test_exact_run6_planner_editions[study-catalogue-study-capex-first_e1] | sketch2sim.optim.m2_invocation.MissingSource
FAILED tests/optim/test_m2_run6_evidence.py::test_changed_run6_planner_source_prevents_reconstruction[e1_wrong_source] | AssertionError [Q3]
FAILED tests/optim/test_m2_run6_evidence.py::test_a_later_unqualified_source_keeps_its_historical_verdict | AssertionError [Q3]
FAILED tests/optim/test_nominal_report.py::test_f1_to_f2_finished_report_with_measured_pairs[0] | FileNotFoundError (WinError 3; path length 486)
FAILED tests/optim/test_nominal_report.py::test_f1_to_f2_finished_report_with_measured_pairs[1] | FileNotFoundError (WinError 3; path length 486)
FAILED tests/optim/test_nominal_report.py::test_f1_to_f2_finished_report_with_measured_pairs[2] | FileNotFoundError (WinError 3; path length 486)
FAILED tests/optim/test_nominal_report.py::test_pre_phase_one_no_reference | FileNotFoundError (WinError 3; path length 486)
FAILED tests/optim/test_nominal_report.py::test_stale_f1_delivery_or_changed_ledger_cannot_replace_report | FileNotFoundError (WinError 3; path length 486)
FAILED tests/optim/test_nominal_report.py::test_report_only_finance_rerender_costs_no_solve_or_change_to_f1 | FileNotFoundError (WinError 3; path length 486)
FAILED tests/optim/test_nominal_report.py::test_foreign_cold_metrics_cannot_be_rendered_with_true_index | FileNotFoundError (WinError 3; path length 486)
FAILED tests/optim/test_nominal_report.py::test_w9_matrix_is_content_addressed_and_weight_rerender_preserves_it | FileNotFoundError (WinError 3; path length 486)
FAILED tests/optim/test_nominal_report.py::test_aggregate_only_historical_report_uses_f1_producing_identity | FileNotFoundError (WinError 3; path length 486)
FAILED tests/optim/test_nominal_report.py::test_reopened_terminal_with_no_new_rows_cannot_publish_a_finished_report | FileNotFoundError (WinError 3; path length 486)
FAILED tests/optim/test_nominal_report.py::test_external_candidate_attempt_and_selection_retrievable_from_published_receipt | FileNotFoundError (WinError 206; path length 252)
FAILED tests/optim/test_nominal_report.py::test_unknown_verified_emission_breakdown_remains_unknown_in_published_report | FileNotFoundError (WinError 3; path length 486)
FAILED tests/optim/test_nominal_report.py::test_unresolved_fronts_retain_the_actual_e3_pair_evidence[insufficient_calibration] | FileNotFoundError (WinError 3; path length 486)
FAILED tests/optim/test_nominal_report.py::test_unresolved_fronts_retain_the_actual_e3_pair_evidence[estimator_sensitive] | FileNotFoundError (WinError 3; path length 486)
FAILED tests/optim/test_nominal_report.py::test_unresolved_fronts_retain_the_actual_e3_pair_evidence[incomplete_evidence] | FileNotFoundError (WinError 3; path length 486)
FAILED tests/optim/test_nominal_report.py::test_report_status_distinguishes_an_old_intact_bundle_from_new_front_and_retry | FileNotFoundError (WinError 3; path length 486)
FAILED tests/optim/test_nominal_report.py::test_bound_prior_sources_survive_a_later_base_and_reject_unrelated_current_inputs | FileNotFoundError (WinError 3; path length 486)
FAILED tests/optim/test_nominal_report.py::test_direct_historical_source_bytes_require_independent_producing_pins | FileNotFoundError (WinError 3; path length 486)
FAILED tests/optim/test_nominal_report.py::test_rendered_native_conventions_from_a_real_f1_front_and_stored_w9_attempts[-2.5-True] | FileNotFoundError (Errno 2; path length 260)
FAILED tests/optim/test_nominal_report.py::test_rendered_native_conventions_from_a_real_f1_front_and_stored_w9_attempts[200.0-False] | FileNotFoundError (Errno 2; path length 260)
FAILED tests/optim/test_nominal_report.py::test_recheck_only_relevant_c0_claims_at_the_report_commit[producer_base_key] | FileNotFoundError (WinError 3; path length 486)
FAILED tests/optim/test_nominal_report.py::test_recheck_only_relevant_c0_claims_at_the_report_commit[selected_snapshot] | FileNotFoundError (WinError 3; path length 486)
FAILED tests/optim/test_nominal_report.py::test_recheck_only_relevant_c0_claims_at_the_report_commit[unrelated_invocation] | FileNotFoundError (WinError 3; path length 486)
FAILED tests/optim/test_nominal_report.py::test_c0_can_replace_its_manifest_while_f2_reads_the_open_generation | FileNotFoundError (WinError 3; path length 486)
FAILED tests/optim/test_nominal_report.py::test_archived_legacy_sources_remain_available_on_a_frozen_weight_only_presentation | FileNotFoundError (WinError 3; path length 486)
FAILED tests/optim/test_nominal_report.py::test_report_status_rechecks_original_case_with_intact_delivered_copies[replaced] | FileNotFoundError (WinError 3; path length 486)
FAILED tests/optim/test_nominal_report.py::test_report_status_rechecks_original_case_with_intact_delivered_copies[missing] | FileNotFoundError (WinError 3; path length 486)
FAILED tests/optim/test_nominal_report.py::test_report_status_rechecks_original_case_with_intact_delivered_copies[earlier_receipt] | FileNotFoundError (WinError 3; path length 486)
FAILED tests/optim/test_nominal_report.py::test_actual_report_names_weight_convention_and_arithmetic_coverage | FileNotFoundError (WinError 3; path length 486)
FAILED tests/optim/test_nominal_report.py::test_regular_report_lists_every_linear_only_subject_and_affected_objective | FileNotFoundError (WinError 3; path length 486)
FAILED tests/optim/test_nominal_report.py::test_cold_negative_slack_keeps_its_sign_and_units_at_zero_official_width | FileNotFoundError (WinError 3; path length 486)
FAILED tests/optim/test_nominal_report.py::test_report_and_basis_show_the_estimate_bound_to_the_stored_study | FileNotFoundError (WinError 3; path length 486)
FAILED tests/optim/test_nominal_report.py::test_reactor_shell_pair_survives_missing_plant_capex_and_no_front[representative] | FileNotFoundError (WinError 3; path length 500)
FAILED tests/optim/test_nominal_report.py::test_reactor_shell_pair_survives_missing_plant_capex_and_no_front[historical] | FileNotFoundError (WinError 3; path length 500)
FAILED tests/optim/test_nominal_report.py::test_reactor_shell_pair_survives_missing_plant_capex_and_no_front[gap_source] | FileNotFoundError (WinError 3; path length 500)
FAILED tests/optim/test_nominal_report.py::test_reactor_shell_pair_survives_missing_plant_capex_and_no_front[wrong_ratio] | FileNotFoundError (WinError 3; path length 500)
FAILED tests/optim/test_nominal_report.py::test_reactor_shell_pair_survives_missing_plant_capex_and_no_front[hydraulic_source] | FileNotFoundError (WinError 3; path length 500)
FAILED tests/optim/test_pareto_run.py::test_finish_and_repeat_stopped_e3[0] | FileNotFoundError (WinError 3; path length 496)
FAILED tests/optim/test_pareto_run.py::test_finish_and_repeat_stopped_e3[1] | FileNotFoundError (WinError 3; path length 496)
FAILED tests/optim/test_pareto_run.py::test_finish_and_repeat_stopped_e3[2] | FileNotFoundError (WinError 3; path length 496)
FAILED tests/optim/test_pareto_run.py::test_cli_reports_the_estimate_used_by_f2[None] | FileNotFoundError (WinError 3; path length 496)
FAILED tests/optim/test_pareto_run.py::test_cli_reports_the_estimate_used_by_f2[verified] | FileNotFoundError (WinError 3; path length 496)
FAILED tests/optim/test_pareto_run.py::test_cli_reports_the_estimate_used_by_f2[research] | FileNotFoundError (WinError 3; path length 496)
FAILED tests/optim/test_pareto_run.py::test_early_budget_and_reopened_search_are_distinct | FileNotFoundError (WinError 3; path length 496)
FAILED tests/optim/test_pareto_run.py::test_weight_only_cli_uses_named_c0_snapshot_for_legacy_record | FileNotFoundError (WinError 3; path length 496)
FAILED tests/optim/test_pareto_run.py::test_missing_f2_source_retains_verified_f1_and_retries | FileNotFoundError (WinError 3; path length 496)
FAILED tests/optim/test_pareto_run.py::test_reads_d12_edits_from_the_producing_base_only | FileNotFoundError (WinError 3; path length 496)
FAILED tests/optim/test_pareto_run.py::test_interrupted_f2_report_can_be_retried_from_the_same_costed_ledger | FileNotFoundError (WinError 3; path length 496)
FAILED tests/optim/test_pareto_run.py::test_concurrent_c0_registration_and_paid_completion_survive | FileNotFoundError (WinError 3; path length 496)
FAILED tests/optim/test_pareto_run.py::test_newer_root_basis_cannot_replace_historical_case[True-True] | FileNotFoundError (WinError 3; path length 496)
FAILED tests/optim/test_pareto_run.py::test_interrupted_weight_rerender_identifies_old_report_and_realigns | FileNotFoundError (WinError 3; path length 496)
FAILED tests/optim/test_pareto_run.py::test_first_historical_report_uses_checked_m2_source_paths | FileNotFoundError (WinError 3; path length 496)
FAILED tests/optim/test_pareto_run.py::test_old_report_keeps_its_front_identity_when_source_archive_is_unavailable | FileNotFoundError (WinError 3; path length 496)
FAILED tests/optim/test_pareto_run.py::test_d12_stage_count_uses_the_declared_typed_column_member | FileNotFoundError (WinError 3; path length 496)
FAILED tests/optim/test_scenario_evidence.py::test_receipt_pins_matrix_and_reloads_without_new_assessment | FileNotFoundError (WinError 3; path length 546)
FAILED tests/optim/test_scenario_evidence.py::test_distinct_source_and_target_receipt_survives_replacement | FileNotFoundError (WinError 3; path length 566)
FAILED tests/optim/test_scenario_evidence.py::test_all_three_tolerances_change_observed_feasibility_and_report_choices | FileNotFoundError (WinError 3; path length 564)
FAILED tests/optim/test_scenario_evidence.py::test_previous_native_receipt_is_retrievable_without_inheriting_old_acceptance | FileNotFoundError (WinError 3; path length 566)
FAILED tests/optim/test_scenario_evidence.py::test_qualified_study_keeps_its_original_bytes_through_portable_w9_receipt | FileNotFoundError (WinError 3; path length 570)
FAILED tests/optim/test_scenario_evidence.py::test_scoped_tray_receipt_replays_the_verified_e1_configuration[C0-0.2] | FileNotFoundError (Errno 2; path length 260) | not in 458b060's entry; named in 31.1, item 4
FAILED tests/optim/test_scenario_evidence.py::test_scoped_tray_receipt_replays_the_verified_e1_configuration[C0-0.3] | FileNotFoundError (Errno 2; path length 260) | not in 458b060's entry; named in 31.1, item 4
FAILED tests/optim/test_scenario_evidence.py::test_genuine_lost_cold_save_reports_only_its_ledger_subtotal_through_f2 | FileNotFoundError (WinError 3; path length 518)
FAILED tests/optim/test_scenario_evidence.py::test_received_legacy_time_binds_original_pre_run_code_and_ledger[567b0d5feb8dc8adca0cbb40ed920888e5f6ad1a663f281afb2d5a375b7ae637-0.4-e1_candidate-True] | FileNotFoundError (Errno 2; path length 262)
FAILED tests/optim/test_scenario_evidence.py::test_received_legacy_time_binds_original_pre_run_code_and_ledger[d9b81af864a84f755e9ea381429b651daef2faf0b21241f0310b3c1b2eb75cf9-0.4-e1_candidate-True] | FileNotFoundError (Errno 2; path length 262)
FAILED tests/optim/test_scenario_run.py::test_recost_from_reported_case_then_reuse_without_another_calculation | FileNotFoundError (WinError 3; path length 266)
FAILED tests/optim/test_scenario_run.py::test_unfunded_e2_is_deferred_without_new_attempt_or_solve[absent] | FileNotFoundError (WinError 3; path length 266)
FAILED tests/optim/test_scenario_run.py::test_unfunded_e2_is_deferred_without_new_attempt_or_solve[reserved] | FileNotFoundError (WinError 3; path length 266)
FAILED tests/optim/test_scenario_run.py::test_unfunded_e2_is_deferred_without_new_attempt_or_solve[wrong_readiness] | FileNotFoundError (WinError 3; path length 266)
FAILED tests/optim/test_scenario_run.py::test_unfunded_e2_is_deferred_without_new_attempt_or_solve[stop] | FileNotFoundError (WinError 3; path length 266)
FAILED tests/optim/test_scenario_run.py::test_altered_or_wrong_case_packet_cannot_supply_a_stage_result | FileNotFoundError (WinError 3; path length 498)
FAILED tests/optim/test_scenario_run.py::test_normal_native_import_and_persistent_consumer_without_a_native_allowance | FileNotFoundError (WinError 3; path length 266)
FAILED tests/optim/test_scenario_run.py::test_conflicting_attempt_and_foreign_or_unknown_request_preserve_history | FileNotFoundError (WinError 3; path length 266)
FAILED tests/optim/test_scenario_run.py::test_all_missing_stage_data_are_visible_and_changed_generation_refuses | FileNotFoundError (WinError 3; path length 498)
FAILED tests/optim/test_scenario_run.py::test_old_front_refuses_a_newly_installed_presentation | FileNotFoundError (WinError 3; path length 266)
FAILED tests/optim/test_scenario_run.py::test_recover_interrupted_import_and_keep_first_observation | AssertionError [Q6]
FAILED tests/optim/test_scenario_run.py::test_elapsed_work_can_spend_the_reserved_interval_before_recost | FileNotFoundError (WinError 3; path length 266)
FAILED tests/optim/test_scenario_run.py::test_subject_from_other_case_and_substituted_economics_are_not_reused | FileNotFoundError (WinError 3; path length 266)
FAILED tests/optim/test_scenario_run.py::test_time_release_covers_all_unassessed_tied_candidates | FileNotFoundError (WinError 3; path length 266)
FAILED tests/optim/test_scenario_run.py::test_busy_source_and_replaced_relevant_register_cannot_publish | FileNotFoundError (WinError 3; path length 266)
FAILED tests/optim/test_scenario_run.py::test_empty_verified_cohort_costs_nothing | FileNotFoundError (WinError 3; path length 498)
FAILED tests/optim/test_scenario_run.py::test_an_authenticated_read_of_the_wrong_stage_count_cannot_be_admitted | FileNotFoundError (WinError 3; path length 266)
FAILED tests/optim/test_scenario_run.py::test_matching_numerics_cannot_admit_a_substituted_first_economic_plan | FileNotFoundError (WinError 3; path length 266)
FAILED tests/optim/test_scenario_run.py::test_scoped_e2_reuse_needs_no_design_basis_or_second_assessment | FileNotFoundError (WinError 3; path length 266)
FAILED tests/optim/test_scenario_run.py::test_unproved_historical_register_keeps_a_missing_source_record | FileNotFoundError (WinError 3; path length 498)
FAILED tests/optim/test_scenario_run.py::test_native_packet_cannot_become_two_measurements_and_distinct_run_is_retained | FileNotFoundError (WinError 3; path length 266)
FAILED tests/optim/test_scenario_run.py::test_interrupted_e2_has_item_time_and_only_unfinished_cost_on_retry | AssertionError [Q7]
FAILED tests/optim/test_scenario_run.py::test_pinned_packet_restoration_and_private_snapshot_survive_external_disappearance | FileNotFoundError (WinError 3; path length 266)
FAILED tests/optim/test_scenario_run.py::test_last_physical_recheck_preserves_sealed_attempt_after_replacement | FileNotFoundError (WinError 3; path length 266)
FAILED tests/optim/test_scenario_run.py::test_sealed_e2_with_interrupted_timing_keeps_its_charge_and_unknown_duration | AssertionError [Q8]
FAILED tests/optim/test_scenario_run.py::test_overlapping_native_import_retries_one_measured_source | AssertionError [Q9]
FAILED tests/optim/test_scenario_run.py::test_f2_and_offline_reuse_keep_an_unproven_old_e2_attempt_unassessed | FileNotFoundError (WinError 206; path length 252)
FAILED tests/optim/test_scenario_run.py::test_real_observer_through_phase_one_f1_native_inventory_w9_and_f2 | FileNotFoundError (WinError 3; path length 518)
FAILED tests/optim/test_scenario_run.py::test_dispatcher_reconstructs_full_study_binding_from_signed_tray_control | FileNotFoundError (WinError 3; path length 276)
FAILED tests/optim/test_scenario_run.py::test_full_study_register_dispatches_only_the_free_condenser_comparison | FileNotFoundError (WinError 3; path length 498)
ERROR tests/optim/test_capex_gap_reporting.py::test_w9_and_first_f2_refuse_c0_reassignment_after_a_proven_scope[same-bytes-another-path] | FileNotFoundError (WinError 3; path length 266)
ERROR tests/optim/test_capex_gap_reporting.py::test_w9_and_first_f2_refuse_c0_reassignment_after_a_proven_scope[different-bytes-and-path] | FileNotFoundError (WinError 3; path length 266)
ERROR tests/optim/test_capex_gap_reporting.py::test_first_f2_and_w9_read_relocated_w9_register_under_its_original_identity[all] | FileNotFoundError (WinError 3; path length 266)
ERROR tests/optim/test_capex_gap_reporting.py::test_first_f2_and_w9_read_relocated_w9_register_under_its_original_identity[digest] | FileNotFoundError (WinError 3; path length 266)
ERROR tests/optim/test_capex_gap_reporting.py::test_first_f2_and_w9_read_relocated_w9_register_under_its_original_identity[neither] | FileNotFoundError (WinError 3; path length 266)
ERROR tests/optim/test_capex_gap_reporting.py::test_unrelated_w9_scope_does_not_supply_register_evidence | FileNotFoundError (WinError 3; path length 266)
```

- The skipped tests (29.1, item 4; 31.1, item 7), as pytest 9.2.0 prints them with `-rs --no-fold-skipped`: one line per test, its full name, then ` - ` and its reason, which pytest begins with `Skipped: `.

```text
SKIPPED tests/optim/test_full_study_store_regression_receipt.py::test_historical_science_is_preserved_and_the_one_use_account_stays_ineligible - Skipped: archived first-E1 receipt is absent from this checkout
SKIPPED tests/optim/test_nominal_report.py::test_local_renderer_brushes_linked_subjects_and_resets - Skipped: the optional Node CLI is needed to exercise the client-side brushes
SKIPPED tests/optim/test_nominal_report.py::test_reactor_shell_pair_survives_missing_plant_capex_and_no_front[qualified_staging] - Skipped: additional integration case requires the locally staged qualification register
SKIPPED tests/optim/test_screening_engine.py::test_the_chain_engine_equals_the_bench_engine_on_the_stored_bench_point - Skipped: the stored bench point (row S1 and run 6's base folder) is not on this machine
SKIPPED tests/optim/test_spec_loop_command.py::test_agents_on_without_the_harness_is_refused_before_any_stage - Skipped: B-S2's harness is on this tree (an integrated tree): the refusal it tests cannot happen here (amendment 12, 12.3, B-S1, item 7)
SKIPPED tests/paper/test_pack_run.py::test_a_link_inside_the_folder_is_refused - Skipped: this machine does not let the test make a symbolic link
```

### b8e6c0f (with `-rfEs --no-fold-skipped --tb=line`): 10354 passed, 123 failed, 6 skipped, 6 errors

- Commit: b8e6c0feeb7dd26c1dfb490e012e8d1cf73b8fe9, the head of `sprint/int-gen-1` at the look of 18:15 UTC on 3 Dec (at 18:10 it was still 2ee713c) and still at 18:59 UTC: the gate build of about 18:10 (42.2, item 4; 45.3, item 2), made at 18:10:10 UTC. It is eight merges, committed 18:10:05 to 18:10:10 UTC, of `sprint/dec7` at 2693a89 and of `sprint/a-s1-launcher` at 2bd8955, `sprint/a-s3-correction` at 4361344, `sprint/b-s1-spec-loop` at de47bf0, `sprint/b-s2-agents` at c53817b, `sprint/c-r-rehearsal` at 29f7155, `sprint/r-s1-steps` at d3e8ccd and `sprint/custodian-cs4-sheet` at f1d7794; their messages say the suites of this build run on machine C. It holds 2ee713c, this runner's last result (`git merge-base --is-ancestor`), with 36 commits since then that are not merges. No file under `sketch2sim` or `tools` differs from 2ee713c. pytest used its default temp folder, `C:\Users\JSP\AppData\Local\Temp\pytest-of-JSP\pytest-163` as the messages show. `git status` of the run folder: detached at that commit and clean, before and after the run.
- Flags: `-rfEs --no-fold-skipped --tb=line`, without `--basetemp`.
- Read before the run (fetch at 18:15 UTC): `sprint/dec7` at 0041fd9, with amendment 47 (18:12), which does not tell the suite runner to stop and names no gate build ("The word comes with the next amendment"); the round takes the head of `sprint/int-gen-1` as the page says. At the fetch after the run (18:59 UTC), `sprint/dec7` was at 0041fd9.
- C-R's marker `logs\notes_C\HYSYS_IN_USE_C-R.md`: absent at 18:15 UTC. No Python process was running on machine C when the run started (process list, read at 18:15:33 UTC).
- `tools\bench\cs4_settings\optim_settings.xlsx`: it exists in the run folder, and git tracks it at this commit (checked at 18:15 UTC).
- Start: 2026-12-03 18:15:46 UTC. End: 2026-12-03 18:59:06 UTC. Both read from the clock by the command line.
- pytest's last line: `123 failed, 10354 passed, 6 skipped, 257 warnings, 6 errors in 2594.82s (0:43:14)`. Exit code 1. Tests counted: 10489, against 10486 in 2ee713c: 3 more, all of them passed; failed, skipped and errors are unchanged. The run shows no xfailed, xpassed or deselected test.
- Against the last result, 2ee713c (the build before; a build for part tests since 45.7, item 3):
  - New failures: none.
  - New errors: none.
  - Gone: none.
  - Changed: none. The 129 are the same tests as in 2ee713c, with the same status and exception class. One `AssertionError` text differs from 2ee713c only in the address of an object, which changes from run to run: Q9.
  - So no test fails or errs here that did not fail or err on 2ee713c.
- The two cases that B-S1's 67c1da9 adds (F62-1 as the third input of the guard on the stored fork records): `tests/optim/test_spec_loop_d0_driver.py::test_the_gates_fork_records_hold_no_drawn_reflux_return[cs4_f62]` (a third name in its `parametrize`) and `tests/optim/test_spec_loop_reflux_fold.py::test_the_fork_records_of_the_gates_are_given_back_unchanged[cs4_f62]` (parametrized over the folders of `tests/optim/fixtures/fork_records/` that hold a `SOURCE.json`, three at this commit), both read from the files' text. Neither is in the list of failed and erring tests or in the list of skipped tests. The count rose by 3 with failed, skipped and errors unchanged, so 3 more tests ran and passed: these two and a third, named here at 19:04 UTC, after this entry was first pushed (at 19:00:03 UTC it said that the third was not named yet): `tests/optim/test_spec_loop_fold_wiring.py::test_the_guard_the_gates_records_go_to_d0_as_they_are[cs4_f62]`. Its file is the same as at 2ee713c (`git diff --quiet`), but its `parametrize` takes `RECORDS`, which the file imports from `test_spec_loop_reflux_fold.py` (lines 45 to 47 of `test_spec_loop_fold_wiring.py`), so the new folder `cs4_f62` gives it a third case too. It is in neither list either. All three names are read from the files' text, since pytest's `-q` prints no names of passed tests; this runner collected nothing and ran no file alone.
- Against 458b060's entry and the two tests of 31.1, item 4 (24.5, item 6; 31.1, item 4). This is this runner's comparison of the lists; it judges nothing and reads no `PARTS.md`.
  - Failed or erring here and not in 458b060's entry: 2 failed tests, the two that 31.1, item 4, names; no error. How each ends: `tests/optim/test_scenario_evidence.py::test_scoped_tray_receipt_replays_the_verified_e1_configuration[C0-0.2]`: `FileNotFoundError: [Errno 2] No such file or directory`, raised at `tempfile.py:255` of Python 3.13; the path it names is 260 characters long and lies under pytest's temp folder, `C:\Users\JSP\AppData\Local\Temp\pytest-of-JSP\pytest-163\`. `[C0-0.3]`: the same error, raised at the same place; its path is 260 characters long, under the same temp folder.
  - In 458b060's entry and neither failed nor erring here: 2, the same two as on efd0b15 to 2ee713c: `tests/optim/test_agents_basis.py::test_until_the_fold_is_built_each_return_found_stops_by_d0s_name` and `tests/optim/test_run_search.py::test_a_flat_plain_base_end_to_end_through_f1_and_f2[True]`.
- Skipped: 6, the same 6 tests as on 2ee713c, 8503fe8 and 9c49c86, with the same reasons. Their list follows the list of failed and erring tests, at the end of this entry.
- The test files that this build changes against 2ee713c (`git diff --name-only 2ee713c b8e6c0f -- tests/`): `tests/optim/test_spec_loop_d0_driver.py` and `tests/optim/test_spec_loop_reflux_fold.py` (also `test_the_gates_have_fork_records` now asks for three records), with four new files under `tests/optim/fixtures/fork_records/cs4_f62/`, all by B-S1's 67c1da9; it adds no test file. No test of these two files failed, erred or was skipped. This runner ran no file alone.
- Where they are. All 129 failed and erring tests (123 failed, 6 errors) are in `tests\optim`; none is in `tests\paper`. Of the 6 skipped, 5 are in `tests\optim` and 1 in `tests\paper`.

| File | 2ee713c: failed | 2ee713c: errors | b8e6c0f: failed | b8e6c0f: errors |
|---|---|---|---|---|
| tests/optim/test_capex_gap_reporting.py | 5 | 6 | 5 | 6 |
| tests/optim/test_m2_deferred_run3.py | 3 |  | 3 |  |
| tests/optim/test_m2_first_e1_attempt3.py | 1 |  | 1 |  |
| tests/optim/test_m2_first_e1_attestation.py | 5 |  | 5 |  |
| tests/optim/test_m2_first_e1_driver.py | 7 |  | 7 |  |
| tests/optim/test_m2_run6_evidence.py | 8 |  | 8 |  |
| tests/optim/test_nominal_report.py | 37 |  | 37 |  |
| tests/optim/test_pareto_run.py | 17 |  | 17 |  |
| tests/optim/test_scenario_evidence.py | 10 |  | 10 |  |
| tests/optim/test_scenario_run.py | 30 |  | 30 |  |
| Total | 123 | 6 | 123 | 6 |

- The exception at the end: `FileNotFoundError` 102 (96 failed, 6 errors); `AssertionError` 15; `sketch2sim.optim.m2_invocation.MissingSource` 12. The `FileNotFoundError` codes:
  - WinError 3: 94 (the paths named are 266 to 570 characters long; one message names no path);
  - Errno 2: 6 (four paths of 260 characters, two of 262);
  - WinError 206: 2 (252 characters).
- 105 of the 129 end in a `FileNotFoundError` or in an `AssertionError` that quotes WinError 3: the same 105 tests as on 2ee713c, 8503fe8, 9c49c86, 3fc8dc1, 11c0149 and 325d136. 104 of them name a path of 252 to 570 characters; one names no path (`tests/optim/test_m2_run6_evidence.py::test_verified_host_declarations_do_not_import_historical_science_into_m2`, WinError 3 at `sketch2sim\optim\m2_invocation.py:76`).
- The `AssertionError` texts. They are numbered within this entry, cut at the first 200 characters and taken from the E lines of the final exception; `\n` stands for a line break.

```text
Q1 (4: 1 failed at tests\optim\test_m2_first_e1_attestation.py:451, 1 failed at tests\optim\test_m2_first_e1_attestation.py:610, 1 failed at tests\optim\test_m2_first_e1_attestation.py:633, 1 failed at tests\optim\test_m2_first_e1_attestation.py:696): AssertionError: first-e1: Run 6 historical acceptance is retained; unqualified M2 planning source: sketch2sim/optim/completion_exec.py
Q2 (3: 3 failed at tests\optim\test_m2_deferred_run3.py:231): AssertionError: Traceback (most recent call last):\n  File "C:\work\wt_c_suites_run\tests\optim\test_m2_deferred_run3.py", line 15, in <module>\n    import pytest\nModuleNotFoundError: No module named
Q3 (2: 1 failed at tests\optim\test_m2_run6_evidence.py:678, 1 failed at tests\optim\test_m2_run6_evidence.py:694): AssertionError: Regex pattern did not match.\nExpected regex: 'unqualified M2 planning source: sketch2sim/optim/spec_manifest.py'\nActual message: 'Run 6 historical acceptance is retained; unqualified
Q4 (1: 1 failed at tests\optim\test_m2_first_e1_attestation.py:549): AssertionError: assert 'fresh paid evaluation on an empty ledger' in 'first-e1: Run 6 historical acceptance is retained; unqualified M2 planning source: sketch2sim/optim/completion_exec.py\n'\n+  wher
Q5 (1: 1 failed at tests\optim\test_m2_run4_evidence.py:1061): AssertionError: assert 'D15 accepted-base identity' in 'first-e1: Run 6 historical acceptance is retained; unqualified M2 planning source: sketch2sim/optim/completion_exec.py\n'\n+  where 'first-e1: R
Q6 (1: 1 failed at tests\optim\test_scenario_run.py:402): AssertionError: Regex pattern did not match.\nExpected regex: 'fixture interruption'\nActual message: "[WinError 3] 系统找不到指定的路径。: 'C:\\\\Users\\\\JSP\\\\AppData\\\\Local\\\\Temp\\\\pytest-of-JSP\\\\pyt
Q7 (1: 1 failed at tests\optim\test_scenario_run.py:724): AssertionError: Regex pattern did not match.\nExpected regex: 'did not return'\nActual message: "[WinError 3] 系统找不到指定的路径。: 'C:\\\\Users\\\\JSP\\\\AppData\\\\Local\\\\Temp\\\\pytest-of-JSP\\\\pytest-16
Q8 (1: 1 failed at tests\optim\test_scenario_run.py:829): AssertionError: Regex pattern did not match.\nExpected regex: 'completion time'\nActual message: "[WinError 3] 系统找不到指定的路径。: 'C:\\\\Users\\\\JSP\\\\AppData\\\\Local\\\\Temp\\\\pytest-of-JSP\\\\pytest-1
Q9 (1: 1 failed at tests\optim\test_scenario_run.py:867): assert False\n+  where False = wait(timeout=15)\n+    where wait = <threading.Event at 0x1d7aafd9490: unset>.wait
```

- Every failed test and every error, by its full name, with its exception and the quote of an `AssertionError`. "new" marks a test that did not fail or err in 2ee713c; no line here has it. "not in 458b060's entry" marks a test that 458b060's entry does not hold, with the amendment that names it.

```text
FAILED tests/optim/test_capex_gap_reporting.py::test_f2_and_w9_identify_the_same_search_register_and_replay_it | FileNotFoundError (WinError 3; path length 486)
FAILED tests/optim/test_capex_gap_reporting.py::test_later_gap_in_an_unpinned_run_root_cannot_establish_search_evidence | FileNotFoundError (WinError 3; path length 518)
FAILED tests/optim/test_capex_gap_reporting.py::test_legacy_no_gap_still_reports_and_refuses_a_later_addition | FileNotFoundError (WinError 3; path length 486)
FAILED tests/optim/test_capex_gap_reporting.py::test_legacy_w9_replays_a_sealed_assessment_after_a_later_gap | FileNotFoundError (WinError 3; path length 266)
FAILED tests/optim/test_capex_gap_reporting.py::test_a_gap_present_at_the_original_search_survives_w9_only_recovery | FileNotFoundError (WinError 3; path length 266)
FAILED tests/optim/test_m2_deferred_run3.py::test_fresh_process_import_boundary[first-e1] | AssertionError [Q2]
FAILED tests/optim/test_m2_deferred_run3.py::test_fresh_process_import_boundary[verify-first] | AssertionError [Q2]
FAILED tests/optim/test_m2_deferred_run3.py::test_fresh_process_import_boundary[producer-first] | AssertionError [Q2]
FAILED tests/optim/test_m2_first_e1_attempt3.py::test_third_science_and_m2_spend_the_same_c0_point_only_once | sketch2sim.optim.m2_invocation.MissingSource
FAILED tests/optim/test_m2_first_e1_attestation.py::test_public_one_paid_first_only_and_cross_study_import_and_repeat_refused | AssertionError [Q1]
FAILED tests/optim/test_m2_first_e1_attestation.py::test_ledger_inserted_after_preflight_is_rejected_under_its_lease | AssertionError [Q4]
FAILED tests/optim/test_m2_first_e1_attestation.py::test_unrelated_input_name_preserves_ordinary_run6_public_evaluation | AssertionError [Q1]
FAILED tests/optim/test_m2_first_e1_attestation.py::test_paid_comparison_uses_freshly_audited_readings | AssertionError [Q1]
FAILED tests/optim/test_m2_first_e1_attestation.py::test_ordinary_c0_writer_cannot_enter_during_paid_evaluation_or_terminal_accounting | AssertionError [Q1]
FAILED tests/optim/test_m2_first_e1_driver.py::test_first_e1_public_owner_pays_once_and_separate_terminal_can_only_read | sketch2sim.optim.m2_invocation.MissingSource
FAILED tests/optim/test_m2_first_e1_driver.py::test_stale_or_foreign_context_and_tampered_producer_do_not_reach_a_session | sketch2sim.optim.m2_invocation.MissingSource
FAILED tests/optim/test_m2_first_e1_driver.py::test_fixed_structure_refusal_keeps_no_paid_call | sketch2sim.optim.m2_invocation.MissingSource
FAILED tests/optim/test_m2_first_e1_driver.py::test_recovery_cap_evidence_identifies_the_observed_reset_event | sketch2sim.optim.m2_invocation.MissingSource
FAILED tests/optim/test_m2_first_e1_driver.py::test_session_must_be_the_registered_object_before_open_or_spend | sketch2sim.optim.m2_invocation.MissingSource
FAILED tests/optim/test_m2_first_e1_driver.py::test_similar_material_objects_cannot_replace_the_single_authorized_grant | sketch2sim.optim.m2_invocation.MissingSource
FAILED tests/optim/test_m2_first_e1_driver.py::test_measured_heater_duty_difference_preserves_the_negative_paid_row | sketch2sim.optim.m2_invocation.MissingSource
FAILED tests/optim/test_m2_run6_evidence.py::test_only_producer_base_and_registered_inputs_can_supply_the_study | sketch2sim.optim.m2_invocation.MissingSource
FAILED tests/optim/test_m2_run6_evidence.py::test_two_public_standin_purposes_preserve_d15_and_paid_accounting | AssertionError [Q5]
FAILED tests/optim/test_m2_run6_evidence.py::test_verified_host_declarations_do_not_import_historical_science_into_m2 | FileNotFoundError (WinError 3)
FAILED tests/optim/test_m2_run6_evidence.py::test_historical_verdict_is_independent_of_downstream_plan_compatibility | sketch2sim.optim.m2_invocation.MissingSource
FAILED tests/optim/test_m2_run6_evidence.py::test_exact_run6_planner_editions[old-catalogue-old-capex-first_e1] | sketch2sim.optim.m2_invocation.MissingSource
FAILED tests/optim/test_m2_run6_evidence.py::test_exact_run6_planner_editions[study-catalogue-study-capex-first_e1] | sketch2sim.optim.m2_invocation.MissingSource
FAILED tests/optim/test_m2_run6_evidence.py::test_changed_run6_planner_source_prevents_reconstruction[e1_wrong_source] | AssertionError [Q3]
FAILED tests/optim/test_m2_run6_evidence.py::test_a_later_unqualified_source_keeps_its_historical_verdict | AssertionError [Q3]
FAILED tests/optim/test_nominal_report.py::test_f1_to_f2_finished_report_with_measured_pairs[0] | FileNotFoundError (WinError 3; path length 486)
FAILED tests/optim/test_nominal_report.py::test_f1_to_f2_finished_report_with_measured_pairs[1] | FileNotFoundError (WinError 3; path length 486)
FAILED tests/optim/test_nominal_report.py::test_f1_to_f2_finished_report_with_measured_pairs[2] | FileNotFoundError (WinError 3; path length 486)
FAILED tests/optim/test_nominal_report.py::test_pre_phase_one_no_reference | FileNotFoundError (WinError 3; path length 486)
FAILED tests/optim/test_nominal_report.py::test_stale_f1_delivery_or_changed_ledger_cannot_replace_report | FileNotFoundError (WinError 3; path length 486)
FAILED tests/optim/test_nominal_report.py::test_report_only_finance_rerender_costs_no_solve_or_change_to_f1 | FileNotFoundError (WinError 3; path length 486)
FAILED tests/optim/test_nominal_report.py::test_foreign_cold_metrics_cannot_be_rendered_with_true_index | FileNotFoundError (WinError 3; path length 486)
FAILED tests/optim/test_nominal_report.py::test_w9_matrix_is_content_addressed_and_weight_rerender_preserves_it | FileNotFoundError (WinError 3; path length 486)
FAILED tests/optim/test_nominal_report.py::test_aggregate_only_historical_report_uses_f1_producing_identity | FileNotFoundError (WinError 3; path length 486)
FAILED tests/optim/test_nominal_report.py::test_reopened_terminal_with_no_new_rows_cannot_publish_a_finished_report | FileNotFoundError (WinError 3; path length 486)
FAILED tests/optim/test_nominal_report.py::test_external_candidate_attempt_and_selection_retrievable_from_published_receipt | FileNotFoundError (WinError 206; path length 252)
FAILED tests/optim/test_nominal_report.py::test_unknown_verified_emission_breakdown_remains_unknown_in_published_report | FileNotFoundError (WinError 3; path length 486)
FAILED tests/optim/test_nominal_report.py::test_unresolved_fronts_retain_the_actual_e3_pair_evidence[insufficient_calibration] | FileNotFoundError (WinError 3; path length 486)
FAILED tests/optim/test_nominal_report.py::test_unresolved_fronts_retain_the_actual_e3_pair_evidence[estimator_sensitive] | FileNotFoundError (WinError 3; path length 486)
FAILED tests/optim/test_nominal_report.py::test_unresolved_fronts_retain_the_actual_e3_pair_evidence[incomplete_evidence] | FileNotFoundError (WinError 3; path length 486)
FAILED tests/optim/test_nominal_report.py::test_report_status_distinguishes_an_old_intact_bundle_from_new_front_and_retry | FileNotFoundError (WinError 3; path length 486)
FAILED tests/optim/test_nominal_report.py::test_bound_prior_sources_survive_a_later_base_and_reject_unrelated_current_inputs | FileNotFoundError (WinError 3; path length 486)
FAILED tests/optim/test_nominal_report.py::test_direct_historical_source_bytes_require_independent_producing_pins | FileNotFoundError (WinError 3; path length 486)
FAILED tests/optim/test_nominal_report.py::test_rendered_native_conventions_from_a_real_f1_front_and_stored_w9_attempts[-2.5-True] | FileNotFoundError (Errno 2; path length 260)
FAILED tests/optim/test_nominal_report.py::test_rendered_native_conventions_from_a_real_f1_front_and_stored_w9_attempts[200.0-False] | FileNotFoundError (Errno 2; path length 260)
FAILED tests/optim/test_nominal_report.py::test_recheck_only_relevant_c0_claims_at_the_report_commit[producer_base_key] | FileNotFoundError (WinError 3; path length 486)
FAILED tests/optim/test_nominal_report.py::test_recheck_only_relevant_c0_claims_at_the_report_commit[selected_snapshot] | FileNotFoundError (WinError 3; path length 486)
FAILED tests/optim/test_nominal_report.py::test_recheck_only_relevant_c0_claims_at_the_report_commit[unrelated_invocation] | FileNotFoundError (WinError 3; path length 486)
FAILED tests/optim/test_nominal_report.py::test_c0_can_replace_its_manifest_while_f2_reads_the_open_generation | FileNotFoundError (WinError 3; path length 486)
FAILED tests/optim/test_nominal_report.py::test_archived_legacy_sources_remain_available_on_a_frozen_weight_only_presentation | FileNotFoundError (WinError 3; path length 486)
FAILED tests/optim/test_nominal_report.py::test_report_status_rechecks_original_case_with_intact_delivered_copies[replaced] | FileNotFoundError (WinError 3; path length 486)
FAILED tests/optim/test_nominal_report.py::test_report_status_rechecks_original_case_with_intact_delivered_copies[missing] | FileNotFoundError (WinError 3; path length 486)
FAILED tests/optim/test_nominal_report.py::test_report_status_rechecks_original_case_with_intact_delivered_copies[earlier_receipt] | FileNotFoundError (WinError 3; path length 486)
FAILED tests/optim/test_nominal_report.py::test_actual_report_names_weight_convention_and_arithmetic_coverage | FileNotFoundError (WinError 3; path length 486)
FAILED tests/optim/test_nominal_report.py::test_regular_report_lists_every_linear_only_subject_and_affected_objective | FileNotFoundError (WinError 3; path length 486)
FAILED tests/optim/test_nominal_report.py::test_cold_negative_slack_keeps_its_sign_and_units_at_zero_official_width | FileNotFoundError (WinError 3; path length 486)
FAILED tests/optim/test_nominal_report.py::test_report_and_basis_show_the_estimate_bound_to_the_stored_study | FileNotFoundError (WinError 3; path length 486)
FAILED tests/optim/test_nominal_report.py::test_reactor_shell_pair_survives_missing_plant_capex_and_no_front[representative] | FileNotFoundError (WinError 3; path length 500)
FAILED tests/optim/test_nominal_report.py::test_reactor_shell_pair_survives_missing_plant_capex_and_no_front[historical] | FileNotFoundError (WinError 3; path length 500)
FAILED tests/optim/test_nominal_report.py::test_reactor_shell_pair_survives_missing_plant_capex_and_no_front[gap_source] | FileNotFoundError (WinError 3; path length 500)
FAILED tests/optim/test_nominal_report.py::test_reactor_shell_pair_survives_missing_plant_capex_and_no_front[wrong_ratio] | FileNotFoundError (WinError 3; path length 500)
FAILED tests/optim/test_nominal_report.py::test_reactor_shell_pair_survives_missing_plant_capex_and_no_front[hydraulic_source] | FileNotFoundError (WinError 3; path length 500)
FAILED tests/optim/test_pareto_run.py::test_finish_and_repeat_stopped_e3[0] | FileNotFoundError (WinError 3; path length 496)
FAILED tests/optim/test_pareto_run.py::test_finish_and_repeat_stopped_e3[1] | FileNotFoundError (WinError 3; path length 496)
FAILED tests/optim/test_pareto_run.py::test_finish_and_repeat_stopped_e3[2] | FileNotFoundError (WinError 3; path length 496)
FAILED tests/optim/test_pareto_run.py::test_cli_reports_the_estimate_used_by_f2[None] | FileNotFoundError (WinError 3; path length 496)
FAILED tests/optim/test_pareto_run.py::test_cli_reports_the_estimate_used_by_f2[verified] | FileNotFoundError (WinError 3; path length 496)
FAILED tests/optim/test_pareto_run.py::test_cli_reports_the_estimate_used_by_f2[research] | FileNotFoundError (WinError 3; path length 496)
FAILED tests/optim/test_pareto_run.py::test_early_budget_and_reopened_search_are_distinct | FileNotFoundError (WinError 3; path length 496)
FAILED tests/optim/test_pareto_run.py::test_weight_only_cli_uses_named_c0_snapshot_for_legacy_record | FileNotFoundError (WinError 3; path length 496)
FAILED tests/optim/test_pareto_run.py::test_missing_f2_source_retains_verified_f1_and_retries | FileNotFoundError (WinError 3; path length 496)
FAILED tests/optim/test_pareto_run.py::test_reads_d12_edits_from_the_producing_base_only | FileNotFoundError (WinError 3; path length 496)
FAILED tests/optim/test_pareto_run.py::test_interrupted_f2_report_can_be_retried_from_the_same_costed_ledger | FileNotFoundError (WinError 3; path length 496)
FAILED tests/optim/test_pareto_run.py::test_concurrent_c0_registration_and_paid_completion_survive | FileNotFoundError (WinError 3; path length 496)
FAILED tests/optim/test_pareto_run.py::test_newer_root_basis_cannot_replace_historical_case[True-True] | FileNotFoundError (WinError 3; path length 496)
FAILED tests/optim/test_pareto_run.py::test_interrupted_weight_rerender_identifies_old_report_and_realigns | FileNotFoundError (WinError 3; path length 496)
FAILED tests/optim/test_pareto_run.py::test_first_historical_report_uses_checked_m2_source_paths | FileNotFoundError (WinError 3; path length 496)
FAILED tests/optim/test_pareto_run.py::test_old_report_keeps_its_front_identity_when_source_archive_is_unavailable | FileNotFoundError (WinError 3; path length 496)
FAILED tests/optim/test_pareto_run.py::test_d12_stage_count_uses_the_declared_typed_column_member | FileNotFoundError (WinError 3; path length 496)
FAILED tests/optim/test_scenario_evidence.py::test_receipt_pins_matrix_and_reloads_without_new_assessment | FileNotFoundError (WinError 3; path length 546)
FAILED tests/optim/test_scenario_evidence.py::test_distinct_source_and_target_receipt_survives_replacement | FileNotFoundError (WinError 3; path length 566)
FAILED tests/optim/test_scenario_evidence.py::test_all_three_tolerances_change_observed_feasibility_and_report_choices | FileNotFoundError (WinError 3; path length 564)
FAILED tests/optim/test_scenario_evidence.py::test_previous_native_receipt_is_retrievable_without_inheriting_old_acceptance | FileNotFoundError (WinError 3; path length 566)
FAILED tests/optim/test_scenario_evidence.py::test_qualified_study_keeps_its_original_bytes_through_portable_w9_receipt | FileNotFoundError (WinError 3; path length 570)
FAILED tests/optim/test_scenario_evidence.py::test_scoped_tray_receipt_replays_the_verified_e1_configuration[C0-0.2] | FileNotFoundError (Errno 2; path length 260) | not in 458b060's entry; named in 31.1, item 4
FAILED tests/optim/test_scenario_evidence.py::test_scoped_tray_receipt_replays_the_verified_e1_configuration[C0-0.3] | FileNotFoundError (Errno 2; path length 260) | not in 458b060's entry; named in 31.1, item 4
FAILED tests/optim/test_scenario_evidence.py::test_genuine_lost_cold_save_reports_only_its_ledger_subtotal_through_f2 | FileNotFoundError (WinError 3; path length 518)
FAILED tests/optim/test_scenario_evidence.py::test_received_legacy_time_binds_original_pre_run_code_and_ledger[567b0d5feb8dc8adca0cbb40ed920888e5f6ad1a663f281afb2d5a375b7ae637-0.4-e1_candidate-True] | FileNotFoundError (Errno 2; path length 262)
FAILED tests/optim/test_scenario_evidence.py::test_received_legacy_time_binds_original_pre_run_code_and_ledger[d9b81af864a84f755e9ea381429b651daef2faf0b21241f0310b3c1b2eb75cf9-0.4-e1_candidate-True] | FileNotFoundError (Errno 2; path length 262)
FAILED tests/optim/test_scenario_run.py::test_recost_from_reported_case_then_reuse_without_another_calculation | FileNotFoundError (WinError 3; path length 266)
FAILED tests/optim/test_scenario_run.py::test_unfunded_e2_is_deferred_without_new_attempt_or_solve[absent] | FileNotFoundError (WinError 3; path length 266)
FAILED tests/optim/test_scenario_run.py::test_unfunded_e2_is_deferred_without_new_attempt_or_solve[reserved] | FileNotFoundError (WinError 3; path length 266)
FAILED tests/optim/test_scenario_run.py::test_unfunded_e2_is_deferred_without_new_attempt_or_solve[wrong_readiness] | FileNotFoundError (WinError 3; path length 266)
FAILED tests/optim/test_scenario_run.py::test_unfunded_e2_is_deferred_without_new_attempt_or_solve[stop] | FileNotFoundError (WinError 3; path length 266)
FAILED tests/optim/test_scenario_run.py::test_altered_or_wrong_case_packet_cannot_supply_a_stage_result | FileNotFoundError (WinError 3; path length 498)
FAILED tests/optim/test_scenario_run.py::test_normal_native_import_and_persistent_consumer_without_a_native_allowance | FileNotFoundError (WinError 3; path length 266)
FAILED tests/optim/test_scenario_run.py::test_conflicting_attempt_and_foreign_or_unknown_request_preserve_history | FileNotFoundError (WinError 3; path length 266)
FAILED tests/optim/test_scenario_run.py::test_all_missing_stage_data_are_visible_and_changed_generation_refuses | FileNotFoundError (WinError 3; path length 498)
FAILED tests/optim/test_scenario_run.py::test_old_front_refuses_a_newly_installed_presentation | FileNotFoundError (WinError 3; path length 266)
FAILED tests/optim/test_scenario_run.py::test_recover_interrupted_import_and_keep_first_observation | AssertionError [Q6]
FAILED tests/optim/test_scenario_run.py::test_elapsed_work_can_spend_the_reserved_interval_before_recost | FileNotFoundError (WinError 3; path length 266)
FAILED tests/optim/test_scenario_run.py::test_subject_from_other_case_and_substituted_economics_are_not_reused | FileNotFoundError (WinError 3; path length 266)
FAILED tests/optim/test_scenario_run.py::test_time_release_covers_all_unassessed_tied_candidates | FileNotFoundError (WinError 3; path length 266)
FAILED tests/optim/test_scenario_run.py::test_busy_source_and_replaced_relevant_register_cannot_publish | FileNotFoundError (WinError 3; path length 266)
FAILED tests/optim/test_scenario_run.py::test_empty_verified_cohort_costs_nothing | FileNotFoundError (WinError 3; path length 498)
FAILED tests/optim/test_scenario_run.py::test_an_authenticated_read_of_the_wrong_stage_count_cannot_be_admitted | FileNotFoundError (WinError 3; path length 266)
FAILED tests/optim/test_scenario_run.py::test_matching_numerics_cannot_admit_a_substituted_first_economic_plan | FileNotFoundError (WinError 3; path length 266)
FAILED tests/optim/test_scenario_run.py::test_scoped_e2_reuse_needs_no_design_basis_or_second_assessment | FileNotFoundError (WinError 3; path length 266)
FAILED tests/optim/test_scenario_run.py::test_unproved_historical_register_keeps_a_missing_source_record | FileNotFoundError (WinError 3; path length 498)
FAILED tests/optim/test_scenario_run.py::test_native_packet_cannot_become_two_measurements_and_distinct_run_is_retained | FileNotFoundError (WinError 3; path length 266)
FAILED tests/optim/test_scenario_run.py::test_interrupted_e2_has_item_time_and_only_unfinished_cost_on_retry | AssertionError [Q7]
FAILED tests/optim/test_scenario_run.py::test_pinned_packet_restoration_and_private_snapshot_survive_external_disappearance | FileNotFoundError (WinError 3; path length 266)
FAILED tests/optim/test_scenario_run.py::test_last_physical_recheck_preserves_sealed_attempt_after_replacement | FileNotFoundError (WinError 3; path length 266)
FAILED tests/optim/test_scenario_run.py::test_sealed_e2_with_interrupted_timing_keeps_its_charge_and_unknown_duration | AssertionError [Q8]
FAILED tests/optim/test_scenario_run.py::test_overlapping_native_import_retries_one_measured_source | AssertionError [Q9]
FAILED tests/optim/test_scenario_run.py::test_f2_and_offline_reuse_keep_an_unproven_old_e2_attempt_unassessed | FileNotFoundError (WinError 206; path length 252)
FAILED tests/optim/test_scenario_run.py::test_real_observer_through_phase_one_f1_native_inventory_w9_and_f2 | FileNotFoundError (WinError 3; path length 518)
FAILED tests/optim/test_scenario_run.py::test_dispatcher_reconstructs_full_study_binding_from_signed_tray_control | FileNotFoundError (WinError 3; path length 276)
FAILED tests/optim/test_scenario_run.py::test_full_study_register_dispatches_only_the_free_condenser_comparison | FileNotFoundError (WinError 3; path length 498)
ERROR tests/optim/test_capex_gap_reporting.py::test_w9_and_first_f2_refuse_c0_reassignment_after_a_proven_scope[same-bytes-another-path] | FileNotFoundError (WinError 3; path length 266)
ERROR tests/optim/test_capex_gap_reporting.py::test_w9_and_first_f2_refuse_c0_reassignment_after_a_proven_scope[different-bytes-and-path] | FileNotFoundError (WinError 3; path length 266)
ERROR tests/optim/test_capex_gap_reporting.py::test_first_f2_and_w9_read_relocated_w9_register_under_its_original_identity[all] | FileNotFoundError (WinError 3; path length 266)
ERROR tests/optim/test_capex_gap_reporting.py::test_first_f2_and_w9_read_relocated_w9_register_under_its_original_identity[digest] | FileNotFoundError (WinError 3; path length 266)
ERROR tests/optim/test_capex_gap_reporting.py::test_first_f2_and_w9_read_relocated_w9_register_under_its_original_identity[neither] | FileNotFoundError (WinError 3; path length 266)
ERROR tests/optim/test_capex_gap_reporting.py::test_unrelated_w9_scope_does_not_supply_register_evidence | FileNotFoundError (WinError 3; path length 266)
```

- The skipped tests (29.1, item 4; 31.1, item 7), as pytest 9.2.0 prints them with `-rs --no-fold-skipped`: one line per test, its full name, then ` - ` and its reason, which pytest begins with `Skipped: `.

```text
SKIPPED tests/optim/test_full_study_store_regression_receipt.py::test_historical_science_is_preserved_and_the_one_use_account_stays_ineligible - Skipped: archived first-E1 receipt is absent from this checkout
SKIPPED tests/optim/test_nominal_report.py::test_local_renderer_brushes_linked_subjects_and_resets - Skipped: the optional Node CLI is needed to exercise the client-side brushes
SKIPPED tests/optim/test_nominal_report.py::test_reactor_shell_pair_survives_missing_plant_capex_and_no_front[qualified_staging] - Skipped: additional integration case requires the locally staged qualification register
SKIPPED tests/optim/test_screening_engine.py::test_the_chain_engine_equals_the_bench_engine_on_the_stored_bench_point - Skipped: the stored bench point (row S1 and run 6's base folder) is not on this machine
SKIPPED tests/optim/test_spec_loop_command.py::test_agents_on_without_the_harness_is_refused_before_any_stage - Skipped: B-S2's harness is on this tree (an integrated tree): the refusal it tests cannot happen here (amendment 12, 12.3, B-S1, item 7)
SKIPPED tests/paper/test_pack_run.py::test_a_link_inside_the_folder_is_refused - Skipped: this machine does not let the test make a symbolic link
```

### 2ee713c (with `-rfEs --no-fold-skipped --tb=line`): 10351 passed, 123 failed, 6 skipped, 6 errors

- Commit: 2ee713cc32a3a09b9b1bed706a09640ce695c869, the head of `sprint/int-gen-1` at 16:28 UTC on 3 Dec and still at 17:14 UTC: the build of about 16:00 (41.2, item 5; 42.2, item 4; 45.7), made at 15:46:36 UTC as a night build. It is five merges, committed 15:46:32 to 15:46:36 UTC, of `sprint/dec7` at f3e67bc and of `sprint/a-s1-launcher` at 4340473, `sprint/a-s3-correction` at 91e2c70, `sprint/b-s1-spec-loop` at 1f0575a and `sprint/c-r-rehearsal` at f359c09; their messages say the suites of this build run on machine C. It holds 0b94350, the midday build of 42.2, item 3, with 20 commits since then that are not merges; this runner did not run 0b94350 (the line on the stop, under the state line). It holds 8503fe8, this runner's last result, with 36 such commits since then (`git merge-base --is-ancestor`). No file under `sketch2sim`, `tests` or `tools` differs from 0b94350. Against 8503fe8 it changes `tests/optim/c_r_helpers.py` and `tests/optim/test_run_case.py` (C-R's seam test c3e1028; 42.2, item 3), and no file under `sketch2sim` or `tools` (`git diff --name-only`). pytest used its default temp folder, `C:\Users\JSP\AppData\Local\Temp\pytest-of-JSP\pytest-162` as the messages show. `git status` of the run folder: detached at that commit and clean, before and after the run.
- Flags: `-rfEs --no-fold-skipped --tb=line`, without `--basetemp`.
- Read before the run (fetch at 16:28 UTC): `sprint/dec7` at f3e67bc, with amendments 43 and 44. Read during the run (fetch at 16:30 UTC): `sprint/dec7` at efe7088, with amendment 45; at the timer (fetch at 17:03 UTC) it was still there. None tells the suite runner to stop (see "Decisions received"). At the fetch after the run (17:14 UTC), `sprint/dec7` was still at efe7088.
- C-R's marker `logs\notes_C\HYSYS_IN_USE_C-R.md`: absent at 16:28 and 16:29 UTC, and at 17:03 UTC during the run. No Python process was running on machine C when the run started (process list, read at 16:28:53 UTC).
- `tools\bench\cs4_settings\optim_settings.xlsx`: it exists in the run folder, and git tracks it at this commit (checked at 16:29 UTC).
- Start: 2026-12-03 16:29:14 UTC. End: 2026-12-03 17:14:16 UTC. Both read from the clock by the command line.
- pytest's last line: `123 failed, 10351 passed, 6 skipped, 257 warnings, 6 errors in 2696.34s (0:44:56)`. Exit code 1. Tests counted: 10486, against 10473 in 8503fe8: 13 more, all of them passed; failed, skipped and errors are unchanged. The run shows no xfailed, xpassed or deselected test.
- Against the last result, 8503fe8 (this runner's last entry; a build for part tests since 42.2, item 2). 0b94350, the build between them, has no entry here; the advising session's run of it on machine A is in 44.1.
  - New failures: none.
  - New errors: none.
  - Gone: none.
  - Changed: none. The 129 are the same tests as in 8503fe8, with the same status and exception class. One `AssertionError` text differs from 8503fe8 only in a part that changes from run to run, the address of an object: Q9. (The temp folder's number, `pytest-160` there and `pytest-162` here, falls after the first 200 characters of Q7.)
  - So no test fails or errs here that did not fail or err on 8503fe8.
- C-R's seam test (c3e1028; 42.2, item 3): `tests/optim/test_run_case.py::test_each_real_child_takes_the_command_line_that_the_chain_gives_it`, one test parametrized over the children of `run_case.CHILD_MODULE` but `loader_ask`. At this commit `tools/sprint/run_case.py` names 14 children there (read from the file's text with `ast`), so the test has 13 cases: `checks`, `loader`, `fork`, `basis`, `d0`, `loop`, `accept`, `reviewer`, `export`, `dry_run`, `search`, `audit` and `audit_open_book`. No case of it is in the list of failed and erring tests or in the list of skipped tests. c3e1028 adds no other test (`tests/optim/c_r_helpers.py` is not a test file pytest collects), and the count rose by 13 with failed, skipped and errors unchanged: so its 13 cases ran and passed. pytest's `-q` prints no names of passed tests, so this is read from the lists and the counts, not case by case.
- Against 458b060's entry and the two tests of 31.1, item 4 (24.5, item 6; 31.1, item 4). This is this runner's comparison of the lists; it judges nothing and reads no `PARTS.md`.
  - Failed or erring here and not in 458b060's entry: 2 failed tests, the two that 31.1, item 4, names; no error. How each ends: `tests/optim/test_scenario_evidence.py::test_scoped_tray_receipt_replays_the_verified_e1_configuration[C0-0.2]`: `FileNotFoundError: [Errno 2] No such file or directory`, raised at `tempfile.py:255` of Python 3.13; the path it names is 260 characters long and lies under pytest's temp folder, `C:\Users\JSP\AppData\Local\Temp\pytest-of-JSP\pytest-162\`. `[C0-0.3]`: the same error, raised at the same place; its path is 260 characters long, under the same temp folder.
  - In 458b060's entry and neither failed nor erring here: 2, the same two as on efd0b15 to 8503fe8: `tests/optim/test_agents_basis.py::test_until_the_fold_is_built_each_return_found_stops_by_d0s_name` and `tests/optim/test_run_search.py::test_a_flat_plain_base_end_to_end_through_f1_and_f2[True]`.
- Skipped: 6, the same 6 tests as on 8503fe8, 9c49c86 and 3fc8dc1, with the same reasons. Their list follows the list of failed and erring tests, at the end of this entry.
- The test files that this build changes against 8503fe8 (`git diff --name-only 8503fe8 2ee713c -- tests/`): `tests/optim/test_run_case.py`, with `tests/optim/c_r_helpers.py` (C-R's c3e1028, the seam test above); it adds none. No test of `tests/optim/test_run_case.py` failed, erred or was skipped. This runner ran no file alone.
- Where they are. All 129 failed and erring tests (123 failed, 6 errors) are in `tests\optim`; none is in `tests\paper`. Of the 6 skipped, 5 are in `tests\optim` and 1 in `tests\paper`.

| File | 8503fe8: failed | 8503fe8: errors | 2ee713c: failed | 2ee713c: errors |
|---|---|---|---|---|
| tests/optim/test_capex_gap_reporting.py | 5 | 6 | 5 | 6 |
| tests/optim/test_m2_deferred_run3.py | 3 |  | 3 |  |
| tests/optim/test_m2_first_e1_attempt3.py | 1 |  | 1 |  |
| tests/optim/test_m2_first_e1_attestation.py | 5 |  | 5 |  |
| tests/optim/test_m2_first_e1_driver.py | 7 |  | 7 |  |
| tests/optim/test_m2_run6_evidence.py | 8 |  | 8 |  |
| tests/optim/test_nominal_report.py | 37 |  | 37 |  |
| tests/optim/test_pareto_run.py | 17 |  | 17 |  |
| tests/optim/test_scenario_evidence.py | 10 |  | 10 |  |
| tests/optim/test_scenario_run.py | 30 |  | 30 |  |
| Total | 123 | 6 | 123 | 6 |

- The exception at the end: `FileNotFoundError` 102 (96 failed, 6 errors); `AssertionError` 15; `sketch2sim.optim.m2_invocation.MissingSource` 12. The `FileNotFoundError` codes:
  - WinError 3: 94 (the paths named are 266 to 570 characters long; one message names no path);
  - Errno 2: 6 (four paths of 260 characters, two of 262);
  - WinError 206: 2 (252 characters).
- 105 of the 129 end in a `FileNotFoundError` or in an `AssertionError` that quotes WinError 3: the same 105 tests as on 8503fe8, 9c49c86, 3fc8dc1, 11c0149 and 325d136. 104 of them name a path of 252 to 570 characters; one names no path (`tests/optim/test_m2_run6_evidence.py::test_verified_host_declarations_do_not_import_historical_science_into_m2`, WinError 3 at `sketch2sim\optim\m2_invocation.py:76`).
- The `AssertionError` texts. They are numbered within this entry, cut at the first 200 characters and taken from the E lines of the final exception; `\n` stands for a line break.

```text
Q1 (4: 1 failed at tests\optim\test_m2_first_e1_attestation.py:451, 1 failed at tests\optim\test_m2_first_e1_attestation.py:610, 1 failed at tests\optim\test_m2_first_e1_attestation.py:633, 1 failed at tests\optim\test_m2_first_e1_attestation.py:696): AssertionError: first-e1: Run 6 historical acceptance is retained; unqualified M2 planning source: sketch2sim/optim/completion_exec.py
Q2 (3: 3 failed at tests\optim\test_m2_deferred_run3.py:231): AssertionError: Traceback (most recent call last):\n  File "C:\work\wt_c_suites_run\tests\optim\test_m2_deferred_run3.py", line 15, in <module>\n    import pytest\nModuleNotFoundError: No module named
Q3 (2: 1 failed at tests\optim\test_m2_run6_evidence.py:678, 1 failed at tests\optim\test_m2_run6_evidence.py:694): AssertionError: Regex pattern did not match.\nExpected regex: 'unqualified M2 planning source: sketch2sim/optim/spec_manifest.py'\nActual message: 'Run 6 historical acceptance is retained; unqualified
Q4 (1: 1 failed at tests\optim\test_m2_first_e1_attestation.py:549): AssertionError: assert 'fresh paid evaluation on an empty ledger' in 'first-e1: Run 6 historical acceptance is retained; unqualified M2 planning source: sketch2sim/optim/completion_exec.py\n'\n+  wher
Q5 (1: 1 failed at tests\optim\test_m2_run4_evidence.py:1061): AssertionError: assert 'D15 accepted-base identity' in 'first-e1: Run 6 historical acceptance is retained; unqualified M2 planning source: sketch2sim/optim/completion_exec.py\n'\n+  where 'first-e1: R
Q6 (1: 1 failed at tests\optim\test_scenario_run.py:402): AssertionError: Regex pattern did not match.\nExpected regex: 'fixture interruption'\nActual message: "[WinError 3] 系统找不到指定的路径。: 'C:\\\\Users\\\\JSP\\\\AppData\\\\Local\\\\Temp\\\\pytest-of-JSP\\\\pyt
Q7 (1: 1 failed at tests\optim\test_scenario_run.py:724): AssertionError: Regex pattern did not match.\nExpected regex: 'did not return'\nActual message: "[WinError 3] 系统找不到指定的路径。: 'C:\\\\Users\\\\JSP\\\\AppData\\\\Local\\\\Temp\\\\pytest-of-JSP\\\\pytest-16
Q8 (1: 1 failed at tests\optim\test_scenario_run.py:829): AssertionError: Regex pattern did not match.\nExpected regex: 'completion time'\nActual message: "[WinError 3] 系统找不到指定的路径。: 'C:\\\\Users\\\\JSP\\\\AppData\\\\Local\\\\Temp\\\\pytest-of-JSP\\\\pytest-1
Q9 (1: 1 failed at tests\optim\test_scenario_run.py:867): assert False\n+  where False = wait(timeout=15)\n+    where wait = <threading.Event at 0x1a95b0c4050: unset>.wait
```

- Every failed test and every error, by its full name, with its exception and the quote of an `AssertionError`. "new" marks a test that did not fail or err in 8503fe8; no line here has it. "not in 458b060's entry" marks a test that 458b060's entry does not hold, with the amendment that names it.

```text
FAILED tests/optim/test_capex_gap_reporting.py::test_f2_and_w9_identify_the_same_search_register_and_replay_it | FileNotFoundError (WinError 3; path length 486)
FAILED tests/optim/test_capex_gap_reporting.py::test_later_gap_in_an_unpinned_run_root_cannot_establish_search_evidence | FileNotFoundError (WinError 3; path length 518)
FAILED tests/optim/test_capex_gap_reporting.py::test_legacy_no_gap_still_reports_and_refuses_a_later_addition | FileNotFoundError (WinError 3; path length 486)
FAILED tests/optim/test_capex_gap_reporting.py::test_legacy_w9_replays_a_sealed_assessment_after_a_later_gap | FileNotFoundError (WinError 3; path length 266)
FAILED tests/optim/test_capex_gap_reporting.py::test_a_gap_present_at_the_original_search_survives_w9_only_recovery | FileNotFoundError (WinError 3; path length 266)
FAILED tests/optim/test_m2_deferred_run3.py::test_fresh_process_import_boundary[first-e1] | AssertionError [Q2]
FAILED tests/optim/test_m2_deferred_run3.py::test_fresh_process_import_boundary[verify-first] | AssertionError [Q2]
FAILED tests/optim/test_m2_deferred_run3.py::test_fresh_process_import_boundary[producer-first] | AssertionError [Q2]
FAILED tests/optim/test_m2_first_e1_attempt3.py::test_third_science_and_m2_spend_the_same_c0_point_only_once | sketch2sim.optim.m2_invocation.MissingSource
FAILED tests/optim/test_m2_first_e1_attestation.py::test_public_one_paid_first_only_and_cross_study_import_and_repeat_refused | AssertionError [Q1]
FAILED tests/optim/test_m2_first_e1_attestation.py::test_ledger_inserted_after_preflight_is_rejected_under_its_lease | AssertionError [Q4]
FAILED tests/optim/test_m2_first_e1_attestation.py::test_unrelated_input_name_preserves_ordinary_run6_public_evaluation | AssertionError [Q1]
FAILED tests/optim/test_m2_first_e1_attestation.py::test_paid_comparison_uses_freshly_audited_readings | AssertionError [Q1]
FAILED tests/optim/test_m2_first_e1_attestation.py::test_ordinary_c0_writer_cannot_enter_during_paid_evaluation_or_terminal_accounting | AssertionError [Q1]
FAILED tests/optim/test_m2_first_e1_driver.py::test_first_e1_public_owner_pays_once_and_separate_terminal_can_only_read | sketch2sim.optim.m2_invocation.MissingSource
FAILED tests/optim/test_m2_first_e1_driver.py::test_stale_or_foreign_context_and_tampered_producer_do_not_reach_a_session | sketch2sim.optim.m2_invocation.MissingSource
FAILED tests/optim/test_m2_first_e1_driver.py::test_fixed_structure_refusal_keeps_no_paid_call | sketch2sim.optim.m2_invocation.MissingSource
FAILED tests/optim/test_m2_first_e1_driver.py::test_recovery_cap_evidence_identifies_the_observed_reset_event | sketch2sim.optim.m2_invocation.MissingSource
FAILED tests/optim/test_m2_first_e1_driver.py::test_session_must_be_the_registered_object_before_open_or_spend | sketch2sim.optim.m2_invocation.MissingSource
FAILED tests/optim/test_m2_first_e1_driver.py::test_similar_material_objects_cannot_replace_the_single_authorized_grant | sketch2sim.optim.m2_invocation.MissingSource
FAILED tests/optim/test_m2_first_e1_driver.py::test_measured_heater_duty_difference_preserves_the_negative_paid_row | sketch2sim.optim.m2_invocation.MissingSource
FAILED tests/optim/test_m2_run6_evidence.py::test_only_producer_base_and_registered_inputs_can_supply_the_study | sketch2sim.optim.m2_invocation.MissingSource
FAILED tests/optim/test_m2_run6_evidence.py::test_two_public_standin_purposes_preserve_d15_and_paid_accounting | AssertionError [Q5]
FAILED tests/optim/test_m2_run6_evidence.py::test_verified_host_declarations_do_not_import_historical_science_into_m2 | FileNotFoundError (WinError 3)
FAILED tests/optim/test_m2_run6_evidence.py::test_historical_verdict_is_independent_of_downstream_plan_compatibility | sketch2sim.optim.m2_invocation.MissingSource
FAILED tests/optim/test_m2_run6_evidence.py::test_exact_run6_planner_editions[old-catalogue-old-capex-first_e1] | sketch2sim.optim.m2_invocation.MissingSource
FAILED tests/optim/test_m2_run6_evidence.py::test_exact_run6_planner_editions[study-catalogue-study-capex-first_e1] | sketch2sim.optim.m2_invocation.MissingSource
FAILED tests/optim/test_m2_run6_evidence.py::test_changed_run6_planner_source_prevents_reconstruction[e1_wrong_source] | AssertionError [Q3]
FAILED tests/optim/test_m2_run6_evidence.py::test_a_later_unqualified_source_keeps_its_historical_verdict | AssertionError [Q3]
FAILED tests/optim/test_nominal_report.py::test_f1_to_f2_finished_report_with_measured_pairs[0] | FileNotFoundError (WinError 3; path length 486)
FAILED tests/optim/test_nominal_report.py::test_f1_to_f2_finished_report_with_measured_pairs[1] | FileNotFoundError (WinError 3; path length 486)
FAILED tests/optim/test_nominal_report.py::test_f1_to_f2_finished_report_with_measured_pairs[2] | FileNotFoundError (WinError 3; path length 486)
FAILED tests/optim/test_nominal_report.py::test_pre_phase_one_no_reference | FileNotFoundError (WinError 3; path length 486)
FAILED tests/optim/test_nominal_report.py::test_stale_f1_delivery_or_changed_ledger_cannot_replace_report | FileNotFoundError (WinError 3; path length 486)
FAILED tests/optim/test_nominal_report.py::test_report_only_finance_rerender_costs_no_solve_or_change_to_f1 | FileNotFoundError (WinError 3; path length 486)
FAILED tests/optim/test_nominal_report.py::test_foreign_cold_metrics_cannot_be_rendered_with_true_index | FileNotFoundError (WinError 3; path length 486)
FAILED tests/optim/test_nominal_report.py::test_w9_matrix_is_content_addressed_and_weight_rerender_preserves_it | FileNotFoundError (WinError 3; path length 486)
FAILED tests/optim/test_nominal_report.py::test_aggregate_only_historical_report_uses_f1_producing_identity | FileNotFoundError (WinError 3; path length 486)
FAILED tests/optim/test_nominal_report.py::test_reopened_terminal_with_no_new_rows_cannot_publish_a_finished_report | FileNotFoundError (WinError 3; path length 486)
FAILED tests/optim/test_nominal_report.py::test_external_candidate_attempt_and_selection_retrievable_from_published_receipt | FileNotFoundError (WinError 206; path length 252)
FAILED tests/optim/test_nominal_report.py::test_unknown_verified_emission_breakdown_remains_unknown_in_published_report | FileNotFoundError (WinError 3; path length 486)
FAILED tests/optim/test_nominal_report.py::test_unresolved_fronts_retain_the_actual_e3_pair_evidence[insufficient_calibration] | FileNotFoundError (WinError 3; path length 486)
FAILED tests/optim/test_nominal_report.py::test_unresolved_fronts_retain_the_actual_e3_pair_evidence[estimator_sensitive] | FileNotFoundError (WinError 3; path length 486)
FAILED tests/optim/test_nominal_report.py::test_unresolved_fronts_retain_the_actual_e3_pair_evidence[incomplete_evidence] | FileNotFoundError (WinError 3; path length 486)
FAILED tests/optim/test_nominal_report.py::test_report_status_distinguishes_an_old_intact_bundle_from_new_front_and_retry | FileNotFoundError (WinError 3; path length 486)
FAILED tests/optim/test_nominal_report.py::test_bound_prior_sources_survive_a_later_base_and_reject_unrelated_current_inputs | FileNotFoundError (WinError 3; path length 486)
FAILED tests/optim/test_nominal_report.py::test_direct_historical_source_bytes_require_independent_producing_pins | FileNotFoundError (WinError 3; path length 486)
FAILED tests/optim/test_nominal_report.py::test_rendered_native_conventions_from_a_real_f1_front_and_stored_w9_attempts[-2.5-True] | FileNotFoundError (Errno 2; path length 260)
FAILED tests/optim/test_nominal_report.py::test_rendered_native_conventions_from_a_real_f1_front_and_stored_w9_attempts[200.0-False] | FileNotFoundError (Errno 2; path length 260)
FAILED tests/optim/test_nominal_report.py::test_recheck_only_relevant_c0_claims_at_the_report_commit[producer_base_key] | FileNotFoundError (WinError 3; path length 486)
FAILED tests/optim/test_nominal_report.py::test_recheck_only_relevant_c0_claims_at_the_report_commit[selected_snapshot] | FileNotFoundError (WinError 3; path length 486)
FAILED tests/optim/test_nominal_report.py::test_recheck_only_relevant_c0_claims_at_the_report_commit[unrelated_invocation] | FileNotFoundError (WinError 3; path length 486)
FAILED tests/optim/test_nominal_report.py::test_c0_can_replace_its_manifest_while_f2_reads_the_open_generation | FileNotFoundError (WinError 3; path length 486)
FAILED tests/optim/test_nominal_report.py::test_archived_legacy_sources_remain_available_on_a_frozen_weight_only_presentation | FileNotFoundError (WinError 3; path length 486)
FAILED tests/optim/test_nominal_report.py::test_report_status_rechecks_original_case_with_intact_delivered_copies[replaced] | FileNotFoundError (WinError 3; path length 486)
FAILED tests/optim/test_nominal_report.py::test_report_status_rechecks_original_case_with_intact_delivered_copies[missing] | FileNotFoundError (WinError 3; path length 486)
FAILED tests/optim/test_nominal_report.py::test_report_status_rechecks_original_case_with_intact_delivered_copies[earlier_receipt] | FileNotFoundError (WinError 3; path length 486)
FAILED tests/optim/test_nominal_report.py::test_actual_report_names_weight_convention_and_arithmetic_coverage | FileNotFoundError (WinError 3; path length 486)
FAILED tests/optim/test_nominal_report.py::test_regular_report_lists_every_linear_only_subject_and_affected_objective | FileNotFoundError (WinError 3; path length 486)
FAILED tests/optim/test_nominal_report.py::test_cold_negative_slack_keeps_its_sign_and_units_at_zero_official_width | FileNotFoundError (WinError 3; path length 486)
FAILED tests/optim/test_nominal_report.py::test_report_and_basis_show_the_estimate_bound_to_the_stored_study | FileNotFoundError (WinError 3; path length 486)
FAILED tests/optim/test_nominal_report.py::test_reactor_shell_pair_survives_missing_plant_capex_and_no_front[representative] | FileNotFoundError (WinError 3; path length 500)
FAILED tests/optim/test_nominal_report.py::test_reactor_shell_pair_survives_missing_plant_capex_and_no_front[historical] | FileNotFoundError (WinError 3; path length 500)
FAILED tests/optim/test_nominal_report.py::test_reactor_shell_pair_survives_missing_plant_capex_and_no_front[gap_source] | FileNotFoundError (WinError 3; path length 500)
FAILED tests/optim/test_nominal_report.py::test_reactor_shell_pair_survives_missing_plant_capex_and_no_front[wrong_ratio] | FileNotFoundError (WinError 3; path length 500)
FAILED tests/optim/test_nominal_report.py::test_reactor_shell_pair_survives_missing_plant_capex_and_no_front[hydraulic_source] | FileNotFoundError (WinError 3; path length 500)
FAILED tests/optim/test_pareto_run.py::test_finish_and_repeat_stopped_e3[0] | FileNotFoundError (WinError 3; path length 496)
FAILED tests/optim/test_pareto_run.py::test_finish_and_repeat_stopped_e3[1] | FileNotFoundError (WinError 3; path length 496)
FAILED tests/optim/test_pareto_run.py::test_finish_and_repeat_stopped_e3[2] | FileNotFoundError (WinError 3; path length 496)
FAILED tests/optim/test_pareto_run.py::test_cli_reports_the_estimate_used_by_f2[None] | FileNotFoundError (WinError 3; path length 496)
FAILED tests/optim/test_pareto_run.py::test_cli_reports_the_estimate_used_by_f2[verified] | FileNotFoundError (WinError 3; path length 496)
FAILED tests/optim/test_pareto_run.py::test_cli_reports_the_estimate_used_by_f2[research] | FileNotFoundError (WinError 3; path length 496)
FAILED tests/optim/test_pareto_run.py::test_early_budget_and_reopened_search_are_distinct | FileNotFoundError (WinError 3; path length 496)
FAILED tests/optim/test_pareto_run.py::test_weight_only_cli_uses_named_c0_snapshot_for_legacy_record | FileNotFoundError (WinError 3; path length 496)
FAILED tests/optim/test_pareto_run.py::test_missing_f2_source_retains_verified_f1_and_retries | FileNotFoundError (WinError 3; path length 496)
FAILED tests/optim/test_pareto_run.py::test_reads_d12_edits_from_the_producing_base_only | FileNotFoundError (WinError 3; path length 496)
FAILED tests/optim/test_pareto_run.py::test_interrupted_f2_report_can_be_retried_from_the_same_costed_ledger | FileNotFoundError (WinError 3; path length 496)
FAILED tests/optim/test_pareto_run.py::test_concurrent_c0_registration_and_paid_completion_survive | FileNotFoundError (WinError 3; path length 496)
FAILED tests/optim/test_pareto_run.py::test_newer_root_basis_cannot_replace_historical_case[True-True] | FileNotFoundError (WinError 3; path length 496)
FAILED tests/optim/test_pareto_run.py::test_interrupted_weight_rerender_identifies_old_report_and_realigns | FileNotFoundError (WinError 3; path length 496)
FAILED tests/optim/test_pareto_run.py::test_first_historical_report_uses_checked_m2_source_paths | FileNotFoundError (WinError 3; path length 496)
FAILED tests/optim/test_pareto_run.py::test_old_report_keeps_its_front_identity_when_source_archive_is_unavailable | FileNotFoundError (WinError 3; path length 496)
FAILED tests/optim/test_pareto_run.py::test_d12_stage_count_uses_the_declared_typed_column_member | FileNotFoundError (WinError 3; path length 496)
FAILED tests/optim/test_scenario_evidence.py::test_receipt_pins_matrix_and_reloads_without_new_assessment | FileNotFoundError (WinError 3; path length 546)
FAILED tests/optim/test_scenario_evidence.py::test_distinct_source_and_target_receipt_survives_replacement | FileNotFoundError (WinError 3; path length 566)
FAILED tests/optim/test_scenario_evidence.py::test_all_three_tolerances_change_observed_feasibility_and_report_choices | FileNotFoundError (WinError 3; path length 564)
FAILED tests/optim/test_scenario_evidence.py::test_previous_native_receipt_is_retrievable_without_inheriting_old_acceptance | FileNotFoundError (WinError 3; path length 566)
FAILED tests/optim/test_scenario_evidence.py::test_qualified_study_keeps_its_original_bytes_through_portable_w9_receipt | FileNotFoundError (WinError 3; path length 570)
FAILED tests/optim/test_scenario_evidence.py::test_scoped_tray_receipt_replays_the_verified_e1_configuration[C0-0.2] | FileNotFoundError (Errno 2; path length 260) | not in 458b060's entry; named in 31.1, item 4
FAILED tests/optim/test_scenario_evidence.py::test_scoped_tray_receipt_replays_the_verified_e1_configuration[C0-0.3] | FileNotFoundError (Errno 2; path length 260) | not in 458b060's entry; named in 31.1, item 4
FAILED tests/optim/test_scenario_evidence.py::test_genuine_lost_cold_save_reports_only_its_ledger_subtotal_through_f2 | FileNotFoundError (WinError 3; path length 518)
FAILED tests/optim/test_scenario_evidence.py::test_received_legacy_time_binds_original_pre_run_code_and_ledger[567b0d5feb8dc8adca0cbb40ed920888e5f6ad1a663f281afb2d5a375b7ae637-0.4-e1_candidate-True] | FileNotFoundError (Errno 2; path length 262)
FAILED tests/optim/test_scenario_evidence.py::test_received_legacy_time_binds_original_pre_run_code_and_ledger[d9b81af864a84f755e9ea381429b651daef2faf0b21241f0310b3c1b2eb75cf9-0.4-e1_candidate-True] | FileNotFoundError (Errno 2; path length 262)
FAILED tests/optim/test_scenario_run.py::test_recost_from_reported_case_then_reuse_without_another_calculation | FileNotFoundError (WinError 3; path length 266)
FAILED tests/optim/test_scenario_run.py::test_unfunded_e2_is_deferred_without_new_attempt_or_solve[absent] | FileNotFoundError (WinError 3; path length 266)
FAILED tests/optim/test_scenario_run.py::test_unfunded_e2_is_deferred_without_new_attempt_or_solve[reserved] | FileNotFoundError (WinError 3; path length 266)
FAILED tests/optim/test_scenario_run.py::test_unfunded_e2_is_deferred_without_new_attempt_or_solve[wrong_readiness] | FileNotFoundError (WinError 3; path length 266)
FAILED tests/optim/test_scenario_run.py::test_unfunded_e2_is_deferred_without_new_attempt_or_solve[stop] | FileNotFoundError (WinError 3; path length 266)
FAILED tests/optim/test_scenario_run.py::test_altered_or_wrong_case_packet_cannot_supply_a_stage_result | FileNotFoundError (WinError 3; path length 498)
FAILED tests/optim/test_scenario_run.py::test_normal_native_import_and_persistent_consumer_without_a_native_allowance | FileNotFoundError (WinError 3; path length 266)
FAILED tests/optim/test_scenario_run.py::test_conflicting_attempt_and_foreign_or_unknown_request_preserve_history | FileNotFoundError (WinError 3; path length 266)
FAILED tests/optim/test_scenario_run.py::test_all_missing_stage_data_are_visible_and_changed_generation_refuses | FileNotFoundError (WinError 3; path length 498)
FAILED tests/optim/test_scenario_run.py::test_old_front_refuses_a_newly_installed_presentation | FileNotFoundError (WinError 3; path length 266)
FAILED tests/optim/test_scenario_run.py::test_recover_interrupted_import_and_keep_first_observation | AssertionError [Q6]
FAILED tests/optim/test_scenario_run.py::test_elapsed_work_can_spend_the_reserved_interval_before_recost | FileNotFoundError (WinError 3; path length 266)
FAILED tests/optim/test_scenario_run.py::test_subject_from_other_case_and_substituted_economics_are_not_reused | FileNotFoundError (WinError 3; path length 266)
FAILED tests/optim/test_scenario_run.py::test_time_release_covers_all_unassessed_tied_candidates | FileNotFoundError (WinError 3; path length 266)
FAILED tests/optim/test_scenario_run.py::test_busy_source_and_replaced_relevant_register_cannot_publish | FileNotFoundError (WinError 3; path length 266)
FAILED tests/optim/test_scenario_run.py::test_empty_verified_cohort_costs_nothing | FileNotFoundError (WinError 3; path length 498)
FAILED tests/optim/test_scenario_run.py::test_an_authenticated_read_of_the_wrong_stage_count_cannot_be_admitted | FileNotFoundError (WinError 3; path length 266)
FAILED tests/optim/test_scenario_run.py::test_matching_numerics_cannot_admit_a_substituted_first_economic_plan | FileNotFoundError (WinError 3; path length 266)
FAILED tests/optim/test_scenario_run.py::test_scoped_e2_reuse_needs_no_design_basis_or_second_assessment | FileNotFoundError (WinError 3; path length 266)
FAILED tests/optim/test_scenario_run.py::test_unproved_historical_register_keeps_a_missing_source_record | FileNotFoundError (WinError 3; path length 498)
FAILED tests/optim/test_scenario_run.py::test_native_packet_cannot_become_two_measurements_and_distinct_run_is_retained | FileNotFoundError (WinError 3; path length 266)
FAILED tests/optim/test_scenario_run.py::test_interrupted_e2_has_item_time_and_only_unfinished_cost_on_retry | AssertionError [Q7]
FAILED tests/optim/test_scenario_run.py::test_pinned_packet_restoration_and_private_snapshot_survive_external_disappearance | FileNotFoundError (WinError 3; path length 266)
FAILED tests/optim/test_scenario_run.py::test_last_physical_recheck_preserves_sealed_attempt_after_replacement | FileNotFoundError (WinError 3; path length 266)
FAILED tests/optim/test_scenario_run.py::test_sealed_e2_with_interrupted_timing_keeps_its_charge_and_unknown_duration | AssertionError [Q8]
FAILED tests/optim/test_scenario_run.py::test_overlapping_native_import_retries_one_measured_source | AssertionError [Q9]
FAILED tests/optim/test_scenario_run.py::test_f2_and_offline_reuse_keep_an_unproven_old_e2_attempt_unassessed | FileNotFoundError (WinError 206; path length 252)
FAILED tests/optim/test_scenario_run.py::test_real_observer_through_phase_one_f1_native_inventory_w9_and_f2 | FileNotFoundError (WinError 3; path length 518)
FAILED tests/optim/test_scenario_run.py::test_dispatcher_reconstructs_full_study_binding_from_signed_tray_control | FileNotFoundError (WinError 3; path length 276)
FAILED tests/optim/test_scenario_run.py::test_full_study_register_dispatches_only_the_free_condenser_comparison | FileNotFoundError (WinError 3; path length 498)
ERROR tests/optim/test_capex_gap_reporting.py::test_w9_and_first_f2_refuse_c0_reassignment_after_a_proven_scope[same-bytes-another-path] | FileNotFoundError (WinError 3; path length 266)
ERROR tests/optim/test_capex_gap_reporting.py::test_w9_and_first_f2_refuse_c0_reassignment_after_a_proven_scope[different-bytes-and-path] | FileNotFoundError (WinError 3; path length 266)
ERROR tests/optim/test_capex_gap_reporting.py::test_first_f2_and_w9_read_relocated_w9_register_under_its_original_identity[all] | FileNotFoundError (WinError 3; path length 266)
ERROR tests/optim/test_capex_gap_reporting.py::test_first_f2_and_w9_read_relocated_w9_register_under_its_original_identity[digest] | FileNotFoundError (WinError 3; path length 266)
ERROR tests/optim/test_capex_gap_reporting.py::test_first_f2_and_w9_read_relocated_w9_register_under_its_original_identity[neither] | FileNotFoundError (WinError 3; path length 266)
ERROR tests/optim/test_capex_gap_reporting.py::test_unrelated_w9_scope_does_not_supply_register_evidence | FileNotFoundError (WinError 3; path length 266)
```

- The skipped tests (29.1, item 4; 31.1, item 7), as pytest 9.2.0 prints them with `-rs --no-fold-skipped`: one line per test, its full name, then ` - ` and its reason, which pytest begins with `Skipped: `.

```text
SKIPPED tests/optim/test_full_study_store_regression_receipt.py::test_historical_science_is_preserved_and_the_one_use_account_stays_ineligible - Skipped: archived first-E1 receipt is absent from this checkout
SKIPPED tests/optim/test_nominal_report.py::test_local_renderer_brushes_linked_subjects_and_resets - Skipped: the optional Node CLI is needed to exercise the client-side brushes
SKIPPED tests/optim/test_nominal_report.py::test_reactor_shell_pair_survives_missing_plant_capex_and_no_front[qualified_staging] - Skipped: additional integration case requires the locally staged qualification register
SKIPPED tests/optim/test_screening_engine.py::test_the_chain_engine_equals_the_bench_engine_on_the_stored_bench_point - Skipped: the stored bench point (row S1 and run 6's base folder) is not on this machine
SKIPPED tests/optim/test_spec_loop_command.py::test_agents_on_without_the_harness_is_refused_before_any_stage - Skipped: B-S2's harness is on this tree (an integrated tree): the refusal it tests cannot happen here (amendment 12, 12.3, B-S1, item 7)
SKIPPED tests/paper/test_pack_run.py::test_a_link_inside_the_folder_is_refused - Skipped: this machine does not let the test make a symbolic link
```

### 8503fe8 (with `-rfEs --no-fold-skipped --tb=line`): 10338 passed, 123 failed, 6 skipped, 6 errors

- Commit: 8503fe8eaebed4f430e7e4146877b90dcbeb8139, the head of `sprint/int-gen-1` at 10:49 UTC on 3 Dec and still at 11:38 UTC: the build of 41.2, item 4, made at 10:20:35 UTC as a night build. It is eight merges, committed 10:20:28 to 10:20:35 UTC, of `sprint/dec7` at d1715cc and of `sprint/a-s1-launcher` at b66e268, `sprint/a-s2-screening-capex` at 4b3d44e, `sprint/a-s3-correction` at 724f3af, `sprint/b-s1-spec-loop` at fe1fb76, `sprint/p-s1-paper-tools` at 5f9d89f, `sprint/c-r-rehearsal` at dc02183 and `sprint/r-s1-steps` at 035aa49; their messages say the suites of this build run on machine C. It holds 9c49c86 (`git merge-base --is-ancestor`), with 57 commits since then that are not merges. It holds B-S1's test fix 1a6c72b and C-R's 6c05efb (`git merge-base --is-ancestor`). No file under `sketch2sim` differs from 9c49c86. pytest used its default temp folder, `C:\Users\JSP\AppData\Local\Temp\pytest-of-JSP\pytest-160` as the messages show. `git status` of the run folder: detached at that commit and clean, before and after the run.
- Flags: `-rfEs --no-fold-skipped --tb=line`, without `--basetemp`.
- Read before the run (fetch at 10:49 UTC): `sprint/dec7` at 1cfab82, with amendment 41, which does not tell the suite runner to stop (see "Decisions received"). Read during the run, at the timer (fetch at 11:23 UTC): `sprint/dec7` still at 1cfab82, no new amendment. At the fetch after the run (11:38 UTC), `sprint/dec7` was still at 1cfab82.
- C-R's marker `logs\notes_C\HYSYS_IN_USE_C-R.md`: absent at 10:50 UTC, and at 11:23 UTC during the run. No other Python process was running on machine C when the run started (process list, read at 10:50 UTC).
- `tools\bench\cs4_settings\optim_settings.xlsx`: it exists in the run folder, and git tracks it at this commit (checked at 10:50 UTC).
- Start: 2026-12-03 10:50:08 UTC. End: 2026-12-03 11:34:49 UTC. Both read from the clock by the command line.
- pytest's last line: `123 failed, 10338 passed, 6 skipped, 257 warnings, 6 errors in 2675.81s (0:44:35)`. Exit code 1. Tests counted: 10473, the same number as in 9c49c86: one failed test fewer and one passed test more; skipped and errors are unchanged. The run shows no xfailed, xpassed or deselected test.
- Against the last result, 9c49c86 (the build before; a build for part tests since 41.2, item 2):
  - New failures: none.
  - New errors: none.
  - Gone: 1, `tests/optim/test_spec_loop_web_step.py::test_without_c_rs_wrapper_web_is_refused`, which failed on 3fc8dc1 and 9c49c86 with `assert 8 == 2` (38.1, items 6 and 7). Here it is neither in the list of failed and erring tests nor in the list of skipped tests, and the run shows no deselected test, so it passed. B-S1's fix of that test, 1a6c72b (40.2, item 4), is in this build (41.2, item 4).
  - Changed: none. The other 129 are the same tests as in 9c49c86, with the same status and exception class. Two `AssertionError` texts differ from 9c49c86 only in parts that change from run to run: the temp folder's number (`pytest-148` there, `pytest-160` here) and the address of an object. These are Q7 and Q9.
  - So no test fails or errs here that did not fail or err on 9c49c86.
- Against 458b060's entry and the two tests of 31.1, item 4 (24.5, item 6; 31.1, item 4). This is this runner's comparison of the lists; it judges nothing and reads no `PARTS.md`.
  - Failed or erring here and not in 458b060's entry: 2 failed tests, the two that 31.1, item 4, names; no error. How each ends: `tests/optim/test_scenario_evidence.py::test_scoped_tray_receipt_replays_the_verified_e1_configuration[C0-0.2]`: `FileNotFoundError: [Errno 2] No such file or directory`, raised at `tempfile.py:255` of Python 3.13; the path it names is 260 characters long and lies under pytest's temp folder, `C:\Users\JSP\AppData\Local\Temp\pytest-of-JSP\pytest-160\`. `[C0-0.3]`: the same error, raised at the same place; its path is 260 characters long, under the same temp folder.
  - `tests/optim/test_spec_loop_web_step.py::test_without_c_rs_wrapper_web_is_refused`, the third such test on 3fc8dc1 and 9c49c86, is not among them: it passed here (see "Gone" above).
  - In 458b060's entry and neither failed nor erring here: 2, the same two as on efd0b15 to 9c49c86: `tests/optim/test_agents_basis.py::test_until_the_fold_is_built_each_return_found_stops_by_d0s_name` and `tests/optim/test_run_search.py::test_a_flat_plain_base_end_to_end_through_f1_and_f2[True]`.
- Skipped: 6, the same 6 tests as on 9c49c86, 3fc8dc1 and 11c0149, with the same reasons. Their list follows the list of failed and erring tests, at the end of this entry.
- The test files that this build changes against 9c49c86 (`git diff --name-only 9c49c86 8503fe8 -- tests/`, with the commit that touches each); it adds none. No test of these two files failed, erred or was skipped. This runner ran neither file alone and does not count their tests.
  - `tests/optim/test_spec_loop_web_step.py` (B-S1's 1a6c72b, the fix above).
  - `tests/optim/test_run_case.py` (C-R's 6c05efb, which also changes `tools/sprint/run_case.py`).
- Where they are. All 129 failed and erring tests (123 failed, 6 errors) are in `tests\optim`; none is in `tests\paper`. Of the 6 skipped, 5 are in `tests\optim` and 1 in `tests\paper`.

| File | 9c49c86: failed | 9c49c86: errors | 8503fe8: failed | 8503fe8: errors |
|---|---|---|---|---|
| tests/optim/test_capex_gap_reporting.py | 5 | 6 | 5 | 6 |
| tests/optim/test_m2_deferred_run3.py | 3 |  | 3 |  |
| tests/optim/test_m2_first_e1_attempt3.py | 1 |  | 1 |  |
| tests/optim/test_m2_first_e1_attestation.py | 5 |  | 5 |  |
| tests/optim/test_m2_first_e1_driver.py | 7 |  | 7 |  |
| tests/optim/test_m2_run6_evidence.py | 8 |  | 8 |  |
| tests/optim/test_nominal_report.py | 37 |  | 37 |  |
| tests/optim/test_pareto_run.py | 17 |  | 17 |  |
| tests/optim/test_scenario_evidence.py | 10 |  | 10 |  |
| tests/optim/test_scenario_run.py | 30 |  | 30 |  |
| tests/optim/test_spec_loop_web_step.py | 1 |  |  |  |
| Total | 124 | 6 | 123 | 6 |

- The exception at the end: `FileNotFoundError` 102 (96 failed, 6 errors); `AssertionError` 15; `sketch2sim.optim.m2_invocation.MissingSource` 12. The `FileNotFoundError` codes:
  - WinError 3: 94 (the paths named are 266 to 570 characters long; one message names no path);
  - Errno 2: 6 (four paths of 260 characters, two of 262);
  - WinError 206: 2 (252 characters).
- 105 of the 129 end in a `FileNotFoundError` or in an `AssertionError` that quotes WinError 3: the same 105 tests as on 9c49c86, 3fc8dc1, 11c0149 and 325d136. 104 of them name a path of 252 to 570 characters; one names no path (`tests/optim/test_m2_run6_evidence.py::test_verified_host_declarations_do_not_import_historical_science_into_m2`, WinError 3 at `sketch2sim\optim\m2_invocation.py:76`).
- The `AssertionError` texts. They are numbered within this entry, cut at the first 200 characters and taken from the E lines of the final exception; `\n` stands for a line break.

```text
Q1 (4: 1 failed at tests\optim\test_m2_first_e1_attestation.py:451, 1 failed at tests\optim\test_m2_first_e1_attestation.py:610, 1 failed at tests\optim\test_m2_first_e1_attestation.py:633, 1 failed at tests\optim\test_m2_first_e1_attestation.py:696): AssertionError: first-e1: Run 6 historical acceptance is retained; unqualified M2 planning source: sketch2sim/optim/completion_exec.py
Q2 (3: 3 failed at tests\optim\test_m2_deferred_run3.py:231): AssertionError: Traceback (most recent call last):\n  File "C:\work\wt_c_suites_run\tests\optim\test_m2_deferred_run3.py", line 15, in <module>\n    import pytest\nModuleNotFoundError: No module named
Q3 (2: 1 failed at tests\optim\test_m2_run6_evidence.py:678, 1 failed at tests\optim\test_m2_run6_evidence.py:694): AssertionError: Regex pattern did not match.\nExpected regex: 'unqualified M2 planning source: sketch2sim/optim/spec_manifest.py'\nActual message: 'Run 6 historical acceptance is retained; unqualified
Q4 (1: 1 failed at tests\optim\test_m2_first_e1_attestation.py:549): AssertionError: assert 'fresh paid evaluation on an empty ledger' in 'first-e1: Run 6 historical acceptance is retained; unqualified M2 planning source: sketch2sim/optim/completion_exec.py\n'\n+  wher
Q5 (1: 1 failed at tests\optim\test_m2_run4_evidence.py:1061): AssertionError: assert 'D15 accepted-base identity' in 'first-e1: Run 6 historical acceptance is retained; unqualified M2 planning source: sketch2sim/optim/completion_exec.py\n'\n+  where 'first-e1: R
Q6 (1: 1 failed at tests\optim\test_scenario_run.py:402): AssertionError: Regex pattern did not match.\nExpected regex: 'fixture interruption'\nActual message: "[WinError 3] 系统找不到指定的路径。: 'C:\\\\Users\\\\JSP\\\\AppData\\\\Local\\\\Temp\\\\pytest-of-JSP\\\\pyt
Q7 (1: 1 failed at tests\optim\test_scenario_run.py:724): AssertionError: Regex pattern did not match.\nExpected regex: 'did not return'\nActual message: "[WinError 3] 系统找不到指定的路径。: 'C:\\\\Users\\\\JSP\\\\AppData\\\\Local\\\\Temp\\\\pytest-of-JSP\\\\pytest-16
Q8 (1: 1 failed at tests\optim\test_scenario_run.py:829): AssertionError: Regex pattern did not match.\nExpected regex: 'completion time'\nActual message: "[WinError 3] 系统找不到指定的路径。: 'C:\\\\Users\\\\JSP\\\\AppData\\\\Local\\\\Temp\\\\pytest-of-JSP\\\\pytest-1
Q9 (1: 1 failed at tests\optim\test_scenario_run.py:867): assert False\n+  where False = wait(timeout=15)\n+    where wait = <threading.Event at 0x2dcd49fd490: unset>.wait
```

- Every failed test and every error, by its full name, with its exception and the quote of an `AssertionError`. "new" marks a test that did not fail or err in 9c49c86; no line here has it. "not in 458b060's entry" marks a test that 458b060's entry does not hold, with the amendment that names it.

```text
FAILED tests/optim/test_capex_gap_reporting.py::test_f2_and_w9_identify_the_same_search_register_and_replay_it | FileNotFoundError (WinError 3; path length 486)
FAILED tests/optim/test_capex_gap_reporting.py::test_later_gap_in_an_unpinned_run_root_cannot_establish_search_evidence | FileNotFoundError (WinError 3; path length 518)
FAILED tests/optim/test_capex_gap_reporting.py::test_legacy_no_gap_still_reports_and_refuses_a_later_addition | FileNotFoundError (WinError 3; path length 486)
FAILED tests/optim/test_capex_gap_reporting.py::test_legacy_w9_replays_a_sealed_assessment_after_a_later_gap | FileNotFoundError (WinError 3; path length 266)
FAILED tests/optim/test_capex_gap_reporting.py::test_a_gap_present_at_the_original_search_survives_w9_only_recovery | FileNotFoundError (WinError 3; path length 266)
FAILED tests/optim/test_m2_deferred_run3.py::test_fresh_process_import_boundary[first-e1] | AssertionError [Q2]
FAILED tests/optim/test_m2_deferred_run3.py::test_fresh_process_import_boundary[verify-first] | AssertionError [Q2]
FAILED tests/optim/test_m2_deferred_run3.py::test_fresh_process_import_boundary[producer-first] | AssertionError [Q2]
FAILED tests/optim/test_m2_first_e1_attempt3.py::test_third_science_and_m2_spend_the_same_c0_point_only_once | sketch2sim.optim.m2_invocation.MissingSource
FAILED tests/optim/test_m2_first_e1_attestation.py::test_public_one_paid_first_only_and_cross_study_import_and_repeat_refused | AssertionError [Q1]
FAILED tests/optim/test_m2_first_e1_attestation.py::test_ledger_inserted_after_preflight_is_rejected_under_its_lease | AssertionError [Q4]
FAILED tests/optim/test_m2_first_e1_attestation.py::test_unrelated_input_name_preserves_ordinary_run6_public_evaluation | AssertionError [Q1]
FAILED tests/optim/test_m2_first_e1_attestation.py::test_paid_comparison_uses_freshly_audited_readings | AssertionError [Q1]
FAILED tests/optim/test_m2_first_e1_attestation.py::test_ordinary_c0_writer_cannot_enter_during_paid_evaluation_or_terminal_accounting | AssertionError [Q1]
FAILED tests/optim/test_m2_first_e1_driver.py::test_first_e1_public_owner_pays_once_and_separate_terminal_can_only_read | sketch2sim.optim.m2_invocation.MissingSource
FAILED tests/optim/test_m2_first_e1_driver.py::test_stale_or_foreign_context_and_tampered_producer_do_not_reach_a_session | sketch2sim.optim.m2_invocation.MissingSource
FAILED tests/optim/test_m2_first_e1_driver.py::test_fixed_structure_refusal_keeps_no_paid_call | sketch2sim.optim.m2_invocation.MissingSource
FAILED tests/optim/test_m2_first_e1_driver.py::test_recovery_cap_evidence_identifies_the_observed_reset_event | sketch2sim.optim.m2_invocation.MissingSource
FAILED tests/optim/test_m2_first_e1_driver.py::test_session_must_be_the_registered_object_before_open_or_spend | sketch2sim.optim.m2_invocation.MissingSource
FAILED tests/optim/test_m2_first_e1_driver.py::test_similar_material_objects_cannot_replace_the_single_authorized_grant | sketch2sim.optim.m2_invocation.MissingSource
FAILED tests/optim/test_m2_first_e1_driver.py::test_measured_heater_duty_difference_preserves_the_negative_paid_row | sketch2sim.optim.m2_invocation.MissingSource
FAILED tests/optim/test_m2_run6_evidence.py::test_only_producer_base_and_registered_inputs_can_supply_the_study | sketch2sim.optim.m2_invocation.MissingSource
FAILED tests/optim/test_m2_run6_evidence.py::test_two_public_standin_purposes_preserve_d15_and_paid_accounting | AssertionError [Q5]
FAILED tests/optim/test_m2_run6_evidence.py::test_verified_host_declarations_do_not_import_historical_science_into_m2 | FileNotFoundError (WinError 3)
FAILED tests/optim/test_m2_run6_evidence.py::test_historical_verdict_is_independent_of_downstream_plan_compatibility | sketch2sim.optim.m2_invocation.MissingSource
FAILED tests/optim/test_m2_run6_evidence.py::test_exact_run6_planner_editions[old-catalogue-old-capex-first_e1] | sketch2sim.optim.m2_invocation.MissingSource
FAILED tests/optim/test_m2_run6_evidence.py::test_exact_run6_planner_editions[study-catalogue-study-capex-first_e1] | sketch2sim.optim.m2_invocation.MissingSource
FAILED tests/optim/test_m2_run6_evidence.py::test_changed_run6_planner_source_prevents_reconstruction[e1_wrong_source] | AssertionError [Q3]
FAILED tests/optim/test_m2_run6_evidence.py::test_a_later_unqualified_source_keeps_its_historical_verdict | AssertionError [Q3]
FAILED tests/optim/test_nominal_report.py::test_f1_to_f2_finished_report_with_measured_pairs[0] | FileNotFoundError (WinError 3; path length 486)
FAILED tests/optim/test_nominal_report.py::test_f1_to_f2_finished_report_with_measured_pairs[1] | FileNotFoundError (WinError 3; path length 486)
FAILED tests/optim/test_nominal_report.py::test_f1_to_f2_finished_report_with_measured_pairs[2] | FileNotFoundError (WinError 3; path length 486)
FAILED tests/optim/test_nominal_report.py::test_pre_phase_one_no_reference | FileNotFoundError (WinError 3; path length 486)
FAILED tests/optim/test_nominal_report.py::test_stale_f1_delivery_or_changed_ledger_cannot_replace_report | FileNotFoundError (WinError 3; path length 486)
FAILED tests/optim/test_nominal_report.py::test_report_only_finance_rerender_costs_no_solve_or_change_to_f1 | FileNotFoundError (WinError 3; path length 486)
FAILED tests/optim/test_nominal_report.py::test_foreign_cold_metrics_cannot_be_rendered_with_true_index | FileNotFoundError (WinError 3; path length 486)
FAILED tests/optim/test_nominal_report.py::test_w9_matrix_is_content_addressed_and_weight_rerender_preserves_it | FileNotFoundError (WinError 3; path length 486)
FAILED tests/optim/test_nominal_report.py::test_aggregate_only_historical_report_uses_f1_producing_identity | FileNotFoundError (WinError 3; path length 486)
FAILED tests/optim/test_nominal_report.py::test_reopened_terminal_with_no_new_rows_cannot_publish_a_finished_report | FileNotFoundError (WinError 3; path length 486)
FAILED tests/optim/test_nominal_report.py::test_external_candidate_attempt_and_selection_retrievable_from_published_receipt | FileNotFoundError (WinError 206; path length 252)
FAILED tests/optim/test_nominal_report.py::test_unknown_verified_emission_breakdown_remains_unknown_in_published_report | FileNotFoundError (WinError 3; path length 486)
FAILED tests/optim/test_nominal_report.py::test_unresolved_fronts_retain_the_actual_e3_pair_evidence[insufficient_calibration] | FileNotFoundError (WinError 3; path length 486)
FAILED tests/optim/test_nominal_report.py::test_unresolved_fronts_retain_the_actual_e3_pair_evidence[estimator_sensitive] | FileNotFoundError (WinError 3; path length 486)
FAILED tests/optim/test_nominal_report.py::test_unresolved_fronts_retain_the_actual_e3_pair_evidence[incomplete_evidence] | FileNotFoundError (WinError 3; path length 486)
FAILED tests/optim/test_nominal_report.py::test_report_status_distinguishes_an_old_intact_bundle_from_new_front_and_retry | FileNotFoundError (WinError 3; path length 486)
FAILED tests/optim/test_nominal_report.py::test_bound_prior_sources_survive_a_later_base_and_reject_unrelated_current_inputs | FileNotFoundError (WinError 3; path length 486)
FAILED tests/optim/test_nominal_report.py::test_direct_historical_source_bytes_require_independent_producing_pins | FileNotFoundError (WinError 3; path length 486)
FAILED tests/optim/test_nominal_report.py::test_rendered_native_conventions_from_a_real_f1_front_and_stored_w9_attempts[-2.5-True] | FileNotFoundError (Errno 2; path length 260)
FAILED tests/optim/test_nominal_report.py::test_rendered_native_conventions_from_a_real_f1_front_and_stored_w9_attempts[200.0-False] | FileNotFoundError (Errno 2; path length 260)
FAILED tests/optim/test_nominal_report.py::test_recheck_only_relevant_c0_claims_at_the_report_commit[producer_base_key] | FileNotFoundError (WinError 3; path length 486)
FAILED tests/optim/test_nominal_report.py::test_recheck_only_relevant_c0_claims_at_the_report_commit[selected_snapshot] | FileNotFoundError (WinError 3; path length 486)
FAILED tests/optim/test_nominal_report.py::test_recheck_only_relevant_c0_claims_at_the_report_commit[unrelated_invocation] | FileNotFoundError (WinError 3; path length 486)
FAILED tests/optim/test_nominal_report.py::test_c0_can_replace_its_manifest_while_f2_reads_the_open_generation | FileNotFoundError (WinError 3; path length 486)
FAILED tests/optim/test_nominal_report.py::test_archived_legacy_sources_remain_available_on_a_frozen_weight_only_presentation | FileNotFoundError (WinError 3; path length 486)
FAILED tests/optim/test_nominal_report.py::test_report_status_rechecks_original_case_with_intact_delivered_copies[replaced] | FileNotFoundError (WinError 3; path length 486)
FAILED tests/optim/test_nominal_report.py::test_report_status_rechecks_original_case_with_intact_delivered_copies[missing] | FileNotFoundError (WinError 3; path length 486)
FAILED tests/optim/test_nominal_report.py::test_report_status_rechecks_original_case_with_intact_delivered_copies[earlier_receipt] | FileNotFoundError (WinError 3; path length 486)
FAILED tests/optim/test_nominal_report.py::test_actual_report_names_weight_convention_and_arithmetic_coverage | FileNotFoundError (WinError 3; path length 486)
FAILED tests/optim/test_nominal_report.py::test_regular_report_lists_every_linear_only_subject_and_affected_objective | FileNotFoundError (WinError 3; path length 486)
FAILED tests/optim/test_nominal_report.py::test_cold_negative_slack_keeps_its_sign_and_units_at_zero_official_width | FileNotFoundError (WinError 3; path length 486)
FAILED tests/optim/test_nominal_report.py::test_report_and_basis_show_the_estimate_bound_to_the_stored_study | FileNotFoundError (WinError 3; path length 486)
FAILED tests/optim/test_nominal_report.py::test_reactor_shell_pair_survives_missing_plant_capex_and_no_front[representative] | FileNotFoundError (WinError 3; path length 500)
FAILED tests/optim/test_nominal_report.py::test_reactor_shell_pair_survives_missing_plant_capex_and_no_front[historical] | FileNotFoundError (WinError 3; path length 500)
FAILED tests/optim/test_nominal_report.py::test_reactor_shell_pair_survives_missing_plant_capex_and_no_front[gap_source] | FileNotFoundError (WinError 3; path length 500)
FAILED tests/optim/test_nominal_report.py::test_reactor_shell_pair_survives_missing_plant_capex_and_no_front[wrong_ratio] | FileNotFoundError (WinError 3; path length 500)
FAILED tests/optim/test_nominal_report.py::test_reactor_shell_pair_survives_missing_plant_capex_and_no_front[hydraulic_source] | FileNotFoundError (WinError 3; path length 500)
FAILED tests/optim/test_pareto_run.py::test_finish_and_repeat_stopped_e3[0] | FileNotFoundError (WinError 3; path length 496)
FAILED tests/optim/test_pareto_run.py::test_finish_and_repeat_stopped_e3[1] | FileNotFoundError (WinError 3; path length 496)
FAILED tests/optim/test_pareto_run.py::test_finish_and_repeat_stopped_e3[2] | FileNotFoundError (WinError 3; path length 496)
FAILED tests/optim/test_pareto_run.py::test_cli_reports_the_estimate_used_by_f2[None] | FileNotFoundError (WinError 3; path length 496)
FAILED tests/optim/test_pareto_run.py::test_cli_reports_the_estimate_used_by_f2[verified] | FileNotFoundError (WinError 3; path length 496)
FAILED tests/optim/test_pareto_run.py::test_cli_reports_the_estimate_used_by_f2[research] | FileNotFoundError (WinError 3; path length 496)
FAILED tests/optim/test_pareto_run.py::test_early_budget_and_reopened_search_are_distinct | FileNotFoundError (WinError 3; path length 496)
FAILED tests/optim/test_pareto_run.py::test_weight_only_cli_uses_named_c0_snapshot_for_legacy_record | FileNotFoundError (WinError 3; path length 496)
FAILED tests/optim/test_pareto_run.py::test_missing_f2_source_retains_verified_f1_and_retries | FileNotFoundError (WinError 3; path length 496)
FAILED tests/optim/test_pareto_run.py::test_reads_d12_edits_from_the_producing_base_only | FileNotFoundError (WinError 3; path length 496)
FAILED tests/optim/test_pareto_run.py::test_interrupted_f2_report_can_be_retried_from_the_same_costed_ledger | FileNotFoundError (WinError 3; path length 496)
FAILED tests/optim/test_pareto_run.py::test_concurrent_c0_registration_and_paid_completion_survive | FileNotFoundError (WinError 3; path length 496)
FAILED tests/optim/test_pareto_run.py::test_newer_root_basis_cannot_replace_historical_case[True-True] | FileNotFoundError (WinError 3; path length 496)
FAILED tests/optim/test_pareto_run.py::test_interrupted_weight_rerender_identifies_old_report_and_realigns | FileNotFoundError (WinError 3; path length 496)
FAILED tests/optim/test_pareto_run.py::test_first_historical_report_uses_checked_m2_source_paths | FileNotFoundError (WinError 3; path length 496)
FAILED tests/optim/test_pareto_run.py::test_old_report_keeps_its_front_identity_when_source_archive_is_unavailable | FileNotFoundError (WinError 3; path length 496)
FAILED tests/optim/test_pareto_run.py::test_d12_stage_count_uses_the_declared_typed_column_member | FileNotFoundError (WinError 3; path length 496)
FAILED tests/optim/test_scenario_evidence.py::test_receipt_pins_matrix_and_reloads_without_new_assessment | FileNotFoundError (WinError 3; path length 546)
FAILED tests/optim/test_scenario_evidence.py::test_distinct_source_and_target_receipt_survives_replacement | FileNotFoundError (WinError 3; path length 566)
FAILED tests/optim/test_scenario_evidence.py::test_all_three_tolerances_change_observed_feasibility_and_report_choices | FileNotFoundError (WinError 3; path length 564)
FAILED tests/optim/test_scenario_evidence.py::test_previous_native_receipt_is_retrievable_without_inheriting_old_acceptance | FileNotFoundError (WinError 3; path length 566)
FAILED tests/optim/test_scenario_evidence.py::test_qualified_study_keeps_its_original_bytes_through_portable_w9_receipt | FileNotFoundError (WinError 3; path length 570)
FAILED tests/optim/test_scenario_evidence.py::test_scoped_tray_receipt_replays_the_verified_e1_configuration[C0-0.2] | FileNotFoundError (Errno 2; path length 260) | not in 458b060's entry; named in 31.1, item 4
FAILED tests/optim/test_scenario_evidence.py::test_scoped_tray_receipt_replays_the_verified_e1_configuration[C0-0.3] | FileNotFoundError (Errno 2; path length 260) | not in 458b060's entry; named in 31.1, item 4
FAILED tests/optim/test_scenario_evidence.py::test_genuine_lost_cold_save_reports_only_its_ledger_subtotal_through_f2 | FileNotFoundError (WinError 3; path length 518)
FAILED tests/optim/test_scenario_evidence.py::test_received_legacy_time_binds_original_pre_run_code_and_ledger[567b0d5feb8dc8adca0cbb40ed920888e5f6ad1a663f281afb2d5a375b7ae637-0.4-e1_candidate-True] | FileNotFoundError (Errno 2; path length 262)
FAILED tests/optim/test_scenario_evidence.py::test_received_legacy_time_binds_original_pre_run_code_and_ledger[d9b81af864a84f755e9ea381429b651daef2faf0b21241f0310b3c1b2eb75cf9-0.4-e1_candidate-True] | FileNotFoundError (Errno 2; path length 262)
FAILED tests/optim/test_scenario_run.py::test_recost_from_reported_case_then_reuse_without_another_calculation | FileNotFoundError (WinError 3; path length 266)
FAILED tests/optim/test_scenario_run.py::test_unfunded_e2_is_deferred_without_new_attempt_or_solve[absent] | FileNotFoundError (WinError 3; path length 266)
FAILED tests/optim/test_scenario_run.py::test_unfunded_e2_is_deferred_without_new_attempt_or_solve[reserved] | FileNotFoundError (WinError 3; path length 266)
FAILED tests/optim/test_scenario_run.py::test_unfunded_e2_is_deferred_without_new_attempt_or_solve[wrong_readiness] | FileNotFoundError (WinError 3; path length 266)
FAILED tests/optim/test_scenario_run.py::test_unfunded_e2_is_deferred_without_new_attempt_or_solve[stop] | FileNotFoundError (WinError 3; path length 266)
FAILED tests/optim/test_scenario_run.py::test_altered_or_wrong_case_packet_cannot_supply_a_stage_result | FileNotFoundError (WinError 3; path length 498)
FAILED tests/optim/test_scenario_run.py::test_normal_native_import_and_persistent_consumer_without_a_native_allowance | FileNotFoundError (WinError 3; path length 266)
FAILED tests/optim/test_scenario_run.py::test_conflicting_attempt_and_foreign_or_unknown_request_preserve_history | FileNotFoundError (WinError 3; path length 266)
FAILED tests/optim/test_scenario_run.py::test_all_missing_stage_data_are_visible_and_changed_generation_refuses | FileNotFoundError (WinError 3; path length 498)
FAILED tests/optim/test_scenario_run.py::test_old_front_refuses_a_newly_installed_presentation | FileNotFoundError (WinError 3; path length 266)
FAILED tests/optim/test_scenario_run.py::test_recover_interrupted_import_and_keep_first_observation | AssertionError [Q6]
FAILED tests/optim/test_scenario_run.py::test_elapsed_work_can_spend_the_reserved_interval_before_recost | FileNotFoundError (WinError 3; path length 266)
FAILED tests/optim/test_scenario_run.py::test_subject_from_other_case_and_substituted_economics_are_not_reused | FileNotFoundError (WinError 3; path length 266)
FAILED tests/optim/test_scenario_run.py::test_time_release_covers_all_unassessed_tied_candidates | FileNotFoundError (WinError 3; path length 266)
FAILED tests/optim/test_scenario_run.py::test_busy_source_and_replaced_relevant_register_cannot_publish | FileNotFoundError (WinError 3; path length 266)
FAILED tests/optim/test_scenario_run.py::test_empty_verified_cohort_costs_nothing | FileNotFoundError (WinError 3; path length 498)
FAILED tests/optim/test_scenario_run.py::test_an_authenticated_read_of_the_wrong_stage_count_cannot_be_admitted | FileNotFoundError (WinError 3; path length 266)
FAILED tests/optim/test_scenario_run.py::test_matching_numerics_cannot_admit_a_substituted_first_economic_plan | FileNotFoundError (WinError 3; path length 266)
FAILED tests/optim/test_scenario_run.py::test_scoped_e2_reuse_needs_no_design_basis_or_second_assessment | FileNotFoundError (WinError 3; path length 266)
FAILED tests/optim/test_scenario_run.py::test_unproved_historical_register_keeps_a_missing_source_record | FileNotFoundError (WinError 3; path length 498)
FAILED tests/optim/test_scenario_run.py::test_native_packet_cannot_become_two_measurements_and_distinct_run_is_retained | FileNotFoundError (WinError 3; path length 266)
FAILED tests/optim/test_scenario_run.py::test_interrupted_e2_has_item_time_and_only_unfinished_cost_on_retry | AssertionError [Q7]
FAILED tests/optim/test_scenario_run.py::test_pinned_packet_restoration_and_private_snapshot_survive_external_disappearance | FileNotFoundError (WinError 3; path length 266)
FAILED tests/optim/test_scenario_run.py::test_last_physical_recheck_preserves_sealed_attempt_after_replacement | FileNotFoundError (WinError 3; path length 266)
FAILED tests/optim/test_scenario_run.py::test_sealed_e2_with_interrupted_timing_keeps_its_charge_and_unknown_duration | AssertionError [Q8]
FAILED tests/optim/test_scenario_run.py::test_overlapping_native_import_retries_one_measured_source | AssertionError [Q9]
FAILED tests/optim/test_scenario_run.py::test_f2_and_offline_reuse_keep_an_unproven_old_e2_attempt_unassessed | FileNotFoundError (WinError 206; path length 252)
FAILED tests/optim/test_scenario_run.py::test_real_observer_through_phase_one_f1_native_inventory_w9_and_f2 | FileNotFoundError (WinError 3; path length 518)
FAILED tests/optim/test_scenario_run.py::test_dispatcher_reconstructs_full_study_binding_from_signed_tray_control | FileNotFoundError (WinError 3; path length 276)
FAILED tests/optim/test_scenario_run.py::test_full_study_register_dispatches_only_the_free_condenser_comparison | FileNotFoundError (WinError 3; path length 498)
ERROR tests/optim/test_capex_gap_reporting.py::test_w9_and_first_f2_refuse_c0_reassignment_after_a_proven_scope[same-bytes-another-path] | FileNotFoundError (WinError 3; path length 266)
ERROR tests/optim/test_capex_gap_reporting.py::test_w9_and_first_f2_refuse_c0_reassignment_after_a_proven_scope[different-bytes-and-path] | FileNotFoundError (WinError 3; path length 266)
ERROR tests/optim/test_capex_gap_reporting.py::test_first_f2_and_w9_read_relocated_w9_register_under_its_original_identity[all] | FileNotFoundError (WinError 3; path length 266)
ERROR tests/optim/test_capex_gap_reporting.py::test_first_f2_and_w9_read_relocated_w9_register_under_its_original_identity[digest] | FileNotFoundError (WinError 3; path length 266)
ERROR tests/optim/test_capex_gap_reporting.py::test_first_f2_and_w9_read_relocated_w9_register_under_its_original_identity[neither] | FileNotFoundError (WinError 3; path length 266)
ERROR tests/optim/test_capex_gap_reporting.py::test_unrelated_w9_scope_does_not_supply_register_evidence | FileNotFoundError (WinError 3; path length 266)
```

- The skipped tests (29.1, item 4; 31.1, item 7), as pytest 9.2.0 prints them with `-rs --no-fold-skipped`: one line per test, its full name, then ` - ` and its reason, which pytest begins with `Skipped: `.

```text
SKIPPED tests/optim/test_full_study_store_regression_receipt.py::test_historical_science_is_preserved_and_the_one_use_account_stays_ineligible - Skipped: archived first-E1 receipt is absent from this checkout
SKIPPED tests/optim/test_nominal_report.py::test_local_renderer_brushes_linked_subjects_and_resets - Skipped: the optional Node CLI is needed to exercise the client-side brushes
SKIPPED tests/optim/test_nominal_report.py::test_reactor_shell_pair_survives_missing_plant_capex_and_no_front[qualified_staging] - Skipped: additional integration case requires the locally staged qualification register
SKIPPED tests/optim/test_screening_engine.py::test_the_chain_engine_equals_the_bench_engine_on_the_stored_bench_point - Skipped: the stored bench point (row S1 and run 6's base folder) is not on this machine
SKIPPED tests/optim/test_spec_loop_command.py::test_agents_on_without_the_harness_is_refused_before_any_stage - Skipped: B-S2's harness is on this tree (an integrated tree): the refusal it tests cannot happen here (amendment 12, 12.3, B-S1, item 7)
SKIPPED tests/paper/test_pack_run.py::test_a_link_inside_the_folder_is_refused - Skipped: this machine does not let the test make a symbolic link
```

### 9c49c86 (with `-rfEs --no-fold-skipped --tb=line`): 10337 passed, 124 failed, 6 skipped, 6 errors

- Commit: 9c49c8605a873846b007649eec65fa76012a4760, the head of `sprint/int-gen-1` at 09:01 UTC on 3 Dec and still at 10:18 UTC: the build of 38.1, made at 08:51 as a night build (36.1, item 5 (3)). It is nine merges, committed 08:51:08 to 08:51:14 UTC, of `sprint/dec7` at a668338 and of `sprint/a-s1-launcher` at ac2c4cd, `sprint/a-s2-screening-capex` at c3318d5, `sprint/a-s3-correction` at cf80541, `sprint/b-s1-spec-loop` at 68f42f7, `sprint/b-s2-agents` at bb51d16, `sprint/p-s1-paper-tools` at b0bdce9, `sprint/c-r-rehearsal` at 7f31cad and `sprint/r-s1-steps` at 79b214f; their messages say the suites of this build run on machine C. It holds 3fc8dc1 (`git merge-base --is-ancestor`), with 56 commits since then that are not merges. It holds B-S1's 68f42f7 (38.1, item 2), C-R's 5dcbc66 (38.1, item 3) and A-S1's a2db818 (`git merge-base --is-ancestor`). pytest used its default temp folder, `C:\Users\JSP\AppData\Local\Temp\pytest-of-JSP\pytest-148` as the messages show. `git status` of the run folder: detached at that commit and clean, before and after the run.
- Flags: `-rfEs --no-fold-skipped --tb=line`, without `--basetemp`.
- Read before the run (fetch at 09:32 UTC): `sprint/dec7` at 3ecf4b7, with amendments 38 and 39. Read during the run, at the timer (fetch at 10:04 UTC): `sprint/dec7` at d1715cc, with amendment 40. None tells the suite runner to stop (see "Decisions received"). At the fetch after the run (10:18 UTC), `sprint/dec7` was still at d1715cc.
- C-R's marker `logs\notes_C\HYSYS_IN_USE_C-R.md`: absent at 09:32 and at 09:33 UTC. No other Python process was running on machine C when the run started (process list, read at 09:33 UTC).
- `tools\bench\cs4_settings\optim_settings.xlsx`: it exists in the run folder, and git tracks it at this commit (checked at 09:33 UTC).
- Start: 2026-12-03 09:33:10 UTC. End: 2026-12-03 10:17:57 UTC. Both read from the clock by the command line.
- pytest's last line: `124 failed, 10337 passed, 6 skipped, 257 warnings, 6 errors in 2682.53s (0:44:42)`. Exit code 1. Tests counted: 10473, against 10462 in 3fc8dc1: 11 more, all of them passed; failed, skipped and errors are unchanged. The run shows no xfailed, xpassed or deselected test.
- Against the last result, 3fc8dc1 (the build before; a build for part tests since 38.1, item 7):
  - New failures: none.
  - New errors: none.
  - Gone: none.
  - Changed: none. The 130 are the same tests as in 3fc8dc1, with the same status and exception class. Two `AssertionError` texts differ from 3fc8dc1 only in parts that change from run to run: the temp folder's number (`pytest-132` there, `pytest-148` here) and the address of an object. These are Q7 and Q9.
  - So this entry lists nothing beyond the entry of 3fc8dc1 (38.1, item 8; 40.2, item 3). The failure of `tests/optim/test_spec_loop_web_step.py::test_without_c_rs_wrapper_web_is_refused` stands here as on 3fc8dc1, with the same text (`assert 8 == 2` at line 373, Q10); B-S1's fix of that test (1a6c72b) is not in this build (40.2, item 4).
- Against 458b060's entry and the two tests of 31.1, item 4 (24.5, item 6; 31.1, item 4). This is this runner's comparison of the lists; it judges nothing and reads no `PARTS.md`.
  - Failed or erring here and not in 458b060's entry: 3 failed tests, the same three as on 3fc8dc1; no error.
    - The two that 31.1, item 4, names. How each ends: `tests/optim/test_scenario_evidence.py::test_scoped_tray_receipt_replays_the_verified_e1_configuration[C0-0.2]`: `FileNotFoundError: [Errno 2] No such file or directory`, raised at `tempfile.py:255` of Python 3.13; the path it names is 260 characters long and lies under pytest's temp folder, `C:\Users\JSP\AppData\Local\Temp\pytest-of-JSP\pytest-148\`. `[C0-0.3]`: the same error, raised at the same place; its path is 260 characters long, under the same temp folder.
    - `tests/optim/test_spec_loop_web_step.py::test_without_c_rs_wrapper_web_is_refused` (`AssertionError`, `assert 8 == 2`), which 38.1, items 6 and 7, names with its cause.
  - In 458b060's entry and neither failed nor erring here: 2, the same two as on efd0b15 to 3fc8dc1: `tests/optim/test_agents_basis.py::test_until_the_fold_is_built_each_return_found_stops_by_d0s_name` and `tests/optim/test_run_search.py::test_a_flat_plain_base_end_to_end_through_f1_and_f2[True]`.
- Skipped: 6, the same 6 tests as on 3fc8dc1 and 11c0149, with the same reasons. Their list follows the list of failed and erring tests, at the end of this entry.
- The test files that this build adds or changes against 3fc8dc1 (`git diff --name-only 3fc8dc1 9c49c86 -- tests/`, with the commits that touch each). No test of these files failed or erred; one of them has a skipped test, the same as on 3fc8dc1. This runner ran none of these files alone and does not count their tests.
  - `tests/optim/test_spec_loop_round0_lines.py`, new (B-S1's 68f42f7, request 4, option (a)); 68f42f7 also changes `tests/optim/test_spec_loop_general_case.py` and `tests/optim/test_spec_loop_stage.py`.
  - `tests/optim/test_r_s1_logged_block.py`, new (R-S1's 79b214f, R18's test through B-S1's `writer.LoggedBlock`; 32.2, item 8). `sketch2sim\optim\spec_loop\writer.py` holds the class `LoggedBlock` at this commit, and none of the file's tests was skipped.
  - `tests/optim/test_run_case.py` (C-R's 5dcbc66); `tests/optim/test_run_search.py` (A-S1's a2db818); `tests/optim/test_screening_engine.py` (A-S2's 350233f, 885ac89 and 45de777; its one skipped test is the one of 3fc8dc1, `test_the_chain_engine_equals_the_bench_engine_on_the_stored_bench_point`); `tests/paper/test_paper_tables.py` (P-S1's 5f1acef and f24a395).
- Where they are. All 130 failed and erring tests (124 failed, 6 errors) are in `tests\optim`; none is in `tests\paper`. Of the 6 skipped, 5 are in `tests\optim` and 1 in `tests\paper`.

| File | 3fc8dc1: failed | 3fc8dc1: errors | 9c49c86: failed | 9c49c86: errors |
|---|---|---|---|---|
| tests/optim/test_capex_gap_reporting.py | 5 | 6 | 5 | 6 |
| tests/optim/test_m2_deferred_run3.py | 3 |  | 3 |  |
| tests/optim/test_m2_first_e1_attempt3.py | 1 |  | 1 |  |
| tests/optim/test_m2_first_e1_attestation.py | 5 |  | 5 |  |
| tests/optim/test_m2_first_e1_driver.py | 7 |  | 7 |  |
| tests/optim/test_m2_run6_evidence.py | 8 |  | 8 |  |
| tests/optim/test_nominal_report.py | 37 |  | 37 |  |
| tests/optim/test_pareto_run.py | 17 |  | 17 |  |
| tests/optim/test_scenario_evidence.py | 10 |  | 10 |  |
| tests/optim/test_scenario_run.py | 30 |  | 30 |  |
| tests/optim/test_spec_loop_web_step.py | 1 |  | 1 |  |
| Total | 124 | 6 | 124 | 6 |

- The exception at the end: `FileNotFoundError` 102 (96 failed, 6 errors); `AssertionError` 16; `sketch2sim.optim.m2_invocation.MissingSource` 12. The `FileNotFoundError` codes:
  - WinError 3: 94 (the paths named are 266 to 570 characters long; one message names no path);
  - Errno 2: 6 (four paths of 260 characters, two of 262);
  - WinError 206: 2 (252 characters).
- 105 of the 130 end in a `FileNotFoundError` or in an `AssertionError` that quotes WinError 3: the same 105 tests as on 3fc8dc1, 11c0149 and 325d136. 104 of them name a path of 252 to 570 characters; one names no path (`tests/optim/test_m2_run6_evidence.py::test_verified_host_declarations_do_not_import_historical_science_into_m2`, WinError 3 at `sketch2sim\optim\m2_invocation.py:76`).
- The `AssertionError` texts. They are numbered within this entry, cut at the first 200 characters and taken from the E lines of the final exception; `\n` stands for a line break.

```text
Q1 (4: 1 failed at tests\optim\test_m2_first_e1_attestation.py:451, 1 failed at tests\optim\test_m2_first_e1_attestation.py:610, 1 failed at tests\optim\test_m2_first_e1_attestation.py:633, 1 failed at tests\optim\test_m2_first_e1_attestation.py:696): AssertionError: first-e1: Run 6 historical acceptance is retained; unqualified M2 planning source: sketch2sim/optim/completion_exec.py
Q2 (3: 3 failed at tests\optim\test_m2_deferred_run3.py:231): AssertionError: Traceback (most recent call last):\n  File "C:\work\wt_c_suites_run\tests\optim\test_m2_deferred_run3.py", line 15, in <module>\n    import pytest\nModuleNotFoundError: No module named
Q3 (2: 1 failed at tests\optim\test_m2_run6_evidence.py:678, 1 failed at tests\optim\test_m2_run6_evidence.py:694): AssertionError: Regex pattern did not match.\nExpected regex: 'unqualified M2 planning source: sketch2sim/optim/spec_manifest.py'\nActual message: 'Run 6 historical acceptance is retained; unqualified
Q4 (1: 1 failed at tests\optim\test_m2_first_e1_attestation.py:549): AssertionError: assert 'fresh paid evaluation on an empty ledger' in 'first-e1: Run 6 historical acceptance is retained; unqualified M2 planning source: sketch2sim/optim/completion_exec.py\n'\n+  wher
Q5 (1: 1 failed at tests\optim\test_m2_run4_evidence.py:1061): AssertionError: assert 'D15 accepted-base identity' in 'first-e1: Run 6 historical acceptance is retained; unqualified M2 planning source: sketch2sim/optim/completion_exec.py\n'\n+  where 'first-e1: R
Q6 (1: 1 failed at tests\optim\test_scenario_run.py:402): AssertionError: Regex pattern did not match.\nExpected regex: 'fixture interruption'\nActual message: "[WinError 3] 系统找不到指定的路径。: 'C:\\\\Users\\\\JSP\\\\AppData\\\\Local\\\\Temp\\\\pytest-of-JSP\\\\pyt
Q7 (1: 1 failed at tests\optim\test_scenario_run.py:724): AssertionError: Regex pattern did not match.\nExpected regex: 'did not return'\nActual message: "[WinError 3] 系统找不到指定的路径。: 'C:\\\\Users\\\\JSP\\\\AppData\\\\Local\\\\Temp\\\\pytest-of-JSP\\\\pytest-14
Q8 (1: 1 failed at tests\optim\test_scenario_run.py:829): AssertionError: Regex pattern did not match.\nExpected regex: 'completion time'\nActual message: "[WinError 3] 系统找不到指定的路径。: 'C:\\\\Users\\\\JSP\\\\AppData\\\\Local\\\\Temp\\\\pytest-of-JSP\\\\pytest-1
Q9 (1: 1 failed at tests\optim\test_scenario_run.py:867): assert False\n+  where False = wait(timeout=15)\n+    where wait = <threading.Event at 0x2a7b9d15730: unset>.wait
Q10 (1: 1 failed at tests\optim\test_spec_loop_web_step.py:373): assert 8 == 2
```

- Every failed test and every error, by its full name, with its exception and the quote of an `AssertionError`. "new" marks a test that did not fail or err in 3fc8dc1; no line here has it. "not in 458b060's entry" marks a test that 458b060's entry does not hold, with the amendment that names it.

```text
FAILED tests/optim/test_capex_gap_reporting.py::test_f2_and_w9_identify_the_same_search_register_and_replay_it | FileNotFoundError (WinError 3; path length 486)
FAILED tests/optim/test_capex_gap_reporting.py::test_later_gap_in_an_unpinned_run_root_cannot_establish_search_evidence | FileNotFoundError (WinError 3; path length 518)
FAILED tests/optim/test_capex_gap_reporting.py::test_legacy_no_gap_still_reports_and_refuses_a_later_addition | FileNotFoundError (WinError 3; path length 486)
FAILED tests/optim/test_capex_gap_reporting.py::test_legacy_w9_replays_a_sealed_assessment_after_a_later_gap | FileNotFoundError (WinError 3; path length 266)
FAILED tests/optim/test_capex_gap_reporting.py::test_a_gap_present_at_the_original_search_survives_w9_only_recovery | FileNotFoundError (WinError 3; path length 266)
FAILED tests/optim/test_m2_deferred_run3.py::test_fresh_process_import_boundary[first-e1] | AssertionError [Q2]
FAILED tests/optim/test_m2_deferred_run3.py::test_fresh_process_import_boundary[verify-first] | AssertionError [Q2]
FAILED tests/optim/test_m2_deferred_run3.py::test_fresh_process_import_boundary[producer-first] | AssertionError [Q2]
FAILED tests/optim/test_m2_first_e1_attempt3.py::test_third_science_and_m2_spend_the_same_c0_point_only_once | sketch2sim.optim.m2_invocation.MissingSource
FAILED tests/optim/test_m2_first_e1_attestation.py::test_public_one_paid_first_only_and_cross_study_import_and_repeat_refused | AssertionError [Q1]
FAILED tests/optim/test_m2_first_e1_attestation.py::test_ledger_inserted_after_preflight_is_rejected_under_its_lease | AssertionError [Q4]
FAILED tests/optim/test_m2_first_e1_attestation.py::test_unrelated_input_name_preserves_ordinary_run6_public_evaluation | AssertionError [Q1]
FAILED tests/optim/test_m2_first_e1_attestation.py::test_paid_comparison_uses_freshly_audited_readings | AssertionError [Q1]
FAILED tests/optim/test_m2_first_e1_attestation.py::test_ordinary_c0_writer_cannot_enter_during_paid_evaluation_or_terminal_accounting | AssertionError [Q1]
FAILED tests/optim/test_m2_first_e1_driver.py::test_first_e1_public_owner_pays_once_and_separate_terminal_can_only_read | sketch2sim.optim.m2_invocation.MissingSource
FAILED tests/optim/test_m2_first_e1_driver.py::test_stale_or_foreign_context_and_tampered_producer_do_not_reach_a_session | sketch2sim.optim.m2_invocation.MissingSource
FAILED tests/optim/test_m2_first_e1_driver.py::test_fixed_structure_refusal_keeps_no_paid_call | sketch2sim.optim.m2_invocation.MissingSource
FAILED tests/optim/test_m2_first_e1_driver.py::test_recovery_cap_evidence_identifies_the_observed_reset_event | sketch2sim.optim.m2_invocation.MissingSource
FAILED tests/optim/test_m2_first_e1_driver.py::test_session_must_be_the_registered_object_before_open_or_spend | sketch2sim.optim.m2_invocation.MissingSource
FAILED tests/optim/test_m2_first_e1_driver.py::test_similar_material_objects_cannot_replace_the_single_authorized_grant | sketch2sim.optim.m2_invocation.MissingSource
FAILED tests/optim/test_m2_first_e1_driver.py::test_measured_heater_duty_difference_preserves_the_negative_paid_row | sketch2sim.optim.m2_invocation.MissingSource
FAILED tests/optim/test_m2_run6_evidence.py::test_only_producer_base_and_registered_inputs_can_supply_the_study | sketch2sim.optim.m2_invocation.MissingSource
FAILED tests/optim/test_m2_run6_evidence.py::test_two_public_standin_purposes_preserve_d15_and_paid_accounting | AssertionError [Q5]
FAILED tests/optim/test_m2_run6_evidence.py::test_verified_host_declarations_do_not_import_historical_science_into_m2 | FileNotFoundError (WinError 3)
FAILED tests/optim/test_m2_run6_evidence.py::test_historical_verdict_is_independent_of_downstream_plan_compatibility | sketch2sim.optim.m2_invocation.MissingSource
FAILED tests/optim/test_m2_run6_evidence.py::test_exact_run6_planner_editions[old-catalogue-old-capex-first_e1] | sketch2sim.optim.m2_invocation.MissingSource
FAILED tests/optim/test_m2_run6_evidence.py::test_exact_run6_planner_editions[study-catalogue-study-capex-first_e1] | sketch2sim.optim.m2_invocation.MissingSource
FAILED tests/optim/test_m2_run6_evidence.py::test_changed_run6_planner_source_prevents_reconstruction[e1_wrong_source] | AssertionError [Q3]
FAILED tests/optim/test_m2_run6_evidence.py::test_a_later_unqualified_source_keeps_its_historical_verdict | AssertionError [Q3]
FAILED tests/optim/test_nominal_report.py::test_f1_to_f2_finished_report_with_measured_pairs[0] | FileNotFoundError (WinError 3; path length 486)
FAILED tests/optim/test_nominal_report.py::test_f1_to_f2_finished_report_with_measured_pairs[1] | FileNotFoundError (WinError 3; path length 486)
FAILED tests/optim/test_nominal_report.py::test_f1_to_f2_finished_report_with_measured_pairs[2] | FileNotFoundError (WinError 3; path length 486)
FAILED tests/optim/test_nominal_report.py::test_pre_phase_one_no_reference | FileNotFoundError (WinError 3; path length 486)
FAILED tests/optim/test_nominal_report.py::test_stale_f1_delivery_or_changed_ledger_cannot_replace_report | FileNotFoundError (WinError 3; path length 486)
FAILED tests/optim/test_nominal_report.py::test_report_only_finance_rerender_costs_no_solve_or_change_to_f1 | FileNotFoundError (WinError 3; path length 486)
FAILED tests/optim/test_nominal_report.py::test_foreign_cold_metrics_cannot_be_rendered_with_true_index | FileNotFoundError (WinError 3; path length 486)
FAILED tests/optim/test_nominal_report.py::test_w9_matrix_is_content_addressed_and_weight_rerender_preserves_it | FileNotFoundError (WinError 3; path length 486)
FAILED tests/optim/test_nominal_report.py::test_aggregate_only_historical_report_uses_f1_producing_identity | FileNotFoundError (WinError 3; path length 486)
FAILED tests/optim/test_nominal_report.py::test_reopened_terminal_with_no_new_rows_cannot_publish_a_finished_report | FileNotFoundError (WinError 3; path length 486)
FAILED tests/optim/test_nominal_report.py::test_external_candidate_attempt_and_selection_retrievable_from_published_receipt | FileNotFoundError (WinError 206; path length 252)
FAILED tests/optim/test_nominal_report.py::test_unknown_verified_emission_breakdown_remains_unknown_in_published_report | FileNotFoundError (WinError 3; path length 486)
FAILED tests/optim/test_nominal_report.py::test_unresolved_fronts_retain_the_actual_e3_pair_evidence[insufficient_calibration] | FileNotFoundError (WinError 3; path length 486)
FAILED tests/optim/test_nominal_report.py::test_unresolved_fronts_retain_the_actual_e3_pair_evidence[estimator_sensitive] | FileNotFoundError (WinError 3; path length 486)
FAILED tests/optim/test_nominal_report.py::test_unresolved_fronts_retain_the_actual_e3_pair_evidence[incomplete_evidence] | FileNotFoundError (WinError 3; path length 486)
FAILED tests/optim/test_nominal_report.py::test_report_status_distinguishes_an_old_intact_bundle_from_new_front_and_retry | FileNotFoundError (WinError 3; path length 486)
FAILED tests/optim/test_nominal_report.py::test_bound_prior_sources_survive_a_later_base_and_reject_unrelated_current_inputs | FileNotFoundError (WinError 3; path length 486)
FAILED tests/optim/test_nominal_report.py::test_direct_historical_source_bytes_require_independent_producing_pins | FileNotFoundError (WinError 3; path length 486)
FAILED tests/optim/test_nominal_report.py::test_rendered_native_conventions_from_a_real_f1_front_and_stored_w9_attempts[-2.5-True] | FileNotFoundError (Errno 2; path length 260)
FAILED tests/optim/test_nominal_report.py::test_rendered_native_conventions_from_a_real_f1_front_and_stored_w9_attempts[200.0-False] | FileNotFoundError (Errno 2; path length 260)
FAILED tests/optim/test_nominal_report.py::test_recheck_only_relevant_c0_claims_at_the_report_commit[producer_base_key] | FileNotFoundError (WinError 3; path length 486)
FAILED tests/optim/test_nominal_report.py::test_recheck_only_relevant_c0_claims_at_the_report_commit[selected_snapshot] | FileNotFoundError (WinError 3; path length 486)
FAILED tests/optim/test_nominal_report.py::test_recheck_only_relevant_c0_claims_at_the_report_commit[unrelated_invocation] | FileNotFoundError (WinError 3; path length 486)
FAILED tests/optim/test_nominal_report.py::test_c0_can_replace_its_manifest_while_f2_reads_the_open_generation | FileNotFoundError (WinError 3; path length 486)
FAILED tests/optim/test_nominal_report.py::test_archived_legacy_sources_remain_available_on_a_frozen_weight_only_presentation | FileNotFoundError (WinError 3; path length 486)
FAILED tests/optim/test_nominal_report.py::test_report_status_rechecks_original_case_with_intact_delivered_copies[replaced] | FileNotFoundError (WinError 3; path length 486)
FAILED tests/optim/test_nominal_report.py::test_report_status_rechecks_original_case_with_intact_delivered_copies[missing] | FileNotFoundError (WinError 3; path length 486)
FAILED tests/optim/test_nominal_report.py::test_report_status_rechecks_original_case_with_intact_delivered_copies[earlier_receipt] | FileNotFoundError (WinError 3; path length 486)
FAILED tests/optim/test_nominal_report.py::test_actual_report_names_weight_convention_and_arithmetic_coverage | FileNotFoundError (WinError 3; path length 486)
FAILED tests/optim/test_nominal_report.py::test_regular_report_lists_every_linear_only_subject_and_affected_objective | FileNotFoundError (WinError 3; path length 486)
FAILED tests/optim/test_nominal_report.py::test_cold_negative_slack_keeps_its_sign_and_units_at_zero_official_width | FileNotFoundError (WinError 3; path length 486)
FAILED tests/optim/test_nominal_report.py::test_report_and_basis_show_the_estimate_bound_to_the_stored_study | FileNotFoundError (WinError 3; path length 486)
FAILED tests/optim/test_nominal_report.py::test_reactor_shell_pair_survives_missing_plant_capex_and_no_front[representative] | FileNotFoundError (WinError 3; path length 500)
FAILED tests/optim/test_nominal_report.py::test_reactor_shell_pair_survives_missing_plant_capex_and_no_front[historical] | FileNotFoundError (WinError 3; path length 500)
FAILED tests/optim/test_nominal_report.py::test_reactor_shell_pair_survives_missing_plant_capex_and_no_front[gap_source] | FileNotFoundError (WinError 3; path length 500)
FAILED tests/optim/test_nominal_report.py::test_reactor_shell_pair_survives_missing_plant_capex_and_no_front[wrong_ratio] | FileNotFoundError (WinError 3; path length 500)
FAILED tests/optim/test_nominal_report.py::test_reactor_shell_pair_survives_missing_plant_capex_and_no_front[hydraulic_source] | FileNotFoundError (WinError 3; path length 500)
FAILED tests/optim/test_pareto_run.py::test_finish_and_repeat_stopped_e3[0] | FileNotFoundError (WinError 3; path length 496)
FAILED tests/optim/test_pareto_run.py::test_finish_and_repeat_stopped_e3[1] | FileNotFoundError (WinError 3; path length 496)
FAILED tests/optim/test_pareto_run.py::test_finish_and_repeat_stopped_e3[2] | FileNotFoundError (WinError 3; path length 496)
FAILED tests/optim/test_pareto_run.py::test_cli_reports_the_estimate_used_by_f2[None] | FileNotFoundError (WinError 3; path length 496)
FAILED tests/optim/test_pareto_run.py::test_cli_reports_the_estimate_used_by_f2[verified] | FileNotFoundError (WinError 3; path length 496)
FAILED tests/optim/test_pareto_run.py::test_cli_reports_the_estimate_used_by_f2[research] | FileNotFoundError (WinError 3; path length 496)
FAILED tests/optim/test_pareto_run.py::test_early_budget_and_reopened_search_are_distinct | FileNotFoundError (WinError 3; path length 496)
FAILED tests/optim/test_pareto_run.py::test_weight_only_cli_uses_named_c0_snapshot_for_legacy_record | FileNotFoundError (WinError 3; path length 496)
FAILED tests/optim/test_pareto_run.py::test_missing_f2_source_retains_verified_f1_and_retries | FileNotFoundError (WinError 3; path length 496)
FAILED tests/optim/test_pareto_run.py::test_reads_d12_edits_from_the_producing_base_only | FileNotFoundError (WinError 3; path length 496)
FAILED tests/optim/test_pareto_run.py::test_interrupted_f2_report_can_be_retried_from_the_same_costed_ledger | FileNotFoundError (WinError 3; path length 496)
FAILED tests/optim/test_pareto_run.py::test_concurrent_c0_registration_and_paid_completion_survive | FileNotFoundError (WinError 3; path length 496)
FAILED tests/optim/test_pareto_run.py::test_newer_root_basis_cannot_replace_historical_case[True-True] | FileNotFoundError (WinError 3; path length 496)
FAILED tests/optim/test_pareto_run.py::test_interrupted_weight_rerender_identifies_old_report_and_realigns | FileNotFoundError (WinError 3; path length 496)
FAILED tests/optim/test_pareto_run.py::test_first_historical_report_uses_checked_m2_source_paths | FileNotFoundError (WinError 3; path length 496)
FAILED tests/optim/test_pareto_run.py::test_old_report_keeps_its_front_identity_when_source_archive_is_unavailable | FileNotFoundError (WinError 3; path length 496)
FAILED tests/optim/test_pareto_run.py::test_d12_stage_count_uses_the_declared_typed_column_member | FileNotFoundError (WinError 3; path length 496)
FAILED tests/optim/test_scenario_evidence.py::test_receipt_pins_matrix_and_reloads_without_new_assessment | FileNotFoundError (WinError 3; path length 546)
FAILED tests/optim/test_scenario_evidence.py::test_distinct_source_and_target_receipt_survives_replacement | FileNotFoundError (WinError 3; path length 566)
FAILED tests/optim/test_scenario_evidence.py::test_all_three_tolerances_change_observed_feasibility_and_report_choices | FileNotFoundError (WinError 3; path length 564)
FAILED tests/optim/test_scenario_evidence.py::test_previous_native_receipt_is_retrievable_without_inheriting_old_acceptance | FileNotFoundError (WinError 3; path length 566)
FAILED tests/optim/test_scenario_evidence.py::test_qualified_study_keeps_its_original_bytes_through_portable_w9_receipt | FileNotFoundError (WinError 3; path length 570)
FAILED tests/optim/test_scenario_evidence.py::test_scoped_tray_receipt_replays_the_verified_e1_configuration[C0-0.2] | FileNotFoundError (Errno 2; path length 260) | not in 458b060's entry; named in 31.1, item 4
FAILED tests/optim/test_scenario_evidence.py::test_scoped_tray_receipt_replays_the_verified_e1_configuration[C0-0.3] | FileNotFoundError (Errno 2; path length 260) | not in 458b060's entry; named in 31.1, item 4
FAILED tests/optim/test_scenario_evidence.py::test_genuine_lost_cold_save_reports_only_its_ledger_subtotal_through_f2 | FileNotFoundError (WinError 3; path length 518)
FAILED tests/optim/test_scenario_evidence.py::test_received_legacy_time_binds_original_pre_run_code_and_ledger[567b0d5feb8dc8adca0cbb40ed920888e5f6ad1a663f281afb2d5a375b7ae637-0.4-e1_candidate-True] | FileNotFoundError (Errno 2; path length 262)
FAILED tests/optim/test_scenario_evidence.py::test_received_legacy_time_binds_original_pre_run_code_and_ledger[d9b81af864a84f755e9ea381429b651daef2faf0b21241f0310b3c1b2eb75cf9-0.4-e1_candidate-True] | FileNotFoundError (Errno 2; path length 262)
FAILED tests/optim/test_scenario_run.py::test_recost_from_reported_case_then_reuse_without_another_calculation | FileNotFoundError (WinError 3; path length 266)
FAILED tests/optim/test_scenario_run.py::test_unfunded_e2_is_deferred_without_new_attempt_or_solve[absent] | FileNotFoundError (WinError 3; path length 266)
FAILED tests/optim/test_scenario_run.py::test_unfunded_e2_is_deferred_without_new_attempt_or_solve[reserved] | FileNotFoundError (WinError 3; path length 266)
FAILED tests/optim/test_scenario_run.py::test_unfunded_e2_is_deferred_without_new_attempt_or_solve[wrong_readiness] | FileNotFoundError (WinError 3; path length 266)
FAILED tests/optim/test_scenario_run.py::test_unfunded_e2_is_deferred_without_new_attempt_or_solve[stop] | FileNotFoundError (WinError 3; path length 266)
FAILED tests/optim/test_scenario_run.py::test_altered_or_wrong_case_packet_cannot_supply_a_stage_result | FileNotFoundError (WinError 3; path length 498)
FAILED tests/optim/test_scenario_run.py::test_normal_native_import_and_persistent_consumer_without_a_native_allowance | FileNotFoundError (WinError 3; path length 266)
FAILED tests/optim/test_scenario_run.py::test_conflicting_attempt_and_foreign_or_unknown_request_preserve_history | FileNotFoundError (WinError 3; path length 266)
FAILED tests/optim/test_scenario_run.py::test_all_missing_stage_data_are_visible_and_changed_generation_refuses | FileNotFoundError (WinError 3; path length 498)
FAILED tests/optim/test_scenario_run.py::test_old_front_refuses_a_newly_installed_presentation | FileNotFoundError (WinError 3; path length 266)
FAILED tests/optim/test_scenario_run.py::test_recover_interrupted_import_and_keep_first_observation | AssertionError [Q6]
FAILED tests/optim/test_scenario_run.py::test_elapsed_work_can_spend_the_reserved_interval_before_recost | FileNotFoundError (WinError 3; path length 266)
FAILED tests/optim/test_scenario_run.py::test_subject_from_other_case_and_substituted_economics_are_not_reused | FileNotFoundError (WinError 3; path length 266)
FAILED tests/optim/test_scenario_run.py::test_time_release_covers_all_unassessed_tied_candidates | FileNotFoundError (WinError 3; path length 266)
FAILED tests/optim/test_scenario_run.py::test_busy_source_and_replaced_relevant_register_cannot_publish | FileNotFoundError (WinError 3; path length 266)
FAILED tests/optim/test_scenario_run.py::test_empty_verified_cohort_costs_nothing | FileNotFoundError (WinError 3; path length 498)
FAILED tests/optim/test_scenario_run.py::test_an_authenticated_read_of_the_wrong_stage_count_cannot_be_admitted | FileNotFoundError (WinError 3; path length 266)
FAILED tests/optim/test_scenario_run.py::test_matching_numerics_cannot_admit_a_substituted_first_economic_plan | FileNotFoundError (WinError 3; path length 266)
FAILED tests/optim/test_scenario_run.py::test_scoped_e2_reuse_needs_no_design_basis_or_second_assessment | FileNotFoundError (WinError 3; path length 266)
FAILED tests/optim/test_scenario_run.py::test_unproved_historical_register_keeps_a_missing_source_record | FileNotFoundError (WinError 3; path length 498)
FAILED tests/optim/test_scenario_run.py::test_native_packet_cannot_become_two_measurements_and_distinct_run_is_retained | FileNotFoundError (WinError 3; path length 266)
FAILED tests/optim/test_scenario_run.py::test_interrupted_e2_has_item_time_and_only_unfinished_cost_on_retry | AssertionError [Q7]
FAILED tests/optim/test_scenario_run.py::test_pinned_packet_restoration_and_private_snapshot_survive_external_disappearance | FileNotFoundError (WinError 3; path length 266)
FAILED tests/optim/test_scenario_run.py::test_last_physical_recheck_preserves_sealed_attempt_after_replacement | FileNotFoundError (WinError 3; path length 266)
FAILED tests/optim/test_scenario_run.py::test_sealed_e2_with_interrupted_timing_keeps_its_charge_and_unknown_duration | AssertionError [Q8]
FAILED tests/optim/test_scenario_run.py::test_overlapping_native_import_retries_one_measured_source | AssertionError [Q9]
FAILED tests/optim/test_scenario_run.py::test_f2_and_offline_reuse_keep_an_unproven_old_e2_attempt_unassessed | FileNotFoundError (WinError 206; path length 252)
FAILED tests/optim/test_scenario_run.py::test_real_observer_through_phase_one_f1_native_inventory_w9_and_f2 | FileNotFoundError (WinError 3; path length 518)
FAILED tests/optim/test_scenario_run.py::test_dispatcher_reconstructs_full_study_binding_from_signed_tray_control | FileNotFoundError (WinError 3; path length 276)
FAILED tests/optim/test_scenario_run.py::test_full_study_register_dispatches_only_the_free_condenser_comparison | FileNotFoundError (WinError 3; path length 498)
FAILED tests/optim/test_spec_loop_web_step.py::test_without_c_rs_wrapper_web_is_refused | AssertionError [Q10] | not in 458b060's entry; named in 38.1, items 6 and 7
ERROR tests/optim/test_capex_gap_reporting.py::test_w9_and_first_f2_refuse_c0_reassignment_after_a_proven_scope[same-bytes-another-path] | FileNotFoundError (WinError 3; path length 266)
ERROR tests/optim/test_capex_gap_reporting.py::test_w9_and_first_f2_refuse_c0_reassignment_after_a_proven_scope[different-bytes-and-path] | FileNotFoundError (WinError 3; path length 266)
ERROR tests/optim/test_capex_gap_reporting.py::test_first_f2_and_w9_read_relocated_w9_register_under_its_original_identity[all] | FileNotFoundError (WinError 3; path length 266)
ERROR tests/optim/test_capex_gap_reporting.py::test_first_f2_and_w9_read_relocated_w9_register_under_its_original_identity[digest] | FileNotFoundError (WinError 3; path length 266)
ERROR tests/optim/test_capex_gap_reporting.py::test_first_f2_and_w9_read_relocated_w9_register_under_its_original_identity[neither] | FileNotFoundError (WinError 3; path length 266)
ERROR tests/optim/test_capex_gap_reporting.py::test_unrelated_w9_scope_does_not_supply_register_evidence | FileNotFoundError (WinError 3; path length 266)
```

- The skipped tests (29.1, item 4; 31.1, item 7), as pytest 9.2.0 prints them with `-rs --no-fold-skipped`: one line per test, its full name, then ` - ` and its reason, which pytest begins with `Skipped: `.

```text
SKIPPED tests/optim/test_full_study_store_regression_receipt.py::test_historical_science_is_preserved_and_the_one_use_account_stays_ineligible - Skipped: archived first-E1 receipt is absent from this checkout
SKIPPED tests/optim/test_nominal_report.py::test_local_renderer_brushes_linked_subjects_and_resets - Skipped: the optional Node CLI is needed to exercise the client-side brushes
SKIPPED tests/optim/test_nominal_report.py::test_reactor_shell_pair_survives_missing_plant_capex_and_no_front[qualified_staging] - Skipped: additional integration case requires the locally staged qualification register
SKIPPED tests/optim/test_screening_engine.py::test_the_chain_engine_equals_the_bench_engine_on_the_stored_bench_point - Skipped: the stored bench point (row S1 and run 6's base folder) is not on this machine
SKIPPED tests/optim/test_spec_loop_command.py::test_agents_on_without_the_harness_is_refused_before_any_stage - Skipped: B-S2's harness is on this tree (an integrated tree): the refusal it tests cannot happen here (amendment 12, 12.3, B-S1, item 7)
SKIPPED tests/paper/test_pack_run.py::test_a_link_inside_the_folder_is_refused - Skipped: this machine does not let the test make a symbolic link
```

### 3fc8dc1 (with `-rfEs --no-fold-skipped --tb=line`): 10326 passed, 124 failed, 6 skipped, 6 errors

- Commit: 3fc8dc15fb825988a0ef5297005fe607ae4539ff, the head of `sprint/int-gen-1` at 07:36 UTC on 3 Dec and still at 08:13 UTC: the build of Thu 08:00 of 33.1, made at 07:27:49 UTC as a night build. It is six merges, committed 07:27:44 to 07:27:49 UTC, of `sprint/dec7` at 94b212d and of `sprint/a-s1-launcher` at 3cd43eb, `sprint/b-s1-spec-loop` at ff8e30c, `sprint/p-s1-paper-tools` at 66c068c, `sprint/c-r-rehearsal` at a9a6ad7 and `sprint/r-s1-steps` at f2c3ae0; their messages say the suites of this build run on machine C. It holds 11c0149 (`git merge-base --is-ancestor`), with 20 commits since then that are not merges. It holds each of the five commits that 33.1, item 2, names as new code (`git merge-base --is-ancestor`, one by one): B-S1's 41e88dd, 2a8c9a0 and ff8e30c, and C-R's 1a196cb and f17fa8f; and dde14ce, eb83f5d and f3c8c35 (33.1, item 3). C-R's wrapper `sketch2sim\optim\web_wrapper.py` is in the run folder at this commit. pytest used its default temp folder, `C:\Users\JSP\AppData\Local\Temp\pytest-of-JSP\pytest-132` as the messages show. `git status` of the run folder: detached at that commit and clean, before and after the run.
- Flags: `-rfEs --no-fold-skipped --tb=line`, without `--basetemp`.
- Read before the run (fetch at 08:13 UTC): `sprint/dec7` at 1d13753, with amendment 34. Read during the run, at the timer (fetch at 08:45 UTC): `sprint/dec7` at a668338, with amendments 35 to 37. None tells the suite runner to stop (see "Decisions received"). At the fetch after the run (09:01 UTC), `sprint/dec7` was still at a668338.
- C-R's marker `logs\notes_C\HYSYS_IN_USE_C-R.md`: absent at 08:14 UTC. Other Python processes were running on machine C when the run started, none of this runner's: from 08:09:51 UTC, `python.exe -m pytest tests/optim/test_run_case.py tests/optim/test_web_wrapper.py::test_the_plant_makes_its_two_run_folders tests/optim/test_web_wrapper.py::test_the_plant_command_writes_both_folders -q --no-header -p no:cacheprovider -rfs --tb=short` (two processes with this command line), with child processes of `tests\optim\c_r_helpers.py` from a scratch folder named `seam_3fc8dc1` outside this runner's two folders, under pytest's temp folder `pytest-131` (process list with command lines, read at 08:14 UTC). It is no search, and no rule stops this runner for it (only the marker does, step 2; 30.2, item 6). This runner touched none of them.
- `tools\bench\cs4_settings\optim_settings.xlsx`: it exists in the run folder, and git tracks it at this commit (checked at 08:14 UTC).
- Start: 2026-12-03 08:14:26 UTC. End: 2026-12-03 08:59:38 UTC. Both read from the clock by the command line.
- pytest's last line: `124 failed, 10326 passed, 6 skipped, 257 warnings, 6 errors in 2706.43s (0:45:06)`. Exit code 1. Tests counted: 10462, against 10417 in 11c0149: 45 more, with 44 more passed and 1 more failed; skipped and errors are unchanged. The run shows no xfailed, xpassed or deselected test.
- Against the last result, 11c0149 (the build before; since 34.1, item 2, also the build for part tests):
  - New failures: 1.
    - `tests/optim/test_spec_loop_web_step.py::test_without_c_rs_wrapper_web_is_refused`
    - It ends in an `AssertionError` at `tests\optim\test_spec_loop_web_step.py:373`: `assert 8 == 2` (Q10). That line reads `assert code == command.EXIT["refused"]`, where `code` is what the test's call of `command.main` returned. In `sketch2sim\optim\spec_loop\__main__.py` at this commit, `EXIT` gives the name `"refused"` to 2, and the names `"error"` and `"d0_error"` to 8.
    - Its file is new in this build: B-S1's 41e88dd (06:54 UTC) adds `tests/optim/test_spec_loop_web_step.py`, and B-S1's 2a8c9a0 (07:06) and ff8e30c (07:25) change it (`git log` on that path); 11c0149 holds none of the three. No other test of that file failed, erred or was skipped here.
  - New errors: none.
  - Gone: none.
  - Changed: none. The other 129 are the same tests as in 11c0149, with the same status and exception class. Two `AssertionError` texts differ from 11c0149 only in parts that change from run to run: the temp folder's number (`pytest-113` there, `pytest-132` here) and the address of an object. These are Q7 and Q9.
- Against 458b060's entry and the two tests of 31.1, item 4 (24.5, item 6; 31.1, item 4). This is this runner's comparison of the lists; it judges nothing and reads no `PARTS.md`.
  - Failed or erring here and not in 458b060's entry: 3 failed tests; no error.
    - The two that 31.1, item 4, names. How each ends: `tests/optim/test_scenario_evidence.py::test_scoped_tray_receipt_replays_the_verified_e1_configuration[C0-0.2]`: `FileNotFoundError: [Errno 2] No such file or directory`, raised at `tempfile.py:255` of Python 3.13; the path it names is 260 characters long and lies under pytest's temp folder, `C:\Users\JSP\AppData\Local\Temp\pytest-of-JSP\pytest-132\`. `[C0-0.3]`: the same error, raised at the same place; its path is 260 characters long, under the same temp folder.
    - One more, which neither 458b060's entry nor 31.1, item 4, names: the new failure above, `tests/optim/test_spec_loop_web_step.py::test_without_c_rs_wrapper_web_is_refused` (`AssertionError`, `assert 8 == 2`).
  - In 458b060's entry and neither failed nor erring here: 2, the same two as on efd0b15 to 11c0149: `tests/optim/test_agents_basis.py::test_until_the_fold_is_built_each_return_found_stops_by_d0s_name` and `tests/optim/test_run_search.py::test_a_flat_plain_base_end_to_end_through_f1_and_f2[True]`.
- Skipped: 6, the same 6 tests as on 11c0149, with the same reasons. Their list follows the list of failed and erring tests, at the end of this entry.
- The three tests of B-S1 that run against C-R's wrapper (33.3, item 4 (a); 34.3, item 2), in `tests/optim/test_spec_loop_web_step.py`: `test_c_rs_wrapper_records_both_parts_when_the_tree_has_it`, `test_c_rs_wrapper_refuses_a_malformed_case_part_when_the_tree_has_it` and `test_with_c_rs_wrapper_blocked_hits_and_pages_are_passed_when_the_tree_has_it`. None of them failed, erred or was skipped here, so all three ran and passed: each skips only when `sketch2sim.optim.web_wrapper` cannot be imported, and this run has no xfailed and no xpassed test.
- The new code that 33.1, item 2, names. Each commit adds or changes the test files named after it (`git show --stat`). This runner ran none of these files alone and does not count their tests.
  - B-S1's 41e88dd: `tests/optim/test_spec_loop_web_step.py`: one failure, the new failure above; no other test of that file failed, erred or was skipped.
  - B-S1's 2a8c9a0: `tests/optim/test_spec_loop_column_step.py` and `tests/optim/test_spec_loop_general_case.py` (and `test_spec_loop_web_step.py`): no test of the first two failed, erred or was skipped.
  - B-S1's ff8e30c: `tests/optim/test_spec_loop_call_limit.py` and `tests/optim/test_spec_loop_stage.py` (and `test_spec_loop_web_step.py`): no test of the first two failed, erred or was skipped.
  - C-R's 1a196cb and f17fa8f: `tests/optim/test_run_case.py` (1a196cb also changes its helper `tests/optim/c_r_helpers.py`): no test of it failed, erred or was skipped.
- Where they are. All 130 failed and erring tests (124 failed, 6 errors) are in `tests\optim`; none is in `tests\paper`. Of the 6 skipped, 5 are in `tests\optim` and 1 in `tests\paper`.

| File | 11c0149: failed | 11c0149: errors | 3fc8dc1: failed | 3fc8dc1: errors |
|---|---|---|---|---|
| tests/optim/test_capex_gap_reporting.py | 5 | 6 | 5 | 6 |
| tests/optim/test_m2_deferred_run3.py | 3 |  | 3 |  |
| tests/optim/test_m2_first_e1_attempt3.py | 1 |  | 1 |  |
| tests/optim/test_m2_first_e1_attestation.py | 5 |  | 5 |  |
| tests/optim/test_m2_first_e1_driver.py | 7 |  | 7 |  |
| tests/optim/test_m2_run6_evidence.py | 8 |  | 8 |  |
| tests/optim/test_nominal_report.py | 37 |  | 37 |  |
| tests/optim/test_pareto_run.py | 17 |  | 17 |  |
| tests/optim/test_scenario_evidence.py | 10 |  | 10 |  |
| tests/optim/test_scenario_run.py | 30 |  | 30 |  |
| tests/optim/test_spec_loop_web_step.py |  |  | 1 |  |
| Total | 123 | 6 | 124 | 6 |

- The exception at the end: `FileNotFoundError` 102 (96 failed, 6 errors); `AssertionError` 16; `sketch2sim.optim.m2_invocation.MissingSource` 12. The `FileNotFoundError` codes:
  - WinError 3: 94 (the paths named are 266 to 570 characters long; one message names no path);
  - Errno 2: 6 (four paths of 260 characters, two of 262);
  - WinError 206: 2 (252 characters).
- 105 of the 130 end in a `FileNotFoundError` or in an `AssertionError` that quotes WinError 3: the same 105 tests as on 11c0149 and 325d136. 104 of them name a path of 252 to 570 characters; one names no path (`tests/optim/test_m2_run6_evidence.py::test_verified_host_declarations_do_not_import_historical_science_into_m2`, WinError 3 at `sketch2sim\optim\m2_invocation.py:76`).
- The `AssertionError` texts. They are numbered within this entry, cut at the first 200 characters and taken from the E lines of the final exception; `\n` stands for a line break.

```text
Q1 (4: 1 failed at tests\optim\test_m2_first_e1_attestation.py:451, 1 failed at tests\optim\test_m2_first_e1_attestation.py:610, 1 failed at tests\optim\test_m2_first_e1_attestation.py:633, 1 failed at tests\optim\test_m2_first_e1_attestation.py:696): AssertionError: first-e1: Run 6 historical acceptance is retained; unqualified M2 planning source: sketch2sim/optim/completion_exec.py
Q2 (3: 3 failed at tests\optim\test_m2_deferred_run3.py:231): AssertionError: Traceback (most recent call last):\n  File "C:\work\wt_c_suites_run\tests\optim\test_m2_deferred_run3.py", line 15, in <module>\n    import pytest\nModuleNotFoundError: No module named
Q3 (2: 1 failed at tests\optim\test_m2_run6_evidence.py:678, 1 failed at tests\optim\test_m2_run6_evidence.py:694): AssertionError: Regex pattern did not match.\nExpected regex: 'unqualified M2 planning source: sketch2sim/optim/spec_manifest.py'\nActual message: 'Run 6 historical acceptance is retained; unqualified
Q4 (1: 1 failed at tests\optim\test_m2_first_e1_attestation.py:549): AssertionError: assert 'fresh paid evaluation on an empty ledger' in 'first-e1: Run 6 historical acceptance is retained; unqualified M2 planning source: sketch2sim/optim/completion_exec.py\n'\n+  wher
Q5 (1: 1 failed at tests\optim\test_m2_run4_evidence.py:1061): AssertionError: assert 'D15 accepted-base identity' in 'first-e1: Run 6 historical acceptance is retained; unqualified M2 planning source: sketch2sim/optim/completion_exec.py\n'\n+  where 'first-e1: R
Q6 (1: 1 failed at tests\optim\test_scenario_run.py:402): AssertionError: Regex pattern did not match.\nExpected regex: 'fixture interruption'\nActual message: "[WinError 3] 系统找不到指定的路径。: 'C:\\\\Users\\\\JSP\\\\AppData\\\\Local\\\\Temp\\\\pytest-of-JSP\\\\pyt
Q7 (1: 1 failed at tests\optim\test_scenario_run.py:724): AssertionError: Regex pattern did not match.\nExpected regex: 'did not return'\nActual message: "[WinError 3] 系统找不到指定的路径。: 'C:\\\\Users\\\\JSP\\\\AppData\\\\Local\\\\Temp\\\\pytest-of-JSP\\\\pytest-13
Q8 (1: 1 failed at tests\optim\test_scenario_run.py:829): AssertionError: Regex pattern did not match.\nExpected regex: 'completion time'\nActual message: "[WinError 3] 系统找不到指定的路径。: 'C:\\\\Users\\\\JSP\\\\AppData\\\\Local\\\\Temp\\\\pytest-of-JSP\\\\pytest-1
Q9 (1: 1 failed at tests\optim\test_scenario_run.py:867): assert False\n+  where False = wait(timeout=15)\n+    where wait = <threading.Event at 0x2dca74801d0: unset>.wait
Q10 (1: 1 failed at tests\optim\test_spec_loop_web_step.py:373): assert 8 == 2
```

- Every failed test and every error, by its full name, with its exception and the quote of an `AssertionError`. "new" marks a test that did not fail or err in 11c0149. "not in 458b060's entry" marks a test that 458b060's entry does not hold, and "named in 31.1, item 4" the two tests that 31.1, item 4, names.

```text
FAILED tests/optim/test_capex_gap_reporting.py::test_f2_and_w9_identify_the_same_search_register_and_replay_it | FileNotFoundError (WinError 3; path length 486)
FAILED tests/optim/test_capex_gap_reporting.py::test_later_gap_in_an_unpinned_run_root_cannot_establish_search_evidence | FileNotFoundError (WinError 3; path length 518)
FAILED tests/optim/test_capex_gap_reporting.py::test_legacy_no_gap_still_reports_and_refuses_a_later_addition | FileNotFoundError (WinError 3; path length 486)
FAILED tests/optim/test_capex_gap_reporting.py::test_legacy_w9_replays_a_sealed_assessment_after_a_later_gap | FileNotFoundError (WinError 3; path length 266)
FAILED tests/optim/test_capex_gap_reporting.py::test_a_gap_present_at_the_original_search_survives_w9_only_recovery | FileNotFoundError (WinError 3; path length 266)
FAILED tests/optim/test_m2_deferred_run3.py::test_fresh_process_import_boundary[first-e1] | AssertionError [Q2]
FAILED tests/optim/test_m2_deferred_run3.py::test_fresh_process_import_boundary[verify-first] | AssertionError [Q2]
FAILED tests/optim/test_m2_deferred_run3.py::test_fresh_process_import_boundary[producer-first] | AssertionError [Q2]
FAILED tests/optim/test_m2_first_e1_attempt3.py::test_third_science_and_m2_spend_the_same_c0_point_only_once | sketch2sim.optim.m2_invocation.MissingSource
FAILED tests/optim/test_m2_first_e1_attestation.py::test_public_one_paid_first_only_and_cross_study_import_and_repeat_refused | AssertionError [Q1]
FAILED tests/optim/test_m2_first_e1_attestation.py::test_ledger_inserted_after_preflight_is_rejected_under_its_lease | AssertionError [Q4]
FAILED tests/optim/test_m2_first_e1_attestation.py::test_unrelated_input_name_preserves_ordinary_run6_public_evaluation | AssertionError [Q1]
FAILED tests/optim/test_m2_first_e1_attestation.py::test_paid_comparison_uses_freshly_audited_readings | AssertionError [Q1]
FAILED tests/optim/test_m2_first_e1_attestation.py::test_ordinary_c0_writer_cannot_enter_during_paid_evaluation_or_terminal_accounting | AssertionError [Q1]
FAILED tests/optim/test_m2_first_e1_driver.py::test_first_e1_public_owner_pays_once_and_separate_terminal_can_only_read | sketch2sim.optim.m2_invocation.MissingSource
FAILED tests/optim/test_m2_first_e1_driver.py::test_stale_or_foreign_context_and_tampered_producer_do_not_reach_a_session | sketch2sim.optim.m2_invocation.MissingSource
FAILED tests/optim/test_m2_first_e1_driver.py::test_fixed_structure_refusal_keeps_no_paid_call | sketch2sim.optim.m2_invocation.MissingSource
FAILED tests/optim/test_m2_first_e1_driver.py::test_recovery_cap_evidence_identifies_the_observed_reset_event | sketch2sim.optim.m2_invocation.MissingSource
FAILED tests/optim/test_m2_first_e1_driver.py::test_session_must_be_the_registered_object_before_open_or_spend | sketch2sim.optim.m2_invocation.MissingSource
FAILED tests/optim/test_m2_first_e1_driver.py::test_similar_material_objects_cannot_replace_the_single_authorized_grant | sketch2sim.optim.m2_invocation.MissingSource
FAILED tests/optim/test_m2_first_e1_driver.py::test_measured_heater_duty_difference_preserves_the_negative_paid_row | sketch2sim.optim.m2_invocation.MissingSource
FAILED tests/optim/test_m2_run6_evidence.py::test_only_producer_base_and_registered_inputs_can_supply_the_study | sketch2sim.optim.m2_invocation.MissingSource
FAILED tests/optim/test_m2_run6_evidence.py::test_two_public_standin_purposes_preserve_d15_and_paid_accounting | AssertionError [Q5]
FAILED tests/optim/test_m2_run6_evidence.py::test_verified_host_declarations_do_not_import_historical_science_into_m2 | FileNotFoundError (WinError 3)
FAILED tests/optim/test_m2_run6_evidence.py::test_historical_verdict_is_independent_of_downstream_plan_compatibility | sketch2sim.optim.m2_invocation.MissingSource
FAILED tests/optim/test_m2_run6_evidence.py::test_exact_run6_planner_editions[old-catalogue-old-capex-first_e1] | sketch2sim.optim.m2_invocation.MissingSource
FAILED tests/optim/test_m2_run6_evidence.py::test_exact_run6_planner_editions[study-catalogue-study-capex-first_e1] | sketch2sim.optim.m2_invocation.MissingSource
FAILED tests/optim/test_m2_run6_evidence.py::test_changed_run6_planner_source_prevents_reconstruction[e1_wrong_source] | AssertionError [Q3]
FAILED tests/optim/test_m2_run6_evidence.py::test_a_later_unqualified_source_keeps_its_historical_verdict | AssertionError [Q3]
FAILED tests/optim/test_nominal_report.py::test_f1_to_f2_finished_report_with_measured_pairs[0] | FileNotFoundError (WinError 3; path length 486)
FAILED tests/optim/test_nominal_report.py::test_f1_to_f2_finished_report_with_measured_pairs[1] | FileNotFoundError (WinError 3; path length 486)
FAILED tests/optim/test_nominal_report.py::test_f1_to_f2_finished_report_with_measured_pairs[2] | FileNotFoundError (WinError 3; path length 486)
FAILED tests/optim/test_nominal_report.py::test_pre_phase_one_no_reference | FileNotFoundError (WinError 3; path length 486)
FAILED tests/optim/test_nominal_report.py::test_stale_f1_delivery_or_changed_ledger_cannot_replace_report | FileNotFoundError (WinError 3; path length 486)
FAILED tests/optim/test_nominal_report.py::test_report_only_finance_rerender_costs_no_solve_or_change_to_f1 | FileNotFoundError (WinError 3; path length 486)
FAILED tests/optim/test_nominal_report.py::test_foreign_cold_metrics_cannot_be_rendered_with_true_index | FileNotFoundError (WinError 3; path length 486)
FAILED tests/optim/test_nominal_report.py::test_w9_matrix_is_content_addressed_and_weight_rerender_preserves_it | FileNotFoundError (WinError 3; path length 486)
FAILED tests/optim/test_nominal_report.py::test_aggregate_only_historical_report_uses_f1_producing_identity | FileNotFoundError (WinError 3; path length 486)
FAILED tests/optim/test_nominal_report.py::test_reopened_terminal_with_no_new_rows_cannot_publish_a_finished_report | FileNotFoundError (WinError 3; path length 486)
FAILED tests/optim/test_nominal_report.py::test_external_candidate_attempt_and_selection_retrievable_from_published_receipt | FileNotFoundError (WinError 206; path length 252)
FAILED tests/optim/test_nominal_report.py::test_unknown_verified_emission_breakdown_remains_unknown_in_published_report | FileNotFoundError (WinError 3; path length 486)
FAILED tests/optim/test_nominal_report.py::test_unresolved_fronts_retain_the_actual_e3_pair_evidence[insufficient_calibration] | FileNotFoundError (WinError 3; path length 486)
FAILED tests/optim/test_nominal_report.py::test_unresolved_fronts_retain_the_actual_e3_pair_evidence[estimator_sensitive] | FileNotFoundError (WinError 3; path length 486)
FAILED tests/optim/test_nominal_report.py::test_unresolved_fronts_retain_the_actual_e3_pair_evidence[incomplete_evidence] | FileNotFoundError (WinError 3; path length 486)
FAILED tests/optim/test_nominal_report.py::test_report_status_distinguishes_an_old_intact_bundle_from_new_front_and_retry | FileNotFoundError (WinError 3; path length 486)
FAILED tests/optim/test_nominal_report.py::test_bound_prior_sources_survive_a_later_base_and_reject_unrelated_current_inputs | FileNotFoundError (WinError 3; path length 486)
FAILED tests/optim/test_nominal_report.py::test_direct_historical_source_bytes_require_independent_producing_pins | FileNotFoundError (WinError 3; path length 486)
FAILED tests/optim/test_nominal_report.py::test_rendered_native_conventions_from_a_real_f1_front_and_stored_w9_attempts[-2.5-True] | FileNotFoundError (Errno 2; path length 260)
FAILED tests/optim/test_nominal_report.py::test_rendered_native_conventions_from_a_real_f1_front_and_stored_w9_attempts[200.0-False] | FileNotFoundError (Errno 2; path length 260)
FAILED tests/optim/test_nominal_report.py::test_recheck_only_relevant_c0_claims_at_the_report_commit[producer_base_key] | FileNotFoundError (WinError 3; path length 486)
FAILED tests/optim/test_nominal_report.py::test_recheck_only_relevant_c0_claims_at_the_report_commit[selected_snapshot] | FileNotFoundError (WinError 3; path length 486)
FAILED tests/optim/test_nominal_report.py::test_recheck_only_relevant_c0_claims_at_the_report_commit[unrelated_invocation] | FileNotFoundError (WinError 3; path length 486)
FAILED tests/optim/test_nominal_report.py::test_c0_can_replace_its_manifest_while_f2_reads_the_open_generation | FileNotFoundError (WinError 3; path length 486)
FAILED tests/optim/test_nominal_report.py::test_archived_legacy_sources_remain_available_on_a_frozen_weight_only_presentation | FileNotFoundError (WinError 3; path length 486)
FAILED tests/optim/test_nominal_report.py::test_report_status_rechecks_original_case_with_intact_delivered_copies[replaced] | FileNotFoundError (WinError 3; path length 486)
FAILED tests/optim/test_nominal_report.py::test_report_status_rechecks_original_case_with_intact_delivered_copies[missing] | FileNotFoundError (WinError 3; path length 486)
FAILED tests/optim/test_nominal_report.py::test_report_status_rechecks_original_case_with_intact_delivered_copies[earlier_receipt] | FileNotFoundError (WinError 3; path length 486)
FAILED tests/optim/test_nominal_report.py::test_actual_report_names_weight_convention_and_arithmetic_coverage | FileNotFoundError (WinError 3; path length 486)
FAILED tests/optim/test_nominal_report.py::test_regular_report_lists_every_linear_only_subject_and_affected_objective | FileNotFoundError (WinError 3; path length 486)
FAILED tests/optim/test_nominal_report.py::test_cold_negative_slack_keeps_its_sign_and_units_at_zero_official_width | FileNotFoundError (WinError 3; path length 486)
FAILED tests/optim/test_nominal_report.py::test_report_and_basis_show_the_estimate_bound_to_the_stored_study | FileNotFoundError (WinError 3; path length 486)
FAILED tests/optim/test_nominal_report.py::test_reactor_shell_pair_survives_missing_plant_capex_and_no_front[representative] | FileNotFoundError (WinError 3; path length 500)
FAILED tests/optim/test_nominal_report.py::test_reactor_shell_pair_survives_missing_plant_capex_and_no_front[historical] | FileNotFoundError (WinError 3; path length 500)
FAILED tests/optim/test_nominal_report.py::test_reactor_shell_pair_survives_missing_plant_capex_and_no_front[gap_source] | FileNotFoundError (WinError 3; path length 500)
FAILED tests/optim/test_nominal_report.py::test_reactor_shell_pair_survives_missing_plant_capex_and_no_front[wrong_ratio] | FileNotFoundError (WinError 3; path length 500)
FAILED tests/optim/test_nominal_report.py::test_reactor_shell_pair_survives_missing_plant_capex_and_no_front[hydraulic_source] | FileNotFoundError (WinError 3; path length 500)
FAILED tests/optim/test_pareto_run.py::test_finish_and_repeat_stopped_e3[0] | FileNotFoundError (WinError 3; path length 496)
FAILED tests/optim/test_pareto_run.py::test_finish_and_repeat_stopped_e3[1] | FileNotFoundError (WinError 3; path length 496)
FAILED tests/optim/test_pareto_run.py::test_finish_and_repeat_stopped_e3[2] | FileNotFoundError (WinError 3; path length 496)
FAILED tests/optim/test_pareto_run.py::test_cli_reports_the_estimate_used_by_f2[None] | FileNotFoundError (WinError 3; path length 496)
FAILED tests/optim/test_pareto_run.py::test_cli_reports_the_estimate_used_by_f2[verified] | FileNotFoundError (WinError 3; path length 496)
FAILED tests/optim/test_pareto_run.py::test_cli_reports_the_estimate_used_by_f2[research] | FileNotFoundError (WinError 3; path length 496)
FAILED tests/optim/test_pareto_run.py::test_early_budget_and_reopened_search_are_distinct | FileNotFoundError (WinError 3; path length 496)
FAILED tests/optim/test_pareto_run.py::test_weight_only_cli_uses_named_c0_snapshot_for_legacy_record | FileNotFoundError (WinError 3; path length 496)
FAILED tests/optim/test_pareto_run.py::test_missing_f2_source_retains_verified_f1_and_retries | FileNotFoundError (WinError 3; path length 496)
FAILED tests/optim/test_pareto_run.py::test_reads_d12_edits_from_the_producing_base_only | FileNotFoundError (WinError 3; path length 496)
FAILED tests/optim/test_pareto_run.py::test_interrupted_f2_report_can_be_retried_from_the_same_costed_ledger | FileNotFoundError (WinError 3; path length 496)
FAILED tests/optim/test_pareto_run.py::test_concurrent_c0_registration_and_paid_completion_survive | FileNotFoundError (WinError 3; path length 496)
FAILED tests/optim/test_pareto_run.py::test_newer_root_basis_cannot_replace_historical_case[True-True] | FileNotFoundError (WinError 3; path length 496)
FAILED tests/optim/test_pareto_run.py::test_interrupted_weight_rerender_identifies_old_report_and_realigns | FileNotFoundError (WinError 3; path length 496)
FAILED tests/optim/test_pareto_run.py::test_first_historical_report_uses_checked_m2_source_paths | FileNotFoundError (WinError 3; path length 496)
FAILED tests/optim/test_pareto_run.py::test_old_report_keeps_its_front_identity_when_source_archive_is_unavailable | FileNotFoundError (WinError 3; path length 496)
FAILED tests/optim/test_pareto_run.py::test_d12_stage_count_uses_the_declared_typed_column_member | FileNotFoundError (WinError 3; path length 496)
FAILED tests/optim/test_scenario_evidence.py::test_receipt_pins_matrix_and_reloads_without_new_assessment | FileNotFoundError (WinError 3; path length 546)
FAILED tests/optim/test_scenario_evidence.py::test_distinct_source_and_target_receipt_survives_replacement | FileNotFoundError (WinError 3; path length 566)
FAILED tests/optim/test_scenario_evidence.py::test_all_three_tolerances_change_observed_feasibility_and_report_choices | FileNotFoundError (WinError 3; path length 564)
FAILED tests/optim/test_scenario_evidence.py::test_previous_native_receipt_is_retrievable_without_inheriting_old_acceptance | FileNotFoundError (WinError 3; path length 566)
FAILED tests/optim/test_scenario_evidence.py::test_qualified_study_keeps_its_original_bytes_through_portable_w9_receipt | FileNotFoundError (WinError 3; path length 570)
FAILED tests/optim/test_scenario_evidence.py::test_scoped_tray_receipt_replays_the_verified_e1_configuration[C0-0.2] | FileNotFoundError (Errno 2; path length 260) | not in 458b060's entry; named in 31.1, item 4
FAILED tests/optim/test_scenario_evidence.py::test_scoped_tray_receipt_replays_the_verified_e1_configuration[C0-0.3] | FileNotFoundError (Errno 2; path length 260) | not in 458b060's entry; named in 31.1, item 4
FAILED tests/optim/test_scenario_evidence.py::test_genuine_lost_cold_save_reports_only_its_ledger_subtotal_through_f2 | FileNotFoundError (WinError 3; path length 518)
FAILED tests/optim/test_scenario_evidence.py::test_received_legacy_time_binds_original_pre_run_code_and_ledger[567b0d5feb8dc8adca0cbb40ed920888e5f6ad1a663f281afb2d5a375b7ae637-0.4-e1_candidate-True] | FileNotFoundError (Errno 2; path length 262)
FAILED tests/optim/test_scenario_evidence.py::test_received_legacy_time_binds_original_pre_run_code_and_ledger[d9b81af864a84f755e9ea381429b651daef2faf0b21241f0310b3c1b2eb75cf9-0.4-e1_candidate-True] | FileNotFoundError (Errno 2; path length 262)
FAILED tests/optim/test_scenario_run.py::test_recost_from_reported_case_then_reuse_without_another_calculation | FileNotFoundError (WinError 3; path length 266)
FAILED tests/optim/test_scenario_run.py::test_unfunded_e2_is_deferred_without_new_attempt_or_solve[absent] | FileNotFoundError (WinError 3; path length 266)
FAILED tests/optim/test_scenario_run.py::test_unfunded_e2_is_deferred_without_new_attempt_or_solve[reserved] | FileNotFoundError (WinError 3; path length 266)
FAILED tests/optim/test_scenario_run.py::test_unfunded_e2_is_deferred_without_new_attempt_or_solve[wrong_readiness] | FileNotFoundError (WinError 3; path length 266)
FAILED tests/optim/test_scenario_run.py::test_unfunded_e2_is_deferred_without_new_attempt_or_solve[stop] | FileNotFoundError (WinError 3; path length 266)
FAILED tests/optim/test_scenario_run.py::test_altered_or_wrong_case_packet_cannot_supply_a_stage_result | FileNotFoundError (WinError 3; path length 498)
FAILED tests/optim/test_scenario_run.py::test_normal_native_import_and_persistent_consumer_without_a_native_allowance | FileNotFoundError (WinError 3; path length 266)
FAILED tests/optim/test_scenario_run.py::test_conflicting_attempt_and_foreign_or_unknown_request_preserve_history | FileNotFoundError (WinError 3; path length 266)
FAILED tests/optim/test_scenario_run.py::test_all_missing_stage_data_are_visible_and_changed_generation_refuses | FileNotFoundError (WinError 3; path length 498)
FAILED tests/optim/test_scenario_run.py::test_old_front_refuses_a_newly_installed_presentation | FileNotFoundError (WinError 3; path length 266)
FAILED tests/optim/test_scenario_run.py::test_recover_interrupted_import_and_keep_first_observation | AssertionError [Q6]
FAILED tests/optim/test_scenario_run.py::test_elapsed_work_can_spend_the_reserved_interval_before_recost | FileNotFoundError (WinError 3; path length 266)
FAILED tests/optim/test_scenario_run.py::test_subject_from_other_case_and_substituted_economics_are_not_reused | FileNotFoundError (WinError 3; path length 266)
FAILED tests/optim/test_scenario_run.py::test_time_release_covers_all_unassessed_tied_candidates | FileNotFoundError (WinError 3; path length 266)
FAILED tests/optim/test_scenario_run.py::test_busy_source_and_replaced_relevant_register_cannot_publish | FileNotFoundError (WinError 3; path length 266)
FAILED tests/optim/test_scenario_run.py::test_empty_verified_cohort_costs_nothing | FileNotFoundError (WinError 3; path length 498)
FAILED tests/optim/test_scenario_run.py::test_an_authenticated_read_of_the_wrong_stage_count_cannot_be_admitted | FileNotFoundError (WinError 3; path length 266)
FAILED tests/optim/test_scenario_run.py::test_matching_numerics_cannot_admit_a_substituted_first_economic_plan | FileNotFoundError (WinError 3; path length 266)
FAILED tests/optim/test_scenario_run.py::test_scoped_e2_reuse_needs_no_design_basis_or_second_assessment | FileNotFoundError (WinError 3; path length 266)
FAILED tests/optim/test_scenario_run.py::test_unproved_historical_register_keeps_a_missing_source_record | FileNotFoundError (WinError 3; path length 498)
FAILED tests/optim/test_scenario_run.py::test_native_packet_cannot_become_two_measurements_and_distinct_run_is_retained | FileNotFoundError (WinError 3; path length 266)
FAILED tests/optim/test_scenario_run.py::test_interrupted_e2_has_item_time_and_only_unfinished_cost_on_retry | AssertionError [Q7]
FAILED tests/optim/test_scenario_run.py::test_pinned_packet_restoration_and_private_snapshot_survive_external_disappearance | FileNotFoundError (WinError 3; path length 266)
FAILED tests/optim/test_scenario_run.py::test_last_physical_recheck_preserves_sealed_attempt_after_replacement | FileNotFoundError (WinError 3; path length 266)
FAILED tests/optim/test_scenario_run.py::test_sealed_e2_with_interrupted_timing_keeps_its_charge_and_unknown_duration | AssertionError [Q8]
FAILED tests/optim/test_scenario_run.py::test_overlapping_native_import_retries_one_measured_source | AssertionError [Q9]
FAILED tests/optim/test_scenario_run.py::test_f2_and_offline_reuse_keep_an_unproven_old_e2_attempt_unassessed | FileNotFoundError (WinError 206; path length 252)
FAILED tests/optim/test_scenario_run.py::test_real_observer_through_phase_one_f1_native_inventory_w9_and_f2 | FileNotFoundError (WinError 3; path length 518)
FAILED tests/optim/test_scenario_run.py::test_dispatcher_reconstructs_full_study_binding_from_signed_tray_control | FileNotFoundError (WinError 3; path length 276)
FAILED tests/optim/test_scenario_run.py::test_full_study_register_dispatches_only_the_free_condenser_comparison | FileNotFoundError (WinError 3; path length 498)
FAILED tests/optim/test_spec_loop_web_step.py::test_without_c_rs_wrapper_web_is_refused | AssertionError [Q10] | new | not in 458b060's entry
ERROR tests/optim/test_capex_gap_reporting.py::test_w9_and_first_f2_refuse_c0_reassignment_after_a_proven_scope[same-bytes-another-path] | FileNotFoundError (WinError 3; path length 266)
ERROR tests/optim/test_capex_gap_reporting.py::test_w9_and_first_f2_refuse_c0_reassignment_after_a_proven_scope[different-bytes-and-path] | FileNotFoundError (WinError 3; path length 266)
ERROR tests/optim/test_capex_gap_reporting.py::test_first_f2_and_w9_read_relocated_w9_register_under_its_original_identity[all] | FileNotFoundError (WinError 3; path length 266)
ERROR tests/optim/test_capex_gap_reporting.py::test_first_f2_and_w9_read_relocated_w9_register_under_its_original_identity[digest] | FileNotFoundError (WinError 3; path length 266)
ERROR tests/optim/test_capex_gap_reporting.py::test_first_f2_and_w9_read_relocated_w9_register_under_its_original_identity[neither] | FileNotFoundError (WinError 3; path length 266)
ERROR tests/optim/test_capex_gap_reporting.py::test_unrelated_w9_scope_does_not_supply_register_evidence | FileNotFoundError (WinError 3; path length 266)
```

- The skipped tests (29.1, item 4; 31.1, item 7), as pytest 9.2.0 prints them with `-rs --no-fold-skipped`: one line per test, its full name, then ` - ` and its reason, which pytest begins with `Skipped: `.

```text
SKIPPED tests/optim/test_full_study_store_regression_receipt.py::test_historical_science_is_preserved_and_the_one_use_account_stays_ineligible - Skipped: archived first-E1 receipt is absent from this checkout
SKIPPED tests/optim/test_nominal_report.py::test_local_renderer_brushes_linked_subjects_and_resets - Skipped: the optional Node CLI is needed to exercise the client-side brushes
SKIPPED tests/optim/test_nominal_report.py::test_reactor_shell_pair_survives_missing_plant_capex_and_no_front[qualified_staging] - Skipped: additional integration case requires the locally staged qualification register
SKIPPED tests/optim/test_screening_engine.py::test_the_chain_engine_equals_the_bench_engine_on_the_stored_bench_point - Skipped: the stored bench point (row S1 and run 6's base folder) is not on this machine
SKIPPED tests/optim/test_spec_loop_command.py::test_agents_on_without_the_harness_is_refused_before_any_stage - Skipped: B-S2's harness is on this tree (an integrated tree): the refusal it tests cannot happen here (amendment 12, 12.3, B-S1, item 7)
SKIPPED tests/paper/test_pack_run.py::test_a_link_inside_the_folder_is_refused - Skipped: this machine does not let the test make a symbolic link
```

### Proof of 31.1, item 5 (a): `tests/optim/test_scenario_evidence.py` alone at 748bc54: 70 passed, 10 failed; `[C0-0.2]` and `[C0-0.3]` failed

- What: amendment 31, 31.1, item 5 (a): "in your run folder, detached at 748bc54, run `python -m pytest "tests/optim/test_scenario_evidence.py" -rfEs --tb=line`, without `--basetemp`: the whole file". Run after the round of 11c0149, once its entry was pushed (841823a, 07:39:27 UTC).
- Run folder `C:\work\wt_c_suites_run`, detached at 748bc54e11951a8f8ec6b00979adb93f25325562 for this run and clean (`git status`), then detached again at 11c0149eef91ad84bdcb2a7a06f6838d4360102f, the build of the round, and clean (07:42 UTC).
- Command, from inside the run folder: `$env:PYTHONPATH = 'C:\work\wt_c_suites_run'; C:\work\Sketch2Simulation_FYR_fork\.venv\Scripts\python.exe -m pytest tests/optim/test_scenario_evidence.py -q -p no:cacheprovider -rfEs --tb=line`, without `--basetemp`. `-q -p no:cacheprovider` is added as in each round's command, so that nothing is written into the run folder. Output: `logs\proof_748bc54.log`; clock and exit code: `logs\proof_748bc54.clock.txt`.
- C-R's marker `logs\notes_C\HYSYS_IN_USE_C-R.md`: absent at 07:39 UTC. No Python process was running on machine C at 07:39 UTC.
- Start: 2026-12-03 07:39:53 UTC. End: 2026-12-03 07:41:53 UTC. Both read from the clock by the command line.
- pytest's last line: `10 failed, 70 passed in 116.99s (0:01:56)`. Exit code 1. No test was skipped and none erred.
- The temp folder: `C:\Users\JSP\AppData\Local\Temp\pytest-of-JSP\pytest-122`, a number of three digits. Every path that the messages name lies under it. This run made it: `pytest-of-JSP` held `pytest-113` and `pytest-119` to `pytest-121` before the run, and `pytest-120` to `pytest-122` after it (names only).
- The two tests of 31.1, item 4: both failed.
  - `tests/optim/test_scenario_evidence.py::test_scoped_tray_receipt_replays_the_verified_e1_configuration[C0-0.2]`: `FileNotFoundError: [Errno 2] No such file or directory`, raised at `tempfile.py:255` of Python 3.13; the path it names is 260 characters long, under `pytest-122`.
  - `tests/optim/test_scenario_evidence.py::test_scoped_tray_receipt_replays_the_verified_e1_configuration[C0-0.3]`: the same error, at the same place; its path is 260 characters long, under `pytest-122`.
  - They did not pass, so the line that 31.1, item 5 (a), asks for at the top of this note when they pass under a temp folder with a three-digit number is not written. The state line at the top gives this outcome.
- Each failure of the file, with its error and the length of the path it names (all paths under `pytest-122`):

| Test (`tests/optim/test_scenario_evidence.py::`) | Error, raised at | Path length |
|---|---|---|
| `test_receipt_pins_matrix_and_reloads_without_new_assessment` | `FileNotFoundError` [WinError 3], `sketch2sim\optim\scenario_evidence.py:741` | 546 |
| `test_distinct_source_and_target_receipt_survives_replacement` | `FileNotFoundError` [WinError 3], `sketch2sim\optim\scenario_evidence.py:741` | 566 |
| `test_all_three_tolerances_change_observed_feasibility_and_report_choices` | `FileNotFoundError` [WinError 3], `sketch2sim\optim\scenario_evidence.py:741` | 564 |
| `test_previous_native_receipt_is_retrievable_without_inheriting_old_acceptance` | `FileNotFoundError` [WinError 3], `sketch2sim\optim\scenario_evidence.py:741` | 566 |
| `test_qualified_study_keeps_its_original_bytes_through_portable_w9_receipt` | `FileNotFoundError` [WinError 3], `sketch2sim\optim\scenario_evidence.py:741` | 570 |
| `test_scoped_tray_receipt_replays_the_verified_e1_configuration[C0-0.2]` | `FileNotFoundError` [Errno 2], `tempfile.py:255` | 260 |
| `test_scoped_tray_receipt_replays_the_verified_e1_configuration[C0-0.3]` | `FileNotFoundError` [Errno 2], `tempfile.py:255` | 260 |
| `test_genuine_lost_cold_save_reports_only_its_ledger_subtotal_through_f2` | `FileNotFoundError` [WinError 3], `sketch2sim\optim\scenario_evidence.py:741` | 518 |
| `test_received_legacy_time_binds_original_pre_run_code_and_ledger[567b0d5feb8dc8adca0cbb40ed920888e5f6ad1a663f281afb2d5a375b7ae637-0.4-e1_candidate-True]` | `FileNotFoundError` [Errno 2], `tempfile.py:255` | 262 |
| `test_received_legacy_time_binds_original_pre_run_code_and_ledger[d9b81af864a84f755e9ea381429b651daef2faf0b21241f0310b3c1b2eb75cf9-0.4-e1_candidate-True]` | `FileNotFoundError` [Errno 2], `tempfile.py:255` | 262 |

- Facts beside it, from this runner's lists (data only; this runner judges nothing):
  - The same 10 tests failed in the full runs of 325d136 (temp folder `pytest-107`) and 11c0149 (`pytest-113`), with the same errors and paths of the same lengths as here.
  - In the full run of 748bc54 (04:15:23 to 04:58:02 UTC; temp folder `pytest-99`, two digits), the file had 8 failures: these tests without `[C0-0.2]` and `[C0-0.3]`, which neither failed nor erred there (that run had `-rfE`, so a skip would not show; this run of the file skipped none). Each of the 8 named a path 1 or 2 characters shorter than here: 544, 564, 562, 564, 568 and 516 for the six WinError 3 failures, 261 for each of the two Errno 2 failures.

### 11c0149 (with `-rfEs --no-fold-skipped --tb=line`): 10282 passed, 123 failed, 6 skipped, 6 errors

- Commit: 11c0149eef91ad84bdcb2a7a06f6838d4360102f, the head of `sprint/int-gen-1` at 06:48 UTC on 3 Dec: night build 6 of 31.3 (the night build of Thu 3 Dec, about 06:34). It is eight merges, committed 06:34:02 to 06:34:07 UTC, of `sprint/dec7` at 4c786fb and of `sprint/a-s1-launcher` at b94e1a7, `sprint/a-s3-correction` at 12c622a, `sprint/b-s1-spec-loop` at 8e87b3a, `sprint/b-s2-agents` at 2121c2d, `sprint/p-s1-paper-tools` at 2fedeb8, `sprint/c-r-rehearsal` at e85b245 and `sprint/r-s1-steps` at 37732fb; their messages say the suites of this build run on machine C. It holds 325d136 (`git merge-base --is-ancestor`), with 44 commits since then that are not merges. It holds each of the eight commits that 31.3, item 1, names as new code (`git merge-base --is-ancestor`, one by one): B-S1's 1922d75, eb83f5d, e676834, 8c996b9, 5c817c5, 958b597 and dde14ce, and C-R's f3c8c35. pytest used its default temp folder, `C:\Users\JSP\AppData\Local\Temp\pytest-of-JSP\pytest-113` as the messages show. `git status` of the run folder: detached at that commit and clean, before and after the run.
- Flags: `-rfEs --no-fold-skipped --tb=line`, without `--basetemp`. This is the first run with `--no-fold-skipped` (31.1, item 7: "From your next round on").
- Read before the run (fetch at 06:48 UTC): `sprint/dec7` at 4177a04, with amendment 31. Read during the run, at the timer (fetch at 07:21 UTC): `sprint/dec7` at 94b212d, with amendment 32. Read after the run (fetch at 07:36 UTC): `sprint/dec7` at 166c0fa, with amendment 33. None tells the suite runner to stop (see "Decisions received").
- C-R's marker `logs\notes_C\HYSYS_IN_USE_C-R.md`: absent at 06:49 UTC. Other Python processes were running on machine C when the run started, none of this runner's: from 06:46:43 UTC, `python.exe -m pytest tests/optim/test_run_case.py -q --no-header -p no:cacheprovider -rf --tb=line` in `C:\work\Sketch2Simulation_FYR_fork` (C-R's checkout), with two child processes of `tests\optim\c_r_helpers.py` under pytest's temp folder `pytest-112` (process list with command lines, read at 06:49 UTC). It is no search, and no rule stops this runner for it (only the marker does, step 2; 30.2, item 6). This runner touched none of them.
- `tools\bench\cs4_settings\optim_settings.xlsx`: it exists in the run folder, and git tracks it at this commit (checked at 06:50 UTC).
- Start: 2026-12-03 06:50:10 UTC. End: 2026-12-03 07:33:47 UTC. Both read from the clock by the command line.
- pytest's last line: `123 failed, 10282 passed, 6 skipped, 257 warnings, 6 errors in 2611.82s (0:43:31)`. Exit code 1. Tests counted: 10417, against 10342 in 325d136: 75 more, with 78 more passed and 3 fewer skipped; failed and errors are unchanged. The run shows no xfailed, xpassed or deselected test.
- Against the last result, 325d136 (the build before; since 31.1, item 2, also the build for part tests):
  - New failures: none.
  - New errors: none.
  - Gone: none.
  - Changed: none. The 129 are the same tests as in 325d136, with the same status and exception class. Two `AssertionError` texts differ from 325d136 only in parts that change from run to run: the temp folder's number (`pytest-107` there, `pytest-113` here) and the address of an object. These are Q7 and Q9.
- Against 458b060's entry and the two tests of 31.1, item 4 (24.5, item 6; 31.1, item 4). This is this runner's comparison of the lists; it judges nothing and reads no `PARTS.md`.
  - Failed or erring here and not in 458b060's entry: 2 failed tests, the two that 31.1, item 4, names; no other test and no error. How each ends:
    - `tests/optim/test_scenario_evidence.py::test_scoped_tray_receipt_replays_the_verified_e1_configuration[C0-0.2]`: `FileNotFoundError: [Errno 2] No such file or directory`, raised at `tempfile.py:255` of Python 3.13 (`C:\Users\JSP\AppData\Local\Programs\Python\Python313\Lib\tempfile.py`). The path it names is 260 characters long and lies under pytest's temp folder, `C:\Users\JSP\AppData\Local\Temp\pytest-of-JSP\pytest-113\`.
    - `tests/optim/test_scenario_evidence.py::test_scoped_tray_receipt_replays_the_verified_e1_configuration[C0-0.3]`: the same error, raised at the same place. The path it names is 260 characters long and lies under the same temp folder.
    - Each path ends, as on 325d136, in a folder named by a SHA-256 and a temporary name `.preparing-` with eight more characters.
  - In 458b060's entry and neither failed nor erring here: 2, the same two as on efd0b15, 748bc54 and 325d136: `tests/optim/test_agents_basis.py::test_until_the_fold_is_built_each_return_found_stops_by_d0s_name` and `tests/optim/test_run_search.py::test_a_flat_plain_base_end_to_end_through_f1_and_f2[True]`.
- Skipped: 6, against 9 on 325d136. Their list follows the list of failed and erring tests, at the end of this entry, each test by its full name (`--no-fold-skipped`).
  - The three tests that 325d136 skipped at `tests\optim\test_agents_basis.py:1020` are not skipped here, and none of them failed or erred: B-S2's tests of 8283bea, which waited for B-S1's `check_column_feeds` (31.1, item 8; 5c817c5 is in this build).
  - The other 6 are skipped at the same places and with the same reasons as on 325d136.
- The new code that 31.3, item 1, names (with 32.4, item 2: C-R's half of 26.8). Each commit adds or changes the test file named after it. No test of these files failed, erred or was skipped here. A test that is not failed, not erring and not skipped has passed; this run has no xfailed and no xpassed test. This runner ran none of these files alone and does not count their tests.
  - B-S1's 1922d75: `tests/optim/test_spec_loop_fork_stops_in_loop.py`.
  - B-S1's eb83f5d (26.8, B-S1's half): `tests/optim/test_spec_loop_answers_check.py`.
  - B-S1's e676834: `tests/optim/test_spec_loop_protected_during_stage.py`.
  - B-S1's 8c996b9: `tests/optim/test_spec_loop_templates.py`, and its helper `tests/optim/b_s1_helpers.py`.
  - B-S1's 5c817c5: `tests/optim/test_spec_loop_column_feeds_check.py`.
  - B-S1's 958b597: `tests/optim/test_hysys_com_facts.py`.
  - B-S1's dde14ce: `tests/optim/test_spec_loop_protected_folder.py`.
  - C-R's f3c8c35 (26.8, C-R's half): `tests/optim/test_run_case.py`, and its helper `tests/optim/c_r_helpers.py`.
- Where they are. All 129 failed and erring tests (123 failed, 6 errors) are in `tests\optim`; none is in `tests\paper`. Of the 6 skipped, 5 are in `tests\optim` and 1 in `tests\paper`.

| File | 325d136: failed | 325d136: errors | 11c0149: failed | 11c0149: errors |
|---|---|---|---|---|
| tests/optim/test_capex_gap_reporting.py | 5 | 6 | 5 | 6 |
| tests/optim/test_m2_deferred_run3.py | 3 |  | 3 |  |
| tests/optim/test_m2_first_e1_attempt3.py | 1 |  | 1 |  |
| tests/optim/test_m2_first_e1_attestation.py | 5 |  | 5 |  |
| tests/optim/test_m2_first_e1_driver.py | 7 |  | 7 |  |
| tests/optim/test_m2_run6_evidence.py | 8 |  | 8 |  |
| tests/optim/test_nominal_report.py | 37 |  | 37 |  |
| tests/optim/test_pareto_run.py | 17 |  | 17 |  |
| tests/optim/test_scenario_evidence.py | 10 |  | 10 |  |
| tests/optim/test_scenario_run.py | 30 |  | 30 |  |
| Total | 123 | 6 | 123 | 6 |

- The exception at the end: `FileNotFoundError` 102 (96 failed, 6 errors); `AssertionError` 15; `sketch2sim.optim.m2_invocation.MissingSource` 12. The `FileNotFoundError` codes:
  - WinError 3: 94 (the paths named are 266 to 570 characters long; one message names no path);
  - Errno 2: 6 (four paths of 260 characters, two of 262);
  - WinError 206: 2 (252 characters).
- 105 of the 129 end in a `FileNotFoundError` or in an `AssertionError` that quotes WinError 3: the same 105 tests as on 325d136, that is the same 103 tests as on 748bc54, efd0b15 and afccab1, and the two tests of 31.1, item 4. 104 of them name a path of 252 to 570 characters. One names no path: `tests/optim/test_m2_run6_evidence.py::test_verified_host_declarations_do_not_import_historical_science_into_m2`, whose message, raised at `sketch2sim\optim\m2_invocation.py:76`, is WinError 3 without a path. A correction: the entries of efd0b15, 748bc54 and 325d136 and "For Haochen", item 1, count this test among those whose error "names a path". Its message names no path in those runs and on afccab1, as each of those entries says in its line on WinError 3 ("one message names no path"). So of the 103 tests, 102 name a path, and of 325d136's 105, 104 (counted again from this runner's lists, `logs\suites_*.fails.tsv`).
- The `AssertionError` texts. They are numbered within this entry, cut at the first 200 characters and taken from the E lines of the final exception; `\n` stands for a line break.

```text
Q1 (4: 1 failed at tests\optim\test_m2_first_e1_attestation.py:451, 1 failed at tests\optim\test_m2_first_e1_attestation.py:610, 1 failed at tests\optim\test_m2_first_e1_attestation.py:633, 1 failed at tests\optim\test_m2_first_e1_attestation.py:696): AssertionError: first-e1: Run 6 historical acceptance is retained; unqualified M2 planning source: sketch2sim/optim/completion_exec.py
Q2 (3: 3 failed at tests\optim\test_m2_deferred_run3.py:231): AssertionError: Traceback (most recent call last):\n  File "C:\work\wt_c_suites_run\tests\optim\test_m2_deferred_run3.py", line 15, in <module>\n    import pytest\nModuleNotFoundError: No module named
Q3 (2: 1 failed at tests\optim\test_m2_run6_evidence.py:678, 1 failed at tests\optim\test_m2_run6_evidence.py:694): AssertionError: Regex pattern did not match.\nExpected regex: 'unqualified M2 planning source: sketch2sim/optim/spec_manifest.py'\nActual message: 'Run 6 historical acceptance is retained; unqualified
Q4 (1: 1 failed at tests\optim\test_m2_first_e1_attestation.py:549): AssertionError: assert 'fresh paid evaluation on an empty ledger' in 'first-e1: Run 6 historical acceptance is retained; unqualified M2 planning source: sketch2sim/optim/completion_exec.py\n'\n+  wher
Q5 (1: 1 failed at tests\optim\test_m2_run4_evidence.py:1061): AssertionError: assert 'D15 accepted-base identity' in 'first-e1: Run 6 historical acceptance is retained; unqualified M2 planning source: sketch2sim/optim/completion_exec.py\n'\n+  where 'first-e1: R
Q6 (1: 1 failed at tests\optim\test_scenario_run.py:402): AssertionError: Regex pattern did not match.\nExpected regex: 'fixture interruption'\nActual message: "[WinError 3] 系统找不到指定的路径。: 'C:\\\\Users\\\\JSP\\\\AppData\\\\Local\\\\Temp\\\\pytest-of-JSP\\\\pyt
Q7 (1: 1 failed at tests\optim\test_scenario_run.py:724): AssertionError: Regex pattern did not match.\nExpected regex: 'did not return'\nActual message: "[WinError 3] 系统找不到指定的路径。: 'C:\\\\Users\\\\JSP\\\\AppData\\\\Local\\\\Temp\\\\pytest-of-JSP\\\\pytest-11
Q8 (1: 1 failed at tests\optim\test_scenario_run.py:829): AssertionError: Regex pattern did not match.\nExpected regex: 'completion time'\nActual message: "[WinError 3] 系统找不到指定的路径。: 'C:\\\\Users\\\\JSP\\\\AppData\\\\Local\\\\Temp\\\\pytest-of-JSP\\\\pytest-1
Q9 (1: 1 failed at tests\optim\test_scenario_run.py:867): assert False\n+  where False = wait(timeout=15)\n+    where wait = <threading.Event at 0x1a229378530: unset>.wait
```

- Every failed test and every error, by its full name, with its exception and the quote of an `AssertionError`. "new" marks a test that did not fail or err in 325d136; no line here has it. "not in 458b060's entry" marks a test that 458b060's entry does not hold.

```text
FAILED tests/optim/test_capex_gap_reporting.py::test_f2_and_w9_identify_the_same_search_register_and_replay_it | FileNotFoundError (WinError 3; path length 486)
FAILED tests/optim/test_capex_gap_reporting.py::test_later_gap_in_an_unpinned_run_root_cannot_establish_search_evidence | FileNotFoundError (WinError 3; path length 518)
FAILED tests/optim/test_capex_gap_reporting.py::test_legacy_no_gap_still_reports_and_refuses_a_later_addition | FileNotFoundError (WinError 3; path length 486)
FAILED tests/optim/test_capex_gap_reporting.py::test_legacy_w9_replays_a_sealed_assessment_after_a_later_gap | FileNotFoundError (WinError 3; path length 266)
FAILED tests/optim/test_capex_gap_reporting.py::test_a_gap_present_at_the_original_search_survives_w9_only_recovery | FileNotFoundError (WinError 3; path length 266)
FAILED tests/optim/test_m2_deferred_run3.py::test_fresh_process_import_boundary[first-e1] | AssertionError [Q2]
FAILED tests/optim/test_m2_deferred_run3.py::test_fresh_process_import_boundary[verify-first] | AssertionError [Q2]
FAILED tests/optim/test_m2_deferred_run3.py::test_fresh_process_import_boundary[producer-first] | AssertionError [Q2]
FAILED tests/optim/test_m2_first_e1_attempt3.py::test_third_science_and_m2_spend_the_same_c0_point_only_once | sketch2sim.optim.m2_invocation.MissingSource
FAILED tests/optim/test_m2_first_e1_attestation.py::test_public_one_paid_first_only_and_cross_study_import_and_repeat_refused | AssertionError [Q1]
FAILED tests/optim/test_m2_first_e1_attestation.py::test_ledger_inserted_after_preflight_is_rejected_under_its_lease | AssertionError [Q4]
FAILED tests/optim/test_m2_first_e1_attestation.py::test_unrelated_input_name_preserves_ordinary_run6_public_evaluation | AssertionError [Q1]
FAILED tests/optim/test_m2_first_e1_attestation.py::test_paid_comparison_uses_freshly_audited_readings | AssertionError [Q1]
FAILED tests/optim/test_m2_first_e1_attestation.py::test_ordinary_c0_writer_cannot_enter_during_paid_evaluation_or_terminal_accounting | AssertionError [Q1]
FAILED tests/optim/test_m2_first_e1_driver.py::test_first_e1_public_owner_pays_once_and_separate_terminal_can_only_read | sketch2sim.optim.m2_invocation.MissingSource
FAILED tests/optim/test_m2_first_e1_driver.py::test_stale_or_foreign_context_and_tampered_producer_do_not_reach_a_session | sketch2sim.optim.m2_invocation.MissingSource
FAILED tests/optim/test_m2_first_e1_driver.py::test_fixed_structure_refusal_keeps_no_paid_call | sketch2sim.optim.m2_invocation.MissingSource
FAILED tests/optim/test_m2_first_e1_driver.py::test_recovery_cap_evidence_identifies_the_observed_reset_event | sketch2sim.optim.m2_invocation.MissingSource
FAILED tests/optim/test_m2_first_e1_driver.py::test_session_must_be_the_registered_object_before_open_or_spend | sketch2sim.optim.m2_invocation.MissingSource
FAILED tests/optim/test_m2_first_e1_driver.py::test_similar_material_objects_cannot_replace_the_single_authorized_grant | sketch2sim.optim.m2_invocation.MissingSource
FAILED tests/optim/test_m2_first_e1_driver.py::test_measured_heater_duty_difference_preserves_the_negative_paid_row | sketch2sim.optim.m2_invocation.MissingSource
FAILED tests/optim/test_m2_run6_evidence.py::test_only_producer_base_and_registered_inputs_can_supply_the_study | sketch2sim.optim.m2_invocation.MissingSource
FAILED tests/optim/test_m2_run6_evidence.py::test_two_public_standin_purposes_preserve_d15_and_paid_accounting | AssertionError [Q5]
FAILED tests/optim/test_m2_run6_evidence.py::test_verified_host_declarations_do_not_import_historical_science_into_m2 | FileNotFoundError (WinError 3)
FAILED tests/optim/test_m2_run6_evidence.py::test_historical_verdict_is_independent_of_downstream_plan_compatibility | sketch2sim.optim.m2_invocation.MissingSource
FAILED tests/optim/test_m2_run6_evidence.py::test_exact_run6_planner_editions[old-catalogue-old-capex-first_e1] | sketch2sim.optim.m2_invocation.MissingSource
FAILED tests/optim/test_m2_run6_evidence.py::test_exact_run6_planner_editions[study-catalogue-study-capex-first_e1] | sketch2sim.optim.m2_invocation.MissingSource
FAILED tests/optim/test_m2_run6_evidence.py::test_changed_run6_planner_source_prevents_reconstruction[e1_wrong_source] | AssertionError [Q3]
FAILED tests/optim/test_m2_run6_evidence.py::test_a_later_unqualified_source_keeps_its_historical_verdict | AssertionError [Q3]
FAILED tests/optim/test_nominal_report.py::test_f1_to_f2_finished_report_with_measured_pairs[0] | FileNotFoundError (WinError 3; path length 486)
FAILED tests/optim/test_nominal_report.py::test_f1_to_f2_finished_report_with_measured_pairs[1] | FileNotFoundError (WinError 3; path length 486)
FAILED tests/optim/test_nominal_report.py::test_f1_to_f2_finished_report_with_measured_pairs[2] | FileNotFoundError (WinError 3; path length 486)
FAILED tests/optim/test_nominal_report.py::test_pre_phase_one_no_reference | FileNotFoundError (WinError 3; path length 486)
FAILED tests/optim/test_nominal_report.py::test_stale_f1_delivery_or_changed_ledger_cannot_replace_report | FileNotFoundError (WinError 3; path length 486)
FAILED tests/optim/test_nominal_report.py::test_report_only_finance_rerender_costs_no_solve_or_change_to_f1 | FileNotFoundError (WinError 3; path length 486)
FAILED tests/optim/test_nominal_report.py::test_foreign_cold_metrics_cannot_be_rendered_with_true_index | FileNotFoundError (WinError 3; path length 486)
FAILED tests/optim/test_nominal_report.py::test_w9_matrix_is_content_addressed_and_weight_rerender_preserves_it | FileNotFoundError (WinError 3; path length 486)
FAILED tests/optim/test_nominal_report.py::test_aggregate_only_historical_report_uses_f1_producing_identity | FileNotFoundError (WinError 3; path length 486)
FAILED tests/optim/test_nominal_report.py::test_reopened_terminal_with_no_new_rows_cannot_publish_a_finished_report | FileNotFoundError (WinError 3; path length 486)
FAILED tests/optim/test_nominal_report.py::test_external_candidate_attempt_and_selection_retrievable_from_published_receipt | FileNotFoundError (WinError 206; path length 252)
FAILED tests/optim/test_nominal_report.py::test_unknown_verified_emission_breakdown_remains_unknown_in_published_report | FileNotFoundError (WinError 3; path length 486)
FAILED tests/optim/test_nominal_report.py::test_unresolved_fronts_retain_the_actual_e3_pair_evidence[insufficient_calibration] | FileNotFoundError (WinError 3; path length 486)
FAILED tests/optim/test_nominal_report.py::test_unresolved_fronts_retain_the_actual_e3_pair_evidence[estimator_sensitive] | FileNotFoundError (WinError 3; path length 486)
FAILED tests/optim/test_nominal_report.py::test_unresolved_fronts_retain_the_actual_e3_pair_evidence[incomplete_evidence] | FileNotFoundError (WinError 3; path length 486)
FAILED tests/optim/test_nominal_report.py::test_report_status_distinguishes_an_old_intact_bundle_from_new_front_and_retry | FileNotFoundError (WinError 3; path length 486)
FAILED tests/optim/test_nominal_report.py::test_bound_prior_sources_survive_a_later_base_and_reject_unrelated_current_inputs | FileNotFoundError (WinError 3; path length 486)
FAILED tests/optim/test_nominal_report.py::test_direct_historical_source_bytes_require_independent_producing_pins | FileNotFoundError (WinError 3; path length 486)
FAILED tests/optim/test_nominal_report.py::test_rendered_native_conventions_from_a_real_f1_front_and_stored_w9_attempts[-2.5-True] | FileNotFoundError (Errno 2; path length 260)
FAILED tests/optim/test_nominal_report.py::test_rendered_native_conventions_from_a_real_f1_front_and_stored_w9_attempts[200.0-False] | FileNotFoundError (Errno 2; path length 260)
FAILED tests/optim/test_nominal_report.py::test_recheck_only_relevant_c0_claims_at_the_report_commit[producer_base_key] | FileNotFoundError (WinError 3; path length 486)
FAILED tests/optim/test_nominal_report.py::test_recheck_only_relevant_c0_claims_at_the_report_commit[selected_snapshot] | FileNotFoundError (WinError 3; path length 486)
FAILED tests/optim/test_nominal_report.py::test_recheck_only_relevant_c0_claims_at_the_report_commit[unrelated_invocation] | FileNotFoundError (WinError 3; path length 486)
FAILED tests/optim/test_nominal_report.py::test_c0_can_replace_its_manifest_while_f2_reads_the_open_generation | FileNotFoundError (WinError 3; path length 486)
FAILED tests/optim/test_nominal_report.py::test_archived_legacy_sources_remain_available_on_a_frozen_weight_only_presentation | FileNotFoundError (WinError 3; path length 486)
FAILED tests/optim/test_nominal_report.py::test_report_status_rechecks_original_case_with_intact_delivered_copies[replaced] | FileNotFoundError (WinError 3; path length 486)
FAILED tests/optim/test_nominal_report.py::test_report_status_rechecks_original_case_with_intact_delivered_copies[missing] | FileNotFoundError (WinError 3; path length 486)
FAILED tests/optim/test_nominal_report.py::test_report_status_rechecks_original_case_with_intact_delivered_copies[earlier_receipt] | FileNotFoundError (WinError 3; path length 486)
FAILED tests/optim/test_nominal_report.py::test_actual_report_names_weight_convention_and_arithmetic_coverage | FileNotFoundError (WinError 3; path length 486)
FAILED tests/optim/test_nominal_report.py::test_regular_report_lists_every_linear_only_subject_and_affected_objective | FileNotFoundError (WinError 3; path length 486)
FAILED tests/optim/test_nominal_report.py::test_cold_negative_slack_keeps_its_sign_and_units_at_zero_official_width | FileNotFoundError (WinError 3; path length 486)
FAILED tests/optim/test_nominal_report.py::test_report_and_basis_show_the_estimate_bound_to_the_stored_study | FileNotFoundError (WinError 3; path length 486)
FAILED tests/optim/test_nominal_report.py::test_reactor_shell_pair_survives_missing_plant_capex_and_no_front[representative] | FileNotFoundError (WinError 3; path length 500)
FAILED tests/optim/test_nominal_report.py::test_reactor_shell_pair_survives_missing_plant_capex_and_no_front[historical] | FileNotFoundError (WinError 3; path length 500)
FAILED tests/optim/test_nominal_report.py::test_reactor_shell_pair_survives_missing_plant_capex_and_no_front[gap_source] | FileNotFoundError (WinError 3; path length 500)
FAILED tests/optim/test_nominal_report.py::test_reactor_shell_pair_survives_missing_plant_capex_and_no_front[wrong_ratio] | FileNotFoundError (WinError 3; path length 500)
FAILED tests/optim/test_nominal_report.py::test_reactor_shell_pair_survives_missing_plant_capex_and_no_front[hydraulic_source] | FileNotFoundError (WinError 3; path length 500)
FAILED tests/optim/test_pareto_run.py::test_finish_and_repeat_stopped_e3[0] | FileNotFoundError (WinError 3; path length 496)
FAILED tests/optim/test_pareto_run.py::test_finish_and_repeat_stopped_e3[1] | FileNotFoundError (WinError 3; path length 496)
FAILED tests/optim/test_pareto_run.py::test_finish_and_repeat_stopped_e3[2] | FileNotFoundError (WinError 3; path length 496)
FAILED tests/optim/test_pareto_run.py::test_cli_reports_the_estimate_used_by_f2[None] | FileNotFoundError (WinError 3; path length 496)
FAILED tests/optim/test_pareto_run.py::test_cli_reports_the_estimate_used_by_f2[verified] | FileNotFoundError (WinError 3; path length 496)
FAILED tests/optim/test_pareto_run.py::test_cli_reports_the_estimate_used_by_f2[research] | FileNotFoundError (WinError 3; path length 496)
FAILED tests/optim/test_pareto_run.py::test_early_budget_and_reopened_search_are_distinct | FileNotFoundError (WinError 3; path length 496)
FAILED tests/optim/test_pareto_run.py::test_weight_only_cli_uses_named_c0_snapshot_for_legacy_record | FileNotFoundError (WinError 3; path length 496)
FAILED tests/optim/test_pareto_run.py::test_missing_f2_source_retains_verified_f1_and_retries | FileNotFoundError (WinError 3; path length 496)
FAILED tests/optim/test_pareto_run.py::test_reads_d12_edits_from_the_producing_base_only | FileNotFoundError (WinError 3; path length 496)
FAILED tests/optim/test_pareto_run.py::test_interrupted_f2_report_can_be_retried_from_the_same_costed_ledger | FileNotFoundError (WinError 3; path length 496)
FAILED tests/optim/test_pareto_run.py::test_concurrent_c0_registration_and_paid_completion_survive | FileNotFoundError (WinError 3; path length 496)
FAILED tests/optim/test_pareto_run.py::test_newer_root_basis_cannot_replace_historical_case[True-True] | FileNotFoundError (WinError 3; path length 496)
FAILED tests/optim/test_pareto_run.py::test_interrupted_weight_rerender_identifies_old_report_and_realigns | FileNotFoundError (WinError 3; path length 496)
FAILED tests/optim/test_pareto_run.py::test_first_historical_report_uses_checked_m2_source_paths | FileNotFoundError (WinError 3; path length 496)
FAILED tests/optim/test_pareto_run.py::test_old_report_keeps_its_front_identity_when_source_archive_is_unavailable | FileNotFoundError (WinError 3; path length 496)
FAILED tests/optim/test_pareto_run.py::test_d12_stage_count_uses_the_declared_typed_column_member | FileNotFoundError (WinError 3; path length 496)
FAILED tests/optim/test_scenario_evidence.py::test_receipt_pins_matrix_and_reloads_without_new_assessment | FileNotFoundError (WinError 3; path length 546)
FAILED tests/optim/test_scenario_evidence.py::test_distinct_source_and_target_receipt_survives_replacement | FileNotFoundError (WinError 3; path length 566)
FAILED tests/optim/test_scenario_evidence.py::test_all_three_tolerances_change_observed_feasibility_and_report_choices | FileNotFoundError (WinError 3; path length 564)
FAILED tests/optim/test_scenario_evidence.py::test_previous_native_receipt_is_retrievable_without_inheriting_old_acceptance | FileNotFoundError (WinError 3; path length 566)
FAILED tests/optim/test_scenario_evidence.py::test_qualified_study_keeps_its_original_bytes_through_portable_w9_receipt | FileNotFoundError (WinError 3; path length 570)
FAILED tests/optim/test_scenario_evidence.py::test_scoped_tray_receipt_replays_the_verified_e1_configuration[C0-0.2] | FileNotFoundError (Errno 2; path length 260) | not in 458b060's entry; named in 31.1, item 4
FAILED tests/optim/test_scenario_evidence.py::test_scoped_tray_receipt_replays_the_verified_e1_configuration[C0-0.3] | FileNotFoundError (Errno 2; path length 260) | not in 458b060's entry; named in 31.1, item 4
FAILED tests/optim/test_scenario_evidence.py::test_genuine_lost_cold_save_reports_only_its_ledger_subtotal_through_f2 | FileNotFoundError (WinError 3; path length 518)
FAILED tests/optim/test_scenario_evidence.py::test_received_legacy_time_binds_original_pre_run_code_and_ledger[567b0d5feb8dc8adca0cbb40ed920888e5f6ad1a663f281afb2d5a375b7ae637-0.4-e1_candidate-True] | FileNotFoundError (Errno 2; path length 262)
FAILED tests/optim/test_scenario_evidence.py::test_received_legacy_time_binds_original_pre_run_code_and_ledger[d9b81af864a84f755e9ea381429b651daef2faf0b21241f0310b3c1b2eb75cf9-0.4-e1_candidate-True] | FileNotFoundError (Errno 2; path length 262)
FAILED tests/optim/test_scenario_run.py::test_recost_from_reported_case_then_reuse_without_another_calculation | FileNotFoundError (WinError 3; path length 266)
FAILED tests/optim/test_scenario_run.py::test_unfunded_e2_is_deferred_without_new_attempt_or_solve[absent] | FileNotFoundError (WinError 3; path length 266)
FAILED tests/optim/test_scenario_run.py::test_unfunded_e2_is_deferred_without_new_attempt_or_solve[reserved] | FileNotFoundError (WinError 3; path length 266)
FAILED tests/optim/test_scenario_run.py::test_unfunded_e2_is_deferred_without_new_attempt_or_solve[wrong_readiness] | FileNotFoundError (WinError 3; path length 266)
FAILED tests/optim/test_scenario_run.py::test_unfunded_e2_is_deferred_without_new_attempt_or_solve[stop] | FileNotFoundError (WinError 3; path length 266)
FAILED tests/optim/test_scenario_run.py::test_altered_or_wrong_case_packet_cannot_supply_a_stage_result | FileNotFoundError (WinError 3; path length 498)
FAILED tests/optim/test_scenario_run.py::test_normal_native_import_and_persistent_consumer_without_a_native_allowance | FileNotFoundError (WinError 3; path length 266)
FAILED tests/optim/test_scenario_run.py::test_conflicting_attempt_and_foreign_or_unknown_request_preserve_history | FileNotFoundError (WinError 3; path length 266)
FAILED tests/optim/test_scenario_run.py::test_all_missing_stage_data_are_visible_and_changed_generation_refuses | FileNotFoundError (WinError 3; path length 498)
FAILED tests/optim/test_scenario_run.py::test_old_front_refuses_a_newly_installed_presentation | FileNotFoundError (WinError 3; path length 266)
FAILED tests/optim/test_scenario_run.py::test_recover_interrupted_import_and_keep_first_observation | AssertionError [Q6]
FAILED tests/optim/test_scenario_run.py::test_elapsed_work_can_spend_the_reserved_interval_before_recost | FileNotFoundError (WinError 3; path length 266)
FAILED tests/optim/test_scenario_run.py::test_subject_from_other_case_and_substituted_economics_are_not_reused | FileNotFoundError (WinError 3; path length 266)
FAILED tests/optim/test_scenario_run.py::test_time_release_covers_all_unassessed_tied_candidates | FileNotFoundError (WinError 3; path length 266)
FAILED tests/optim/test_scenario_run.py::test_busy_source_and_replaced_relevant_register_cannot_publish | FileNotFoundError (WinError 3; path length 266)
FAILED tests/optim/test_scenario_run.py::test_empty_verified_cohort_costs_nothing | FileNotFoundError (WinError 3; path length 498)
FAILED tests/optim/test_scenario_run.py::test_an_authenticated_read_of_the_wrong_stage_count_cannot_be_admitted | FileNotFoundError (WinError 3; path length 266)
FAILED tests/optim/test_scenario_run.py::test_matching_numerics_cannot_admit_a_substituted_first_economic_plan | FileNotFoundError (WinError 3; path length 266)
FAILED tests/optim/test_scenario_run.py::test_scoped_e2_reuse_needs_no_design_basis_or_second_assessment | FileNotFoundError (WinError 3; path length 266)
FAILED tests/optim/test_scenario_run.py::test_unproved_historical_register_keeps_a_missing_source_record | FileNotFoundError (WinError 3; path length 498)
FAILED tests/optim/test_scenario_run.py::test_native_packet_cannot_become_two_measurements_and_distinct_run_is_retained | FileNotFoundError (WinError 3; path length 266)
FAILED tests/optim/test_scenario_run.py::test_interrupted_e2_has_item_time_and_only_unfinished_cost_on_retry | AssertionError [Q7]
FAILED tests/optim/test_scenario_run.py::test_pinned_packet_restoration_and_private_snapshot_survive_external_disappearance | FileNotFoundError (WinError 3; path length 266)
FAILED tests/optim/test_scenario_run.py::test_last_physical_recheck_preserves_sealed_attempt_after_replacement | FileNotFoundError (WinError 3; path length 266)
FAILED tests/optim/test_scenario_run.py::test_sealed_e2_with_interrupted_timing_keeps_its_charge_and_unknown_duration | AssertionError [Q8]
FAILED tests/optim/test_scenario_run.py::test_overlapping_native_import_retries_one_measured_source | AssertionError [Q9]
FAILED tests/optim/test_scenario_run.py::test_f2_and_offline_reuse_keep_an_unproven_old_e2_attempt_unassessed | FileNotFoundError (WinError 206; path length 252)
FAILED tests/optim/test_scenario_run.py::test_real_observer_through_phase_one_f1_native_inventory_w9_and_f2 | FileNotFoundError (WinError 3; path length 518)
FAILED tests/optim/test_scenario_run.py::test_dispatcher_reconstructs_full_study_binding_from_signed_tray_control | FileNotFoundError (WinError 3; path length 276)
FAILED tests/optim/test_scenario_run.py::test_full_study_register_dispatches_only_the_free_condenser_comparison | FileNotFoundError (WinError 3; path length 498)
ERROR tests/optim/test_capex_gap_reporting.py::test_w9_and_first_f2_refuse_c0_reassignment_after_a_proven_scope[same-bytes-another-path] | FileNotFoundError (WinError 3; path length 266)
ERROR tests/optim/test_capex_gap_reporting.py::test_w9_and_first_f2_refuse_c0_reassignment_after_a_proven_scope[different-bytes-and-path] | FileNotFoundError (WinError 3; path length 266)
ERROR tests/optim/test_capex_gap_reporting.py::test_first_f2_and_w9_read_relocated_w9_register_under_its_original_identity[all] | FileNotFoundError (WinError 3; path length 266)
ERROR tests/optim/test_capex_gap_reporting.py::test_first_f2_and_w9_read_relocated_w9_register_under_its_original_identity[digest] | FileNotFoundError (WinError 3; path length 266)
ERROR tests/optim/test_capex_gap_reporting.py::test_first_f2_and_w9_read_relocated_w9_register_under_its_original_identity[neither] | FileNotFoundError (WinError 3; path length 266)
ERROR tests/optim/test_capex_gap_reporting.py::test_unrelated_w9_scope_does_not_supply_register_evidence | FileNotFoundError (WinError 3; path length 266)
```

- The skipped tests (29.1, item 4; 31.1, item 7), as pytest 9.2.0 prints them with `-rs --no-fold-skipped`: one line per test, its full name, then ` - ` and its reason, which pytest begins with `Skipped: `.

```text
SKIPPED tests/optim/test_full_study_store_regression_receipt.py::test_historical_science_is_preserved_and_the_one_use_account_stays_ineligible - Skipped: archived first-E1 receipt is absent from this checkout
SKIPPED tests/optim/test_nominal_report.py::test_local_renderer_brushes_linked_subjects_and_resets - Skipped: the optional Node CLI is needed to exercise the client-side brushes
SKIPPED tests/optim/test_nominal_report.py::test_reactor_shell_pair_survives_missing_plant_capex_and_no_front[qualified_staging] - Skipped: additional integration case requires the locally staged qualification register
SKIPPED tests/optim/test_screening_engine.py::test_the_chain_engine_equals_the_bench_engine_on_the_stored_bench_point - Skipped: the stored bench point (row S1 and run 6's base folder) is not on this machine
SKIPPED tests/optim/test_spec_loop_command.py::test_agents_on_without_the_harness_is_refused_before_any_stage - Skipped: B-S2's harness is on this tree (an integrated tree): the refusal it tests cannot happen here (amendment 12, 12.3, B-S1, item 7)
SKIPPED tests/paper/test_pack_run.py::test_a_link_inside_the_folder_is_refused - Skipped: this machine does not let the test make a symbolic link
```

### 325d136 (with `-rfEs --tb=line`): 10204 passed, 123 failed, 9 skipped, 6 errors

- Commit: 325d136c84b7e1c0bb7e89c90111a7c6dd289c61, the head of `sprint/int-gen-1` at 05:31 UTC on 3 Dec: night build 5 of 29.2 (the night build of Thu 3 Dec, about 05:08). It is six merges, committed 05:08:09 to 05:08:17 UTC, of `sprint/dec7` at 7e3878b and of `sprint/a-s1-launcher` at a2c4652, `sprint/b-s1-spec-loop` at e3eea9b, `sprint/b-s2-agents` at bae187f, `sprint/p-s1-paper-tools` at 51aa958 and `sprint/c-r-rehearsal` at 3acfc97; their messages say the suites of this build run on machine C. It holds 748bc54 (`git merge-base --is-ancestor`), with 39 commits since then that are not merges. It holds each of the 14 commits that 29.2, item 2, names (`git merge-base --is-ancestor`, one by one): A-S1's 3676c83, a95df63, 790966f and ee92f8c; B-S1's 5b02341, 26db189, 415eb29, 48a12e3, 9ff4b6d and e3eea9b; B-S2's 5f597b8 and 8283bea; C-R's 6fcacd3; P-S1's 51aa958. pytest used its default temp folder, `C:\Users\JSP\AppData\Local\Temp\pytest-of-JSP\pytest-107` as the messages show. `git status` of the run folder: detached at that commit and clean, before and after the run.
- Flags: `-rfEs --tb=line`, without `--basetemp`. This is the first run with `-rfEs` in place of `-rfE` (amendment 29, 29.1, item 4, read at about 05:32 UTC, before this run started).
- Read before the run (fetch at 05:31 UTC): `sprint/dec7` at ab80398, with amendment 29. Read during the run, at the timer (fetch at 06:04 UTC): `sprint/dec7` at 4c786fb, with amendment 30. Neither tells the suite runner to stop (see "Decisions received").
- C-R's marker `logs\notes_C\HYSYS_IN_USE_C-R.md`: absent at 05:32 UTC. No other Python process was running on machine C when the run started.
- `tools\bench\cs4_settings\optim_settings.xlsx`: it exists in the run folder, and git tracks it at this commit (checked at 05:32 UTC).
- Start: 2026-12-03 05:32:17 UTC. End: 2026-12-03 06:14:29 UTC. Both read from the clock by the command line.
- pytest's last line: `123 failed, 10204 passed, 9 skipped, 257 warnings, 6 errors in 2527.04s (0:42:07)`. Exit code 1. Tests counted: 10342, against 10287 in 748bc54: 55 more, with 50 more passed, 2 more failed and 3 more skipped; errors are unchanged. The run shows no xfailed, xpassed or deselected test.
- Against the last result, 748bc54 (the build before; since 29.1, item 2, also the build for part tests):
  - New failures: 2. Neither failed nor erred on 748bc54.
    - `tests/optim/test_scenario_evidence.py::test_scoped_tray_receipt_replays_the_verified_e1_configuration[C0-0.2]`
    - `tests/optim/test_scenario_evidence.py::test_scoped_tray_receipt_replays_the_verified_e1_configuration[C0-0.3]`
    - Both end in `FileNotFoundError: [Errno 2] No such file or directory`, raised at `tempfile.py:255` of Python 3.13 (`C:\Users\JSP\AppData\Local\Programs\Python\Python313\Lib\tempfile.py`). The path that each names is 260 characters long. It lies under `C:\Users\JSP\AppData\Local\Temp\pytest-of-JSP\pytest-107\` and ends in a folder named by a SHA-256 and a temporary name `.preparing-` with eight more characters. No commit since 748bc54 touches `tests/optim/test_scenario_evidence.py` (`git log --no-merges 748bc54..325d136` on that path).
    - Facts of this run that bear on its paths. No run has shown a cause, and this runner judges none. pytest's temp folder is `pytest-107` here, `pytest-99` on 748bc54 and `pytest-91` on efd0b15. Every path that a long-path error names in both runs is 1 or 2 characters longer here: 484 there and 486 here, 265 and 266, 568 and 570. Two tests of `test_nominal_report.py` fail in both runs with a new error code here: `test_rendered_native_conventions_from_a_real_f1_front_and_stored_w9_attempts[-2.5-True]` and `[200.0-False]`. Here they end in `[Errno 2]` on a 260-character `.preparing-` path at `tempfile.py:255`; on 748bc54 they ended in `[WinError 3]` on a 484-character path. Without long paths, Windows takes a path of at most 259 characters (MAX_PATH is 260 with the closing null character).
  - New errors: none.
  - Gone: none.
  - Changed: none. The other 127 are the same tests as in 748bc54, with the same status and exception class. Three `AssertionError` texts differ from 748bc54 only in parts that change from run to run: the temp folder's number (`pytest-99` there, `pytest-107` here) and the address of an object. These are Q7, Q8 and Q9.
- Against 458b060's entry (24.3, item 2; 24.5, item 6; 29.2, item 3). This is this runner's comparison of the two lists; it judges nothing and reads no `PARTS.md`.
  - Failed or erring here and not in 458b060's entry: 2 failed tests, the two new failures above; no error.
  - In 458b060's entry and neither failed nor erring here: 2, the same two as on efd0b15 and 748bc54: `tests/optim/test_agents_basis.py::test_until_the_fold_is_built_each_return_found_stops_by_d0s_name` and `tests/optim/test_run_search.py::test_a_flat_plain_base_end_to_end_through_f1_and_f2[True]`.
- Skipped: 9, against 6 on 748bc54. Their list follows the list of failed and erring tests, at the end of this entry (29.1, item 4).
- What `-rfEs` now shows for the two cases of 29.1, item 4 (a test that is not failed, not erring and not skipped has passed; this run has no xfailed and no xpassed test):
  - No test of `tests/optim/test_spec_loop_stage.py` failed, erred or was skipped: B-S1's five tests of 2dda1f4 passed, and so did every other test of that file.
  - Of `tests/optim/test_screening_engine.py` no test failed or erred, and one was skipped: the test at line 1645, `test_the_chain_engine_equals_the_bench_engine_on_the_stored_bench_point`, "the stored bench point (row S1 and run 6's base folder) is not on this machine". Every other test of that file passed (27.4, item 5).
- Where they are. All 129 failed and erring tests (123 failed, 6 errors) are in `tests\optim`; none is in `tests\paper`. Of the 9 skipped, 8 are in `tests\optim` and 1 in `tests\paper`.

| File | 748bc54: failed | 748bc54: errors | 325d136: failed | 325d136: errors |
|---|---|---|---|---|
| tests/optim/test_capex_gap_reporting.py | 5 | 6 | 5 | 6 |
| tests/optim/test_m2_deferred_run3.py | 3 |  | 3 |  |
| tests/optim/test_m2_first_e1_attempt3.py | 1 |  | 1 |  |
| tests/optim/test_m2_first_e1_attestation.py | 5 |  | 5 |  |
| tests/optim/test_m2_first_e1_driver.py | 7 |  | 7 |  |
| tests/optim/test_m2_run6_evidence.py | 8 |  | 8 |  |
| tests/optim/test_nominal_report.py | 37 |  | 37 |  |
| tests/optim/test_pareto_run.py | 17 |  | 17 |  |
| tests/optim/test_scenario_evidence.py | 8 |  | 10 |  |
| tests/optim/test_scenario_run.py | 30 |  | 30 |  |
| Total | 121 | 6 | 123 | 6 |

- The exception at the end: `FileNotFoundError` 102 (96 failed, 6 errors); `AssertionError` 15; `sketch2sim.optim.m2_invocation.MissingSource` 12. The `FileNotFoundError` codes:
  - WinError 3: 94 (the paths named are 266 to 570 characters long; one message names no path);
  - Errno 2: 6 (four paths of 260 characters, two of 262);
  - WinError 206: 2 (252 characters).
- 105 of the 129 end in an error that names a path of 252 to 570 characters (`FileNotFoundError`, or an `AssertionError` that quotes WinError 3): the same 103 tests as in 748bc54, efd0b15 and afccab1, and the two new failures. The 103 stand in 458b060's entry; the two new failures do not ("For Haochen", item 1).
- The `AssertionError` texts. They are numbered within this entry, cut at the first 200 characters and taken from the E lines of the final exception; `\n` stands for a line break.

```text
Q1 (4: 1 failed at tests\optim\test_m2_first_e1_attestation.py:451, 1 failed at tests\optim\test_m2_first_e1_attestation.py:610, 1 failed at tests\optim\test_m2_first_e1_attestation.py:633, 1 failed at tests\optim\test_m2_first_e1_attestation.py:696): AssertionError: first-e1: Run 6 historical acceptance is retained; unqualified M2 planning source: sketch2sim/optim/completion_exec.py
Q2 (3: 3 failed at tests\optim\test_m2_deferred_run3.py:231): AssertionError: Traceback (most recent call last):\n  File "C:\work\wt_c_suites_run\tests\optim\test_m2_deferred_run3.py", line 15, in <module>\n    import pytest\nModuleNotFoundError: No module named
Q3 (2: 1 failed at tests\optim\test_m2_run6_evidence.py:678, 1 failed at tests\optim\test_m2_run6_evidence.py:694): AssertionError: Regex pattern did not match.\nExpected regex: 'unqualified M2 planning source: sketch2sim/optim/spec_manifest.py'\nActual message: 'Run 6 historical acceptance is retained; unqualified
Q4 (1: 1 failed at tests\optim\test_m2_first_e1_attestation.py:549): AssertionError: assert 'fresh paid evaluation on an empty ledger' in 'first-e1: Run 6 historical acceptance is retained; unqualified M2 planning source: sketch2sim/optim/completion_exec.py\n'\n+  wher
Q5 (1: 1 failed at tests\optim\test_m2_run4_evidence.py:1061): AssertionError: assert 'D15 accepted-base identity' in 'first-e1: Run 6 historical acceptance is retained; unqualified M2 planning source: sketch2sim/optim/completion_exec.py\n'\n+  where 'first-e1: R
Q6 (1: 1 failed at tests\optim\test_scenario_run.py:402): AssertionError: Regex pattern did not match.\nExpected regex: 'fixture interruption'\nActual message: "[WinError 3] 系统找不到指定的路径。: 'C:\\\\Users\\\\JSP\\\\AppData\\\\Local\\\\Temp\\\\pytest-of-JSP\\\\pyt
Q7 (1: 1 failed at tests\optim\test_scenario_run.py:724): AssertionError: Regex pattern did not match.\nExpected regex: 'did not return'\nActual message: "[WinError 3] 系统找不到指定的路径。: 'C:\\\\Users\\\\JSP\\\\AppData\\\\Local\\\\Temp\\\\pytest-of-JSP\\\\pytest-10
Q8 (1: 1 failed at tests\optim\test_scenario_run.py:829): AssertionError: Regex pattern did not match.\nExpected regex: 'completion time'\nActual message: "[WinError 3] 系统找不到指定的路径。: 'C:\\\\Users\\\\JSP\\\\AppData\\\\Local\\\\Temp\\\\pytest-of-JSP\\\\pytest-1
Q9 (1: 1 failed at tests\optim\test_scenario_run.py:867): assert False\n+  where False = wait(timeout=15)\n+    where wait = <threading.Event at 0x1e8d384b4d0: unset>.wait
```

- Every failed test and every error, by its full name, with its exception and the quote of an `AssertionError`. "new" marks a test that did not fail or err in 748bc54. "not in 458b060's entry" marks a test that 458b060's entry does not hold.

```text
FAILED tests/optim/test_capex_gap_reporting.py::test_f2_and_w9_identify_the_same_search_register_and_replay_it | FileNotFoundError (WinError 3; path length 486)
FAILED tests/optim/test_capex_gap_reporting.py::test_later_gap_in_an_unpinned_run_root_cannot_establish_search_evidence | FileNotFoundError (WinError 3; path length 518)
FAILED tests/optim/test_capex_gap_reporting.py::test_legacy_no_gap_still_reports_and_refuses_a_later_addition | FileNotFoundError (WinError 3; path length 486)
FAILED tests/optim/test_capex_gap_reporting.py::test_legacy_w9_replays_a_sealed_assessment_after_a_later_gap | FileNotFoundError (WinError 3; path length 266)
FAILED tests/optim/test_capex_gap_reporting.py::test_a_gap_present_at_the_original_search_survives_w9_only_recovery | FileNotFoundError (WinError 3; path length 266)
FAILED tests/optim/test_m2_deferred_run3.py::test_fresh_process_import_boundary[first-e1] | AssertionError [Q2]
FAILED tests/optim/test_m2_deferred_run3.py::test_fresh_process_import_boundary[verify-first] | AssertionError [Q2]
FAILED tests/optim/test_m2_deferred_run3.py::test_fresh_process_import_boundary[producer-first] | AssertionError [Q2]
FAILED tests/optim/test_m2_first_e1_attempt3.py::test_third_science_and_m2_spend_the_same_c0_point_only_once | sketch2sim.optim.m2_invocation.MissingSource
FAILED tests/optim/test_m2_first_e1_attestation.py::test_public_one_paid_first_only_and_cross_study_import_and_repeat_refused | AssertionError [Q1]
FAILED tests/optim/test_m2_first_e1_attestation.py::test_ledger_inserted_after_preflight_is_rejected_under_its_lease | AssertionError [Q4]
FAILED tests/optim/test_m2_first_e1_attestation.py::test_unrelated_input_name_preserves_ordinary_run6_public_evaluation | AssertionError [Q1]
FAILED tests/optim/test_m2_first_e1_attestation.py::test_paid_comparison_uses_freshly_audited_readings | AssertionError [Q1]
FAILED tests/optim/test_m2_first_e1_attestation.py::test_ordinary_c0_writer_cannot_enter_during_paid_evaluation_or_terminal_accounting | AssertionError [Q1]
FAILED tests/optim/test_m2_first_e1_driver.py::test_first_e1_public_owner_pays_once_and_separate_terminal_can_only_read | sketch2sim.optim.m2_invocation.MissingSource
FAILED tests/optim/test_m2_first_e1_driver.py::test_stale_or_foreign_context_and_tampered_producer_do_not_reach_a_session | sketch2sim.optim.m2_invocation.MissingSource
FAILED tests/optim/test_m2_first_e1_driver.py::test_fixed_structure_refusal_keeps_no_paid_call | sketch2sim.optim.m2_invocation.MissingSource
FAILED tests/optim/test_m2_first_e1_driver.py::test_recovery_cap_evidence_identifies_the_observed_reset_event | sketch2sim.optim.m2_invocation.MissingSource
FAILED tests/optim/test_m2_first_e1_driver.py::test_session_must_be_the_registered_object_before_open_or_spend | sketch2sim.optim.m2_invocation.MissingSource
FAILED tests/optim/test_m2_first_e1_driver.py::test_similar_material_objects_cannot_replace_the_single_authorized_grant | sketch2sim.optim.m2_invocation.MissingSource
FAILED tests/optim/test_m2_first_e1_driver.py::test_measured_heater_duty_difference_preserves_the_negative_paid_row | sketch2sim.optim.m2_invocation.MissingSource
FAILED tests/optim/test_m2_run6_evidence.py::test_only_producer_base_and_registered_inputs_can_supply_the_study | sketch2sim.optim.m2_invocation.MissingSource
FAILED tests/optim/test_m2_run6_evidence.py::test_two_public_standin_purposes_preserve_d15_and_paid_accounting | AssertionError [Q5]
FAILED tests/optim/test_m2_run6_evidence.py::test_verified_host_declarations_do_not_import_historical_science_into_m2 | FileNotFoundError (WinError 3)
FAILED tests/optim/test_m2_run6_evidence.py::test_historical_verdict_is_independent_of_downstream_plan_compatibility | sketch2sim.optim.m2_invocation.MissingSource
FAILED tests/optim/test_m2_run6_evidence.py::test_exact_run6_planner_editions[old-catalogue-old-capex-first_e1] | sketch2sim.optim.m2_invocation.MissingSource
FAILED tests/optim/test_m2_run6_evidence.py::test_exact_run6_planner_editions[study-catalogue-study-capex-first_e1] | sketch2sim.optim.m2_invocation.MissingSource
FAILED tests/optim/test_m2_run6_evidence.py::test_changed_run6_planner_source_prevents_reconstruction[e1_wrong_source] | AssertionError [Q3]
FAILED tests/optim/test_m2_run6_evidence.py::test_a_later_unqualified_source_keeps_its_historical_verdict | AssertionError [Q3]
FAILED tests/optim/test_nominal_report.py::test_f1_to_f2_finished_report_with_measured_pairs[0] | FileNotFoundError (WinError 3; path length 486)
FAILED tests/optim/test_nominal_report.py::test_f1_to_f2_finished_report_with_measured_pairs[1] | FileNotFoundError (WinError 3; path length 486)
FAILED tests/optim/test_nominal_report.py::test_f1_to_f2_finished_report_with_measured_pairs[2] | FileNotFoundError (WinError 3; path length 486)
FAILED tests/optim/test_nominal_report.py::test_pre_phase_one_no_reference | FileNotFoundError (WinError 3; path length 486)
FAILED tests/optim/test_nominal_report.py::test_stale_f1_delivery_or_changed_ledger_cannot_replace_report | FileNotFoundError (WinError 3; path length 486)
FAILED tests/optim/test_nominal_report.py::test_report_only_finance_rerender_costs_no_solve_or_change_to_f1 | FileNotFoundError (WinError 3; path length 486)
FAILED tests/optim/test_nominal_report.py::test_foreign_cold_metrics_cannot_be_rendered_with_true_index | FileNotFoundError (WinError 3; path length 486)
FAILED tests/optim/test_nominal_report.py::test_w9_matrix_is_content_addressed_and_weight_rerender_preserves_it | FileNotFoundError (WinError 3; path length 486)
FAILED tests/optim/test_nominal_report.py::test_aggregate_only_historical_report_uses_f1_producing_identity | FileNotFoundError (WinError 3; path length 486)
FAILED tests/optim/test_nominal_report.py::test_reopened_terminal_with_no_new_rows_cannot_publish_a_finished_report | FileNotFoundError (WinError 3; path length 486)
FAILED tests/optim/test_nominal_report.py::test_external_candidate_attempt_and_selection_retrievable_from_published_receipt | FileNotFoundError (WinError 206; path length 252)
FAILED tests/optim/test_nominal_report.py::test_unknown_verified_emission_breakdown_remains_unknown_in_published_report | FileNotFoundError (WinError 3; path length 486)
FAILED tests/optim/test_nominal_report.py::test_unresolved_fronts_retain_the_actual_e3_pair_evidence[insufficient_calibration] | FileNotFoundError (WinError 3; path length 486)
FAILED tests/optim/test_nominal_report.py::test_unresolved_fronts_retain_the_actual_e3_pair_evidence[estimator_sensitive] | FileNotFoundError (WinError 3; path length 486)
FAILED tests/optim/test_nominal_report.py::test_unresolved_fronts_retain_the_actual_e3_pair_evidence[incomplete_evidence] | FileNotFoundError (WinError 3; path length 486)
FAILED tests/optim/test_nominal_report.py::test_report_status_distinguishes_an_old_intact_bundle_from_new_front_and_retry | FileNotFoundError (WinError 3; path length 486)
FAILED tests/optim/test_nominal_report.py::test_bound_prior_sources_survive_a_later_base_and_reject_unrelated_current_inputs | FileNotFoundError (WinError 3; path length 486)
FAILED tests/optim/test_nominal_report.py::test_direct_historical_source_bytes_require_independent_producing_pins | FileNotFoundError (WinError 3; path length 486)
FAILED tests/optim/test_nominal_report.py::test_rendered_native_conventions_from_a_real_f1_front_and_stored_w9_attempts[-2.5-True] | FileNotFoundError (Errno 2; path length 260)
FAILED tests/optim/test_nominal_report.py::test_rendered_native_conventions_from_a_real_f1_front_and_stored_w9_attempts[200.0-False] | FileNotFoundError (Errno 2; path length 260)
FAILED tests/optim/test_nominal_report.py::test_recheck_only_relevant_c0_claims_at_the_report_commit[producer_base_key] | FileNotFoundError (WinError 3; path length 486)
FAILED tests/optim/test_nominal_report.py::test_recheck_only_relevant_c0_claims_at_the_report_commit[selected_snapshot] | FileNotFoundError (WinError 3; path length 486)
FAILED tests/optim/test_nominal_report.py::test_recheck_only_relevant_c0_claims_at_the_report_commit[unrelated_invocation] | FileNotFoundError (WinError 3; path length 486)
FAILED tests/optim/test_nominal_report.py::test_c0_can_replace_its_manifest_while_f2_reads_the_open_generation | FileNotFoundError (WinError 3; path length 486)
FAILED tests/optim/test_nominal_report.py::test_archived_legacy_sources_remain_available_on_a_frozen_weight_only_presentation | FileNotFoundError (WinError 3; path length 486)
FAILED tests/optim/test_nominal_report.py::test_report_status_rechecks_original_case_with_intact_delivered_copies[replaced] | FileNotFoundError (WinError 3; path length 486)
FAILED tests/optim/test_nominal_report.py::test_report_status_rechecks_original_case_with_intact_delivered_copies[missing] | FileNotFoundError (WinError 3; path length 486)
FAILED tests/optim/test_nominal_report.py::test_report_status_rechecks_original_case_with_intact_delivered_copies[earlier_receipt] | FileNotFoundError (WinError 3; path length 486)
FAILED tests/optim/test_nominal_report.py::test_actual_report_names_weight_convention_and_arithmetic_coverage | FileNotFoundError (WinError 3; path length 486)
FAILED tests/optim/test_nominal_report.py::test_regular_report_lists_every_linear_only_subject_and_affected_objective | FileNotFoundError (WinError 3; path length 486)
FAILED tests/optim/test_nominal_report.py::test_cold_negative_slack_keeps_its_sign_and_units_at_zero_official_width | FileNotFoundError (WinError 3; path length 486)
FAILED tests/optim/test_nominal_report.py::test_report_and_basis_show_the_estimate_bound_to_the_stored_study | FileNotFoundError (WinError 3; path length 486)
FAILED tests/optim/test_nominal_report.py::test_reactor_shell_pair_survives_missing_plant_capex_and_no_front[representative] | FileNotFoundError (WinError 3; path length 500)
FAILED tests/optim/test_nominal_report.py::test_reactor_shell_pair_survives_missing_plant_capex_and_no_front[historical] | FileNotFoundError (WinError 3; path length 500)
FAILED tests/optim/test_nominal_report.py::test_reactor_shell_pair_survives_missing_plant_capex_and_no_front[gap_source] | FileNotFoundError (WinError 3; path length 500)
FAILED tests/optim/test_nominal_report.py::test_reactor_shell_pair_survives_missing_plant_capex_and_no_front[wrong_ratio] | FileNotFoundError (WinError 3; path length 500)
FAILED tests/optim/test_nominal_report.py::test_reactor_shell_pair_survives_missing_plant_capex_and_no_front[hydraulic_source] | FileNotFoundError (WinError 3; path length 500)
FAILED tests/optim/test_pareto_run.py::test_finish_and_repeat_stopped_e3[0] | FileNotFoundError (WinError 3; path length 496)
FAILED tests/optim/test_pareto_run.py::test_finish_and_repeat_stopped_e3[1] | FileNotFoundError (WinError 3; path length 496)
FAILED tests/optim/test_pareto_run.py::test_finish_and_repeat_stopped_e3[2] | FileNotFoundError (WinError 3; path length 496)
FAILED tests/optim/test_pareto_run.py::test_cli_reports_the_estimate_used_by_f2[None] | FileNotFoundError (WinError 3; path length 496)
FAILED tests/optim/test_pareto_run.py::test_cli_reports_the_estimate_used_by_f2[verified] | FileNotFoundError (WinError 3; path length 496)
FAILED tests/optim/test_pareto_run.py::test_cli_reports_the_estimate_used_by_f2[research] | FileNotFoundError (WinError 3; path length 496)
FAILED tests/optim/test_pareto_run.py::test_early_budget_and_reopened_search_are_distinct | FileNotFoundError (WinError 3; path length 496)
FAILED tests/optim/test_pareto_run.py::test_weight_only_cli_uses_named_c0_snapshot_for_legacy_record | FileNotFoundError (WinError 3; path length 496)
FAILED tests/optim/test_pareto_run.py::test_missing_f2_source_retains_verified_f1_and_retries | FileNotFoundError (WinError 3; path length 496)
FAILED tests/optim/test_pareto_run.py::test_reads_d12_edits_from_the_producing_base_only | FileNotFoundError (WinError 3; path length 496)
FAILED tests/optim/test_pareto_run.py::test_interrupted_f2_report_can_be_retried_from_the_same_costed_ledger | FileNotFoundError (WinError 3; path length 496)
FAILED tests/optim/test_pareto_run.py::test_concurrent_c0_registration_and_paid_completion_survive | FileNotFoundError (WinError 3; path length 496)
FAILED tests/optim/test_pareto_run.py::test_newer_root_basis_cannot_replace_historical_case[True-True] | FileNotFoundError (WinError 3; path length 496)
FAILED tests/optim/test_pareto_run.py::test_interrupted_weight_rerender_identifies_old_report_and_realigns | FileNotFoundError (WinError 3; path length 496)
FAILED tests/optim/test_pareto_run.py::test_first_historical_report_uses_checked_m2_source_paths | FileNotFoundError (WinError 3; path length 496)
FAILED tests/optim/test_pareto_run.py::test_old_report_keeps_its_front_identity_when_source_archive_is_unavailable | FileNotFoundError (WinError 3; path length 496)
FAILED tests/optim/test_pareto_run.py::test_d12_stage_count_uses_the_declared_typed_column_member | FileNotFoundError (WinError 3; path length 496)
FAILED tests/optim/test_scenario_evidence.py::test_receipt_pins_matrix_and_reloads_without_new_assessment | FileNotFoundError (WinError 3; path length 546)
FAILED tests/optim/test_scenario_evidence.py::test_distinct_source_and_target_receipt_survives_replacement | FileNotFoundError (WinError 3; path length 566)
FAILED tests/optim/test_scenario_evidence.py::test_all_three_tolerances_change_observed_feasibility_and_report_choices | FileNotFoundError (WinError 3; path length 564)
FAILED tests/optim/test_scenario_evidence.py::test_previous_native_receipt_is_retrievable_without_inheriting_old_acceptance | FileNotFoundError (WinError 3; path length 566)
FAILED tests/optim/test_scenario_evidence.py::test_qualified_study_keeps_its_original_bytes_through_portable_w9_receipt | FileNotFoundError (WinError 3; path length 570)
FAILED tests/optim/test_scenario_evidence.py::test_scoped_tray_receipt_replays_the_verified_e1_configuration[C0-0.2] | FileNotFoundError (Errno 2; path length 260) | new | not in 458b060's entry
FAILED tests/optim/test_scenario_evidence.py::test_scoped_tray_receipt_replays_the_verified_e1_configuration[C0-0.3] | FileNotFoundError (Errno 2; path length 260) | new | not in 458b060's entry
FAILED tests/optim/test_scenario_evidence.py::test_genuine_lost_cold_save_reports_only_its_ledger_subtotal_through_f2 | FileNotFoundError (WinError 3; path length 518)
FAILED tests/optim/test_scenario_evidence.py::test_received_legacy_time_binds_original_pre_run_code_and_ledger[567b0d5feb8dc8adca0cbb40ed920888e5f6ad1a663f281afb2d5a375b7ae637-0.4-e1_candidate-True] | FileNotFoundError (Errno 2; path length 262)
FAILED tests/optim/test_scenario_evidence.py::test_received_legacy_time_binds_original_pre_run_code_and_ledger[d9b81af864a84f755e9ea381429b651daef2faf0b21241f0310b3c1b2eb75cf9-0.4-e1_candidate-True] | FileNotFoundError (Errno 2; path length 262)
FAILED tests/optim/test_scenario_run.py::test_recost_from_reported_case_then_reuse_without_another_calculation | FileNotFoundError (WinError 3; path length 266)
FAILED tests/optim/test_scenario_run.py::test_unfunded_e2_is_deferred_without_new_attempt_or_solve[absent] | FileNotFoundError (WinError 3; path length 266)
FAILED tests/optim/test_scenario_run.py::test_unfunded_e2_is_deferred_without_new_attempt_or_solve[reserved] | FileNotFoundError (WinError 3; path length 266)
FAILED tests/optim/test_scenario_run.py::test_unfunded_e2_is_deferred_without_new_attempt_or_solve[wrong_readiness] | FileNotFoundError (WinError 3; path length 266)
FAILED tests/optim/test_scenario_run.py::test_unfunded_e2_is_deferred_without_new_attempt_or_solve[stop] | FileNotFoundError (WinError 3; path length 266)
FAILED tests/optim/test_scenario_run.py::test_altered_or_wrong_case_packet_cannot_supply_a_stage_result | FileNotFoundError (WinError 3; path length 498)
FAILED tests/optim/test_scenario_run.py::test_normal_native_import_and_persistent_consumer_without_a_native_allowance | FileNotFoundError (WinError 3; path length 266)
FAILED tests/optim/test_scenario_run.py::test_conflicting_attempt_and_foreign_or_unknown_request_preserve_history | FileNotFoundError (WinError 3; path length 266)
FAILED tests/optim/test_scenario_run.py::test_all_missing_stage_data_are_visible_and_changed_generation_refuses | FileNotFoundError (WinError 3; path length 498)
FAILED tests/optim/test_scenario_run.py::test_old_front_refuses_a_newly_installed_presentation | FileNotFoundError (WinError 3; path length 266)
FAILED tests/optim/test_scenario_run.py::test_recover_interrupted_import_and_keep_first_observation | AssertionError [Q6]
FAILED tests/optim/test_scenario_run.py::test_elapsed_work_can_spend_the_reserved_interval_before_recost | FileNotFoundError (WinError 3; path length 266)
FAILED tests/optim/test_scenario_run.py::test_subject_from_other_case_and_substituted_economics_are_not_reused | FileNotFoundError (WinError 3; path length 266)
FAILED tests/optim/test_scenario_run.py::test_time_release_covers_all_unassessed_tied_candidates | FileNotFoundError (WinError 3; path length 266)
FAILED tests/optim/test_scenario_run.py::test_busy_source_and_replaced_relevant_register_cannot_publish | FileNotFoundError (WinError 3; path length 266)
FAILED tests/optim/test_scenario_run.py::test_empty_verified_cohort_costs_nothing | FileNotFoundError (WinError 3; path length 498)
FAILED tests/optim/test_scenario_run.py::test_an_authenticated_read_of_the_wrong_stage_count_cannot_be_admitted | FileNotFoundError (WinError 3; path length 266)
FAILED tests/optim/test_scenario_run.py::test_matching_numerics_cannot_admit_a_substituted_first_economic_plan | FileNotFoundError (WinError 3; path length 266)
FAILED tests/optim/test_scenario_run.py::test_scoped_e2_reuse_needs_no_design_basis_or_second_assessment | FileNotFoundError (WinError 3; path length 266)
FAILED tests/optim/test_scenario_run.py::test_unproved_historical_register_keeps_a_missing_source_record | FileNotFoundError (WinError 3; path length 498)
FAILED tests/optim/test_scenario_run.py::test_native_packet_cannot_become_two_measurements_and_distinct_run_is_retained | FileNotFoundError (WinError 3; path length 266)
FAILED tests/optim/test_scenario_run.py::test_interrupted_e2_has_item_time_and_only_unfinished_cost_on_retry | AssertionError [Q7]
FAILED tests/optim/test_scenario_run.py::test_pinned_packet_restoration_and_private_snapshot_survive_external_disappearance | FileNotFoundError (WinError 3; path length 266)
FAILED tests/optim/test_scenario_run.py::test_last_physical_recheck_preserves_sealed_attempt_after_replacement | FileNotFoundError (WinError 3; path length 266)
FAILED tests/optim/test_scenario_run.py::test_sealed_e2_with_interrupted_timing_keeps_its_charge_and_unknown_duration | AssertionError [Q8]
FAILED tests/optim/test_scenario_run.py::test_overlapping_native_import_retries_one_measured_source | AssertionError [Q9]
FAILED tests/optim/test_scenario_run.py::test_f2_and_offline_reuse_keep_an_unproven_old_e2_attempt_unassessed | FileNotFoundError (WinError 206; path length 252)
FAILED tests/optim/test_scenario_run.py::test_real_observer_through_phase_one_f1_native_inventory_w9_and_f2 | FileNotFoundError (WinError 3; path length 518)
FAILED tests/optim/test_scenario_run.py::test_dispatcher_reconstructs_full_study_binding_from_signed_tray_control | FileNotFoundError (WinError 3; path length 276)
FAILED tests/optim/test_scenario_run.py::test_full_study_register_dispatches_only_the_free_condenser_comparison | FileNotFoundError (WinError 3; path length 498)
ERROR tests/optim/test_capex_gap_reporting.py::test_w9_and_first_f2_refuse_c0_reassignment_after_a_proven_scope[same-bytes-another-path] | FileNotFoundError (WinError 3; path length 266)
ERROR tests/optim/test_capex_gap_reporting.py::test_w9_and_first_f2_refuse_c0_reassignment_after_a_proven_scope[different-bytes-and-path] | FileNotFoundError (WinError 3; path length 266)
ERROR tests/optim/test_capex_gap_reporting.py::test_first_f2_and_w9_read_relocated_w9_register_under_its_original_identity[all] | FileNotFoundError (WinError 3; path length 266)
ERROR tests/optim/test_capex_gap_reporting.py::test_first_f2_and_w9_read_relocated_w9_register_under_its_original_identity[digest] | FileNotFoundError (WinError 3; path length 266)
ERROR tests/optim/test_capex_gap_reporting.py::test_first_f2_and_w9_read_relocated_w9_register_under_its_original_identity[neither] | FileNotFoundError (WinError 3; path length 266)
ERROR tests/optim/test_capex_gap_reporting.py::test_unrelated_w9_scope_does_not_supply_register_evidence | FileNotFoundError (WinError 3; path length 266)
```

- The skipped tests (29.1, item 4), as pytest 9.2.0 prints them with `-rs`. It folds skipped tests: one line per place and reason, with the count of tests in brackets, and no test names. Its option `--no-fold-skipped` would print each skipped test by its full name (see the request at the top). After each line, ` | ` and the function that holds the place, read from the code at this commit (read with Python's `ast`, not run).
  - The place `tests\optim\test_agents_basis.py:1020` is in the helper `real_seam_with_d0s_feeds_test`, not in a test. Two tests call it (read from the code): `test_the_fork_records_of_the_fixtures_pass_d0s_test_of_the_feeds` (line 1033, with the parameters `cs4_p1` and `cs4_section`) and `test_the_folded_return_passes_d0s_test_of_the_feeds_and_the_record_as_read_does_not` (line 1046). That makes three tests, the count of the line. The skip at line 1020 comes with B-S2's 8283bea (05:04; `git blame`), which 748bc54 does not hold; 748bc54 does not have the two tests.
  - 748bc54's entry (`-rfE`) names no skipped test, so this entry cannot say which of the other 6 were skipped there.

```text
SKIPPED [3] tests\optim\test_agents_basis.py:1020: B-S1's d0_driver.check_column_feeds is not in this checkout | in real_seam_with_d0s_feeds_test (lines 1015 to 1021)
SKIPPED [1] tests\optim\test_full_study_store_regression_receipt.py:39: archived first-E1 receipt is absent from this checkout | in test_historical_science_is_preserved_and_the_one_use_account_stays_ineligible (lines 34 to 47)
SKIPPED [1] tests\optim\test_nominal_report.py:384: the optional Node CLI is needed to exercise the client-side brushes | in test_local_renderer_brushes_linked_subjects_and_resets (lines 374 to 455)
SKIPPED [1] tests\optim\test_nominal_report.py:2178: additional integration case requires the locally staged qualification register | in test_reactor_shell_pair_survives_missing_plant_capex_and_no_front (lines 2147 to 2311)
SKIPPED [1] tests\optim\test_screening_engine.py:1645: the stored bench point (row S1 and run 6's base folder) is not on this machine | in test_the_chain_engine_equals_the_bench_engine_on_the_stored_bench_point (lines 1645 to 1697)
SKIPPED [1] tests\optim\test_spec_loop_command.py:571: B-S2's harness is on this tree (an integrated tree): the refusal it tests cannot happen here (amendment 12, 12.3, B-S1, item 7) | in test_agents_on_without_the_harness_is_refused_before_any_stage (lines 571 to 584)
SKIPPED [1] tests\paper\test_pack_run.py:169: this machine does not let the test make a symbolic link | in test_a_link_inside_the_folder_is_refused (lines 164 to 171)
```

### 748bc54 (with `-rfE --tb=line`): 10154 passed, 121 failed, 6 skipped, 6 errors

- Commit: 748bc54e11951a8f8ec6b00979adb93f25325562, the head of `sprint/int-gen-1` at 04:14 UTC on 3 Dec: night build 4 of 26.2, item 3, and 27.1, item 1 (the night build of Thu 3 Dec, about 03:51). It is seven merges, committed 03:51:55 to 03:51:59 UTC, of `sprint/dec7` at daa0637 and of `sprint/a-s1-launcher` at e31e5a8, `sprint/a-s3-correction` at 9d03518, `sprint/b-s1-spec-loop` at 05d4b92, `sprint/b-s2-agents` at 70ad4d3, `sprint/p-s1-paper-tools` at 08bef00 and `sprint/c-r-rehearsal` at 3b87f74; their messages say the suites of this build run on machine C. It holds efd0b15 (`git merge-base --is-ancestor`), with 49 commits since then that are not merges. It holds each of the six commits that 26.2, item 3, names (`git merge-base --is-ancestor`, one by one): 2dda1f4, 77ddf80, a4b49bd, 72d443d, 36ea6f4 and f7d54e2. pytest used its default temp folder, `C:\Users\JSP\AppData\Local\Temp\pytest-of-JSP\pytest-99` as the messages show. `git status` of the run folder: detached at that commit and clean, before and after the run.
- Read before the run (fetch at 04:14 UTC): `sprint/dec7` at aa07184, with amendment 26 (daa0637). Read during the run, at the timer (fetch at 04:47 UTC): `sprint/dec7` at d066f1d, with amendment 27. Neither tells the suite runner to stop (see "Decisions received").
- C-R's marker `logs\notes_C\HYSYS_IN_USE_C-R.md`: absent at 04:15 UTC. No other Python process was running on machine C when the run started.
- `tools\bench\cs4_settings\optim_settings.xlsx`: it exists in the run folder, and git tracks it at this commit (checked at 04:15 UTC).
- Start: 2026-12-03 04:15:23 UTC. End: 2026-12-03 04:58:02 UTC. Both read from the clock by the command line.
- pytest's last line: `121 failed, 10154 passed, 6 skipped, 257 warnings, 6 errors in 2552.92s (0:42:32)`. Exit code 1. Tests counted: 10287, against 10236 in efd0b15: 51 more, with 53 more passed and 2 fewer failed; skipped and errors are unchanged.
- Against the last result, efd0b15 (the build before; since 26.2, item 4, also the last build for part tests):
  - New failures: none.
  - New errors: none.
  - Gone: 2. They pass here:
    - `tests/optim/test_record_check.py::test_a_workbook_row_of_a_case_scope_fails_whatever_the_case`, the `NameError` of afccab1 and efd0b15;
    - `tests/optim/test_spec_loop_web_values.py::test_gather_and_values_with_c_rs_wrapper_when_the_tree_has_it`, the `TypeError` of afccab1 and efd0b15.
    - The commits of this build that touch `test_record_check.py`, `test_spec_loop_web_values.py`, `sketch2sim/optim/settings/capex_inputs.py` or `sketch2sim/optim/web_wrapper.py` (`git log --no-merges efd0b15..748bc54` on those paths): A-S1's 72d443d (02:47; its subject: review of 3 Dec, point 1, the R50 test points the checker at a constant the loader lacks instead of deleting the loader's own), e2d87d7 (02:53), a8d9fb5 (03:00) and 2f48b3e (03:10), and 36ea6f4 (03:03; its subject: amendment 24, 24.5, item 3, B-S1's test of C-R's web wrapper calls its present signature). 72d443d and 36ea6f4 are the two test corrections of 24.5 that 26.2, item 3, names.
  - Changed: none. The other 127 are the same tests as in efd0b15, with the same status and exception class. Two `AssertionError` texts differ from efd0b15 only in parts that change from run to run: the temp folder's number (`pytest-91` there, `pytest-99` here) and the address of an object. These are Q7 and Q9.
- Against 458b060's entry (24.3, item 2; 24.5, item 6). This is this runner's comparison of the two lists; it judges nothing and reads no `PARTS.md`.
  - Failed or erring here and not in 458b060's entry: none. All 127 (121 failed, 6 errors) stand in 458b060's entry, with the same status and exception class.
  - In 458b060's entry and neither failed nor erring here: 2, the same two as on efd0b15: `tests/optim/test_agents_basis.py::test_until_the_fold_is_built_each_return_found_stops_by_d0s_name` and `tests/optim/test_run_search.py::test_a_flat_plain_base_end_to_end_through_f1_and_f2[True]`.
  - Three `AssertionError` texts differ from 458b060 only in parts that change from run to run: the temp folder's number (`pytest-66` there, `pytest-99` here) and the address of an object. These are Q7, Q8 and Q9.
- B-S1's 2dda1f4 (26.2, item 1: "the suite on machine C is its test run"). It adds 5 tests to `tests/optim/test_spec_loop_stage.py`, at lines 2050 to 2092 at this commit: `test_the_d0_records_read_terms_each_once_in_the_records_order`, `test_a_record_with_no_read_terms_gives_an_empty_list`, `test_the_exported_claim_carries_the_d0_records_read_terms`, `test_on_a_record_with_no_read_terms_the_claim_has_none` and `test_the_exported_claim_passes_the_checkers_rules_a_to_c_when_the_tree_has_it`. None of them, and no other test of that file, is in this entry's list of failed or erring tests. `-rfE` names no passed and no skipped test, so the log alone does not tell the two apart. From the code (read, not run): the fifth test skips only when `sketch2sim.optim.acceptance` cannot be imported or has no `d0_reads` (lines 2099 to 2101), and at this commit `acceptance.py` has `def d0_reads` (line 438); no other line of that test file and no line of `tests\conftest.py` or `tests\optim\conftest.py` names a skip. The count of skipped tests is 6, as on efd0b15.
- No test of `tests/optim/test_screening_engine.py` is in this entry's list either (27.4, item 5; passed or skipped, as said there).
- Where they are. All 127 (121 failed, 6 errors) are in `tests\optim`; none is in `tests\paper`.

| File | efd0b15: failed | efd0b15: errors | 748bc54: failed | 748bc54: errors |
|---|---|---|---|---|
| tests/optim/test_capex_gap_reporting.py | 5 | 6 | 5 | 6 |
| tests/optim/test_m2_deferred_run3.py | 3 |  | 3 |  |
| tests/optim/test_m2_first_e1_attempt3.py | 1 |  | 1 |  |
| tests/optim/test_m2_first_e1_attestation.py | 5 |  | 5 |  |
| tests/optim/test_m2_first_e1_driver.py | 7 |  | 7 |  |
| tests/optim/test_m2_run6_evidence.py | 8 |  | 8 |  |
| tests/optim/test_nominal_report.py | 37 |  | 37 |  |
| tests/optim/test_pareto_run.py | 17 |  | 17 |  |
| tests/optim/test_record_check.py | 1 |  |  |  |
| tests/optim/test_scenario_evidence.py | 8 |  | 8 |  |
| tests/optim/test_scenario_run.py | 30 |  | 30 |  |
| tests/optim/test_spec_loop_web_values.py | 1 |  |  |  |
| Total | 123 | 6 | 121 | 6 |

- The exception at the end: `FileNotFoundError` 100 (94 failed, 6 errors); `AssertionError` 15; `sketch2sim.optim.m2_invocation.MissingSource` 12. The `FileNotFoundError` codes are the same codes and lengths as in efd0b15:
  - WinError 3: 96 (the paths named are 265 to 568 characters long; one message names no path);
  - WinError 206: 2 (251 characters);
  - Errno 2: 2 (261 characters).
- 103 of the 127 end in an error that names a path of 251 to 568 characters (`FileNotFoundError`, or an `AssertionError` that quotes WinError 3). They are the same 103 tests as in efd0b15 and afccab1, and all of them stand in 458b060's entry ("For Haochen", item 1).
- The `AssertionError` texts. They are numbered within this entry, cut at the first 200 characters and taken from the E lines of the final exception; `\n` stands for a line break.

```text
Q1 (4: 1 failed at tests\optim\test_m2_first_e1_attestation.py:451, 1 failed at tests\optim\test_m2_first_e1_attestation.py:610, 1 failed at tests\optim\test_m2_first_e1_attestation.py:633, 1 failed at tests\optim\test_m2_first_e1_attestation.py:696): AssertionError: first-e1: Run 6 historical acceptance is retained; unqualified M2 planning source: sketch2sim/optim/completion_exec.py
Q2 (3: 3 failed at tests\optim\test_m2_deferred_run3.py:231): AssertionError: Traceback (most recent call last):\n  File "C:\work\wt_c_suites_run\tests\optim\test_m2_deferred_run3.py", line 15, in <module>\n    import pytest\nModuleNotFoundError: No module named
Q3 (2: 1 failed at tests\optim\test_m2_run6_evidence.py:678, 1 failed at tests\optim\test_m2_run6_evidence.py:694): AssertionError: Regex pattern did not match.\nExpected regex: 'unqualified M2 planning source: sketch2sim/optim/spec_manifest.py'\nActual message: 'Run 6 historical acceptance is retained; unqualified
Q4 (1: 1 failed at tests\optim\test_m2_first_e1_attestation.py:549): AssertionError: assert 'fresh paid evaluation on an empty ledger' in 'first-e1: Run 6 historical acceptance is retained; unqualified M2 planning source: sketch2sim/optim/completion_exec.py\n'\n+  wher
Q5 (1: 1 failed at tests\optim\test_m2_run4_evidence.py:1061): AssertionError: assert 'D15 accepted-base identity' in 'first-e1: Run 6 historical acceptance is retained; unqualified M2 planning source: sketch2sim/optim/completion_exec.py\n'\n+  where 'first-e1: R
Q6 (1: 1 failed at tests\optim\test_scenario_run.py:402): AssertionError: Regex pattern did not match.\nExpected regex: 'fixture interruption'\nActual message: "[WinError 3] 系统找不到指定的路径。: 'C:\\\\Users\\\\JSP\\\\AppData\\\\Local\\\\Temp\\\\pytest-of-JSP\\\\pyt
Q7 (1: 1 failed at tests\optim\test_scenario_run.py:724): AssertionError: Regex pattern did not match.\nExpected regex: 'did not return'\nActual message: "[WinError 3] 系统找不到指定的路径。: 'C:\\\\Users\\\\JSP\\\\AppData\\\\Local\\\\Temp\\\\pytest-of-JSP\\\\pytest-99
Q8 (1: 1 failed at tests\optim\test_scenario_run.py:829): AssertionError: Regex pattern did not match.\nExpected regex: 'completion time'\nActual message: "[WinError 3] 系统找不到指定的路径。: 'C:\\\\Users\\\\JSP\\\\AppData\\\\Local\\\\Temp\\\\pytest-of-JSP\\\\pytest-9
Q9 (1: 1 failed at tests\optim\test_scenario_run.py:867): assert False\n+  where False = wait(timeout=15)\n+    where wait = <threading.Event at 0x24f05bad550: unset>.wait
```

- Every failed test and every error, by its full name, with its exception and the quote of an `AssertionError`. "new" marks a test that did not fail or err in efd0b15 (none here). Every test of this list stands in 458b060's entry.

```text
FAILED tests/optim/test_capex_gap_reporting.py::test_f2_and_w9_identify_the_same_search_register_and_replay_it | FileNotFoundError (WinError 3; path length 484)
FAILED tests/optim/test_capex_gap_reporting.py::test_later_gap_in_an_unpinned_run_root_cannot_establish_search_evidence | FileNotFoundError (WinError 3; path length 516)
FAILED tests/optim/test_capex_gap_reporting.py::test_legacy_no_gap_still_reports_and_refuses_a_later_addition | FileNotFoundError (WinError 3; path length 484)
FAILED tests/optim/test_capex_gap_reporting.py::test_legacy_w9_replays_a_sealed_assessment_after_a_later_gap | FileNotFoundError (WinError 3; path length 265)
FAILED tests/optim/test_capex_gap_reporting.py::test_a_gap_present_at_the_original_search_survives_w9_only_recovery | FileNotFoundError (WinError 3; path length 265)
FAILED tests/optim/test_m2_deferred_run3.py::test_fresh_process_import_boundary[first-e1] | AssertionError [Q2]
FAILED tests/optim/test_m2_deferred_run3.py::test_fresh_process_import_boundary[verify-first] | AssertionError [Q2]
FAILED tests/optim/test_m2_deferred_run3.py::test_fresh_process_import_boundary[producer-first] | AssertionError [Q2]
FAILED tests/optim/test_m2_first_e1_attempt3.py::test_third_science_and_m2_spend_the_same_c0_point_only_once | sketch2sim.optim.m2_invocation.MissingSource
FAILED tests/optim/test_m2_first_e1_attestation.py::test_public_one_paid_first_only_and_cross_study_import_and_repeat_refused | AssertionError [Q1]
FAILED tests/optim/test_m2_first_e1_attestation.py::test_ledger_inserted_after_preflight_is_rejected_under_its_lease | AssertionError [Q4]
FAILED tests/optim/test_m2_first_e1_attestation.py::test_unrelated_input_name_preserves_ordinary_run6_public_evaluation | AssertionError [Q1]
FAILED tests/optim/test_m2_first_e1_attestation.py::test_paid_comparison_uses_freshly_audited_readings | AssertionError [Q1]
FAILED tests/optim/test_m2_first_e1_attestation.py::test_ordinary_c0_writer_cannot_enter_during_paid_evaluation_or_terminal_accounting | AssertionError [Q1]
FAILED tests/optim/test_m2_first_e1_driver.py::test_first_e1_public_owner_pays_once_and_separate_terminal_can_only_read | sketch2sim.optim.m2_invocation.MissingSource
FAILED tests/optim/test_m2_first_e1_driver.py::test_stale_or_foreign_context_and_tampered_producer_do_not_reach_a_session | sketch2sim.optim.m2_invocation.MissingSource
FAILED tests/optim/test_m2_first_e1_driver.py::test_fixed_structure_refusal_keeps_no_paid_call | sketch2sim.optim.m2_invocation.MissingSource
FAILED tests/optim/test_m2_first_e1_driver.py::test_recovery_cap_evidence_identifies_the_observed_reset_event | sketch2sim.optim.m2_invocation.MissingSource
FAILED tests/optim/test_m2_first_e1_driver.py::test_session_must_be_the_registered_object_before_open_or_spend | sketch2sim.optim.m2_invocation.MissingSource
FAILED tests/optim/test_m2_first_e1_driver.py::test_similar_material_objects_cannot_replace_the_single_authorized_grant | sketch2sim.optim.m2_invocation.MissingSource
FAILED tests/optim/test_m2_first_e1_driver.py::test_measured_heater_duty_difference_preserves_the_negative_paid_row | sketch2sim.optim.m2_invocation.MissingSource
FAILED tests/optim/test_m2_run6_evidence.py::test_only_producer_base_and_registered_inputs_can_supply_the_study | sketch2sim.optim.m2_invocation.MissingSource
FAILED tests/optim/test_m2_run6_evidence.py::test_two_public_standin_purposes_preserve_d15_and_paid_accounting | AssertionError [Q5]
FAILED tests/optim/test_m2_run6_evidence.py::test_verified_host_declarations_do_not_import_historical_science_into_m2 | FileNotFoundError (WinError 3)
FAILED tests/optim/test_m2_run6_evidence.py::test_historical_verdict_is_independent_of_downstream_plan_compatibility | sketch2sim.optim.m2_invocation.MissingSource
FAILED tests/optim/test_m2_run6_evidence.py::test_exact_run6_planner_editions[old-catalogue-old-capex-first_e1] | sketch2sim.optim.m2_invocation.MissingSource
FAILED tests/optim/test_m2_run6_evidence.py::test_exact_run6_planner_editions[study-catalogue-study-capex-first_e1] | sketch2sim.optim.m2_invocation.MissingSource
FAILED tests/optim/test_m2_run6_evidence.py::test_changed_run6_planner_source_prevents_reconstruction[e1_wrong_source] | AssertionError [Q3]
FAILED tests/optim/test_m2_run6_evidence.py::test_a_later_unqualified_source_keeps_its_historical_verdict | AssertionError [Q3]
FAILED tests/optim/test_nominal_report.py::test_f1_to_f2_finished_report_with_measured_pairs[0] | FileNotFoundError (WinError 3; path length 484)
FAILED tests/optim/test_nominal_report.py::test_f1_to_f2_finished_report_with_measured_pairs[1] | FileNotFoundError (WinError 3; path length 484)
FAILED tests/optim/test_nominal_report.py::test_f1_to_f2_finished_report_with_measured_pairs[2] | FileNotFoundError (WinError 3; path length 484)
FAILED tests/optim/test_nominal_report.py::test_pre_phase_one_no_reference | FileNotFoundError (WinError 3; path length 484)
FAILED tests/optim/test_nominal_report.py::test_stale_f1_delivery_or_changed_ledger_cannot_replace_report | FileNotFoundError (WinError 3; path length 484)
FAILED tests/optim/test_nominal_report.py::test_report_only_finance_rerender_costs_no_solve_or_change_to_f1 | FileNotFoundError (WinError 3; path length 484)
FAILED tests/optim/test_nominal_report.py::test_foreign_cold_metrics_cannot_be_rendered_with_true_index | FileNotFoundError (WinError 3; path length 484)
FAILED tests/optim/test_nominal_report.py::test_w9_matrix_is_content_addressed_and_weight_rerender_preserves_it | FileNotFoundError (WinError 3; path length 484)
FAILED tests/optim/test_nominal_report.py::test_aggregate_only_historical_report_uses_f1_producing_identity | FileNotFoundError (WinError 3; path length 484)
FAILED tests/optim/test_nominal_report.py::test_reopened_terminal_with_no_new_rows_cannot_publish_a_finished_report | FileNotFoundError (WinError 3; path length 484)
FAILED tests/optim/test_nominal_report.py::test_external_candidate_attempt_and_selection_retrievable_from_published_receipt | FileNotFoundError (WinError 206; path length 251)
FAILED tests/optim/test_nominal_report.py::test_unknown_verified_emission_breakdown_remains_unknown_in_published_report | FileNotFoundError (WinError 3; path length 484)
FAILED tests/optim/test_nominal_report.py::test_unresolved_fronts_retain_the_actual_e3_pair_evidence[insufficient_calibration] | FileNotFoundError (WinError 3; path length 484)
FAILED tests/optim/test_nominal_report.py::test_unresolved_fronts_retain_the_actual_e3_pair_evidence[estimator_sensitive] | FileNotFoundError (WinError 3; path length 484)
FAILED tests/optim/test_nominal_report.py::test_unresolved_fronts_retain_the_actual_e3_pair_evidence[incomplete_evidence] | FileNotFoundError (WinError 3; path length 484)
FAILED tests/optim/test_nominal_report.py::test_report_status_distinguishes_an_old_intact_bundle_from_new_front_and_retry | FileNotFoundError (WinError 3; path length 484)
FAILED tests/optim/test_nominal_report.py::test_bound_prior_sources_survive_a_later_base_and_reject_unrelated_current_inputs | FileNotFoundError (WinError 3; path length 484)
FAILED tests/optim/test_nominal_report.py::test_direct_historical_source_bytes_require_independent_producing_pins | FileNotFoundError (WinError 3; path length 484)
FAILED tests/optim/test_nominal_report.py::test_rendered_native_conventions_from_a_real_f1_front_and_stored_w9_attempts[-2.5-True] | FileNotFoundError (WinError 3; path length 484)
FAILED tests/optim/test_nominal_report.py::test_rendered_native_conventions_from_a_real_f1_front_and_stored_w9_attempts[200.0-False] | FileNotFoundError (WinError 3; path length 484)
FAILED tests/optim/test_nominal_report.py::test_recheck_only_relevant_c0_claims_at_the_report_commit[producer_base_key] | FileNotFoundError (WinError 3; path length 484)
FAILED tests/optim/test_nominal_report.py::test_recheck_only_relevant_c0_claims_at_the_report_commit[selected_snapshot] | FileNotFoundError (WinError 3; path length 484)
FAILED tests/optim/test_nominal_report.py::test_recheck_only_relevant_c0_claims_at_the_report_commit[unrelated_invocation] | FileNotFoundError (WinError 3; path length 484)
FAILED tests/optim/test_nominal_report.py::test_c0_can_replace_its_manifest_while_f2_reads_the_open_generation | FileNotFoundError (WinError 3; path length 484)
FAILED tests/optim/test_nominal_report.py::test_archived_legacy_sources_remain_available_on_a_frozen_weight_only_presentation | FileNotFoundError (WinError 3; path length 484)
FAILED tests/optim/test_nominal_report.py::test_report_status_rechecks_original_case_with_intact_delivered_copies[replaced] | FileNotFoundError (WinError 3; path length 484)
FAILED tests/optim/test_nominal_report.py::test_report_status_rechecks_original_case_with_intact_delivered_copies[missing] | FileNotFoundError (WinError 3; path length 484)
FAILED tests/optim/test_nominal_report.py::test_report_status_rechecks_original_case_with_intact_delivered_copies[earlier_receipt] | FileNotFoundError (WinError 3; path length 484)
FAILED tests/optim/test_nominal_report.py::test_actual_report_names_weight_convention_and_arithmetic_coverage | FileNotFoundError (WinError 3; path length 484)
FAILED tests/optim/test_nominal_report.py::test_regular_report_lists_every_linear_only_subject_and_affected_objective | FileNotFoundError (WinError 3; path length 484)
FAILED tests/optim/test_nominal_report.py::test_cold_negative_slack_keeps_its_sign_and_units_at_zero_official_width | FileNotFoundError (WinError 3; path length 484)
FAILED tests/optim/test_nominal_report.py::test_report_and_basis_show_the_estimate_bound_to_the_stored_study | FileNotFoundError (WinError 3; path length 484)
FAILED tests/optim/test_nominal_report.py::test_reactor_shell_pair_survives_missing_plant_capex_and_no_front[representative] | FileNotFoundError (WinError 3; path length 498)
FAILED tests/optim/test_nominal_report.py::test_reactor_shell_pair_survives_missing_plant_capex_and_no_front[historical] | FileNotFoundError (WinError 3; path length 498)
FAILED tests/optim/test_nominal_report.py::test_reactor_shell_pair_survives_missing_plant_capex_and_no_front[gap_source] | FileNotFoundError (WinError 3; path length 498)
FAILED tests/optim/test_nominal_report.py::test_reactor_shell_pair_survives_missing_plant_capex_and_no_front[wrong_ratio] | FileNotFoundError (WinError 3; path length 498)
FAILED tests/optim/test_nominal_report.py::test_reactor_shell_pair_survives_missing_plant_capex_and_no_front[hydraulic_source] | FileNotFoundError (WinError 3; path length 498)
FAILED tests/optim/test_pareto_run.py::test_finish_and_repeat_stopped_e3[0] | FileNotFoundError (WinError 3; path length 494)
FAILED tests/optim/test_pareto_run.py::test_finish_and_repeat_stopped_e3[1] | FileNotFoundError (WinError 3; path length 494)
FAILED tests/optim/test_pareto_run.py::test_finish_and_repeat_stopped_e3[2] | FileNotFoundError (WinError 3; path length 494)
FAILED tests/optim/test_pareto_run.py::test_cli_reports_the_estimate_used_by_f2[None] | FileNotFoundError (WinError 3; path length 494)
FAILED tests/optim/test_pareto_run.py::test_cli_reports_the_estimate_used_by_f2[verified] | FileNotFoundError (WinError 3; path length 494)
FAILED tests/optim/test_pareto_run.py::test_cli_reports_the_estimate_used_by_f2[research] | FileNotFoundError (WinError 3; path length 494)
FAILED tests/optim/test_pareto_run.py::test_early_budget_and_reopened_search_are_distinct | FileNotFoundError (WinError 3; path length 494)
FAILED tests/optim/test_pareto_run.py::test_weight_only_cli_uses_named_c0_snapshot_for_legacy_record | FileNotFoundError (WinError 3; path length 494)
FAILED tests/optim/test_pareto_run.py::test_missing_f2_source_retains_verified_f1_and_retries | FileNotFoundError (WinError 3; path length 494)
FAILED tests/optim/test_pareto_run.py::test_reads_d12_edits_from_the_producing_base_only | FileNotFoundError (WinError 3; path length 494)
FAILED tests/optim/test_pareto_run.py::test_interrupted_f2_report_can_be_retried_from_the_same_costed_ledger | FileNotFoundError (WinError 3; path length 494)
FAILED tests/optim/test_pareto_run.py::test_concurrent_c0_registration_and_paid_completion_survive | FileNotFoundError (WinError 3; path length 494)
FAILED tests/optim/test_pareto_run.py::test_newer_root_basis_cannot_replace_historical_case[True-True] | FileNotFoundError (WinError 3; path length 494)
FAILED tests/optim/test_pareto_run.py::test_interrupted_weight_rerender_identifies_old_report_and_realigns | FileNotFoundError (WinError 3; path length 494)
FAILED tests/optim/test_pareto_run.py::test_first_historical_report_uses_checked_m2_source_paths | FileNotFoundError (WinError 3; path length 494)
FAILED tests/optim/test_pareto_run.py::test_old_report_keeps_its_front_identity_when_source_archive_is_unavailable | FileNotFoundError (WinError 3; path length 494)
FAILED tests/optim/test_pareto_run.py::test_d12_stage_count_uses_the_declared_typed_column_member | FileNotFoundError (WinError 3; path length 494)
FAILED tests/optim/test_scenario_evidence.py::test_receipt_pins_matrix_and_reloads_without_new_assessment | FileNotFoundError (WinError 3; path length 544)
FAILED tests/optim/test_scenario_evidence.py::test_distinct_source_and_target_receipt_survives_replacement | FileNotFoundError (WinError 3; path length 564)
FAILED tests/optim/test_scenario_evidence.py::test_all_three_tolerances_change_observed_feasibility_and_report_choices | FileNotFoundError (WinError 3; path length 562)
FAILED tests/optim/test_scenario_evidence.py::test_previous_native_receipt_is_retrievable_without_inheriting_old_acceptance | FileNotFoundError (WinError 3; path length 564)
FAILED tests/optim/test_scenario_evidence.py::test_qualified_study_keeps_its_original_bytes_through_portable_w9_receipt | FileNotFoundError (WinError 3; path length 568)
FAILED tests/optim/test_scenario_evidence.py::test_genuine_lost_cold_save_reports_only_its_ledger_subtotal_through_f2 | FileNotFoundError (WinError 3; path length 516)
FAILED tests/optim/test_scenario_evidence.py::test_received_legacy_time_binds_original_pre_run_code_and_ledger[567b0d5feb8dc8adca0cbb40ed920888e5f6ad1a663f281afb2d5a375b7ae637-0.4-e1_candidate-True] | FileNotFoundError (Errno 2; path length 261)
FAILED tests/optim/test_scenario_evidence.py::test_received_legacy_time_binds_original_pre_run_code_and_ledger[d9b81af864a84f755e9ea381429b651daef2faf0b21241f0310b3c1b2eb75cf9-0.4-e1_candidate-True] | FileNotFoundError (Errno 2; path length 261)
FAILED tests/optim/test_scenario_run.py::test_recost_from_reported_case_then_reuse_without_another_calculation | FileNotFoundError (WinError 3; path length 265)
FAILED tests/optim/test_scenario_run.py::test_unfunded_e2_is_deferred_without_new_attempt_or_solve[absent] | FileNotFoundError (WinError 3; path length 265)
FAILED tests/optim/test_scenario_run.py::test_unfunded_e2_is_deferred_without_new_attempt_or_solve[reserved] | FileNotFoundError (WinError 3; path length 265)
FAILED tests/optim/test_scenario_run.py::test_unfunded_e2_is_deferred_without_new_attempt_or_solve[wrong_readiness] | FileNotFoundError (WinError 3; path length 265)
FAILED tests/optim/test_scenario_run.py::test_unfunded_e2_is_deferred_without_new_attempt_or_solve[stop] | FileNotFoundError (WinError 3; path length 265)
FAILED tests/optim/test_scenario_run.py::test_altered_or_wrong_case_packet_cannot_supply_a_stage_result | FileNotFoundError (WinError 3; path length 496)
FAILED tests/optim/test_scenario_run.py::test_normal_native_import_and_persistent_consumer_without_a_native_allowance | FileNotFoundError (WinError 3; path length 265)
FAILED tests/optim/test_scenario_run.py::test_conflicting_attempt_and_foreign_or_unknown_request_preserve_history | FileNotFoundError (WinError 3; path length 265)
FAILED tests/optim/test_scenario_run.py::test_all_missing_stage_data_are_visible_and_changed_generation_refuses | FileNotFoundError (WinError 3; path length 496)
FAILED tests/optim/test_scenario_run.py::test_old_front_refuses_a_newly_installed_presentation | FileNotFoundError (WinError 3; path length 265)
FAILED tests/optim/test_scenario_run.py::test_recover_interrupted_import_and_keep_first_observation | AssertionError [Q6]
FAILED tests/optim/test_scenario_run.py::test_elapsed_work_can_spend_the_reserved_interval_before_recost | FileNotFoundError (WinError 3; path length 265)
FAILED tests/optim/test_scenario_run.py::test_subject_from_other_case_and_substituted_economics_are_not_reused | FileNotFoundError (WinError 3; path length 265)
FAILED tests/optim/test_scenario_run.py::test_time_release_covers_all_unassessed_tied_candidates | FileNotFoundError (WinError 3; path length 265)
FAILED tests/optim/test_scenario_run.py::test_busy_source_and_replaced_relevant_register_cannot_publish | FileNotFoundError (WinError 3; path length 265)
FAILED tests/optim/test_scenario_run.py::test_empty_verified_cohort_costs_nothing | FileNotFoundError (WinError 3; path length 496)
FAILED tests/optim/test_scenario_run.py::test_an_authenticated_read_of_the_wrong_stage_count_cannot_be_admitted | FileNotFoundError (WinError 3; path length 265)
FAILED tests/optim/test_scenario_run.py::test_matching_numerics_cannot_admit_a_substituted_first_economic_plan | FileNotFoundError (WinError 3; path length 265)
FAILED tests/optim/test_scenario_run.py::test_scoped_e2_reuse_needs_no_design_basis_or_second_assessment | FileNotFoundError (WinError 3; path length 265)
FAILED tests/optim/test_scenario_run.py::test_unproved_historical_register_keeps_a_missing_source_record | FileNotFoundError (WinError 3; path length 496)
FAILED tests/optim/test_scenario_run.py::test_native_packet_cannot_become_two_measurements_and_distinct_run_is_retained | FileNotFoundError (WinError 3; path length 265)
FAILED tests/optim/test_scenario_run.py::test_interrupted_e2_has_item_time_and_only_unfinished_cost_on_retry | AssertionError [Q7]
FAILED tests/optim/test_scenario_run.py::test_pinned_packet_restoration_and_private_snapshot_survive_external_disappearance | FileNotFoundError (WinError 3; path length 265)
FAILED tests/optim/test_scenario_run.py::test_last_physical_recheck_preserves_sealed_attempt_after_replacement | FileNotFoundError (WinError 3; path length 265)
FAILED tests/optim/test_scenario_run.py::test_sealed_e2_with_interrupted_timing_keeps_its_charge_and_unknown_duration | AssertionError [Q8]
FAILED tests/optim/test_scenario_run.py::test_overlapping_native_import_retries_one_measured_source | AssertionError [Q9]
FAILED tests/optim/test_scenario_run.py::test_f2_and_offline_reuse_keep_an_unproven_old_e2_attempt_unassessed | FileNotFoundError (WinError 206; path length 251)
FAILED tests/optim/test_scenario_run.py::test_real_observer_through_phase_one_f1_native_inventory_w9_and_f2 | FileNotFoundError (WinError 3; path length 516)
FAILED tests/optim/test_scenario_run.py::test_dispatcher_reconstructs_full_study_binding_from_signed_tray_control | FileNotFoundError (WinError 3; path length 275)
FAILED tests/optim/test_scenario_run.py::test_full_study_register_dispatches_only_the_free_condenser_comparison | FileNotFoundError (WinError 3; path length 496)
ERROR tests/optim/test_capex_gap_reporting.py::test_w9_and_first_f2_refuse_c0_reassignment_after_a_proven_scope[same-bytes-another-path] | FileNotFoundError (WinError 3; path length 265)
ERROR tests/optim/test_capex_gap_reporting.py::test_w9_and_first_f2_refuse_c0_reassignment_after_a_proven_scope[different-bytes-and-path] | FileNotFoundError (WinError 3; path length 265)
ERROR tests/optim/test_capex_gap_reporting.py::test_first_f2_and_w9_read_relocated_w9_register_under_its_original_identity[all] | FileNotFoundError (WinError 3; path length 265)
ERROR tests/optim/test_capex_gap_reporting.py::test_first_f2_and_w9_read_relocated_w9_register_under_its_original_identity[digest] | FileNotFoundError (WinError 3; path length 265)
ERROR tests/optim/test_capex_gap_reporting.py::test_first_f2_and_w9_read_relocated_w9_register_under_its_original_identity[neither] | FileNotFoundError (WinError 3; path length 265)
ERROR tests/optim/test_capex_gap_reporting.py::test_unrelated_w9_scope_does_not_supply_register_evidence | FileNotFoundError (WinError 3; path length 265)
```

### efd0b15 (with `-rfE --tb=line`): 10101 passed, 123 failed, 6 skipped, 6 errors

- Commit: efd0b15e41b4cc638ef252e1aafc5092852929f3, the head of `sprint/int-gen-1` at 02:58 UTC on 3 Dec: night build 3 of 24.10, item 1 (the night build of Thu 3 Dec, about 02:50). It is ten merges, committed 02:47:54 to 02:48:04 UTC, of `sprint/dec7` at d28e8b4 and of `sprint/a-s1-launcher` at 5a83f8b, `sprint/a-s2-screening-capex` at b01d720, `sprint/a-s3-correction` at b8067d1, `sprint/b-s1-spec-loop` at baa2bc8, `sprint/b-s2-agents` at 0d2c032, `sprint/r-s1-steps` at 027c4cb, `sprint/p-s1-paper-tools` at b3451bd, `sprint/c-r-rehearsal` at 4db99e1 and `sprint/custodian-cs4-sheet` at 54c8b98; their messages say the suites of this build run on machine C. It holds afccab1 (`git merge-base --is-ancestor`), with 36 commits since then that are not merges, among them A-S1's a03f106 (24.5, item 4). No commit since afccab1 touches `test_record_check.py`, `test_spec_loop_web_values.py`, `sketch2sim/optim/settings/capex_inputs.py` or `sketch2sim/optim/web_wrapper.py`, the files of afccab1's two new failures (`git log --no-merges afccab1..efd0b15` on those paths). pytest used its default temp folder, `C:\Users\JSP\AppData\Local\Temp\pytest-of-JSP\pytest-91` as the messages show. `git status` of the run folder: detached at that commit and clean, before and after the run.
- Read before the run (fetch at 02:58 UTC): `sprint/dec7` at 10beff7, with amendment 24. Read during the run, at the timer (fetch at 03:31 UTC): `sprint/dec7` at 17245ba, with amendment 25. Neither tells the suite runner to stop (see "Decisions received").
- C-R's marker `logs\notes_C\HYSYS_IN_USE_C-R.md`: absent at 02:58 UTC. No other Python process was running on machine C when the run started.
- `tools\bench\cs4_settings\optim_settings.xlsx`: it exists in the run folder, and git tracks it at this commit (checked at 02:58 UTC).
- Start: 2026-12-03 02:58:48 UTC. End: 2026-12-03 03:41:16 UTC. Both read from the clock by the command line.
- pytest's last line: `123 failed, 10101 passed, 6 skipped, 257 warnings, 6 errors in 2543.22s (0:42:23)`. Exit code 1. Tests counted: 10236, against 10176 in afccab1: 60 more, with 62 more passed and 2 fewer failed; skipped and errors are unchanged.
- Against the last result, afccab1 (the build before, 24.5, item 6):
  - New failures: none.
  - New errors: none.
  - Gone: 2, both in `tests/optim/test_run_search.py`. They pass here:
    - `test_a_flat_plain_base_end_to_end_through_f1_and_f2[True]` (Q6 of afccab1), which failed in every run of this note without `--basetemp`;
    - `test_a_bench_run_through_the_bench_module_keeps_one_label_to_f2` (Q7 of afccab1), new with 0f76395.
    - The commits of this build that touch `test_run_search.py` (`git log --no-merges afccab1..efd0b15`): A-S1's a03f106 (02:15; its subject: Q10 of SUITES_C.md (0f76395), the fresh-interpreter tests and the flat end-to-end test run in a short temp folder) and A-S1's da0a13d (02:22; its subject: amendment 22, 22.3, items 9 to 11 and 13, the failing tests of the restart limit, its wait and A4's caps).
  - Changed: none. The other 129 are the same tests as in afccab1, with the same status and exception class. Among them are afccab1's two new failures, with the same exceptions: the `NameError` of `test_record_check.py` and the `TypeError` of `test_spec_loop_web_values.py`. Three `AssertionError` texts differ from afccab1 only in parts that change from run to run: the temp folder's number (`pytest-88` there, `pytest-91` here) and the address of an object. These are Q7, Q8 and Q9.
- Against 458b060, the last build for part tests (24.5, item 6). This is this runner's comparison of the two lists; it judges nothing and reads no `PARTS.md`.
  - Failed or erring here and not in 458b060's entry: 2 failed tests, no error. They are afccab1's two new failures (24.5, items 2 and 3):
    - `tests/optim/test_record_check.py::test_a_workbook_row_of_a_case_scope_fails_whatever_the_case` (`NameError`), a test that 458b060 does not have;
    - `tests/optim/test_spec_loop_web_values.py::test_gather_and_values_with_c_rs_wrapper_when_the_tree_has_it` (`TypeError`), a test that 458b060 has and where it did not fail.
  - In 458b060's entry and neither failed nor erring here: 2. One is `tests/optim/test_agents_basis.py::test_until_the_fold_is_built_each_return_found_stops_by_d0s_name`, which neither failed nor erred in 0f76395 and afccab1 either. The other is `tests/optim/test_run_search.py::test_a_flat_plain_base_end_to_end_through_f1_and_f2[True]`, gone above.
  - 25.3, item 5: this build holds neither f7d54e2 nor the two corrections of 24.5.
- Where they are. All 129 (123 failed, 6 errors) are in `tests\optim`; none is in `tests\paper`.

| File | afccab1: failed | afccab1: errors | efd0b15: failed | efd0b15: errors |
|---|---|---|---|---|
| tests/optim/test_capex_gap_reporting.py | 5 | 6 | 5 | 6 |
| tests/optim/test_m2_deferred_run3.py | 3 |  | 3 |  |
| tests/optim/test_m2_first_e1_attempt3.py | 1 |  | 1 |  |
| tests/optim/test_m2_first_e1_attestation.py | 5 |  | 5 |  |
| tests/optim/test_m2_first_e1_driver.py | 7 |  | 7 |  |
| tests/optim/test_m2_run6_evidence.py | 8 |  | 8 |  |
| tests/optim/test_nominal_report.py | 37 |  | 37 |  |
| tests/optim/test_pareto_run.py | 17 |  | 17 |  |
| tests/optim/test_record_check.py | 1 |  | 1 |  |
| tests/optim/test_run_search.py | 2 |  |  |  |
| tests/optim/test_scenario_evidence.py | 8 |  | 8 |  |
| tests/optim/test_scenario_run.py | 30 |  | 30 |  |
| tests/optim/test_spec_loop_web_values.py | 1 |  | 1 |  |
| Total | 125 | 6 | 123 | 6 |

- The exception at the end: `FileNotFoundError` 100 (94 failed, 6 errors); `AssertionError` 15; `sketch2sim.optim.m2_invocation.MissingSource` 12; `NameError` 1; `TypeError` 1. The `FileNotFoundError` codes are the same codes and lengths as in afccab1:
  - WinError 3: 96 (the paths named are 265 to 568 characters long; one message names no path);
  - WinError 206: 2 (251 characters);
  - Errno 2: 2 (261 characters).
- 103 of the 129 end in an error that names a path of 251 to 568 characters (`FileNotFoundError`, or an `AssertionError` that quotes WinError 3). They are the same 103 tests as in afccab1, and all of them stand in 458b060's entry ("For Haochen", item 1).
- The `AssertionError` texts. They are numbered within this entry, cut at the first 200 characters and taken from the E lines of the final exception; `\n` stands for a line break.

```text
Q1 (4: 1 failed at tests\optim\test_m2_first_e1_attestation.py:451, 1 failed at tests\optim\test_m2_first_e1_attestation.py:610, 1 failed at tests\optim\test_m2_first_e1_attestation.py:633, 1 failed at tests\optim\test_m2_first_e1_attestation.py:696): AssertionError: first-e1: Run 6 historical acceptance is retained; unqualified M2 planning source: sketch2sim/optim/completion_exec.py
Q2 (3: 3 failed at tests\optim\test_m2_deferred_run3.py:231): AssertionError: Traceback (most recent call last):\n  File "C:\work\wt_c_suites_run\tests\optim\test_m2_deferred_run3.py", line 15, in <module>\n    import pytest\nModuleNotFoundError: No module named
Q3 (2: 1 failed at tests\optim\test_m2_run6_evidence.py:678, 1 failed at tests\optim\test_m2_run6_evidence.py:694): AssertionError: Regex pattern did not match.\nExpected regex: 'unqualified M2 planning source: sketch2sim/optim/spec_manifest.py'\nActual message: 'Run 6 historical acceptance is retained; unqualified
Q4 (1: 1 failed at tests\optim\test_m2_first_e1_attestation.py:549): AssertionError: assert 'fresh paid evaluation on an empty ledger' in 'first-e1: Run 6 historical acceptance is retained; unqualified M2 planning source: sketch2sim/optim/completion_exec.py\n'\n+  wher
Q5 (1: 1 failed at tests\optim\test_m2_run4_evidence.py:1061): AssertionError: assert 'D15 accepted-base identity' in 'first-e1: Run 6 historical acceptance is retained; unqualified M2 planning source: sketch2sim/optim/completion_exec.py\n'\n+  where 'first-e1: R
Q6 (1: 1 failed at tests\optim\test_scenario_run.py:402): AssertionError: Regex pattern did not match.\nExpected regex: 'fixture interruption'\nActual message: "[WinError 3] 系统找不到指定的路径。: 'C:\\\\Users\\\\JSP\\\\AppData\\\\Local\\\\Temp\\\\pytest-of-JSP\\\\pyt
Q7 (1: 1 failed at tests\optim\test_scenario_run.py:724): AssertionError: Regex pattern did not match.\nExpected regex: 'did not return'\nActual message: "[WinError 3] 系统找不到指定的路径。: 'C:\\\\Users\\\\JSP\\\\AppData\\\\Local\\\\Temp\\\\pytest-of-JSP\\\\pytest-91
Q8 (1: 1 failed at tests\optim\test_scenario_run.py:829): AssertionError: Regex pattern did not match.\nExpected regex: 'completion time'\nActual message: "[WinError 3] 系统找不到指定的路径。: 'C:\\\\Users\\\\JSP\\\\AppData\\\\Local\\\\Temp\\\\pytest-of-JSP\\\\pytest-9
Q9 (1: 1 failed at tests\optim\test_scenario_run.py:867): assert False\n+  where False = wait(timeout=15)\n+    where wait = <threading.Event at 0x21ca1929550: unset>.wait
```

- Every failed test and every error, by its full name, with its exception and the quote of an `AssertionError`. "new" marks a test that did not fail or err in afccab1 (none here). "not in 458b060's entry" marks the 2 tests that 458b060's entry does not hold.

```text
FAILED tests/optim/test_capex_gap_reporting.py::test_f2_and_w9_identify_the_same_search_register_and_replay_it | FileNotFoundError (WinError 3; path length 484)
FAILED tests/optim/test_capex_gap_reporting.py::test_later_gap_in_an_unpinned_run_root_cannot_establish_search_evidence | FileNotFoundError (WinError 3; path length 516)
FAILED tests/optim/test_capex_gap_reporting.py::test_legacy_no_gap_still_reports_and_refuses_a_later_addition | FileNotFoundError (WinError 3; path length 484)
FAILED tests/optim/test_capex_gap_reporting.py::test_legacy_w9_replays_a_sealed_assessment_after_a_later_gap | FileNotFoundError (WinError 3; path length 265)
FAILED tests/optim/test_capex_gap_reporting.py::test_a_gap_present_at_the_original_search_survives_w9_only_recovery | FileNotFoundError (WinError 3; path length 265)
FAILED tests/optim/test_m2_deferred_run3.py::test_fresh_process_import_boundary[first-e1] | AssertionError [Q2]
FAILED tests/optim/test_m2_deferred_run3.py::test_fresh_process_import_boundary[verify-first] | AssertionError [Q2]
FAILED tests/optim/test_m2_deferred_run3.py::test_fresh_process_import_boundary[producer-first] | AssertionError [Q2]
FAILED tests/optim/test_m2_first_e1_attempt3.py::test_third_science_and_m2_spend_the_same_c0_point_only_once | sketch2sim.optim.m2_invocation.MissingSource
FAILED tests/optim/test_m2_first_e1_attestation.py::test_public_one_paid_first_only_and_cross_study_import_and_repeat_refused | AssertionError [Q1]
FAILED tests/optim/test_m2_first_e1_attestation.py::test_ledger_inserted_after_preflight_is_rejected_under_its_lease | AssertionError [Q4]
FAILED tests/optim/test_m2_first_e1_attestation.py::test_unrelated_input_name_preserves_ordinary_run6_public_evaluation | AssertionError [Q1]
FAILED tests/optim/test_m2_first_e1_attestation.py::test_paid_comparison_uses_freshly_audited_readings | AssertionError [Q1]
FAILED tests/optim/test_m2_first_e1_attestation.py::test_ordinary_c0_writer_cannot_enter_during_paid_evaluation_or_terminal_accounting | AssertionError [Q1]
FAILED tests/optim/test_m2_first_e1_driver.py::test_first_e1_public_owner_pays_once_and_separate_terminal_can_only_read | sketch2sim.optim.m2_invocation.MissingSource
FAILED tests/optim/test_m2_first_e1_driver.py::test_stale_or_foreign_context_and_tampered_producer_do_not_reach_a_session | sketch2sim.optim.m2_invocation.MissingSource
FAILED tests/optim/test_m2_first_e1_driver.py::test_fixed_structure_refusal_keeps_no_paid_call | sketch2sim.optim.m2_invocation.MissingSource
FAILED tests/optim/test_m2_first_e1_driver.py::test_recovery_cap_evidence_identifies_the_observed_reset_event | sketch2sim.optim.m2_invocation.MissingSource
FAILED tests/optim/test_m2_first_e1_driver.py::test_session_must_be_the_registered_object_before_open_or_spend | sketch2sim.optim.m2_invocation.MissingSource
FAILED tests/optim/test_m2_first_e1_driver.py::test_similar_material_objects_cannot_replace_the_single_authorized_grant | sketch2sim.optim.m2_invocation.MissingSource
FAILED tests/optim/test_m2_first_e1_driver.py::test_measured_heater_duty_difference_preserves_the_negative_paid_row | sketch2sim.optim.m2_invocation.MissingSource
FAILED tests/optim/test_m2_run6_evidence.py::test_only_producer_base_and_registered_inputs_can_supply_the_study | sketch2sim.optim.m2_invocation.MissingSource
FAILED tests/optim/test_m2_run6_evidence.py::test_two_public_standin_purposes_preserve_d15_and_paid_accounting | AssertionError [Q5]
FAILED tests/optim/test_m2_run6_evidence.py::test_verified_host_declarations_do_not_import_historical_science_into_m2 | FileNotFoundError (WinError 3)
FAILED tests/optim/test_m2_run6_evidence.py::test_historical_verdict_is_independent_of_downstream_plan_compatibility | sketch2sim.optim.m2_invocation.MissingSource
FAILED tests/optim/test_m2_run6_evidence.py::test_exact_run6_planner_editions[old-catalogue-old-capex-first_e1] | sketch2sim.optim.m2_invocation.MissingSource
FAILED tests/optim/test_m2_run6_evidence.py::test_exact_run6_planner_editions[study-catalogue-study-capex-first_e1] | sketch2sim.optim.m2_invocation.MissingSource
FAILED tests/optim/test_m2_run6_evidence.py::test_changed_run6_planner_source_prevents_reconstruction[e1_wrong_source] | AssertionError [Q3]
FAILED tests/optim/test_m2_run6_evidence.py::test_a_later_unqualified_source_keeps_its_historical_verdict | AssertionError [Q3]
FAILED tests/optim/test_nominal_report.py::test_f1_to_f2_finished_report_with_measured_pairs[0] | FileNotFoundError (WinError 3; path length 484)
FAILED tests/optim/test_nominal_report.py::test_f1_to_f2_finished_report_with_measured_pairs[1] | FileNotFoundError (WinError 3; path length 484)
FAILED tests/optim/test_nominal_report.py::test_f1_to_f2_finished_report_with_measured_pairs[2] | FileNotFoundError (WinError 3; path length 484)
FAILED tests/optim/test_nominal_report.py::test_pre_phase_one_no_reference | FileNotFoundError (WinError 3; path length 484)
FAILED tests/optim/test_nominal_report.py::test_stale_f1_delivery_or_changed_ledger_cannot_replace_report | FileNotFoundError (WinError 3; path length 484)
FAILED tests/optim/test_nominal_report.py::test_report_only_finance_rerender_costs_no_solve_or_change_to_f1 | FileNotFoundError (WinError 3; path length 484)
FAILED tests/optim/test_nominal_report.py::test_foreign_cold_metrics_cannot_be_rendered_with_true_index | FileNotFoundError (WinError 3; path length 484)
FAILED tests/optim/test_nominal_report.py::test_w9_matrix_is_content_addressed_and_weight_rerender_preserves_it | FileNotFoundError (WinError 3; path length 484)
FAILED tests/optim/test_nominal_report.py::test_aggregate_only_historical_report_uses_f1_producing_identity | FileNotFoundError (WinError 3; path length 484)
FAILED tests/optim/test_nominal_report.py::test_reopened_terminal_with_no_new_rows_cannot_publish_a_finished_report | FileNotFoundError (WinError 3; path length 484)
FAILED tests/optim/test_nominal_report.py::test_external_candidate_attempt_and_selection_retrievable_from_published_receipt | FileNotFoundError (WinError 206; path length 251)
FAILED tests/optim/test_nominal_report.py::test_unknown_verified_emission_breakdown_remains_unknown_in_published_report | FileNotFoundError (WinError 3; path length 484)
FAILED tests/optim/test_nominal_report.py::test_unresolved_fronts_retain_the_actual_e3_pair_evidence[insufficient_calibration] | FileNotFoundError (WinError 3; path length 484)
FAILED tests/optim/test_nominal_report.py::test_unresolved_fronts_retain_the_actual_e3_pair_evidence[estimator_sensitive] | FileNotFoundError (WinError 3; path length 484)
FAILED tests/optim/test_nominal_report.py::test_unresolved_fronts_retain_the_actual_e3_pair_evidence[incomplete_evidence] | FileNotFoundError (WinError 3; path length 484)
FAILED tests/optim/test_nominal_report.py::test_report_status_distinguishes_an_old_intact_bundle_from_new_front_and_retry | FileNotFoundError (WinError 3; path length 484)
FAILED tests/optim/test_nominal_report.py::test_bound_prior_sources_survive_a_later_base_and_reject_unrelated_current_inputs | FileNotFoundError (WinError 3; path length 484)
FAILED tests/optim/test_nominal_report.py::test_direct_historical_source_bytes_require_independent_producing_pins | FileNotFoundError (WinError 3; path length 484)
FAILED tests/optim/test_nominal_report.py::test_rendered_native_conventions_from_a_real_f1_front_and_stored_w9_attempts[-2.5-True] | FileNotFoundError (WinError 3; path length 484)
FAILED tests/optim/test_nominal_report.py::test_rendered_native_conventions_from_a_real_f1_front_and_stored_w9_attempts[200.0-False] | FileNotFoundError (WinError 3; path length 484)
FAILED tests/optim/test_nominal_report.py::test_recheck_only_relevant_c0_claims_at_the_report_commit[producer_base_key] | FileNotFoundError (WinError 3; path length 484)
FAILED tests/optim/test_nominal_report.py::test_recheck_only_relevant_c0_claims_at_the_report_commit[selected_snapshot] | FileNotFoundError (WinError 3; path length 484)
FAILED tests/optim/test_nominal_report.py::test_recheck_only_relevant_c0_claims_at_the_report_commit[unrelated_invocation] | FileNotFoundError (WinError 3; path length 484)
FAILED tests/optim/test_nominal_report.py::test_c0_can_replace_its_manifest_while_f2_reads_the_open_generation | FileNotFoundError (WinError 3; path length 484)
FAILED tests/optim/test_nominal_report.py::test_archived_legacy_sources_remain_available_on_a_frozen_weight_only_presentation | FileNotFoundError (WinError 3; path length 484)
FAILED tests/optim/test_nominal_report.py::test_report_status_rechecks_original_case_with_intact_delivered_copies[replaced] | FileNotFoundError (WinError 3; path length 484)
FAILED tests/optim/test_nominal_report.py::test_report_status_rechecks_original_case_with_intact_delivered_copies[missing] | FileNotFoundError (WinError 3; path length 484)
FAILED tests/optim/test_nominal_report.py::test_report_status_rechecks_original_case_with_intact_delivered_copies[earlier_receipt] | FileNotFoundError (WinError 3; path length 484)
FAILED tests/optim/test_nominal_report.py::test_actual_report_names_weight_convention_and_arithmetic_coverage | FileNotFoundError (WinError 3; path length 484)
FAILED tests/optim/test_nominal_report.py::test_regular_report_lists_every_linear_only_subject_and_affected_objective | FileNotFoundError (WinError 3; path length 484)
FAILED tests/optim/test_nominal_report.py::test_cold_negative_slack_keeps_its_sign_and_units_at_zero_official_width | FileNotFoundError (WinError 3; path length 484)
FAILED tests/optim/test_nominal_report.py::test_report_and_basis_show_the_estimate_bound_to_the_stored_study | FileNotFoundError (WinError 3; path length 484)
FAILED tests/optim/test_nominal_report.py::test_reactor_shell_pair_survives_missing_plant_capex_and_no_front[representative] | FileNotFoundError (WinError 3; path length 498)
FAILED tests/optim/test_nominal_report.py::test_reactor_shell_pair_survives_missing_plant_capex_and_no_front[historical] | FileNotFoundError (WinError 3; path length 498)
FAILED tests/optim/test_nominal_report.py::test_reactor_shell_pair_survives_missing_plant_capex_and_no_front[gap_source] | FileNotFoundError (WinError 3; path length 498)
FAILED tests/optim/test_nominal_report.py::test_reactor_shell_pair_survives_missing_plant_capex_and_no_front[wrong_ratio] | FileNotFoundError (WinError 3; path length 498)
FAILED tests/optim/test_nominal_report.py::test_reactor_shell_pair_survives_missing_plant_capex_and_no_front[hydraulic_source] | FileNotFoundError (WinError 3; path length 498)
FAILED tests/optim/test_pareto_run.py::test_finish_and_repeat_stopped_e3[0] | FileNotFoundError (WinError 3; path length 494)
FAILED tests/optim/test_pareto_run.py::test_finish_and_repeat_stopped_e3[1] | FileNotFoundError (WinError 3; path length 494)
FAILED tests/optim/test_pareto_run.py::test_finish_and_repeat_stopped_e3[2] | FileNotFoundError (WinError 3; path length 494)
FAILED tests/optim/test_pareto_run.py::test_cli_reports_the_estimate_used_by_f2[None] | FileNotFoundError (WinError 3; path length 494)
FAILED tests/optim/test_pareto_run.py::test_cli_reports_the_estimate_used_by_f2[verified] | FileNotFoundError (WinError 3; path length 494)
FAILED tests/optim/test_pareto_run.py::test_cli_reports_the_estimate_used_by_f2[research] | FileNotFoundError (WinError 3; path length 494)
FAILED tests/optim/test_pareto_run.py::test_early_budget_and_reopened_search_are_distinct | FileNotFoundError (WinError 3; path length 494)
FAILED tests/optim/test_pareto_run.py::test_weight_only_cli_uses_named_c0_snapshot_for_legacy_record | FileNotFoundError (WinError 3; path length 494)
FAILED tests/optim/test_pareto_run.py::test_missing_f2_source_retains_verified_f1_and_retries | FileNotFoundError (WinError 3; path length 494)
FAILED tests/optim/test_pareto_run.py::test_reads_d12_edits_from_the_producing_base_only | FileNotFoundError (WinError 3; path length 494)
FAILED tests/optim/test_pareto_run.py::test_interrupted_f2_report_can_be_retried_from_the_same_costed_ledger | FileNotFoundError (WinError 3; path length 494)
FAILED tests/optim/test_pareto_run.py::test_concurrent_c0_registration_and_paid_completion_survive | FileNotFoundError (WinError 3; path length 494)
FAILED tests/optim/test_pareto_run.py::test_newer_root_basis_cannot_replace_historical_case[True-True] | FileNotFoundError (WinError 3; path length 494)
FAILED tests/optim/test_pareto_run.py::test_interrupted_weight_rerender_identifies_old_report_and_realigns | FileNotFoundError (WinError 3; path length 494)
FAILED tests/optim/test_pareto_run.py::test_first_historical_report_uses_checked_m2_source_paths | FileNotFoundError (WinError 3; path length 494)
FAILED tests/optim/test_pareto_run.py::test_old_report_keeps_its_front_identity_when_source_archive_is_unavailable | FileNotFoundError (WinError 3; path length 494)
FAILED tests/optim/test_pareto_run.py::test_d12_stage_count_uses_the_declared_typed_column_member | FileNotFoundError (WinError 3; path length 494)
FAILED tests/optim/test_record_check.py::test_a_workbook_row_of_a_case_scope_fails_whatever_the_case | NameError | not in 458b060's entry
FAILED tests/optim/test_scenario_evidence.py::test_receipt_pins_matrix_and_reloads_without_new_assessment | FileNotFoundError (WinError 3; path length 544)
FAILED tests/optim/test_scenario_evidence.py::test_distinct_source_and_target_receipt_survives_replacement | FileNotFoundError (WinError 3; path length 564)
FAILED tests/optim/test_scenario_evidence.py::test_all_three_tolerances_change_observed_feasibility_and_report_choices | FileNotFoundError (WinError 3; path length 562)
FAILED tests/optim/test_scenario_evidence.py::test_previous_native_receipt_is_retrievable_without_inheriting_old_acceptance | FileNotFoundError (WinError 3; path length 564)
FAILED tests/optim/test_scenario_evidence.py::test_qualified_study_keeps_its_original_bytes_through_portable_w9_receipt | FileNotFoundError (WinError 3; path length 568)
FAILED tests/optim/test_scenario_evidence.py::test_genuine_lost_cold_save_reports_only_its_ledger_subtotal_through_f2 | FileNotFoundError (WinError 3; path length 516)
FAILED tests/optim/test_scenario_evidence.py::test_received_legacy_time_binds_original_pre_run_code_and_ledger[567b0d5feb8dc8adca0cbb40ed920888e5f6ad1a663f281afb2d5a375b7ae637-0.4-e1_candidate-True] | FileNotFoundError (Errno 2; path length 261)
FAILED tests/optim/test_scenario_evidence.py::test_received_legacy_time_binds_original_pre_run_code_and_ledger[d9b81af864a84f755e9ea381429b651daef2faf0b21241f0310b3c1b2eb75cf9-0.4-e1_candidate-True] | FileNotFoundError (Errno 2; path length 261)
FAILED tests/optim/test_scenario_run.py::test_recost_from_reported_case_then_reuse_without_another_calculation | FileNotFoundError (WinError 3; path length 265)
FAILED tests/optim/test_scenario_run.py::test_unfunded_e2_is_deferred_without_new_attempt_or_solve[absent] | FileNotFoundError (WinError 3; path length 265)
FAILED tests/optim/test_scenario_run.py::test_unfunded_e2_is_deferred_without_new_attempt_or_solve[reserved] | FileNotFoundError (WinError 3; path length 265)
FAILED tests/optim/test_scenario_run.py::test_unfunded_e2_is_deferred_without_new_attempt_or_solve[wrong_readiness] | FileNotFoundError (WinError 3; path length 265)
FAILED tests/optim/test_scenario_run.py::test_unfunded_e2_is_deferred_without_new_attempt_or_solve[stop] | FileNotFoundError (WinError 3; path length 265)
FAILED tests/optim/test_scenario_run.py::test_altered_or_wrong_case_packet_cannot_supply_a_stage_result | FileNotFoundError (WinError 3; path length 496)
FAILED tests/optim/test_scenario_run.py::test_normal_native_import_and_persistent_consumer_without_a_native_allowance | FileNotFoundError (WinError 3; path length 265)
FAILED tests/optim/test_scenario_run.py::test_conflicting_attempt_and_foreign_or_unknown_request_preserve_history | FileNotFoundError (WinError 3; path length 265)
FAILED tests/optim/test_scenario_run.py::test_all_missing_stage_data_are_visible_and_changed_generation_refuses | FileNotFoundError (WinError 3; path length 496)
FAILED tests/optim/test_scenario_run.py::test_old_front_refuses_a_newly_installed_presentation | FileNotFoundError (WinError 3; path length 265)
FAILED tests/optim/test_scenario_run.py::test_recover_interrupted_import_and_keep_first_observation | AssertionError [Q6]
FAILED tests/optim/test_scenario_run.py::test_elapsed_work_can_spend_the_reserved_interval_before_recost | FileNotFoundError (WinError 3; path length 265)
FAILED tests/optim/test_scenario_run.py::test_subject_from_other_case_and_substituted_economics_are_not_reused | FileNotFoundError (WinError 3; path length 265)
FAILED tests/optim/test_scenario_run.py::test_time_release_covers_all_unassessed_tied_candidates | FileNotFoundError (WinError 3; path length 265)
FAILED tests/optim/test_scenario_run.py::test_busy_source_and_replaced_relevant_register_cannot_publish | FileNotFoundError (WinError 3; path length 265)
FAILED tests/optim/test_scenario_run.py::test_empty_verified_cohort_costs_nothing | FileNotFoundError (WinError 3; path length 496)
FAILED tests/optim/test_scenario_run.py::test_an_authenticated_read_of_the_wrong_stage_count_cannot_be_admitted | FileNotFoundError (WinError 3; path length 265)
FAILED tests/optim/test_scenario_run.py::test_matching_numerics_cannot_admit_a_substituted_first_economic_plan | FileNotFoundError (WinError 3; path length 265)
FAILED tests/optim/test_scenario_run.py::test_scoped_e2_reuse_needs_no_design_basis_or_second_assessment | FileNotFoundError (WinError 3; path length 265)
FAILED tests/optim/test_scenario_run.py::test_unproved_historical_register_keeps_a_missing_source_record | FileNotFoundError (WinError 3; path length 496)
FAILED tests/optim/test_scenario_run.py::test_native_packet_cannot_become_two_measurements_and_distinct_run_is_retained | FileNotFoundError (WinError 3; path length 265)
FAILED tests/optim/test_scenario_run.py::test_interrupted_e2_has_item_time_and_only_unfinished_cost_on_retry | AssertionError [Q7]
FAILED tests/optim/test_scenario_run.py::test_pinned_packet_restoration_and_private_snapshot_survive_external_disappearance | FileNotFoundError (WinError 3; path length 265)
FAILED tests/optim/test_scenario_run.py::test_last_physical_recheck_preserves_sealed_attempt_after_replacement | FileNotFoundError (WinError 3; path length 265)
FAILED tests/optim/test_scenario_run.py::test_sealed_e2_with_interrupted_timing_keeps_its_charge_and_unknown_duration | AssertionError [Q8]
FAILED tests/optim/test_scenario_run.py::test_overlapping_native_import_retries_one_measured_source | AssertionError [Q9]
FAILED tests/optim/test_scenario_run.py::test_f2_and_offline_reuse_keep_an_unproven_old_e2_attempt_unassessed | FileNotFoundError (WinError 206; path length 251)
FAILED tests/optim/test_scenario_run.py::test_real_observer_through_phase_one_f1_native_inventory_w9_and_f2 | FileNotFoundError (WinError 3; path length 516)
FAILED tests/optim/test_scenario_run.py::test_dispatcher_reconstructs_full_study_binding_from_signed_tray_control | FileNotFoundError (WinError 3; path length 275)
FAILED tests/optim/test_scenario_run.py::test_full_study_register_dispatches_only_the_free_condenser_comparison | FileNotFoundError (WinError 3; path length 496)
FAILED tests/optim/test_spec_loop_web_values.py::test_gather_and_values_with_c_rs_wrapper_when_the_tree_has_it | TypeError | not in 458b060's entry
ERROR tests/optim/test_capex_gap_reporting.py::test_w9_and_first_f2_refuse_c0_reassignment_after_a_proven_scope[same-bytes-another-path] | FileNotFoundError (WinError 3; path length 265)
ERROR tests/optim/test_capex_gap_reporting.py::test_w9_and_first_f2_refuse_c0_reassignment_after_a_proven_scope[different-bytes-and-path] | FileNotFoundError (WinError 3; path length 265)
ERROR tests/optim/test_capex_gap_reporting.py::test_first_f2_and_w9_read_relocated_w9_register_under_its_original_identity[all] | FileNotFoundError (WinError 3; path length 265)
ERROR tests/optim/test_capex_gap_reporting.py::test_first_f2_and_w9_read_relocated_w9_register_under_its_original_identity[digest] | FileNotFoundError (WinError 3; path length 265)
ERROR tests/optim/test_capex_gap_reporting.py::test_first_f2_and_w9_read_relocated_w9_register_under_its_original_identity[neither] | FileNotFoundError (WinError 3; path length 265)
ERROR tests/optim/test_capex_gap_reporting.py::test_unrelated_w9_scope_does_not_supply_register_evidence | FileNotFoundError (WinError 3; path length 265)
```

### afccab1 (with `-rfE --tb=line`): 10039 passed, 125 failed, 6 skipped, 6 errors

- Commit: afccab127116e05a9f243ddc1c1efb57407f1d67, the head of `sprint/int-gen-1` at 01:44 UTC on 3 Dec (the night build of Thu 3 Dec, 01:41; its merge message says the suites of this build run on machine C). It holds 0f76395 (`git merge-base --is-ancestor`). pytest used its default temp folder, `C:\Users\JSP\AppData\Local\Temp\pytest-of-JSP\pytest-88` as the messages show. `git status` of the run folder: detached at that commit and clean, before and after the run.
- Read before the run (fetch at 01:44 UTC): `sprint/dec7` at ad08096, with amendment 23. It does not tell the suite runner to stop (see "Decisions received").
- C-R's marker `logs\notes_C\HYSYS_IN_USE_C-R.md`: absent at 01:45 UTC. No other Python process was running on machine C when the run started.
- `tools\bench\cs4_settings\optim_settings.xlsx`: it exists in the run folder, and git tracks it at this commit (checked at 01:45 UTC).
- Start: 2026-12-03 01:45:06 UTC. End: 2026-12-03 02:27:01 UTC. Both read from the clock by the command line.
- pytest's last line: `125 failed, 10039 passed, 6 skipped, 257 warnings, 6 errors in 2509.51s (0:41:49)`. Exit code 1. Tests counted: 10176, against 9971 in 0f76395: 205 more, with 220 more passed and 15 fewer failed; skipped and errors are unchanged.
- Against the last result, 0f76395 (the last tested build of 23.2, item 1, point 4):
  - New failures: 2.
    - `tests/optim/test_record_check.py::test_a_workbook_row_of_a_case_scope_fails_whatever_the_case`, a test that 0f76395 does not have. It ends in `NameError: name 'GENERIC_SCOPE' is not defined`, at `sketch2sim\optim\settings\capex_inputs.py:256`. The commits of this build that touch `capex_inputs.py` or `test_record_check.py` (`git log 0f76395..afccab1`, merges left out):
      - A-S1's a37a259 (00:10) and 12ea471 (00:15; its subject: R50, the failing test first);
      - A-S2's 85477ec (00:17; its subject: the settings loader names the general scope, `capex_inputs.GENERIC_SCOPE`).
    - `tests/optim/test_spec_loop_web_values.py::test_gather_and_values_with_c_rs_wrapper_when_the_tree_has_it`, which 0f76395 has and where it did not fail. It ends in `TypeError: WebWrapper.__init__() got an unexpected keyword argument 'block_list'. Did you mean 'block_case'?`, at `tests\optim\test_spec_loop_web_values.py:905`. The one commit of this build that touches `sketch2sim/optim/web_wrapper.py` or that test file is C-R's de0550b (01:24; its subject: amendment 22, 22.6, the web block list).
  - New errors: none.
  - Gone: 17, all in `tests/optim/test_spec_loop_named_stops.py` (the 17 new failures of 0f76395 in that file). They pass here.
  - Changed: none. The other 129 are the same tests as in 0f76395, with the same status and exception class. Five `AssertionError` texts differ from 0f76395 only in parts that change from run to run: the temp folder's number (`pytest-73` there, `pytest-88` here) and the address of an object. These are Q6, Q7, Q9, Q10 and Q11.
- Where they are. All 131 (125 failed, 6 errors) are in `tests\optim`; none is in `tests\paper`.

| File | 0f76395: failed | 0f76395: errors | afccab1: failed | afccab1: errors |
|---|---|---|---|---|
| tests/optim/test_capex_gap_reporting.py | 5 | 6 | 5 | 6 |
| tests/optim/test_m2_deferred_run3.py | 3 |  | 3 |  |
| tests/optim/test_m2_first_e1_attempt3.py | 1 |  | 1 |  |
| tests/optim/test_m2_first_e1_attestation.py | 5 |  | 5 |  |
| tests/optim/test_m2_first_e1_driver.py | 7 |  | 7 |  |
| tests/optim/test_m2_run6_evidence.py | 8 |  | 8 |  |
| tests/optim/test_nominal_report.py | 37 |  | 37 |  |
| tests/optim/test_pareto_run.py | 17 |  | 17 |  |
| tests/optim/test_record_check.py |  |  | 1 |  |
| tests/optim/test_run_search.py | 2 |  | 2 |  |
| tests/optim/test_scenario_evidence.py | 8 |  | 8 |  |
| tests/optim/test_scenario_run.py | 30 |  | 30 |  |
| tests/optim/test_spec_loop_named_stops.py | 17 |  |  |  |
| tests/optim/test_spec_loop_web_values.py |  |  | 1 |  |
| Total | 140 | 6 | 125 | 6 |

- The exception at the end: `FileNotFoundError` 100 (94 failed, 6 errors); `AssertionError` 17; `sketch2sim.optim.m2_invocation.MissingSource` 12; `NameError` 1; `TypeError` 1. The `FileNotFoundError` codes are the same codes and lengths as in 0f76395:
  - WinError 3: 96 (the paths named are 265 to 568 characters long; one message names no path);
  - WinError 206: 2 (251 characters);
  - Errno 2: 2 (261 characters).
- The `AssertionError` texts. They are numbered within this entry, cut at the first 200 characters and taken from the E lines of the final exception; `\n` stands for a line break.

```text
Q1 (4: 1 failed at tests\optim\test_m2_first_e1_attestation.py:451, 1 failed at tests\optim\test_m2_first_e1_attestation.py:610, 1 failed at tests\optim\test_m2_first_e1_attestation.py:633, 1 failed at tests\optim\test_m2_first_e1_attestation.py:696): AssertionError: first-e1: Run 6 historical acceptance is retained; unqualified M2 planning source: sketch2sim/optim/completion_exec.py
Q2 (3: 3 failed at tests\optim\test_m2_deferred_run3.py:231): AssertionError: Traceback (most recent call last):\n  File "C:\work\wt_c_suites_run\tests\optim\test_m2_deferred_run3.py", line 15, in <module>\n    import pytest\nModuleNotFoundError: No module named
Q3 (2: 1 failed at tests\optim\test_m2_run6_evidence.py:678, 1 failed at tests\optim\test_m2_run6_evidence.py:694): AssertionError: Regex pattern did not match.\nExpected regex: 'unqualified M2 planning source: sketch2sim/optim/spec_manifest.py'\nActual message: 'Run 6 historical acceptance is retained; unqualified
Q4 (1: 1 failed at tests\optim\test_m2_first_e1_attestation.py:549): AssertionError: assert 'fresh paid evaluation on an empty ledger' in 'first-e1: Run 6 historical acceptance is retained; unqualified M2 planning source: sketch2sim/optim/completion_exec.py\n'\n+  wher
Q5 (1: 1 failed at tests\optim\test_m2_run4_evidence.py:1061): AssertionError: assert 'D15 accepted-base identity' in 'first-e1: Run 6 historical acceptance is retained; unqualified M2 planning source: sketch2sim/optim/completion_exec.py\n'\n+  where 'first-e1: R
Q6 (1: 1 failed at tests\optim\test_run_search.py:640): AssertionError: ['protected C:\\Users\\JSP\\AppData\\Local\\Temp\\pytest-of-JSP\\pytest-88\\test_a_flat_plain_base_end_to_1\\protected...6db63187f0cb48134283e13a03ca1915c188759150cf193b987d4.json\'"},
Q7 (1: 1 failed at tests\optim\test_run_search.py:2369): AssertionError: {'exit': 9, 'output': ['marker removed: C:\\Users\\JSP\\AppData\\Local\\Temp\\pytest-of-JSP\\pytest-88\\test_a_bench_r...red': False}, 'after_setup': {'strict_loaded': ['capex_costing'
Q8 (1: 1 failed at tests\optim\test_scenario_run.py:402): AssertionError: Regex pattern did not match.\nExpected regex: 'fixture interruption'\nActual message: "[WinError 3] 系统找不到指定的路径。: 'C:\\\\Users\\\\JSP\\\\AppData\\\\Local\\\\Temp\\\\pytest-of-JSP\\\\pyt
Q9 (1: 1 failed at tests\optim\test_scenario_run.py:724): AssertionError: Regex pattern did not match.\nExpected regex: 'did not return'\nActual message: "[WinError 3] 系统找不到指定的路径。: 'C:\\\\Users\\\\JSP\\\\AppData\\\\Local\\\\Temp\\\\pytest-of-JSP\\\\pytest-88
Q10 (1: 1 failed at tests\optim\test_scenario_run.py:829): AssertionError: Regex pattern did not match.\nExpected regex: 'completion time'\nActual message: "[WinError 3] 系统找不到指定的路径。: 'C:\\\\Users\\\\JSP\\\\AppData\\\\Local\\\\Temp\\\\pytest-of-JSP\\\\pytest-8
Q11 (1: 1 failed at tests\optim\test_scenario_run.py:867): assert False\n+  where False = wait(timeout=15)\n+    where wait = <threading.Event at 0x15176c80410: unset>.wait
```

- Every failed test and every error, by its full name, with its exception and the quote of an `AssertionError`. "new" marks a test that did not fail or err in 0f76395.

```text
FAILED tests/optim/test_capex_gap_reporting.py::test_f2_and_w9_identify_the_same_search_register_and_replay_it | FileNotFoundError (WinError 3; path length 484)
FAILED tests/optim/test_capex_gap_reporting.py::test_later_gap_in_an_unpinned_run_root_cannot_establish_search_evidence | FileNotFoundError (WinError 3; path length 516)
FAILED tests/optim/test_capex_gap_reporting.py::test_legacy_no_gap_still_reports_and_refuses_a_later_addition | FileNotFoundError (WinError 3; path length 484)
FAILED tests/optim/test_capex_gap_reporting.py::test_legacy_w9_replays_a_sealed_assessment_after_a_later_gap | FileNotFoundError (WinError 3; path length 265)
FAILED tests/optim/test_capex_gap_reporting.py::test_a_gap_present_at_the_original_search_survives_w9_only_recovery | FileNotFoundError (WinError 3; path length 265)
FAILED tests/optim/test_m2_deferred_run3.py::test_fresh_process_import_boundary[first-e1] | AssertionError [Q2]
FAILED tests/optim/test_m2_deferred_run3.py::test_fresh_process_import_boundary[verify-first] | AssertionError [Q2]
FAILED tests/optim/test_m2_deferred_run3.py::test_fresh_process_import_boundary[producer-first] | AssertionError [Q2]
FAILED tests/optim/test_m2_first_e1_attempt3.py::test_third_science_and_m2_spend_the_same_c0_point_only_once | sketch2sim.optim.m2_invocation.MissingSource
FAILED tests/optim/test_m2_first_e1_attestation.py::test_public_one_paid_first_only_and_cross_study_import_and_repeat_refused | AssertionError [Q1]
FAILED tests/optim/test_m2_first_e1_attestation.py::test_ledger_inserted_after_preflight_is_rejected_under_its_lease | AssertionError [Q4]
FAILED tests/optim/test_m2_first_e1_attestation.py::test_unrelated_input_name_preserves_ordinary_run6_public_evaluation | AssertionError [Q1]
FAILED tests/optim/test_m2_first_e1_attestation.py::test_paid_comparison_uses_freshly_audited_readings | AssertionError [Q1]
FAILED tests/optim/test_m2_first_e1_attestation.py::test_ordinary_c0_writer_cannot_enter_during_paid_evaluation_or_terminal_accounting | AssertionError [Q1]
FAILED tests/optim/test_m2_first_e1_driver.py::test_first_e1_public_owner_pays_once_and_separate_terminal_can_only_read | sketch2sim.optim.m2_invocation.MissingSource
FAILED tests/optim/test_m2_first_e1_driver.py::test_stale_or_foreign_context_and_tampered_producer_do_not_reach_a_session | sketch2sim.optim.m2_invocation.MissingSource
FAILED tests/optim/test_m2_first_e1_driver.py::test_fixed_structure_refusal_keeps_no_paid_call | sketch2sim.optim.m2_invocation.MissingSource
FAILED tests/optim/test_m2_first_e1_driver.py::test_recovery_cap_evidence_identifies_the_observed_reset_event | sketch2sim.optim.m2_invocation.MissingSource
FAILED tests/optim/test_m2_first_e1_driver.py::test_session_must_be_the_registered_object_before_open_or_spend | sketch2sim.optim.m2_invocation.MissingSource
FAILED tests/optim/test_m2_first_e1_driver.py::test_similar_material_objects_cannot_replace_the_single_authorized_grant | sketch2sim.optim.m2_invocation.MissingSource
FAILED tests/optim/test_m2_first_e1_driver.py::test_measured_heater_duty_difference_preserves_the_negative_paid_row | sketch2sim.optim.m2_invocation.MissingSource
FAILED tests/optim/test_m2_run6_evidence.py::test_only_producer_base_and_registered_inputs_can_supply_the_study | sketch2sim.optim.m2_invocation.MissingSource
FAILED tests/optim/test_m2_run6_evidence.py::test_two_public_standin_purposes_preserve_d15_and_paid_accounting | AssertionError [Q5]
FAILED tests/optim/test_m2_run6_evidence.py::test_verified_host_declarations_do_not_import_historical_science_into_m2 | FileNotFoundError (WinError 3)
FAILED tests/optim/test_m2_run6_evidence.py::test_historical_verdict_is_independent_of_downstream_plan_compatibility | sketch2sim.optim.m2_invocation.MissingSource
FAILED tests/optim/test_m2_run6_evidence.py::test_exact_run6_planner_editions[old-catalogue-old-capex-first_e1] | sketch2sim.optim.m2_invocation.MissingSource
FAILED tests/optim/test_m2_run6_evidence.py::test_exact_run6_planner_editions[study-catalogue-study-capex-first_e1] | sketch2sim.optim.m2_invocation.MissingSource
FAILED tests/optim/test_m2_run6_evidence.py::test_changed_run6_planner_source_prevents_reconstruction[e1_wrong_source] | AssertionError [Q3]
FAILED tests/optim/test_m2_run6_evidence.py::test_a_later_unqualified_source_keeps_its_historical_verdict | AssertionError [Q3]
FAILED tests/optim/test_nominal_report.py::test_f1_to_f2_finished_report_with_measured_pairs[0] | FileNotFoundError (WinError 3; path length 484)
FAILED tests/optim/test_nominal_report.py::test_f1_to_f2_finished_report_with_measured_pairs[1] | FileNotFoundError (WinError 3; path length 484)
FAILED tests/optim/test_nominal_report.py::test_f1_to_f2_finished_report_with_measured_pairs[2] | FileNotFoundError (WinError 3; path length 484)
FAILED tests/optim/test_nominal_report.py::test_pre_phase_one_no_reference | FileNotFoundError (WinError 3; path length 484)
FAILED tests/optim/test_nominal_report.py::test_stale_f1_delivery_or_changed_ledger_cannot_replace_report | FileNotFoundError (WinError 3; path length 484)
FAILED tests/optim/test_nominal_report.py::test_report_only_finance_rerender_costs_no_solve_or_change_to_f1 | FileNotFoundError (WinError 3; path length 484)
FAILED tests/optim/test_nominal_report.py::test_foreign_cold_metrics_cannot_be_rendered_with_true_index | FileNotFoundError (WinError 3; path length 484)
FAILED tests/optim/test_nominal_report.py::test_w9_matrix_is_content_addressed_and_weight_rerender_preserves_it | FileNotFoundError (WinError 3; path length 484)
FAILED tests/optim/test_nominal_report.py::test_aggregate_only_historical_report_uses_f1_producing_identity | FileNotFoundError (WinError 3; path length 484)
FAILED tests/optim/test_nominal_report.py::test_reopened_terminal_with_no_new_rows_cannot_publish_a_finished_report | FileNotFoundError (WinError 3; path length 484)
FAILED tests/optim/test_nominal_report.py::test_external_candidate_attempt_and_selection_retrievable_from_published_receipt | FileNotFoundError (WinError 206; path length 251)
FAILED tests/optim/test_nominal_report.py::test_unknown_verified_emission_breakdown_remains_unknown_in_published_report | FileNotFoundError (WinError 3; path length 484)
FAILED tests/optim/test_nominal_report.py::test_unresolved_fronts_retain_the_actual_e3_pair_evidence[insufficient_calibration] | FileNotFoundError (WinError 3; path length 484)
FAILED tests/optim/test_nominal_report.py::test_unresolved_fronts_retain_the_actual_e3_pair_evidence[estimator_sensitive] | FileNotFoundError (WinError 3; path length 484)
FAILED tests/optim/test_nominal_report.py::test_unresolved_fronts_retain_the_actual_e3_pair_evidence[incomplete_evidence] | FileNotFoundError (WinError 3; path length 484)
FAILED tests/optim/test_nominal_report.py::test_report_status_distinguishes_an_old_intact_bundle_from_new_front_and_retry | FileNotFoundError (WinError 3; path length 484)
FAILED tests/optim/test_nominal_report.py::test_bound_prior_sources_survive_a_later_base_and_reject_unrelated_current_inputs | FileNotFoundError (WinError 3; path length 484)
FAILED tests/optim/test_nominal_report.py::test_direct_historical_source_bytes_require_independent_producing_pins | FileNotFoundError (WinError 3; path length 484)
FAILED tests/optim/test_nominal_report.py::test_rendered_native_conventions_from_a_real_f1_front_and_stored_w9_attempts[-2.5-True] | FileNotFoundError (WinError 3; path length 484)
FAILED tests/optim/test_nominal_report.py::test_rendered_native_conventions_from_a_real_f1_front_and_stored_w9_attempts[200.0-False] | FileNotFoundError (WinError 3; path length 484)
FAILED tests/optim/test_nominal_report.py::test_recheck_only_relevant_c0_claims_at_the_report_commit[producer_base_key] | FileNotFoundError (WinError 3; path length 484)
FAILED tests/optim/test_nominal_report.py::test_recheck_only_relevant_c0_claims_at_the_report_commit[selected_snapshot] | FileNotFoundError (WinError 3; path length 484)
FAILED tests/optim/test_nominal_report.py::test_recheck_only_relevant_c0_claims_at_the_report_commit[unrelated_invocation] | FileNotFoundError (WinError 3; path length 484)
FAILED tests/optim/test_nominal_report.py::test_c0_can_replace_its_manifest_while_f2_reads_the_open_generation | FileNotFoundError (WinError 3; path length 484)
FAILED tests/optim/test_nominal_report.py::test_archived_legacy_sources_remain_available_on_a_frozen_weight_only_presentation | FileNotFoundError (WinError 3; path length 484)
FAILED tests/optim/test_nominal_report.py::test_report_status_rechecks_original_case_with_intact_delivered_copies[replaced] | FileNotFoundError (WinError 3; path length 484)
FAILED tests/optim/test_nominal_report.py::test_report_status_rechecks_original_case_with_intact_delivered_copies[missing] | FileNotFoundError (WinError 3; path length 484)
FAILED tests/optim/test_nominal_report.py::test_report_status_rechecks_original_case_with_intact_delivered_copies[earlier_receipt] | FileNotFoundError (WinError 3; path length 484)
FAILED tests/optim/test_nominal_report.py::test_actual_report_names_weight_convention_and_arithmetic_coverage | FileNotFoundError (WinError 3; path length 484)
FAILED tests/optim/test_nominal_report.py::test_regular_report_lists_every_linear_only_subject_and_affected_objective | FileNotFoundError (WinError 3; path length 484)
FAILED tests/optim/test_nominal_report.py::test_cold_negative_slack_keeps_its_sign_and_units_at_zero_official_width | FileNotFoundError (WinError 3; path length 484)
FAILED tests/optim/test_nominal_report.py::test_report_and_basis_show_the_estimate_bound_to_the_stored_study | FileNotFoundError (WinError 3; path length 484)
FAILED tests/optim/test_nominal_report.py::test_reactor_shell_pair_survives_missing_plant_capex_and_no_front[representative] | FileNotFoundError (WinError 3; path length 498)
FAILED tests/optim/test_nominal_report.py::test_reactor_shell_pair_survives_missing_plant_capex_and_no_front[historical] | FileNotFoundError (WinError 3; path length 498)
FAILED tests/optim/test_nominal_report.py::test_reactor_shell_pair_survives_missing_plant_capex_and_no_front[gap_source] | FileNotFoundError (WinError 3; path length 498)
FAILED tests/optim/test_nominal_report.py::test_reactor_shell_pair_survives_missing_plant_capex_and_no_front[wrong_ratio] | FileNotFoundError (WinError 3; path length 498)
FAILED tests/optim/test_nominal_report.py::test_reactor_shell_pair_survives_missing_plant_capex_and_no_front[hydraulic_source] | FileNotFoundError (WinError 3; path length 498)
FAILED tests/optim/test_pareto_run.py::test_finish_and_repeat_stopped_e3[0] | FileNotFoundError (WinError 3; path length 494)
FAILED tests/optim/test_pareto_run.py::test_finish_and_repeat_stopped_e3[1] | FileNotFoundError (WinError 3; path length 494)
FAILED tests/optim/test_pareto_run.py::test_finish_and_repeat_stopped_e3[2] | FileNotFoundError (WinError 3; path length 494)
FAILED tests/optim/test_pareto_run.py::test_cli_reports_the_estimate_used_by_f2[None] | FileNotFoundError (WinError 3; path length 494)
FAILED tests/optim/test_pareto_run.py::test_cli_reports_the_estimate_used_by_f2[verified] | FileNotFoundError (WinError 3; path length 494)
FAILED tests/optim/test_pareto_run.py::test_cli_reports_the_estimate_used_by_f2[research] | FileNotFoundError (WinError 3; path length 494)
FAILED tests/optim/test_pareto_run.py::test_early_budget_and_reopened_search_are_distinct | FileNotFoundError (WinError 3; path length 494)
FAILED tests/optim/test_pareto_run.py::test_weight_only_cli_uses_named_c0_snapshot_for_legacy_record | FileNotFoundError (WinError 3; path length 494)
FAILED tests/optim/test_pareto_run.py::test_missing_f2_source_retains_verified_f1_and_retries | FileNotFoundError (WinError 3; path length 494)
FAILED tests/optim/test_pareto_run.py::test_reads_d12_edits_from_the_producing_base_only | FileNotFoundError (WinError 3; path length 494)
FAILED tests/optim/test_pareto_run.py::test_interrupted_f2_report_can_be_retried_from_the_same_costed_ledger | FileNotFoundError (WinError 3; path length 494)
FAILED tests/optim/test_pareto_run.py::test_concurrent_c0_registration_and_paid_completion_survive | FileNotFoundError (WinError 3; path length 494)
FAILED tests/optim/test_pareto_run.py::test_newer_root_basis_cannot_replace_historical_case[True-True] | FileNotFoundError (WinError 3; path length 494)
FAILED tests/optim/test_pareto_run.py::test_interrupted_weight_rerender_identifies_old_report_and_realigns | FileNotFoundError (WinError 3; path length 494)
FAILED tests/optim/test_pareto_run.py::test_first_historical_report_uses_checked_m2_source_paths | FileNotFoundError (WinError 3; path length 494)
FAILED tests/optim/test_pareto_run.py::test_old_report_keeps_its_front_identity_when_source_archive_is_unavailable | FileNotFoundError (WinError 3; path length 494)
FAILED tests/optim/test_pareto_run.py::test_d12_stage_count_uses_the_declared_typed_column_member | FileNotFoundError (WinError 3; path length 494)
FAILED tests/optim/test_record_check.py::test_a_workbook_row_of_a_case_scope_fails_whatever_the_case | NameError | new
FAILED tests/optim/test_run_search.py::test_a_flat_plain_base_end_to_end_through_f1_and_f2[True] | AssertionError [Q6]
FAILED tests/optim/test_run_search.py::test_a_bench_run_through_the_bench_module_keeps_one_label_to_f2 | AssertionError [Q7]
FAILED tests/optim/test_scenario_evidence.py::test_receipt_pins_matrix_and_reloads_without_new_assessment | FileNotFoundError (WinError 3; path length 544)
FAILED tests/optim/test_scenario_evidence.py::test_distinct_source_and_target_receipt_survives_replacement | FileNotFoundError (WinError 3; path length 564)
FAILED tests/optim/test_scenario_evidence.py::test_all_three_tolerances_change_observed_feasibility_and_report_choices | FileNotFoundError (WinError 3; path length 562)
FAILED tests/optim/test_scenario_evidence.py::test_previous_native_receipt_is_retrievable_without_inheriting_old_acceptance | FileNotFoundError (WinError 3; path length 564)
FAILED tests/optim/test_scenario_evidence.py::test_qualified_study_keeps_its_original_bytes_through_portable_w9_receipt | FileNotFoundError (WinError 3; path length 568)
FAILED tests/optim/test_scenario_evidence.py::test_genuine_lost_cold_save_reports_only_its_ledger_subtotal_through_f2 | FileNotFoundError (WinError 3; path length 516)
FAILED tests/optim/test_scenario_evidence.py::test_received_legacy_time_binds_original_pre_run_code_and_ledger[567b0d5feb8dc8adca0cbb40ed920888e5f6ad1a663f281afb2d5a375b7ae637-0.4-e1_candidate-True] | FileNotFoundError (Errno 2; path length 261)
FAILED tests/optim/test_scenario_evidence.py::test_received_legacy_time_binds_original_pre_run_code_and_ledger[d9b81af864a84f755e9ea381429b651daef2faf0b21241f0310b3c1b2eb75cf9-0.4-e1_candidate-True] | FileNotFoundError (Errno 2; path length 261)
FAILED tests/optim/test_scenario_run.py::test_recost_from_reported_case_then_reuse_without_another_calculation | FileNotFoundError (WinError 3; path length 265)
FAILED tests/optim/test_scenario_run.py::test_unfunded_e2_is_deferred_without_new_attempt_or_solve[absent] | FileNotFoundError (WinError 3; path length 265)
FAILED tests/optim/test_scenario_run.py::test_unfunded_e2_is_deferred_without_new_attempt_or_solve[reserved] | FileNotFoundError (WinError 3; path length 265)
FAILED tests/optim/test_scenario_run.py::test_unfunded_e2_is_deferred_without_new_attempt_or_solve[wrong_readiness] | FileNotFoundError (WinError 3; path length 265)
FAILED tests/optim/test_scenario_run.py::test_unfunded_e2_is_deferred_without_new_attempt_or_solve[stop] | FileNotFoundError (WinError 3; path length 265)
FAILED tests/optim/test_scenario_run.py::test_altered_or_wrong_case_packet_cannot_supply_a_stage_result | FileNotFoundError (WinError 3; path length 496)
FAILED tests/optim/test_scenario_run.py::test_normal_native_import_and_persistent_consumer_without_a_native_allowance | FileNotFoundError (WinError 3; path length 265)
FAILED tests/optim/test_scenario_run.py::test_conflicting_attempt_and_foreign_or_unknown_request_preserve_history | FileNotFoundError (WinError 3; path length 265)
FAILED tests/optim/test_scenario_run.py::test_all_missing_stage_data_are_visible_and_changed_generation_refuses | FileNotFoundError (WinError 3; path length 496)
FAILED tests/optim/test_scenario_run.py::test_old_front_refuses_a_newly_installed_presentation | FileNotFoundError (WinError 3; path length 265)
FAILED tests/optim/test_scenario_run.py::test_recover_interrupted_import_and_keep_first_observation | AssertionError [Q8]
FAILED tests/optim/test_scenario_run.py::test_elapsed_work_can_spend_the_reserved_interval_before_recost | FileNotFoundError (WinError 3; path length 265)
FAILED tests/optim/test_scenario_run.py::test_subject_from_other_case_and_substituted_economics_are_not_reused | FileNotFoundError (WinError 3; path length 265)
FAILED tests/optim/test_scenario_run.py::test_time_release_covers_all_unassessed_tied_candidates | FileNotFoundError (WinError 3; path length 265)
FAILED tests/optim/test_scenario_run.py::test_busy_source_and_replaced_relevant_register_cannot_publish | FileNotFoundError (WinError 3; path length 265)
FAILED tests/optim/test_scenario_run.py::test_empty_verified_cohort_costs_nothing | FileNotFoundError (WinError 3; path length 496)
FAILED tests/optim/test_scenario_run.py::test_an_authenticated_read_of_the_wrong_stage_count_cannot_be_admitted | FileNotFoundError (WinError 3; path length 265)
FAILED tests/optim/test_scenario_run.py::test_matching_numerics_cannot_admit_a_substituted_first_economic_plan | FileNotFoundError (WinError 3; path length 265)
FAILED tests/optim/test_scenario_run.py::test_scoped_e2_reuse_needs_no_design_basis_or_second_assessment | FileNotFoundError (WinError 3; path length 265)
FAILED tests/optim/test_scenario_run.py::test_unproved_historical_register_keeps_a_missing_source_record | FileNotFoundError (WinError 3; path length 496)
FAILED tests/optim/test_scenario_run.py::test_native_packet_cannot_become_two_measurements_and_distinct_run_is_retained | FileNotFoundError (WinError 3; path length 265)
FAILED tests/optim/test_scenario_run.py::test_interrupted_e2_has_item_time_and_only_unfinished_cost_on_retry | AssertionError [Q9]
FAILED tests/optim/test_scenario_run.py::test_pinned_packet_restoration_and_private_snapshot_survive_external_disappearance | FileNotFoundError (WinError 3; path length 265)
FAILED tests/optim/test_scenario_run.py::test_last_physical_recheck_preserves_sealed_attempt_after_replacement | FileNotFoundError (WinError 3; path length 265)
FAILED tests/optim/test_scenario_run.py::test_sealed_e2_with_interrupted_timing_keeps_its_charge_and_unknown_duration | AssertionError [Q10]
FAILED tests/optim/test_scenario_run.py::test_overlapping_native_import_retries_one_measured_source | AssertionError [Q11]
FAILED tests/optim/test_scenario_run.py::test_f2_and_offline_reuse_keep_an_unproven_old_e2_attempt_unassessed | FileNotFoundError (WinError 206; path length 251)
FAILED tests/optim/test_scenario_run.py::test_real_observer_through_phase_one_f1_native_inventory_w9_and_f2 | FileNotFoundError (WinError 3; path length 516)
FAILED tests/optim/test_scenario_run.py::test_dispatcher_reconstructs_full_study_binding_from_signed_tray_control | FileNotFoundError (WinError 3; path length 275)
FAILED tests/optim/test_scenario_run.py::test_full_study_register_dispatches_only_the_free_condenser_comparison | FileNotFoundError (WinError 3; path length 496)
FAILED tests/optim/test_spec_loop_web_values.py::test_gather_and_values_with_c_rs_wrapper_when_the_tree_has_it | TypeError | new
ERROR tests/optim/test_capex_gap_reporting.py::test_w9_and_first_f2_refuse_c0_reassignment_after_a_proven_scope[same-bytes-another-path] | FileNotFoundError (WinError 3; path length 265)
ERROR tests/optim/test_capex_gap_reporting.py::test_w9_and_first_f2_refuse_c0_reassignment_after_a_proven_scope[different-bytes-and-path] | FileNotFoundError (WinError 3; path length 265)
ERROR tests/optim/test_capex_gap_reporting.py::test_first_f2_and_w9_read_relocated_w9_register_under_its_original_identity[all] | FileNotFoundError (WinError 3; path length 265)
ERROR tests/optim/test_capex_gap_reporting.py::test_first_f2_and_w9_read_relocated_w9_register_under_its_original_identity[digest] | FileNotFoundError (WinError 3; path length 265)
ERROR tests/optim/test_capex_gap_reporting.py::test_first_f2_and_w9_read_relocated_w9_register_under_its_original_identity[neither] | FileNotFoundError (WinError 3; path length 265)
ERROR tests/optim/test_capex_gap_reporting.py::test_unrelated_w9_scope_does_not_supply_register_evidence | FileNotFoundError (WinError 3; path length 265)
```

### 0f76395 (with `-rfE --tb=line`): 9819 passed, 140 failed, 6 skipped, 6 errors

- Commit: 0f76395a2937f4f299e548ab5bc95de3b121c592, the head of `sprint/int-gen-1` at 00:29 UTC on 3 Dec (the night build of Wed 2 Dec, 23:43; its merge message says the suites of this build run on machine C). It holds 458b060 (`git merge-base --is-ancestor`). pytest used its default temp folder, `C:\Users\JSP\AppData\Local\Temp\pytest-of-JSP\pytest-73` as the messages show. `git status` of the run folder: detached at that commit and clean, before and after the run.
- Read before the run (fetch at 00:29 UTC): `sprint/dec7` at 4521c93. Its one new commit since ea83504 changes three rows of `RULES.md`, section 4: A-S2's, B-S1's helper sessions' and R-S1's. The suite runner's row is unchanged, and `briefs/AMENDMENTS.md` still ends with amendment 22. No amendment tells the suite runner to stop.
- C-R's marker `logs\notes_C\HYSYS_IN_USE_C-R.md`: absent at 00:30 UTC. No other Python process was running on machine C when the run started.
- `tools\bench\cs4_settings\optim_settings.xlsx`: it exists in the run folder, and git tracks it at this commit (checked at 00:30 UTC).
- Start: 2026-12-03 00:30:22 UTC. End: 2026-12-03 01:12:39 UTC. Both read from the clock by the command line.
- pytest's last line: `140 failed, 9819 passed, 6 skipped, 257 warnings, 6 errors in 2531.32s (0:42:11)`. Exit code 1. Tests counted: 9971, against 9773 in 458b060: 198 more, of which 180 passed, 17 failed and 1 was skipped. The flag `-rfE` does not list skipped tests, so the extra skipped test is not named here.
- Against the last result, 458b060:
  - New failures: 18, all `AssertionError`, all in tests that 458b060 does not have.
    - 17 are in `tests/optim/test_spec_loop_named_stops.py`, a file that is new in this build. It was added by c1a905d (B-S1's helper H9, 2 Dec 23:14), whose commit message calls them stand-in tests of the named stops `fork_skipped` (R24) and `no_template` (R26), written before B-S1's code. It came in with the merge of `sprint/b-s1-spec-loop` at 5ad30a2 (merge 72144c7). Their texts are Q2, Q5, Q6, Q15 to Q23 below.
    - 1 is `tests/optim/test_run_search.py::test_a_bench_run_through_the_bench_module_keeps_one_label_to_f2`, a test that 458b060 does not have (Q10 below).
  - New errors: none.
  - Gone: 1, `tests/optim/test_agents_basis.py::test_until_the_fold_is_built_each_return_found_stops_by_d0s_name`. It failed in 02ebc53 and 458b060 (`AttributeError` at `reflux_fold.py:335`; the outside reviewer's R36), and it does not fail here.
  - Changed: none. The other 128 are the same tests as in 458b060, with the same status and exception class. Four `AssertionError` texts differ from 458b060 only in parts that change from run to run: the temp folder's number (`pytest-66` there, `pytest-73` here) and the address of an object. These are Q9, Q12, Q13 and Q14.
- Where they are. All 146 (140 failed, 6 errors) are in `tests\optim`; none is in `tests\paper`.

| File | 458b060: failed | 458b060: errors | 0f76395: failed | 0f76395: errors |
|---|---|---|---|---|
| tests/optim/test_agents_basis.py | 1 |  |  |  |
| tests/optim/test_capex_gap_reporting.py | 5 | 6 | 5 | 6 |
| tests/optim/test_m2_deferred_run3.py | 3 |  | 3 |  |
| tests/optim/test_m2_first_e1_attempt3.py | 1 |  | 1 |  |
| tests/optim/test_m2_first_e1_attestation.py | 5 |  | 5 |  |
| tests/optim/test_m2_first_e1_driver.py | 7 |  | 7 |  |
| tests/optim/test_m2_run6_evidence.py | 8 |  | 8 |  |
| tests/optim/test_nominal_report.py | 37 |  | 37 |  |
| tests/optim/test_pareto_run.py | 17 |  | 17 |  |
| tests/optim/test_run_search.py | 1 |  | 2 |  |
| tests/optim/test_scenario_evidence.py | 8 |  | 8 |  |
| tests/optim/test_scenario_run.py | 30 |  | 30 |  |
| tests/optim/test_spec_loop_named_stops.py |  |  | 17 |  |
| Total | 123 | 6 | 140 | 6 |

- The exception at the end: `FileNotFoundError` 100 (94 failed, 6 errors); `AssertionError` 34; `sketch2sim.optim.m2_invocation.MissingSource` 12. The `FileNotFoundError` codes are the same codes and lengths as in 458b060:
  - WinError 3: 96 (the paths named are 265 to 568 characters long; one message names no path);
  - WinError 206: 2 (251 characters);
  - Errno 2: 2 (261 characters).
- The `AssertionError` texts. They are numbered within this entry, cut at the first 200 characters and taken from the E lines of the final exception; `\n` stands for a line break.

```text
Q1 (4: 1 failed at tests\optim\test_m2_first_e1_attestation.py:451, 1 failed at tests\optim\test_m2_first_e1_attestation.py:610, 1 failed at tests\optim\test_m2_first_e1_attestation.py:633, 1 failed at tests\optim\test_m2_first_e1_attestation.py:696): AssertionError: first-e1: Run 6 historical acceptance is retained; unqualified M2 planning source: sketch2sim/optim/completion_exec.py
Q2 (4: 3 failed at tests\optim\test_spec_loop_named_stops.py:391, 1 failed at tests\optim\test_spec_loop_named_stops.py:345): AssertionError: assert None == 'no_template'\n+  where None = _code(None)
Q3 (3: 3 failed at tests\optim\test_m2_deferred_run3.py:231): AssertionError: Traceback (most recent call last):\n  File "C:\work\wt_c_suites_run\tests\optim\test_m2_deferred_run3.py", line 15, in <module>\n    import pytest\nModuleNotFoundError: No module named
Q4 (2: 1 failed at tests\optim\test_m2_run6_evidence.py:678, 1 failed at tests\optim\test_m2_run6_evidence.py:694): AssertionError: Regex pattern did not match.\nExpected regex: 'unqualified M2 planning source: sketch2sim/optim/spec_manifest.py'\nActual message: 'Run 6 historical acceptance is retained; unqualified
Q5 (2: 2 failed at tests\optim\test_spec_loop_named_stops.py:277): AssertionError: assert None == 'fork_skipped'\n+  where None = _code(None)\n+    where None = _stop_of(<function test_a_return_the_fold_does_not_take_keeps_its_own_stop.<locals>.<lambda> at 0x000002B4
Q6 (2: 1 failed at tests\optim\test_spec_loop_named_stops.py:299, 1 failed at tests\optim\test_spec_loop_named_stops.py:414): assert 0 == 6
Q7 (1: 1 failed at tests\optim\test_m2_first_e1_attestation.py:549): AssertionError: assert 'fresh paid evaluation on an empty ledger' in 'first-e1: Run 6 historical acceptance is retained; unqualified M2 planning source: sketch2sim/optim/completion_exec.py\n'\n+  wher
Q8 (1: 1 failed at tests\optim\test_m2_run4_evidence.py:1061): AssertionError: assert 'D15 accepted-base identity' in 'first-e1: Run 6 historical acceptance is retained; unqualified M2 planning source: sketch2sim/optim/completion_exec.py\n'\n+  where 'first-e1: R
Q9 (1: 1 failed at tests\optim\test_run_search.py:639): AssertionError: ['protected C:\\Users\\JSP\\AppData\\Local\\Temp\\pytest-of-JSP\\pytest-73\\test_a_flat_plain_base_end_to_1\\protected...6db63187f0cb48134283e13a03ca1915c188759150cf193b987d4.json\'"},
Q10 (1: 1 failed at tests\optim\test_run_search.py:2357): AssertionError: {'exit': 9, 'output': ['marker removed: C:\\Users\\JSP\\AppData\\Local\\Temp\\pytest-of-JSP\\pytest-73\\test_a_bench_r...red': False}, 'after_setup': {'strict_loaded': ['capex_costing'
Q11 (1: 1 failed at tests\optim\test_scenario_run.py:402): AssertionError: Regex pattern did not match.\nExpected regex: 'fixture interruption'\nActual message: "[WinError 3] 系统找不到指定的路径。: 'C:\\\\Users\\\\JSP\\\\AppData\\\\Local\\\\Temp\\\\pytest-of-JSP\\\\pyt
Q12 (1: 1 failed at tests\optim\test_scenario_run.py:724): AssertionError: Regex pattern did not match.\nExpected regex: 'did not return'\nActual message: "[WinError 3] 系统找不到指定的路径。: 'C:\\\\Users\\\\JSP\\\\AppData\\\\Local\\\\Temp\\\\pytest-of-JSP\\\\pytest-73
Q13 (1: 1 failed at tests\optim\test_scenario_run.py:829): AssertionError: Regex pattern did not match.\nExpected regex: 'completion time'\nActual message: "[WinError 3] 系统找不到指定的路径。: 'C:\\\\Users\\\\JSP\\\\AppData\\\\Local\\\\Temp\\\\pytest-of-JSP\\\\pytest-7
Q14 (1: 1 failed at tests\optim\test_scenario_run.py:867): assert False\n+  where False = wait(timeout=15)\n+    where wait = <threading.Event at 0x2b4eb8fc7d0: unset>.wait
Q15 (1: 1 failed at tests\optim\test_spec_loop_named_stops.py:158): AssertionError: assert None == 'fork_skipped'\n+  where None = _code(None)
Q16 (1: 1 failed at tests\optim\test_spec_loop_named_stops.py:176): AssertionError: assert None == 'fork_skipped'\n+  where None = _code(None)\n+    where None = _stop_of(<function test_without_skips_d0_arguments_go_on_as_before.<locals>.<lambda> at 0x000002B4F7DBDBC0
Q17 (1: 1 failed at tests\optim\test_spec_loop_named_stops.py:227): AssertionError: assert 'unsupported_unit' == 'fork_skipped'
Q18 (1: 1 failed at tests\optim\test_spec_loop_named_stops.py:227): AssertionError: assert 'too_many_columns' == 'fork_skipped'
Q19 (1: 1 failed at tests\optim\test_spec_loop_named_stops.py:227): AssertionError: assert 'energy_units_differ' == 'fork_skipped'
Q20 (1: 1 failed at tests\optim\test_spec_loop_named_stops.py:227): AssertionError: assert 'two_column_feeds' == 'fork_skipped'
Q21 (1: 1 failed at tests\optim\test_spec_loop_named_stops.py:227): AssertionError: assert 'untraced_product' == 'fork_skipped'
Q22 (1: 1 failed at tests\optim\test_spec_loop_named_stops.py:277): AssertionError: assert None == 'fork_skipped'\n+  where None = _code(None)\n+    where None = _stop_of(<function test_a_return_the_fold_does_not_take_keeps_its_own_stop.<locals>.<lambda> at 0x000002B5
Q23 (1: 1 failed at tests\optim\test_spec_loop_named_stops.py:373): AssertionError: assert None == 'no_template'\n+  where None = _code(None)\n+    where None = _stop_of(<function test_long_order_then_reaction_part_then_no_template.<locals>.<lambda> at 0x000002B4F7D50
```

- Every failed test and every error, by its full name, with its exception and the quote of an `AssertionError`. "new" marks a test that did not fail or err in 458b060.

```text
FAILED tests/optim/test_capex_gap_reporting.py::test_f2_and_w9_identify_the_same_search_register_and_replay_it | FileNotFoundError (WinError 3; path length 484)
FAILED tests/optim/test_capex_gap_reporting.py::test_later_gap_in_an_unpinned_run_root_cannot_establish_search_evidence | FileNotFoundError (WinError 3; path length 516)
FAILED tests/optim/test_capex_gap_reporting.py::test_legacy_no_gap_still_reports_and_refuses_a_later_addition | FileNotFoundError (WinError 3; path length 484)
FAILED tests/optim/test_capex_gap_reporting.py::test_legacy_w9_replays_a_sealed_assessment_after_a_later_gap | FileNotFoundError (WinError 3; path length 265)
FAILED tests/optim/test_capex_gap_reporting.py::test_a_gap_present_at_the_original_search_survives_w9_only_recovery | FileNotFoundError (WinError 3; path length 265)
FAILED tests/optim/test_m2_deferred_run3.py::test_fresh_process_import_boundary[first-e1] | AssertionError [Q3]
FAILED tests/optim/test_m2_deferred_run3.py::test_fresh_process_import_boundary[verify-first] | AssertionError [Q3]
FAILED tests/optim/test_m2_deferred_run3.py::test_fresh_process_import_boundary[producer-first] | AssertionError [Q3]
FAILED tests/optim/test_m2_first_e1_attempt3.py::test_third_science_and_m2_spend_the_same_c0_point_only_once | sketch2sim.optim.m2_invocation.MissingSource
FAILED tests/optim/test_m2_first_e1_attestation.py::test_public_one_paid_first_only_and_cross_study_import_and_repeat_refused | AssertionError [Q1]
FAILED tests/optim/test_m2_first_e1_attestation.py::test_ledger_inserted_after_preflight_is_rejected_under_its_lease | AssertionError [Q7]
FAILED tests/optim/test_m2_first_e1_attestation.py::test_unrelated_input_name_preserves_ordinary_run6_public_evaluation | AssertionError [Q1]
FAILED tests/optim/test_m2_first_e1_attestation.py::test_paid_comparison_uses_freshly_audited_readings | AssertionError [Q1]
FAILED tests/optim/test_m2_first_e1_attestation.py::test_ordinary_c0_writer_cannot_enter_during_paid_evaluation_or_terminal_accounting | AssertionError [Q1]
FAILED tests/optim/test_m2_first_e1_driver.py::test_first_e1_public_owner_pays_once_and_separate_terminal_can_only_read | sketch2sim.optim.m2_invocation.MissingSource
FAILED tests/optim/test_m2_first_e1_driver.py::test_stale_or_foreign_context_and_tampered_producer_do_not_reach_a_session | sketch2sim.optim.m2_invocation.MissingSource
FAILED tests/optim/test_m2_first_e1_driver.py::test_fixed_structure_refusal_keeps_no_paid_call | sketch2sim.optim.m2_invocation.MissingSource
FAILED tests/optim/test_m2_first_e1_driver.py::test_recovery_cap_evidence_identifies_the_observed_reset_event | sketch2sim.optim.m2_invocation.MissingSource
FAILED tests/optim/test_m2_first_e1_driver.py::test_session_must_be_the_registered_object_before_open_or_spend | sketch2sim.optim.m2_invocation.MissingSource
FAILED tests/optim/test_m2_first_e1_driver.py::test_similar_material_objects_cannot_replace_the_single_authorized_grant | sketch2sim.optim.m2_invocation.MissingSource
FAILED tests/optim/test_m2_first_e1_driver.py::test_measured_heater_duty_difference_preserves_the_negative_paid_row | sketch2sim.optim.m2_invocation.MissingSource
FAILED tests/optim/test_m2_run6_evidence.py::test_only_producer_base_and_registered_inputs_can_supply_the_study | sketch2sim.optim.m2_invocation.MissingSource
FAILED tests/optim/test_m2_run6_evidence.py::test_two_public_standin_purposes_preserve_d15_and_paid_accounting | AssertionError [Q8]
FAILED tests/optim/test_m2_run6_evidence.py::test_verified_host_declarations_do_not_import_historical_science_into_m2 | FileNotFoundError (WinError 3)
FAILED tests/optim/test_m2_run6_evidence.py::test_historical_verdict_is_independent_of_downstream_plan_compatibility | sketch2sim.optim.m2_invocation.MissingSource
FAILED tests/optim/test_m2_run6_evidence.py::test_exact_run6_planner_editions[old-catalogue-old-capex-first_e1] | sketch2sim.optim.m2_invocation.MissingSource
FAILED tests/optim/test_m2_run6_evidence.py::test_exact_run6_planner_editions[study-catalogue-study-capex-first_e1] | sketch2sim.optim.m2_invocation.MissingSource
FAILED tests/optim/test_m2_run6_evidence.py::test_changed_run6_planner_source_prevents_reconstruction[e1_wrong_source] | AssertionError [Q4]
FAILED tests/optim/test_m2_run6_evidence.py::test_a_later_unqualified_source_keeps_its_historical_verdict | AssertionError [Q4]
FAILED tests/optim/test_nominal_report.py::test_f1_to_f2_finished_report_with_measured_pairs[0] | FileNotFoundError (WinError 3; path length 484)
FAILED tests/optim/test_nominal_report.py::test_f1_to_f2_finished_report_with_measured_pairs[1] | FileNotFoundError (WinError 3; path length 484)
FAILED tests/optim/test_nominal_report.py::test_f1_to_f2_finished_report_with_measured_pairs[2] | FileNotFoundError (WinError 3; path length 484)
FAILED tests/optim/test_nominal_report.py::test_pre_phase_one_no_reference | FileNotFoundError (WinError 3; path length 484)
FAILED tests/optim/test_nominal_report.py::test_stale_f1_delivery_or_changed_ledger_cannot_replace_report | FileNotFoundError (WinError 3; path length 484)
FAILED tests/optim/test_nominal_report.py::test_report_only_finance_rerender_costs_no_solve_or_change_to_f1 | FileNotFoundError (WinError 3; path length 484)
FAILED tests/optim/test_nominal_report.py::test_foreign_cold_metrics_cannot_be_rendered_with_true_index | FileNotFoundError (WinError 3; path length 484)
FAILED tests/optim/test_nominal_report.py::test_w9_matrix_is_content_addressed_and_weight_rerender_preserves_it | FileNotFoundError (WinError 3; path length 484)
FAILED tests/optim/test_nominal_report.py::test_aggregate_only_historical_report_uses_f1_producing_identity | FileNotFoundError (WinError 3; path length 484)
FAILED tests/optim/test_nominal_report.py::test_reopened_terminal_with_no_new_rows_cannot_publish_a_finished_report | FileNotFoundError (WinError 3; path length 484)
FAILED tests/optim/test_nominal_report.py::test_external_candidate_attempt_and_selection_retrievable_from_published_receipt | FileNotFoundError (WinError 206; path length 251)
FAILED tests/optim/test_nominal_report.py::test_unknown_verified_emission_breakdown_remains_unknown_in_published_report | FileNotFoundError (WinError 3; path length 484)
FAILED tests/optim/test_nominal_report.py::test_unresolved_fronts_retain_the_actual_e3_pair_evidence[insufficient_calibration] | FileNotFoundError (WinError 3; path length 484)
FAILED tests/optim/test_nominal_report.py::test_unresolved_fronts_retain_the_actual_e3_pair_evidence[estimator_sensitive] | FileNotFoundError (WinError 3; path length 484)
FAILED tests/optim/test_nominal_report.py::test_unresolved_fronts_retain_the_actual_e3_pair_evidence[incomplete_evidence] | FileNotFoundError (WinError 3; path length 484)
FAILED tests/optim/test_nominal_report.py::test_report_status_distinguishes_an_old_intact_bundle_from_new_front_and_retry | FileNotFoundError (WinError 3; path length 484)
FAILED tests/optim/test_nominal_report.py::test_bound_prior_sources_survive_a_later_base_and_reject_unrelated_current_inputs | FileNotFoundError (WinError 3; path length 484)
FAILED tests/optim/test_nominal_report.py::test_direct_historical_source_bytes_require_independent_producing_pins | FileNotFoundError (WinError 3; path length 484)
FAILED tests/optim/test_nominal_report.py::test_rendered_native_conventions_from_a_real_f1_front_and_stored_w9_attempts[-2.5-True] | FileNotFoundError (WinError 3; path length 484)
FAILED tests/optim/test_nominal_report.py::test_rendered_native_conventions_from_a_real_f1_front_and_stored_w9_attempts[200.0-False] | FileNotFoundError (WinError 3; path length 484)
FAILED tests/optim/test_nominal_report.py::test_recheck_only_relevant_c0_claims_at_the_report_commit[producer_base_key] | FileNotFoundError (WinError 3; path length 484)
FAILED tests/optim/test_nominal_report.py::test_recheck_only_relevant_c0_claims_at_the_report_commit[selected_snapshot] | FileNotFoundError (WinError 3; path length 484)
FAILED tests/optim/test_nominal_report.py::test_recheck_only_relevant_c0_claims_at_the_report_commit[unrelated_invocation] | FileNotFoundError (WinError 3; path length 484)
FAILED tests/optim/test_nominal_report.py::test_c0_can_replace_its_manifest_while_f2_reads_the_open_generation | FileNotFoundError (WinError 3; path length 484)
FAILED tests/optim/test_nominal_report.py::test_archived_legacy_sources_remain_available_on_a_frozen_weight_only_presentation | FileNotFoundError (WinError 3; path length 484)
FAILED tests/optim/test_nominal_report.py::test_report_status_rechecks_original_case_with_intact_delivered_copies[replaced] | FileNotFoundError (WinError 3; path length 484)
FAILED tests/optim/test_nominal_report.py::test_report_status_rechecks_original_case_with_intact_delivered_copies[missing] | FileNotFoundError (WinError 3; path length 484)
FAILED tests/optim/test_nominal_report.py::test_report_status_rechecks_original_case_with_intact_delivered_copies[earlier_receipt] | FileNotFoundError (WinError 3; path length 484)
FAILED tests/optim/test_nominal_report.py::test_actual_report_names_weight_convention_and_arithmetic_coverage | FileNotFoundError (WinError 3; path length 484)
FAILED tests/optim/test_nominal_report.py::test_regular_report_lists_every_linear_only_subject_and_affected_objective | FileNotFoundError (WinError 3; path length 484)
FAILED tests/optim/test_nominal_report.py::test_cold_negative_slack_keeps_its_sign_and_units_at_zero_official_width | FileNotFoundError (WinError 3; path length 484)
FAILED tests/optim/test_nominal_report.py::test_report_and_basis_show_the_estimate_bound_to_the_stored_study | FileNotFoundError (WinError 3; path length 484)
FAILED tests/optim/test_nominal_report.py::test_reactor_shell_pair_survives_missing_plant_capex_and_no_front[representative] | FileNotFoundError (WinError 3; path length 498)
FAILED tests/optim/test_nominal_report.py::test_reactor_shell_pair_survives_missing_plant_capex_and_no_front[historical] | FileNotFoundError (WinError 3; path length 498)
FAILED tests/optim/test_nominal_report.py::test_reactor_shell_pair_survives_missing_plant_capex_and_no_front[gap_source] | FileNotFoundError (WinError 3; path length 498)
FAILED tests/optim/test_nominal_report.py::test_reactor_shell_pair_survives_missing_plant_capex_and_no_front[wrong_ratio] | FileNotFoundError (WinError 3; path length 498)
FAILED tests/optim/test_nominal_report.py::test_reactor_shell_pair_survives_missing_plant_capex_and_no_front[hydraulic_source] | FileNotFoundError (WinError 3; path length 498)
FAILED tests/optim/test_pareto_run.py::test_finish_and_repeat_stopped_e3[0] | FileNotFoundError (WinError 3; path length 494)
FAILED tests/optim/test_pareto_run.py::test_finish_and_repeat_stopped_e3[1] | FileNotFoundError (WinError 3; path length 494)
FAILED tests/optim/test_pareto_run.py::test_finish_and_repeat_stopped_e3[2] | FileNotFoundError (WinError 3; path length 494)
FAILED tests/optim/test_pareto_run.py::test_cli_reports_the_estimate_used_by_f2[None] | FileNotFoundError (WinError 3; path length 494)
FAILED tests/optim/test_pareto_run.py::test_cli_reports_the_estimate_used_by_f2[verified] | FileNotFoundError (WinError 3; path length 494)
FAILED tests/optim/test_pareto_run.py::test_cli_reports_the_estimate_used_by_f2[research] | FileNotFoundError (WinError 3; path length 494)
FAILED tests/optim/test_pareto_run.py::test_early_budget_and_reopened_search_are_distinct | FileNotFoundError (WinError 3; path length 494)
FAILED tests/optim/test_pareto_run.py::test_weight_only_cli_uses_named_c0_snapshot_for_legacy_record | FileNotFoundError (WinError 3; path length 494)
FAILED tests/optim/test_pareto_run.py::test_missing_f2_source_retains_verified_f1_and_retries | FileNotFoundError (WinError 3; path length 494)
FAILED tests/optim/test_pareto_run.py::test_reads_d12_edits_from_the_producing_base_only | FileNotFoundError (WinError 3; path length 494)
FAILED tests/optim/test_pareto_run.py::test_interrupted_f2_report_can_be_retried_from_the_same_costed_ledger | FileNotFoundError (WinError 3; path length 494)
FAILED tests/optim/test_pareto_run.py::test_concurrent_c0_registration_and_paid_completion_survive | FileNotFoundError (WinError 3; path length 494)
FAILED tests/optim/test_pareto_run.py::test_newer_root_basis_cannot_replace_historical_case[True-True] | FileNotFoundError (WinError 3; path length 494)
FAILED tests/optim/test_pareto_run.py::test_interrupted_weight_rerender_identifies_old_report_and_realigns | FileNotFoundError (WinError 3; path length 494)
FAILED tests/optim/test_pareto_run.py::test_first_historical_report_uses_checked_m2_source_paths | FileNotFoundError (WinError 3; path length 494)
FAILED tests/optim/test_pareto_run.py::test_old_report_keeps_its_front_identity_when_source_archive_is_unavailable | FileNotFoundError (WinError 3; path length 494)
FAILED tests/optim/test_pareto_run.py::test_d12_stage_count_uses_the_declared_typed_column_member | FileNotFoundError (WinError 3; path length 494)
FAILED tests/optim/test_run_search.py::test_a_flat_plain_base_end_to_end_through_f1_and_f2[True] | AssertionError [Q9]
FAILED tests/optim/test_run_search.py::test_a_bench_run_through_the_bench_module_keeps_one_label_to_f2 | AssertionError [Q10] | new
FAILED tests/optim/test_scenario_evidence.py::test_receipt_pins_matrix_and_reloads_without_new_assessment | FileNotFoundError (WinError 3; path length 544)
FAILED tests/optim/test_scenario_evidence.py::test_distinct_source_and_target_receipt_survives_replacement | FileNotFoundError (WinError 3; path length 564)
FAILED tests/optim/test_scenario_evidence.py::test_all_three_tolerances_change_observed_feasibility_and_report_choices | FileNotFoundError (WinError 3; path length 562)
FAILED tests/optim/test_scenario_evidence.py::test_previous_native_receipt_is_retrievable_without_inheriting_old_acceptance | FileNotFoundError (WinError 3; path length 564)
FAILED tests/optim/test_scenario_evidence.py::test_qualified_study_keeps_its_original_bytes_through_portable_w9_receipt | FileNotFoundError (WinError 3; path length 568)
FAILED tests/optim/test_scenario_evidence.py::test_genuine_lost_cold_save_reports_only_its_ledger_subtotal_through_f2 | FileNotFoundError (WinError 3; path length 516)
FAILED tests/optim/test_scenario_evidence.py::test_received_legacy_time_binds_original_pre_run_code_and_ledger[567b0d5feb8dc8adca0cbb40ed920888e5f6ad1a663f281afb2d5a375b7ae637-0.4-e1_candidate-True] | FileNotFoundError (Errno 2; path length 261)
FAILED tests/optim/test_scenario_evidence.py::test_received_legacy_time_binds_original_pre_run_code_and_ledger[d9b81af864a84f755e9ea381429b651daef2faf0b21241f0310b3c1b2eb75cf9-0.4-e1_candidate-True] | FileNotFoundError (Errno 2; path length 261)
FAILED tests/optim/test_scenario_run.py::test_recost_from_reported_case_then_reuse_without_another_calculation | FileNotFoundError (WinError 3; path length 265)
FAILED tests/optim/test_scenario_run.py::test_unfunded_e2_is_deferred_without_new_attempt_or_solve[absent] | FileNotFoundError (WinError 3; path length 265)
FAILED tests/optim/test_scenario_run.py::test_unfunded_e2_is_deferred_without_new_attempt_or_solve[reserved] | FileNotFoundError (WinError 3; path length 265)
FAILED tests/optim/test_scenario_run.py::test_unfunded_e2_is_deferred_without_new_attempt_or_solve[wrong_readiness] | FileNotFoundError (WinError 3; path length 265)
FAILED tests/optim/test_scenario_run.py::test_unfunded_e2_is_deferred_without_new_attempt_or_solve[stop] | FileNotFoundError (WinError 3; path length 265)
FAILED tests/optim/test_scenario_run.py::test_altered_or_wrong_case_packet_cannot_supply_a_stage_result | FileNotFoundError (WinError 3; path length 496)
FAILED tests/optim/test_scenario_run.py::test_normal_native_import_and_persistent_consumer_without_a_native_allowance | FileNotFoundError (WinError 3; path length 265)
FAILED tests/optim/test_scenario_run.py::test_conflicting_attempt_and_foreign_or_unknown_request_preserve_history | FileNotFoundError (WinError 3; path length 265)
FAILED tests/optim/test_scenario_run.py::test_all_missing_stage_data_are_visible_and_changed_generation_refuses | FileNotFoundError (WinError 3; path length 496)
FAILED tests/optim/test_scenario_run.py::test_old_front_refuses_a_newly_installed_presentation | FileNotFoundError (WinError 3; path length 265)
FAILED tests/optim/test_scenario_run.py::test_recover_interrupted_import_and_keep_first_observation | AssertionError [Q11]
FAILED tests/optim/test_scenario_run.py::test_elapsed_work_can_spend_the_reserved_interval_before_recost | FileNotFoundError (WinError 3; path length 265)
FAILED tests/optim/test_scenario_run.py::test_subject_from_other_case_and_substituted_economics_are_not_reused | FileNotFoundError (WinError 3; path length 265)
FAILED tests/optim/test_scenario_run.py::test_time_release_covers_all_unassessed_tied_candidates | FileNotFoundError (WinError 3; path length 265)
FAILED tests/optim/test_scenario_run.py::test_busy_source_and_replaced_relevant_register_cannot_publish | FileNotFoundError (WinError 3; path length 265)
FAILED tests/optim/test_scenario_run.py::test_empty_verified_cohort_costs_nothing | FileNotFoundError (WinError 3; path length 496)
FAILED tests/optim/test_scenario_run.py::test_an_authenticated_read_of_the_wrong_stage_count_cannot_be_admitted | FileNotFoundError (WinError 3; path length 265)
FAILED tests/optim/test_scenario_run.py::test_matching_numerics_cannot_admit_a_substituted_first_economic_plan | FileNotFoundError (WinError 3; path length 265)
FAILED tests/optim/test_scenario_run.py::test_scoped_e2_reuse_needs_no_design_basis_or_second_assessment | FileNotFoundError (WinError 3; path length 265)
FAILED tests/optim/test_scenario_run.py::test_unproved_historical_register_keeps_a_missing_source_record | FileNotFoundError (WinError 3; path length 496)
FAILED tests/optim/test_scenario_run.py::test_native_packet_cannot_become_two_measurements_and_distinct_run_is_retained | FileNotFoundError (WinError 3; path length 265)
FAILED tests/optim/test_scenario_run.py::test_interrupted_e2_has_item_time_and_only_unfinished_cost_on_retry | AssertionError [Q12]
FAILED tests/optim/test_scenario_run.py::test_pinned_packet_restoration_and_private_snapshot_survive_external_disappearance | FileNotFoundError (WinError 3; path length 265)
FAILED tests/optim/test_scenario_run.py::test_last_physical_recheck_preserves_sealed_attempt_after_replacement | FileNotFoundError (WinError 3; path length 265)
FAILED tests/optim/test_scenario_run.py::test_sealed_e2_with_interrupted_timing_keeps_its_charge_and_unknown_duration | AssertionError [Q13]
FAILED tests/optim/test_scenario_run.py::test_overlapping_native_import_retries_one_measured_source | AssertionError [Q14]
FAILED tests/optim/test_scenario_run.py::test_f2_and_offline_reuse_keep_an_unproven_old_e2_attempt_unassessed | FileNotFoundError (WinError 206; path length 251)
FAILED tests/optim/test_scenario_run.py::test_real_observer_through_phase_one_f1_native_inventory_w9_and_f2 | FileNotFoundError (WinError 3; path length 516)
FAILED tests/optim/test_scenario_run.py::test_dispatcher_reconstructs_full_study_binding_from_signed_tray_control | FileNotFoundError (WinError 3; path length 275)
FAILED tests/optim/test_scenario_run.py::test_full_study_register_dispatches_only_the_free_condenser_comparison | FileNotFoundError (WinError 3; path length 496)
FAILED tests/optim/test_spec_loop_named_stops.py::test_a_skip_in_the_forks_build_is_the_named_stop_fork_skipped | AssertionError [Q15] | new
FAILED tests/optim/test_spec_loop_named_stops.py::test_without_skips_d0_arguments_go_on_as_before | AssertionError [Q16] | new
FAILED tests/optim/test_spec_loop_named_stops.py::test_fork_skipped_comes_before_every_later_check[unsupported_unit] | AssertionError [Q17] | new
FAILED tests/optim/test_spec_loop_named_stops.py::test_fork_skipped_comes_before_every_later_check[too_many_columns] | AssertionError [Q18] | new
FAILED tests/optim/test_spec_loop_named_stops.py::test_fork_skipped_comes_before_every_later_check[energy_units_differ] | AssertionError [Q19] | new
FAILED tests/optim/test_spec_loop_named_stops.py::test_fork_skipped_comes_before_every_later_check[two_column_feeds] | AssertionError [Q20] | new
FAILED tests/optim/test_spec_loop_named_stops.py::test_fork_skipped_comes_before_every_later_check[untraced_product] | AssertionError [Q21] | new
FAILED tests/optim/test_spec_loop_named_stops.py::test_a_return_the_fold_does_not_take_keeps_its_own_stop[a_heater_on_the_way] | AssertionError [Q22] | new
FAILED tests/optim/test_spec_loop_named_stops.py::test_a_return_the_fold_does_not_take_keeps_its_own_stop[a_skip_of_the_returned_stream] | AssertionError [Q5] | new
FAILED tests/optim/test_spec_loop_named_stops.py::test_a_return_the_fold_does_not_take_keeps_its_own_stop[no_fold_without_step_7_and_step_9] | AssertionError [Q5] | new
FAILED tests/optim/test_spec_loop_named_stops.py::test_stage_d0_stops_fork_skipped_before_the_fold_folder_and_hysys | AssertionError [Q6] | new
FAILED tests/optim/test_spec_loop_named_stops.py::test_a_unit_without_a_template_is_the_named_stop_no_template | AssertionError [Q2] | new
FAILED tests/optim/test_spec_loop_named_stops.py::test_long_order_then_reaction_part_then_no_template | AssertionError [Q23] | new
FAILED tests/optim/test_spec_loop_named_stops.py::test_a_record_whose_units_all_have_templates_passes[expandop] | AssertionError [Q2] | new
FAILED tests/optim/test_spec_loop_named_stops.py::test_a_record_whose_units_all_have_templates_passes[heatexop] | AssertionError [Q2] | new
FAILED tests/optim/test_spec_loop_named_stops.py::test_a_record_whose_units_all_have_templates_passes[feed] | AssertionError [Q2] | new
FAILED tests/optim/test_spec_loop_named_stops.py::test_stage_loop_stops_no_template_before_hysys | AssertionError [Q6] | new
ERROR tests/optim/test_capex_gap_reporting.py::test_w9_and_first_f2_refuse_c0_reassignment_after_a_proven_scope[same-bytes-another-path] | FileNotFoundError (WinError 3; path length 265)
ERROR tests/optim/test_capex_gap_reporting.py::test_w9_and_first_f2_refuse_c0_reassignment_after_a_proven_scope[different-bytes-and-path] | FileNotFoundError (WinError 3; path length 265)
ERROR tests/optim/test_capex_gap_reporting.py::test_first_f2_and_w9_read_relocated_w9_register_under_its_original_identity[all] | FileNotFoundError (WinError 3; path length 265)
ERROR tests/optim/test_capex_gap_reporting.py::test_first_f2_and_w9_read_relocated_w9_register_under_its_original_identity[digest] | FileNotFoundError (WinError 3; path length 265)
ERROR tests/optim/test_capex_gap_reporting.py::test_first_f2_and_w9_read_relocated_w9_register_under_its_original_identity[neither] | FileNotFoundError (WinError 3; path length 265)
ERROR tests/optim/test_capex_gap_reporting.py::test_unrelated_w9_scope_does_not_supply_register_evidence | FileNotFoundError (WinError 3; path length 265)
```

### 458b060 (with `-rfE --tb=line`): 9639 passed, 123 failed, 5 skipped, 6 errors

- Commit: 458b060f9aa2525c77c67952351dc68a36911f67, the head of `sprint/int-gen-1` at 23:16 UTC (the build of Wed 2 Dec, 22:07). It holds 02ebc53 (`git merge-base --is-ancestor`). It ran as amendment 22, 22.10, item 2, says: with `-rfE --tb=line` and no `--basetemp`. pytest used its default temp folder, `C:\Users\JSP\AppData\Local\Temp\pytest-of-JSP\pytest-66` as the messages show. `git status` of the run folder: detached at that commit and clean, before and after the run.
- C-R's marker `logs\notes_C\HYSYS_IN_USE_C-R.md`: absent at 23:16 UTC. No other Python process was running on machine C when the run started.
- `tools\bench\cs4_settings\optim_settings.xlsx`: it exists in the run folder, and git tracks it at this commit (checked at 23:16 UTC).
- Start: 2026-12-02 23:17:05 UTC. End: 2026-12-02 23:57:54 UTC. Both read from the clock by the command line.
- pytest's last line: `123 failed, 9639 passed, 5 skipped, 256 warnings, 6 errors in 2443.58s (0:40:43)`. Exit code 1. Tests counted: 9773, against 9731 in 02ebc53 run 2 (41 more passed, 1 more skipped). The flag `-rfE` does not list skipped tests, so the extra skipped test is not named here.
- Against the last result, 02ebc53 run 2 (the comparison of 22.10, item 2):
  - New failures: none. New errors: none. Gone: none.
  - All 129 (123 failed, 6 errors) are the same tests, with the same status and the same exception class, as in 02ebc53 run 2.
  - Three `AssertionError` texts differ from 02ebc53 run 2 only in parts that change from run to run: the temp folder's number (`pytest-65` there, `pytest-66` here), the address of an object (`<threading.Event at 0x...>`), and where pytest cuts a long text with `...`. These are the tests of Q6, Q8 and Q10.
- 22.7, item 8, waits for this: the run shows no new failure against 02ebc53 run 2.
- Where they are. All 129 are in `tests\optim`; none is in `tests\paper`. Per file they are the same as in 02ebc53 run 2:

| File | 02ebc53 run 2: failed | 02ebc53 run 2: errors | 458b060: failed | 458b060: errors |
|---|---|---|---|---|
| tests/optim/test_agents_basis.py | 1 |  | 1 |  |
| tests/optim/test_capex_gap_reporting.py | 5 | 6 | 5 | 6 |
| tests/optim/test_m2_deferred_run3.py | 3 |  | 3 |  |
| tests/optim/test_m2_first_e1_attempt3.py | 1 |  | 1 |  |
| tests/optim/test_m2_first_e1_attestation.py | 5 |  | 5 |  |
| tests/optim/test_m2_first_e1_driver.py | 7 |  | 7 |  |
| tests/optim/test_m2_run6_evidence.py | 8 |  | 8 |  |
| tests/optim/test_nominal_report.py | 37 |  | 37 |  |
| tests/optim/test_pareto_run.py | 17 |  | 17 |  |
| tests/optim/test_run_search.py | 1 |  | 1 |  |
| tests/optim/test_scenario_evidence.py | 8 |  | 8 |  |
| tests/optim/test_scenario_run.py | 30 |  | 30 |  |
| Total | 123 | 6 | 123 | 6 |

- The exception at the end: `FileNotFoundError` 100 (94 failed, 6 errors); `AssertionError` 16; `sketch2sim.optim.m2_invocation.MissingSource` 12; `AttributeError` 1. The `FileNotFoundError` codes:
  - WinError 3: 96 (the paths named are 265 to 568 characters long; one message names no path);
  - WinError 206: 2 (251 characters);
  - Errno 2: 2 (261 characters).

  These are the same codes and lengths as in 02ebc53 run 2.
- The `AssertionError` texts. They are numbered within this entry, in the same order and at the same places as in 02ebc53 run 2, cut at the first 200 characters and taken from the E lines of the final exception; `\n` stands for a line break.

```text
Q1 (4: 1 failed at tests\optim\test_m2_first_e1_attestation.py:451, 1 failed at tests\optim\test_m2_first_e1_attestation.py:610, 1 failed at tests\optim\test_m2_first_e1_attestation.py:633, 1 failed at tests\optim\test_m2_first_e1_attestation.py:696): AssertionError: first-e1: Run 6 historical acceptance is retained; unqualified M2 planning source: sketch2sim/optim/completion_exec.py
Q2 (3: 3 failed at tests\optim\test_m2_deferred_run3.py:231): AssertionError: Traceback (most recent call last):\n  File "C:\work\wt_c_suites_run\tests\optim\test_m2_deferred_run3.py", line 15, in <module>\n    import pytest\nModuleNotFoundError: No module named
Q3 (2: 1 failed at tests\optim\test_m2_run6_evidence.py:678, 1 failed at tests\optim\test_m2_run6_evidence.py:694): AssertionError: Regex pattern did not match.\nExpected regex: 'unqualified M2 planning source: sketch2sim/optim/spec_manifest.py'\nActual message: 'Run 6 historical acceptance is retained; unqualified
Q4 (1: 1 failed at tests\optim\test_m2_first_e1_attestation.py:549): AssertionError: assert 'fresh paid evaluation on an empty ledger' in 'first-e1: Run 6 historical acceptance is retained; unqualified M2 planning source: sketch2sim/optim/completion_exec.py\n'\n+  wher
Q5 (1: 1 failed at tests\optim\test_m2_run4_evidence.py:1061): AssertionError: assert 'D15 accepted-base identity' in 'first-e1: Run 6 historical acceptance is retained; unqualified M2 planning source: sketch2sim/optim/completion_exec.py\n'\n+  where 'first-e1: R
Q6 (1: 1 failed at tests\optim\test_run_search.py:631): AssertionError: ['protected C:\\Users\\JSP\\AppData\\Local\\Temp\\pytest-of-JSP\\pytest-66\\test_a_flat_plain_base_end_to_1\\protected...6db63187f0cb48134283e13a03ca1915c188759150cf193b987d4.json\'"},
Q7 (1: 1 failed at tests\optim\test_scenario_run.py:402): AssertionError: Regex pattern did not match.\nExpected regex: 'fixture interruption'\nActual message: "[WinError 3] 系统找不到指定的路径。: 'C:\\\\Users\\\\JSP\\\\AppData\\\\Local\\\\Temp\\\\pytest-of-JSP\\\\pyt
Q8 (1: 1 failed at tests\optim\test_scenario_run.py:724): AssertionError: Regex pattern did not match.\nExpected regex: 'did not return'\nActual message: "[WinError 3] 系统找不到指定的路径。: 'C:\\\\Users\\\\JSP\\\\AppData\\\\Local\\\\Temp\\\\pytest-of-JSP\\\\pytest-66
Q9 (1: 1 failed at tests\optim\test_scenario_run.py:829): AssertionError: Regex pattern did not match.\nExpected regex: 'completion time'\nActual message: "[WinError 3] 系统找不到指定的路径。: 'C:\\\\Users\\\\JSP\\\\AppData\\\\Local\\\\Temp\\\\pytest-of-JSP\\\\pytest-6
Q10 (1: 1 failed at tests\optim\test_scenario_run.py:867): assert False\n+  where False = wait(timeout=15)\n+    where wait = <threading.Event at 0x147fb8b15b0: unset>.wait
```

- Every failed test and every error, by its full name, with its exception and the quote of an `AssertionError`. None is marked "new": every one of them also failed or erred in 02ebc53 run 2.

```text
FAILED tests/optim/test_agents_basis.py::test_until_the_fold_is_built_each_return_found_stops_by_d0s_name | AttributeError
FAILED tests/optim/test_capex_gap_reporting.py::test_f2_and_w9_identify_the_same_search_register_and_replay_it | FileNotFoundError (WinError 3; path length 484)
FAILED tests/optim/test_capex_gap_reporting.py::test_later_gap_in_an_unpinned_run_root_cannot_establish_search_evidence | FileNotFoundError (WinError 3; path length 516)
FAILED tests/optim/test_capex_gap_reporting.py::test_legacy_no_gap_still_reports_and_refuses_a_later_addition | FileNotFoundError (WinError 3; path length 484)
FAILED tests/optim/test_capex_gap_reporting.py::test_legacy_w9_replays_a_sealed_assessment_after_a_later_gap | FileNotFoundError (WinError 3; path length 265)
FAILED tests/optim/test_capex_gap_reporting.py::test_a_gap_present_at_the_original_search_survives_w9_only_recovery | FileNotFoundError (WinError 3; path length 265)
FAILED tests/optim/test_m2_deferred_run3.py::test_fresh_process_import_boundary[first-e1] | AssertionError [Q2]
FAILED tests/optim/test_m2_deferred_run3.py::test_fresh_process_import_boundary[verify-first] | AssertionError [Q2]
FAILED tests/optim/test_m2_deferred_run3.py::test_fresh_process_import_boundary[producer-first] | AssertionError [Q2]
FAILED tests/optim/test_m2_first_e1_attempt3.py::test_third_science_and_m2_spend_the_same_c0_point_only_once | sketch2sim.optim.m2_invocation.MissingSource
FAILED tests/optim/test_m2_first_e1_attestation.py::test_public_one_paid_first_only_and_cross_study_import_and_repeat_refused | AssertionError [Q1]
FAILED tests/optim/test_m2_first_e1_attestation.py::test_ledger_inserted_after_preflight_is_rejected_under_its_lease | AssertionError [Q4]
FAILED tests/optim/test_m2_first_e1_attestation.py::test_unrelated_input_name_preserves_ordinary_run6_public_evaluation | AssertionError [Q1]
FAILED tests/optim/test_m2_first_e1_attestation.py::test_paid_comparison_uses_freshly_audited_readings | AssertionError [Q1]
FAILED tests/optim/test_m2_first_e1_attestation.py::test_ordinary_c0_writer_cannot_enter_during_paid_evaluation_or_terminal_accounting | AssertionError [Q1]
FAILED tests/optim/test_m2_first_e1_driver.py::test_first_e1_public_owner_pays_once_and_separate_terminal_can_only_read | sketch2sim.optim.m2_invocation.MissingSource
FAILED tests/optim/test_m2_first_e1_driver.py::test_stale_or_foreign_context_and_tampered_producer_do_not_reach_a_session | sketch2sim.optim.m2_invocation.MissingSource
FAILED tests/optim/test_m2_first_e1_driver.py::test_fixed_structure_refusal_keeps_no_paid_call | sketch2sim.optim.m2_invocation.MissingSource
FAILED tests/optim/test_m2_first_e1_driver.py::test_recovery_cap_evidence_identifies_the_observed_reset_event | sketch2sim.optim.m2_invocation.MissingSource
FAILED tests/optim/test_m2_first_e1_driver.py::test_session_must_be_the_registered_object_before_open_or_spend | sketch2sim.optim.m2_invocation.MissingSource
FAILED tests/optim/test_m2_first_e1_driver.py::test_similar_material_objects_cannot_replace_the_single_authorized_grant | sketch2sim.optim.m2_invocation.MissingSource
FAILED tests/optim/test_m2_first_e1_driver.py::test_measured_heater_duty_difference_preserves_the_negative_paid_row | sketch2sim.optim.m2_invocation.MissingSource
FAILED tests/optim/test_m2_run6_evidence.py::test_only_producer_base_and_registered_inputs_can_supply_the_study | sketch2sim.optim.m2_invocation.MissingSource
FAILED tests/optim/test_m2_run6_evidence.py::test_two_public_standin_purposes_preserve_d15_and_paid_accounting | AssertionError [Q5]
FAILED tests/optim/test_m2_run6_evidence.py::test_verified_host_declarations_do_not_import_historical_science_into_m2 | FileNotFoundError (WinError 3)
FAILED tests/optim/test_m2_run6_evidence.py::test_historical_verdict_is_independent_of_downstream_plan_compatibility | sketch2sim.optim.m2_invocation.MissingSource
FAILED tests/optim/test_m2_run6_evidence.py::test_exact_run6_planner_editions[old-catalogue-old-capex-first_e1] | sketch2sim.optim.m2_invocation.MissingSource
FAILED tests/optim/test_m2_run6_evidence.py::test_exact_run6_planner_editions[study-catalogue-study-capex-first_e1] | sketch2sim.optim.m2_invocation.MissingSource
FAILED tests/optim/test_m2_run6_evidence.py::test_changed_run6_planner_source_prevents_reconstruction[e1_wrong_source] | AssertionError [Q3]
FAILED tests/optim/test_m2_run6_evidence.py::test_a_later_unqualified_source_keeps_its_historical_verdict | AssertionError [Q3]
FAILED tests/optim/test_nominal_report.py::test_f1_to_f2_finished_report_with_measured_pairs[0] | FileNotFoundError (WinError 3; path length 484)
FAILED tests/optim/test_nominal_report.py::test_f1_to_f2_finished_report_with_measured_pairs[1] | FileNotFoundError (WinError 3; path length 484)
FAILED tests/optim/test_nominal_report.py::test_f1_to_f2_finished_report_with_measured_pairs[2] | FileNotFoundError (WinError 3; path length 484)
FAILED tests/optim/test_nominal_report.py::test_pre_phase_one_no_reference | FileNotFoundError (WinError 3; path length 484)
FAILED tests/optim/test_nominal_report.py::test_stale_f1_delivery_or_changed_ledger_cannot_replace_report | FileNotFoundError (WinError 3; path length 484)
FAILED tests/optim/test_nominal_report.py::test_report_only_finance_rerender_costs_no_solve_or_change_to_f1 | FileNotFoundError (WinError 3; path length 484)
FAILED tests/optim/test_nominal_report.py::test_foreign_cold_metrics_cannot_be_rendered_with_true_index | FileNotFoundError (WinError 3; path length 484)
FAILED tests/optim/test_nominal_report.py::test_w9_matrix_is_content_addressed_and_weight_rerender_preserves_it | FileNotFoundError (WinError 3; path length 484)
FAILED tests/optim/test_nominal_report.py::test_aggregate_only_historical_report_uses_f1_producing_identity | FileNotFoundError (WinError 3; path length 484)
FAILED tests/optim/test_nominal_report.py::test_reopened_terminal_with_no_new_rows_cannot_publish_a_finished_report | FileNotFoundError (WinError 3; path length 484)
FAILED tests/optim/test_nominal_report.py::test_external_candidate_attempt_and_selection_retrievable_from_published_receipt | FileNotFoundError (WinError 206; path length 251)
FAILED tests/optim/test_nominal_report.py::test_unknown_verified_emission_breakdown_remains_unknown_in_published_report | FileNotFoundError (WinError 3; path length 484)
FAILED tests/optim/test_nominal_report.py::test_unresolved_fronts_retain_the_actual_e3_pair_evidence[insufficient_calibration] | FileNotFoundError (WinError 3; path length 484)
FAILED tests/optim/test_nominal_report.py::test_unresolved_fronts_retain_the_actual_e3_pair_evidence[estimator_sensitive] | FileNotFoundError (WinError 3; path length 484)
FAILED tests/optim/test_nominal_report.py::test_unresolved_fronts_retain_the_actual_e3_pair_evidence[incomplete_evidence] | FileNotFoundError (WinError 3; path length 484)
FAILED tests/optim/test_nominal_report.py::test_report_status_distinguishes_an_old_intact_bundle_from_new_front_and_retry | FileNotFoundError (WinError 3; path length 484)
FAILED tests/optim/test_nominal_report.py::test_bound_prior_sources_survive_a_later_base_and_reject_unrelated_current_inputs | FileNotFoundError (WinError 3; path length 484)
FAILED tests/optim/test_nominal_report.py::test_direct_historical_source_bytes_require_independent_producing_pins | FileNotFoundError (WinError 3; path length 484)
FAILED tests/optim/test_nominal_report.py::test_rendered_native_conventions_from_a_real_f1_front_and_stored_w9_attempts[-2.5-True] | FileNotFoundError (WinError 3; path length 484)
FAILED tests/optim/test_nominal_report.py::test_rendered_native_conventions_from_a_real_f1_front_and_stored_w9_attempts[200.0-False] | FileNotFoundError (WinError 3; path length 484)
FAILED tests/optim/test_nominal_report.py::test_recheck_only_relevant_c0_claims_at_the_report_commit[producer_base_key] | FileNotFoundError (WinError 3; path length 484)
FAILED tests/optim/test_nominal_report.py::test_recheck_only_relevant_c0_claims_at_the_report_commit[selected_snapshot] | FileNotFoundError (WinError 3; path length 484)
FAILED tests/optim/test_nominal_report.py::test_recheck_only_relevant_c0_claims_at_the_report_commit[unrelated_invocation] | FileNotFoundError (WinError 3; path length 484)
FAILED tests/optim/test_nominal_report.py::test_c0_can_replace_its_manifest_while_f2_reads_the_open_generation | FileNotFoundError (WinError 3; path length 484)
FAILED tests/optim/test_nominal_report.py::test_archived_legacy_sources_remain_available_on_a_frozen_weight_only_presentation | FileNotFoundError (WinError 3; path length 484)
FAILED tests/optim/test_nominal_report.py::test_report_status_rechecks_original_case_with_intact_delivered_copies[replaced] | FileNotFoundError (WinError 3; path length 484)
FAILED tests/optim/test_nominal_report.py::test_report_status_rechecks_original_case_with_intact_delivered_copies[missing] | FileNotFoundError (WinError 3; path length 484)
FAILED tests/optim/test_nominal_report.py::test_report_status_rechecks_original_case_with_intact_delivered_copies[earlier_receipt] | FileNotFoundError (WinError 3; path length 484)
FAILED tests/optim/test_nominal_report.py::test_actual_report_names_weight_convention_and_arithmetic_coverage | FileNotFoundError (WinError 3; path length 484)
FAILED tests/optim/test_nominal_report.py::test_regular_report_lists_every_linear_only_subject_and_affected_objective | FileNotFoundError (WinError 3; path length 484)
FAILED tests/optim/test_nominal_report.py::test_cold_negative_slack_keeps_its_sign_and_units_at_zero_official_width | FileNotFoundError (WinError 3; path length 484)
FAILED tests/optim/test_nominal_report.py::test_report_and_basis_show_the_estimate_bound_to_the_stored_study | FileNotFoundError (WinError 3; path length 484)
FAILED tests/optim/test_nominal_report.py::test_reactor_shell_pair_survives_missing_plant_capex_and_no_front[representative] | FileNotFoundError (WinError 3; path length 498)
FAILED tests/optim/test_nominal_report.py::test_reactor_shell_pair_survives_missing_plant_capex_and_no_front[historical] | FileNotFoundError (WinError 3; path length 498)
FAILED tests/optim/test_nominal_report.py::test_reactor_shell_pair_survives_missing_plant_capex_and_no_front[gap_source] | FileNotFoundError (WinError 3; path length 498)
FAILED tests/optim/test_nominal_report.py::test_reactor_shell_pair_survives_missing_plant_capex_and_no_front[wrong_ratio] | FileNotFoundError (WinError 3; path length 498)
FAILED tests/optim/test_nominal_report.py::test_reactor_shell_pair_survives_missing_plant_capex_and_no_front[hydraulic_source] | FileNotFoundError (WinError 3; path length 498)
FAILED tests/optim/test_pareto_run.py::test_finish_and_repeat_stopped_e3[0] | FileNotFoundError (WinError 3; path length 494)
FAILED tests/optim/test_pareto_run.py::test_finish_and_repeat_stopped_e3[1] | FileNotFoundError (WinError 3; path length 494)
FAILED tests/optim/test_pareto_run.py::test_finish_and_repeat_stopped_e3[2] | FileNotFoundError (WinError 3; path length 494)
FAILED tests/optim/test_pareto_run.py::test_cli_reports_the_estimate_used_by_f2[None] | FileNotFoundError (WinError 3; path length 494)
FAILED tests/optim/test_pareto_run.py::test_cli_reports_the_estimate_used_by_f2[verified] | FileNotFoundError (WinError 3; path length 494)
FAILED tests/optim/test_pareto_run.py::test_cli_reports_the_estimate_used_by_f2[research] | FileNotFoundError (WinError 3; path length 494)
FAILED tests/optim/test_pareto_run.py::test_early_budget_and_reopened_search_are_distinct | FileNotFoundError (WinError 3; path length 494)
FAILED tests/optim/test_pareto_run.py::test_weight_only_cli_uses_named_c0_snapshot_for_legacy_record | FileNotFoundError (WinError 3; path length 494)
FAILED tests/optim/test_pareto_run.py::test_missing_f2_source_retains_verified_f1_and_retries | FileNotFoundError (WinError 3; path length 494)
FAILED tests/optim/test_pareto_run.py::test_reads_d12_edits_from_the_producing_base_only | FileNotFoundError (WinError 3; path length 494)
FAILED tests/optim/test_pareto_run.py::test_interrupted_f2_report_can_be_retried_from_the_same_costed_ledger | FileNotFoundError (WinError 3; path length 494)
FAILED tests/optim/test_pareto_run.py::test_concurrent_c0_registration_and_paid_completion_survive | FileNotFoundError (WinError 3; path length 494)
FAILED tests/optim/test_pareto_run.py::test_newer_root_basis_cannot_replace_historical_case[True-True] | FileNotFoundError (WinError 3; path length 494)
FAILED tests/optim/test_pareto_run.py::test_interrupted_weight_rerender_identifies_old_report_and_realigns | FileNotFoundError (WinError 3; path length 494)
FAILED tests/optim/test_pareto_run.py::test_first_historical_report_uses_checked_m2_source_paths | FileNotFoundError (WinError 3; path length 494)
FAILED tests/optim/test_pareto_run.py::test_old_report_keeps_its_front_identity_when_source_archive_is_unavailable | FileNotFoundError (WinError 3; path length 494)
FAILED tests/optim/test_pareto_run.py::test_d12_stage_count_uses_the_declared_typed_column_member | FileNotFoundError (WinError 3; path length 494)
FAILED tests/optim/test_run_search.py::test_a_flat_plain_base_end_to_end_through_f1_and_f2[True] | AssertionError [Q6]
FAILED tests/optim/test_scenario_evidence.py::test_receipt_pins_matrix_and_reloads_without_new_assessment | FileNotFoundError (WinError 3; path length 544)
FAILED tests/optim/test_scenario_evidence.py::test_distinct_source_and_target_receipt_survives_replacement | FileNotFoundError (WinError 3; path length 564)
FAILED tests/optim/test_scenario_evidence.py::test_all_three_tolerances_change_observed_feasibility_and_report_choices | FileNotFoundError (WinError 3; path length 562)
FAILED tests/optim/test_scenario_evidence.py::test_previous_native_receipt_is_retrievable_without_inheriting_old_acceptance | FileNotFoundError (WinError 3; path length 564)
FAILED tests/optim/test_scenario_evidence.py::test_qualified_study_keeps_its_original_bytes_through_portable_w9_receipt | FileNotFoundError (WinError 3; path length 568)
FAILED tests/optim/test_scenario_evidence.py::test_genuine_lost_cold_save_reports_only_its_ledger_subtotal_through_f2 | FileNotFoundError (WinError 3; path length 516)
FAILED tests/optim/test_scenario_evidence.py::test_received_legacy_time_binds_original_pre_run_code_and_ledger[567b0d5feb8dc8adca0cbb40ed920888e5f6ad1a663f281afb2d5a375b7ae637-0.4-e1_candidate-True] | FileNotFoundError (Errno 2; path length 261)
FAILED tests/optim/test_scenario_evidence.py::test_received_legacy_time_binds_original_pre_run_code_and_ledger[d9b81af864a84f755e9ea381429b651daef2faf0b21241f0310b3c1b2eb75cf9-0.4-e1_candidate-True] | FileNotFoundError (Errno 2; path length 261)
FAILED tests/optim/test_scenario_run.py::test_recost_from_reported_case_then_reuse_without_another_calculation | FileNotFoundError (WinError 3; path length 265)
FAILED tests/optim/test_scenario_run.py::test_unfunded_e2_is_deferred_without_new_attempt_or_solve[absent] | FileNotFoundError (WinError 3; path length 265)
FAILED tests/optim/test_scenario_run.py::test_unfunded_e2_is_deferred_without_new_attempt_or_solve[reserved] | FileNotFoundError (WinError 3; path length 265)
FAILED tests/optim/test_scenario_run.py::test_unfunded_e2_is_deferred_without_new_attempt_or_solve[wrong_readiness] | FileNotFoundError (WinError 3; path length 265)
FAILED tests/optim/test_scenario_run.py::test_unfunded_e2_is_deferred_without_new_attempt_or_solve[stop] | FileNotFoundError (WinError 3; path length 265)
FAILED tests/optim/test_scenario_run.py::test_altered_or_wrong_case_packet_cannot_supply_a_stage_result | FileNotFoundError (WinError 3; path length 496)
FAILED tests/optim/test_scenario_run.py::test_normal_native_import_and_persistent_consumer_without_a_native_allowance | FileNotFoundError (WinError 3; path length 265)
FAILED tests/optim/test_scenario_run.py::test_conflicting_attempt_and_foreign_or_unknown_request_preserve_history | FileNotFoundError (WinError 3; path length 265)
FAILED tests/optim/test_scenario_run.py::test_all_missing_stage_data_are_visible_and_changed_generation_refuses | FileNotFoundError (WinError 3; path length 496)
FAILED tests/optim/test_scenario_run.py::test_old_front_refuses_a_newly_installed_presentation | FileNotFoundError (WinError 3; path length 265)
FAILED tests/optim/test_scenario_run.py::test_recover_interrupted_import_and_keep_first_observation | AssertionError [Q7]
FAILED tests/optim/test_scenario_run.py::test_elapsed_work_can_spend_the_reserved_interval_before_recost | FileNotFoundError (WinError 3; path length 265)
FAILED tests/optim/test_scenario_run.py::test_subject_from_other_case_and_substituted_economics_are_not_reused | FileNotFoundError (WinError 3; path length 265)
FAILED tests/optim/test_scenario_run.py::test_time_release_covers_all_unassessed_tied_candidates | FileNotFoundError (WinError 3; path length 265)
FAILED tests/optim/test_scenario_run.py::test_busy_source_and_replaced_relevant_register_cannot_publish | FileNotFoundError (WinError 3; path length 265)
FAILED tests/optim/test_scenario_run.py::test_empty_verified_cohort_costs_nothing | FileNotFoundError (WinError 3; path length 496)
FAILED tests/optim/test_scenario_run.py::test_an_authenticated_read_of_the_wrong_stage_count_cannot_be_admitted | FileNotFoundError (WinError 3; path length 265)
FAILED tests/optim/test_scenario_run.py::test_matching_numerics_cannot_admit_a_substituted_first_economic_plan | FileNotFoundError (WinError 3; path length 265)
FAILED tests/optim/test_scenario_run.py::test_scoped_e2_reuse_needs_no_design_basis_or_second_assessment | FileNotFoundError (WinError 3; path length 265)
FAILED tests/optim/test_scenario_run.py::test_unproved_historical_register_keeps_a_missing_source_record | FileNotFoundError (WinError 3; path length 496)
FAILED tests/optim/test_scenario_run.py::test_native_packet_cannot_become_two_measurements_and_distinct_run_is_retained | FileNotFoundError (WinError 3; path length 265)
FAILED tests/optim/test_scenario_run.py::test_interrupted_e2_has_item_time_and_only_unfinished_cost_on_retry | AssertionError [Q8]
FAILED tests/optim/test_scenario_run.py::test_pinned_packet_restoration_and_private_snapshot_survive_external_disappearance | FileNotFoundError (WinError 3; path length 265)
FAILED tests/optim/test_scenario_run.py::test_last_physical_recheck_preserves_sealed_attempt_after_replacement | FileNotFoundError (WinError 3; path length 265)
FAILED tests/optim/test_scenario_run.py::test_sealed_e2_with_interrupted_timing_keeps_its_charge_and_unknown_duration | AssertionError [Q9]
FAILED tests/optim/test_scenario_run.py::test_overlapping_native_import_retries_one_measured_source | AssertionError [Q10]
FAILED tests/optim/test_scenario_run.py::test_f2_and_offline_reuse_keep_an_unproven_old_e2_attempt_unassessed | FileNotFoundError (WinError 206; path length 251)
FAILED tests/optim/test_scenario_run.py::test_real_observer_through_phase_one_f1_native_inventory_w9_and_f2 | FileNotFoundError (WinError 3; path length 516)
FAILED tests/optim/test_scenario_run.py::test_dispatcher_reconstructs_full_study_binding_from_signed_tray_control | FileNotFoundError (WinError 3; path length 275)
FAILED tests/optim/test_scenario_run.py::test_full_study_register_dispatches_only_the_free_condenser_comparison | FileNotFoundError (WinError 3; path length 496)
ERROR tests/optim/test_capex_gap_reporting.py::test_w9_and_first_f2_refuse_c0_reassignment_after_a_proven_scope[same-bytes-another-path] | FileNotFoundError (WinError 3; path length 265)
ERROR tests/optim/test_capex_gap_reporting.py::test_w9_and_first_f2_refuse_c0_reassignment_after_a_proven_scope[different-bytes-and-path] | FileNotFoundError (WinError 3; path length 265)
ERROR tests/optim/test_capex_gap_reporting.py::test_first_f2_and_w9_read_relocated_w9_register_under_its_original_identity[all] | FileNotFoundError (WinError 3; path length 265)
ERROR tests/optim/test_capex_gap_reporting.py::test_first_f2_and_w9_read_relocated_w9_register_under_its_original_identity[digest] | FileNotFoundError (WinError 3; path length 265)
ERROR tests/optim/test_capex_gap_reporting.py::test_first_f2_and_w9_read_relocated_w9_register_under_its_original_identity[neither] | FileNotFoundError (WinError 3; path length 265)
ERROR tests/optim/test_capex_gap_reporting.py::test_unrelated_w9_scope_does_not_supply_register_evidence | FileNotFoundError (WinError 3; path length 265)
```

### 02ebc53, run 2 (with `-rfE --tb=line`, without `--basetemp`): 9598 passed, 123 failed, 4 skipped, 6 errors

- Commit: 02ebc535c5daec84685107463808ce537d13d9ca, the same commit as run 1 below. It was run again without `--basetemp` on the advising session's word through Haochen (about 21:30), so that the two flags can be told apart. The command lines of the two runs differ only in `--basetemp=C:\work\t_c`. pytest used its default temp folder, `C:\Users\JSP\AppData\Local\Temp\pytest-of-JSP\pytest-65` as the messages show. `git status` of the run folder: detached at that commit and clean, before and after the run.
- C-R's marker `logs\notes_C\HYSYS_IN_USE_C-R.md`: absent at 22:01 UTC. No other Python process was running on machine C when the run started.
- `tools\bench\cs4_settings\optim_settings.xlsx`: it exists in the run folder, and git tracks it at this commit (checked again at 22:43 UTC).
- Start: 2026-12-02 22:01:39 UTC. End: 2026-12-02 22:41:05 UTC. Both read from the clock by the command line.
- pytest's last line: `123 failed, 9598 passed, 4 skipped, 256 warnings, 6 errors in 2360.19s (0:39:20)`. Exit code 1. Tests counted: 9731, as in run 1.
- The two runs of 02ebc53 side by side (same commit; run 1 with `--basetemp=C:\work\t_c`, run 2 without):
  - Errors: 135 in run 1, 6 in run 2. The 6 of run 2 are at setup in `tests/optim/test_capex_gap_reporting.py`, all `FileNotFoundError` (WinError 3). They are the same 6 tests that ended in `FileNotFoundError` at setup in run 1.
  - The text `AssertionError: M2 test reached a protected original` (Q1 of run 1): 212 tests in run 1 (129 errors at setup, 83 failed), none in run 2. Of those 212 tests, 192 pass in run 2; 12 fail with `sketch2sim.optim.m2_invocation.MissingSource`; 8 fail with other `AssertionError` texts (Q1, Q3, Q4 and Q5 of this entry).
  - `FileNotFoundError`: 37 in run 1 (31 failed, 6 errors; all WinError 3, on paths under `C:\work\t_c\`). 100 in run 2 (94 failed, 6 errors), on paths under pytest's default temp folder. Run 2's codes: WinError 3: 96 (the paths named are 265 to 568 characters long; one message names no path); WinError 206: 2 (251 characters); Errno 2: 2 (261 characters).
  - Against run 1:
    - 65 tests fail here that did not fail or err there: 64 with `FileNotFoundError`, and 1 with an `AssertionError`, Q6 (`tests/optim/test_run_search.py::test_a_flat_plain_base_end_to_end_through_f1_and_f2[True]`).
    - 192 that failed or erred there pass here.
    - 20 fail or err in both runs with another status or exception:
      - 12 `MissingSource`, as above (1 failed there, 11 erred);
      - 7 erred at setup there and fail here with an `AssertionError`;
      - 1 ended in `FileNotFoundError` there and ends in an `AssertionError` here (Q10).
  - Against 5da8789's run 1, the last run without `--basetemp`, which also ran without `-rfE --tb=line`:
    - The same failed tests and errors, with the same status and exception class, except for the one new failure of 02ebc53 (`test_agents_basis`, `AttributeError`, also in run 1 below).
    - The 12 `MissingSource` failures are printed as `MissingSource` by that run's long format and as `sketch2sim.optim.m2_invocation.MissingSource` with `--tb=line`.
- What this runner does next. The advising session's word of about 21:30 says to use `--basetemp` only if this run shows it is not the cause. This run has no error and no failure with the text "M2 test reached a protected original", which run 1 had 212 times with `--basetemp`. So this run does not show that `--basetemp` is not the cause. From the next round on, the runner runs with `-rfE --tb=line` and without `--basetemp`.
- Where they are. All 129 (123 failed, 6 errors) are in `tests\optim`. None is in `tests\paper`.

| File | Run 1 (with `--basetemp`): failed | Run 1: errors | Run 2 (without): failed | Run 2: errors |
|---|---|---|---|---|
| tests/optim/test_agents_basis.py | 1 |  | 1 |  |
| tests/optim/test_capex_evaluator_integration.py | 3 |  |  |  |
| tests/optim/test_capex_gap_reporting.py | 2 | 6 | 5 | 6 |
| tests/optim/test_full_study_store_regression_receipt.py | 4 |  |  |  |
| tests/optim/test_m2_deferred_run3.py | 3 |  | 3 |  |
| tests/optim/test_m2_driver.py | 73 |  |  |  |
| tests/optim/test_m2_first_e1_attempt2.py |  | 1 |  |  |
| tests/optim/test_m2_first_e1_attempt3.py | 1 |  | 1 |  |
| tests/optim/test_m2_first_e1_attestation.py |  | 35 | 5 |  |
| tests/optim/test_m2_first_e1_driver.py |  | 12 | 7 |  |
| tests/optim/test_m2_run4_evidence.py | 1 |  |  |  |
| tests/optim/test_m2_run6_evidence.py | 2 | 48 | 8 |  |
| tests/optim/test_m2_run6_first_e1_material.py |  | 33 |  |  |
| tests/optim/test_nominal_report.py | 4 |  | 37 |  |
| tests/optim/test_pareto_run.py | 2 |  | 17 |  |
| tests/optim/test_run_search.py |  |  | 1 |  |
| tests/optim/test_scenario_evidence.py | 7 |  | 8 |  |
| tests/optim/test_scenario_run.py | 18 |  | 30 |  |
| Total | 121 | 135 | 123 | 6 |

- The exception at the end (run 2): `FileNotFoundError` 100 (94 failed, 6 errors); `AssertionError` 16; `sketch2sim.optim.m2_invocation.MissingSource` 12; `AttributeError` 1.
- The `AssertionError` texts. They are numbered within this entry, cut at the first 200 characters and taken from the E lines of the final exception; `\n` stands for a line break.

```text
Q1 (4: 1 failed at tests\optim\test_m2_first_e1_attestation.py:451, 1 failed at tests\optim\test_m2_first_e1_attestation.py:610, 1 failed at tests\optim\test_m2_first_e1_attestation.py:633, 1 failed at tests\optim\test_m2_first_e1_attestation.py:696): AssertionError: first-e1: Run 6 historical acceptance is retained; unqualified M2 planning source: sketch2sim/optim/completion_exec.py
Q2 (3: 3 failed at tests\optim\test_m2_deferred_run3.py:231): AssertionError: Traceback (most recent call last):\n  File "C:\work\wt_c_suites_run\tests\optim\test_m2_deferred_run3.py", line 15, in <module>\n    import pytest\nModuleNotFoundError: No module named
Q3 (2: 1 failed at tests\optim\test_m2_run6_evidence.py:678, 1 failed at tests\optim\test_m2_run6_evidence.py:694): AssertionError: Regex pattern did not match.\nExpected regex: 'unqualified M2 planning source: sketch2sim/optim/spec_manifest.py'\nActual message: 'Run 6 historical acceptance is retained; unqualified
Q4 (1: 1 failed at tests\optim\test_m2_first_e1_attestation.py:549): AssertionError: assert 'fresh paid evaluation on an empty ledger' in 'first-e1: Run 6 historical acceptance is retained; unqualified M2 planning source: sketch2sim/optim/completion_exec.py\n'\n+  wher
Q5 (1: 1 failed at tests\optim\test_m2_run4_evidence.py:1061): AssertionError: assert 'D15 accepted-base identity' in 'first-e1: Run 6 historical acceptance is retained; unqualified M2 planning source: sketch2sim/optim/completion_exec.py\n'\n+  where 'first-e1: R
Q6 (1: 1 failed at tests\optim\test_run_search.py:631): AssertionError: ['protected C:\\Users\\JSP\\AppData\\Local\\Temp\\pytest-of-JSP\\pytest-65\\test_a_flat_plain_base_end_to_1\\protected...\\\\\\\w9\\\\\\\\reports\\\\\\\\346ab70aff86db63187f0cb48134283
Q7 (1: 1 failed at tests\optim\test_scenario_run.py:402): AssertionError: Regex pattern did not match.\nExpected regex: 'fixture interruption'\nActual message: "[WinError 3] 系统找不到指定的路径。: 'C:\\\\Users\\\\JSP\\\\AppData\\\\Local\\\\Temp\\\\pytest-of-JSP\\\\pyt
Q8 (1: 1 failed at tests\optim\test_scenario_run.py:724): AssertionError: Regex pattern did not match.\nExpected regex: 'did not return'\nActual message: "[WinError 3] 系统找不到指定的路径。: 'C:\\\\Users\\\\JSP\\\\AppData\\\\Local\\\\Temp\\\\pytest-of-JSP\\\\pytest-65
Q9 (1: 1 failed at tests\optim\test_scenario_run.py:829): AssertionError: Regex pattern did not match.\nExpected regex: 'completion time'\nActual message: "[WinError 3] 系统找不到指定的路径。: 'C:\\\\Users\\\\JSP\\\\AppData\\\\Local\\\\Temp\\\\pytest-of-JSP\\\\pytest-6
Q10 (1: 1 failed at tests\optim\test_scenario_run.py:867): assert False\n+  where False = wait(timeout=15)\n+    where wait = <threading.Event at 0x2690e9a2030: unset>.wait
```

- Every failed test and every error, by its full name, with its exception and the quote of an `AssertionError`. "new" marks a test that did not fail or err in run 1 below (with `--basetemp`).

```text
FAILED tests/optim/test_agents_basis.py::test_until_the_fold_is_built_each_return_found_stops_by_d0s_name | AttributeError
FAILED tests/optim/test_capex_gap_reporting.py::test_f2_and_w9_identify_the_same_search_register_and_replay_it | FileNotFoundError (WinError 3; path length 484) | new
FAILED tests/optim/test_capex_gap_reporting.py::test_later_gap_in_an_unpinned_run_root_cannot_establish_search_evidence | FileNotFoundError (WinError 3; path length 516) | new
FAILED tests/optim/test_capex_gap_reporting.py::test_legacy_no_gap_still_reports_and_refuses_a_later_addition | FileNotFoundError (WinError 3; path length 484) | new
FAILED tests/optim/test_capex_gap_reporting.py::test_legacy_w9_replays_a_sealed_assessment_after_a_later_gap | FileNotFoundError (WinError 3; path length 265)
FAILED tests/optim/test_capex_gap_reporting.py::test_a_gap_present_at_the_original_search_survives_w9_only_recovery | FileNotFoundError (WinError 3; path length 265)
FAILED tests/optim/test_m2_deferred_run3.py::test_fresh_process_import_boundary[first-e1] | AssertionError [Q2]
FAILED tests/optim/test_m2_deferred_run3.py::test_fresh_process_import_boundary[verify-first] | AssertionError [Q2]
FAILED tests/optim/test_m2_deferred_run3.py::test_fresh_process_import_boundary[producer-first] | AssertionError [Q2]
FAILED tests/optim/test_m2_first_e1_attempt3.py::test_third_science_and_m2_spend_the_same_c0_point_only_once | sketch2sim.optim.m2_invocation.MissingSource
FAILED tests/optim/test_m2_first_e1_attestation.py::test_public_one_paid_first_only_and_cross_study_import_and_repeat_refused | AssertionError [Q1]
FAILED tests/optim/test_m2_first_e1_attestation.py::test_ledger_inserted_after_preflight_is_rejected_under_its_lease | AssertionError [Q4]
FAILED tests/optim/test_m2_first_e1_attestation.py::test_unrelated_input_name_preserves_ordinary_run6_public_evaluation | AssertionError [Q1]
FAILED tests/optim/test_m2_first_e1_attestation.py::test_paid_comparison_uses_freshly_audited_readings | AssertionError [Q1]
FAILED tests/optim/test_m2_first_e1_attestation.py::test_ordinary_c0_writer_cannot_enter_during_paid_evaluation_or_terminal_accounting | AssertionError [Q1]
FAILED tests/optim/test_m2_first_e1_driver.py::test_first_e1_public_owner_pays_once_and_separate_terminal_can_only_read | sketch2sim.optim.m2_invocation.MissingSource
FAILED tests/optim/test_m2_first_e1_driver.py::test_stale_or_foreign_context_and_tampered_producer_do_not_reach_a_session | sketch2sim.optim.m2_invocation.MissingSource
FAILED tests/optim/test_m2_first_e1_driver.py::test_fixed_structure_refusal_keeps_no_paid_call | sketch2sim.optim.m2_invocation.MissingSource
FAILED tests/optim/test_m2_first_e1_driver.py::test_recovery_cap_evidence_identifies_the_observed_reset_event | sketch2sim.optim.m2_invocation.MissingSource
FAILED tests/optim/test_m2_first_e1_driver.py::test_session_must_be_the_registered_object_before_open_or_spend | sketch2sim.optim.m2_invocation.MissingSource
FAILED tests/optim/test_m2_first_e1_driver.py::test_similar_material_objects_cannot_replace_the_single_authorized_grant | sketch2sim.optim.m2_invocation.MissingSource
FAILED tests/optim/test_m2_first_e1_driver.py::test_measured_heater_duty_difference_preserves_the_negative_paid_row | sketch2sim.optim.m2_invocation.MissingSource
FAILED tests/optim/test_m2_run6_evidence.py::test_only_producer_base_and_registered_inputs_can_supply_the_study | sketch2sim.optim.m2_invocation.MissingSource
FAILED tests/optim/test_m2_run6_evidence.py::test_two_public_standin_purposes_preserve_d15_and_paid_accounting | AssertionError [Q5]
FAILED tests/optim/test_m2_run6_evidence.py::test_verified_host_declarations_do_not_import_historical_science_into_m2 | FileNotFoundError (WinError 3)
FAILED tests/optim/test_m2_run6_evidence.py::test_historical_verdict_is_independent_of_downstream_plan_compatibility | sketch2sim.optim.m2_invocation.MissingSource
FAILED tests/optim/test_m2_run6_evidence.py::test_exact_run6_planner_editions[old-catalogue-old-capex-first_e1] | sketch2sim.optim.m2_invocation.MissingSource
FAILED tests/optim/test_m2_run6_evidence.py::test_exact_run6_planner_editions[study-catalogue-study-capex-first_e1] | sketch2sim.optim.m2_invocation.MissingSource
FAILED tests/optim/test_m2_run6_evidence.py::test_changed_run6_planner_source_prevents_reconstruction[e1_wrong_source] | AssertionError [Q3]
FAILED tests/optim/test_m2_run6_evidence.py::test_a_later_unqualified_source_keeps_its_historical_verdict | AssertionError [Q3]
FAILED tests/optim/test_nominal_report.py::test_f1_to_f2_finished_report_with_measured_pairs[0] | FileNotFoundError (WinError 3; path length 484) | new
FAILED tests/optim/test_nominal_report.py::test_f1_to_f2_finished_report_with_measured_pairs[1] | FileNotFoundError (WinError 3; path length 484) | new
FAILED tests/optim/test_nominal_report.py::test_f1_to_f2_finished_report_with_measured_pairs[2] | FileNotFoundError (WinError 3; path length 484) | new
FAILED tests/optim/test_nominal_report.py::test_pre_phase_one_no_reference | FileNotFoundError (WinError 3; path length 484) | new
FAILED tests/optim/test_nominal_report.py::test_stale_f1_delivery_or_changed_ledger_cannot_replace_report | FileNotFoundError (WinError 3; path length 484) | new
FAILED tests/optim/test_nominal_report.py::test_report_only_finance_rerender_costs_no_solve_or_change_to_f1 | FileNotFoundError (WinError 3; path length 484) | new
FAILED tests/optim/test_nominal_report.py::test_foreign_cold_metrics_cannot_be_rendered_with_true_index | FileNotFoundError (WinError 3; path length 484) | new
FAILED tests/optim/test_nominal_report.py::test_w9_matrix_is_content_addressed_and_weight_rerender_preserves_it | FileNotFoundError (WinError 3; path length 484) | new
FAILED tests/optim/test_nominal_report.py::test_aggregate_only_historical_report_uses_f1_producing_identity | FileNotFoundError (WinError 3; path length 484) | new
FAILED tests/optim/test_nominal_report.py::test_reopened_terminal_with_no_new_rows_cannot_publish_a_finished_report | FileNotFoundError (WinError 3; path length 484) | new
FAILED tests/optim/test_nominal_report.py::test_external_candidate_attempt_and_selection_retrievable_from_published_receipt | FileNotFoundError (WinError 206; path length 251)
FAILED tests/optim/test_nominal_report.py::test_unknown_verified_emission_breakdown_remains_unknown_in_published_report | FileNotFoundError (WinError 3; path length 484) | new
FAILED tests/optim/test_nominal_report.py::test_unresolved_fronts_retain_the_actual_e3_pair_evidence[insufficient_calibration] | FileNotFoundError (WinError 3; path length 484) | new
FAILED tests/optim/test_nominal_report.py::test_unresolved_fronts_retain_the_actual_e3_pair_evidence[estimator_sensitive] | FileNotFoundError (WinError 3; path length 484) | new
FAILED tests/optim/test_nominal_report.py::test_unresolved_fronts_retain_the_actual_e3_pair_evidence[incomplete_evidence] | FileNotFoundError (WinError 3; path length 484) | new
FAILED tests/optim/test_nominal_report.py::test_report_status_distinguishes_an_old_intact_bundle_from_new_front_and_retry | FileNotFoundError (WinError 3; path length 484) | new
FAILED tests/optim/test_nominal_report.py::test_bound_prior_sources_survive_a_later_base_and_reject_unrelated_current_inputs | FileNotFoundError (WinError 3; path length 484) | new
FAILED tests/optim/test_nominal_report.py::test_direct_historical_source_bytes_require_independent_producing_pins | FileNotFoundError (WinError 3; path length 484) | new
FAILED tests/optim/test_nominal_report.py::test_rendered_native_conventions_from_a_real_f1_front_and_stored_w9_attempts[-2.5-True] | FileNotFoundError (WinError 3; path length 484)
FAILED tests/optim/test_nominal_report.py::test_rendered_native_conventions_from_a_real_f1_front_and_stored_w9_attempts[200.0-False] | FileNotFoundError (WinError 3; path length 484)
FAILED tests/optim/test_nominal_report.py::test_recheck_only_relevant_c0_claims_at_the_report_commit[producer_base_key] | FileNotFoundError (WinError 3; path length 484) | new
FAILED tests/optim/test_nominal_report.py::test_recheck_only_relevant_c0_claims_at_the_report_commit[selected_snapshot] | FileNotFoundError (WinError 3; path length 484) | new
FAILED tests/optim/test_nominal_report.py::test_recheck_only_relevant_c0_claims_at_the_report_commit[unrelated_invocation] | FileNotFoundError (WinError 3; path length 484) | new
FAILED tests/optim/test_nominal_report.py::test_c0_can_replace_its_manifest_while_f2_reads_the_open_generation | FileNotFoundError (WinError 3; path length 484) | new
FAILED tests/optim/test_nominal_report.py::test_archived_legacy_sources_remain_available_on_a_frozen_weight_only_presentation | FileNotFoundError (WinError 3; path length 484) | new
FAILED tests/optim/test_nominal_report.py::test_report_status_rechecks_original_case_with_intact_delivered_copies[replaced] | FileNotFoundError (WinError 3; path length 484) | new
FAILED tests/optim/test_nominal_report.py::test_report_status_rechecks_original_case_with_intact_delivered_copies[missing] | FileNotFoundError (WinError 3; path length 484) | new
FAILED tests/optim/test_nominal_report.py::test_report_status_rechecks_original_case_with_intact_delivered_copies[earlier_receipt] | FileNotFoundError (WinError 3; path length 484) | new
FAILED tests/optim/test_nominal_report.py::test_actual_report_names_weight_convention_and_arithmetic_coverage | FileNotFoundError (WinError 3; path length 484) | new
FAILED tests/optim/test_nominal_report.py::test_regular_report_lists_every_linear_only_subject_and_affected_objective | FileNotFoundError (WinError 3; path length 484) | new
FAILED tests/optim/test_nominal_report.py::test_cold_negative_slack_keeps_its_sign_and_units_at_zero_official_width | FileNotFoundError (WinError 3; path length 484) | new
FAILED tests/optim/test_nominal_report.py::test_report_and_basis_show_the_estimate_bound_to_the_stored_study | FileNotFoundError (WinError 3; path length 484)
FAILED tests/optim/test_nominal_report.py::test_reactor_shell_pair_survives_missing_plant_capex_and_no_front[representative] | FileNotFoundError (WinError 3; path length 498) | new
FAILED tests/optim/test_nominal_report.py::test_reactor_shell_pair_survives_missing_plant_capex_and_no_front[historical] | FileNotFoundError (WinError 3; path length 498) | new
FAILED tests/optim/test_nominal_report.py::test_reactor_shell_pair_survives_missing_plant_capex_and_no_front[gap_source] | FileNotFoundError (WinError 3; path length 498) | new
FAILED tests/optim/test_nominal_report.py::test_reactor_shell_pair_survives_missing_plant_capex_and_no_front[wrong_ratio] | FileNotFoundError (WinError 3; path length 498) | new
FAILED tests/optim/test_nominal_report.py::test_reactor_shell_pair_survives_missing_plant_capex_and_no_front[hydraulic_source] | FileNotFoundError (WinError 3; path length 498) | new
FAILED tests/optim/test_pareto_run.py::test_finish_and_repeat_stopped_e3[0] | FileNotFoundError (WinError 3; path length 494) | new
FAILED tests/optim/test_pareto_run.py::test_finish_and_repeat_stopped_e3[1] | FileNotFoundError (WinError 3; path length 494) | new
FAILED tests/optim/test_pareto_run.py::test_finish_and_repeat_stopped_e3[2] | FileNotFoundError (WinError 3; path length 494) | new
FAILED tests/optim/test_pareto_run.py::test_cli_reports_the_estimate_used_by_f2[None] | FileNotFoundError (WinError 3; path length 494) | new
FAILED tests/optim/test_pareto_run.py::test_cli_reports_the_estimate_used_by_f2[verified] | FileNotFoundError (WinError 3; path length 494)
FAILED tests/optim/test_pareto_run.py::test_cli_reports_the_estimate_used_by_f2[research] | FileNotFoundError (WinError 3; path length 494)
FAILED tests/optim/test_pareto_run.py::test_early_budget_and_reopened_search_are_distinct | FileNotFoundError (WinError 3; path length 494) | new
FAILED tests/optim/test_pareto_run.py::test_weight_only_cli_uses_named_c0_snapshot_for_legacy_record | FileNotFoundError (WinError 3; path length 494) | new
FAILED tests/optim/test_pareto_run.py::test_missing_f2_source_retains_verified_f1_and_retries | FileNotFoundError (WinError 3; path length 494) | new
FAILED tests/optim/test_pareto_run.py::test_reads_d12_edits_from_the_producing_base_only | FileNotFoundError (WinError 3; path length 494) | new
FAILED tests/optim/test_pareto_run.py::test_interrupted_f2_report_can_be_retried_from_the_same_costed_ledger | FileNotFoundError (WinError 3; path length 494) | new
FAILED tests/optim/test_pareto_run.py::test_concurrent_c0_registration_and_paid_completion_survive | FileNotFoundError (WinError 3; path length 494) | new
FAILED tests/optim/test_pareto_run.py::test_newer_root_basis_cannot_replace_historical_case[True-True] | FileNotFoundError (WinError 3; path length 494) | new
FAILED tests/optim/test_pareto_run.py::test_interrupted_weight_rerender_identifies_old_report_and_realigns | FileNotFoundError (WinError 3; path length 494) | new
FAILED tests/optim/test_pareto_run.py::test_first_historical_report_uses_checked_m2_source_paths | FileNotFoundError (WinError 3; path length 494) | new
FAILED tests/optim/test_pareto_run.py::test_old_report_keeps_its_front_identity_when_source_archive_is_unavailable | FileNotFoundError (WinError 3; path length 494) | new
FAILED tests/optim/test_pareto_run.py::test_d12_stage_count_uses_the_declared_typed_column_member | FileNotFoundError (WinError 3; path length 494) | new
FAILED tests/optim/test_run_search.py::test_a_flat_plain_base_end_to_end_through_f1_and_f2[True] | AssertionError [Q6] | new
FAILED tests/optim/test_scenario_evidence.py::test_receipt_pins_matrix_and_reloads_without_new_assessment | FileNotFoundError (WinError 3; path length 544) | new
FAILED tests/optim/test_scenario_evidence.py::test_distinct_source_and_target_receipt_survives_replacement | FileNotFoundError (WinError 3; path length 564)
FAILED tests/optim/test_scenario_evidence.py::test_all_three_tolerances_change_observed_feasibility_and_report_choices | FileNotFoundError (WinError 3; path length 562)
FAILED tests/optim/test_scenario_evidence.py::test_previous_native_receipt_is_retrievable_without_inheriting_old_acceptance | FileNotFoundError (WinError 3; path length 564)
FAILED tests/optim/test_scenario_evidence.py::test_qualified_study_keeps_its_original_bytes_through_portable_w9_receipt | FileNotFoundError (WinError 3; path length 568)
FAILED tests/optim/test_scenario_evidence.py::test_genuine_lost_cold_save_reports_only_its_ledger_subtotal_through_f2 | FileNotFoundError (WinError 3; path length 516)
FAILED tests/optim/test_scenario_evidence.py::test_received_legacy_time_binds_original_pre_run_code_and_ledger[567b0d5feb8dc8adca0cbb40ed920888e5f6ad1a663f281afb2d5a375b7ae637-0.4-e1_candidate-True] | FileNotFoundError (Errno 2; path length 261)
FAILED tests/optim/test_scenario_evidence.py::test_received_legacy_time_binds_original_pre_run_code_and_ledger[d9b81af864a84f755e9ea381429b651daef2faf0b21241f0310b3c1b2eb75cf9-0.4-e1_candidate-True] | FileNotFoundError (Errno 2; path length 261)
FAILED tests/optim/test_scenario_run.py::test_recost_from_reported_case_then_reuse_without_another_calculation | FileNotFoundError (WinError 3; path length 265)
FAILED tests/optim/test_scenario_run.py::test_unfunded_e2_is_deferred_without_new_attempt_or_solve[absent] | FileNotFoundError (WinError 3; path length 265) | new
FAILED tests/optim/test_scenario_run.py::test_unfunded_e2_is_deferred_without_new_attempt_or_solve[reserved] | FileNotFoundError (WinError 3; path length 265) | new
FAILED tests/optim/test_scenario_run.py::test_unfunded_e2_is_deferred_without_new_attempt_or_solve[wrong_readiness] | FileNotFoundError (WinError 3; path length 265) | new
FAILED tests/optim/test_scenario_run.py::test_unfunded_e2_is_deferred_without_new_attempt_or_solve[stop] | FileNotFoundError (WinError 3; path length 265) | new
FAILED tests/optim/test_scenario_run.py::test_altered_or_wrong_case_packet_cannot_supply_a_stage_result | FileNotFoundError (WinError 3; path length 496) | new
FAILED tests/optim/test_scenario_run.py::test_normal_native_import_and_persistent_consumer_without_a_native_allowance | FileNotFoundError (WinError 3; path length 265)
FAILED tests/optim/test_scenario_run.py::test_conflicting_attempt_and_foreign_or_unknown_request_preserve_history | FileNotFoundError (WinError 3; path length 265)
FAILED tests/optim/test_scenario_run.py::test_all_missing_stage_data_are_visible_and_changed_generation_refuses | FileNotFoundError (WinError 3; path length 496) | new
FAILED tests/optim/test_scenario_run.py::test_old_front_refuses_a_newly_installed_presentation | FileNotFoundError (WinError 3; path length 265)
FAILED tests/optim/test_scenario_run.py::test_recover_interrupted_import_and_keep_first_observation | AssertionError [Q7]
FAILED tests/optim/test_scenario_run.py::test_elapsed_work_can_spend_the_reserved_interval_before_recost | FileNotFoundError (WinError 3; path length 265) | new
FAILED tests/optim/test_scenario_run.py::test_subject_from_other_case_and_substituted_economics_are_not_reused | FileNotFoundError (WinError 3; path length 265)
FAILED tests/optim/test_scenario_run.py::test_time_release_covers_all_unassessed_tied_candidates | FileNotFoundError (WinError 3; path length 265)
FAILED tests/optim/test_scenario_run.py::test_busy_source_and_replaced_relevant_register_cannot_publish | FileNotFoundError (WinError 3; path length 265) | new
FAILED tests/optim/test_scenario_run.py::test_empty_verified_cohort_costs_nothing | FileNotFoundError (WinError 3; path length 496) | new
FAILED tests/optim/test_scenario_run.py::test_an_authenticated_read_of_the_wrong_stage_count_cannot_be_admitted | FileNotFoundError (WinError 3; path length 265) | new
FAILED tests/optim/test_scenario_run.py::test_matching_numerics_cannot_admit_a_substituted_first_economic_plan | FileNotFoundError (WinError 3; path length 265)
FAILED tests/optim/test_scenario_run.py::test_scoped_e2_reuse_needs_no_design_basis_or_second_assessment | FileNotFoundError (WinError 3; path length 265)
FAILED tests/optim/test_scenario_run.py::test_unproved_historical_register_keeps_a_missing_source_record | FileNotFoundError (WinError 3; path length 496) | new
FAILED tests/optim/test_scenario_run.py::test_native_packet_cannot_become_two_measurements_and_distinct_run_is_retained | FileNotFoundError (WinError 3; path length 265)
FAILED tests/optim/test_scenario_run.py::test_interrupted_e2_has_item_time_and_only_unfinished_cost_on_retry | AssertionError [Q8]
FAILED tests/optim/test_scenario_run.py::test_pinned_packet_restoration_and_private_snapshot_survive_external_disappearance | FileNotFoundError (WinError 3; path length 265)
FAILED tests/optim/test_scenario_run.py::test_last_physical_recheck_preserves_sealed_attempt_after_replacement | FileNotFoundError (WinError 3; path length 265)
FAILED tests/optim/test_scenario_run.py::test_sealed_e2_with_interrupted_timing_keeps_its_charge_and_unknown_duration | AssertionError [Q9]
FAILED tests/optim/test_scenario_run.py::test_overlapping_native_import_retries_one_measured_source | AssertionError [Q10]
FAILED tests/optim/test_scenario_run.py::test_f2_and_offline_reuse_keep_an_unproven_old_e2_attempt_unassessed | FileNotFoundError (WinError 206; path length 251)
FAILED tests/optim/test_scenario_run.py::test_real_observer_through_phase_one_f1_native_inventory_w9_and_f2 | FileNotFoundError (WinError 3; path length 516)
FAILED tests/optim/test_scenario_run.py::test_dispatcher_reconstructs_full_study_binding_from_signed_tray_control | FileNotFoundError (WinError 3; path length 275)
FAILED tests/optim/test_scenario_run.py::test_full_study_register_dispatches_only_the_free_condenser_comparison | FileNotFoundError (WinError 3; path length 496) | new
ERROR tests/optim/test_capex_gap_reporting.py::test_w9_and_first_f2_refuse_c0_reassignment_after_a_proven_scope[same-bytes-another-path] | FileNotFoundError (WinError 3; path length 265)
ERROR tests/optim/test_capex_gap_reporting.py::test_w9_and_first_f2_refuse_c0_reassignment_after_a_proven_scope[different-bytes-and-path] | FileNotFoundError (WinError 3; path length 265)
ERROR tests/optim/test_capex_gap_reporting.py::test_first_f2_and_w9_read_relocated_w9_register_under_its_original_identity[all] | FileNotFoundError (WinError 3; path length 265)
ERROR tests/optim/test_capex_gap_reporting.py::test_first_f2_and_w9_read_relocated_w9_register_under_its_original_identity[digest] | FileNotFoundError (WinError 3; path length 265)
ERROR tests/optim/test_capex_gap_reporting.py::test_first_f2_and_w9_read_relocated_w9_register_under_its_original_identity[neither] | FileNotFoundError (WinError 3; path length 265)
ERROR tests/optim/test_capex_gap_reporting.py::test_unrelated_w9_scope_does_not_supply_register_evidence | FileNotFoundError (WinError 3; path length 265)
```

### 02ebc53, run 1 (with `-rfE --tb=line --basetemp=C:\work\t_c`): 9471 passed, 121 failed, 4 skipped, 135 errors

- Commit: 02ebc535c5daec84685107463808ce537d13d9ca, the head of `sprint/int-gen-1` at 21:21 UTC (the build of Wed 2 Dec, 21:09). It holds c75d50c and 5da8789 (`git merge-base --is-ancestor`). `git status` of the run folder: detached at that commit and clean, before and after the run.
- C-R's marker `logs\notes_C\HYSYS_IN_USE_C-R.md`: absent at 21:21 UTC. No other Python process was running on machine C when the run started.
- `tools\bench\cs4_settings\optim_settings.xlsx`: it exists in the run folder at 02ebc53, and git tracks it at that commit (checked at 21:22 UTC).
- Start: 2026-12-02 21:22:04 UTC. End: 2026-12-02 22:01:22 UTC. Both read from the clock by the command line.
- pytest's last line: `121 failed, 9471 passed, 4 skipped, 256 warnings, 135 errors in 2353.12s (0:39:13)`. Exit code 1. Tests counted: 9731, against 9349 in 5da8789's run 2.
- Against the last result (5da8789, run 2, with the same flags): one new failed test, `tests/optim/test_agents_basis.py::test_until_the_fold_is_built_each_return_found_stops_by_d0s_name`. It ends in `AttributeError: 'object' object has no attribute 'column_feeds'` at `sketch2sim\optim\spec_loop\reflux_fold.py:335`. Every failure and error of 5da8789's run 2 is here again, with the same status and exception; none is gone.
- Where they are. All 256 (121 failed, 135 errors, all at setup) are in `tests\optim`. None is in `tests\paper`.

| File | Failed | Errors (at setup) |
|---|---|---|
| tests/optim/test_agents_basis.py | 1 | |
| tests/optim/test_capex_evaluator_integration.py | 3 | |
| tests/optim/test_capex_gap_reporting.py | 2 | 6 |
| tests/optim/test_full_study_store_regression_receipt.py | 4 | |
| tests/optim/test_m2_deferred_run3.py | 3 | |
| tests/optim/test_m2_driver.py | 73 | |
| tests/optim/test_m2_first_e1_attempt2.py | | 1 |
| tests/optim/test_m2_first_e1_attempt3.py | 1 | |
| tests/optim/test_m2_first_e1_attestation.py | | 35 |
| tests/optim/test_m2_first_e1_driver.py | | 12 |
| tests/optim/test_m2_run4_evidence.py | 1 | |
| tests/optim/test_m2_run6_evidence.py | 2 | 48 |
| tests/optim/test_m2_run6_first_e1_material.py | | 33 |
| tests/optim/test_nominal_report.py | 4 | |
| tests/optim/test_pareto_run.py | 2 | |
| tests/optim/test_scenario_evidence.py | 7 | |
| tests/optim/test_scenario_run.py | 18 | |
| Total | 121 | 135 |

- The exception at the end: `AssertionError` 218 (89 failed, 129 errors), `FileNotFoundError` 37 (31 failed, 6 errors), `AttributeError` 1.
- The `FileNotFoundError` codes: all 37 are WinError 3 (path not found). 36 of the messages name a path under `C:\work\t_c\`, 272 to 554 characters long; one names no path.
- The `AssertionError` texts are the same five as in 5da8789's run 2 (first 200 characters, from the E lines of the final exception; `\n` stands for a line break):

```text
Q1 (212: 129 errors at setup, 83 failed at tests\optim\test_m2_driver.py:69): AssertionError: M2 test reached a protected original
Q2 (3: 3 failed at tests\optim\test_m2_deferred_run3.py:231): AssertionError: Traceback (most recent call last):\n  File "C:\work\wt_c_suites_run\tests\optim\test_m2_deferred_run3.py", line 15, in <module>\n    import pytest\nModuleNotFoundError: No module named
Q3 (1: 1 failed at tests\optim\test_scenario_run.py:402): AssertionError: Regex pattern did not match.\nExpected regex: 'fixture interruption'\nActual message: "[WinError 3] 系统找不到指定的路径。: 'C:\\\\work\\\\t_c\\\\test_recover_interrupted_impor0\\\\cs4_v12\\\\sea
Q4 (1: 1 failed at tests\optim\test_scenario_run.py:724): AssertionError: Regex pattern did not match.\nExpected regex: 'did not return'\nActual message: "[WinError 3] 系统找不到指定的路径。: 'C:\\\\work\\\\t_c\\\\test_interrupted_e2_has_item_t0\\\\cs4_v12\\\\search\\\
Q5 (1: 1 failed at tests\optim\test_scenario_run.py:829): AssertionError: Regex pattern did not match.\nExpected regex: 'completion time'\nActual message: "[WinError 3] 系统找不到指定的路径。: 'C:\\\\work\\\\t_c\\\\test_sealed_e2_with_interrupte0\\\\cs4_v12\\\\search\\
```

- Every failed test and every error, by its full name, with its exception, the quote of an `AssertionError`, and "new" where it did not fail or err in 5da8789's run 2:

```text
FAILED tests/optim/test_agents_basis.py::test_until_the_fold_is_built_each_return_found_stops_by_d0s_name | AttributeError | new
FAILED tests/optim/test_capex_evaluator_integration.py::test_public_first_e1_compares_only_the_shared_physical_measurements[historical] | AssertionError [Q1]
FAILED tests/optim/test_capex_evaluator_integration.py::test_public_first_e1_compares_only_the_shared_physical_measurements[purchase-specific] | AssertionError [Q1]
FAILED tests/optim/test_capex_evaluator_integration.py::test_public_m2_dispatches_full_study_and_classifies_only_shared_quantities | AssertionError [Q1]
FAILED tests/optim/test_capex_gap_reporting.py::test_legacy_w9_replays_a_sealed_assessment_after_a_later_gap | FileNotFoundError (WinError 3; path length 516)
FAILED tests/optim/test_capex_gap_reporting.py::test_a_gap_present_at_the_original_search_survives_w9_only_recovery | FileNotFoundError (WinError 3; path length 516)
FAILED tests/optim/test_full_study_store_regression_receipt.py::test_first_e1_interruption_at_atomic_publication[before] | AssertionError [Q1]
FAILED tests/optim/test_full_study_store_regression_receipt.py::test_first_e1_interruption_at_atomic_publication[after] | AssertionError [Q1]
FAILED tests/optim/test_full_study_store_regression_receipt.py::test_incomplete_first_e1_closes_its_failed_regression_in_the_same_write | AssertionError [Q1]
FAILED tests/optim/test_full_study_store_regression_receipt.py::test_search_reads_the_first_receipt_and_keeps_its_own_account_separate | AssertionError [Q1]
FAILED tests/optim/test_m2_deferred_run3.py::test_fresh_process_import_boundary[first-e1] | AssertionError [Q2]
FAILED tests/optim/test_m2_deferred_run3.py::test_fresh_process_import_boundary[verify-first] | AssertionError [Q2]
FAILED tests/optim/test_m2_deferred_run3.py::test_fresh_process_import_boundary[producer-first] | AssertionError [Q2]
FAILED tests/optim/test_m2_driver.py::test_admission_and_real_source_separation | AssertionError [Q1]
FAILED tests/optim/test_m2_driver.py::test_substitute_each_artifact_after_host_pinned_it[base.hsc] | AssertionError [Q1]
FAILED tests/optim/test_m2_driver.py::test_substitute_each_artifact_after_host_pinned_it[d1_record.json] | AssertionError [Q1]
FAILED tests/optim/test_m2_driver.py::test_substitute_each_artifact_after_host_pinned_it[match_report.json] | AssertionError [Q1]
FAILED tests/optim/test_m2_driver.py::test_substitute_each_artifact_after_host_pinned_it[validator_report.json] | AssertionError [Q1]
FAILED tests/optim/test_m2_driver.py::test_substitute_each_artifact_after_host_pinned_it[spec_manifest.json] | AssertionError [Q1]
FAILED tests/optim/test_m2_driver.py::test_substitute_each_artifact_after_host_pinned_it[gate_record.json] | AssertionError [Q1]
FAILED tests/optim/test_m2_driver.py::test_substitute_each_artifact_after_host_pinned_it[summary.json] | AssertionError [Q1]
FAILED tests/optim/test_m2_driver.py::test_substitute_each_artifact_after_host_pinned_it[run3.jsonl] | AssertionError [Q1]
FAILED tests/optim/test_m2_driver.py::test_host_exit_and_custody_are_independent[changes0] | AssertionError [Q1]
FAILED tests/optim/test_m2_driver.py::test_host_exit_and_custody_are_independent[changes1] | AssertionError [Q1]
FAILED tests/optim/test_m2_driver.py::test_host_exit_and_custody_are_independent[changes2] | AssertionError [Q1]
FAILED tests/optim/test_m2_driver.py::test_host_exit_and_custody_are_independent[changes3] | AssertionError [Q1]
FAILED tests/optim/test_m2_driver.py::test_host_exit_and_custody_are_independent[changes4] | AssertionError [Q1]
FAILED tests/optim/test_m2_driver.py::test_host_exit_and_custody_are_independent[changes5] | AssertionError [Q1]
FAILED tests/optim/test_m2_driver.py::test_host_exit_and_custody_are_independent[changes6] | AssertionError [Q1]
FAILED tests/optim/test_m2_driver.py::test_host_exit_and_custody_are_independent[changes7] | AssertionError [Q1]
FAILED tests/optim/test_m2_driver.py::test_semantic_conflict_refused_even_when_pinned[summary.json-route0-9] | AssertionError [Q1]
FAILED tests/optim/test_m2_driver.py::test_semantic_conflict_refused_even_when_pinned[summary.json-route1-False] | AssertionError [Q1]
FAILED tests/optim/test_m2_driver.py::test_semantic_conflict_refused_even_when_pinned[summary.json-route2-11] | AssertionError [Q1]
FAILED tests/optim/test_m2_driver.py::test_semantic_conflict_refused_even_when_pinned[summary.json-route3-value3] | AssertionError [Q1]
FAILED tests/optim/test_m2_driver.py::test_semantic_conflict_refused_even_when_pinned[summary.json-route4-3] | AssertionError [Q1]
FAILED tests/optim/test_m2_driver.py::test_semantic_conflict_refused_even_when_pinned[summary.json-route5-planned law] | AssertionError [Q1]
FAILED tests/optim/test_m2_driver.py::test_semantic_conflict_refused_even_when_pinned[summary.json-route6-value6] | AssertionError [Q1]
FAILED tests/optim/test_m2_driver.py::test_semantic_conflict_refused_even_when_pinned[summary.json-route7-value7] | AssertionError [Q1]
FAILED tests/optim/test_m2_driver.py::test_semantic_conflict_refused_even_when_pinned[d1_record.json-route8-held] | AssertionError [Q1]
FAILED tests/optim/test_m2_driver.py::test_semantic_conflict_refused_even_when_pinned[d1_record.json-route9--32767] | AssertionError [Q1]
FAILED tests/optim/test_m2_driver.py::test_semantic_conflict_refused_even_when_pinned[d1_record.json-route10-a different set] | AssertionError [Q1]
FAILED tests/optim/test_m2_driver.py::test_semantic_conflict_refused_even_when_pinned[match_report.json-route11-False] | AssertionError [Q1]
FAILED tests/optim/test_m2_driver.py::test_semantic_conflict_refused_even_when_pinned[validator_report.json-route12-unknown] | AssertionError [Q1]
FAILED tests/optim/test_m2_driver.py::test_semantic_conflict_refused_even_when_pinned[summary.json-route13-value13] | AssertionError [Q1]
FAILED tests/optim/test_m2_driver.py::test_semantic_conflict_refused_even_when_pinned[summary.json-route14-0] | AssertionError [Q1]
FAILED tests/optim/test_m2_driver.py::test_semantic_conflict_refused_even_when_pinned[validator_report.json-route15-value15] | AssertionError [Q1]
FAILED tests/optim/test_m2_driver.py::test_semantic_conflict_refused_even_when_pinned[match_report.json-route16--1] | AssertionError [Q1]
FAILED tests/optim/test_m2_driver.py::test_standin_source_substitution_is_rejected_at_admission_and_reuse[D1_planner_source] | AssertionError [Q1]
FAILED tests/optim/test_m2_driver.py::test_standin_source_substitution_is_rejected_at_admission_and_reuse[D1_executor_source] | AssertionError [Q1]
FAILED tests/optim/test_m2_driver.py::test_synthetic_release_cannot_authorize_a_native_receipt | AssertionError [Q1]
FAILED tests/optim/test_m2_driver.py::test_late_alarm_and_exclusive_copy | AssertionError [Q1]
FAILED tests/optim/test_m2_driver.py::test_reconstruct_plan_through_original_inputs_without_oracle | AssertionError [Q1]
FAILED tests/optim/test_m2_driver.py::test_source_change_after_admission_and_alias_refused | AssertionError [Q1]
FAILED tests/optim/test_m2_driver.py::test_producer_checks_resist_self_consistent_report_edits[profile] | AssertionError [Q1]
FAILED tests/optim/test_m2_driver.py::test_producer_checks_resist_self_consistent_report_edits[sources] | AssertionError [Q1]
FAILED tests/optim/test_m2_driver.py::test_producer_checks_resist_self_consistent_report_edits[oracle] | AssertionError [Q1]
FAILED tests/optim/test_m2_driver.py::test_producer_checks_resist_self_consistent_report_edits[oracle-path] | AssertionError [Q1]
FAILED tests/optim/test_m2_driver.py::test_producer_checks_resist_self_consistent_report_edits[208] | AssertionError [Q1]
FAILED tests/optim/test_m2_driver.py::test_producer_checks_resist_self_consistent_report_edits[bed] | AssertionError [Q1]
FAILED tests/optim/test_m2_driver.py::test_producer_checks_resist_self_consistent_report_edits[snapshot] | AssertionError [Q1]
FAILED tests/optim/test_m2_driver.py::test_producer_checks_resist_self_consistent_report_edits[gate-name] | AssertionError [Q1]
FAILED tests/optim/test_m2_driver.py::test_producer_checks_resist_self_consistent_report_edits[validator-stop] | AssertionError [Q1]
FAILED tests/optim/test_m2_driver.py::test_producer_checks_resist_self_consistent_report_edits[validator-entry] | AssertionError [Q1]
FAILED tests/optim/test_m2_driver.py::test_producer_checks_resist_self_consistent_report_edits[not-checked] | AssertionError [Q1]
FAILED tests/optim/test_m2_driver.py::test_producer_checks_resist_self_consistent_report_edits[rate-basis] | AssertionError [Q1]
FAILED tests/optim/test_m2_driver.py::test_producer_checks_resist_self_consistent_report_edits[observed-void] | AssertionError [Q1]
FAILED tests/optim/test_m2_driver.py::test_interrupted_working_copy_never_becomes_final_and_a_retry_preserves_it | AssertionError [Q1]
FAILED tests/optim/test_m2_driver.py::test_workbook_parser_gets_original_checked_bytes | AssertionError [Q1]
FAILED tests/optim/test_m2_driver.py::test_run_specific_oracle_copy_chain[registration] | AssertionError [Q1]
FAILED tests/optim/test_m2_driver.py::test_run_specific_oracle_copy_chain[d1] | AssertionError [Q1]
FAILED tests/optim/test_m2_driver.py::test_run_specific_oracle_copy_chain[preflight-as-registration] | AssertionError [Q1]
FAILED tests/optim/test_m2_driver.py::test_pinned_source_inputs_reassemble_the_emitted_manifest[source_manifest] | AssertionError [Q1]
FAILED tests/optim/test_m2_driver.py::test_pinned_source_inputs_reassemble_the_emitted_manifest[completion] | AssertionError [Q1]
FAILED tests/optim/test_m2_driver.py::test_standin_registry_binding_uses_the_published_file | AssertionError [Q1]
FAILED tests/optim/test_m2_driver.py::test_retired_disabled_source_is_refused_even_if_both_hash_claims_match[False] | AssertionError [Q1]
FAILED tests/optim/test_m2_driver.py::test_retired_disabled_source_is_refused_even_if_both_hash_claims_match[True] | AssertionError [Q1]
FAILED tests/optim/test_m2_driver.py::test_registered_run3_custody_and_per_block_bounds_remain_independent[missing-host-uuid] | AssertionError [Q1]
FAILED tests/optim/test_m2_driver.py::test_registered_run3_custody_and_per_block_bounds_remain_independent[wrong-host-uuid] | AssertionError [Q1]
FAILED tests/optim/test_m2_driver.py::test_registered_run3_custody_and_per_block_bounds_remain_independent[wrong-version-uuid] | AssertionError [Q1]
FAILED tests/optim/test_m2_driver.py::test_registered_run3_custody_and_per_block_bounds_remain_independent[missing-registered-copy] | AssertionError [Q1]
FAILED tests/optim/test_m2_driver.py::test_registered_run3_custody_and_per_block_bounds_remain_independent[internal-as-registered] | AssertionError [Q1]
FAILED tests/optim/test_m2_driver.py::test_registered_run3_custody_and_per_block_bounds_remain_independent[inclusive-as-main] | AssertionError [Q1]
FAILED tests/optim/test_m2_driver.py::test_registered_run3_custody_and_per_block_bounds_remain_independent[disabled-profile] | AssertionError [Q1]
FAILED tests/optim/test_m2_driver.py::test_registered_run3_custody_and_per_block_bounds_remain_independent[changed-deadline] | AssertionError [Q1]
FAILED tests/optim/test_m2_driver.py::test_registered_run3_custody_and_per_block_bounds_remain_independent[canonical-registry] | AssertionError [Q1]
FAILED tests/optim/test_m2_driver.py::test_registered_run3_custody_and_per_block_bounds_remain_independent[changed-registry-pin] | AssertionError [Q1]
FAILED tests/optim/test_m2_first_e1_attempt3.py::test_third_science_and_m2_spend_the_same_c0_point_only_once | AssertionError [Q1]
FAILED tests/optim/test_m2_run4_evidence.py::test_run3_reader_retains_its_historical_reconstruction | AssertionError [Q1]
FAILED tests/optim/test_m2_run6_evidence.py::test_two_public_standin_purposes_preserve_d15_and_paid_accounting | AssertionError [Q1]
FAILED tests/optim/test_m2_run6_evidence.py::test_verified_host_declarations_do_not_import_historical_science_into_m2 | FileNotFoundError (WinError 3)
FAILED tests/optim/test_nominal_report.py::test_external_candidate_attempt_and_selection_retrievable_from_published_receipt | FileNotFoundError (WinError 3; path length 272)
FAILED tests/optim/test_nominal_report.py::test_rendered_native_conventions_from_a_real_f1_front_and_stored_w9_attempts[-2.5-True] | FileNotFoundError (WinError 3; path length 272)
FAILED tests/optim/test_nominal_report.py::test_rendered_native_conventions_from_a_real_f1_front_and_stored_w9_attempts[200.0-False] | FileNotFoundError (WinError 3; path length 272)
FAILED tests/optim/test_nominal_report.py::test_report_and_basis_show_the_estimate_bound_to_the_stored_study | FileNotFoundError (WinError 3; path length 544)
FAILED tests/optim/test_pareto_run.py::test_cli_reports_the_estimate_used_by_f2[verified] | FileNotFoundError (WinError 3; path length 554)
FAILED tests/optim/test_pareto_run.py::test_cli_reports_the_estimate_used_by_f2[research] | FileNotFoundError (WinError 3; path length 554)
FAILED tests/optim/test_scenario_evidence.py::test_distinct_source_and_target_receipt_survives_replacement | FileNotFoundError (WinError 3; path length 476)
FAILED tests/optim/test_scenario_evidence.py::test_all_three_tolerances_change_observed_feasibility_and_report_choices | FileNotFoundError (WinError 3; path length 474)
FAILED tests/optim/test_scenario_evidence.py::test_previous_native_receipt_is_retrievable_without_inheriting_old_acceptance | FileNotFoundError (WinError 3; path length 476)
FAILED tests/optim/test_scenario_evidence.py::test_qualified_study_keeps_its_original_bytes_through_portable_w9_receipt | FileNotFoundError (WinError 3; path length 480)
FAILED tests/optim/test_scenario_evidence.py::test_genuine_lost_cold_save_reports_only_its_ledger_subtotal_through_f2 | FileNotFoundError (WinError 3; path length 282)
FAILED tests/optim/test_scenario_evidence.py::test_received_legacy_time_binds_original_pre_run_code_and_ledger[567b0d5feb8dc8adca0cbb40ed920888e5f6ad1a663f281afb2d5a375b7ae637-0.4-e1_candidate-True] | FileNotFoundError (WinError 3; path length 498)
FAILED tests/optim/test_scenario_evidence.py::test_received_legacy_time_binds_original_pre_run_code_and_ledger[d9b81af864a84f755e9ea381429b651daef2faf0b21241f0310b3c1b2eb75cf9-0.4-e1_candidate-True] | FileNotFoundError (WinError 3; path length 498)
FAILED tests/optim/test_scenario_run.py::test_recost_from_reported_case_then_reuse_without_another_calculation | FileNotFoundError (WinError 3; path length 516)
FAILED tests/optim/test_scenario_run.py::test_normal_native_import_and_persistent_consumer_without_a_native_allowance | FileNotFoundError (WinError 3; path length 272)
FAILED tests/optim/test_scenario_run.py::test_conflicting_attempt_and_foreign_or_unknown_request_preserve_history | FileNotFoundError (WinError 3; path length 272)
FAILED tests/optim/test_scenario_run.py::test_old_front_refuses_a_newly_installed_presentation | FileNotFoundError (WinError 3; path length 272)
FAILED tests/optim/test_scenario_run.py::test_recover_interrupted_import_and_keep_first_observation | AssertionError [Q3]
FAILED tests/optim/test_scenario_run.py::test_subject_from_other_case_and_substituted_economics_are_not_reused | FileNotFoundError (WinError 3; path length 516)
FAILED tests/optim/test_scenario_run.py::test_time_release_covers_all_unassessed_tied_candidates | FileNotFoundError (WinError 3; path length 516)
FAILED tests/optim/test_scenario_run.py::test_matching_numerics_cannot_admit_a_substituted_first_economic_plan | FileNotFoundError (WinError 3; path length 516)
FAILED tests/optim/test_scenario_run.py::test_scoped_e2_reuse_needs_no_design_basis_or_second_assessment | FileNotFoundError (WinError 3; path length 516)
FAILED tests/optim/test_scenario_run.py::test_native_packet_cannot_become_two_measurements_and_distinct_run_is_retained | FileNotFoundError (WinError 3; path length 272)
FAILED tests/optim/test_scenario_run.py::test_interrupted_e2_has_item_time_and_only_unfinished_cost_on_retry | AssertionError [Q4]
FAILED tests/optim/test_scenario_run.py::test_pinned_packet_restoration_and_private_snapshot_survive_external_disappearance | FileNotFoundError (WinError 3; path length 272)
FAILED tests/optim/test_scenario_run.py::test_last_physical_recheck_preserves_sealed_attempt_after_replacement | FileNotFoundError (WinError 3; path length 516)
FAILED tests/optim/test_scenario_run.py::test_sealed_e2_with_interrupted_timing_keeps_its_charge_and_unknown_duration | AssertionError [Q5]
FAILED tests/optim/test_scenario_run.py::test_overlapping_native_import_retries_one_measured_source | FileNotFoundError (WinError 3; path length 272)
FAILED tests/optim/test_scenario_run.py::test_f2_and_offline_reuse_keep_an_unproven_old_e2_attempt_unassessed | FileNotFoundError (WinError 3; path length 272)
FAILED tests/optim/test_scenario_run.py::test_real_observer_through_phase_one_f1_native_inventory_w9_and_f2 | FileNotFoundError (WinError 3; path length 282)
FAILED tests/optim/test_scenario_run.py::test_dispatcher_reconstructs_full_study_binding_from_signed_tray_control | FileNotFoundError (WinError 3; path length 536)
ERROR tests/optim/test_capex_gap_reporting.py::test_w9_and_first_f2_refuse_c0_reassignment_after_a_proven_scope[same-bytes-another-path] | FileNotFoundError (WinError 3; path length 516)
ERROR tests/optim/test_capex_gap_reporting.py::test_w9_and_first_f2_refuse_c0_reassignment_after_a_proven_scope[different-bytes-and-path] | FileNotFoundError (WinError 3; path length 516)
ERROR tests/optim/test_capex_gap_reporting.py::test_first_f2_and_w9_read_relocated_w9_register_under_its_original_identity[all] | FileNotFoundError (WinError 3; path length 516)
ERROR tests/optim/test_capex_gap_reporting.py::test_first_f2_and_w9_read_relocated_w9_register_under_its_original_identity[digest] | FileNotFoundError (WinError 3; path length 516)
ERROR tests/optim/test_capex_gap_reporting.py::test_first_f2_and_w9_read_relocated_w9_register_under_its_original_identity[neither] | FileNotFoundError (WinError 3; path length 516)
ERROR tests/optim/test_capex_gap_reporting.py::test_unrelated_w9_scope_does_not_supply_register_evidence | FileNotFoundError (WinError 3; path length 516)
ERROR tests/optim/test_m2_first_e1_attempt2.py::test_original_handoff_refuses_a_replacement_tag | AssertionError [Q1]
ERROR tests/optim/test_m2_first_e1_attestation.py::test_exclusive_pin_and_each_historical_read_observe_run6 | AssertionError [Q1]
ERROR tests/optim/test_m2_first_e1_attestation.py::test_cannot_issue_from_unrelated_case_or_source[uuid] | AssertionError [Q1]
ERROR tests/optim/test_m2_first_e1_attestation.py::test_cannot_issue_from_unrelated_case_or_source[producer] | AssertionError [Q1]
ERROR tests/optim/test_m2_first_e1_attestation.py::test_cannot_issue_from_unrelated_case_or_source[byte_manifest] | AssertionError [Q1]
ERROR tests/optim/test_m2_first_e1_attestation.py::test_cannot_issue_from_unrelated_case_or_source[semantic_manifest] | AssertionError [Q1]
ERROR tests/optim/test_m2_first_e1_attestation.py::test_cannot_issue_from_unrelated_case_or_source[copy] | AssertionError [Q1]
ERROR tests/optim/test_m2_first_e1_attestation.py::test_pin_rejects_changed_artifact_or_directory[pin_path] | AssertionError [Q1]
ERROR tests/optim/test_m2_first_e1_attestation.py::test_pin_rejects_changed_artifact_or_directory[pin_digest] | AssertionError [Q1]
ERROR tests/optim/test_m2_first_e1_attestation.py::test_pin_rejects_changed_artifact_or_directory[alias] | AssertionError [Q1]
ERROR tests/optim/test_m2_first_e1_attestation.py::test_pin_rejects_changed_artifact_or_directory[copy] | AssertionError [Q1]
ERROR tests/optim/test_m2_first_e1_attestation.py::test_pin_rejects_changed_artifact_or_directory[content] | AssertionError [Q1]
ERROR tests/optim/test_m2_first_e1_attestation.py::test_pin_rejects_changed_artifact_or_directory[study] | AssertionError [Q1]
ERROR tests/optim/test_m2_first_e1_attestation.py::test_pin_rejects_changed_artifact_or_directory[inputs] | AssertionError [Q1]
ERROR tests/optim/test_m2_first_e1_attestation.py::test_pin_does_not_turn_malformed_or_foreign_content_into_authority[version] | AssertionError [Q1]
ERROR tests/optim/test_m2_first_e1_attestation.py::test_pin_does_not_turn_malformed_or_foreign_content_into_authority[purpose] | AssertionError [Q1]
ERROR tests/optim/test_m2_first_e1_attestation.py::test_pin_does_not_turn_malformed_or_foreign_content_into_authority[run6_registration_uuid] | AssertionError [Q1]
ERROR tests/optim/test_m2_first_e1_attestation.py::test_pin_does_not_turn_malformed_or_foreign_content_into_authority[base_case_id] | AssertionError [Q1]
ERROR tests/optim/test_m2_first_e1_attestation.py::test_pin_does_not_turn_malformed_or_foreign_content_into_authority[manifest_sha256] | AssertionError [Q1]
ERROR tests/optim/test_m2_first_e1_attestation.py::test_two_writers_and_interruption_never_overwrite_the_winner | AssertionError [Q1]
ERROR tests/optim/test_m2_first_e1_attestation.py::test_racing_final_even_after_staging_is_never_replaced | AssertionError [Q1]
ERROR tests/optim/test_m2_first_e1_attestation.py::test_refuses_existing_c0_history_before_issuance[ended] | AssertionError [Q1]
ERROR tests/optim/test_m2_first_e1_attestation.py::test_refuses_existing_c0_history_before_issuance[second] | AssertionError [Q1]
ERROR tests/optim/test_m2_first_e1_attestation.py::test_refuses_existing_c0_history_before_issuance[ledger] | AssertionError [Q1]
ERROR tests/optim/test_m2_first_e1_attestation.py::test_refuses_existing_c0_history_before_issuance[working] | AssertionError [Q1]
ERROR tests/optim/test_m2_first_e1_attestation.py::test_public_one_paid_first_only_and_cross_study_import_and_repeat_refused | AssertionError [Q1]
ERROR tests/optim/test_m2_first_e1_attestation.py::test_prior_ledger_after_issuance_blocks_precontact | AssertionError [Q1]
ERROR tests/optim/test_m2_first_e1_attestation.py::test_missing_published_file_cannot_mint_a_second_id | AssertionError [Q1]
ERROR tests/optim/test_m2_first_e1_attestation.py::test_crash_after_publication_never_admits_an_unclaimed_file | AssertionError [Q1]
ERROR tests/optim/test_m2_first_e1_attestation.py::test_ledger_inserted_after_preflight_is_rejected_under_its_lease | AssertionError [Q1]
ERROR tests/optim/test_m2_first_e1_attestation.py::test_issuance_requires_an_independent_original_c0_registration | AssertionError [Q1]
ERROR tests/optim/test_m2_first_e1_attestation.py::test_replacing_entire_study_cannot_mint_even_with_same_run_id[False] | AssertionError [Q1]
ERROR tests/optim/test_m2_first_e1_attestation.py::test_replacing_entire_study_cannot_mint_even_with_same_run_id[True] | AssertionError [Q1]
ERROR tests/optim/test_m2_first_e1_attestation.py::test_unrelated_input_name_preserves_ordinary_run6_public_evaluation | AssertionError [Q1]
ERROR tests/optim/test_m2_first_e1_attestation.py::test_paid_comparison_uses_freshly_audited_readings | AssertionError [Q1]
ERROR tests/optim/test_m2_first_e1_attestation.py::test_ordinary_c0_writer_cannot_enter_during_paid_evaluation_or_terminal_accounting | AssertionError [Q1]
ERROR tests/optim/test_m2_first_e1_driver.py::test_first_e1_public_owner_pays_once_and_separate_terminal_can_only_read | AssertionError [Q1]
ERROR tests/optim/test_m2_first_e1_driver.py::test_stale_or_foreign_context_and_tampered_producer_do_not_reach_a_session | AssertionError [Q1]
ERROR tests/optim/test_m2_first_e1_driver.py::test_raw_receipt_wrong_pin_and_closed_native_command_do_not_qualify | AssertionError [Q1]
ERROR tests/optim/test_m2_first_e1_driver.py::test_fixed_structure_refusal_keeps_no_paid_call | AssertionError [Q1]
ERROR tests/optim/test_m2_first_e1_driver.py::test_recovery_cap_evidence_identifies_the_observed_reset_event | AssertionError [Q1]
ERROR tests/optim/test_m2_first_e1_driver.py::test_session_must_be_the_registered_object_before_open_or_spend | AssertionError [Q1]
ERROR tests/optim/test_m2_first_e1_driver.py::test_changed_study_settings_cannot_qualify_or_spend[c0_fields] | AssertionError [Q1]
ERROR tests/optim/test_m2_first_e1_driver.py::test_changed_study_settings_cannot_qualify_or_spend[current_settings] | AssertionError [Q1]
ERROR tests/optim/test_m2_first_e1_driver.py::test_changed_study_settings_cannot_qualify_or_spend[settings_snapshot] | AssertionError [Q1]
ERROR tests/optim/test_m2_first_e1_driver.py::test_changed_study_settings_cannot_qualify_or_spend[workbook] | AssertionError [Q1]
ERROR tests/optim/test_m2_first_e1_driver.py::test_similar_material_objects_cannot_replace_the_single_authorized_grant | AssertionError [Q1]
ERROR tests/optim/test_m2_first_e1_driver.py::test_measured_heater_duty_difference_preserves_the_negative_paid_row | AssertionError [Q1]
ERROR tests/optim/test_m2_run6_evidence.py::test_each_endpoint_and_closed_owner_exit_must_match[child_exit-False] | AssertionError [Q1]
ERROR tests/optim/test_m2_run6_evidence.py::test_each_endpoint_and_closed_owner_exit_must_match[child_exit-11] | AssertionError [Q1]
ERROR tests/optim/test_m2_run6_evidence.py::test_each_endpoint_and_closed_owner_exit_must_match[child_exit-10] | AssertionError [Q1]
ERROR tests/optim/test_m2_run6_evidence.py::test_each_endpoint_and_closed_owner_exit_must_match[accepted_base-1] | AssertionError [Q1]
ERROR tests/optim/test_m2_run6_evidence.py::test_each_endpoint_and_closed_owner_exit_must_match[verified-1] | AssertionError [Q1]
ERROR tests/optim/test_m2_run6_evidence.py::test_each_endpoint_and_closed_owner_exit_must_match[registration_uuid-other] | AssertionError [Q1]
ERROR tests/optim/test_m2_run6_evidence.py::test_each_endpoint_and_closed_owner_exit_must_match[log_dir-unrelated] | AssertionError [Q1]
ERROR tests/optim/test_m2_run6_evidence.py::test_each_endpoint_and_closed_owner_exit_must_match[run-True] | AssertionError [Q1]
ERROR tests/optim/test_m2_run6_evidence.py::test_each_endpoint_and_closed_owner_exit_must_match[endpoints-value8] | AssertionError [Q1]
ERROR tests/optim/test_m2_run6_evidence.py::test_each_endpoint_and_closed_owner_exit_must_match[endpoints-value9] | AssertionError [Q1]
ERROR tests/optim/test_m2_run6_evidence.py::test_each_endpoint_and_closed_owner_exit_must_match[endpoints-value10] | AssertionError [Q1]
ERROR tests/optim/test_m2_run6_evidence.py::test_refuses_changed_absent_or_substituted_material[producer_report.json] | AssertionError [Q1]
ERROR tests/optim/test_m2_run6_evidence.py::test_refuses_changed_absent_or_substituted_material[reopened_report.json] | AssertionError [Q1]
ERROR tests/optim/test_m2_run6_evidence.py::test_refuses_changed_absent_or_substituted_material[d1_record.json] | AssertionError [Q1]
ERROR tests/optim/test_m2_run6_evidence.py::test_refuses_changed_absent_or_substituted_material[base.hsc] | AssertionError [Q1]
ERROR tests/optim/test_m2_run6_evidence.py::test_refuses_changed_absent_or_substituted_material[reopen_check.hsc] | AssertionError [Q1]
ERROR tests/optim/test_m2_run6_evidence.py::test_refuses_changed_absent_or_substituted_material[specification_exec.py] | AssertionError [Q1]
ERROR tests/optim/test_m2_run6_evidence.py::test_refuses_changed_absent_or_substituted_material[host_finish.json] | AssertionError [Q1]
ERROR tests/optim/test_m2_run6_evidence.py::test_refuses_changed_absent_or_substituted_material[hysys_com_facts.json] | AssertionError [Q1]
ERROR tests/optim/test_m2_run6_evidence.py::test_refuses_changed_absent_or_substituted_material[registration] | AssertionError [Q1]
ERROR tests/optim/test_m2_run6_evidence.py::test_only_producer_base_and_registered_inputs_can_supply_the_study | AssertionError [Q1]
ERROR tests/optim/test_m2_run6_evidence.py::test_audit_runs_while_consumed_files_are_held | AssertionError [Q1]
ERROR tests/optim/test_m2_run6_evidence.py::test_public_standin_folder_cannot_overlap_run6_archive | AssertionError [Q1]
ERROR tests/optim/test_m2_run6_evidence.py::test_producer_measurement_survives_distinct_passing_reopen | AssertionError [Q1]
ERROR tests/optim/test_m2_run6_evidence.py::test_returned_input_identity_cannot_be_reassigned_to_an_equal_workbook | AssertionError [Q1]
ERROR tests/optim/test_m2_run6_evidence.py::test_raw_batch_declaration_is_refused_before_access[other-parent] | AssertionError [Q1]
ERROR tests/optim/test_m2_run6_evidence.py::test_raw_batch_declaration_is_refused_before_access[unc] | AssertionError [Q1]
ERROR tests/optim/test_m2_run6_evidence.py::test_raw_batch_declaration_is_refused_before_access[foreign-name] | AssertionError [Q1]
ERROR tests/optim/test_m2_run6_evidence.py::test_historical_verdict_is_independent_of_downstream_plan_compatibility | AssertionError [Q1]
ERROR tests/optim/test_m2_run6_evidence.py::test_exact_run6_planner_editions[old-catalogue-old-capex-archived] | AssertionError [Q1]
ERROR tests/optim/test_m2_run6_evidence.py::test_exact_run6_planner_editions[old-catalogue-old-capex-published] | AssertionError [Q1]
ERROR tests/optim/test_m2_run6_evidence.py::test_exact_run6_planner_editions[old-catalogue-old-capex-first_e1] | AssertionError [Q1]
ERROR tests/optim/test_m2_run6_evidence.py::test_exact_run6_planner_editions[old-catalogue-study-capex-archived] | AssertionError [Q1]
ERROR tests/optim/test_m2_run6_evidence.py::test_exact_run6_planner_editions[old-catalogue-study-capex-published] | AssertionError [Q1]
ERROR tests/optim/test_m2_run6_evidence.py::test_exact_run6_planner_editions[old-catalogue-study-capex-first_e1] | AssertionError [Q1]
ERROR tests/optim/test_m2_run6_evidence.py::test_exact_run6_planner_editions[study-catalogue-old-capex-archived] | AssertionError [Q1]
ERROR tests/optim/test_m2_run6_evidence.py::test_exact_run6_planner_editions[study-catalogue-old-capex-published] | AssertionError [Q1]
ERROR tests/optim/test_m2_run6_evidence.py::test_exact_run6_planner_editions[study-catalogue-old-capex-first_e1] | AssertionError [Q1]
ERROR tests/optim/test_m2_run6_evidence.py::test_exact_run6_planner_editions[study-catalogue-study-capex-archived] | AssertionError [Q1]
ERROR tests/optim/test_m2_run6_evidence.py::test_exact_run6_planner_editions[study-catalogue-study-capex-published] | AssertionError [Q1]
ERROR tests/optim/test_m2_run6_evidence.py::test_exact_run6_planner_editions[study-catalogue-study-capex-first_e1] | AssertionError [Q1]
ERROR tests/optim/test_m2_run6_evidence.py::test_changed_run6_planner_source_prevents_reconstruction[altered] | AssertionError [Q1]
ERROR tests/optim/test_m2_run6_evidence.py::test_changed_run6_planner_source_prevents_reconstruction[unknown] | AssertionError [Q1]
ERROR tests/optim/test_m2_run6_evidence.py::test_changed_run6_planner_source_prevents_reconstruction[r6_wrong_source] | AssertionError [Q1]
ERROR tests/optim/test_m2_run6_evidence.py::test_changed_run6_planner_source_prevents_reconstruction[e1_wrong_source] | AssertionError [Q1]
ERROR tests/optim/test_m2_run6_evidence.py::test_changed_run6_planner_source_prevents_reconstruction[missing] | AssertionError [Q1]
ERROR tests/optim/test_m2_run6_evidence.py::test_a_later_unqualified_source_keeps_its_historical_verdict | AssertionError [Q1]
ERROR tests/optim/test_m2_run6_evidence.py::test_qualified_plan_digest_covers_types_fields_sequences_and_unordered_keys | AssertionError [Q1]
ERROR tests/optim/test_m2_run6_first_e1_material.py::test_host_handoff_keeps_whole_native_material_and_never_repeats_audit[qualify] | AssertionError [Q1]
ERROR tests/optim/test_m2_run6_first_e1_material.py::test_host_handoff_keeps_whole_native_material_and_never_repeats_audit[closeout] | AssertionError [Q1]
ERROR tests/optim/test_m2_run6_first_e1_material.py::test_serialized_receipt_or_lookalike_has_no_host_authority | AssertionError [Q1]
ERROR tests/optim/test_m2_run6_first_e1_material.py::test_only_registered_host_source_scope_and_loader[alias] | AssertionError [Q1]
ERROR tests/optim/test_m2_run6_first_e1_material.py::test_only_registered_host_source_scope_and_loader[program] | AssertionError [Q1]
ERROR tests/optim/test_m2_run6_first_e1_material.py::test_only_registered_host_source_scope_and_loader[loader] | AssertionError [Q1]
ERROR tests/optim/test_m2_run6_first_e1_material.py::test_only_registered_host_source_scope_and_loader[phase] | AssertionError [Q1]
ERROR tests/optim/test_m2_run6_first_e1_material.py::test_historical_exit_bytes_and_order_belong_to_this_audit[actual_exit-9] | AssertionError [Q1]
ERROR tests/optim/test_m2_run6_first_e1_material.py::test_historical_exit_bytes_and_order_belong_to_this_audit[actual_exit-False] | AssertionError [Q1]
ERROR tests/optim/test_m2_run6_first_e1_material.py::test_historical_exit_bytes_and_order_belong_to_this_audit[auditor_pid-0] | AssertionError [Q1]
ERROR tests/optim/test_m2_run6_first_e1_material.py::test_historical_exit_bytes_and_order_belong_to_this_audit[r6_host_sha256-eeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeee] | AssertionError [Q1]
ERROR tests/optim/test_m2_run6_first_e1_material.py::test_historical_exit_bytes_and_order_belong_to_this_audit[stdout_sha256-cccccccccccccccccccccccccccccccccccccccccccccccccccccccccccccccc] | AssertionError [Q1]
ERROR tests/optim/test_m2_run6_first_e1_material.py::test_historical_exit_bytes_and_order_belong_to_this_audit[observed_monotonic-49.99] | AssertionError [Q1]
ERROR tests/optim/test_m2_run6_first_e1_material.py::test_historical_exit_bytes_and_order_belong_to_this_audit[observed_monotonic-170.0] | AssertionError [Q1]
ERROR tests/optim/test_m2_run6_first_e1_material.py::test_historical_exit_bytes_and_order_belong_to_this_audit[registration_uuid-another] | AssertionError [Q1]
ERROR tests/optim/test_m2_run6_first_e1_material.py::test_different_complete_or_relabelled_witness_is_refused[observed] | AssertionError [Q1]
ERROR tests/optim/test_m2_run6_first_e1_material.py::test_different_complete_or_relabelled_witness_is_refused[stdout] | AssertionError [Q1]
ERROR tests/optim/test_m2_run6_first_e1_material.py::test_different_complete_or_relabelled_witness_is_refused[stdout_and_hash] | AssertionError [Q1]
ERROR tests/optim/test_m2_run6_first_e1_material.py::test_different_complete_or_relabelled_witness_is_refused[argument] | AssertionError [Q1]
ERROR tests/optim/test_m2_run6_first_e1_material.py::test_different_complete_or_relabelled_witness_is_refused[reservation] | AssertionError [Q1]
ERROR tests/optim/test_m2_run6_first_e1_material.py::test_different_complete_or_relabelled_witness_is_refused[permanent] | AssertionError [Q1]
ERROR tests/optim/test_m2_run6_first_e1_material.py::test_different_complete_or_relabelled_witness_is_refused[released_file] | AssertionError [Q1]
ERROR tests/optim/test_m2_run6_first_e1_material.py::test_different_complete_or_relabelled_witness_is_refused[log] | AssertionError [Q1]
ERROR tests/optim/test_m2_run6_first_e1_material.py::test_run6_inputs_still_match_the_pre_audit_custody[preparation] | AssertionError [Q1]
ERROR tests/optim/test_m2_run6_first_e1_material.py::test_run6_inputs_still_match_the_pre_audit_custody[worker] | AssertionError [Q1]
ERROR tests/optim/test_m2_run6_first_e1_material.py::test_run6_inputs_still_match_the_pre_audit_custody[actual] | AssertionError [Q1]
ERROR tests/optim/test_m2_run6_first_e1_material.py::test_run6_inputs_still_match_the_pre_audit_custody[same_bytes_new_file] | AssertionError [Q1]
ERROR tests/optim/test_m2_run6_first_e1_material.py::test_registered_context_must_survive_full_material_read | AssertionError [Q1]
ERROR tests/optim/test_m2_run6_first_e1_material.py::test_final_registered_manifest_read_counts_against_current_stage[119.999-qualify] | AssertionError [Q1]
ERROR tests/optim/test_m2_run6_first_e1_material.py::test_final_registered_manifest_read_counts_against_current_stage[119.999-closeout] | AssertionError [Q1]
ERROR tests/optim/test_m2_run6_first_e1_material.py::test_final_registered_manifest_read_counts_against_current_stage[120.0-qualify] | AssertionError [Q1]
ERROR tests/optim/test_m2_run6_first_e1_material.py::test_final_registered_manifest_read_counts_against_current_stage[120.0-closeout] | AssertionError [Q1]
ERROR tests/optim/test_m2_run6_first_e1_material.py::test_ordinary_public_material_still_invokes_its_own_audit | AssertionError [Q1]
```

### 5da8789, run 2 (with `-rfE --tb=line --basetemp=C:\work\t_c`): 9090 passed, 120 failed, 4 skipped, 135 errors

- Commit: 5da8789c48f13ebcdade599a9760a40d7a324ba3, the same commit as run 1 below. Run again because run 1 still shows the failures on long paths (the advising session's word through Haochen). `git status` of the run folder: detached at that commit and clean, before and after the run.
- C-R's marker `logs\notes_C\HYSYS_IN_USE_C-R.md`: absent at 20:06 UTC. No other Python process was running on machine C when the run started.
- `tools\bench\cs4_settings\optim_settings.xlsx`: it exists in the run folder at 5da8789, and git tracks it at that commit. It is also in the tree of 7446ff5. Checked at 20:07 UTC with `Test-Path`, `git ls-files` and `git cat-file -e`.
- Start: 2026-12-02 20:07:14 UTC. End: 2026-12-02 20:45:27 UTC. Both read from the clock by the command line.
- pytest's last line: `120 failed, 9090 passed, 4 skipped, 256 warnings, 135 errors in 2287.89s (0:38:07)`. Exit code 1.
- Against run 1 (the last result: the same commit, with pytest's default temp folder):
  - 192 tests fail or err in run 2 that passed in run 1; the list below marks them "new". 185 are in seven `test_m2_*` files (73 in `test_m2_driver.py`, 42 in `test_m2_run6_evidence.py`, 33 in `test_m2_run6_first_e1_material.py`, 30 in `test_m2_first_e1_attestation.py`, 5 in `test_m2_first_e1_driver.py`, 1 in `test_m2_first_e1_attempt2.py`, 1 in `test_m2_run4_evidence.py`), 4 in `test_full_study_store_regression_receipt.py` and 3 in `test_capex_evaluator_integration.py`.
  - 65 tests that failed or erred in run 1 do not in run 2: 33 in `test_nominal_report.py`, 15 in `test_pareto_run.py`, 12 in `test_scenario_run.py`, 3 in `test_capex_gap_reporting.py`, 1 in `test_scenario_evidence.py` and 1 in `test_run_search.py` (`test_a_flat_plain_base_end_to_end_through_f1_and_f2[True]`).
  - 20 fail or err in both runs, with another status or exception: 18 failed in run 1 (7 with `AssertionError`, 11 with `MissingSource`) and err at setup in run 2 with `AssertionError`; of the other 2, both failed in both runs, one went from `MissingSource` to `AssertionError` and one from `AssertionError` to `FileNotFoundError`.
- Where they are. All 255 (120 failed, 135 errors, all at setup) are in `tests\optim`. None is in `tests\paper`.

| File | Failed | Errors (at setup) |
|---|---|---|
| tests/optim/test_capex_evaluator_integration.py | 3 | |
| tests/optim/test_capex_gap_reporting.py | 2 | 6 |
| tests/optim/test_full_study_store_regression_receipt.py | 4 | |
| tests/optim/test_m2_deferred_run3.py | 3 | |
| tests/optim/test_m2_driver.py | 73 | |
| tests/optim/test_m2_first_e1_attempt2.py | | 1 |
| tests/optim/test_m2_first_e1_attempt3.py | 1 | |
| tests/optim/test_m2_first_e1_attestation.py | | 35 |
| tests/optim/test_m2_first_e1_driver.py | | 12 |
| tests/optim/test_m2_run4_evidence.py | 1 | |
| tests/optim/test_m2_run6_evidence.py | 2 | 48 |
| tests/optim/test_m2_run6_first_e1_material.py | | 33 |
| tests/optim/test_nominal_report.py | 4 | |
| tests/optim/test_pareto_run.py | 2 | |
| tests/optim/test_scenario_evidence.py | 7 | |
| tests/optim/test_scenario_run.py | 18 | |
| Total | 120 | 135 |

- The exception at the end: `AssertionError` 218 (89 failed, 129 errors), `FileNotFoundError` 37 (31 failed, 6 errors). No `MissingSource`.
- The `FileNotFoundError` codes: all 37 are WinError 3 (path not found). 36 of the messages name a path under `C:\work\t_c\`, 272 to 554 characters long; one names no path.
- The `AssertionError` texts: the first 200 characters of each, taken from the E lines of the final exception as `--tb=line` prints them (`\n` stands for a line break in the message). 212 of the 218 carry the same text, Q1. No test of run 1 ended with that text. The list below names the quote of each test.

```text
Q1 (212: 129 errors at setup, 83 failed at tests\optim\test_m2_driver.py:69): AssertionError: M2 test reached a protected original
Q2 (3: 3 failed at tests\optim\test_m2_deferred_run3.py:231): AssertionError: Traceback (most recent call last):\n  File "C:\work\wt_c_suites_run\tests\optim\test_m2_deferred_run3.py", line 15, in <module>\n    import pytest\nModuleNotFoundError: No module named
Q3 (1: 1 failed at tests\optim\test_scenario_run.py:402): AssertionError: Regex pattern did not match.\nExpected regex: 'fixture interruption'\nActual message: "[WinError 3] 系统找不到指定的路径。: 'C:\\\\work\\\\t_c\\\\test_recover_interrupted_impor0\\\\cs4_v12\\\\sea
Q4 (1: 1 failed at tests\optim\test_scenario_run.py:724): AssertionError: Regex pattern did not match.\nExpected regex: 'did not return'\nActual message: "[WinError 3] 系统找不到指定的路径。: 'C:\\\\work\\\\t_c\\\\test_interrupted_e2_has_item_t0\\\\cs4_v12\\\\search\\\
Q5 (1: 1 failed at tests\optim\test_scenario_run.py:829): AssertionError: Regex pattern did not match.\nExpected regex: 'completion time'\nActual message: "[WinError 3] 系统找不到指定的路径。: 'C:\\\\work\\\\t_c\\\\test_sealed_e2_with_interrupte0\\\\cs4_v12\\\\search\\
```

- Every failed test and every error, by its full name, with its exception, the quote of an `AssertionError`, and "new" where it passed in run 1:

```text
FAILED tests/optim/test_capex_evaluator_integration.py::test_public_first_e1_compares_only_the_shared_physical_measurements[historical] | AssertionError [Q1] | new
FAILED tests/optim/test_capex_evaluator_integration.py::test_public_first_e1_compares_only_the_shared_physical_measurements[purchase-specific] | AssertionError [Q1] | new
FAILED tests/optim/test_capex_evaluator_integration.py::test_public_m2_dispatches_full_study_and_classifies_only_shared_quantities | AssertionError [Q1] | new
FAILED tests/optim/test_capex_gap_reporting.py::test_legacy_w9_replays_a_sealed_assessment_after_a_later_gap | FileNotFoundError (WinError 3; path length 516)
FAILED tests/optim/test_capex_gap_reporting.py::test_a_gap_present_at_the_original_search_survives_w9_only_recovery | FileNotFoundError (WinError 3; path length 516)
FAILED tests/optim/test_full_study_store_regression_receipt.py::test_first_e1_interruption_at_atomic_publication[before] | AssertionError [Q1] | new
FAILED tests/optim/test_full_study_store_regression_receipt.py::test_first_e1_interruption_at_atomic_publication[after] | AssertionError [Q1] | new
FAILED tests/optim/test_full_study_store_regression_receipt.py::test_incomplete_first_e1_closes_its_failed_regression_in_the_same_write | AssertionError [Q1] | new
FAILED tests/optim/test_full_study_store_regression_receipt.py::test_search_reads_the_first_receipt_and_keeps_its_own_account_separate | AssertionError [Q1] | new
FAILED tests/optim/test_m2_deferred_run3.py::test_fresh_process_import_boundary[first-e1] | AssertionError [Q2]
FAILED tests/optim/test_m2_deferred_run3.py::test_fresh_process_import_boundary[verify-first] | AssertionError [Q2]
FAILED tests/optim/test_m2_deferred_run3.py::test_fresh_process_import_boundary[producer-first] | AssertionError [Q2]
FAILED tests/optim/test_m2_driver.py::test_admission_and_real_source_separation | AssertionError [Q1] | new
FAILED tests/optim/test_m2_driver.py::test_substitute_each_artifact_after_host_pinned_it[base.hsc] | AssertionError [Q1] | new
FAILED tests/optim/test_m2_driver.py::test_substitute_each_artifact_after_host_pinned_it[d1_record.json] | AssertionError [Q1] | new
FAILED tests/optim/test_m2_driver.py::test_substitute_each_artifact_after_host_pinned_it[match_report.json] | AssertionError [Q1] | new
FAILED tests/optim/test_m2_driver.py::test_substitute_each_artifact_after_host_pinned_it[validator_report.json] | AssertionError [Q1] | new
FAILED tests/optim/test_m2_driver.py::test_substitute_each_artifact_after_host_pinned_it[spec_manifest.json] | AssertionError [Q1] | new
FAILED tests/optim/test_m2_driver.py::test_substitute_each_artifact_after_host_pinned_it[gate_record.json] | AssertionError [Q1] | new
FAILED tests/optim/test_m2_driver.py::test_substitute_each_artifact_after_host_pinned_it[summary.json] | AssertionError [Q1] | new
FAILED tests/optim/test_m2_driver.py::test_substitute_each_artifact_after_host_pinned_it[run3.jsonl] | AssertionError [Q1] | new
FAILED tests/optim/test_m2_driver.py::test_host_exit_and_custody_are_independent[changes0] | AssertionError [Q1] | new
FAILED tests/optim/test_m2_driver.py::test_host_exit_and_custody_are_independent[changes1] | AssertionError [Q1] | new
FAILED tests/optim/test_m2_driver.py::test_host_exit_and_custody_are_independent[changes2] | AssertionError [Q1] | new
FAILED tests/optim/test_m2_driver.py::test_host_exit_and_custody_are_independent[changes3] | AssertionError [Q1] | new
FAILED tests/optim/test_m2_driver.py::test_host_exit_and_custody_are_independent[changes4] | AssertionError [Q1] | new
FAILED tests/optim/test_m2_driver.py::test_host_exit_and_custody_are_independent[changes5] | AssertionError [Q1] | new
FAILED tests/optim/test_m2_driver.py::test_host_exit_and_custody_are_independent[changes6] | AssertionError [Q1] | new
FAILED tests/optim/test_m2_driver.py::test_host_exit_and_custody_are_independent[changes7] | AssertionError [Q1] | new
FAILED tests/optim/test_m2_driver.py::test_semantic_conflict_refused_even_when_pinned[summary.json-route0-9] | AssertionError [Q1] | new
FAILED tests/optim/test_m2_driver.py::test_semantic_conflict_refused_even_when_pinned[summary.json-route1-False] | AssertionError [Q1] | new
FAILED tests/optim/test_m2_driver.py::test_semantic_conflict_refused_even_when_pinned[summary.json-route2-11] | AssertionError [Q1] | new
FAILED tests/optim/test_m2_driver.py::test_semantic_conflict_refused_even_when_pinned[summary.json-route3-value3] | AssertionError [Q1] | new
FAILED tests/optim/test_m2_driver.py::test_semantic_conflict_refused_even_when_pinned[summary.json-route4-3] | AssertionError [Q1] | new
FAILED tests/optim/test_m2_driver.py::test_semantic_conflict_refused_even_when_pinned[summary.json-route5-planned law] | AssertionError [Q1] | new
FAILED tests/optim/test_m2_driver.py::test_semantic_conflict_refused_even_when_pinned[summary.json-route6-value6] | AssertionError [Q1] | new
FAILED tests/optim/test_m2_driver.py::test_semantic_conflict_refused_even_when_pinned[summary.json-route7-value7] | AssertionError [Q1] | new
FAILED tests/optim/test_m2_driver.py::test_semantic_conflict_refused_even_when_pinned[d1_record.json-route8-held] | AssertionError [Q1] | new
FAILED tests/optim/test_m2_driver.py::test_semantic_conflict_refused_even_when_pinned[d1_record.json-route9--32767] | AssertionError [Q1] | new
FAILED tests/optim/test_m2_driver.py::test_semantic_conflict_refused_even_when_pinned[d1_record.json-route10-a different set] | AssertionError [Q1] | new
FAILED tests/optim/test_m2_driver.py::test_semantic_conflict_refused_even_when_pinned[match_report.json-route11-False] | AssertionError [Q1] | new
FAILED tests/optim/test_m2_driver.py::test_semantic_conflict_refused_even_when_pinned[validator_report.json-route12-unknown] | AssertionError [Q1] | new
FAILED tests/optim/test_m2_driver.py::test_semantic_conflict_refused_even_when_pinned[summary.json-route13-value13] | AssertionError [Q1] | new
FAILED tests/optim/test_m2_driver.py::test_semantic_conflict_refused_even_when_pinned[summary.json-route14-0] | AssertionError [Q1] | new
FAILED tests/optim/test_m2_driver.py::test_semantic_conflict_refused_even_when_pinned[validator_report.json-route15-value15] | AssertionError [Q1] | new
FAILED tests/optim/test_m2_driver.py::test_semantic_conflict_refused_even_when_pinned[match_report.json-route16--1] | AssertionError [Q1] | new
FAILED tests/optim/test_m2_driver.py::test_standin_source_substitution_is_rejected_at_admission_and_reuse[D1_planner_source] | AssertionError [Q1] | new
FAILED tests/optim/test_m2_driver.py::test_standin_source_substitution_is_rejected_at_admission_and_reuse[D1_executor_source] | AssertionError [Q1] | new
FAILED tests/optim/test_m2_driver.py::test_synthetic_release_cannot_authorize_a_native_receipt | AssertionError [Q1] | new
FAILED tests/optim/test_m2_driver.py::test_late_alarm_and_exclusive_copy | AssertionError [Q1] | new
FAILED tests/optim/test_m2_driver.py::test_reconstruct_plan_through_original_inputs_without_oracle | AssertionError [Q1] | new
FAILED tests/optim/test_m2_driver.py::test_source_change_after_admission_and_alias_refused | AssertionError [Q1] | new
FAILED tests/optim/test_m2_driver.py::test_producer_checks_resist_self_consistent_report_edits[profile] | AssertionError [Q1] | new
FAILED tests/optim/test_m2_driver.py::test_producer_checks_resist_self_consistent_report_edits[sources] | AssertionError [Q1] | new
FAILED tests/optim/test_m2_driver.py::test_producer_checks_resist_self_consistent_report_edits[oracle] | AssertionError [Q1] | new
FAILED tests/optim/test_m2_driver.py::test_producer_checks_resist_self_consistent_report_edits[oracle-path] | AssertionError [Q1] | new
FAILED tests/optim/test_m2_driver.py::test_producer_checks_resist_self_consistent_report_edits[208] | AssertionError [Q1] | new
FAILED tests/optim/test_m2_driver.py::test_producer_checks_resist_self_consistent_report_edits[bed] | AssertionError [Q1] | new
FAILED tests/optim/test_m2_driver.py::test_producer_checks_resist_self_consistent_report_edits[snapshot] | AssertionError [Q1] | new
FAILED tests/optim/test_m2_driver.py::test_producer_checks_resist_self_consistent_report_edits[gate-name] | AssertionError [Q1] | new
FAILED tests/optim/test_m2_driver.py::test_producer_checks_resist_self_consistent_report_edits[validator-stop] | AssertionError [Q1] | new
FAILED tests/optim/test_m2_driver.py::test_producer_checks_resist_self_consistent_report_edits[validator-entry] | AssertionError [Q1] | new
FAILED tests/optim/test_m2_driver.py::test_producer_checks_resist_self_consistent_report_edits[not-checked] | AssertionError [Q1] | new
FAILED tests/optim/test_m2_driver.py::test_producer_checks_resist_self_consistent_report_edits[rate-basis] | AssertionError [Q1] | new
FAILED tests/optim/test_m2_driver.py::test_producer_checks_resist_self_consistent_report_edits[observed-void] | AssertionError [Q1] | new
FAILED tests/optim/test_m2_driver.py::test_interrupted_working_copy_never_becomes_final_and_a_retry_preserves_it | AssertionError [Q1] | new
FAILED tests/optim/test_m2_driver.py::test_workbook_parser_gets_original_checked_bytes | AssertionError [Q1] | new
FAILED tests/optim/test_m2_driver.py::test_run_specific_oracle_copy_chain[registration] | AssertionError [Q1] | new
FAILED tests/optim/test_m2_driver.py::test_run_specific_oracle_copy_chain[d1] | AssertionError [Q1] | new
FAILED tests/optim/test_m2_driver.py::test_run_specific_oracle_copy_chain[preflight-as-registration] | AssertionError [Q1] | new
FAILED tests/optim/test_m2_driver.py::test_pinned_source_inputs_reassemble_the_emitted_manifest[source_manifest] | AssertionError [Q1] | new
FAILED tests/optim/test_m2_driver.py::test_pinned_source_inputs_reassemble_the_emitted_manifest[completion] | AssertionError [Q1] | new
FAILED tests/optim/test_m2_driver.py::test_standin_registry_binding_uses_the_published_file | AssertionError [Q1] | new
FAILED tests/optim/test_m2_driver.py::test_retired_disabled_source_is_refused_even_if_both_hash_claims_match[False] | AssertionError [Q1] | new
FAILED tests/optim/test_m2_driver.py::test_retired_disabled_source_is_refused_even_if_both_hash_claims_match[True] | AssertionError [Q1] | new
FAILED tests/optim/test_m2_driver.py::test_registered_run3_custody_and_per_block_bounds_remain_independent[missing-host-uuid] | AssertionError [Q1] | new
FAILED tests/optim/test_m2_driver.py::test_registered_run3_custody_and_per_block_bounds_remain_independent[wrong-host-uuid] | AssertionError [Q1] | new
FAILED tests/optim/test_m2_driver.py::test_registered_run3_custody_and_per_block_bounds_remain_independent[wrong-version-uuid] | AssertionError [Q1] | new
FAILED tests/optim/test_m2_driver.py::test_registered_run3_custody_and_per_block_bounds_remain_independent[missing-registered-copy] | AssertionError [Q1] | new
FAILED tests/optim/test_m2_driver.py::test_registered_run3_custody_and_per_block_bounds_remain_independent[internal-as-registered] | AssertionError [Q1] | new
FAILED tests/optim/test_m2_driver.py::test_registered_run3_custody_and_per_block_bounds_remain_independent[inclusive-as-main] | AssertionError [Q1] | new
FAILED tests/optim/test_m2_driver.py::test_registered_run3_custody_and_per_block_bounds_remain_independent[disabled-profile] | AssertionError [Q1] | new
FAILED tests/optim/test_m2_driver.py::test_registered_run3_custody_and_per_block_bounds_remain_independent[changed-deadline] | AssertionError [Q1] | new
FAILED tests/optim/test_m2_driver.py::test_registered_run3_custody_and_per_block_bounds_remain_independent[canonical-registry] | AssertionError [Q1] | new
FAILED tests/optim/test_m2_driver.py::test_registered_run3_custody_and_per_block_bounds_remain_independent[changed-registry-pin] | AssertionError [Q1] | new
FAILED tests/optim/test_m2_first_e1_attempt3.py::test_third_science_and_m2_spend_the_same_c0_point_only_once | AssertionError [Q1]
FAILED tests/optim/test_m2_run4_evidence.py::test_run3_reader_retains_its_historical_reconstruction | AssertionError [Q1] | new
FAILED tests/optim/test_m2_run6_evidence.py::test_two_public_standin_purposes_preserve_d15_and_paid_accounting | AssertionError [Q1]
FAILED tests/optim/test_m2_run6_evidence.py::test_verified_host_declarations_do_not_import_historical_science_into_m2 | FileNotFoundError (WinError 3)
FAILED tests/optim/test_nominal_report.py::test_external_candidate_attempt_and_selection_retrievable_from_published_receipt | FileNotFoundError (WinError 3; path length 272)
FAILED tests/optim/test_nominal_report.py::test_rendered_native_conventions_from_a_real_f1_front_and_stored_w9_attempts[-2.5-True] | FileNotFoundError (WinError 3; path length 272)
FAILED tests/optim/test_nominal_report.py::test_rendered_native_conventions_from_a_real_f1_front_and_stored_w9_attempts[200.0-False] | FileNotFoundError (WinError 3; path length 272)
FAILED tests/optim/test_nominal_report.py::test_report_and_basis_show_the_estimate_bound_to_the_stored_study | FileNotFoundError (WinError 3; path length 544)
FAILED tests/optim/test_pareto_run.py::test_cli_reports_the_estimate_used_by_f2[verified] | FileNotFoundError (WinError 3; path length 554)
FAILED tests/optim/test_pareto_run.py::test_cli_reports_the_estimate_used_by_f2[research] | FileNotFoundError (WinError 3; path length 554)
FAILED tests/optim/test_scenario_evidence.py::test_distinct_source_and_target_receipt_survives_replacement | FileNotFoundError (WinError 3; path length 476)
FAILED tests/optim/test_scenario_evidence.py::test_all_three_tolerances_change_observed_feasibility_and_report_choices | FileNotFoundError (WinError 3; path length 474)
FAILED tests/optim/test_scenario_evidence.py::test_previous_native_receipt_is_retrievable_without_inheriting_old_acceptance | FileNotFoundError (WinError 3; path length 476)
FAILED tests/optim/test_scenario_evidence.py::test_qualified_study_keeps_its_original_bytes_through_portable_w9_receipt | FileNotFoundError (WinError 3; path length 480)
FAILED tests/optim/test_scenario_evidence.py::test_genuine_lost_cold_save_reports_only_its_ledger_subtotal_through_f2 | FileNotFoundError (WinError 3; path length 282)
FAILED tests/optim/test_scenario_evidence.py::test_received_legacy_time_binds_original_pre_run_code_and_ledger[567b0d5feb8dc8adca0cbb40ed920888e5f6ad1a663f281afb2d5a375b7ae637-0.4-e1_candidate-True] | FileNotFoundError (WinError 3; path length 498)
FAILED tests/optim/test_scenario_evidence.py::test_received_legacy_time_binds_original_pre_run_code_and_ledger[d9b81af864a84f755e9ea381429b651daef2faf0b21241f0310b3c1b2eb75cf9-0.4-e1_candidate-True] | FileNotFoundError (WinError 3; path length 498)
FAILED tests/optim/test_scenario_run.py::test_recost_from_reported_case_then_reuse_without_another_calculation | FileNotFoundError (WinError 3; path length 516)
FAILED tests/optim/test_scenario_run.py::test_normal_native_import_and_persistent_consumer_without_a_native_allowance | FileNotFoundError (WinError 3; path length 272)
FAILED tests/optim/test_scenario_run.py::test_conflicting_attempt_and_foreign_or_unknown_request_preserve_history | FileNotFoundError (WinError 3; path length 272)
FAILED tests/optim/test_scenario_run.py::test_old_front_refuses_a_newly_installed_presentation | FileNotFoundError (WinError 3; path length 272)
FAILED tests/optim/test_scenario_run.py::test_recover_interrupted_import_and_keep_first_observation | AssertionError [Q3]
FAILED tests/optim/test_scenario_run.py::test_subject_from_other_case_and_substituted_economics_are_not_reused | FileNotFoundError (WinError 3; path length 516)
FAILED tests/optim/test_scenario_run.py::test_time_release_covers_all_unassessed_tied_candidates | FileNotFoundError (WinError 3; path length 516)
FAILED tests/optim/test_scenario_run.py::test_matching_numerics_cannot_admit_a_substituted_first_economic_plan | FileNotFoundError (WinError 3; path length 516)
FAILED tests/optim/test_scenario_run.py::test_scoped_e2_reuse_needs_no_design_basis_or_second_assessment | FileNotFoundError (WinError 3; path length 516)
FAILED tests/optim/test_scenario_run.py::test_native_packet_cannot_become_two_measurements_and_distinct_run_is_retained | FileNotFoundError (WinError 3; path length 272)
FAILED tests/optim/test_scenario_run.py::test_interrupted_e2_has_item_time_and_only_unfinished_cost_on_retry | AssertionError [Q4]
FAILED tests/optim/test_scenario_run.py::test_pinned_packet_restoration_and_private_snapshot_survive_external_disappearance | FileNotFoundError (WinError 3; path length 272)
FAILED tests/optim/test_scenario_run.py::test_last_physical_recheck_preserves_sealed_attempt_after_replacement | FileNotFoundError (WinError 3; path length 516)
FAILED tests/optim/test_scenario_run.py::test_sealed_e2_with_interrupted_timing_keeps_its_charge_and_unknown_duration | AssertionError [Q5]
FAILED tests/optim/test_scenario_run.py::test_overlapping_native_import_retries_one_measured_source | FileNotFoundError (WinError 3; path length 272)
FAILED tests/optim/test_scenario_run.py::test_f2_and_offline_reuse_keep_an_unproven_old_e2_attempt_unassessed | FileNotFoundError (WinError 3; path length 272)
FAILED tests/optim/test_scenario_run.py::test_real_observer_through_phase_one_f1_native_inventory_w9_and_f2 | FileNotFoundError (WinError 3; path length 282)
FAILED tests/optim/test_scenario_run.py::test_dispatcher_reconstructs_full_study_binding_from_signed_tray_control | FileNotFoundError (WinError 3; path length 536)
ERROR tests/optim/test_capex_gap_reporting.py::test_w9_and_first_f2_refuse_c0_reassignment_after_a_proven_scope[same-bytes-another-path] | FileNotFoundError (WinError 3; path length 516)
ERROR tests/optim/test_capex_gap_reporting.py::test_w9_and_first_f2_refuse_c0_reassignment_after_a_proven_scope[different-bytes-and-path] | FileNotFoundError (WinError 3; path length 516)
ERROR tests/optim/test_capex_gap_reporting.py::test_first_f2_and_w9_read_relocated_w9_register_under_its_original_identity[all] | FileNotFoundError (WinError 3; path length 516)
ERROR tests/optim/test_capex_gap_reporting.py::test_first_f2_and_w9_read_relocated_w9_register_under_its_original_identity[digest] | FileNotFoundError (WinError 3; path length 516)
ERROR tests/optim/test_capex_gap_reporting.py::test_first_f2_and_w9_read_relocated_w9_register_under_its_original_identity[neither] | FileNotFoundError (WinError 3; path length 516)
ERROR tests/optim/test_capex_gap_reporting.py::test_unrelated_w9_scope_does_not_supply_register_evidence | FileNotFoundError (WinError 3; path length 516)
ERROR tests/optim/test_m2_first_e1_attempt2.py::test_original_handoff_refuses_a_replacement_tag | AssertionError [Q1] | new
ERROR tests/optim/test_m2_first_e1_attestation.py::test_exclusive_pin_and_each_historical_read_observe_run6 | AssertionError [Q1] | new
ERROR tests/optim/test_m2_first_e1_attestation.py::test_cannot_issue_from_unrelated_case_or_source[uuid] | AssertionError [Q1] | new
ERROR tests/optim/test_m2_first_e1_attestation.py::test_cannot_issue_from_unrelated_case_or_source[producer] | AssertionError [Q1] | new
ERROR tests/optim/test_m2_first_e1_attestation.py::test_cannot_issue_from_unrelated_case_or_source[byte_manifest] | AssertionError [Q1] | new
ERROR tests/optim/test_m2_first_e1_attestation.py::test_cannot_issue_from_unrelated_case_or_source[semantic_manifest] | AssertionError [Q1] | new
ERROR tests/optim/test_m2_first_e1_attestation.py::test_cannot_issue_from_unrelated_case_or_source[copy] | AssertionError [Q1] | new
ERROR tests/optim/test_m2_first_e1_attestation.py::test_pin_rejects_changed_artifact_or_directory[pin_path] | AssertionError [Q1] | new
ERROR tests/optim/test_m2_first_e1_attestation.py::test_pin_rejects_changed_artifact_or_directory[pin_digest] | AssertionError [Q1] | new
ERROR tests/optim/test_m2_first_e1_attestation.py::test_pin_rejects_changed_artifact_or_directory[alias] | AssertionError [Q1] | new
ERROR tests/optim/test_m2_first_e1_attestation.py::test_pin_rejects_changed_artifact_or_directory[copy] | AssertionError [Q1] | new
ERROR tests/optim/test_m2_first_e1_attestation.py::test_pin_rejects_changed_artifact_or_directory[content] | AssertionError [Q1] | new
ERROR tests/optim/test_m2_first_e1_attestation.py::test_pin_rejects_changed_artifact_or_directory[study] | AssertionError [Q1] | new
ERROR tests/optim/test_m2_first_e1_attestation.py::test_pin_rejects_changed_artifact_or_directory[inputs] | AssertionError [Q1] | new
ERROR tests/optim/test_m2_first_e1_attestation.py::test_pin_does_not_turn_malformed_or_foreign_content_into_authority[version] | AssertionError [Q1] | new
ERROR tests/optim/test_m2_first_e1_attestation.py::test_pin_does_not_turn_malformed_or_foreign_content_into_authority[purpose] | AssertionError [Q1] | new
ERROR tests/optim/test_m2_first_e1_attestation.py::test_pin_does_not_turn_malformed_or_foreign_content_into_authority[run6_registration_uuid] | AssertionError [Q1] | new
ERROR tests/optim/test_m2_first_e1_attestation.py::test_pin_does_not_turn_malformed_or_foreign_content_into_authority[base_case_id] | AssertionError [Q1] | new
ERROR tests/optim/test_m2_first_e1_attestation.py::test_pin_does_not_turn_malformed_or_foreign_content_into_authority[manifest_sha256] | AssertionError [Q1] | new
ERROR tests/optim/test_m2_first_e1_attestation.py::test_two_writers_and_interruption_never_overwrite_the_winner | AssertionError [Q1] | new
ERROR tests/optim/test_m2_first_e1_attestation.py::test_racing_final_even_after_staging_is_never_replaced | AssertionError [Q1] | new
ERROR tests/optim/test_m2_first_e1_attestation.py::test_refuses_existing_c0_history_before_issuance[ended] | AssertionError [Q1] | new
ERROR tests/optim/test_m2_first_e1_attestation.py::test_refuses_existing_c0_history_before_issuance[second] | AssertionError [Q1] | new
ERROR tests/optim/test_m2_first_e1_attestation.py::test_refuses_existing_c0_history_before_issuance[ledger] | AssertionError [Q1] | new
ERROR tests/optim/test_m2_first_e1_attestation.py::test_refuses_existing_c0_history_before_issuance[working] | AssertionError [Q1] | new
ERROR tests/optim/test_m2_first_e1_attestation.py::test_public_one_paid_first_only_and_cross_study_import_and_repeat_refused | AssertionError [Q1]
ERROR tests/optim/test_m2_first_e1_attestation.py::test_prior_ledger_after_issuance_blocks_precontact | AssertionError [Q1] | new
ERROR tests/optim/test_m2_first_e1_attestation.py::test_missing_published_file_cannot_mint_a_second_id | AssertionError [Q1] | new
ERROR tests/optim/test_m2_first_e1_attestation.py::test_crash_after_publication_never_admits_an_unclaimed_file | AssertionError [Q1] | new
ERROR tests/optim/test_m2_first_e1_attestation.py::test_ledger_inserted_after_preflight_is_rejected_under_its_lease | AssertionError [Q1]
ERROR tests/optim/test_m2_first_e1_attestation.py::test_issuance_requires_an_independent_original_c0_registration | AssertionError [Q1] | new
ERROR tests/optim/test_m2_first_e1_attestation.py::test_replacing_entire_study_cannot_mint_even_with_same_run_id[False] | AssertionError [Q1] | new
ERROR tests/optim/test_m2_first_e1_attestation.py::test_replacing_entire_study_cannot_mint_even_with_same_run_id[True] | AssertionError [Q1] | new
ERROR tests/optim/test_m2_first_e1_attestation.py::test_unrelated_input_name_preserves_ordinary_run6_public_evaluation | AssertionError [Q1]
ERROR tests/optim/test_m2_first_e1_attestation.py::test_paid_comparison_uses_freshly_audited_readings | AssertionError [Q1]
ERROR tests/optim/test_m2_first_e1_attestation.py::test_ordinary_c0_writer_cannot_enter_during_paid_evaluation_or_terminal_accounting | AssertionError [Q1]
ERROR tests/optim/test_m2_first_e1_driver.py::test_first_e1_public_owner_pays_once_and_separate_terminal_can_only_read | AssertionError [Q1]
ERROR tests/optim/test_m2_first_e1_driver.py::test_stale_or_foreign_context_and_tampered_producer_do_not_reach_a_session | AssertionError [Q1]
ERROR tests/optim/test_m2_first_e1_driver.py::test_raw_receipt_wrong_pin_and_closed_native_command_do_not_qualify | AssertionError [Q1] | new
ERROR tests/optim/test_m2_first_e1_driver.py::test_fixed_structure_refusal_keeps_no_paid_call | AssertionError [Q1]
ERROR tests/optim/test_m2_first_e1_driver.py::test_recovery_cap_evidence_identifies_the_observed_reset_event | AssertionError [Q1]
ERROR tests/optim/test_m2_first_e1_driver.py::test_session_must_be_the_registered_object_before_open_or_spend | AssertionError [Q1]
ERROR tests/optim/test_m2_first_e1_driver.py::test_changed_study_settings_cannot_qualify_or_spend[c0_fields] | AssertionError [Q1] | new
ERROR tests/optim/test_m2_first_e1_driver.py::test_changed_study_settings_cannot_qualify_or_spend[current_settings] | AssertionError [Q1] | new
ERROR tests/optim/test_m2_first_e1_driver.py::test_changed_study_settings_cannot_qualify_or_spend[settings_snapshot] | AssertionError [Q1] | new
ERROR tests/optim/test_m2_first_e1_driver.py::test_changed_study_settings_cannot_qualify_or_spend[workbook] | AssertionError [Q1] | new
ERROR tests/optim/test_m2_first_e1_driver.py::test_similar_material_objects_cannot_replace_the_single_authorized_grant | AssertionError [Q1]
ERROR tests/optim/test_m2_first_e1_driver.py::test_measured_heater_duty_difference_preserves_the_negative_paid_row | AssertionError [Q1]
ERROR tests/optim/test_m2_run6_evidence.py::test_each_endpoint_and_closed_owner_exit_must_match[child_exit-False] | AssertionError [Q1] | new
ERROR tests/optim/test_m2_run6_evidence.py::test_each_endpoint_and_closed_owner_exit_must_match[child_exit-11] | AssertionError [Q1] | new
ERROR tests/optim/test_m2_run6_evidence.py::test_each_endpoint_and_closed_owner_exit_must_match[child_exit-10] | AssertionError [Q1] | new
ERROR tests/optim/test_m2_run6_evidence.py::test_each_endpoint_and_closed_owner_exit_must_match[accepted_base-1] | AssertionError [Q1] | new
ERROR tests/optim/test_m2_run6_evidence.py::test_each_endpoint_and_closed_owner_exit_must_match[verified-1] | AssertionError [Q1] | new
ERROR tests/optim/test_m2_run6_evidence.py::test_each_endpoint_and_closed_owner_exit_must_match[registration_uuid-other] | AssertionError [Q1] | new
ERROR tests/optim/test_m2_run6_evidence.py::test_each_endpoint_and_closed_owner_exit_must_match[log_dir-unrelated] | AssertionError [Q1] | new
ERROR tests/optim/test_m2_run6_evidence.py::test_each_endpoint_and_closed_owner_exit_must_match[run-True] | AssertionError [Q1] | new
ERROR tests/optim/test_m2_run6_evidence.py::test_each_endpoint_and_closed_owner_exit_must_match[endpoints-value8] | AssertionError [Q1] | new
ERROR tests/optim/test_m2_run6_evidence.py::test_each_endpoint_and_closed_owner_exit_must_match[endpoints-value9] | AssertionError [Q1] | new
ERROR tests/optim/test_m2_run6_evidence.py::test_each_endpoint_and_closed_owner_exit_must_match[endpoints-value10] | AssertionError [Q1] | new
ERROR tests/optim/test_m2_run6_evidence.py::test_refuses_changed_absent_or_substituted_material[producer_report.json] | AssertionError [Q1] | new
ERROR tests/optim/test_m2_run6_evidence.py::test_refuses_changed_absent_or_substituted_material[reopened_report.json] | AssertionError [Q1] | new
ERROR tests/optim/test_m2_run6_evidence.py::test_refuses_changed_absent_or_substituted_material[d1_record.json] | AssertionError [Q1] | new
ERROR tests/optim/test_m2_run6_evidence.py::test_refuses_changed_absent_or_substituted_material[base.hsc] | AssertionError [Q1] | new
ERROR tests/optim/test_m2_run6_evidence.py::test_refuses_changed_absent_or_substituted_material[reopen_check.hsc] | AssertionError [Q1] | new
ERROR tests/optim/test_m2_run6_evidence.py::test_refuses_changed_absent_or_substituted_material[specification_exec.py] | AssertionError [Q1] | new
ERROR tests/optim/test_m2_run6_evidence.py::test_refuses_changed_absent_or_substituted_material[host_finish.json] | AssertionError [Q1] | new
ERROR tests/optim/test_m2_run6_evidence.py::test_refuses_changed_absent_or_substituted_material[hysys_com_facts.json] | AssertionError [Q1] | new
ERROR tests/optim/test_m2_run6_evidence.py::test_refuses_changed_absent_or_substituted_material[registration] | AssertionError [Q1] | new
ERROR tests/optim/test_m2_run6_evidence.py::test_only_producer_base_and_registered_inputs_can_supply_the_study | AssertionError [Q1]
ERROR tests/optim/test_m2_run6_evidence.py::test_audit_runs_while_consumed_files_are_held | AssertionError [Q1] | new
ERROR tests/optim/test_m2_run6_evidence.py::test_public_standin_folder_cannot_overlap_run6_archive | AssertionError [Q1] | new
ERROR tests/optim/test_m2_run6_evidence.py::test_producer_measurement_survives_distinct_passing_reopen | AssertionError [Q1] | new
ERROR tests/optim/test_m2_run6_evidence.py::test_returned_input_identity_cannot_be_reassigned_to_an_equal_workbook | AssertionError [Q1] | new
ERROR tests/optim/test_m2_run6_evidence.py::test_raw_batch_declaration_is_refused_before_access[other-parent] | AssertionError [Q1] | new
ERROR tests/optim/test_m2_run6_evidence.py::test_raw_batch_declaration_is_refused_before_access[unc] | AssertionError [Q1] | new
ERROR tests/optim/test_m2_run6_evidence.py::test_raw_batch_declaration_is_refused_before_access[foreign-name] | AssertionError [Q1] | new
ERROR tests/optim/test_m2_run6_evidence.py::test_historical_verdict_is_independent_of_downstream_plan_compatibility | AssertionError [Q1]
ERROR tests/optim/test_m2_run6_evidence.py::test_exact_run6_planner_editions[old-catalogue-old-capex-archived] | AssertionError [Q1] | new
ERROR tests/optim/test_m2_run6_evidence.py::test_exact_run6_planner_editions[old-catalogue-old-capex-published] | AssertionError [Q1] | new
ERROR tests/optim/test_m2_run6_evidence.py::test_exact_run6_planner_editions[old-catalogue-old-capex-first_e1] | AssertionError [Q1]
ERROR tests/optim/test_m2_run6_evidence.py::test_exact_run6_planner_editions[old-catalogue-study-capex-archived] | AssertionError [Q1] | new
ERROR tests/optim/test_m2_run6_evidence.py::test_exact_run6_planner_editions[old-catalogue-study-capex-published] | AssertionError [Q1] | new
ERROR tests/optim/test_m2_run6_evidence.py::test_exact_run6_planner_editions[old-catalogue-study-capex-first_e1] | AssertionError [Q1] | new
ERROR tests/optim/test_m2_run6_evidence.py::test_exact_run6_planner_editions[study-catalogue-old-capex-archived] | AssertionError [Q1] | new
ERROR tests/optim/test_m2_run6_evidence.py::test_exact_run6_planner_editions[study-catalogue-old-capex-published] | AssertionError [Q1] | new
ERROR tests/optim/test_m2_run6_evidence.py::test_exact_run6_planner_editions[study-catalogue-old-capex-first_e1] | AssertionError [Q1] | new
ERROR tests/optim/test_m2_run6_evidence.py::test_exact_run6_planner_editions[study-catalogue-study-capex-archived] | AssertionError [Q1] | new
ERROR tests/optim/test_m2_run6_evidence.py::test_exact_run6_planner_editions[study-catalogue-study-capex-published] | AssertionError [Q1] | new
ERROR tests/optim/test_m2_run6_evidence.py::test_exact_run6_planner_editions[study-catalogue-study-capex-first_e1] | AssertionError [Q1]
ERROR tests/optim/test_m2_run6_evidence.py::test_changed_run6_planner_source_prevents_reconstruction[altered] | AssertionError [Q1] | new
ERROR tests/optim/test_m2_run6_evidence.py::test_changed_run6_planner_source_prevents_reconstruction[unknown] | AssertionError [Q1] | new
ERROR tests/optim/test_m2_run6_evidence.py::test_changed_run6_planner_source_prevents_reconstruction[r6_wrong_source] | AssertionError [Q1] | new
ERROR tests/optim/test_m2_run6_evidence.py::test_changed_run6_planner_source_prevents_reconstruction[e1_wrong_source] | AssertionError [Q1]
ERROR tests/optim/test_m2_run6_evidence.py::test_changed_run6_planner_source_prevents_reconstruction[missing] | AssertionError [Q1] | new
ERROR tests/optim/test_m2_run6_evidence.py::test_a_later_unqualified_source_keeps_its_historical_verdict | AssertionError [Q1]
ERROR tests/optim/test_m2_run6_evidence.py::test_qualified_plan_digest_covers_types_fields_sequences_and_unordered_keys | AssertionError [Q1] | new
ERROR tests/optim/test_m2_run6_first_e1_material.py::test_host_handoff_keeps_whole_native_material_and_never_repeats_audit[qualify] | AssertionError [Q1] | new
ERROR tests/optim/test_m2_run6_first_e1_material.py::test_host_handoff_keeps_whole_native_material_and_never_repeats_audit[closeout] | AssertionError [Q1] | new
ERROR tests/optim/test_m2_run6_first_e1_material.py::test_serialized_receipt_or_lookalike_has_no_host_authority | AssertionError [Q1] | new
ERROR tests/optim/test_m2_run6_first_e1_material.py::test_only_registered_host_source_scope_and_loader[alias] | AssertionError [Q1] | new
ERROR tests/optim/test_m2_run6_first_e1_material.py::test_only_registered_host_source_scope_and_loader[program] | AssertionError [Q1] | new
ERROR tests/optim/test_m2_run6_first_e1_material.py::test_only_registered_host_source_scope_and_loader[loader] | AssertionError [Q1] | new
ERROR tests/optim/test_m2_run6_first_e1_material.py::test_only_registered_host_source_scope_and_loader[phase] | AssertionError [Q1] | new
ERROR tests/optim/test_m2_run6_first_e1_material.py::test_historical_exit_bytes_and_order_belong_to_this_audit[actual_exit-9] | AssertionError [Q1] | new
ERROR tests/optim/test_m2_run6_first_e1_material.py::test_historical_exit_bytes_and_order_belong_to_this_audit[actual_exit-False] | AssertionError [Q1] | new
ERROR tests/optim/test_m2_run6_first_e1_material.py::test_historical_exit_bytes_and_order_belong_to_this_audit[auditor_pid-0] | AssertionError [Q1] | new
ERROR tests/optim/test_m2_run6_first_e1_material.py::test_historical_exit_bytes_and_order_belong_to_this_audit[r6_host_sha256-eeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeee] | AssertionError [Q1] | new
ERROR tests/optim/test_m2_run6_first_e1_material.py::test_historical_exit_bytes_and_order_belong_to_this_audit[stdout_sha256-cccccccccccccccccccccccccccccccccccccccccccccccccccccccccccccccc] | AssertionError [Q1] | new
ERROR tests/optim/test_m2_run6_first_e1_material.py::test_historical_exit_bytes_and_order_belong_to_this_audit[observed_monotonic-49.99] | AssertionError [Q1] | new
ERROR tests/optim/test_m2_run6_first_e1_material.py::test_historical_exit_bytes_and_order_belong_to_this_audit[observed_monotonic-170.0] | AssertionError [Q1] | new
ERROR tests/optim/test_m2_run6_first_e1_material.py::test_historical_exit_bytes_and_order_belong_to_this_audit[registration_uuid-another] | AssertionError [Q1] | new
ERROR tests/optim/test_m2_run6_first_e1_material.py::test_different_complete_or_relabelled_witness_is_refused[observed] | AssertionError [Q1] | new
ERROR tests/optim/test_m2_run6_first_e1_material.py::test_different_complete_or_relabelled_witness_is_refused[stdout] | AssertionError [Q1] | new
ERROR tests/optim/test_m2_run6_first_e1_material.py::test_different_complete_or_relabelled_witness_is_refused[stdout_and_hash] | AssertionError [Q1] | new
ERROR tests/optim/test_m2_run6_first_e1_material.py::test_different_complete_or_relabelled_witness_is_refused[argument] | AssertionError [Q1] | new
ERROR tests/optim/test_m2_run6_first_e1_material.py::test_different_complete_or_relabelled_witness_is_refused[reservation] | AssertionError [Q1] | new
ERROR tests/optim/test_m2_run6_first_e1_material.py::test_different_complete_or_relabelled_witness_is_refused[permanent] | AssertionError [Q1] | new
ERROR tests/optim/test_m2_run6_first_e1_material.py::test_different_complete_or_relabelled_witness_is_refused[released_file] | AssertionError [Q1] | new
ERROR tests/optim/test_m2_run6_first_e1_material.py::test_different_complete_or_relabelled_witness_is_refused[log] | AssertionError [Q1] | new
ERROR tests/optim/test_m2_run6_first_e1_material.py::test_run6_inputs_still_match_the_pre_audit_custody[preparation] | AssertionError [Q1] | new
ERROR tests/optim/test_m2_run6_first_e1_material.py::test_run6_inputs_still_match_the_pre_audit_custody[worker] | AssertionError [Q1] | new
ERROR tests/optim/test_m2_run6_first_e1_material.py::test_run6_inputs_still_match_the_pre_audit_custody[actual] | AssertionError [Q1] | new
ERROR tests/optim/test_m2_run6_first_e1_material.py::test_run6_inputs_still_match_the_pre_audit_custody[same_bytes_new_file] | AssertionError [Q1] | new
ERROR tests/optim/test_m2_run6_first_e1_material.py::test_registered_context_must_survive_full_material_read | AssertionError [Q1] | new
ERROR tests/optim/test_m2_run6_first_e1_material.py::test_final_registered_manifest_read_counts_against_current_stage[119.999-qualify] | AssertionError [Q1] | new
ERROR tests/optim/test_m2_run6_first_e1_material.py::test_final_registered_manifest_read_counts_against_current_stage[119.999-closeout] | AssertionError [Q1] | new
ERROR tests/optim/test_m2_run6_first_e1_material.py::test_final_registered_manifest_read_counts_against_current_stage[120.0-qualify] | AssertionError [Q1] | new
ERROR tests/optim/test_m2_run6_first_e1_material.py::test_final_registered_manifest_read_counts_against_current_stage[120.0-closeout] | AssertionError [Q1] | new
ERROR tests/optim/test_m2_run6_first_e1_material.py::test_ordinary_public_material_still_invokes_its_own_audit | AssertionError [Q1] | new
```

- Five of the 135 errors, added at 21:35 UTC on the advising session's word through Haochen (about 21:30): one from each of the five `test_m2_*` files that have errors, with the exception class and the first line pytest prints for it. In this pytest's line mode an error at setup prints its header and this one line, with no file and line of its own. The 83 failures with the same text end at `tests\optim\test_m2_driver.py:69`, which holds `raise AssertionError("M2 test reached a protected original")` (`git grep` at 5da8789).

```text
tests/optim/test_m2_first_e1_attempt2.py::test_original_handoff_refuses_a_replacement_tag
    error at setup | AssertionError | AssertionError: M2 test reached a protected original
tests/optim/test_m2_first_e1_attestation.py::test_exclusive_pin_and_each_historical_read_observe_run6
    error at setup | AssertionError | AssertionError: M2 test reached a protected original
tests/optim/test_m2_first_e1_driver.py::test_first_e1_public_owner_pays_once_and_separate_terminal_can_only_read
    error at setup | AssertionError | AssertionError: M2 test reached a protected original
tests/optim/test_m2_run6_evidence.py::test_each_endpoint_and_closed_owner_exit_must_match[child_exit-False]
    error at setup | AssertionError | AssertionError: M2 test reached a protected original
tests/optim/test_m2_run6_first_e1_material.py::test_host_handoff_keeps_whole_native_material_and_never_repeats_audit[qualify]
    error at setup | AssertionError | AssertionError: M2 test reached a protected original
```

  All 129 errors in these five files print this same line (1 in `test_m2_first_e1_attempt2.py`, 35 in `test_m2_first_e1_attestation.py`, 12 in `test_m2_first_e1_driver.py`, 48 in `test_m2_run6_evidence.py`, 33 in `test_m2_run6_first_e1_material.py`). The other 6 errors are the 6 of run 1, in `tests/optim/test_capex_gap_reporting.py`. Each is a `FileNotFoundError` whose first line begins `FileNotFoundError: [WinError 3] 系统找不到指定的路径。: 'C:\\work\\t_c\\test_w9_and_first_f2_refuse_c00\\cs4_v12\\search\\` (first of them; its path is 516 characters long).

### 5da8789 (run 1): 9217 passed, 122 failed, 4 skipped, 6 errors

- Commit: 5da8789c48f13ebcdade599a9760a40d7a324ba3, the head of `sprint/int-gen-1` at 19:08 UTC (the build of Wed 2 Dec, 18:12). `git status` of the run folder: detached at that commit and clean, before and after the run.
- C-R's marker `logs\notes_C\HYSYS_IN_USE_C-R.md`: absent at 19:08 UTC. When the run started, C-R's own test files (`tests/optim/test_run_case.py` and others) were running from C-R's checkout on this machine.
- Start: 2026-12-02 19:08:45 UTC. End: 2026-12-02 19:46:08 UTC. Both read from the clock by the command line.
- pytest's last line: `122 failed, 9217 passed, 4 skipped, 256 warnings, 6 errors in 2237.49s (0:37:17)`. Exit code 1.
- New failed tests against the last result (7446ff5): none. The 6 errors are the same 6 as at 7446ff5.
- Failed at 7446ff5 and not in this list: 58. They are 7 in `test_a4_correction.py` (all of that file's 7), 1 in `test_agents_e2e.py` (its 1) and 50 in `test_run_search.py` (all of its 51 but `test_a_flat_plain_base_end_to_end_through_f1_and_f2[True]`). The 39 test functions behind them are still in their files at 5da8789 (checked with `git grep`).
- Where they are. All 128 (122 failed, 6 errors) are in `tests\optim`. None is in `tests\paper`. 24 of the 122 are in the five `test_m2_*` files.

| File | Failed | Errors (at setup) |
|---|---|---|
| tests/optim/test_capex_gap_reporting.py | 5 | 6 |
| tests/optim/test_m2_deferred_run3.py | 3 | |
| tests/optim/test_m2_first_e1_attempt3.py | 1 | |
| tests/optim/test_m2_first_e1_attestation.py | 5 | |
| tests/optim/test_m2_first_e1_driver.py | 7 | |
| tests/optim/test_m2_run6_evidence.py | 8 | |
| tests/optim/test_nominal_report.py | 37 | |
| tests/optim/test_pareto_run.py | 17 | |
| tests/optim/test_run_search.py | 1 | |
| tests/optim/test_scenario_evidence.py | 8 | |
| tests/optim/test_scenario_run.py | 30 | |
| Total | 122 | 6 |

- The exception at the end of each traceback: `FileNotFoundError` 100, `AssertionError` 16, `MissingSource` 12. The `FileNotFoundError` codes are the same as at 7446ff5 (WinError 3 95, Errno 2 2, WinError 206 1, two tests with two codes), and 99 of these messages again name a path under pytest's temp folder `C:\Users\JSP\AppData\Local\Temp\pytest-of-JSP\`, 251 to 568 characters long.
- Every failed test and every error, by its full name, with the exception at the end of its traceback:

```text
FAILED tests/optim/test_capex_gap_reporting.py::test_f2_and_w9_identify_the_same_search_register_and_replay_it | FileNotFoundError (WinError 3)
FAILED tests/optim/test_capex_gap_reporting.py::test_later_gap_in_an_unpinned_run_root_cannot_establish_search_evidence | FileNotFoundError (WinError 3)
FAILED tests/optim/test_capex_gap_reporting.py::test_legacy_no_gap_still_reports_and_refuses_a_later_addition | FileNotFoundError (WinError 3)
FAILED tests/optim/test_capex_gap_reporting.py::test_legacy_w9_replays_a_sealed_assessment_after_a_later_gap | FileNotFoundError (WinError 3)
FAILED tests/optim/test_capex_gap_reporting.py::test_a_gap_present_at_the_original_search_survives_w9_only_recovery | FileNotFoundError (WinError 3)
FAILED tests/optim/test_m2_deferred_run3.py::test_fresh_process_import_boundary[first-e1] | AssertionError
FAILED tests/optim/test_m2_deferred_run3.py::test_fresh_process_import_boundary[verify-first] | AssertionError
FAILED tests/optim/test_m2_deferred_run3.py::test_fresh_process_import_boundary[producer-first] | AssertionError
FAILED tests/optim/test_m2_first_e1_attempt3.py::test_third_science_and_m2_spend_the_same_c0_point_only_once | MissingSource
FAILED tests/optim/test_m2_first_e1_attestation.py::test_public_one_paid_first_only_and_cross_study_import_and_repeat_refused | AssertionError
FAILED tests/optim/test_m2_first_e1_attestation.py::test_ledger_inserted_after_preflight_is_rejected_under_its_lease | AssertionError
FAILED tests/optim/test_m2_first_e1_attestation.py::test_unrelated_input_name_preserves_ordinary_run6_public_evaluation | AssertionError
FAILED tests/optim/test_m2_first_e1_attestation.py::test_paid_comparison_uses_freshly_audited_readings | AssertionError
FAILED tests/optim/test_m2_first_e1_attestation.py::test_ordinary_c0_writer_cannot_enter_during_paid_evaluation_or_terminal_accounting | AssertionError
FAILED tests/optim/test_m2_first_e1_driver.py::test_first_e1_public_owner_pays_once_and_separate_terminal_can_only_read | MissingSource
FAILED tests/optim/test_m2_first_e1_driver.py::test_stale_or_foreign_context_and_tampered_producer_do_not_reach_a_session | MissingSource
FAILED tests/optim/test_m2_first_e1_driver.py::test_fixed_structure_refusal_keeps_no_paid_call | MissingSource
FAILED tests/optim/test_m2_first_e1_driver.py::test_recovery_cap_evidence_identifies_the_observed_reset_event | MissingSource
FAILED tests/optim/test_m2_first_e1_driver.py::test_session_must_be_the_registered_object_before_open_or_spend | MissingSource
FAILED tests/optim/test_m2_first_e1_driver.py::test_similar_material_objects_cannot_replace_the_single_authorized_grant | MissingSource
FAILED tests/optim/test_m2_first_e1_driver.py::test_measured_heater_duty_difference_preserves_the_negative_paid_row | MissingSource
FAILED tests/optim/test_m2_run6_evidence.py::test_only_producer_base_and_registered_inputs_can_supply_the_study | MissingSource
FAILED tests/optim/test_m2_run6_evidence.py::test_two_public_standin_purposes_preserve_d15_and_paid_accounting | AssertionError
FAILED tests/optim/test_m2_run6_evidence.py::test_verified_host_declarations_do_not_import_historical_science_into_m2 | FileNotFoundError (WinError 3)
FAILED tests/optim/test_m2_run6_evidence.py::test_historical_verdict_is_independent_of_downstream_plan_compatibility | MissingSource
FAILED tests/optim/test_m2_run6_evidence.py::test_exact_run6_planner_editions[old-catalogue-old-capex-first_e1] | MissingSource
FAILED tests/optim/test_m2_run6_evidence.py::test_exact_run6_planner_editions[study-catalogue-study-capex-first_e1] | MissingSource
FAILED tests/optim/test_m2_run6_evidence.py::test_changed_run6_planner_source_prevents_reconstruction[e1_wrong_source] | AssertionError
FAILED tests/optim/test_m2_run6_evidence.py::test_a_later_unqualified_source_keeps_its_historical_verdict | AssertionError
FAILED tests/optim/test_nominal_report.py::test_f1_to_f2_finished_report_with_measured_pairs[0] | FileNotFoundError (WinError 3)
FAILED tests/optim/test_nominal_report.py::test_f1_to_f2_finished_report_with_measured_pairs[1] | FileNotFoundError (WinError 3)
FAILED tests/optim/test_nominal_report.py::test_f1_to_f2_finished_report_with_measured_pairs[2] | FileNotFoundError (WinError 3)
FAILED tests/optim/test_nominal_report.py::test_pre_phase_one_no_reference | FileNotFoundError (WinError 3)
FAILED tests/optim/test_nominal_report.py::test_stale_f1_delivery_or_changed_ledger_cannot_replace_report | FileNotFoundError (WinError 3)
FAILED tests/optim/test_nominal_report.py::test_report_only_finance_rerender_costs_no_solve_or_change_to_f1 | FileNotFoundError (WinError 3)
FAILED tests/optim/test_nominal_report.py::test_foreign_cold_metrics_cannot_be_rendered_with_true_index | FileNotFoundError (WinError 3)
FAILED tests/optim/test_nominal_report.py::test_w9_matrix_is_content_addressed_and_weight_rerender_preserves_it | FileNotFoundError (WinError 3)
FAILED tests/optim/test_nominal_report.py::test_aggregate_only_historical_report_uses_f1_producing_identity | FileNotFoundError (WinError 3)
FAILED tests/optim/test_nominal_report.py::test_reopened_terminal_with_no_new_rows_cannot_publish_a_finished_report | FileNotFoundError (WinError 3)
FAILED tests/optim/test_nominal_report.py::test_external_candidate_attempt_and_selection_retrievable_from_published_receipt | FileNotFoundError (WinError 206)
FAILED tests/optim/test_nominal_report.py::test_unknown_verified_emission_breakdown_remains_unknown_in_published_report | FileNotFoundError (WinError 3)
FAILED tests/optim/test_nominal_report.py::test_unresolved_fronts_retain_the_actual_e3_pair_evidence[insufficient_calibration] | FileNotFoundError (WinError 3)
FAILED tests/optim/test_nominal_report.py::test_unresolved_fronts_retain_the_actual_e3_pair_evidence[estimator_sensitive] | FileNotFoundError (WinError 3)
FAILED tests/optim/test_nominal_report.py::test_unresolved_fronts_retain_the_actual_e3_pair_evidence[incomplete_evidence] | FileNotFoundError (WinError 3)
FAILED tests/optim/test_nominal_report.py::test_report_status_distinguishes_an_old_intact_bundle_from_new_front_and_retry | FileNotFoundError (WinError 3)
FAILED tests/optim/test_nominal_report.py::test_bound_prior_sources_survive_a_later_base_and_reject_unrelated_current_inputs | FileNotFoundError (WinError 3)
FAILED tests/optim/test_nominal_report.py::test_direct_historical_source_bytes_require_independent_producing_pins | FileNotFoundError (WinError 3)
FAILED tests/optim/test_nominal_report.py::test_rendered_native_conventions_from_a_real_f1_front_and_stored_w9_attempts[-2.5-True] | FileNotFoundError (WinError 3)
FAILED tests/optim/test_nominal_report.py::test_rendered_native_conventions_from_a_real_f1_front_and_stored_w9_attempts[200.0-False] | FileNotFoundError (WinError 3)
FAILED tests/optim/test_nominal_report.py::test_recheck_only_relevant_c0_claims_at_the_report_commit[producer_base_key] | FileNotFoundError (WinError 3)
FAILED tests/optim/test_nominal_report.py::test_recheck_only_relevant_c0_claims_at_the_report_commit[selected_snapshot] | FileNotFoundError (WinError 3)
FAILED tests/optim/test_nominal_report.py::test_recheck_only_relevant_c0_claims_at_the_report_commit[unrelated_invocation] | FileNotFoundError (WinError 3)
FAILED tests/optim/test_nominal_report.py::test_c0_can_replace_its_manifest_while_f2_reads_the_open_generation | FileNotFoundError (WinError 3)
FAILED tests/optim/test_nominal_report.py::test_archived_legacy_sources_remain_available_on_a_frozen_weight_only_presentation | FileNotFoundError (WinError 3)
FAILED tests/optim/test_nominal_report.py::test_report_status_rechecks_original_case_with_intact_delivered_copies[replaced] | FileNotFoundError (WinError 3)
FAILED tests/optim/test_nominal_report.py::test_report_status_rechecks_original_case_with_intact_delivered_copies[missing] | FileNotFoundError (WinError 3)
FAILED tests/optim/test_nominal_report.py::test_report_status_rechecks_original_case_with_intact_delivered_copies[earlier_receipt] | FileNotFoundError (WinError 3)
FAILED tests/optim/test_nominal_report.py::test_actual_report_names_weight_convention_and_arithmetic_coverage | FileNotFoundError (WinError 3)
FAILED tests/optim/test_nominal_report.py::test_regular_report_lists_every_linear_only_subject_and_affected_objective | FileNotFoundError (WinError 3)
FAILED tests/optim/test_nominal_report.py::test_cold_negative_slack_keeps_its_sign_and_units_at_zero_official_width | FileNotFoundError (WinError 3)
FAILED tests/optim/test_nominal_report.py::test_report_and_basis_show_the_estimate_bound_to_the_stored_study | FileNotFoundError (WinError 3)
FAILED tests/optim/test_nominal_report.py::test_reactor_shell_pair_survives_missing_plant_capex_and_no_front[representative] | FileNotFoundError (WinError 3)
FAILED tests/optim/test_nominal_report.py::test_reactor_shell_pair_survives_missing_plant_capex_and_no_front[historical] | FileNotFoundError (WinError 3)
FAILED tests/optim/test_nominal_report.py::test_reactor_shell_pair_survives_missing_plant_capex_and_no_front[gap_source] | FileNotFoundError (WinError 3)
FAILED tests/optim/test_nominal_report.py::test_reactor_shell_pair_survives_missing_plant_capex_and_no_front[wrong_ratio] | FileNotFoundError (WinError 3)
FAILED tests/optim/test_nominal_report.py::test_reactor_shell_pair_survives_missing_plant_capex_and_no_front[hydraulic_source] | FileNotFoundError (WinError 3)
FAILED tests/optim/test_pareto_run.py::test_finish_and_repeat_stopped_e3[0] | FileNotFoundError (WinError 3)
FAILED tests/optim/test_pareto_run.py::test_finish_and_repeat_stopped_e3[1] | FileNotFoundError (WinError 3)
FAILED tests/optim/test_pareto_run.py::test_finish_and_repeat_stopped_e3[2] | FileNotFoundError (WinError 3)
FAILED tests/optim/test_pareto_run.py::test_cli_reports_the_estimate_used_by_f2[None] | FileNotFoundError (WinError 3)
FAILED tests/optim/test_pareto_run.py::test_cli_reports_the_estimate_used_by_f2[verified] | FileNotFoundError (WinError 3)
FAILED tests/optim/test_pareto_run.py::test_cli_reports_the_estimate_used_by_f2[research] | FileNotFoundError (WinError 3)
FAILED tests/optim/test_pareto_run.py::test_early_budget_and_reopened_search_are_distinct | FileNotFoundError (WinError 3)
FAILED tests/optim/test_pareto_run.py::test_weight_only_cli_uses_named_c0_snapshot_for_legacy_record | FileNotFoundError (WinError 3)
FAILED tests/optim/test_pareto_run.py::test_missing_f2_source_retains_verified_f1_and_retries | FileNotFoundError (WinError 3)
FAILED tests/optim/test_pareto_run.py::test_reads_d12_edits_from_the_producing_base_only | FileNotFoundError (WinError 3)
FAILED tests/optim/test_pareto_run.py::test_interrupted_f2_report_can_be_retried_from_the_same_costed_ledger | FileNotFoundError (WinError 3)
FAILED tests/optim/test_pareto_run.py::test_concurrent_c0_registration_and_paid_completion_survive | FileNotFoundError (WinError 3)
FAILED tests/optim/test_pareto_run.py::test_newer_root_basis_cannot_replace_historical_case[True-True] | FileNotFoundError (WinError 3)
FAILED tests/optim/test_pareto_run.py::test_interrupted_weight_rerender_identifies_old_report_and_realigns | FileNotFoundError (WinError 3)
FAILED tests/optim/test_pareto_run.py::test_first_historical_report_uses_checked_m2_source_paths | FileNotFoundError (WinError 3)
FAILED tests/optim/test_pareto_run.py::test_old_report_keeps_its_front_identity_when_source_archive_is_unavailable | FileNotFoundError (WinError 3)
FAILED tests/optim/test_pareto_run.py::test_d12_stage_count_uses_the_declared_typed_column_member | FileNotFoundError (WinError 3)
FAILED tests/optim/test_run_search.py::test_a_flat_plain_base_end_to_end_through_f1_and_f2[True] | AssertionError
FAILED tests/optim/test_scenario_evidence.py::test_receipt_pins_matrix_and_reloads_without_new_assessment | FileNotFoundError (WinError 3)
FAILED tests/optim/test_scenario_evidence.py::test_distinct_source_and_target_receipt_survives_replacement | FileNotFoundError (WinError 3)
FAILED tests/optim/test_scenario_evidence.py::test_all_three_tolerances_change_observed_feasibility_and_report_choices | FileNotFoundError (WinError 3)
FAILED tests/optim/test_scenario_evidence.py::test_previous_native_receipt_is_retrievable_without_inheriting_old_acceptance | FileNotFoundError (WinError 3)
FAILED tests/optim/test_scenario_evidence.py::test_qualified_study_keeps_its_original_bytes_through_portable_w9_receipt | FileNotFoundError (WinError 3)
FAILED tests/optim/test_scenario_evidence.py::test_genuine_lost_cold_save_reports_only_its_ledger_subtotal_through_f2 | FileNotFoundError (WinError 3)
FAILED tests/optim/test_scenario_evidence.py::test_received_legacy_time_binds_original_pre_run_code_and_ledger[567b0d5feb8dc8adca0cbb40ed920888e5f6ad1a663f281afb2d5a375b7ae637-0.4-e1_candidate-True] | FileNotFoundError (Errno 2)
FAILED tests/optim/test_scenario_evidence.py::test_received_legacy_time_binds_original_pre_run_code_and_ledger[d9b81af864a84f755e9ea381429b651daef2faf0b21241f0310b3c1b2eb75cf9-0.4-e1_candidate-True] | FileNotFoundError (Errno 2)
FAILED tests/optim/test_scenario_run.py::test_recost_from_reported_case_then_reuse_without_another_calculation | FileNotFoundError (WinError 3)
FAILED tests/optim/test_scenario_run.py::test_unfunded_e2_is_deferred_without_new_attempt_or_solve[absent] | FileNotFoundError (WinError 3)
FAILED tests/optim/test_scenario_run.py::test_unfunded_e2_is_deferred_without_new_attempt_or_solve[reserved] | FileNotFoundError (WinError 3)
FAILED tests/optim/test_scenario_run.py::test_unfunded_e2_is_deferred_without_new_attempt_or_solve[wrong_readiness] | FileNotFoundError (WinError 3)
FAILED tests/optim/test_scenario_run.py::test_unfunded_e2_is_deferred_without_new_attempt_or_solve[stop] | FileNotFoundError (WinError 3)
FAILED tests/optim/test_scenario_run.py::test_altered_or_wrong_case_packet_cannot_supply_a_stage_result | FileNotFoundError (WinError 3)
FAILED tests/optim/test_scenario_run.py::test_normal_native_import_and_persistent_consumer_without_a_native_allowance | FileNotFoundError (WinError 3)
FAILED tests/optim/test_scenario_run.py::test_conflicting_attempt_and_foreign_or_unknown_request_preserve_history | FileNotFoundError (WinError 3)
FAILED tests/optim/test_scenario_run.py::test_all_missing_stage_data_are_visible_and_changed_generation_refuses | FileNotFoundError (WinError 3)
FAILED tests/optim/test_scenario_run.py::test_old_front_refuses_a_newly_installed_presentation | FileNotFoundError (WinError 3)
FAILED tests/optim/test_scenario_run.py::test_recover_interrupted_import_and_keep_first_observation | AssertionError
FAILED tests/optim/test_scenario_run.py::test_elapsed_work_can_spend_the_reserved_interval_before_recost | FileNotFoundError (WinError 3)
FAILED tests/optim/test_scenario_run.py::test_subject_from_other_case_and_substituted_economics_are_not_reused | FileNotFoundError (WinError 3)
FAILED tests/optim/test_scenario_run.py::test_time_release_covers_all_unassessed_tied_candidates | FileNotFoundError (WinError 3)
FAILED tests/optim/test_scenario_run.py::test_busy_source_and_replaced_relevant_register_cannot_publish | FileNotFoundError (WinError 3)
FAILED tests/optim/test_scenario_run.py::test_empty_verified_cohort_costs_nothing | FileNotFoundError (WinError 3)
FAILED tests/optim/test_scenario_run.py::test_an_authenticated_read_of_the_wrong_stage_count_cannot_be_admitted | FileNotFoundError (WinError 3)
FAILED tests/optim/test_scenario_run.py::test_matching_numerics_cannot_admit_a_substituted_first_economic_plan | FileNotFoundError (WinError 3)
FAILED tests/optim/test_scenario_run.py::test_scoped_e2_reuse_needs_no_design_basis_or_second_assessment | FileNotFoundError (WinError 3)
FAILED tests/optim/test_scenario_run.py::test_unproved_historical_register_keeps_a_missing_source_record | FileNotFoundError (WinError 3)
FAILED tests/optim/test_scenario_run.py::test_native_packet_cannot_become_two_measurements_and_distinct_run_is_retained | FileNotFoundError (WinError 3)
FAILED tests/optim/test_scenario_run.py::test_interrupted_e2_has_item_time_and_only_unfinished_cost_on_retry | AssertionError
FAILED tests/optim/test_scenario_run.py::test_pinned_packet_restoration_and_private_snapshot_survive_external_disappearance | FileNotFoundError (WinError 2, WinError 3)
FAILED tests/optim/test_scenario_run.py::test_last_physical_recheck_preserves_sealed_attempt_after_replacement | FileNotFoundError (WinError 3)
FAILED tests/optim/test_scenario_run.py::test_sealed_e2_with_interrupted_timing_keeps_its_charge_and_unknown_duration | AssertionError
FAILED tests/optim/test_scenario_run.py::test_overlapping_native_import_retries_one_measured_source | AssertionError
FAILED tests/optim/test_scenario_run.py::test_f2_and_offline_reuse_keep_an_unproven_old_e2_attempt_unassessed | FileNotFoundError (WinError 206, WinError 3)
FAILED tests/optim/test_scenario_run.py::test_real_observer_through_phase_one_f1_native_inventory_w9_and_f2 | FileNotFoundError (WinError 3)
FAILED tests/optim/test_scenario_run.py::test_dispatcher_reconstructs_full_study_binding_from_signed_tray_control | FileNotFoundError (WinError 3)
FAILED tests/optim/test_scenario_run.py::test_full_study_register_dispatches_only_the_free_condenser_comparison | FileNotFoundError (WinError 3)
ERROR tests/optim/test_capex_gap_reporting.py::test_w9_and_first_f2_refuse_c0_reassignment_after_a_proven_scope[same-bytes-another-path] | FileNotFoundError (WinError 3)
ERROR tests/optim/test_capex_gap_reporting.py::test_w9_and_first_f2_refuse_c0_reassignment_after_a_proven_scope[different-bytes-and-path] | FileNotFoundError (WinError 3)
ERROR tests/optim/test_capex_gap_reporting.py::test_first_f2_and_w9_read_relocated_w9_register_under_its_original_identity[all] | FileNotFoundError (WinError 3)
ERROR tests/optim/test_capex_gap_reporting.py::test_first_f2_and_w9_read_relocated_w9_register_under_its_original_identity[digest] | FileNotFoundError (WinError 3)
ERROR tests/optim/test_capex_gap_reporting.py::test_first_f2_and_w9_read_relocated_w9_register_under_its_original_identity[neither] | FileNotFoundError (WinError 3)
ERROR tests/optim/test_capex_gap_reporting.py::test_unrelated_w9_scope_does_not_supply_register_evidence | FileNotFoundError (WinError 3)
```

- The `AssertionError` texts of run 1, added at 20:52 UTC on the advising session's word: the first 200 characters of the final exception's E lines in run 1's long log, grouped by text, with the tests named (`\n` stands for a line break in the message).

```text
R1 (3): AssertionError: Traceback (most recent call last):\n    File "C:\work\wt_c_suites_run\tests\optim\test_m2_deferred_run3.py", line 15, in <module>\n      import pytest\n  ModuleNotFoundError: No module
    FAILED tests/optim/test_m2_deferred_run3.py::test_fresh_process_import_boundary[first-e1]
    FAILED tests/optim/test_m2_deferred_run3.py::test_fresh_process_import_boundary[verify-first]
    FAILED tests/optim/test_m2_deferred_run3.py::test_fresh_process_import_boundary[producer-first]
R2 (2): AssertionError: first-e1: Run 6 historical acceptance is retained; unqualified M2 planning source: sketch2sim/optim/completion_exec.py\n  \nassert 1 == 0\n +  where 1 = <function main at 0x0000025F3B7
    FAILED tests/optim/test_m2_first_e1_attestation.py::test_unrelated_input_name_preserves_ordinary_run6_public_evaluation
    FAILED tests/optim/test_m2_first_e1_attestation.py::test_paid_comparison_uses_freshly_audited_readings
R3 (1): AssertionError: first-e1: Run 6 historical acceptance is retained; unqualified M2 planning source: sketch2sim/optim/completion_exec.py\n  \nassert 1 == 0
    FAILED tests/optim/test_m2_first_e1_attestation.py::test_public_one_paid_first_only_and_cross_study_import_and_repeat_refused
R4 (1): AssertionError: assert 'fresh paid evaluation on an empty ledger' in 'first-e1: Run 6 historical acceptance is retained; unqualified M2 planning source: sketch2sim/optim/completion_exec.py\n'\n +  whe
    FAILED tests/optim/test_m2_first_e1_attestation.py::test_ledger_inserted_after_preflight_is_rejected_under_its_lease
R5 (1): AssertionError: first-e1: Run 6 historical acceptance is retained; unqualified M2 planning source: sketch2sim/optim/completion_exec.py\n      \n    assert 1 == 0\n     +  where 1 = <function main at 0
    FAILED tests/optim/test_m2_first_e1_attestation.py::test_ordinary_c0_writer_cannot_enter_during_paid_evaluation_or_terminal_accounting
R6 (1): AssertionError: assert 'D15 accepted-base identity' in 'first-e1: Run 6 historical acceptance is retained; unqualified M2 planning source: sketch2sim/optim/completion_exec.py\n'\n +  where 'first-e1: 
    FAILED tests/optim/test_m2_run6_evidence.py::test_two_public_standin_purposes_preserve_d15_and_paid_accounting
R7 (1): AssertionError: Regex pattern did not match.\n      Expected regex: 'unqualified M2 planning source: sketch2sim/optim/spec_manifest.py'\n      Actual message: 'Run 6 historical acceptance is retained;
    FAILED tests/optim/test_m2_run6_evidence.py::test_changed_run6_planner_source_prevents_reconstruction[e1_wrong_source]
R8 (1): AssertionError: Regex pattern did not match.\n  Expected regex: 'unqualified M2 planning source: sketch2sim/optim/spec_manifest.py'\n  Actual message: 'Run 6 historical acceptance is retained; unquali
    FAILED tests/optim/test_m2_run6_evidence.py::test_a_later_unqualified_source_keeps_its_historical_verdict
R9 (1): AssertionError: ['protected C:\\Users\\JSP\\AppData\\Local\\Temp\\pytest-of-JSP\\pytest-42\\test_a_flat_plain_base_end_to_1\\protected...\\\\\\\w9\\\\\\\\reports\\\\\\\\346ab70aff86db63187f0cb48134283
    FAILED tests/optim/test_run_search.py::test_a_flat_plain_base_end_to_end_through_f1_and_f2[True]
R10 (1): AssertionError: Regex pattern did not match.\n  Expected regex: 'fixture interruption'\n  Actual message: "[WinError 3] 系统找不到指定的路径。: 'C:\\\\Users\\\\JSP\\\\AppData\\\\Local\\\\Temp\\\\pytest-of-JSP\\\
    FAILED tests/optim/test_scenario_run.py::test_recover_interrupted_import_and_keep_first_observation
R11 (1): AssertionError: Regex pattern did not match.\n  Expected regex: 'did not return'\n  Actual message: "[WinError 3] 系统找不到指定的路径。: 'C:\\\\Users\\\\JSP\\\\AppData\\\\Local\\\\Temp\\\\pytest-of-JSP\\\\pytes
    FAILED tests/optim/test_scenario_run.py::test_interrupted_e2_has_item_time_and_only_unfinished_cost_on_retry
R12 (1): AssertionError: Regex pattern did not match.\n  Expected regex: 'completion time'\n  Actual message: "[WinError 3] 系统找不到指定的路径。: 'C:\\\\Users\\\\JSP\\\\AppData\\\\Local\\\\Temp\\\\pytest-of-JSP\\\\pyte
    FAILED tests/optim/test_scenario_run.py::test_sealed_e2_with_interrupted_timing_keeps_its_charge_and_unknown_duration
R13 (1): assert False\n         +  where False = wait(timeout=15)\n         +    where wait = <threading.Event at 0x25f45406930: unset>.wait
    FAILED tests/optim/test_scenario_run.py::test_overlapping_native_import_retries_one_measured_source
```

### 7446ff5: 9133 passed, 180 failed, 5 skipped, 6 errors (the baseline of machine C)

- Commit: 7446ff517cc2c395e91accfabed5b7624691ceaf, the head of `sprint/int-gen-1` at 17:56 UTC (the build of Wed 2 Dec, 17:45). `git status` of the run folder: detached at that commit and clean, before and after the run.
- C-R's marker `logs\notes_C\HYSYS_IN_USE_C-R.md`: absent at 17:56 UTC.
- Start: 2026-12-02 17:57:42 UTC. End: 2026-12-02 18:34:12 UTC. Both read from the clock by the command line.
- pytest's last line: `180 failed, 9133 passed, 5 skipped, 162 warnings, 6 errors in 2185.23s (0:36:25)`. Exit code 1.
- New failed tests against the last result: none can be named. This is the first result, the baseline of machine C.
- Where they are. All 186 (180 failed, 6 errors) are in `tests\optim`. None is in `tests\paper`. 24 of the 180 are in the five `test_m2_*` files.

| File | Failed | Errors (at setup) |
|---|---|---|
| tests/optim/test_a4_correction.py | 7 | |
| tests/optim/test_agents_e2e.py | 1 | |
| tests/optim/test_capex_gap_reporting.py | 5 | 6 |
| tests/optim/test_m2_deferred_run3.py | 3 | |
| tests/optim/test_m2_first_e1_attempt3.py | 1 | |
| tests/optim/test_m2_first_e1_attestation.py | 5 | |
| tests/optim/test_m2_first_e1_driver.py | 7 | |
| tests/optim/test_m2_run6_evidence.py | 8 | |
| tests/optim/test_nominal_report.py | 37 | |
| tests/optim/test_pareto_run.py | 17 | |
| tests/optim/test_run_search.py | 51 | |
| tests/optim/test_scenario_evidence.py | 8 | |
| tests/optim/test_scenario_run.py | 30 | |
| Total | 180 | 6 |

- The exception at the end of each traceback: `FileNotFoundError` 100, `AssertionError` 74, `MissingSource` 12 (`sketch2sim.optim.m2_invocation`).
- The `FileNotFoundError` codes: WinError 3 (path not found) 95, Errno 2 2, WinError 206 (file name too long) 1, and 2 tests with two codes (WinError 2 and 3; WinError 206 and 3). 99 of these 100 messages name a path under pytest's temp folder `C:\Users\JSP\AppData\Local\Temp\pytest-of-JSP\pytest-35\`. Those paths are 251 to 568 characters long. On machine C, the registry value `HKLM\SYSTEM\CurrentControlSet\Control\FileSystem\LongPathsEnabled` reads 0 (read at 18:36 UTC). These are data from the log and the machine. The runner draws no conclusion from them.
- Every failed test and every error, by its full name, with the exception at the end of its traceback:

```text
FAILED tests/optim/test_a4_correction.py::test_h1s_shape_through_the_launchers_own_session[cache] | AssertionError
FAILED tests/optim/test_a4_correction.py::test_h1s_shape_through_the_launchers_own_session[unavailable] | AssertionError
FAILED tests/optim/test_a4_correction.py::test_h1s_shape_through_the_launchers_own_session[lookup] | AssertionError
FAILED tests/optim/test_a4_correction.py::test_h1_resumed_after_its_deadline_kills_nothing_more[3.0] | AssertionError
FAILED tests/optim/test_a4_correction.py::test_h1_resumed_after_its_deadline_kills_nothing_more[4.0] | AssertionError
FAILED tests/optim/test_a4_correction.py::test_the_switch_ends_a_run_whose_crash_the_model_did_not_decide | AssertionError
FAILED tests/optim/test_a4_correction.py::test_a_fallback_at_a_cluster_does_not_end_a_switched_run | AssertionError
FAILED tests/optim/test_agents_e2e.py::test_the_real_agents_drive_a_stand_in_run_on_the_skeleton_path | AssertionError
FAILED tests/optim/test_capex_gap_reporting.py::test_f2_and_w9_identify_the_same_search_register_and_replay_it | FileNotFoundError (WinError 3)
FAILED tests/optim/test_capex_gap_reporting.py::test_later_gap_in_an_unpinned_run_root_cannot_establish_search_evidence | FileNotFoundError (WinError 3)
FAILED tests/optim/test_capex_gap_reporting.py::test_legacy_no_gap_still_reports_and_refuses_a_later_addition | FileNotFoundError (WinError 3)
FAILED tests/optim/test_capex_gap_reporting.py::test_legacy_w9_replays_a_sealed_assessment_after_a_later_gap | FileNotFoundError (WinError 3)
FAILED tests/optim/test_capex_gap_reporting.py::test_a_gap_present_at_the_original_search_survives_w9_only_recovery | FileNotFoundError (WinError 3)
FAILED tests/optim/test_m2_deferred_run3.py::test_fresh_process_import_boundary[first-e1] | AssertionError
FAILED tests/optim/test_m2_deferred_run3.py::test_fresh_process_import_boundary[verify-first] | AssertionError
FAILED tests/optim/test_m2_deferred_run3.py::test_fresh_process_import_boundary[producer-first] | AssertionError
FAILED tests/optim/test_m2_first_e1_attempt3.py::test_third_science_and_m2_spend_the_same_c0_point_only_once | MissingSource
FAILED tests/optim/test_m2_first_e1_attestation.py::test_public_one_paid_first_only_and_cross_study_import_and_repeat_refused | AssertionError
FAILED tests/optim/test_m2_first_e1_attestation.py::test_ledger_inserted_after_preflight_is_rejected_under_its_lease | AssertionError
FAILED tests/optim/test_m2_first_e1_attestation.py::test_unrelated_input_name_preserves_ordinary_run6_public_evaluation | AssertionError
FAILED tests/optim/test_m2_first_e1_attestation.py::test_paid_comparison_uses_freshly_audited_readings | AssertionError
FAILED tests/optim/test_m2_first_e1_attestation.py::test_ordinary_c0_writer_cannot_enter_during_paid_evaluation_or_terminal_accounting | AssertionError
FAILED tests/optim/test_m2_first_e1_driver.py::test_first_e1_public_owner_pays_once_and_separate_terminal_can_only_read | MissingSource
FAILED tests/optim/test_m2_first_e1_driver.py::test_stale_or_foreign_context_and_tampered_producer_do_not_reach_a_session | MissingSource
FAILED tests/optim/test_m2_first_e1_driver.py::test_fixed_structure_refusal_keeps_no_paid_call | MissingSource
FAILED tests/optim/test_m2_first_e1_driver.py::test_recovery_cap_evidence_identifies_the_observed_reset_event | MissingSource
FAILED tests/optim/test_m2_first_e1_driver.py::test_session_must_be_the_registered_object_before_open_or_spend | MissingSource
FAILED tests/optim/test_m2_first_e1_driver.py::test_similar_material_objects_cannot_replace_the_single_authorized_grant | MissingSource
FAILED tests/optim/test_m2_first_e1_driver.py::test_measured_heater_duty_difference_preserves_the_negative_paid_row | MissingSource
FAILED tests/optim/test_m2_run6_evidence.py::test_only_producer_base_and_registered_inputs_can_supply_the_study | MissingSource
FAILED tests/optim/test_m2_run6_evidence.py::test_two_public_standin_purposes_preserve_d15_and_paid_accounting | AssertionError
FAILED tests/optim/test_m2_run6_evidence.py::test_verified_host_declarations_do_not_import_historical_science_into_m2 | FileNotFoundError (WinError 3)
FAILED tests/optim/test_m2_run6_evidence.py::test_historical_verdict_is_independent_of_downstream_plan_compatibility | MissingSource
FAILED tests/optim/test_m2_run6_evidence.py::test_exact_run6_planner_editions[old-catalogue-old-capex-first_e1] | MissingSource
FAILED tests/optim/test_m2_run6_evidence.py::test_exact_run6_planner_editions[study-catalogue-study-capex-first_e1] | MissingSource
FAILED tests/optim/test_m2_run6_evidence.py::test_changed_run6_planner_source_prevents_reconstruction[e1_wrong_source] | AssertionError
FAILED tests/optim/test_m2_run6_evidence.py::test_a_later_unqualified_source_keeps_its_historical_verdict | AssertionError
FAILED tests/optim/test_nominal_report.py::test_f1_to_f2_finished_report_with_measured_pairs[0] | FileNotFoundError (WinError 3)
FAILED tests/optim/test_nominal_report.py::test_f1_to_f2_finished_report_with_measured_pairs[1] | FileNotFoundError (WinError 3)
FAILED tests/optim/test_nominal_report.py::test_f1_to_f2_finished_report_with_measured_pairs[2] | FileNotFoundError (WinError 3)
FAILED tests/optim/test_nominal_report.py::test_pre_phase_one_no_reference | FileNotFoundError (WinError 3)
FAILED tests/optim/test_nominal_report.py::test_stale_f1_delivery_or_changed_ledger_cannot_replace_report | FileNotFoundError (WinError 3)
FAILED tests/optim/test_nominal_report.py::test_report_only_finance_rerender_costs_no_solve_or_change_to_f1 | FileNotFoundError (WinError 3)
FAILED tests/optim/test_nominal_report.py::test_foreign_cold_metrics_cannot_be_rendered_with_true_index | FileNotFoundError (WinError 3)
FAILED tests/optim/test_nominal_report.py::test_w9_matrix_is_content_addressed_and_weight_rerender_preserves_it | FileNotFoundError (WinError 3)
FAILED tests/optim/test_nominal_report.py::test_aggregate_only_historical_report_uses_f1_producing_identity | FileNotFoundError (WinError 3)
FAILED tests/optim/test_nominal_report.py::test_reopened_terminal_with_no_new_rows_cannot_publish_a_finished_report | FileNotFoundError (WinError 3)
FAILED tests/optim/test_nominal_report.py::test_external_candidate_attempt_and_selection_retrievable_from_published_receipt | FileNotFoundError (WinError 206)
FAILED tests/optim/test_nominal_report.py::test_unknown_verified_emission_breakdown_remains_unknown_in_published_report | FileNotFoundError (WinError 3)
FAILED tests/optim/test_nominal_report.py::test_unresolved_fronts_retain_the_actual_e3_pair_evidence[insufficient_calibration] | FileNotFoundError (WinError 3)
FAILED tests/optim/test_nominal_report.py::test_unresolved_fronts_retain_the_actual_e3_pair_evidence[estimator_sensitive] | FileNotFoundError (WinError 3)
FAILED tests/optim/test_nominal_report.py::test_unresolved_fronts_retain_the_actual_e3_pair_evidence[incomplete_evidence] | FileNotFoundError (WinError 3)
FAILED tests/optim/test_nominal_report.py::test_report_status_distinguishes_an_old_intact_bundle_from_new_front_and_retry | FileNotFoundError (WinError 3)
FAILED tests/optim/test_nominal_report.py::test_bound_prior_sources_survive_a_later_base_and_reject_unrelated_current_inputs | FileNotFoundError (WinError 3)
FAILED tests/optim/test_nominal_report.py::test_direct_historical_source_bytes_require_independent_producing_pins | FileNotFoundError (WinError 3)
FAILED tests/optim/test_nominal_report.py::test_rendered_native_conventions_from_a_real_f1_front_and_stored_w9_attempts[-2.5-True] | FileNotFoundError (WinError 3)
FAILED tests/optim/test_nominal_report.py::test_rendered_native_conventions_from_a_real_f1_front_and_stored_w9_attempts[200.0-False] | FileNotFoundError (WinError 3)
FAILED tests/optim/test_nominal_report.py::test_recheck_only_relevant_c0_claims_at_the_report_commit[producer_base_key] | FileNotFoundError (WinError 3)
FAILED tests/optim/test_nominal_report.py::test_recheck_only_relevant_c0_claims_at_the_report_commit[selected_snapshot] | FileNotFoundError (WinError 3)
FAILED tests/optim/test_nominal_report.py::test_recheck_only_relevant_c0_claims_at_the_report_commit[unrelated_invocation] | FileNotFoundError (WinError 3)
FAILED tests/optim/test_nominal_report.py::test_c0_can_replace_its_manifest_while_f2_reads_the_open_generation | FileNotFoundError (WinError 3)
FAILED tests/optim/test_nominal_report.py::test_archived_legacy_sources_remain_available_on_a_frozen_weight_only_presentation | FileNotFoundError (WinError 3)
FAILED tests/optim/test_nominal_report.py::test_report_status_rechecks_original_case_with_intact_delivered_copies[replaced] | FileNotFoundError (WinError 3)
FAILED tests/optim/test_nominal_report.py::test_report_status_rechecks_original_case_with_intact_delivered_copies[missing] | FileNotFoundError (WinError 3)
FAILED tests/optim/test_nominal_report.py::test_report_status_rechecks_original_case_with_intact_delivered_copies[earlier_receipt] | FileNotFoundError (WinError 3)
FAILED tests/optim/test_nominal_report.py::test_actual_report_names_weight_convention_and_arithmetic_coverage | FileNotFoundError (WinError 3)
FAILED tests/optim/test_nominal_report.py::test_regular_report_lists_every_linear_only_subject_and_affected_objective | FileNotFoundError (WinError 3)
FAILED tests/optim/test_nominal_report.py::test_cold_negative_slack_keeps_its_sign_and_units_at_zero_official_width | FileNotFoundError (WinError 3)
FAILED tests/optim/test_nominal_report.py::test_report_and_basis_show_the_estimate_bound_to_the_stored_study | FileNotFoundError (WinError 3)
FAILED tests/optim/test_nominal_report.py::test_reactor_shell_pair_survives_missing_plant_capex_and_no_front[representative] | FileNotFoundError (WinError 3)
FAILED tests/optim/test_nominal_report.py::test_reactor_shell_pair_survives_missing_plant_capex_and_no_front[historical] | FileNotFoundError (WinError 3)
FAILED tests/optim/test_nominal_report.py::test_reactor_shell_pair_survives_missing_plant_capex_and_no_front[gap_source] | FileNotFoundError (WinError 3)
FAILED tests/optim/test_nominal_report.py::test_reactor_shell_pair_survives_missing_plant_capex_and_no_front[wrong_ratio] | FileNotFoundError (WinError 3)
FAILED tests/optim/test_nominal_report.py::test_reactor_shell_pair_survives_missing_plant_capex_and_no_front[hydraulic_source] | FileNotFoundError (WinError 3)
FAILED tests/optim/test_pareto_run.py::test_finish_and_repeat_stopped_e3[0] | FileNotFoundError (WinError 3)
FAILED tests/optim/test_pareto_run.py::test_finish_and_repeat_stopped_e3[1] | FileNotFoundError (WinError 3)
FAILED tests/optim/test_pareto_run.py::test_finish_and_repeat_stopped_e3[2] | FileNotFoundError (WinError 3)
FAILED tests/optim/test_pareto_run.py::test_cli_reports_the_estimate_used_by_f2[None] | FileNotFoundError (WinError 3)
FAILED tests/optim/test_pareto_run.py::test_cli_reports_the_estimate_used_by_f2[verified] | FileNotFoundError (WinError 3)
FAILED tests/optim/test_pareto_run.py::test_cli_reports_the_estimate_used_by_f2[research] | FileNotFoundError (WinError 3)
FAILED tests/optim/test_pareto_run.py::test_early_budget_and_reopened_search_are_distinct | FileNotFoundError (WinError 3)
FAILED tests/optim/test_pareto_run.py::test_weight_only_cli_uses_named_c0_snapshot_for_legacy_record | FileNotFoundError (WinError 3)
FAILED tests/optim/test_pareto_run.py::test_missing_f2_source_retains_verified_f1_and_retries | FileNotFoundError (WinError 3)
FAILED tests/optim/test_pareto_run.py::test_reads_d12_edits_from_the_producing_base_only | FileNotFoundError (WinError 3)
FAILED tests/optim/test_pareto_run.py::test_interrupted_f2_report_can_be_retried_from_the_same_costed_ledger | FileNotFoundError (WinError 3)
FAILED tests/optim/test_pareto_run.py::test_concurrent_c0_registration_and_paid_completion_survive | FileNotFoundError (WinError 3)
FAILED tests/optim/test_pareto_run.py::test_newer_root_basis_cannot_replace_historical_case[True-True] | FileNotFoundError (WinError 3)
FAILED tests/optim/test_pareto_run.py::test_interrupted_weight_rerender_identifies_old_report_and_realigns | FileNotFoundError (WinError 3)
FAILED tests/optim/test_pareto_run.py::test_first_historical_report_uses_checked_m2_source_paths | FileNotFoundError (WinError 3)
FAILED tests/optim/test_pareto_run.py::test_old_report_keeps_its_front_identity_when_source_archive_is_unavailable | FileNotFoundError (WinError 3)
FAILED tests/optim/test_pareto_run.py::test_d12_stage_count_uses_the_declared_typed_column_member | FileNotFoundError (WinError 3)
FAILED tests/optim/test_run_search.py::test_the_launcher_end_to_end[1-engine] | AssertionError
FAILED tests/optim/test_run_search.py::test_the_launcher_end_to_end[1-random] | AssertionError
FAILED tests/optim/test_run_search.py::test_the_launcher_end_to_end[1-lhs] | AssertionError
FAILED tests/optim/test_run_search.py::test_the_launcher_end_to_end[2-engine] | AssertionError
FAILED tests/optim/test_run_search.py::test_the_launcher_end_to_end[2-random] | AssertionError
FAILED tests/optim/test_run_search.py::test_the_launcher_end_to_end[2-lhs] | AssertionError
FAILED tests/optim/test_run_search.py::test_the_same_seed_gives_the_same_points_and_another_seed_does_not[engine] | AssertionError
FAILED tests/optim/test_run_search.py::test_the_same_seed_gives_the_same_points_and_another_seed_does_not[random] | AssertionError
FAILED tests/optim/test_run_search.py::test_the_same_seed_gives_the_same_points_and_another_seed_does_not[lhs] | AssertionError
FAILED tests/optim/test_run_search.py::test_baselines_stay_in_the_box_and_hold_the_rest[random] | AssertionError
FAILED tests/optim/test_run_search.py::test_baselines_stay_in_the_box_and_hold_the_rest[lhs] | AssertionError
FAILED tests/optim/test_run_search.py::test_the_solve_budget_override_is_recorded | AssertionError
FAILED tests/optim/test_run_search.py::test_search_size_settings_are_logged_command_line_overrides | AssertionError
FAILED tests/optim/test_run_search.py::test_variables_are_required_with_the_agents_off | AssertionError
FAILED tests/optim/test_run_search.py::test_without_a_frame_file_the_base_row_makes_one_once | AssertionError
FAILED tests/optim/test_run_search.py::test_an_unsized_base_row_makes_no_frame_and_asks | AssertionError
FAILED tests/optim/test_run_search.py::test_the_screening_basis_is_written_once_and_used_on_resume | AssertionError
FAILED tests/optim/test_run_search.py::test_a_chain_base_gets_f2s_report_without_the_two_hand_written_files | AssertionError
FAILED tests/optim/test_run_search.py::test_a_flat_plain_base_end_to_end_through_f1_and_f2[False] | AssertionError
FAILED tests/optim/test_run_search.py::test_a_flat_plain_base_end_to_end_through_f1_and_f2[True] | AssertionError
FAILED tests/optim/test_run_search.py::test_agents_on_through_the_seam | AssertionError
FAILED tests/optim/test_run_search.py::test_a1_runs_once_per_run_folder_and_a_resume_reuses_its_file | AssertionError
FAILED tests/optim/test_run_search.py::test_a_try_of_record_ends_on_a_fallback[A2] | AssertionError
FAILED tests/optim/test_run_search.py::test_a_try_of_record_ends_on_a_fallback[A3] | AssertionError
FAILED tests/optim/test_run_search.py::test_a_resumed_try_of_record_judges_each_stored_answer[A1] | AssertionError
FAILED tests/optim/test_run_search.py::test_a_resumed_try_of_record_judges_each_stored_answer[A2] | AssertionError
FAILED tests/optim/test_run_search.py::test_a_resumed_try_of_record_judges_each_stored_answer[A3] | AssertionError
FAILED tests/optim/test_run_search.py::test_a_variables_file_without_a1s_record_is_refused | AssertionError
FAILED tests/optim/test_run_search.py::test_f1_gets_its_own_limit_and_the_gate_closes_before_a3 | AssertionError
FAILED tests/optim/test_run_search.py::test_an_error_of_a3_or_of_the_counts_is_recorded_and_ends_only_a_try_of_record | AssertionError
FAILED tests/optim/test_run_search.py::test_without_the_switch_a_fallback_is_listed_and_the_run_goes_on | AssertionError
FAILED tests/optim/test_run_search.py::test_without_the_agents_or_a_drill_no_observer_is_made | AssertionError
FAILED tests/optim/test_run_search.py::test_the_drill_alone_runs_the_observer_with_the_agents_off[random] | AssertionError
FAILED tests/optim/test_run_search.py::test_the_drill_alone_runs_the_observer_with_the_agents_off[engine] | AssertionError
FAILED tests/optim/test_run_search.py::test_a4s_stop_is_exit_10_and_the_same_command_resumes | AssertionError
FAILED tests/optim/test_run_search.py::test_each_new_hysys_pid_goes_into_the_marker | AssertionError
FAILED tests/optim/test_run_search.py::test_the_real_observer_runs_the_drill_on_the_fake[random] | AssertionError
FAILED tests/optim/test_run_search.py::test_the_real_observer_runs_the_drill_on_the_fake[engine] | AssertionError
FAILED tests/optim/test_run_search.py::test_the_deadline_stops_and_the_same_command_resumes[random] | AssertionError
FAILED tests/optim/test_run_search.py::test_the_deadline_stops_and_the_same_command_resumes[engine] | AssertionError
FAILED tests/optim/test_run_search.py::test_an_unsized_point_is_a_failed_point_and_is_reported[engine] | AssertionError
FAILED tests/optim/test_run_search.py::test_an_unsized_point_is_a_failed_point_and_is_reported[random] | AssertionError
FAILED tests/optim/test_run_search.py::test_with_e1s_marking_f1_replays_a_sizing_failure_inside_the_morris_rows | AssertionError
FAILED tests/optim/test_run_search.py::test_more_than_one_unsized_point_in_ten_stops_and_asks | AssertionError
FAILED tests/optim/test_run_search.py::test_a_kill_mid_run_gives_a_restart_in_the_paper_ledger | AssertionError
FAILED tests/optim/test_run_search.py::test_the_launcher_audits_its_run_folder_at_its_end_after_hysys | AssertionError
FAILED tests/optim/test_run_search.py::test_the_arm_is_pinned_to_its_search_folder | AssertionError
FAILED tests/optim/test_run_search.py::test_no_cold_verification_starts_after_the_deadline | AssertionError
FAILED tests/optim/test_run_search.py::test_a_failed_f1_is_exit_9_in_both_modes[False] | AssertionError
FAILED tests/optim/test_run_search.py::test_a_failed_f1_is_exit_9_in_both_modes[True] | AssertionError
FAILED tests/optim/test_run_search.py::test_the_launcher_arms_the_watchdog_for_the_run_and_cancels_it_after_the_light_gate | AssertionError
FAILED tests/optim/test_scenario_evidence.py::test_receipt_pins_matrix_and_reloads_without_new_assessment | FileNotFoundError (WinError 3)
FAILED tests/optim/test_scenario_evidence.py::test_distinct_source_and_target_receipt_survives_replacement | FileNotFoundError (WinError 3)
FAILED tests/optim/test_scenario_evidence.py::test_all_three_tolerances_change_observed_feasibility_and_report_choices | FileNotFoundError (WinError 3)
FAILED tests/optim/test_scenario_evidence.py::test_previous_native_receipt_is_retrievable_without_inheriting_old_acceptance | FileNotFoundError (WinError 3)
FAILED tests/optim/test_scenario_evidence.py::test_qualified_study_keeps_its_original_bytes_through_portable_w9_receipt | FileNotFoundError (WinError 3)
FAILED tests/optim/test_scenario_evidence.py::test_genuine_lost_cold_save_reports_only_its_ledger_subtotal_through_f2 | FileNotFoundError (WinError 3)
FAILED tests/optim/test_scenario_evidence.py::test_received_legacy_time_binds_original_pre_run_code_and_ledger[567b0d5feb8dc8adca0cbb40ed920888e5f6ad1a663f281afb2d5a375b7ae637-0.4-e1_candidate-True] | FileNotFoundError (Errno 2)
FAILED tests/optim/test_scenario_evidence.py::test_received_legacy_time_binds_original_pre_run_code_and_ledger[d9b81af864a84f755e9ea381429b651daef2faf0b21241f0310b3c1b2eb75cf9-0.4-e1_candidate-True] | FileNotFoundError (Errno 2)
FAILED tests/optim/test_scenario_run.py::test_recost_from_reported_case_then_reuse_without_another_calculation | FileNotFoundError (WinError 3)
FAILED tests/optim/test_scenario_run.py::test_unfunded_e2_is_deferred_without_new_attempt_or_solve[absent] | FileNotFoundError (WinError 3)
FAILED tests/optim/test_scenario_run.py::test_unfunded_e2_is_deferred_without_new_attempt_or_solve[reserved] | FileNotFoundError (WinError 3)
FAILED tests/optim/test_scenario_run.py::test_unfunded_e2_is_deferred_without_new_attempt_or_solve[wrong_readiness] | FileNotFoundError (WinError 3)
FAILED tests/optim/test_scenario_run.py::test_unfunded_e2_is_deferred_without_new_attempt_or_solve[stop] | FileNotFoundError (WinError 3)
FAILED tests/optim/test_scenario_run.py::test_altered_or_wrong_case_packet_cannot_supply_a_stage_result | FileNotFoundError (WinError 3)
FAILED tests/optim/test_scenario_run.py::test_normal_native_import_and_persistent_consumer_without_a_native_allowance | FileNotFoundError (WinError 3)
FAILED tests/optim/test_scenario_run.py::test_conflicting_attempt_and_foreign_or_unknown_request_preserve_history | FileNotFoundError (WinError 3)
FAILED tests/optim/test_scenario_run.py::test_all_missing_stage_data_are_visible_and_changed_generation_refuses | FileNotFoundError (WinError 3)
FAILED tests/optim/test_scenario_run.py::test_old_front_refuses_a_newly_installed_presentation | FileNotFoundError (WinError 3)
FAILED tests/optim/test_scenario_run.py::test_recover_interrupted_import_and_keep_first_observation | AssertionError
FAILED tests/optim/test_scenario_run.py::test_elapsed_work_can_spend_the_reserved_interval_before_recost | FileNotFoundError (WinError 3)
FAILED tests/optim/test_scenario_run.py::test_subject_from_other_case_and_substituted_economics_are_not_reused | FileNotFoundError (WinError 3)
FAILED tests/optim/test_scenario_run.py::test_time_release_covers_all_unassessed_tied_candidates | FileNotFoundError (WinError 3)
FAILED tests/optim/test_scenario_run.py::test_busy_source_and_replaced_relevant_register_cannot_publish | FileNotFoundError (WinError 3)
FAILED tests/optim/test_scenario_run.py::test_empty_verified_cohort_costs_nothing | FileNotFoundError (WinError 3)
FAILED tests/optim/test_scenario_run.py::test_an_authenticated_read_of_the_wrong_stage_count_cannot_be_admitted | FileNotFoundError (WinError 3)
FAILED tests/optim/test_scenario_run.py::test_matching_numerics_cannot_admit_a_substituted_first_economic_plan | FileNotFoundError (WinError 3)
FAILED tests/optim/test_scenario_run.py::test_scoped_e2_reuse_needs_no_design_basis_or_second_assessment | FileNotFoundError (WinError 3)
FAILED tests/optim/test_scenario_run.py::test_unproved_historical_register_keeps_a_missing_source_record | FileNotFoundError (WinError 3)
FAILED tests/optim/test_scenario_run.py::test_native_packet_cannot_become_two_measurements_and_distinct_run_is_retained | FileNotFoundError (WinError 3)
FAILED tests/optim/test_scenario_run.py::test_interrupted_e2_has_item_time_and_only_unfinished_cost_on_retry | AssertionError
FAILED tests/optim/test_scenario_run.py::test_pinned_packet_restoration_and_private_snapshot_survive_external_disappearance | FileNotFoundError (WinError 2, WinError 3)
FAILED tests/optim/test_scenario_run.py::test_last_physical_recheck_preserves_sealed_attempt_after_replacement | FileNotFoundError (WinError 3)
FAILED tests/optim/test_scenario_run.py::test_sealed_e2_with_interrupted_timing_keeps_its_charge_and_unknown_duration | AssertionError
FAILED tests/optim/test_scenario_run.py::test_overlapping_native_import_retries_one_measured_source | AssertionError
FAILED tests/optim/test_scenario_run.py::test_f2_and_offline_reuse_keep_an_unproven_old_e2_attempt_unassessed | FileNotFoundError (WinError 206, WinError 3)
FAILED tests/optim/test_scenario_run.py::test_real_observer_through_phase_one_f1_native_inventory_w9_and_f2 | FileNotFoundError (WinError 3)
FAILED tests/optim/test_scenario_run.py::test_dispatcher_reconstructs_full_study_binding_from_signed_tray_control | FileNotFoundError (WinError 3)
FAILED tests/optim/test_scenario_run.py::test_full_study_register_dispatches_only_the_free_condenser_comparison | FileNotFoundError (WinError 3)
ERROR tests/optim/test_capex_gap_reporting.py::test_w9_and_first_f2_refuse_c0_reassignment_after_a_proven_scope[same-bytes-another-path] | FileNotFoundError (WinError 3)
ERROR tests/optim/test_capex_gap_reporting.py::test_w9_and_first_f2_refuse_c0_reassignment_after_a_proven_scope[different-bytes-and-path] | FileNotFoundError (WinError 3)
ERROR tests/optim/test_capex_gap_reporting.py::test_first_f2_and_w9_read_relocated_w9_register_under_its_original_identity[all] | FileNotFoundError (WinError 3)
ERROR tests/optim/test_capex_gap_reporting.py::test_first_f2_and_w9_read_relocated_w9_register_under_its_original_identity[digest] | FileNotFoundError (WinError 3)
ERROR tests/optim/test_capex_gap_reporting.py::test_first_f2_and_w9_read_relocated_w9_register_under_its_original_identity[neither] | FileNotFoundError (WinError 3)
ERROR tests/optim/test_capex_gap_reporting.py::test_unrelated_w9_scope_does_not_supply_register_evidence | FileNotFoundError (WinError 3)
```

## Decisions received

- Amendment 13, 13.3, point 4: while a search holds HYSYS on machine A, the other sessions there run no full suite. This is why the suites run here.
- Amendment 16C: the suite runner and its note; the first result on machine C is its baseline; the advising session copies the counts into `PARTS.md`, section 5; the suites do not run while C-R's marker names a search; no edit, switch or commit in C-R's checkout.
- Amendment 19A (on `origin/sprint/dec7` at 14b5602; read at 19:08 UTC): it gives the suite runner no task and does not tell it to stop. Its rule for every stream on `FREEZE.md` (find a section by its exact heading; never list the headings) does not reach this runner, which reads nothing of `FREEZE.md`.
- The advising session, through Haochen (received on 2 Dec at about 20:06 UTC; amendment 21A is to carry it): from the next round on, run pytest with `-rfE --tb=line` and with `--basetemp` set to a short folder made for it, so the test paths stay short (made: `C:\work\t_c`); quote the first 200 characters of each `AssertionError`; say whether `tools\bench\cs4_settings\optim_settings.xlsx` exists in the run folder; run 5da8789 once more with these flags if its first run still shows the failures on long paths. Its run 1 still shows them, so run 2 started at 20:07 UTC, in place of the rest of the 30-minute wait that followed run 1.
- Amendments 20, 21, 21A and 21B (on `origin/sprint/dec7` at 987666a; read at 21:21 UTC, and found unchanged at 22:05 UTC): none tells the suite runner to stop. 21A.2, point 7, holds the full text of the request above. It adds that the folder must be checked with `Test-Path` before the first run with the flag, and that `--basetemp` never names a folder the runner did not make for this, a folder inside a checkout or worktree, a run folder or anything under `C:\work\test sets`. Both were met (see "Working folder and branch"). `RULES.md`, section 4, the runner's row, now names its temporary test folder; the runner still writes only this note in the repository. 21B.5: the advising session waits for the counts on c75d50c; the head tested next, 02ebc53, holds c75d50c.
- The advising session, through Haochen (received on 2 Dec shortly before 21:35 UTC; dated by it "about 21:30"): the run with `--basetemp` gave 135 errors, so its request was wrong or incomplete. Write five of those errors here, with exception class, first line and test file (done: the entry of 5da8789, run 2). After the run on 02ebc53 has ended, run 02ebc53 once more with `-rfE --tb=line` but without `--basetemp`, so that the two flags can be told apart. Keep `-rfE --tb=line` from now on. Use `--basetemp` only if that second run shows it is not the cause.
- Amendment 22 (on `origin/sprint/dec7` at ea83504, committed 23:12:03 UTC; read at about 23:16 UTC): it does not tell the suite runner to stop.
  - 22.10, item 2 (with 22.12, item 10), to the suite runner through Haochen: after 02ebc53 run 2, run 458b060 with `-rfE --tb=line` and no `--basetemp`, and write for 458b060 against 02ebc53 run 2 the new failures and the ones gone; run nothing else; change nothing on machine C; from the next round.
  - 22.10, item 1: `--basetemp` is not used again.
  - 22.7, item 8: 458b060 becomes the build for part tests once the suite runner's run on it shows no new failure against 02ebc53 run 2.
  - The rest of what the pages now say for this runner is in the section "Second pass on the pages at ea83504".
- Haochen, in this session (2 Dec, about 23:15 UTC): "Amendment 22 is pushed (ea83504). Make your second pass on the pages at that commit." Done: the section "Second pass on the pages at ea83504".
- `sprint/dec7` at 4521c93 (2 Dec, 23:56; read at 00:29 UTC on 3 Dec): it changes three rows of `RULES.md`, section 4 (A-S2's, B-S1's helper sessions' and R-S1's); nothing for the suite runner.
- Amendment 23 (on `origin/sprint/dec7` at ad08096; read at about 01:45 UTC on 3 Dec): it does not tell the suite runner to stop. Read: its headings, 23.2 in full, and the lines that name the suite runner, `SUITES_C.md`, machine C or a stop.
  - 23.8, to the suite runner: "nothing new. Keep your round as your prompt and 22.10 say".
  - 23.2, item 1, point 3: the suite runner takes each new head of `sprint/int-gen-1` by itself (a round, then a wait of 30 minutes). Its run counts as the stream's test run of a commit for every test it runs. A test that machine C skips stays owed on machine A when no marker stands.
  - 23.2, item 1, point 4: a night build is the build for no HYSYS run until the suite runner's entry shows no new failure against the last tested build.
  - 23.5, item 7, and 23.8 (C-R, item 3): C-R may start Oracle 3 from 0f76395 once this note shows no new failure on it against 458b060.
  - The pytest flag `-rfE` lists failed tests and errors, not skipped ones, so this note does not name the tests that machine C skips (6 on 0f76395). With `-rfEs` pytest would name them and give their reasons. This runner changes its flags only on a word of the advising session.
- Haochen, in this session (pasted, headed "FROM HAOCHEN, Thu 3 Dec, about 02:35 UTC"; received at about 02:35 UTC): keep working through the night and do not stop to wait; where a step needs the advising session's word or his, write the request at the top of this note, push it, and take the next step that does not depend on it; set a timer of about 30 minutes, and at each timer and each step boundary fetch and read the end of `AMENDMENTS.md` on `origin/sprint/dec7`; go on by amendment 24; every rule of the prompt and of `RULES.md` stays; what only he can decide goes under "For Haochen" at the top of this note. Done: the section "For Haochen". This is the block of 24.1, item 4, which says "Whether he pasted it: not checked": it reached the suite runner.
- Amendment 24 (on `origin/sprint/dec7` at 10beff7, committed 02:49:22 UTC; read at about 02:56 UTC): it does not tell the suite runner to stop. Read: its headings; 24.1, 24.3, 24.5, 24.9 and 24.10 in full; its lines that name the suite runner, `SUITES_C.md` or machine C.
  - 24.5, item 6 (RULED): the suite runner compares each build with the build before it. The advising session also compares each entry with the entry of 458b060, the last build for part tests. A build becomes the build for part tests when its entry lists nothing beyond 458b060's list and the tests that `PARTS.md`, section 5, names in that build's row with their cause. As a help to that reading, each entry from efd0b15 on also lists its failed and erring tests that 458b060's entry does not hold. That list judges nothing, and this runner reads no `PARTS.md` for it.
  - 24.3, item 2: C-R starts Oracle 3 into `runs\c_oracle3_3` from the first build of `sprint/int-gen-1` that holds both changes of 24.2 (items 8 and 9), when the suite runner's entry on that build lists no failed and no erring test other than those of 458b060's entry and those that `PARTS.md`, section 5, names in that build's row; C-R compares the lists itself. So each entry goes on naming every failed and erring test.
  - 24.5, items 1 to 5: afccab1's counts (read from this note at cbaccbd), its two new failures with their owners (A-S1 for the `NameError`, B-S1 for the `TypeError`), and its standing: the build for no HYSYS run; 458b060 stays the build for part tests.
  - 24.10, item 1: night build 3 follows that push (efd0b15, 02:48 UTC); then a build about every 90 minutes while a marker stands on machine A, and the planned builds of Thu 3 Dec, 08:00 and 20:00. The round of this runner (a run, then a wait of 30 minutes) takes each new head.
  - 24.9 and 24.10 name nothing else for the suite runner.
- Amendment 25 (on `origin/sprint/dec7` at 17245ba, committed 03:23:26 UTC; read in full at about 03:32 UTC, at the timer during efd0b15's run): it does not tell the suite runner to stop, and it gives the suite runner no task.
  - 25.1, item 6: no test in the tree pushes a claim of the chain's real export through the checker, "So the suites cannot show this fault" (the export writes no `extra_reads`, 25.1, items 2 and 5). 25.1, item 12: `PARTS.md`, section 5, names that fault in each build's row instead. So no entry of this note can show the fault itself on a real export. B-S1's correction (2dda1f4) comes with tests of its own, and the suites run them (26.2, item 1).
  - 25.2: the build for Oracle 3 must also hold B-S1's correction of 25.1, item 9, beside the two changes of 24.2. C-R reads that build's entry here as 24.3, item 2, says.
  - 25.3, item 1: Haochen pasted the block of 24.1, item 4, on machines B and C (his words of about 02:57). For this runner, this note recorded it at a85c1ee.
  - 25.3, item 3: night build 4, at about 04:10, takes A-S1's correction of its R50 test (72d443d; 24.5, item 2) and a4b49bd. 25.3, item 5: night build 3 is efd0b15 and holds neither f7d54e2 nor the two corrections of 24.5.
- Amendment 26 (on `origin/sprint/dec7` at daa0637, committed 03:50:14 UTC; `sprint/dec7` at aa07184 since 03:56:28 UTC, with `PARTS.md`, section 5, for night build 4; read at about 04:15 UTC): it does not tell the suite runner to stop, and it gives the suite runner no new task. Read: its headings; 26.1, 26.2, 26.10 and 26.11 in full; its lines that name the suite runner, `SUITES_C.md`, machine C, a stop or the suites.
  - 26.2, item 1: for B-S1's correction of the export (2dda1f4), "the suite on machine C is its test run". 2dda1f4 adds 5 tests to `tests/optim/test_spec_loop_stage.py`; the entry on 748bc54, the first build that holds it, says how they end.
  - 26.2, item 3: night build 4 (748bc54) is the first build whose content meets 24.3 and 25.2. C-R decides on its suite entry by the rule of 24.3, item 2 (expected at about 05:00).
  - 26.2, item 4: by 24.5, item 6, efd0b15 is the build for part tests from amendment 26 on, until the entry on night build 4 is read. So the entry on 748bc54 compares with efd0b15, the build before, which is also the last build for part tests. It also lists its tests against 458b060's entry, the list that 24.3, item 2, names for Oracle 3.
  - 26.2, item 5: D1-2 ends later; the marker on machine A goes at about 07:45 or later, and "The build of Thu 3 Dec, 08:00, is then a night build like the others."
  - 26.10, item 4: the long paths of machine C ("the suite runner's line") are in the advising session's list for Haochen.
- Amendment 27 (on `origin/sprint/dec7` at d066f1d, committed 04:22:53 UTC; read at about 04:48 UTC, at the timer during 748bc54's run): it does not tell the suite runner to stop, and it gives the suite runner no task. Read: its headings; 27.1, 27.4, 27.5 and 27.6 in full; its lines that name the suite runner, `SUITES_C.md`, machine C, a stop, the suites or 748bc54.
  - 27.1, item 1: night build 4 is 748bc54 (pushed 03:52:32); it holds f7d54e2 together with 2dda1f4; "The suite runner started on it at 04:15. 26.2, item 3, stands for C-R."
  - 27.1, item 2: D1-2 reaches its budget between about 06:20 and 07:25; the word to machine A's streams comes when the marker there is gone.
  - 27.4, item 5, reads this page: the six tests of `tests/optim/test_screening_engine.py` that A-S2 reports as passing, and "the suite runner's page (`SUITES_C.md` at 5f664ff) does not name that file among its failures". A note to that reading, as under amendment 23 above: a test that this note does not name either passed or was skipped, because `-rfE` names no skipped test (6 skipped on efd0b15). This runner cannot tell the two apart from its log.
- Amendment 28 (on `origin/sprint/dec7` at 7e3878b, committed 04:48:31 UTC; read at about 05:01 UTC, after 748bc54's entry was pushed): it does not tell the suite runner to stop, and it gives the suite runner no task. Read: its headings; its opening, 28.1 and 28.6 in full; its lines that name the suite runner, `SUITES_C.md`, machine C, a stop, the suites, a night build, 748bc54 or pytest.
  - 28.6, item 1: night build 5 follows at about 05:30, after the suite's entry on night build 4 (pushed at dc73bbd, 05:00 UTC). It takes A-S1's four commits of 03:54 (3676c83, a95df63, 790966f, ee92f8c) and what B-S1 and C-R have pushed since 748bc54. The next round of this runner (about 05:32 UTC) takes it if it is the head by then.
- Amendment 29 (on `origin/sprint/dec7` at ab80398, committed 05:13:00 UTC; read at about 05:32 UTC, before 325d136's run started): it does not tell the suite runner to stop. Read: its headings; its opening, 29.1, 29.2, 29.8 and 29.9 in full; its lines that name the suite runner, `SUITES_C.md`, machine C, `-rfE`, skipped tests or a flag.
  - 29.1, item 4 (RULED, for the suite runner): "`-rfEs` in place of `-rfE`", from its first round that begins after it has read this. The entry then names each skipped test with its reason, in a list of its own after the list of failed and erring tests, whose form does not change; the counts are compared as before. Reason: an entry could not tell a passed test from a skipped one (B-S1's five tests of 2dda1f4; the six tests of `test_screening_engine.py`). Done from 325d136's run on: the round that read it had not started a run yet, and that run started at 05:32:17 UTC.
  - 29.1, items 1 to 3: on this page's entry at dc73bbd, night build 4 (748bc54) is the build for part tests in place of efd0b15 (24.5, item 6); C-R compared the two lists itself and starts Oracle 3 from 748bc54 at about 05:10.
  - 29.2, items 1 to 3: night build 5 is 325d136 (committed 05:08:17 UTC). It is the build for no HYSYS run until its entry lists nothing beyond the entry of 458b060 (24.5, item 6); its entry is expected at about 06:20.
  - 29.8: D1-2 reaches its budget at about 05:50; the word to machine A's streams comes when its marker is gone.
- Amendment 30 (on `origin/sprint/dec7` at 4c786fb, committed 05:51:54 UTC; read at about 06:05 UTC, at the timer during 325d136's run): it does not tell the suite runner to stop. Read: its headings; 30.2, 30.8 and 30.9 in full; its lines that name the suite runner, `SUITES_C.md`, machine C, the suites, a night build, skipped tests or pytest.
  - 30.2, item 5 (RULED, for the suite runner): "on Thu 3 Dec, from 17:30 until your entry on the build of Thu 20:00 is pushed, the wait of your step 6 is 5 minutes in place of 30 whenever your note already holds the head, and after a round you start the next round at once when a new head stands. After that entry the wait is 30 minutes again." For the gate build and the build of 20:00 this runner's entry is the test run that counts, whether or not a marker stands on machine A. The advising session makes no build between about 16:10 and 18:10.
  - 30.2, items 1 and 7: a build at about 16:00 (its entry at about 16:50), then the gate build at about 18:10 (its entry at about 19:00). A new failure in the gate build's entry makes it the build for no HYSYS run; then a second gate build follows, with its round, about 45 minutes.
  - 30.2, item 6: C-R's marker names no search between Thu 17:45 and the push of this runner's entry on the gate build.
  - 30.2, item 8: the gate build is the build for part tests when its entry lists no failed and no erring test beyond the entry of 458b060 (24.5, item 6); B-S1 compares the two lists itself.
  - 30.8: D1-2's budget at about 06:15, then the cold verification; the marker on machine A stands until then.
- Amendment 31 (on `origin/sprint/dec7` at 4177a04, committed 06:38:12 UTC; read at about 06:49 UTC, at the start of the round of night build 6): it does not tell the suite runner to stop. Read: its headings; 31.1, 31.3 and 31.6 in full; its lines that name the suite runner, `SUITES_C.md`, machine C, `--no-fold-skipped`, `-rfE`, skipped tests, a proof or pytest.
  - 31.1, items 1 to 4: on this page's entry at 3d1a977, the advising session reads the cause of the two new failures of 325d136 as machine C's temp folder, not the build. RULED: the row of 325d136 in `PARTS.md`, section 5, names the two tests with that cause, and 325d136 is the build for part tests in place of 748bc54. "For every later build, the gate build included, the comparison of 24.5, item 6, and of 30.2, items 7 and 8, reads: no failed and no erring test beyond the entry of 458b060 and these two tests. That holds for each of the two only while it ends in an error that names a path of 260 characters or more under pytest's temp folder; if one of them ends in any other way, it is a new failure." So, from 11c0149 on, each entry's comparison with 458b060's entry also says how each of the two tests ends: its error and the length of the path it names.
  - 31.1, item 5 (a), a proof asked of the suite runner, "after the round it is in (one command of about two minutes; it judges nothing)": in the run folder, detached at 748bc54, run `python -m pytest "tests/optim/test_scenario_evidence.py" -rfEs --tb=line` without `--basetemp`, the whole file; write the temp folder's name, the outcome of the two tests and, for each failure of the file, the error and the length of the path it names; then return the folder to the build. "If they pass there under a temp folder with a three-digit number, write that at the top of your note." This runner read it at the start of the round of night build 6 (its run started at 06:50:10 UTC), so it runs the proof when that round's entry is pushed (about 07:35), with the same environment as each round's command (`PYTHONPATH` set to the run folder, `-q -p no:cacheprovider` added so that nothing is written into the run folder). 31.1, item 5 (b): the advising session runs the same file on machine A. Done from 07:39:53 to 07:41:53 UTC, after the entry of 11c0149 was pushed: the entry "Proof of 31.1, item 5 (a)".
  - 31.1, item 7: "The suite runner's request of 06:18, RULED: yes. From your next round on the flags are `-rfEs --no-fold-skipped --tb=line`." Done from 11c0149's run on (started 06:50:10 UTC).
  - 31.1, item 8: B-S1's seam test of 26db189 ran for the first time in a build and passed; the three more skipped tests are B-S2's tests of 8283bea, which wait for `check_column_feeds` (in night build 6).
  - 31.3, items 1, 2 and 5: night build 6 is 11c0149 (06:34); it is the first build that holds `check_column_feeds` (5c817c5) and both halves of 26.8 (eb83f5d and f3c8c35). "The suite runner takes it in its round of about 06:50; its entry comes at about 07:35."
  - 31.6: `--no-fold-skipped` (31.1, item 7) is among the rulings on Haochen's list; long paths on machine C are under "His hands" (31.1, item 6).
- Amendment 32 (on `origin/sprint/dec7` at 94b212d, committed 07:05:52 UTC; read at about 07:22 UTC, at the timer during 11c0149's run): it does not tell the suite runner to stop, and it gives the suite runner no task. Read: its headings; 32.1, 32.2 (items 5 and 8) and 32.7 in full; its lines that name the suite runner, `SUITES_C.md`, machine C, skipped tests, pytest or the suites.
  - 32.2, item 5, to R-S1: "The suite runner's round on machine C counts as your test run for every test it runs. A test it skips stays owed until no marker stands." 32.2, item 8: R-S1's test through B-S1's `writer.LoggedBlock` skips where that module is not in the checkout and runs in each build's suite on machine C.
  - 32.4, item 2: C-R's half of 26.8 (f3c8c35) counts as tested beyond `test_run_case.py` when this page's entry on night build 6 is read. 32.1, item 2: R-S1's second pass of its rehearsal follows the entry of night build 6 or of a later build.
  - 32.1, item 1: D1-2 reached its budget at 06:15:23 and is in F1's cold verification; the marker on machine A goes at about 10:20 at the latest.
- Amendment 33 (on `origin/sprint/dec7` at 166c0fa, committed 07:32:34 UTC; read in full at about 07:37 UTC, after 11c0149's run had ended): it does not tell the suite runner to stop, and it gives the suite runner no new task.
  - 33.1, items 1 to 3: the build of Thu 08:00 is 3fc8dc1 (07:27:49; `sprint/int-gen-1` stands at it since 07:28), a night build of six merges: `sprint/dec7` 94b212d, A-S1 3cd43eb, B-S1 ff8e30c, P-S1 66c068c, C-R a9a6ad7, R-S1 f2c3ae0. New code against night build 6: B-S1's 41e88dd, 2a8c9a0 and ff8e30c; C-R's 1a196cb and f17fa8f. "The suite runner takes it in its next round; its entry is expected at about 09:00."
  - 33.3, item 4 (a): three tests of B-S1 that run against C-R's wrapper skip on B-S1's branch; "their first run is the suite's round on 3fc8dc1". The entry on 3fc8dc1 says how they end.
  - 33.2, items 1 and 2: B-S1's rehearsal P5-2 runs from 3fc8dc1 or a later build once that build's entry is read and compares as 31.1, item 4, says; a first pass may run from night build 6 once its entry is read and compares clean. B-S1 compares the lists itself.
  - 33.6, item 4: night build 6 and 3fc8dc1 are the two candidates for the build for part tests with an entry before 15:00. 33.6, item 5: at Thu 20:00 the advising session reads on the entry of the build of 20:00 whether `sprint/int-gen-1` is green.
- Amendment 34 (on `origin/sprint/dec7` at 1d13753, committed 07:54:47 UTC; read in full at about 08:14 UTC, at the end of the wait after the proof): it does not tell the suite runner to stop, and it gives the suite runner no new task.
  - 34.1, items 1 and 2: on the entry at 841823a, night build 6 (11c0149) is the build for part tests (24.5, item 6; 31.1, item 4).
  - 34.1, item 3: on the proof at 5f17bdf, "the two failures come with the temp folder's number and not with a change of night build 5: the ruling of 31.1, item 4, stands." The proof (b) runs on machine A in the test window.
  - 34.1, item 4: C-R's half of 26.8 (f3c8c35) now counts as tested beyond `test_run_case.py` (32.4, item 2).
  - 34.1, item 5, and 34.3, item 2: the round of about 08:14 takes 3fc8dc1, and its entry is expected at about 09:00; the three tests against C-R's wrapper run first in it. Taken: that run started at 08:14:26 UTC.
  - 34.2, item 7: from the gate build (about 18:10) until the advising session writes that the build of Thu 20:00 is made, the streams push notes only.
- Amendments 35, 36 and 37 (on `origin/sprint/dec7` at a668338; 37 committed at 08:45:04 UTC; read in full at about 08:46 UTC, at the timer during 3fc8dc1's run): none tells the suite runner to stop, and none gives it a new task.
  - 35.2: the proof (b), the advising session's run of `tests/optim/test_scenario_evidence.py` on machine A at 3fc8dc1 (long paths on, temp folders with four-digit numbers): 80 passed, exit 0. "With the proof (a) (34.1, item 3), both proofs hold the ruling of 31.1, item 4."
  - 36.1, item 5 (3): a build follows as soon as B-S1's head holds its option (a); "The suite runner takes it in its next round."
  - 37.2: two tests of `tests/optim/test_pareto_run.py` (`test_finish_and_repeat_stopped_e3[0]` and `test_weight_only_cli_uses_named_c0_snapshot_for_legacy_record`) fail on machine A at 11c0149 since A-S2's ffea21e, while "On machine C both tests fail with the long-path error before and after ffea21e, so no entry of `SUITES_C.md` shows the change." From now on the advising session runs on machine A, for each build that becomes the build for part tests and for the gate build, the test files whose failures on machine C are path errors (37.2, item 4). Long paths on machine C go to Haochen's list again, "with more weight than before" (37.2, item 6; 37.7).
- Amendments 38 and 39 (on `origin/sprint/dec7` at 3ecf4b7; 39 committed at 09:14:36 UTC; read in full at about 09:33 UTC, at the end of the wait after 3fc8dc1's entry): neither tells the suite runner to stop, and neither gives it a new task.
  - 38.1, items 1 to 4: the build 9c49c86 (08:51; `sprint/int-gen-1` stands at it since 08:54) holds B-S1's 68f42f7 (request 4, option (a)), C-R's 5dcbc66, P-S1's T14 and tests of A-S1, A-S2 and R-S1; "The suite runner takes the build in its next round; its entry is expected at about 10:15." Taken: its run started at 09:33:10 UTC.
  - 38.1, items 5 to 7: on the entry at 6f35ee0, the advising session reads the cause of 3fc8dc1's new failure (`tests/optim/test_spec_loop_web_step.py::test_without_c_rs_wrapper_web_is_refused`) from the code as "a fault of the test", for B-S1 to confirm, and names it with that cause in the rows of 3fc8dc1 and 9c49c86: "So 3fc8dc1 is a build for part tests from 09:02 (24.5, item 6), beside 11c0149, and the same failure in the entry of 9c49c86 does not hold P5-3."
  - 38.1, item 8: B-S1's P5-3 runs from 9c49c86 once its entry is read and lists nothing beyond the entry of 3fc8dc1. The entry on 9c49c86 compares with 3fc8dc1, the build before, as each entry does.
  - 39.2, item 3: the 20 failures of the old M2 check (37.2, item 4 (b): in `test_m2_run6_evidence.py`, `test_m2_first_e1_driver.py`, `test_m2_first_e1_attestation.py` and `test_m2_first_e1_attempt3.py`) "are named with this cause for every build from now on. They keep no build from being a build for part tests." This runner's lists go on naming every failed test as before.
- Amendment 40 (on `origin/sprint/dec7` at d1715cc, committed 09:43:53 UTC; read in full at about 10:05 UTC, at the timer during 9c49c86's run): it does not tell the suite runner to stop, and it gives the suite runner no new task.
  - 40.2, items 3 and 4: B-S1's P5-3 runs from 9c49c86 once its suite entry is in (about 10:15) and lists nothing beyond 3fc8dc1's entry (38.1, item 8). B-S1's fix of its own test is pushed (1a6c72b, tests only) and is in the next build.
  - 40.7, item 3: "One more build is made once the suite's entry on 9c49c86 is read, at about 10:20. It takes B-S1's test fix and C-R's 6c05efb, so that the suite shows them before the pushes of 15:45." The builds of about 16:00 and of 18:10 (the gate build) stay as planned.
  - 40.7, item 2: the advising session runs on machine A, with no HYSYS, the ten files that machine C cannot run, at 9c49c86 (37.2, item 4).
- Amendment 41 (on `origin/sprint/dec7` at 1cfab82, committed 10:22:31 UTC; read in full at about 10:49 UTC, at the end of the wait after 9c49c86's entry): it does not tell the suite runner to stop, and it gives the suite runner no new task.
  - 41.2, items 1 and 2: the suite's entry on 9c49c86 is read (against 3fc8dc1: no new failure, no new error, none gone), so 9c49c86 is a build for part tests from 10:20, and B-S1's P5-3 runs from it.
  - 41.2, item 3: the advising session's run of the ten files on machine A at 9c49c86 (09:40:38 to 09:48:02): 251 passed, 25 failed, 3 skipped, the same 25 tests as at 3fc8dc1.
  - 41.2, item 4: the build 8503fe8 (committed 10:20:35; `sprint/int-gen-1` at it since 10:20:54) holds B-S1's test fix 1a6c72b and C-R's 6c05efb, and no change of `sketch2sim`. "The runner's round on it starts at about 10:50; its entry is expected at about 11:35." Taken: that run started at 10:50:08 UTC.
  - 41.2, item 5: the next builds stay as planned: about 16:00 (pushes by 15:45), 18:10 (the gate build) and 20:00.
  - 41.1 (a correction of 39.2, item 1): the advising session ran the four files of the old M2 check on machine A on fresh trees. 18 of the failing tests failed on every fresh checkout before the sprint began, and the sprint's changes add three. Three pinned files (`run_folder.py`, `settings/loader.py`, `settings/workbook.py`) match their pin only with CRLF line endings, and "a fresh checkout, an export and every worktree of the sprint hold them with LF". The run folder of this runner is such a worktree (see "Working folder and branch"). The ruling of 39.2 stands: nothing changes before the tag.
- Amendment 42 (on `origin/sprint/dec7` at c0d8b68, committed 11:46:25 UTC; read in full at about 11:54 UTC, at the timer in the wait after 8503fe8's entry): it does not tell the suite runner to stop, and it gives the suite runner no new task.
  - 42.2, items 1 and 2: the suite's entry on 8503fe8 is read (against 9c49c86: no new failure, no new error, one failure gone, B-S1's `test_without_c_rs_wrapper_web_is_refused`, which passed; beyond 458b060's entry only the two tests of 31.1, item 4), so 8503fe8 is a build for part tests from 11:40. No HYSYS run is planned from it.
  - 42.2, item 3: the midday build 0b94350 (committed 11:41:01; `sprint/int-gen-1` at it since 11:41:14) adds C-R's seam test c3e1028 and notes; no file of `sketch2sim` or `tools` changes. "Now that round holds the seam test, and its entry (about 12:55) comes three hours before the build of about 16:00." To C-R: "the 13 cases must pass in that entry, none skipped". Taken: the round of about 12:09 runs 0b94350, and its entry says how each case of the seam test ends. (A fact of the round, for the reading of item 3: by its step 1, a head that this note already holds is not run again, and the round waits instead; so the round of about 12:09 would not have run 8503fe8 a second time.)
  - 42.2, item 4: the next builds stay as planned: about 16:00 (pushes by 15:45), 18:10 (the gate build) and 20:00.
  - 42.3, item 2: proposal 2 is due by Fri 4 Dec, 15:45, and the advising session makes a build for it at about Fri 16:00: "Its suite entry comes at about 16:50." Small patches may still be pushed until Fri 17:45 for the build of Fri 18:00.
  - No other item of amendment 42 names the suite runner or machine C.
- Amendments 43 and 44 (on `origin/sprint/dec7` at f3e67bc; 43 committed at 13:29:29 UTC, 44 at 14:10:11 UTC; read in full at about 16:28 UTC, after the stop of machine C): neither tells the suite runner to stop.
  - 43.1, item 4: "Suite runner, when you read this: go on as your page says, from the head of `sprint/int-gen-1` at your next round, and write one line on what held the round of 12:09 back." 44.2, item 4: "C-R and suite runner, when you are back: one line each in your note on what stopped you and when you went on. The suite runner then takes the head of `sprint/int-gen-1` at its next round as before; while both run, both results are read (43.2, item 3)." Done: the line on the stop, under the state line, and the round on 2ee713c from 16:29:14 UTC.
  - 43.2, items 1 to 3: while the runner is silent, the advising session runs the runner's own command on machine A (at 0b94350 from 13:27:30; on the build of about 16:00 from about 16:01; on the gate build from about 18:11), and a build's suite entry is that run, compared with its run on the build before. "If the runner's entry on a build comes first, both are read."
  - 44.1: the advising session's run on machine A at 0b94350 (13:27:30 to 14:07:47): 25 failed, 10455 passed, 6 skipped, no error; 10486 tests, the 10473 of this note's entry on 8503fe8 and the 13 cases of C-R's seam test, which all passed. The 25 are in this note's entry on 8503fe8 too, and its other 104 passed there. 0b94350 is a build for part tests from 14:10, and that run is machine A's baseline.
  - 44.2, items 2 and 3: machine C was taken as stopped until a push came from it; nothing waits on machine C before Friday.
  - 43.3 to 43.5, 44.3 and 44.4 give the suite runner no task.
- Amendment 45 (on `origin/sprint/dec7` at efe7088, committed 16:29:29 UTC; read in full at about 16:31 UTC, during 2ee713c's run): Haochen is back and the night word of amendment 24 has ended; the rulings of amendments 24 to 44 stand until he takes one back. It does not tell the suite runner to stop.
  - 45.6, item 2: "Suite runner: go on as before from the head of `sprint/int-gen-1`, and write one line in your page on what stopped the machine and when you went on." Done: the line on the stop, under the state line. After 2ee713c come the gate build at about 18:10 and the build of Thu 20:00, "with the short wait of 30.2, item 5; for both your entry is the test run that counts." The advising session's run on machine A at the gate build is read beside this runner's (43.2, item 3); "If your entry on the gate build is not pushed by about 19:05, I give the word on my run, as 43.2 has it, and read yours when it comes." For the build after the reading (about 22:15), while the smoke's marker stands on machine A, "your entry is that build's suite entry."
  - 45.6, item 4: C-R is asked for a proposal of a development search on machine C tonight. "The suite runner comes first on machine C: its entries on the gate build, on the build of Thu 20:00 and on the build of about 22:15 are not held back." Such a search would start after the entry on the build of about 22:15 (about 23:00), with its deadline before Fri 4 Dec, 12:00. This runner's rule on C-R's marker stays: while it names a search, no round starts.
  - 45.7: the build of about 16:00 is 2ee713c (five merges on 0b94350; no file of `sketch2sim`, `tools` or `tests` differs from 0b94350). The advising session's run on machine A at 2ee713c (15:46:56 to 16:28:15): 25 failed, 10455 passed, 6 skipped, no error, the same 25 and 6 as at 0b94350; so 2ee713c is a build for part tests from 16:30. On machine A a new failure on the gate build is any failed or erring test beyond those 25, and all 25 are in this note's entry of 458b060 (45.7, item 4).
  - 45.9: "Machine C slept for four hours today. Whether its power setting changes is his to decide." See "For Haochen", item 2: the System log shows two restarts for updates and no sleep or standby event after them.
  - 45.1, item 3, Haochen's word of about 15:56, written to the advising session: "I wake machine C up, you are free to run anything on it now." This runner's brief does not change with it (45.6, item 2: "go on as before"): it runs nothing but the suites and changes nothing on machine C.
  - 45.2 to 45.5, 45.8 and 45.10 give the suite runner no task. The changed lines of `RULES.md` (section 6: B-S1's exception for five files of its rerun's folder) and `TIMELINE.md` (section 2: a late part of NG1) change nothing in its round.
- Amendment 46 (on `origin/sprint/dec7` at 2693a89, committed 17:25:20 UTC; read in full at about 17:31 UTC, at the first look of the 5-minute waits): it does not tell the suite runner to stop, and it gives the suite runner no task. It is about how a price row meets a feed in a chain run, B-S1's change of the feed's id (held until the line that the build of Thu 20:00 is made), the price rows of the cs4 workbook, proposal 2 and a paper session on machine A; "It changes nothing for tonight", and it "names no gate build. The word comes with the next amendment."
- Amendment 47 (on `origin/sprint/dec7` at 0041fd9, committed 18:12:37 UTC; read in full at about 18:15 UTC, before the round on the gate build): it does not tell the suite runner to stop, and it gives the suite runner no task. It is about E1's plausibility bound (K = 100, by Haochen's word), built by A-S2 with tests first, reviewed by A-S3 and pushed by Fri 4 Dec, 10:00; "Nothing here changes tonight's reruns or tonight's smoke." It names no gate build: "The word comes with the next amendment."
- Amendment 48 (on `origin/sprint/dec7` at f905eaf, committed 19:01:39 UTC; read in full at about 19:03 UTC, at the step boundary after the gate build's entry): it does not tell the suite runner to stop. It is the word for the reruns of NG1: the gate build is b8e6c0f, and from now on it is the build for part tests (48.1; 48.2, item 1).
  - 48.1, item 5, reads this runner's entry on b8e6c0f (the page at 23b25a9): "So both runs are read (45.6, item 2), and no test fails or errs beyond its own machine's baseline." The advising session's run at b8e6c0f on machine A (18:10:35 to 18:51:18 UTC): 25 failed, 10458 passed, 6 skipped, no error, and "Three more tests pass than at 2ee713c" (48.1, item 4).
  - 48.2, item 8: until the reading of NG1 at 22:00, the advising session merges into `sprint/int-gen-1` only commits whose changed files all lie under `docs/optimization/sprint/progress/` or `docs/optimization/sprint/briefs/`, or are `PARTS.md`. Code stays local until its line that the build of Thu 20:00 is made, and the build of about 22:15 takes it (48.5, item 5). The round takes each new head as before.
  - 48.3: no search runs on machine C tonight. C-R's rehearsal of NG3's path on the section runs from the build of about 22:15 "if the suite runner's entry on it shows no new failure", and from b8e6c0f otherwise; "C-R reads the entry itself" (item 3). Item 5: "The suite runner comes first. The chain run is no search and does not stop the runner (30.2, item 6). The one evaluation names a search for at most 20 minutes: C-R starts it between two of the runner's rounds." The marker rule of the round stays as it is: while C-R's marker names a search, the round waits and looks every 10 minutes.
  - 48.8, items 1 and 2: the stop of 12:03 and the pause of Windows Update (see "For Haochen", item 2). Item 3: "No session looks at a run more often than its prompt or an amendment says." This runner's looks stay as 30.2, item 5, has them.
  - 48.4 to 48.7 and 48.9 to 48.12 give the suite runner no task. The amendment changes `PARTS.md` (section 5: the gate build's row) and no other page.
- Amendment 49 (on `origin/sprint/dec7` at 0afa794, committed 20:01:55 UTC; read in full at about 20:04 UTC, before the round on d9b1d79): it does not tell the suite runner to stop. It is the line that the build of Thu 20:00 is made: d9b1d79, nine merges, and the code and the inputs are the gate build's, byte for byte (49.1, items 1 and 2).
  - 49.1, item 4: "Suites: none on machine A, because the smoke's marker stands. Machine C's entry on d9b1d79 is this build's suite entry."
  - 49.2: the held code is released. "The build of about 22:15 takes what is pushed by 22:05. Its suite entry is machine C's, because no pytest runs on machine A while the smoke's marker stands."
  - 49.6, item 3, asks machine C's reviewer for the prompt audit of A3's user message after B-S2's push. It is not addressed to the suite runner, which audits nothing.
  - 49.3 to 49.5 and 49.7 to 49.9 give the suite runner no task. The amendment changes `PARTS.md` (section 5: the row of the build of Thu 20:00) and no other page.
- Amendment 50 (on `origin/sprint/dec7` at 529cdbc, committed 20:19:37 UTC; read in full at about 20:36 UTC, at the timer's look during the run on d9b1d79): it does not tell the suite runner to stop. It names an early build with the released code, edd73ed (committed 20:16:51 UTC; seven merges; 37 files differ from d9b1d79, 27 of them under `sketch2sim`, `tools` or `tests`), which "is not the build for part tests, and no run starts from it, until machine C's entry on it is read" (50.1, item 7).
  - 50.2, item 1: "For the suite runner: take edd73ed as your next round, at once after your entry on d9b1d79. RULED: the rule of 30.2, item 5, holds again tonight, until your entry on the build of about 22:15 is pushed: the wait of your step 6 is 5 minutes whenever your note already holds the head, and after a round you start the next round at once when a new head stands." This runner does so: the run on d9b1d79 goes on to its end, and edd73ed is the next round.
  - 50.2, item 2: A-S1, A-S2, R-S1 and B-S1 read this runner's entry on edd73ed "when it comes, at about 21:40". Item 6: gate NG1 is read at 22:00 on d9b1d79.
  - 50.2, items 3 to 5, and 50.3 give the suite runner no other task. The amendment changes `PARTS.md` (section 5: the row of the build of Thu 20:16) and no other page.
- Amendment 51 (on `origin/sprint/dec7` at 6e9292d, committed 21:26:36 UTC; read in full at about 21:35 UTC, after the entry on edd73ed was pushed): it does not tell the suite runner to stop, and it gives the suite runner no task. Gate NG1 is met, read on d9b1d79, the build of Thu 20:00 (51.1, item 1), whose suite entry is this runner's (49.1, item 4).
  - 51.9, item 3: "The night's next build follows as soon as machine C's entry on edd73ed is read; the amendment that names it says what it holds (50.2, item 3, planned it for about 22:15)." The round takes each new head as before, with the 5-minute waits of 50.2, item 1.
  - 51.2 to 51.8 and 51.10 give the suite runner no task. The amendment changes `PARTS.md` (section 3: rows P2, P3, P5, P13, P14, P15 and P16) and no other page.
- Amendment 52 (on `origin/sprint/dec7` at 6e5fbd1, committed 21:42:52 UTC; read in full at about 22:06 UTC, at the timer's look during the run on 0e9d433): it does not tell the suite runner to stop. Haochen's words of about 21:20 and 21:23 bring work forward on machines B and C.
  - 52.2, item 4: "The suite runner's short wait (30.2, item 5), which 50.2, item 1, set for tonight, holds until Fri 08:00." So the wait is 5 minutes whenever this note holds the head, until Fri 4 Dec, 08:00 UTC, and a new head is taken at once (the Resume, below, says so now).
  - 52.6: 0e9d433 is "the build that 48.3, 49.2 and 50.2 call 'the build of about 22:15', brought forward". Item 5: "Its suite entry is machine C's own entry on it"; B-S1 and C-R "each read that entry themselves and start once it shows no new failure against the runner's entry on edd73ed". Item 7 reads this runner's entry on edd73ed.
  - 52.5: after its rehearsal, C-R runs Oracle 3 through the chain on machine C and one evaluation on its base; item 7: "the suite runner comes first". The marker rule of the round stays as it is.
  - 52.1, 52.3, 52.4 and 52.7 to 52.9 give the suite runner no task. The amendment changes `PARTS.md` (section 5: the row of the build of Thu 21:28) and no other page.
- Amendment 53 (on `origin/sprint/dec7` at fa9db20, committed 21:57:36 UTC; read in full at about 22:07 UTC, at the same look): it does not tell the suite runner to stop. It names the build 1552ec5 (committed 21:49:10 UTC; eight merges; against 0e9d433 it changes `sketch2sim/optim/spec_loop/column_step.py` and `tests/optim/test_spec_loop_column_step.py`, both by B-S1's 35288a7).
  - 53.1, item 4: "The suite runner takes 1552ec5 after its round on 0e9d433 (the short wait holds, 52.2, item 4). Its entry on 0e9d433 is expected at about 22:20 and its entry on 1552ec5 at about 23:05."
  - 53.2: B-S1's and C-R's rehearsals and C-R's runs of 52.5 take 0e9d433, each once this runner's entry on 0e9d433 shows no new failure; the held try of 52.4 would take 1552ec5 "once machine C's entry on 1552ec5 shows no new failure against its entry on 0e9d433".
  - 53.3 to 53.8 give the suite runner no task. The amendment changes `PARTS.md` (section 5: the row of the build of Thu 21:49) and no other page.
- Amendment 54 (on `origin/sprint/dec7` at 8b34b75, committed 22:20:48 UTC; read in full at about 22:21 UTC, after the entry on 0e9d433 was pushed and before the round on 1552ec5): it does not tell the suite runner to stop. By Haochen's word of about 22:06, on Thu 3 and Fri 4 Dec a development run of whole cs4 on machine B may start from a build that is not green "when machine C's suite entry on that build shows no new failure and no new error, without a full suite on machine A" (54.2, item 6; the sentence stands in `RULES.md`, section 6, and `TIMELINE.md`, sections 1, 2 and 5 carry it).
  - 54.2, item 3: "No new failure" is read so: "the suite runner's entry on the build, in `SUITES_C.md` on `sprint/c-suites`, lists no failed test and no error that its entry on the last tested build does not list, and that former entry was itself read so. An error counts as a failure here; the runner lists the two apart."
  - 54.3, item 1 (b): B-S1's try of whole cs4 starts from 1552ec5 only when this runner's entry on 1552ec5 shows, against 0e9d433, "New failures: none." and "New errors: none.", and its entry on 0e9d433 the same against edd73ed. Item 2: "If machine C's runner writes no entry on 1552ec5, because `sprint/int-gen-1` moved on before its round, no try starts until an amendment names a build for it; I make no new build before the runner has begun its round on 1552ec5." This runner's round on 1552ec5 began at 22:22:00 UTC.
  - 54.1 and 54.4 to 54.6 give the suite runner no task. The changed lines of `RULES.md` (section 6, "Integration branch") and `TIMELINE.md` (sections 1, 2 and 5) carry the exception of 54.2 and the reading of NG2 (b) from B-S1's copies; they change nothing in the round.
- Amendment 55 (on `origin/sprint/dec7` at 11c43b5, committed 22:29:50 UTC; read at about 22:52 UTC, at the timer's look during the run on 1552ec5): it does not tell the suite runner to stop, and it gives the suite runner no task. Gate NG2 is met, read early (52.2, item 3). The amendment changes `PARTS.md` (section 3: rows P6 and P7) and no other page.
- Amendment 56 (on `origin/sprint/dec7` at 6120fb4, committed 23:04:00 UTC; read at about 23:08 UTC, after the entry on 1552ec5 was pushed): it does not tell the suite runner to stop, and it gives the suite runner no task. It asks C-R two questions on the case label of test 2. "Pages changed: None."
- Amendment 57 (on `origin/sprint/dec7` at 188b4a4, committed 23:17:19 UTC; read at about 23:18 UTC, at the 5-minute look): it does not tell the suite runner to stop, and it gives the suite runner no task. 57.1 reads this runner's entries on 0e9d433 and on 1552ec5 ("New failures: none.", "New errors: none." in each), and item 3: "B-S1 read the entry itself and started the try at 23:09:02 from 1552ec5". 57.1, item 2, gives 18db183 for the entry on 1552ec5: the entry itself was pushed at 23:07:47 UTC in 803c199, and 18db183 (23:08:15 UTC) added the record of amendment 56. The amendment changes `PARTS.md` (section 5: the rows of 0e9d433 and 1552ec5) and `STRUCTURE.md` (section 11: item 25), which give the suite runner no task.
- Amendment 58 (on `origin/sprint/dec7` at 4c10ce3, committed 23:28:59 UTC; read at about 23:33 UTC, at the 5-minute look): it does not tell the suite runner to stop, and it gives the suite runner no task. It enters custody rows of the test inputs in `FREEZE.md` on Haochen's word, and changes no other page. This runner reads nothing of `FREEZE.md` (rule 15): it read the amendment's heading and its lines that bear on the round, and not the rows that it enters.
- `origin/sprint/dec7` at ecb930a (committed 23:55:27 UTC; seen at the look of 23:58 UTC): a commit that changes `FREEZE.md` alone, with no amendment; this runner did not read it (rule 15). Amendment 59, 59.6, says what it is and: "A build session reads none of it (rule 15)."
- Amendment 59 (on `origin/sprint/dec7` at f85287d, committed Fri 4 Dec, 00:02:22 UTC; read in full at about 00:04 UTC, at the 5-minute look): it does not tell the suite runner to stop, and it gives the suite runner no task.
  - 59.1, item 5: the advising session makes the next build tonight, "as soon as my full suite at 1552ec5 has ended" on machine A (running since Thu 23:31, 59.4, item 5); amendment 60 names it. Item 6: B-S1's second try of whole cs4 from that build needs "machine C's entry on that build shows no new failure and no new error against 1552ec5, whose own entry was read so (57.1, item 2)". The round takes that build as each new head, with the 5-minute waits (52.2, item 4).
  - 59.5, item 3: "No new HYSYS run on machine C before my next amendment for C-R". Item 2 asks machine C's prompt reviewer for the audit of A3's user message at a9d5022; it is not addressed to the suite runner.
  - 59.2 to 59.4, 59.7 and 59.8 give the suite runner no task. "Pages changed: None by this amendment."
- Amendment 60 (on `origin/sprint/dec7` at 5b33608, committed Fri 4 Dec, 00:48:54 UTC; read in full at about 00:57 UTC, after the entry on b7c9242 was pushed and before the round on 6da4cf3): it does not tell the suite runner to stop, and it gives the suite runner no task.
  - 60.1, item 3: "Machine C's runner took the build by itself: by `SUITES_C.md` its round on b7c9242 runs since 00:09:46." Item 6: the next build "holds 202a9a3 and 79eb409, and amendment 61 names it". 6da4cf3 (committed 00:49:59 UTC) holds both (`git merge-base --is-ancestor`); at 00:58 UTC no amendment names it. The round takes it as the new head, at once (52.2, item 4).
  - 60.2, items 1 and 2: the build of the run for NG3 is b7c9242, and it "may be used once B-S1 reads", in this note, "the entry on b7c9242 with the runner's lines "New failures: none." and "New errors: none." against 1552ec5". This runner's entry on b7c9242 was pushed at 00:56:07 UTC in 88e5c6e, with those two lines against 1552ec5.
  - 60.6, item 1: by Haochen's word of 00:19, one development search for timing runs on machine C tonight, at `--solve-budget 220 --morris-r 4 --backbone-evals 24`, "after the suite runner's entry on tonight's build"; for this one search it lifts "no search on machine C tonight" (48.3, item 1; 52.5, item 7). Item 4: its start "waits for an amendment of its own, which follows tonight (61 or 62)", which gives the advising session's word on two points, the first: "the search holds back the suite runner's entries while it runs (45.6, item 4; 48.3, item 1)". The round's marker rule stays as it is: while C-R's marker names a search, no round starts, and the runner looks every 10 minutes.
  - 60.3 to 60.5 and 60.7 to 60.9 give the suite runner no task. The amendment changes `PARTS.md` (section 3: rows P14 and P16; section 5: the rows of 1552ec5 and b7c9242), `RULES.md` (section 4: A-S3's and A-S2's rows; section 6: the second exception for byte copies and a sentence on the side build; the last section: a third exception for `hysys\session.py`) and `TIMELINE.md` (section 2: how NG3 is read). This runner read those changed lines; they change nothing in the round.
- Amendment 61 (on `origin/sprint/dec7` at 0df13cf, committed Fri 4 Dec, 01:02:19 UTC; read in full at about 01:07 UTC, at the 5-minute look during the run on 6da4cf3): it does not tell the suite runner to stop, and it gives the suite runner no new task.
  - 61.1, item 3: "Machine C's runner ended its round on b7c9242 at 00:55 and takes this build by itself." This runner's round on 6da4cf3 runs since 00:59:12 UTC.
  - 61.2, item 2, reads this runner's entry on b7c9242 (88e5c6e): "against 1552ec5 it reads "New failures: none. New errors: none.", with 23 tests more, all passed"; item 3: "60.2, item 2, holds for b7c9242".
  - 61.4, item 1: a chain run, "and any other run that calls an agent", may start from 6da4cf3 when B-S2's top line begins `LIVE CHECK OF A1 AT 6da4cf3: PASSED` and "(b) the entry on 6da4cf3 in `SUITES_C.md` on `origin/sprint/c-suites` reads "New failures: none." and "New errors: none." against b7c9242". 61.5, item 3, makes the same entry a condition of the second try of whole cs4 from 6da4cf3. This runner's entry on 6da4cf3 compares with b7c9242, its last result, as each entry compares with the last result.
  - 61.5, item 4: a later build may follow on B-S1's `BUILD REQUEST:` line, at the advising session's looks of about 01:40, 02:30 and 03:40. The round takes each new head as before (52.2, item 4).
  - 61.3, 61.6 and 61.7 give the suite runner no task. The amendment changes `PARTS.md` (section 5: the rows of b7c9242 and 6da4cf3) and `STRUCTURE.md` (section 11, item 25), which give the suite runner no task.
- `origin/sprint/dec7` at ca37b33 (committed Fri 4 Dec, 01:19:43 UTC; seen at the 5-minute look of 01:22 UTC, during the run on 6da4cf3): a commit that changes `FREEZE.md` alone, with no amendment; this runner did not read the page (rule 15). Amendment 62, 62.12, item 2, says what the commit is.
- Amendment 62 (on `origin/sprint/dec7` at c4d3efa, committed Fri 4 Dec, 01:44:09 UTC; read in full at about 01:47 UTC, after the run on 6da4cf3 and before its entry was pushed): it does not tell the suite runner to stop. It lets C-R's timing search on machine C start from 6da4cf3, and it holds the suite runner while the search's marker stands.
  - 62.2, item 1: of the two conditions of 61.4 for 6da4cf3, "Open is (b), the suite runner's entry on 6da4cf3 ... Until that entry is pushed, C-R waits." If the entry showed a new failure or a new error against b7c9242, the search would take b7c9242. 62.4, item 2 (a): C-R starts the search when "the suite runner's entry on the build is pushed (62.2, item 1), and no round of the runner is running right before the start". 62.13, item 1: "The release of 61.4 waits only for machine C's entry on the build."
  - 62.4, item 4: "While C-R's marker names the search, the suite runner starts no round (16C.2, item 4). I accept this for this one search; it lifts "the suite runner comes first: its entries are not held back" (45.6, item 4; 48.3; 52.5, item 7) for its length." The launcher writes the marker just before its first HYSYS start and removes it when its last HYSYS has ended, so "a round of the runner can start in those two gaps, and it starts only on a new build"; the advising session pushes no build before Fri 03:00 unless 52.6, item 6, asks for one, and C-R writes down afterwards any round that ran inside the launcher's run. This runner does so: no round while the marker names a search, a look every 10 minutes, and outside the marker a round only on a new head, as before.
  - 62.4, item 5: a build made while the search runs is read by the advising session's full suite on machine A when no marker stands there; when one does, the build "waits for the runner's entry", "that is, until the search has ended". Item 7: "When the search has ended and the marker is gone, the runner takes the newest build by itself. Its short wait of 52.2, item 4, ends at Fri 08:00; after that its usual wait holds."
  - 62.8, item 2: if a HYSYS of the run is left behind after a stop, the marker stays and C-R asks Haochen; "the suite runner stays held until he answers".
  - 62.1, 62.3, 62.5 to 62.7 and 62.9 to 62.13 give the suite runner no other task. The amendment changes `PARTS.md` (section 5: the row of 6da4cf3, and a new row for the side build f084bd3) and no other page; `FREEZE.md` changed by ca37b33 (62.14).
- Amendment 63 (on `origin/sprint/dec7` at e12dbfc, committed Fri 4 Dec, 01:50:07 UTC; read in full at about 01:52 UTC, at the 5-minute look after the entry on 6da4cf3 was pushed): it does not tell the suite runner to stop, and it gives the suite runner no task.
  - 63.1, item 1, reads this runner's entry on 6da4cf3 (adc4415): "Against its entry on b7c9242 it reads "New failures: none." and "New errors: none."; none gone, none changed; 32 tests more, all passed." Item 2: both conditions of 61.4 hold "since Fri 01:47:38", so chain runs, and any other run that calls an agent, may start from 6da4cf3. Item 4: C-R's timing search of amendment 62 may start from 6da4cf3 "when the rest of 62.4, item 2, holds". Item 5: "I push no build before Fri 03:00 (62.4, item 4)."
  - 63.2 and 63.3 give the suite runner no task. The amendment changes `PARTS.md` (section 5: the rows of 6da4cf3 and of the side build f084bd3) and no other page.
- Amendment 64 (on `origin/sprint/dec7` at f6e57b0, committed Fri 4 Dec, 02:04:44 UTC; read in full at about 02:07 UTC, at the 5-minute look of 02:07): it does not tell the suite runner to stop, and it gives the suite runner no task.
  - 64.4, item 1: the next build of `sprint/int-gen-1` waits for the end of the second run of the check of the planned restart on machine A; "This changes 62.4, item 4, which named Fri 03:00 as the earliest time." Item 3: "No run waits for it tonight".
  - 64.5, item 1: C-R's timing search of amendment 62 starts from 6da4cf3 after C-R's note at f345842 (pushed 02:01:32), into `runs\c_oracle3_timing_1`. At the look of 02:07 UTC this runner found C-R's marker `logs\notes_C\HYSYS_IN_USE_C-R.md` present (file time 02:05:53 UTC; it was absent at the looks of 01:57 and 02:02). Its lines name `python -m sketch2sim.optim.run_search` into that folder, with "start: 2026-12-04T02:04:42+00:00" and "deadline: 2026-12-04T15:04:42+00:00". While it names the search, no round starts, and the runner looks every 10 minutes (62.4, item 4).
  - 64.5, item 3: "the account stands at 87 per cent of the week". By `TIMELINE.md`, section 3, point 6, the advising session reads the usage guard; below 88 % every session works, and from 92 % "every session pauses at a step boundary with its RESUME block written".
  - 64.1 to 64.3 and 64.6 give the suite runner no task. The amendment changes `PARTS.md` (section 5: the row of the side build f084bd3) and no other page.
- Amendment 65 (on `origin/sprint/dec7` at 10b9007, committed Fri 4 Dec, 02:09:28 UTC; read in full at about 02:18 UTC, at the 10-minute look of 02:18): it does not tell the suite runner to stop. The usage guard reads 88 per cent of the week (read at 02:06), so C-R, P-S1 and A-S2 pause at a step boundary (`TIMELINE.md`, section 3, point 6); the suite runner is not among them. C-R's marker still stood at 02:18 UTC.
  - 65.2, item 2, a request to every other session until Haochen's reset is in: "spend the account on the released runs and their records first", and "Start no agent and no build work that can wait until the morning". This runner starts no agent and runs its rounds as before. It keeps its looks few: one watcher process reads the heads and C-R's marker every 10 minutes and wakes the runner only on a change, or at its timer of about 30 minutes.
  - 65.2, item 1: "From 92 per cent every session pauses at a step boundary with its RESUME block written (the same point)." The advising session reads the usage again at about 02:30 and 03:05, "and an amendment says so when the line is reached". This runner then brings its Resume block up to date, pushes the note and starts no further round until an amendment says that the reset is in.
  - 65.1, item 3: C-R tends its timing search to its end. "No page of rules changes."
- Amendment 66 (on `origin/sprint/dec7` at f073dde, committed Fri 4 Dec, 02:21:46 UTC; read in full at about 02:28 UTC, at the 10-minute look of 02:28): it does not tell the suite runner to stop, and it gives the suite runner no task. Haochen's reset is in: the account reads 47 per cent of the week at 02:20, so the pauses of 65.1 and the request of 65.2 end, and every session works on as before amendment 65. Item 3: 65.2, item 3, "stays as a standing reading of the guard: a run in flight is never ended for it." Item 4: Haochen sleeps until the morning; "No message of a session, notice or timer counts as his word." "No page of rules changes." C-R's marker still stood at 02:28 UTC.
- Amendment 67 (on `origin/sprint/dec7` at d43df79, committed Fri 4 Dec, 02:32:58 UTC; read in full at about 02:38 UTC, at the 10-minute look of 02:38): it does not tell the suite runner to stop, and it gives the suite runner no new task.
  - 67.2, item 4: the advising session makes a build as soon as B-S1's renewed BUILD REQUEST line stands; it takes B-S1's a080676, B-S1's new commit (the fix of `set_cap` in the free rounds, with the record of a part's earlier actions) and R-S1's 4c701b6, and not the planned restart. Item 5: it is made in a second detached folder on machine A, `C:\work\wt_int_gen_b`.
  - 67.3, item 2: gate NG3 is read from B-S1's run from that build only when the run is complete and "a full-suite reading of the build shows no new failure and no new error against 6da4cf3: machine C's entry in `SUITES_C.md`, or my full suite on machine A". Item 3: the second try of whole cs4 from that build waits for the same reading ("You read machine C's entry yourself"). Item 1: B-S1's run for NG3 again from that build "does not wait for a suite reading of the build".
  - 67.3, item 6: "Machine C's runner holds while C-R's marker stands (62.4). If the timing search has not ended when the build is pushed, the suite reading comes from machine A when no marker stands there, or it waits; an amendment says which." This runner holds as before: no round while C-R's marker names the search; when the marker is gone, it takes the newest head at once (62.4, item 7) and compares it, as each entry, with its last result, 6da4cf3. C-R's marker still stood at 02:38 UTC.
  - 67.1 and 67.2, items 1 to 3, give the suite runner no task. The amendment changes `STRUCTURE.md` (section 6.3: the row of `set_cap`) and no other page.
- Amendment 68 (on `origin/sprint/dec7` at dc5d59a, committed Fri 4 Dec, 03:03:07 UTC; read in full at about 03:09 UTC, at the 10-minute look of 03:08): it does not tell the suite runner to stop, and it gives the suite runner no new task.
  - 68.1, item 1: the build a34da17 (made at 02:58:40 UTC in `C:\work\wt_int_gen_b`; the head of `sprint/int-gen-1` at the look of 03:08 UTC, which still showed 6da4cf3 at 02:58) holds B-S1's a080676, 09f3dda and bf9fd1e and R-S1's 4c701b6, and not the planned restart. Item 2: it is a night build, made by merge and compile only while A-S1's marker stands on machine A, so "it is the build for no HYSYS run until a suite reading shows no new failure against the last tested build"; 67.3, item 1, "IS TAKEN BACK".
  - 68.1, item 3: the reading comes, whichever comes first, from "machine C's entry on a34da17 in `SUITES_C.md`, with no new failure and no new error against 6da4cf3" ("The runner holds while C-R's marker names the timing search (it still stood at 02:38), and takes the newest head when the marker is gone"), or from one full suite of the advising session on machine A in the gap between run 0 and run 1 of A-S1's check (the gap from about 04:15, the reading in at about 05:05). 68.2, item 4: the advising session uses that gap for its full suite "unless machine C's entry on a34da17 is in by then". 68.1, item 7: the latest start of the second try stays Fri 06:20; "If no reading is in by 05:50, I rule again."
  - This runner holds: C-R's marker still stood at 03:08 UTC. When it is gone, the round on the newest head starts at once (62.4, items 4 and 7) and compares with 6da4cf3.
  - 68.6, item 6: the advising session asks "every session to keep its agents to what its rules ask for"; this runner starts no agent.
  - 68.2 to 68.5, 68.6, items 1 to 5, and 68.7 give the suite runner no task. The amendment changes `PARTS.md` (section 5: a new row for a34da17, and the row of the side build f084bd3) and no other page.
- Amendment 69 (on `origin/sprint/dec7` at 6635c3d, committed Fri 4 Dec, 03:30:35 UTC; read in full at about 03:39 UTC, at the 10-minute look of 03:38): it does not tell the suite runner to stop, and it gives the suite runner no task. B-S1 may run a full suite of a34da17 on machine B as a trial run, but "The suite on machine B does not stand as the suite reading of 68.1, item 3. `RULES.md`, section 6, names the reader of a night build: the suite runner's entry on machine C (point (4)). Beside it stands only the regular test of a build, the advising session's suite on machine A" (69.1, item 2). Item 3: "nothing of 68.1 and 68.2 changes"; B-S1's runs from a34da17 wait "for machine C's entry on a34da17 or for my full suite on machine A between the two runs of A-S1's check (in at about 05:05, announced by an amendment)". "No page of rules changes." C-R's marker still stood at 03:38 UTC, so this runner still holds.
- Amendment 70 (on `origin/sprint/dec7` at 090acd4, committed Fri 4 Dec, 03:35:14 UTC; its heading and the lines that bear on the round read at about 03:39 UTC): it does not tell the suite runner to stop, and it gives the suite runner no task. It lists the first-attempt risks of a test by owner and adds the page `briefs/FIRST_ATTEMPT_RISKS.md`, which this runner did not read; "No page of rules changes." 70.3, item 12, a proposal to Haochen that "binds on his word": "no suite round on C while a test's folder has no audit line after search". Until an amendment carries his word on it, the round stays as it is.
- Amendment 71 (on `origin/sprint/dec7` at 748a0ba, committed Fri 4 Dec, 04:23:40 UTC; read in full at about 04:28 UTC, at the 10-minute look of 04:28): it does not tell the suite runner to stop, and it gives the suite runner no task. "THE SUITE READING OF a34da17 IS IN": the advising session's full suite on machine A, from 03:41:58 to 04:22:40, "ended with 10671 passed, 24 failed, 6 skipped and no error", and against its suite of 6da4cf3 "new failures: none; new errors: none; gone: none" (71.1, items 1 and 2); so a34da17 "is the build for machine B's HYSYS runs" (item 3), and B-S1's runs from it no longer wait for this runner's entry. This runner's round on a34da17 still comes when C-R's marker is gone, as for each new head (62.4, item 7); the marker still stood at 04:28 UTC. 71.2 to 71.4 give the suite runner no task. The amendment changes `PARTS.md` (section 5: the row of a34da17) and no other page.
- Amendment 72 (on `origin/sprint/dec7` at 5398cdf, committed Fri 4 Dec, 05:10:15 UTC; read in full at about 05:19 UTC, at the 10-minute look of 05:18): it does not tell the suite runner to stop, and it gives the suite runner no task. The check of the planned restart has passed (72.1). The three held commits are pushed and enter the next build, which "is made in `C:\work\wt_int_gen_b` on top of a34da17 from all pushed heads" and is tested by the advising session's full suite on machine A, "compared with my suite of a34da17. An amendment names the build and the reading; until then it is the build for no HYSYS run" (72.2, item 3). 72.5, item 2: "GATE NG3 HOLDS AT a34da17". 72.4, item 2: the timing search on machine C runs from 6da4cf3, without the planned restart. 72.1, 72.3 and 72.5 to 72.7 give the suite runner no other task. The amendment changes `PARTS.md` (section 5: the rows of a34da17 and of the side build f084bd3) and no other page.
- New head d84b70b (committed 05:14:29 UTC; the head of `sprint/int-gen-1` at the look of 05:18 UTC, which still showed a34da17 at 05:08): six merges, of `sprint/dec7` at 5398cdf and of `sprint/a-s1-launcher` at 6ece0e7, `sprint/a-s2-screening-capex` at 3de563d, `sprint/a-s3-correction` at 1d9459f, `sprint/b-s1-spec-loop` at aac28b3 and `sprint/b-s2-agents` at 77a210d; their messages say the suites of this build run on machine C. It holds a34da17 (`git merge-base --is-ancestor`); at 05:18 no amendment names it. C-R's marker still stood at 05:18 UTC, so a34da17 got no round here before the head moved on (its suite reading came from machine A, 71.1). The round on d84b70b, or on the newest head, starts when the marker is gone and compares with this runner's last result, 6da4cf3.
- Amendment 73 (on `origin/sprint/dec7` at a28d38a, committed Fri 4 Dec, 05:57:41 UTC; read in full at about 05:58 UTC, at the 10-minute look of 05:58): it does not tell the suite runner to stop, and it gives the suite runner no task. 73.1: d84b70b holds the three commits of the planned restart (A-S3 1d9459f, A-S2 9d0381f, A-S1 6ece0e7); "No marker stood on machine A, so it is no night build." 73.2: the advising session's full suite of d84b70b on machine A (05:15:05 to 05:56:28) "ended with 10712 passed, 24 failed, 6 skipped and no error", and against its suite of a34da17 "new failures: none; new errors: none; gone: none". 73.3, item 2: the bench search on machine A is held until the build for the third try of whole cs4 has been read, because "machine C's runner waits for C-R's timing search". 73.4, item 8: "THE BUILD IS CUT AT 07:15", and the third try starts "after that build's suite reading" on an amendment that names the build. This runner's round on the newest head still comes when C-R's marker is gone (62.4, item 7); the marker still stood at 05:58 UTC. 73.3, items 1 and 3 to 6, and 73.4, items 1 to 7, 9 and 10, give the suite runner no task. The amendment changes `PARTS.md` (section 5: the row of d84b70b) and no other page.
- Amendment 74 (on `origin/sprint/dec7` at 6b302c0, committed Fri 4 Dec, 06:07:01 UTC; its heading and the lines that bear on the round read at about 06:08 UTC, at the 10-minute look of 06:08): it does not tell the suite runner to stop, and it gives the suite runner no task. It reads the stop of the second try of whole cs4 and rules at night that a tear is a recycle stream; B-S2 builds a check at stage `basis` for the build that is cut at 07:15, and 74.3, item 6: the third try starts from a build that holds R-S1's final commit, B-S1's fix of the tee's splits and B-S2's check. "No page of rules changes." C-R's marker still stood at 06:08 UTC.
- Amendment 75 (on `origin/sprint/dec7` at 587582d, committed Fri 4 Dec, 06:30:24 UTC; its heading and the lines that bear on the round read at about 06:38 UTC, at the 10-minute look of 06:38): it does not tell the suite runner to stop, and it gives the suite runner no task. It corrects the ruling of 74.3 (ruled at night: a tear must not lie on a once-through path) and gives where the three fixes for the build of 07:15 stand. 75.4, item 4: "an amendment names the build at once", and "a second amendment gives the reading and releases the third try" after the advising session's suite. C-R's marker still stood at 06:38 UTC.
- Amendment 76 (on `origin/sprint/dec7` at 00d8829, committed Fri 4 Dec, 06:57:58 UTC; its sections 76.1 and 76.2 and the lines that bear on the round read at about 06:58 UTC, at the 10-minute look of 06:58): it does not tell the suite runner to stop, and it gives the suite runner no task. 76.1, item 1: "The build is da2e270 ... made in `C:\work\wt_int_gen_b` on d84b70b, committed at 06:56:01 and pushed at once. No marker stood on machine A, so it is no night build." It is the build for the third try of whole cs4 (R-S1's c8e98ab, B-S1's 3a8fd44 and 8fac9da, B-S2's ad1ecf2). Item 4: the advising session's full suite of the build runs on machine A since 06:56:30 and ends at about 07:38; "The next amendment gives its reading against d84b70b". 76.2 to 76.6 give the suite runner no task. The amendment changes `PARTS.md` (section 5: the row of da2e270) and no other page.
- New head da2e270 (the head of `sprint/int-gen-1` at the look of 06:58 UTC, which still showed d84b70b at 06:48); it holds d84b70b (`git merge-base --is-ancestor`). d84b70b got no round here before the head moved on; its suite reading came from machine A (73.2). The round on da2e270, or on the newest head, starts when C-R's marker is gone and compares with this runner's last result, 6da4cf3; the marker still stood at 06:58 UTC.
- Amendment 77 (on `origin/sprint/dec7` at b08fc3b, committed Fri 4 Dec, 07:39:52 UTC; read in full at about 07:41 UTC, at the 5-minute look of 07:41, while this runner's round on da2e270 ran): it does not tell the suite runner to stop. 77.1: the advising session's full suite of da2e270 on machine A (06:56:30 to 07:38:01): "10759 passed, 24 failed, 6 skipped, no error", and against its suite of d84b70b "no new failure, no new error, the same 24 names, 47 tests more, all passed"; da2e270 is the build for the third try of whole cs4, which 77.2 releases to B-S1. 77.3, item 3: A-S1's marker `logs\notes_A\HYSYS_IN_USE_A-S1.md` stands on machine A from the start of the bench search "until the run has ended, at about 11:15 by A-S1's estimate", and while it stands "a build is a night build (`RULES.md`, section 6)". 77.6, item 4: the next build is made when the third try's first reading is in and B-S1 has pushed its pieces (a), (b) and (d); while A-S1's marker stands it is a night build, "merge only, compiled in memory, read by the suite runner on machine C", and "An amendment names it." 77.7, item 1: C-R's timing search on machine C "ended with exit 0 (02:04:37 to 07:01:44)"; item 8: "No HYSYS run on machine C before an amendment asks for one". 77.7, item 9: "The suite runner on machine C runs again since 07:08 (its round on da2e270). While A-S1's marker stands on machine A it is the reader of night builds (`RULES.md`, section 6)." This runner's round on da2e270 goes on, and the next head gets its round as before; 77.2 to 77.6 and 77.7, items 2 to 8 and 10, give the suite runner no other task. The amendment changes `PARTS.md` (section 5: the row of da2e270 gains its reading) and no other page.
- Amendment 78 (on `origin/sprint/dec7` at 957399b, committed Fri 4 Dec, 07:50:16 UTC; read in full at about 07:51 UTC, at the 5-minute look of 07:51, while this runner's round on da2e270 ran): it does not tell the suite runner to stop. 78.1: A-S1's agents-on search on the bench started on machine A at 07:39:39 with its marker `logs\notes_A\HYSYS_IN_USE_A-S1.md`, and the third try of whole cs4 started on machine B at 07:43:10 from da2e270. 78.2, items 1 and 2: b9885b6 (committed at 07:43:12, pushed at 07:49) "is a night build (`RULES.md`, section 6): the build for no HYSYS run"; it is not the next build of 77.6, item 4. 78.2, item 3: "The suite runner on machine C takes it by itself after its round on da2e270." 78.1, 78.2, items 4 and 5, and 78.3 give the suite runner no other task. The amendment changes `PARTS.md` (section 5: the row of b9885b6) and no other page.
- New head b9885b6 (the head of `sprint/int-gen-1` at the look of 07:51 UTC, which still showed da2e270 at 07:46): six merges, committed 07:43:09 to 07:43:12 UTC, of `sprint/dec7` at b08fc3b and of `sprint/a-s1-launcher` at f975b29, `sprint/b-s1-spec-loop` at b8f5d79, `sprint/b-s2-agents` at 0c5e79a, `sprint/c-r-rehearsal` at 148ebe0 and `sprint/r-s1-steps` at 40e6db2; their messages say "merge only; no test on machine A while a marker stands; the suites of this build run on machine C". It holds da2e270 (`git merge-base --is-ancestor`). Its round starts once the round on da2e270 has ended and its entry is pushed (78.2, item 3), and compares with da2e270.
- Amendment 79 (on `origin/sprint/dec7` at ab92ea3, committed Fri 4 Dec, 08:01:38 UTC; read in full at about 08:04 UTC, at the fetch of 08:04 before the round on b9885b6): it does not tell the suite runner to stop, and it gives the suite runner no task. 79.1, item 3, and 79.2, item 1: the advising session's readers of the night build b9885b6 find one blocker, in R-S1's 70728b5 and 5e60483 ("a reactor in which no bed reacts passes all three reaction parts"); 79.2, item 2: R-S1 reverts the two commits on its branch. 79.6, item 1: "b9885b6 holds the blocker of 79.2 and stays the build for no HYSYS run." 79.6, item 2: the next build takes R-S1's head only after the revert. This runner's round on b9885b6 (78.2, item 3) goes on and compares with da2e270. The amendment changes no page but `AMENDMENTS.md`.
- Amendment 80 (on `origin/sprint/dec7` at 8a8de7a, committed Fri 4 Dec, 08:18:07 UTC; read in full at about 08:25 UTC, at the 10-minute look of 08:25, while this runner's round on b9885b6 ran): it does not tell the suite runner to stop. 80.1, item 1: the third try of whole cs4 from da2e270 (machine B, 07:43:10 to 08:08:31) "ended unsolved at part `column_final`, the eighth of ten, on the limit of 40 model calls"; 80.2: gate NG4 holds. 80.4, item 1: "I cut the build at B-S1's push of 80.3, items 1 and 2", the build for the fourth try. 80.4, item 3: "It is a night build: A-S1's marker stands on machine A until about 11:15. The suite runner on machine C reads it. By amendment 54's exception (`TIMELINE.md`, section 5, point 6) the fourth try may start when the runner's entry on that build shows no new failure and no new error against its last reading." 80.4, item 4: "An amendment of mine names the build and releases the try when that entry is in." This runner takes that build when it is on `sprint/int-gen-1`, after its round on b9885b6, and compares it with its last reading. 80.1 to 80.3, 80.4, items 2 and 5, and 80.5 give the suite runner no other task. The amendment changes no page but `AMENDMENTS.md`.
- New head cb9f1fd (the head of `sprint/int-gen-1` at the look of 08:40 UTC, which still showed b9885b6 at 08:35): six merges, committed 08:35:49 to 08:35:54 UTC, of `sprint/dec7` at 8a8de7a and of `sprint/a-s1-launcher` at 19d01c8, `sprint/b-s1-spec-loop` at 8f09e10, `sprint/b-s2-agents` at 73f41aa, `sprint/c-r-rehearsal` at b56b436 and `sprint/r-s1-steps` at 9e260a5; their messages begin "Night build of Fri 4 Dec, about 08:35" and say "merge only; no test on machine A while a marker stands; the suites of this build run on machine C". It holds b9885b6 and R-S1's 9e260a5, which 80.4, item 1, names (`git merge-base --is-ancestor`); at 08:40 no amendment names it. Its round starts once the round on b9885b6 has ended and its entry is pushed, and compares with b9885b6, this runner's last reading by then (80.4, item 3).
- Amendment 81 (on `origin/sprint/dec7` at e63bfcb, committed Fri 4 Dec, 08:42:06 UTC; read in full at about 08:45 UTC, at the 5-minute look of 08:45, while this runner's round on b9885b6 ran): it does not tell the suite runner to stop. 81.1, item 1: the build for the fourth try of whole cs4: "It is cb9f1fd, made in `C:\work\wt_int_gen_b` on b9885b6, committed at 08:35:54 and pushed at 08:36." 81.1, item 2: "It is a night build: A-S1's marker stands on machine A. The suite runner on machine C takes it when its round on b9885b6 has ended (about 08:52); a round takes about 47 minutes." 81.1, item 4: B-S1 starts the fourth try without a further amendment when "(i) the suite runner's entry on cb9f1fd (`SUITES_C.md` on `sprint/c-suites`) is complete and holds no failed and no erring test name beyond those of its entry on da2e270 (123 failed, 6 errors there): either the entry says so against da2e270 itself, or it says so against b9885b6 and the entry on b9885b6 says so against da2e270", and when (ii) no later amendment holds the try. So this runner's entry on cb9f1fd compares with b9885b6, its last reading, and with da2e270 as well. 81.2, item 3: C-R's own tests run on machine C "outside the suite runner's round". 81.3, item 6: "`LongPathsEnabled` reads 1 on every test machine before the tag", and "C-R reads 0 on machine C"; this runner changes nothing on machine C. 81.1, items 3 and 5 to 8, 81.2, items 1, 2 and 4 to 6, 81.3, items 1 to 5 and 7 to 12, 81.4 and 81.5 give the suite runner no other task. The amendment also changes `PARTS.md`, which this runner does not read.
- Amendment 82 (on `origin/sprint/dec7` at d24cfc5, committed Fri 4 Dec, 08:54:33 UTC; read in full at about 09:00 UTC, at the 10-minute look of 09:00, while this runner's round on cb9f1fd ran): it does not tell the suite runner to stop. 82.1, item 1: the advising session's readers find "No blocker" in cb9f1fd, and "The try starts as 81.1, item 4, says." 82.5, item 1: the next night build is cut "at about 09:35, a few minutes before the suite runner's round on cb9f1fd ends, so that the runner takes it at once. I push it only when the runner's entry shows its round on cb9f1fd running; the entry on cb9f1fd is not touched by it." 82.5, item 3: "It is the build for no HYSYS run until the runner's entry on it is in and an amendment names it." This runner's round on cb9f1fd goes on, and the next head is taken at once after it (82.5, item 1). 82.2 to 82.4 and 82.5, item 2, give the suite runner no other task. The amendment changes no page but `AMENDMENTS.md`.
- Amendment 83 (on `origin/sprint/dec7` at d80e015, committed Fri 4 Dec, 09:13:06 UTC; read in full at about 09:20 UTC, at the 10-minute look of 09:20, while this runner's round on cb9f1fd ran): it does not tell the suite runner to stop. 83.1, item 1: the night build e72795e, "Made in `C:\work\wt_int_gen_b` on cb9f1fd, committed at 09:12:04 and pushed at 09:12:16, while the suite runner's round on cb9f1fd runs (since about 09:00). The runner takes it after that round. The entry on cb9f1fd and the start of the fourth try (81.1, item 4) are not touched by it" (this runner's round on cb9f1fd started at 08:50:53 UTC). 83.1, item 3: if a further piece is pushed with its review before that round ends (about 09:47), "I cut again on top, and the runner takes the newest head." 83.1, item 4: "It is the build for no HYSYS run until the runner's entry on it is in and an amendment names it." 83.5: usage stood at "70 % of the week at 09:10"; "from 92 % every session pauses with its RESUME block written", and "Every session keeps its RESUME block current from now on": this note's "Resume" gains a paragraph on where things stand. 83.2 to 83.4 give the suite runner no other task. The amendment also changes `PARTS.md`, which this runner does not read.
- New head e72795e (the head of `sprint/int-gen-1` at the look of 09:20 UTC, which still showed cb9f1fd at 09:10): five merges, committed 09:12:02 to 09:12:04 UTC, of `sprint/dec7` at d24cfc5 and of `sprint/a-s1-launcher` at e3e85d4, `sprint/b-s1-spec-loop` at 7c97058, `sprint/b-s2-agents` at 88b4712 and `sprint/c-r-rehearsal` at c42c1c7; their messages begin "Night build of Fri 4 Dec, about 09:12" and say "merge only; no test on machine A while a marker stands; the suites of this build run on machine C". It holds cb9f1fd and A-S1's 2de0a96 and B-S2's acbaa5f6, which 83.1, item 2, names (`git merge-base --is-ancestor`). Its round starts once the round on cb9f1fd has ended and its entry is pushed (83.1, item 1), and compares with cb9f1fd.
- New head 9824c1c (the head of `sprint/int-gen-1` at the fetch of 09:39:58 UTC, after the round on cb9f1fd had ended; at the fetch of 09:21:22 it was still e72795e): twelve merges on cb9f1fd, the five of e72795e and seven committed 09:37:35 to 09:37:39 UTC, of `sprint/dec7` at d80e015 and of `sprint/a-s1-launcher` at 21c29a9, `sprint/a-s2-screening-capex` at 9f32d06, `sprint/b-s1-spec-loop` at 2ef79a6, `sprint/p-s1-paper-tools` at 625c3fa, `sprint/c-r-rehearsal` at f0c3677 and `sprint/r-s1-steps` at 19b5047; their messages begin "Night build of Fri 4 Dec, about 09:37" and say "merge only; no test on machine A while a marker stands; the suites of this build run on machine C". It holds e72795e and cb9f1fd (`git merge-base --is-ancestor`). By 83.1, item 3 ("I cut again on top, and the runner takes the newest head"), this runner took it at once when the round on cb9f1fd ended (start 09:40:12 UTC), and e72795e has no round of its own. Amendment 84 names it (84.2), below. Its entry compares with cb9f1fd and with 458b060's entry.
- Amendment 84 (on `origin/sprint/dec7` at 2b4cba4, committed Fri 4 Dec, 09:45:46 UTC; read in full at about 09:47 UTC, after the fetch of 09:46, while this runner's round on 9824c1c ran): it does not tell the suite runner to stop. 84.1, item 1: "The suite runner's entry on cb9f1fd is complete (08:50:53 to 09:39:35 on machine C)", and "Condition (i) of 81.1, item 4, holds"; 84.1, item 2: "B-S1 starts it from cb9f1fd on its next look". 84.2, item 1: the night build 9824c1c, "Made in `C:\work\wt_int_gen` on e72795e, committed at 09:37:39 and pushed at 09:38:01, while the runner's round on cb9f1fd still ran: the runner takes it next. So e72795e gets no round on machine C"; this runner's round on 9824c1c started at 09:40:12 UTC. 84.2, item 4: "It is the build for no HYSYS run until the runner's entry on it is in, my readers have read it and an amendment names it." 84.3, item 1: A-S1's bench search on machine A ended with exit 10; "The marker is gone". 84.4, item 4: from the start of A-S1's resume of that run, a development run (84.4, item 3), "the launcher's marker stands for about 2.5 hours", and "In that time no pytest runs on machine A: the streams on machine A push under the rule of the night builds (`RULES.md`, section 6), and the suite runner on machine C reads." 84.5: usage stood at "72 per cent of the week at 09:37"; "from 92 per cent every session pauses with its RESUME block written", and "Every session keeps its RESUME block current". 84.1, item 3, 84.2, items 2, 3 and 5, 84.3, items 2 and 3, and 84.4, items 1 to 3, 5 and 6, give the suite runner no other task. The amendment also changes `PARTS.md`, which this runner does not read.
- Amendment 85 (on `origin/sprint/dec7` at 5bc0965, committed Fri 4 Dec, 10:02:44 UTC; read in full at about 10:11 UTC, at the 10-minute look of 10:10, while this runner's round on 9824c1c ran): it does not tell the suite runner to stop. 85.1, item 1: "B-S1 started the fourth try at 09:42:30 from cb9f1fd, on the runner's entry read at 09:41:42 (81.1, item 4)". 85.1, item 2: a fifth try may start from 9824c1c without a further amendment when, among three conditions, "the suite runner's entry on 9824c1c is complete and names no failed and no erring test beyond its entry on da2e270"; so this runner's entry on 9824c1c compares with da2e270 as well as with cb9f1fd. 85.2, item 1: the advising session's readers find "No blocker" in 9824c1c. 85.5, item 3: "The next night build is cut at about 10:25 from 9824c1c with (q1) and every head pushed by then, so that the suite runner takes it right after its round on 9824c1c." 85.5, item 4: the advising session's full suite of e72795e on machine A (09:17:02 to 10:00:40) read "10826 passed, 24 failed, 6 skipped", the same 24 test names as in its suite of da2e270, and "So e72795e (cb9f1fd with A-S1's proposal (A) and B-S2's six points), which had no round on machine C, is read on machine A." 85.1, items 3 to 5, 85.2, items 2 to 4, 85.3, 85.4 and 85.5, items 1 and 2, give the suite runner no other task. The amendment changes no page but `AMENDMENTS.md`.
- New head b40eb5d (the head of `sprint/int-gen-1` at the look of 10:27 UTC, which still showed 9824c1c at 10:22): nine merges on 9824c1c, committed 10:23:55 to 10:23:59 UTC, of `sprint/dec7` at 5bc0965 and of `sprint/a-s1-launcher` at 617a61b, `sprint/a-s2-screening-capex` at b86794b, `sprint/a-s3-correction` at 4307e0b, `sprint/b-s1-spec-loop` at 677244a, `sprint/b-s2-agents` at e2300a2, `sprint/p-s1-paper-tools` at 72529b0, `sprint/c-r-rehearsal` at 792515f and `sprint/r-s1-steps` at 1dfd7b7; their messages begin "Night build of Fri 4 Dec, about 10:23" and say "merge only; no test on machine A while a marker stands; the suites of this build run on machine C". It holds 9824c1c (`git merge-base --is-ancestor`). By 86.3, item 1 ("the runner takes it next"), this runner took it at once when the round on 9824c1c ended (start 10:29:03 UTC); its entry compares with 9824c1c and with 458b060's entry.
- Amendment 86 (on `origin/sprint/dec7` at 4a03374, committed Fri 4 Dec, 10:25:47 UTC; read in full at about 10:28 UTC, at the 5-minute look of 10:27, at the end of this runner's round on 9824c1c): it does not tell the suite runner to stop. 86.2, item 1: the fifth try of whole cs4 "starts from 9824c1c on the three conditions of 85.1, item 2", one of which is this runner's entry on 9824c1c, complete and naming no failed and no erring test beyond its entry on da2e270. 86.3, item 1: the night build b40eb5d, "Cut in `C:\work\wt_int_gen` on 9824c1c, committed at 10:23:59 and pushed at 10:24:19, while the suite runner's round on 9824c1c ran: the runner takes it next." 86.3, item 2: of A-S3's 01df8e9, "eight test files are owed to the runner", and of A-S1's 68282106, "its tests are owed to the runner"; the suites run every file under `tests\optim` and `tests\paper`, and this runner runs no file alone. 86.3, item 3: "It is the build for no HYSYS run until the runner's entry on it is in, my readers have read it (...) and an amendment names it." 86.4: the bench resume runs on machine A since 10:01:14, and "the hold stands until its marker is gone". 86.1, 86.2, items 2 and 3, and 86.3, item 4, give the suite runner no other task. The amendment also changes `PARTS.md`, which this runner does not read.

## Resume

Continue with the prompt of `docs/optimization/sprint/startup/6_PROMPTS_extra_laptop_C.md`, section 1, with the changes of "Decisions received": end the pytest command with `-rfEs --no-fold-skipped --tb=line` (amendment 31, 31.1, item 7; `-rfEs --tb=line` on 325d136, `-rfE --tb=line` before), and give it no `--basetemp`. After the list of failed and erring tests, give the skipped tests with their reasons in a list of their own (29.1, item 4). In the comparison with 458b060's entry, say also how each of the two tests of 31.1, item 4 (`test_scenario_evidence.py::test_scoped_tray_receipt_replays_the_verified_e1_configuration[C0-0.2]` and `[C0-0.3]`) ends: they count with 458b060's list only while each ends in an error that names a path of 260 characters or more under pytest's temp folder. The proof of 31.1, item 5 (a) ran after the round of 11c0149 (07:39:53 to 07:41:53 UTC; its entry is above that of 11c0149): `[C0-0.2]` and `[C0-0.3]` failed there under `pytest-122`, so no line about them passing is written at the top. The entry on 3fc8dc1 says how the three tests of B-S1 that run against C-R's wrapper end (33.3, item 4 (a); 34.3, item 2): they ran and passed. The run of 02ebc53 without it (22:01 to 22:41 UTC) had 6 errors, against 135 with it, and so did not show that `--basetemp` is not the cause; the condition of the advising session's word of about 21:30 for using it is not met (see that run's entry). Use `--basetemp` again only on a new word of the advising session. Before such a run, check that `C:\work\t_c` holds only the test folders of this runner's last run. Write each head's new failures and the ones gone against the last result, and list the failed and erring tests that 458b060's entry does not hold (24.5, item 6; 24.3, item 2). Keep "For Haochen" and any open request at the top, under the state line, and at each timer and each step boundary fetch and read the end of `AMENDMENTS.md` on `origin/sprint/dec7` (Haochen's word of about 02:35 UTC on 3 Dec). From Thu 3 Dec, 17:30 UTC until Fri 4 Dec, 08:00 UTC, wait 5 minutes in place of 30 whenever this note already holds the head, and start the next round at once when a new head stands (30.2, item 5; 50.2, item 1; 52.2, item 4: "holds until Fri 08:00"); after Fri 08:00, wait 30 minutes again. While C-R's marker `logs\notes_C\HYSYS_IN_USE_C-R.md` names a search, start no round and look again every 10 minutes. C-R's chain runs on machine C tonight are no search and do not stop a round (30.2, item 6; 48.3, item 5; 52.5, item 7): a Python process of C-R's at a round's start is written in the entry, by its command line, and does not hold the round back. For 458b060 that is 02ebc53 run 2 (amendment 22, 22.10, item 2); say whether 458b060 shows a new failure (22.7, item 8). Run nothing but the suites on the heads of `sprint/int-gen-1`, and change nothing on machine C (22.10, item 2). Quote the first 200 characters of each `AssertionError`, and say whether `tools\bench\cs4_settings\optim_settings.xlsx` exists in the run folder. If the state line says a suite is running, look first at its clock file in `C:\work\wt_c_suites_run\logs\`: an END line means it has ended and its log holds the counts. Without an END line it may still be running: start no second run beside it, and end no process that this account did not start. A restart of machine C ends a run without writing its END line (as on 3 Dec at 12:03 UTC, see the line on the stop): if the process list shows no Python process and the machine's boot time is after the run's start, start the round on that head again.

Where things stand (kept current, 83.5; last written 10:31 UTC on Fri 4 Dec): the round on b40eb5d, the night build of Fri 10:23 (86.3), runs since 10:29:03 UTC (log `C:\work\wt_c_suites_run\logs\suites_b40eb5d.log`, with the clock file `suites_b40eb5d.clock.txt` beside it); when it ends, its entry compares with 9824c1c and with 458b060's entry, and the newest head is taken at once (78.2, item 3; 81.1, item 2; 82.5, item 1; 83.1, items 1 and 3; 85.5, item 3; 86.3, item 1). The entry on 9824c1c is in since 10:31 UTC: against cb9f1fd and against da2e270 no failed or erring test name is new; the fifth try of whole cs4 starts from 9824c1c on the three conditions of 85.1, item 2, one of which is that entry (86.2, item 1). e72795e, the night build of 09:12, has no round of its own (84.2, item 1); the advising session's suite read it on machine A (85.5, item 4). A-S1's bench resume, a development run, runs on machine A since 10:01:14, and the hold on pytest on machine A stands until its marker is gone (86.4); in that time "the suite runner on machine C reads" (84.4, item 4). Each new head of `sprint/int-gen-1` is read by this runner (77.6, item 4; 77.7, item 9). By the rule above, another session's Python process at a round's start is written in the entry by its command line and does not hold the round back; on Fri 4 Dec this runner waited for one twice before a start (07:58 to 08:04:13 and 08:50:22 to 08:50:44 UTC), which that rule does not ask. The scripts with which this runner parses a log and compares it (`pipeline.sh`, `fill_entry.py`, `compare_runs.py`, `count_cases.py` and others) lie in `C:\Users\JSP\AppData\Local\Temp\claude\s\029883081326\` and its `scratchpad\`, and the runner's lists of each run (`suites_<commit>.fails.tsv`, `.list2.txt`, `.skipped.txt`, the log and the clock file) in `C:\work\wt_c_suites_run\logs\`; a new session may use them while they are there. The usage guard (`TIMELINE.md`, section 3, point 6; 83.5; 84.5): usage stood at 72 % of the week at 09:37; from 88 % C-R, P-S1 and A-S2 pause, and from 92 % every session pauses at a step boundary with its RESUME block written.
