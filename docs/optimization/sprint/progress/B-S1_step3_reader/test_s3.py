"""B-S1: the test of step3_read.py. The GO stand-in comes from make_go_standin.py (one of B-S1's own chain folders,
its base folder whole); each NO GO stand-in is a copy of it with one change; the refusals are judged by the paths'
text alone. Every run of the reader gets a new work folder. The output kept for the byte copy writes the case's label
as <CASE> and the scratch folder as <scratch>, and leaves out the lines of beds_read.py for each bed (a distance in K
of a real chain); the summary lines of beds_read.py stay.
Usage: python -I test_s3.py <reader> <GO builder> <source chain folder> <source code folder> <new root> <output file>"""
import glob
import hashlib
import json
import os
import re
import shutil
import subprocess
import sys

BS = chr(92)
NL = chr(10)
STEP4 = BS.join(["C:", "work", "s2s_start", "3_lineA_dry.ps1"])


def tree_hash(root):
    h = hashlib.sha256()
    for d, _, files in sorted(os.walk(root)):
        for f in sorted(files):
            p = os.path.join(d, f)
            h.update(os.path.relpath(p, root).encode() + b"=" + hashlib.sha256(open(p, "rb").read()).digest())
    return h.hexdigest()


def jload(p):
    return json.load(open(p, encoding="utf-8"))


def jdump(p, o):
    json.dump(o, open(p, "w", encoding="utf-8"), indent=1)


def rows(p):
    return [json.loads(x) for x in open(p, encoding="utf-8").read().splitlines() if x.strip()]


def wrows(p, rs):
    open(p, "w", encoding="utf-8", newline="").write("".join(json.dumps(r) + NL for r in rs))


