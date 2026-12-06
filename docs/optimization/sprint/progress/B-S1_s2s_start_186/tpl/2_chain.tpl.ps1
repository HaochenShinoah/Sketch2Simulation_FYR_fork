# PERSON'S SCRIPT, STEP 2 OF C:\work\s2s_start\README.txt: THE WHOLE CASE'S CHAIN LINE OF RECORD (amendment 186, 186.3, item 5 (b);
# amendment 187, 187.2, items 2, 5 and 6). Haochen starts it by hand (185.1, item 6 (c)); B-S1 never starts it, not even with
# -Trial (185.4, item 6). Written by B-S1 on 5 Dec from its template rec_whole_chain.tpl.ps1 (181.3, item 11 (b); 185.3, item 6)
# by exact replacements (make_ps_patch.py, pieces p_chain.txt); its places are filled by fill_person.py with the commit that the
# amendment naming the tag gives. Changes against the template: the folder is the parameter -Folder, the top of the detached
# worktree of the clean copy (step 1; 186.2, item 6); the copy is the parent of the worktree's git common directory: its .venv
# is the interpreter (PYTHONPATH the worktree), its tools\*\results hold the protected cases, and its logs\notes_B holds the
# run's marker, as FORK's (A-S1's line A for a person, part (11)); the run folder lies under the worktree's runs\ (186.2, item
# 7); the gate looks for markers in the copy, in the worktree and in machine B's main checkout, since each tool sees only its
# own marker's folder. The line keeps the stored fork F62-1 (187.2, item 5): check 2 checks F62-1's folder in machine B's main
# checkout against R-S1's list, copies it once into the worktree's runs\ under the same name (187.2, item 6; -Trial copies it
# too; a copy that stands already is not copied again), checks the copy against the same list just before the start, and
# --fork-from names the copy's fork folder. Check 1b checks the protected cases' SHA-256, and reads the fork's table and effort
# once in the run's own environment (tools\read_table.py), and stops unless they are those of 187.2, item 2: every role of the
# fork on gpt-6.2-astra, the effort max (the defaults of config.py; no starter sets them, 185.3, item 6).
# Usage: powershell -NoProfile -ExecutionPolicy Bypass -File C:\work\s2s_start\2_chain.ps1 [-Folder C:\work\s2s_run_cs4] [-RunName new_cs4_rec_<stamp>] [-Trial] [-SecondChain]
# Changed for amendment 192, 192.3 (B-S1, 6 Dec): the script stops where neither the window nor a line of the key file names
# OPENAI_API_KEY (item 1), where the window holds a git or Python name that the test helper refuses (FOREIGN_ENV of
# tools/sprint/start_test.py at the tag) other than PYTHONPATH, which the script sets itself (item 4), and where a line of the
# key file sets a name of another form (item 6); it prints which of the model account's names beside the key the window holds
# and which a line of the key file sets (item 2: a fact, no stop); each line that clears a name stands on a line of its own,
# before a short stop text (item 5).
# Changed for amendment 189, 189.2 (B-S1, 5 Dec): the line takes --stop-after dry_run after --free-rounds on (item 1; its stages
# and its least deadline unchanged); the script stops where the window holds an S2S_ name other than S2S_LOOP_CALL_LIMIT, or a
# line of the key file names an S2S_ variable, by names alone (item 3), and prints a fact line where the window holds
# OPENAI_API_KEY; the gate names each check that fails (item 4); a chain folder new_cs4_rec_* in the worktree stops it unless
# -SecondChain, which is given on the advising session's word alone (item 4); the STEP 3 line asks for the window's last lines.
# Changed for amendment 185, 185.3, item 6 (B-S1, 5 Dec): the three lines that set the fork's six S2S_*_MODEL variables are taken out, so the defaults of the build's config.py are the table, and the script stops if the window holds any of the eight model or effort names of 185.3, item 6.
# B-S1, amendment 181, 181.3, item 11 (b): THE WHOLE CASE'S CHAIN RUN OF RECORD, --cards basis,reviewer (181.2,
# item 1), FROM THE MERGE COMMIT @@C7@@ (@@BUILD@@) that amendment @@AMEND@@ names; written by make_rec_set.py
# from rec_whole_chain.tpl.ps1. To the development end (export and dry run), in a new run folder (-RunName
# new_cs4_rec_<stamp>), from C:\work\wt_b_runs detached at the build with an empty git status (181.3, item 11 (d);
# 176.4, item 1), with no S2S_LOOP_CALL_LIMIT (the build's default pool).
# --fork-from runs\new_cs4_try_f62_20261203T2159Z\fork, checked JUST BEFORE THE START (176.4, item 5): R-S1's list
# progress/R-S1_fork62_20261202T200722Z_sha256.json (the copy in rec_tools, its SHA-256 checked equal to the
# list on sprint/dec7) against the folder by check_f62.py: equal names and SHA-256, no file more or less.
# --deadline-min: the build's own least_deadline_min for this very line (least_deadline.py; 179.8, item 8). Every
# other part of the line is that of the whole case's one line of 09:25 UTC (one_line_item3.ps1, exit 0) with
# --cards basis,reviewer added. Before the start the line is echoed back by the interpreter and compared part by
# part. After the chain: beds_read.py on its loop_result.json (the rule of 137.4, item 2, with the build's own
# BED-SIZE-TOL-K; read only). With -Trial every check runs and the line is printed, and nothing starts.
# Then, by 181.3, item 12: the byte copies (list_copy_rec.py whole), B-S1's reading of beds_off_band in the note,
# and the search of record from line A only if no entry lies past its limit.
# (the template's usage line stood here; this script's usage is in its first lines)
param(
    [string]$Folder = 'C:\work\s2s_run_cs4',
    [string]$RunName = '',
    [switch]$Trial,
    [switch]$SecondChain
)
$ErrorActionPreference = 'Stop'
$build = '@@BUILD@@'
# THE FORK'S TABLE AND ITS ONE EFFORT FOR THE NINE RUNS (187.2, item 2): every role on gpt-6.2-astra, the effort max
$expectTable = [ordered]@{ 'basis' = 'gpt-6.2-astra'; 'configuration' = 'gpt-6.2-astra'; 'description_validator' = 'gpt-6.2-astra'; 'descriptor' = 'gpt-6.2-astra'; 'embeddings' = 'text-embedding-3-small'; 'extractor' = 'gpt-6.2-astra'; 'fixer' = 'gpt-6.2-astra'; 'instantiation' = 'gpt-6.2-astra' }
$expectEffort = 'max'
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
# 187.2, item 6: F62-1's folder in machine B's main checkout, and the place of its copy, which the chain and the record check accept
$f62Src = "$main\runs\new_cs4_try_f62_20261203T2159Z"
$f62 = "$code\runs\new_cs4_try_f62_20261203T2159Z"
$f62List = "$tools\r_s1_fork62_list.json"
$f62ListSha = 'cac3c7d689cf2dc09c8295812e65a0ec641090745362c99d0e7796d6f03199bd'
$f62InCode = "$code\docs\optimization\sprint\progress\R-S1_fork62_20261202T200722Z_sha256.json"
$marker = "$root\logs\notes_B\HYSYS_IN_USE_B-S1.md"
if (-not $RunName) { $RunName = 'new_cs4_rec_' + (Get-Date).ToUniversalTime().ToString('yyyyMMdd''T''HHmm''Z''') }
$run = "$code\runs\$RunName"
function Get-Utc { (Get-Date).ToUniversalTime().ToString('HH:mm:ss') }
if ($build -notmatch '^[0-9a-f]{40}$') { throw 'build sha' }
if ($RunName -notmatch '^new_cs4_rec_\d{8}T\d{4}Z$') { throw 'run name' }
$mode = ''
if ($Trial) { $mode = ' (TRIAL: every check, then no start)' }
Write-Output ("== B-S1 181.3, item 11 (b): the whole case's chain run of record from the commit $build (amendment @@AMEND@@), the stored fork F62-1, from $code (a worktree of $root), run folder $run$mode, " + (Get-Date).ToUniversalTime().ToString('yyyy-MM-dd HH:mm:ss') + ' UTC')

