"""Does each on call's stored user prompt, with the card block and one blank line taken out, equal the
off calls' user prompt by SHA-256? Prints hashes, lengths and booleans only, never a prompt.
Usage (PYTHONPATH = the build): python -P -X utf8 b2r2_prompt_check.py <off folder> <on folder>"""
import hashlib
import json
import sys
from pathlib import Path

from sketch2sim.optim.agents import _harness as h
from sketch2sim.optim.agents import handbook as tool


def sha(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


off, on = Path(sys.argv[1]), Path(sys.argv[2])
loaded = tool.load_cards()
by_id = {c.card_id: c for c in loaded.cards}
off_prompts = {sha(t.get("user_prompt") or "") for r in h.read_records(off / "agents")
               for t in (r.get("transcript") or {}).get("tries") or []}
print("off user prompts (distinct sha256):", sorted(p[:12] for p in off_prompts))
for rec in sorted(h.read_records(on / "agents"), key=lambda r: r["started_utc"]):
    ids = [i for i in (rec.get("retrievals") or {}).get("ids") or [] if isinstance(i, str)]
    block = tool.render_block([by_id[i].as_prompt() for i in ids if i in by_id], tool.BLOCK_HEADING)
    for t in (rec.get("transcript") or {}).get("tries") or []:
        user = t.get("user_prompt") or ""
        stripped = user.replace(block + "\n\n", "", 1) if (block + "\n\n") in user else user.replace("\n\n" + block, "", 1)
        print(rec["call_id"], "block chars", len(block), "user chars", len(user),
              "block found", block in user, "stripped equals the off prompt:", sha(stripped) in off_prompts)
for arm, folder in (("off", off), ("on", on)):
    pin = json.loads((folder / "agents" / h.PIN_FILE).read_text(encoding="utf-8"))
    entry = (pin.get("agents") or {}).get("basis") or {}
    print(arm, "pin: code_commit", entry.get("code_commit"), "model", entry.get("model"),
          "client_timeout_s", entry.get("client_timeout_s"), "live", entry.get("live"))
