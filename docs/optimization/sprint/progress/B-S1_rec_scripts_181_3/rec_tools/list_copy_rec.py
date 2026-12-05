"""B-S1, amendment 181, 181.3, items 11 and 12 (176.4, items 1 and 2): after a run of record from the merge commit,
the list of SHA-256 values of its run folder beside the note (every token of the audit's list in a name written
<token N> by its Matcher, as list_copy_one.py did) and byte copies under the copy folder, each at its path in the
run folder, each checked equal to its list entry, read once for a key or a line of .env (counts only), its CRLF
line ends counted; the copy folder gets a .gitattributes "* -text" so that CRLF stays. No .hsc and no workbook is
copied. Kinds:
  whole  runs/new_cs4_rec_<stamp>: B-S1_whole_rec_<stamp>_sha256.json and B-S1_whole_rec_<stamp>/ with the files of
         176.4, item 2: base/handover.json, run_case_command.json, base/d0_record.json, loop/<id>/loop_result.json,
         the lines of spec_loop_log.jsonl whose event is pass_test, byte for byte in their order, as spec_loop_log.pass_test.jsonl, loop/<id>/steps/*_reaction.json (the part reaction's step
         records) and agents/basis_*.json (the basis agent's records); with them status.jsonl, level.json,
         run_case_log.jsonl, accept/<id>/acceptance.json, accept/<id>/review.json, agents/reviewer_*.json and
         use_beside_limits.json. The record check's output follows after the search.
  sec    runs/new_sec_rec<1|2>_<stamp>: B-S1_new_sec_rec<n>_<stamp>_sha256.json and B-S1_sec_rec<n>_<stamp>/ with
         run_case_command.json (176.4, item 1), base/handover.json, status.jsonl, level.json, run_case_log.jsonl,
         accept/<id>/acceptance.json and accept/<id>/review.json.
  eval   runs/new_sec_rec1_e1_<stamp>: B-S1_new_sec_rec1_e1_<stamp>_sha256.json and B-S1_sec_rec1_e1_<stamp>/ with
         agents/llm_calls.jsonl, agents/a1_outcome.json and search/<id>/evaluations.jsonl (60.3, item 7).
Usage: python -I list_copy_rec.py <kind> <run folder> <progress dir> <audit checkout> [<name for a trial>]
(the fifth argument, for a trial alone, stands for the run folder name in the pattern and in the list)"""

import datetime as dt
import hashlib
import importlib.util
import json
import pathlib
import re
import shutil
import sys

kind = sys.argv[1]
run = pathlib.Path(sys.argv[2])
progress = pathlib.Path(sys.argv[3])
paper = pathlib.Path(sys.argv[4]) / "tools" / "paper"
patterns = {
    "whole": (r"new_cs4_rec_([0-9]{8}T[0-9]{4}Z)", "B-S1_whole_rec_{s}_sha256.json", "B-S1_whole_rec_{s}"),
    "sec": (r"new_sec_rec([12])_([0-9]{8}T[0-9]{4}Z)", "B-S1_new_sec_rec{n}_{s}_sha256.json", "B-S1_sec_rec{n}_{s}"),
    "eval": (r"new_sec_rec1_e1_([0-9]{8}T[0-9]{4}Z)", "B-S1_new_sec_rec1_e1_{s}_sha256.json", "B-S1_sec_rec1_e1_{s}"),
}
pattern, list_name, copy_name = patterns[kind]
name = sys.argv[5] if len(sys.argv) > 5 else run.name
m = re.fullmatch(pattern, name)
assert m, name
n, s = (m.group(1), m.group(2)) if kind == "sec" else ("", m.group(1))
(script,) = [p for p in paper.glob("audit_no_*.py") if p.name.count("_") == 2]
spec = importlib.util.spec_from_file_location("the_audit", script)
audit = importlib.util.module_from_spec(spec)
sys.modules["the_audit"] = audit
spec.loader.exec_module(audit)
tokens, token_sha = audit.read_tokens(paper / audit.TOKENS_NAME)
mask = audit.Matcher(tokens).mask
KEY = re.compile(rb"sk-[A-Za-z0-9_-]{16,}|api[_-]?key[ ]*[=:]|Bearer[ ]+[A-Za-z0-9]|^[A-Z][A-Z0-9_]*=[^ ]", re.I | re.M)


