# B-S1, amendment 185 (a415543e of sprint/dec7), 185.4, items 2 to 4: THE MODEL PROOF ON THE WHOLE CASE,
# machine B. The chain's command from the build 61ca97d, live, on the case's drawing, up to and including
# the stage fork (--stop-after fork, no --fork-from), into a new development run folder, under B-S1's own
# marker, with exactly the seven variables of 185.4, item 2 in the command's own environment and no other
# model variable (every other S2S_*MODEL* or *EFFORT* variable of this process is removed; S2S_FIXER_MODEL
# is not set, so the fixer follows the configuration's). Only the fork's stage: --agents off, no --cards,
# no basis agent, no reviewer, no loop. Just before the start, config.model_table() and
# config.LLM_REASONING_EFFORT are read ONCE in the same environment, from the code folder (the fork's
# pipeline runs there with PYTHONPATH set to it, and its config.py loads .env from there without
# overriding a variable that is set), written into runs\<RunName>_logs\model_table.txt, and the start
# waits for no one but stops unless the table is the one ordered. -Trial: every check but the table's
# reading, then no start and no folder made.
# The one repeat of 185.4, item 4, ruled in advance: -AstraRole basis|instantiation|description_validator
# (that one role's variable gpt-6.2-astra) or -Effort xhigh; never both.
# Usage: powershell -NoProfile -ExecutionPolicy Bypass -File proof_start.ps1 -RunName new_cs4_proof_<stamp> [-AstraRole <role>] [-Effort xhigh] [-Trial]
param(
    [Parameter(Mandatory = $true)][string]$RunName,
    [ValidateSet('', 'basis', 'instantiation', 'description_validator')][string]$AstraRole = '',
    [ValidateSet('high', 'xhigh')][string]$Effort = 'high',
    [switch]$Trial
)
$ErrorActionPreference = 'Stop'
$build = '61ca97de5f78df7ad1bb37508ea1038c114d2f19'
$code = 'C:\work\wt_b_runs'
$root = 'C:\work\Sketch2Simulation_FYR_fork'
$py = "$root\.venv\Scripts\python.exe"
$tools = 'C:\Users\ADMINI~1\AppData\Local\Temp\claude\7d5047c0f11f28ee\c5ac26c4-7e5e-48ac-97ec-783341413959\scratchpad\rec_tools'
$marker = "$root\logs\notes_B\HYSYS_IN_USE_B-S1.md"
$run = "$root\runs\$RunName"
$logs = "$root\runs\${RunName}_logs"
function Get-Utc { (Get-Date).ToUniversalTime().ToString('HH:mm:ss') }
if ($RunName -notmatch '^new_cs4_proof[2-9]?_\d{8}T\d{4}Z$') { throw 'run name' }
if ($AstraRole -ne '' -and $Effort -ne 'high') { throw 'the repeat changes one thing only' }
$mode = ''
if ($Trial) { $mode = ' (TRIAL: every check but the table, then no start)' }
Write-Output ("== B-S1 185.4, item 2: the model proof on the whole case from $build$mode, " + (Get-Date).ToUniversalTime().ToString('yyyy-MM-dd HH:mm:ss') + ' UTC')

