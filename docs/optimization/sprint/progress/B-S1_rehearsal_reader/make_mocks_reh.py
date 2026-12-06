"""B-S1: stand-in run folders for rehearsal_read.py (191.4, items 6 to 8). Every value, text, path, process id and hash
that the reader must never print is a marker (the word SECRET, the number 987654321, 0.918273645 or 1.23456789);
labels, exit codes, times, minutes and counts are as the chain writes them at the tag.
Usage: python -I make_mocks_reh.py <new folder under the system's temporary folder>"""
import copy
import json
import os
import platform
import sys

BS = chr(92)
TAG = "81450c5552cd148f37bfb8d2e71cdc7b955daeab"
LINE = ("--kind development --case oracle3 --image docs/optimization/sprint/dev_cases/oracle3/oracle3_clean.png"
        " --workbook docs/optimization/sprint/dev_cases/oracle3/setting_oracle3.xlsx"
        " --answers docs/optimization/sprint/dev_cases/oracle3/answers.json"
        " --source-sheet docs/optimization/sprint/dev_cases/oracle3/source.json --run-folder runs/b_rehearsal_oracle3_1"
        " --marker logs/notes_B/HYSYS_IN_USE_rehearsal.md --deadline-min 2160 --agents on --live-llm"
        " --cards basis,reviewer --free-rounds on --stop-after search --solve-budget 65 --morris-r 4 --backbone-evals 6")
STAGES = ["checks", "fork", "basis", "d0", "loop", "accept", "export", "dry_run", "search", "audit"]
HYSYS = ["fork", "d0", "loop", "accept", "search"]
PID = 987654321


def t(m, s=0):
    return "2026-12-06T10:%02d:%02d.123456Z" % (m, s)


def write(folder, rel, obj):
    p = os.path.join(folder, *rel.split("/"))
    os.makedirs(os.path.dirname(p), exist_ok=True)
    with open(p, "w", encoding="utf-8", newline="") as f:
        if isinstance(obj, str):
            f.write(obj)
        elif rel.endswith(".jsonl"):
            f.write("".join(json.dumps(x) + chr(10) for x in obj))
        else:
            json.dump(obj, f, indent=1)


