# show_runs.ps1: shows where every run of this clone stands, read-only (amendment 217, 217.2,
# item 6). For Windows PowerShell 5.1. Start it from any folder, at any time, also while a run goes:
#
#   .\case_studies\show_runs.ps1                         every run folder of this clone's runs folder
#   .\case_studies\show_runs.ps1 -Name 'Test1_*'         the run folders whose names fit the pattern
#   .\case_studies\show_runs.ps1 -Runs D:\other\runs     another runs folder
#
#   -Runs FOLDER    default: the runs folder of this clone (the folder above this script's own folder)
#   -Name PATTERN   default: every folder that holds run_case_log.jsonl and whose name does not begin
#                   with _; with a pattern, the folders that fit it and hold run_case_log.jsonl
#
# For each run folder it prints: the name; the case; chain or search (the last start row's
# search_only); RUNNING when the last start row has no end row after it and its process (a Python)
# lives, "no end row and the process is gone" when it has none and no such process lives, ended
# otherwise; the stage of the last stage_deadline row of that command and its time; the ended stages
# with their exit codes; the exits of the end rows; the search's rows so far; whether a stop record
# stands; and the level of level.json where that file exists. It writes nothing and starts nothing.
param(
    [string]$Runs = '',
    [string]$Name = ''
)
$ErrorActionPreference = 'Stop'
$ProgressPreference = 'SilentlyContinue'

# ---- shared reading of the run records: begin (the same text in run_case_study.ps1 and show_runs.ps1; tests\optim\test_case_study_scripts.py holds the two equal) ----
# The chain command's own records in a run folder (tools\sprint\run_case.py, its usage text):
#   run_case_log.jsonl  a row "event": "start" (with "search_only" and "pid") when a command has taken the
#                       folder; a row "event": "stage_deadline" (with "stage") when a stage starts, also for
#                       the inner steps loader (of checks) and reviewer (of accept); a row "event": "end"
#                       (with "exit") when the command ends with its records;
#   status.jsonl        one row (with "stage", "start", "end", "exit_code") when a stage has ended;
#   search\...\evaluations.jsonl  the search's ledger, one row per line.
# Every file is opened for reading only and with sharing, so that the chain's own writes and its lock
# on run_case_log.jsonl (one byte at LOCK_AT, far beyond the end of the file) are not disturbed. A row
# that is no JSON is skipped; a last row without its newline is left for the next read.
$StageNames = @('checks', 'fork', 'basis', 'd0', 'loop', 'accept', 'export', 'dry_run', 'search', 'audit')
$StageWords = @{
    'checks'  = 'Checking the drawing, the user sheet and the drawing record'
    'fork'    = 'Reading the drawing and building the first flowsheet'
    'basis'   = 'The basis agent sets the basis of the case'
    'd0'      = 'Completing the flowsheet in HYSYS'
    'loop'    = 'The builder agent writes the operating values, round by round'
    'accept'  = 'Checking the built case; the reviewer agent comments'
    'export'  = 'Writing the base folder'
    'dry_run' = 'Checking the base folder'
    'search'  = 'Searching the design space'
    'audit'   = 'Auditing the run folder'
}
$InnerSteps = @{ 'loader' = 'checks'; 'reviewer' = 'accept' }
$SearchBudget = 220

function Get-Stamp {
    return (Get-Date).ToUniversalTime().ToString('yyyy-MM-dd HH:mm:ss')
}

function Get-Field($Row, [string]$Name) {
    if ($null -eq $Row) { return $null }
    $property = $Row.PSObject.Properties[$Name]
    if ($null -eq $property) { return $null }
    return $property.Value
}

function ConvertTo-Utc($Value) {
    if ($null -eq $Value) { return $null }
    if ($Value -is [DateTime]) { return $Value.ToUniversalTime() }
    $styles = [System.Globalization.DateTimeStyles]::AdjustToUniversal -bor [System.Globalization.DateTimeStyles]::AssumeUniversal
    $parsed = [DateTime]::MinValue
    if ([DateTime]::TryParse([string]$Value, [System.Globalization.CultureInfo]::InvariantCulture, $styles, [ref]$parsed)) {
        return $parsed
    }
    return $null
}

function Format-Utc($Value) {
    $time = ConvertTo-Utc $Value
    if ($null -eq $time) { return 'an unknown time' }
    return $time.ToString('yyyy-MM-dd HH:mm:ss') + ' UTC'
}

function Format-Span([double]$Seconds) {
    if ($Seconds -lt 0) { $Seconds = 0 }
    $whole = [long][Math]::Floor($Seconds)
    if ($whole -lt 60) { return "$whole s" }
    if ($whole -lt 3600) { return ('{0} min {1:00} s' -f [long][Math]::Floor($whole / 60), ($whole % 60)) }
    return ('{0} h {1:00} min' -f [long][Math]::Floor($whole / 3600), [long][Math]::Floor(($whole % 3600) / 60))
}

