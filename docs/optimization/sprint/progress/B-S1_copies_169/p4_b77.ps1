# B-S1's P4 (the door): ONE FORCED DEADLINE ON CHAIN INPUT FROM b77c394 (amendment 152, 152.2, item 3:
# "one stage loop on a copy of run (a)'s D0 case, the agents off", in the window after item 2's
# section search and before the whole case's one line). Machine B, Sat 5 Dec. A development run.
# As test P4b did (2 Dec, its third invocation: --stage loop --agents off --deadline-min 0.35, exit 11,
# only the session's own HYSYS ended), with these changes: the code at b77c394 (C:\work\wt_b_runs,
# detached, its status empty); the case, the drawing, the custodian's sheet and workbook of the
# section's chain (run (a)'s command lines: cs4_separation, the dev case files in the code folder);
# a new run folder runs\new_p4_<stamp> that holds a byte copy of run (a)'s fork\, basis\, d0\ and
# its d0_driver_<run_id>.json (run (a): runs\new_sec_ng3_20261205T0145Z, read only); and a wall
# deadline of 0.35 minutes (21.0 s after the watchdog is armed), as P4b had: on the chain's loop of
# 05:35 UTC, HYSYS's 'start' came 16.1 s and 'open' 21.3 s after the arming, and a stage whose wall
# less its end reserve (900 s) is spent stops before round 0 and quits HYSYS itself (3.5 to 5 s),
# so the wall must fire between 'start' and that quit. Review of 05:46 to 05:58 UTC (NO-GO on
# 0.75 min, under which the stage ends unsolved by itself before the wall; taken: 0.35 min, the
# events below, the input and build checks, the stricter verdict). A STATED LIMIT: a cold start
# (D0's of 05:34 took 42.5 s) puts the wall inside a pending start, which no kill can reach (the
# code then writes hysys_left.json and keeps the marker); so it runs soon after the search, with
# HYSYS warm. No round 0 runs, so no write_log.jsonl: P4's read-back half is read from the
# chain's own loop. What it shows (PARTS.md, P4): the forced deadline ends only the HYSYS that the
# session started (spec_loop_log.jsonl: start pid = wall_kill pid, killed and gone true, no start
# pending; exit 11; no hysys_left.json; the marker removed; no AspenHysys.exe after).
# One try. A second try only after a fault of the typed line (a path or a flag), stated in the note.
# Usage: powershell -NoProfile -ExecutionPolicy Bypass -File p4_b77.ps1 -RunName new_p4_<stamp>
param([Parameter(Mandatory = $true)][string]$RunName)
$ErrorActionPreference = 'Stop'
$build = 'b77c394a0748acc1fb55ee1141ce3124343e1582'
$code = 'C:\work\wt_b_runs'
$root = 'C:\work\Sketch2Simulation_FYR_fork'
$py = "$root\.venv\Scripts\python.exe"
$marker = "$root\logs\notes_B\HYSYS_IN_USE_B-S1.md"
$src = "$root\runs\new_sec_ng3_20261205T0145Z"
$d0rec = 'd0_driver_20261205T014840Z-7ee05b.json'
$run = "$root\runs\$RunName"
$logs = "$root\runs\${RunName}_logs"
if ($RunName -notmatch '^new_p4_\d{8}T\d{4}Z$') { throw 'run name' }
function Say([string]$t) { Write-Output $t; Add-Content -LiteralPath "$logs\p4.txt" -Value $t -Encoding UTF8 }
function Sha([string]$p) { (Get-FileHash -Algorithm SHA256 -LiteralPath $p).Hash.ToLower() }
function Tree([string]$dir) {
    $base = (Resolve-Path -LiteralPath $dir).Path.TrimEnd('\')
    $h = @{}
    Get-ChildItem -LiteralPath $dir -Recurse -File -Force | ForEach-Object { $h[$_.FullName.Substring($base.Length + 1)] = (Sha $_.FullName) }
    return $h
}
function Hysys() { @(Get-Process AspenHysys -ErrorAction SilentlyContinue | ForEach-Object { "$($_.Id)@$($_.StartTime.ToUniversalTime().ToString('HH:mm:ss'))" }) }

# the gate
if ((Test-Path "$root\logs\notes_*\HYSYS_IN_USE_*.md") -or (Get-Process AspenHysys -ErrorAction SilentlyContinue) -or (Get-CimInstance Win32_Process -Filter "Name='python.exe'" -ErrorAction Stop | Where-Object { $_.CommandLine -match 'pytest|run_case\.py|sketch2sim\.optim' })) { throw 'gate: a marker, HYSYS or a python process of pytest, the chain or the launcher stands' }
if ((git -C $code rev-parse HEAD) -ne $build -or @(git -C $code status --porcelain).Count -ne 0) { throw 'build: the code folder is not at b77c394 with an empty status' }
if ((Test-Path -LiteralPath $run) -or (Test-Path -LiteralPath $logs)) { throw 'the run folder or its logs folder exists' }
foreach ($p in @("$src\fork", "$src\basis", "$src\d0", "$src\$d0rec")) { if (-not (Test-Path -LiteralPath $p)) { throw "run (a) lacks $p" } }
$null = New-Item -ItemType Directory -Path $logs
Say ("== B-S1 P4 (152.2, item 3): " + (Get-Date).ToUniversalTime().ToString('yyyy-MM-dd HH:mm:ss') + " UTC; build $build, status empty; gate: no marker, no AspenHysys.exe, no python process of pytest, the chain or the launcher")

# the copy of run (a)'s D0 case, checked file by file
$null = New-Item -ItemType Directory -Path $run
foreach ($d in @('fork', 'basis', 'd0')) {
    Copy-Item -LiteralPath "$src\$d" -Destination $run -Recurse
    $a = Tree "$src\$d"; $b = Tree "$run\$d"
    if ($a.Count -ne $b.Count) { throw "copy of ${d}: $($a.Count) files, the copy $($b.Count)" }
    foreach ($k in $a.Keys) { if ($b[$k] -ne $a[$k]) { throw "copy of ${d}: $k differs" } }
    Say "copy: $d\ $($a.Count) files, each equal to run (a)'s"
}
Copy-Item -LiteralPath "$src\$d0rec" -Destination "$run\$d0rec"
if ((Sha "$src\$d0rec") -ne (Sha "$run\$d0rec")) { throw 'copy of the D0 record differs' }
$recs = @(Get-ChildItem -LiteralPath "$run\d0" -Directory)
if ($recs.Count -ne 1) { throw "d0\ holds $($recs.Count) records, not 1" }
$rj = Get-Content -Raw -Encoding UTF8 -LiteralPath "$($recs[0].FullName)\d0_record.json" | ConvertFrom-Json
$cc = $rj.completed_case
if ($null -eq $cc -or -not (Test-Path -LiteralPath "$run\$($cc.path)") -or (Sha "$run\$($cc.path)") -ne [string]$cc.sha256) { throw 'the completed case of the copied D0 record is not there with its SHA-256' }
Say "copy: $d0rec equal; D0 record $($recs[0].Name), its completed case $($cc.path) with the record's SHA-256 $($cc.sha256)"

# the stage loop with the forced deadline
$argv = @('-m', 'sketch2sim.optim.spec_loop', '--case', 'cs4_separation',
    '--image', "$code\docs\optimization\sprint\oracle2\cs4_separation.png",
    '--answers', "$code\docs\optimization\sprint\dev_cases\cs4_separation\answers.json",
    '--settings', "$code\docs\optimization\sprint\dev_cases\cs4_separation\setting_cs4_separation.xlsx",
    '--run-folder', $run, '--marker', $marker, '--deadline-min', '0.35', '--stage', 'loop',
    '--account', 'machine-B-account-of-B-S1', '--agents', 'off')
foreach ($x in $argv) { if ($x -match '\s') { throw "a part of the line holds a space: $x" } }
# the three inputs are those of run (a)'s own command lines (the copy holds no command.jsonl, so
# the loop's own tie check has nothing to compare; review, should-fix 5)
$c0 = (Get-Content -Encoding UTF8 -LiteralPath "$src\command.jsonl" | Where-Object { $_.Trim() } | Select-Object -First 1) | ConvertFrom-Json
if ($argv[4] -cne '--image' -or $argv[6] -cne '--answers' -or $argv[8] -cne '--settings') { throw 'the line: the inputs are not where this check reads them' }
$ins = @{ image_sha256 = $argv[5]; answers_sha256 = $argv[7]; settings_sha256 = $argv[9] }
foreach ($k in $ins.Keys) { if ((Sha $ins[$k]) -ne [string]$c0.$k) { throw "input ${k}: not run (a)'s" } }
Say "inputs: the image, the answers and the settings each equal to run (a)'s command line (image_sha256, answers_sha256, settings_sha256)"
Say ("the line: $py " + ($argv -join ' '))
$before = Hysys
Say ("AspenHysys.exe before: " + $(if ($before.Count) { $before -join ', ' } else { 'none' }))
Push-Location $code
try {
    $env:PYTHONPATH = $code; $env:PYTHONIOENCODING = 'utf-8'; $env:PYTHONDONTWRITEBYTECODE = '1'
    Remove-Item Env:S2S_LOOP_CALL_LIMIT -ErrorAction SilentlyContinue
    $t0 = (Get-Date).ToUniversalTime().ToString('HH:mm:ss')
    $p = Start-Process -FilePath $py -ArgumentList $argv -WorkingDirectory $code -NoNewWindow -PassThru -RedirectStandardOutput "$logs\loop.out.txt" -RedirectStandardError "$logs\loop.err.txt"
    $null = $p.Handle
    $p.WaitForExit()
    $x = $p.ExitCode
    Say ("stage loop: $t0 to " + (Get-Date).ToUniversalTime().ToString('HH:mm:ss') + " UTC, exit $x")
} finally {
    Pop-Location
}
foreach ($f in @("$logs\loop.out.txt", "$logs\loop.err.txt")) {
    if (Test-Path -LiteralPath $f) { Get-Content -Encoding UTF8 -LiteralPath $f | Select-Object -Last 8 | ForEach-Object { Say ("  " + (Split-Path -Leaf $f) + ": $_") } }
}

# what the forced deadline did (each line read alone, so that the summary below always runs;
# review, should-fix 3)
$ev = @()
$bad = 0
if (Test-Path -LiteralPath "$run\spec_loop_log.jsonl") {
    foreach ($l in @(Get-Content -Encoding UTF8 -LiteralPath "$run\spec_loop_log.jsonl")) {
        if (-not $l.Trim()) { continue }
        try { $ev += ($l | ConvertFrom-Json) } catch { $bad += 1 }
    }
} else { Say 'spec_loop_log.jsonl: not there' }
if ($bad) { Say "spec_loop_log.jsonl: $bad lines not read as JSON" }
$names = @('marker_written', 'wall_deadline_armed', 'start', 'start_timeout', 'start_failed', 'open', 'refused', 'named_stop', 'free_rounds_stop', 'loop_unsolved', 'loop_end', 'stage_error', 'quit_failed', 'wall_deadline', 'wall_deadline_error', 'wall_kill_tree', 'wall_kill_looks', 'wall_kill_failed', 'wall_kill', 'protected_after', 'marker_kept', 'marker_removed', 'exit', 'end')
foreach ($e in $ev) {
    $k = [string]$e.event
    if ($names -contains $k) {
        $j = [string]($e | Select-Object -Property * -ExcludeProperty utc, event | ConvertTo-Json -Compress -Depth 4)
        if ($j.Length -gt 300) { $j = $j.Substring(0, 300) + '...' }
        Say ("  event " + $e.utc + " " + $k + " " + $j)
    }
}
$others = @($ev | ForEach-Object { [string]$_.event } | Where-Object { $names -notcontains $_ } | Sort-Object -Unique)
Say ("  other events (names only): " + $(if ($others.Count) { $others -join ', ' } else { 'none' }))
$started = @($ev | Where-Object { $_.event -eq 'start' -and $null -ne $_.pid } | ForEach-Object { [int]$_.pid })
$kills = @($ev | Where-Object { $_.event -eq 'wall_kill' })
$killed = @($kills | Where-Object { $null -ne $_.pid } | ForEach-Object { [int]$_.pid })
$walls = @($ev | Where-Object { $_.event -eq 'wall_deadline' })
$clean = ($kills.Count -eq 1 -and $kills[0].killed -eq $true -and $kills[0].gone -eq $true -and $walls.Count -eq 1 -and $walls[0].start_pending -eq $false)
$writes = @(Get-ChildItem -LiteralPath "$run\loop" -Recurse -Filter 'write_log.jsonl' -ErrorAction SilentlyContinue)
Say "write_log.jsonl files under loop\: $($writes.Count) (none expected: the wall fires before round 0)"
# the build that ran (review, should-fix 4)
$cmd = $null
if (Test-Path -LiteralPath "$run\command.jsonl") { $cmd = (Get-Content -Encoding UTF8 -LiteralPath "$run\command.jsonl" | Where-Object { $_.Trim() } | Select-Object -Last 1) | ConvertFrom-Json }
$fromCode = ($null -ne $cmd -and ([string]$cmd.sketch2sim_file).StartsWith("$code\", [System.StringComparison]::OrdinalIgnoreCase))
$built = ($null -ne $cmd -and [string]$cmd.stage -ceq 'loop' -and [string]$cmd.commit -ceq $build -and $fromCode)
Say ("command.jsonl: " + $(if ($null -eq $cmd) { 'not there' } else { "stage $($cmd.stage), commit $($cmd.commit), sketch2sim from the code folder: $fromCode" }))
$after = Hysys
$mk = @(Get-ChildItem -Path "$root\logs\notes_*\HYSYS_IN_USE_*.md" -ErrorAction SilentlyContinue).Count
Say ("the session's HYSYS started: " + ($started -join ', ') + "; ended by the wall: " + ($killed -join ', ') + "; killed and gone true, no start pending: $clean; hysys_left.json: " + (Test-Path -LiteralPath "$run\hysys_left.json") + "; markers after: $mk; AspenHysys.exe after: " + $(if ($after.Count) { $after -join ', ' } else { 'none' }))
if ($x -eq 11 -and $built -and $clean -and $started.Count -eq 1 -and $killed.Count -eq 1 -and $started[0] -eq $killed[0] -and -not (Test-Path -LiteralPath "$run\hysys_left.json") -and $mk -eq 0 -and $after.Count -eq 0) { Say 'P4: the forced deadline ended only the HYSYS that the session started (exit 11)' } else { Say 'P4: NOT as P4 asks: read the events above' }
Say "git status --porcelain of ${code}: $(@(git -C $code status --porcelain).Count) lines; HEAD $(git -C $code rev-parse HEAD)"
