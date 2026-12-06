"""B-S1, 6 Dec: runs repro198.ps1 with the old script (the person's, first fill) and the fixed one on each stand-in, compares
with what is meant, and prints each line with the stand-in's code folder as <code>.
Usage: python -I test198.py <repro198.ps1> <old script> <fixed script> <stand-in folder>"""
import os
import subprocess
import sys

REPRO, OLD, NEW, ROOT = sys.argv[1:5]
NULL = "STOP: InvokeMethodOnNull"
RX = "PASS: --reactions <code>" + chr(92) + "rx.xlsx"
MEANT = {
    "S1_record_order_fork_inside": (NULL, RX),
    "S2_fork_first": (NULL, RX),
    "S3_fork_outside": (RX, RX),
    "S4_no_input_with_the_sha": (NULL, "STOP: thrown: reactions: no recorded input with the note's SHA-256"),
    "S5_reactions_untracked": (NULL, "STOP: thrown: reactions sheet not tracked"),
    "S6_null_and_empty_paths": (NULL, RX),
    "S7_reactions_path_relative": (NULL, RX),
    "S8_note_names_no_reactions": ("STOP: thrown: whole case: the note names no reactions sheet",) * 2,
}
bad = 0
for name in sorted(MEANT):
    base = os.path.join(ROOT, name)
    code = os.path.join(base, "code")
    for which, script, meant in (("old", OLD, MEANT[name][0]), ("fixed", NEW, MEANT[name][1])):
        logs = os.path.join(base, "logs", which)
        os.makedirs(logs)
        r = subprocess.run(["powershell", "-NoProfile", "-ExecutionPolicy", "Bypass", "-File", REPRO, "-Script", script,
                            "-Chain", os.path.join(code, "runs", "chain"), "-Code", code, "-Logs", logs], capture_output=True)
        out = r.stdout.decode("mbcs", "replace").replace(code, "<code>").replace(chr(13), "").strip().split(chr(10))
        last = out[-1] if out else ""
        ok = last == meant
        bad += 0 if ok else 1
        print(name + " / " + which + ": " + ("as meant" if ok else "NOT AS MEANT (meant: " + meant + ")"))
        for ln in out:
            print("    " + ln)
        err = r.stderr.decode("mbcs", "replace").strip()
        if err:
            print("    (stderr: " + str(len(err.splitlines())) + " lines)")
print(str(2 * len(MEANT)) + " runs, " + str(bad) + " not as meant")