function Get-StageLabel([string]$Stage, [bool]$SearchLine) {
    # [N/10 stage] in the parent project's form; the audit that ends line 1 has no number
    $at = [Array]::IndexOf($StageNames, $Stage)
    if ($at -lt 0) { return '[' + $Stage + ']' }
    if ($Stage -eq 'audit' -and -not $SearchLine) { return '[audit]' }
    return '[' + ($at + 1) + '/10 ' + $Stage + ']'
}

function Read-SharedBytes([string]$Path, [long]$Offset) {
    # the bytes of a file from $Offset to its end, read with sharing; $null when there are none
    if (-not [System.IO.File]::Exists($Path)) { return $null }
    $stream = $null
    try {
        $share = [System.IO.FileShare]::ReadWrite -bor [System.IO.FileShare]::Delete
        $stream = New-Object System.IO.FileStream -ArgumentList $Path, ([System.IO.FileMode]::Open), ([System.IO.FileAccess]::Read), $share
        $length = $stream.Length
        if ($length -le $Offset) { return $null }
        [void]$stream.Seek($Offset, [System.IO.SeekOrigin]::Begin)
        $bytes = New-Object byte[] ([int]($length - $Offset))
        $read = 0
        while ($read -lt $bytes.Length) {
            $got = $stream.Read($bytes, $read, $bytes.Length - $read)
            if ($got -le 0) { break }
            $read += $got
        }
        if ($read -lt $bytes.Length) { return $null }
        return , $bytes
    } catch {
        return $null
    } finally {
        if ($null -ne $stream) { $stream.Dispose() }
    }
}

function Read-JsonRows([string]$Path, [long]$Offset) {
    # the complete rows of a .jsonl file from byte $Offset on, and the offset after the last of them
    $result = @{ Rows = @(); Offset = $Offset }
    $bytes = Read-SharedBytes $Path $Offset
    if ($null -eq $bytes) { return $result }
    $last = $bytes.Length - 1
    while ($last -ge 0 -and $bytes[$last] -ne 10) { $last-- }
    if ($last -lt 0) { return $result }
    $rows = New-Object System.Collections.ArrayList
    foreach ($line in [System.Text.Encoding]::UTF8.GetString($bytes, 0, $last + 1).Split([char]10)) {
        $text = $line.Trim()
        if ($text.Length -eq 0) { continue }
        $row = $null
        try { $row = ConvertFrom-Json -InputObject $text } catch { continue }
        if ($row -is [System.Management.Automation.PSCustomObject]) { [void]$rows.Add($row) }
    }
    $result.Rows = $rows.ToArray()
    $result.Offset = $Offset + $last + 1
    return $result
}

function Get-SearchRows([string]$RunFolder) {
    # the rows written so far of the search's ledger, the newest evaluations.jsonl under the run
    # folder's search folder; $null when the run folder holds no search folder
    $folder = Join-Path $RunFolder 'search'
    if (-not [System.IO.Directory]::Exists($folder)) { return $null }
    $ledgers = @(Get-ChildItem -LiteralPath $folder -Recurse -File -Filter 'evaluations.jsonl' -ErrorAction SilentlyContinue |
        Where-Object { $_.Name -eq 'evaluations.jsonl' } | Sort-Object LastWriteTimeUtc)
    if ($ledgers.Count -eq 0) { return 0 }
    return @((Read-JsonRows $ledgers[-1].FullName 0).Rows).Count
}

function Get-LoopRounds([string]$RunFolder) {
    # the rows of the newest loop\<run id>\rounds.jsonl (cheap to read); $null when there is none
    $folder = Join-Path $RunFolder 'loop'
    if (-not [System.IO.Directory]::Exists($folder)) { return $null }
    $files = @(Get-ChildItem -LiteralPath $folder -Directory -ErrorAction SilentlyContinue |
        ForEach-Object { Join-Path $_.FullName 'rounds.jsonl' } |
        Where-Object { [System.IO.File]::Exists($_) } |
        Sort-Object { [System.IO.File]::GetLastWriteTimeUtc($_) })
    if ($files.Count -eq 0) { return $null }
    return @((Read-JsonRows $files[-1] 0).Rows).Count
}
# ---- shared reading of the run records: end ----

function Read-SharedText([string]$Path) {
    $bytes = Read-SharedBytes $Path 0
    if ($null -eq $bytes) { return $null }
    return [System.Text.Encoding]::UTF8.GetString($bytes)
}

function Test-Alive($ProcessId) {
    $id = 0
    if ($null -eq $ProcessId -or -not [int]::TryParse([string]$ProcessId, [ref]$id)) { return $false }
    $process = Get-Process -Id $id -ErrorAction SilentlyContinue
    if ($null -eq $process) { return $false }
    return ($process.ProcessName -like 'python*')
}