def main():
    reader, builder, src, src_code, root, out = sys.argv[1:7]
    py = sys.executable
    label = re.search("new_([a-z0-9]+)_rec_", re.search("Chain -notmatch '([^']+)'", open(STEP4, encoding="utf-8").read()).group(1)).group(1)
    r = subprocess.run([py, "-I", builder, src, src_code, os.path.join(root, "go")], capture_output=True, text=True)
    assert r.returncode == 0, r.stderr
    log = [r.stdout.strip()]
    go = glob.glob(os.path.join(root, "go", "new_*_rec_*"))[0]
    name = os.path.basename(go)
    variants = {}

    def variant(key, change, newname=None):
        d = os.path.join(root, key, newname or name)
        shutil.copytree(go, d)
        change(d)
        variants[key] = d

    def end_exit(d):
        rs = rows(os.path.join(d, "run_case_log.jsonl"))
        [e for e in rs if e.get("event") == "end"][-1]["exit"] = 4
        wrows(os.path.join(d, "run_case_log.jsonl"), rs)

    def no_end(d):
        rs = rows(os.path.join(d, "run_case_log.jsonl"))
        rs.append({"utc": "2026-12-06T03:59:00.000000Z", "event": "start", "pid": 1, "kind": "test", "case": "SECRET_CASE", "search_only": False})
        wrows(os.path.join(d, "run_case_log.jsonl"), rs)

    def stage(d, st, key, value):
        rs = rows(os.path.join(d, "status.jsonl"))
        line = [x for x in rs if x.get("stage") == st][-1]
        if value is None:
            line.pop(key, None)
        else:
            line[key] = value
        wrows(os.path.join(d, "status.jsonl"), rs)

    def cmd(d, f):
        p = os.path.join(d, "run_case_command.json")
        c = jload(p)
        f(c)
        jdump(p, c)

    def acceptance(d):
        p = os.path.join(d, "base", "acceptance.json")
        a = jload(p)
        a["searchable"] = False
        jdump(p, a)

    def review(d):
        rid = [x for x in rows(os.path.join(d, "status.jsonl")) if x.get("stage") == "accept"][-1]["run_id"]
        p = os.path.join(d, "accept", rid, "review.json")
        v = jload(p)
        v["inputs"].pop("handbook_cards_sha256", None)
        jdump(p, v)

    def two_loops(d):
        first = glob.glob(os.path.join(d, "loop", "*"))[0]
        shutil.copytree(first, first + "_second")

    def bed_past(d):
        p = glob.glob(os.path.join(d, "loop", "*", "loop_result.json"))[0]
        o = jload(p)
        for entries in o["beds_off_band"].values():
            for e in entries:
                if e.get("search_end") == "loop_bound":
                    lim = float(e["band"]["limit_C"])
                    e["outlet_temperature_C"] = lim + 5.0 if e["band"]["bound"] == "max" else lim - 5.0
        jdump(p, o)

    variant("n01_end_exit_4", end_exit)
    variant("n02_not_ended", no_end)
    variant("n03_dry_run_exit_1", lambda d: stage(d, "dry_run", "exit_code", 1))
    variant("n04_no_reviewer_exit", lambda d: stage(d, "accept", "reviewer_exit", None))
    variant("n05_another_commit", lambda d: cmd(d, lambda c: c.update(commit="0123456789abcdef0123456789abcdef01234567")))
    variant("n06_git_status", lambda d: cmd(d, lambda c: c.update(git_status="?? SECRET_FILE.txt" + NL)))
    variant("n07_cards_basis", lambda d: cmd(d, lambda c: c.update(cards=["basis"])))
    variant("n08_not_searchable", acceptance)
    variant("n09_no_card_file", review)
    variant("n10_workbook_outside", lambda d: cmd(d, lambda c: c["inputs"]["workbook"].update(path=BS.join(["C:", "work", "SECRET_ELSEWHERE", "w.xlsx"]))))
    variant("n11_workbook_sha", lambda d: cmd(d, lambda c: c["inputs"]["workbook"].update(sha256="SECRET_SHA_W")))
    variant("n12_reactions_sha", lambda d: cmd(d, lambda c: c["inputs"]["reactions"].update(sha256="SECRET_SHA_R")))
    variant("n13_two_loops", two_loops)
    variant("n14_bed_past", bed_past)
    variant("n15_name_rule", lambda d: None, newname=name.replace("new_" + label + "_", "new_other_"))
    expect = {
        "go": ("GO (22 checks hold)", 0),
        "n01_end_exit_4": ("FAILS: 1. the chain's end line: exit 0", 0),
        "n02_not_ended": ("THE CHAIN HAS NOT ENDED", 2),
        "n03_dry_run_exit_1": ("FAILS: 1. dry_run's last line: exit 0", 0),
        "n04_no_reviewer_exit": ("FAILS: 1. accept's last line: exit 0 and reviewer_exit 0", 0),
        "n05_another_commit": ("FAILS: 2. the command record's commit", 0),
        "n06_git_status": ("FAILS: 2. the command record's git_status is empty", 0),
        "n07_cards_basis": ("FAILS: 2. the cards basis,reviewer", 0),
        "n08_not_searchable": ("FAILS: 3. base/acceptance.json accepted and searchable", 0),
        "n09_no_card_file": ("FAILS: 4. accept's review.json names a card file", 0),
        "n10_workbook_outside": ("FAILS: 5. the recorded workbook lies inside the worktree", 0),
        "n11_workbook_sha": ("FAILS: 5. the workbook's recorded SHA-256 is the hand-over's", 0),
        "n12_reactions_sha": ("FAILS: 5. a recorded input inside the worktree has the hand-over's reactions SHA-256", 0),
        "n13_two_loops": ("FAILS: 6. exactly one loop/*/loop_result.json", 0),
        "n14_bed_past": ("the search of record waits for the advising session's ruling", 0),
        "n15_name_rule": ("FAILS: 9. the chain's name against the step 4 script's own rule", 0),
    }
    folders = dict(variants, go=go)
    before = {k: tree_hash(v) for k, v in folders.items()}
    fails, n = 0, 0
    for key in sorted(expect):
        n += 1
        r = subprocess.run([py, "-I", reader, folders[key], os.path.join(root, "work_" + key), "--stand-in", "--tag", "c21c332edc00"],
                           capture_output=True, text=True)
        text = r.stdout + r.stderr
        want, code = expect[key]
        ok = want in text and r.returncode == code and "SECRET" not in text
        if key != "go" and ("GO (" in text.replace("NO GO", "")):
            ok = False
        fails += not ok
        log.append("===== " + key + ": " + ("as meant" if ok else "NOT AS MEANT") + " (exit " + str(r.returncode) + ")")
        log.append(text.rstrip(NL))
    copy = BS.join(["C:", "work", "s2s_run"])
    refusals = [
        ([copy + BS + "runs" + BS + "new_x_rec_20261206T0300Z", os.path.join(root, "work_r1")], "not a chain folder of record"),
        ([copy + "_" + label + BS + "runs" + BS + "new_other_rec_20261206T0300Z", os.path.join(root, "work_r2")], "not a chain folder of record"),
        ([BS.join(["C:", "work", "s2s_results", "new_" + label + "_rec_20261206T0300Z"]), os.path.join(root, "work_r3")], "not a chain folder of record"),
        ([copy + "_" + label + BS + "runs" + BS + "new_" + label + "_rec_2026120T0300Z", os.path.join(root, "work_r4")], "not a chain folder of record"),
        ([go, os.path.join(root, "work_r5")], "not a chain folder of record"),
        ([go, os.path.join(root, "work_r6"), "--tag", "c21c332edc00"], "--tag is for a stand-in alone"),
        ([go, os.path.join(root, "go"), "--stand-in"], "the work folder exists"),
        ([go, BS.join(["C:", "work", "b_s1_no_work_here"]), "--stand-in"], "does not lie under the system's temporary folder"),
        ([copy + "_" + label + BS + "runs" + BS + "new_" + label + "_rec_20261206T0300Z", os.path.join(root, "work_r9"), "--stand-in"],
         "a stand-in is a folder new_<x>_rec_<stamp> under the system's temporary folder"),
        ([os.path.join(root, "go"), os.path.join(root, "work_r10"), "--stand-in"],
         "a stand-in is a folder new_<x>_rec_<stamp> under the system's temporary folder"),
    ]
    log.append("===== the refusals, by the paths' text before any read of a chain folder")
    for args, want in refusals:
        r = subprocess.run([py, "-I", reader] + args, capture_output=True, text=True)
        text = (r.stdout + r.stderr).strip()
        ok = r.returncode != 0 and want in text and (want == "the work folder exists" or not os.path.exists(args[1]))
        fails += not ok
        n += 1
        log.append(("as meant" if ok else "NOT AS MEANT") + ": " + " ".join(args) + " -> exit " + str(r.returncode) + ": " + text.replace(NL, " | "))
    after = {k: tree_hash(v) for k, v in folders.items()}
    log.append("the stand-in folders unchanged by the reader: " + ("yes" if before == after else "NO"))
    fails += before != after
    log.append("cases: " + str(n) + "; not as meant: " + str(fails))
    kept = []
    for ln in NL.join(log).split(NL):
        if ln.startswith("beds: file "):
            continue
        kept.append(ln.replace(root, "<scratch>").replace("_" + label + "_", "_<CASE>_").replace("s2s_run_" + label, "s2s_run_<CASE>"))
    open(out, "w", encoding="ascii", errors="replace", newline="").write(NL.join(kept) + NL)
    print("cases: " + str(n) + "; not as meant: " + str(fails))


if __name__ == "__main__":
    main()
