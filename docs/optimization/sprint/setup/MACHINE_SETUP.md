# Setting up another machine (B or C), once

The commands on this page are for machines B and C. Machine A is set up already. Updated Wed 2 Dec, about 06:00, for the plan of 2 December (`briefs/AMENDMENTS.md`, amendment 10); only what that plan changes was changed. Brought in line with amendment 13 (R-S1 stays on machine A; machine C runs only C-R; no run folder is copied to machine C for R-S1; the P1 fork folder still goes to machine C, for C-R) on 2 December 2026 at about 15:45.

Every machine uses the same folder names, so that the rules and the briefs hold everywhere. The repository is always `C:\work\Sketch2Simulation_FYR_fork`. The test inputs are always under `C:\work\test sets`.

Haochen does these steps himself. A build session never installs anything and never touches `.env`. One exception, for the clean copy of the runs of the paper: on machine A the advising session makes the clone and its `.venv`. Only Haochen writes the key file, on every machine (amendment 186, 186.2, item 5).

## When, and which streams

- Laptops B and C come on Wed 2 Dec at 13:00, not in the morning. Haochen sets them up from 13:00 (`TIMELINE.md`, section 7).
- Machine B runs B-S1 (the builder) from Wed 13:00. From Fri 20:00 whole cs4 runs on machine B with R-S1's steps inside; B-S1 starts every one of these runs, and R-S1 starts no HYSYS there. Since 5 December this is set aside: no session starts a run of record or a test, and Haochen starts every run of the paper by hand, whole cs4's two commands too (amendment 185, 185.1, item 6 (c); amendment 186, 186.2, item 6; amendment 187, 187.2, item 6). R-S1's session stays on machine A from Fri 20:00 (amendment 32).
- Machine C runs only C-R (the chain command and Oracle 3) from Wed 14:30. Machine C's HYSYS is C-R's alone. R-S1 (the general steps) stays on machine A and does not move to machine C (`briefs/AMENDMENTS.md`, amendment 13).
- No stream starts HYSYS on machine A from Wed 13:00 to 15:00, so that the licence check can run.
- From the tag on, the runs of the paper use the three machines so (amendment 186, 186.2, item 3). Machine B: whole cs4 (the chain of record, then the search of record), then `NT5`, then `NT6`. Machine A: a rehearsal of Oracle 3 from the clean copy, then `es22`, then `NT1`, then `NT3`. Machine C: a rehearsal of Oracle 3 from the clean copy, then `test2`, then `NT2`, then `NT4`. Haochen may change the tests' order and machines, and he starts each run by hand. A run on a machine starts only after the run before it on that machine has ended. From the tag on, no session on any machine starts HYSYS or pytest, except by an amendment's order that names the machine and the hour (186.2, item 8).

## What the machine needs first

If Git or Python 3.13 is missing on a laptop: `docs/optimization/sprint/startup/1_CHECKLIST.md`, steps 9a to 9d, says how to check and how to install each. That folder (`startup/`) holds the whole afternoon of 2 December in order, with every prompt.

- [ ] Aspen HYSYS V11, the same build as machine A: 37.0.0.395 (HYSYS menu, About). Open it once by hand while HYSYS is open on the other machines: the licence must allow all copies at once. Close it again.
- [ ] Git, signed in so that it can push to the fork on GitHub.
- [ ] Python 3.13, 64-bit (machine A has 3.13.17).
- [ ] The Claude desktop app, signed in with an account of its own.
- [ ] Power settings: the laptop does not sleep while it is plugged in. Long HYSYS runs go on for hours.

## Steps (PowerShell, one after another)

1. Get the code:

```powershell
git clone --branch sprint/dec7 https://github.com/HaochenShinoah/Sketch2Simulation_FYR_fork.git C:\work\Sketch2Simulation_FYR_fork
```

2. Make the Python environment:

```powershell
py -3.13 -m venv C:\work\Sketch2Simulation_FYR_fork\.venv
```

3. Install the same package versions as machine A (this takes a few minutes; the largest download is torch):

