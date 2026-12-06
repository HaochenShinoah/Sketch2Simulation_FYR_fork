r"""B-S1, 6 Dec, amendment 203, 203.3, item 1: the scripts of the second try of line A (the whole case's search of record).
Copies of the first try's scripts of steps 4, 5, 5b and 6 of the person's README, under names that show the second try:
  3_lineA_dry.ps1    -> 3_lineA_dry_try2.ps1     (step 4, the dry run)
  4_lineA_start.ps1  -> 4_lineA_start_try2.ps1   (step 5, the start)
  6_lineA_resume.ps1 -> 6_lineA_resume_try2.ps1  (step 5b, the resume)
  5_record_check.ps1 -> 5_record_check_try2.ps1  (step 6, the record check)
Each copy is its first script with two renames alone, each found a pinned number of times in it:
  (1) the run folder's name: _search_rec_ becomes _search_rec2_, so new_whole_search_rec_<stamp> becomes
      new_whole_search_rec2_<stamp>; the log files lie in <run folder>_logs and follow that name;
  (2) the four scripts' names become their copies' names, where a script names itself (its usage line) or the script of
      the next step (step 4 prints the line of step 5; steps 5 and 5b print the line of step 6).
For each copy it prints the count of its changed lines, their numbers, the count of each rename, that undoing the renames
gives the first script byte for byte, and the copy's SHA-256.
Usage:
  python -I make_try2.py make <folder of the first scripts> <out folder>
      reads the four first scripts, each at its pinned SHA-256, and writes the four copies into <out folder>, where none
      of them may stand yet.
  python -I make_try2.py apply <repo> <commit> [--folder <folder in the temporary folder>] [--copy <folder of copies>]
      [--procs <stand-in count script in the temporary folder>]
      writes the four copies into the person's folder C:\work\s2s_start (--folder, --copy and --procs for a test in
      scratch alone). Checks first and refuses on any fault: the commit is on origin/sprint/b-s1-spec-loop (with --copy,
      the copies of that folder stand in its place); procs203.ps1 beside this file counts 0 for each of the ten scripts
      of the person's folder and at least 1 python.exe, BEFORE anything in the person's folder is read; the folder's four
      first scripts are at their pinned SHA-256; the copies made from them equal the commit's byte copies byte for byte;
      no copy and no temporary file stands in the folder. Writes each copy by a temporary file and a replace, checks it,
      and prints the count line, each copy's line and the UTC time. The first scripts are only read."""
import datetime
import hashlib
import os
import re
import subprocess
import sys
import tempfile

BS, NL = chr(92), chr(10)
REL = "docs/optimization/sprint/progress/B-S1_try2_203"
PERSON = BS.join(["C:", "work", "s2s_start"])
FIRST = {
    "3_lineA_dry.ps1": "f122634b0359473e8eaf8e5fc221a1e91dc21a74ed18bb01bd718fded30132ed",
    "4_lineA_start.ps1": "cf38d23229693c36dcd8fb3aa1cb7fe3509479f7b0f47e2b215f0130f4ccc708",
    "6_lineA_resume.ps1": "7ee4f9d258821c45659b6ee565eafef440417471e52bd050dc4dd4ae071eb068",
    "5_record_check.ps1": "94e4967745d322e8b6a6118f862c2e173721621f9c08a206471f3fd3ca854269",
}
RUN = ("_search_rec_", "_search_rec2_")
NAMES = [(n, n[:-4] + "_try2.ps1") for n in FIRST]
# the pinned count of each rename in each first script: (the run folder's name, then the four names in FIRST's order)
COUNTS = {
    "3_lineA_dry.ps1": (4, 1, 1, 0, 0),
    "4_lineA_start.ps1": (3, 0, 1, 1, 1),
    "6_lineA_resume.ps1": (4, 0, 1, 2, 1),
    "5_record_check.ps1": (3, 0, 0, 0, 1),
}
TEN = ("1_worktree", "2_chain", "3_lineA_dry", "4_lineA_start", "5_record_check", "6_lineA_resume",
       "3_lineA_dry_try2", "4_lineA_start_try2", "6_lineA_resume_try2", "5_record_check_try2")
TMP = ".new203"


def sha(b):
    return hashlib.sha256(b).hexdigest()


def four(h):
    return " ".join(h[i:i + 4] for i in range(0, 64, 4))


def utc():
    return datetime.datetime.now(datetime.timezone.utc).strftime("%H:%M:%S")


