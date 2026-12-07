# run_case_study.ps1: runs one case study of this folder by the two lines of the chain command,
# tools\sprint\run_case.py, and shows in this window what the run is doing, stage by stage
# (amendment 217, 217.2, item 5). For Windows PowerShell 5.1. Start it from any folder, e.g.
#
#   .\case_studies\run_case_study.ps1 -Case Test1 -Machine B            line 1, then line 2
#   .\case_studies\run_case_study.ps1 -Case cs4 -Machine A -StopAfter dry_run   a check run: line 1 alone
#   .\case_studies\run_case_study.ps1 -Case Test1 -Machine B -SearchOnly       line 2 alone
#   .\case_studies\run_case_study.ps1 -Case Test1 -Machine B -PrintOnly        prints, starts nothing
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
#   -SearchOnly      line 2 alone, into the run folder that line 1 made (also to start a search again
#                    that stopped before it began)
#   -PrintOnly       prints the facts and the two lines and starts nothing; it refuses only a case
#                    folder that lacks a file
#   -Py PATH         the Python to use (default: .venv\Scripts\python.exe of this clone)
#
# The root is the folder above this script's own folder. The script works from the root, sets
# PYTHONPATH to the root for its own process and puts back what stood before when it ends. It never
# opens .env (it asks only whether the file stands), never removes a marker, never ends a process and
# makes no retry of its own. Its exit code is the exit code of the last command that ran; a refusal
# says why in one line, writes nothing and ends with exit 2.
# The console files: runs\RUNNAME.console.txt (line 1) and runs\RUNNAME.search.console.txt (line 2),
# in UTF-8: a first line with the facts and the arguments, everything the command printed (its error
# output included), and a last line "end TIME UTC ; exit N".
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

function Say([string]$Text) {
    Write-Host $Text
}

function Stop-Refused([string]$Why) {
    Write-Host ('refused: ' + $Why)
    exit 2
}

$Root = Split-Path -Parent $PSScriptRoot
$ProtectedLine = '?? tools/hysys_probes/results/probe16_cs4_oracle.hsc'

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
    $ErrorActionPreference = 'Continue'
    $global:LASTEXITCODE = -1
    $out = $null
    try {
        $out = & git -C $Root @GitArgs 2>$null
    } catch {
        return @{ Code = -1; Lines = @() }
    }
    $lines = @($out | Where-Object { $null -ne $_ } | ForEach-Object { [string]$_ } | Where-Object { $_.Length -gt 0 })
    return @{ Code = $global:LASTEXITCODE; Lines = $lines }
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
    Say 'each line runs from the root with this Python and PYTHONPATH set to the root; -PrintOnly started nothing'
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
$gitStatus = Invoke-Git @('status', '--porcelain', '--untracked-files=all')
if ($gitStatus.Code -ne 0) {
    Stop-Refused ('git status failed at the root ' + $Root + ': the script runs only in a clone')
}
$others = @($gitStatus.Lines | Where-Object { $_ -ne $ProtectedLine })
if ($others.Count -gt 0) {
    Stop-Refused ('git status --porcelain shows ' + $others.Count + ' line(s) beside the protected file, the first: ' + $others[0] + ' (start from a clean clone)')
}

# ---------------------------------------------------------------- one line, with its progress
$HostExe = Join-Path $PSHOME 'powershell.exe'
if (-not (Test-Path -LiteralPath $HostExe -PathType Leaf)) { $HostExe = Join-Path $PSHOME 'pwsh.exe' }

function Start-Line([string[]]$LineArgs, [string]$Console) {
    # the command in a child PowerShell of this window, its output appended to the console file as
    # the kit does it (UTF-8), so that this script stays free to read the run folder meanwhile
    $quoted = @($LineArgs | ForEach-Object { "'" + ($_ -replace "'", "''") + "'" })
    $text = "`$ErrorActionPreference = 'Continue'`r`n" +
        "`$ProgressPreference = 'SilentlyContinue'`r`n" +
        "`$PSDefaultParameterValues['Out-File:Encoding'] = 'utf8'`r`n" +
        "`$global:LASTEXITCODE = 99`r`n" +
        "& '" + ($PyFull -replace "'", "''") + "' " + ($quoted -join ' ') + " *>> '" + ($Console -replace "'", "''") + "'`r`n" +
        "exit `$LASTEXITCODE`r`n"
    $start = New-Object System.Diagnostics.ProcessStartInfo
    $start.FileName = $HostExe
    $start.Arguments = '-NoProfile -NonInteractive -EncodedCommand ' + [Convert]::ToBase64String([System.Text.Encoding]::Unicode.GetBytes($text))
    $start.UseShellExecute = $false
    $start.WorkingDirectory = $Root
    return [System.Diagnostics.Process]::Start($start)
}

