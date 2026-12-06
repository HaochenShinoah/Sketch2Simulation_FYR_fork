"""B-S1, 6 Dec, 176.4, item 2, its last part (the record check's output), after step 6 of the second try of line A:
the SHA-256 lists of the search's run folder and of its logs folder beside the note (every token of the audit's list in
a name written <token N> by its Matcher, as list_copy_rec.py of 181.3 does), and byte copies of the record check's three
output files (record_check.json of the run folder; record_check.out.txt and record_check.err.txt of the logs folder),
each at its path under a folder named as its source folder, each checked equal to its list entry, read once for a key
or a line of .env (counts only), its CRLF line ends counted; the copy folder gets a .gitattributes "* -text" so that
CRLF stays. Nothing in the two source folders is written. Run it with -B: the audit module is loaded by its path.
Usage: python -I -B list_copy_rc.py <search run folder> <progress dir> <audit checkout>"""

import datetime as dt
import hashlib
import importlib.util
import json
import pathlib
import re
import shutil
import sys

run = pathlib.Path(sys.argv[1])
logs = run.with_name(run.name + "_logs")
progress = pathlib.Path(sys.argv[2])
paper = pathlib.Path(sys.argv[3]) / "tools" / "paper"
m = re.fullmatch(r"new_whole_search_rec2_([0-9]{8}T[0-9]{4}Z)", run.name)
assert m, run.name
s = m.group(1)
assert logs.is_dir(), logs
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


def listing(folder, out):
    files, masked = {}, 0
    for path in sorted(p for p in folder.rglob("*") if p.is_file()):
        rel = path.relative_to(folder).as_posix()
        shown = mask(rel)
        masked += shown != rel
        assert shown not in files, f"two names mask alike: {shown}"
        files[shown] = {"bytes": path.stat().st_size, "sha256": sha(path)}
    rec = {
        "run_folder": "runs" + chr(92) + mask(folder.name),
        "machine": "B",
        "listed_utc": dt.datetime.now(dt.UTC).strftime("%Y-%m-%dT%H:%MZ"),
        "names": (
            "every token of the audit's list in a name is written <token N>, as the audit prints "
            f"it (its token list's SHA-256 {token_sha}); {masked} names so written"
        ),
        "files": files,
    }
    assert not out.exists(), out
    out.write_text(json.dumps(rec, indent=1) + chr(10), encoding="utf-8", newline=chr(10))
    print(out.name, "files", len(files), "sha256", sha(out), rec["names"].split("; ")[1])
    return files


run_files = listing(run, progress / f"B-S1_new_whole_search_rec2_{s}_sha256.json")
log_files = listing(logs, progress / f"B-S1_new_whole_search_rec2_{s}_logs_sha256.json")
dest = progress / f"B-S1_whole_search_rec2_{s}"
assert not dest.exists(), dest
dest.mkdir()
(dest / ".gitattributes").write_bytes(b"* -text" + bytes([10]))
for folder, files, rel in ((run, run_files, "record_check.json"), (logs, log_files, "record_check.out.txt"),
                           (logs, log_files, "record_check.err.txt")):
    src = folder / rel
    assert src.is_file(), src
    assert mask(rel) == rel and mask(folder.name) == folder.name, ("a copied name holds a token", rel)
    dst = dest / folder.name / rel
    assert not dst.exists(), dst
    dst.parent.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(src, dst)
    b = dst.read_bytes()
    entry = files[rel]
    print(folder.name + "/" + rel, entry["bytes"], "copy equal" if sha(dst) == entry["sha256"] else "COPY DIFFERS",
          "; key or .env lines:", len(KEY.findall(b)), "; CRLF:", b.count(bytes([13, 10])))
print("copies:", sum(1 for p in dest.rglob("*") if p.is_file()) - 1, "files under", dest.name, "(and its .gitattributes)")
