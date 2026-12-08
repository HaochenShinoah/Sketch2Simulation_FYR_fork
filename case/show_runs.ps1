# show_runs.ps1: shows where every run of this clone stands, read-only (amendment 217, 217.2,
# item 6, with the advising session's points of 7 December). For Windows PowerShell 5.1. Start it
# from the root of the clone, at any time, also while a run goes:
#
#   powershell -NoProfile -ExecutionPolicy Bypass -File case_studies\show_runs.ps1
#   powershell -NoProfile -ExecutionPolicy Bypass -File case_studies\show_runs.ps1 -Name Test1_*
#   powershell -NoProfile -ExecutionPolicy Bypass -File case_studies\show_runs.ps1 -Runs D:\other\runs
#
#   -Runs FOLDER    default: the runs folder of this clone (the folder above this script's own folder)
#   -Name PATTERN   default: every folder that holds run_case_log.jsonl; with a pattern, the folders
#                   that fit it and hold run_case_log.jsonl
#   A closed run folder, whose name begins with _, a_test, new_test or c_test (the names that the run
#   script refuses), is skipped by its name alone, also where -Name fits it: nothing in it is opened.
#   A -Runs that names such a folder, or a folder inside one of the clone's runs folder, is refused
#   with exit 2.
#
# For each run folder it prints: the name; the case; build or search (the last start row's
# search_only); ended when the last start row has its end row after it, RUNNING when it has none and
# the start row's process lives (a process named python whose start time is not later than 5 s after
# the start row and not earlier than 5 min before it), "no end row and the process is gone"
# otherwise; the last stage that command started, and its time; the stages that command ended
# (the status rows whose end is not before its start row; "not started" where a row has
# "child_started" false, or no exit code and "child_started" not true; "no exit code" for a child
# that ran and gave none); the end rows; the search's budgeted solves (in the ledger of that
# command's search row, else the newest by name); whether stop_record_public.json stands, and the
# names of the folders search_stopped_N; the level of level.json and the level of line 1
# (attempt_level.json), where each stands. It opens every file for reading only, with sharing, and
# writes nothing and starts nothing.
param(
    [string]$Runs = '',
    [string]$Name = ''
)
$ErrorActionPreference = 'Stop'
$ProgressPreference = 'SilentlyContinue'

