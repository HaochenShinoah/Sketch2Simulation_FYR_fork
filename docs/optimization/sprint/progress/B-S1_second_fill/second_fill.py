"""B-S1, amendment 193, 193.3: THE SECOND FILL of the person's folder, made only on the word of an amendment that names the
commit, and only while no script of the folder runs (192.4; 193.3, items 2 to 4). It starts no step and no run.
Case a (the amendment stood before step 4 ended; the fill comes after step 4 and before step 5): the folder's thirteen files
from the commit, and all six scripts filled anew by the commit's fill_person.py in the folder.
Case b (step 5 runs from the first fill): the thirteen files from the commit, and the scripts of steps 6 and 5b alone
(5_record_check.ps1 and 6_lineA_resume.ps1) from a fill in the work folder; scripts 1 to 4 stay (script 4 runs the search).
Before it writes: the commit is on origin; the folder's thirteen files equal their copies at cb4ff3ad and its six scripts
the first fill's SHA-256; no person's script of the folder runs (in case b but step 5's); in case a no python process of a
launcher, chain or pytest; a copy of the folder's files in the work folder. After: each file equals its source, and the
SHA-256 of the thirteen files and of the six scripts are printed in groups of four.
Usage: python -I second_fill.py <repo> <commit> <folder> <a|b> <new work folder> [--no-process-check]
--no-process-check is for a test on a copy of the folder in scratch alone."""
import hashlib
import pathlib
import subprocess
import sys

TAB, NL, BS = chr(9), chr(10), chr(92)
D = "docs/optimization/sprint/progress/B-S1_s2s_start_186"
FIRST = "cb4ff3ad372cceba1a6a000a67e5b002ac2768fe"
TAG = "81450c5552cd148f37bfb8d2e71cdc7b955daeab"
AMEND = "191"
FILES = ["README.txt", "fill_person.py", "tools/beds_read.py", "tools/check_f62.py", "tools/least_deadline.py",
         "tools/r_s1_fork62_list.json", "tools/read_table.py", "tpl/1_worktree.tpl.ps1", "tpl/2_chain.tpl.ps1",
         "tpl/3_lineA_dry.tpl.ps1", "tpl/4_lineA_start.tpl.ps1", "tpl/5_record_check.tpl.ps1", "tpl/6_lineA_resume.tpl.ps1"]
SCRIPTS = ["1_worktree.ps1", "2_chain.ps1", "3_lineA_dry.ps1", "4_lineA_start.ps1", "5_record_check.ps1", "6_lineA_resume.ps1"]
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


