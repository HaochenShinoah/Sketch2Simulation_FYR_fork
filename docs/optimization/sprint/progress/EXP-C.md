# EXP-C: the experiment session of machine C (LAPTOP-0K04O3GL)

TOP: since 04:24:38 UTC (Tuesday 8 December 2026) `C9_s2` goes (wrapper PID 12832), the first run of my queue; done: the preparation and the dry run of `C9_s2` (exit 0); failed: nothing. Last look 04:57: the run goes; 243 is the newest amendment.

My order is amendment 240 and every later amendment (read at 04:17 up to 243, head `70313961` of `sprint/dec7`). Queue (243.2, item 2): `C9_s2`, `S2_k2_s1`, `S2_k8_s1`, `C12_s2`. X is `C:\work\s2s_experiments`, IN is `C:\work\s2s_exp_inputs`. All times are UTC.

## Prepare (240.3, item 1)

- (a) 04:18: `IN\SHA256.txt`: 18 lines, 18 files equal, none missing; the folder holds no other file.
- (b) 04:18: X did not exist (nor `C:\work\s2s_experiments_2`, nor `C:\work\s2s_exp_notes`). Cloned at 04:18:37, then detached at `9f6b2e6e18f30a5f19e6930f5e36d706ce04a71a`; `git status --porcelain` printed nothing.
- (c) 04:18:49: `IN\probe16_cs4_oracle.hsc` copied to `X\tools\hysys_probes\results\` (SHA-256 `9d5ee289…d048`, as the README names it); `git -C X status --porcelain` prints the one line `?? tools/hysys_probes/results/probe16_cs4_oracle.hsc`.
- (d) 04:19:19 to 04:23:36: the environment by step 3 of "Before the first run" of `X\case_studies\README.md`, in X: `py -3.13 -m venv .venv` (exit 0), `pip install -r docs\optimization\sprint\setup\requirements_machine_A.txt` (exit 0), `pip install --no-deps -e .` (exit 0). The `ok` line prints `ok` (exit 0); on its error output stands a `FutureWarning` of torch on `torch.jit.script`. The log is `X\logs\notes_C\setup_venv.txt`. No `.env` exists in X. Started in X (and through the editable install alone), `sketch2sim` is `X\sketch2sim`; a `python -c` started in the main checkout's folder finds the main checkout's package first, because the current folder comes first in Python's path. So every run and every dry run starts in X (the start script sets it).
- (e) 04:21: `X\case_studies\cs4\setting_cs4.xlsx` (`d7cec16a…0010`) and `X\case_studies\cs4\reactions.json` (`a48658bd…7658`) equal the values of `IN\cs4_A1_record\run_case_command_search.json`.
- (f) 04:19:12: `X\runs` and `X\logs\notes_C` made.
- (g) Machine `LAPTOP-0K04O3GL` (model 82RF, Windows NT 10.0.26200, code page 936); boot 2026-12-07 16:24:59; at 04:18 8.3 GB of 15.8 GB of memory free, 16.1 GB free on C:, 20 GB on D:. HYSYS: "Process Modeling (HYSYS) V11 (64bit)", version 37.0.0, read from the uninstall entries of the registry, no case opened. No `AspenHysys.exe` at 04:18. Python 3.13.17 (`X\.venv`); the `ok` line: `ok`.
- 04:19:38: the note's worktree `C:\work\s2s_exp_notes`, a worktree of X on the new branch `sprint/exp-c` from `origin/sprint/dec7` (`70313961`). It changes this file alone.

## The environment of every run and dry run (242.2, item 1)

`PYTHONIOENCODING=utf-8`, `S2S_HYSYS_KEEP_OPEN=0`, `PYTHONPATH=C:\work\s2s_experiments`, `PYTHONUNBUFFERED=1`; working folder X; no other variable that begins with `S2S_` (the start script removes any first). No `.env` in X.

## My decisions where the order is silent

1. HOW A RUN IS STARTED (240.3, item 5). This session's shell runs inside a Windows job object whose limits allow breakaway (flags `0x800`, no kill-on-close). So that a run outlives the turn and the session, `X\logs\exp_c\start_run.ps1` creates it with `CREATE_BREAKAWAY_FROM_JOB` and `CREATE_NO_WINDOW` as `cmd.exe /d /v:on /s /c "<the line> >> X\runs\NAME.console.txt 2>&1 & >>X\runs\NAME.exit.txt echo exit=!ERRORLEVEL!"`, in X, with the four settings above. A restart of the same line appends to the same console file, and `NAME.exit.txt` gets one line `exit=E` per start. `X\logs\exp_c\wait_run.ps1` waits for the wrapper by its id and its creation time, at most 30 minutes. The lines of my queue, written out from 240.3, items 2 and 3, stand in `X\logs\exp_c\lines\` (one file per run and per dry run); the S2 flag stands at the end of its line. All of this lies in `X\logs\`, which git ignores. It is the way EXP-A's note describes for machine A.
2. TWO SETTINGS OF THIS SESSION'S SHELL that a run started by hand does not have: `PYTHONIOENCODING=utf-8:surrogateescape` (set to `utf-8`, by 242.2) and `PYTHONDONTWRITEBYTECODE=1` (removed for the run, so that the run's environment is the hand-started one plus the four settings). Neither changes what the search computes.
3. The app refused a full listing of this shell's environment variables (04:20); I did not work around it and read only the variables I name here: `TEMP` and `TMP` are the user's usual `C:\Users\JSP\AppData\Local\Temp`; `VIRTUAL_ENV`, `PYTHONHOME`, `PYTHONPATH`, `PYTHONSTARTUP`, `PYTHONUTF8` and `PYTHONUNBUFFERED` are not set; no variable begins with `S2S_`.

## Events

- 04:17:46 `git fetch origin` in the main checkout (read only); amendments 240 to 243 read (lines 14869 to 14995 of `AMENDMENTS.md` at `70313961`).
- 04:18 the inputs folder is complete (item (a)).
- 04:22 first note pushed (`f13b93d2`).
- 04:24:12 dry run `C9_s2_dry` (run folder `X\runs\C9_s2_dry`, the line of `C9_s2` with that folder and `--dry-run` at its end, started by the start script with the four settings): exit 0; "dry run: every check passed; no HYSYS started"; "initial design: sobol_factor 5 for 8 searched variables, by the launcher's initial design rule (the workbook gives 2)". The launcher wrote and removed its marker; both protected files unchanged.
- 04:24:31 before the run (240.3, item 4): (b) `git status --porcelain` prints the one line; (c) no `HYSYS_IN_USE_*.md` in `X\logs\notes_*`; (d) no `AspenHysys.exe` on the machine. 7.9 GB of memory free.
- 04:24:38 `C9_s2` STARTED: wrapper `cmd.exe` PID 12832 (created 04:24:38.788), `python.exe` 21260 (the venv's launcher) and 12244. Its `AspenHysys.exe` is PID 9016 (created 04:24:40); the launcher wrote the marker `X\logs\notes_C\HYSYS_IN_USE_EXP-C.md`. Console: `X\runs\C9_s2.console.txt`; exit codes: `X\runs\C9_s2.exit.txt`.
- 04:26 a message of the advising session, relayed in this chat: "MACHINE: C. You are EXP-C", read the order up to amendment 243, the queue of 243.2. It is what I read at 04:17 and the queue I run. `git -C X fetch origin` at 04:26: 243 (`70313961`) is still the newest amendment.
- 04:26 where the run's processes stand: they left this session's job; a test process started the same way finds itself in a job with the limit flags `0x0` (no kill-on-close), as EXP-A found on machine A (the desktop app's job). HYSYS, started through COM, is in no job.
- 04:57 LOOK (240.3, item 9): `git -C X fetch origin`: 243 (`70313961`) is still the newest amendment. `C9_s2` goes: the wrapper 12832 and the launcher's `python.exe` 21260 and 12244 alive; the marker lies there; `watchdog.txt` of the run's `work` folder is empty; the console has not grown since 04:24:40 (the search writes into the run folder). Rows by origin: base 1, screening 36, init 35, eps_pair 61 (133 in all). The HYSYS session log: starts at 04:25:18, 04:41:57 and 04:52:00, after the session's own recycles at 04:41:46 and 04:51:50; its HYSYS is now PID 15996 (created 04:51:50). 7.4 GB of memory free.
