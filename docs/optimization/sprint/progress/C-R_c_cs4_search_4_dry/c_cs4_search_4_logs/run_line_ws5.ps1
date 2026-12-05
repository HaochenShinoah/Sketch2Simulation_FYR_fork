# AMENDMENT 165, 165.4, item 2: THE LINE OF 07:38 UTC ONCE MORE, FROM THE NEXT BUILD ced449f (named by the advising
# session after c03f414, with A-S1's fix of the launcher's two lists of units, 165.3), in a fresh run folder, on
# the same base runs\c_cs4_2\base (made from 4d0627b). The guards changed for the new build only, as from
# c03f414 (run_line_ws4.ps1): HEAD must be the build ced449f, and the commit that the chain's run_case_command.json
# names must be 4d0627b, the build of the base. Every flag and every environment variable of the line is
# unchanged. The comment below is the line's of 07:38 UTC.
# The whole case's step search with A1's cards on, FROM BUILD 4d0627b (amendment 156, 156.2, item 2: "then on its
# base the step search with --cards a1, --reactions and the drill by the word init2, WITHOUT --optimizer
# sobol_factor, at the profile's budget"; 155.4, item 7), on machine C, by C-R, from the main checkout detached at
# 4d0627b (b77c394 with the larger initial design, its two guards and item 1 of record_check for init2; 156.1), on
# the base of item 7's chain run again from 4d0627b (runs\c_cs4_2\base, made with --cards basis,reviewer), into
# a fresh run folder with its dry run on this build (156.1: guard 1 refuses a try of record in a folder begun
# before the rule, exit 4).
# THE LINE is A-S1's line for the whole case's search (A-S1's note, section "135.3, item 5: THE WHOLE CASE'S SEARCH
# FROM A CHAIN BASE": the section's exact line with the chain's files and --reactions right after --workbook; 143.2,
# item 3 (b) adapts it to another machine): machine C's paths (--base the base folder of item 7 again; --workbook
# and --reactions the chain's recorded inputs, each checked against the hand-over note's SHA-256; a fresh run
# folder; C-R's marker file), every other flag and every environment variable as in that line, with --cards a1
# added and --crash-drill-after init2 in the dry run and the start alike (148.1, item 1; 144.1, item 2 (d)).
# --solve-budget 220, the profile's budget; --deadline-min 730, the build's RECORD_DEADLINE_MIN. No --optimizer
# sobol_factor (153.3; 156.2, item 2).
#   -Mode dry : the launcher's dry run (one live call of A1, with its cards; no HYSYS; the marker for a moment);
#               it prints guard 2's lines, the rows before the backbone against the budget (156.2, item 5 (a)).
#   -Mode run : the search, once per folder. It reuses A1's stored answer.
# A development run and a step toward the minimum target (145.1, 146.5): no run of record.
param(
    [Parameter(Mandatory = $true)][ValidateSet('dry', 'run')][string]$Mode,
    [Parameter(Mandatory = $true)][ValidatePattern('^c_cs4_search_[0-9]+$')][string]$Folder
)
$ErrorActionPreference = 'Stop'
$build = 'ced449faa9a047cd9fede9d525a5c8b185b66126'
$chainBuild = '4d0627b294c23b3791cfecf28a89cf870f1d1885'
$drill = 'init2'
$root = 'C:\work\Sketch2Simulation_FYR_fork'
$chain = 'runs\c_cs4_2'
$folderPath = "$root\runs\$Folder"
Set-Location $root
# the checkout: detached at the build, no tracked change
$head = (git rev-parse HEAD).Trim()
if ($head -ne $build) { throw "guard: HEAD is $head, not the build $build" }
git symbolic-ref -q HEAD | Out-Null
if ($LASTEXITCODE -eq 0) { throw 'guard: the checkout is on a branch, not detached at the build' }
$changed = git status --porcelain --untracked-files=no
if ($changed) { throw "guard: tracked files changed: $changed" }
# the base: the chain's stages accept and dry_run ended with exit 0, its base accepted and searchable, handover.json stands
if (-not (Test-Path "$chain\base\handover.json")) { throw 'guard: the chain made no base folder with handover.json' }
$status = Get-Content "$chain\status.jsonl" -Encoding UTF8
foreach ($stage in @('accept', 'dry_run')) {
    $ok = $status | Where-Object { $_ -match ('"stage": "' + $stage + '"') -and $_ -match '"exit_code": 0' }
    if (-not $ok) { throw "guard: the chain did not end stage $stage with exit 0" }
}
$level = Get-Content "$chain\level.json" -Raw -Encoding UTF8 | ConvertFrom-Json
if (-not ($level.evidence.L2.accepted -and $level.evidence.L2.searchable)) { throw 'guard: the chain base is not accepted and searchable' }
$command = Get-Content "$chain\run_case_command.json" -Raw -Encoding UTF8 | ConvertFrom-Json
if (($command.cards -join ',') -ne 'basis,reviewer') { throw "guard: the chain ran with cards $($command.cards -join ','), not basis,reviewer" }
if ($command.commit -ne $chainBuild) { throw "guard: the chain's recorded commit is $($command.commit), not the base's build $chainBuild" }
# the drawing in this checkout is the one that the base's index names
$index = Get-Content "$chain\base\plain_base.json" -Raw -Encoding UTF8 | ConvertFrom-Json
$drawing = (Get-FileHash -Algorithm SHA256 -LiteralPath ($index.image.path -replace '/', '\')).Hash.ToLower()
if ($drawing -ne $index.image.sha256) { throw "guard: the drawing $($index.image.path) has SHA-256 $drawing, the base's index names $($index.image.sha256)" }
# the workbook and the reactions sheet: the chain's recorded inputs, in this checkout, each with the SHA-256 that the
# hand-over note names (A-S1's rule for the chain's files: read from the chain's own records, never chosen by hand)
$handover = Get-Content "$chain\base\handover.json" -Raw -Encoding UTF8 | ConvertFrom-Json
$workbook = 'docs\optimization\sprint\dev_cases\cs4\setting_cs4.xlsx'
$reactions = 'docs\optimization\sprint\dev_cases\cs4\reactions.json'
if ($command.inputs.workbook.path -ne "$root\$workbook") { throw "guard: the chain's recorded workbook is $($command.inputs.workbook.path)" }
if ($command.inputs.reactions.path -ne "$root\$reactions") { throw "guard: the chain's recorded reactions sheet is $($command.inputs.reactions.path)" }
$wsha = (Get-FileHash -Algorithm SHA256 -LiteralPath $workbook).Hash.ToLower()
if ($wsha -ne $handover.chain.user_sheet.workbook_sha256) { throw "guard: the workbook's SHA-256 $wsha is not the hand-over note's $($handover.chain.user_sheet.workbook_sha256)" }
if ($null -eq $handover.chain.user_sheet.reactions_sha256) { throw 'guard: the hand-over note names no reactions sheet' }
$rsha = (Get-FileHash -Algorithm SHA256 -LiteralPath $reactions).Hash.ToLower()
if ($rsha -ne $handover.chain.user_sheet.reactions_sha256) { throw "guard: the reactions sheet's SHA-256 $rsha is not the hand-over note's $($handover.chain.user_sheet.reactions_sha256)" }
git ls-files --error-unmatch -- $workbook $reactions | Out-Null
if ($LASTEXITCODE -ne 0) { throw 'guard: the workbook or the reactions sheet is not tracked at the build' }
# the run folder: new before the dry run; before the run, exactly the dry run's one invocation, A1 from the model,
# the drill given as init2 where the dry run recorded its plan, the sheet's limits from this sheet, no search yet
if ($Mode -eq 'dry' -and (Test-Path $folderPath)) { throw "guard: $folderPath exists before the dry run" }
if ($Mode -eq 'run') {
    if (-not (Test-Path "$folderPath\variables.json")) { throw 'guard: no variables.json from the dry run' }
    $manifest = Get-Content "$folderPath\run_manifest.json" -Raw -Encoding UTF8 | ConvertFrom-Json
    $invocations = @($manifest.invocations)
    if ($invocations.Count -ne 1 -or $invocations[0].ended -ne 'dry run: every check passed; no HYSYS started') { throw 'guard: run_manifest.json does not hold exactly one invocation, the dry run ended with every check passed' }
    $plan = $invocations[0].launcher.crash_drill
    if ($null -ne $plan -and $plan.given -ne $drill) { throw "guard: the dry run's drill was given as $($plan.given), not $drill" }
    $limits = $invocations[0].launcher.sheet_limits
    if ($null -eq $limits -or $limits.sha256 -ne $rsha) { throw "guard: the dry run's sheet_limits.sha256 is not the reactions sheet's $rsha" }
    $a1 = Get-Content "$folderPath\agents\a1_outcome.json" -Raw -Encoding UTF8 | ConvertFrom-Json
    if ($a1.source -ne 'llm') { throw "guard: A1's stored answer is not from the model (source $($a1.source)); start nothing more" }
    if ((Test-Path "$folderPath\search\*\evaluations.jsonl") -or (Test-Path "$folderPath\search\*\search.json")) { throw "guard: a search has already run in $folderPath" }
}
# the two protected cases, each found once under tools\*\results with its expected SHA-256
$protected = @{ 'probe11_cs4_oracle.hsc' = 'e53fc107678c3ff87753acf06b2b65ff5dd0d1a6f9244fba43337fb9245b2b60'; 'probe16_cs4_oracle.hsc' = '9d5ee289261abe28edbc5327f8cddb3e477fe4bc6bd982b27445c8744636d048' }
foreach ($name in $protected.Keys) {
    $found = @(Get-ChildItem -LiteralPath 'tools' -Directory | ForEach-Object { Join-Path $_.FullName (Join-Path 'results' $name) } | Where-Object { Test-Path -LiteralPath $_ -PathType Leaf })
    if ($found.Count -ne 1) { throw "guard: $name found $($found.Count) times under tools\*\results, not once" }
    $digest = (Get-FileHash -Algorithm SHA256 -LiteralPath $found[0]).Hash.ToLower()
    if ($digest -ne $protected[$name]) { throw "guard: $name has SHA-256 $digest, not $($protected[$name])" }
}
# no marker of any stream
if (Get-ChildItem 'logs\notes_*\HYSYS_IN_USE_*.md' -ErrorAction SilentlyContinue) { throw 'guard: a marker stands under logs\notes_*' }
$ErrorActionPreference = 'Continue'
# the environment of A-S1's line, with machine C's code folder
$env:PYTHONPATH = $root
$env:PYTHONDONTWRITEBYTECODE = '1'
$env:S2S_OPTIM_LIVE_LLM = '1'
$env:S2S_LLM_TIMEOUT = '600'
$env:S2S_FIXER_MODEL = 'gpt-6.2-astra'
$env:PYTHONIOENCODING = 'utf-8'
$one = (& .venv\Scripts\python.exe -c "from sketch2sim.optim.agents import _harness; print(_harness.configured_model())" | Select-Object -Last 1).Trim()
if ($LASTEXITCODE -ne 0 -or $one -ne 'gpt-6.2-astra') { throw "model check: $one" }
Write-Output "model check: $one"
$line = @(
    '-u', '-m', 'sketch2sim.optim.run_search',
    '--base', "$root\$chain\base",
    '--workbook', "$root\$workbook",
    '--reactions', "$root\$reactions",
    '--arm', 'engine',
    '--costing', 'screening',
    '--seed', '1',
    '--solve-budget', '220',
    '--morris-r', '4',
    '--backbone-evals', '24',
    '--optimizer', 'stopping.hv_window=1000',
    '--optimizer', 'eval_timeout_s=120',
    '--restart-limit', '12',
    '--restart-wait-step-s', '30',
    '--a4-max-calls', '30',
    '--a4-wall-cap-s', '1000',
    '--crash-drill-after', $drill,
    '--agents', 'on',
    '--live-llm',
    '--cards', 'a1',
    '--verify-front',
    '--try-of-record',
    '--fork-root', $root,
    '--marker', "$root\logs\notes_C\HYSYS_IN_USE_C-R.md",
    '--run-folder', $folderPath,
    '--deadline-min', '730'
)
if ($Mode -eq 'dry') { $line += '--dry-run' }
Write-Output ("line: python " + ($line -join ' '))
$started = (Get-Date).ToUniversalTime().ToString('HH:mm:ss')
& .venv\Scripts\python.exe @line
$code = $LASTEXITCODE
Write-Output "launcher ($Mode) exit: $code; started $started, ended $((Get-Date).ToUniversalTime().ToString('HH:mm:ss')) UTC"
