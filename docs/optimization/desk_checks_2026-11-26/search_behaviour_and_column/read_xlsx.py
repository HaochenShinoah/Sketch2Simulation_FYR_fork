"""Read a sheet of an .xlsx with the standard library only (inline strings or shared strings)."""
import zipfile, re, sys
import xml.etree.ElementTree as ET
NS = {"m": "http://schemas.openxmlformats.org/spreadsheetml/2006/main"}

def col2n(c):
    n = 0
    for ch in c:
        n = n * 26 + (ord(ch) - 64)
    return n

def read(path, sheet_idx):
    z = zipfile.ZipFile(path)
    shared = []
    if "xl/sharedStrings.xml" in z.namelist():
        root = ET.fromstring(z.read("xl/sharedStrings.xml"))
        for si in root.findall("m:si", NS):
            shared.append("".join(t.text or "" for t in si.iter("{%s}t" % NS["m"])))
    root = ET.fromstring(z.read("xl/worksheets/sheet%d.xml" % sheet_idx))
    rows = []
    for r in root.iter("{%s}row" % NS["m"]):
        cells = {}
        for c in r.findall("m:c", NS):
            ref = c.get("r")
            col = re.match(r"[A-Z]+", ref).group(0)
            t = c.get("t")
            v = c.find("m:v", NS)
            if t == "s" and v is not None:
                val = shared[int(v.text)]
            elif t == "inlineStr":
                val = "".join(x.text or "" for x in c.iter("{%s}t" % NS["m"]))
            else:
                val = v.text if v is not None else None
            if val is not None:
                cells[col2n(col)] = val
        if cells:
            rows.append((int(r.get("r")), cells))
    return rows

if __name__ == "__main__":
    path = sys.argv[1]
    idx = int(sys.argv[2])
    width = int(sys.argv[3]) if len(sys.argv) > 3 else 60
    for rn, cells in read(path, idx):
        mx = max(cells)
        print(rn, " | ".join(str(cells.get(i, ""))[:width] for i in range(1, mx + 1)))
