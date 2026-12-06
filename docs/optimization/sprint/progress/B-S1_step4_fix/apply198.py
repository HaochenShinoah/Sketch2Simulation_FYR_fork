"""B-S1, 6 Dec: ON THE ADVISING SESSION'S WORD ALONE: writes the fixed script of step 4 (3_lineA_dry.ps1) into the person's
folder. Checks first, and refuses on any fault: the commit is on origin/sprint/b-s1-spec-loop and its byte copy
progress/B-S1_step4_fix/3_lineA_dry.ps1 has the SHA-256 FIXED; the folder's 3_lineA_dry.ps1 is the first fill's (FIRST);
the same two exact replacements as make_fix198.py's, applied to it, give the commit's copy byte for byte; no process names
a script of the person's folder (procs198.ps1 beside this file, counts alone). Keeps the old bytes in <keep folder> (outside
the person's folder), writes by a temporary file and a replace, checks the result, prints the UTC time and the SHA-256.
Usage: python -I apply198.py <repo> <commit> <keep folder>
For a test in scratch alone: --copy <file> in place of the commit (the branch is then not checked), --folder <folder>."""
import datetime
import hashlib
import os
import subprocess
import sys

BS, NL = chr(92), chr(10)
FIRST = "7ca82a36b85bd453a7d616540db363fb70aa9c8d310fbb073bcef6b6a338617c"
FIXED = "f122634b0359473e8eaf8e5fc221a1e91dc21a74ed18bb01bd718fded30132ed"
REL = "docs/optimization/sprint/progress/B-S1_step4_fix/3_lineA_dry.ps1"
HEAD_OLD = "# Changed for amendment 189, 189.2 (B-S1, 5 Dec):"
HEAD_NEW = ("# Changed by B-S1 on 6 Dec after step 4 stopped at 02:05 UTC in check 4 (Windows PowerShell's InvokeMethodOnNull): the search\n"
            "# for the reactions sheet among the chain's recorded inputs hashes files alone (Test-Path -PathType Leaf); a recorded input\n"
            "# that is a folder inside the code folder (the chain's fork_from) gave Get-FileHash no file, so Sha called a method on null.\n"
            + HEAD_OLD)
LOOP_OLD = "if ((Test-Path -LiteralPath \"$code" + BS + "$rr\") -and ((Sha"
LOOP_NEW = "if ((Test-Path -LiteralPath \"$code" + BS + "$rr\" -PathType Leaf) -and ((Sha"


def sha(b):
    return hashlib.sha256(b).hexdigest()


def four(h):
    return " ".join(h[i:i + 4] for i in range(0, 64, 4))


args = sys.argv[1:]
opts = {}
for k in ("--copy", "--folder"):
    if k in args:
        i = args.index(k)
        opts[k] = args[i + 1]
        del args[i:i + 2]
if len(args) != (2 if "--copy" in opts else 3):
    raise SystemExit("usage: python -I apply198.py <repo> <commit> <keep folder> (or <repo> <keep folder> --copy <file>)")
repo, keep = args[0], args[-1]
folder = opts.get("--folder", "C:" + BS + "work" + BS + "s2s_start")
dst = os.path.join(folder, "3_lineA_dry.ps1")
if "--copy" in opts:
    new = open(opts["--copy"], "rb").read()
    src = "the copy " + opts["--copy"]
else:
    commit = args[1]
    if subprocess.run(["git", "-C", repo, "merge-base", "--is-ancestor", commit, "origin/sprint/b-s1-spec-loop"]).returncode != 0:
        raise SystemExit("REFUSED: " + commit + " is not on origin/sprint/b-s1-spec-loop")
    new = subprocess.run(["git", "-C", repo, "show", commit + ":" + REL], capture_output=True, check=True).stdout
    src = "commit " + commit
if sha(new) != FIXED:
    raise SystemExit("REFUSED: the fixed script of " + src + " has not the SHA-256 of the fix")
cur = open(dst, "rb").read()
if sha(cur) != FIRST:
    raise SystemExit("REFUSED: the folder's 3_lineA_dry.ps1 is not the first fill's (SHA-256 " + four(sha(cur)) + ")")
text = cur.decode("ascii")
for old, rep in ((HEAD_OLD, HEAD_NEW), (LOOP_OLD, LOOP_NEW)):
    if text.count(old) != 1:
        raise SystemExit("REFUSED: an old text is not found once")
    text = text.replace(old, rep)
if text.encode("ascii") != new:
    raise SystemExit("REFUSED: the two replacements do not give the fixed script byte for byte")
here = os.path.dirname(os.path.abspath(__file__))
pr = subprocess.run(["powershell", "-NoProfile", "-ExecutionPolicy", "Bypass", "-File", os.path.join(here, "procs198.ps1")], capture_output=True)
line = pr.stdout.decode("mbcs", "replace").strip()
head = line.split(";")[0]
counts = [p.strip().rsplit(" ", 1)[-1] for p in head.split(":", 1)[-1].split(",")]
if pr.returncode != 0 or len(counts) != 6 or any(c != "0" for c in counts):
    raise SystemExit("REFUSED: the count of processes: " + line)
os.makedirs(keep, exist_ok=True)
kp = os.path.join(keep, "3_lineA_dry.ps1.first_fill")
if os.path.exists(kp):
    raise SystemExit("REFUSED: the keep folder holds a copy already")
open(kp, "wb").write(cur)
tmp = dst + ".new198"
if os.path.exists(tmp):
    raise SystemExit("REFUSED: a temporary file stands")
open(tmp, "wb").write(new)
os.replace(tmp, dst)
got = open(dst, "rb").read()
t = datetime.datetime.now(datetime.timezone.utc).strftime("%H:%M:%S")
if sha(got) != FIXED:
    raise SystemExit("FAULT: the written script differs; the first fill's bytes are in " + kp)
print("processes: " + line)
print("3_lineA_dry.ps1 written from " + src + " at " + t + " UTC; SHA-256 " + four(FIXED) + "; before: " + four(FIRST) + "; the old bytes kept in " + kp)