# the environment: exactly the seven variables of 185.4, item 2 (or the repeat's change), no other model variable
$astra = 'gpt-6.2-astra'; $sol = 'gpt-6.2-sol'
$seven = [ordered]@{
    'S2S_DESCRIPTOR_MODEL' = $astra; 'S2S_EXTRACTOR_MODEL' = $astra; 'S2S_CONFIGURATION_MODEL' = $astra
    'S2S_BASIS_MODEL' = $sol; 'S2S_INSTANTIATION_MODEL' = $sol; 'S2S_DESCRIPTION_VALIDATOR_MODEL' = $sol
    'S2S_LLM_REASONING_EFFORT' = $Effort
}
if ($AstraRole -ne '') { $seven['S2S_' + $AstraRole.ToUpper() + '_MODEL'] = $astra }
@(Get-ChildItem Env: | Where-Object { $_.Name -match '^S2S_.*(MODEL|EFFORT)' -and -not $seven.Contains($_.Name) } | ForEach-Object { $_.Name }) | ForEach-Object { Remove-Item -LiteralPath "Env:$_" }
foreach ($k in $seven.Keys) { Set-Item -LiteralPath "Env:$k" -Value $seven[$k] }
Remove-Item Env:S2S_LOOP_CALL_LIMIT -ErrorAction SilentlyContinue
$env:PYTHONPATH = $code; $env:PYTHONIOENCODING = 'utf-8'; $env:PYTHONDONTWRITEBYTECODE = '1'
$have = @(Get-ChildItem Env: | Where-Object { $_.Name -match '^S2S_.*(MODEL|EFFORT)' } | ForEach-Object { $_.Name } | Sort-Object)
$want = @($seven.Keys | Sort-Object)
if (($have -join ',') -cne ($want -join ',')) { throw ('model variables: ' + ($have -join ',')) }
foreach ($k in $want) { if ((Get-Item -LiteralPath "Env:$k").Value -cne $seven[$k]) { throw "variable $k" } }
$envText = ($want | ForEach-Object { $_ + '=' + $seven[$_] }) -join '; '
Write-Output "environment: $envText; no other S2S_*MODEL* or *EFFORT* variable; no S2S_LOOP_CALL_LIMIT; PYTHONPATH $code"

# check 0: the gate, and new folders
if ((Test-Path "$root\logs\notes_*\HYSYS_IN_USE_*.md") -or (Get-Process AspenHysys -ErrorAction SilentlyContinue) -or (Get-CimInstance Win32_Process -Filter "Name='python.exe'" -ErrorAction Stop | Where-Object { $_.CommandLine -match 'pytest|run_case|sketch2sim\.optim' })) { throw 'the gate: a marker, AspenHysys.exe or a python of pytest, the chain or the launcher' }
if ((Test-Path -LiteralPath $run) -or (Test-Path -LiteralPath $logs)) { throw 'the run folder or its logs folder exists' }
Write-Output "check 0: no marker, no AspenHysys.exe, no pytest, chain or launcher process; no folder $run and none ${RunName}_logs"

# check 1: the code folder
$head = (git -C $code rev-parse HEAD)
if ($LASTEXITCODE -ne 0) { throw 'git rev-parse' }
$st = @(git -C $code status --porcelain)
if ($LASTEXITCODE -ne 0) { throw 'git status' }
if ($head -ne $build -or $st.Count -ne 0) { throw "code folder: $head, status lines $($st.Count)" }
if (-not (Test-Path -LiteralPath "$code\.env")) { throw 'code folder: no .env' }
Write-Output "check 1: $code at $head, git status empty, a file .env (its existence only)"

# check 2: the line, its --deadline-min from the build (179.8, item 8), and its echo
$line = @('--kind', 'development', '--case', 'cs4', '--image', 'images\cs4.png',
    '--workbook', 'docs\optimization\sprint\dev_cases\cs4\setting_cs4.xlsx',
    '--answers', 'docs\optimization\sprint\dev_cases\cs4\answers.json',
    '--source-sheet', 'docs\optimization\sprint\dev_cases\cs4\source.json',
    '--reactions', 'docs\optimization\sprint\dev_cases\cs4\reactions.json',
    '--run-folder', $run, '--marker', $marker, '--deadline-min', 'LEAST', '--agents', 'off', '--live-llm',
    '--remark', 'a published design exists',
    '--account', 'machine-B-account-of-B-S1', '--stop-after', 'fork')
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
Write-Output "check 2: the build's least_deadline_min for this line: $least min, the line's --deadline-min; the line comes back from the interpreter part by part ($($line.Count) parts)"
$shown = "$py tools\sprint\run_case.py " + (($line | ForEach-Object { if ([string]$_ -match '\s') { '"' + $_ + '"' } else { $_ } }) -join ' ')
Write-Output "the line: $shown"
if ($Trial) { Write-Output 'TRIAL: nothing read, nothing started, no folder made'; exit 0 }