$env:PYTHONPATH = $code; $env:PYTHONIOENCODING = 'utf-8'
# amendment 189, 189.2, item 3 (names only, never a value): the window holds no S2S_ name but S2S_LOOP_CALL_LIMIT, which this
# script goes on removing from its own process below (189.3, item 2: a line of run_case.py runs in a window with PYTHONPATH and
# no S2S_ name); the stop names each name found and the line that clears it in the window
$s2sHeld = @(Get-ChildItem Env: | Where-Object { $_.Name -like 'S2S_*' -and $_.Name -ne 'S2S_LOOP_CALL_LIMIT' } | ForEach-Object { $_.Name } | Sort-Object)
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
# amendment 185, 185.3, item 6: no starter sets a model variable of the fork or its effort (the defaults of the build's config.py are the table); this script stops if the window holds one of the eight names
$forkModel = @('S2S_DESCRIPTOR_MODEL', 'S2S_EXTRACTOR_MODEL', 'S2S_DESCRIPTION_VALIDATOR_MODEL', 'S2S_BASIS_MODEL', 'S2S_INSTANTIATION_MODEL', 'S2S_CONFIGURATION_MODEL', 'S2S_FIXER_MODEL', 'S2S_LLM_REASONING_EFFORT')
$heldModel = @($forkModel | Where-Object { Test-Path -LiteralPath "Env:$_" })
if ($heldModel.Count -gt 0) { throw ('a model variable of the fork is set in this window (185.3, item 6): ' + ($heldModel -join ', ')) }
Remove-Item Env:S2S_LOOP_CALL_LIMIT -ErrorAction SilentlyContinue
if (Test-Path Env:S2S_LOOP_CALL_LIMIT) { throw 'the pool variable stands' }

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

