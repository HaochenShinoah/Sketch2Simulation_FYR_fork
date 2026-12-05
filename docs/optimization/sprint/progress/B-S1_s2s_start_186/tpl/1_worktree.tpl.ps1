# PERSON'S SCRIPT, STEP 1 OF C:\work\s2s_start\README.txt: THE WORKTREE OF THE CLEAN COPY FOR THE WHOLE CASE'S TWO COMMANDS OF
# RECORD (amendment 186, 186.2, item 6; 186.3, item 5 (b)). Haochen starts it by hand, once the clean copy C:\work\s2s_run stands
# by the numbered steps of 186.2, item 5 (a fresh full clone detached at the tag, its own .venv, the key file at its root, the
# untracked protected case copied in, the helper's --print-only line passed). It starts no HYSYS, no pytest and no model call,
# and it reads, copies and writes no key file. Written by B-S1 on 5 Dec; its places are filled by fill_person.py with the commit
# that the amendment naming the tag gives (amendment @@AMEND@@, @@C7@@).
# Checks before: the copy is a full clone (.git a folder, not shallow), detached at the commit, which the tag names; its status
# is exactly the one untracked protected case; both protected cases lie once each under its tools\*\results at their pinned
# SHA-256; its .venv's python exists; the folder does not exist; the copy has no other worktree.
# The line: git -C <copy> worktree add -q --detach <folder> <commit>.
# Checks after: the folder's HEAD is the commit, detached, its status empty, its git common directory the copy's; the copy's
# status is unchanged; the copy's python, with the window in the folder and PYTHONPATH the folder, loads sketch2sim from the
# folder. Then the one step by hand: the copy's key file, C:\work\s2s_run\.env, into the folder (186.2, item 5 (b); amendment
# 188, 188.3, item 4; A-S1's line A for a person, part (11)).
# Usage: powershell -NoProfile -ExecutionPolicy Bypass -File C:\work\s2s_start\1_worktree.ps1 [-Copy C:\work\s2s_run] [-Folder C:\work\s2s_run_cs4] [-Tag test-freeze]
param(
    [string]$Copy = 'C:\work\s2s_run',
    [string]$Folder = 'C:\work\s2s_run_cs4',
    [string]$Tag = 'test-freeze'
)
$ErrorActionPreference = 'Stop'
$build = '@@BUILD@@'
$untracked = '?? tools/hysys_probes/results/probe16_cs4_oracle.hsc'
$pinned = [ordered]@{ 'probe11_cs4_oracle.hsc' = '@@P11@@'; 'probe16_cs4_oracle.hsc' = '@@P16@@' }
$main = 'C:\work\Sketch2Simulation_FYR_fork'
if ($build -notmatch '^[0-9a-f]{40}$') { throw 'build sha' }
Write-Output ("== step 1 (186.2, item 6): the worktree $Folder of the clean copy $Copy at $build (amendment @@AMEND@@), " + (Get-Date).ToUniversalTime().ToString('yyyy-MM-dd HH:mm:ss') + ' UTC')

