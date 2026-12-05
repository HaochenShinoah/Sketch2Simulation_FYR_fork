"""Which choices of the basis blocks differ between the six runs (off 1..3, on 1..3).
Prints names, sources, equality patterns and card ids only: never a value or a reason.
Usage: python -I b2r2_choices.py <off folder> <on folder>"""
import hashlib
import json
import sys
from pathlib import Path

ORDER = ["off 1", "on 1", "off 2", "on 2", "off 3", "on 3"]


def blocks(folder: Path) -> list[tuple[str, dict]]:
    found = []
    for p in sorted((folder / "basis").glob("*/basis_block.json")):  # run ids sort by time
        found.append((p.parent.name, json.loads(p.read_text(encoding="utf-8"))))
    return found


def key(value) -> str:
    return hashlib.sha256(json.dumps(value, sort_keys=True).encode("utf-8")).hexdigest()


def pattern(values: list[str]) -> str:
    letters: dict[str, str] = {}
    return " ".join(letters.setdefault(v, "ABCDEF"[len(letters)]) for v in values)


off, on = blocks(Path(sys.argv[1])), blocks(Path(sys.argv[2]))
print("blocks: off", len(off), "on", len(on))
runs = {f"off {i + 1}": d for i, (_, d) in enumerate(off)}
runs.update({f"on {i + 1}": d for i, (_, d) in enumerate(on)})
names = [n for n in ORDER if n in runs]
print("runs:", names, "| run ids:", [r for r, _ in off], [r for r, _ in on])

# the choices, by name
by_run = {}
for n in names:
    chosen = {}
    for c in runs[n].get("choices") or []:
        chosen.setdefault(c.get("what"), []).append(c)
    by_run[n] = chosen
all_names = list(dict.fromkeys(w for n in names for w in by_run[n]))
print("choice names:", len(all_names))
for w in all_names:
    srcs = sorted({str(c.get("source")) for n in names for c in by_run[n].get(w, [])})
    vals = [key([c.get("value") for c in by_run[n].get(w, [])]) if w in by_run[n] else "<absent>" for n in names]
    p = pattern(vals)
    print(f"  {w!r}: source {srcs}; pattern {p}{'' if len(set(vals)) == 1 else '   <-- DIFFERS'}")

# the other parts of the block, without reasons, call ids, inputs and card fields
def strip(value):
    if isinstance(value, dict):
        return {k: strip(v) for k, v in value.items() if k not in ("reason", "call_id", "cards")}
    if isinstance(value, list):
        return [strip(v) for v in value]
    return value


for part in ("format", "package", "block", "required", "columns"):
    vals = [key(strip(runs[n].get(part))) for n in names]
    print(f"part {part}: pattern {pattern(vals)}")
cols = runs[names[0]].get("columns") or {}
for col in cols:
    for field in sorted(cols[col]):
        if field == "reason":
            continue
        vals = [key((runs[n].get("columns") or {}).get(col, {}).get(field)) for n in names]
        print(f"  columns[{col!r}].{field}: pattern {pattern(vals)}")
print("top-level keys per run:", {n: len(runs[n]) for n in names}, "| key sets equal:",
      len({tuple(sorted(runs[n])) for n in names}) == 1)
print("inputs card keys:", {n: sorted(k for k in (runs[n].get("inputs") or {}) if k.startswith("handbook_")) for n in names})

# the cards cited by each on run's choices (ids only)
for n in names:
    if n.startswith("on"):
        cited = [(c.get("what"), c.get("cards")) for c in runs[n].get("choices") or [] if "cards" in c]
        print(f"cited in {n}:", cited)