# ---- shared reading of the run records: begin (the same text in run_case_study.ps1 and show_runs.ps1; tests\optim\test_case_study_scripts.py holds the two equal) ----
# The chain command's own records in a run folder (tools\sprint\run_case.py, its usage text):
#   run_case_log.jsonl  a row "event": "start" (with "search_only", "pid" and "utc") when a command has
#                       taken the folder; a row "event": "stage_deadline" (with "stage") when a stage
#                       starts, also for the inner steps loader (of checks) and reviewer (of accept);
#                       a row "event": "interrupted" (with "at") after one Ctrl+C; a row "event": "end"
#                       (with "exit", null after an interrupt, and "interrupted") when the command ends
#                       with its records. A refused command writes no row.
#   status.jsonl        one row (with "stage", "start", "end", "exit_code", "timed_out",
#                       "child_started", and "interrupted" after one Ctrl+C) when a stage has ended;
#                       the row of checks holds the workbook check's own code, not the stage's verdict.
#   search\<chain run id>\search\<search id>\evaluations.jsonl  the search's ledger, one row per
#                       solve; the budget counts the rows whose origin is base, screening, init,
#                       backbone or densify.
#   loop\<run id>\rounds.jsonl  one row per round action, with round and part.
#   level.json          the key level of the last command that ended; when line 2 starts, the chain
#                       keeps line 1's level.json as attempt_level.json (line 1 level), and line 2
#                       writes a new level.json at its end.
# Every file is opened for reading only, through a FileStream with sharing (ReadWrite and Delete),
# so that the chain's own writes and its lock on run_case_log.jsonl (one byte at LOCK_AT, far beyond
# the end of the file) are not disturbed; a .jsonl file is read from a kept byte place, in whole
# lines only (a last row without its newline is left for the next read), and a row that is no JSON
# is skipped.
$StageNames = @('checks', 'fork', 'basis', 'd0', 'loop', 'accept', 'export', 'dry_run', 'search', 'audit')
$StageWords = @{
    'checks'  = 'Checking the drawing, sheets and workbook'
    'fork'    = 'Reading the drawing and building the first flowsheet'
    'basis'   = 'Writing the design basis from the user sheet'
    'd0'      = 'Completing the flowsheet in HYSYS (D0)'
    'loop'    = 'Building the case to meet the product claim'
    'accept'  = 'Checking the built case; the reviewer comments'
    'export'  = 'Writing the base folder for the search'
    'dry_run' = 'Checking the base folder, no HYSYS'
    'search'  = 'Searching designs, then the front and report'
    'audit'   = 'Auditing the run folder and writing the level'
}
$InnerSteps = @{ 'loader' = 'checks'; 'reviewer' = 'accept' }
$ClosedPrefixes = @('_', 'a_test', 'new_test', 'c_test')
$SearchBudget = 220
$BudgetOrigins = @('base', 'screening', 'init', 'backbone', 'densify')
# the names that the window and the table show (amendment 236, 236.4): a stage by its shown name, a
# phase by its shown word, where the table holds its key; every value that is stored, compared or
# passed on stays the key
$ShownStages = @{ 'fork' = 'Sketch2Simulation Pipeline' }
$ShownPhases = @{
    'screening' = 'Morris Screening'
    'init'      = 'Sobol'' Sequence'
    'backbone'  = 'COBYQA'
    'densify'   = 'Bayesian Optimisation'
}
$Invariant = [System.Globalization.CultureInfo]::InvariantCulture

function Get-Stamp {
    return [DateTime]::UtcNow.ToString('yyyy-MM-dd HH:mm:ss', $Invariant)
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
    if ([DateTime]::TryParse([string]$Value, $Invariant, $styles, [ref]$parsed)) { return $parsed }
    return $null
}

function Format-Utc($Value) {
    $time = ConvertTo-Utc $Value
    if ($null -eq $time) { return 'an unknown time' }
    return $time.ToString('yyyy-MM-dd HH:mm:ss', $Invariant) + ' UTC'
}

function Format-Span([double]$Seconds) {
    # 10m09s below an hour, 7h12m from an hour on
    if ($Seconds -lt 0) { $Seconds = 0 }
    $whole = [long][Math]::Floor($Seconds)
    if ($whole -lt 3600) {
        return ([long][Math]::Floor($whole / 60)).ToString($Invariant) + 'm' + ($whole % 60).ToString('00', $Invariant) + 's'
    }
    return ([long][Math]::Floor($whole / 3600)).ToString($Invariant) + 'h' + ([long][Math]::Floor(($whole % 3600) / 60)).ToString('00', $Invariant) + 'm'
}

function Format-Minutes([double]$Seconds) {
    # 41 min below an hour, 7 h 12 min from an hour on
    if ($Seconds -lt 0) { $Seconds = 0 }
    $minutes = [long][Math]::Floor($Seconds / 60)
    if ($minutes -lt 60) { return $minutes.ToString($Invariant) + ' min' }
    return ([long][Math]::Floor($minutes / 60)).ToString($Invariant) + ' h ' + ($minutes % 60).ToString($Invariant) + ' min'
}

function Get-ShownStage([string]$Stage) {
    # the shown name of a stage where $ShownStages holds it, else the text itself (also an empty one)
    if ($ShownStages.ContainsKey($Stage)) { return $ShownStages[$Stage] }
    return $Stage
}

function Get-StageLabel([string]$Stage, [bool]$SearchLine) {
    # [N/10 stage]: a stage keeps its place among the ten in both lines; the audit that ends line 1 has no number
    $at = [Array]::IndexOf($StageNames, $Stage)
    if ($at -lt 0) { return '[' + $Stage + ']' }
    if ($Stage -eq 'audit' -and -not $SearchLine) { return '[audit]' }
    return '[' + ($at + 1) + '/10 ' + (Get-ShownStage $Stage) + ']'
}