def base():
    """The records of a run that ends as 191.4, item 6 says."""
    cmd = {
        "argv": LINE.replace("/", BS).split(" "), "kind": "development", "case": "oracle3", "book": "closed",
        "remark": None, "account": None, "fork_from": None, "agents": "on", "live_llm": True, "cards": ["basis", "reviewer"],
        "free_rounds": "on", "drawing_to_builder": False, "web": False, "web_block": None,
        "inputs": {k: {"path": "SECRET_IN_" + k, "sha256": "SECRET_SHA_" + k} for k in ("image", "workbook", "answers", "source_sheet")},
        "bench_page": "SECRET_BENCH", "commit": TAG, "git_status": "?? SECRET_GS/protected_copy.hsc" + chr(10),
        "machine": platform.node(), "python": "SECRET_PY",
        "sketch2sim_file": BS.join(["C:", "work", "s2s_run", "sketch2sim", "__init__.py"]),
        "started": t(0, 1), "deadline_min": 2160, "stop_after": "search", "search_only": False, "stages": STAGES, "fake": False,
    }
    status, m = [], 0
    for s in STAGES:
        d = {"fork": 4, "basis": 3, "d0": 2, "loop": 3, "accept": 6, "export": 1, "dry_run": 1, "search": 38, "audit": 1}.get(s, 1)
        line = {"stage": s, "start": t(m), "end": t(m + d - 1, 50), "exit_code": 0, "deadline_s": 600.0 * d, "timed_out": False,
                "run_id": "SECRET_RID_" + s, "mode": "run", "child_started": True, "interrupted": False}
        if s == "accept":
            line["reviewer_exit"] = 0
        if s == "search":
            line["verify_wait_s"] = 1800.0
        status.append(line)
        m += d
    log = [{"utc": t(0, 1), "event": "start", "pid": PID, "kind": "development", "case": "oracle3", "search_only": False}]
    for s in STAGES:
        log.append({"utc": t(1), "event": "stage_deadline", "stage": s, "deadline_s": 600.0, "rule": "SECRET_RULE"})
        if s in HYSYS:
            for w in ("before", "after"):
                log.append({"utc": t(2), "event": "census", "when": w, "stage": s, "listed": [PID] if w == "after" else [],
                            "running": [], "ended": [PID] if w == "after" else [], "unreadable": [],
                            "started": {str(PID): "SECRET_PSTART"}, "error": None, "may_start": True})
        if s == "search":
            log.append({"utc": t(20), "event": "search_wait", "deadline_s": 30000.0, "f1": "SECRET_F1", "grace_s": 600.0, "wait_s": 31800.0})
    log.append({"utc": t(59, 30), "event": "end", "exit": 0,
                "attempt": {"counts": True, "why": "SECRET_WHY", "exit": 0, "interrupted": None, "hysys_stages": HYSYS}})
    level = {
        "format": "c-r-level-1", "level": "L4",
        "evidence": {
            "run_ids": {s: "SECRET_RID_" + s for s in ("basis", "d0", "loop", "accept", "export", "dry_run", "search")},
            "L1": {"fork_hsc": ["SECRET_HSC.hsc"], "d0_read_back_matches_the_basis_block": True, "exit": {"fork": 0, "basis": 0, "d0": 0}},
            "L2": {"accepted": True, "searchable": True, "base": True, "exit": {"loop": 0, "accept": 0, "export": 0, "dry_run": 0}},
            "L3": {"search": "search/SECRET_RID_search/search/SECRET_SID", "phases_with_rows": ["backbone", "morris", "nsga"],
                   "converged_rows_with_three_objectives": 61, "stop_rule": "solve_budget", "exit": 0},
            "L4": {"front_verification": "verified_front", "verified_points": 64, "pareto_front.json": True, "a3_source": "llm"},
        },
        "prompt_audit_result": "result: no hit that is not printed on the drawing or in an error's cause",
        "attempt": {"counts": True, "why": "SECRET_WHY", "exit": 0, "interrupted": None, "hysys_stages": HYSYS},
        "written": t(59, 29),
    }
    pa = chr(10).join([
        "the prompt audit of SECRET_HEAD", "hits: 3", "hits in a prompt: 1", "  SECRET_HIT_PROMPT line 12 (printed on the drawing)",
        "hits inside a card block, listed apart: 0", "hits in the drawing reader's answer or the fork's script, reported apart: 2",
        "  SECRET_HIT_APART_1 (printed on the drawing)", "  SECRET_HIT_APART_2 (printed on the drawing)",
        "hits in the errors' causes, which are no prompt, listed apart and not counted: 1", "  SECRET_HIT_CAUSE (in an error's cause)",
        "hits in the vector cache, which is no prompt, listed apart and not counted: 0",
        "hits not also a value of the sheet: 3", "hits not also a value of the sheet and not printed on the drawing: 0",
        "result: no hit that is not printed on the drawing or in an error's cause", ""])
    audit = {"format": "SECRET_FMT", "code_commit": TAG, "untracked_code_files": [], "method": "SECRET_METHOD",
             "modules": ["SECRET_MOD"], "import_hits": [], "string_hits": [], "comment_mentions": ["SECRET_CM"],
             "listed": ["SECRET_LISTED"], "allowed": ["SECRET_ALLOWED"], "hits": 0, "token_list_sha256": "SECRET_TOKSHA",
             "registry_mentions": ["SECRET_RM"], "fork_text_mentions": ["SECRET_FM"]}
    use = [{"what": s, "use": 0.5, "limit": 10, "unit": "min", "given": 10} for s in STAGES]
    use.append({"what": "chain", "use": 59.48, "limit": 2160, "unit": "min", "given": 2160})
    summary = {
        "arm": "SECRET_ARM", "seed": 1, "run_id": "SECRET_RUNID", "search_id": "SECRET_SID", "budget": 65, "rows": 65, "checks": 3,
        "stop_rule": "solve_budget", "wall_s": 2280.5, "restarts": 0, "feasible": 52, "feasible_share": 0.918273645,
        "sizing_failed": 1, "sizing_failed_share": 0.918273645, "energy_bound": {"SECRET_EB": 1.23456789}, "final_hv": 0.918273645,
        "front_size": 12, "front": {"verification": "verified_front", "verified_points": 64, "counts": {"gate_ok": 159}, "SECRET_FK": "SECRET_FV"},
        "objective_labels": {"SECRET_OL": "SECRET_OLV"}, "overrides": {"SECRET_OV": 1.23456789}, "costing": "SECRET_COST",
        "engine_version": "SECRET_EV", "hv_frame": "SECRET_HVF", "hv_frame_sha256": "SECRET_HVS", "hv_note": "SECRET_HVN",
        "audit": "SECRET_AUD", "exit": 0, "launcher_version": "SECRET_LV", "code_commit": TAG, "code_dirty": False,
        "crash_drill": None, "light_gate": {"marker": "SECRET_LGM", "marker_removed": True, "protected_before": {"SECRET_PB": "SECRET_PBV"}, "changed": []},
        "a4": {"triggers": 0, "calls": 0, "a4_wall_s": 0.0, "decisions_by_source": {}, "decisions_by_action": {},
               "fallbacks_by_kind_and_reason": {}, "errors_by_kind": {}, "not_asked": 0, "not_decided": 0, "withheld": 0,
               "restarts_by_a4": 0, "restarts_by_g1": 0, "format": "SECRET_A4F", "file_sha256": "SECRET_A4S"},
    }
    return {"cmd": cmd, "status": status, "log": log, "level": level, "pa": pa, "audit": audit, "use": use, "summary": summary,
            "stop_public": None, "stop_full": None}


