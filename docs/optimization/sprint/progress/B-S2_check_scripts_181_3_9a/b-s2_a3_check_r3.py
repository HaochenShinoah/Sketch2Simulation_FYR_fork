"""A3's formal live check (b-s2_a3_3), checked again without a call, on the build's own code (run with -P and
PYTHONPATH set to C:\\work\\wt_b-s2_runs at 61ca97de). Prints names, counts, booleans and hash prefixes only:
no prompt, no answer text, no table value.
Usage: python -P -X utf8 b2r3_a3_check.py <run folder> <source search folder> <folder of the five development calls>"""
import hashlib
import json
import sys
from pathlib import Path

from sketch2sim.optim.agents import _harness as h
from sketch2sim.optim.agents import a3_tradeoff as a3
from sketch2sim.optim.agents.live_check import read_ledger

run, src, dev = Path(sys.argv[1]), Path(sys.argv[2]), Path(sys.argv[3])
work, agents = run / "search", run / "agents"


def sha(p: Path) -> str:
    return hashlib.sha256(p.read_bytes()).hexdigest()


def a3_records(folder: Path) -> list:
    out = []
    for p in sorted(folder.glob("*.json")):
        r = json.loads(p.read_text(encoding="utf-8"))
        if isinstance(r, dict) and r.get("agent") == "A3" and "call_id" in r and "answer" in r:
            out.append((p, r))
    return out


# 1. The run folder's files.
files = sorted(p for p in run.rglob("*") if p.is_file())
print("files", len(files), "bytes", sum(p.stat().st_size for p in files))
for p in files:
    print(" ", p.relative_to(run).as_posix(), p.stat().st_size, sha(p)[:16])

# 2. The two copies equal the source's files.
for name in (a3.FRONT_FILE, a3.HV_FILE):
    print("copy", name, "equal to the source's:", sha(work / name) == sha(src / name))

# 3. The call record.
recs = a3_records(agents)
print("A3 records", len(recs))
path, rec = recs[0]
print("record", path.name, "keys", len(rec))
for k in ("format", "agent", "call_id", "harness_version", "code_commit", "started_utc", "finished_utc", "mode",
          "live", "schema_name", "source", "fallback_reason", "tries", "try_outcomes", "accepted_try", "n_images",
          "book"):
    print(" ", k, "=", rec.get(k))
print("  problems per try", [len(e) for e in rec.get("errors") or []])
pin = rec.get("pin") or {}
print("  pin keys", sorted(pin))
print("  pin values", {k: pin[k] for k in sorted(pin) if any(w in k for w in ("model", "effort", "token", "timeout"))})
print("  transcript tries", len((rec.get("transcript") or {}).get("tries") or []), "(texts not printed)")

# 4. The two logs of the call.
answers = [json.loads(x) for x in (agents / "llm_answers.jsonl").read_text(encoding="utf-8").splitlines() if x.strip()]
print("llm_answers lines", len(answers))
for a in answers:
    print("  keys", sorted(a), "| call id equal", a.get("call_id") == rec["call_id"], "| try", a.get("try"),
          "| answered_model", a.get("answered_model"), "| response_id set", bool(a.get("response_id")))
calls = [json.loads(x) for x in (agents / "llm_calls.jsonl").read_text(encoding="utf-8").splitlines() if x.strip()]
print("llm_calls lines", len(calls))
for c in calls:
    print("  keys", sorted(c))
    print("  call id equal", c.get("call_id") == rec["call_id"],
          {k: c.get(k) for k in sorted(c) if any(w in k for w in ("try", "outcome", "model", "duration", "latency",
                                                                   "finish", "usage", "token", "status", "error"))})

# 5. The written output.
out = json.loads((work / a3.OUTPUT_JSON).read_text(encoding="utf-8"))
print("a3_tradeoff.json keys", sorted(out))
print("  format", out.get("format"), "| agent", out.get("agent"), "| source", out.get("source"),
      "| fallback_reason", out.get("fallback_reason"), "| call id equal", out.get("call_id") == rec["call_id"],
      "| tries", out.get("tries"))
print("  answer equal to the record's value", h._canonical(out.get("answer")) == h._canonical(rec.get("value")),
      "| and to the record's answer", h._canonical(out.get("answer")) == h._canonical(rec.get("answer")))
ans = out.get("answer") or {}
print("  answer keys", sorted(ans), "| tradeoffs", len(ans.get("tradeoffs") or []), "| cites per trade-off",
      [len(t.get("cites") or []) for t in ans.get("tradeoffs") or []], "| relations", len(ans.get("relations") or []))
print("  sources", {k: str(v)[:12] for k, v in (out.get("sources_sha256") or {}).items()})
md = work / a3.OUTPUT_MD
print("  a3_tradeoff.md equal to render_markdown(the written record)",
      md.read_text(encoding="utf-8") == a3.render_markdown(out))

# 6. The replay without a call, on the build's code: tables, prompts, inputs hash, check_answer, recheck.
rows = read_ledger(src / "evaluations.jsonl")
front = json.loads((work / a3.FRONT_FILE).read_text(encoding="utf-8"))
base = str(front.get("base_case_id"))
fmt = out.get("format", a3.FORMAT_1)
tables = a3.build_tables(work, rows, base, table_format=fmt)
print("rows", len(rows), "| front ids", len(tables.front_ids), "| table format", fmt,
      "| tables sha equal to the written", tables.sha256 == out.get("tables_sha256"),
      "| sources equal", dict(tables.sources) == (out.get("sources_sha256") or {}))
user = a3.build_user_prompt(tables)
system_sha = h._sha256(a3.SYSTEM_PROMPT)
print("system prompt", system_sha[:12], len(a3.SYSTEM_PROMPT), "chars | equal to the record's",
      system_sha == rec.get("system_prompt_sha256"))
print("user prompt", h._sha256(user)[:12], len(user), "chars | equal to the record's",
      h._sha256(user) == rec.get("user_prompt_sha256"))
print("schema", h._sha256(h._canonical(a3.SCHEMA))[:12], "| equal to the record's",
      h._sha256(h._canonical(a3.SCHEMA)) == rec.get("schema_sha256"))
inputs = h._sha256(h._canonical({"system": a3.SYSTEM_PROMPT, "user": user, "schema": a3.SCHEMA}))
print("inputs", inputs[:12], "| equal to the record's", inputs == rec.get("inputs_sha256"))
checked, problems = a3.check_answer(rec["answer"], tables)
print("check_answer on the record's answer: problems", len(problems), "| checked equals the written answer",
      checked is not None and h._canonical(checked) == h._canonical(out.get("answer")))
print("recheck problems", len(a3.recheck(work, rows, base)))

# 7. The same inputs as the five development calls of 506bd451?
for k in range(1, 6):
    drecs = a3_records(dev / f"call_{k}" / "agents")
    if len(drecs) != 1:
        print(f"dev call_{k}: records {len(drecs)}")
        continue
    d = drecs[0][1]
    print(f"dev call_{k}: {d.get('call_id')} | commit {str(d.get('code_commit'))[:8]}",
          "| inputs equal", d.get("inputs_sha256") == rec.get("inputs_sha256"),
          "| system equal", d.get("system_prompt_sha256") == rec.get("system_prompt_sha256"),
          "| user equal", d.get("user_prompt_sha256") == rec.get("user_prompt_sha256"),
          "| schema equal", d.get("schema_sha256") == rec.get("schema_sha256"))