function Test-NotStarted($Row) {
    # a status row whose stage's child did not start: "child_started" false, or no exit code where
    # "child_started" is not true (a child that the chain ended at its deadline and that gave no code
    # within the chain's wait ran: its row reads as failed by its deadline)
    $started = Get-Field $Row 'child_started'
    return ($started -eq $false -or ($null -eq (Get-Field $Row 'exit_code') -and $started -ne $true))
}

function Open-Shared([string]$Path) {
    $share = [System.IO.FileShare]::ReadWrite -bor [System.IO.FileShare]::Delete
    return New-Object System.IO.FileStream -ArgumentList $Path, ([System.IO.FileMode]::Open), ([System.IO.FileAccess]::Read), $share
}

function Get-SharedLength([string]$Path) {
    # the length of a file as an open handle gives it (0 when the file does not stand)
    if (-not [System.IO.File]::Exists($Path)) { return [long]0 }
    $stream = $null
    try {
        $stream = Open-Shared $Path
        return [long]$stream.Length
    } catch {
        return [long]0
    } finally {
        if ($null -ne $stream) { $stream.Dispose() }
    }
}

function Read-SharedText([string]$Path) {
    # the whole text of a small file (UTF-8), or $null
    if (-not [System.IO.File]::Exists($Path)) { return $null }
    $stream = $null
    try {
        $stream = Open-Shared $Path
        $reader = New-Object System.IO.StreamReader -ArgumentList $stream, ([System.Text.Encoding]::UTF8)
        return $reader.ReadToEnd()
    } catch {
        return $null
    } finally {
        if ($null -ne $stream) { $stream.Dispose() }
    }
}

function Read-CompleteLines([string]$Path, [long]$Offset) {
    # the complete lines of a file from byte $Offset on, in the file's order, and the byte place after
    # the last of them (as Read-NewLines of the readers' skeleton reads them)
    $result = @{ Lines = @(); Offset = $Offset }
    if (-not [System.IO.File]::Exists($Path)) { return $result }
    $stream = $null
    $buffer = $null
    $count = 0
    try {
        $stream = Open-Shared $Path
        if ($stream.Length -lt $Offset) { $Offset = [long]0 }
        [void]$stream.Seek($Offset, [System.IO.SeekOrigin]::Begin)
        $buffer = New-Object byte[] ([int]($stream.Length - $Offset))
        while ($count -lt $buffer.Length) {
            $got = $stream.Read($buffer, $count, $buffer.Length - $count)
            if ($got -le 0) { break }
            $count += $got
        }
    } catch {
        return $result
    } finally {
        if ($null -ne $stream) { $stream.Dispose() }
    }
    $result.Offset = $Offset
    if ($count -eq 0) { return $result }
    $last = [Array]::LastIndexOf($buffer, [byte]10, $count - 1)
    if ($last -lt 0) { return $result }
    $result.Lines = @([System.Text.Encoding]::UTF8.GetString($buffer, 0, $last + 1) -split "`r?`n" |
        Where-Object { $_.Trim().Length -gt 0 })
    $result.Offset = $Offset + $last + 1
    return $result
}

function Read-JsonRows([string]$Path, [long]$Offset) {
    # the complete rows of a .jsonl file from byte $Offset on, and the byte place after the last of
    # them; a row that is no JSON object is skipped
    $got = Read-CompleteLines $Path $Offset
    $rows = New-Object System.Collections.ArrayList
    foreach ($line in @($got.Lines)) {
        $row = $null
        try { $row = ConvertFrom-Json -InputObject $line } catch { continue }
        if ($row -is [System.Management.Automation.PSCustomObject]) { [void]$rows.Add($row) }
    }
    return @{ Rows = $rows.ToArray(); Offset = $got.Offset }
}