def build(folder, r):
    write(folder, "run_case_command.json", r["cmd"])
    if r["status"] is not None:
        write(folder, "status.jsonl", r["status"])
    write(folder, "run_case_log.jsonl", r["log"])
    if r["level"] is not None:
        write(folder, "level.json", r["level"])
    if r["pa"] is not None:
        write(folder, "prompt_audit.txt", r["pa"])
    if r["audit"] is not None:
        write(folder, "audit/no_x_audit.json", r["audit"])
    if r["use"] is not None:
        write(folder, "use_beside_limits.json", r["use"])
    if r["summary"] is not None and r["level"] is not None and "L3" in r["level"]["evidence"]:
        write(folder, r["level"]["evidence"]["L3"]["search"] + "/paper_summary.json", r["summary"])
    if r["stop_public"] is not None:
        write(folder, "stop_record_public.json", r["stop_public"])
    if r["stop_full"] is not None:
        write(folder, "stop_record.json", r["stop_full"])
    for s in (r["status"] or []):
        write(folder, "stage_" + s["stage"] + ".out.txt", "SECRET_OUT " + s["stage"] + chr(10))


def main():
    if len(sys.argv) != 2 or os.path.exists(sys.argv[1]):
        raise SystemExit(__doc__.split("Usage: ")[1])
    root = sys.argv[1]
    m = {}
    m["m1_l4_ok"] = base()

    r = base()  # the search stopped at its deadline
    r["status"][-2].update({"exit_code": None, "timed_out": True})
    r["log"][-1] = {"utc": t(59, 30), "event": "end", "exit": 4,
                    "attempt": {"counts": True, "why": "SECRET_WHY", "exit": 4, "interrupted": None, "hysys_stages": HYSYS}}
    r["log"][-1:-1] = [{"utc": t(58), "event": "not_ended", "stage": "search", "pids": [PID], "reason": "SECRET_REASON"},
                       {"utc": t(58), "event": "marker_kept", "stage": "search", "marker": "SECRET_MARKER", "reason": "SECRET_KR"}]
    r["level"]["level"] = "L2"
    for k in ("L3", "L4"):
        del r["level"]["evidence"][k]
    r["level"]["attempt"]["exit"] = 4
    r["stop_public"] = {"stage": "search", "error_class": "timed_out", "code_file": "tools/sprint/run_case.py", "line": None}
    r["stop_full"] = {"message": "SECRET_STOPMSG", "traceback": "SECRET_TB", "value": 0.918273645}
    m["m2_stop_search"] = r

    r = base()  # a start line and nothing after it
    r["status"], r["level"], r["pa"], r["audit"], r["use"], r["summary"] = None, None, None, None, None, None
    r["log"] = r["log"][:1]
    m["m3_no_end"] = r

    r = base()  # one Ctrl+C in the search
    r["status"] = r["status"][:-1]
    r["status"][-1].update({"exit_code": None, "child_started": None, "interrupted": True})
    r["log"][-1] = {"utc": t(40), "event": "end", "exit": None, "interrupted": "search",
                    "attempt": {"counts": True, "why": "SECRET_WHY", "exit": None, "interrupted": "search", "hysys_stages": HYSYS}}
    r["log"].insert(-1, {"utc": t(40), "event": "interrupted", "at": "search"})
    r["level"]["level"] = "L2"
    for k in ("L3", "L4"):
        del r["level"]["evidence"][k]
    r["level"]["attempt"].update({"exit": None, "interrupted": "search"})
    m["m4_interrupt"] = r

    r = base()  # a new AspenHysys not ended
    r["log"][-1] = {"utc": t(59, 30), "event": "end", "exit": 6,
                    "attempt": {"counts": True, "why": "SECRET_WHY", "exit": 6, "interrupted": None, "hysys_stages": HYSYS}}
    r["log"][-1:-1] = [{"utc": t(58), "event": "not_ended", "stage": "search", "pid": PID, "reason": "SECRET_REASON"},
                       {"utc": t(58), "event": "marker_kept", "stage": "search", "marker": "SECRET_MARKER", "reason": "SECRET_KR"}]
    r["level"]["attempt"]["exit"] = 6
    m["m5_exit6"] = r

    r = base()  # refused before any stage
    r["status"] = []
    r["log"] = [r["log"][0], {"utc": t(0, 2), "event": "refused", "error": "SECRET_REFUSAL"},
                {"utc": t(0, 3), "event": "end", "exit": 2,
                 "attempt": {"counts": False, "why": "SECRET_WHY", "exit": 2, "interrupted": None, "hysys_stages": []}}]
    r["level"] = {"format": "c-r-level-1", "level": None, "evidence": {"run_ids": {}}, "prompt_audit_result": None,
                  "attempt": {"counts": False, "why": "SECRET_WHY", "exit": 2, "interrupted": None, "hysys_stages": []}}
    r["pa"], r["audit"], r["summary"] = None, None, None
    m["m6_refused"] = r

    r = base()  # another line, another commit, two lines of git status
    a = r["cmd"]["argv"]
    a[a.index("--solve-budget") + 1] = "70"
    a[a.index("--marker") + 1] = BS.join(["logs", "notes_A", "HYSYS_IN_USE_rehearsal.md"])
    a += ["--account", "SECRET_ACCOUNT"]
    r["cmd"]["account"] = "SECRET_ACCOUNT"
    r["cmd"]["commit"] = "0123456789abcdef0123456789abcdef01234567"
    r["cmd"]["git_status"] = "?? SECRET_GS/protected_copy.hsc" + chr(10) + " M SECRET_GS2/changed.py" + chr(10)
    m["m7_line_differs"] = r

    r = base()  # the front not verified
    r["level"]["level"] = "L3"
    r["level"]["evidence"]["L4"]["front_verification"] = "not_verified"
    r["summary"]["front"]["verification"] = "not_verified"
    m["m8_front_not_verified"] = r

    r = base()  # hits in a prompt and in the audit
    r["pa"] = r["pa"].replace("hits not also a value of the sheet and not printed on the drawing: 0",
                              "hits not also a value of the sheet and not printed on the drawing: 1").replace(
        "result: no hit that is not printed on the drawing or in an error's cause", "result: HITS, listed above")
    r["level"]["prompt_audit_result"] = "result: HITS, listed above"
    r["audit"].update({"hits": 2, "string_hits": [{"file": "SECRET_F1", "text": "SECRET_T1"}, {"file": "SECRET_F2", "text": "SECRET_T2"}]})
    r["log"][-1] = {"utc": t(59, 30), "event": "end", "exit": 7,
                    "attempt": {"counts": True, "why": "SECRET_WHY", "exit": 7, "interrupted": None, "hysys_stages": HYSYS}}
    r["status"][-1]["exit_code"] = 1
    m["m9_prompt_hits"] = r

    for name, rec in m.items():
        build(os.path.join(root, name), copy.deepcopy(rec))
    print("stand-in folders: " + ", ".join(sorted(m)))


if __name__ == "__main__":
    main()
