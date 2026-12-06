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
    FB = "FAILS: no fallback of A1, A2 or A3"
    LV = "FAILS: level L4, or L2 with the stop rule solve_budget"
    expect = {
        "m1_l4_ok": (["L3, whole: converged_rows_with_three_objectives 61; exit 0; phases_with_rows [backbone, densify, init, "
                      "screening]; search named (not shown); stop_rule solve_budget",
                      "rows by phase (194.2, item 9): base 1, screening 7, init 21, backbone 23, densify 13",
                      "searched variables 2 (A1's count)", "active variables 2 (A2's count",
                      "agent A1: calls 1, tries 1, live tries 1, accepted on try {1=1, 2=0, 3=0}",
                      "fallbacks of an agent, by reason: none",
                      "The level is L4: the search stopped by its rule `solve_budget` at 65 rows (base 1, screening 7, init 21, "
                      "backbone 23, densify 13)",
                      "A1 marks 2 variables as searched and A2 keeps 2; A1 1 call(s), accepted at try 1, fallbacks 0;"], 0),
        "m2_stop_search": (["FAILS: the chain's end line: exit 0"], 0),
        "m3_no_end": (["A START LINE WITH NO END LINE"], 0),
        "m4_interrupt": (["FAILS: every line of status.jsonl holds exit_code 0"], 0),
        "m5_exit6": (["FAILS: the chain's log keeps no marker"], 0),
        "m6_refused": (["FAILS: the chain's end line: exit 0"], 0),
        "m7_line_differs": (["FAILS: the line as 191.4, item 5 gives it"], 0),
        "m8_front_not_verified": (["FAILS: evidence.L4.front_verification verified_front", LV], 0),
        "m9_prompt_hits": (["FAILS: every line of status.jsonl holds exit_code 0"], 0),
        "m10_l2_budget_ok": (["holds: level L4, or L2 with", "rows by phase (194.2, item 9): base 1, screening 7, init 39, "
                              "backbone 18, densify 0", "backbone run 4: reason solve_budget, calls 0"], 0),
        "m11_l2_nine_converged": ([LV, "converged rows with three objectives 9"], 0),
        "m12_l2_no_backbone": ([LV, "searched variables 7 (A1's count)", "active variables 7 (A2's count", "backbone runs: 0"], 0),
        "m13_a3_fallback": ([FB, "FAILS: evidence.L4.a3_source llm", "A3: deadline 1",
                             "A3's outcome: source fallback, fallback_reason deadline, tries 3",
                             "A3 1 call(s), accepted at no try, fallbacks 1 (deadline 1)",
                             "in an error's cause. ENDED OTHERWISE (194.2, item 7): it fails: evidence.L4.a3_source llm (195.2, "
                             "item 3); no fallback of A1"], 0),
        "m14_a1_fallback": ([FB, "A1: llm_error 1", "fallbacks A1 1, A2 0, A3 0"], 0),
        "m15_l2_stop_null": ([LV, "the stop rule as it stands: level.json's null, the summary's null; each backbone run's reason: "
                              "run 1 call_limit, run 2 no_eligible_converged_start",
                              "The level is L2: the search ended with the stop rule null at 38 rows",
                              "The stop rule as it stands: `null`; each backbone run's reason: run 1 `call_limit`, run 2 "
                              "`no_eligible_converged_start`."], 0),
        "m16_agents_summary_error": ([FB, "the summary's error: given (not shown)", "fallbacks A1 null, A2 null, A3 null"], 0),
        "m17_a2_fallback": ([FB, "a2_fallback rejected_3", "A2: rejected_3 1", "E4 (A2's choice): source fallback"], 0),
        "m18_a4_fallback_beside": (["BESIDE THE VERDICT, for the advising session: a fallback of an agent other than A1, A2 and A3",
                                    "A4: deadline 1", "in an error's cause. Beside the verdict: a fallback of A4: deadline 1."], 0),
        "m19_no_audit_line": (["FAILS: every line of status.jsonl holds exit_code 0, from checks to audit"], 0),
    }
    ended_as = {"m1_l4_ok", "m10_l2_budget_ok", "m18_a4_fallback_beside"}
    fails = 0
    for name in sorted(expect):
        r = subprocess.run([py, "-I", reader, os.path.join(mocks, name), "--stand-in"], capture_output=True, text=True)
        text = r.stdout + r.stderr
        want, code = expect[name]
        held = [m for m in marks if m and m in text]
        missing = [w for w in want if w not in text]
        verdicts = [ln for ln in text.splitlines() if ln.startswith("VERDICT: ")]
        right = ("VERDICT: ENDED AS 194.2, ITEM 6, WITH 195.2, ITEMS 2 AND 3, SAYS" if name in ended_as
                 else "VERDICT: ENDED OTHERWISE (194.2, item 7; 195.2, item 5)")
        # the ends of 194.2, item 6, with 195.2, alone say ENDED AS; every other folder says ENDED OTHERWISE, once
        ok = not missing and r.returncode == code and not held and len(verdicts) == 1 and verdicts[0].startswith(right)
        fails += not ok
        log.append("===== " + name + ": " + ("as meant" if ok else "NOT AS MEANT") + " (exit " + str(r.returncode)
                   + "; a stand-in value in the output: " + (", ".join(held) if held else "none")
                   + ("; lines not found: " + " | ".join(missing) if missing else "") + ")")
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
