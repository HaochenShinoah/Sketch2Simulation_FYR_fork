# Checklist for Wednesday 2 December, afternoon: every step in order

Written by the setup-guide session at about 11:15 and brought up to date by the advising session at about 12:45: your nine decisions of 12:20 are taken, and the list of folders for laptop C is final. At about 15:10 it was brought in line with amendment 13 (your word of about 14:25): R-S1 stays on computer A, so laptop C runs only C-R and needs no copy of R-S1's other run folders (step 12; the P1 fork folder of step 11 still goes to B and to C), and all of computer A's streams run at the same time. The prompts you paste are in the files `2_PROMPTS_laptop_A.md`, `3_PROMPT_laptop_B.md`, `4_PROMPTS_laptop_C.md` and `5_PROMPTS_later.md` of this folder.

- **A** = this computer. **B**, **C** = the two laptops. Repository on every machine: `C:\work\Sketch2Simulation_FYR_fork`.
- Commands are in grey boxes, each with its machine. You type them yourself in PowerShell on that machine.
- Move files with a USB stick. `.env` never by git, chat, e-mail, cloud, and never pasted into a session.

What is new against 1 December: the advising session's successor starts first on A; a custodian clone on A; B runs B-S1 (moved from A with its start prompt, section B); C runs **C-R only** (not C-CB; R-S1 stays on A, amendment 13); both laptops get the books; the run 6 base folder is no longer needed; run folders of this morning are copied instead; the test suite runs on **both** laptops.

---

## Already done at 12:20

1. You read the advising session's report and confirmed its nine decisions. Amendment 11 in `docs/optimization/sprint/briefs/AMENDMENTS.md` records them.
2. Still yours, later: a look at Oracle 3's sheet and its two images (the practice drawing of stream C-R; its fork stage waits for your look); the values of the cs4 sheet against the textbook pages, by Thursday 20:00; the later decisions that `TIMELINE.md` section 7 lists.

## 13:10, on A: change account, successor first