function Get-Newest([string[]]$Paths) {
    # the last of the paths by name (ordinal), or $null
    if ($null -eq $Paths -or $Paths.Count -eq 0) { return $null }
    $sorted = [string[]]@($Paths)
    [Array]::Sort($sorted, [System.StringComparer]::Ordinal)
    return $sorted[$sorted.Count - 1]
}

function Test-ClosedName([string]$Name) {
    # a run name that begins with _, a_test, new_test or c_test (in any case) belongs to a closed run
    # folder: the run script refuses it and show_runs.ps1 never opens such a folder
    foreach ($prefix in $ClosedPrefixes) {
        if ($Name.StartsWith($prefix, [System.StringComparison]::OrdinalIgnoreCase)) { return $prefix }
    }
    return $null
}

function Get-LevelText([string]$Path) {
    # the key level of a level file (level.json, attempt_level.json), or what keeps it from being read
    $leaf = [System.IO.Path]::GetFileName($Path)
    $raw = Read-SharedText $Path
    if ($null -eq $raw) { return $leaf + ' cannot be read' }
    $parsed = $null
    try {
        $parsed = ConvertFrom-Json -InputObject $raw
    } catch {
        return $leaf + ' does not parse'
    }
    $level = Get-Field $parsed 'level'
    if ($null -eq $level) { return 'null' }
    return [string]$level
}

function Get-SearchState([string]$RunFolder, $RunId) {
    # the search's ledger RUN\search\<launcher>\search\<search id>\evaluations.jsonl: the launcher is
    # the run_id of the last search row of status.jsonl where one stands, else the newest folder under
    # RUN\search by name (the names begin with a UTC time stamp); the search id is the newest by name.
    # The budgeted solves recorded so far and the phase (the origin of the newest budgeted row).
    $state = @{ Ledger = $null; Budgeted = 0; Phase = $null }
    $top = Join-Path $RunFolder 'search'
    if (-not [System.IO.Directory]::Exists($top)) { return $state }
    $launcher = $null
    $named = [string]$RunId
    if ($named -match '^[A-Za-z0-9_.-]+$' -and $named -notmatch '^\.+$' -and [System.IO.Directory]::Exists((Join-Path $top $named))) {
        $launcher = Join-Path $top $named
    } else {
        $launcher = Get-Newest ([string[]]@(Get-ChildItem -LiteralPath $top -Directory -ErrorAction SilentlyContinue | ForEach-Object { $_.FullName }))
    }
    if ($null -eq $launcher) { return $state }
    $inner = Join-Path $launcher 'search'
    if (-not [System.IO.Directory]::Exists($inner)) { return $state }
    $found = @(Get-ChildItem -LiteralPath $inner -Directory -ErrorAction SilentlyContinue |
        ForEach-Object { Join-Path $_.FullName 'evaluations.jsonl' } |
        Where-Object { [System.IO.File]::Exists($_) })
    $state.Ledger = Get-Newest ([string[]]$found)
    if ($null -eq $state.Ledger) { return $state }
    # each row is read whole as JSON into a dictionary that keeps keys that differ only in case:
    # in PowerShell 5.1 by the serializer of .NET (its ConvertFrom-Json refuses such a row), from
    # PowerShell 6 on by ConvertFrom-Json -AsHashtable; a line that is no JSON object is not counted,
    # and the phase is the origin of the newest budgeted row (the check rows verify, eps_pair and
    # drift_check name no phase)
    $serializer = $null
    if ($PSVersionTable.PSVersion.Major -lt 6) {
        Add-Type -AssemblyName System.Web.Extensions
        $serializer = New-Object System.Web.Script.Serialization.JavaScriptSerializer
        $serializer.MaxJsonLength = [int]::MaxValue
    }
    foreach ($line in @((Read-CompleteLines $state.Ledger 0).Lines)) {
        $row = $null
        try {
            if ($null -ne $serializer) {
                $row = $serializer.DeserializeObject($line)
            } else {
                $row = ConvertFrom-Json -InputObject $line -AsHashtable
            }
        } catch {
            continue
        }
        if ($row -isnot [System.Collections.IDictionary] -or -not $row.ContainsKey('origin')) { continue }
        $origin = [string]$row['origin']
        if ($BudgetOrigins -contains $origin) {
            $state.Budgeted++
            $state.Phase = $origin
        }
    }
    return $state
}

