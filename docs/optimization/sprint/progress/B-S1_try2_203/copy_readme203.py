"""B-S1, 6 Dec, amendment 203, 203.3, item 3: copy README.txt of a commit of this branch (the section THE SECOND TRY OF
LINE A) into the person's folder, after make_try2.py has written the four copies of the second try there. The commit is
an argument; the README's content is pinned here by its SHA-256 (NEW). Order of the checks: the commit is on origin's
branch; its README has the SHA-256 NEW; procs203.ps1 counts 0 for each of the ten scripts of the person's folder and at
least 1 python.exe (this process) - BEFORE anything in the person's folder is read; no temporary file stands; the four
copies stand in the folder, each equal byte for byte to its copy in the commit; the folder's README is that of 3942931a
(amendment 199). Writes by a temporary file and a replace; checks the result; prints the count line and the UTC time.
Usage: python -I copy_readme203.py <repo> <commit, 40 hex digits>
Test:  python -I copy_readme203.py <repo> <commit> --test <README in scratch> <stand-in count script in scratch>"""
import datetime
import hashlib
import os
import re
import subprocess
import sys
import tempfile

BS = chr(92)
REL = "docs/optimization/sprint/progress/B-S1_s2s_start_186/README.txt"
DIR = "docs/optimization/sprint/progress/B-S1_try2_203"
NEW = "d946fa5d2eec94e189e06245888b38713742fdf50cb97d228b43196f6deba956"
OLD = "61be8ae323da27744f51786c8bd496f9c57fe24fb733b23510a842bba4efbf9b"
PERSON = BS.join(["C:", "work", "s2s_start"])
TEN = ("1_worktree", "2_chain", "3_lineA_dry", "4_lineA_start", "5_record_check", "6_lineA_resume",
       "3_lineA_dry_try2", "4_lineA_start_try2", "6_lineA_resume_try2", "5_record_check_try2")
COPIES = ("3_lineA_dry_try2.ps1", "4_lineA_start_try2.ps1", "6_lineA_resume_try2.ps1", "5_record_check_try2.ps1")
TMP = ".new203r"

if len(sys.argv) == 3:
    DST = PERSON + BS + "README.txt"
    PROCS = None
elif len(sys.argv) == 6 and sys.argv[3] == "--test":
    DST = os.path.abspath(sys.argv[4])
    PROCS = os.path.abspath(sys.argv[5])
    tmpdir = os.path.normcase(os.path.abspath(tempfile.gettempdir())) + os.sep
    for p in (DST, PROCS):
        n = os.path.normcase(p)
        if n.startswith(os.path.normcase(PERSON)) or not n.startswith(tmpdir):
            raise SystemExit("REFUSED: a test path must lie in the temporary folder, outside the person's folder")
else:
    raise SystemExit("REFUSED: usage: copy_readme203.py <repo> <commit>, or <repo> <commit> --test <README> <count script>")
REPO, COMMIT = sys.argv[1], sys.argv[2]
if not re.fullmatch("[0-9a-f]{40}", COMMIT):
    raise SystemExit("REFUSED: the commit must be given by its 40 hex digits")
if PROCS is None:
    PROCS = os.path.join(REPO, *DIR.split("/"), "procs203.ps1")
FOLDER = os.path.dirname(DST)


def sha(b):
    return hashlib.sha256(b).hexdigest()


def four(h):
    return " ".join(h[i:i + 4] for i in range(0, 64, 4))


def show(path):
    return subprocess.run(["git", "-C", REPO, "show", COMMIT + ":" + path], capture_output=True, check=True).stdout


r = subprocess.run(["git", "-C", REPO, "merge-base", "--is-ancestor", COMMIT, "origin/sprint/b-s1-spec-loop"])
if r.returncode != 0:
    raise SystemExit("REFUSED: the commit is not on origin/sprint/b-s1-spec-loop")
new = show(REL)
if sha(new) != NEW:
    raise SystemExit("REFUSED: the commit's README is not the one pinned here (" + four(sha(new)) + ")")
committed = {c: show(DIR + "/" + c) for c in COPIES}
pr = subprocess.run(["powershell", "-NoProfile", "-ExecutionPolicy", "Bypass", "-File", PROCS], capture_output=True)
line = pr.stdout.decode("ascii", "replace").strip()
counts = [re.search("(?<![A-Za-z0-9_])" + re.escape(n) + r"\.ps1 (\d+)", line) for n in TEN]
py = re.search(r"python\.exe processes in all: (\d+)", line)
if pr.returncode != 0 or any(m is None for m in counts) or py is None:
    raise SystemExit("REFUSED: the process count did not run: " + line)
if any(int(m.group(1)) for m in counts) or int(py.group(1)) < 1:
    raise SystemExit("REFUSED: a script of the person's folder runs, or the listing found no python.exe; nothing in the "
                     "folder was read: " + line)
tmp = DST + TMP
if os.path.exists(tmp):
    raise SystemExit("REFUSED: a temporary file stands")
for c in COPIES:
    p = os.path.join(FOLDER, c)
    if not os.path.isfile(p):
        raise SystemExit("REFUSED: " + c + " does not stand in the folder; make_try2.py apply comes first")
    with open(p, "rb") as fh:
        if fh.read() != committed[c]:
            raise SystemExit("REFUSED: " + c + " in the folder differs from its copy in " + COMMIT[:8])
with open(DST, "rb") as fh:
    cur = fh.read()
if sha(cur) != OLD:
    raise SystemExit("REFUSED: the folder's README is not that of 3942931a")
with open(tmp, "xb") as fh:
    fh.write(new)
os.replace(tmp, DST)
with open(DST, "rb") as fh:
    got = fh.read()
t = datetime.datetime.now(datetime.timezone.utc).strftime("%H:%M:%S")
if sha(got) != NEW:
    raise SystemExit("FAULT: the written README differs; restore by hand")
print(line)
print("the four copies of the second try stand in the folder, each equal to its copy in " + COMMIT[:8])
print("README.txt of " + COMMIT[:8] + " copied at " + t + " UTC; SHA-256 " + four(NEW) + "; before: " + four(OLD))