3. Switch the Claude app on A to the **next account**.
4. Open a new session on `C:\work\Sketch2Simulation_FYR_fork` and paste prompt 1 of the file `2_PROMPTS_laptop_A.md` (the advising session's successor). In the same first message give it the path of the advising session's state folder. The old advising session gave you that path in its last message. The successor reads the file `NEXT_ACCOUNT_2026-12-02.md` there first.
5. Make the custodian's clone (once). On **A**:

```text
git clone --branch sprint/dec7 https://github.com/HaochenShinoah/Sketch2Simulation_FYR_fork.git C:\work\custodian_clone
```

   Then open a new session on the folder `C:\work\custodian_clone` and paste the prompt "Custodian of the cs4 sheet" of the file `2_PROMPTS_laptop_A.md` (it runs beside the other sessions). (It is a clone of its own, so it shares no Claude memory with the build sessions.)
6. Copy `.env` by hand from `C:\work\Sketch2Simulation_FYR_fork\.env` into each folder on A that the progress notes name (the successor gives you the full list; since 2 December it also holds `C:\work\wt_b-s2_runs` and `C:\work\wt_r-s1_runs`). At least:
   - `C:\work\wt_a_runs`
   - B-S2's worktree folder and A-S3's worktree folder under `C:\work\Sketch2Simulation_FYR_fork\.claude\worktrees\` (their notes name them)
7. Restart A's other sessions with the prompts of the file `2_PROMPTS_laptop_A.md`, each on its own worktree folder. Or tell the successor to start them for you. Start only a stream that has no session running now: two sessions of one stream push to the same branch. (On 2 December the advising session started every stream of computer A, R-S1 too. After a change of account none of them runs any more, and each is started once.) Do not start a stream whose progress note says PARKED at its top. All of them run at the same time (your word of about 14:25; amendment 13): A-S1, B-S2, A-S3, P-S1, the short A-S2 task and R-S1 (prompt 8). The custodian of the cs4 sheet is step 5; it is not started a second time here. Check the folder of each new session before you paste.
8. **No stream starts HYSYS on A from 13:00 to 15:00** (your licence check).

## 13:30, B and C: setup (both laptops)

9. Check by hand on each laptop: HYSYS V11 build **37.0.0.395** (HYSYS > About, then close); the Claude app with that laptop's own account (and a second account ready); power: never sleep when plugged in. Then check Git and Python: steps 9a to 9d.

9a. Is Git there? On **B and on C**, open PowerShell and type:

```text
git --version
```

   Good result: a line like `git version 2.56.0.windows.2` (any 2.x number is fine). If PowerShell says that `git` is not recognized, install it:
   1. In a browser open `https://git-scm.com/downloads/win`.
   2. Download the 64-bit (x64) Setup of Git for Windows, and run the downloaded file.
   3. Click Next on every page (keep every option as it is), then Install.
   4. Close PowerShell, open it again, and type `git --version` again.

9b. Tell Git who you are (once on each laptop; the sessions' commits need it). Use the name and the e-mail of your GitHub account:

```text
git config --global user.name "YOUR GITHUB NAME"
git config --global user.email "YOUR GITHUB E-MAIL"
```

   The first time Git sends something to GitHub (step 17), a browser window asks you to sign in. Sign in with the GitHub account that owns the fork.

9c. Is Python 3.13 there? On **B and on C** type:

```text
py -3.13 --version
```

   Good result: `Python 3.13.17` (computer A has this version), or another `Python 3.13.x`. If PowerShell says that `py` is not recognized, or that Python 3.13 is not found, install it:
   1. In a browser open `https://www.python.org/downloads/windows/`.
   2. Find "Python 3.13.17" in the list and click "Windows installer (64-bit)" under it. Do not take Python 3.14 or Python 3.12: the commands of step 10 ask for 3.13.
   3. Run the downloaded file. On its first page tick "Add python.exe to PATH". Then click "Install Now".
   4. Close PowerShell, open it again, and type `py -3.13 --version` again.

9d. Only if you like one command more than a download page, and the laptop has `winget` (Windows 11 has it): these two commands install the same two programs. If one of them fails, use the web pages of steps 9a and 9c.

```text
winget install --id Git.Git -e --source winget
winget install --id Python.Python.3.13 -e --source winget
```

10. On **B and on C**, one after another:

```text
git clone --branch sprint/dec7 https://github.com/HaochenShinoah/Sketch2Simulation_FYR_fork.git C:\work\Sketch2Simulation_FYR_fork
```

```text
py -3.13 -m venv C:\work\Sketch2Simulation_FYR_fork\.venv
```

```text
C:\work\Sketch2Simulation_FYR_fork\.venv\Scripts\python.exe -m pip install -r C:\work\Sketch2Simulation_FYR_fork\docs\optimization\sprint\setup\requirements_machine_A.txt
```

```text
C:\work\Sketch2Simulation_FYR_fork\.venv\Scripts\python.exe -m pip install --no-deps -e C:\work\Sketch2Simulation_FYR_fork
```

```text
C:\work\Sketch2Simulation_FYR_fork\.venv\Scripts\python.exe -c "import sketch2sim, torch, botorch, scipy, SALib, win32com.client; print('ok', torch.__version__, botorch.__version__, scipy.__version__)"
```

   Good results: no errors; the last one prints `ok 2.15.0 0.18.1 1.18.1`.

## While the install runs: copy by hand from A (same paths)

11. To **B and C**:
    - `C:\work\Sketch2Simulation_FYR_fork\tools\hysys_probes\results\probe16_cs4_oracle.hsc` (the light gate needs it; nobody opens it)
    - `C:\work\Sketch2Simulation_FYR_fork\docs\optimization\Turton's Fourth Edition.pdf` (make the clone first, so the folder exists)
    - the folder `C:\work\S2S_kb_sources\`
    - **R-S1's P1 fork folder**: `C:\work\Sketch2Simulation_FYR_fork\runs\cs4_r-s1_fork_20261202T072600Z` (check the name against R-S1's RESUME block)
12. Withdrawn at about 15:10 (amendment 13): R-S1 stays on A, so its run folders are not copied to C. If you copied them already, leave them there; nothing reads them.
13. To **B only**: B-S1's run folder `C:\work\Sketch2Simulation_FYR_fork\runs\cs4_b-s1_p4_20261202T0830Z` (60 files; their SHA-256 list is `docs\optimization\sprint\progress\B-S1_task6_files_sha256.json` on B-S1's branch). B-S1 checks the copy itself as its first step.
14. **Not** the run 6 base folder (probe 20 ran on A this morning, so B does not need it). **No test file.**

## About 14:00, B and C: the checks (both laptops)

15. The books. Good result: hash `E87D786FA7BFC60498888292B35667C7930039B59312A316FF01ABC247C27929` (and the PDF has 66800369 bytes in Properties); then Count `338` and Sum `537651622`.

```text
Get-FileHash -Algorithm SHA256 "C:\work\Sketch2Simulation_FYR_fork\docs\optimization\Turton's Fourth Edition.pdf" | Format-List Hash, Path
Get-ChildItem -Recurse -File C:\work\S2S_kb_sources | Measure-Object -Property Length -Sum | Format-List Count, Sum
```

16. The oracle files. Good result: probe11 begins `E53FC107`, probe16 begins `9D5EE289`.

```text
Get-FileHash -Algorithm SHA256 C:\work\Sketch2Simulation_FYR_fork\tools\hysys_probes\results\probe11_cs4_oracle.hsc, C:\work\Sketch2Simulation_FYR_fork\tools\hysys_probes\results\probe16_cs4_oracle.hsc | Format-List Hash, Path
```

17. Git can push (sends nothing). Good result: `Everything up-to-date` or no error.

```text
git -C C:\work\Sketch2Simulation_FYR_fork push --dry-run origin sprint/dec7
```

18. The test suite, once on **each** laptop (about 30 minutes; start it right after step 17):

```text
Set-Location C:\work\Sketch2Simulation_FYR_fork
.venv\Scripts\python.exe -m pytest tests -q
```

   Good result: **`7476 passed, 1 skipped`** (A's count; no code or test changed on `sprint/dec7` since). If `sprint/dec7` got code commits before you cloned, ask the successor for A's count on that commit. A different count: stop; start no session on that laptop; tell the successor.
19. The notes folders. On **C**:

```text
New-Item -ItemType Directory -Force C:\work\Sketch2Simulation_FYR_fork\logs\notes_C
```

   On **B**:

```text
New-Item -ItemType Directory -Force C:\work\Sketch2Simulation_FYR_fork\logs\notes_B
```

## Between 13:00 and 15:00: the licence check (all three)

20. On A, `C:\work\Sketch2Simulation_FYR_fork\logs\notes_A` holds **no `HYSYS_IN_USE_*.md`**, and Task Manager shows no `AspenHysys.exe`.
21. Open HYSYS by hand on **A, B and C at once**; let a small case of your own solve **on B and on C** (never `probe11_cs4_oracle.hsc` or `probe16_cs4_oracle.hsc`); then close all three.
22. Then copy `.env` from A into the **main checkout of B and of C** (`C:\work\Sketch2Simulation_FYR_fork\.env`).

## Start the sessions (only when that stream's session on A has stopped: its RESUME block says so)

23. **B (about 14:00 to 15:00):** new session on `C:\work\Sketch2Simulation_FYR_fork`, paste the prompt of the file `3_PROMPT_laptop_B.md` (open the file in B's own clone, or in a browser on GitHub). It is the only session on B.
24. **C, from 14:30:** new session on `C:\work\Sketch2Simulation_FYR_fork`, paste prompt 2 of the file `4_PROMPTS_laptop_C.md` (C-R). It is the only session on C: do NOT start R-S1 there (it stays on A; amendment 13).

## 15:00: did both laptops pass?

25. If a laptop is not right after about two hours (build, licence, install, import check, suite): it does stand-in work only. You decide at 15:00 from `TIMELINE.md` section 4a: B fails → B-S1 works on A; C fails → C-R works on A on stand-ins (R-S1 is on A already; amendment 13); both fail → B-S1 works on A, and the successor gives it a place in the HYSYS order of amendment 13, 13.3, by a new amendment; the tests are not attempted.

## 16:00 and later

26. **16:00, on A:** start the **custodian of test inputs** (prompt 1 of the file `5_PROMPTS_later.md`): a new session on a folder outside the repository, next to the test inputs, that you name and create. It is not the custodian of the cs4 sheet; the two never share a session or a folder.
27. **When a note asks:** copy `.env` into `C:\work\wt_b_runs` (on B) once that folder exists. (`C:\work\wt_r-s1_runs` is on A since amendment 13, and its key file is there.)
28. **Any time:** switch a machine's account when its limit is used up (the session's RESUME block lets a fresh session continue with the same start prompt).

---

## Do not

- No test file on B or C (nothing under `C:\work\test sets`) before Friday evening.
- Never copy the advising session's state folder or Claude memory to B or C; never give that folder's path to a build session (only to the successor).
- Never open `probe11_cs4_oracle.hsc` or `probe16_cs4_oracle.hsc` in HYSYS.
- Never type the B/C setup commands on A (the only command for A is the custodian clone of step 5).
- Never start a stream on B or C while its session on A still runs.

## If something fails

- An install fails on one package: stop; tell the successor the package and the error. Do not install another version.
- A wrong hash, count or sum: copy again. Still wrong: stop (for the oracle files: no HYSYS on that laptop). Until the books are right, B-S1 and R-S1 write no DEFAULT row that cites a page.
- HYSYS does not open while the other two are open, or the build is wrong: that laptop does stand-in work only (step 25).
- Push dry-run fails: sign Git in to GitHub on that laptop.
- Anything else: ask the successor on A.

## Summary: what you copy by hand today

| What | From (on A) | To | Laptop | When |
|---|---|---|---|---|
| `.env` | `C:\work\Sketch2Simulation_FYR_fork\.env` | `C:\work\wt_a_runs`, `C:\work\wt_b-s2_runs`, `C:\work\wt_r-s1_runs`, B-S2's and A-S3's worktree folders (full list: the successor) | A | 13:10 (the two newer `_runs` folders at about 14:40) |
| `.env` | same | main checkout `C:\work\Sketch2Simulation_FYR_fork\` | B and C | after the licence check |
| `.env` | same | `C:\work\wt_b_runs` | B | when a note asks |
| probe 16 oracle | `...\tools\hysys_probes\results\probe16_cs4_oracle.hsc` | same path | B and C | 13:30 to 14:00 |
| Textbook PDF | `...\docs\optimization\Turton's Fourth Edition.pdf` | same path | B and C | 13:30 to 14:00 |
| Handbooks | `C:\work\S2S_kb_sources\` | same path | B and C | 13:30 to 14:00 |
| P1 fork folder | `...\runs\cs4_r-s1_fork_20261202T072600Z` | same path | B and C | 13:30 to 14:00 (B at the latest Fri 18:00) |
| R-S1's run folders | withdrawn (amendment 13): R-S1 stays on A | no copy | none | never |
| B-S1's run folder | `...\runs\cs4_b-s1_p4_20261202T0830Z` | same path | B | before B-S1 starts |
| Test inputs | the files FREEZE.md lists | same paths | the test laptop | Fri 20:00 to 22:00 only |

`...` = `C:\work\Sketch2Simulation_FYR_fork`.