function Format-SearchState($State) {
    if ($null -eq $State.Ledger) { return 'no solve recorded yet (preparing)' }
    $text = ([string]$State.Budgeted) + ' of ' + $SearchBudget + ' budgeted solves done'
    if ($State.Phase) {
        $phase = $State.Phase
        if ($ShownPhases.ContainsKey($phase)) { $phase = $ShownPhases[$phase] }
        $text += ', phase: ' + $phase
    }
    return $text
}

function Get-LoopState([string]$RunFolder) {
    # the round and the part of the last row of the newest loop\*\rounds.jsonl by name, or $null
    $top = Join-Path $RunFolder 'loop'
    if (-not [System.IO.Directory]::Exists($top)) { return $null }
    $files = @(Get-ChildItem -LiteralPath $top -Directory -ErrorAction SilentlyContinue |
        ForEach-Object { Join-Path $_.FullName 'rounds.jsonl' } |
        Where-Object { [System.IO.File]::Exists($_) })
    $newest = Get-Newest ([string[]]$files)
    if ($null -eq $newest) { return $null }
    $rows = @((Read-JsonRows $newest 0).Rows)
    if ($rows.Count -eq 0) { return $null }
    $lastRow = $rows[$rows.Count - 1]
    $text = 'round ' + (Get-Field $lastRow 'round')
    $part = Get-Field $lastRow 'part'
    if ($null -ne $part) { $text += ', part ' + $part }
    return $text
}
# ---- shared reading of the run records: end ----

function Get-ProcessState($ProcessId, $StartUtc) {
    # running, unreadable (the process is a python but its start time cannot be read) or gone: a pid
    # that Windows gave again to another process is not taken for the run
    $id = 0
    if ($null -eq $ProcessId -or -not [int]::TryParse([string]$ProcessId, [ref]$id)) { return 'gone' }
    $process = Get-Process -Id $id -ErrorAction SilentlyContinue
    if ($null -eq $process -or $process.ProcessName -ne 'python') { return 'gone' }
    $began = $null
    try {
        $began = $process.StartTime.ToUniversalTime()
    } catch {
        return 'unreadable'
    }
    $at = ConvertTo-Utc $StartUtc
    if ($null -eq $at) { return 'unreadable' }
    if ($began -le $at.AddSeconds(5) -and $began -ge $at.AddMinutes(-5)) { return 'running' }
    return 'gone'
}

function Format-Ended($Row, [bool]$LaterStage, $EndRow) {
    $stage = [string](Get-Field $Row 'stage')
    if ((Get-Field $Row 'interrupted') -eq $true) { return (Get-ShownStage $stage) + ' interrupted' }
    if (Test-NotStarted $Row) { return (Get-ShownStage $stage) + ' not started' }
    if ($stage -eq 'checks') {
        # the row's code is the workbook check's own: the verdict comes from what follows it
        if ($LaterStage) { return 'checks passed' }
        if ($null -eq $EndRow) { return 'checks (no verdict yet)' }
        $exitValue = Get-Field $EndRow 'exit'
        if ($null -eq $exitValue) { return 'checks (the command was interrupted)' }
        if ([string]$exitValue -eq '0' -or [string]$exitValue -eq '7') { return 'checks passed' }
        if ([string]$exitValue -eq '3') { return 'checks FAILED (see answer_check.txt, freeze_check.txt)' }
        return 'checks FAILED (build exit ' + $exitValue + ')'
    }
    $code = Get-Field $Row 'exit_code'
    if ($null -eq $code) { $code = 'no exit code' }
    $text = (Get-ShownStage $stage) + ' ' + $code
    if ((Get-Field $Row 'timed_out') -eq $true) { $text += ' (timed out)' }
    if ($stage -eq 'accept') {
        $reviewer = Get-Field $Row 'reviewer_exit'
        if ($null -ne $reviewer) { $text += ' (reviewer exit ' + $reviewer + ')' }
    }
    return $text
}