# check 0: the gate, and a new folder
$gateFaults = @(Get-GateFaults)
if ($gateFaults.Count -gt 0) { throw ('gate: ' + ($gateFaults -join '; ')) }
if (Test-Path -LiteralPath $run) { throw 'the run folder exists' }
# amendment 189, 189.2, item 4: a chain folder of the case's record that stands in the worktree stops this script (a second
# start would begin a second live chain of record), unless the switch -SecondChain, given on the advising session's word alone
$chains = @(Get-ChildItem -LiteralPath "$code\runs" -Directory -Filter 'new_cs4_rec_*' -ErrorAction SilentlyContinue | ForEach-Object { $_.Name } | Sort-Object)
if ($chains.Count -gt 0 -and -not $SecondChain) { throw ("a chain folder of the case's record stands in $code\runs: " + ($chains -join ', ') + ' (189.2, item 4: a second start would begin a second live chain of record); the switch -SecondChain is given on the advising session''s word alone') }
if ($chains.Count -gt 0) { Write-Output ('the switch -SecondChain is given (on the advising session''s word alone, 189.2, item 4); the chain folders that stand: ' + ($chains -join ', ')) }
Write-Output "check 0: no marker, no AspenHysys.exe, no pytest, chain or launcher process; no folder $run; no chain folder new_cs4_rec_* in $code\runs, or the switch -SecondChain (189.2, item 4); no S2S_ name in the window but S2S_LOOP_CALL_LIMIT, which this process drops (189.2, item 3); no model variable of the fork or its effort (185.3, item 6)"

