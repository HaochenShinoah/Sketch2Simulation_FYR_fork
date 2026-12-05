"""B-S1, amendment 181, 181.2, item 17, and 181.3, item 12: B-S1's own reading of beds_off_band of a
chain's loop_result.json by the rule of 137.4, item 2 (worded as 160.4, item 3): an entry whose
search_end is loop_bound and whose outlet_temperature_C lies past band.limit_C (above it for the bound
max, below it for the bound min) by more than the row BED-SIZE-TOL-K names a base whose reactor breaks
the sheet's limit; the search of record then waits for the advising session's ruling. The tolerance
is the build's own (179.8, item 8): sketch2sim.optim.reaction_step of the code folder, its
load_defaults() and _number(), read here. Read only; nothing is written.
Run it with -B and PYTHONPATH set to the code folder.
Usage: python -B beds_read.py <code folder> <loop_result.json> [<more loop_result.json>]
Prints the tolerance, then per entry: the part and the bed by their order in the file (never their
names), the round, search_end, met, the bound, the distance to the limit in K (past or inside) and the
verdict; the last line is BEDS: NONE PAST (...) or BEDS: <k> PAST (...)."""

import importlib
import json
import math
import pathlib
import sys

code = pathlib.Path(sys.argv[1]).resolve()
loops = [pathlib.Path(a) for a in sys.argv[2:]]
assert loops, "no loop_result.json given"
rs = importlib.import_module("sketch2sim.optim.reaction_step")
assert pathlib.Path(rs.__file__).resolve().is_relative_to(code), rs.__file__
tol = float(rs._number(rs.load_defaults(), "BED-SIZE-TOL-K"))
assert math.isfinite(tol) and tol >= 0, tol
where_rows = pathlib.Path(rs.DEFAULTS_PATH).resolve().relative_to(code).as_posix()
print(f"the build's BED-SIZE-TOL-K: {tol:g} K ({where_rows}, read by reaction_step's own load_defaults)")
n = lb = past = past_other = 0
for f, loop in enumerate(loops, 1):
    data = json.loads(loop.read_text(encoding="utf-8"))
    bob = data["beds_off_band"]
    assert isinstance(bob, dict), type(bob)
    for i, entries in enumerate(bob.values(), 1):
        assert isinstance(entries, list), type(entries)
        for j, e in enumerate(entries, 1):
            n += 1
            band = e["band"]
            lim = float(band["limit_C"])
            t = float(e["outlet_temperature_C"])
            assert math.isfinite(lim) and math.isfinite(t), "a number that is not finite"
            if band["bound"] == "max":
                over = t - lim
            elif band["bound"] == "min":
                over = lim - t
            else:
                raise SystemExit(f"an unknown bound {band['bound']!r}")
            at_bound = e["search_end"] == "loop_bound"
            lb += at_bound
            if over > tol and at_bound:
                past += 1
                verdict = "PAST ITS LIMIT BY MORE THAN THE TOLERANCE (137.4, item 2): the search of record waits for the ruling"
            elif over > tol:
                past_other += 1
                verdict = "past by more than the tolerance, its search not ended at loop_bound: outside the rule"
            elif over > 0:
                verdict = "past by at most the tolerance"
            else:
                verdict = "inside the limit"
            side = "past" if over > 0 else "inside"
            print(f"file {f}, part {i} of {len(bob)}, bed {j} of {len(entries)}: round {e.get('round')}, "
                  f"search_end {e['search_end']}, met {e.get('met')}, bound {band['bound']}: "
                  f"{abs(over):.2f} K {side} the limit; {verdict}")
tail = f"{n} entries, {lb} of them loop_bound, {past_other} others past by more than the tolerance"
print(f"BEDS: NONE PAST ({tail})" if past == 0 else f"BEDS: {past} PAST ({tail})")
