"""B-S1, amendment 185, 185.4, item 3: the list of SHA-256 values of a model proof's run folder beside
the note (every token of the audit's list in a name written <token N> by its Matcher, as
list_copy_rec.py does) and byte copies of the files that the report rests on, each at its path in
the run folder, each checked equal to its list entry, read once for a key or a line of .env (counts
only); the copy folder gets a .gitattributes "* -text". No .hsc, no workbook and no code of the
fork is copied. Also copied: the start script's three files from runs/<run>_logs (the table's
reading, the line, the start's times) under _logs/, and the comparison's detail file.
Usage: python -I proof_copy.py <run folder> <progress dir> <audit checkout> <comparison json>
Run folder runs/new_<CASE>_proof<n>_<stamp>: B-S1_model_proof<n>_<stamp>_sha256.json and
B-S1_model_proof<n>_<stamp>/."""

import datetime as dt
import hashlib
import importlib.util
import json
import pathlib
import re
import shutil
import sys

run = pathlib.Path(sys.argv[1])
progress = pathlib.Path(sys.argv[2])
paper = pathlib.Path(sys.argv[3]) / "tools" / "paper"
comparison = pathlib.Path(sys.argv[4])
m = re.fullmatch(r"new_cs4_proof([2-9]?)_([0-9]{8}T[0-9]{4}Z)", run.name)
assert m, run.name
n, s = m.group(1), m.group(2)
logs_dir = run.parent / (run.name + "_logs")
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
for path in sorted(p for p in logs_dir.iterdir() if p.is_file()):
    rel = "_logs/" + path.name
    files[rel] = {"bytes": path.stat().st_size, "sha256": sha(path)}
rec = {
    "run_folder": "runs" + chr(92) + mask(run.name),
    "logs_folder": "runs" + chr(92) + mask(logs_dir.name) + " (its files under _logs/)",
    "machine": "B",
    "listed_utc": dt.datetime.now(dt.UTC).strftime("%Y-%m-%dT%H:%MZ"),
    "names": (
        "every token of the audit's list in a name is written <token N>, as the audit prints "
        f"it (its token list's SHA-256 {token_sha}); {masked} names so written"
    ),
    "files": files,
}
out = progress / f"B-S1_model_proof{n}_{s}_sha256.json"
assert not out.exists(), out
out.write_text(json.dumps(rec, indent=1) + chr(10), encoding="utf-8", newline=chr(10))
print(out.name, "files", len(files), "sha256", sha(out), rec["names"].split("; ")[1])

wanted = ["run_case_command.json", "status.jsonl", "run_case_log.jsonl", "fork/fork_input.json",
          "fork/logs/llm_calls.jsonl", "fork/logs/step0_run_config.json", "fork/logs/step7_unit_view.json",
          "fork/logs/step9_topology.json", "fork/logs/step9_executor_summary.txt"]
wanted += sorted(p.relative_to(run).as_posix() for p in (run / "fork" / "logs").glob("executor_run_*.log"))
dest = progress / f"B-S1_model_proof{n}_{s}"
assert not dest.exists(), dest
dest.mkdir()
(dest / ".gitattributes").write_bytes(b"* -text" + bytes([10]))
pairs = [(run / rel, rel) for rel in wanted] + [(logs_dir / name, "_logs/" + name) for name in ("model_table.txt", "line.json", "start.txt")]
for src, rel in pairs:
    if not src.is_file():
        print(rel, "not there")
        continue
    assert mask(rel) == rel, ("a copied name holds a token", mask(rel))
    assert not rel.endswith((".hsc", ".xlsx", ".py")), rel
    dst = dest / rel
    assert not dst.exists(), dst
    dst.parent.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(src, dst)
    b = dst.read_bytes()
    entry = files[rel]
    print(rel, entry["bytes"], "copy equal" if sha(dst) == entry["sha256"] else "COPY DIFFERS",
          "; key or .env lines:", len(KEY.findall(b)), "; CRLF:", b.count(bytes([13, 10])))
cmp_dst = dest / "comparison_with_F62-1.json"
shutil.copyfile(comparison, cmp_dst)
print(cmp_dst.name, cmp_dst.stat().st_size, "copy equal" if sha(cmp_dst) == sha(comparison) else "COPY DIFFERS", "sha256", sha(cmp_dst))
print("copies:", sum(1 for p in dest.rglob("*") if p.is_file()) - 1, "files under", dest.name, "(and its .gitattributes)")
