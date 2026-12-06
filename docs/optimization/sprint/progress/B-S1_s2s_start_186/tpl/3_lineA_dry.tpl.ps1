# PERSON'S SCRIPT, STEP 4 OF C:\work\s2s_start\README.txt: LINE A'S DRY RUN, THE WHOLE CASE'S SEARCH OF RECORD (amendment 186,
# 186.3, item 5 (b)). Haochen starts it by hand (185.1, item 6 (c)), only after B-S1's GO on the chain (186.3, item 5 (c)); B-S1
# never starts it (185.4, item 6). Written by B-S1 on 5 Dec from its template rec_whole_search_dry.tpl.ps1 (181.3, item 11 (c);
# 185.3, item 6) by exact replacements (make_ps_patch.py, pieces p_dry.txt); its places are filled by fill_person.py with the
# commit that the amendment naming the tag gives. Changes against the template: the folder is the parameter -Folder, the top of
# the detached worktree of the clean copy (step 1; 186.2, item 6); the copy is the parent of the worktree's git common
# directory: its .venv is the interpreter, --fork-root names it (its protected cases and the drawing that the base names), and
# its logs\notes_B holds the run's marker, as FORK's (A-S1's line A for a person, part (11)); the run folders lie under the
# worktree's runs\ (186.2, item 7); the gate looks for markers in the copy, in the worktree and in machine B's main checkout;
# -RunName may be left out (a new stamp). The dry run starts no search; it stores the line once for step 5 and prints step 5.
# Changed for amendment 192, 192.3 (B-S1, 6 Dec): the script stops where neither the window nor a line of the key file names
# OPENAI_API_KEY (item 1), where the window holds a git or Python name that the test helper refuses (FOREIGN_ENV of
# tools/sprint/start_test.py at the tag) other than PYTHONPATH, which the script sets itself (item 4), and where a line of the
# key file sets a name of another form (item 6); it prints which of the model account's names beside the key the window holds
# and which a line of the key file sets (item 2: a fact, no stop); each line that clears a name stands on a line of its own,
# before a short stop text (item 5).
# Changed by B-S1 on 6 Dec after step 4 stopped at 02:05 UTC in check 4 (Windows PowerShell's InvokeMethodOnNull): the search
# for the reactions sheet among the chain's recorded inputs hashes files alone (Test-Path -PathType Leaf); a recorded input
# that is a folder inside the code folder (the chain's fork_from) gave Get-FileHash no file, so Sha called a method on null.
# Changed for amendment 189, 189.2 (B-S1, 5 Dec): the script stops where the window holds an S2S_ name other than
# S2S_LOOP_CALL_LIMIT and the stored line's two, or a line of the key file names an S2S_ variable, by names alone (item 3), and
# prints a fact line where the window holds OPENAI_API_KEY; the gate names each check that fails (item 4); the trap writes
# refused.txt only once $logs is named, so that a stop before it shows its own message (B-S1's finding of 5 Dec).
# Changed for amendment 185, 185.3, item 6 (B-S1, 5 Dec): S2S_FIXER_MODEL is taken out of the line's environment, so the defaults of the build's config.py are the table, and the script stops if the window holds any of the eight model or effort names of 185.3, item 6.
# B-S1, amendment 181, 181.3, item 11 (c): THE DRY RUN OF THE WHOLE CASE'S SEARCH OF RECORD FROM LINE A, on machine
# B, FROM THE MERGE COMMIT @@C7@@ (@@BUILD@@) that amendment @@AMEND@@ names, on the base of the whole case's chain
# run of record from the same commit (rec_whole_chain_@@C7@@.ps1); written by make_rec_set.py from
# rec_whole_search_dry.tpl.ps1, which make_rec_tpl.py made from search_dry_ced.ps1 (the dry run of the whole
# case's step search from ced449f, 5 Dec, exit 0) with these changes only: the build and the chain's build both
# the merge commit; the run folder new_whole_search_rec_<stamp> and the chain new_cs4_rec_<stamp>; check 3 and
# the line's --deadline-min the build's RECORD_DEADLINE_MIN (@@DEADLINE@@, read by make_rec_set.py from the
# build's own record_check.py and read again from the code folder here; 179.8, item 8); the line's
# --restart-limit 42 for 12 (181.2, item 6); in check 4 the chain run of record's command record (this commit,
# an empty git_status; 176.4, item 1), its cards basis,reviewer and its reviewer's exit 0 with a card file
# (181.2, item 1), as the rehearsal's dry script from c2b8d98 checked them; the reading of beds_off_band by
# beds_read.py with the build's own BED-SIZE-TOL-K, every entry written, the search refused if one lies past its
# limit (181.2, item 17; 137.4, item 2); and the line compared part by part with line A as 181.3, item 11 (c)
# gives it; and no S2S_LOOP_CALL_LIMIT (181.3, item 11 (d)). Nothing else changes.
# (the template's usage stood here; this script's usage:)
# Usage: powershell -NoProfile -ExecutionPolicy Bypass -File C:\work\s2s_start\3_lineA_dry.ps1 -Which whole -Chain new_cs4_rec_<stamp> [-RunName new_whole_search_rec_<stamp>] [-Folder C:\work\s2s_run_cs4]
# The header of search_dry_ced.ps1 follows.
# B-S1's dry run of the whole case's step search from build ced449f (amendment 167, 167.3, item 1:
# the dry run and the search of the whole case from ced449f, on the base of B-S1's one line from
# c03f414, the folder ending in _one_20261205T0925Z, the cards off, no second quick line; ced449f is
# c03f414 with A-S1's fold of the screening plan's units onto the D0 units, 165.3): search_dry_c03.ps1
# with these changes only: the build ced449f (the code folder switched to it, detached, its status
# empty); the chain's code_commit must be c03f414, the one line's build (167.3, item 1: it is a step,
# so the base may come from the build before); after the dry run every line of the screening cost's
# fold is written as printed, under "167.2, item 2", and the folder is not started where no such line
# stands or where a line names a priced row that no unit of the manifest names (167.2, item 3; 167.3,
# item 2). The header of search_dry_c03.ps1 follows.
# B-S1's dry run of the whole case's step search from build c03f414 (amendment 164, 164.3, item 2:
# c03f414 in place of 4d0627b, since B-S1's quick line on 4d0627b had not started when B-S1 read
# 164; c03f414 is 5f2dffe with B-S2's fix of A1, 159.2): search_dry_4d0.ps1 with these changes
# only: the build c03f414 (the code folder switched to it, detached, its status empty); the chain
# is the whole case's one line from c03f414 (its code_commit c03f414); the check of the chain's
# beds read as amendment 160, 160.4 corrects 137.4: it refuses only when a bed whose search ended
# at its bound (loop_bound) lies past its limit by more than 1.0 K, prints every entry as before,
# and words its line as 160.4, item 3 says. The header of search_dry_4d0.ps1 follows.
# B-S1's dry run of the whole case's step search from build 4d0627b (amendment 156, 156.2, item 3;
# amendment 155, 155.4, item 4), machine B, Sat 5 Dec: search_dry_b77.ps1 with these changes only:
# the build 4d0627b (b77c394 with the larger initial design rule at a half, 42 pair subjects, and
# its two guards; the code folder C:\work\wt_b_runs switched to it, detached, its status empty);
# -Which whole alone; the line never carries --optimizer sobol_factor (156.2, item 3: the rule's
# own path; a check refuses any part of the line that names sobol_factor); --base the base of the
# whole case's one line from 4d0627b (cards off, no override of the pool), its code_commit 4d0627b;
# --reactions and every other flag as before (148.1; 137.4). After the dry run this script writes
# every line of the dry run that begins "initial design" as printed, each under "156.2, item 5
# (a)" (guard 2's lines among them), and reads them: the design line must say "by the launcher's
# initial design rule", guard 2's line of the rows before the backbone must stand, and no line may
# begin "initial design: WARNING"; else the folder is not started and the advising session's word
# is awaited (156.2, item 6). The header of search_dry_b77.ps1 follows.
# B-S1's dry run of a step search from build b77c394 (amendment 146, 146.8, machine B, item 2;
# amendment 147, 147.2, items 1 and 2; 149.2, item 2: b77c394 in place of bb68bf2), machine B, Sat 5 Dec. Development runs, no run of record.
# THE LINE is A-S1's exact line of 143.2 (its note at b9a3d18b: the section's "THE EXACT LINE
# (131.3, item (b))"; the whole case's "135.3, item 5: THE WHOLE CASE'S SEARCH FROM A CHAIN BASE",
# the line with --reactions), as search_dry_b.ps1 has it for c21c332 (reviewed then, its points
# fixed once), with these changes only: the code folder C:\work\wt_b_runs at b77c394 (detached,
# its status empty); --base the base of B-S1's chain run from b77c394 (146.8, item 2: the
# section's chain as run (a), the cards off; the whole case's one line as run (b) with no
# override of the pool), its code_commit b77c394; and --crash-drill-after init2 in the dry run
# and in the start alike (147.2, item 2: the launcher works the count out after A1's answer as
# 2 + r x (d + 1); the rule of 144.1 for a number is not needed with the word). Every other flag
# and every environment variable as in A-S1's line: --arm engine --costing screening --seed 1
# --solve-budget 220 --morris-r 4 --backbone-evals 24 --optimizer stopping.hv_window=1000
# --optimizer eval_timeout_s=120 --restart-limit 12 --restart-wait-step-s 30 --a4-max-calls 30
# --a4-wall-cap-s 1000 --agents on --live-llm --verify-front --try-of-record --fork-root,
# --deadline-min 730; PYTHONDONTWRITEBYTECODE 1, S2S_OPTIM_LIVE_LLM 1, S2S_LLM_TIMEOUT 600,
# S2S_FIXER_MODEL gpt-6.2-astra (taken out of the line by amendment 185, 185.3, item 6). The cards off (no --cards). No --stream.
# Amendment 152, 152.2, item 1: THE SECTION'S SEARCH (-Which sec) ALSO CARRIES --optimizer
# sobol_factor=10 (the base row, 16 screening rows and 40 Sobol points in place of 20; init2 keeps
# its count, which rests on the screening alone); the whole case's line stays as ordered (152.2,
# item 2). After the dry run this script reports the design line; if the dry run refuses the
# value, the folder is not started and the line runs as ordered in a new folder (152.2, item 1).
# The dry run is the same line with --dry-run (one live call of A1, no HYSYS; the marker for a
# moment at its end). The line is stored once in <run>_logs\line.json (UTF-8, no BOM); the start
# takes exactly that stored line (search_start_b77.ps1). After the dry run this script reads the
# drill's plan: after search row N (init2: 2 + r x (d + 1)), the Morris end M and the crash row
# N + 1; N must be M + 1, or the folder is not started. 143.2, item 4: one second try of a dry
# run after a fault of the typed line alone (a path or a flag), stated in the note; after a
# fault of the run itself, no second try.
# A refusal is written to <run>_logs\refused.txt where that folder exists.
# Usage: powershell -NoProfile -ExecutionPolicy Bypass -File search_dry_ced.ps1 -Which whole
#        -RunName <new folder name> -Chain <chain run folder name>
param(
    [Parameter(Mandatory = $true)][ValidateSet('whole')][string]$Which,
    [string]$RunName = '',
    [Parameter(Mandatory = $true)][string]$Chain,
    [string]$Folder = 'C:\work\s2s_run_cs4'
)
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
$build = '@@BUILD@@'
$chainBuild = '@@BUILD@@'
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
$py = "$root\.venv\Scripts\python.exe"
$tools = Join-Path $PSScriptRoot 'tools'
$marker = "$root\logs\notes_B\HYSYS_IN_USE_B-S1.md"
if (-not $RunName) { $RunName = 'new_whole_search_rec_' + (Get-Date).ToUniversalTime().ToString('yyyyMMdd''T''HHmm''Z''') }
$run = "$code\runs\$RunName"
$logs = "$code\runs\${RunName}_logs"
$chainDir = "$code\runs\$Chain"
# B-S1 (amendment 189): the trap writes refused.txt only once $logs is named, so that a stop before it shows its own message
trap { if ($logs -and (Test-Path -LiteralPath $logs)) { Add-Content -LiteralPath "$logs\refused.txt" -Value "REFUSED: $_" -Encoding UTF8 }; break }
if ($RunName -notmatch "^new_${Which}_search_rec_\d{8}T\d{4}Z$") { throw 'run name against -Which' }
if ($Chain -notmatch '^new_cs4_rec_\d{8}T\d{4}Z$') { throw 'chain name' }
function Say([string]$t) { Write-Output $t; Add-Content -LiteralPath "$logs\checks.txt" -Value $t -Encoding UTF8 }
function Sha([string]$p) { (Get-FileHash -Algorithm SHA256 -LiteralPath $p).Hash.ToLower() }
function Read-Dry([string]$l) { (Get-Content -Raw -Encoding UTF8 -LiteralPath "$l\dryrun.txt") + "`n" + (Get-Content -Raw -Encoding UTF8 -LiteralPath "$l\dryrun.err.txt") }
# A native call whose output is kept: Start-Process with both streams to files, so that Windows
# PowerShell 5.1 never wraps a line of the child's error stream as an error of this script; the
# exit code read after WaitForExit (the handle cached first). No part of an argument holds a space.
function Invoke-Py([string[]]$a, [string]$out, [string]$err) {
    $p = Start-Process -FilePath $py -ArgumentList $a -WorkingDirectory $code -NoNewWindow -PassThru -RedirectStandardOutput $out -RedirectStandardError $err
    $null = $p.Handle
    $p.WaitForExit()
    return $p.ExitCode
}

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

