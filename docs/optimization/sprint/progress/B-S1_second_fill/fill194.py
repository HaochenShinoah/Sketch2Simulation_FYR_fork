"""B-S1, amendment 194, 194.5, item 4: THE SECOND FILL, which brings the scripts of steps 6 and 5b alone. From a fill of
8d14ddc8 in B-S1's scratch, 5_record_check.ps1 and 6_lineA_resume.ps1 are copied into the person's folder over the first
fill's two, and README.txt of 8d14ddc8 with them. Scripts 1 to 4 and every other file of the folder stay. It starts no
step and no run.
Before it writes: the commit is 8d14ddc8 and stands on origin; the folder's thirteen files equal their copies at
cb4ff3ad and its six scripts the first fill's SHA-256; no process runs the script of step 6 or of step 5b. Two fills of
the commit's templates by the commit's fill_person.py, each into a new, empty folder under the work folder, with the
tag's commit and 191 (the first fill's arguments), must equal byte for byte, and each of their scripts must parse in
Windows PowerShell 5.1 with 0 errors. The three files of the folder are copied into the work folder.
After it writes: each written file equals its source; scripts 1 to 4 and the twelve other files are unchanged. It
prints the time and the SHA-256 (in groups of four) of the two new scripts, of the four that stay and of README.txt.
On a fault after its first write it puts the three files back from the copy.
Usage: python -I fill194.py <repository> <folder> <new work folder under the temporary folder> [--no-process-check]
--no-process-check is for a test on a copy of the folder in scratch alone."""
import datetime
import hashlib
import os
import pathlib
import subprocess
import sys
import tempfile

TAB, NL, BS = chr(9), chr(10), chr(92)
D = "docs/optimization/sprint/progress/B-S1_s2s_start_186"
COMMIT = "8d14ddc808a82909c9dba9a037b8ba601a0d99e2"
FIRST = "cb4ff3ad372cceba1a6a000a67e5b002ac2768fe"
TAG = "81450c5552cd148f37bfb8d2e71cdc7b955daeab"
AMEND = "191"
FILES = ["README.txt", "fill_person.py", "tools/beds_read.py", "tools/check_f62.py", "tools/least_deadline.py",
         "tools/r_s1_fork62_list.json", "tools/read_table.py", "tpl/1_worktree.tpl.ps1", "tpl/2_chain.tpl.ps1",
         "tpl/3_lineA_dry.tpl.ps1", "tpl/4_lineA_start.tpl.ps1", "tpl/5_record_check.tpl.ps1", "tpl/6_lineA_resume.tpl.ps1"]
SCRIPTS = ["1_worktree.ps1", "2_chain.ps1", "3_lineA_dry.ps1", "4_lineA_start.ps1", "5_record_check.ps1", "6_lineA_resume.ps1"]
NEW = ["5_record_check.ps1", "6_lineA_resume.ps1"]
FIRST_FILL = {
    "1_worktree.ps1": "b715 626e bf82 ce3b 0698 1f27 b321 2bd2 d6d7 80a8 6933 f438 7db8 0b38 73e7 86b5",
    "2_chain.ps1": "28a5 a105 ac38 14fa 18cd be30 ddb1 7ac7 2733 4288 b984 671f 7e7b d617 9cbb 38c6",
    "3_lineA_dry.ps1": "7ca8 2a36 b85b d453 a7d6 1654 0db3 63fb 70aa 9c8d 310f bb07 3bce f6b6 a338 617c",
    "4_lineA_start.ps1": "cf38 d232 2969 3c36 dcd8 fb3a a1cb 7fe3 5094 79f7 b0f4 7e2b 215f 0130 f4cc c708",
    "5_record_check.ps1": "7a05 7644 c1ea 2bad 78b9 a226 c9ad 25bd 1b27 74cb 13c5 31e7 2d8b 5144 6d67 d19d",
    "6_lineA_resume.ps1": "a46a db9d 1ebf eb6b d8fd f9c3 0ef1 1e76 7405 ab14 8d09 64f8 004d 6b86 adfe 7fae",
}
FIRST_FILL = {k: v.replace(" ", "") for k, v in FIRST_FILL.items()}


def sha(b):
    return hashlib.sha256(b).hexdigest()


