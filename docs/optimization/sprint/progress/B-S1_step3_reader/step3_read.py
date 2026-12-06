"""B-S1, amendment 186, 186.3, item 5 (c) (with 181.2, item 17, and 192.2, item 3): the reading of step 3, between the
chain of step 2 and the dry run of step 4. It reads the chain's own run folder alone (C:/work/s2s_run_<CASE>/runs/
new_<CASE>_rec_<stamp>, after Haochen has said that the chain has ended), the person's step 4 script as text (its rule
for the chain's name and its default folder) and the tag's commit in machine B's main checkout (git objects alone);
never the worktree's code, the clean copy or a key file. It writes only into a new work folder under the system's
temporary folder: the tag's sketch2sim by git archive, and two small files that import a module of it.
It checks what step 4's dry run checks of the chain (its checks 4 and 5, its check 3, and of its checks 1 and 2 what
the chain's own records show), so that a GO does not meet a refusal there:
  1. the chain has ended: an end line after the last start line, with exit 0; every stage line with exit 0; the
     last lines of accept (with reviewer_exit 0) and of dry_run with exit 0;
  2. run_case_command.json: the tag's commit, git_status empty, cards basis,reviewer, the package inside the worktree;
  3. base/acceptance.json accepted and searchable; base/handover.json's chain.code_commit the tag's commit;
  4. accept/<run id>/review.json names a card file (inputs.handbook_cards_sha256);
  5. the recorded workbook inside the worktree, tracked at the tag, its recorded SHA-256 the hand-over's; the
     reactions sheet: a recorded input inside the worktree with the hand-over's SHA-256, tracked at the tag;
  6. exactly one loop/*/loop_result.json, and beds_read.py of the person's tools on it with the tag's code: exit 0
     and the last line BEDS: NONE PAST (181.2, item 17; 137.4, item 2);
  7. the plain base check of base/ with the tag's code: exit 0 (the dry run's check 5);
  8. record_check.RECORD_DEADLINE_MIN of the tag's code: the value that the step 4 script asks (its check 3);
  9. the chain's name against the step 4 script's own rule.
It prints labels, exit codes, counts and fixed texts, and the lines of beds_read.py (no temperature, no name; 187.4,
(12)); never a value of the sheet, a hash but the commit's, a path of an input or an error's text. Last: GO or NO GO
with the checks that fail, and on GO the full line of step 4 with the chain's name (192.2, item 3).
Usage: python -I step3_read.py <chain folder> <new work folder> [--stand-in [--tag <commit>]]
--stand-in: a stand-in chain folder under the system's temporary folder, for a test; --tag then compares the records
with another commit (the stand-in's own), while the code of checks 6 to 8 stays the tag's; --tag is refused without
--stand-in."""
import glob
import hashlib
import io
import json
import os
import re
import subprocess
import sys
import tarfile
import tempfile

BS = chr(92)
TAG = "81450c5552cd148f37bfb8d2e71cdc7b955daeab"
MAIN = BS.join(["C:", "work", "Sketch2Simulation_FYR_fork"])
PERSON = BS.join(["C:", "work", "s2s_start"])
STEP4 = PERSON + BS + "3_lineA_dry.ps1"
BEDS = BS.join([PERSON, "tools", "beds_read.py"])
NAME = "new_([a-z0-9]+)_rec_([0-9]{8}T[0-9]{4}Z)"
PB = "import importlib, sys" + chr(10) + "m = importlib.import_module('sketch2sim.optim.' + 'plain_base')" + chr(10) + "sys.exit(m.main(['check', sys.argv[1]]))" + chr(10)
DL = "import importlib" + chr(10) + "r = importlib.import_module('sketch2sim.optim.' + 'record_check')" + chr(10) + "print(float(r.RECORD_DEADLINE_MIN))" + chr(10)


def fold(p):
    return os.path.normcase(os.path.abspath(p))


def under_temp(p):
    tmps = {fold(tempfile.gettempdir()), os.path.normcase(os.path.realpath(tempfile.gettempdir()))}
    if not any(fold(p).startswith(t + BS) for t in tmps):
        return False
    return any(os.path.normcase(os.path.realpath(p)).startswith(t + BS) for t in tmps)


def chain_of_record(arg):
    """(case label, stamp) when the path's text is C:/work/s2s_run_<x>/runs/new_<x>_rec_<stamp>; else None."""
    parts = os.path.abspath(arg).split(BS)
    if len(parts) != 5 or parts[0].lower() != "c:" or parts[1].lower() != "work" or parts[3].lower() != "runs":
        return None
    m1, m2 = re.fullmatch("s2s_run_([a-z0-9]+)", parts[2]), re.fullmatch(NAME, parts[4])
    return (m1.group(1), m2.group(2)) if m1 and m2 and m1.group(1) == m2.group(1) else None


