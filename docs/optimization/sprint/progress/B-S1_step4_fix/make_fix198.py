"""B-S1, 6 Dec: the fix of step 4's stop at 02:05 UTC, written from the person's script of the first fill by exact
replacements (each old text found once): one header line before the line of amendment 189's change, and in check 4's
search for the reactions sheet a test for a file (-PathType Leaf) in place of a test for any path.
Usage: python -I make_fix198.py <the person's 3_lineA_dry.ps1> <out>"""
import hashlib
import sys

SRC, OUT = sys.argv[1], sys.argv[2]
FIRST = "7ca82a36b85bd453a7d616540db363fb70aa9c8d310fbb073bcef6b6a338617c"
BS, NL = chr(92), chr(10)
raw = open(SRC, "rb").read()
if hashlib.sha256(raw).hexdigest() != FIRST:
    raise SystemExit("REFUSED: the source is not the first fill's script 3")
text = raw.decode("ascii")
HEAD_OLD = "# Changed for amendment 189, 189.2 (B-S1, 5 Dec):"
HEAD_NEW = ("# Changed by B-S1 on 6 Dec after step 4 stopped at 02:05 UTC in check 4 (Windows PowerShell's InvokeMethodOnNull): the search\n"
            "# for the reactions sheet among the chain's recorded inputs hashes files alone (Test-Path -PathType Leaf); a recorded input\n"
            "# that is a folder inside the code folder (the chain's fork_from) gave Get-FileHash no file, so Sha called a method on null.\n"
            + HEAD_OLD)
LOOP_OLD = "if ((Test-Path -LiteralPath \"$code" + BS + "$rr\") -and ((Sha"
LOOP_NEW = "if ((Test-Path -LiteralPath \"$code" + BS + "$rr\" -PathType Leaf) -and ((Sha"
for old, new in ((HEAD_OLD, HEAD_NEW), (LOOP_OLD, LOOP_NEW)):
    if text.count(old) != 1:
        raise SystemExit("REFUSED: found " + str(text.count(old)) + " times: " + old[:40])
    text = text.replace(old, new)
out = text.encode("ascii")
if b"\r" in out:
    raise SystemExit("REFUSED: a CR")
open(OUT, "wb").write(out)
print("written: " + OUT + "; SHA-256 " + hashlib.sha256(out).hexdigest())
