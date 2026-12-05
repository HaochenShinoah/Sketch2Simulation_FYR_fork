"""Write the output of the basis replay (the one PowerShell call of this session that ran b2r2_replay.py,
17:27:17 UTC) from the session's transcript to a file, as stored there, and print its SHA-256 and lines.
The output holds call ids, problem counts and booleans only.
Usage: python -I -X utf8 b2r4_extract_replay.py <transcript.jsonl> <out.txt>"""
import hashlib
import json
import sys
from pathlib import Path

src, out = Path(sys.argv[1]), Path(sys.argv[2])
uses, results = {}, {}
for raw in src.read_text(encoding="utf-8").splitlines():
    try:
        ev = json.loads(raw)
    except ValueError:
        continue
    content = (ev.get("message") or {}).get("content")
    if not isinstance(content, list):
        continue
    for block in content:
        if not isinstance(block, dict):
            continue
        if block.get("type") == "tool_use" and block.get("name") == "PowerShell":
            command = str((block.get("input") or {}).get("command") or "")
            if "b2r2_replay.py" in command and "python" in command:
                uses[block.get("id")] = ev.get("timestamp")
        elif block.get("type") == "tool_result":
            c = block.get("content")
            if isinstance(c, list):
                c = "\n".join(x.get("text", "") for x in c if isinstance(x, dict))
            results[block.get("tool_use_id")] = str(c)
print("calls that ran the replay:", len(uses), sorted(uses.values()))
assert len(uses) == 1, uses
(uid, ts), = uses.items()
text = results[uid]
out.write_bytes(text.encode("utf-8"))
print("written", out, "bytes", out.stat().st_size, "sha256", hashlib.sha256(out.read_bytes()).hexdigest())
for line in text.splitlines():
    if line.strip():
        print(" ", line)
