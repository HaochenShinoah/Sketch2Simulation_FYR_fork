"""Per A1 run folder (live_check's --run-folder), counts and ids only, never a text (amendment 133, 133.2,
item 2; the readers' j_agents-1): the ids that live_check's count ``in_justification`` counts as built in
413532e (every distinct id of the A1 call record's ``retrievals.ids`` that a justification of variables.json
names as a whole id), how many of them are ids of the table's rows (the rows of handbook_heuristics.csv that
A1 read), and how many are other cards (the count after 133.4, item 2 (a)). For a folder with A1's cards off
(no retrievals): how many distinct row ids the justifications name. Makes no call and writes nothing.

Run with the code of the build that the calls ran from:
  $env:PYTHONPATH = 'C:\\work\\wt_b-s2_runs'; <venv python> -P -X utf8 a1_justif.py <run folder> [...]
"""
import json
import re
import sys
from pathlib import Path

from sketch2sim.optim.agents import _harness as h
from sketch2sim.optim.agents import a1_variables as a1
from sketch2sim.optim.agents import live_check as lc

ROWS = [row.row_id for row in a1.load_handbook()]
ROW_SET = set(ROWS)


def whole(ids, texts):
    """The distinct ids of ``ids`` that stand as a whole id in one of ``texts`` (live_check's pattern)."""
    return [
        i for i in dict.fromkeys(ids)
        if isinstance(i, str) and i and any(re.search(rf"(?<![\w-]){re.escape(i)}(?![\w-])", t) for t in texts)
    ]


for folder in map(Path, sys.argv[1:]):
    written = json.loads((folder / "variables.json").read_text(encoding="utf-8"))
    variables = written.get("variables") or []
    texts = [v["justification"] for v in variables if isinstance(v, dict) and isinstance(v.get("justification"), str)]
    records = [json.loads(p.read_text(encoding="utf-8")) for p in sorted((folder / "agents").glob("*.json"))]
    records = [r for r in records if r.get("format") == h.RECORD_FORMAT and r.get("agent") == "A1"]
    out = {"folder": folder.name, "a1_records": len(records), "justifications": len(texts), "table_rows": len(ROWS)}
    out["row_ids_named_in_justifications"] = len(whole(ROWS, texts))
    answer = records[0].get("answer") if len(records) == 1 and isinstance(records[0].get("answer"), dict) else {}
    chosen = [v.get("handbook_row") for v in answer.get("variables") or [] if isinstance(v, dict) and v.get("handbook_row")]
    out["answer_handbook_row_set"] = len(chosen)  # the accepted answer's field (variables.json does not carry it)
    out["answer_handbook_rows"] = sorted(set(chosen))
    named = {c for v in answer.get("variables") or [] if isinstance(v, dict) for c in v.get("cards") or [] if isinstance(c, str)}
    out["answer_cards_named"] = sorted(named)
    out["answer_cards_named_rows"] = sorted(named & ROW_SET)
    if len(records) == 1 and isinstance(records[0].get("retrievals"), dict):
        ids = records[0]["retrievals"].get("ids") or []
        counted = whole(ids, texts)
        out.update({
            "ids_in_record": len(ids),
            "rows_among_record_ids": sum(1 for i in dict.fromkeys(ids) if i in ROW_SET),
            "in_justification_as_built": len(counted),
            "of_them_rows": sum(1 for i in counted if i in ROW_SET),
            "of_them_other_cards": sum(1 for i in counted if i not in ROW_SET),
            "same_as_live_check": lc.in_justification(ids, written) == len(counted),
            "counted_ids": counted,
        })
    print(json.dumps(out))
