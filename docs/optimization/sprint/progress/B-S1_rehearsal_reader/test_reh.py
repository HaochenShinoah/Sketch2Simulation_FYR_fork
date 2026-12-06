"""B-S1: the test of rehearsal_read.py on the stand-in folders of make_mocks_reh.py, and of its path check on the text
of paths alone (each path of the clean copy with --check-path-only, so that nothing there is read).
Usage: python -I test_reh.py <reader> <mock builder> <new mocks folder> <output file>"""
import hashlib
import os
import platform
import subprocess
import sys

BS = chr(92)
NL = chr(10)


def tree_hash(root):
    h = hashlib.sha256()
    for d, _, files in sorted(os.walk(root)):
        for f in sorted(files):
            p = os.path.join(d, f)
            h.update(os.path.relpath(p, root).encode() + b"=" + hashlib.sha256(open(p, "rb").read()).digest())
    return h.hexdigest()


def main():
    reader, builder, mocks, out = sys.argv[1:5]
    py = sys.executable
    r = subprocess.run([py, "-I", builder, mocks], capture_output=True, text=True)
    assert r.returncode == 0, r.stderr
    log = [r.stdout.strip()]
    before = tree_hash(mocks)
    marks = ["SECRET", "987654321", "918273", "1.23456789", "81450c5552cd", platform.node()]
    expect = {
        "m1_l4_ok": ("VERDICT: ENDED AS 191.4, ITEM 6 SAYS", 0),
        "m2_stop_search": ("VERDICT: ENDED OTHERWISE", 0),
        "m3_no_end": ("A START LINE WITH NO END LINE", 0),
        "m4_interrupt": ("VERDICT: ENDED OTHERWISE", 0),
        "m5_exit6": ("FAILS: the chain's log keeps no marker", 0),
        "m6_refused": ("VERDICT: ENDED OTHERWISE", 0),
        "m7_line_differs": ("FAILS: the line as 191.4, item 5 gives it", 0),
        "m8_front_not_verified": ("FAILS: front_verification verified_front", 0),
        "m9_prompt_hits": ("VERDICT: ENDED OTHERWISE", 0),
    }
    fails = 0
    for name in sorted(expect):
        r = subprocess.run([py, "-I", reader, os.path.join(mocks, name), "--stand-in"], capture_output=True, text=True)
        text = r.stdout + r.stderr
        want, code = expect[name]
        held = [m for m in marks if m and m in text]
        ok = want in text and r.returncode == code and not held
        # the clean end alone may say ENDED AS; every other folder says ENDED OTHERWISE
        if name != "m1_l4_ok" and "VERDICT: ENDED AS" in text:
            ok = False
        fails += not ok
        log.append("===== " + name + ": " + ("as meant" if ok else "NOT AS MEANT") + " (exit " + str(r.returncode)
                   + "; a stand-in value in the output: " + (", ".join(held) if held else "none") + ")")
        log.append(text.rstrip(NL))
    copy = BS.join(["C:", "work", "s2s_run"])
    paths = [
        ([copy + BS + "runs" + BS + "b_rehearsal_oracle3_1", "--check-path-only"], 0, "the rehearsal's run folder of machine B"),
        (["C:/work/s2s_run/runs/b_rehearsal_oracle3_2", "--check-path-only"], 0, "the rehearsal's run folder of machine B"),
        (["c:" + BS + "WORK" + BS + "S2S_RUN" + BS + "RUNS" + BS + "B_REHEARSAL_ORACLE3_1", "--check-path-only"], 0, "the rehearsal's run folder of machine B"),
        ([copy + BS + "runs" + BS + "a_rehearsal_oracle3_1", "--check-path-only"], 2, "not read"),
        ([copy + BS + "runs" + BS + "b_rehearsal_oracle3_1x", "--check-path-only"], 2, "not read"),
        ([copy + BS + "runs" + BS + "b_rehearsal_oracle3_", "--check-path-only"], 2, "not read"),
        ([copy + BS + "runs" + BS + "b_rehearsal_oracle3_1" + BS + ".." + BS + "c_test_1", "--check-path-only"], 2, "not read"),
        ([copy + BS + "runs" + BS + "b_rehearsal_oracle3_1", "--stand-in", "--check-path-only"], 2, "not read"),
        ([copy, "--check-path-only"], 2, "not read"),
        ([copy + BS + "logs" + BS + "notes_B", "--check-path-only"], 2, "not read"),
        ([os.path.join(mocks, "m1_l4_ok")], 2, "a stand-in needs --stand-in"),
        ([BS.join(["C:", "work", "elsewhere"]), "--stand-in", "--check-path-only"], 2, "under the system's temporary folder alone"),
        ([os.path.join(mocks, "m1_l4_ok"), "--stand-in", "--check-path-only"], 0, "a stand-in folder"),
    ]
    log.append("===== the path check, on the text of each path alone")
    for args, code, want in paths:
        r = subprocess.run([py, "-I", reader] + args, capture_output=True, text=True)
        ok = r.returncode == code and want in r.stdout
        fails += not ok
        shown = [a.replace(mocks, "<mocks>") for a in args]
        log.append(("as meant" if ok else "NOT AS MEANT") + ": " + " ".join(shown) + " -> exit " + str(r.returncode) + ": "
                   + r.stdout.strip().replace(NL, " | "))
    after = tree_hash(mocks)
    log.append("the stand-in folders unchanged by the reader: " + ("yes" if before == after else "NO"))
    fails += before != after
    log.append("cases not as meant: " + str(fails))
    with open(out, "w", encoding="ascii", errors="replace", newline="") as f:
        f.write(NL.join(log) + NL)
    print("cases not as meant: " + str(fails))


if __name__ == "__main__":
    main()