def load(folder, rel):
    p = os.path.join(folder, *rel.split("/"))
    try:
        with open(p, encoding="utf-8") as f:
            return json.load(f)
    except FileNotFoundError:
        return "<missing>"
    except (OSError, ValueError):
        return "<unreadable>"


def lines(folder, rel):
    p = os.path.join(folder, *rel.split("/"))
    out = []
    try:
        with open(p, encoding="utf-8", errors="replace") as f:
            for ln in f.read().splitlines():
                try:
                    o = json.loads(ln) if ln.strip() else None
                except ValueError:
                    o = None
                if isinstance(o, dict):
                    out.append(o)
    except OSError:
        return None
    return out


def git(*a):
    return subprocess.run(["git", "-C", MAIN, *a], capture_output=True)


def lab(v):
    if isinstance(v, bool) or v is None:
        return {True: "true", False: "false", None: "null"}[v]
    if isinstance(v, int):
        return str(v)
    if isinstance(v, str) and 0 < len(v) <= 60 and all(c.isascii() and (c.isalnum() or c in "_.-") for c in v):
        return v
    return "<not shown>"


def child_env(code):
    env = {k: v for k, v in os.environ.items() if not k.upper().startswith(("PYTHON", "S2S_"))}
    env["PYTHONPATH"] = code
    env["PYTHONDONTWRITEBYTECODE"] = "1"
    return env


