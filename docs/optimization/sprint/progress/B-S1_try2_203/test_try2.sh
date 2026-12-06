# B-S1, 6 Dec, amendment 203: tests of make_try2.py in scratch alone (no file of the person's folder is written; the
# person's four first scripts are only copied into the work folder). Each case names what it means; the end counts the
# cases that did not end as meant.
# Usage: bash test_try2.sh <python> <this folder> <empty work folder in the temporary folder> <folder of the first scripts>
P="$1"; T="$2/make_try2.py"; W="$3"; F="$4"
N=0; BAD=0
names="3_lineA_dry.ps1 4_lineA_start.ps1 6_lineA_resume.ps1 5_record_check.ps1"
copies="3_lineA_dry_try2.ps1 4_lineA_start_try2.ps1 6_lineA_resume_try2.ps1 5_record_check_try2.ps1"
firsts() { mkdir -p "$1"; for n in $names; do cp "$F/$n" "$1/$n"; done; }
standin() { printf '%s\n' "\"scripts of the person's folder running: 1_worktree.ps1 0, 2_chain.ps1 0, 3_lineA_dry.ps1 0, 4_lineA_start.ps1 0, 5_record_check.ps1 0, 6_lineA_resume.ps1 0, 3_lineA_dry_try2.ps1 0, 4_lineA_start_try2.ps1 $2, 6_lineA_resume_try2.ps1 0, 5_record_check_try2.ps1 0; AspenHysys.exe: 0; python.exe processes in all: $3\"" > "$1"; }
case_() { # name, expected exit, command...
  local name="$1" want="$2"; shift 2; N=$((N+1))
  out=$("$@" 2>&1); got=$?
  if { [ "$want" = 0 ] && [ "$got" = 0 ]; } || { [ "$want" != 0 ] && [ "$got" != 0 ]; }; then v="as meant"; else v="NOT AS MEANT"; BAD=$((BAD+1)); fi
  echo "== $name: exit $got, $v"; echo "$out" | sed "s#$W#<work>#g; s#$(cygpath -w "$W" | sed 's#\\#\\\\#g')#<work>#g" | sed 's/^/   /'
}
mkdir -p "$W"
firsts "$W/first"
case_ "T1 make from the four first scripts into an empty folder: written" 0 "$P" -I "$T" make "$(cygpath -w "$W/first")" "$(cygpath -w "$W/out1")"
case_ "T2 make again into the same folder: refused, a copy stands" 1 "$P" -I "$T" make "$(cygpath -w "$W/first")" "$(cygpath -w "$W/out1")"
firsts "$W/first3"; printf ' ' >> "$W/first3/4_lineA_start.ps1"
case_ "T3 make from a first script with one byte more: refused, not at its pinned SHA-256" 1 "$P" -I "$T" make "$(cygpath -w "$W/first3")" "$(cygpath -w "$W/out3")"
firsts "$W/f4"
case_ "T4 apply the copies of T1 into a stand-in person's folder: written" 0 "$P" -I "$T" apply . --copy "$(cygpath -w "$W/out1")" --folder "$(cygpath -w "$W/f4")"
case_ "T5 apply again into the same folder: refused, a copy stands" 1 "$P" -I "$T" apply . --copy "$(cygpath -w "$W/out1")" --folder "$(cygpath -w "$W/f4")"
mkdir -p "$W/out6"; for c in $copies; do cp "$W/out1/$c" "$W/out6/$c"; done; printf ' ' >> "$W/out6/6_lineA_resume_try2.ps1"
firsts "$W/f6"
case_ "T6 apply copies of which one differs by one byte: refused, not byte for byte" 1 "$P" -I "$T" apply . --copy "$(cygpath -w "$W/out6")" --folder "$(cygpath -w "$W/f6")"
firsts "$W/f7"; printf 'x' > "$W/f7/4_lineA_start_try2.ps1.new203"
case_ "T7 apply where a temporary file stands: refused" 1 "$P" -I "$T" apply . --copy "$(cygpath -w "$W/out1")" --folder "$(cygpath -w "$W/f7")"
firsts "$W/f8"; standin "$W/count8.ps1" 1 2
case_ "T8 apply while the count names a running copy of step 5: refused" 1 "$P" -I "$T" apply . --copy "$(cygpath -w "$W/out1")" --folder "$(cygpath -w "$W/f8")" --procs "$(cygpath -w "$W/count8.ps1")"
standin "$W/count9.ps1" 0 0
case_ "T9 apply while the count finds no python.exe: refused" 1 "$P" -I "$T" apply . --copy "$(cygpath -w "$W/out1")" --folder "$(cygpath -w "$W/f8")" --procs "$(cygpath -w "$W/count9.ps1")"
case_ "T10 apply with a folder outside the temporary folder (one that does not exist): refused before anything" 1 "$P" -I "$T" apply . --copy "$(cygpath -w "$W/out1")" --folder 'C:\work\Sketch2Simulation_FYR_fork\no_such_folder_t10'
for c in $copies; do
  N=$((N+1)); w=$(cygpath -w "$W/out1/$c")
  e=$(powershell -NoProfile -Command "\$e = \$null; [void][System.Management.Automation.Language.Parser]::ParseFile('$w', [ref]\$null, [ref]\$e); \$e.Count" | tr -d '\r')
  if [ "$e" = 0 ]; then v="as meant"; else v="NOT AS MEANT"; BAD=$((BAD+1)); fi
  echo "== T11 $c parses in Windows PowerShell 5.1: errors $e, $v"
done
for n in $names; do
  c="${n%.ps1}_try2.ps1"; N=$((N+1))
  d=$(diff "$W/first/$n" "$W/out1/$c" | grep -c '^[<>]'); s=$(cmp -s "$W/f4/$c" "$W/out1/$c" && echo same || echo differs)
  if [ "$s" = same ]; then v="as meant"; else v="NOT AS MEANT"; BAD=$((BAD+1)); fi
  echo "== T12 $c: diff against $n, lines on either side $d; the copy written by T4 and the copy of T1: $s, $v"
done
echo "afterwards, the stand-in folders: f4 $(ls "$W/f4" | wc -l) files, f6 $(ls "$W/f6" | wc -l), f7 $(ls "$W/f7" | wc -l), f8 $(ls "$W/f8" | wc -l)"
echo "$N cases, $BAD not as meant"
