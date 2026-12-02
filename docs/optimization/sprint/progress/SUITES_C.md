# SUITES_C: the suite runner on machine C

STATE (2026-12-02 17:59 UTC): last commit tested: none yet; suite running: yes (7446ff5, started 17:57:42 UTC; log and clock file in `C:\work\wt_c_suites_run\logs\`); next round: about 19:10 UTC.

The suite runner of amendment 16C. It runs `tests\optim` and `tests\paper` on each new head of `sprint/int-gen-1` and writes only this note. It starts no HYSYS, makes no model call, installs nothing and judges nothing: a failed test is a line here.

## Working folder and branch

- Note: `C:\work\wt_c_suites`, branch `sprint/c-suites`, pushed as `origin/sprint/c-suites`.
- Code: `C:\work\wt_c_suites_run`, a detached worktree of the main checkout, made on 2 Dec at about 17:55 UTC with `git -C C:\work\Sketch2Simulation_FYR_fork worktree add --detach C:\work\wt_c_suites_run origin/sprint/int-gen-1`. Nothing is edited or committed there. Each round detaches it at the commit under test.
- Command, started in the background from inside `C:\work\wt_c_suites_run`: `$env:PYTHONPATH = 'C:\work\wt_c_suites_run'; C:\work\Sketch2Simulation_FYR_fork\.venv\Scripts\python.exe -m pytest tests\optim tests\paper -q -p no:cacheprovider`. Its output goes to `logs\suites_<commit>.log`. The same command line reads the clock (UTC) before and after the run into `logs\suites_<commit>.clock.txt`, with pytest's exit code. Both files are git-ignored.
- With that `PYTHONPATH`, `sketch2sim` resolves to `C:\work\wt_c_suites_run\sketch2sim\__init__.py` (checked with `importlib.util.find_spec`, without importing the package, on 2 Dec at 17:57 UTC). Python 3.13.17.
- This session was opened on `C:\work\Sketch2Simulation_FYR_fork` (C-R's checkout), not on `C:\work\wt_c_suites` as the startup file says. It works there only by absolute paths into the two folders above, edits, switches and commits nothing in C-R's checkout, and reads and writes no auto-memory.

## Results (newest first)

### 7446ff5: running (the baseline of machine C)

- Commit: 7446ff517cc2c395e91accfabed5b7624691ceaf, the head of `sprint/int-gen-1` at 17:56 UTC (the build of Wed 2 Dec, 17:45). `git status` of the run folder before the run: detached at that commit, working tree clean.
- C-R's marker `logs\notes_C\HYSYS_IN_USE_C-R.md`: absent at 17:56 UTC.
- Start: 2026-12-02 17:57:42 UTC. End: running.

## Decisions received

- Amendment 13, 13.3, point 4: while a search holds HYSYS on machine A, the other sessions there run no full suite. This is why the suites run here.
- Amendment 16C: the suite runner and its note; the first result on machine C is its baseline; the advising session copies the counts into `PARTS.md`, section 5; the suites do not run while C-R's marker names a search; no edit, switch or commit in C-R's checkout.

## Resume

Continue with the prompt of `docs/optimization/sprint/startup/6_PROMPTS_extra_laptop_C.md`, section 1, unchanged. If the state line says a suite is running, look first at its clock file in `C:\work\wt_c_suites_run\logs\`: an END line means it has ended and its log holds the counts. Without an END line it may still be running: start no second run beside it, and end no process that this account did not start.
