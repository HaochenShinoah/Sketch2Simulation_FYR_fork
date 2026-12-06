"""B-S1, amendment 191, 191.4, items 6 to 8 (191.6, item 1), with amendment 194, 194.2, items 6 and 9, and amendment
195, 195.2, items 2 to 5, and 195.3, item 3: the reader of machine B's rehearsal of Oracle 3.
It reads the rehearsal's own run folder alone (C:/work/s2s_run/runs/b_rehearsal_oracle3_1, or _2 where a second
rehearsal is ruled) and no other path of the copy (191.4, item 7; 186.2, item 7); it writes nothing. It prints labels,
exit codes, times, minutes, counts and the level; never a point's value, an error's text, a prompt, a path of an input,
a process id, a variable's name or a hash but the commit's.
What it reads, each under the run folder: run_case_command.json, status.jsonl, run_case_log.jsonl, level.json,
stop_record_public.json (of stop_record.json only whether it stands and parses), the count lines and the result line
of prompt_audit.txt, the counts of the audit of the test case's names (audit/no_<CASE>_audit.json),
use_beside_limits.json, and, in the search folder that level.json names: paper_summary.json (its counts and labels; its
key use_beside_limits, the rows by phase; its key agents, each agent's calls, tries and fallbacks by reason and each
one's outcome), search.json (the count of E4's active variables, A2's kept ones, and each backbone run's reason and
calls), and the search's run_manifest.json two folders above it (the launcher's initial design: A1's count of searched
variables). It also counts the AspenHysys.exe processes now (the process list, no path of the copy). The copy's
logs/notes_B is not read: whether a marker stands there, the copy's git status after the run, and the chain's last line
and $LASTEXITCODE in the window are Haochen's checks by hand (194.2, item 6); the chain's log says where the chain
removed or kept its marker.
Last: the end conditions of 194.2, item 6, as 195.2, items 2 and 3, sharpen them, and a draft of machine B's row of
REHEARSALS.md (191.4, item 8; 195.4, item 1: in B-S1's note), its cells from the records; B-S1 writes the cells marked
<B-S1>.
Usage: python -I rehearsal_read.py <run folder> [--stand-in] [--check-path-only]
--stand-in: a stand-in folder for a test, under the system's temporary folder alone.
--check-path-only: the verdict on the path's text alone; nothing is read."""
import datetime as dt
import json
import os
import platform
import subprocess
import sys
import tempfile

BS = chr(92)
TAG = "81450c5552cd148f37bfb8d2e71cdc7b955daeab"
COPY = BS.join(["C:", "work", "s2s_run"])
RUNS = BS.join([COPY, "runs"])
NAME = "b_rehearsal_oracle3_"
LINE = ("--kind development --case oracle3 --image docs/optimization/sprint/dev_cases/oracle3/oracle3_clean.png"
        " --workbook docs/optimization/sprint/dev_cases/oracle3/setting_oracle3.xlsx"
        " --answers docs/optimization/sprint/dev_cases/oracle3/answers.json"
        " --source-sheet docs/optimization/sprint/dev_cases/oracle3/source.json --run-folder runs/{RUN}"
        " --marker logs/notes_B/HYSYS_IN_USE_rehearsal.md --deadline-min 2160 --agents on --live-llm"
        " --cards basis,reviewer --free-rounds on --stop-after search --solve-budget 65 --morris-r 4 --backbone-evals 6")
EXITS = {0: "done", 2: "refused", 3: "a check failed", 4: "a stage stopped", 5: "a HYSYS stage could not start",
         6: "a new AspenHysys.exe not ended", 7: "the audit did not end with 0", 8: "the chain's own error"}
SAFE = set("abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789_.,:-/ " + BS)
MISSING, UNREADABLE = "<missing>", "<unreadable>"


def fold(p):
    return os.path.normcase(os.path.abspath(p))


def path_verdict(arg, stand_in):
    """(allowed, why), by the path's text alone before any access; a stand-in's real path is checked after."""
    a, copy, base = fold(arg), fold(COPY), fold(RUNS + BS + NAME)
    if a == copy or a.startswith(copy + BS):
        if a.startswith(base) and a[len(base):].isdigit() and not stand_in:
            return True, "the rehearsal's run folder of machine B (191.4, items 5 and 7)"
        return False, "a path of the clean copy that is not the rehearsal's run folder of machine B, or a stand-in there: not read (191.4, item 7; 186.2, item 7)"
    if not stand_in:
        return False, "not the rehearsal's run folder of machine B; a stand-in needs --stand-in"
    tmps = {fold(tempfile.gettempdir()), os.path.normcase(os.path.realpath(tempfile.gettempdir()))}
    if not any(a.startswith(t + BS) for t in tmps):
        return False, "a stand-in lies under the system's temporary folder alone"
    real = os.path.normcase(os.path.realpath(arg))
    if not any(real.startswith(t + BS) for t in tmps):
        return False, "a stand-in lies under the system's temporary folder alone (its real path)"
    return True, "a stand-in folder under the system's temporary folder"


def lab(v, n=80):
    """A label, a number or a flag as it stands; any other text as <not shown>."""
    if v is None:
        return "null"
    if isinstance(v, bool):
        return "true" if v else "false"
    if isinstance(v, int):
        return str(v)
    if isinstance(v, float):
        return "%.2f" % v
    if isinstance(v, str) and 0 < len(v) <= n and set(v) <= SAFE:
        return v
    return "<not shown>"


