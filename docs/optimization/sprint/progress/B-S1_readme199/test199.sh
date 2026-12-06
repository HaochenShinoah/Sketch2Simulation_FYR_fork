#!/bin/bash
# Tests of copy_readme199.py on scratch copies alone; the last case runs the real mode only while step 5's script runs.
S="$1"; T="$S/b208/t"; P=/c/work/Sketch2Simulation_FYR_fork/.venv/Scripts/python.exe; REPO='C:\work\Sketch2Simulation_FYR_fork'
TOOL="$S/b208/copy_readme199.py"; REL=docs/optimization/sprint/progress/B-S1_s2s_start_186/README.txt
w() { cygpath -w "$1"; }
fresh() { rm -rf "$T/$1"; mkdir -p "$T/$1"; git -C /c/work/Sketch2Simulation_FYR_fork show 60ec50a9:$REL > "$T/$1/README.txt"; }
run() { c="$1"; d="$2"; p="$3"; out=$($P -I "$TOOL" "$REPO" --test "$(w "$d")" "$(w "$p")" 2>&1); e=$?; s=$( [ -f "$d" ] && sha256sum "$d" | cut -c1-8 || echo none); echo "$c: exit $e; file $s; $(echo "$out" | tail -1 | cut -c1-150)"; }
fresh c1; run "c1 written" "$T/c1/README.txt" "$T/procs_zero.ps1"
run "c2 the same file again" "$T/c1/README.txt" "$T/procs_zero.ps1"
fresh c3; printf 'X' | dd of="$T/c3/README.txt" bs=1 seek=100 conv=notrunc 2>/dev/null; run "c3 one byte changed" "$T/c3/README.txt" "$T/procs_zero.ps1"
fresh c4; run "c4 a script runs" "$T/c4/README.txt" "$T/procs_run.ps1"
fresh c5; run "c5 no python.exe" "$T/c5/README.txt" "$T/procs_nopy.ps1"
fresh c6; run "c6 the count did not run" "$T/c6/README.txt" "$T/procs_bad.ps1"
fresh c7; : > "$T/c7/README.txt.new199r"; run "c7 a temporary file stands" "$T/c7/README.txt" "$T/procs_zero.ps1"; ls "$T/c7" | tr '\n' ' '; echo
run "c8 a test path outside the temporary folder" "/c/work/Sketch2Simulation_FYR_fork/no_such_readme.txt" "$T/procs_zero.ps1"
line=$(powershell -NoProfile -ExecutionPolicy Bypass -File 'C:\work\Sketch2Simulation_FYR_fork\docs\optimization\sprint\progress\B-S1_step4_fix\procs198.ps1')
if echo "$line" | grep -q '4_lineA_start.ps1 1,'; then out=$($P -I "$TOOL" "$REPO" 2>&1); echo "c9 the real mode while step 5 runs: exit $?; $(echo "$out" | tail -1 | cut -c1-400)"; else echo "c9 not run: step 5's script is not counted now: $line"; fi
echo "60ec50a9's README: $(git -C /c/work/Sketch2Simulation_FYR_fork show 60ec50a9:$REL | sha256sum | cut -c1-8); 3942931a's: $(git -C /c/work/Sketch2Simulation_FYR_fork show 3942931a:$REL | sha256sum | cut -c1-8)"
