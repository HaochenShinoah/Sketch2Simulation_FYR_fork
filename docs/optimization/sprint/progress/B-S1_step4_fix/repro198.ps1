# B-S1, 6 Dec: runs check 4's search for the reactions sheet, taken line for line from a script of step 4 (from the line
# '    $rxArgs = @()' to the line before '    if ($Which -eq 'whole') {'), with its own Say and Sha, on a chain folder's
# command record and hand-over note and a code folder. Reads only; Say writes into -Logs. Prints PASS with the arguments, or
# STOP with the error's id (and the thrown text where the script throws a text).
param([string]$Script, [string]$Chain, [string]$Code, [string]$Logs)
$ErrorActionPreference = 'Stop'
$lines = [System.IO.File]::ReadAllLines($Script)
$say = @($lines | Where-Object { $_.StartsWith('function Say(') })
$sha = @($lines | Where-Object { $_.StartsWith('function Sha(') })
if ($say.Count -ne 1 -or $sha.Count -ne 1) { 'HARNESS: Say or Sha not found once'; exit 3 }
$i0 = [Array]::IndexOf($lines, '    $rxArgs = @()')
$i1 = if ($i0 -ge 0) { [Array]::IndexOf($lines, '    if ($Which -eq ''whole'') {', $i0) } else { -1 }
if ($i0 -lt 0 -or $i1 -le $i0) { 'HARNESS: block not found'; exit 3 }
$block = ($lines[$i0..($i1 - 1)] -join "`n")
. ([scriptblock]::Create($say[0]))
. ([scriptblock]::Create($sha[0]))
$code = $Code; $Which = 'whole'; $logs = $Logs
$cmd = Get-Content -Raw -Encoding UTF8 -LiteralPath ("$Chain\" + 'run' + '_case_command.json') | ConvertFrom-Json
$h = Get-Content -Raw -Encoding UTF8 -LiteralPath "$Chain\base\handover.json" | ConvertFrom-Json
"block: lines $($i0 + 1) to $i1 of the script"
try {
    . ([scriptblock]::Create($block))
    'PASS: ' + ($rxArgs -join ' ')
} catch {
    $id = [string]$_.FullyQualifiedErrorId
    if ($id -eq $_.Exception.Message) { 'STOP: thrown: ' + $id } else { 'STOP: ' + ($id -split ',')[0] }
}