```powershell
C:\work\Sketch2Simulation_FYR_fork\.venv\Scripts\python.exe -m pip install -r C:\work\Sketch2Simulation_FYR_fork\docs\optimization\sprint\setup\requirements_machine_A.txt
```

4. Install the project itself (no further downloads):

```powershell
C:\work\Sketch2Simulation_FYR_fork\.venv\Scripts\python.exe -m pip install --no-deps -e C:\work\Sketch2Simulation_FYR_fork
```

5. Check the environment. It must print `ok` and the three versions 2.15.0, 0.18.1 and 1.18.1:

```powershell
C:\work\Sketch2Simulation_FYR_fork\.venv\Scripts\python.exe -c "import sketch2sim, torch, botorch, scipy, SALib, win32com.client; print('ok', torch.__version__, botorch.__version__, scipy.__version__)"
```

6. Copy by hand from machine A to the SAME paths. These are not in git. The table says for each item whether a machine still needs it under the plan of 2 December, and why.

| Item | Machine B | Machine C | Why |
|---|---|---|---|
| `C:\work\Sketch2Simulation_FYR_fork\.env` (the key file) | yes | yes | Live model calls (amendment 10, item 9). Copy it yourself, never through a chat or a session, into each folder that a stream's progress note names: on B the main checkout, later `C:\work\wt_b_runs` (B-S1, task 7); on C the main checkout (C-R). The folder `C:\work\wt_r-s1_runs` (R-S1, task 6) is on machine A, not on machine C (amendment 13). From the tag `test-freeze` on, also `C:\work\wt_b-s1` on B and `C:\work\wt_c-r` on C (new folders that B-S1 and C-R make at the tag; `START_PROMPTS.md`, sections B and C). Until 5 December a test was to start from the main checkout (181.2, item 29). Since amendment 186 (186.2, items 5 and 6) every run of the paper starts from the clean copy `C:\work\s2s_run` of its machine, which gets a key file of its own, and whole cs4's two commands run from its detached worktree `C:\work\s2s_run_cs4` on machine B (the section at the end of this page). Before the first run on a machine, Haochen checks by hand that its key file holds no line that sets a model of the fork or its effort (amendment 185, 185.3, item 8). |
| `C:\work\Sketch2Simulation_FYR_fork\tools\hysys_probes\results\probe16_cs4_oracle.hsc` | yes | yes | Not for reading: it is bench. The light gate hashes it before and after every HYSYS stage and refuses when it is missing (`RULES.md`, section 5). Nobody opens it. (`probe11_cs4_oracle.hsc` comes with git.) |
| The textbook PDF `C:\work\Sketch2Simulation_FYR_fork\docs\optimization\Turton's Fourth Edition.pdf` (git-ignored) and the handbook folder `C:\work\S2S_kb_sources\` | yes | yes | B-S1 (rows of `spec_loop/defaults.csv`) and R-S1 (rows of `step_defaults.csv`) write DEFAULT rows that cite a handbook by book, table and page, and must read the page themselves (`RULES.md`, rule 19). No agent of the chain reads them at run time. The custodian of the cs4 sheet works on machine A, where both are. R-S1 also works on machine A (amendment 13). Neither is ever committed. |
| The P1 fork folder: R-S1's fork re-run on `images/cs4.png` (path and SHA-256 of every file in `progress/R-S1.md`) | yes | yes | Every later chain run on cs4 takes it with `--fork-from` (amendment 10, item 9): whole cs4 on machine B from Fri 20:00; C-R's chain command of part P17 on machine C (`briefs/BRIEF_C-R_chain.md`, section 4, row P17). R-S1 does not need a copy: it stays on machine A, where the folder is (amendment 13). The fallback of `briefs/BRIEF_R-S1_steps.md`, task 3, that ran P1 on machine C is withdrawn (amendment 13). Copy it when R-S1's note names it. |
| R-S1's D0 run folder of its task 4 (path and SHA-256 in `progress/R-S1.md`) | no | no | Withdrawn (amendment 13): R-S1's reaction step runs on machine A from this folder, so it is not copied to machine C. |
| The run 6 base folder `C:\work\Sketch2Simulation_FYR_fork\runs\m1_cs4\d1\20261130T202437Z-d2037d` (5 files, about 1 MB) | only if probe 20 did not run on machine A | no | Bench input, never loaded by the chain (`STRUCTURE.md`, section 10). Probe 20 works on a copy of its `base.hsc` (B-S1's note, list "Only on machine A"). The other bench tests on it (A-S1's checker, B-S2's bench calls, A-S3's crash test) run on machine A. Copy it to another machine only if a stream's note asks for a bench test there. |
| The test inputs | not now | not now | They go to a test machine only on Friday evening (step 9). |

   Check the copied books. The first command must print the hash `E87D786FA7BFC60498888292B35667C7930039B59312A316FF01ABC247C27929`, and the PDF must have 66800369 bytes. The second must print the count 338 and the sum 537651622 (bytes; amendment 7, item 5):

```powershell
Get-FileHash -Algorithm SHA256 "C:\work\Sketch2Simulation_FYR_fork\docs\optimization\Turton's Fourth Edition.pdf" | Format-List Hash, Path
Get-ChildItem -Recurse -File C:\work\S2S_kb_sources | Measure-Object -Property Length -Sum | Format-List Count, Sum
```

   A copied run folder (the P1 fork folder on machines B and C) is checked by the stream that uses it against the SHA-256 in `progress/R-S1.md`, before its first use.

7. Only on a machine that got the run 6 base folder: check it. Every line must begin with `OK`:

```powershell
Get-Content C:\work\Sketch2Simulation_FYR_fork\docs\optimization\sprint\setup\run6_base_manifest.sha256 | ForEach-Object { $h, $size, $rel = $_ -split '\s+', 3; $p = Join-Path 'C:\work\Sketch2Simulation_FYR_fork\runs\m1_cs4\d1\20261130T202437Z-d2037d' $rel; if ((Test-Path -LiteralPath $p) -and ((Get-FileHash -Algorithm SHA256 -LiteralPath $p).Hash -eq $h)) { "OK    $rel" } else { "WRONG $rel" } }
```

8. Check the two protected oracle files. The first hash must begin with `E53FC107` and the second with `9D5EE289` (the full values are in `RULES.md`, section 5):

```powershell
Get-FileHash -Algorithm SHA256 C:\work\Sketch2Simulation_FYR_fork\tools\hysys_probes\results\probe11_cs4_oracle.hsc, C:\work\Sketch2Simulation_FYR_fork\tools\hysys_probes\results\probe16_cs4_oracle.hsc | Format-List Hash, Path
```

9. Friday evening only, on a machine that runs a test: Haochen copies that test's input files to the same paths, as `FREEZE.md` lists them on that evening, and nothing else of the test set. `FREEZE.md` rule 8 names machine B for test 1 and machine C for test 2. Where test 1's attempt 1 runs is not decided (`TIMELINE.md`, section 4); Haochen decides at the tag `test-freeze`, and copies test 1's files only to the machine that runs it. (amendment 181, 181.2, item 18) Since 5 December it is decided: Test 1 runs on machine B, and Test 2 on machine C. `NT1`, `NT3` and `NT5` run on machine B, and `NT2`, `NT4` and `NT6` on machine C. (amendment 186, 186.2, item 3) Since the evening of 5 December this order is replaced: Test 1 (`es22`) runs on machine A and Test 2 (`test2`) on machine C, each after a rehearsal of Oracle 3 from the clean copy; then `NT1` and `NT3` run on machine A, `NT2` and `NT4` on machine C, and `NT5` and `NT6` on machine B after whole cs4. Haochen may change the tests' order and machines. After the tag Haochen copies each test's files to the machine that runs it, A, B or C, where they are not there yet (181.6, item 3; 186.2, item 3). B also takes test 2's files if `FREEZE.md` rule 8 moves test 2 to B. Then he checks each copied file against the hash in `FREEZE.md`. Put every path that `FREEZE.md` lists for that machine's test into the command:

```powershell
Get-FileHash -Algorithm SHA256 '<first path listed in FREEZE.md>', '<next path listed in FREEZE.md>' | Format-List Hash, Path
```

No build session opens these files or this folder (`RULES.md`, section 3, rule 15).

   On the same evening, make the clone in which the reader of the test attempts works. It is a clone of its own, not a worktree folder of the main checkout (`RULES.md`, section 4):

```powershell
git clone --branch sprint/dec7 https://github.com/HaochenShinoah/Sketch2Simulation_FYR_fork.git C:\work\attempts_clone
```

   Then open a new Claude session on the folder `C:\work\attempts_clone` and paste the reader's prompt for this machine (`START_PROMPTS.md`, section F). (amendment 186, 186.2, item 9; amendment 188, 188.3, item 1) For the nine runs of the paper the two readers are not started: one reading session on each machine takes their place (`START_PROMPTS.md`, section F).

10. Check that git can push (nothing is sent by this command):

```powershell
git -C C:\work\Sketch2Simulation_FYR_fork push --dry-run origin sprint/dec7
```

## Wednesday afternoon on machines B and C

From Wed 13:00, before any session starts on machine B or C:

1. Steps 1 to 5 above, on each machine.
2. Build check: open HYSYS by hand on the machine and read the build under HYSYS menu, About. It must be machine A's build, 37.0.0.395. Any other build: that machine does stand-in work only.
3. Licence check, between Wed 13:00 and 15:00, while no session runs HYSYS (no file `HYSYS_IN_USE_*.md` in `C:\work\Sketch2Simulation_FYR_fork\logs\notes_A` on machine A): open HYSYS by hand on machines A, B and C at once, let a small case solve on B and on C, then close all three. A copy left open makes a session's start check refuse.
4. Steps 6, 8 and 10 above (copies and checks), and step 7 where the run 6 base folder was copied. No test file now.
5. The test suite, once on each machine:

```powershell
Set-Location C:\work\Sketch2Simulation_FYR_fork
.venv\Scripts\python.exe -m pytest tests -q
```

   The pass count must equal machine A's on the same commit. If it differs, stop and tell the advising session; do not start a session on that machine.

6. Make the notes folder. On machine C:

```powershell
New-Item -ItemType Directory -Force C:\work\Sketch2Simulation_FYR_fork\logs\notes_C
```

   On machine B:

```powershell
New-Item -ItemType Directory -Force C:\work\Sketch2Simulation_FYR_fork\logs\notes_B
```

7. Start the sessions from `START_PROMPTS.md`: B-S1 on machine B (section B); C-R on machine C (section C), from Wed 14:30. R-S1 does not start on machine C: it stays on machine A (amendment 13). A stream starts on B or C only after its session on machine A has stopped (its RESUME block says so).

Time box: if the build, the licence, the install, the import check or the suite is not right on a machine after about two hours, stop. That machine then does stand-in work only. Where its streams go then: `TIMELINE.md`, section 4a, is the advising session's proposal; Haochen decides at Wed 15:00. (The fallback of 1 December that moved C-R to machine B is withdrawn; `RULES.md`, section 6.)

## Machine A, Wed 13:10: the clone of the custodian of the cs4 sheet

Before the custodian of the cs4 sheet starts under the next account, Haochen makes its clone once. It is a clone of its own, not a worktree folder of the main checkout, so that it shares no Claude memory with this repository (`FREEZE.md`, Disclosures; `KNOWLEDGE_FLOW.md`, section 5, item 10):

```powershell
git clone --branch sprint/dec7 https://github.com/HaochenShinoah/Sketch2Simulation_FYR_fork.git C:\work\custodian_clone
```

Then open a new Claude session on the folder `C:\work\custodian_clone` and paste the custodian's prompt (`START_PROMPTS.md`, section D). The textbook PDF stays in the main checkout and is read there in place.

## After the setup

- Open the Claude desktop app on the folder that the stream's heading in `START_PROMPTS.md` names, and paste the stream's start prompt. The prompts are in `docs\optimization\sprint\START_PROMPTS.md`.
- A session on this machine writes its notes to `logs\notes_<machine letter>` and its run folders as `RULES.md` section 4 says for its stream (machine B: `runs\new_*`; machine C: `runs\c_*`).
- A chain run folder made on machine B is copied by Haochen to machine A, to the same path under `C:\work\Sketch2Simulation_FYR_fork\runs\`; A-S1 checks the base folder, and `record_check` checks the copy by its hashes (`TIMELINE.md`, section 6). (amendment 181, 181.2, item 17) Since 5 December this holds for the section's two chain run folders of record. Whole cs4's search of record runs on machine B after its chain, with no copy. Its chain folder is copied to machine A only if a second try of its search is needed.

## If a step fails

- Step 3 fails on one package: stop and tell the advising session the package name and the error text. Do not install a different version.
- Step 7 or 8 shows a wrong hash: copy the file again. If it is still wrong, stop; do not start HYSYS on this machine.
- The book check of step 6 shows another hash, count or sum: copy again. Until it is right, B-S1 writes no DEFAULT row that cites a page. (R-S1 works on machine A, where the textbook PDF and the handbook folder are: amendment 13.)
- HYSYS does not open while the other copies are open: the licence does not allow it. This machine then does stand-in work only.

## The clean copy for the runs of the paper

Added for amendment 186 (186.2, items 5 to 8) and amendment 185 (185.3, items 6 and 8). Every run of the paper starts from the clean copy `C:\work\s2s_run` on its machine (A, B or C). It is a fresh full clone of the repository from GitHub (not a zip, not shallow), detached at the tag `test-freeze`. Haochen starts every run of the paper by hand (amendment 185, 185.1, item 6 (c)). On machine A the advising session makes the clone and its `.venv` (steps 1 to 6). On machines B and C Haochen makes the copy by hand. Only Haochen writes the key file (step 7), on every machine. Make the copy after the tag stands on GitHub.

1. Get the code: a full clone from GitHub into the new folder. With the tag in `--branch`, git leaves the copy detached at the tag (186.2, item 5):

   `git clone --branch test-freeze https://github.com/HaochenShinoah/Sketch2Simulation_FYR_fork.git C:\work\s2s_run`

