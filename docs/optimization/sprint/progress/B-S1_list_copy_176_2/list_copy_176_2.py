"""B-S1, amendment 176, 176.4, items 1, 2 and 5, for the whole case's chain run of record (it runs on
machine B, 177.5, item 10). Writes, beside the note:
(a) B-S1_<stem>_sha256.json: the list of SHA-256 values of every file of the run folder (every token
    of the audit's list in a name written <token N> by its Matcher, as list_copy_one.py);
(b) under B-S1_<stem>/, at their paths in the run folder, byte copies of (176.4, item 2):
    base/handover.json, run_case_command.json, every d0_record.json (base/ and d0/<id>/), the loop's
    loop_result.json, the step record of the part `reaction`, the basis agent's records under agents/
    (agents/basis_*.json, and agents/llm_calls.jsonl and agents/llm_answers.jsonl whole, the basis
    lines counted), and the record check's output when given;
(c) the pass-test line of the part `reaction` as a file of that line's own bytes,
    B-S1_<stem>/pass_test_reaction.jsonl, with pass_test_reaction.json beside it (the source's path in
    the run folder, its SHA-256, the line's number and the line's SHA-256), so that anyone can check
    the line against the listed log;
(d) with --r-s1-list: B-S1_<stem>/fork_compare_176_5.json, the run's fork/ folder against R-S1's list
    (its fork/ entries; 176.4, item 5: the run of record takes a folder that equals that list).
The line: the last line of spec_loop_log.jsonl with event pass_test, part reaction and passed true.
The step record: the k-th record of step `reaction` under loop/<id>/steps/ (in the order of n), where k
is the place, among the log's blocks by `step:reaction`, of the last block of the part `reaction` that
begins before the line; the tool says whether the counts agree and prints the block's seconds beside
the record's; if the counts differ it copies every record of step `reaction` and says so.
Checks printed: each copy equal to its source and to its list entry, its CRLF line ends, a key or a
line of .env (counts only); run_case_command.json reads a full commit and an empty git_status (176.4,
item 1). No .hsc and no workbook is copied. The outputs must not exist. Prints no case value.
Usage: python -I list_copy_176_2.py <run folder> <progress dir> <audit checkout>
       [--record-check FILE] [--r-s1-list FILE --r-s1-head SHA]"""

import argparse
import datetime as dt
import hashlib
import importlib.util
import json
import pathlib
import re
import shutil
import sys

ap = argparse.ArgumentParser()
ap.add_argument("run")
ap.add_argument("progress")
ap.add_argument("audit_checkout")
ap.add_argument("--record-check")
ap.add_argument("--r-s1-list")
ap.add_argument("--r-s1-head")
a = ap.parse_args()
run = pathlib.Path(a.run)
progress = pathlib.Path(a.progress)
paper = pathlib.Path(a.audit_checkout) / "tools" / "paper"
assert run.is_dir() and run.name.startswith("new_") and run.name.count("_") >= 3, run.name
stem = run.name.split("_", 2)[2]
assert re.fullmatch(r"[a-z0-9-]+(_[a-z0-9-]+)*_[0-9]{8}T[0-9]{4}Z", stem), stem
assert (a.r_s1_list is None) == (a.r_s1_head is None), "give --r-s1-list with --r-s1-head"
NL = chr(10)
CRLF = bytes([13, 10])
(script,) = [p for p in paper.glob("audit_no_*.py") if p.name.count("_") == 2]
spec = importlib.util.spec_from_file_location("the_audit", script)
audit = importlib.util.module_from_spec(spec)
sys.modules["the_audit"] = audit
spec.loader.exec_module(audit)
tokens, token_sha = audit.read_tokens(paper / audit.TOKENS_NAME)
mask = audit.Matcher(tokens).mask
KEY = re.compile(rb"sk-[A-Za-z0-9_-]{16,}|api[_-]?key[ ]*[=:]|Bearer[ ]+[A-Za-z0-9]|^[A-Z][A-Z0-9_]*=[^ ]", re.I | re.M)
out = progress / f"B-S1_{stem}_sha256.json"
dest = progress / f"B-S1_{stem}"
assert not out.exists(), out
assert not dest.exists(), dest


def sha_bytes(b):
    return hashlib.sha256(b).hexdigest()


def sha(path):
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for block in iter(lambda: handle.read(1 << 20), b""):
            digest.update(block)
    return digest.hexdigest()


# (a) the list
files, masked = {}, 0
for path in sorted(p for p in run.rglob("*") if p.is_file()):
    rel = path.relative_to(run).as_posix()
    shown = mask(rel)
    masked += shown != rel
    assert shown not in files, f"two names mask alike: {shown}"
    files[shown] = {"bytes": path.stat().st_size, "sha256": sha(path)}