# check 1: the code folder
$head = (git -C $code rev-parse HEAD)
if ($LASTEXITCODE -ne 0) { throw 'git rev-parse' }
$st = @(git -C $code status --porcelain)
if ($LASTEXITCODE -ne 0) { throw 'git status' }
if ($head -ne $build -or $st.Count -ne 0) { throw "code folder: $head, status lines $($st.Count)" }
if (-not (Test-Path -LiteralPath "$code\.env")) { throw "code folder: no key file .env in $code (step 1's last line: Haochen copies it by hand)" }
$keyNames = @(Get-KeyFileNames "$code\.env")
# amendment 192, 192.3, item 6: a line of the key file that sets a name of another form stops the step
if ($keyNames -contains '(a name of another form)') { throw "a line of the key file $code\.env sets (a name of another form) (192.3, item 6): the key file is Haochen's hand's alone; tell B-S1" }
# amendment 192, 192.3, item 1: the key's name, in this window or in a line of the key file (names only)
if (-not (Test-Path Env:OPENAI_API_KEY) -and $keyNames -notcontains 'OPENAI_API_KEY') { throw "neither this window nor a line of the key file $code\.env names OPENAI_API_KEY (192.3, item 1; the key line has the form OPENAI_API_KEY=...): the first model call would fail; tell B-S1" }
$s2sKey = @($keyNames | Where-Object { $_ -like 'S2S_*' })
if ($s2sKey.Count -gt 0) { throw ("a line of the key file $code\.env names " + ($s2sKey -join ', ') + ' (189.2, item 3; 70.2, item 8: such a line cancels calls of the chain''s loop; a key file holds the key''s line and the account''s lines alone, 189.4, item 3): the key file is Haochen''s hand''s alone') }
Write-Output "check 1: $code at $head, git status empty, a file .env: it exists, and no line of it names an S2S_ variable (of each line the name before its first = alone is read; 189.2, item 3) or a name of another form (192.3, item 6); the key's name OPENAI_API_KEY in this window or in a line of it (192.3, item 1)"
if (Test-Path Env:OPENAI_API_KEY) { Write-Output 'fact (189.2, item 3): the window holds OPENAI_API_KEY: it is set, and it wins over the key file (sketch2sim/config.py: a variable that is set wins over a line of the key file); no stop' }
# amendment 192, 192.3, item 2: the model account's names beside the key (ACCOUNT_SETTINGS of tools/sprint/start_test.py at the
# tag), one fact line on the screen and in the step's own record where it keeps one; names only, never a value; no stop: an
# account may need them
$acctNames = @('OPENAI_BASE_URL', 'OPENAI_ORG_ID', 'OPENAI_PROJECT_ID')
$acctWindow = @($acctNames | Where-Object { Test-Path -LiteralPath "Env:$_" })
$acctFile = @($acctNames | Where-Object { $keyNames -contains $_ })
$acctFact = 'fact (192.3, item 2): of the model account''s names beside the key, this window holds ' + $(if ($acctWindow.Count -gt 0) { $acctWindow -join ', ' } else { 'none' }) + ', and a line of the key file sets ' + $(if ($acctFile.Count -gt 0) { $acctFile -join ', ' } else { 'none' }) + ' (names only; no stop)'
Write-Output $acctFact
# check 1b: the copy's interpreter, the protected cases in the copy at their pinned SHA-256, and the fork's table and effort
# read once in this run's own environment (the window's variables and the key file, as config.py reads them)
if (-not (Test-Path -LiteralPath $py)) { throw "no $py (the copy's .venv; 186.2, item 5 (a))" }
$pinned = [ordered]@{ 'probe11_cs4_oracle.hsc' = '@@P11@@'; 'probe16_cs4_oracle.hsc' = '@@P16@@' }
foreach ($n in $pinned.Keys) {
    $pc = @(Get-ChildItem -Path "$root\tools\*\results\$n" -File -ErrorAction SilentlyContinue)
    if ($pc.Count -ne 1) { throw "the protected case $n is found $($pc.Count) times under $root\tools\*\results, not once (186.2, item 5 (c))" }
    $ph = (Get-FileHash -Algorithm SHA256 -LiteralPath $pc[0].FullName).Hash.ToLower()
    if ($ph -cne $pinned[$n]) { throw "the protected case $($pc[0].FullName) has SHA-256 $ph, not $($pinned[$n])" }
}
Push-Location $code
try {
    $tb = @(& $py -B "$tools\read_table.py")
    $tx = $LASTEXITCODE
} finally {
    Pop-Location
}
if ($tx -ne 0 -or $tb.Count -ne 3) { throw "the table: exit $tx, $($tb.Count) lines" }
if ([string]$tb[0] -ine "$code\sketch2sim") { throw "sketch2sim loads from $($tb[0]), not from $code\sketch2sim" }
$got = $tb[1] | ConvertFrom-Json
$names = @($got.PSObject.Properties | ForEach-Object { $_.Name })
if (($names -join ',') -cne (@($expectTable.Keys) -join ',')) { throw ('the table names ' + ($names -join ',')) }
foreach ($k in $expectTable.Keys) { if ([string]$got.$k -cne $expectTable[$k]) { throw "the table gives $k $($got.$k), not $($expectTable[$k]) (a model variable of the fork set in the window or the key file? 185.3, items 6 and 8)" } }
if ([string]($tb[2] | ConvertFrom-Json) -cne $expectEffort) { throw "the effort reads $($tb[2]), not $expectEffort (185.3, items 6 and 8)" }
Write-Output "check 1b: $py loads sketch2sim from $($tb[0]); both protected cases found once under $root\tools\*\results at their pinned SHA-256; the table read once in this environment: $($tb[1]), the effort $($tb[2]), as 187.2, item 2 gives them"