def main():
    args = sys.argv[1:]
    stand_in = "--stand-in" in args
    rest = [a for a in args if a != "--stand-in"]
    tag = TAG
    if "--tag" in rest:
        i = rest.index("--tag")
        if not stand_in or i + 1 >= len(rest):
            raise SystemExit("--tag is for a stand-in alone")
        tag = rest[i + 1]
        del rest[i:i + 2]
    if len(rest) != 2:
        raise SystemExit(__doc__.split("Usage: ")[1])
    chain, work = rest
    # the paths, by their text before any access
    if stand_in:
        m = re.fullmatch(NAME, os.path.basename(os.path.normpath(chain)))
        if not (under_temp(chain) and m):
            raise SystemExit("a stand-in is a folder new_<x>_rec_<stamp> under the system's temporary folder")
        case, stamp = m.group(1), m.group(2)
    else:
        found = chain_of_record(chain)
        if found is None:
            raise SystemExit("not a chain folder of record by its text (C:/work/s2s_run_<x>/runs/new_<x>_rec_<stamp>): nothing read")
        case, stamp = found
    code = BS.join(["C:", "work", "s2s_run_" + case])
    name = "new_" + case + "_rec_" + stamp
    if os.path.exists(work) or not under_temp(os.path.dirname(os.path.abspath(work)) + BS + "x"):
        raise SystemExit("the work folder exists, or does not lie under the system's temporary folder")
    full = git("rev-parse", "--verify", tag + "^{commit}").stdout.decode("ascii", "replace").strip()
    if len(full) != 40:
        raise SystemExit("the commit is not known in the main checkout")
    if not stand_in:
        for t in ("test-freeze", "test-freeze-2"):
            if git("rev-parse", "--verify", t + "^{commit}").stdout.decode("ascii", "replace").strip() != TAG:
                raise SystemExit("the tag " + t + " does not name " + TAG[:8])
    print("the chain: " + (name if not stand_in else "a stand-in, read as " + name) + "; the commit compared: " + full[:8]
          + (" (the tag's: test-freeze, test-freeze-2)" if full == TAG else " (a stand-in's own commit)")
          + "; the code of checks 6 to 8: the tag's " + TAG[:8])
    text = open(STEP4, encoding="utf-8", errors="replace").read()
    rule = re.search("Chain -notmatch '([^']+)'", text)
    default = re.search("[$]Folder = '([^']+)'", text)
    asked = re.search("[$]dl -ne '([0-9.]+)'", text)
    checks = []

    def check(ok, what, fact=""):
        checks.append((bool(ok), what))
        print(("holds: " if ok else "FAILS: ") + what + (" (" + fact + ")" if fact else ""))

    # 1. the chain has ended
    log = lines(chain, "run_case_log.jsonl")
    if log is None:
        print("run_case_log.jsonl: missing; nothing more is read")
        raise SystemExit(2)
    starts = [i for i, e in enumerate(log) if e.get("event") == "start"]
    ends = [i for i, e in enumerate(log) if e.get("event") == "end"]
    if not ends or (starts and starts[-1] > ends[-1]):
        print("THE CHAIN HAS NOT ENDED: no end line after its last start line; nothing more is read (ask Haochen)")
        raise SystemExit(2)
    x = log[ends[-1]].get("exit")
    check(x == 0, "1. the chain's end line: exit 0", "exit " + lab(x))
    rows = lines(chain, "status.jsonl") or []
    print("the stage lines: " + ", ".join(lab(r.get("stage")) + " " + lab(r.get("exit_code")) for r in rows))
    check(rows and all(r.get("exit_code") == 0 for r in rows), "1. every stage line with exit 0", str(len(rows)) + " lines")
    acc = [r for r in rows if r.get("stage") == "accept"]
    dry = [r for r in rows if r.get("stage") == "dry_run"]
    check(acc and acc[-1].get("exit_code") == 0 and "reviewer_exit" in acc[-1] and acc[-1].get("reviewer_exit") == 0,
          "1. accept's last line: exit 0 and reviewer_exit 0")
    check(dry and dry[-1].get("exit_code") == 0, "1. dry_run's last line: exit 0")
    # 2. the command record
    cmd = load(chain, "run_case_command.json")
    cmd = cmd if isinstance(cmd, dict) else {}
    check(cmd.get("commit") == full, "2. the command record's commit is " + full[:8])
    check("git_status" in cmd and cmd.get("git_status") == "", "2. the command record's git_status is empty",
          str(len([z for z in str(cmd.get("git_status") or "").splitlines() if z.strip()])) + " lines")
    check(cmd.get("cards") == ["basis", "reviewer"], "2. the cards basis,reviewer",
          ",".join(lab(c) for c in cmd.get("cards") or []) or "none")
    pkg = str(cmd.get("sketch2sim_file") or "")
    check(fold(pkg).startswith(fold(code + BS + "sketch2sim") + BS), "2. the package file lies in the worktree (the path not shown)")
    # 3. acceptance and hand-over
    a = load(chain, "base/acceptance.json")
    a = a if isinstance(a, dict) else {}
    check(a.get("accepted") is True and a.get("searchable") is True, "3. base/acceptance.json accepted and searchable",
          "accepted " + lab(a.get("accepted")) + ", searchable " + lab(a.get("searchable")))
    h = load(chain, "base/handover.json")
    hc = h.get("chain") if isinstance(h, dict) and isinstance(h.get("chain"), dict) else {}
    check(hc.get("code_commit") == full, "3. base/handover.json's chain.code_commit is " + full[:8])
    # 4. the review's card file
    rid = acc[-1].get("run_id") if acc else None
    rv = load(chain, "accept/" + str(rid) + "/review.json") if isinstance(rid, str) and re.fullmatch("[A-Za-z0-9_.-]+", rid) else "<missing>"
    ri = rv.get("inputs") if isinstance(rv, dict) and isinstance(rv.get("inputs"), dict) else {}
    check(bool(ri.get("handbook_cards_sha256")), "4. accept's review.json names a card file (inputs.handbook_cards_sha256)",
          "review.json " + ("read" if isinstance(rv, dict) else str(rv)))
    # 5. the workbook and the reactions sheet
    us = hc.get("user_sheet") if isinstance(hc.get("user_sheet"), dict) else {}
    inputs = cmd.get("inputs") if isinstance(cmd.get("inputs"), dict) else {}

    def rel_of(p):
        p = str(p or "")
        if not p:
            return None
        if os.path.isabs(p) or (len(p) > 1 and p[1] == ":"):
            return p[len(code) + 1:] if fold(p).startswith(fold(code) + BS) else None
        return p

    def tracked(rel):
        return rel is not None and git("cat-file", "-e", full + ":" + rel.replace(BS, "/")).returncode == 0

    wb = inputs.get("workbook") if isinstance(inputs.get("workbook"), dict) else {}
    wrel = rel_of(wb.get("path"))
    check(wrel is not None, "5. the recorded workbook lies inside the worktree")
    check(tracked(wrel), "5. the workbook is tracked at " + full[:8])
    check(bool(wb.get("sha256")) and wb.get("sha256") == us.get("workbook_sha256"), "5. the workbook's recorded SHA-256 is the hand-over's")
    if tracked(wrel):
        blob = git("cat-file", "blob", full + ":" + wrel.replace(BS, "/")).stdout
        print("fact: the workbook's blob at " + full[:8] + " has the recorded SHA-256: "
              + ("yes" if hashlib.sha256(blob).hexdigest() == wb.get("sha256") else "no"))
    rx_sha = us.get("reactions_sha256")
    rx = [rel_of(v.get("path")) for v in inputs.values() if isinstance(v, dict) and rx_sha and v.get("sha256") == rx_sha]
    rx = [r for r in rx if r is not None]
    check(bool(rx_sha), "5. the hand-over names a reactions sheet (the whole case)")
    check(len(rx) >= 1, "5. a recorded input inside the worktree has the hand-over's reactions SHA-256", str(len(rx)) + " found")
    check(bool(rx) and tracked(rx[0]), "5. the reactions sheet is tracked at " + full[:8])
    # the tag's code, for 6 to 8
    os.makedirs(work)
    tar = git("archive", "--format=tar", TAG, "sketch2sim").stdout
    with tarfile.open(fileobj=io.BytesIO(tar)) as t:
        try:
            t.extractall(os.path.join(work, "code"), filter="data")
        except TypeError:
            t.extractall(os.path.join(work, "code"))
    tag_code = os.path.join(work, "code")
    env = child_env(tag_code)
    # 6. one loop result, and the beds
    lr = sorted(glob.glob(os.path.join(chain, "loop", "*", "loop_result.json")))
    check(len(lr) == 1, "6. exactly one loop/*/loop_result.json", str(len(lr)) + " found")
    if len(lr) == 1:
        r = subprocess.run([sys.executable, "-B", BEDS, tag_code, lr[0]], capture_output=True, env=env, cwd=work)
        out = r.stdout.decode("utf-8", "replace").splitlines()
        for ln in out:
            print("beds: " + ln)
        check(r.returncode == 0 and bool(out) and out[-1].startswith("BEDS: NONE PAST ("),
              "6. beds_read.py with the tag's code: exit 0 and BEDS: NONE PAST", "exit " + str(r.returncode))
    # 7. the plain base check
    with open(os.path.join(work, "pb_check.py"), "w", encoding="ascii", newline="") as f:
        f.write(PB)
    r = subprocess.run([sys.executable, "-B", os.path.join(work, "pb_check.py"), os.path.join(chain, "base")],
                       capture_output=True, env=env, cwd=work)
    refused = sum(1 for z in r.stderr.decode("utf-8", "replace").splitlines() if z.startswith("refused: "))
    keys = ""
    if r.returncode == 0:
        try:
            keys = ", ".join(sorted(json.loads(r.stdout.decode("utf-8").strip().splitlines()[-1])))
        except (ValueError, IndexError):
            keys = "<no summary line>"
    check(r.returncode == 0, "7. the plain base check of base/ with the tag's code: exit 0",
          "exit " + str(r.returncode) + ("; its summary's keys: " + keys if keys else "; refused lines: " + str(refused)))
    # 8. the deadline of the tag's code
    with open(os.path.join(work, "deadline.py"), "w", encoding="ascii", newline="") as f:
        f.write(DL)
    r = subprocess.run([sys.executable, "-B", os.path.join(work, "deadline.py")], capture_output=True, env=env, cwd=work)
    dl = r.stdout.decode("ascii", "replace").strip()
    check(r.returncode == 0 and asked is not None and dl == asked.group(1),
          "8. record_check.RECORD_DEADLINE_MIN of the tag's code is the step 4 script's " + (asked.group(1) if asked else "<not found>"),
          lab(dl) if r.returncode == 0 else "exit " + str(r.returncode))
    # 9. the chain's name against the step 4 script's rule, and its default folder
    check(rule is not None and re.search(rule.group(1), name, re.IGNORECASE) is not None,
          "9. the chain's name against the step 4 script's own rule (-notmatch, which ignores case)")
    print("bytecode written into the work folder's code: " + str(sum(1 for _ in glob.glob(os.path.join(tag_code, "**", "__pycache__"), recursive=True))))
    failed = [w for ok, w in checks if not ok]
    if not failed:
        line = ("powershell -NoProfile -ExecutionPolicy Bypass -File " + STEP4 + " -Which whole -Chain " + name
                + ("" if default and fold(default.group(1)) == fold(code) else " -Folder " + code))
        print("GO (" + str(len(checks)) + " checks hold). The full line of step 4 (192.2, item 3):")
        print(line)
    else:
        print("NO GO: " + str(len(failed)) + " of " + str(len(checks)) + " checks fail: " + "; ".join(failed))
        if any(w.startswith("6. beds_read") for w in failed):
            print("the search of record waits for the advising session's ruling (181.2, item 17)")
        print("step 4 is not typed; B-S1 tells Haochen NO GO with the reason")


if __name__ == "__main__":
    main()