rec = {
    "run_folder": "runs" + chr(92) + mask(run.name),
    "machine": "B",
    "listed_utc": dt.datetime.now(dt.UTC).strftime("%Y-%m-%dT%H:%MZ"),
    "names": (
        "every token of the audit's list in a name is written <token N>, as the audit prints "
        f"it (its token list's SHA-256 {token_sha}); {masked} names so written"
    ),
    "files": files,
}

# 176.4, item 1
cmd = json.loads((run / "run_case_command.json").read_text(encoding="utf-8"))
item1 = bool(re.fullmatch(r"[0-9a-f]{40}", str(cmd.get("commit")))) and "git_status" in cmd and cmd["git_status"] == ""
print("176.4, item 1: run_case_command.json reads commit", cmd.get("commit"), "and git_status",
      repr(cmd.get("git_status")), "->", "a full commit with an empty status" if item1 else "NOT a full commit with an empty status")

# (c) the pass-test line of the part reaction, and the block it follows
log_rel = "spec_loop_log.jsonl"
raw = (run / log_rel).read_bytes()
pieces = raw.split(b"\n")
passes, failed, blocks, ends = [], 0, [], {}
for i, piece in enumerate(pieces):
    if not piece.strip():
        continue
    r = json.loads(piece)
    ev = r.get("event")
    if ev == "pass_test" and r.get("part") == "reaction":
        if r.get("passed") is True:
            passes.append(i)
        else:
            failed += 1
    elif ev == "block_begin":
        blocks.append((i, r.get("part"), r.get("by"), r.get("label"), r.get("t")))
    elif ev == "block_end":
        ends.setdefault(r.get("label"), []).append((i, r.get("t")))
assert passes, "no passed pass-test line of the part reaction"
line_i = passes[-1]
line = pieces[line_i] + (b"\n" if line_i < len(pieces) - 1 else b"")
print("pass-test lines of the part reaction: passed", len(passes), "| not passed", failed, "| the one copied: line", line_i + 1,
      "of", log_rel)
step_blocks = [b for b in blocks if b[2] == "step:reaction"]
mine = [b for b in step_blocks if b[1] == "reaction" and b[0] < line_i]
assert mine, "no block of the part reaction before the line"
blk = mine[-1]
k = step_blocks.index(blk)
end = [e for e in ends.get(blk[3], []) if e[0] > blk[0]]
blk_s = round(end[0][1] - blk[4], 3) if end else None
(loop,) = sorted(p for p in (run / "loop").iterdir() if p.is_dir())
recs = []
for p in (loop / "steps").glob("*.json"):
    d = json.loads(p.read_text(encoding="utf-8"))
    if d.get("step") == "reaction":
        recs.append((int(d["n"]), p, d.get("seconds")))
recs.sort()
if len(recs) == len(step_blocks):
    chosen = [recs[k]]
    print("blocks by step:reaction", len(step_blocks), "= records of step reaction", len(recs), "| the part's block is number", k + 1,
          "(line", blk[0] + 1, ") ->", recs[k][1].name, "| block seconds", blk_s, "| record seconds", recs[k][2])
else:
    chosen = recs
    print("blocks by step:reaction", len(step_blocks), "!= records of step reaction", len(recs), ": EVERY record of step reaction copied")

# (b) the copies
wanted = ["base/handover.json", "run_case_command.json"]
wanted += sorted(p.relative_to(run).as_posix() for p in run.glob("base/d0_record.json"))
wanted += sorted(p.relative_to(run).as_posix() for p in run.glob("d0/*/d0_record.json"))
wanted += [(loop / "loop_result.json").relative_to(run).as_posix()]
wanted += [c[1].relative_to(run).as_posix() for c in chosen]
wanted += sorted(p.relative_to(run).as_posix() for p in run.glob("agents/basis_*.json"))
wanted += ["agents/llm_calls.jsonl", "agents/llm_answers.jsonl"]
dest.mkdir()
(dest / ".gitattributes").write_bytes(b"* -text" + bytes([10]))  # the copies keep their bytes (a basis record is CRLF)
for rel in wanted:
    src = run / rel
    assert src.is_file(), rel
    assert not rel.endswith((".hsc", ".xlsx", ".xlsm")), rel
    dst = dest / rel
    assert not dst.exists(), dst
    dst.parent.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(src, dst)
    b = dst.read_bytes()
    entry = files[mask(rel)]
    print(mask(rel), len(b), sha_bytes(b)[:16],
          "| equal to source" if b == src.read_bytes() else "| DIFFERS FROM SOURCE",
          "| equal to list entry" if sha_bytes(b) == entry["sha256"] and len(b) == entry["bytes"] else "| DIFFERS FROM LIST ENTRY",
          "| CRLF", b.count(CRLF), "| key or .env lines", len(KEY.findall(b)))
