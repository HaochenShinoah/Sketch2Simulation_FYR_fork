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
   - on a machine that runs test cases: the test inputs named in `FREEZE.md`, to the same paths under `C:\work\test sets`

7. Check the copied base folder. Every line must begin with `OK`:

```powershell
Get-Content C:\work\Sketch2Simulation_FYR_fork\docs\optimization\sprint\setup\run6_base_manifest.sha256 | ForEach-Object { $h, $size, $rel = $_ -split '\s+', 3; $p = Join-Path 'C:\work\Sketch2Simulation_FYR_fork\runs\m1_cs4\d1\20261130T202437Z-d2037d' $rel; if ((Test-Path -LiteralPath $p) -and ((Get-FileHash -Algorithm SHA256 -LiteralPath $p).Hash -eq $h)) { "OK    $rel" } else { "WRONG $rel" } }
```

8. Check the two protected oracle files. The first hash must begin with `E53FC107` and the second with `9D5EE289` (the full values are in `RULES.md`, section 5):

```powershell
Get-FileHash -Algorithm SHA256 C:\work\Sketch2Simulation_FYR_fork\tools\hysys_probes\results\probe11_cs4_oracle.hsc, C:\work\Sketch2Simulation_FYR_fork\tools\hysys_probes\results\probe16_cs4_oracle.hsc | Format-List Hash, Path
```

9. On a machine that runs test cases, check the test inputs against `FREEZE.md` (compare each hash with the tables there; add any further file that `FREEZE.md` lists):

```powershell
Get-FileHash -Algorithm SHA256 'C:\work\test sets\final\Established\ES22\ES22.png', 'C:\work\test sets\final\Established\ES22\setting_ES22.xlsx', 'C:\work\test sets\T2.png' | Format-List Hash, Path
```

10. Check that git can push (nothing is sent by this command):

```powershell
git -C C:\work\Sketch2Simulation_FYR_fork push --dry-run origin sprint/dec7
```

## After the setup

- Open the folder `C:\work\Sketch2Simulation_FYR_fork` in the Claude desktop app and paste the start prompt of the work stream for this machine.
- A session on this machine writes its notes to `logs\notes_<machine letter>` and its run folders as `RULES.md` section 4 says for its stream.
- Before the first HYSYS run that is compared with another machine (for example a paper run), one check evaluation of the cs4 base is run here and compared with machine A. The stream that owns the launcher names the command.

## If a step fails

- Step 3 fails on one package: stop and tell the advising session the package name and the error text. Do not install a different version.
- Step 7 or 8 shows a wrong hash: copy the file again. If it is still wrong, stop; do not start HYSYS on this machine.
- HYSYS does not open while the other copies are open: the licence does not allow it. This machine then does stand-in work only.
