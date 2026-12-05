"""Scratch (B-S1, machine B): check a copy of task 6's section fork, read only.

The copy holds the files of the list's "fork/" entries at its top (what run_case.py's
--fork-from takes: fork_input.json at the folder's top). Every file of the copy is hashed
and compared with the list's entry "fork/<rel>"; missing, extra and differing files are
named. Then fork_input.json's image.sha256 is compared with the drawing's SHA-256.
Usage: python -I check_fork_copy.py <copy folder> <B-S1_task6_files_sha256.json> <image>
Prints one line per finding and the last line EQUAL or NOT EQUAL."""

import hashlib
import json
import sys
from pathlib import Path

copy = Path(sys.argv[1])
listing = json.loads(Path(sys.argv[2]).read_text(encoding="utf-8"))["files"]
image = Path(sys.argv[3])

want = {k[len("fork/") :]: v["sha256"] for k, v in listing.items() if k.startswith("fork/")}
have = {}
for p in sorted(copy.rglob("*")):
    if p.is_file():
        have[p.relative_to(copy).as_posix()] = hashlib.sha256(p.read_bytes()).hexdigest()
missing = sorted(set(want) - set(have))
extra = sorted(set(have) - set(want))
differ = sorted(k for k in set(want) & set(have) if want[k] != have[k])
print("listed fork files:", len(want), "| files in the copy:", len(have))
print("missing:", missing)
print("extra:", extra)
print("differ:", differ)
record = json.loads((copy / "fork_input.json").read_text(encoding="utf-8"))
recorded = (record.get("image") or {}).get("sha256")
drawing = hashlib.sha256(image.read_bytes()).hexdigest()
print("fork_input.json image.sha256:", recorded)
print("the drawing's SHA-256:       ", drawing, "| equal:", recorded == drawing)
print("fork_input.json SHA-256:", have.get("fork_input.json"))
ok = not (missing or extra or differ) and recorded == drawing
print("EQUAL" if ok else "NOT EQUAL")