function Get-StoppedSearches([string]$Path) {
    # the names of the folders search_stopped_N at the top of a run folder (a retried search leaves
    # them), by their number; nothing in them is opened
    $found = @(Get-ChildItem -LiteralPath $Path -Directory -ErrorAction SilentlyContinue |
        Where-Object { $_.Name -match '^search_stopped_[0-9]{1,9}$' } |
        Sort-Object { [long]$_.Name.Substring(15) } | ForEach-Object { $_.Name })
    return $found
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
    $endRow = $null
    $startUtc = $null
    $laterStage = $false
    if ($lastStart -ge 0) {
        $startRow = $log[$lastStart]
        $caseText = [string](Get-Field $startRow 'case')
        $searchLine = ((Get-Field $startRow 'search_only') -eq $true)
        $lineText = 'build'
        if ($searchLine) { $lineText = 'search' }
        $startUtc = ConvertTo-Utc (Get-Field $startRow 'utc')
        for ($i = $lastStart + 1; $i -lt $log.Count; $i++) {
            $what = Get-Field $log[$i] 'event'
            if ($what -eq 'end') { $endRow = $log[$i] }
            if ($what -eq 'stage_deadline') {
                $stage = [string](Get-Field $log[$i] 'stage')
                if (-not $InnerSteps.ContainsKey($stage)) {
                    $stageRow = $log[$i]
                    if ($stage -ne 'checks' -and $stage -ne 'audit') { $laterStage = $true }
                }
            }
        }
        $processId = Get-Field $startRow 'pid'
        if ($null -ne $endRow) {
            $stateText = 'ended'
        } else {
            $alive = Get-ProcessState $processId (Get-Field $startRow 'utc')
            if ($alive -eq 'running') {
                $stateText = 'RUNNING (process ' + $processId + ')'
            } elseif ($alive -eq 'unreadable') {
                $stateText = 'RUNNING (pid seen, start time unreadable)'
            } else {
                $stateText = 'no end row and the process is gone (process ' + $processId + ')'
            }
        }
    }
    Write-Host ($Folder.Name + ' ; case ' + $caseText + ' ; ' + $lineText + ' ; ' + $stateText)
    $stageText = 'none yet'
    if ($null -ne $stageRow) {
        $stage = [string](Get-Field $stageRow 'stage')
        $stageText = (Get-StageLabel $stage $searchLine) + ' since ' + (Format-Utc (Get-Field $stageRow 'utc'))
        if ($stage -eq 'loop' -and $null -eq $endRow) {
            $loopState = Get-LoopState $path
            if ($loopState) { $stageText += ' ; ' + $loopState }
        }
    }
    Write-Host ('    stage: ' + $stageText)
    $ended = New-Object System.Collections.ArrayList
    $searchRow = $null
    foreach ($row in $status) {
        if ($null -ne $startUtc) {
            $rowEnd = ConvertTo-Utc (Get-Field $row 'end')
            if ($null -eq $rowEnd -or $rowEnd -lt $startUtc) { continue }
        }
        if ((Get-Field $row 'stage') -eq 'search') { $searchRow = $row }
        [void]$ended.Add((Format-Ended $row $laterStage $endRow))
    }
    $endedText = 'none'
    if ($ended.Count -gt 0) { $endedText = $ended.ToArray() -join ', ' }
    Write-Host ('    ended stages: ' + $endedText)
    $exits = New-Object System.Collections.ArrayList
    foreach ($row in $log) {
        if ((Get-Field $row 'event') -ne 'end') { continue }
        $property = $row.PSObject.Properties['exit']
        if ($null -ne $property -and $null -eq $property.Value) {
            [void]$exits.Add('interrupted at ' + (Get-ShownStage (Get-Field $row 'interrupted')))
        } else {
            [void]$exits.Add('exit ' + (Get-Field $row 'exit'))
        }
    }
    $exitText = 'none'
    if ($exits.Count -gt 0) { $exitText = $exits.ToArray() -join ', ' }
    Write-Host ('    end rows: ' + $exitText)
    $searchText = 'no search folder'
    if ([System.IO.Directory]::Exists((Join-Path $path 'search'))) {
        # the ledger of the last command's search row where one stands, else the newest by name
        $searchText = Format-SearchState (Get-SearchState $path (Get-Field $searchRow 'run_id'))
    }
    Write-Host ('    search: ' + $searchText)
    $stopText = 'none'
    if ([System.IO.File]::Exists((Join-Path $path 'stop_record_public.json'))) { $stopText = 'stop_record_public.json stands' }
    Write-Host ('    stop record: ' + $stopText)
    $stopped = @(Get-StoppedSearches $path)
    if ($stopped.Count -gt 0) { Write-Host ('    stopped searches: ' + ($stopped -join ', ')) }
    $levelFile = Join-Path $path 'level.json'
    $attemptFile = Join-Path $path 'attempt_level.json'
    if ([System.IO.File]::Exists($levelFile)) { Write-Host ('    level: ' + (Get-LevelText $levelFile)) }
    if ([System.IO.File]::Exists($attemptFile)) { Write-Host ('    line 1 level: ' + (Get-LevelText $attemptFile)) }
}

