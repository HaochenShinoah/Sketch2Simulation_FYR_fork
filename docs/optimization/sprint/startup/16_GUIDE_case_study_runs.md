# The seven case-study runs: Haochen's guide in numbered steps

Written by the advising session on machine A on Monday 7 December (amendments 222 to 224). Readers held it against the two committed scripts at the ruled commit. The start text of the reading session is the page `17_PROMPT_reading_session_case_studies.md` beside this one.

This guide takes you from three new clean clones to seven runs: `cs4` and `Test1` to `Test6`. Each run goes from its drawing to the end of its search. You need machines A, B and C and the key of each machine's account. The lines below hold the ruled commit, `9f6b2e6e18f30a5f19e6930f5e36d706ce04a71a`; it is on GitHub. On machines B and C, open this page on GitHub in the browser (branch `sprint/dec7`, folder `docs/optimization/sprint/startup`) and copy each line from there. Type or paste every line yourself in Windows PowerShell. Part I takes a while on each machine (the package install is the longest step). After that, line 1 of a run (the chain) takes about 10 to 40 minutes (the chain allows it up to 460 minutes), and line 2 (the search) takes some hours, about 2 to 8: last night's two trials on `cs4` with a smaller budget took about one hour each, and the full search of whole `cs4` on 5 December took six hours. It may take much longer (the search's own limit is 1785 minutes, about 30 hours, and the chain then waits up to about 14 hours more while the search checks its front). While the window prints a line every two minutes (in the search, every five minutes), the run still goes. The seven runs need about a day, perhaps more. The scripts are new: if a word in the window differs from this guide, trust the window. "Ask the advising session" means: send it the last lines of the window, never a key.
## Part I. Once on each machine (A, B and C)
1. Keep the computer awake for the whole run: the charger in, the lid open, and the sleep time "when plugged in" set to `Never` (Settings, System, Power). If Windows asks for a restart for an update while a run goes, choose a later time. A sleep or a restart stops a run. Keep the computer on its network and its VPN connected for the whole run: on 2 December machine B lost its VPN, and HYSYS did not get its license.
2. Clone into this short folder. A longer folder path fails with `Filename too long`. Never start a run in `C:\work\s2s_run` (yesterday's clean copy), and never use a zip download.
```text
git clone https://github.com/HaochenShinoah/Sketch2Simulation_FYR_fork.git C:\work\s2s_final
```
You see: git receives objects, and no line begins with `fatal:`. If not: `already exists`: an earlier try left the folder. Ask the advising session.
3. Put the clone at the ruled commit, then check it.
```text
git -C C:\work\s2s_final checkout --detach 9f6b2e6e18f30a5f19e6930f5e36d706ce04a71a
```
```text
git -C C:\work\s2s_final rev-parse HEAD
```
You see: after the first line, `HEAD is now at` and a short id. After the second line, the same full id as in the first line.
If not: a line with `fatal:` after the first line means the commit was not on GitHub when you cloned. Type this line, then the two lines of this step again. Any other id or error: ask the advising session.
```text
git -C C:\work\s2s_final fetch origin
```
4. Make the Python environment and install the packages (some minutes; torch is large).
```text
py -3.13 -m venv C:\work\s2s_final\.venv
```
```text
C:\work\s2s_final\.venv\Scripts\python.exe -m pip install -r C:\work\s2s_final\docs\optimization\sprint\setup\requirements_machine_A.txt
```
```text
C:\work\s2s_final\.venv\Scripts\python.exe -m pip install --no-deps -e C:\work\s2s_final
```
You see: each pip line prints a line that begins with `Successfully installed`, and no line that begins with `ERROR`. Lines that begin with `[notice]` are fine.
If not: stop. Send the package name and the error line to the advising session. Install no other version.
5. Check the environment.
```text
C:\work\s2s_final\.venv\Scripts\python.exe -c "import sketch2sim, torch, botorch, scipy, SALib, win32com.client; print('ok', torch.__version__, botorch.__version__, scipy.__version__)"
```
You see: `ok` and three versions that begin with `2.15.0`, `0.18.1` and `1.18.1` (the first may end with `+cpu`). If not: ask the advising session.
6. The key file, by your own hand. Never paste a key into a chat. If yesterday's clean copy stands on this machine and its key file holds the key that you want for this machine, copy that file:
```text
Copy-Item C:\work\s2s_run\.env C:\work\s2s_final\.env
```
Otherwise make the file new. Type this line. If Notepad asks whether to create the file, click Yes.
```text
notepad C:\work\s2s_final\.env
```
Write one line: `OPENAI_API_KEY=` and this machine's key after the equal sign. Write no other line, and no line that begins with `S2S_`. Save, and close Notepad. Never paste a key into a chat. Then check the file's name:
```text
Test-Path C:\work\s2s_final\.env
```
You see: `True`. If not: Notepad saved `.env.txt`. Save again with the type "All files" and the name `.env`, and delete `.env.txt`.
7. Copy the protected file from this machine's main checkout, then check its hash. Nobody opens this file.
```text
Copy-Item C:\work\Sketch2Simulation_FYR_fork\tools\hysys_probes\results\probe16_cs4_oracle.hsc C:\work\s2s_final\tools\hysys_probes\results\probe16_cs4_oracle.hsc
```
```text
Get-FileHash -Algorithm SHA256 C:\work\s2s_final\tools\hysys_probes\results\probe16_cs4_oracle.hsc | Format-List Hash
```
You see: `Hash : 9D5EE289261ABE28EDBC5327F8CDDB3E477FE4BC6BD982B27445C8744636D048`.
If not: copy again. If it is still wrong, or the source file is missing: start no run on this machine, and ask the advising session. Without this file the run script refuses every start.
8. Check that the clone holds no change.
```text
git -C C:\work\s2s_final status --porcelain
```
You see: exactly one line: `?? tools/hysys_probes/results/probe16_cs4_oracle.hsc`.
If not: `?? .env.txt`: do step 6 again. Any other line: ask the advising session. The run script refuses a changed clone.
9. Make the folder of the reading session. It stands outside the clone.
```text
New-Item -ItemType Directory -Path C:\work\s2s_reading
```
You see: a short table with the name `s2s_reading`. A red error with `DirectoryExist` is fine too: the folder stands already.
10. (B only) Delete the other key. Open the Start menu and type `Edit the system environment variables`. Click `Environment Variables...`. (If the Start menu does not find it, type `rundll32.exe sysdm.cpl,EditEnvironmentVariables` in PowerShell: it opens the same window.) Under `User variables` (the upper list), select the line `OPENAI_API_KEY`, click `Delete`, then `OK` and `OK`. On machine B the name stands there (its session read the names alone, never a value). Copy nothing from that window. Then close every PowerShell and Terminal window that you opened yourself and in which no run goes. If a window shows a run that a session started, leave it open and ask the advising session.
11. (A, B, C) Open a NEW PowerShell window from the Start menu. Check that no key stands in it, so that the key of `.env` counts.
```text
Test-Path Env:OPENAI_API_KEY
```
You see: `False`. If not: on B, look under `System variables` too (open the window from the Start menu, not by `rundll32`), delete it there, and check again in a new window. On A or C: ask the advising session. Start nothing on that machine before you see `False` or have its word.
## Part II. Before each start (on the machine of the start)
12. Before the FIRST start on a machine: read the advising session's last report. It names each machine as free or as busy. Start nothing on a machine that it names busy: a run of a session still goes there. If you are not sure, ask it.
13. Close HYSYS if you opened it yourself. Open a NEW PowerShell window. Never reuse the window of an earlier run. Go into the clone, and check that no HYSYS runs and no marker is left.
```text
Set-Location C:\work\s2s_final
```
```text
Get-Process AspenHysys -ErrorAction SilentlyContinue | Where-Object { $_.Threads.Count -ge 1 }
```
```text
Test-Path C:\work\s2s_final\logs\notes_*\HYSYS_IN_USE_*.md
```
You see: nothing after the second line, and `False` after the third. The second line shows only a HYSYS that runs. Windows may still list a HYSYS that has ended (an entry without a thread, which Task Manager may show too); the chain does not count such an entry, and you leave it alone. Machine A lists two of them, made on 6 December at 18:41 and on 7 December at 04:08.
If not: if no marker stands and you opened HYSYS yourself, close it and check again. If a marker stands, or HYSYS runs and you did not open it: start nothing, never delete the marker or close HYSYS, and ask the advising session.
14. In Part III, type the case's line WITH `-PrintOnly` first. It starts nothing. You see: a line `facts: ...` (`head 9f6b2e6e`; `.env at the root: yes`; `OPENAI_API_KEY in the window: no`; `git status --porcelain lines: 1`), then `root: C:\work\s2s_final`, `line 1: ...` and `line 2: ...`. Both lines hold `--search-nets test`. If not: a line `refused: ...` names a missing file of the case folder or a case folder that does not stand: check the spelling of `-Case`, else ask the advising session. If a fact differs, `-PrintOnly` still ends without a refusal. `.env at the root: no` or `empty`: do step 6. `OPENAI_API_KEY in the window: yes`: do step 11. `python ... (missing)`: do step 4. `-PrintOnly` does not look for the protected file or for a marker: steps 7, 8 and 13 check them. `git status --porcelain lines:` is not 1 (0 means that the protected file is missing): do steps 7 and 8.
15. Then type the same line WITHOUT `-PrintOnly` (the next block). You see, after a few lines, `[1/10 checks] ...` and then `[2/10 fork] ...`. If not: the script prints one line `refused: ...` and starts nothing. If it names `PYTHONPATH` or an `S2S_` name: close the window and go to step 13. If the new window is refused the same way, ask the advising session. If it names `git status`: do step 8. If it names `probe16_cs4_oracle.hsc`: do step 7. If it says `stands already` (it names `runs\RUNNAME`, `runs\RUNNAME.console.txt` or `runs\RUNNAME.search.console.txt`): this run name was used; go to step 24. A new start takes the next `-Attempt` number; never give `-RunName` (the one exception is in step 24). If it names `.env` or the Python: do step 6 or step 4 again. If it says `unknown argument(s)`: the line has a typing error; type it again as it stands here. If it says that a HYSYS marker stands: start nothing, delete nothing, and ask the advising session. Type each line as it stands: add no pipe and no redirection to it.
## Part III. The starts: one run at a time on each machine
16. Machine A: `cs4` first (line 1 about 20 to 40 minutes, then the search), then `Test6`.
```text
powershell -NoProfile -ExecutionPolicy Bypass -File case_studies\run_case_study.ps1 -Case cs4 -Machine A -PrintOnly
```
```text
powershell -NoProfile -ExecutionPolicy Bypass -File case_studies\run_case_study.ps1 -Case cs4 -Machine A
```
STOP HERE. Start the next case only when the last run of the case before it has printed its line `run ...` (after an interrupt one more line follows it) and you have done Part V or Part VI for it. Then do step 13 again.
```text
powershell -NoProfile -ExecutionPolicy Bypass -File case_studies\run_case_study.ps1 -Case Test6 -Machine A -PrintOnly
```
```text
powershell -NoProfile -ExecutionPolicy Bypass -File case_studies\run_case_study.ps1 -Case Test6 -Machine A
```
17. Machine B (after steps 10 and 11): `Test1` first, then `Test3`.
```text
powershell -NoProfile -ExecutionPolicy Bypass -File case_studies\run_case_study.ps1 -Case Test1 -Machine B -PrintOnly
```
```text
powershell -NoProfile -ExecutionPolicy Bypass -File case_studies\run_case_study.ps1 -Case Test1 -Machine B
```
STOP HERE, as in step 16. Then do step 13 again.
```text
powershell -NoProfile -ExecutionPolicy Bypass -File case_studies\run_case_study.ps1 -Case Test3 -Machine B -PrintOnly
```
```text
powershell -NoProfile -ExecutionPolicy Bypass -File case_studies\run_case_study.ps1 -Case Test3 -Machine B
```
18. Machine C: `Test2` first, then `Test4`, then `Test5`.
```text
powershell -NoProfile -ExecutionPolicy Bypass -File case_studies\run_case_study.ps1 -Case Test2 -Machine C -PrintOnly
```
```text
powershell -NoProfile -ExecutionPolicy Bypass -File case_studies\run_case_study.ps1 -Case Test2 -Machine C
```
STOP HERE, as in step 16. Then do step 13 again.
```text
powershell -NoProfile -ExecutionPolicy Bypass -File case_studies\run_case_study.ps1 -Case Test4 -Machine C -PrintOnly
```
```text
powershell -NoProfile -ExecutionPolicy Bypass -File case_studies\run_case_study.ps1 -Case Test4 -Machine C
```
STOP HERE, as in step 16. Then do step 13 again.
```text
powershell -NoProfile -ExecutionPolicy Bypass -File case_studies\run_case_study.ps1 -Case Test5 -Machine C -PrintOnly
```
```text
powershell -NoProfile -ExecutionPolicy Bypass -File case_studies\run_case_study.ps1 -Case Test5 -Machine C
```
## Part IV. While the runs go
19. The run's window prints a line when a stage starts, a line when it ends, and in a long stage a line every two minutes. The first `fork` on each machine takes some minutes more, because it builds a cache once. That is normal. In the search a line comes at most every five minutes, as `[9/10 search] 37 of 220 budgeted solves done, ...`. Before the first solve it says `no solve recorded yet (preparing)`. At 220 the search still checks its front (about 10 minutes up to about 2 hours, and longer where some points fail). Leave this window open, and do not type in it.
20. If the window prints nothing for more than ten minutes and its title begins with `Select`, you clicked into it. Press Esc once. If you pressed Ctrl+C by mistake: press nothing more, and do not close the window. The chain now runs its audit and writes its records (up to about 15 minutes). Wait for the last line, then go to Part VI.
21. To see every run of this machine, open ANOTHER new PowerShell window and type:
```text
powershell -NoProfile -ExecutionPolicy Bypass -File C:\work\s2s_final\case_studies\show_runs.ps1
```
You see: for each run its name, `chain` or `search`, `RUNNING` or `ended`, the stage now, and the ended stages with their exit codes. It writes nothing and starts nothing. `no end row and the process is gone` means that the run has stopped: go to Part VI. Before the first start on this machine it prints `no run yet: the folder runs does not exist`.
22. (A, B, C, after the first start there) The reading session. In the Claude app, open a new session on the folder `C:\work\s2s_reading`, never on `C:\work\s2s_final`. Model Opus 5.5, effort max, ultracode off. Paste the start text of the reading session, with `MACHINE` changed to this machine's letter. These two lines, typed in a PowerShell window in which no run goes, fetch the newest pages from GitHub (this changes no file of the clone) and put the start text on the clipboard:
```text
git -C C:\work\s2s_final fetch origin
```
```text
git -C C:\work\s2s_final show origin/sprint/dec7:docs/optimization/sprint/startup/17_PROMPT_reading_session_case_studies.md | Set-Clipboard
```
Paste it into the new session, change `MACHINE` in its first line, and send it. If it asks to read `C:\work\s2s_final`, allow it. Allow also the commands of its start text: `show_runs.ps1`, the Python lines that begin with `& C:\work\s2s_final\.venv\Scripts\python.exe -I -B -X utf8 -c`, `Get-Content -Encoding UTF8 -Tail 20`, the `Get-Process AspenHysys` line of step 13, `Test-Path` and `git -C C:\work\s2s_final rev-parse HEAD`. Deny every request to write there, to start any other script or command, or to end a process. Write one line to it at a time: `status`; `ended: RUNNAME`, as `ended: cs4_A1` (Part V); `stopped: RUNNAME` (Part VI). If you change the Claude account: stop the old reading session, then open a new one with the same text.
## Part V. When a run has ended
23. The window's last line holds `search exit 0`, as `run cs4_A1: chain exit 0; search exit 0`. Write `ended: RUNNAME` to the reading session. It says whether the run PASSED and shows a table. Send that table to the advising session. Then start the next case of this machine (step 13, then Part III).
## Part VI. When a run has stopped (up to three attempts for each case)
24. Write `stopped: RUNNAME` to the reading session and wait for its report. Do step 13. If the window says `check Task Manager`, judge by the lines of step 13, not by Task Manager: on machine A, Task Manager may list the two old `AspenHysys.exe` entries, and they do not count. If a marker or HYSYS is left: ask the advising session, and wait for its word. Then do what the window's last lines say. If the reading session's rule tells you to ask the advising session and this step does not, or if no bullet below fits the last lines, start nothing and ask the advising session:
- `chain exit 4` or `chain exit 5`, and `search not run`: a stage stopped. Make a new attempt: the same two lines with `-Attempt 2` (then `-Attempt 3`), the `-PrintOnly` line first. Each attempt makes a new run folder, as `runs\cs4_A2`. If `chain exit 5` comes a second time for the same case and step 13 shows no HYSYS and no marker, ask the advising session before the next attempt.
- `chain interrupted at STAGE` or `search interrupted at STAGE` (after an interrupt in line 2 the window also prints `the search ran and stopped`, `no search row was written` or `the search ended with exit 0`; this bullet holds, but if it says `the search ended with exit 0`, ask the advising session before a new attempt), or `show_runs.ps1` shows `no end row and the process is gone` (a closed window, a restart, a killed process, or an exit 1 of the chain): the attempt is used up. Make a new attempt, as above. But ask the advising session first if the window's last line says `chain exit 1` or `search exit 1`, or if the reading session says that the last `search` row of `status.jsonl` has `exit_code` 0 (a finished search, which a new attempt would throw away).
- The search stopped before it began, the window names `-SearchOnly`, and its last line says `search exit 4` or `search exit 5` (with any other `search exit`, the next bullet holds): type this run's start line (with its `-Attempt`, if it had one) and ` -SearchOnly` at its end. The window prints the same line with `-RunName RUNNAME -SearchOnly`; it starts the same run folder, so you may copy that line instead (here `-RunName` is right). If that line stops again, ask the advising session. Never type `-SearchOnly` in any other case.
- `the search ran and stopped` (not after an interrupt: see the bullet above), any other `chain exit`, any other `search exit`, or any other last line (as `this script stopped while line 1 ran`): start nothing. (The README of `case_studies` allows a new attempt in some of these cases; this guide tells you to ask first.) Ask the advising session, and wait for its word. Just before `refused by the chain (exit 2)` the window prints the chain's own reason (`the chain says: refused: ...`): send both lines. A new start of this case then needs the next `-Attempt` number, because the console file of that run name stands.
- After a stop of `-Attempt 3` of one case (also of its `-SearchOnly` line): start no more attempts of that case. Each `-Attempt` number is one attempt, and `-Attempt 3` is the last. A `-SearchOnly` start keeps the number of its attempt. Ask the advising session whether to start the next case.
Examples for `cs4` on A: a new attempt 2 (two lines), then `-SearchOnly` for attempt 1 (for attempt 2, type `-Attempt 2 -SearchOnly` at the end).
```text
powershell -NoProfile -ExecutionPolicy Bypass -File case_studies\run_case_study.ps1 -Case cs4 -Machine A -Attempt 2 -PrintOnly
```
```text
powershell -NoProfile -ExecutionPolicy Bypass -File case_studies\run_case_study.ps1 -Case cs4 -Machine A -Attempt 2
```
```text
powershell -NoProfile -ExecutionPolicy Bypass -File case_studies\run_case_study.ps1 -Case cs4 -Machine A -SearchOnly
```
25. If the computer slept: run `show_runs.ps1` first (step 21). If it shows `RUNNING`, wait and start nothing. If it shows `no end row and the process is gone`, go to step 24.
## Part VII. Never, while a run goes or its search is still to come
26. Never start a second run on the same machine. Never type `git pull`, checkout or switch in `C:\work\s2s_final`. Never open a Claude session or an editor in `C:\work\s2s_final`, and never save a file there. Never save a workbook of `case_studies` in Excel. Never close the run's window, and never press Ctrl+C in it. Never open HYSYS by hand. Never delete a marker `HYSYS_IN_USE_*.md`. Never paste a key into a chat. Never start a run in `C:\work\s2s_run`, and never use `tools\sprint\start_test.py`.
