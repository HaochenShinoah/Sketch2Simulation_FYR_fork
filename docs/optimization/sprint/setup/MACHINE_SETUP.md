# Setting up another machine (B or C), once

The commands on this page are for machines B and C. Machine A is set up already. Updated Wed 2 Dec, about 06:00, for the plan of 2 December (`briefs/AMENDMENTS.md`, amendment 10); only what that plan changes was changed. Brought in line with amendment 13 (R-S1 stays on machine A; machine C runs only C-R; no run folder is copied to machine C for R-S1; the P1 fork folder still goes to machine C, for C-R) on 2 December 2026 at about 15:45.

Every machine uses the same folder names, so that the rules and the briefs hold everywhere. The repository is always `C:\work\Sketch2Simulation_FYR_fork`. The test inputs are always under `C:\work\test sets`.

Haochen does these steps himself. A build session never installs anything and never touches `.env`.

## When, and which streams

- Laptops B and C come on Wed 2 Dec at 13:00, not in the morning. Haochen sets them up from 13:00 (`TIMELINE.md`, section 7).
- Machine B runs B-S1 (the builder) from Wed 13:00. From Fri 20:00 whole cs4 runs on machine B with R-S1's steps inside; B-S1 starts every one of these runs, and R-S1 starts no HYSYS there. Where R-S1's session sits from Fri 20:00 is not decided (the advising session decides by message).
- Machine C runs only C-R (the chain command and Oracle 3) from Wed 14:30. Machine C's HYSYS is C-R's alone. R-S1 (the general steps) stays on machine A and does not move to machine C (`briefs/AMENDMENTS.md`, amendment 13).
- No stream starts HYSYS on machine A from Wed 13:00 to 15:00, so that the licence check can run.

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
| `C:\work\Sketch2Simulation_FYR_fork\.env` (the key file) | yes | yes | Live model calls (amendment 10, item 9). Copy it yourself, never through a chat or a session, into each folder that a stream's progress note names: on B the main checkout, later `C:\work\wt_b_runs` (B-S1, task 7); on C the main checkout (C-R). The folder `C:\work\wt_r-s1_runs` (R-S1, task 6) is on machine A, not on machine C (amendment 13). From the tag `test-freeze` on, also `C:\work\wt_b-s1` on B and `C:\work\wt_c-r` on C (new folders that B-S1 and C-R make at the tag; `START_PROMPTS.md`, sections B and C). |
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

9. Friday evening only, on a machine that runs a test: Haochen copies that test's input files to the same paths, as `FREEZE.md` lists them on that evening, and nothing else of the test set. `FREEZE.md` rule 8 names machine B for test 1 and machine C for test 2. Where test 1's attempt 1 runs is not decided (`TIMELINE.md`, section 4); Haochen decides at the tag `test-freeze`, and copies test 1's files only to the machine that runs it. B also takes test 2's files if `FREEZE.md` rule 8 moves test 2 to B. Then he checks each copied file against the hash in `FREEZE.md`. Put every path that `FREEZE.md` lists for that machine's test into the command:

```powershell
Get-FileHash -Algorithm SHA256 '<first path listed in FREEZE.md>', '<next path listed in FREEZE.md>' | Format-List Hash, Path
```

No build session opens these files or this folder (`RULES.md`, section 3, rule 15).

   On the same evening, make the clone in which the reader of the test attempts works. It is a clone of its own, not a worktree folder of the main checkout (`RULES.md`, section 4):

```powershell
git clone --branch sprint/dec7 https://github.com/HaochenShinoah/Sketch2Simulation_FYR_fork.git C:\work\attempts_clone
```

   Then open a new Claude session on the folder `C:\work\attempts_clone` and paste the reader's prompt for this machine (`START_PROMPTS.md`, section F).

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
- A chain run folder made on machine B is copied by Haochen to machine A, to the same path under `C:\work\Sketch2Simulation_FYR_fork\runs\`; A-S1 checks the base folder, and `record_check` checks the copy by its hashes (`TIMELINE.md`, section 6).

## If a step fails

- Step 3 fails on one package: stop and tell the advising session the package name and the error text. Do not install a different version.
- Step 7 or 8 shows a wrong hash: copy the file again. If it is still wrong, stop; do not start HYSYS on this machine.
- The book check of step 6 shows another hash, count or sum: copy again. Until it is right, B-S1 writes no DEFAULT row that cites a page. (R-S1 works on machine A, where the textbook PDF and the handbook folder are: amendment 13.)
- HYSYS does not open while the other copies are open: the licence does not allow it. This machine then does stand-in work only.