def sha(path):
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for block in iter(lambda: handle.read(1 << 20), b""):
            digest.update(block)
    return digest.hexdigest()


files, masked = {}, 0
for path in sorted(p for p in run.rglob("*") if p.is_file()):
    rel = path.relative_to(run).as_posix()
    shown = mask(rel)
    masked += shown != rel
    assert shown not in files, f"two names mask alike: {shown}"
    files[shown] = {"bytes": path.stat().st_size, "sha256": sha(path)}
rec = {
    "run_folder": "runs" + chr(92) + mask(name),
    "machine": "B",
    "listed_utc": dt.datetime.now(dt.UTC).strftime("%Y-%m-%dT%H:%MZ"),
    "names": (
        "every token of the audit's list in a name is written <token N>, as the audit prints "
        f"it (its token list's SHA-256 {token_sha}); {masked} names so written"
    ),
    "files": files,
}
out = progress / list_name.format(n=n, s=s)
assert not out.exists(), out
out.write_text(json.dumps(rec, indent=1) + chr(10), encoding="utf-8", newline=chr(10))
print(out.name, "files", len(files), "sha256", sha(out), rec["names"].split("; ")[1])


def one(glob):
    hits = sorted(run.glob(glob))
    assert len(hits) == 1, (glob, len(hits))
    return hits[0].relative_to(run).as_posix()


def every(glob):
    return sorted(p.relative_to(run).as_posix() for p in run.glob(glob))


if kind == "whole":
    loop = one("loop/*/loop_result.json")
    wanted = ["base/handover.json", "run_case_command.json", "base/d0_record.json", loop]
    wanted += every(loop.rsplit("/", 1)[0] + "/steps/*_reaction.json") + every("agents/basis_*.json")
    wanted += ["status.jsonl", "level.json", "run_case_log.jsonl", one("accept/*/acceptance.json"),
               one("accept/*/review.json")] + every("agents/reviewer_*.json") + ["use_beside_limits.json"]
elif kind == "sec":
    wanted = ["run_case_command.json", "base/handover.json", "status.jsonl", "level.json", "run_case_log.jsonl",
              one("accept/*/acceptance.json"), one("accept/*/review.json")]
else:
    wanted = ["agents/llm_calls.jsonl", "agents/a1_outcome.json", one("search/*/evaluations.jsonl")]
dest = progress / copy_name.format(n=n, s=s)
assert not dest.exists(), dest
dest.mkdir()
(dest / ".gitattributes").write_bytes(b"* -text" + bytes([10]))
for rel in wanted:
    src = run / rel
    if not src.is_file():
        print(rel, "not there")
        continue
    assert mask(rel) == rel, ("a copied name holds a token", mask(rel))
    assert not rel.endswith((".hsc", ".xlsx")), rel
    dst = dest / rel
    assert not dst.exists(), dst
    dst.parent.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(src, dst)
    b = dst.read_bytes()
    entry = files[rel]
    print(rel, entry["bytes"], "copy equal" if sha(dst) == entry["sha256"] else "COPY DIFFERS",
          "; key or .env lines:", len(KEY.findall(b)), "; CRLF:", b.count(bytes([13, 10])))
if kind == "whole":
    raw = (run / "spec_loop_log.jsonl").read_bytes()
    keep = [line + bytes([10]) for line in raw.split(bytes([10])) if line.strip() and json.loads(line).get("event") == "pass_test"]
    part = b"".join(keep)
    assert all(line in raw for line in keep)
    out_lines = dest / "spec_loop_log.pass_test.jsonl"
    out_lines.write_bytes(part)
    print("spec_loop_log.jsonl: its", len(keep), "lines whose event is pass_test, byte for byte, in", out_lines.name, len(part), "bytes, SHA-256", sha(out_lines), "; the whole log", files["spec_loop_log.jsonl"]["bytes"], "bytes, its SHA-256 in the list")
print("copies:", sum(1 for p in dest.rglob("*") if p.is_file()) - 1, "files under", dest.name, "(and its .gitattributes)")