function Show-Run($Folder) {
    $path = $Folder.FullName
    $log = @((Read-JsonRows (Join-Path $path 'run_case_log.jsonl') 0).Rows)
    $status = @((Read-JsonRows (Join-Path $path 'status.jsonl') 0).Rows)
    $lastStart = -1
    for ($i = 0; $i -lt $log.Count; $i++) {
        if ((Get-Field $log[$i] 'event') -eq 'start') { $lastStart = $i }
    }
    $caseText = 'unknown'
    $lineText = 'unknown'
    $stateText = 'no start row'
    $searchLine = $false
    $stageRow = $null
    $hasEnd = $false
    if ($lastStart -ge 0) {
        $startRow = $log[$lastStart]
        $caseText = [string](Get-Field $startRow 'case')
        $searchLine = ((Get-Field $startRow 'search_only') -eq $true)
        $lineText = 'chain'
        if ($searchLine) { $lineText = 'search' }
        for ($i = $lastStart + 1; $i -lt $log.Count; $i++) {
            $what = Get-Field $log[$i] 'event'
            if ($what -eq 'end') { $hasEnd = $true }
            if ($what -eq 'stage_deadline' -and -not $InnerSteps.ContainsKey([string](Get-Field $log[$i] 'stage'))) { $stageRow = $log[$i] }
        }
        $processId = Get-Field $startRow 'pid'
        if ($hasEnd) {
            $stateText = 'ended'
        } elseif (Test-Alive $processId) {
            $stateText = 'RUNNING (process ' + $processId + ')'
        } else {
            $stateText = 'no end row and the process is gone (process ' + $processId + ')'
        }
    }
    Write-Output ($Folder.Name + ' ; case ' + $caseText + ' ; ' + $lineText + ' ; ' + $stateText)
    $stageText = 'none yet'
    if ($null -ne $stageRow) {
        $stage = [string](Get-Field $stageRow 'stage')
        $stageText = (Get-StageLabel $stage $searchLine) + ' since ' + (Format-Utc (Get-Field $stageRow 'utc'))
        if ($stage -eq 'loop' -and -not $hasEnd) {
            $rounds = Get-LoopRounds $path
            if ($null -ne $rounds) { $stageText += ' ; rows in rounds.jsonl: ' + $rounds }
        }
    }
    Write-Output ('    stage: ' + $stageText)
    $ended = @($status | ForEach-Object {
            $code = Get-Field $_ 'exit_code'
            $codeText = 'none'
            if ($null -ne $code) { $codeText = [string]$code }
            ([string](Get-Field $_ 'stage')) + ' ' + $codeText
        })
    $endedText = 'none'
    if ($ended.Count -gt 0) { $endedText = $ended -join ', ' }
    Write-Output ('    ended stages: ' + $endedText)
    $exits = @($log | Where-Object { (Get-Field $_ 'event') -eq 'end' } | ForEach-Object {
            $value = Get-Field $_ 'exit'
            if ($null -eq $value) { 'none (an interrupt at ' + (Get-Field $_ 'interrupted') + ')' } else { [string]$value }
        })
    $exitText = 'none'
    if ($exits.Count -gt 0) { $exitText = 'exit ' + ($exits -join ', ') }
    Write-Output ('    end rows: ' + $exitText)
    $rows = Get-SearchRows $path
    $rowsText = 'none'
    if ($null -ne $rows) { $rowsText = [string]$rows + ' of the budget of ' + $SearchBudget }
    Write-Output ('    search rows: ' + $rowsText)
    $stopText = 'none'
    if ([System.IO.File]::Exists((Join-Path $path 'stop_record_public.json')) -or [System.IO.File]::Exists((Join-Path $path 'stop_record.json'))) {
        $stopText = 'stands'
    }
    Write-Output ('    stop record: ' + $stopText)
    $levelText = 'no level.json'
    $levelPath = Join-Path $path 'level.json'
    if ([System.IO.File]::Exists($levelPath)) {
        $levelText = 'level.json does not parse'
        $raw = Read-SharedText $levelPath
        if ($null -ne $raw) {
            try {
                $level = Get-Field (ConvertFrom-Json -InputObject $raw) 'level'
                $levelText = 'null'
                if ($null -ne $level) { $levelText = [string]$level }
            } catch {
                $levelText = 'level.json does not parse'
            }
        }
    }
    Write-Output ('    level: ' + $levelText)
}

$Root = Split-Path -Parent $PSScriptRoot
if (-not $Runs) { $Runs = Join-Path $Root 'runs' }
$RunsFull = $ExecutionContext.SessionState.Path.GetUnresolvedProviderPathFromPSPath($Runs)
Write-Output ('show_runs ' + (Get-Stamp) + ' UTC ; runs folder ' + $RunsFull)
if (-not [System.IO.Directory]::Exists($RunsFull)) {
    Write-Output 'no such folder'
    exit 2
}
$folders = @(Get-ChildItem -LiteralPath $RunsFull -Directory | Where-Object {
        [System.IO.File]::Exists((Join-Path $_.FullName 'run_case_log.jsonl')) -and
        ((-not $Name -and -not $_.Name.StartsWith('_')) -or ($Name -and $_.Name -like $Name))
    } | Sort-Object Name)
if ($folders.Count -eq 0) {
    Write-Output 'no run folder'
    exit 0
}
foreach ($folder in $folders) { Show-Run $folder }
exit 0
