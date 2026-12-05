"""For A1's six calls (r2): for each offered id, how many of the pairs differ within the off arm (3 pairs),
within the on arm (3 pairs) and between the arms (9 pairs), for keep (searched or fixed) and for the range
(lower and upper together). Values are compared in code and never printed: names and counts only.
Usage: python -I -X utf8 b2r3_a1_spread.py <notes_A>"""
import json
import sys
from itertools import combinations, product
from pathlib import Path

notes = Path(sys.argv[1])
OFF = ["off_1", "off_2", "off_3"]
ON = ["on_1", "on_2", "on_3"]


def answer_of(k: str) -> dict:
    agents = notes / f"b-s2_cards_a1_{k}_r2" / "agents"
    recs = [json.loads(p.read_text(encoding="utf-8")) for p in sorted(agents.glob("*.json"))]
    recs = [r for r in recs if isinstance(r, dict) and r.get("agent") == "A1" and "call_id" in r and "answer" in r]
    assert len(recs) == 1, (k, len(recs))
    return recs[0]["answer"]


answers = {k: answer_of(k) for k in OFF + ON}


def value(k: str, vid: str, what: str):
    a = answers[k]
    for v in a.get("variables") or []:
        if v.get("id") == vid:
            return v.get("keep") if what == "keep" else [v.get("lower"), v.get("upper")]
    for s in a.get("structural") or []:
        if s.get("id") == vid:
            return None if what == "keep" else [s.get("lower"), s.get("upper")]
    return "absent"


def counts(vid: str, what: str):
    off = [json.dumps(value(k, vid, what)) for k in OFF]
    on = [json.dumps(value(k, vid, what)) for k in ON]
    w_off = sum(1 for a, b in combinations(off, 2) if a != b)
    w_on = sum(1 for a, b in combinations(on, 2) if a != b)
    btw = sum(1 for a, b in product(off, on) if a != b)
    new_in_on = sum(1 for b in on if b not in off)
    return w_off, w_on, btw, new_in_on


ids = [v.get("id") for v in answers["off_1"].get("variables") or []] + [s.get("id") for s in answers["off_1"].get("structural") or []]
print("ids:", len(ids))
summary = {"keep": [], "range": []}
for vid in ids:
    for what in ("keep", "range"):
        w_off, w_on, btw, new_in_on = counts(vid, what)
        if w_off == w_on == btw == 0:
            continue
        as_much = (w_off / 3) >= (btw / 9)
        summary[what].append((vid, as_much))
        print(f"{what:5} {vid}: differing pairs within off {w_off}/3, within on {w_on}/3, between {btw}/9;"
              f" on values not met in the off arm {new_in_on}/3; within off at least as often as between: {as_much}")
for what, rows in summary.items():
    print(f"== {what}: {len(rows)} ids differ in some pair; within off at least as often as between: "
          f"{sum(1 for _, x in rows if x)}; not: {[v for v, x in rows if not x]}")