def main():
    if len(sys.argv) not in (6, 7) or sys.argv[4] not in ("a", "b") or sys.argv[6:] not in ([], ["--no-process-check"]):
        raise SystemExit(__doc__.split("Usage: ")[1])
    repo, commit, folder, case, work = sys.argv[1:6]
    repo, W, WORK = pathlib.Path(repo), pathlib.Path(folder), pathlib.Path(work)
    if WORK.exists():
        raise SystemExit("the work folder exists")
    full = git(repo, "rev-parse", "--verify", commit + "^{commit}").decode("ascii").strip()
    subprocess.run(["git", "-C", str(repo), "fetch", "-q", "origin"], check=True)
    if subprocess.run(["git", "-C", str(repo), "merge-base", "--is-ancestor", full, "origin/sprint/b-s1-spec-loop"]).returncode != 0:
        raise SystemExit("the commit " + full + " is not on origin/sprint/b-s1-spec-loop")
    print("case " + case + "; the commit " + full + "; the folder " + str(W))
    # the folder as the first fill left it
    for f in FILES:
        if (W / f).read_bytes() != git(repo, "show", FIRST + ":" + D + "/" + f):
            raise SystemExit("the folder's " + f + " differs from its copy at cb4ff3ad: no second fill here")
    for s in SCRIPTS:
        if sha((W / s).read_bytes()) != FIRST_FILL[s]:
            raise SystemExit("the folder's " + s + " is not the first fill's: no second fill here")
    extra = sorted(p.name for p in W.iterdir() if p.name not in ("README.txt", "fill_person.py", "tools", "tpl") + tuple(SCRIPTS))
    print("the folder as the first fill left it: thirteen files equal to cb4ff3ad's copies, six scripts at the first fill's SHA-256; other entries: " + (", ".join(extra) if extra else "none"))
    WORK.mkdir(parents=True)
    # no script of the folder runs (in case b but step 5's); in case a no launcher, chain or pytest
    if "--no-process-check" in sys.argv[6:]:
        print("process check: not made (--no-process-check, a test on a copy)")
    else:
        ps = WORK / "procs.ps1"
        ps.write_bytes(("Get-CimInstance Win32_Process | ForEach-Object { [string]$_.ProcessId + [char]9 + [string]$_.Name + [char]9 + [string]$_.CommandLine }" + NL).encode("ascii"))
        out = subprocess.run(["powershell", "-NoProfile", "-NonInteractive", "-ExecutionPolicy", "Bypass", "-File", str(ps)], capture_output=True, check=True).stdout.decode("utf-8", "replace")
        bad = []
        for ln in out.splitlines():
            parts = ln.split(TAB, 2)
            if len(parts) != 3:
                continue
            pid, name, cmd = parts[0], parts[1].lower(), parts[2].lower()
            for s in SCRIPTS:
                if ("s2s_start" + BS + s).lower() in cmd and not (case == "b" and s == "4_lineA_start.ps1"):
                    bad.append(pid + " " + name + " (the script " + s + ")")
            if case == "a" and name == "python.exe" and any(k in cmd for k in ("pytest", "run_case", "run_search", "sketch2sim.optim")):
                bad.append(pid + " " + name + " (a launcher, chain or pytest process)")
        if bad:
            raise SystemExit("a process stands; nothing is written: " + "; ".join(bad))
        print("process check: no person's script of the folder runs" + (" but step 5's" if case == "b" else "") + (", and no launcher, chain or pytest process" if case == "a" else ""))
    # the commit's files, and a fill from them in the work folder
    new = {}
    for f in FILES:
        new[f] = git(repo, "show", full + ":" + D + "/" + f)
        dst = WORK / "new" / f
        dst.parent.mkdir(parents=True, exist_ok=True)
        dst.write_bytes(new[f])
    changed = [f for f in FILES if new[f] != (W / f).read_bytes()]
    print("of the thirteen files the commit changes: " + ", ".join(changed))
    r = subprocess.run([sys.executable, "-I", str(WORK / "new" / "fill_person.py"), str(WORK / "new" / "tpl"), str(WORK / "fill"), TAG, AMEND, str(repo)], capture_output=True)
    if r.returncode != 0:
        raise SystemExit("the fill in the work folder failed: " + r.stdout.decode("ascii", "replace")[-300:] + r.stderr.decode("ascii", "replace")[-300:])
    pp = WORK / "parse.ps1"
    pp.write_bytes(("foreach ($f in $args) { $t = $null; $e = $null; [void][System.Management.Automation.Language.Parser]::ParseFile($f, [ref]$t, [ref]$e); [System.IO.Path]::GetFileName($f) + ' ' + $e.Count }" + NL).encode("ascii"))
    pr = subprocess.run(["powershell", "-NoProfile", "-NonInteractive", "-ExecutionPolicy", "Bypass", "-File", str(pp)] + [str(WORK / "fill" / s) for s in SCRIPTS], capture_output=True, check=True).stdout.decode("ascii", "replace").split()
    errs = {pr[i]: pr[i + 1] for i in range(0, len(pr) - 1, 2)}
    if sorted(errs) != sorted(SCRIPTS) or any(v != "0" for v in errs.values()):
        raise SystemExit("the work folder's scripts do not parse with 0 errors: " + str(errs))
    print("the fill in the work folder: six scripts, each parses with 0 errors")
    # a copy of the folder's files
    for f in FILES + SCRIPTS:
        dst = WORK / "backup" / f
        dst.parent.mkdir(parents=True, exist_ok=True)
        dst.write_bytes((W / f).read_bytes())
    print("the folder's thirteen files and six scripts copied to " + str(WORK / "backup"))
    # write
    try:
        for f in FILES:
            (W / f).write_bytes(new[f])
        if case == "a":
            for s in SCRIPTS:
                (W / s).unlink()
            r = subprocess.run([sys.executable, "-I", str(W / "fill_person.py"), str(W / "tpl"), str(W), TAG, AMEND, str(repo)], capture_output=True)
            if r.returncode != 0:
                raise RuntimeError("fill_person.py in the folder ended with " + str(r.returncode))
            print(r.stdout.decode("ascii", "replace").strip())
        else:
            for s in ("5_record_check.ps1", "6_lineA_resume.ps1"):
                (W / s).write_bytes((WORK / "fill" / s).read_bytes())
        for f in FILES:
            if (W / f).read_bytes() != new[f]:
                raise RuntimeError(f + " is not the commit's")
        renew = SCRIPTS if case == "a" else ["5_record_check.ps1", "6_lineA_resume.ps1"]
        for s in SCRIPTS:
            got = (W / s).read_bytes()
            want = (WORK / "fill" / s).read_bytes() if s in renew else (WORK / "backup" / s).read_bytes()
            if got != want:
                raise RuntimeError(s + " is not as meant")
    except Exception as exc:
        for f in FILES + SCRIPTS:
            (W / f).write_bytes((WORK / "backup" / f).read_bytes())
        raise SystemExit("STOPPED, the folder put back from the copy: " + type(exc).__name__ + ": " + str(exc))
    print("written; SHA-256 in groups of four, so that no chance run of digits reads as a name of P-S1's list:")
    for f in FILES:
        print(f.ljust(29) + grouped(sha((W / f).read_bytes())))
    for s in SCRIPTS:
        tag = "second fill" if (case == "a" or s in ("5_record_check.ps1", "6_lineA_resume.ps1")) else "first fill, unchanged"
        print(s.ljust(29) + grouped(sha((W / s).read_bytes())) + "  (" + tag + ")")


if __name__ == "__main__":
    main()