def grouped(h):
    return " ".join(h[i:i + 4] for i in range(0, 64, 4))


def git(repo, *args):
    return subprocess.run(["git", "-C", str(repo), *args], capture_output=True, check=True).stdout


def now():
    return datetime.datetime.now(datetime.timezone.utc).strftime("%H:%M:%S UTC")


def under_temp(p):
    t = os.path.normcase(os.path.realpath(tempfile.gettempdir()))
    return os.path.normcase(os.path.realpath(p)).startswith(t + BS)


def powershell(work, name, body, args):
    ps = work / name
    ps.write_bytes((body + NL).encode("ascii"))
    return subprocess.run(["powershell", "-NoProfile", "-NonInteractive", "-ExecutionPolicy", "Bypass", "-File", str(ps)] + args,
                          capture_output=True, check=True).stdout.decode("utf-8", "replace")


def main():
    if len(sys.argv) not in (4, 5) or sys.argv[4:] not in ([], ["--no-process-check"]):
        raise SystemExit(__doc__.split("Usage: ")[1])
    repo, W, WORK = pathlib.Path(sys.argv[1]), pathlib.Path(sys.argv[2]), pathlib.Path(sys.argv[3])
    if WORK.exists() or not under_temp(WORK.parent):
        raise SystemExit("the work folder exists, or does not lie under the system's temporary folder")
    full = git(repo, "rev-parse", "--verify", COMMIT + "^{commit}").decode("ascii").strip()
    subprocess.run(["git", "-C", str(repo), "fetch", "-q", "origin"], check=True)
    if full != COMMIT or subprocess.run(["git", "-C", str(repo), "merge-base", "--is-ancestor", full, "origin/sprint/b-s1-spec-loop"]).returncode != 0:
        raise SystemExit("the commit " + COMMIT[:8] + " is not on origin/sprint/b-s1-spec-loop")
    print("start " + now() + "; the commit " + full + "; the folder " + str(W))
    # the folder as the first fill left it
    for f in FILES:
        if (W / f).read_bytes() != git(repo, "show", FIRST + ":" + D + "/" + f):
            raise SystemExit("the folder's " + f + " differs from its copy at cb4ff3ad: nothing is written")
    for s in SCRIPTS:
        if sha((W / s).read_bytes()) != FIRST_FILL[s]:
            raise SystemExit("the folder's " + s + " is not the first fill's: nothing is written")
    extra = sorted(p.name for p in W.iterdir() if p.name not in ("README.txt", "fill_person.py", "tools", "tpl") + tuple(SCRIPTS))
    print("the folder as the first fill left it: thirteen files equal to cb4ff3ad's copies, six scripts at the first fill's SHA-256; other entries: "
          + (", ".join(extra) if extra else "none"))
    WORK.mkdir(parents=True)
    # no process runs the script of step 6 or of step 5b (the scripts of steps 1 to 5 may run: 194.5, item 4)
    if "--no-process-check" in sys.argv[4:]:
        print("process check: not made (--no-process-check, a test on a copy)")
    else:
        out = powershell(WORK, "procs.ps1", "Get-CimInstance Win32_Process | ForEach-Object { [string]$_.Name + [char]9 + [string]$_.CommandLine }", [])
        runs = {s: 0 for s in SCRIPTS}
        for ln in out.splitlines():
            parts = ln.split(TAB, 1)
            if len(parts) == 2:
                for s in SCRIPTS:
                    if ("s2s_start" + BS + s).lower() in parts[1].lower():
                        runs[s] += 1
        print("process check at " + now() + ": processes whose command line names a script of the folder: "
              + ", ".join(s + " " + str(n) for s, n in runs.items()))
        if any(runs[s] for s in NEW):
            raise SystemExit("the script of step 6 or of step 5b runs: nothing is written")
    # two fills of the commit's templates, each into a new, empty folder
    for f in FILES:
        dst = WORK / "new" / f
        dst.parent.mkdir(parents=True, exist_ok=True)
        dst.write_bytes(git(repo, "show", full + ":" + D + "/" + f))
    for k in ("fill1", "fill2"):
        r = subprocess.run([sys.executable, "-I", str(WORK / "new" / "fill_person.py"), str(WORK / "new" / "tpl"), str(WORK / k), TAG, AMEND, str(repo)],
                           capture_output=True)
        if r.returncode != 0:
            raise SystemExit("the fill " + k + " failed with exit " + str(r.returncode) + ": nothing is written")
        print(k + ": " + r.stdout.decode("ascii", "replace").strip().replace(str(WORK), "<work>").replace(NL, " | "))
    differ = [s for s in SCRIPTS if (WORK / "fill1" / s).read_bytes() != (WORK / "fill2" / s).read_bytes()]
    if differ or sorted(p.name for p in (WORK / "fill1").iterdir()) != sorted(SCRIPTS):
        raise SystemExit("the two fills differ (" + ", ".join(differ) + "): nothing is written")
    print("the two fills: six scripts each, equal byte for byte")
    body = ("foreach ($f in $args) { $t = $null; $e = $null; [void][System.Management.Automation.Language.Parser]::ParseFile($f, [ref]$t, [ref]$e);"
            " [System.IO.Path]::GetFileName([System.IO.Path]::GetDirectoryName($f)) + '/' + [System.IO.Path]::GetFileName($f) + ' ' + $e.Count }")
    pr = powershell(WORK, "parse.ps1", body, [str(WORK / k / s) for k in ("fill1", "fill2") for s in SCRIPTS]).split()
    errs = {pr[i]: pr[i + 1] for i in range(0, len(pr) - 1, 2)}
    if len(errs) != 12 or any(v != "0" for v in errs.values()):
        raise SystemExit("the fills' scripts do not parse with 0 errors: " + str(errs) + ": nothing is written")
    print("each of the twelve scripts parses in Windows PowerShell 5.1 with 0 errors")
    for s in SCRIPTS:
        b = (WORK / "fill1" / s).read_bytes()
        print("fact: the fill's " + s + " is ASCII " + str(all(c < 128 for c in b)) + ", holds CR " + str(13 in b)
              + ", holds @@ " + str(b"@@" in b) + ", equals the folder's (first fill's) " + str(b == (W / s).read_bytes()))
    # a copy of the three files
    (WORK / "backup").mkdir()
    for f in ["README.txt"] + NEW:
        (WORK / "backup" / f).write_bytes((W / f).read_bytes())
    readme = (WORK / "new" / "README.txt").read_bytes()
    try:
        (W / "README.txt").write_bytes(readme)
        for s in NEW:
            (W / s).write_bytes((WORK / "fill1" / s).read_bytes())
        if (W / "README.txt").read_bytes() != readme:
            raise RuntimeError("README.txt is not the commit's")
        for s in NEW:
            if (W / s).read_bytes() != (WORK / "fill1" / s).read_bytes():
                raise RuntimeError(s + " is not the fill's")
        for s in SCRIPTS:
            if s not in NEW and sha((W / s).read_bytes()) != FIRST_FILL[s]:
                raise RuntimeError(s + " changed")
        for f in FILES[1:]:
            if (W / f).read_bytes() != git(repo, "show", FIRST + ":" + D + "/" + f):
                raise RuntimeError(f + " changed")
    except Exception as exc:
        for f in ["README.txt"] + NEW:
            (W / f).write_bytes((WORK / "backup" / f).read_bytes())
        raise SystemExit("STOPPED, the three files put back from the copy: " + type(exc).__name__ + ": " + str(exc))
    print("written at " + now() + "; SHA-256 in groups of four:")
    for s in SCRIPTS:
        src = "second fill, 8d14ddc8" if s in NEW else "first fill, cb4ff3ad, unchanged"
        print(s.ljust(20) + grouped(sha((W / s).read_bytes())) + "  (" + src + ")")
    print("README.txt".ljust(20) + grouped(sha((W / "README.txt").read_bytes())) + "  (8d14ddc8)")
    print("THE FOLDER NOW HOLDS SCRIPTS OF TWO COMMITS: steps 1, 2, 4 and 5 (1_worktree.ps1 to 4_lineA_start.ps1) of the first fill"
          " (cb4ff3ad), steps 6 and 5b (5_record_check.ps1 and 6_lineA_resume.ps1) of the second (8d14ddc8); README.txt of 8d14ddc8;"
          " fill_person.py, tools and tpl as the first fill left them (cb4ff3ad)")


if __name__ == "__main__":
    main()