# check 0: the gate and the folders
$gateFaults = @(Get-GateFaults)
if ($gateFaults.Count -gt 0) { throw ('gate: ' + ($gateFaults -join '; ')) }
if (Test-Path -LiteralPath $run) { throw 'the run folder exists' }
if (Test-Path -LiteralPath $logs) { throw 'the logs folder exists' }
New-Item -ItemType Directory -Path $logs | Out-Null
$Drill = 'init2'
Say ("== B-S1 181.3, item 11 (c) ($Which): the dry run of the whole case's search of record from line A, from the merge commit @@C7@@ (amendment @@AMEND@@), on the base of its chain run of record from the same commit, checks, " + (Get-Date).ToUniversalTime().ToString('yyyy-MM-dd HH:mm:ss') + " UTC, build $build, code $code")
Say "check 0: no marker, no AspenHysys.exe, no pytest or chain or launcher process; no folder $run; no S2S_ name in the window but S2S_LOOP_CALL_LIMIT, which this process drops, and the stored line's two (189.2, item 3)"
Say "147.2, item 2: the dry run and the start carry --crash-drill-after $Drill (144.1's rule for a number is not needed)"

# check 1: the code folder
$head = (git -C $code rev-parse HEAD)
if ($LASTEXITCODE -ne 0) { throw 'git rev-parse' }
$st = @(git -C $code status --porcelain)
if ($LASTEXITCODE -ne 0) { throw 'git status' }
if ($head -ne $build -or $st.Count -ne 0) { throw "code folder: $head, status lines $($st.Count)" }
if (-not (Test-Path -LiteralPath "$code\.env")) { throw 'code folder: no .env' }
$keyNames = @(Get-KeyFileNames "$code\.env")
# amendment 192, 192.3, item 6: a line of the key file that sets a name of another form stops the step
if ($keyNames -contains '(a name of another form)') { throw "a line of the key file $code\.env sets (a name of another form) (192.3, item 6): the key file is Haochen's hand's alone; tell B-S1" }
# amendment 192, 192.3, item 1: the key's name, in this window or in a line of the key file (names only)
if (-not (Test-Path Env:OPENAI_API_KEY) -and $keyNames -notcontains 'OPENAI_API_KEY') { throw "neither this window nor a line of the key file $code\.env names OPENAI_API_KEY (192.3, item 1; the key line has the form OPENAI_API_KEY=...): the first model call would fail; tell B-S1" }
$s2sKey = @($keyNames | Where-Object { $_ -like 'S2S_*' })
if ($s2sKey.Count -gt 0) { throw ("a line of the key file $code\.env names " + ($s2sKey -join ', ') + ' (189.2, item 3; 70.2, item 8: such a line cancels calls of the chain''s loop; a key file holds the key''s line and the account''s lines alone, 189.4, item 3): the key file is Haochen''s hand''s alone') }
Say "check 1: $code at $head, git status empty, a file .env: it exists, and no line of it names an S2S_ variable (of each line the name before its first = alone is read; 189.2, item 3) or a name of another form (192.3, item 6); the key's name OPENAI_API_KEY in this window or in a line of it (192.3, item 1)"
if (Test-Path Env:OPENAI_API_KEY) { Say 'fact (189.2, item 3): the window holds OPENAI_API_KEY: it is set, and it wins over the key file (sketch2sim/config.py: a variable that is set wins over a line of the key file); no stop' }
# amendment 192, 192.3, item 2: the model account's names beside the key (ACCOUNT_SETTINGS of tools/sprint/start_test.py at the
# tag), one fact line on the screen and in the step's own record where it keeps one; names only, never a value; no stop: an
# account may need them
$acctNames = @('OPENAI_BASE_URL', 'OPENAI_ORG_ID', 'OPENAI_PROJECT_ID')
$acctWindow = @($acctNames | Where-Object { Test-Path -LiteralPath "Env:$_" })
$acctFile = @($acctNames | Where-Object { $keyNames -contains $_ })
$acctFact = 'fact (192.3, item 2): of the model account''s names beside the key, this window holds ' + $(if ($acctWindow.Count -gt 0) { $acctWindow -join ', ' } else { 'none' }) + ', and a line of the key file sets ' + $(if ($acctFile.Count -gt 0) { $acctFile -join ', ' } else { 'none' }) + ' (names only; no stop)'
Say $acctFact
Push-Location $code
try {
    $env:PYTHONPATH = $code; $env:PYTHONDONTWRITEBYTECODE = '1'
    $f = (& $py -c "import sketch2sim; print(sketch2sim.__file__)")
    if ($f -ne "$code\sketch2sim\__init__.py") { throw "sketch2sim from $f" }
    Say "check 2: sketch2sim.__file__ = $f"
    $dl = (& $py -c "from sketch2sim.optim import record_check as r; print(float(r.RECORD_DEADLINE_MIN))")
    if ($dl -ne '@@DEADLINE@@.0') { throw "RECORD_DEADLINE_MIN $dl" }
    Say "check 3: record_check.RECORD_DEADLINE_MIN = $dl = the line's --deadline-min"

    # check 4: the chain run and its recorded files
    $rows = @(Get-Content -Encoding UTF8 -LiteralPath "$chainDir\status.jsonl" | Where-Object { $_.Trim() } | ForEach-Object { $_ | ConvertFrom-Json })
    foreach ($s in @('accept', 'dry_run')) { $r = @($rows | Where-Object { $_.stage -eq $s }); if (($r.Count -eq 0) -or ($r[-1].exit_code -ne 0)) { throw "chain: stage $s" } }
    $ends = @(Get-Content -Encoding UTF8 -LiteralPath "$chainDir\run_case_log.jsonl" | Where-Object { $_.Trim() } | ForEach-Object { $_ | ConvertFrom-Json } | Where-Object { $_.event -eq 'end' })
    if ($ends.Count -eq 0 -or $ends[-1].exit -ne 0) { throw 'chain: the run did not end with exit 0' }
    $a = Get-Content -Raw -Encoding UTF8 -LiteralPath "$chainDir\base\acceptance.json" | ConvertFrom-Json
    if (-not ($a.accepted -eq $true -and $a.searchable -eq $true)) { throw 'chain: not accepted and searchable' }
    $h = Get-Content -Raw -Encoding UTF8 -LiteralPath "$chainDir\base\handover.json" | ConvertFrom-Json
    if ($h.chain.code_commit -ne $chainBuild) { throw "chain: code_commit $($h.chain.code_commit), not the merge commit $chainBuild (181.3, item 11 (b))" }
    $cmd = Get-Content -Raw -Encoding UTF8 -LiteralPath "$chainDir\run_case_command.json" | ConvertFrom-Json
    # 176.4, item 1, and 181.2, items 1 and 2: the chain run of record's command record (this commit, an empty
    # git_status), its cards basis,reviewer, and the reviewer's exit 0 with a card file in its review.json
    if ($cmd.commit -ne $chainBuild -or $null -eq $cmd.PSObject.Properties['git_status'] -or [string]$cmd.git_status -ne '') { throw "chain: run_case_command.json reads commit $($cmd.commit) and git_status '$($cmd.git_status)', not $chainBuild with an empty status (176.4, item 1)" }
    if ((@($cmd.cards) -join ',') -cne 'basis,reviewer') { throw "chain: cards $(@($cmd.cards) -join ','), not basis,reviewer (181.2, item 1)" }
    $acc = @($rows | Where-Object { $_.stage -eq 'accept' })[-1]
    if ($null -eq $acc.PSObject.Properties['reviewer_exit'] -or $acc.reviewer_exit -ne 0) { throw "chain: accept's line holds reviewer_exit $($acc.reviewer_exit), not 0 (the reviewer with its cards, 181.2, item 1)" }
    $rvPath = "$chainDir\accept\$($acc.run_id)\review.json"
    if (-not (Test-Path -LiteralPath $rvPath)) { throw "chain: no review.json in accept\$($acc.run_id) (181.2, item 1)" }
    $rv = Get-Content -Raw -Encoding UTF8 -LiteralPath $rvPath | ConvertFrom-Json
    $rvCards = [string]$rv.inputs.handbook_cards_sha256
    if (-not $rvCards) { throw "chain: review.json's inputs name no card file (handbook_cards_sha256 empty, so no card was shown to the reviewer; 181.2, item 1)" }
    $wbRec = [string]$cmd.inputs.workbook.path
    if (-not $wbRec) { throw 'chain: no recorded workbook' }
    $wbRel = $wbRec
    if ([System.IO.Path]::IsPathRooted($wbRec)) {
        if (-not $wbRec.StartsWith("$code\", [System.StringComparison]::OrdinalIgnoreCase)) { throw "chain: workbook outside the code folder: $wbRec" }
        $wbRel = $wbRec.Substring($code.Length + 1)
    }
    $wb = "$code\$wbRel"
    $wbSha = Sha $wb
    if ($wbSha -ne $h.chain.user_sheet.workbook_sha256) { throw "workbook $wbSha against the note's $($h.chain.user_sheet.workbook_sha256)" }
    if (@(git -C $code ls-files --error-unmatch -- $wbRel).Count -ne 1) { throw 'workbook not tracked' }
    Say "check 4: the chain run ${chainDir}: its last stage rows of accept and dry_run exit 0, its end event exit 0, base\acceptance.json accepted and searchable, code_commit $chainBuild (the merge commit: 181.3, item 11 (b)); its run_case_command.json: this commit, git_status empty (176.4, item 1); its cards basis,reviewer; the reviewer's exit 0 and its review.json (source $($rv.source), fallback_reason $($rv.fallback_reason), the card file's SHA-256 $($rvCards.Substring(0, [Math]::Min(16, $rvCards.Length)))...); the workbook $wb (recorded input, tracked), SHA-256 $wbSha = the hand-over note's"
    $rxArgs = @()
    $rxSha = [string]$h.chain.user_sheet.reactions_sha256
    if ($Which -eq 'sec' -and $rxSha) { throw 'the section: its note names a reactions sheet' }
    if ($rxSha) {
        $rx = $null
        foreach ($p in $cmd.inputs.PSObject.Properties) {
            $rp = [string]$p.Value.path
            if (-not $rp) { continue }
            $rr = $rp
            if ([System.IO.Path]::IsPathRooted($rp)) { if (-not $rp.StartsWith("$code\", [System.StringComparison]::OrdinalIgnoreCase)) { continue }; $rr = $rp.Substring($code.Length + 1) }
            if ((Test-Path -LiteralPath "$code\$rr" -PathType Leaf) -and ((Sha "$code\$rr") -eq $rxSha)) { $rx = $rr }
        }
        if (-not $rx) { throw 'reactions: no recorded input with the note''s SHA-256' }
        if (@(git -C $code ls-files --error-unmatch -- $rx).Count -ne 1) { throw 'reactions sheet not tracked' }
        $rxArgs = @('--reactions', "$code\$rx")
        Say "check 4: the reactions sheet $code\$rx (recorded input, tracked), SHA-256 $rxSha = the hand-over note's"
    } else {
        if ($Which -eq 'whole') { throw 'whole case: the note names no reactions sheet' }
        Say 'check 4: the hand-over note names no reactions sheet: no --reactions'
    }
    if ($Which -eq 'whole') {
        # 181.2, item 17, and 181.3, item 12: the rule of 137.4, item 2 (worded as 160.4, item 3), with the build's
        # own BED-SIZE-TOL-K (179.8, item 8), by beds_read.py (read only); the beds' names and their temperatures
        # are not printed; the search waits for the advising session's ruling if an entry lies past its limit
        $lrs = @(Get-ChildItem -Path "$chainDir\loop\*\loop_result.json" | ForEach-Object { $_.FullName })
        if ($lrs.Count -ne 1) { throw "chain: $($lrs.Count) files loop_result.json, not 1" }
        $bx = Invoke-Py (@('-B', "$tools\beds_read.py", $code) + $lrs) "$logs\beds.out.txt" "$logs\beds.err.txt"
        $bo = @(Get-Content -Encoding UTF8 -LiteralPath "$logs\beds.out.txt")
        foreach ($l in $bo) { Say "check 4: beds_off_band: $l" }
        if ($bx -ne 0 -or $bo.Count -eq 0 -or $bo[-1] -notmatch '^BEDS: NONE PAST \(') { throw "181.2, item 17 (137.4, item 2): the reading of beds_off_band is not NONE PAST (beds_read.py exit $bx): the search of record waits for the advising session's ruling" }
        Say "check 4: 181.2, item 17: no entry of beds_off_band lies past its limit by the rule of 137.4, item 2 with the build's own tolerance"
    }
    $pbx = Invoke-Py @('-m', 'sketch2sim.optim.plain_base', 'check', "$chainDir\base") "$logs\plain_base.out.txt" "$logs\plain_base.err.txt"
    $pb = (Get-Content -Raw -Encoding UTF8 -LiteralPath "$logs\plain_base.out.txt")
    if ($pbx -ne 0) { throw "plain_base check exit $pbx" }
    Say "check 5: plain_base check $chainDir\base exit 0: $($pb.Trim())"

    # the line, stored once
    $envs = [ordered]@{ PYTHONPATH = $code; PYTHONDONTWRITEBYTECODE = '1'; S2S_OPTIM_LIVE_LLM = '1'; S2S_LLM_TIMEOUT = '600' }
    $argv = @('-u', '-m', 'sketch2sim.optim.run_search', '--base', "$chainDir\base", '--workbook', $wb) + $rxArgs + @(
        '--arm', 'engine', '--costing', 'screening', '--seed', '1', '--solve-budget', '220', '--morris-r', '4', '--backbone-evals', '24',
        '--optimizer', 'stopping.hv_window=1000', '--optimizer', 'eval_timeout_s=120', '--restart-limit', '42', '--restart-wait-step-s', '30',
        '--a4-max-calls', '30', '--a4-wall-cap-s', '1000', '--crash-drill-after', "$Drill", '--agents', 'on', '--live-llm', '--verify-front',
        '--try-of-record', '--fork-root', $root, '--marker', $marker, '--run-folder', $run, '--deadline-min', '@@DEADLINE@@')
    if (@($argv | Where-Object { [string]$_ -match 'sobol_factor' }).Count -ne 0) { throw 'a part of the line names sobol_factor (156.2, item 3)' }
    foreach ($x in $argv) { if ($x -match '\s') { throw "a part of the line holds a space: $x" } }
    # 181.3, item 11 (c): the line is line A, spelled here once more from the amendment, its places filled (the
    # chain's base, the code folder's workbook and reactions sheet, the fork root, the marker, the run folder),
    # with -u before -m (request (11)); a part that differs stops the script
    $lineA = @('-u', '-m', 'sketch2sim.optim.run_search', '--base', "$chainDir\base", '--workbook', $wb) + $rxArgs + @(
        '--arm', 'engine', '--costing', 'screening', '--seed', '1', '--solve-budget', '220', '--morris-r', '4', '--backbone-evals', '24',
        '--optimizer', 'stopping.hv_window=1000', '--optimizer', 'eval_timeout_s=120', '--restart-limit', '42', '--restart-wait-step-s', '30',
        '--a4-max-calls', '30', '--a4-wall-cap-s', '1000', '--crash-drill-after', 'init2', '--agents', 'on', '--live-llm', '--verify-front',
        '--try-of-record', '--fork-root', $root, '--marker', $marker, '--run-folder', $run, '--deadline-min', '1190')
    if ($argv.Count -ne $lineA.Count) { throw "the line has $($argv.Count) parts, line A $($lineA.Count)" }
    for ($i = 0; $i -lt $argv.Count; $i++) { if ([string]$argv[$i] -cne [string]$lineA[$i]) { throw "part $i of the line, $($argv[$i]), is not line A's $($lineA[$i])" } }
    Say "181.3, item 11 (c): the line is line A part by part ($($argv.Count) parts, its places filled, -u before -m): the restart pair (42, 30), --deadline-min @@DEADLINE@@ (the build's RECORD_DEADLINE_MIN), --try-of-record, --verify-front, no --cards"
    $hx = Invoke-Py @('-m', 'sketch2sim.optim.run_search', '--help') "$logs\help.out.txt" "$logs\help.err.txt"
    if ($hx -ne 0) { throw "--help exit $hx" }
    $help = Get-Content -Raw -Encoding UTF8 -LiteralPath "$logs\help.out.txt"
    $opts = @($argv | Where-Object { $_ -like '--*' } | Sort-Object -Unique)
    foreach ($o in $opts) { if ($help -notmatch [regex]::Escape($o)) { throw "--help lacks $o" } }
    Say "check 6: --help lists every option of the line ($($opts.Count) options); no part of the line holds a space"
    $line = [ordered]@{ which = $Which; build = $build; code = $code; chain = $chainDir; env = $envs; exe = $py; argv = $argv; drill = $Drill; first_run = ''; written_utc = (Get-Date).ToUniversalTime().ToString('o') }
    [System.IO.File]::WriteAllText("$logs\line.json", ($line | ConvertTo-Json -Depth 5), (New-Object System.Text.UTF8Encoding $false))
    Say ("the line stored once: $logs\line.json, sha256 " + (Sha "$logs\line.json"))
    Say ("the line: " + (($envs.Keys | ForEach-Object { "`$env:$_ = '$($envs[$_])'" }) -join '; ') + "; $py " + ($argv -join ' '))

    # the dry run
    foreach ($k in $envs.Keys) { Set-Item -Path "Env:$k" -Value $envs[$k] }
    $t0 = (Get-Date).ToUniversalTime().ToString('HH:mm:ss')
    $dx = Invoke-Py ($argv + @('--dry-run')) "$logs\dryrun.txt" "$logs\dryrun.err.txt"
    $t1 = (Get-Date).ToUniversalTime().ToString('HH:mm:ss')
    Say "dry run: $t0 to $t1 UTC, exit $dx"
    Get-Content -Encoding UTF8 -LiteralPath "$logs\dryrun.txt", "$logs\dryrun.err.txt" | Select-Object -Last 10 | ForEach-Object { Say "  $_" }
} finally {
    Pop-Location
}
$mk = @(Get-ChildItem -Path "$root\logs\notes_*\HYSYS_IN_USE_*.md", "$code\logs\notes_*\HYSYS_IN_USE_*.md", "$main\logs\notes_*\HYSYS_IN_USE_*.md" -ErrorAction SilentlyContinue).Count
Say "markers after the dry run: $mk"
if (Test-Path -LiteralPath "$run\agents\a1_outcome.json") {
    $o = Get-Content -Raw -Encoding UTF8 -LiteralPath "$run\agents\a1_outcome.json" | ConvertFrom-Json
    Say "A1's source: $($o.source); fallback_reason: $($o.fallback_reason); tries: $($o.tries)"
}
$plan = [regex]::Matches((Read-Dry $logs), '(?m)^crash drill: after search row (\d+) of a budget of (\d+) \(init2: 2 \+ (\d+) x \((\d+) \+ 1\)\); the base row is row 1 and the Morris rows end at row (\d+); the drill''s crash falls on row (\d+)\s*$')
if ($plan.Count -eq 1) {
    $g = $plan[0].Groups
    $n = [int]$g[1].Value; $mEnd = [int]$g[5].Value; $cr = [int]$g[6].Value
    Say ("the drill plan: " + $plan[0].Value.Trim())
    if ($n -eq $mEnd + 1 -and $cr -eq $n + 1 -and $n -eq 2 + [int]$g[3].Value * ([int]$g[4].Value + 1)) { Say "147.2, item 2: init2 worked out as $n = M + 1 (M = $mEnd, r $($g[3].Value), d $($g[4].Value)); the crash row $cr, the initial design's second row unless a Morris row is served from the ledger; the start carries the same word" }
    else { Say "the drill plan does not read as init2 should: N $n, M $mEnd, crash row ${cr}: this folder is not started" }
} else {
    Say "the drill plan: no line of init2's form ($($plan.Count) found): this folder is not started"
}
$dryText = Read-Dry $logs
$dl = @([regex]::Matches($dryText, '(?m)^initial design.*$') | ForEach-Object { $_.Value.TrimEnd() })
foreach ($l in $dl) { Say "156.2, item 5 (a): $l" }
$dz = [regex]::Matches($dryText, '(?m)^initial design: sobol_factor (\d+) for (\d+) searched variables, by the launcher''s initial design rule \(the workbook gives (\d+)\)\s*$')
$gw = @($dl | Where-Object { $_ -match '^initial design: \d+( to \d+)? rows before the backbone of the budget of \d+ ' })
$warn = @($dl | Where-Object { $_ -like 'initial design: WARNING*' })
if ($dz.Count -eq 1 -and $gw.Count -eq 1 -and $warn.Count -eq 0) { Say "156.2, item 3: the design by the launcher's rule, sobol_factor $($dz[0].Groups[1].Value) for $($dz[0].Groups[2].Value) searched variables (the workbook gives $($dz[0].Groups[3].Value)); guard 2's line stands and no line warns; the line names no sobol_factor" }
else { Say "156.2, items 3 and 6: the design lines do not read as the rule's own path with guard 2's line and no warning (rule lines $($dz.Count), guard 2's lines $($gw.Count), warnings $($warn.Count)): this folder is not started; the advising session's word is awaited" }
$fl = @([regex]::Matches($dryText, '(?m)^the screening cost (folds the manifest''s units|table''s rows ).*$') | ForEach-Object { $_.Value.TrimEnd() })
foreach ($l in $fl) { Say "167.2, item 2 (the fold's line, word for word): $l" }
$pu = @($fl | Where-Object { $_ -match '^the screening cost table''s rows ' -and $_ -match '\(priced\)' })
if ($fl.Count -eq 0) { Say "167.2, item 2: the dry run printed no line of the screening cost's fold: this folder is not started; the advising session's word is awaited" }
elseif ($pu.Count -ne 0) { Say "167.2, item 3: a line names a priced row that no unit of the manifest names: this folder is not started; the advising session's word is awaited" }
else { Say "167.2, item 3: no line names a priced row that no unit of the manifest names ($($fl.Count) lines of the fold)" }
$st2 = @(git -C $code status --porcelain)
if ($LASTEXITCODE -ne 0) { throw 'git status' }
Say "git status --porcelain of $code`: $($st2.Count) lines; HEAD $(git -C $code rev-parse HEAD)"
Say "STEP 5, if no line above says 'this folder is not started' and the dry run's exit is 0: powershell -NoProfile -ExecutionPolicy Bypass -File C:\work\s2s_start\4_lineA_start.ps1 -RunName $RunName -Folder $code"
