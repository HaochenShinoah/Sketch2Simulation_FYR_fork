"""B-S1, 6 Dec: tests of apply198.py in scratch alone (--copy, --folder): five cases on copies of the person's script of the
first fill, each as meant; the scratch folder printed as <scratch>.
Usage: python -I test_apply198.py <apply198.py> <the fix's copy> <the person's 3_lineA_dry.ps1> <empty scratch folder> <repo>"""
import datetime
import hashlib
import os
import shutil
import subprocess
import sys

A, FX, PERSON, ROOT, REPO = sys.argv[1:6]
if os.path.exists(ROOT) and os.listdir(ROOT):
    raise SystemExit("REFUSED: the folder is not empty")
J = os.path.join
for d in ("f1", "f3", "f4", "f5", "k5"):
    os.makedirs(J(ROOT, d))
for d in ("f1", "f3", "f4", "f5"):
    shutil.copyfile(PERSON, J(ROOT, d, "3_lineA_dry.ps1"))
b = bytearray(open(J(ROOT, "f4", "3_lineA_dry.ps1"), "rb").read())
b[100] = ord("X") if b[100] != ord("X") else ord("Y")
open(J(ROOT, "f4", "3_lineA_dry.ps1"), "wb").write(bytes(b))
open(J(ROOT, "k5", "3_lineA_dry.ps1.first_fill"), "wb").write(b"x\n")
CASES = [
    ("T1 the first fill's script and the fix's copy: written", "k1", FX, "f1", 0, "3_lineA_dry.ps1 written from"),
    ("T2 the same folder again: refused, no longer the first fill's", "k2", FX, "f1", 1, "REFUSED: the folder's 3_lineA_dry.ps1 is not the first fill's"),
    ("T3 a copy that is not the fix: refused", "k3", PERSON, "f3", 1, "REFUSED: the fixed script of the copy"),
    ("T4 one byte changed in the folder's script: refused", "k4", FX, "f4", 1, "REFUSED: the folder's 3_lineA_dry.ps1 is not the first fill's"),
    ("T5 the keep folder holds a copy: refused", "k5", FX, "f5", 1, "REFUSED: the keep folder holds a copy already"),
]
print(datetime.datetime.now(datetime.timezone.utc).strftime("tests of apply198.py at %H:%M:%S UTC, in scratch alone (--copy, --folder)"))
bad = 0
for title, k, copy, f, code, want in CASES:
    r = subprocess.run([sys.executable, "-I", A, REPO, J(ROOT, k), "--copy", copy, "--folder", J(ROOT, f)], capture_output=True)
    text = (r.stdout + r.stderr).decode("mbcs", "replace").replace(ROOT, "<scratch>").replace(os.path.dirname(FX), "<fix>").replace(os.path.dirname(PERSON), "<person>").replace(chr(13), "")
    ok = r.returncode == code and want in text
    bad += 0 if ok else 1
    print("== " + title + ": exit " + str(r.returncode) + ", " + ("as meant" if ok else "NOT AS MEANT"))
    for ln in text.strip().split(chr(10)):
        print("   " + ln)
s = {d: hashlib.sha256(open(J(ROOT, d, "3_lineA_dry.ps1"), "rb").read()).hexdigest()[:8] for d in ("f1", "f3", "f4", "f5")}
print("afterwards, the first eight hex digits of each folder's script: " + ", ".join(k + " " + v for k, v in sorted(s.items())))
print(str(len(CASES)) + " cases, " + str(bad) + " not as meant")