def labs(v):
    return "[" + ", ".join(lab(x) for x in v) + "]" if isinstance(v, list) else lab(v)


def short(h):
    return h[:4] + " " + h[4:8] if isinstance(h, str) and len(h) >= 8 and all(c in "0123456789abcdef" for c in h) else "<not shown>"


def read_json(folder, rel):
    p = os.path.join(folder, *rel.split("/"))
    if not os.path.isfile(p):
        return MISSING
    try:
        with open(p, encoding="utf-8") as f:
            return json.load(f)
    except (OSError, ValueError):
        return UNREADABLE


def read_jsonl(folder, rel):
    p = os.path.join(folder, *rel.split("/"))
    if not os.path.isfile(p):
        return None, 0
    rows, bad = [], 0
    with open(p, encoding="utf-8", errors="replace") as f:
        for ln in f.read().splitlines():
            if not ln.strip():
                continue
            try:
                o = json.loads(ln)
            except ValueError:
                bad += 1
                continue
            if isinstance(o, dict):
                rows.append(o)
            else:
                bad += 1
    return rows, bad


def when(s):
    if not isinstance(s, str):
        return None
    for fmt in ("%Y-%m-%dT%H:%M:%S.%fZ", "%Y-%m-%dT%H:%M:%SZ"):
        try:
            return dt.datetime.strptime(s, fmt)
        except ValueError:
            pass
    try:
        t = dt.datetime.fromisoformat(s)
    except ValueError:
        return None
    return t.astimezone(dt.timezone.utc).replace(tzinfo=None) if t.tzinfo else t


def stamp(t):
    return t.strftime("%Y-%m-%d %H:%M:%S") if t else "<no time>"


def hms(t):
    return t.strftime("%H:%M:%S") if t else "<no time>"


def text_ok(s, n=200):
    """A fixed text of the chain (a result line): letters, digits, spaces and , ' - _ . : ( ) alone; else <not shown>."""
    return s if isinstance(s, str) and 0 < len(s) <= n and all(c.isascii() and (c.isalnum() or c in " ,'-_.:()") for c in s) else "<not shown>"


def mins(a, b):
    return "%.1f min" % ((b - a).total_seconds() / 60) if a and b else "<no minutes>"


def smin(s):
    return "%.1f min" % (s / 60) if isinstance(s, (int, float)) and not isinstance(s, bool) else lab(s)


def int_dict(d):
    """A mapping of labels to whole numbers, as k=v; else <not shown>."""
    if isinstance(d, dict) and all(isinstance(v, int) and not isinstance(v, bool) and lab(k) == k for k, v in d.items()):
        return "{" + ", ".join(k + "=" + str(v) for k, v in sorted(d.items())) + "}"
    return "<not shown>"