function New-Watch([int]$Number) {
    # what this script has read of the run folder's records; only rows written after the start count
    $watch = @{ Line = $Number; Log = (Join-Path $runFull 'run_case_log.jsonl'); Status = (Join-Path $runFull 'status.jsonl')
        LogAt = [long]0; StatusAt = [long]0; Stage = $null; Label = $null; Since = $null; NextBeat = $null; NextSearch = $null }
    if ([System.IO.File]::Exists($watch.Log)) { $watch.LogAt = (New-Object System.IO.FileInfo -ArgumentList $watch.Log).Length }
    if ([System.IO.File]::Exists($watch.Status)) { $watch.StatusAt = (New-Object System.IO.FileInfo -ArgumentList $watch.Status).Length }
    return $watch
}

function Show-Progress($Watch) {
    $searchLine = ($Watch.Line -eq 2)
    $items = New-Object System.Collections.ArrayList
    $got = Read-JsonRows $Watch.Log $Watch.LogAt
    $Watch.LogAt = $got.Offset
    $count = 0
    foreach ($row in $got.Rows) {
        $count++
        [void]$items.Add([pscustomobject]@{ When = [string](Get-Field $row 'utc'); Order = 1; N = $count; Kind = 'log'; Row = $row })
    }
    $got = Read-JsonRows $Watch.Status $Watch.StatusAt
    $Watch.StatusAt = $got.Offset
    foreach ($row in $got.Rows) {
        $count++
        [void]$items.Add([pscustomobject]@{ When = [string](Get-Field $row 'end'); Order = 0; N = $count; Kind = 'status'; Row = $row })
    }
    foreach ($item in @($items | Sort-Object When, Order, N)) {
        $row = $item.Row
        if ($item.Kind -eq 'log') {
            $what = [string](Get-Field $row 'event')
            if ($what -eq 'start') {
                Say ('   the chain command has taken ' + $runRel + ' (process ' + (Get-Field $row 'pid') + ')')
            } elseif ($what -eq 'stage_deadline') {
                $stage = [string](Get-Field $row 'stage')
                if ($InnerSteps.ContainsKey($stage)) {
                    Say ((Get-StageLabel $InnerSteps[$stage] $searchLine) + ' inner step ' + $stage + ' started')
                } else {
                    $label = Get-StageLabel $stage $searchLine
                    $words = $StageWords[$stage]
                    if (-not $words) { $words = 'Running' }
                    Say ($label + ' ' + $words + '...')
                    $since = ConvertTo-Utc (Get-Field $row 'utc')
                    if ($null -eq $since) { $since = [DateTime]::UtcNow }
                    $Watch.Stage = $stage
                    $Watch.Label = $label
                    $Watch.Since = $since
                    $Watch.NextBeat = $since.AddSeconds(120)
                    $Watch.NextSearch = $since.AddSeconds(300)
                }
            }
        } else {
            $stage = [string](Get-Field $row 'stage')
            $label = Get-StageLabel $stage $searchLine
            $code = Get-Field $row 'exit_code'
            $codeText = 'none'
            if ($null -ne $code) { $codeText = [string]$code }
            $began = ConvertTo-Utc (Get-Field $row 'start')
            $ended = ConvertTo-Utc (Get-Field $row 'end')
            $word = 'Done'
            $took = ''
            if ($codeText -ne '0') { $word = 'Stopped' }
            if ($null -ne $began -and $null -ne $ended) { $took = ' after ' + (Format-Span ($ended - $began).TotalSeconds) }
            $text = $label + ' ' + $word + ': exit ' + $codeText + $took
            if ($stage -eq 'search') {
                $rows = Get-SearchRows $runFull
                if ($null -eq $rows) { $rows = 0 }
                $text += '; rows written: ' + $rows + ' of the budget of ' + $SearchBudget
            }
            Say $text
            if ($Watch.Stage -eq $stage) { $Watch.Stage = $null }
        }
    }
    if ($Watch.Stage) {
        $now = [DateTime]::UtcNow
        $sofar = Format-Span ($now - $Watch.Since).TotalSeconds
        if ($Watch.Stage -eq 'search') {
            if ($now -ge $Watch.NextSearch) {
                $rows = Get-SearchRows $runFull
                if ($null -eq $rows) { $rows = 0 }
                Say ($Watch.Label + ' rows written so far: ' + $rows + ' of the budget of ' + $SearchBudget + '; ' + $sofar + ' so far')
                $Watch.NextSearch = $now.AddSeconds(300)
            }
        } elseif ($now -ge $Watch.NextBeat) {
            $extra = ''
            if ($Watch.Stage -eq 'loop') {
                $rounds = Get-LoopRounds $runFull
                if ($null -ne $rounds) { $extra = '; rows in rounds.jsonl: ' + $rounds }
            }
            Say ($Watch.Label + ' still running: ' + $sofar + ' so far' + $extra)
            $Watch.NextBeat = $Watch.NextBeat.AddSeconds(120)
            if ($Watch.NextBeat -le $now) { $Watch.NextBeat = $now.AddSeconds(120) }
        }
    }
}