# the table, read once in the same environment from the code folder, just before the start (185.4, item 2)
New-Item -ItemType Directory -Path $logs | Out-Null
Push-Location $code
try {
    $tb = @(& $py -B -c "import json, pathlib, sketch2sim.config as c; print(pathlib.Path(c.__file__).resolve()); print(json.dumps(c.model_table(), sort_keys=True)); print(json.dumps(c.LLM_REASONING_EFFORT))")
    $tx = $LASTEXITCODE
} finally {
    Pop-Location
}
$readAt = Get-Utc
$tableText = @("read at $readAt UTC from $code with exit $tx, in the environment: $envText", @($tb)) -join [char]10
[IO.File]::WriteAllText("$logs\model_table.txt", $tableText + [char]10, (New-Object Text.UTF8Encoding($false)))
Write-Output "the table, read once at $readAt UTC (exit $tx):"
$tb | ForEach-Object { Write-Output "  $_" }
if ($tx -ne 0 -or $tb.Count -ne 3) { throw 'the table could not be read' }
if (-not ([string]$tb[0]).ToLower().StartsWith(($code + '\sketch2sim\').ToLower())) { throw "config.py read from $($tb[0])" }
$got = $tb[1] | ConvertFrom-Json
$expect = [ordered]@{ 'basis' = $seven['S2S_BASIS_MODEL']; 'configuration' = $astra; 'description_validator' = $seven['S2S_DESCRIPTION_VALIDATOR_MODEL']; 'descriptor' = $astra; 'embeddings' = 'text-embedding-3-small'; 'extractor' = $astra; 'fixer' = $astra; 'instantiation' = $seven['S2S_INSTANTIATION_MODEL'] }
$names = @($got.PSObject.Properties | ForEach-Object { $_.Name } | Sort-Object)
if (($names -join ',') -cne (@($expect.Keys) -join ',')) { throw ('the table names ' + ($names -join ',')) }
foreach ($k in $expect.Keys) { if ([string]$got.$k -cne $expect[$k]) { throw "the table gives $k $($got.$k), not $($expect[$k])" } }
if (($tb[2] | ConvertFrom-Json) -cne $Effort) { throw "the effort reads $($tb[2]), not $Effort" }
Write-Output "the table is the one ordered: every role and the effort as 185.4, item 2 sets them"
[IO.File]::WriteAllText("$logs\line.json", ((ConvertTo-Json -InputObject @($line) -Compress) + [char]10), (New-Object Text.UTF8Encoding($false)))

$ErrorActionPreference = 'Continue'
Push-Location $code
$global:LASTEXITCODE = $null
$t0 = Get-Date
Write-Output ('chain started at ' + (Get-Utc) + ' UTC')
Add-Content -LiteralPath "$logs\start.txt" -Value ('start ' + [DateTimeOffset]::UtcNow.ToUnixTimeSeconds() + ' at ' + (Get-Utc) + ' UTC') -Encoding ASCII
& $py tools\sprint\run_case.py @line
$x = $LASTEXITCODE
Pop-Location
$min = [Math]::Round(((Get-Date) - $t0).TotalMinutes, 1)
Add-Content -LiteralPath "$logs\start.txt" -Value ("exit $x at " + [DateTimeOffset]::UtcNow.ToUnixTimeSeconds() + ' at ' + (Get-Utc) + " UTC after $min min") -Encoding ASCII
Write-Output ("chain exit $x at " + (Get-Utc) + " UTC after $min min")
$st2 = @(git -C $code status --porcelain)
Write-Output ("after: $code at " + (git -C $code rev-parse HEAD) + ", git status lines $($st2.Count)")
Get-Process AspenHysys -ErrorAction SilentlyContinue | ForEach-Object { Write-Output ('AspenHysys.exe stands: id ' + $_.Id) }
Write-Output ('markers after: ' + @(Get-ChildItem -Path "$root\logs\notes_*\HYSYS_IN_USE_*.md" -ErrorAction SilentlyContinue).Count)
if (Test-Path -LiteralPath "$run\status.jsonl") {
    Get-Content -Encoding UTF8 -LiteralPath "$run\status.jsonl" | Where-Object { $_.Trim() } | ForEach-Object { $r = $_ | ConvertFrom-Json; Write-Output ('  stage ' + $r.stage + ': exit ' + $r.exit_code) }
}
if (Test-Path -LiteralPath "$run\run_case_command.json") {
    $c = Get-Content -Raw -Encoding UTF8 -LiteralPath "$run\run_case_command.json" | ConvertFrom-Json
    Write-Output ("run_case_command.json: commit $($c.commit), git_status '$($c.git_status)', agents $($c.agents), live_llm $($c.live_llm)")
}
