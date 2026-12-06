"""B-S1: stand-in run folders for rehearsal_read.py (191.4, items 6 to 8; 194.2, items 6 and 9; 195.2, items 2 to 5).
Every value, text, path, process id, hash and variable's name that the reader must never print is a marker (the word
SECRET, the number 987654321, 0.918273645 or 1.23456789); labels, exit codes, times, minutes and counts are as the chain
writes them at the tag: beside the run folder's records, the search folder's paper_summary.json with its keys
use_beside_limits and agents (the harness's summarize: per agent calls, tries, accepted_on_try, outcomes, source_llm and
fallbacks by reason, and the totals; and each agent's outcome record), its search.json (e4, backbone_runs) and the
search's run manifest two folders above it (the launcher's initial_design).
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


FALLBACK_REASONS = ("rejected_3", "llm_error", "deadline", "pin_not_kept", "llm_disabled", "agent_error")
TRY_OUTCOMES = ("accepted", "rejected", "llm_error", "deadline", "pin_not_kept")
PHASES = ("base", "screening", "init", "backbone", "densify")


def agent_sum(reason=None):
    """One agent's counts as summarize writes them: one call accepted at the first try, or its fallback for reason."""
    tries = 1 if reason is None else 3
    outcomes = {k: 0 for k in TRY_OUTCOMES}
    outcomes["accepted" if reason is None else "llm_error"] = tries
    return {"calls": 1, "records": 1, "tries": tries, "live_tries": tries,
            "accepted_on_try": {"1": 1 if reason is None else 0, "2": 0, "3": 0}, "outcomes": outcomes,
            "source_llm": 1 if reason is None else 0, "fallbacks": {k: (1 if k == reason else 0) for k in FALLBACK_REASONS},
            "tokens": {"input": PID, "output": PID, "reasoning": PID, "total": PID},
            "latency_s": {"median": 1.23456789, "max": 1.23456789}}


def outcome(reason=None):
    """An agent's outcome record (the launcher's _outcome_record)."""
    return {"source": "llm" if reason is None else "fallback", "call_id": "SECRET_CALL", "fallback_reason": reason,
            "tries": 1 if reason is None else 3}


