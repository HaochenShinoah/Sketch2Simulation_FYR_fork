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
# Usage: powershell -NoProfile -ExecutionPolicy Bypass -File rec_whole_chain_@@C7@@.ps1 -RunName new_cs4_rec_<stamp> [-Trial]
param(
    [Parameter(Mandatory = $true)][string]$RunName,
    [switch]$Trial
)
$ErrorActionPreference = 'Stop'
$build = '@@BUILD@@'
$code = 'C:\work\wt_b_runs'
$root = 'C:\work\Sketch2Simulation_FYR_fork'
$py = "$root\.venv\Scripts\python.exe"
$tools = '@@TOOLS@@'
$f62 = "$root\runs\new_cs4_try_f62_20261203T2159Z"
$f62List = "$tools\r_s1_fork62_list.json"
$f62ListSha = 'cac3c7d689cf2dc09c8295812e65a0ec641090745362c99d0e7796d6f03199bd'
$f62InCode = "$code\docs\optimization\sprint\progress\R-S1_fork62_20261202T200722Z_sha256.json"
$marker = "$root\logs\notes_B\HYSYS_IN_USE_B-S1.md"
$run = "$root\runs\$RunName"
function Get-Utc { (Get-Date).ToUniversalTime().ToString('HH:mm:ss') }
if ($build -notmatch '^[0-9a-f]{40}$') { throw 'build sha' }
if ($RunName -notmatch '^new_cs4_rec_\d{8}T\d{4}Z$') { throw 'run name' }
$mode = ''
if ($Trial) { $mode = ' (TRIAL: every check, then no start)' }
Write-Output ("== B-S1 181.3, item 11 (b): the whole case's chain run of record from the merge commit $build (amendment @@AMEND@@)$mode, " + (Get-Date).ToUniversalTime().ToString('yyyy-MM-dd HH:mm:ss') + ' UTC')

$env:PYTHONPATH = $code; $env:PYTHONIOENCODING = 'utf-8'
# amendment 185, 185.3, item 6: no starter sets a model variable of the fork or its effort (the defaults of the build's config.py are the table); this script stops if the window holds one of the eight names
$forkModel = @('S2S_DESCRIPTOR_MODEL', 'S2S_EXTRACTOR_MODEL', 'S2S_DESCRIPTION_VALIDATOR_MODEL', 'S2S_BASIS_MODEL', 'S2S_INSTANTIATION_MODEL', 'S2S_CONFIGURATION_MODEL', 'S2S_FIXER_MODEL', 'S2S_LLM_REASONING_EFFORT')
$heldModel = @($forkModel | Where-Object { Test-Path -LiteralPath "Env:$_" })
if ($heldModel.Count -gt 0) { throw ('a model variable of the fork is set in this window (185.3, item 6): ' + ($heldModel -join ', ')) }
Remove-Item Env:S2S_LOOP_CALL_LIMIT -ErrorAction SilentlyContinue
if (Test-Path Env:S2S_LOOP_CALL_LIMIT) { throw 'the pool variable stands' }

# check 0: the gate, and a new folder
if ((Test-Path "$root\logs\notes_*\HYSYS_IN_USE_*.md") -or (Get-Process AspenHysys -ErrorAction SilentlyContinue) -or (Get-CimInstance Win32_Process -Filter "Name='python.exe'" -ErrorAction Stop | Where-Object { $_.CommandLine -match 'pytest|run_case|sketch2sim\.optim' })) { throw 'gate' }
if (Test-Path -LiteralPath $run) { throw 'the run folder exists' }
Write-Output "check 0: no marker, no AspenHysys.exe, no pytest, chain or launcher process; no folder $run; no S2S_LOOP_CALL_LIMIT; no model variable of the fork or its effort (185.3, item 6)"

# check 1: the code folder
$head = (git -C $code rev-parse HEAD)
if ($LASTEXITCODE -ne 0) { throw 'git rev-parse' }
$st = @(git -C $code status --porcelain)
if ($LASTEXITCODE -ne 0) { throw 'git status' }
if ($head -ne $build -or $st.Count -ne 0) { throw "code folder: $head, status lines $($st.Count)" }
if (-not (Test-Path -LiteralPath "$code\.env")) { throw 'code folder: no .env' }
Write-Output "check 1: $code at $head, git status empty, a file .env (its existence only)"

# check 2: F62-1's folder against R-S1's list, just before the start (176.4, item 5)
$ls = (Get-FileHash -Algorithm SHA256 -LiteralPath $f62List).Hash.ToLower()
if ($ls -ne $f62ListSha) { throw "R-S1's list: SHA-256 $ls" }
$inCode = 'not in the code folder'
if (Test-Path -LiteralPath $f62InCode) {
    $lc = (Get-FileHash -Algorithm SHA256 -LiteralPath $f62InCode).Hash.ToLower()
    if ($lc -ne $f62ListSha) { throw "the code folder's copy of R-S1's list has SHA-256 $lc" }
    $inCode = 'the code folder''s copy equal'
}
$fc = @(& $py -I "$tools\check_f62.py" $f62 $f62List)
$fx = $LASTEXITCODE
$fc | ForEach-Object { Write-Output "  $_" }
if ($fx -ne 0 -or @($fc | Where-Object { $_ -ceq 'EQUAL' }).Count -ne 1 -or @($fc | Where-Object { $_ -ceq 'NOT EQUAL' }).Count -ne 0 -or @($fc | Where-Object { $_ -ceq 'missing: []' -or $_ -ceq 'extra: []' -or $_ -ceq 'differ: []' }).Count -ne 3) { throw "F62-1's folder is not equal to R-S1's list (exit $fx)" }
Write-Output "check 2: $f62 EQUAL to R-S1's list (SHA-256 $ls; $inCode): equal names and SHA-256, no file more or less"

# check 3: the line, its --deadline-min from the build (179.8, item 8), and its echo
$line = @('--kind', 'development', '--case', 'cs4', '--image', 'images\cs4.png',
    '--workbook', 'docs\optimization\sprint\dev_cases\cs4\setting_cs4.xlsx',
    '--answers', 'docs\optimization\sprint\dev_cases\cs4\answers.json',
    '--source-sheet', 'docs\optimization\sprint\dev_cases\cs4\source.json',
    '--reactions', 'docs\optimization\sprint\dev_cases\cs4\reactions.json',
    '--run-folder', $run, '--marker', $marker, '--deadline-min', 'LEAST', '--agents', 'on', '--live-llm',
    '--fork-from', "$f62\fork", '--remark', 'a published design exists',
    '--account', 'machine-B-account-of-B-S1', '--free-rounds', 'on', '--cards', 'basis,reviewer')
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
$st2 = @(git -C $code status --porcelain)
Write-Output ("after: $code at " + (git -C $code rev-parse HEAD) + ", git status lines $($st2.Count)")
Get-Process AspenHysys -ErrorAction SilentlyContinue | ForEach-Object { Write-Output ('AspenHysys.exe stands: id ' + $_.Id) }
Write-Output ('markers after: ' + @(Get-ChildItem -Path "$root\logs\notes_*\HYSYS_IN_USE_*.md" -ErrorAction SilentlyContinue).Count)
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
