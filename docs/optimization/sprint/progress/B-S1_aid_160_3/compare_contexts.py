"""Compare the distinct contexts to read of two aid outputs by their masked context text.
Reads only the two aid outputs (masked contexts); prints masked text and counts only; writes nothing."""
import sys

TO_READ = "the distinct contexts to read"
DECIDED = "the distinct contexts of the classes decided by code"


def to_read_rows(aid_path):
    lines = open(aid_path, encoding="utf-8").read().splitlines()
    start = next(i for i, l in enumerate(lines) if l.startswith(TO_READ))
    end = next(i for i, l in enumerate(lines) if l.startswith(DECIDED))
    rows = []
    for k in range(start + 1, end):
        l = lines[k]
        if not l.startswith("  "):
            continue
        count, names, parts, digits, klass, ctx = l[2:].split(" | ", 5)
        rows.append(dict(aid_line=k + 1, count=int(count), names=names, parts=parts, digits=digits, klass=klass, ctx=ctx))
    return rows


if __name__ == "__main__":
    old_path, new_path = sys.argv[1:3]
    old = {r["ctx"]: r for r in to_read_rows(old_path)}
    new = {r["ctx"]: r for r in to_read_rows(new_path)}
    print("old distinct", len(old), "matches", sum(r["count"] for r in old.values()))
    print("new distinct", len(new), "matches", sum(r["count"] for r in new.values()))
    new_only = [r for c, r in new.items() if c not in old]
    old_only = [r for c, r in old.items() if c not in new]
    both = [(old[c], new[c]) for c in new if c in old]
    print("new only:", len(new_only), "matches", sum(r["count"] for r in new_only))
    print("old only:", len(old_only), "matches", sum(r["count"] for r in old_only))
    changed = [(o, n) for o, n in both if (o["count"], o["names"], o["parts"], o["digits"]) != (n["count"], n["names"], n["parts"], n["digits"])]
    print("in both:", len(both), "of which with another count, names, parts or digits:", len(changed))
    for o, n in changed:
        print(f"  changed: old {o['aid_line']} ({o['count']}) new {n['aid_line']} ({n['count']}) | old names {o['names']} | new names {n['names']} | old parts {o['parts']} | new parts {n['parts']}")
    if len(sys.argv) > 3:
        for r in sorted(new_only, key=lambda r: r["aid_line"]):
            print(f"NEW {r['aid_line']} | {r['count']} | {r['names']} | {r['parts']} | {r['digits']} | {r['ctx']}")
        for r in old_only:
            print(f"OLD-ONLY {r['aid_line']} | {r['count']} | {r['names']} | {r['parts']} | {r['digits']} | {r['ctx']}")
