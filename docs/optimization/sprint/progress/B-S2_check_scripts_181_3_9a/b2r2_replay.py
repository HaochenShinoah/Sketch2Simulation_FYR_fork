"""Replay the six stored answers of the basis agent through the build's own check (STRUCTURE.md 4.3,
basis_agent.check_answer), with no call: run_basis builds its plan in a scratch run folder (off, no
--live-llm), and run_agent is replaced by a function that hands each stored answer to the same
`validate` and stops. Prints names, counts and booleans only: never an answer, a value or a prompt.
Usage (PYTHONPATH = the build): python -P -X utf8 b2r2_replay.py <notes_A> <scratch run folder> <answers> <reactions>"""
import json
import sys
from pathlib import Path

from sketch2sim.optim.agents import _harness as h
from sketch2sim.optim.agents import basis_agent as ba

notes, scratch, answers, reactions = Path(sys.argv[1]), Path(sys.argv[2]), sys.argv[3], sys.argv[4]

stored = []
for arm in ("off", "on"):
    folder = notes / f"b-s2_cards_basis_{arm}_r2"
    records = sorted(h.read_records(folder / "agents"), key=lambda r: r["started_utc"])
    written = {}
    for p in sorted((folder / "basis").glob("*/basis_block.json")):
        block = json.loads(p.read_text(encoding="utf-8"))
        written[block["call_id"]] = block
    for k, rec in enumerate(records, 1):
        stored.append((f"{arm} {k}", rec["call_id"], rec.get("answer"), written.get(rec["call_id"])))


def without_cards(block: dict) -> dict:
    b = json.loads(json.dumps(block))
    for choice in b.get("choices") or []:
        choice.pop("cards", None)
    for key in ("handbook_cards_sha256", "handbook_embedding_model"):
        (b.get("inputs") or {}).pop(key, None)
    return b


class Replayed(BaseException):
    pass


results = []


def replay(**kw):
    validate = kw["validate"]
    for name, call_id, answer, block in stored:
        draft, problems = validate(answer)
        same = None
        if isinstance(draft, dict) and block is not None:
            same = ba.finalize(draft, call_id) == without_cards(block)
        results.append((name, call_id, type(answer).__name__, type(draft).__name__, len(problems), same))
    raise Replayed


ba.run_agent = replay
try:
    code = ba.main(["--run-folder", str(scratch), "--answers", answers, "--reactions", reactions])
    print("main returned", code, "(the replay did not run)")
except Replayed:
    pass
print("stored answers:", len(stored))
for name, call_id, a_type, d_type, n_problems, same in results:
    print(f"{name}: call {call_id}; answer {a_type}; check gives {d_type} with {n_problems} problems;"
          f" finalize(draft) equals the written block (cards and card inputs left out): {same}")
