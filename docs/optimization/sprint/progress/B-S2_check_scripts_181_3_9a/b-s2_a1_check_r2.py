"""A1's six off and on calls from 61ca97d (r2): the mechanical checks, with no call.

For each folder: the record (source, tries, accepted try, error classes), the answered model of each try
(llm_answers.jsonl), the replay of the stored answer through the build's own check (a1_variables.check_answer,
the `validate` of `propose`) with the slots built again from the base, its draft against the written
variables.json, the written file through check_file (P13's pass test), and the ids shown (on).
Then the choices, as patterns over the six calls in the order off 1, on 1, off 2, on 2, off 3, on 3
(A = the value of the first call, B = the next value met, ...): for each variable id, named (in the
answer), keep (searched or fixed) and the range (lower and upper together, then each alone); for each
structural id, its range. Values are compared in code and never printed: names, counts, booleans and
patterns only, no justification, no prompt and no card text.
Usage (PYTHONPATH = the build): python -P -X utf8 b2r3_a1_check.py <notes_A> <base folder>"""
import json
import sys
from pathlib import Path
from types import SimpleNamespace

from sketch2sim.optim.agents import _harness as h
from sketch2sim.optim.agents import a1_variables as a1
from sketch2sim.optim.agents import live_check as lc

notes, base = Path(sys.argv[1]), Path(sys.argv[2])
ORDER = ["off_1", "on_1", "off_2", "on_2", "off_3", "on_3"]
NAMES = [k.replace("_", " ") for k in ORDER]

inputs, slots, no_slot, registry = lc._a1_slots(SimpleNamespace(base=str(base), skeleton=None))
offered, not_offered = a1.candidate_list(slots)
rows = tuple(a1.load_handbook())
print(f"base: slots {len(slots)} (structural {sum(1 for s in slots if s.structural)}), offered {len(offered)},"
      f" not offered {len(not_offered)}, no slot {len(no_slot)}; table rows {len(rows)}")


def lines_of(path: Path) -> list[dict]:
    if not path.is_file():
        return []
    return [json.loads(x) for x in path.read_text(encoding="utf-8").splitlines() if x.strip()]


def pattern(values: list) -> str:
    seen: list = []
    out = []
    for v in values:
        key = json.dumps(v, sort_keys=True)
        if key not in seen:
            seen.append(key)
        out.append(chr(ord("A") + seen.index(key)))
    return " ".join(out)


answers = {}
for k, name in zip(ORDER, NAMES):
    folder = notes / f"b-s2_cards_a1_{k}_r2"
    agents = folder / "agents"
    records = sorted(h.read_records(agents), key=lambda r: r.get("started_utc") or "")
    calls = lines_of(agents / "llm_calls.jsonl")
    answered = lines_of(agents / "llm_answers.jsonl")
    written_path = folder / "variables.json"
    written = json.loads(written_path.read_text(encoding="utf-8")) if written_path.is_file() else None
    print(f"== {name}: folder {folder.name}; records {len(records)}; llm_calls lines {len(calls)};"
          f" llm_answers lines {len(answered)}; variables.json {written_path.is_file()};"
          f" questions or fallback files: {[p.name for p in folder.rglob('*') if 'question' in p.name.lower()]}")
    for rec in records:
        answer = rec.get("answer")
        draft, problems = a1.check_answer(answer, inputs, offered, rows, registry) if isinstance(answer, dict) else (None, ["no answer"])
        file_problems = a1.check_file(written, inputs, registry) if isinstance(written, dict) else ["no file"]
        retr = rec.get("retrievals") if isinstance(rec.get("retrievals"), dict) else None
        print(f"  call {rec.get('call_id')}: source {rec.get('source')}; fallback {rec.get('fallback_reason')};"
              f" tries {rec.get('tries')}; accepted try {rec.get('accepted_try')}; try outcomes {rec.get('try_outcomes')}")
        print(f"    try error classes: {[(c.get('try'), c.get('error_class'), len(c.get('validation_errors') or [])) for c in calls if c.get('call_id') == rec.get('call_id')]}")
        print(f"    answered models: {[(a.get('try'), a.get('answered_model')) for a in answered if a.get('call_id') == rec.get('call_id')]};"
              f" response ids filled: {[bool(a.get('response_id')) for a in answered if a.get('call_id') == rec.get('call_id')]}")
        print(f"    replay: check_answer gives {type(draft).__name__} with {len(problems)} problems;"
              f" draft equals the written variables.json: {draft == written if draft is not None else None};"
              f" check_file of the written file: {len(file_problems)} problems")
        if retr is not None:
            ids = [i for i in retr.get("ids") or [] if isinstance(i, str)]
            print(f"    retrievals: mode {retr.get('mode')}; ids {len(ids)}; error class {retr.get('error_class')};"
                  f" card file {(retr.get('card_file_sha256') or '')[:12]}; seqs {retr.get('seqs')}")
        answers[name] = (answer, ids if retr is not None else None)

print("== the ids shown in the three on calls are the same and in the same order:",
      len({json.dumps(answers[n][1]) for n in NAMES if n.startswith("on")}) == 1)

by_name = {}
for name in NAMES:
    answer = answers[name][0] or {}
    by_name[name] = (
        {v.get("id"): v for v in answer.get("variables") or [] if isinstance(v, dict)},
        {s.get("id"): s for s in answer.get("structural") or [] if isinstance(s, dict)},
    )
variable_ids = [s.id for s in offered if not s.structural]
structural_ids = [s.id for s in offered if s.structural]
print(f"== choices over {NAMES}: {len(variable_ids)} variable ids and {len(structural_ids)} structural ids offered")
differ = []
for vid in variable_ids:
    got = [by_name[n][0].get(vid) for n in NAMES]
    named = pattern([g is not None for g in got])
    keep = pattern([(g or {}).get("keep") for g in got])
    rng = pattern([[(g or {}).get("lower"), (g or {}).get("upper")] for g in got])
    low = pattern([(g or {}).get("lower") for g in got])
    up = pattern([(g or {}).get("upper") for g in got])
    mark = "   <-- DIFFERS" if any(len(set(p.split())) > 1 for p in (named, keep, rng)) else ""
    print(f"  variable {vid!r}: named {named}; keep {keep}; range {rng} (lower {low}; upper {up}){mark}")
    if mark:
        differ.append(vid)
for sid in structural_ids:
    got = [by_name[n][1].get(sid) for n in NAMES]
    named = pattern([g is not None for g in got])
    rng = pattern([[(g or {}).get("lower"), (g or {}).get("upper")] for g in got])
    mark = "   <-- DIFFERS" if any(len(set(p.split())) > 1 for p in (named, rng)) else ""
    print(f"  structural {sid!r}: named {named}; range {rng}{mark}")
    if mark:
        differ.append(sid)
extra = {}
for n in NAMES:
    for vid in by_name[n][0]:
        if vid not in variable_ids:
            extra.setdefault(vid, []).append(n)
print("== ids answered that were not offered:", extra or "none")
print("== kept (keep true) per call:", {n: sum(1 for v in by_name[n][0].values() if v.get("keep") is True) for n in NAMES})
print("== the ids whose choice differs in any pair:", len(differ))
