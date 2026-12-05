# Changed for amendment 185, 185.3, item 6 (B-S1, 5 Dec): the three lines that set the fork's six S2S_*_MODEL variables are taken out, so the defaults of the build's config.py are the table, and the script stops if the window holds any of the eight model or effort names of 185.3, item 6.
# B-S1, amendment 181, 181.3, item 11 (a): THE ONE EVALUATION ON THE BASE OF THE SECTION'S CHAIN RUN OF RECORD 1,
# FROM THE MERGE COMMIT @@C7@@ (@@BUILD@@) that amendment @@AMEND@@ names; written by make_rec_set.py from
# rec_sec_eval.tpl.ps1. A-S1's launcher with --solve-budget 1, the agents on, no --cards, its dry run first
# (-Step 2a, --deadline-min 20), then the same line without --dry-run (-Step 2b) into the same new run folder of
# its own (-RunName new_sec_rec1_e1_<the chain's stamp>), as the handbook page, section 8, item 5, step (2), and
# the commands 2a and 2b of NG3 have it (ng3_lines_c21c332_20261205T0145Z_reviewed.ps1, run (a), exit 0).
# 2b's --deadline-min: the larger of 20 and 3 x (2a's minutes + 8), rounded up to a whole minute (60.3, item 4),
# 2a's minutes taken from the start and exit times that 2a wrote in runs\<RunName>_logs\2a.txt.
# Its conditions: the chain run 1 is from this commit (handover code_commit, run_case_command.json commit and an
# empty git_status, 176.4, item 1), with the cards basis,reviewer, and every row of accept and dry_run in its
# status.jsonl exits 0, and base\handover.json exists; the drawing's SHA-256 equals drawing.json's; before 2b,
# 2a exited 0 and agents\a1_outcome.json reads source llm. Run 2 gets no evaluation. From C:\work\wt_b_runs at
# the build with an empty git status, no S2S_LOOP_CALL_LIMIT. With -Trial every check runs, the line is printed,
# and nothing starts and nothing is written.
# Usage: powershell -NoProfile -ExecutionPolicy Bypass -File rec_sec_eval_@@C7@@.ps1 -Step 2a -Chain new_sec_rec1_<stamp> -RunName new_sec_rec1_e1_<stamp> [-Trial]
param(
    [Parameter(Mandatory = $true)][ValidateSet('2a', '2b')][string]$Step,
    [Parameter(Mandatory = $true)][string]$Chain,
    [Parameter(Mandatory = $true)][string]$RunName,
    [switch]$Trial
)
$ErrorActionPreference = 'Stop'
$build = '@@BUILD@@'
$code = 'C:\work\wt_b_runs'
$root = 'C:\work\Sketch2Simulation_FYR_fork'
$py = "$root\.venv\Scripts\python.exe"
$marker = "$root\logs\notes_B\HYSYS_IN_USE_B-S1.md"
$chainDir = "$root\runs\$Chain"
$ev = "$root\runs\$RunName"
$logs = "$root\runs\${RunName}_logs"
$wb = "$code\docs\optimization\sprint\dev_cases\cs4_separation\setting_cs4_separation.xlsx"
$png = "$code\docs\optimization\sprint\oracle2\cs4_separation.png"
$drawingJson = "$code\docs\optimization\sprint\dev_cases\cs4_separation\drawing.json"
function Get-Utc { (Get-Date).ToUniversalTime().ToString('HH:mm:ss') }
if ($build -notmatch '^[0-9a-f]{40}$') { throw 'build sha' }
if ($Chain -match '^new_sec_rec1_(\d{8}T\d{4}Z)$') { $stamp = $Matches[1] } else { throw 'chain name: the evaluation is run 1''s alone' }
if ($RunName -cne ('new_sec_rec1_e1_' + $stamp)) { throw 'the evaluation folder takes the chain''s stamp: new_sec_rec1_e1_<stamp>' }
$mode = ''
if ($Trial) { $mode = ' (TRIAL: every check, then no start)' }
Write-Output ("== B-S1 181.3, item 11 (a): command $Step of the one evaluation on $Chain\base, from the merge commit $build (amendment @@AMEND@@)$mode, " + (Get-Date).ToUniversalTime().ToString('yyyy-MM-dd HH:mm:ss') + ' UTC')