# check 2: F62-1 (187.2, items 5 and 6): its folder in machine B's main checkout, and its copy in the worktree's runs\, each
# against R-S1's list, the copy just before the start (176.4, item 5)
$ls = (Get-FileHash -Algorithm SHA256 -LiteralPath $f62List).Hash.ToLower()
if ($ls -ne $f62ListSha) { throw "R-S1's list: SHA-256 $ls" }
$inCode = 'not in the code folder'
if (Test-Path -LiteralPath $f62InCode) {
    $lc = (Get-FileHash -Algorithm SHA256 -LiteralPath $f62InCode).Hash.ToLower()
    if ($lc -ne $f62ListSha) { throw "the code folder's copy of R-S1's list has SHA-256 $lc" }
    $inCode = 'the code folder''s copy equal'
}
function Test-F62([string]$folder, [string]$what, [string]$then) {
    $fc = @(& $py -I "$tools\check_f62.py" $folder $f62List)
    $fx = $LASTEXITCODE
    $fc | ForEach-Object { Write-Output "  ${what}: $_" }
    if ($fx -ne 0 -or @($fc | Where-Object { $_ -ceq 'EQUAL' }).Count -ne 1 -or @($fc | Where-Object { $_ -ceq 'NOT EQUAL' }).Count -ne 0 -or @($fc | Where-Object { $_ -ceq 'missing: []' -or $_ -ceq 'extra: []' -or $_ -ceq 'differ: []' }).Count -ne 3) { throw "F62-1's $what $folder is not equal to R-S1's list (exit $fx): nothing started; $then" }
}
Test-F62 $f62Src 'folder' 'tell B-S1'
if (Test-Path -LiteralPath $f62) {
    Write-Output "check 2: the copy $f62 stands already (from an earlier start or -Trial of this script); it is not copied again and is checked below"
} else {
    if (-not (Test-Path -LiteralPath "$code\runs")) { New-Item -ItemType Directory -Path "$code\runs" | Out-Null }
    Copy-Item -LiteralPath $f62Src -Destination $f62 -Recurse -Force
    Write-Output ("check 2: F62-1's folder copied to $f62 at " + (Get-Utc) + ' UTC (187.2, item 6)')
}
Test-F62 $f62 'copy' 'remove that folder by hand (it holds a copy only) and start this script again'
Write-Output "check 2: F62-1's folder $f62Src and its copy $f62 each EQUAL to R-S1's list (SHA-256 $ls; $inCode): equal names and SHA-256, no file more or less; --fork-from names $f62\fork (187.2, items 5 and 6)"

# check 3: the line, its --deadline-min from the build (179.8, item 8), and its echo
$line = @('--kind', 'development', '--case', 'cs4', '--image', 'images\cs4.png',
    '--workbook', 'docs\optimization\sprint\dev_cases\cs4\setting_cs4.xlsx',
    '--answers', 'docs\optimization\sprint\dev_cases\cs4\answers.json',
    '--source-sheet', 'docs\optimization\sprint\dev_cases\cs4\source.json',
    '--reactions', 'docs\optimization\sprint\dev_cases\cs4\reactions.json',
    '--run-folder', $run, '--marker', $marker, '--deadline-min', 'LEAST', '--agents', 'on', '--live-llm',
    '--fork-from', "$f62\fork", '--remark', 'a published design exists',
    '--account', 'machine-B-account-of-B-S1', '--free-rounds', 'on', '--stop-after', 'dry_run', '--cards', 'basis,reviewer')
