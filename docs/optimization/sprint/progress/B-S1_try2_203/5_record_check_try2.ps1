# PERSON'S SCRIPT, STEP 6 OF C:\work\s2s_start\README.txt: THE RECORD CHECK OF THE WHOLE CASE'S SEARCH OF RECORD (amendment
# 186, 186.3, item 5 (b)), after step 5's launcher has ended; it starts no HYSYS and no model call. Written by B-S1 on 5 Dec
# from its template rec_whole_record_check.tpl.ps1 (181.3, item 11 (c); 185.3, item 6) by exact replacements
# (make_ps_patch.py, pieces p_rc.txt); its places are filled by fill_person.py with the commit that the amendment naming the
# tag gives. Changes against the template: the folder is the parameter -Folder, the top of the detached worktree of the clean
# copy (186.2, item 6); the copy is the parent of the worktree's git common directory: its .venv is the interpreter, and
# --fork-root names it, the repository whose git the check asks about the commits, so the copy fetches first (A-S1's line A
# for a person, part (11); its item 1 reads TAG PENDING until a tag sprint-freeze holds the commit, which does not fail); the
# run folders lie under the worktree's runs\ (186.2, item 7).
# Changed for amendment 193, 193.2, item 1 (B-S1, 6 Dec): before its gate and its fetch the script reads the last launcher
# exit (the one line "launcher exit" in start.txt, or after a resume the one line in resume.txt) and stops unless it is 0.
# Changed for amendment 190, 190.6, item 3 (B-S1, 6 Dec): where resume.out.txt stands (a resume of step 5b), the script demands
# exactly one line "launcher exit" in resume.txt and prints it, and otherwise stops with "the resume has not ended".
# Changed for amendment 185, 185.3, item 6 (B-S1, 5 Dec): the line no longer sets S2S_FIXER_MODEL, and the script stops if the window holds any of the eight model or effort names of 185.3, item 6.
# B-S1, amendment 181, 181.3, item 11 (c), and 176.4, item 2: THE RECORD CHECK OF THE WHOLE CASE'S SEARCH OF RECORD,
# FROM THE MERGE COMMIT 81450c5 (81450c5552cd148f37bfb8d2e71cdc7b955daeab) that amendment 191 names; written by make_rec_set.py from
# rec_whole_record_check.tpl.ps1, which make_rec_tpl.py made from record_check_ced.ps1 with the build and the two
# folders' names alone changed (new_whole_search_rec2_<stamp>, new_cs4_rec_<stamp>). Its output is one of the
# byte copies of 176.4, item 2.
# Usage: powershell -NoProfile -ExecutionPolicy Bypass -File C:\work\s2s_start\5_record_check_try2.ps1 [-Folder C:\work\s2s_run_cs4] -RunName new_whole_search_rec2_<stamp> -Chain new_cs4_rec_<stamp>
# The header of record_check_ced.ps1 follows.
# B-S1's record check after the whole case's step search from build ced449f (amendment 167, 167.3,
# item 1): record_check_c03.ps1 with the build ced449f alone changed; the code folder must stand at
# ced449f with an empty status. The header of record_check_c03.ps1 follows.
# B-S1's record check after the whole case's step search from build c03f414 (amendment 164, 164.3,
# item 2: c03f414 in place of 4d0627b): record_check_4d0.ps1 with the build c03f414 alone changed;
# the code folder must stand at c03f414 with an empty status. The header of record_check_4d0.ps1
# follows.
# B-S1's record check after a step search from build 4d0627b (amendment 156, 156.2, items 3 and 5
# (c)): record_check_b77.ps1 with the build 4d0627b alone changed; the code folder
# C:\work\wt_b_runs must stand at 4d0627b with an empty status. At 4d0627b item 1 also asks the
# plan for crash_drill.given init2 and the command for --try-of-record (4ce7c6a), and reads the
# initial design's record against the rule at a half (42 pair subjects; c59e8dd). The header of
# record_check_b77.ps1 follows.
# B-S1's record check after a step search from build b77c394 (amendment 146, 146.8, machine B,
# item 2; amendment 147, 147.2; amendment 149, 149.2, item 2: b77c394 in place of bb68bf2): record_check_b.ps1 (reviewed for c21c332) with the build b77c394
# alone changed; the code folder C:\work\wt_b_runs must stand at b77c394 with an empty status.
# From b77c394 the line "record" no longer fails on missing rows of FREEZE.md (147.2, item 3), and
# item 6 reads the drill's place by the ledger's origins (146.2, 146.3); every failing line is read
# and reported. The header of record_check_b.ps1 follows.
# B-S1's record check after a step search of amendment 143, 143.2, item 2 (d) and item 3
# (c): A-S1's line of 131.3, item 5 (its note), with machine B's paths: run from the code folder
# C:\work\wt_b_runs at c21c332 (the search's code) with the run's S2S_FIXER_MODEL (no longer set: amendment 185, 185.3, item 6); --chain-run on
# B-S1's chain run whose base the search took. Its output kept in <run>_logs\record_check.out.txt
# and .err.txt (record_check.json is written by the check in the run folder). Known before the
# start and no fault (143.2, item 2 (d); 144.1, item 3): item 6's first line (the crash row not in
# the middle third), the line "record" (no rows of FREEZE.md for version 3), "chain record" and
# "audit" where they failed before. It refuses before the search's start script has written its
# end line, and after a record check of the same folder.
# Usage: powershell -NoProfile -ExecutionPolicy Bypass -File record_check_b.ps1 -RunName <name>
#        -Chain <chain run folder name>
param([Parameter(Mandatory = $true)][string]$RunName, [Parameter(Mandatory = $true)][string]$Chain, [string]$Folder = 'C:\work\s2s_run_cs4')
$ErrorActionPreference = 'Stop'
$build = '81450c5552cd148f37bfb8d2e71cdc7b955daeab'
# 186.3, item 5 (b): the folder is the parameter -Folder (the top of the detached worktree of the clean copy, 186.2, item 6);
# $root is the copy that holds it (the parent of its git common directory)
if (-not (Test-Path -LiteralPath $Folder -PathType Container)) { throw "no folder ${Folder}: step 1 makes it" }
$code = (Resolve-Path -LiteralPath $Folder).Path.TrimEnd('\')
$top = @(git -C $code rev-parse --show-toplevel)
if ($LASTEXITCODE -ne 0 -or $top.Count -ne 1 -or ($top[0] -replace '/', '\') -ine $code) { throw "$code is not the top folder of a git worktree" }
$common = @(git -C $code rev-parse --path-format=absolute --git-common-dir)
if ($LASTEXITCODE -ne 0 -or $common.Count -ne 1) { throw "git cannot name the common directory of $code" }
$root = Split-Path -Parent ((Resolve-Path -LiteralPath $common[0]).Path)
if ($root -ieq $code) { throw "$code is the clean copy itself, not its worktree (186.2, item 6)" }
if ($root -ieq 'C:\work\Sketch2Simulation_FYR_fork') { throw "$code is a worktree of machine B's main checkout, not of the clean copy (186.2, items 5 and 6)" }
$py = "$root\.venv\Scripts\python.exe"
$logs = "$code\runs\${RunName}_logs"
if ($RunName -notmatch '^new_whole_search_rec2_\d{8}T\d{4}Z$') { throw 'run name' }
if ($Chain -notmatch '^new_cs4_rec_\d{8}T\d{4}Z$') { throw 'chain name' }
if (-not (Test-Path -LiteralPath "$code\runs\$RunName")) { throw 'no run folder' }
if (-not (Test-Path -LiteralPath "$code\runs\$Chain\base\handover.json")) { throw 'no chain base' }
$line = Get-Content -Raw -Encoding UTF8 -LiteralPath "$logs\line.json" | ConvertFrom-Json
if ($line.chain -ne "$code\runs\$Chain") { throw 'the chain is not the one the search took' }
$head = (git -C $code rev-parse HEAD)
if ($LASTEXITCODE -ne 0) { throw 'git rev-parse' }
$st = @(git -C $code status --porcelain)
if ($LASTEXITCODE -ne 0) { throw 'git status' }
if ($head -ne $build -or $st.Count -ne 0) { throw 'code folder' }
if (Test-Path -LiteralPath "$logs\record_check.out.txt") { throw 'the record check ran already' }
# amendment 193, 193.2, item 1: before its gate and its fetch the script reads the last launcher exit: the one line
# "launcher exit" in start.txt where no resume.out.txt stands, the one line in resume.txt where it stands; it stops unless
# that exit is 0
$startExit = @([regex]::Matches([string](Get-Content -Raw -Encoding UTF8 -LiteralPath "$logs\start.txt"), '(?m)^launcher exit \S+ at \d\d:\d\d:\d\d UTC\s*$') | ForEach-Object { $_.Value.TrimEnd() })
if ($startExit.Count -ne 1) { throw 'the search has not ended' }
$lastExit = $startExit[0]
# amendment 190, 190.6, item 3: after a resume (resume.out.txt there, which only step 5b's start of the launcher writes),
# resume.txt holds exactly one line "launcher exit"; it is printed, or the script stops
if (Test-Path -LiteralPath "$logs\resume.out.txt") {
    $resumeText = ''
    if (Test-Path -LiteralPath "$logs\resume.txt") { $resumeText = [string](Get-Content -Raw -Encoding UTF8 -LiteralPath "$logs\resume.txt") }
    $resumeExit = @([regex]::Matches($resumeText, '(?m)^launcher exit \S+ at \d\d:\d\d:\d\d UTC\s*$') | ForEach-Object { $_.Value.TrimEnd() })
    if ($resumeExit.Count -ne 1) { throw 'the resume has not ended' }
    Write-Output ('after the resume (190.6, item 3): ' + $resumeExit[0])
    $lastExit = $resumeExit[0]
}
if ($lastExit -notmatch '^launcher exit 0 at ') { throw ('the search did not end with exit 0 (' + $lastExit + '; 193.2, item 1): type nothing; tell B-S1; wait for the advising session''s word') }
Write-Output ('the last launcher exit (193.2, item 1): ' + $lastExit)
if (Get-CimInstance Win32_Process -Filter "Name='python.exe'" -ErrorAction Stop | Where-Object { $_.CommandLine -match 'sketch2sim\.optim\.run_search' }) { throw 'a launcher runs' }
# amendment 185, 185.3, item 6: no starter sets a model variable of the fork or its effort (the defaults of the build's config.py are the table); this script stops if the window holds one of the eight names
$forkModel = @('S2S_DESCRIPTOR_MODEL', 'S2S_EXTRACTOR_MODEL', 'S2S_DESCRIPTION_VALIDATOR_MODEL', 'S2S_BASIS_MODEL', 'S2S_INSTANTIATION_MODEL', 'S2S_CONFIGURATION_MODEL', 'S2S_FIXER_MODEL', 'S2S_LLM_REASONING_EFFORT')
$heldModel = @($forkModel | Where-Object { Test-Path -LiteralPath "Env:$_" })
if ($heldModel.Count -gt 0) { throw ('a model variable of the fork is set in this window (185.3, item 6): ' + ($heldModel -join ', ')) }
# A-S1's line A for a person, part (11): the check asks the copy's git about the commits (the first-parent history of
# origin/sprint/dec7, a remote branch, the tag sprint-freeze), so the copy fetches first
git -C $root fetch -q origin --tags
if ($LASTEXITCODE -ne 0) { throw ("git -C $root fetch -q origin --tags ended with " + $LASTEXITCODE + ': the record check waits') }
Write-Output "git -C $root fetch -q origin --tags: exit 0"
$env:PYTHONPATH = $code; $env:PYTHONDONTWRITEBYTECODE = '1'
$t0 = (Get-Date).ToUniversalTime().ToString('HH:mm:ss')
$p = Start-Process -FilePath $py -ArgumentList @('-B', '-m', 'sketch2sim.optim.record_check', "$code\runs\$RunName", '--fork-root', $root, '--chain-run', "$code\runs\$Chain") -WorkingDirectory $code -NoNewWindow -PassThru -RedirectStandardOutput "$logs\record_check.out.txt" -RedirectStandardError "$logs\record_check.err.txt"
$null = $p.Handle
$p.WaitForExit()
Write-Output ("record check: $t0 to " + (Get-Date).ToUniversalTime().ToString('HH:mm:ss') + " UTC, exit $($p.ExitCode)")
Get-Content -Encoding UTF8 -LiteralPath "$logs\record_check.out.txt" | ForEach-Object { Write-Output "  $_" }
Get-Content -Encoding UTF8 -LiteralPath "$logs\record_check.err.txt" | Select-Object -Last 20 | ForEach-Object { Write-Output "  err: $_" }