def main():
    args = sys.argv[1:]
    flags = [a for a in args if a.startswith("--")]
    pos = [a for a in args if not a.startswith("--")]
    if len(pos) != 1 or not set(flags) <= {"--stand-in", "--check-path-only"}:
        raise SystemExit(__doc__.split("Usage: ")[1])
    stand_in = "--stand-in" in flags
    ok, why = path_verdict(pos[0], stand_in)
    print("the path: " + why)
    if not ok:
        raise SystemExit(2)
    if "--check-path-only" in flags:
        return
    F = pos[0]
    if not os.path.isdir(F):
        print("the run folder does not stand: nothing to read")
        raise SystemExit(2)
    run = os.path.basename(os.path.normpath(F)) if not stand_in else NAME + "1"
    print("the run folder's name: " + (lab(run) if not stand_in else "a stand-in (read as " + run + ")"))
    top = sorted(os.listdir(F))
    print("its entries: " + str(len(top)) + " (" + ", ".join(lab(e) if not e.startswith("no_") else "<not shown>" for e in top) + ")")

    # 1. the command
    print("== the command (run_case_command.json)")
    cmd = read_json(F, "run_case_command.json")
    line_ok, commit_ok, started = False, False, None
    if not isinstance(cmd, dict):
        print("run_case_command.json: " + (cmd if isinstance(cmd, str) else "not an object"))
        cmd = {}
    else:
        for k in ("kind", "case", "book", "agents", "live_llm", "free_rounds", "drawing_to_builder", "web", "stop_after",
                  "search_only", "deadline_min", "fake"):
            print(k + ": " + lab(cmd.get(k)))
        print("cards: " + labs(cmd.get("cards")) + "; stages: " + labs(cmd.get("stages")))
        print("remark: " + ("none" if cmd.get("remark") is None else lab(cmd.get("remark"))) + "; account: "
              + ("none" if cmd.get("account") is None else "given (not shown)") + "; fork_from: "
              + ("none" if cmd.get("fork_from") is None else "given (not shown)") + "; web_block: "
              + ("none" if cmd.get("web_block") is None else "given (not shown)"))
        inputs = cmd.get("inputs")
        print("inputs: " + (", ".join(lab(k) for k in sorted(inputs)) if isinstance(inputs, dict) else "<not shown>")
              + " (their paths and SHA-256 not shown)")
        commit = cmd.get("commit")
        commit_ok = commit == TAG
        print("commit: " + short(commit) + (" (the tag's commit; test-freeze, test-freeze-2)" if commit_ok else " (NOT the tag's commit)"))
        gs = cmd.get("git_status")
        if isinstance(gs, str):
            lines = [x for x in gs.splitlines() if x.strip()]
            parts = []
            for x in lines:
                code = x[:2] if x[:2].strip(" ?MADRCU!") == "" else "<code not shown>"
                ext = os.path.splitext(x.rstrip().rstrip("/"))[1]
                parts.append(code + " " + (ext if lab(ext, 8) == ext and ext else "<no extension or not shown>"))
            print("git status at the start: " + str(len(lines)) + " line(s)" + (": " + "; ".join(parts) if parts else ""))
        else:
            print("git status at the start: " + lab(gs))
        print("the record's machine is this machine: " + ("yes" if cmd.get("machine") == platform.node() else "no")
              + " (the name not shown)")
        pkg = cmd.get("sketch2sim_file")
        print("the package file lies in the clean copy: " + ("yes" if isinstance(pkg, str) and fold(pkg).startswith(fold(COPY) + BS) else "no")
              + " (the path not shown)")
        started = when(cmd.get("started"))
        print("started: " + stamp(started) + " UTC")
        want = LINE.replace("{RUN}", run).replace("/", BS).split(" ")
        got = cmd.get("argv")
        if isinstance(got, list) and got == want:
            line_ok = True
            print("the line: as 191.4, item 5 gives it, token for token (" + str(len(want)) + " tokens)")
        elif isinstance(got, list):
            print("the line: NOT as 191.4, item 5 gives it: " + str(len(got)) + " tokens, 191.4's " + str(len(want)))
            for i in range(max(len(got), len(want))):
                g = got[i] if i < len(got) else None
                w = want[i] if i < len(want) else None
                if g != w:
                    hide = i > 0 and got[i - 1] == "--account"
                    print("  token " + str(i + 1) + ": typed " + ("nothing" if g is None else "<not shown>" if hide else lab(g, 160))
                          + "; 191.4 gives " + (w if w is not None else "nothing"))
        else:
            print("the line: argv " + lab(got))

    # 2. the stages
    print("== the stages (status.jsonl)")
    st, bad = read_jsonl(F, "status.jsonl")
    if st is None:
        print("status.jsonl: missing")
        st = []
    for s in st:
        a, b = when(s.get("start")), when(s.get("end"))
        extra = "".join("; " + k + " " + lab(s.get(k)) for k in ("loader_exit", "reviewer_exit", "open_book_audit_exit",
                                                                 "reviewer_interrupted") if k in s)
        if "verify_wait_s" in s:
            extra += "; the cold verification's wait " + smin(s.get("verify_wait_s"))
        print(lab(s.get("stage")) + ": exit " + lab(s.get("exit_code")) + ", " + lab(s.get("mode")) + ", "
              + hms(a) + " to " + hms(b) + " (" + mins(a, b) + "), deadline " + smin(s.get("deadline_s"))
              + ", timed out " + lab(s.get("timed_out")) + ", child started " + lab(s.get("child_started"))
              + ", interrupted " + lab(s.get("interrupted", False)) + ", run id " + ("given" if s.get("run_id") else "none") + extra)
    if bad:
        print("lines that are not an object: " + str(bad))

    # 3. the chain's log
    print("== the chain's log (run_case_log.jsonl)")
    lg, bad = read_jsonl(F, "run_case_log.jsonl")
    if lg is None:
        print("run_case_log.jsonl: missing")
        lg = []
    end, last_start, last_end = None, -1, -1
    removed, kept, others = [], [], {}
    for i, e in enumerate(lg):
        ev, t = e.get("event"), hms(when(e.get("utc")))
        if ev == "start":
            last_start = i
            print("start at " + t + ": kind " + lab(e.get("kind")) + ", case " + lab(e.get("case")) + ", search_only "
                  + lab(e.get("search_only")))
        elif ev == "census":
            print("census " + lab(e.get("when")) + " " + lab(e.get("stage")) + " at " + t + ": listed "
                  + str(len(e.get("listed") or [])) + ", running " + str(len(e.get("running") or [])) + ", ended "
                  + str(len(e.get("ended") or [])) + ", unreadable " + str(len(e.get("unreadable") or []))
                  + ", may start " + lab(e.get("may_start")) + ", error " + ("none" if e.get("error") is None else "given (not shown)"))
        elif ev in ("ended", "not_ended"):
            print(ev + " after " + lab(e.get("stage")) + " at " + t + ": a process (its id and the reason not shown)")
        elif ev == "marker_removed":
            removed.append(lab(e.get("stage")))
            print("the marker removed after " + lab(e.get("stage")) + " at " + t)
        elif ev == "marker_kept":
            kept.append(lab(e.get("stage")))
            print("THE MARKER KEPT after " + lab(e.get("stage")) + " at " + t + " (the reason not shown)")
        elif ev in ("child_not_started", "reviewer_not_started", "census_after_failed", "census_after_interrupted",
                    "record_interrupted"):
            print(ev + ": " + lab(e.get("stage")) + " at " + t + " (the reason not shown)")
        elif ev == "refused":
            print("refused at " + t + " (the text not shown)")
        elif ev == "interrupted":
            print("interrupted at " + lab(e.get("at")) + ", " + t)
        elif ev in ("audit_failed", "prompt_audit_failed", "level_failed", "use_record_failed"):
            print(ev + " at " + t + ": " + lab(e.get("error")))
        elif ev == "stage_deadline":
            print("the deadline of " + lab(e.get("stage")) + ": " + smin(e.get("deadline_s")))
        elif ev == "search_wait":
            print("the search's wait: deadline " + smin(e.get("deadline_s")) + ", grace " + smin(e.get("grace_s"))
                  + ", whole " + smin(e.get("wait_s")))
        elif ev == "fork_copied":
            print("the fork copied: copy equal " + lab(e.get("copy_equal")) + " (the source not shown)")
        elif ev == "end":
            last_end, end = i, e
            att = e.get("attempt") if isinstance(e.get("attempt"), dict) else {}
            x = e.get("exit")
            print("END at " + t + ": exit " + lab(x) + (" (" + EXITS[x] + ")" if x in EXITS else "")
                  + ("; interrupted at " + lab(e.get("interrupted")) if e.get("interrupted") else "")
                  + "; the attempt counts " + lab(att.get("counts")) + "; HYSYS stages " + labs(att.get("hysys_stages")))
        else:
            others[lab(ev)] = others.get(lab(ev), 0) + 1
    for k, n in sorted(others.items()):
        print(k + ": " + str(n) + " line(s)")
    if bad:
        print("lines that are not an object: " + str(bad))
    if last_start > last_end:
        print("A START LINE WITH NO END LINE AFTER IT: the command still runs, or it ended without its records (an exit 1, or ended from outside)")
    ended_at = when(end.get("utc")) if end else (when(st[-1].get("end")) if st else None)

    # 4. the level
    print("== the level (level.json)")
    lv = read_json(F, "level.json")
    level, fv, ev4, ev3, att = None, None, {}, {}, {}
    if not isinstance(lv, dict):
        print("level.json: " + (lv if isinstance(lv, str) else "not an object"))
    else:
        level = lv.get("level")
        evd = lv.get("evidence") if isinstance(lv.get("evidence"), dict) else {}
        att = lv.get("attempt") if isinstance(lv.get("attempt"), dict) else {}
        print("level: " + lab(level))
        print("prompt_audit_result: " + text_ok(lv.get("prompt_audit_result")))
        print("attempt: counts " + lab(att.get("counts")) + ", exit " + lab(att.get("exit")) + ", interrupted "
              + lab(att.get("interrupted")) + ", HYSYS stages " + labs(att.get("hysys_stages")))
        rid = evd.get("run_ids") if isinstance(evd.get("run_ids"), dict) else {}
        print("run ids given for: " + ", ".join(lab(k) for k, v in rid.items() if v) + " (the ids not shown)")
        e1 = evd.get("L1") if isinstance(evd.get("L1"), dict) else {}
        if e1:
            print("L1: fork .hsc files " + str(len(e1.get("fork_hsc") or [])) + " (names not shown), D0's read-back matches the basis block "
                  + lab(e1.get("d0_read_back_matches_the_basis_block")) + ", exits " + int_dict(e1.get("exit")))
        e2 = evd.get("L2") if isinstance(evd.get("L2"), dict) else {}
        if e2:
            print("L2: accepted " + lab(e2.get("accepted")) + ", searchable " + lab(e2.get("searchable")) + ", base "
                  + lab(e2.get("base")) + ", exits " + int_dict(e2.get("exit")))
        ev3 = evd.get("L3") if isinstance(evd.get("L3"), dict) else {}
        if ev3:  # 195.2, item 4: evidence.L3 whole
            print("L3, whole: " + "; ".join(lab(k) + " " + ("named (not shown)" if k == "search" else labs(v)) for k, v in sorted(ev3.items())))
        ev4 = evd.get("L4") if isinstance(evd.get("L4"), dict) else {}
        if ev4:
            fv = ev4.get("front_verification")
            print("L4: front_verification " + lab(fv) + ", verified points " + lab(ev4.get("verified_points"))
                  + ", pareto_front.json " + lab(ev4.get("pareto_front.json")) + ", A3's source " + lab(ev4.get("a3_source")))

    # 5. the stop record
    print("== the stop record")
    sp = read_json(F, "stop_record_public.json")
    stop = None
    if sp == MISSING:
        print("stop_record_public.json: none (no stop record)")
    elif isinstance(sp, dict):
        stop = [lab(sp.get(k), 120) for k in ("stage", "error_class", "code_file", "line")]
        print("stop_record_public.json: stage " + stop[0] + ", error class " + stop[1] + ", code file " + stop[2] + ", line " + stop[3])
    else:
        print("stop_record_public.json: " + (sp if isinstance(sp, str) else "not an object"))
    sf = read_json(F, "stop_record.json")
    print("stop_record.json: " + ("missing" if sf == MISSING else "stands and parses as an object (its text not read out)"
                                  if isinstance(sf, dict) else "stands but does not parse as an object"))

    # 6. the prompt audit
    print("== the prompt audit (prompt_audit.txt: its count lines and its result line)")
    pa = os.path.join(F, "prompt_audit.txt")
    result = None
    if os.path.isfile(pa):
        with open(pa, encoding="utf-8", errors="replace") as f:
            for ln in f.read().splitlines():
                head, _, n = ln.rpartition(": ")
                if ln.startswith("hits") and n.isdigit() and all(c.isalpha() or c in " ,'" for c in head):
                    print(ln)
                elif ln.startswith("result: "):
                    result = ln
        print(text_ok(result) if result else "no result line")
    else:
        print("prompt_audit.txt: missing")

    # 7. the audit of the test case's names
    print("== the audit of the test case's names (audit/no_<CASE>_audit.json)")
    ad = os.path.join(F, "audit")
    hits = None
    found = sorted(n for n in os.listdir(ad) if n.startswith("no_") and n.endswith("_audit.json")) if os.path.isdir(ad) else []
    if not found:
        print("no audit file")
    for n in found:
        au = read_json(F, "audit/" + n)
        if isinstance(au, dict):
            hits = au.get("hits")
            print("hits " + lab(hits) + " (import " + str(len(au.get("import_hits") or [])) + ", string "
                  + str(len(au.get("string_hits") or [])) + "); the code commit is the tag's: "
                  + ("yes" if au.get("code_commit") == TAG else "no") + "; untracked code files: "
                  + str(len(au.get("untracked_code_files") or [])))
        else:
            print("the audit file: " + (au if isinstance(au, str) else "not an object"))

    # 8. the minutes beside their caps
    print("== the minutes beside their caps (use_beside_limits.json)")
    ub = read_json(F, "use_beside_limits.json")
    if isinstance(ub, list):
        for u in ub:
            if isinstance(u, dict):
                print(lab(u.get("what")) + ": " + lab(u.get("use")) + " of " + lab(u.get("limit")) + " (given "
                      + lab(u.get("given")) + ") " + lab(u.get("unit")))
    else:
        print("use_beside_limits.json: " + (ub if isinstance(ub, str) else "not a list"))

    # 9. the search's summary
    print("== the search (paper_summary.json of the search folder that level.json names)")
    sd, ps = ev3.get("search") if isinstance(ev3, dict) else None, None
    if isinstance(sd, str) and sd and ".." not in sd.split("/") and not sd.startswith("/") and ":" not in sd:
        ps = read_json(F, sd + "/paper_summary.json")
    if not isinstance(ps, dict):
        print("paper_summary.json: " + ("no search folder named" if ps is None else ps if isinstance(ps, str) else "not an object"))
        ps = {}
    else:
        print(", ".join(k + " " + lab(ps.get(k)) for k in ("rows", "checks", "budget", "stop_rule", "exit", "restarts",
                                                           "front_size", "feasible", "sizing_failed")
                        if isinstance(ps.get(k), (int, str)) or ps.get(k) is None))
        fr = ps.get("front") if isinstance(ps.get("front"), dict) else {}
        print("front: verification " + lab(fr.get("verification")) + ", verified points " + lab(fr.get("verified_points"))
              + ", counts " + int_dict(fr.get("counts")))
        a4 = ps.get("a4") if isinstance(ps.get("a4"), dict) else None
        if a4 is None:
            print("A4: no summary")
        else:
            print("A4: " + ", ".join(k + " " + str(v) for k, v in sorted(a4.items())
                                     if isinstance(v, int) and not isinstance(v, bool)
                                     and k in ("triggers", "calls", "not_asked", "not_decided", "withheld", "restarts_by_a4", "restarts_by_g1"))
                  + "; " + ", ".join(k + " " + int_dict(v) for k, v in sorted(a4.items()) if isinstance(v, dict) and int_dict(v) != "<not shown>"))
        lgt = ps.get("light_gate") if isinstance(ps.get("light_gate"), dict) else {}
        print("the light gate: marker removed " + lab(lgt.get("marker_removed")) + ", protected files changed "
              + str(len(lgt.get("changed") or [])) + "; the crash drill " + ("none" if ps.get("crash_drill") is None else "given")
              + "; the code commit is the tag's: " + ("yes" if ps.get("code_commit") == TAG else "no") + ", code dirty "
              + lab(ps.get("code_dirty")))
    # 194.2, item 9: the rows by phase, and every use beside its limit, from the summary's key use_beside_limits
    phases, restarts_used = [], None
    ubl = ps.get("use_beside_limits")
    if isinstance(ubl, list):
        for u in ubl:
            if isinstance(u, dict):
                w = u.get("what")
                if isinstance(w, str) and w.startswith("search rows: "):
                    phases.append((w[len("search rows: "):], u.get("use")))
                if w == "HYSYS restarts of this invocation":
                    restarts_used = u.get("use")
                print("the summary's use beside its limit: " + lab(w) + ": " + lab(u.get("use")) + " of " + lab(u.get("limit"))
                      + " " + lab(u.get("unit")))
    else:
        print("the summary's use_beside_limits: " + ("missing" if ubl is None else "not a list"))
    print("rows by phase (194.2, item 9): " + (", ".join(lab(k) + " " + lab(v) for k, v in phases) or "none"))
    # 195.2, items 3 and 4: each agent's calls and outcome, and every fallback by reason (the key agents)
    fallback_lines, outcome_src, per, tot = [], {}, {}, {}
    ag = ps.get("agents") if isinstance(ps.get("agents"), dict) else None
    if ag is None:
        print("agents: no key agents in the summary")
    else:
        sm = ag.get("summary") if isinstance(ag.get("summary"), dict) else {}
        per = sm.get("agents") if isinstance(sm.get("agents"), dict) else {}
        for name in sorted(per):
            a = per[name] if isinstance(per[name], dict) else {}
            fb = a.get("fallbacks") if isinstance(a.get("fallbacks"), dict) else {}
            for reason, n in sorted(fb.items()):
                if isinstance(n, int) and not isinstance(n, bool) and n:
                    fallback_lines.append(lab(name) + ": " + lab(reason) + " " + str(n))
            print("agent " + lab(name) + ": calls " + lab(a.get("calls")) + ", tries " + lab(a.get("tries")) + ", live tries "
                  + lab(a.get("live_tries")) + ", accepted on try " + int_dict(a.get("accepted_on_try")) + ", try outcomes "
                  + int_dict(a.get("outcomes")) + ", records from the model " + lab(a.get("source_llm")) + ", fallbacks "
                  + int_dict(fb))
        tot = sm.get("totals") if isinstance(sm.get("totals"), dict) else {}
        print("the agents in all: calls " + lab(tot.get("calls")) + ", tries " + lab(tot.get("tries")) + ", fallbacks "
              + lab(tot.get("fallbacks")) + "; unreadable lines " + lab(sm.get("unreadable_lines"))
              + ("; the summary's error: given (not shown)" if "error" in sm else ""))
        oc = ag.get("outcomes") if isinstance(ag.get("outcomes"), dict) else {}
        for name in ("A1", "A2", "A3"):
            o = oc.get(name)
            if not isinstance(o, dict):
                print(name + "'s outcome: none")
                continue
            outcome_src[name] = o.get("source")
            extra = ""
            if name == "A2":
                rules = o.get("rules") if isinstance(o.get("rules"), dict) else {}
                extra = ("; a2_fallback " + lab(rules.get("a2_fallback")) + ", a2_not_called "
                         + ("given (not shown)" if rules.get("a2_not_called") else "none") + ", stored " + lab(o.get("stored")))
            if "not_run" in o:
                extra += "; not run (the text not shown)"
            if "error" in o:
                extra += "; an error (the text not shown)"
            print(name + "'s outcome: source " + lab(o.get("source")) + ", fallback_reason " + lab(o.get("fallback_reason"))
                  + ", tries " + lab(o.get("tries")) + extra)
    print("fallbacks of an agent, by reason: " + ("; ".join(fallback_lines) if fallback_lines else "none"))
    # 195.2, item 4: A1's count of searched variables (the launcher's initial design in the search's run manifest) and
    # A2's count of kept variables (E4's active variables in search.json); each backbone run's reason (backbone_runs)
    sd_ok = isinstance(sd, str) and sd and ".." not in sd.split("/") and not sd.startswith("/") and ":" not in sd
    parts = sd.split("/") if sd_ok else []
    searched, a2_kept, bruns = None, None, []
    mf = read_json(F, "/".join(parts[:-2]) + "/run_manifest.json") if len(parts) >= 3 and parts[-2] == "search" else None
    if isinstance(mf, dict) and isinstance(mf.get("invocations"), list):
        invs = [i for i in mf["invocations"] if isinstance(i, dict)]
        nd = [i for i in invs if not (isinstance(i.get("launcher"), dict) and i["launcher"].get("dry_run") is True)]
        la = nd[-1].get("launcher") if nd and isinstance(nd[-1].get("launcher"), dict) else {}
        des = la.get("initial_design") if isinstance(la.get("initial_design"), dict) else {}
        searched = des.get("searched")
        print("the search's run manifest: invocations " + str(len(invs)) + " (no dry run " + str(len(nd))
              + "); the last one's initial design: searched variables " + lab(searched) + " (A1's count), sobol_factor "
              + lab(des.get("value")) + ", start " + lab(des.get("start")) + ", by " + lab(des.get("by")))
    else:
        print("the search's run manifest: " + ("none: the search folder's path is not of the form <run>/search/<id>" if mf is None
                                                else "missing" if mf == MISSING else mf if isinstance(mf, str)
                                                else "no list of invocations"))
    sj = read_json(F, sd + "/search.json") if sd_ok else None
    if isinstance(sj, dict):
        e4 = sj.get("e4") if isinstance(sj.get("e4"), dict) else {}
        if isinstance(e4.get("active_variables"), list):
            a2_kept = len(e4["active_variables"])
        print("the search's search.json: E4 (A2's choice): source " + lab(e4.get("source")) + ", active variables "
              + lab(a2_kept) + " (A2's count; their names not shown)")
        br = sj.get("backbone_runs")
        if isinstance(br, list):
            bruns = [b for b in br if isinstance(b, dict)]
            for b in bruns:
                print("backbone run " + lab(b.get("backbone_run")) + ": reason " + lab(b.get("reason")) + ", calls "
                      + lab(b.get("objective_calls")) + ", n " + lab(b.get("n")) + ", model steps " + lab(b.get("model_steps")))
            print("backbone runs: " + str(len(bruns)))
        else:
            print("backbone_runs: " + ("none" if br is None else "not a list"))
    else:
        print("search.json: " + ("no search folder named" if sj is None else sj if isinstance(sj, str) else "not an object"))

    # 10. AspenHysys now
    print("== AspenHysys.exe now (the process list)")
    r = subprocess.run(["tasklist", "/FI", "IMAGENAME eq AspenHysys.exe", "/FO", "CSV", "/NH"], capture_output=True)
    hy = sum(1 for x in r.stdout.decode("mbcs", "replace").splitlines() if x.lower().startswith('"aspenhysys.exe"'))
    now = dt.datetime.now(dt.timezone.utc).strftime("%H:%M:%S")
    print("AspenHysys.exe processes at " + now + " UTC: " + str(hy))

    # 11. 194.2, item 6, with 195.2, items 2 and 3
    print("== 194.2, item 6, with 195.2, items 2 and 3, by the run folder's records and the process list")
    x = end.get("exit") if end else None
    status_ok = bool(st) and all(s.get("exit_code") == 0 for s in st) and st[0].get("stage") == "checks" and st[-1].get("stage") == "audit"
    ph = ev3.get("phases_with_rows") if isinstance(ev3.get("phases_with_rows"), list) else None
    conv = ev3.get("converged_rows_with_three_objectives")
    conv_ok = isinstance(conv, int) and not isinstance(conv, bool) and conv >= 10
    l2_end = level == "L2" and ev3.get("stop_rule") == "solve_budget" and ph is not None and sorted(ph) == ["backbone", "init", "screening"] and conv_ok
    tot_fb = tot.get("fallbacks")

    def fb_sum(n):  # an agent's fallbacks in the summary, all reasons; None where the summary has no such count
        a = per.get(n) if isinstance(per.get(n), dict) else {}
        fb = a.get("fallbacks")
        if not isinstance(fb, dict) or not all(isinstance(v, int) and not isinstance(v, bool) for v in fb.values()):
            return None
        return sum(fb.values())
    a13 = {n: fb_sum(n) for n in ("A1", "A2", "A3")}
    no_fallback = all(a13[n] == 0 and outcome_src.get(n) == "llm" for n in ("A1", "A2", "A3"))
    checks = [
        ("the chain's end line: exit 0", x == 0, "exit " + lab(x)),
        ("every line of status.jsonl holds exit_code 0, from checks to audit", status_ok,
         str(len(st)) + " lines, " + str(sum(1 for s in st if s.get("exit_code") == 0)) + " with exit_code 0, from "
         + (lab(st[0].get("stage")) + " to " + lab(st[-1].get("stage")) if st else "none")),
        ("level.json: evidence.L3.exit 0", ev3.get("exit") == 0, lab(ev3.get("exit"))),
        ("evidence.L4.front_verification verified_front", fv == "verified_front", lab(fv)),
        ("evidence.L4's key pareto_front.json true", (ev4 or {}).get("pareto_front.json") is True, lab((ev4 or {}).get("pareto_front.json"))),
        ("evidence.L4.a3_source llm (195.2, item 3)", (ev4 or {}).get("a3_source") == "llm", lab((ev4 or {}).get("a3_source"))),
        ("level L4, or L2 with the stop rule solve_budget, the phases with rows backbone, init and screening and nothing else, "
         "and at least 10 converged rows with three objectives (195.2, item 2)", level == "L4" or l2_end,
         "level " + lab(level) + "; stop rule " + lab(ev3.get("stop_rule")) + "; phases with rows " + labs(ph)
         + "; converged rows with three objectives " + lab(conv)),
        ("no fallback of A1, A2 or A3: each one's fallbacks in the summary 0 and each one's outcome from the model, source llm "
         "(195.2, item 3)", no_fallback,
         "fallbacks A1 " + lab(a13["A1"]) + ", A2 " + lab(a13["A2"]) + ", A3 " + lab(a13["A3"]) + ", of every agent in all (totals) "
         + lab(tot_fb) + "; sources A1 " + lab(outcome_src.get("A1")) + ", A2 " + lab(outcome_src.get("A2")) + ", A3 "
         + lab(outcome_src.get("A3")) + ("; " + "; ".join(fallback_lines) if fallback_lines else "")),
        ("no AspenHysys.exe now", hy == 0, str(hy) + " at " + now + " UTC"),
        ("the chain's log keeps no marker (no line marker_kept)", not kept,
         "kept after " + (", ".join(kept) or "none") + "; removed by the chain after " + (", ".join(removed) or "none")),
        ("the line as 191.4, item 5 gives it", line_ok, "yes" if line_ok else "no"),
        ("the tag's commit", commit_ok, "yes" if commit_ok else "no"),
    ]
    for what, good, val in checks:
        print(("holds: " if good else "FAILS: ") + what + " (" + val + ")")
    print("not read here (191.4, item 7), Haochen's checks by hand (194.2, item 6): the chain's last line and $LASTEXITCODE in "
          "the window say exit 0; no marker in the copy's logs/notes_B; the copy's git status --porcelain prints the one line "
          "(step 9 of the clean copy)")
    if all(g for _, g, _ in checks):
        print("VERDICT: ENDED AS 194.2, ITEM 6, WITH 195.2, ITEMS 2 AND 3, SAYS, by the run folder's records and the process "
              "list (with Haochen's three checks by hand)")
    else:
        print("VERDICT: ENDED OTHERWISE (194.2, item 7; 195.2, item 5): no test starts on machine B before B-S1 has read the "
              "folder and said so in its note; the advising session rules from the row")
        print("where the end is otherwise (195.2, item 4): the stop rule as it stands: level.json's " + lab(ev3.get("stop_rule"))
              + ", the summary's " + lab(ps.get("stop_rule")) + "; each backbone run's reason: "
              + (", ".join("run " + lab(b.get("backbone_run")) + " " + lab(b.get("reason")) for b in bruns) or "none"))
        if fallback_lines:
            print("a labelled fallback goes to the advising session (195.2, item 3), the agent and the reason code: " + "; ".join(fallback_lines))
    beside = [f for f in fallback_lines if f.split(":")[0] not in ("A1", "A2", "A3")]
    if beside:
        print("BESIDE THE VERDICT, for the advising session: a fallback of an agent other than A1, A2 and A3 (195.2, item 3, "
              "names those three): " + "; ".join(beside))

    # 12. the row
    print("== a draft of machine B's row of REHEARSALS.md (191.4, item 8); <B-S1> marks a cell B-S1 writes")
    image = next((cmd.get("argv")[i + 1] for i, t in enumerate(cmd.get("argv") or []) if t == "--image" and i + 1 < len(cmd.get("argv"))), "")
    case = cmd.get("case")
    case_cell = ("Oracle 3 (`oracle3`), clean rendering" if case == "oracle3" and str(image).endswith("_clean.png") else "<B-S1>")
    date_cell = (stamp(started)[:16] + " to " + stamp(ended_at)[11:16]) if started and ended_at else "<B-S1>"
    commit_cell = (short(TAG).replace(" ", "")[:7] + " (the tag's commit, `test-freeze` and `test-freeze-2`); `git status`: <B-S1>"
                   if commit_ok else "<B-S1>: NOT the tag's commit")
    kind_cell = ("191.4, item 5: the rehearsal line, every stage from `checks` to `search` (`--stop-after search`): `--agents on --live-llm"
                 " --cards basis,reviewer --free-rounds on --solve-budget 65 --morris-r 4 --backbone-evals 6 --deadline-min 2160`,"
                 " in a PowerShell window of its own" if line_ok else "<B-S1>: the line is not 191.4, item 5's")
    book_cell = "open" if cmd.get("web") else "closed"
    label_cell = "development run" + (', "' + lab(cmd.get("remark")) + '"' if cmd.get("remark") else "")
    if st and all(s.get("exit_code") == 0 or s.get("mode") == "copied" for s in st):
        stage_cell = "every stage with exit 0 (" + ", ".join("`" + lab(s.get("stage")) + "`" for s in st) + ")"
    else:
        stage_cell = "; ".join("`" + lab(s.get("stage")) + "` exit " + lab(s.get("exit_code"))
                               + (" (timed out)" if s.get("timed_out") else "") + (" (interrupted)" if s.get("interrupted") else "")
                               for s in st) or "no stage line"
    if end is None:
        fail_cell = ("no end line: the command still runs, or it ended without its records (an exit 1, or ended from outside); "
                     + ("no stop record" if stop is None else "`" + stop[0] + "`, `" + stop[1] + "`, `" + stop[2] + "` line " + stop[3]))
    elif stop is None and x != 0:
        fail_cell = ("no stop record; the chain's exit " + lab(x) + (" (" + EXITS[x] + ")" if x in EXITS else "")
                     + ("; interrupted at `" + lab(end.get("interrupted")) + "`" if end.get("interrupted") else "")
                     + "; the marker kept by the chain after " + (", ".join("`" + k + "`" for k in kept) or "none"))
    elif stop is None:
        def agent_text(n):
            a = per.get(n) if isinstance(per.get(n), dict) else {}
            acc = a.get("accepted_on_try") if isinstance(a.get("accepted_on_try"), dict) else {}
            first = next((k for k in sorted(acc) if isinstance(acc[k], int) and acc[k]), None)
            fb = a.get("fallbacks") if isinstance(a.get("fallbacks"), dict) else {}
            used = [lab(k) + " " + str(v) for k, v in sorted(fb.items()) if isinstance(v, int) and not isinstance(v, bool) and v]
            return (n + " " + lab(a.get("calls")) + " call(s), accepted " + ("at try " + lab(first) if first else "at no try")
                    + ", fallbacks " + lab(a13.get(n)) + (" (" + ", ".join(used) + ")" if used else ""))
        rule = ps.get("stop_rule")
        fail_cell = ("none (no stop record). The level is " + lab(level) + ": the search "
                     + ("stopped by its rule `" + lab(rule) + "`" if rule is not None else "ended with the stop rule null")
                     + " at " + lab(ps.get("rows")) + " rows (" + (", ".join(lab(k) + " " + lab(v) for k, v in phases) or "<B-S1>")
                     + "); the phases with rows " + labs(ph) + ", " + lab(conv) + " converged rows with three objectives; the front `"
                     + lab(fv) + "` (" + lab(ev4.get("verified_points") if ev4 else None) + " points), A3 from "
                     + lab(ev4.get("a3_source") if ev4 else None) + "; A1 marks " + lab(searched) + " variables as searched and A2 keeps "
                     + lab(a2_kept) + "; " + "; ".join(agent_text(n) for n in ("A1", "A2", "A3")) + "; A4 "
                     + lab((ps.get("a4") or {}).get("calls") if isinstance(ps.get("a4"), dict) else None) + " call(s); HYSYS restarts "
                     + lab(restarts_used) + "; the no-<CASE> audit " + lab(hits) + " hits; HYSYS in "
                     + (", ".join("`" + lab(h) + "`" for h in att.get("hysys_stages")) if isinstance(att.get("hysys_stages"), list) else "<B-S1>")
                     + "; AspenHysys.exe now " + str(hy) + ". The prompt audit: "
                     + (text_ok(result[8:]) if result else "no result line"))
    else:
        fail_cell = "`" + stop[0] + "`, `" + stop[1] + "`, `" + stop[2] + "` line " + stop[3] + "; the chain's exit " + lab(x)
    if not all(g for _, g, _ in checks):  # 195.2, item 4: where the end is otherwise
        fail_cell = fail_cell.rstrip(".") + (". ENDED OTHERWISE (194.2, item 7): it fails: " + "; ".join(w for w, g, _ in checks if not g)
                      + ". The stop rule as it stands: `" + lab(ev3.get("stop_rule")) + "`; each backbone run's reason: "
                      + (", ".join("run " + lab(b.get("backbone_run")) + " `" + lab(b.get("reason")) + "`" for b in bruns) or "none") + ".")
    if beside:
        fail_cell = fail_cell.rstrip(".") + ". Beside the verdict: a fallback of " + "; ".join(beside) + "."
    folder_cell = "`runs" + BS + run + "`"
    print("| " + " | ".join([date_cell, case_cell, "B", commit_cell, kind_cell, book_cell, label_cell, stage_cell, lab(level),
                             fail_cell, "none by B-S1 in code", folder_cell]) + " |")


if __name__ == "__main__":
    main()
