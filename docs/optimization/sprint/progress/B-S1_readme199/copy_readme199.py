"""B-S1, amendment 199, 199.5, item 1: copy README.txt of commit 3942931a (step 5's older sentence struck) into the
person's folder once no script of the folder runs. Order of the checks: the commit is on origin's branch; its README has
the SHA-256 of the note; procs198.ps1 counts 0 for each of the six scripts of the person's folder and at least 1
python.exe (this process) - BEFORE anything in the person's folder is read; no temporary file stands; the folder's README
is that of 60ec50a9. Writes by a temporary file and a replace; checks the result; prints the UTC time and the count line.
Usage: python -I copy_readme199.py <repo>
Test:  python -I copy_readme199.py <repo> --test <README in scratch> <stand-in count script in scratch>"""
import datetime
import hashlib
import os
import re
import subprocess
import sys
import tempfile

BS = chr(92)
REPO = sys.argv[1]
COMMIT = "3942931ad91bf9a9096c4b551b77cc8d6a797365"
REL = "docs/optimization/sprint/progress/B-S1_s2s_start_186/README.txt"
NEW = "61be8ae323da27744f51786c8bd496f9c57fe24fb733b23510a842bba4efbf9b"
OLD = "8c06ef0949ffcd8b91f4129df7db29ec5ca02d3bd2f47ff6b7b9dd0dd0a88647"
PERSON = BS.join(["C:", "work", "s2s_start"])
DST = PERSON + BS + "README.txt"
PROCS = os.path.join(REPO, "docs", "optimization", "sprint", "progress", "B-S1_step4_fix", "procs198.ps1")
SIX = ("1_worktree", "2_chain", "3_lineA_dry", "4_lineA_start", "5_record_check", "6_lineA_resume")

if len(sys.argv) == 5 and sys.argv[2] == "--test":
    DST = os.path.abspath(sys.argv[3])
    PROCS = os.path.abspath(sys.argv[4])
    tmpdir = os.path.normcase(os.path.abspath(tempfile.gettempdir()))
    for p in (DST, PROCS):
        n = os.path.normcase(p)
        if n.startswith(os.path.normcase(PERSON)) or not n.startswith(tmpdir):
            raise SystemExit("REFUSED: a test path must lie in the temporary folder, outside the person's folder")
elif len(sys.argv) != 2:
    raise SystemExit("REFUSED: usage")


def sha(b):
    return hashlib.sha256(b).hexdigest()


def four(h):
    return " ".join(h[i:i + 4] for i in range(0, 64, 4))


r = subprocess.run(["git", "-C", REPO, "merge-base", "--is-ancestor", COMMIT, "origin/sprint/b-s1-spec-loop"])
if r.returncode != 0:
    raise SystemExit("REFUSED: the commit is not on origin/sprint/b-s1-spec-loop")
new = subprocess.run(["git", "-C", REPO, "show", COMMIT + ":" + REL], capture_output=True, check=True).stdout
if sha(new) != NEW:
    raise SystemExit("REFUSED: the commit's README is not the note's")
pr = subprocess.run(["powershell", "-NoProfile", "-ExecutionPolicy", "Bypass", "-File", PROCS], capture_output=True)
line = pr.stdout.decode("ascii", "replace").strip()
counts = {n: re.search(re.escape(n) + r"\.ps1 (\d+)", line) for n in SIX}
py = re.search(r"python\.exe processes in all: (\d+)", line)
if pr.returncode != 0 or any(m is None for m in counts.values()) or py is None:
    raise SystemExit("REFUSED: the process count did not run: " + line)
if any(int(m.group(1)) for m in counts.values()) or int(py.group(1)) < 1:
    raise SystemExit("REFUSED: a script of the person's folder runs, or the listing found no python.exe; nothing in the "
                     "folder was read: " + line)
tmp = DST + ".new199r"
if os.path.exists(tmp):
    raise SystemExit("REFUSED: a temporary file stands")
with open(DST, "rb") as fh:
    cur = fh.read()
if sha(cur) != OLD:
    raise SystemExit("REFUSED: the folder's README is not that of 60ec50a9")
with open(tmp, "wb") as fh:
    fh.write(new)
os.replace(tmp, DST)
with open(DST, "rb") as fh:
    got = fh.read()
t = datetime.datetime.now(datetime.timezone.utc).strftime("%H:%M:%S")
if sha(got) != NEW:
    raise SystemExit("FAULT: the written README differs; restore by hand")
print(line)
print("README.txt of 3942931a copied at " + t + " UTC; SHA-256 " + four(NEW) + "; before: " + four(OLD))