$env:PYTHONPATH = $code; $env:PYTHONIOENCODING = 'utf-8'
# amendment 185, 185.3, item 6: no starter sets a model variable of the fork or its effort (the defaults of the build's config.py are the table); this script stops if the window holds one of the eight names
$forkModel = @('S2S_DESCRIPTOR_MODEL', 'S2S_EXTRACTOR_MODEL', 'S2S_DESCRIPTION_VALIDATOR_MODEL', 'S2S_BASIS_MODEL', 'S2S_INSTANTIATION_MODEL', 'S2S_CONFIGURATION_MODEL', 'S2S_FIXER_MODEL', 'S2S_LLM_REASONING_EFFORT')
$heldModel = @($forkModel | Where-Object { Test-Path -LiteralPath "Env:$_" })
if ($heldModel.Count -gt 0) { throw ('a model variable of the fork is set in this window (185.3, item 6): ' + ($heldModel -join ', ')) }
$env:S2S_OPTIM_LIVE_LLM = '1'
$env:S2S_LLM_TIMEOUT = '600'
Remove-Item Env:S2S_LOOP_CALL_LIMIT -ErrorAction SilentlyContinue
if (Test-Path Env:S2S_LOOP_CALL_LIMIT) { throw 'the pool variable stands' }

# check 0: the gate
if ((Test-Path "$root\logs\notes_*\HYSYS_IN_USE_*.md") -or (Get-Process AspenHysys -ErrorAction SilentlyContinue) -or (Get-CimInstance Win32_Process -Filter "Name='python.exe'" -ErrorAction Stop | Where-Object { $_.CommandLine -match 'pytest|run_case|sketch2sim\.optim' })) { throw 'gate' }
Write-Output 'check 0: no marker, no AspenHysys.exe, no pytest, chain or launcher process; no S2S_LOOP_CALL_LIMIT; no model variable of the fork or its effort (185.3, item 6)'

# check 1: the code folder
$head = (git -C $code rev-parse HEAD)
if ($LASTEXITCODE -ne 0) { throw 'git rev-parse' }
$st = @(git -C $code status --porcelain)
if ($LASTEXITCODE -ne 0) { throw 'git status' }
if ($head -ne $build -or $st.Count -ne 0) { throw "code folder: $head, status lines $($st.Count)" }
Write-Output "check 1: $code at $head, git status empty"

# check 2: the chain run 1
$rows = @(Get-Content -Encoding UTF8 -LiteralPath "$chainDir\status.jsonl" | Where-Object { $_.Trim() } | ForEach-Object { $_ | ConvertFrom-Json })
foreach ($s in @('accept', 'dry_run')) { $r = @($rows | Where-Object { $_.stage -eq $s }); if (($r.Count -eq 0) -or (@($r | Where-Object { $_.exit_code -ne 0 }).Count -gt 0)) { throw "chain: stage $s" } }
if (-not (Test-Path -LiteralPath "$chainDir\base\handover.json")) { throw 'chain: no base\handover.json' }
$h = Get-Content -Raw -Encoding UTF8 -LiteralPath "$chainDir\base\handover.json" | ConvertFrom-Json
if ($h.chain.code_commit -ne $build) { throw "chain: code_commit $($h.chain.code_commit), not $build" }
$cmd = Get-Content -Raw -Encoding UTF8 -LiteralPath "$chainDir\run_case_command.json" | ConvertFrom-Json
if ($cmd.commit -ne $build -or $null -eq $cmd.PSObject.Properties['git_status'] -or [string]$cmd.git_status -ne '') { throw "chain: run_case_command.json reads commit $($cmd.commit) and git_status '$($cmd.git_status)'" }
if ((@($cmd.cards) -join ',') -cne 'basis,reviewer') { throw "chain: cards $(@($cmd.cards) -join ','), not basis,reviewer (run 1)" }
Write-Output "check 2: the chain $chainDir`: accept and dry_run exit 0 in every row, base\handover.json with code_commit $build, run_case_command.json with this commit, an empty git_status and the cards basis,reviewer"

# check 3: the drawing
$drawing = (Get-Content -Raw -Encoding UTF8 -LiteralPath $drawingJson | ConvertFrom-Json).images.sha256
if ((Get-FileHash -Algorithm SHA256 -LiteralPath $png).Hash.ToLower() -cne $drawing) { throw 'drawing' }
Write-Output "check 3: the SHA-256 of $png = drawing.json's images.sha256"

