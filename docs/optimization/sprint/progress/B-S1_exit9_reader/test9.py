"""B-S1: runs exit9_shape.py on each stand-in of make_mocks9.py and checks what is meant: the last lines, "step 5b, the
resume" in the timeout path alone, no secret marker in any output, the stand-ins unchanged; prints each output whole,
with the stand-in folder as <mocks>. Usage: python -I test9.py <exit9_shape.py> <mock folder>"""
import hashlib
import pathlib
import subprocess
import sys

READER, ROOT = sys.argv[1], pathlib.Path(sys.argv[2])
SECRET = "93127"
NONE = "SHAPE: none printed (194.6, item 2); never step 5b"
NOT9 = "NOT THE EXIT 9 OF THE RULING: report"
MEANT = {
    "A_crash": ["SHAPE: THE CRASH PATH"],
    "B_timeout": ["SHAPE: THE TIMEOUT PATH"],
    "C_both": ["SHAPE: BOTH SHAPES FOUND: report"],
    "D_lost_save": [NOT9, NONE],
    "E_broken": ["no invocation that is no dry run with a run_id: report", NOT9, NONE],
    "F_exit9_after_resume_old_attempt": ["the one resume is used: report", NONE],
    "G_search_crash_at_limit": [NOT9, NONE],
    "H_attempt_of_another_run_id": ["SHAPE: NEITHER SHAPE"],
    "I_first_design_crash_at_limit": ["SHAPE: NEITHER SHAPE"],
    "J_first_design_crash_beside_drill": ["SHAPE: NOT CLEAN", "1 crash rows not reopened beside the drill's"],
    "K_two_search_folders": ["2 search folders, not one: report", NONE],
    "L_tmp_and_orphan_checkpoint": ["SHAPE: NOT CLEAN", "1 files g1/*.json.tmp", "1 checkpoints with no row"],
    "M_two_exit_lines_in_start": [NOT9, NONE],
    "N_exit_3_with_F1_text": [NOT9, NONE],
    "O_no_drill_line": ["SHAPE: NOT CLEAN", "0 crash_drill lines, not one"],
}


def tree(p):
    h = hashlib.sha256()
    for f in sorted(x for x in p.rglob("*") if x.is_file()):
        h.update(str(f.relative_to(p)).encode() + f.read_bytes())
    return h.hexdigest()


before = tree(ROOT)
bad = 0
for name in sorted(MEANT):
    r = subprocess.run([sys.executable, "-I", READER, str(ROOT / "runs" / name)], capture_output=True)
    out = (r.stdout + r.stderr).decode("utf-8", "replace").replace(str(ROOT), "<mocks>").replace(chr(13), "")
    shape = [ln for ln in out.splitlines() if ln.startswith("SHAPE:")]
    want = MEANT[name]
    ok = r.returncode == 0 and len(shape) == 1 and all(w in out for w in want)
    ok = ok and (shape[0].startswith(want[0]) if want[0].startswith("SHAPE") else shape[0] == NONE)
    five_b = "step 5b, the resume" in out
    ok = ok and (five_b == (name == "B_timeout")) and SECRET not in out
    bad += 0 if ok else 1
    print("== " + name + ": exit " + str(r.returncode) + ", " + ("as meant" if ok else "NOT AS MEANT")
          + ("" if SECRET not in out else " (A SECRET VALUE PRINTED)"))
    for ln in out.rstrip().splitlines():
        print("   " + ln)
after = tree(ROOT)
print(str(len(MEANT)) + " stand-ins, " + str(bad) + " not as meant; the stand-ins " + ("unchanged" if before == after else "CHANGED"))
