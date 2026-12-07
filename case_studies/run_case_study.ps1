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
#   -Case NAME       needed: the name of a case folder of case_studies (cs4, Test1 to Test6)
#   -Machine LABEL   a short label of this computer, letters and digits, at most 12 (default local)
#   -Attempt N       a whole number from 1 (default 1)
#   -RunName NAME    default: the case, _, the machine, the attempt (as Test1_B1 or cs4_A1); letters,
#                    digits, _ and - only; a name that begins with a_test, new_test, c_test or _ is refused
#   -StopAfter STAGE one stage from checks to dry_run: a check run, line 1 alone, no search
#   -SearchOnly      line 2 alone, into the run folder that line 1 made (also to start again a search
#                    that stopped before it began)
#   -PrintOnly       prints the facts and the two lines and starts nothing; it refuses only a case
#                    folder that lacks a file
#   -Py PATH         the Python to use (default: .venv\Scripts\python.exe of this clone)
#   Switches are given bare (-PrintOnly, not -PrintOnly:$true).
#
# The root is the folder above this script's own folder. Each line runs in the root through cmd.exe
# in this window, with PYTHONPATH (the root), PYTHONIOENCODING (utf-8) and PYTHONUNBUFFERED (1) given
# to the command alone: the script sets no variable of this window and does not change its folder.
# It never opens .env (it asks only whether the file stands), never removes a marker, never ends a
# process and makes no retry of its own. Its exit code is the exit code of the last command that
# ran; a refusal says why in one line, writes nothing and ends with exit 2.
# One Ctrl+C reaches the chain, which ends its stage, runs its audit and writes its records: the
# script then waits for the chain's end, writes the console file's last line, says where the chain
# was interrupted and ends with the chain's code; it starts no line after it.
# The console files: runs\RUNNAME.console.txt (line 1) and runs\RUNNAME.search.console.txt (line 2),
# UTF-8 without a byte order mark: a first line with the facts and the arguments, everything the
# command printed (both of its output streams, in order), and a last line "end TIME UTC ; exit N".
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
$SearchBudget = 220
$BudgetOrigins = @('base', 'screening', 'init', 'backbone', 'densify')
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

