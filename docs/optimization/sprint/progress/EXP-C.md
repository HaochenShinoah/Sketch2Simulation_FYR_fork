# EXP-C: the experiment session of machine C (LAPTOP-0K04O3GL)

TOP: since 04:17 UTC (Tuesday 8 December 2026) the preparation goes; the environment of X is being installed (step 3 of "Before the first run"); done: (a), (b), (c), (e), (f) of 240.3, item 1; no run has started; failed: nothing.

My order is amendment 240 and every later amendment (read at 04:17 up to 243, head `70313961` of `sprint/dec7`). Queue (243.2, item 2): `C9_s2`, `S2_k2_s1`, `S2_k8_s1`, `C12_s2`. X is `C:\work\s2s_experiments`, IN is `C:\work\s2s_exp_inputs`. All times are UTC.

## Prepare (240.3, item 1)

- (a) 04:18: `IN\SHA256.txt`: 18 lines, 18 files equal, none missing; the folder holds no other file.
- (b) 04:18: X did not exist (nor `C:\work\s2s_experiments_2`, nor `C:\work\s2s_exp_notes`). Cloned at 04:18:37, then detached at `9f6b2e6e18f30a5f19e6930f5e36d706ce04a71a`; `git status --porcelain` printed nothing.
- (c) 04:18:49: `IN\probe16_cs4_oracle.hsc` copied to `X\tools\hysys_probes\results\` (SHA-256 `9d5ee289…d048`, as the README names it); `git -C X status --porcelain` prints the one line `?? tools/hysys_probes/results/probe16_cs4_oracle.hsc`.
- (d) since 04:19:19: `py -3.13 -m venv .venv`, then the two `pip install` lines of the README, in X; the log is `X\logs\notes_C\setup_venv.txt`.
- (e) 04:21: `X\case_studies\cs4\setting_cs4.xlsx` (`d7cec16a…0010`) and `X\case_studies\cs4\reactions.json` (`a48658bd…7658`) equal the values of `IN\cs4_A1_record\run_case_command_search.json`.
- (f) 04:19:12: `X\runs` and `X\logs\notes_C` made.
- (g) Machine `LAPTOP-0K04O3GL` (model 82RF, Windows NT 10.0.26200, code page 936); boot 2026-12-07 16:24:59; at 04:18 8.3 GB of 15.8 GB of memory free, 16.1 GB free on C:, 20 GB on D:. HYSYS: "Process Modeling (HYSYS) V11 (64bit)", version 37.0.0, read from the uninstall entries of the registry, no case opened. No `AspenHysys.exe` at 04:18. Python and the `ok` line follow with (d).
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
