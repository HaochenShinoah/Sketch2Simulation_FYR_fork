"""B-S1, amendment 181, 181.3, item 11: the start scripts for the merge commit, written from the six templates of
this folder (rec_*.tpl.ps1) once the amendment that names the commit stands. Each place is filled: @@BUILD@@ the
full commit, @@C7@@ its first seven digits, @@AMEND@@ the amendment's number, @@TOOLS@@ the folder rec_tools beside
this one (check_fork_copy.py, check_f62.py, least_deadline.py, beds_read.py, R-S1's list), and @@DEADLINE@@ the
build's RECORD_DEADLINE_MIN, read here from the build's own sketch2sim/optim/record_check.py at the commit (git show,
read only; 179.8, item 8) and read again from the code folder by the dry and start scripts. The chains' deadlines
are not written here: each chain script asks the build's own least_deadline_min when it runs. Nothing is started.
The new files must not exist; LF, ASCII only; no place may stay unfilled.
Usage: python -I make_rec_set.py <this template folder> <out folder> <full commit> <amendment> <repository>
Writes rec_sec_chain_<c7>.ps1, rec_sec_eval_<c7>.ps1, rec_whole_chain_<c7>.ps1, rec_whole_search_dry_<c7>.ps1,
rec_whole_search_start_<c7>.ps1 and rec_whole_record_check_<c7>.ps1 in the out folder."""

import pathlib
import re
import subprocess
import sys

tpl = pathlib.Path(sys.argv[1]).resolve()
out = pathlib.Path(sys.argv[2])
commit, amendment, repo = sys.argv[3], sys.argv[4], sys.argv[5]
assert re.fullmatch(r"[0-9a-f]{40}", commit), commit
assert re.fullmatch(r"[0-9]{3}", amendment), amendment
assert out.is_dir(), out
tools = tpl.parent / "rec_tools"
for need in ("check_fork_copy.py", "check_f62.py", "least_deadline.py", "beds_read.py", "r_s1_fork62_list.json"):
    assert (tools / need).is_file(), need
tools_text = str(tools)
assert re.fullmatch(r"[A-Za-z]:[A-Za-z0-9_.~:" + chr(92) + chr(92) + "-]+", tools_text), tools_text
kind = subprocess.run(["git", "-C", repo, "cat-file", "-t", commit], check=True, capture_output=True).stdout.decode("ascii").strip()
assert kind == "commit", kind
code = subprocess.run(["git", "-C", repo, "show", commit + ":sketch2sim/optim/record_check.py"],
                      check=True, capture_output=True).stdout.decode("utf-8")
found = re.findall(r"(?m)^RECORD_DEADLINE_MIN = ([0-9]+)[.]0[ ]*$", code)
assert len(found) == 1, ("RECORD_DEADLINE_MIN lines", found)
deadline = found[0]
assert re.fullmatch(r"[0-9]{3,4}", deadline), deadline
c7 = commit[:7]
print("RECORD_DEADLINE_MIN at", c7, "=", deadline + ".0 (the build's own record_check.py)")
print("tools:", tools_text)
places = {"@@BUILD@@": commit, "@@C7@@": c7, "@@AMEND@@": amendment, "@@TOOLS@@": tools_text, "@@DEADLINE@@": deadline}
names = ["rec_sec_chain", "rec_sec_eval", "rec_whole_chain", "rec_whole_search_dry", "rec_whole_search_start", "rec_whole_record_check"]
for stem in names:
    src = tpl / (stem + ".tpl.ps1")
    dst = out / (stem + "_" + c7 + ".ps1")
    assert not dst.exists(), dst
    text = src.read_bytes().decode("ascii")
    assert chr(13) not in text, src.name
    counts = {}
    for key, value in places.items():
        counts[key] = text.count(key)
        text = text.replace(key, value)
    assert "@@" not in text, (src.name, "a place stays")
    assert counts["@@BUILD@@"] >= 1, (src.name, "no build")
    dst.write_bytes(text.encode("ascii"))
    print(dst.name, ":", ", ".join(f"{k.strip('@')} {n}" for k, n in counts.items() if n))
