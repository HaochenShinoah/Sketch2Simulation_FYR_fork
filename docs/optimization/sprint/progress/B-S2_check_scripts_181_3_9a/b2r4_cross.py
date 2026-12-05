"""Check that every run-folder file named in the facts files' made_from has the SHA-256 that B-S2's committed
SHA-256 lists give it. Prints counts only.
Usage: python -I -X utf8 b2r4_cross.py <facts folder> <list.json> [<list.json> ...]"""
import json
import sys
from pathlib import Path

facts_dir, *lists = sys.argv[1:]
listed = {}
for lp in lists:
    data = json.loads(Path(lp).read_text(encoding="utf-8"))
    folders = data.get("folders") or {data.get("run_folder"): data.get("files")}
    for folder, files in folders.items():
        name = Path(folder.replace("\\", "/")).name
        for rel, digest in (files or {}).items():
            listed[(name, rel.replace("\\", "/"))] = digest
print("entries in the lists:", len(listed))
for fp in sorted(Path(facts_dir).glob("*.json")):
    made = json.loads(fp.read_text(encoding="utf-8"))["made_from"]
    seen = equal = 0
    for key, digest in made.items():
        if not key.startswith("logs\\notes_A\\"):
            continue
        parts = key.split("\\")
        folder, rel = parts[2], "/".join(parts[3:])
        seen += 1
        got = listed.get((folder, rel))
        if got == digest:
            equal += 1
        else:
            print("  DIFFERS or not listed:", key, "listed" if got else "not listed")
    print(fp.name, "run-folder files read:", seen, "equal to the lists:", equal)