function Invoke-Line([int]$Number, [string[]]$LineArgs, [string]$Console) {
    $first = 'start ' + (Get-Facts) + ' ; args: ' + ($LineArgs -join ' ')
    if (Test-Path -LiteralPath $Console) {
        Add-Content -LiteralPath $Console -Value $first -Encoding UTF8
    } else {
        Set-Content -LiteralPath $Console -Value $first -Encoding UTF8
    }
    Say $first
    Say ('line ' + $Number + ' of run ' + $RunName + ' started; its output goes to ' + $Console.Substring($Root.Length).TrimStart('\'))
    $watch = New-Watch $Number
    $child = Start-Line $LineArgs $Console
    while (-not $child.WaitForExit(2000)) { Show-Progress $watch }
    $child.WaitForExit()
    $code = $child.ExitCode
    Show-Progress $watch
    Add-Content -LiteralPath $Console -Value ('end ' + (Get-Stamp) + ' UTC ; exit ' + $code) -Encoding UTF8
    return $code
}

function Test-SearchBegan {
    # whether the last row of search in status.jsonl says that the search's child started
    $rows = @((Read-JsonRows (Join-Path $runFull 'status.jsonl') 0).Rows | Where-Object { (Get-Field $_ 'stage') -eq 'search' })
    if ($rows.Count -eq 0) { return $false }
    return ((Get-Field $rows[-1] 'child_started') -ne $false)
}

$oldPythonPath = $env:PYTHONPATH
$code1 = $null
$code2 = $null
$lastCode = 0
Push-Location -LiteralPath $Root
try {
    $env:PYTHONPATH = $Root
    [void](New-Item -ItemType Directory -Force -Path (Join-Path $Root 'runs'))
    [void](New-Item -ItemType Directory -Force -Path (Join-Path $Root ('logs\notes_' + $Machine)))
    if (-not $SearchOnly) {
        $code1 = Invoke-Line 1 $line1 $console1
        $lastCode = $code1
    }
    if ($SearchOnly -or ($code1 -eq 0 -and -not $StopAfter)) {
        $code2 = Invoke-Line 2 $line2 $console2
        $lastCode = $code2
    }
    $chainText = 'chain not run (-SearchOnly)'
    if ($null -ne $code1) { $chainText = 'chain exit ' + $code1 }
    $searchText = 'search not run'
    if ($null -ne $code2) { $searchText = 'search exit ' + $code2 }
    if ($null -ne $code2 -and ($code2 -eq 4 -or $code2 -eq 5)) {
        if ($code2 -eq 5 -or -not (Test-SearchBegan)) {
            Say ('the search stopped before it began (exit ' + $code2 + '): the same line with -SearchOnly starts it again once no AspenHysys runs and no file logs\notes_*\HYSYS_IN_USE_*.md is left; this script makes no retry, removes no marker and ends no process')
            Say ('    .\case_studies\run_case_study.ps1 -Case ' + $Case + ' -Machine ' + $Machine + ' -RunName ' + $RunName + ' -SearchOnly')
        } else {
            Say ('the search stopped after its child had started (exit ' + $code2 + '): the chain command allows no retry of it; read stop_record_public.json in ' + $runRel)
        }
    }
    Say ('run ' + $RunName + ': ' + $chainText + '; ' + $searchText)
} finally {
    if ($null -eq $oldPythonPath) {
        Remove-Item -LiteralPath 'Env:PYTHONPATH' -ErrorAction SilentlyContinue
    } else {
        $env:PYTHONPATH = $oldPythonPath
    }
    Pop-Location
}
exit $lastCode
