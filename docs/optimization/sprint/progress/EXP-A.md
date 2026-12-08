# EXP-A: the experiment session of machine A (NSLAPTOP)

TOP: since 04:15:05 UTC (Tuesday 8 December 2026) `C9_s1` goes (wrapper PID 46428), the first run of the queue; done: the preparation and the dry run of `C9_s1` (exit 0); failed: nothing.

My order is amendment 240 (pushed at 04:01 UTC, head `eda3bfd9` of `sprint/dec7`) and every later amendment. Queue (240.3, item 7): `C9_s1`, `C9_s3`, `S1_r8_s1`, `S2_k8_s1`, `S3_L30_s1`, `C12_s1`, `C12_s3`. X is `C:\work\s2s_experiments`, IN is `C:\work\s2s_exp_inputs`. All times are UTC.

## Prepare (240.3, item 1)

- (a) 04:03: `IN\SHA256.txt`: 18 lines, 18 files equal, none missing; the folder holds no other file.
- (b) 04:04: X did not exist. Cloned at 04:04:16, then detached at `9f6b2e6e18f30a5f19e6930f5e36d706ce04a71a` (04:04:17).
- (c) 04:05: `IN\probe16_cs4_oracle.hsc` copied to `X\tools\hysys_probes\results\` (SHA-256 `9d5ee289…d048`, as the README names it); `git -C X status --porcelain` prints the one line `?? tools/hysys_probes/results/probe16_cs4_oracle.hsc`.
- (d) 04:12: the environment by step 3 of "Before the first run" of `X\case_studies\README.md`, in X: `py -3.13 -m venv .venv` (exit 0), `pip install -r docs\optimization\sprint\setup\requirements_machine_A.txt` (exit 0), `pip install --no-deps -e .` (exit 0). The `ok` line prints `ok` (exit 0); on its error output stands a `FutureWarning` of torch on `torch.jit.script`. No `.env` exists in X.
- (e) 04:07: `X\case_studies\cs4\setting_cs4.xlsx` (`d7cec16a…0010`) and `X\case_studies\cs4\reactions.json` (`a48658bd…7658`) equal the values of `IN\cs4_A1_record\run_case_command_search.json`.
- (f) 04:04: `X\runs` and `X\logs\notes_A` made.
- (g) Machine `NSLAPTOP` (the machine of `cs4_A1`, whose record says `NSLaptop`); Python 3.13.17 (`X\.venv`); the `ok` line: `ok`; HYSYS: "Process Modeling (HYSYS) V11 (64bit)", version 37.0.0, read from the uninstall entries of the registry, no case opened.
- The lines of my queue, written out from 240.3, items 2 and 3, stand in `X\logs\exp_a\lines.txt` (one line per run). The C9 line is the order's line letter for letter; S2's one more flag stands at the end of the line.

## My decisions where the order is silent

1. TWO OLD HYSYS ENTRIES (240.3, item 4 (d)). At 04:05 `Get-Process` lists two `AspenHysys.exe`: PID 35076 (created 2026-12-06 18:41:45) and PID 22612 (created 2026-12-07 04:08:27), each with 0 threads, 0 handles and 0 bytes of working set; their parents are gone. My run did not start them, and I do not touch them. By the code's decision 16 (`sketch2sim/optim/hysys/processes.py`, lines 3 to 15) an entry with no thread is not a running HYSYS: the launcher logs it, never touches it, and refuses only for an entry with a thread or one it cannot read. Both entries were there when the run of record `cs4_A1` started (7 December 13:48). So I count them as "no HYSYS process runs", and I look again before every start: an entry with a thread, or a new entry, stops the start by item 4 (d).
2. HOW A RUN IS STARTED (240.3, item 5). This session's shell runs inside a Windows job object (it allows breakaway; it is not set to end its processes when it closes). So that a run outlives the turn and the session, `X\logs\exp_a\start_run.ps1` creates the run with `CREATE_BREAKAWAY_FROM_JOB` and `CREATE_NO_WINDOW`, as `cmd.exe /d /v:on /s /c "<the order's line> >> X\runs\NAME.console.txt 2>&1 & >>X\runs\NAME.exit.txt echo exit=!ERRORLEVEL!"`, from the top of X. The line itself is the order's line, unchanged. `>>` appends, so a restart of the same line keeps the earlier output in the same console file; `NAME.exit.txt` gets one line `exit=E` per start, because the exit code of a process that is not my child cannot be read after it ended. `X\logs\exp_a\wait_run.ps1` waits for the wrapper by its PID and its creation time. Both scripts lie in `X\logs\`, which git ignores.
3. THE RUN'S ENVIRONMENT. `PYTHONIOENCODING=utf-8` (the chain's own setting for its search stage, `tools/sprint/run_case.py`, line 3595), because the output goes to a file and the machine's code page is 936; and `PYTHONUNBUFFERED=1`, so that the console file stays current if a process dies. Nothing else is set; no `.env` exists in X.

## Events

- 04:01 amendment 240 read (from its line 14869 to the end, 66 lines); no later amendment at 04:02.
- 04:13 first try of the dry run: my start script failed in `CreateProcess` before any process was made (the structures were passed from PowerShell); mended in the script (the call moved into C#), nothing else changed. A test at 04:12 showed where a process lands: without breakaway in the session's own job (which holds this session's `claude.exe`), with breakaway only in the desktop app's job (no kill-on-close).
- 04:14:39 dry run `C9_s1_dry` (run folder `X\runs\C9_s1_dry`, the line of `C9_s1` with that folder and `--dry-run` at its end): exit 0; "dry run: every check passed; no HYSYS started"; "initial design: sobol_factor 5 for 8 searched variables, by the launcher's initial design rule (the workbook gives 2)". The launcher wrote and removed its marker; both protected files unchanged.
- 04:14:55 before the run (240.3, item 4): (b) `git status --porcelain` prints the one line; (c) no `HYSYS_IN_USE_*.md` in `X\logs\notes_A`; (d) only the two old entries 35076 and 22612, still with 0 threads (32 K each), ten minutes after the first look; no other.
- 04:15:05 `C9_s1` STARTED: wrapper `cmd.exe` PID 46428 (created 04:15:05.134), `python.exe` 23860 (the venv's launcher) and 44152; not in the session's job. Its `AspenHysys.exe` is PID 45088 (started 04:15:08); the launcher wrote the marker `X\logs\notes_A\HYSYS_IN_USE_EXP-A.md`. Console: `X\runs\C9_s1.console.txt`; exit codes: `X\runs\C9_s1.exit.txt`.
- 04:16 one line to the advising session (the start).
