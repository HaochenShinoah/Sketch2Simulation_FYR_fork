# EXP-B: the experiment session of machine B (WIN-20240804UZA)

TOP: since 04:31:48 UTC (Tuesday 8 December 2026) `C9_s3` goes (wrapper PID 16720), the first run of my queue; done: the preparation and the dry run of `C9_s3` (exit 0); failed: nothing.

My order is amendment 240 and every later amendment, with the corrections of 241.2 and 242.2 (read at 04:24 up to 243, head `70313961` of `sprint/dec7`). Queue (243.2, item 3): `C9_s3`, `S3_L16_s1`, `S3_L30_s1`, `C12_s3`. X is `C:\work\s2s_experiments`, IN is `C:\work\s2s_exp_inputs`. The marker is `X\logs\notes_B\HYSYS_IN_USE_EXP-B.md`, the stream `EXP-B`. All times are UTC.

## Prepare (240.3, item 1)

- (a) 04:25: `IN\SHA256.txt`: 18 lines, 18 files equal, none missing; the folder holds no other file (`cs4_A1_base` holds its 11 files).
- (b) 04:25: X did not exist (nor `C:\work\s2s_experiments_2`, nor `C:\work\s2s_exp_notes`). Cloned, then detached at `9f6b2e6e18f30a5f19e6930f5e36d706ce04a71a` (04:25:50); `git status --porcelain` printed nothing.
- (c) 04:26: `IN\probe16_cs4_oracle.hsc` copied to `X\tools\hysys_probes\results\` (SHA-256 `9d5ee289…d048`, as the README names it); `git -C X status --porcelain` prints the one line `?? tools/hysys_probes/results/probe16_cs4_oracle.hsc`.
- (d) 04:26:18 to 04:29:59: the environment by step 3 of "Before the first run" of `X\case_studies\README.md`, in X: `py -3.13 -m venv .venv` (exit 0), `pip install -r docs\optimization\sprint\setup\requirements_machine_A.txt` (exit 0), `pip install --no-deps -e .` (exit 0); pip's only other output on its error stream is its notice of a newer pip. The `ok` line, started in X, prints `ok` (exit 0); on its error output stands the `FutureWarning` of torch on `torch.jit.script` (two lines). Started in X, `sketch2sim` is `X\sketch2sim\__init__.py`. No `.env` exists in X.
- (e) 04:27: `X\case_studies\cs4\setting_cs4.xlsx` (`d7cec16a…0010`) and `X\case_studies\cs4\reactions.json` (`a48658bd…7658`) equal the values of `IN\cs4_A1_record\run_case_command_search.json`.
- (f) 04:27: `X\runs` and `X\logs\notes_B` made.
- (g) Machine `WIN-20240804UZA` (model 82TF, Windows NT 10.0.26200, code page 936); boot 2026-12-07 17:33:41; at 04:28 7.0 GB of 15.7 GB of memory free, 110.9 GB free on C:, 74.3 GB on D:. HYSYS: "Process Modeling (HYSYS) V11 (64bit)", version 37.0.0, read from the uninstall entries of the registry, no case opened. No `AspenHysys.exe` and no `python.exe` at 04:25. Python 3.13.17 (`X\.venv`); the `ok` line: `ok`.
- 04:28: the note's worktree `C:\work\s2s_exp_notes`, a worktree of X on the new branch `sprint/exp-b` from `origin/sprint/dec7` (`70313961`), with no upstream (every push names its branch). It changes this file alone.

## The environment of every run and dry run (242.2, item 1)

`PYTHONIOENCODING=utf-8`, `S2S_HYSYS_KEEP_OPEN=0`, `PYTHONPATH=C:\work\s2s_experiments`, `PYTHONUNBUFFERED=1`; working folder X; no other variable whose name begins with `S2S_` (the start script removes any first; this session's shell has none). No `.env` in X. The wrapper writes what the child sees (`set PYTHON`, `set S2S_`, the working folder) into `X\runs\NAME.env.txt` before the line starts.

## My decisions where the order is silent

1. HOW A RUN IS STARTED (240.3, item 5): the way that EXP-A's and EXP-C's notes describe. This session's shell runs in a Windows job with the limit flags `0x800` (breakaway allowed, no kill-on-close). `X\logs\exp_b\start_run.ps1` creates the run through `X\logs\exp_b\Launcher.cs` with `CREATE_BREAKAWAY_FROM_JOB` and `CREATE_NO_WINDOW`, as `cmd.exe /d /v:on /s /c "(set PYTHON)>>runs\NAME.env.txt 2>&1 & (set S2S_)>>… & (cd)>>… & <the line> >>X\runs\NAME.console.txt 2>&1 & >>X\runs\NAME.exit.txt echo exit=!ERRORLEVEL!"`, in X, with the four settings. A restart of the same line appends to the same console file, and `NAME.exit.txt` gets one line `exit=E` per start. A test at about 04:29: a child started this way finds itself in a job with the limit flags `0x0` (no kill-on-close), so a run outlives this session. `X\logs\exp_b\wait_run.ps1` waits for the wrapper by its id and its creation time, at most 30 minutes. All of this lies in `X\logs\`, which git ignores.
2. THE LINES of my queue stand in `X\logs\exp_b\lines\` (one file per run and per dry run). They are made by a script from the order's own line of 240.3, item 2 (taken from `AMENDMENTS.md` at `70313961`): N, M and the run's name replaced; for S3 the one value of `--backbone-evals`; for `C12_s3` `--arm random` in the place of `--arm engine` and the three flags `--verify-front`, `--morris-r 4`, `--backbone-evals 24` removed; for a dry run the folder `NAME_dry` and `--dry-run` at the end. The C9 line is the order's line letter for letter.
3. TWO SETTINGS OF THIS SESSION'S SHELL that a run started by hand does not have: `PYTHONIOENCODING=utf-8:surrogateescape` (set to `utf-8`, by 242.2) and `PYTHONDONTWRITEBYTECODE=1` (removed for the run, as EXP-C does, so that the run's environment is the hand-started one plus the four settings; git ignores `__pycache__/`). Neither changes what the search computes.

## Events

- 04:24:49 `git fetch origin` in the main checkout (read only, exit 0); amendments 240 to 243 read (lines 14869 to 14995 of `AMENDMENTS.md` at `70313961`).
- 04:25 the inputs folder is complete (item (a)); my two lines to Haochen in this chat.
- 04:28 the notes of EXP-A and EXP-C read on their branches, for the way they start a run.
- 04:31 first note pushed (`3e7020b4`).
- 04:31 `git -C X fetch origin`: 243 (`70313961`) is still the newest amendment.
- 04:31:35 dry run `C9_s3_dry` (run folder `X\runs\C9_s3_dry`, the line of `C9_s3` with that folder and `--dry-run` at its end, started by the start script with the four settings): exit 0; "dry run: every check passed; no HYSYS started"; "initial design: sobol_factor 5 for 8 searched variables, by the launcher's initial design rule (the workbook gives 2)". The launcher wrote and removed its marker; both protected files unchanged. `X\runs\C9_s3_dry.env.txt` shows the four settings and the working folder X.
- 04:31:45 before the run (240.3, item 4): (b) `git status --porcelain` prints the one line; (c) no `HYSYS_IN_USE_*.md` in `X\logs\notes_B`; (d) no `AspenHysys.exe` on the machine. 7.0 GB of memory free.
- 04:31:48 `C9_s3` STARTED: wrapper `cmd.exe` PID 16720 (created 04:31:48.228), `python.exe` 22148 (the venv's launcher) and 15460 (the launcher, as its marker names it). Its `AspenHysys.exe` is PID 19444 (created 04:31:49.916); the launcher wrote the marker `X\logs\notes_B\HYSYS_IN_USE_EXP-B.md` (run id `20261208T043149Z-b50ee7`). Console: `X\runs\C9_s3.console.txt`; exit codes: `X\runs\C9_s3.exit.txt`; `X\runs\C9_s3.env.txt` shows the four settings and the working folder X.
