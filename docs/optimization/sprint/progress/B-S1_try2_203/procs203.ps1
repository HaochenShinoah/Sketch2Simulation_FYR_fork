$all = Get-CimInstance Win32_Process
$names = @('1_worktree.ps1','2_chain.ps1','3_lineA_dry.ps1','4_lineA_start.ps1','5_record_check.ps1','6_lineA_resume.ps1','3_lineA_dry_try2.ps1','4_lineA_start_try2.ps1','6_lineA_resume_try2.ps1','5_record_check_try2.ps1')
$parts = foreach ($n in $names) { $p = 's2s_start\' + $n; $c = @($all | Where-Object { ([string]$_.CommandLine).ToLower().Contains($p.ToLower()) }).Count; "$n $c" }
$h = @($all | Where-Object { $_.Name -eq 'AspenHysys.exe' }).Count
$py = @($all | Where-Object { $_.Name -eq 'python.exe' }).Count
"scripts of the person's folder running: " + ($parts -join ', ') + "; AspenHysys.exe: $h; python.exe processes in all: $py"
