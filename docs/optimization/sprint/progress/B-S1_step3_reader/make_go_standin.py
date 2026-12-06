"""B-S1: a stand-in for the GO path of step3_read.py, made from one of B-S1's own chain folders (a chain run that
ended with exit 0, its base folder whole): its records copied into a new folder under the system's temporary folder,
named new_<label>_rec_<stamp> with the label of the step 4 script's own rule. Changed in the copy, and only outside
base/ (which the plain base check reads whole): the command record's cards (basis,reviewer) and its paths, moved from
the source's code folder to the worktree C:/work/s2s_run_<label>; the review's card file (a stand-in marker).
Usage: python -I make_go_standin.py <source chain folder> <source code folder> <new root under the temporary folder>"""
import glob
import json
import os
import re
import shutil
import sys

BS = chr(92)
STEP4 = BS.join(["C:", "work", "s2s_start", "3_lineA_dry.ps1"])


def main():
    if len(sys.argv) != 4 or os.path.exists(sys.argv[3]):
        raise SystemExit(__doc__.split("Usage: ")[1])
    src, src_code, root = sys.argv[1:4]
    rule = re.search("Chain -notmatch '([^']+)'", open(STEP4, encoding="utf-8").read()).group(1)
    label = re.search("new_([a-z0-9]+)_rec_", rule).group(1)
    name = "new_" + label + "_rec_20261206T0300Z"
    dst = os.path.join(root, name)
    code = BS.join(["C:", "work", "s2s_run_" + label])
    os.makedirs(dst)
    for f in ("run_case_command.json", "status.jsonl", "run_case_log.jsonl"):
        shutil.copyfile(os.path.join(src, f), os.path.join(dst, f))
    shutil.copytree(os.path.join(src, "base"), os.path.join(dst, "base"))
    rows = [json.loads(x) for x in open(os.path.join(src, "status.jsonl"), encoding="utf-8").read().splitlines() if x.strip()]
    rid = [r for r in rows if r.get("stage") == "accept"][-1]["run_id"]
    os.makedirs(os.path.join(dst, "accept", rid))
    rv = json.load(open(os.path.join(src, "accept", rid, "review.json"), encoding="utf-8"))
    rv.setdefault("inputs", {})["handbook_cards_sha256"] = "SECRET_CARDS_SHA"
    json.dump(rv, open(os.path.join(dst, "accept", rid, "review.json"), "w", encoding="utf-8"), indent=1)
    for lr in glob.glob(os.path.join(src, "loop", "*", "loop_result.json")):
        d = os.path.join(dst, "loop", os.path.basename(os.path.dirname(lr)))
        os.makedirs(d)
        shutil.copyfile(lr, os.path.join(d, "loop_result.json"))
    cmd = json.load(open(os.path.join(src, "run_case_command.json"), encoding="utf-8"))
    cmd["cards"] = ["basis", "reviewer"]

    def move(p):
        p = str(p or "")
        if os.path.normcase(p).startswith(os.path.normcase(src_code) + BS):
            return code + p[len(src_code):]
        return p

    for v in cmd.get("inputs", {}).values():
        if isinstance(v, dict) and "path" in v:
            v["path"] = move(v["path"])
    cmd["sketch2sim_file"] = move(cmd.get("sketch2sim_file"))
    json.dump(cmd, open(os.path.join(dst, "run_case_command.json"), "w", encoding="utf-8"), indent=1)
    print("the stand-in: " + name + " (the source's base folder whole; the command record's cards and paths and the review's card file changed)")


if __name__ == "__main__":
    main()