def copy_of(name, raw):
    """The copy's name, its bytes and its line; refuses on any fault."""
    if sha(raw) != FIRST[name]:
        raise SystemExit("REFUSED: " + name + " is not at its pinned SHA-256 (" + four(sha(raw)) + ")")
    text = raw.decode("ascii")
    if chr(13) in text:
        raise SystemExit("REFUSED: " + name + " holds a CR")
    if RUN[1] in text or "_try2" in text:
        raise SystemExit("REFUSED: " + name + " holds a name of the second try already")
    pairs = [RUN] + NAMES
    got = tuple(text.count(old) for old, _ in pairs)
    if got != COUNTS[name]:
        raise SystemExit("REFUSED: " + name + ": the renames are found " + str(got) + " times, not " + str(COUNTS[name]))
    new = text
    for old, rep in pairs:
        new = new.replace(old, rep)
    back = new
    for old, rep in reversed(pairs):
        back = back.replace(rep, old)
    if back != text:
        raise SystemExit("REFUSED: " + name + ": undoing the renames does not give the first script")
    a, b = text.split(NL), new.split(NL)
    if len(a) != len(b):
        raise SystemExit("REFUSED: " + name + ": the copy has another count of lines")
    changed = [i + 1 for i, (x, y) in enumerate(zip(a, b)) if x != y]
    out = new.encode("ascii")
    copy = dict(NAMES)[name]
    used = ", ".join(old + " " + str(n) for (old, _), n in zip(pairs, got) if n)
    line = (copy + ": from " + name + " (SHA-256 " + four(FIRST[name]) + "): " + str(len(changed)) + " lines changed of "
            + str(len(a) - 1) + " (lines " + ", ".join(str(i) for i in changed) + "); renames: " + used
            + "; undoing them gives the first script byte for byte; SHA-256 of the copy " + four(sha(out)))
    return copy, out, line


def free(folder, made):
    for copy, _, _ in made:
        for p in (os.path.join(folder, copy), os.path.join(folder, copy) + TMP):
            if os.path.exists(p):
                raise SystemExit("REFUSED: " + os.path.basename(p) + " stands already in " + folder)


def write(folder, made):
    for copy, data, line in made:
        dst = os.path.join(folder, copy)
        tmp = dst + TMP
        with open(tmp, "xb") as fh:
            fh.write(data)
        os.replace(tmp, dst)
        with open(dst, "rb") as fh:
            if sha(fh.read()) != sha(data):
                raise SystemExit("FAULT: " + copy + " differs after the write")
        print(line)


def in_temp(p):
    n = os.path.normcase(os.path.abspath(p))
    t = os.path.normcase(os.path.abspath(tempfile.gettempdir()))
    return n.startswith(t) and not n.startswith(os.path.normcase(PERSON))


args = sys.argv[1:]
opts = {}
for k in ("--folder", "--copy", "--procs"):
    if k in args:
        i = args.index(k)
        opts[k] = args[i + 1]
        del args[i:i + 2]
if args[:1] == ["make"] and len(args) == 3:
    src, out = args[1], args[2]
    made = []
    for n in FIRST:
        with open(os.path.join(src, n), "rb") as fh:
            made.append(copy_of(n, fh.read()))
    os.makedirs(out, exist_ok=True)
    free(out, made)
    write(out, made)
    print("the four copies written into " + out + " at " + utc() + " UTC")
elif args[:1] == ["apply"] and len(args) == (2 if "--copy" in opts else 3):
    repo = args[1]
    folder = opts.get("--folder", PERSON)
    here = os.path.dirname(os.path.abspath(__file__))
    procs = opts.get("--procs", os.path.join(here, "procs203.ps1"))
    for k in ("--folder", "--procs"):
        if k in opts and not in_temp(opts[k]):
            raise SystemExit("REFUSED: " + k + " must lie in the temporary folder, outside the person's folder")
    if "--copy" in opts:
        committed = {}
        for _, copy in NAMES:
            with open(os.path.join(opts["--copy"], copy), "rb") as fh:
                committed[copy] = fh.read()
        src = "the copies in " + opts["--copy"]
    else:
        commit = args[2]
        r = subprocess.run(["git", "-C", repo, "merge-base", "--is-ancestor", commit, "origin/sprint/b-s1-spec-loop"])
        if r.returncode != 0:
            raise SystemExit("REFUSED: " + commit + " is not on origin/sprint/b-s1-spec-loop")
        committed = {copy: subprocess.run(["git", "-C", repo, "show", commit + ":" + REL + "/" + copy],
                                          capture_output=True, check=True).stdout for _, copy in NAMES}
        src = "commit " + commit[:8]
    pr = subprocess.run(["powershell", "-NoProfile", "-ExecutionPolicy", "Bypass", "-File", procs], capture_output=True)
    pline = pr.stdout.decode("ascii", "replace").strip()
    counts = [re.search("(?<![A-Za-z0-9_])" + re.escape(n) + r"\.ps1 (\d+)", pline) for n in TEN]
    py = re.search(r"python\.exe processes in all: (\d+)", pline)
    if pr.returncode != 0 or any(m is None for m in counts) or py is None:
        raise SystemExit("REFUSED: the count of processes did not run: " + pline)
    if any(int(m.group(1)) for m in counts) or int(py.group(1)) < 1:
        raise SystemExit("REFUSED: a script of the person's folder runs, or the listing found no python.exe: " + pline)
    made = []
    for n in FIRST:
        with open(os.path.join(folder, n), "rb") as fh:
            made.append(copy_of(n, fh.read()))
    for copy, data, _ in made:
        if committed[copy] != data:
            raise SystemExit("REFUSED: " + copy + " made from the folder's first script differs from " + src)
    free(folder, made)
    print("processes: " + pline)
    write(folder, made)
    print("the four copies written into " + folder + " from " + src + " at " + utc() + " UTC")
else:
    raise SystemExit("REFUSED: usage: make <first folder> <out folder>, or apply <repo> <commit> [options]")