Push-Location $code
try {
    $ld = @(& $py -B "$tools\least_deadline.py" $code @line)
    $lx = $LASTEXITCODE
} finally {
    Pop-Location
}
if ($lx -ne 0 -or $ld.Count -ne 1) { throw "least deadline: exit $lx, output $ld" }
if ($ld[0] -match '^LEAST (\d+)$') { $least = $Matches[1] } else { throw "least deadline: $($ld[0])" }
$line[[array]::IndexOf($line, 'LEAST')] = $least
$echo = (& $py -I -c "import sys, json; print(json.dumps(sys.argv[1:]))" @line) | ConvertFrom-Json
if ($LASTEXITCODE -ne 0 -or @($echo).Count -ne $line.Count) { throw 'the line does not come back whole from the interpreter' }
for ($i = 0; $i -lt $line.Count; $i++) { if ([string]@($echo)[$i] -cne [string]$line[$i]) { throw "part $i of the line comes back as $(@($echo)[$i])" } }
Write-Output "check 3: the build's least_deadline_min for this line: $least min, the line's --deadline-min (179.8, item 8); the line comes back from the interpreter part by part ($($line.Count) parts)"
Write-Output ("the line: $py tools\sprint\run_case.py " + (($line | ForEach-Object { if ([string]$_ -match '\s') { '"' + $_ + '"' } else { $_ } }) -join ' '))
if ($Trial) { Write-Output 'TRIAL: nothing started'; exit 0 }
$ErrorActionPreference = 'Continue'

Push-Location $code
$global:LASTEXITCODE = $null
Write-Output ('chain started at ' + (Get-Utc) + ' UTC')
& $py tools\sprint\run_case.py @line
$x = $LASTEXITCODE
Pop-Location
Write-Output ("chain exit $x at " + (Get-Utc) + ' UTC')
Write-Output "STEP 3 (186.3, item 5 (c)): tell B-S1 in its chat that the chain $RunName has ended, with its exit, and copy the last lines of this window into that chat (the chain's screen output is kept in no file; 189.2, item 5); B-S1 reads $run and says GO or NO GO for line A, with the reason. Steps 4 and 5 wait for GO."
$st2 = @(git -C $code status --porcelain)
Write-Output ("after: $code at " + (git -C $code rev-parse HEAD) + ", git status lines $($st2.Count)")
Get-Process AspenHysys -ErrorAction SilentlyContinue | ForEach-Object { Write-Output ('AspenHysys.exe stands: id ' + $_.Id) }
Write-Output ('markers after: ' + @(Get-ChildItem -Path "$root\logs\notes_*\HYSYS_IN_USE_*.md", "$code\logs\notes_*\HYSYS_IN_USE_*.md", "$main\logs\notes_*\HYSYS_IN_USE_*.md" -ErrorAction SilentlyContinue).Count + ' (the copy, the worktree, the main checkout)')
if (Test-Path -LiteralPath "$run\status.jsonl") {
    Get-Content -Encoding UTF8 -LiteralPath "$run\status.jsonl" | Where-Object { $_.Trim() } | ForEach-Object { $r = $_ | ConvertFrom-Json; Write-Output ('  stage ' + $r.stage + ': exit ' + $r.exit_code) }
}
if (Test-Path -LiteralPath "$run\run_case_command.json") {
    $c = Get-Content -Raw -Encoding UTF8 -LiteralPath "$run\run_case_command.json" | ConvertFrom-Json
    Write-Output ("run_case_command.json: commit $($c.commit), git_status '$($c.git_status)', cards " + (@($c.cards) -join ','))
}
$lrs = @(Get-ChildItem -Path "$run\loop\*\loop_result.json" -ErrorAction SilentlyContinue | ForEach-Object { $_.FullName })
if ($lrs.Count -gt 0) {
    Push-Location $code
    try {
        & $py -B "$tools\beds_read.py" $code @lrs | ForEach-Object { Write-Output "  beds: $_" }
    } finally {
        Pop-Location
    }
}