# checks before
if (-not (Test-Path -LiteralPath $Copy -PathType Container)) { throw "no copy $Copy (186.2, item 5)" }
$Copy = (Resolve-Path -LiteralPath $Copy).Path.TrimEnd('\')
if ($Copy -ieq $main) { throw "$Copy is machine B's main checkout, not the clean copy (186.2, item 5)" }
if (-not (Test-Path -LiteralPath "$Copy\.git" -PathType Container)) { throw "$Copy\.git is not a folder: not a full clone (186.2, item 5)" }
$sh = @(git -C $Copy rev-parse --is-shallow-repository)
if ($LASTEXITCODE -ne 0 -or $sh.Count -ne 1 -or $sh[0] -cne 'false') { throw "$Copy is shallow, or git cannot say: $sh" }
$top = @(git -C $Copy rev-parse --show-toplevel)
if ($LASTEXITCODE -ne 0 -or $top.Count -ne 1 -or ($top[0] -replace '/', '\') -ine $Copy) { throw "$Copy is not the top folder of its clone" }
$head = @(git -C $Copy rev-parse HEAD)
if ($LASTEXITCODE -ne 0 -or $head.Count -ne 1 -or $head[0] -cne $build) { throw "the copy stands at $head, not at $build" }
git -C $Copy symbolic-ref -q HEAD | Out-Null
if ($LASTEXITCODE -eq 0) { throw 'the copy is on a branch, not detached (186.2, item 5)' }
$tc = @(git -C $Copy rev-parse -q --verify "refs/tags/$Tag^{commit}")
if ($LASTEXITCODE -ne 0 -or $tc.Count -ne 1 -or $tc[0] -cne $build) { throw "the tag $Tag names '$tc' in the copy, not $build" }
$st = @(git -C $Copy status --porcelain)
if ($LASTEXITCODE -ne 0) { throw 'git status of the copy' }
if ($st.Count -ne 1 -or $st[0] -cne $untracked) { throw ("the copy's status is not the one line '$untracked': " + ($st -join ' | ')) }
foreach ($n in $pinned.Keys) {
    $pc = @(Get-ChildItem -Path "$Copy\tools\*\results\$n" -File -ErrorAction SilentlyContinue)
    if ($pc.Count -ne 1) { throw "the protected case $n is found $($pc.Count) times under $Copy\tools\*\results, not once (186.2, item 5 (c))" }
    $ph = (Get-FileHash -Algorithm SHA256 -LiteralPath $pc[0].FullName).Hash.ToLower()
    if ($ph -cne $pinned[$n]) { throw "the protected case $($pc[0].FullName) has SHA-256 $ph, not $($pinned[$n])" }
}
$py = "$Copy\.venv\Scripts\python.exe"
if (-not (Test-Path -LiteralPath $py -PathType Leaf)) { throw "no $py (the copy's .venv; 186.2, item 5 (a))" }
if (Test-Path -LiteralPath $Folder) { throw "$Folder exists already" }
$wl = @(git -C $Copy worktree list --porcelain | Where-Object { $_ -like 'worktree *' })
if ($LASTEXITCODE -ne 0 -or $wl.Count -ne 1) { throw ('the copy has other worktrees: ' + ($wl -join ' | ')) }
Write-Output "check before: $Copy is a full clone, not shallow, detached at $build, which the tag $Tag names; its status is the one line '$untracked'; both protected cases found once under $Copy\tools\*\results at their pinned SHA-256; $py exists; no folder $Folder; no other worktree"

# the line
Write-Output ("the line: git -C $Copy worktree add -q --detach $Folder $build, at " + (Get-Date).ToUniversalTime().ToString('HH:mm:ss') + ' UTC')
git -C $Copy worktree add -q --detach $Folder $build
if ($LASTEXITCODE -ne 0) { throw "git worktree add ended with $LASTEXITCODE" }

# checks after
$Folder = (Resolve-Path -LiteralPath $Folder).Path.TrimEnd('\')
$h2 = @(git -C $Folder rev-parse HEAD)
if ($LASTEXITCODE -ne 0 -or $h2.Count -ne 1 -or $h2[0] -cne $build) { throw "the worktree stands at $h2, not at $build" }
git -C $Folder symbolic-ref -q HEAD | Out-Null
if ($LASTEXITCODE -eq 0) { throw 'the worktree is on a branch, not detached' }
$st2 = @(git -C $Folder status --porcelain)
if ($LASTEXITCODE -ne 0 -or $st2.Count -ne 0) { throw ("the worktree's status is not empty: " + ($st2 -join ' | ')) }
$common = @(git -C $Folder rev-parse --path-format=absolute --git-common-dir)
if ($LASTEXITCODE -ne 0 -or $common.Count -ne 1 -or (Split-Path -Parent ((Resolve-Path -LiteralPath $common[0]).Path)) -ine $Copy) { throw "the worktree's git common directory $common is not the copy's" }
$st3 = @(git -C $Copy status --porcelain)
if ($LASTEXITCODE -ne 0 -or $st3.Count -ne 1 -or $st3[0] -cne $untracked) { throw ("the copy's status changed: " + ($st3 -join ' | ')) }
Push-Location $Folder
try {
    $env:PYTHONPATH = $Folder; $env:PYTHONDONTWRITEBYTECODE = '1'
    $f = @(& $py -B -c "import pathlib, sketch2sim; print(pathlib.Path(sketch2sim.__file__).resolve().parent)")
    $fx = $LASTEXITCODE
} finally {
    Pop-Location
}
if ($fx -ne 0 -or $f.Count -ne 1 -or $f[0] -ine "$Folder\sketch2sim") { throw "the copy's python loads sketch2sim from '$f' (exit $fx), not from $Folder\sketch2sim" }
Write-Output "check after: $Folder at $build, detached, status empty, its git common directory the copy's; the copy's status still the one line; $py with PYTHONPATH $Folder loads sketch2sim from $($f[0])"
if (Test-Path -LiteralPath "$Folder\.env") { Write-Output "a file $Folder\.env stands (its existence only)" }
else { Write-Output "LAST STEP, BY HAND (186.2, item 5 (b); 188.3, item 4): copy $Copy\.env, the copy's key file, into $Folder\.env (sketch2sim/config.py reads the key file of the window's folder and of the loaded code's root, and the worktree is its own root, never the copy); .gitignore ignores it, so the status stays empty. Then step 2." }