2. Check that the copy stands detached at the tag. In a fresh clone the first line says `Not currently on any branch.` (git 2.56 on machine A, 6 December); an older git, or a copy in which a checkout was made, says `HEAD detached at test-freeze`. Both are right (amendment 191, 191.5):

   `git -C C:\work\s2s_run status`

   The sure check: the next two commands print the same commit id, the one that amendment 191 names for the tag, `81450c5552cd148f37bfb8d2e71cdc7b955daeab`:

   `git -C C:\work\s2s_run rev-parse HEAD`

   `git -C C:\work\s2s_run rev-parse test-freeze`

3. Make the Python environment of the copy (as step 2 of the section "Steps (PowerShell, one after another)", with the copy's folder):

   `py -3.13 -m venv C:\work\s2s_run\.venv`

4. Install the same package versions as machine A (as step 3 of that section, with the copy's folder):

   `C:\work\s2s_run\.venv\Scripts\python.exe -m pip install -r C:\work\s2s_run\docs\optimization\sprint\setup\requirements_machine_A.txt`

5. Install the copy itself (as step 4 of that section, with the copy's folder):

   `C:\work\s2s_run\.venv\Scripts\python.exe -m pip install --no-deps -e C:\work\s2s_run`

6. Check the environment (as step 5 of that section). It must print `ok` and the three versions 2.15.0, 0.18.1 and 1.18.1. First go to the copy's folder:

   `Set-Location C:\work\s2s_run`

   Then:

   `.venv\Scripts\python.exe -c "import sketch2sim, torch, botorch, scipy, SALib, win32com.client; print('ok', torch.__version__, botorch.__version__, scipy.__version__)"`

7. The key file, by Haochen's hand only. Make the file `C:\work\s2s_run\.env`. It holds one line of the form `OPENAI_API_KEY=...` with the key of this machine's account, and no line that begins with `S2S_` (186.2, item 5 (b)). A key pasted alone on a line, without the name and the equal sign, is not read. Never copy it through a chat, a session, git, e-mail or a cloud folder. Then make the hand check (amendment 185, 185.3, item 8): open the file and check that no line sets a model of the fork or its effort. These are the eight names: `S2S_DESCRIPTOR_MODEL`, `S2S_EXTRACTOR_MODEL`, `S2S_DESCRIPTION_VALIDATOR_MODEL`, `S2S_BASIS_MODEL`, `S2S_INSTANTIATION_MODEL`, `S2S_CONFIGURATION_MODEL`, `S2S_FIXER_MODEL`, `S2S_LLM_REASONING_EFFORT`. Make this check before the first run on the machine. The start helper stops a start where a line of this file sets an `S2S_` name or another name that it refuses in the window, and where neither the window nor this file holds the key's name. It reads the file for the names of its lines alone: it keeps, checks and prints no value. It lets pass every name that it does not refuse in the window: the account's three (`OPENAI_BASE_URL`, `OPENAI_ORG_ID`, `OPENAI_PROJECT_ID`) and any name on no list, for example a proxy's, and the code would then set that name in every stage. So the hand check stays for the key's value and for every other line: the file holds the key's line and, only where the account needs them, the account's lines, and no other line (amendment 188, 188.8; amendment 189, 189.4, item 3).

8. The protected case. Copy by hand the one protected case that is not in git, from this machine's main checkout to the same path in the copy: from `C:\work\Sketch2Simulation_FYR_fork\tools\hysys_probes\results\probe16_cs4_oracle.hsc` to `C:\work\s2s_run\tools\hysys_probes\results\probe16_cs4_oracle.hsc`. Without it every HYSYS stage refuses (186.2, item 5 (c)). Nobody opens it. Then check both protected files, as in step 8 of the section "Steps (PowerShell, one after another)". The first hash must begin with `E53FC107` and the second with `9D5EE289`. The start helper checks the two names only, and the chain's gate checks the hashes only after an attempt counts, so make this check before the first start on each machine:

   `Get-FileHash -Algorithm SHA256 C:\work\s2s_run\tools\hysys_probes\results\probe11_cs4_oracle.hsc, C:\work\s2s_run\tools\hysys_probes\results\probe16_cs4_oracle.hsc | Format-List Hash, Path`

9. Check the state of the copy. It must print exactly one line, the untracked protected case (`?? tools/hysys_probes/results/probe16_cs4_oracle.hsc`), and nothing else (186.2, item 5):

   `git -C C:\work\s2s_run status --porcelain`

10. The last check, before each test's first start: the start helper `tools/sprint/start_test.py` of the copy, run with the copy's Python and with `--print-only`. It starts nothing (186.2, item 5 (d)). Open a new PowerShell window, not a window in which another run or a script of whole cs4 ran. Go to the copy's folder and run the helper. LABEL is the test's label, FOLDER is the test's input folder outside the copy, and the letter after `--machine` is the machine's own (A, B or C):

   `Set-Location C:\work\s2s_run`

   `.venv\Scripts\python.exe tools\sprint\start_test.py --case LABEL --inputs FOLDER --machine A --print-only`

   FOLDER holds one drawing (`.png`, `.jpg` or `.jpeg`), one `.xlsx` workbook, the answer sheet (`answers.json`, or the one `.json` file whose name holds "answer") and the source sheet (`source.json`, or the one `.json` file whose name holds "source"). A fifth file is optional: the reaction sheet (`reactions.json`, or the one `.json` file whose name holds "reaction"); where it is there, line 1 carries it. Other files at the folder's top level are named in a fact and stop nothing. The helper reads only their names. The check must end with the sentence `start_test: --print-only: a start would pass every check above.` and with exit code 0. If it prints the fact that this window holds `OPENAI_API_KEY` and the copy's `.env` sets it too, the window's key wins over the file's: remove that variable and open a new window, unless the window's key is meant. The start itself is the same line without `--print-only`; its input, its output and its error output must all be the console, none of them piped or redirected (amendment 188, 188.8). A later attempt of the same test takes `--attempt N` (2 or 3) on both lines, the check and the start; without it the helper refuses the used run folder of attempt 1 and says so.

Rules for the copy:

- The test inputs stay in Haochen's own folders outside the copy. No test file goes into `C:\work\s2s_run` (186.2, item 5).
- No Claude session is opened inside the copy, and no editor writes there. A new file there is an untracked path and stops the next start (186.2, item 5).
- Each run starts in a new PowerShell window. A window in which a script of whole cs4 ran holds `PYTHONPATH`, and the helper stops a test's start there. On machine B, `NT5` starts only after whole cs4's search of record has ended: the helper in `C:\work\s2s_run` does not see the marker of the worktree `C:\work\s2s_run_cs4` (amendment 188, 188.8).
- If a line starts although Ctrl+C was pressed while it was starting, press Ctrl+C again: the helper holds a Ctrl+C that comes in that short moment and does not pass it on (amendment 188, 188.8).
- Until 5 December a test was to start from the main checkout of machine B or C, detached at the tag (181.2, item 29). Since amendment 186 this is replaced: a test starts from the clean copy of machine A, B or C (186.2, item 6).
- Whole cs4's two commands of record need an empty `git status`. On machine B they run from a detached worktree of the clean copy, `C:\work\s2s_run_cs4`, with the copy's `.venv` and with `PYTHONPATH` set to that worktree (186.2, item 6). B-S1 prepares the worktree line as a script in `C:\work\s2s_start` on machine B, and Haochen starts it (186.3, item 5 (b)). The start helper is not used for whole cs4: it refuses a linked worktree and a window that holds `PYTHONPATH`.
- For whole cs4 on machine B, two more hand steps come with B-S1's scripts. A worktree loads the key file of its own root, so Haochen copies the key file `C:\work\s2s_run\.env` into `C:\work\s2s_run_cs4` by hand; git ignores `.env`, so the worktree's status stays empty. And the chain line takes the stored fork F62-1: B-S1's script copies it from the main checkout into the place that the chain accepts and checks it against R-S1's list before the start (amendment 187, 187.2, items 5 and 6).
- On every machine, a rehearsal of Oracle 3 from the clean copy runs before the first test, on one line that Haochen types in a new PowerShell window that holds no `PYTHONPATH` and no `S2S_` name (186.2, item 4; amendment 190, 190.7, item 1). It must end with exit 0 and a verified front. If it does not, no test starts on that machine before the advising session has read why. After the rehearsal, repeat step 9: the copy's status must still show the one line, because a file that a run leaves outside the ignored folders would stop the next start. On machine B the rehearsal runs after whole cs4's search of record has ended and before `NT5`: whole cs4's chain takes the stored reading of its drawing, so it does not prove the drawing-reading stage of the clean copy (amendment 189, 189.4, item 5; the freeze page's lines at the tag).
- The first drawing-reading stage of a clean copy builds the retrieval cache of the fork's component list (`sketch2sim/RAG/cache/`, which git ignores): it embeds the 5741 component documents once with `text-embedding-3-small`, so the key of the machine's account must be allowed to call that model. The build costs minutes inside the stage's own cap and happens once in a copy; the rehearsal pays it before the first test (amendment 189, 189.4, item 5; amendment 190, 190.7, item 5).
- The result files of the reading tool `tools/paper/run_measures.py` lie in `C:\work\s2s_results` on each machine, outside the repository (186.2, item 9).
- No build session opens, lists or searches `C:\work\s2s_run` or `C:\work\s2s_results`, on any machine (186.2, item 7). Two exceptions, each by name: the rehearsal's own run folder, read only before the first test starts on that machine (by C-R on machine C, by the advising session on machine A, by B-S1 on machine B); and whole cs4's run folders under `C:\work\s2s_run_cs4`, which B-S1 reads. `runs\a_test*` joins rule 15, beside `runs\new_test_*` and `runs\c_test*`.
- From the tag on, no session on any machine starts HYSYS or pytest, except by an order of an amendment that names the machine and the hour (186.2, item 8).
- From the merge's build on, no command line and no starter sets a model variable of the fork or its effort: the defaults of `sketch2sim/config.py` are the model table, every role `gpt-6.2-astra` and one effort, max (amendment 185, 185.3, item 6; amendment 187, 187.2).
