# PERSON'S SCRIPT, STEP 5b OF C:\work\s2s_start\README.txt: THE RESUME OF LINE A AFTER EXIT 9, THE SAME STORED LINE ONCE MORE
# IN THE SAME FOLDER (amendment 188, 188.9, item 3; A-S1's line A for a person, parts (8) and (12)). Haochen starts it by hand,
# ONLY AFTER step 5's launcher ended with exit 9 and ONLY ON THE ADVISING SESSION'S WORD, which -Word names (its amendment and
# item, or its message and hour); B-S1 never starts it (185.4, item 6). It waits for the launcher as step 5 does. Written by
# B-S1 on 5 Dec from 4_lineA_start.tpl.ps1 (step 5's template, whose header follows) by exact replacements (make_ps_patch.py,
# pieces p_resume.txt); its places are filled by fill_person.py with the commit that the amendment naming the tag gives.
# A-S1's four conditions of part (12), each checked before the line; the script stops where one fails:
# (1) the start's ended in run_manifest.json (the second and last invocation, after the dry run's) begins "stop: F1/F2 failed:
#     F1 stopped at the session's restart limit" (run_search.py and pareto_verification.py of the merge's build, c7d1719b), and
#     step 5's start.txt names one launcher exit, 9; for any other end: report, and type nothing;
# (2) no marker (the stored line's --marker gone, and none in the copy's, the worktree's or the main checkout's logs\notes_*),
#     no AspenHysys and no pytest, chain or launcher process (step 5's gate);
# (3) the same code folder at the commit with an empty status, the start's launcher record at the same commit and not dirty;
#     exactly the same stored line (its SHA-256 the one that the dry run's checks.txt and step 5's start.txt name, and every
#     check of step 5 on it again); the same run folder (the line's --run-folder); and the window's environment the stored
#     line's own (set in this script's process, as in step 5), with sketch2sim loaded from the worktree (A-S1's (3)(e));
# (4) the advising session's word, once: -Word names it and resume.txt keeps it; a folder resumed once (resume.out.txt there,
#     which only the launcher's start writes, as search.out.txt for step 5) is refused, so after a second exit 9 nothing more
#     starts here: report. A refused try writes no resume.out.txt and may be made again once its cause is gone; every check
#     comes before the first line of resume.txt, so that a refused try does not read like a resume (190.6, item 3).
# Once (190.6, item 3): a launcher that ends at once uses up the one resume, since Start-Process makes resume.out.txt; if the
#     resume's launcher ends with any exit other than 0, the one resume is used: report. So that the launcher's own gate
#     does not use it up, the script checks before the start the two protected cases at their pins, as steps 1, 2 and 5
#     check them, and the worktree's key file, as steps 2, 4 and 5 check it (193.2, item 5).
# Not in between: a record check after the start (record_check.out.txt there) stops this script; ask first.
# The resume's two streams go to <run>_logs\resume.out.txt and resume.err.txt, its lines to resume.txt, and a refusal to
# refused.txt, marked (resume). What the same line then does (A-S1's part (12)): it adds no search row, the drill does not run
# again, F1 verifies only the points that have no verify row, a lost save's line is kept; 1190 min count again from its start.
# Usage: powershell -NoProfile -NonInteractive -ExecutionPolicy Bypass -File C:\work\s2s_start\6_lineA_resume_try2.ps1 [-Folder C:\work\s2s_run_cs4] -RunName new_whole_search_rec2_<stamp> -Word '<the word of the advising session, copied as given>'
# (-NonInteractive: a missing -Word is an error, not a prompt. The word is copied as the advising session gives it, with no
# apostrophe and no double quote in it; 190.6, item 3.)
# Changed for amendment 189, 189.2 (B-S1, 5 Dec): from step 5's template it takes the window's check of S2S_ names and the fact
# line of OPENAI_API_KEY (item 3), the gate's named faults (item 4), the trap's guard and the header without the sentence on
# the background; its last line names the chain's run folder from the stored line's --base and step 6 after exit 0 alone
# (items 4 and 5).
# Changed for amendment 190, 190.6, item 3 (B-S1, 6 Dec): -NonInteractive in the usage line and the placeholder of -Word
# without an apostrophe; the stored line's model variables, A-S1's (3)(e), the two protected cases at their pins and the key
# file's existence are checked before the first line of resume.txt; the last lines differ by the launcher's exit (exit 0:
# the record check's line, printed after exit 0 alone; exit 9 again: stop, tell B-S1, type neither 5b nor 6, and wait for
# the word; any other exit: the one resume is used, report, type nothing, and leave the marker as it is).
# Changed for amendments 192, 192.3, and 193, 193.2 (B-S1, 6 Dec): from step 5's template it takes the window's git and Python
# names, the key file's names, the account's fact line (192.3) and the checks of the stored line's model variables and of
# the two protected cases before the first line (193.2, item 2); A-S1's (3)(e) stays here, before the first line of
# resume.txt; the texts after an exit 9 again and after any other exit (193.2, items 3 and 5).
# The header of 4_lineA_start.tpl.ps1 follows.
# PERSON'S SCRIPT, STEP 5 OF C:\work\s2s_start\README.txt: THE START OF LINE A, THE WHOLE CASE'S SEARCH OF RECORD (amendment
# 186, 186.3, item 5 (b)). Haochen starts it by hand (185.1, item 6 (c)), after step 4's dry run passed; B-S1 never starts it
# (185.4, item 6). It waits for the launcher (about 8 to 8.5 hours with a healthy F1; 186.2, item 3). Written by B-S1 on 5 Dec
# from its template rec_whole_search_start.tpl.ps1 (181.3, item 11 (c); 185.3, item 6) by exact replacements
# (make_ps_patch.py, pieces p_start.txt); its places are filled by fill_person.py with the commit that the amendment naming the
# tag gives. Changes against the template: the folder is the parameter -Folder, the top of the detached worktree of the clean
# copy (186.2, item 6); the copy is the parent of the worktree's git common directory (its .venv is the stored line's
# interpreter); the run folders lie under the worktree's runs\ (186.2, item 7); the gate looks for markers in the copy, in the
# worktree and in machine B's main checkout. A second start of the same folder stays refused (143.2, item 4): after exit 9
# (A-S1's line A for a person, part (12)) nothing is typed before the advising session's word; on that word alone,
# 6_lineA_resume_try2.ps1 starts the same stored line once more in the same folder (amendment 188, 188.9, item 3).
# Changed for amendment 189, 189.2 (B-S1, 5 Dec): the script stops where the window holds an S2S_ name other than
# S2S_LOOP_CALL_LIMIT and the stored line's two, by names alone, and prints a fact line where the window holds OPENAI_API_KEY
# (item 3); the gate names each check that fails (item 4); the STEP 6 line names the chain's run folder from the stored line's
# --base and the record check after exit 0 alone (items 4 and 5); the sentence on the background is taken out (item 4); the
# trap writes refused.txt only once $logs is named, so that a stop before it shows its own message (B-S1's finding of 5 Dec).
# Changed for amendment 192, 192.3 (B-S1, 6 Dec): before its header line the script reads the worktree's key file as steps 2
# and 4 read it, and stops where the file is missing or a line of it names an S2S_ variable (item 3) or a name of another form
# (item 6); in step 5b this comes before the first line of resume.txt. It stops where the window holds a git or Python name
# that the test helper refuses (FOREIGN_ENV of tools/sprint/start_test.py at the tag) other than PYTHONPATH (item 4); it prints
# which of the model account's names beside the key the window holds and which a line of the key file sets (item 2: a fact,
# no stop); each line that clears a name stands on a line of its own, before a short stop text (item 5).
# Changed for amendment 193, 193.2 (B-S1, 6 Dec): the stored line's model variables and the two protected cases at their pins
# are checked before the first line of start.txt, beside the key file's check (item 2), so that a refused try writes no line
# there; the texts after an exit 9 and after any other exit (items 3 and 5); the refusal of a second start says that step 5
# does not start this folder again (item 5).
# Changed for amendment 190, 190.6, item 3 (B-S1, 6 Dec): the last lines differ by the launcher's exit. Exit 0: tell B-S1 the
# exit, then the record check's line, which is printed after exit 0 alone. Exit 9: stop, tell B-S1, type neither step 5b nor
# step 6, and wait for the advising session's word, which says 5b or 6 (after an exit 9 the record check cannot pass, and its
# output file would block the resume). Any other exit: report it, type nothing, and leave the marker as it is.
# Changed for amendment 185, 185.3, item 6 (B-S1, 5 Dec): the script stops if the window holds any of the eight model or effort names of 185.3, item 6, or if the stored line's environment sets one.
# B-S1, amendment 181, 181.3, item 11 (c): THE START OF THE WHOLE CASE'S SEARCH OF RECORD FROM LINE A, on machine
# B, FROM THE MERGE COMMIT 81450c5 (81450c5552cd148f37bfb8d2e71cdc7b955daeab) that amendment 191 names; written by make_rec_set.py from
# rec_whole_search_start.tpl.ps1, which make_rec_tpl.py made from search_start_ced.ps1 with these changes only:
# the build; the run folder new_whole_search_rec2_<stamp>; and the stored line checked once more before the
# start: its interpreter with -u, the restart pair (42, 30), --deadline-min equal to the build's
# RECORD_DEADLINE_MIN read again now (1190), --try-of-record and --verify-front once each, no --cards;
# and no S2S_LOOP_CALL_LIMIT (181.3, item 11 (d)).
# It starts only after rec_whole_search_dry_81450c5.ps1 passed, on the line of amendment 191, once B-S1's
# reading of beds_off_band stands in the note with no entry past its limit (181.3, item 12).
# Usage: powershell -NoProfile -ExecutionPolicy Bypass -File C:\work\s2s_start\4_lineA_start_try2.ps1 [-Folder C:\work\s2s_run_cs4] -RunName new_whole_search_rec2_<stamp>
# The header of search_start_ced.ps1 follows.
# B-S1's start of the whole case's step search from build ced449f (amendment 167, 167.3, item 1),
# after its dry run (search_dry_ced.ps1): search_start_c03.ps1 with the build ced449f, its first
# line's words, and one more check before the start: the dry run printed the screening cost's fold,
# and no line of it names a priced row that no unit of the manifest names (167.2, items 2 and 3;
# 167.3, item 2). The header of search_start_c03.ps1 follows.
# B-S1's start of the whole case's step search from build c03f414 (amendment 164, 164.3, item 2:
# c03f414 in place of 4d0627b), machine B, Sat 5 Dec, after its dry run (search_dry_c03.ps1):
# search_start_4d0.ps1 with the build c03f414 alone changed (and its first line's words). The
# header of search_start_4d0.ps1 follows.
# B-S1's start of the whole case's step search from build 4d0627b (amendment 156, 156.2, item 3),
# machine B, Sat 5 Dec, after its dry run (search_dry_4d0.ps1): search_start_b77.ps1 with these
# changes only: the build 4d0627b; the run name of the whole case alone; the section's branch for
# --optimizer sobol_factor=10 gone, and in its place the start refuses unless no part of the
# stored line names sobol_factor, the dry run's design line says "by the launcher's initial design
# rule", guard 2's line of the rows before the backbone stands, no line begins "initial design:
# WARNING" (156.2, item 6), and the dry run's launcher record holds initial_design by "rule", not
# stored, with the design line's value, pairs_needed 42 and pairs_floor at least 42 (156.1:
# 42 pair subjects at a half). The header of search_start_b77.ps1 follows.
# B-S1's start of a step search from build b77c394 (amendment 146, 146.8, machine B, item 2;
# amendment 147, 147.2, items 1 and 2; 149.2, item 2: b77c394 in place of bb68bf2), machine B, Sat 5 Dec, after its dry run
# (search_dry_b77.ps1). As search_start_b.ps1 (reviewed for c21c332, its points fixed once), with
# these changes only: the build b77c394; the drill is the word init2 in the stored line and in
# the dry run's line (147.2, item 2), and the dry run's plan must read N = M + 1 = 2 + r x (d + 1)
# with the crash row N + 1; the dry run's launcher record must agree (code not dirty,
# crash_drill.given init2, crash_drill.after_rows N, 1 + morris_rows M, the workbook's SHA-256,
# sheet_limits.sha256 the note's reactions_sha256 or both empty). 144.1's rules for a number do
# not apply. It takes exactly the stored line, with no --dry-run, and refuses unless: the gate
# holds; the folder was never started (no search.out.txt; run_manifest.json holds the dry run's
# invocation alone: no second start or resume); the code folder is at b77c394 with an empty
# status; the stored line's SHA-256 is the one its checks.txt names; the dry run ended with exit
# 0 and "dry run: every check passed"; A1's record reads source llm.
# The launcher runs in this script's own process (the line's environment set here only) and its
# two streams go to <run>_logs\search.out.txt and search.err.txt. A tree kill of its shell would
# end the launcher without its gate's close, so the window waits (amendment 189, 189.2, item 4,
# took out the sentence that sent this script to the background). A refusal is written to
# <run>_logs\refused.txt.
# Amendment 152, 152.2, item 1: for the section's search (which sec in the stored line) the start
# also refuses unless the stored line carries --optimizer sobol_factor=10, the dry run's design
# line reads sobol_factor 10 as given, and the dry run's launcher record holds initial_design
# value 10 by "--optimizer sobol_factor". The whole case's line stays as ordered (152.2, item 2).
# Usage: powershell -NoProfile -ExecutionPolicy Bypass -File search_start_ced.ps1 -RunName <name>
param([Parameter(Mandatory = $true)][string]$RunName, [Parameter(Mandatory = $true)][string]$Word, [string]$Folder = 'C:\work\s2s_run_cs4')
$ErrorActionPreference = 'Stop'
# amendment 189, 189.2, item 3 (names only, never a value): the window holds no S2S_ name but S2S_LOOP_CALL_LIMIT, which this
# script goes on removing from its own process, and the two that the stored line sets (S2S_OPTIM_LIVE_LLM, S2S_LLM_TIMEOUT);
# the stop names each name found and the line that clears it in the window
$s2sHeld = @(Get-ChildItem Env: | Where-Object { $_.Name -like 'S2S_*' -and @('S2S_LOOP_CALL_LIMIT', 'S2S_OPTIM_LIVE_LLM', 'S2S_LLM_TIMEOUT') -notcontains $_.Name } | ForEach-Object { $_.Name } | Sort-Object)
# amendment 192, 192.3, item 4: nor a git or Python name that the test helper refuses (FOREIGN_ENV of tools/sprint/start_test.py
# at the tag), without PYTHONPATH, which this script sets itself; names only, never a value
$foreignEnv = @('GIT_DIR', 'GIT_WORK_TREE', 'GIT_INDEX_FILE', 'GIT_COMMON_DIR', 'GIT_OBJECT_DIRECTORY', 'GIT_ALTERNATE_OBJECT_DIRECTORIES', 'GIT_CEILING_DIRECTORIES', 'GIT_CONFIG_PARAMETERS', 'GIT_CONFIG_COUNT', 'PYTHONHOME', 'PYTHONINSPECT', 'PYTHONSAFEPATH', 'PYTHONWARNINGS', 'PYTHONOPTIMIZE', 'PYTHONNOUSERSITE', 'PYTHONUSERBASE')
$foreignHeld = @(Get-ChildItem Env: | Where-Object { $foreignEnv -contains $_.Name } | ForEach-Object { $_.Name } | Sort-Object)
$toClear = @($s2sHeld) + @($foreignHeld)
# amendment 192, 192.3, item 5: each line that clears a name stands on a line of its own, before a short stop text
if ($toClear.Count -gt 0) {
    foreach ($tc in $toClear) { Write-Output ('Remove-Item Env:' + $tc) }
    throw 'the window holds the names that the lines above clear (189.2, item 3; 192.3, item 4): tell B-S1 the whole message'
}
Remove-Item Env:S2S_LOOP_CALL_LIMIT -ErrorAction SilentlyContinue
if (Test-Path Env:S2S_LOOP_CALL_LIMIT) { throw 'the pool variable stands (181.3, item 11 (d))' }
# amendment 185, 185.3, item 6: no starter sets a model variable of the fork or its effort (the defaults of the build's config.py are the table); this script stops if the window holds one of the eight names
$forkModel = @('S2S_DESCRIPTOR_MODEL', 'S2S_EXTRACTOR_MODEL', 'S2S_DESCRIPTION_VALIDATOR_MODEL', 'S2S_BASIS_MODEL', 'S2S_INSTANTIATION_MODEL', 'S2S_CONFIGURATION_MODEL', 'S2S_FIXER_MODEL', 'S2S_LLM_REASONING_EFFORT')
$heldModel = @($forkModel | Where-Object { Test-Path -LiteralPath "Env:$_" })
if ($heldModel.Count -gt 0) { throw ('a model variable of the fork is set in this window (185.3, item 6): ' + ($heldModel -join ', ')) }
$build = '81450c5552cd148f37bfb8d2e71cdc7b955daeab'
# 186.3, item 5 (b): the folder is the parameter -Folder (the top of the detached worktree of the clean copy, 186.2, item 6);
# $root is the copy that holds it (the parent of its git common directory); $main is machine B's main checkout
if (-not (Test-Path -LiteralPath $Folder -PathType Container)) { throw "no folder ${Folder}: step 1 makes it" }
$code = (Resolve-Path -LiteralPath $Folder).Path.TrimEnd('\')
$top = @(git -C $code rev-parse --show-toplevel)
if ($LASTEXITCODE -ne 0 -or $top.Count -ne 1 -or ($top[0] -replace '/', '\') -ine $code) { throw "$code is not the top folder of a git worktree" }
$common = @(git -C $code rev-parse --path-format=absolute --git-common-dir)
if ($LASTEXITCODE -ne 0 -or $common.Count -ne 1) { throw "git cannot name the common directory of $code" }
$root = Split-Path -Parent ((Resolve-Path -LiteralPath $common[0]).Path)
$main = 'C:\work\Sketch2Simulation_FYR_fork'
if ($root -ieq $code) { throw "$code is the clean copy itself, not its worktree (186.2, item 6)" }
if ($root -ieq $main) { throw "$code is a worktree of machine B's main checkout, not of the clean copy (186.2, items 5 and 6)" }
$run = "$code\runs\$RunName"
$logs = "$code\runs\${RunName}_logs"
# B-S1 (amendment 189): the trap writes refused.txt only once $logs is named, so that a stop before it shows its own message
trap { if ($logs -and (Test-Path -LiteralPath $logs)) { Add-Content -LiteralPath "$logs\refused.txt" -Value "REFUSED (resume): $_" -Encoding UTF8 }; break }
if ($RunName -notmatch '^new_whole_search_rec2_\d{8}T\d{4}Z$') { throw 'run name' }
function Say([string]$t) { Write-Output $t; Add-Content -LiteralPath "$logs\resume.txt" -Value $t -Encoding UTF8 }
function Sha([string]$p) { (Get-FileHash -Algorithm SHA256 -LiteralPath $p).Hash.ToLower() }
function Read-Dry([string]$l) { (Get-Content -Raw -Encoding UTF8 -LiteralPath "$l\dryrun.txt") + "`n" + (Get-Content -Raw -Encoding UTF8 -LiteralPath "$l\dryrun.err.txt") }

# amendment 189, 189.2, item 4: the gate names each of its checks that fails: a marker with its path, AspenHysys, or a pytest,
# chain or launcher process (its kind and process id alone; no command line is printed)
function Get-GateFaults {
    $gf = @()
    foreach ($gm in @(Get-ChildItem -Path "$root\logs\notes_*\HYSYS_IN_USE_*.md", "$code\logs\notes_*\HYSYS_IN_USE_*.md", "$main\logs\notes_*\HYSYS_IN_USE_*.md" -ErrorAction SilentlyContinue)) { $gf += ('a marker: ' + $gm.FullName) }
    foreach ($gh in @(Get-Process AspenHysys -ErrorAction SilentlyContinue)) { $gf += ('AspenHysys.exe, process id ' + $gh.Id) }
    foreach ($gq in @(Get-CimInstance Win32_Process -Filter "Name='python.exe'" -ErrorAction Stop | Where-Object { $_.CommandLine -match 'pytest|run_case|sketch2sim\.optim' })) {
        if ($gq.CommandLine -match 'pytest') { $gk = 'a pytest' } elseif ($gq.CommandLine -match 'run_case') { $gk = 'a chain' } else { $gk = 'a launcher' }
        $gf += ($gk + ' process: python.exe, process id ' + $gq.ProcessId)
    }
    return $gf
}
$gateFaults = @(Get-GateFaults)
if ($gateFaults.Count -gt 0) { throw ('gate: ' + ($gateFaults -join '; ')) }
# 188.9, item 3; A-S1's part (12), condition 4: the advising session's word, named, and once
if ($Word.Trim().Length -lt 3 -or $Word -match '[\r\n]') { throw '-Word must name the advising session''s word for this resume (its amendment and item, or its message and hour)' }
if (Test-Path -LiteralPath "$logs\resume.out.txt") { throw 'this folder was resumed once: after a second exit 9 nothing more starts here; report (A-S1''s part (12))' }
if (-not (Test-Path -LiteralPath "$logs\line.json")) { throw 'no stored line' }
if (-not (Test-Path -LiteralPath "$logs\search.out.txt")) { throw 'this folder was never started: step 5 starts it, not this script' }
if (Test-Path -LiteralPath "$logs\record_check.out.txt") { throw 'the record check ran after the start: ask the advising session before a resume' }
$started = Get-Content -Raw -Encoding UTF8 -LiteralPath "$logs\start.txt"
$exits = @([regex]::Matches($started, '(?m)^launcher exit (\S+) at \d\d:\d\d:\d\d UTC\s*$') | ForEach-Object { $_.Groups[1].Value })
if ($exits.Count -ne 1 -or $exits[0] -cne '9') { throw ("step 5's start.txt names the launcher exits '" + ($exits -join ', ') + "', not one exit 9") }
# A-S1's part (12), condition 1: the start's ended names F1's stop at the session's restart limit (c7d1719b)
$inv = @((Get-Content -Raw -Encoding UTF8 -LiteralPath "$run\run_manifest.json" | ConvertFrom-Json).invocations)
if ($inv.Count -ne 2 -or $inv[0].launcher.dry_run -ne $true -or $inv[1].launcher.dry_run -ne $false) { throw "run_manifest.json holds $($inv.Count) invocations, not the dry run and step 5's one start" }
$ended = [string]$inv[1].ended
if (-not $ended.StartsWith('stop: F1/F2 failed: F1 stopped at the session''s restart limit', [System.StringComparison]::Ordinal)) { throw "the start's ended does not name F1's stop at the session's restart limit (A-S1's part (12)): report, and type nothing; ended: $ended" }
# A-S1's part (12), condition 3: the start ran at the commit, not dirty
if ([string]$inv[1].launcher.code_commit -cne $build -or $inv[1].launcher.code_dirty -ne $false) { throw "the start ran at $($inv[1].launcher.code_commit), dirty $($inv[1].launcher.code_dirty), not at $build" }
$head = (git -C $code rev-parse HEAD)
if ($LASTEXITCODE -ne 0) { throw 'git rev-parse' }
$st = @(git -C $code status --porcelain)
if ($LASTEXITCODE -ne 0) { throw 'git status' }
if ($head -ne $build -or $st.Count -ne 0) { throw "code folder: $head, status lines $($st.Count)" }
$checks = Get-Content -Raw -Encoding UTF8 -LiteralPath "$logs\checks.txt"
$lineSha = Sha "$logs\line.json"
if ($checks -notmatch [regex]::Escape("line.json, sha256 $lineSha")) { throw 'the stored line differs from the one its checks name' }
if ($started -notmatch [regex]::Escape("the stored line $lineSha")) { throw 'the stored line differs from the one that step 5 started (its start.txt)' }
if ($checks -notmatch 'dry run: \d\d:\d\d:\d\d to \d\d:\d\d:\d\d UTC, exit 0') { throw 'the dry run did not end with exit 0' }
$dry = Read-Dry $logs
if ($dry -notmatch 'dry run: every check passed') { throw 'the dry run did not pass its checks' }
$fl = @([regex]::Matches($dry, '(?m)^the screening cost (folds the manifest''s units|table''s rows ).*$') | ForEach-Object { $_.Value.TrimEnd() })
if ($fl.Count -eq 0) { throw 'the dry run printed no line of the screening cost''s fold (167.2, item 2)' }
if (@($fl | Where-Object { $_ -match '^the screening cost table''s rows ' -and $_ -match '\(priced\)' }).Count -ne 0) { throw 'a line of the dry run names a priced row that no unit of the manifest names (167.2, item 3)' }
$o = Get-Content -Raw -Encoding UTF8 -LiteralPath "$run\agents\a1_outcome.json" | ConvertFrom-Json
if ($o.source -cne 'llm') { throw "A1: $($o.source)" }
$line = Get-Content -Raw -Encoding UTF8 -LiteralPath "$logs\line.json" | ConvertFrom-Json
$argv = @($line.argv)
foreach ($x in $argv) { if ([string]$x -match '\s') { throw "a part of the line holds a space: $x" } }
if (@($argv | Where-Object { $_ -eq '--dry-run' }).Count -ne 0) { throw 'the stored line holds --dry-run' }
# 181.3, item 11 (c): the stored line's interpreter, line A's restart pair (181.2, item 6), its --deadline-min
# equal to the build's RECORD_DEADLINE_MIN read again now (179.8, item 8), --try-of-record and --verify-front
# once each, and no --cards
$pyRec = "$root\.venv\Scripts\python.exe"
if ([string]$line.exe -cne $pyRec -or [string]$argv[0] -cne '-u') { throw 'the stored line''s interpreter' }
function Get-OptValue([string]$o) {
    $n = @($argv | Where-Object { [string]$_ -ceq $o }).Count
    if ($n -ne 1) { throw "the stored line holds $o $n times, not once" }
    return [string]$argv[[array]::IndexOf($argv, $o) + 1]
}
if ((Get-OptValue '--restart-limit') -cne '42' -or (Get-OptValue '--restart-wait-step-s') -cne '30') { throw 'the stored line does not carry the restart pair (42, 30) of 181.2, item 6' }
foreach ($flag in @('--try-of-record', '--verify-front')) { if (@($argv | Where-Object { [string]$_ -ceq $flag }).Count -ne 1) { throw "the stored line does not carry $flag once" } }
if (@($argv | Where-Object { [string]$_ -like '--cards*' }).Count -ne 0) { throw 'the stored line carries --cards; line A has none' }
# A-S1's part (12), conditions 2 and 3: the same run folder, and the stored line's marker gone
if ((Get-OptValue '--run-folder') -cne $run) { throw "the stored line's --run-folder $(Get-OptValue '--run-folder') is not $run" }
$mk = Get-OptValue '--marker'
if (Test-Path -LiteralPath $mk) { throw "the run's marker $mk stands: report (A-S1's part (12): the marker gone)" }
# amendment 189, 189.2, item 4: the STEP 6 line names the chain's run folder itself, the folder that holds the stored line's --base
$chainRun = Split-Path -Parent (Get-OptValue '--base')
$chainName = Split-Path -Leaf $chainRun
Push-Location $code
try {
    $env:PYTHONPATH = $code; $env:PYTHONDONTWRITEBYTECODE = '1'
    $dlNow = (& $pyRec -B -c "from sketch2sim.optim import record_check as r; print(float(r.RECORD_DEADLINE_MIN))")
} finally {
    Pop-Location
}
$dlLine = Get-OptValue '--deadline-min'
if ($dlNow -cne '1190.0' -or ($dlLine + '.0') -cne $dlNow) { throw "the stored line's --deadline-min $dlLine against the build's RECORD_DEADLINE_MIN $dlNow" }
$recLine = "181.3, item 11 (c): the stored line carries the restart pair (42, 30), --deadline-min $dlLine = the build's RECORD_DEADLINE_MIN read now ($dlNow), --try-of-record and --verify-front once each, no --cards"
$i = [array]::IndexOf($argv, '--crash-drill-after')
if ($i -lt 0 -or [string]$argv[$i + 1] -cne 'init2' -or [string]$line.drill -cne 'init2' -or $line.first_run) { throw 'the stored line does not carry --crash-drill-after init2' }
$pm = [regex]::Match($dry, '(?m)^crash drill: after search row (\d+) of a budget of (\d+) \(init2: 2 \+ (\d+) x \((\d+) \+ 1\)\); the base row is row 1 and the Morris rows end at row (\d+); the drill''s crash falls on row (\d+)\s*$')
if (-not $pm.Success) { throw 'no plan line of init2 in the dry run' }
$k = [int]$pm.Groups[1].Value
$mEnd = [int]$pm.Groups[5].Value
if ($k -ne $mEnd + 1 -or [int]$pm.Groups[6].Value -ne $k + 1 -or $k -ne 2 + [int]$pm.Groups[3].Value * ([int]$pm.Groups[4].Value + 1)) { throw "the dry run's plan: N $k, M $mEnd" }
$rule = "147.2, item 2: --crash-drill-after init2, worked out as N = $k = M + 1 (M = $mEnd)"
if ([string]$line.which -cne 'whole') { throw 'the stored line is not the whole case''s' }
if (@($argv | Where-Object { [string]$_ -match 'sobol_factor' }).Count -ne 0) { throw 'a part of the stored line names sobol_factor (156.2, item 3)' }
$dm = [regex]::Matches($dry, '(?m)^initial design: sobol_factor (\d+) for (\d+) searched variables, by the launcher''s initial design rule \(the workbook gives (\d+)\)\s*$')
if ($dm.Count -ne 1) { throw "the dry run does not show one design line by the launcher's rule (156.2, item 3): $($dm.Count)" }
if (-not [regex]::IsMatch($dry, '(?m)^initial design: \d+( to \d+)? rows before the backbone of the budget of \d+ ')) { throw 'the dry run lacks guard 2''s line (156.2, item 5 (a))' }
if ([regex]::IsMatch($dry, '(?m)^initial design: WARNING')) { throw 'the dry run warns on the initial design: not started (156.2, item 6)' }
$dv = [int]$dm[0].Groups[1].Value
$id = $inv[0].launcher.initial_design
if ($null -eq $id -or [string]$id.by -cne 'rule' -or $id.stored -ne $false -or [int]$id.value -ne $dv -or [int]$id.searched -ne [int]$dm[0].Groups[2].Value -or [int]$id.pairs_needed -ne 42 -or [int]$id.pairs_floor -lt 42) { throw 'the dry run launcher record does not hold the rule''s design as its line gives it (156.2, item 3; 156.1)' }
$design = "156.2, item 3: sobol_factor $dv by the launcher's initial design rule for $($dm[0].Groups[2].Value) searched variables (the workbook gives $($dm[0].Groups[3].Value)), pair subjects $($id.pairs_floor) of $($id.pairs_needed); guard 2's line and no warning; the line names no sobol_factor (the dry run's lines and launcher record)"
$L = $inv[0].launcher
$hn = (Get-Content -Raw -Encoding UTF8 -LiteralPath "$($line.chain)\base\handover.json" | ConvertFrom-Json).chain.user_sheet
if ($L.code_dirty -ne $false -or [string]$L.crash_drill.given -cne 'init2' -or [int]$L.crash_drill.after_rows -ne $k -or 1 + [int]$L.crash_drill.morris_rows -ne $mEnd -or $L.workbook_sha256 -ne $hn.workbook_sha256 -or [string]$L.sheet_limits.sha256 -ne [string]$hn.reactions_sha256) { throw 'the dry run record against the line and the note' }
# amendment 192, 192.3, items 3 and 6: the worktree's key file, read as steps 2 and 4 read it, before the launcher starts (in
# step 5b before the first line of resume.txt): a line that names an S2S_ variable or a name of another form stops the step
# amendment 189, 189.2, item 3: the S2S_ names that lines of the key file set, read as the build's config.py reads them (a line
# that is empty, a comment or holds no = sets nothing; export before the name is dropped); of each line only the text before
# its first = is read, never a value; a file that cannot be read stops with the error's type alone
# amendment 192, 192.3, items 1, 2, 3 and 6: the function gives every name that a line of the key file sets, by the same
# rules; a name that holds a character other than a letter, a digit or _ is given as (a name of another form), never as itself
function Get-KeyFileNames([string]$p) {
    try {
        $kt = [System.IO.File]::ReadAllText($p)
    } catch {
        $ke = $_.Exception
        if ($null -ne $ke.InnerException) { $ke = $ke.InnerException }
        throw ('the key file cannot be read: ' + $ke.GetType().FullName)
    }
    $kf = @()
    foreach ($kl in [regex]::Split($kt, '\r\n|[\n\r\x0b\x0c\x1c\x1d\x1e\x85\u2028\u2029]')) {
        $kx = $kl.Trim()
        if ($kx.Length -eq 0 -or $kx.StartsWith('#') -or $kx.IndexOf('=') -lt 0) { continue }
        if ($kx.ToLower().StartsWith('export ')) { $kx = $kx.Substring(7).Trim() }
        $kn = $kx.Substring(0, $kx.IndexOf('=')).Trim()
        if ($kn.Length -eq 0) { continue }
        if ($kn -match '^[A-Za-z0-9_]+$') { $kf += $kn } else { $kf += '(a name of another form)' }
    }
    return $kf
}
if (-not (Test-Path -LiteralPath "$code\.env")) { throw "code folder: no key file .env in $code (step 1's last line: Haochen copies it by hand; 192.3, item 3)" }
$keyNames = @(Get-KeyFileNames "$code\.env")
if ($keyNames -contains '(a name of another form)') { throw "a line of the key file $code\.env sets (a name of another form) (192.3, item 6): the key file is Haochen's hand's alone; tell B-S1" }
$s2sKey = @($keyNames | Where-Object { $_ -like 'S2S_*' })
if ($s2sKey.Count -gt 0) { throw ("a line of the key file $code\.env names " + ($s2sKey -join ', ') + ' (189.2, item 3; 192.3, item 3: such a line would reach line A with no trace; a key file holds the key''s line and the account''s lines alone, 189.4, item 3): the key file is Haochen''s hand''s alone') }
# amendment 192, 192.3, item 2: the model account's names beside the key (ACCOUNT_SETTINGS of tools/sprint/start_test.py at the
# tag), one fact line on the screen and in the step's own record where it keeps one; names only, never a value; no stop: an
# account may need them
$acctNames = @('OPENAI_BASE_URL', 'OPENAI_ORG_ID', 'OPENAI_PROJECT_ID')
$acctWindow = @($acctNames | Where-Object { Test-Path -LiteralPath "Env:$_" })
$acctFile = @($acctNames | Where-Object { $keyNames -contains $_ })
$acctFact = 'fact (192.3, item 2): of the model account''s names beside the key, this window holds ' + $(if ($acctWindow.Count -gt 0) { $acctWindow -join ', ' } else { 'none' }) + ', and a line of the key file sets ' + $(if ($acctFile.Count -gt 0) { $acctFile -join ', ' } else { 'none' }) + ' (names only; no stop)'
# amendment 193, 193.2, item 2: these checks come before the first line of start.txt, beside the key file's check above, so
# that a refused try writes no line there and the launcher's own gate does not use up the folder's one start: the stored
# line's model variables (185.3, item 6) and the two protected cases at their pins, as steps 1 and 2 check them (in step 5b
# they come before the first line of resume.txt; 190.6, item 3)
$storedModel = @($line.env.PSObject.Properties | Where-Object { $forkModel -contains $_.Name } | ForEach-Object { $_.Name })
if ($storedModel.Count -gt 0) { throw ('the stored line sets a model variable of the fork (185.3, item 6): ' + ($storedModel -join ', ')) }
$pinned = [ordered]@{ 'probe11_cs4_oracle.hsc' = 'e53fc107678c3ff87753acf06b2b65ff5dd0d1a6f9244fba43337fb9245b2b60'; 'probe16_cs4_oracle.hsc' = '9d5ee289261abe28edbc5327f8cddb3e477fe4bc6bd982b27445c8744636d048' }
foreach ($pn in $pinned.Keys) {
    $pc = @(Get-ChildItem -Path "$root\tools\*\results\$pn" -File -ErrorAction SilentlyContinue)
    if ($pc.Count -ne 1) { throw "the protected case $pn is found $($pc.Count) times under $root\tools\*\results, not once (186.2, item 5 (c); 193.2, item 2)" }
    $ph = (Get-FileHash -Algorithm SHA256 -LiteralPath $pc[0].FullName).Hash.ToLower()
    if ($ph -cne $pinned[$pn]) { throw "the protected case $($pc[0].FullName) has SHA-256 $ph, not $($pinned[$pn]) (193.2, item 2)" }
}
# amendment 190, 190.6, item 3: every check comes before the first line of resume.txt, so that a refused try does not read
# like a resume: A-S1's (3)(e) here; above, the key file (192.3, item 3), and the stored line's model variables and the two
# protected cases at their pins from step 5's template (193.2, item 2), so that the launcher's own gate does not use up the
# one resume
Push-Location $code
try {
    foreach ($p in $line.env.PSObject.Properties) { Set-Item -Path "Env:$($p.Name)" -Value ([string]$p.Value) }
    # A-S1's (3)(e): in the stored line's environment, sketch2sim loads from the worktree
    $exe = [string]$line.exe
    $loaded = @(& $exe -B -c "import sketch2sim; print(sketch2sim.__file__)")
    if ($LASTEXITCODE -ne 0 -or $loaded.Count -ne 1 -or -not ([string]$loaded[0]).StartsWith("$code\sketch2sim\", [System.StringComparison]::OrdinalIgnoreCase)) { throw "in the stored line's environment sketch2sim loads from '$loaded', not from $code\sketch2sim" }
} finally {
    Pop-Location
}
Say ("== B-S1 188.9, item 3: THE RESUME after exit 9 of the whole case's search of record $RunName, the same stored line in the same folder, from the merge commit 81450c5 (amendment 191), on the advising session's word: $Word; the start's ended names F1's stop at the session's restart limit; " + (Get-Date).ToUniversalTime().ToString('yyyy-MM-dd HH:mm:ss') + " UTC; build $head, status empty; the stored line $lineSha; the dry run exit 0, A1 from the model; $rule; drill after row $k (the crash row $($k + 1)); the dry run's launcher record agrees")
Say $design
Say $recLine
if (Test-Path Env:OPENAI_API_KEY) { Say 'fact (189.2, item 3): the window holds OPENAI_API_KEY: it is set, and it wins over the key file (sketch2sim/config.py: a variable that is set wins over a line of the key file); no stop' }
Say $acctFact
Say "A-S1's (3)(e): in the stored line's environment sketch2sim loads from $($loaded[0])"
Say "190.6, item 3, checked before the first line: the stored line sets no model variable of the fork; both protected cases found once under $root\tools\*\results at their pinned SHA-256; a file .env in $code (its existence only)"
Push-Location $code
try {
    foreach ($p in $line.env.PSObject.Properties) { Set-Item -Path "Env:$($p.Name)" -Value ([string]$p.Value) }
    $proc = Start-Process -FilePath $line.exe -ArgumentList $argv -WorkingDirectory $code -NoNewWindow -PassThru -RedirectStandardOutput "$logs\resume.out.txt" -RedirectStandardError "$logs\resume.err.txt"
    $null = $proc.Handle
    Say ("launcher started at " + (Get-Date).ToUniversalTime().ToString('HH:mm:ss') + " UTC, process id $($proc.Id)")
    $proc.WaitForExit()
    $x = $proc.ExitCode
    Say ("launcher exit $x at " + (Get-Date).ToUniversalTime().ToString('HH:mm:ss') + " UTC")
} finally {
    Pop-Location
}
Get-Content -Encoding UTF8 -LiteralPath "$logs\resume.out.txt", "$logs\resume.err.txt" | Select-Object -Last 12 | ForEach-Object { Say "  $_" }
Say ("markers after: " + @(Get-ChildItem -Path "$root\logs\notes_*\HYSYS_IN_USE_*.md", "$code\logs\notes_*\HYSYS_IN_USE_*.md", "$main\logs\notes_*\HYSYS_IN_USE_*.md" -ErrorAction SilentlyContinue).Count + ' (the copy, the worktree, the main checkout)')
Get-Process AspenHysys -ErrorAction SilentlyContinue | ForEach-Object { Say ("AspenHysys.exe stands: id " + $_.Id) }
$st2 = @(git -C $code status --porcelain)
Say "git status --porcelain of $code`: $($st2.Count) lines (git exit $LASTEXITCODE); HEAD $(git -C $code rev-parse HEAD)"
# amendment 190, 190.6, item 3: the last lines by the resume's launcher exit; the record check's line is printed after exit 0
# alone; after any other exit the one resume is used
if ($x -eq 0) {
    Say "EXIT 0 AFTER THE RESUME: tell B-S1 the exit. Then STEP 6, the record check: powershell -NoProfile -ExecutionPolicy Bypass -File C:\work\s2s_start\5_record_check_try2.ps1 -RunName $RunName -Chain $chainName -Folder $code (the chain's run folder $chainRun, from the stored line's --base; 189.2, items 4 and 5; script 5 prints this resume's line of the launcher's exit, 190.6, item 3)."
} elseif ($x -eq 9) {
    Say "EXIT 9 AGAIN: STOP HERE. Tell B-S1 the exit. Type nothing. The one resume is used: step 5b refuses a second resume (A-S1's part (12)). Wait for the advising session's word. It tells you what to type next (190.6, items 3 and 4; 193.2, item 3)."
} else {
    Say "EXIT ${x} AFTER THE RESUME: STOP HERE. The one resume is used (190.6, item 3). Tell B-S1 the exit. Type nothing. Leave the marker and any HYSYS as they are: Haochen clears them only on the advising session's word (193.2, item 5). Wait for that word. It tells you what to type next."
}