$Root = Split-Path -Parent $PSScriptRoot
# a plain param() block takes a misspelt parameter (-Nmae) into $args without a word
if ($args.Count -gt 0) {
    Write-Host ('unknown argument(s): ' + ($args -join ' ') + ' (check the spelling of each parameter)')
    exit 2
}
$runsGiven = [bool]$Runs
if (-not $Runs) { $Runs = Join-Path $Root 'runs' }
$RunsFull = $ExecutionContext.SessionState.Path.GetUnresolvedProviderPathFromPSPath($Runs)
Write-Host ('show_runs ' + (Get-Stamp) + ' UTC ; runs folder ' + $RunsFull)
# -Runs that names a closed run folder, or a folder inside one of the clone's runs folder, is refused:
# nothing in it is listed
$runsTrimmed = $RunsFull.TrimEnd('\')
$closedAt = Test-ClosedName ([System.IO.Path]::GetFileName($runsTrimmed))
$cloneRuns = Join-Path $Root 'runs'
if (-not $closedAt -and $runsTrimmed.StartsWith($cloneRuns + '\', [System.StringComparison]::OrdinalIgnoreCase)) {
    foreach ($segment in $runsTrimmed.Substring($cloneRuns.Length + 1).Split('\')) {
        if (Test-ClosedName $segment) { $closedAt = $segment; break }
    }
}
if ($closedAt) {
    Write-Host 'a closed run folder (its name begins with _, a_test, new_test or c_test): show_runs opens nothing in it'
    exit 2
}
if (-not [System.IO.Directory]::Exists($RunsFull)) {
    if (-not $runsGiven) {
        # the clone's own runs folder: no run has made it yet
        Write-Host 'no run yet: the folder runs does not exist'
        exit 0
    }
    Write-Host 'no such folder'
    exit 2
}
# a closed run folder (its name begins with _, a_test, new_test or c_test) is skipped by its name
# alone, also where -Name fits it: nothing in it is opened, listed or looked for. The name test
# stands first in the filter, and -and stops there, so that File.Exists never looks inside it.
$folders = @(Get-ChildItem -LiteralPath $RunsFull -Directory | Where-Object {
        -not (Test-ClosedName $_.Name) -and (-not $Name -or $_.Name -like $Name) -and
        [System.IO.File]::Exists((Join-Path $_.FullName 'run_case_log.jsonl'))
    } | Sort-Object Name)
if ($folders.Count -eq 0) {
    Write-Host 'no run folder'
    exit 0
}
foreach ($folder in $folders) { Show-Run $folder }
exit 0
