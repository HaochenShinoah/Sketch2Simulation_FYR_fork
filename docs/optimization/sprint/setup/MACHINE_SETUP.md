# Setting up another machine (B or C), once

Every machine uses the same folder names, so that the rules and the briefs hold everywhere. The repository is always `C:\work\Sketch2Simulation_FYR_fork`. The test inputs are always under `C:\work\test sets`.

Haochen does these steps himself. A build session never installs anything and never touches `.env`.

## What the machine needs first

- [ ] Aspen HYSYS V11, the same build as machine A: 37.0.0.395 (HYSYS menu, About). Open it once by hand while HYSYS is open on the other machines: the licence must allow all copies at once. Close it again.
- [ ] Git, signed in so that it can push to the fork on GitHub.
- [ ] Python 3.13, 64-bit (machine A has 3.13.17).
- [ ] The Claude desktop app, signed in with an account of its own.
- [ ] Power settings: the laptop does not sleep while it is plugged in. Long HYSYS searches run for hours.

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

6. Copy by hand from machine A to the SAME paths. These are not in git:

   - `C:\work\Sketch2Simulation_FYR_fork\.env` (the API key; copy it yourself, never through a chat or a session)
   - the folder `C:\work\Sketch2Simulation_FYR_fork\runs\m1_cs4\d1\20261130T202437Z-d2037d` (5 files, about 1 MB: the accepted cs4 base case)
   - the file `C:\work\Sketch2Simulation_FYR_fork\tools\hysys_probes\results\probe16_cs4_oracle.hsc`
   - on machines B and C: the textbook PDF `C:\work\Sketch2Simulation_FYR_fork\docs\optimization\Turton's Fourth Edition.pdf` (git-ignored) and the handbook folder `C:\work\S2S_kb_sources\` that the brief of stream B-S2 names. Haochen copies both himself; neither is ever committed. Machine C needs them for the short stream C-CB, so they are copied there before Wednesday 09:00.
   - not now: the test inputs. They go to a test machine only on Friday evening (step 9).

7. Check the copied base folder. Every line must begin with `OK`:

```powershell
Get-Content C:\work\Sketch2Simulation_FYR_fork\docs\optimization\sprint\setup\run6_base_manifest.sha256 | ForEach-Object { $h, $size, $rel = $_ -split '\s+', 3; $p = Join-Path 'C:\work\Sketch2Simulation_FYR_fork\runs\m1_cs4\d1\20261130T202437Z-d2037d' $rel; if ((Test-Path -LiteralPath $p) -and ((Get-FileHash -Algorithm SHA256 -LiteralPath $p).Hash -eq $h)) { "OK    $rel" } else { "WRONG $rel" } }
```

8. Check the two protected oracle files. The first hash must begin with `E53FC107` and the second with `9D5EE289` (the full values are in `RULES.md`, section 5):

```powershell
Get-FileHash -Algorithm SHA256 C:\work\Sketch2Simulation_FYR_fork\tools\hysys_probes\results\probe11_cs4_oracle.hsc, C:\work\Sketch2Simulation_FYR_fork\tools\hysys_probes\results\probe16_cs4_oracle.hsc | Format-List Hash, Path
```

9. Friday evening only, on a machine that runs a test (B for test 1, C for test 2; B also takes test 2's files if `FREEZE.md` rule 8 moves test 2 to B): Haochen copies that test's input files to the same paths, as `FREEZE.md` lists them on that evening, and nothing else of the test set. Then he checks each copied file against the hash in `FREEZE.md`. Put every path that `FREEZE.md` lists for that machine's test into the command:

```powershell
Get-FileHash -Algorithm SHA256 '<first path listed in FREEZE.md>', '<next path listed in FREEZE.md>' | Format-List Hash, Path
```

No build session opens these files or this folder (`RULES.md`, section 3, rule 15).

   On the same evening, make the clone in which the reader of the test attempts works. It is a clone of its own, not a worktree folder of the main checkout (`RULES.md`, section 4):

```powershell
git clone --branch sprint/dec7 https://github.com/HaochenShinoah/Sketch2Simulation_FYR_fork.git C:\work\attempts_clone
```

   Then open a new Claude session on the folder `C:\work\attempts_clone` and paste the reader's prompt for this machine (`START_PROMPTS.md`).

10. Check that git can push (nothing is sent by this command):

```powershell
git -C C:\work\Sketch2Simulation_FYR_fork push --dry-run origin sprint/dec7
```

## Wednesday morning on machine C

Steps 1 to 4 run on Tuesday night and are left to finish. On Wednesday, from about 07:45, before any session starts on machine C:

1. Build check: open HYSYS by hand on machine C and read the build under HYSYS menu, About. It must be machine A's build, 37.0.0.395. Any other build: machine C does stand-in work only.
2. Licence check, only while no session runs HYSYS (no file `HYSYS_IN_USE_*.md` in `logs\notes_A` or `logs\notes_B`; machine B's first HYSYS contact is at 09:00): open HYSYS by hand on machines A, B and C at once, let a small case solve on C, then close all three. A copy left open makes a session's start check refuse.
3. Import check: step 5 above. It must print `ok` and the three versions.
4. Steps 6, 7, 8 and 10 above (copies and checks). Machine C also gets the textbook PDF and the handbook folder (for stream C-CB, before 09:00). It gets no test file now.
5. The test suite, once:

```powershell
Set-Location C:\work\Sketch2Simulation_FYR_fork
.venv\Scripts\python.exe -m pytest tests -q
```

   The pass count must equal machine A's on the same commit. If it differs, stop and tell the advising session; do not start a session on C.

6. Make the notes folder:

```powershell
New-Item -ItemType Directory -Force C:\work\Sketch2Simulation_FYR_fork\logs\notes_C
```

7. At 09:00, start the rehearsal stream C-R on machine C with its start prompt.

Time box: if the build, the licence, the install, the import check or the suite is not right after about two hours, stop. Machine C then goes quiet, and the rehearsal stream C-R starts on machine B under a second account, with run folders `runs\new_oracle3_*` and the marker `logs\notes_B\HYSYS_IN_USE_C-R.md` (`PLAN.md`, section "Three machines"). It works in the worktree folder `C:\work\wt_C-R` and runs other streams' commits in the worktree folder `C:\work\wt_C-R_runs`; machine B's main checkout stays B-S1's (`RULES.md`, section 6). Haochen copies `.env` into `C:\work\wt_C-R_runs` himself. The advising session writes the start prompt for that case.

## After the setup

- Open the folder `C:\work\Sketch2Simulation_FYR_fork` in the Claude desktop app and paste the start prompt of the work stream for this machine. The prompts are in `docs\optimization\sprint\START_PROMPTS.md`.
- A session on this machine writes its notes to `logs\notes_<machine letter>` and its run folders as `RULES.md` section 4 says for its stream.
- A check evaluation of the cs4 base against machine A is needed only if a cs4 paper run ever moves to another machine. The stream that owns the launcher then names the command.

## If a step fails

- Step 3 fails on one package: stop and tell the advising session the package name and the error text. Do not install a different version.
- Step 7 or 8 shows a wrong hash: copy the file again. If it is still wrong, stop; do not start HYSYS on this machine.
- HYSYS does not open while the other copies are open: the licence does not allow it. This machine then does stand-in work only.
