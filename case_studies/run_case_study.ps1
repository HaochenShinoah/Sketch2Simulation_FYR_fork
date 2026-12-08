# run_case_study.ps1: runs one case study of this folder by the two lines of the chain command,
# tools\sprint\run_case.py, and shows in this window what the run is doing, stage by stage
# (amendment 217, 217.2, item 5, with the advising session's points of 7 December). For Windows
# PowerShell 5.1. Start it from the root of the clone, e.g.
#
#   powershell -NoProfile -ExecutionPolicy Bypass -File case_studies\run_case_study.ps1 -Case cs4 -Machine A -PrintOnly
#   powershell -NoProfile -ExecutionPolicy Bypass -File case_studies\run_case_study.ps1 -Case cs4 -Machine A
#   powershell -NoProfile -ExecutionPolicy Bypass -File case_studies\run_case_study.ps1 -Case cs4 -Machine A -StopAfter dry_run
#   powershell -NoProfile -ExecutionPolicy Bypass -File case_studies\run_case_study.ps1 -Case cs4 -Machine A -SearchOnly
#
# Line 1 is the chain from the drawing to the dry run (--stop-after dry_run); line 2 is the search
# (--search-only), into the run folder that line 1 made, and it runs only after line 1 ended with
# exit 0 and no -StopAfter was given. Both lines carry the tests' profile and --search-nets test.
#
# The cases' folder is this script's own folder (case_studies, or case_studies_excel for its copy
# there). A case folder gives its inputs in one of two forms (amendment 226, 226.5 item 3). The JSON
# form: answers.json, source.json and drawing.json, and reactions.json where the case has reactions.
# The workbook form: case_CASE.xlsx in place of answers.json and reactions.json, and for the source
# either source.json and drawing.json or source_CASE.xlsx in place of both; every other mix is
# refused, naming the files. In the workbook form the script first starts the converter (python -m
# sketch2sim.optim.case_sheet case-to-json) into runs\RUNNAME.sheets, with its own console file
# runs\RUNNAME.sheets.console.txt; lines 1 and 2 then take its answers.json, its reactions.json where
# it wrote one, and its source.json where the source came from a workbook. A converter that does not
# end with exit 0 starts no line: the script prints its lines and ends with exit 2.
#
#   -Case NAME       needed: the name of a case folder of the cases' folder (cs4, Test1 to Test6)
#   -Machine LABEL   a short label of this computer, letters and digits, at most 12 (default local)
#   -Attempt N       a whole number from 1 (default 1)
#   -RunName NAME    default: the case, _, the machine, the attempt (as Test1_B1 or cs4_A1), and in the
#                    workbook form then _xl (cs4_A1_xl); letters, digits, _ and - only; a name that
#                    begins with a_test, new_test, c_test or _ is refused
#   -StopAfter STAGE one stage from checks to dry_run: a check run, line 1 alone, no search
#   -SearchOnly      line 2 alone, into the run folder that line 1 made (also to start again a search
#                    that stopped before it began); in the workbook form it converts nothing: the
#                    folder runs\RUNNAME.sheets and its record must stand, and the script says in one
#                    line when a workbook has changed since
#   -PrintOnly       prints the facts, the converter's line in the workbook form, and the two lines,
#                    and starts nothing; it refuses only a case folder that lacks a file or mixes the
#                    two forms
#   -Py PATH         the Python to use (default: .venv\Scripts\python.exe of this clone)
#   Switches are given bare (-PrintOnly, not -PrintOnly:$true).
#
# The root is the folder above this script's own folder. Each line runs in the root through cmd.exe
# in this window, with PYTHONPATH (the root), PYTHONIOENCODING (utf-8) and PYTHONUNBUFFERED (1) given
# to the command alone: the script sets no variable of this window and does not change its folder.
# It never opens .env (it asks only whether the file stands and its length: a .env of 0 bytes counts
# as none), never removes a marker, never ends a
# process and makes no retry of its own. Its exit code is the exit code of the last of the two lines
# that ran, which the page step never changes (2 where the conversion did not end with exit 0 or this
# script stopped while it ran); a
# refusal says why in one line, writes nothing and ends with exit 2: an unknown argument (a
# misspelt parameter), and before a real start (never with -PrintOnly) also a missing
# tools\hysys_probes\results\probe16_cs4_oracle.hsc in a plain clone (every HYSYS stage of every case
# needs it; in a worktree the chain looks under the main checkout, and the script says so in one line)
# and a HYSYS marker logs\notes_*\HYSYS_IN_USE_*.md that stands under the root.
# One Ctrl+C reaches the chain, which ends its stage, runs its audit and writes its records: the
# script then waits for the chain's end, writes the console file's last line, says where the chain
# was interrupted and ends with the chain's code; it starts no line after it. A Ctrl+C during the page
# step reaches its command too: the script waits for its end, then ends with line 2's closing lines and code.
# Where line 2 does not end with exit 0, the script prints the note of the chain's last line word for
# word (the chain says whether a retry may follow) and gives the -SearchOnly line only where the
# search's row says its child did not start and the end row holds an exit code. Its last lines give
# the level of level.json and of attempt_level.json (line 1's), where each stands.
# The console files: runs\RUNNAME.console.txt (line 1), runs\RUNNAME.search.console.txt (line 2) and
# runs\RUNNAME.results.console.txt (the page step), UTF-8 without a byte order mark: a first line with
# the facts and the arguments, everything the command printed (both of its output streams, in order),
# and a last line "end TIME UTC ; exit N". Where the page step's command did not start, its file ends, where
# it can be written, with the reason and "end TIME UTC ; exit not_started" (a file written new then has the
# time alone in place of the facts).
# After a line 2 that ended with exit 0, one step writes the results page runs\RUNNAME.results.html (python -m
# sketch2sim.optim.results_page, its output in runs\RUNNAME.results.console.txt) and prints one line above the
# closing lines where the page was written; the closing lines and the exit code stay those of line 2.
param(
    [string]$Case = '',
    [string]$Machine = 'local',
    [string]$Attempt = '1',
    [string]$RunName = '',
    [string]$StopAfter = '',
    [switch]$SearchOnly,
    [switch]$PrintOnly,
    [string]$Py = ''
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

function Say([string]$Text) {
    Write-Host $Text
}

function Stop-Refused([string]$Why) {
    Write-Host ('refused: ' + $Why)
    exit 2
}

$Root = Split-Path -Parent $PSScriptRoot
$CasesDir = Split-Path -Leaf $PSScriptRoot
# the folder's name as the root's listing spells it, not as the start of the script spelt it
$casesListed = @(Get-ChildItem -LiteralPath $Root -Directory -ErrorAction SilentlyContinue | Where-Object { $_.Name -eq $CasesDir })
if ($casesListed.Count -eq 1) { $CasesDir = $casesListed[0].Name }
$Utf8 = New-Object System.Text.UTF8Encoding $false
$ProtectedLine = '?? tools/hysys_probes/results/probe16_cs4_oracle.hsc'
$InterruptCode = -1073741510

# ---------------------------------------------------------------- the parameters
# a plain param() block takes a misspelt parameter (-PrintOnyl, -StopAftr) into $args without a word
if ($args.Count -gt 0) {
    Stop-Refused ('unknown argument(s): ' + ($args -join ' ') + ' (check the spelling of each parameter)')
}
if ($Case -notmatch '^[A-Za-z0-9_-]+$') {
    Stop-Refused ('-Case must name a case folder of ' + $CasesDir + ' (letters, digits, _ and -)')
}
if ($Machine -notmatch '^[A-Za-z0-9]{1,12}$') {
    Stop-Refused ('-Machine must be letters and digits, at most 12 (given: ' + $Machine + ')')
}
if ($Attempt -notmatch '^[1-9][0-9]{0,5}$') {
    Stop-Refused ('-Attempt must be a whole number from 1 (given: ' + $Attempt + ')')
}
$caseFolders = @(Get-ChildItem -LiteralPath (Join-Path $Root $CasesDir) -Directory -ErrorAction SilentlyContinue |
    Where-Object { $_.Name -eq $Case })
if ($caseFolders.Count -ne 1) {
    Stop-Refused ('no case folder ' + $CasesDir + '\' + $Case)
}
$Case = $caseFolders[0].Name
$caseRel = $CasesDir + '\' + $Case
$caseBook = 'case_' + $Case + '.xlsx'
$sourceBook = 'source_' + $Case + '.xlsx'

function Test-CaseFile([string]$Name) {
    return (Test-Path -LiteralPath (Join-Path $Root ($caseRel + '\' + $Name)) -PathType Leaf)
}

# the form of the inputs by the files that stand (226.5 item 3): a workbook makes the workbook form
$hasCaseBook = Test-CaseFile $caseBook
$hasSourceBook = Test-CaseFile $sourceBook
$Sheets = $hasCaseBook -or $hasSourceBook
if (-not $RunName) {
    $RunName = $Case + '_' + $Machine + $Attempt
    if ($Sheets) { $RunName += '_xl' }
}
if ($RunName -notmatch '^[A-Za-z0-9_-]+$') {
    Stop-Refused ('-RunName takes letters, digits, _ and - only (given: ' + $RunName + ')')
}
$closed = Test-ClosedName $RunName
if ($closed) {
    Stop-Refused ('-RunName may not begin with ' + $closed + ' (given: ' + $RunName + ')')
}
if ($StopAfter) {
    $named = @($StageNames[0..7] | Where-Object { $_ -eq $StopAfter })
    if ($named.Count -ne 1) {
        Stop-Refused ('-StopAfter must be one stage from checks to dry_run (given: ' + $StopAfter + ')')
    }
    $StopAfter = $named[0]
    if ($SearchOnly) {
        Stop-Refused '-StopAfter makes a check run of line 1 and -SearchOnly runs line 2 alone: give one of them'
    }
}

# ---------------------------------------------------------------- the case folder and the two lines
$image = $caseRel + '\downloads\' + $Case + '.png'
if (-not $Sheets) {
    # the JSON form, as before the workbook form came
    foreach ($name in @('answers.json', 'source.json', 'drawing.json', ('setting_' + $Case + '.xlsx'), ('downloads\' + $Case + '.png'))) {
        if (-not (Test-CaseFile $name)) {
            Stop-Refused ('the case folder ' + $caseRel + ' lacks ' + $name)
        }
    }
} else {
    # the workbook form, by exact names (amendment 227, 227.3 item 4; a name that begins with ~$, which
    # Excel writes beside an open workbook, is another name): case_CASE.xlsx in place of answers.json and
    # reactions.json, and for the source either source_CASE.xlsx alone or source.json with drawing.json
    if (-not $hasCaseBook) {
        Stop-Refused ('the case folder ' + $caseRel + ' holds ' + $sourceBook + ' without ' + $caseBook + ': give both workbooks, or the JSON files alone')
    }
    # where several refusals apply, the first in this order (amendment 228, 228.3 item 8): answers.json
    # or reactions.json beside the case workbook; then the set of the source workbook, source.json and
    # drawing.json
    $beside = @(@('answers.json', 'reactions.json') | Where-Object { Test-CaseFile $_ })
    if ($beside.Count -gt 0) {
        Stop-Refused ('the case folder ' + $caseRel + ' mixes the two forms: ' + ((@($caseBook) + $beside) -join ', ') + ' (give the workbooks or the JSON files, not both)')
    }
    if ($hasSourceBook) {
        $beside = @(@('source.json', 'drawing.json') | Where-Object { Test-CaseFile $_ })
        if ($beside.Count -gt 0) {
            Stop-Refused ('the case folder ' + $caseRel + ' mixes the two forms: ' + ((@($sourceBook) + $beside) -join ', ') + ' (give the workbooks or the JSON files, not both)')
        }
    } elseif (-not (Test-CaseFile 'source.json') -and -not (Test-CaseFile 'drawing.json')) {
        Stop-Refused ('the case folder ' + $caseRel + ' lacks its source: ' + $sourceBook + ', or source.json with drawing.json')
    }
    $needed = @(('setting_' + $Case + '.xlsx'), ('downloads\' + $Case + '.png'))
    if (-not $hasSourceBook) { $needed = @('source.json', 'drawing.json') + $needed }
    foreach ($name in $needed) {
        if (-not (Test-CaseFile $name)) {
            Stop-Refused ('the case folder ' + $caseRel + ' lacks ' + $name)
        }
    }
}
if (-not $Py) { $Py = Join-Path $Root '.venv\Scripts\python.exe' }
$PyFull = $ExecutionContext.SessionState.Path.GetUnresolvedProviderPathFromPSPath($Py)

$runRel = 'runs\' + $RunName
$runFull = Join-Path $Root $runRel
$console1 = $runFull + '.console.txt'
$console2 = $runFull + '.search.console.txt'
$marker = 'logs\notes_' + $Machine + '\HYSYS_IN_USE_CS-' + $Machine + '.md'
$answersArg = $caseRel + '\answers.json'
$sourceArg = $caseRel + '\source.json'
$reactionsArg = $caseRel + '\reactions.json'
$hasReactions = $false
if ($Sheets) {
    # the converter's folder and console file beside the run folder: a folder runs\RUNNAME.sheets is
    # not inside runs\RUNNAME, where the chain refuses an input
    $sheetsRel = $runRel + '.sheets'
    $sheetsFull = Join-Path $Root $sheetsRel
    $console0 = $runFull + '.sheets.console.txt'
    $recordFull = Join-Path $sheetsFull 'sheet_conversion.json'
    $convert = @('-m', 'sketch2sim.optim.case_sheet', 'case-to-json',
        '--case-workbook', ($caseRel + '\' + $caseBook), '--out', $sheetsRel)
    if ($hasSourceBook) {
        $convert += @('--source-workbook', ($caseRel + '\' + $sourceBook), '--image', $image)
        $sourceArg = $sheetsRel + '\source.json'
    } else {
        $convert += @('--source-sheet', $sourceArg)
    }
    $answersArg = $sheetsRel + '\answers.json'
    $reactionsArg = $sheetsRel + '\reactions.json'
} else {
    $hasReactions = Test-CaseFile 'reactions.json'
}
$lineHead = @('tools\sprint\run_case.py', '--kind', 'development', '--case', $Case,
    '--image', $image, '--workbook', ($caseRel + '\setting_' + $Case + '.xlsx'),
    '--answers', $answersArg, '--source-sheet', $sourceArg,
    '--run-folder', $runRel, '--marker', $marker)
$lineMode = @('--agents', 'on', '--live-llm', '--cards', 'basis,reviewer', '--free-rounds', 'on')
$lineProf = @('--solve-budget', [string]$SearchBudget, '--morris-r', '4', '--backbone-evals', '24', '--seed', '1', '--search-nets', 'test')
$lastStage = 'dry_run'
if ($StopAfter) { $lastStage = $StopAfter }

function Set-Lines {
    # line 1 and line 2; --reactions comes last, where the case has reactions (in the workbook form:
    # where the converter wrote reactions.json)
    $lineMore = @()
    if ($hasReactions) { $lineMore = @('--reactions', $reactionsArg) }
    $script:line1 = @($lineHead + @('--deadline-min', '460') + $lineMode + @('--stop-after', $lastStage) + $lineProf + $lineMore)
    $script:line2 = @($lineHead + @('--deadline-min', '1800') + $lineMode + @('--search-only') + $lineProf + $lineMore)
}
Set-Lines

function Invoke-Git([string[]]$GitArgs) {
    # git through one wrapper: its error stream goes to $null, so that a warning of git cannot end
    # the script under the preference Stop; gives back the exit code and the lines
    if (-not (Get-Command git -ErrorAction SilentlyContinue)) { return @{ Code = -1; Lines = @(); Missing = $true } }
    $old = $ErrorActionPreference
    $ErrorActionPreference = 'Continue'
    $out = @()
    $code = -1
    try {
        $global:LASTEXITCODE = 0
        $out = @(& git -C $Root @GitArgs 2>$null)
        $code = $global:LASTEXITCODE
    } catch {
        $code = -1
    } finally {
        $ErrorActionPreference = $old
    }
    $lines = @($out | ForEach-Object { [string]$_ } | Where-Object { $_ -ne '' })
    return @{ Code = $code; Lines = $lines; Missing = $false }
}

function Get-EnvState {
    # yes, empty (0 bytes) or no: the length of .env alone is read, never its content
    $envFile = Join-Path $Root '.env'
    if (-not [System.IO.File]::Exists($envFile)) { return 'no' }
    if ((New-Object System.IO.FileInfo $envFile).Length -gt 0) { return 'yes' }
    return 'empty'
}

function Get-Facts {
    # names only, never a value: the script never opens .env
    $headCommit = 'unknown'
    $got = Invoke-Git @('rev-parse', '--short=8', 'HEAD')
    if ($got.Code -eq 0 -and $got.Lines.Count -ge 1) { $headCommit = $got.Lines[0] }
    $statusCount = 'unknown'
    $got = Invoke-Git @('status', '--porcelain', '--untracked-files=all')
    if ($got.Code -eq 0) { $statusCount = [string]$got.Lines.Count }
    $pyText = $PyFull
    if (-not (Test-Path -LiteralPath $PyFull -PathType Leaf)) { $pyText = $PyFull + ' (missing)' }
    $envText = Get-EnvState
    $keyText = 'no'
    if (Test-Path -LiteralPath 'Env:OPENAI_API_KEY') { $keyText = 'yes' }
    return ((Get-Stamp) + ' UTC ; head ' + $headCommit + ' ; machine ' + $env:COMPUTERNAME + ' ; python ' + $pyText +
        ' ; .env at the root: ' + $envText + ' ; OPENAI_API_KEY in the window: ' + $keyText +
        ' ; git status --porcelain lines: ' + $statusCount)
}

if ($PrintOnly) {
    Say ('facts: ' + (Get-Facts))
    Say ('root: ' + $Root)
    if ($Sheets) {
        # the converter's line under a name of its own, the lines without --reactions and one line on
        # that flag: -PrintOnly converts nothing, so it cannot know whether the case workbook holds a
        # reaction (amendment 227, 227.3 item 5 (b))
        Say ('converter: ' + ($convert -join ' '))
    }
    Say ('line 1: ' + ($line1 -join ' '))
    Say ('line 2: ' + ($line2 -join ' '))
    if ($Sheets) {
        if ($SearchOnly) {
            Say ('with -SearchOnly the converter does not run: line 2 takes the files of ' + $sheetsRel + ', which must stand with its record sheet_conversion.json, and also --reactions ' + $reactionsArg + ' where that file stands')
        } else {
            Say ('lines 1 and 2 also take --reactions ' + $reactionsArg + ' when the conversion writes that file; the converter runs first, and line 1 only after its exit 0')
        }
    }
    if ($SearchOnly) {
        Say 'with -SearchOnly line 2 alone runs, into the run folder that line 1 made'
    } elseif ($StopAfter) {
        Say ('with -StopAfter line 1 alone runs and ends after stage ' + (Get-ShownStage $StopAfter) + ': a check run, no search')
    } else {
        Say 'line 2 runs only after line 1 has ended with exit 0'
    }
    Say 'each line runs in the root with this Python, PYTHONPATH set to the root for the command alone; -PrintOnly started nothing'
    exit 0
}

# ---------------------------------------------------------------- the refusals before a start
if (-not (Test-Path -LiteralPath $PyFull -PathType Leaf)) {
    Stop-Refused ('no Python at ' + $PyFull + ' (give -Py)')
}
$held = @(Get-ChildItem -Path 'Env:' | Where-Object { $_.Name -eq 'PYTHONPATH' -or $_.Name -like 'S2S_*' } |
    ForEach-Object { $_.Name } | Sort-Object)
if ($held.Count -gt 0) {
    Stop-Refused ('the window holds ' + ($held -join ', ') + ': remove each with Remove-Item Env:NAME, then start again')
}
if ((Get-EnvState) -ne 'yes' -and -not (Test-Path -LiteralPath 'Env:OPENAI_API_KEY')) {
    Stop-Refused 'neither a file .env at the root (one of 0 bytes counts as none) nor the name OPENAI_API_KEY in the window: the agents need the key'
}
if ($SearchOnly) {
    if (-not (Test-Path -LiteralPath $runFull -PathType Container)) {
        Stop-Refused ('with -SearchOnly the run folder ' + $runRel + ' must stand: line 1 makes it')
    }
    if ($Sheets -and -not [System.IO.File]::Exists($recordFull)) {
        Stop-Refused ('with -SearchOnly the folder ' + $sheetsRel + ' and its record sheet_conversion.json must stand: the conversion before line 1 writes them')
    }
} else {
    $takenNames = @($runRel, ($runRel + '.console.txt'), ($runRel + '.search.console.txt'))
    if ($Sheets) { $takenNames += @($sheetsRel, ($sheetsRel + '.console.txt')) }
    # the page of the step after line 2 and its console file (amendment 236, 236.3 item 1)
    $takenNames += @(($runRel + '.results.html'), ($runRel + '.results.console.txt'))
    foreach ($taken in $takenNames) {
        if (Test-Path -LiteralPath (Join-Path $Root $taken)) {
            Stop-Refused ($taken + ' stands already: a run name takes one line 1 and one line 2; give another -Attempt or -RunName')
        }
    }
}
$checked = @($PyFull, $console1, $console2) + $line1 + $line2
if ($Sheets) {
    # the converter's line and its console file, and the --reactions that a conversion may add (227.3 item 6)
    $checked += @($console0) + $convert + @('--reactions', $reactionsArg)
}
foreach ($argument in $checked) {
    # each argument goes to cmd.exe in double quotes: a double quote, a percent sign (cmd expands
    # %NAME%) or a backslash at the end would change the command
    if ($argument.Contains('"') -or $argument.Contains('%') -or $argument.EndsWith('\')) {
        Stop-Refused ('an argument holds a double quote or a percent sign or ends with a backslash: ' + $argument)
    }
}
$protectedRel = 'tools\hysys_probes\results\probe16_cs4_oracle.hsc'
$worktreeNote = $false
if (-not (Test-Path -LiteralPath (Join-Path $Root $protectedRel) -PathType Leaf)) {
    # every HYSYS stage of every case needs it; in a worktree (.git is a file) the chain looks under
    # the main checkout
    $gitEntry = Join-Path $Root '.git'
    if (Test-Path -LiteralPath $gitEntry -PathType Container) {
        Stop-Refused ($protectedRel + ' does not stand at the root: every HYSYS stage of every case needs it (case_studies\README.md, Before the first run)')
    } elseif (Test-Path -LiteralPath $gitEntry -PathType Leaf) {
        $worktreeNote = $true
    }
}
$markersFound = New-Object System.Collections.Generic.List[string]
$logsFull = Join-Path $Root 'logs'
if ([System.IO.Directory]::Exists($logsFull)) {
    foreach ($notes in [System.IO.Directory]::GetDirectories($logsFull, 'notes_*')) {
        foreach ($file in [System.IO.Directory]::GetFiles($notes, 'HYSYS_IN_USE_*.md')) {
            $markersFound.Add($file.Substring($Root.Length).TrimStart('\'))
        }
    }
}
if ($markersFound.Count -gt 0) {
    $markersFound.Sort([System.StringComparer]::OrdinalIgnoreCase)
    Stop-Refused ('a HYSYS marker stands: ' + $markersFound[0] + ' (a run is going in this clone, or one was killed; the script removes nothing)')
}
$gitStatus = Invoke-Git @('status', '--porcelain', '--untracked-files=all')
if ($gitStatus.Missing) {
    Stop-Refused 'git is missing: the script runs only in a clone, with git on the PATH'
}
if ($gitStatus.Code -ne 0) {
    Stop-Refused ('git status failed (exit ' + $gitStatus.Code + ') at the root ' + $Root + ': the script runs only in a clone; run git status there to see why')
}
$others = @($gitStatus.Lines | Where-Object { $_ -cne $ProtectedLine })
if ($others.Count -gt 0) {
    Stop-Refused ('git status --porcelain shows ' + $others.Count + ' line(s) beside the protected file, the first: ' + $others[0] + ' (start from a clean clone)')
}
if ($worktreeNote) {
    # said after the refusals, so that a refusal stays one line
    Say 'note: probe16_cs4_oracle.hsc does not stand at this worktree''s root; the build looks under the main checkout'
}

function Get-Sha256([string]$Path) {
    # the SHA-256 of a file in lowercase hex, read through a FileStream with sharing (Excel may hold a
    # workbook open), or $null
    $stream = $null
    $hasher = [System.Security.Cryptography.SHA256]::Create()
    try {
        $stream = Open-Shared $Path
        return ([System.BitConverter]::ToString($hasher.ComputeHash($stream))).Replace('-', '').ToLowerInvariant()
    } catch {
        return $null
    } finally {
        if ($null -ne $stream) { $stream.Dispose() }
        $hasher.Dispose()
    }
}

function Get-ChangedBooks {
    # the workbooks of the case folder whose SHA-256 is not the one that the record of the conversion holds;
    # a workbook that cannot be read, or a record that cannot be read, counts as changed
    $record = $null
    try { $record = ConvertFrom-Json -InputObject (Read-SharedText $recordFull) } catch { $record = $null }
    $books = @(@{ Name = $caseBook; Key = 'workbook' })
    if ($hasSourceBook) { $books += @{ Name = $sourceBook; Key = 'source_workbook' } }
    $changed = @()
    foreach ($book in $books) {
        $now = Get-Sha256 (Join-Path $Root ($caseRel + '\' + $book.Name))
        $then = Get-Field (Get-Field $record $book.Key) 'sha256'
        if ($null -eq $now -or [string]$then -ne $now) { $changed += $book.Name }
    }
    return $changed
}

if ($Sheets -and $SearchOnly) {
    # -SearchOnly converts nothing: line 2 takes the files that the conversion wrote for line 1
    $changed = @(Get-ChangedBooks)
    if ($changed.Count -gt 0) {
        Say ('note: ' + ($changed -join ', ') + ' changed since ' + $sheetsRel + ' was written; line 2 takes the files of that folder, as line 1 did')
    }
    $hasReactions = [System.IO.File]::Exists((Join-Path $sheetsFull 'reactions.json'))
    Set-Lines
}

# ---------------------------------------------------------------- one line, with its progress
$ComSpec = $env:ComSpec
if (-not $ComSpec) { $ComSpec = Join-Path $env:SystemRoot 'System32\cmd.exe' }
$HysysLeft = 'HYSYS and the marker may be left: check Task Manager and logs\notes_* before a new start; the script removes nothing'
$RetryLine = 'powershell -NoProfile -ExecutionPolicy Bypass -File ' + $CasesDir + '\run_case_study.ps1 -Case ' + $Case + ' -Machine ' + $Machine + ' -RunName ' + $RunName + ' -SearchOnly'
if ($PSBoundParameters.ContainsKey('Py')) { $RetryLine += ' -Py ''' + $PyFull.Replace("'", "''") + '''' }
$script:ChainText = 'build not run (-SearchOnly)'

function Start-Line([string[]]$LineArgs, [string]$Console) {
    # cmd.exe /d /v:off /s /c ""PY" "ARG" ... >> "CONSOLE" 2>&1" in this window's console: the window
    # stays free for the progress, both output streams go in order into the one console file, Ctrl+C
    # reaches the chain, and the exit code is the command's own (/v:off: a ! in a path stays, also
    # where the registry turns on cmd's delayed expansion)
    $quoted = (@($PyFull) + $LineArgs | ForEach-Object { '"' + $_ + '"' }) -join ' '
    $start = New-Object System.Diagnostics.ProcessStartInfo
    $start.FileName = $ComSpec
    $start.Arguments = '/d /v:off /s /c "' + $quoted + ' >> "' + $Console + '" 2>&1"'
    $start.UseShellExecute = $false
    $start.WorkingDirectory = $Root
    $start.EnvironmentVariables['PYTHONPATH'] = $Root
    $start.EnvironmentVariables['PYTHONIOENCODING'] = 'utf-8'
    $start.EnvironmentVariables['PYTHONUNBUFFERED'] = '1'
    return [System.Diagnostics.Process]::Start($start)
}

function New-Watch([int]$Number) {
    # what the script has read of the run folder's records: only the rows written after this start
    # (a row read is kept in LogRows or Held before its byte place moves on, and leaves them only
    # once it is shown: a stop of this script between the two shows it again, rather than not at all)
    $watch = @{
        Line = $Number; SearchLine = ($Number -eq 2)
        Log = (Join-Path $runFull 'run_case_log.jsonl'); Status = (Join-Path $runFull 'status.jsonl')
        LogAt = [long]0; StatusAt = [long]0
        LogRows = (New-Object System.Collections.ArrayList)
        Held = (New-Object System.Collections.ArrayList)
        Started = (New-Object System.Collections.ArrayList); Ended = @{}
        Stage = $null; Label = $null; Since = $null; NextBeat = $null; NextSearch = $null
        ChecksRow = $null; StartRow = $null; EndRow = $null; SearchRow = $null; InterruptAt = $null
    }
    $watch.LogAt = Get-SharedLength $watch.Log
    $watch.StatusAt = Get-SharedLength $watch.Status
    return $watch
}

function Get-Took($Row) {
    $began = ConvertTo-Utc (Get-Field $Row 'start')
    $ended = ConvertTo-Utc (Get-Field $Row 'end')
    if ($null -eq $began -or $null -eq $ended) { return '' }
    return ' in ' + (Format-Span ($ended - $began).TotalSeconds)
}

function Write-ChecksVerdict($Watch, [string]$How) {
    # the row of checks holds the workbook check's own code: the stage's verdict comes from what
    # follows it, the start of the next planned stage (passed) or the end row
    $row = $Watch.ChecksRow
    $Watch.ChecksRow = $null
    $label = Get-StageLabel 'checks' $Watch.SearchLine
    if ($How -eq 'passed') {
        Say ($label + ' passed')
        return
    }
    if ($How -ne 'end' -or $null -eq $Watch.EndRow) {
        Say ($label + ' ended without a verdict (' + $How + ')')
        return
    }
    $exitValue = Get-Field $Watch.EndRow 'exit'
    if ($null -eq $exitValue) {
        Say ($label + ' ended by the interrupt')
    } elseif ([string]$exitValue -eq '0' -or [string]$exitValue -eq '7') {
        # exit 7 comes only from the audit, after checks that passed
        Say ($label + ' passed')
    } elseif ([string]$exitValue -eq '3') {
        Say ($label + ' FAILED: the answer check or the freeze check (see ' + $runRel + '\answer_check.txt, ' + $runRel + '\freeze_check.txt); build exit 3')
    } else {
        $text = $label + ' FAILED: build exit ' + $exitValue
        if ((Get-Field $row 'timed_out') -eq $true) { $text += ' (timed out)' }
        Say $text
    }
}

function Write-StageEnd($Watch, $Row) {
    $stage = [string](Get-Field $Row 'stage')
    $label = Get-StageLabel $stage $Watch.SearchLine
    $code = Get-Field $Row 'exit_code'
    $codeText = 'none'
    if ($null -ne $code) { $codeText = [string]$code }
    $notStarted = $false
    if ((Get-Field $Row 'interrupted') -eq $true) {
        $text = $label + ' interrupted (Ctrl+C): exit code ' + $codeText + (Get-Took $Row)
    } elseif (Test-NotStarted $Row) {
        # the row of checks holds the workbook check's own code, which is never shown (its verdict follows)
        $text = $label + ' not started'
        if ($stage -ne 'checks') { $text += ' (exit code ' + $codeText + ')' }
        $notStarted = $true
    } elseif ($codeText -eq '0') {
        $text = $label + ' done: exit 0' + (Get-Took $Row)
    } elseif ($null -eq $code) {
        # a child that ran and gave no exit code (the chain ended it at its deadline)
        $text = $label + ' FAILED: no exit code'
        if ((Get-Field $Row 'timed_out') -eq $true) { $text += ' (timed out)' }
    } else {
        $text = $label + ' FAILED: exit ' + $codeText + (Get-Took $Row)
        if ((Get-Field $Row 'timed_out') -eq $true) { $text += ' (timed out)' }
    }
    if ($stage -eq 'accept') {
        $reviewer = Get-Field $Row 'reviewer_exit'
        if ($null -ne $reviewer) { $text += '; reviewer exit ' + $reviewer }
        if ((Get-Field $Row 'reviewer_interrupted') -eq $true) { $text += '; reviewer interrupted' }
    }
    if ($stage -eq 'search' -and -not $notStarted) {
        $text += '; ' + (Format-SearchState (Get-SearchState $runFull (Get-Field $Row 'run_id')))
    }
    Say $text
}

function Write-StatusRow($Watch, $Row) {
    $stage = [string](Get-Field $Row 'stage')
    $Watch.Ended[$stage] = $true
    if ($Watch.Stage -eq $stage) { $Watch.Stage = $null }
    if ($stage -eq 'search') { $Watch.SearchRow = $Row }
    if ($stage -eq 'checks' -and (Get-Field $Row 'interrupted') -ne $true) {
        # the verdict of checks waits for what follows; a row whose child did not start says so now
        $Watch.ChecksRow = $Row
        if (-not (Test-NotStarted $Row)) { return }
    }
    Write-StageEnd $Watch $Row
}

function Write-HeldRows($Watch, [bool]$All) {
    # the status rows read so far whose stage has shown its start, in the file's order (with $All:
    # every one of them, after the command's end); a row leaves Held once it is shown
    $at = 0
    while ($at -lt $Watch.Held.Count) {
        $row = $Watch.Held[$at]
        if ($All -or $Watch.Started.Contains([string](Get-Field $row 'stage'))) {
            Write-StatusRow $Watch $row
            $Watch.Held.RemoveAt($at)
        } else {
            $at++
        }
    }
}

function Show-LogRow($Watch, $Row) {
    $what = [string](Get-Field $Row 'event')
    if ($what -eq 'start') {
        $Watch.StartRow = $Row
        Say ('the build command has taken ' + $runRel + ' (process ' + (Get-Field $Row 'pid') + ')')
    } elseif ($what -eq 'stage_deadline') {
        $stage = [string](Get-Field $Row 'stage')
        if ($InnerSteps.ContainsKey($stage)) { return }
        Write-HeldRows $Watch $false
        if ($null -ne $Watch.ChecksRow) {
            if ($stage -ne 'audit') {
                Write-ChecksVerdict $Watch 'passed'
            } else {
                Say ((Get-StageLabel 'checks' $Watch.SearchLine) + ' ended; its verdict follows after the audit')
            }
        }
        $label = Get-StageLabel $stage $Watch.SearchLine
        $words = $StageWords[$stage]
        if (-not $words) { $words = 'Running' }
        Say ($label + ' ' + $words + '...')
        if (-not $Watch.Started.Contains($stage)) { [void]$Watch.Started.Add($stage) }
        $since = ConvertTo-Utc (Get-Field $Row 'utc')
        if ($null -eq $since) { $since = [DateTime]::UtcNow }
        $Watch.Stage = $stage
        $Watch.Label = $label
        $Watch.Since = $since
        $Watch.NextBeat = $since.AddSeconds(120)
        $Watch.NextSearch = $since.AddSeconds(300)
    } elseif ($what -eq 'interrupted') {
        Write-HeldRows $Watch $false
        $Watch.InterruptAt = [string](Get-Field $Row 'at')
        Say ('interrupted at ' + (Get-ShownStage $Watch.InterruptAt) + ': the build runs its audit and writes its records, then its last line; do not close this window')
    } elseif ($what -eq 'end') {
        Write-HeldRows $Watch $false
        $Watch.EndRow = $Row
        if ($null -ne $Watch.ChecksRow) { Write-ChecksVerdict $Watch 'end' }
    }
}

function Show-Progress($Watch) {
    # the new rows of run_case_log.jsonl first, then those of status.jsonl: the chain writes a
    # stage's status row before the next stage's start row, so that every status row that comes
    # before a start row read here has been read too; the rows of each file in the file's order,
    # and a status row waits until the start row of its stage has been shown
    $got = Read-JsonRows $Watch.Log $Watch.LogAt
    foreach ($row in @($got.Rows)) { [void]$Watch.LogRows.Add($row) }
    $Watch.LogAt = $got.Offset
    $got = Read-JsonRows $Watch.Status $Watch.StatusAt
    foreach ($row in @($got.Rows)) { [void]$Watch.Held.Add($row) }
    $Watch.StatusAt = $got.Offset
    while ($Watch.LogRows.Count -gt 0) {
        Show-LogRow $Watch $Watch.LogRows[0]
        $Watch.LogRows.RemoveAt(0)
    }
    Write-HeldRows $Watch $false
    if ($Watch.Stage) {
        $now = [DateTime]::UtcNow
        $elapsed = ($now - $Watch.Since).TotalSeconds
        if ($Watch.Stage -eq 'search') {
            if ($now -ge $Watch.NextSearch) {
                # while the search runs no search row of this command stands: the newest ledger by name
                Say ($Watch.Label + ' ' + (Format-SearchState (Get-SearchState $runFull $null)) + '; ' + (Format-Minutes $elapsed) + ' so far')
                $Watch.NextSearch = $now.AddSeconds(300)
            }
        } elseif ($now -ge $Watch.NextBeat) {
            $extra = ''
            if ($Watch.Stage -eq 'loop') {
                $loopState = Get-LoopState $runFull
                if ($loopState) { $extra = '; ' + $loopState }
            }
            Say ($Watch.Label + ' still running, ' + (Format-Span $elapsed) + ' so far' + $extra)
            $Watch.NextBeat = $Watch.NextBeat.AddSeconds(120)
            if ($Watch.NextBeat -le $now) { $Watch.NextBeat = $now.AddSeconds(120) }
        }
    }
}

function Close-Line($Watch, [int]$Code) {
    # after the command's end and the last read: the status rows still held, a verdict of checks
    # still open, and a stage that started and has no record
    Write-HeldRows $Watch $true
    if ($null -ne $Watch.ChecksRow) {
        if ($null -ne $Watch.EndRow) {
            Write-ChecksVerdict $Watch 'end'
        } else {
            Write-ChecksVerdict $Watch ('no end row; build exit ' + $Code)
        }
    }
    foreach ($stage in @($Watch.Started)) {
        if (-not $Watch.Ended.ContainsKey($stage)) {
            Say ((Get-StageLabel $stage $Watch.SearchLine) + ' ended without its record (build exit ' + $Code + ')')
        }
    }
    $Watch.Stage = $null
}

function Get-Interrupt($Watch, [int]$Code) {
    # the place of an interrupt (the code 0xC000013A, or an end row with "exit": null), or $null
    $where = $null
    $endNull = $false
    if ($null -ne $Watch.EndRow) {
        $property = $Watch.EndRow.PSObject.Properties['exit']
        if ($null -ne $property -and $null -eq $property.Value) {
            $endNull = $true
            $where = Get-Field $Watch.EndRow 'interrupted'
        }
    }
    if ($Code -ne $InterruptCode -and -not $endNull) { return $null }
    if (-not $where) { $where = $Watch.InterruptAt }
    if (-not $where) {
        if ($Watch.Started.Count -gt 0) { $where = $Watch.Started[$Watch.Started.Count - 1] } else { $where = 'its start' }
    }
    return [string]$where
}

function Say-Interrupted([int]$Number, [string]$Where) {
    if ($Number -eq 1) {
        Say ('run ' + $RunName + ': build interrupted at ' + (Get-ShownStage $Where) + ' (no exit code); search not run')
    } else {
        Say ('run ' + $RunName + ': ' + $script:ChainText + '; search interrupted at ' + (Get-ShownStage $Where) + ' (no exit code)')
    }
    Say $HysysLeft
}

function Read-ConsoleTail([string]$Console, [long]$From) {
    # the console file's text from this command's output on (at most its last MiB), or $null
    $stream = $null
    $text = $null
    try {
        $stream = Open-Shared $Console
        $begin = [Math]::Max($From, $stream.Length - 1048576)
        [void]$stream.Seek($begin, [System.IO.SeekOrigin]::Begin)
        $buffer = New-Object byte[] ([int]($stream.Length - $begin))
        $count = 0
        while ($count -lt $buffer.Length) {
            $got = $stream.Read($buffer, $count, $buffer.Length - $count)
            if ($got -le 0) { break }
            $count += $got
        }
        $text = [System.Text.Encoding]::UTF8.GetString($buffer, 0, $count)
    } catch {
        return $null
    } finally {
        if ($null -ne $stream) { $stream.Dispose() }
    }
    return $text
}

function Get-ChainRefusal([string]$Console, [long]$From) {
    # the chain's own reason after its refusal: the last line of its output that begins with refused:
    $text = Read-ConsoleTail $Console $From
    if ($null -eq $text) { return $null }
    $lines = @($text -split "`r?`n")
    for ($i = $lines.Count - 1; $i -ge 0; $i--) {
        if ($lines[$i].StartsWith('refused:')) { return $lines[$i].TrimEnd() }
    }
    return $null
}

function Get-ChainLastLine([string]$Console, [long]$From) {
    # the chain's last line: the last line of the console file, from this command's output on, that
    # parses as JSON and holds the key exit (read before the script writes its own end line)
    $text = Read-ConsoleTail $Console $From
    if ($null -eq $text) { return $null }
    $lines = @($text -split "`r?`n")
    for ($i = $lines.Count - 1; $i -ge 0; $i--) {
        $line = $lines[$i].Trim()
        if (-not $line.StartsWith('{')) { continue }
        $row = $null
        try { $row = ConvertFrom-Json -InputObject $line } catch { continue }
        if ($row -is [System.Management.Automation.PSCustomObject] -and $null -ne $row.PSObject.Properties['exit']) { return $row }
    }
    return $null
}

function Write-EndLine([string]$Console, $Code) {
    # the console file's last line, with .NET calls alone, on a line of its own
    $lead = ''
    $tail = $null
    try {
        $tail = Open-Shared $Console
        if ($tail.Length -gt 0) {
            [void]$tail.Seek(-1, [System.IO.SeekOrigin]::End)
            if ($tail.ReadByte() -ne 10) { $lead = "`r`n" }
        }
    } catch {
        $lead = ''
    } finally {
        if ($null -ne $tail) { $tail.Dispose() }
    }
    try {
        [System.IO.File]::AppendAllText($Console, $lead + 'end ' + [DateTime]::UtcNow.ToString('yyyy-MM-dd HH:mm:ss', $Invariant) + ' UTC ; exit ' + $Code + "`r`n", $Utf8)
    } catch {
        Write-Host ('the console file''s last line could not be written: ' + $_.Exception.Message)
    }
}

function Get-LineResult($Watch, $Code, $ExitLine, [string]$ConsoleRel, $Refusal) {
    return @{
        Code = $Code; Where = (Get-Interrupt $Watch $Code); NoStart = ($null -eq $Watch.StartRow)
        SearchRow = $Watch.SearchRow; EndRow = $Watch.EndRow; ExitLine = $ExitLine; ConsoleRel = $ConsoleRel
        Refusal = $Refusal
    }
}

function Test-Number($Value) {
    return ($Value -is [int] -or $Value -is [long] -or $Value -is [double] -or $Value -is [decimal])
}

function Write-NoRecord($Result) {
    # a command that wrote no row: the chain refused it (exit 2), or it ended before its start row
    if ($Result.Code -eq 2) {
        if ($Result.Refusal) { Say ('the build says: ' + $Result.Refusal) }
        Say ('refused by the build (exit 2); see the console file ' + $Result.ConsoleRel)
    } else {
        Say ('the command wrote no record (exit ' + $Result.Code + '); see the console file ' + $Result.ConsoleRel)
    }
}

function Write-StopRecord {
    if ([System.IO.File]::Exists((Join-Path $runFull 'stop_record_public.json'))) {
        Say ('stop record: ' + $runRel + '\stop_record_public.json stands')
    }
}

function Write-SearchEnd($Result) {
    # line 2 ended with an exit other than 0, or by an interrupt: the note of the chain's last line,
    # word for word (the chain says whether a retry may follow), then the -SearchOnly line only where
    # the last search row says its child did not start and the end row's exit is a number: one
    # Ctrl+C in the search stage spends the search even where its child had not started
    $note = Get-Field $Result.ExitLine 'note'
    if ($null -ne $note -and ([string]$note).Length -gt 0) { Say ('the build''s note: ' + $note) }
    if ((Get-Field $Result.SearchRow 'child_started') -eq $false -and (Test-Number (Get-Field $Result.EndRow 'exit'))) {
        Say ('the search stopped before it began (exit ' + $Result.Code + '): once no AspenHysys runs and no file logs\notes_*\HYSYS_IN_USE_*.md is left, start the same line with -SearchOnly; this script makes no retry, removes no marker and ends no process:')
        Say ('    ' + $RetryLine)
    } elseif ($null -eq $Result.SearchRow) {
        Say ('no search row was written (build exit ' + $Result.Code + '); no retry in this run folder; see the build''s note')
    } elseif ([string](Get-Field $Result.SearchRow 'exit_code') -eq '0' -and $Result.Code -ne 0) {
        Say ('the search ended with exit 0; the command ended with exit ' + $Result.Code + ' (see the audit line above); no retry in this run folder')
    } else {
        Say 'the search ran and stopped; no retry in this run folder'
    }
    Write-StopRecord
}

function Write-Levels {
    # the key level of level.json (the last command that ended) and of attempt_level.json (line 1's,
    # which the chain keeps under that name when line 2 starts), where each stands
    $levelFile = Join-Path $runFull 'level.json'
    $attemptFile = Join-Path $runFull 'attempt_level.json'
    if ([System.IO.File]::Exists($levelFile)) { Say ('level: ' + (Get-LevelText $levelFile)) }
    if ([System.IO.File]::Exists($attemptFile)) { Say ('line 1 level: ' + (Get-LevelText $attemptFile)) }
}

function Write-Closing([int]$Number, $Result) {
    # the run's last lines, after the line that ended it (an interrupt ends the run at once)
    if ($Number -eq 1) {
        if (-not $Result.Where) {
            if ($Result.NoStart) { Write-NoRecord $Result } elseif ($Result.Code -ne 0) { Write-StopRecord }
        }
    } elseif ($Result.NoStart) {
        Write-NoRecord $Result
    } elseif ($Result.Code -ne 0 -or $Result.Where) {
        Write-SearchEnd $Result
    }
    if (-not $Result.Where -and ($Result.Code -eq 5 -or $Result.Code -eq 6)) {
        # exit 5 or 6: HYSYS or the marker may be left
        Say $HysysLeft
    }
    if ($Number -eq 1 -and -not $Result.Where -and $Result.Code -eq 0 -and $StopAfter -eq 'dry_run') {
        Say 'the search can follow:'
        Say ('    ' + $RetryLine)
    }
    Write-Levels
    if ($Result.Where) {
        Say-Interrupted $Number $Result.Where
    } elseif ($Number -eq 1) {
        Say ('run ' + $RunName + ': ' + $script:ChainText + '; search not run')
    } else {
        Say ('run ' + $RunName + ': ' + $script:ChainText + '; search exit ' + $Result.Code)
    }
}

function Invoke-Convert {
    # the conversion before line 1 (amendment 226, 226.6 item 5 (c)): the converter runs as a child, as
    # the two lines do, with its output in its own console file; a line at its start and one at its end,
    # in the form of the stage lines; at an exit other than 0 the script prints the converter's lines,
    # starts no line and ends with exit 2
    Say '[sheets] Converting the workbooks into the JSON files...'
    $first = 'start ' + (Get-Facts) + ' ; args: ' + ($convert -join ' ')
    [System.IO.File]::WriteAllText($console0, $first + "`r`n", $Utf8)
    $outputAt = Get-SharedLength $console0
    $began = [DateTime]::UtcNow
    $child = $null
    $stopped = $true
    try {
        $child = Start-Line $convert $console0
        $child.WaitForExit()
        $stopped = $false
    } finally {
        if ($null -ne $child) {
            # also after a Ctrl+C or a stop of this script: the converter's end is waited for, the
            # console file gets its last line and the window the end line; then, as in Invoke-Line,
            # the run ends here, inside the finally, and no line starts
            $child.WaitForExit()
            $code = $child.ExitCode
            $text = Read-ConsoleTail $console0 $outputAt
            Write-EndLine $console0 $code
            $took = ' in ' + (Format-Span ([DateTime]::UtcNow - $began).TotalSeconds)
            if ($code -eq 0) {
                Say ('[sheets] done: exit 0' + $took)
            } else {
                Say ('[sheets] FAILED: exit ' + $code + $took)
                if ($null -ne $text) {
                    foreach ($line in @($text -split "`r?`n")) {
                        if ($line.Trim()) { Say $line.TrimEnd() }
                    }
                }
            }
            # a Ctrl+C reaches the converter too: it ends with exit 130 (INTERRUPTED of the package), or with
            # $InterruptCode (0xC000013A) where the Ctrl+C comes before the package's own handler. The stop of this
            # script is not raised inside the try: PowerShell does not cut the one call $child.WaitForExit() short
            # and checks for a stop at no point between it and $stopped = $false. So these two exits count as a
            # stop of this script (amendment 234, 234.4 item 6 (c))
            if ($stopped -or $code -eq 130 -or $code -eq $InterruptCode) {
                Say ('run ' + $RunName + ': this script stopped while the converter ran; converter exit ' + $code + '; no line started (see the console file ' + $sheetsRel + '.console.txt)')
                exit 2
            }
            if ($code -ne 0) {
                Say ('run ' + $RunName + ': converter exit ' + $code + '; no line started (see the console file ' + $sheetsRel + '.console.txt)')
                exit 2
            }
        }
    }
}

function Invoke-Line([int]$Number, [string[]]$LineArgs, [string]$Console) {
    if ($Number -eq 1) {
        $opening = 'line 1: the build (stages 1 to ' + ([Array]::IndexOf($StageNames, $lastStage) + 1) + ', checks to ' + (Get-ShownStage $lastStage) + ')'
        if ($StopAfter) { $opening += ', a check run' }
        Say $opening
    } else {
        Say 'line 2: the search (stages 1 to 8 were line 1)'
    }
    $first = 'start ' + (Get-Facts) + ' ; args: ' + ($LineArgs -join ' ')
    if ([System.IO.File]::Exists($Console)) {
        [System.IO.File]::AppendAllText($Console, $first + "`r`n", $Utf8)
    } else {
        [System.IO.File]::WriteAllText($Console, $first + "`r`n", $Utf8)
    }
    $outputAt = Get-SharedLength $Console
    $consoleRel = $Console.Substring($Root.Length).TrimStart('\')
    Say $first
    Say ('the command''s output goes to ' + $consoleRel)
    $watch = New-Watch $Number
    $child = $null
    $code = $null
    $exitLine = $null
    $failure = $null
    $stopped = $true
    try {
        $child = Start-Line $LineArgs $Console
        while (-not $child.WaitForExit(3000)) { Show-Progress $watch }
        $stopped = $false
    } catch [System.Management.Automation.PipelineStoppedException] {
        throw
    } catch {
        $failure = $_.Exception.Message
        throw
    } finally {
        if ($null -ne $child) {
            # after one Ctrl+C (or an error of this script) the chain may still write its records:
            # the window shows them while the script waits for the chain's end; then the script
            # reads the chain's last line and writes the console file's last line
            if (-not $child.HasExited) {
                if ($failure) {
                    Write-Host ('this script met an error (' + $failure + '); it waits for the build''s end and does not stop the build')
                } else {
                    Write-Host 'waiting for the build to write its interrupt records'
                }
                $said = $false
                while (-not $child.WaitForExit(3000)) {
                    try {
                        Show-Progress $watch
                    } catch {
                        if (-not $said) { Write-Host ('the rows could not be shown: ' + $_.Exception.Message) }
                        $said = $true
                    }
                }
            }
            $child.WaitForExit()
            $code = $child.ExitCode
            $exitLine = Get-ChainLastLine $Console $outputAt
            $refusal = $null
            if ($code -eq 2) { $refusal = Get-ChainRefusal $Console $outputAt }
            Write-EndLine $Console $code
            try {
                Show-Progress $watch
                Close-Line $watch $code
            } catch {
                Write-Host ('the last rows could not be shown: ' + $_.Exception.Message)
            }
            $result = Get-LineResult $watch $code $exitLine $consoleRel $refusal
            if ($stopped -or $result.Where) {
                # an interrupt, or a stop of this script, ends the run here, inside the finally,
                # where a stop of the window that is still pending cannot cut the closing lines short
                if ($result.Where) {
                    Write-Closing $Number $result
                } else {
                    Write-Levels
                    Write-Host ('run ' + $RunName + ': this script stopped while line ' + $Number + ' ran; the command ended with exit ' + $code)
                }
                exit $code
            }
        }
    }
    return $result
}

function Invoke-ResultsPage($Result) {
    # the results page (amendment 235, 235.3 item 7, with 236.3 items 3 to 5): only after a line 2 that
    # started, was not interrupted and ended with exit 0, and only where the package stands under the
    # root, its command writes the page runs\RUNNAME.results.html beside the run folder, started as the
    # lines are, with its output in runs\RUNNAME.results.console.txt (written new at each start, as
    # Invoke-Convert writes its own). One window line where the page was written, else nothing: the
    # console file holds the reason. Nothing here changes the closing lines or the exit code, which stay
    # those of line 2; the step sets no deadline for its command
    $ready = -not $Result.Where -and -not $Result.NoStart -and $Result.Code -eq 0
    if (-not $ready) { return }
    if (-not [System.IO.File]::Exists((Join-Path $Root 'sketch2sim\optim\results_page\__main__.py'))) { return }
    $pageRel = $runRel + '.results.html'
    $console = Join-Path $Root ($runRel + '.results.console.txt')
    $pageArgs = @('-m', 'sketch2sim.optim.results_page', '--run', $runRel)
    $child = $null
    $written = $false
    $reason = $null
    try {
        $first = 'start ' + (Get-Facts) + ' ; args: ' + ($pageArgs -join ' ')
        [System.IO.File]::WriteAllText($console, $first + "`r`n", $Utf8)
        $written = $true
        $child = Start-Line $pageArgs $console
        $child.WaitForExit()
    } catch [System.Management.Automation.PipelineStoppedException] {
        throw
    } catch {
        # an error of the step itself stays out of the window (236.3 item 5)
        if ($null -eq $child) { $reason = 'the step could not start its command: ' + $_.Exception.Message }
    } finally {
        if ($null -ne $child) {
            # also after a Ctrl+C: the command's end is waited for, and the console file gets its last line
            $child.WaitForExit()
            Write-EndLine $console $child.ExitCode
            if ($child.ExitCode -eq 0 -and [System.IO.File]::Exists((Join-Path $Root $pageRel))) {
                Say ('results page: ' + $pageRel)
            }
        } else {
            # no command started (an error of the step, or a Ctrl+C before the start): where it can, the
            # console file gets the reason and a last line with a code word in place of an exit code, and
            # one not yet written this time is written new, with the arguments and without the facts
            if ($null -eq $reason) { $reason = 'the step ended before its command started' }
            try {
                $stamp = [DateTime]::UtcNow.ToString('yyyy-MM-dd HH:mm:ss', $Invariant)
                $tail = $reason + "`r`n" + 'end ' + $stamp + ' UTC ; exit not_started' + "`r`n"
                if ($written) {
                    [System.IO.File]::AppendAllText($console, $tail, $Utf8)
                } else {
                    $head = 'start ' + $stamp + ' UTC ; args: ' + ($pageArgs -join ' ') + "`r`n"
                    [System.IO.File]::WriteAllText($console, $head + $tail, $Utf8)
                }
            } catch {
            }
        }
    }
}

# ---------------------------------------------------------------- the run
[void](New-Item -ItemType Directory -Force -Path (Join-Path $Root 'runs'))
[void](New-Item -ItemType Directory -Force -Path (Join-Path $Root ('logs\notes_' + $Machine)))
if (-not $SearchOnly) {
    if ($Sheets) {
        Invoke-Convert
        # --reactions only where the conversion wrote reactions.json
        $hasReactions = [System.IO.File]::Exists((Join-Path $sheetsFull 'reactions.json'))
        Set-Lines
    }
    $result1 = Invoke-Line 1 $line1 $console1
    $script:ChainText = 'build exit ' + $result1.Code
    if ($result1.Where -or $result1.Code -ne 0 -or $StopAfter) {
        # line 2 runs only after line 1 ended with exit 0 and no -StopAfter was given
        Write-Closing 1 $result1
        exit $result1.Code
    }
}
$result2 = Invoke-Line 2 $line2 $console2
try {
    # the one step after line 2 (amendment 235, 235.3 item 7); the closing lines and the exit code below
    # stay those of line 2, also where the step fails or a Ctrl+C stops it
    Invoke-ResultsPage $result2
} finally {
    Write-Closing 2 $result2
    exit $result2.Code
}