calls = [json.loads(x) for x in (run / "agents/llm_calls.jsonl").read_text(encoding="utf-8").splitlines() if x.strip()]
basis_ids = {c.get("call_id") for c in calls if c.get("agent") == "basis"}
answers = [json.loads(x) for x in (run / "agents/llm_answers.jsonl").read_text(encoding="utf-8").splitlines() if x.strip()]
print("the basis agent's lines: llm_calls.jsonl", sum(1 for c in calls if c.get("agent") == "basis"), "of", len(calls),
      "| llm_answers.jsonl", sum(1 for x in answers if x.get("call_id") in basis_ids), "of", len(answers), "(by call_id)")

(dest / "pass_test_reaction.jsonl").write_bytes(line)
ptr = {
    "order": "amendment 176, 176.4, item 2: the pass-test line of the part reaction",
    "source": log_rel,
    "source_sha256": sha_bytes(raw),
    "source_in_list": files[mask(log_rel)]["sha256"] == sha_bytes(raw),
    "line": line_i + 1,
    "line_sha256": sha_bytes(line),
    "line_bytes": len(line),
    "how": "the last line of the source with event pass_test, part reaction and passed true; this file holds its bytes with its line end",
    "step_record": [c[1].relative_to(run).as_posix() for c in chosen],
    "step_record_how": ("the k-th record of step reaction in the order of n, k the place of the part's last block before the line among the blocks by step:reaction; block seconds " + str(blk_s))
    if len(chosen) == 1 else "the counts of blocks and records differ: every record of step reaction",
}
(dest / "pass_test_reaction.json").write_text(json.dumps(ptr, indent=1) + NL, encoding="utf-8", newline=NL)
print("pass_test_reaction.jsonl", len(line), sha_bytes(line)[:16], "| the source in the list:", ptr["source_in_list"])

if a.record_check:
    rc = pathlib.Path(a.record_check)
    dst = dest / rc.name
    assert not dst.exists(), dst
    shutil.copyfile(rc, dst)
    b = dst.read_bytes()
    print("the record check's output", rc.name, len(b), sha_bytes(b)[:16], "| equal to source" if b == rc.read_bytes() else "| DIFFERS",
          "| CRLF", b.count(CRLF), "| key or .env lines", len(KEY.findall(b)))
else:
    print("the record check's output: not given (176.4, item 2 still owes it)")

# (d) the fork folder against R-S1's list
if a.r_s1_list:
    lf = pathlib.Path(a.r_s1_list)
    rs1 = json.loads(lf.read_text(encoding="utf-8"))
    rs1_fork = {k2: v for k2, v in rs1["files"].items() if k2.startswith("fork/")}
    have = {}
    for path in sorted(p for p in (run / "fork").rglob("*") if p.is_file()):
        rel = "fork/" + path.relative_to(run / "fork").as_posix()
        data = path.read_bytes()
        have[rel] = {"bytes": len(data), "sha256": sha_bytes(data)}
    names_equal = set(have) == set(rs1_fork)
    rows = {}
    for rel in sorted(set(have) | set(rs1_fork)):
        h, r = have.get(rel), rs1_fork.get(rel)
        rows[mask(rel)] = {"bytes_machine_b": h["bytes"] if h else None, "sha256_machine_b": h["sha256"] if h else None,
                           "sha256_r_s1_list": r, "equal": bool(h and r and h["sha256"] == r)}
    equal_all = names_equal and all(v["equal"] for v in rows.values())
    cmp_rec = {
        "format": "b-s1-fork-compare-176-1",
        "order": "amendment 176, 176.4, item 5: the whole case's chain run of record takes a folder that equals R-S1's list",
        "machine": "B",
        "compared_utc": dt.datetime.now(dt.UTC).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "folder_machine_b": "runs" + chr(92) + mask(run.name) + chr(92) + "fork",
        "list_r_s1": "docs/optimization/sprint/progress/" + lf.name + " at origin/sprint/r-s1-steps " + a.r_s1_head
                     + " (its fork/ entries; the list holds names and SHA-256 values, no sizes)",
        "list_r_s1_file_sha256": sha_bytes(lf.read_bytes()),
        "names": "every token of the audit's list in a name is written <token N>, as the audit prints it (its token list's SHA-256 " + token_sha + ")",
        "r_s1_entries_outside_the_fork_folder": sorted(mask(k2) for k2 in rs1["files"] if not k2.startswith("fork/")),
        "counts": {"machine_b_files": len(have), "r_s1_fork_entries": len(rs1_fork), "names_equal": names_equal,
                   "sha256_equal": sum(1 for v in rows.values() if v["equal"]), "all_equal": equal_all},
        "files": rows,
    }
    (dest / "fork_compare_176_5.json").write_text(json.dumps(cmp_rec, indent=1) + NL, encoding="utf-8", newline=NL)
    print("176.4, item 5: the run's fork/ against R-S1's list:", json.dumps(cmp_rec["counts"]))

out.write_text(json.dumps(rec, indent=1) + NL, encoding="utf-8", newline=NL)
print(out.name, "files", len(files), "sha256", sha(out), rec["names"].split("; ")[1])
