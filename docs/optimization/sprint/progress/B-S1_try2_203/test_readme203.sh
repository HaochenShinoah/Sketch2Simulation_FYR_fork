# B-S1, 6 Dec, amendment 203: tests of copy_readme203.py in scratch alone (nothing of the person's folder is written; its
# README is only copied into the work folder, after a count of processes). Each case names what it means; the end counts
# the cases that did not end as meant.
# Usage: bash test_readme203.sh <python> <this folder> <empty work folder in the temporary folder> <a README of 3942931a>
#   <the commit of the README to copy, 40 hex digits> <an older commit of this branch whose README is another>
P="$1"; D="$2"; T="$D/copy_readme203.py"; W="$3"; R="$4"; C="$5"; C0="$6"; REPO='C:\work\Sketch2Simulation_FYR_fork'
copies="3_lineA_dry_try2.ps1 4_lineA_start_try2.ps1 6_lineA_resume_try2.ps1 5_record_check_try2.ps1"
w() { cygpath -w "$1"; }
fresh() { mkdir -p "$W/$1"; cp "$R" "$W/$1/README.txt"; for c in $copies; do cp "$D/$c" "$W/$1/$c"; done; }
standin() { printf '%s\n' "\"scripts of the person's folder running: 1_worktree.ps1 0, 2_chain.ps1 0, 3_lineA_dry.ps1 $3, 4_lineA_start.ps1 0, 5_record_check.ps1 0, 6_lineA_resume.ps1 0, 3_lineA_dry_try2.ps1 0, 4_lineA_start_try2.ps1 $2, 6_lineA_resume_try2.ps1 0, 5_record_check_try2.ps1 0; AspenHysys.exe: 0; python.exe processes in all: $4\"" > "$1"; }
N=0; BAD=0
run() { # name, expected exit, README path, count script[, commit]
  N=$((N+1)); out=$("$P" -I "$T" "$REPO" "${5:-$C}" --test "$(w "$3")" "$(w "$4")" 2>&1); e=$?
  s=$( [ -f "$3" ] && sha256sum "$3" | cut -c1-8 || echo none)
  if { [ "$2" = 0 ] && [ "$e" = 0 ]; } || { [ "$2" != 0 ] && [ "$e" != 0 ]; }; then v="as meant"; else v="NOT AS MEANT"; BAD=$((BAD+1)); fi
  echo "== $1: exit $e, $v; the README afterwards $s"; echo "$out" | sed "s#$W#<work>#g; s#$(w "$W" | sed 's#\\#\\\\#g')#<work>#g" | sed 's/^/   /'
}
mkdir -p "$W"
standin "$W/zero.ps1" 0 0 2; standin "$W/start.ps1" 1 0 2; standin "$W/first.ps1" 0 1 2; standin "$W/nopy.ps1" 0 0 0
printf '%s\n' '"nothing here"' > "$W/bad.ps1"
echo "the README given: $(sha256sum "$R" | cut -c1-8)"
fresh c1; run "c1 the four copies stand, the README is that of 3942931a: written" 0 "$W/c1/README.txt" "$W/zero.ps1"
run "c2 the same folder again: refused, its README is no longer that of 3942931a" 1 "$W/c1/README.txt" "$W/zero.ps1"
fresh c3; printf 'X' | dd of="$W/c3/README.txt" bs=1 seek=100 conv=notrunc 2>/dev/null
run "c3 one byte of the README changed: refused" 1 "$W/c3/README.txt" "$W/zero.ps1"
fresh c4; run "c4 the count names a running copy of step 5: refused, nothing in the folder read" 1 "$W/c4/README.txt" "$W/start.ps1"
fresh c5; run "c5 the count names the first try's step 4 running: refused" 1 "$W/c5/README.txt" "$W/first.ps1"
fresh c6; run "c6 the count finds no python.exe: refused" 1 "$W/c6/README.txt" "$W/nopy.ps1"
fresh c7; run "c7 the count did not run: refused" 1 "$W/c7/README.txt" "$W/bad.ps1"
fresh c8; : > "$W/c8/README.txt.new203r"; run "c8 a temporary file stands: refused" 1 "$W/c8/README.txt" "$W/zero.ps1"
fresh c9; rm "$W/c9/6_lineA_resume_try2.ps1"; run "c9 the copy of step 5b does not stand: refused" 1 "$W/c9/README.txt" "$W/zero.ps1"
fresh c10; printf ' ' >> "$W/c10/4_lineA_start_try2.ps1"; run "c10 the copy of step 5 differs by one byte: refused" 1 "$W/c10/README.txt" "$W/zero.ps1"
run "c11 a test path outside the temporary folder: refused before anything" 1 "/c/work/Sketch2Simulation_FYR_fork/no_such_readme_t11.txt" "$W/zero.ps1"
fresh c12; run "c12 the commit given by 8 hex digits: refused" 1 "$W/c12/README.txt" "$W/zero.ps1" "${C:0:8}"
fresh c13; run "c13 an older commit, whose README is not the pinned one: refused" 1 "$W/c13/README.txt" "$W/zero.ps1" "$C0"
TD=$("$P" -I -c "import tempfile; print(tempfile.gettempdir())" | tr -d '[:cntrl:]')
run "c14 a test path in a sibling of the temporary folder whose name begins as its name: refused before anything" 1 "${TD}2/no_such_t14/README.txt" "$W/zero.ps1"
echo "afterwards: c8 holds $(ls "$W/c8" | wc -l) files, c9 $(ls "$W/c9" | wc -l), c10 $(ls "$W/c10" | wc -l)"
echo "$N cases, $BAD not as meant"