function Get-StageLabel([string]$Stage, [bool]$SearchLine) {
    # [N/10 stage]: a stage keeps its place among the ten in both lines; the audit that ends line 1 has no number
    $at = [Array]::IndexOf($StageNames, $Stage)
    if ($at -lt 0) { return '[' + $Stage + ']' }
    if ($Stage -eq 'audit' -and -not $SearchLine) { return '[audit]' }
    return '[' + ($at + 1) + '/10 ' + $Stage + ']'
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

function Read-JsonRows([string]$Path, [long]$Offset) {
    # the complete rows of a .jsonl file from byte $Offset on, in the file's order, and the byte place
    # after the last of them (as Read-NewLines of the readers' skeleton reads them)
    $result = @{ Rows = @(); Offset = $Offset }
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
    $rows = New-Object System.Collections.ArrayList
    foreach ($line in ([System.Text.Encoding]::UTF8.GetString($buffer, 0, $last + 1) -split "`r?`n")) {
        if ($line.Trim().Length -eq 0) { continue }
        $row = $null
        try { $row = ConvertFrom-Json -InputObject $line } catch { continue }
        if ($row -is [System.Management.Automation.PSCustomObject]) { [void]$rows.Add($row) }
    }
    $result.Rows = $rows.ToArray()
    $result.Offset = $Offset + $last + 1
    return $result
}

function Get-Newest([string[]]$Paths) {
    # the last of the paths by name (ordinal), or $null
    if ($null -eq $Paths -or $Paths.Count -eq 0) { return $null }
    $sorted = [string[]]@($Paths)
    [Array]::Sort($sorted, [System.StringComparer]::Ordinal)
    return $sorted[$sorted.Count - 1]
}

function Get-SearchState([string]$RunFolder) {
    # the search's ledger, the newest by name of search\*\search\*\evaluations.jsonl: the budgeted
    # solves recorded so far and the phase (the origin of the newest row)
    $state = @{ Ledger = $null; Budgeted = 0; Phase = $null }
    $top = Join-Path $RunFolder 'search'
    if (-not [System.IO.Directory]::Exists($top)) { return $state }
    $found = New-Object System.Collections.ArrayList
    foreach ($chainRun in @(Get-ChildItem -LiteralPath $top -Directory -ErrorAction SilentlyContinue)) {
        $inner = Join-Path $chainRun.FullName 'search'
        if (-not [System.IO.Directory]::Exists($inner)) { continue }
        foreach ($searchRun in @(Get-ChildItem -LiteralPath $inner -Directory -ErrorAction SilentlyContinue)) {
            $ledger = Join-Path $searchRun.FullName 'evaluations.jsonl'
            if ([System.IO.File]::Exists($ledger)) { [void]$found.Add($ledger) }
        }
    }
    $state.Ledger = Get-Newest ([string[]]$found.ToArray())
    if ($null -eq $state.Ledger) { return $state }
    foreach ($row in @((Read-JsonRows $state.Ledger 0).Rows)) {
        $origin = [string](Get-Field $row 'origin')
        if ($BudgetOrigins -contains $origin) { $state.Budgeted++ }
        if ($origin) { $state.Phase = $origin }
    }
    return $state
}

function Format-SearchState($State) {
    if ($null -eq $State.Ledger) { return 'no solve recorded yet (preparing)' }
    $text = ([string]$State.Budgeted) + ' of ' + $SearchBudget + ' budgeted solves done'
    if ($State.Phase) { $text += ', phase: ' + $State.Phase }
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
$Utf8 = New-Object System.Text.UTF8Encoding $false
$ProtectedLine = '?? tools/hysys_probes/results/probe16_cs4_oracle.hsc'
$InterruptCode = -1073741510

# ---------------------------------------------------------------- the parameters
if ($Case -notmatch '^[A-Za-z0-9_-]+$') {
    Stop-Refused '-Case must name a case folder of case_studies (letters, digits, _ and -)'
}
if ($Machine -notmatch '^[A-Za-z0-9]{1,12}$') {
    Stop-Refused ('-Machine must be letters and digits, at most 12 (given: ' + $Machine + ')')
}
if ($Attempt -notmatch '^[1-9][0-9]{0,5}$') {
    Stop-Refused ('-Attempt must be a whole number from 1 (given: ' + $Attempt + ')')
}
$caseFolders = @(Get-ChildItem -LiteralPath (Join-Path $Root 'case_studies') -Directory -ErrorAction SilentlyContinue |
    Where-Object { $_.Name -eq $Case })
if ($caseFolders.Count -ne 1) {
    Stop-Refused ('no case folder case_studies\' + $Case)
}
$Case = $caseFolders[0].Name
if (-not $RunName) { $RunName = $Case + '_' + $Machine + $Attempt }
if ($RunName -notmatch '^[A-Za-z0-9_-]+$') {
    Stop-Refused ('-RunName takes letters, digits, _ and - only (given: ' + $RunName + ')')
}
foreach ($prefix in @('a_test', 'new_test', 'c_test', '_')) {
    if ($RunName.StartsWith($prefix, [System.StringComparison]::OrdinalIgnoreCase)) {
        Stop-Refused ('-RunName may not begin with ' + $prefix + ' (given: ' + $RunName + ')')
    }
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
$caseRel = 'case_studies\' + $Case
foreach ($name in @('answers.json', 'source.json', 'drawing.json', ('setting_' + $Case + '.xlsx'), ('downloads\' + $Case + '.png'))) {
    if (-not (Test-Path -LiteralPath (Join-Path $Root ($caseRel + '\' + $name)) -PathType Leaf)) {
        Stop-Refused ('the case folder ' + $caseRel + ' lacks ' + $name)
    }
}
$hasReactions = Test-Path -LiteralPath (Join-Path $Root ($caseRel + '\reactions.json')) -PathType Leaf
if (-not $Py) { $Py = Join-Path $Root '.venv\Scripts\python.exe' }
$PyFull = $ExecutionContext.SessionState.Path.GetUnresolvedProviderPathFromPSPath($Py)

$runRel = 'runs\' + $RunName
$runFull = Join-Path $Root $runRel
$console1 = $runFull + '.console.txt'
$console2 = $runFull + '.search.console.txt'
$marker = 'logs\notes_' + $Machine + '\HYSYS_IN_USE_CS-' + $Machine + '.md'
$lineHead = @('tools\sprint\run_case.py', '--kind', 'development', '--case', $Case,
    '--image', ($caseRel + '\downloads\' + $Case + '.png'), '--workbook', ($caseRel + '\setting_' + $Case + '.xlsx'),
    '--answers', ($caseRel + '\answers.json'), '--source-sheet', ($caseRel + '\source.json'),
    '--run-folder', $runRel, '--marker', $marker)
$lineMode = @('--agents', 'on', '--live-llm', '--cards', 'basis,reviewer', '--free-rounds', 'on')
$lineProf = @('--solve-budget', [string]$SearchBudget, '--morris-r', '4', '--backbone-evals', '24', '--seed', '1', '--search-nets', 'test')
$lineMore = @()
if ($hasReactions) { $lineMore = @('--reactions', ($caseRel + '\reactions.json')) }
$lastStage = 'dry_run'
if ($StopAfter) { $lastStage = $StopAfter }
$line1 = @($lineHead + @('--deadline-min', '460') + $lineMode + @('--stop-after', $lastStage) + $lineProf + $lineMore)
$line2 = @($lineHead + @('--deadline-min', '1800') + $lineMode + @('--search-only') + $lineProf + $lineMore)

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
    $envText = 'no'
    if (Test-Path -LiteralPath (Join-Path $Root '.env') -PathType Leaf) { $envText = 'yes' }
    $keyText = 'no'
    if (Test-Path -LiteralPath 'Env:OPENAI_API_KEY') { $keyText = 'yes' }
    return ((Get-Stamp) + ' UTC ; head ' + $headCommit + ' ; machine ' + $env:COMPUTERNAME + ' ; python ' + $pyText +
        ' ; .env at the root: ' + $envText + ' ; OPENAI_API_KEY in the window: ' + $keyText +
        ' ; git status --porcelain lines: ' + $statusCount)
}

if ($PrintOnly) {
    Say ('facts: ' + (Get-Facts))
    Say ('root: ' + $Root)
    Say ('line 1: ' + ($line1 -join ' '))
    Say ('line 2: ' + ($line2 -join ' '))
    if ($SearchOnly) {
        Say 'with -SearchOnly line 2 alone runs, into the run folder that line 1 made'
    } elseif ($StopAfter) {
        Say ('with -StopAfter line 1 alone runs and ends after stage ' + $StopAfter + ': a check run, no search')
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
if (-not (Test-Path -LiteralPath (Join-Path $Root '.env') -PathType Leaf) -and -not (Test-Path -LiteralPath 'Env:OPENAI_API_KEY')) {
    Stop-Refused 'neither a file .env at the root nor the name OPENAI_API_KEY in the window: the agents need the key'
}
if ($SearchOnly) {
    if (-not (Test-Path -LiteralPath $runFull -PathType Container)) {
        Stop-Refused ('with -SearchOnly the run folder ' + $runRel + ' must stand: line 1 makes it')
    }
} else {
    foreach ($taken in @($runRel, ($runRel + '.console.txt'), ($runRel + '.search.console.txt'))) {
        if (Test-Path -LiteralPath (Join-Path $Root $taken)) {
            Stop-Refused ($taken + ' stands already: a run name takes one line 1 and one line 2; give another -Attempt or -RunName')
        }
    }
}
foreach ($argument in @($PyFull, $console1, $console2) + $line1 + $line2) {
    # each argument goes to cmd.exe in double quotes: a double quote, a percent sign (cmd expands
    # %NAME%) or a backslash at the end would change the command
    if ($argument.Contains('"') -or $argument.Contains('%') -or $argument.EndsWith('\')) {
        Stop-Refused ('an argument holds a double quote or a percent sign or ends with a backslash: ' + $argument)
    }
}
$gitStatus = Invoke-Git @('status', '--porcelain', '--untracked-files=all')
if ($gitStatus.Missing) {
    Stop-Refused 'git is missing: the script runs only in a clone, with git on the PATH'
}
if ($gitStatus.Code -ne 0) {
    Stop-Refused ('git status failed (exit ' + $gitStatus.Code + ') at the root ' + $Root + ': the script runs only in a clone')
}
$others = @($gitStatus.Lines | Where-Object { $_ -cne $ProtectedLine })
if ($others.Count -gt 0) {
    Stop-Refused ('git status --porcelain shows ' + $others.Count + ' line(s) beside the protected file, the first: ' + $others[0] + ' (start from a clean clone)')
}

# ---------------------------------------------------------------- one line, with its progress
$ComSpec = $env:ComSpec
if (-not $ComSpec) { $ComSpec = Join-Path $env:SystemRoot 'System32\cmd.exe' }
$HysysLeft = 'HYSYS and the marker may be left: check Task Manager and logs\notes_' + $Machine + ' before a new start; the script removes nothing'
$RetryLine = 'powershell -NoProfile -ExecutionPolicy Bypass -File case_studies\run_case_study.ps1 -Case ' + $Case + ' -Machine ' + $Machine + ' -RunName ' + $RunName + ' -SearchOnly'
if ($PSBoundParameters.ContainsKey('Py')) { $RetryLine += ' -Py ''' + $PyFull.Replace("'", "''") + '''' }
$script:ChainText = 'chain not run (-SearchOnly)'

function Start-Line([string[]]$LineArgs, [string]$Console) {
    # cmd.exe /d /s /c ""PY" "ARG" ... >> "CONSOLE" 2>&1" in this window's console: the window stays
    # free for the progress, both output streams go in order into the one console file, Ctrl+C
    # reaches the chain, and the exit code is the command's own
    $quoted = (@($PyFull) + $LineArgs | ForEach-Object { '"' + $_ + '"' }) -join ' '
    $start = New-Object System.Diagnostics.ProcessStartInfo
    $start.FileName = $ComSpec
    $start.Arguments = '/d /s /c "' + $quoted + ' >> "' + $Console + '" 2>&1"'
    $start.UseShellExecute = $false
    $start.WorkingDirectory = $Root
    $start.EnvironmentVariables['PYTHONPATH'] = $Root
    $start.EnvironmentVariables['PYTHONIOENCODING'] = 'utf-8'
    $start.EnvironmentVariables['PYTHONUNBUFFERED'] = '1'
    return [System.Diagnostics.Process]::Start($start)
}

function New-Watch([int]$Number) {
    # what the script has read of the run folder's records: only the rows written after this start
    $watch = @{
        Line = $Number; SearchLine = ($Number -eq 2)
        Log = (Join-Path $runFull 'run_case_log.jsonl'); Status = (Join-Path $runFull 'status.jsonl')
        LogAt = [long]0; StatusAt = [long]0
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
    } elseif ([string]$exitValue -eq '0') {
        Say ($label + ' passed')
    } elseif ([string]$exitValue -eq '3') {
        Say ($label + ' FAILED: the answer check or the freeze check (see answer_check.txt, freeze_check.txt); chain exit 3')
    } else {
        $text = $label + ' FAILED: chain exit ' + $exitValue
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
    if ((Get-Field $Row 'interrupted') -eq $true) {
        $text = $label + ' interrupted (Ctrl+C): exit code ' + $codeText + (Get-Took $Row)
    } elseif ((Get-Field $Row 'child_started') -eq $false) {
        $text = $label + ' not started (exit code ' + $codeText + ')'
    } elseif ($codeText -eq '0') {
        $text = $label + ' done: exit 0' + (Get-Took $Row)
    } else {
        $text = $label + ' FAILED: exit ' + $codeText + (Get-Took $Row)
        if ((Get-Field $Row 'timed_out') -eq $true) { $text += ' (timed out)' }
    }
    if ($stage -eq 'accept') {
        $reviewer = Get-Field $Row 'reviewer_exit'
        if ($null -ne $reviewer) { $text += '; reviewer exit ' + $reviewer }
        if ((Get-Field $Row 'reviewer_interrupted') -eq $true) { $text += '; reviewer interrupted' }
    }
    if ($stage -eq 'search') { $text += '; ' + (Format-SearchState (Get-SearchState $runFull)) }
    Say $text
}

function Write-StatusRow($Watch, $Row) {
    $stage = [string](Get-Field $Row 'stage')
    $Watch.Ended[$stage] = $true
    if ($Watch.Stage -eq $stage) { $Watch.Stage = $null }
    if ($stage -eq 'checks' -and (Get-Field $Row 'interrupted') -ne $true) {
        $Watch.ChecksRow = $Row
        return
    }
    if ($stage -eq 'search') { $Watch.SearchRow = $Row }
    Write-StageEnd $Watch $Row
}

function Write-HeldRows($Watch, [bool]$All) {
    # the status rows read so far whose stage has shown its start, in the file's order (with $All:
    # every one of them, after the command's end)
    $keep = New-Object System.Collections.ArrayList
    foreach ($row in @($Watch.Held)) {
        if ($All -or $Watch.Started.Contains([string](Get-Field $row 'stage'))) {
            Write-StatusRow $Watch $row
        } else {
            [void]$keep.Add($row)
        }
    }
    $Watch.Held = $keep
}

function Show-Progress($Watch) {
    # the new rows of run_case_log.jsonl first, then those of status.jsonl: the chain writes a
    # stage's status row before the next stage's start row, so that every status row that comes
    # before a start row read here has been read too; the rows of each file in the file's order,
    # and a status row waits until the start row of its stage has been shown
    $got = Read-JsonRows $Watch.Log $Watch.LogAt
    $Watch.LogAt = $got.Offset
    $logRows = @($got.Rows)
    $got = Read-JsonRows $Watch.Status $Watch.StatusAt
    $Watch.StatusAt = $got.Offset
    foreach ($row in @($got.Rows)) { [void]$Watch.Held.Add($row) }
    foreach ($row in $logRows) {
        $what = [string](Get-Field $row 'event')
        if ($what -eq 'start') {
            $Watch.StartRow = $row
            Say ('the chain command has taken ' + $runRel + ' (process ' + (Get-Field $row 'pid') + ')')
        } elseif ($what -eq 'stage_deadline') {
            $stage = [string](Get-Field $row 'stage')
            if ($InnerSteps.ContainsKey($stage)) { continue }
            Write-HeldRows $Watch $false
            if ($null -ne $Watch.ChecksRow -and $stage -ne 'audit') { Write-ChecksVerdict $Watch 'passed' }
            $label = Get-StageLabel $stage $Watch.SearchLine
            $words = $StageWords[$stage]
            if (-not $words) { $words = 'Running' }
            Say ($label + ' ' + $words + '...')
            [void]$Watch.Started.Add($stage)
            $since = ConvertTo-Utc (Get-Field $row 'utc')
            if ($null -eq $since) { $since = [DateTime]::UtcNow }
            $Watch.Stage = $stage
            $Watch.Label = $label
            $Watch.Since = $since
            $Watch.NextBeat = $since.AddSeconds(120)
            $Watch.NextSearch = $since.AddSeconds(300)
        } elseif ($what -eq 'interrupted') {
            Write-HeldRows $Watch $false
            $Watch.InterruptAt = [string](Get-Field $row 'at')
            Say ('interrupted at ' + $Watch.InterruptAt + ': the chain runs its audit and writes its records, then its last line; do not close this window')
        } elseif ($what -eq 'end') {
            Write-HeldRows $Watch $false
            $Watch.EndRow = $row
            if ($null -ne $Watch.ChecksRow) { Write-ChecksVerdict $Watch 'end' }
        }
    }
    Write-HeldRows $Watch $false
    if ($Watch.Stage) {
        $now = [DateTime]::UtcNow
        $elapsed = ($now - $Watch.Since).TotalSeconds
        if ($Watch.Stage -eq 'search') {
            if ($now -ge $Watch.NextSearch) {
                Say ($Watch.Label + ' ' + (Format-SearchState (Get-SearchState $runFull)) + '; ' + (Format-Minutes $elapsed) + ' so far')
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
            Write-ChecksVerdict $Watch ('no end row; chain exit ' + $Code)
        }
    }
    foreach ($stage in @($Watch.Started)) {
        if (-not $Watch.Ended.ContainsKey($stage)) {
            Say ((Get-StageLabel $stage $Watch.SearchLine) + ' ended without its record (chain exit ' + $Code + ')')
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
        Say ('run ' + $RunName + ': chain interrupted at ' + $Where + ' (no exit code); search not run')
    } else {
        Say ('run ' + $RunName + ': ' + $script:ChainText + '; search interrupted at ' + $Where + ' (no exit code)')
    }
    Say $HysysLeft
}

function Invoke-Line([int]$Number, [string[]]$LineArgs, [string]$Console) {
    if ($Number -eq 1) {
        $opening = 'line 1: the chain (stages 1 to ' + ([Array]::IndexOf($StageNames, $lastStage) + 1) + ', checks to ' + $lastStage + ')'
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
    $consoleRel = $Console.Substring($Root.Length).TrimStart('\')
    Say $first
    Say ('the command''s output goes to ' + $consoleRel)
    $watch = New-Watch $Number
    $child = $null
    $code = $null
    $stopped = $true
    try {
        $child = Start-Line $LineArgs $Console
        while (-not $child.WaitForExit(3000)) { Show-Progress $watch }
        $stopped = $false
    } finally {
        if ($null -ne $child) {
            # after one Ctrl+C (or an error of this script) the chain may still write its records:
            # wait for its end, then write the console file's last line with .NET calls alone
            if (-not $child.HasExited) { Write-Host 'waiting for the chain to write its interrupt records' }
            $child.WaitForExit()
            $code = $child.ExitCode
            $lead = ''
            $tail = $null
            try {
                $tail = [System.IO.File]::Open($Console, [System.IO.FileMode]::Open, [System.IO.FileAccess]::Read, [System.IO.FileShare]::ReadWrite)
                if ($tail.Length -gt 0) {
                    [void]$tail.Seek(-1, [System.IO.SeekOrigin]::End)
                    if ($tail.ReadByte() -ne 10) { $lead = "`r`n" }
                }
            } catch {
                $lead = ''
            } finally {
                if ($null -ne $tail) { $tail.Dispose() }
            }
            [System.IO.File]::AppendAllText($Console, $lead + 'end ' + [DateTime]::UtcNow.ToString('yyyy-MM-dd HH:mm:ss', $Invariant) + ' UTC ; exit ' + $code + "`r`n", $Utf8)
            if ($stopped) {
                try {
                    Show-Progress $watch
                    Close-Line $watch $code
                } catch {
                    Write-Host ('the last rows could not be shown: ' + $_.Exception.Message)
                }
                $where = Get-Interrupt $watch $code
                if ($where) {
                    Say-Interrupted $Number $where
                } else {
                    Write-Host ('run ' + $RunName + ': this script stopped while line ' + $Number + ' ran; the command ended with exit ' + $code)
                }
                exit $code
            }
        }
    }
    Show-Progress $watch
    Close-Line $watch $code
    return @{ Code = $code; Where = (Get-Interrupt $watch $code); NoStart = ($null -eq $watch.StartRow); SearchRow = $watch.SearchRow; ConsoleRel = $consoleRel }
}

function Write-NoRecord($Result) {
    # a command that wrote no row: the chain refused it (exit 2), or it ended before its start row
    if ($Result.Code -eq 2) {
        Say ('refused by the chain (exit 2); see the console file ' + $Result.ConsoleRel)
    } else {
        Say ('the command wrote no record (exit ' + $Result.Code + '); see the console file ' + $Result.ConsoleRel)
    }
}

function Write-StopRecord {
    if ([System.IO.File]::Exists((Join-Path $runFull 'stop_record_public.json'))) {
        Say ('stop record: ' + $runRel + '\stop_record_public.json stands')
    }
}

function Write-SearchStop($Result) {
    # after exit 4 or 5 of line 2: the search's own status row says whether its child had started;
    # $true when the line says where the stop record stands
    $row = $Result.SearchRow
    if ($null -eq $row) { return $false }
    if ((Get-Field $row 'child_started') -eq $false) {
        Say ('the search stopped before it began (exit ' + $Result.Code + '): once no AspenHysys runs and no file logs\notes_*\HYSYS_IN_USE_*.md is left, start the same line with -SearchOnly; this script makes no retry, removes no marker and ends no process:')
        Say ('    ' + $RetryLine)
        return $false
    }
    $codeText = 'none'
    if ($null -ne (Get-Field $row 'exit_code')) { $codeText = [string](Get-Field $row 'exit_code') }
    $timedText = ([string]((Get-Field $row 'timed_out') -eq $true)).ToLowerInvariant()
    Say ('the search ran and stopped (exit_code ' + $codeText + ', timed_out ' + $timedText + '); see stop_record_public.json in ' + $runRel)
    return $true
}

# ---------------------------------------------------------------- the run
[void](New-Item -ItemType Directory -Force -Path (Join-Path $Root 'runs'))
[void](New-Item -ItemType Directory -Force -Path (Join-Path $Root ('logs\notes_' + $Machine)))
$lastCode = 0
$result1 = $null
if (-not $SearchOnly) {
    $result1 = Invoke-Line 1 $line1 $console1
    $lastCode = $result1.Code
    if ($result1.Where) {
        Say-Interrupted 1 $result1.Where
        exit $lastCode
    }
    if ($result1.NoStart) {
        Write-NoRecord $result1
    } elseif ($result1.Code -ne 0) {
        Write-StopRecord
    }
    $script:ChainText = 'chain exit ' + $result1.Code
}
if ($SearchOnly -or ($result1.Code -eq 0 -and -not $StopAfter)) {
    $result2 = Invoke-Line 2 $line2 $console2
    $lastCode = $result2.Code
    if ($result2.Where) {
        Say-Interrupted 2 $result2.Where
        exit $lastCode
    }
    if ($result2.NoStart) {
        Write-NoRecord $result2
    } elseif ($result2.Code -ne 0) {
        $said = $false
        if ($result2.Code -eq 4 -or $result2.Code -eq 5) { $said = Write-SearchStop $result2 }
        if (-not $said) { Write-StopRecord }
    }
    Say ('run ' + $RunName + ': ' + $script:ChainText + '; search exit ' + $result2.Code)
} else {
    Say ('run ' + $RunName + ': ' + $script:ChainText + '; search not run')
}
exit $lastCode