# check 4: the step
if ($Step -eq '2a') {
    if (Test-Path -LiteralPath $ev) { throw 'the evaluation folder exists' }
    if (Test-Path -LiteralPath $logs) { throw 'the logs folder exists' }
    $dl = '20'
    Write-Output "check 4: no folder $ev and no $logs; 2a's --deadline-min 20"
} else {
    if (-not (Test-Path -LiteralPath "$logs\2a.txt")) { throw 'no record of 2a' }
    if (Test-Path -LiteralPath "$logs\2b.txt") { throw '2b has started once already' }
    $rec = Get-Content -Raw -Encoding UTF8 -LiteralPath "$logs\2a.txt"
    $m0 = [regex]::Match($rec, '(?m)^start (\d+) ')
    $m1 = [regex]::Match($rec, '(?m)^exit (-?\d+) at (\d+) ')
    if (-not ($m0.Success -and $m1.Success)) { throw '2a.txt holds no start and exit lines' }
    if ($m1.Groups[1].Value -ne '0') { throw "2a exited $($m1.Groups[1].Value)" }
    $o = Get-Content -Raw -Encoding UTF8 -LiteralPath "$ev\agents\a1_outcome.json" | ConvertFrom-Json
    if ($o.source -cne 'llm') { throw "A1: $($o.source), not llm" }
    $min2a = ([double]$m1.Groups[2].Value - [double]$m0.Groups[1].Value) / 60.0
    $dl = [string][int][math]::Max(20, [math]::Ceiling(3 * ($min2a + 8)))
    Write-Output ("check 4: 2a exited 0 after {0:N2} min; A1's source llm; 2b's --deadline-min {1} = the larger of 20 and 3 x (2a's minutes + 8), rounded up (60.3, item 4)" -f $min2a, $dl)
}

$argv = @('-m', 'sketch2sim.optim.run_search', '--base', "$chainDir\base", '--workbook', $wb, '--run-folder', $ev,
    '--arm', 'engine', '--seed', '1', '--solve-budget', '1', '--deadline-min', $dl, '--agents', 'on', '--live-llm',
    '--marker', $marker, '--stream', 'B-S1')
if ($Step -eq '2a') { $argv += '--dry-run' }
if (@($argv | Where-Object { [string]$_ -like '--cards*' }).Count -ne 0) { throw 'the line carries --cards' }
Write-Output ("the line: $py " + ($argv -join ' '))
if ($Trial) { Write-Output 'TRIAL: nothing started'; exit 0 }
$ErrorActionPreference = 'Continue'

if ($Step -eq '2a') { New-Item -ItemType Directory -Path $logs | Out-Null }
$t0 = [DateTimeOffset]::UtcNow
Add-Content -LiteralPath "$logs\$Step.txt" -Value ("start " + $t0.ToUnixTimeSeconds() + " " + $t0.ToString('HH:mm:ss') + " UTC; --deadline-min $dl") -Encoding UTF8
Write-Output ("command $Step start " + $t0.ToString('HH:mm:ss'))
Push-Location $code
$global:LASTEXITCODE = $null
& $py @argv
$x = $LASTEXITCODE
Pop-Location
$t1 = [DateTimeOffset]::UtcNow
Add-Content -LiteralPath "$logs\$Step.txt" -Value ("exit $x at " + $t1.ToUnixTimeSeconds() + " " + $t1.ToString('HH:mm:ss') + " UTC") -Encoding UTF8
Write-Output ("command $Step exit $x at " + $t1.ToString('HH:mm:ss'))
Write-Output ('markers after: ' + @(Get-ChildItem -Path "$root\logs\notes_*\HYSYS_IN_USE_*.md" -ErrorAction SilentlyContinue).Count)
Get-Process AspenHysys -ErrorAction SilentlyContinue | ForEach-Object { Write-Output ('AspenHysys.exe stands: id ' + $_.Id) }
if (Test-Path -LiteralPath "$ev\agents\a1_outcome.json") {
    $o = Get-Content -Raw -Encoding UTF8 -LiteralPath "$ev\agents\a1_outcome.json" | ConvertFrom-Json
    Write-Output "A1's source: $($o.source); fallback_reason: $($o.fallback_reason); tries: $($o.tries)"
}
