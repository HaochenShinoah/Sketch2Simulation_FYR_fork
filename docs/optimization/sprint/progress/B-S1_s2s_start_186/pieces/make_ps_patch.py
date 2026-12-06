"""B-S1: a new script from an old one by exact replacements read from a pieces file (no escapes
typed in Python): @@HEAD holds the lines put above the old header; @@OLDn and @@NEWn are pairs,
each OLD found exactly once in the source; the line ends of the source are kept. The new file
must not exist. Usage: python -I make_ps_patch.py <source> <new file> <pieces file>"""
import pathlib
import sys

src, dst, pieces = (pathlib.Path(a) for a in sys.argv[1:4])
assert not dst.exists(), dst
NL = chr(10)
CRLF = chr(13) + chr(10)
raw = src.read_bytes()
assert not raw.startswith(bytes([239, 187, 191])), "a BOM"
text = raw.decode("utf-8")
crlf = CRLF in text
if crlf:
    assert text.count(CRLF) == text.count(NL), "mixed line ends"
    text = text.replace(CRLF, NL)
else:
    assert chr(13) not in text
P, cur = {}, None
for line in pieces.read_bytes().decode("utf-8").split(NL):
    if line.startswith("@@"):
        cur = line[2:].strip()
        P[cur] = []
        continue
    if cur is not None:
        P[cur].append(line)
P = {k: NL.join(v).strip(NL) for k, v in P.items()}
n = 0
while ("OLD" + str(n + 1)) in P:
    n += 1
    old, new = P["OLD" + str(n)], P["NEW" + str(n)]
    assert text.count(old) == 1, (n, text.count(old), old[:100])
    text = text.replace(old, new)
assert not [k for k in P if k not in ("HEAD",) and not k[3:].isdigit()], sorted(P)
assert len([k for k in P if k.startswith("NEW")]) == n
if "HEAD" in P:
    text = P["HEAD"] + NL + text
if crlf:
    text = text.replace(NL, CRLF)
dst.write_bytes(text.encode("utf-8"))
print(dst.name, "from", src.name, ":", n, "replacements,", len(text.encode("utf-8")), "bytes,", "CRLF" if crlf else "LF")