def set_search(r, rows, runs, searched=2, kept=2):
    """The search's rows by phase (use_beside_limits), its backbone runs (search.json), A1's and A2's counts."""
    s = r["summary"]
    s["rows"] = sum(rows)
    use = [{"what": "search rows: " + p, "use": n, "limit": None, "unit": "rows"} for p, n in zip(PHASES, rows)]
    use.append({"what": "search rows in all", "use": sum(rows), "limit": 65, "unit": "rows"})
    use += [{"what": "minutes of this invocation", "use": 37.9, "limit": 1785.0, "unit": "min"},
            {"what": "HYSYS restarts of this invocation", "use": 0, "limit": None, "unit": "restarts"},
            {"what": "most HYSYS restarts in a row", "use": 0, "limit": 3, "unit": "restarts"},
            {"what": "A4 calls", "use": 0, "limit": 8, "unit": "calls"},
            {"what": "A4 seconds", "use": 0.0, "limit": 1800.0, "unit": "s"},
            {"what": "A4 restarts", "use": 0, "limit": 2, "unit": "restarts"}]
    use += [{"what": "backbone run " + str(i + 1) + ": calls", "use": c, "limit": 6, "unit": "calls"} for i, (c, _) in enumerate(runs)]
    s["use_beside_limits"] = use
    point = [0.918273645] * kept
    r["search_json"] = {
        "e4": {"active_variables": ["SECRET_V" + str(i) for i in range(kept)], "scaling": {"SECRET_V0": "log"}, "source": "llm",
               "rules": {"SECRET_V0": "A2: SECRET_RULE"}},
        "backbone_runs": [{"backbone_run": i + 1, "reason": why, "objective_calls": c, "first_unit": point,
                           "selected_start_unit": point, "n": kept, "model_steps": max(0, c - (2 * kept + 1))}
                          for i, (c, why) in enumerate(runs)],
        "reference_point": {"SECRET_RP": 1.23456789}, "settings_sha256": "SECRET_SET"}
    r["manifest"]["invocations"][-1]["launcher"]["initial_design"]["searched"] = searched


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
            "L3": {"search": "search/SECRET_RID_search/search/SECRET_SID", "phases_with_rows": ["backbone", "densify", "init", "screening"],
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
    summary["agents"] = {
        "outcomes": {"A1": dict(outcome(), skeleton="SECRET_SK", variables_sha256="SECRET_VS"),
                     "A2": {"source": "llm", "rules": {"SECRET_V0": "A2: SECRET_RULE"}}, "A3": outcome()},
        "summary": {"format": "SECRET_FMT", "harness_version": "SECRET_HV", "log_dir": "SECRET_LOGDIR", "unreadable_lines": 0,
                    "agents": {n: agent_sum() for n in ("A1", "A2", "A3")},
                    "totals": {"calls": 3, "tries": 3, "fallbacks": 0, "tokens": PID}}}
    manifest = {"invocations": [{"run_id": "SECRET_RUNID", "started_at": t(20), "launcher": {
        "dry_run": False, "initial_design": {"searched": 2, "start": 5, "value": 13, "by": "rule", "stored": False,
                                             "pairs_needed": 42, "pairs_floor": 39},
        "variables": "SECRET_VARS", "seed": 1}, "ended": "done: SECRET_DONE"}]}
    r = {"cmd": cmd, "status": status, "log": log, "level": level, "pa": pa, "audit": audit, "use": use, "summary": summary,
         "stop_public": None, "stop_full": None, "search_json": None, "manifest": manifest}
    set_search(r, (1, 7, 21, 23, 13), ((6, "call_limit"), (6, "call_limit"), (6, "call_limit"), (5, "solver_finished")))
    return r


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
        sd = r["level"]["evidence"]["L3"]["search"]
        write(folder, sd + "/paper_summary.json", r["summary"])
        if r["search_json"] is not None:
            write(folder, sd + "/search.json", r["search_json"])
        if r["manifest"] is not None:
            write(folder, sd.rsplit("/", 2)[0] + "/run_manifest.json", r["manifest"])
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

    def l2(r, phases, conv, stop="solve_budget"):
        r["level"]["level"] = "L2"
        r["level"]["evidence"]["L3"].update({"phases_with_rows": phases, "converged_rows_with_three_objectives": conv, "stop_rule": stop})
        r["summary"]["stop_rule"] = stop

    r = base()  # 194.2, item 6, with 195.2, item 2: the L2 end of machine A's rehearsal
    l2(r, ["backbone", "init", "screening"], 47)
    set_search(r, (1, 7, 39, 18, 0), ((6, "call_limit"), (6, "call_limit"), (6, "call_limit"), (0, "solve_budget")))
    m["m10_l2_budget_ok"] = r

    r = base()  # the same with 9 converged rows with three objectives (195.2, item 2)
    l2(r, ["backbone", "init", "screening"], 9)
    set_search(r, (1, 7, 39, 18, 0), ((6, "call_limit"), (6, "call_limit"), (6, "call_limit"), (0, "solve_budget")))
    m["m11_l2_nine_converged"] = r

    r = base()  # A1 marks all 7 variables: the first design uses up the budget, no backbone row (195.2, item 6)
    l2(r, ["init", "screening"], 40)
    set_search(r, (1, 29, 35, 0, 0), (), searched=7, kept=7)
    m["m12_l2_no_backbone"] = r

    r = base()  # A3's fallback (195.2, item 3): the level stays L4
    r["level"]["evidence"]["L4"]["a3_source"] = "fallback"
    r["summary"]["agents"]["outcomes"]["A3"] = outcome("deadline")
    r["summary"]["agents"]["summary"]["agents"]["A3"] = agent_sum("deadline")
    r["summary"]["agents"]["summary"]["totals"]["fallbacks"] = 1
    m["m13_a3_fallback"] = r

    r = base()  # A1's fallback (195.2, item 3)
    r["summary"]["agents"]["outcomes"]["A1"] = outcome("llm_error")
    r["summary"]["agents"]["summary"]["agents"]["A1"] = agent_sum("llm_error")
    r["summary"]["agents"]["summary"]["totals"]["fallbacks"] = 1
    m["m14_a1_fallback"] = r

    r = base()  # a backbone run ends with no_eligible_converged_start: L2 with the stop rule null (195.2, item 5)
    l2(r, ["backbone", "init", "screening"], 30, stop=None)
    set_search(r, (1, 7, 21, 9, 0), ((6, "call_limit"), (3, "no_eligible_converged_start")))
    m["m15_l2_stop_null"] = r

    r = base()  # the agents' summary is an error (summarize failed)
    r["summary"]["agents"]["summary"] = {"error": "SECRET_SUMERR"}
    m["m16_agents_summary_error"] = r

    r = base()  # A2's fallback, labelled in its rules (a2_fallback)
    r["summary"]["agents"]["outcomes"]["A2"] = {"source": "fallback", "rules": {"SECRET_V0": "A2: SECRET_RULE", "a2_fallback": "rejected_3"}}
    r["summary"]["agents"]["summary"]["agents"]["A2"] = agent_sum("rejected_3")
    r["summary"]["agents"]["summary"]["totals"]["fallbacks"] = 1
    r["search_json"]["e4"]["source"] = "fallback"
    m["m17_a2_fallback"] = r

    r = base()  # an A4 call with a fallback, A1 to A3 accepted: by the letter of 195.2, item 3, the verdict holds
    r["summary"]["agents"]["summary"]["agents"]["A4"] = agent_sum("deadline")
    r["summary"]["agents"]["summary"]["totals"].update({"calls": 4, "tries": 6, "fallbacks": 1})
    r["summary"]["a4"]["calls"] = 1
    m["m18_a4_fallback_beside"] = r

    r = base()  # the status lines end before audit
    r["status"] = r["status"][:-1]
    m["m19_no_audit_line"] = r

    for name, rec in m.items():
        build(os.path.join(root, name), copy.deepcopy(rec))
    print("stand-in folders: " + ", ".join(sorted(m)))


if __name__ == "__main__":
    main()
