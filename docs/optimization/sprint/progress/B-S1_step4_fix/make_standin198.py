"""B-S1, 6 Dec: stand-in folders for repro198.ps1 (scratch only): per case a code folder (a git repository whose index holds
five stand-in input files; runs/ ignored), a chain folder under its runs/ with the command record and base/handover.json,
and the chain's fork folder inside the code folder (or outside it, by case).
Usage: python -I make_standin198.py <empty folder>"""
import hashlib
import json
import os
import subprocess
import sys

ROOT = sys.argv[1]
if os.path.exists(ROOT) and os.listdir(ROOT):
    raise SystemExit("REFUSED: the folder is not empty")
J = os.path.join


def sha(p):
    return hashlib.sha256(open(p, "rb").read()).hexdigest()


def case(name, order="record", fork="inside", rx_sha="file", tracked=True, rx_rel=False, null_path=False, no_rx=False):
    base = J(ROOT, name)
    code = J(base, "code")
    os.makedirs(code)
    files = {"image": "draw.png", "workbook": "wb.xlsx", "answers": "ans.json", "source sheet": "src.xlsx", "reactions": "rx.xlsx"}
    for k, f in files.items():
        open(J(code, f), "wb").write(("stand-in " + k + " of " + name + chr(10)).encode("ascii"))
    open(J(code, ".gitignore"), "wb").write(b"runs/\n")
    subprocess.run(["git", "-C", code, "init", "-q"], check=True)
    subprocess.run(["git", "-C", code, "add", "--", ".gitignore"] + list(files.values()), check=True)
    if not tracked:
        subprocess.run(["git", "-C", code, "rm", "-q", "--cached", "--", "rx.xlsx"], check=True)
    chain = J(code, "runs", "chain")
    fdir = J(chain, "fork", "f1") if fork == "inside" else J(base, "outside", "fork", "f1")
    os.makedirs(fdir)
    open(J(fdir, "keys.json"), "wb").write(b"{}\n")
    os.makedirs(J(chain, "base"))
    inputs = {}
    for k, f in files.items():
        p = J(code, f)
        inputs[k] = {"path": (f if (rx_rel and k == "reactions") else p), "sha256": sha(p)}
    if null_path:
        inputs["image"]["path"] = None
        inputs["answers"]["path"] = ""
    ff = {"file": "keys.json", "path": fdir, "sha256": sha(J(fdir, "keys.json"))}
    if order == "fork_first":
        inputs = dict([("fork_from", ff)] + list(inputs.items()))
    else:
        inputs["fork_from"] = ff
    us = {"workbook_sha256": sha(J(code, "wb.xlsx")), "answers_sha256": sha(J(code, "ans.json"))}
    if not no_rx:
        us["reactions_sha256"] = sha(J(code, "rx.xlsx")) if rx_sha == "file" else "0" * 64
    json.dump({"commit": "0" * 40, "inputs": inputs}, open(J(chain, "_".join(["run", "case", "command"]) + ".json"), "w", encoding="utf-8"), indent=1)
    json.dump({"chain": {"user_sheet": us}}, open(J(chain, "base", "handover.json"), "w", encoding="utf-8"), indent=1)
    os.makedirs(J(base, "logs"))


case("S1_record_order_fork_inside")
case("S2_fork_first", order="fork_first")
case("S3_fork_outside", fork="outside")
case("S4_no_input_with_the_sha", rx_sha="none")
case("S5_reactions_untracked", tracked=False)
case("S6_null_and_empty_paths", null_path=True)
case("S7_reactions_path_relative", rx_rel=True)
case("S8_note_names_no_reactions", no_rx=True)
print("stand-ins: " + ", ".join(sorted(os.listdir(ROOT))))
