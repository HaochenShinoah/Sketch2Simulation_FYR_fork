# Changed for amendment 185, 185.3, item 6 (B-S1, 5 Dec): the three lines that set the fork's six S2S_*_MODEL variables are taken out, so the defaults of the build's config.py are the table, and the script stops if the window holds any of the eight model or effort names of 185.3, item 6.
# B-S1, amendment 181, 181.3, item 11 (a): THE SECTION'S CHAIN RUN OF RECORD, run 1 (--cards basis,reviewer)
# or run 2 (no --cards, by design: 181.2, items 2 and 4), FROM THE MERGE COMMIT @@C7@@ (@@BUILD@@) that
# amendment @@AMEND@@ names; written by make_rec_set.py from rec_sec_chain.tpl.ps1. Each run to its export and
# its dry run (--stop-after dry_run), each in a new run folder (-RunName new_sec_rec<run>_<stamp>), from
# C:\work\wt_b_runs detached at the build with an empty git status (181.3, item 11 (d); 176.4, item 1), with
# no S2S_LOOP_CALL_LIMIT (the build's default pool).
# --fork-from: the checked copy of task 6's section fork, runs\new_sec_fork_20261205T0145Z (copied on 5 Dec at
# 01:45 UTC from the fork folder of task 6's run folder ending in _b-s1_p4_20261202T0830Z, 181.2, item 13): the
# list's own SHA-256 first, then check_fork_copy.py JUST BEFORE THE START: its 30 files equal to the fork/
# entries of progress/B-S1_task6_files_sha256.json (names and SHA-256, no file more or less) and its
# fork_input.json image.sha256 equal to the drawing's.
# --deadline-min: the build's own least_deadline_min for this very line (least_deadline.py, which loads the
# build's tools/sprint/run_case.py; 179.8, item 8). Every other part of the line is that of the rehearsal's
# chain from c2b8d98 (reh_sec_cmd1_c2b8d98.ps1, exit 0); run 2 drops --cards basis,reviewer alone.
# Before the start the line is echoed back by the interpreter and compared part by part (the quoting of the
# remark). With -Trial every check runs and the line is printed, and nothing starts.
# Run 1 alone then gets the one evaluation (rec_sec_eval_@@C7@@.ps1); run 2 gets none (181.3, item 11 (a)).
# It starts only on the line of amendment @@AMEND@@, after B-S1's pytest hold to the helpers.
# Usage: powershell -NoProfile -ExecutionPolicy Bypass -File rec_sec_chain_@@C7@@.ps1 -Number 1 -RunName new_sec_rec1_<stamp> [-Trial]
param(
    [Parameter(Mandatory = $true)][ValidateSet('1', '2')][string]$Number,
    [Parameter(Mandatory = $true)][string]$RunName,
    [switch]$Trial
)
$ErrorActionPreference = 'Stop'
$build = '@@BUILD@@'
$code = 'C:\work\wt_b_runs'
$root = 'C:\work\Sketch2Simulation_FYR_fork'
$py = "$root\.venv\Scripts\python.exe"
$tools = '@@TOOLS@@'
$fork = "$root\runs\new_sec_fork_20261205T0145Z"
$forkList = "$root\docs\optimization\sprint\progress\B-S1_task6_files_sha256.json"
$forkListSha = '51eb5d1fa22c125d6f139f147f8d46fd466c15b0bc4177e0d2fb43466de239a8'
$image = 'docs\optimization\sprint\oracle2\cs4_separation.png'
$marker = "$root\logs\notes_B\HYSYS_IN_USE_B-S1.md"
$run = "$root\runs\$RunName"
function Get-Utc { (Get-Date).ToUniversalTime().ToString('HH:mm:ss') }
if ($build -notmatch '^[0-9a-f]{40}$') { throw 'build sha' }
if ($RunName -notmatch ('^new_sec_rec' + $Number + '_\d{8}T\d{4}Z$')) { throw 'run name against -Number' }
$mode = ''
if ($Trial) { $mode = ' (TRIAL: every check, then no start)' }
Write-Output ("== B-S1 181.3, item 11 (a): the section's chain run of record $Number from the merge commit $build (amendment @@AMEND@@)$mode, " + (Get-Date).ToUniversalTime().ToString('yyyy-MM-dd HH:mm:ss') + ' UTC')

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

# check 2: the fork copy, just before the start (181.3, item 11 (a))
$ls = (Get-FileHash -Algorithm SHA256 -LiteralPath $forkList).Hash.ToLower()
if ($ls -ne $forkListSha) { throw "the fork list's SHA-256 is $ls" }
$fc = @(& $py -I "$tools\check_fork_copy.py" $fork $forkList "$code\$image")
$fx = $LASTEXITCODE
$fc | ForEach-Object { Write-Output "  $_" }
if ($fx -ne 0 -or $fc.Count -eq 0 -or $fc[-1] -cne 'EQUAL' -or $fc[0] -cne 'listed fork files: 30 | files in the copy: 30') { throw "the fork copy is not equal to the list (exit $fx)" }
Write-Output "check 2: $fork EQUAL to the 30 fork/ entries of $forkList (the list's SHA-256 $ls); its fork_input.json image.sha256 = the SHA-256 of $code\$image"

# check 3: the line, its --deadline-min from the build (179.8, item 8), and its echo
$line = @('--kind', 'development', '--case', 'cs4_separation', '--image', $image,
    '--workbook', 'docs\optimization\sprint\dev_cases\cs4_separation\setting_cs4_separation.xlsx',
    '--answers', 'docs\optimization\sprint\dev_cases\cs4_separation\answers.json',
    '--source-sheet', 'docs\optimization\sprint\dev_cases\cs4_separation\source.json',
    '--run-folder', $run, '--marker', $marker, '--deadline-min', 'LEAST', '--agents', 'on', '--live-llm',
    '--fork-from', $fork, '--remark', 'a published design exists; its feed is a solved stream of that design',
    '--account', 'machine-B-account-of-B-S1', '--free-rounds', 'on')
if ($Number -eq '1') { $line += @('--cards', 'basis,reviewer') }
$line += @('--stop-after', 'dry_run')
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
Write-Output ("chain run $Number started at " + (Get-Utc) + ' UTC')
& $py tools\sprint\run_case.py @line
$x = $LASTEXITCODE
Pop-Location
Write-Output ("chain run $Number exit $x at " + (Get-Utc) + ' UTC')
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
