"""Scratch: check a copied run folder against an r-s1-run-folder-sha256-1 list, read only.
Every file under the folder is hashed (SHA-256) and compared by its relative path; the
three files of the guard's input get bytes and line ends. No file is written or opened
by any other program. Usage: python -I check_f62.py <folder> <list.json>"""

import hashlib
import json
import os
import sys
from pathlib import Path

folder = Path(sys.argv[1])
listing = json.loads(Path(sys.argv[2]).read_bytes().decode("utf-8"))
assert listing["format"] == "r-s1-run-folder-sha256-1", listing["format"]
want = listing["files"]
print("list run_folder:", listing["run_folder"])
print("list files:", len(want))

have = {}
sizes = {}
newest = 0.0
for root, dirs, files in os.walk(folder):
    for name in files:
        p = Path(root) / name
        rel = p.relative_to(folder).as_posix()
        data = p.read_bytes()
        have[rel] = hashlib.sha256(data).hexdigest()
        sizes[rel] = len(data)
        newest = max(newest, p.stat().st_mtime)
print("folder files:", len(have), "bytes in all:", sum(sizes.values()))

missing = sorted(set(want) - set(have))
extra = sorted(set(have) - set(want))
differ = sorted(k for k in set(want) & set(have) if want[k] != have[k])
print("missing:", missing)
print("extra:", extra)
print("differ:", differ)
print("EQUAL" if not (missing or extra or differ) else "NOT EQUAL")

for rel in (
    "fork/outputs/hysys_combined_latest.py",
    "fork/logs/step7_unit_view.json",
    "fork/logs/step9_topology.json",
):
    data = (folder / rel).read_bytes()
    crlf = data.count(b"\r\n")
    lf = data.count(b"\n")
    print(rel, have.get(rel), len(data), "bytes; CRLF", crlf, "of", lf, "line ends")
