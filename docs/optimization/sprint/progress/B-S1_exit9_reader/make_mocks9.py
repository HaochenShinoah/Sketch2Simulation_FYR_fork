"""B-S1: stand-in run folders for exit9_shape.py (190.6, item 4; 194.6, item 2), their records as the code of the tag
writes them: a ledger row holds eval_id, run_id, base_case_id, manifest_sha256, origin, verifies (check rows), x, gate
(with status), recovery_rung and g1_events; an attempt file holds attempt_id, search_id, registration (run_id,
base_case_id, manifest_sha256, settings_sha256, evaluator_inputs_sha256, attempted_eval_id, origin, x, verifies),
g1_events, scientific_row null and error; a restart refused at the limit has outcome failed, error_type RestartLimit and
count_after equal to count_before; each invocation, a resume too, is one entry of the manifest with its own run_id; the
drill is the single crash_drill line of a4_events.jsonl. Every value that the reader must never print (a point's x, an
error's text, a hash, a run_id) holds a secret marker. Usage: python -I make_mocks9.py <new mock folder>"""
import json
import pathlib
import shutil
import sys

root = pathlib.Path(sys.argv[1])
if root.exists():
    raise SystemExit("the mock folder exists")
SECRET = "SECRETVAL_93127"
X = {"SECRETVAR_A": 93127.5, "SECRETVAR_B": 93127.25}
F1_TEXT = "stop: F1/F2 failed: F1 stopped at the session's restart limit (" + SECRET + ")"
NL = chr(10)
R1, R2, R3 = ("20261206T0300Z-" + SECRET + "1", "20261206T0301Z-" + SECRET + "2", "20261206T0900Z-" + SECRET + "3")
SID = "a1b2c3d4e5f6"


def row(eid, origin, run_id=R2, label=None, g1=None, verifies=None):
    r = {"eval_id": eid, "run_id": run_id, "base_case_id": SECRET, "manifest_sha256": SECRET, "origin": origin}
    if origin == "verify":
        r["verifies"] = verifies if verifies is not None else 3
    r["x"] = dict(X)
    r["gate"] = {"status": "ok" if label is None else "failed", "failure_label": label, "hidden": False, "detail": SECRET}
    r["recovery_rung"] = 0
    if g1 is not None:
        r["g1_events"] = g1
    return r


def crash(eid, origin, pid=4242):
    return {"event": "crash", "operation": "solve", "evidence": SECRET, "pid": pid, "started": 1, "error": [SECRET],
            "prior_ledger_sha256": SECRET, "request": {"eval_id": eid, "origin": origin, "x": dict(X)}}


def restart(trigger, outcome, before=3):
    e = {"event": "restart", "trigger": trigger, "outcome": outcome, "count_before": before,
         "count_after": before if outcome == "failed" else before + 1}
    if outcome == "failed":
        e["error_type"] = "RestartLimit"
        e["error"] = "restart refused " + SECRET
    return e


def attempt(run_id, origin, eid, events, err="RestartLimit"):
    return {"attempt_id": SECRET, "search_id": SID,
            "registration": {"run_id": run_id, "base_case_id": SECRET, "manifest_sha256": SECRET, "settings_sha256": SECRET,
                             "evaluator_inputs_sha256": SECRET, "attempted_eval_id": eid, "origin": origin, "x": dict(X),
                             "verifies": 3 if origin == "verify" else None},
            "g1_events": events, "scientific_row": None, "error": {"type": err, "message": SECRET}}


def inv(run_id, dry, ended):
    return {"run_id": run_id, "started_at": "2026-12-06T03:00:00Z", "loader_version": SECRET, "workbook_sha256": SECRET,
            "settings_sha256": SECRET, "launcher": {"dry_run": dry, "argv": [SECRET]}, "ended": ended}


DRILL_PID = 777
BASE = [row(1, "base"), row(2, "screening"), row(3, "screening"),
        row(4, "init", label="com_error", g1=[crash(4, "init", DRILL_PID), restart("crash", "reopened")]),
        row(5, "init"), row(6, "backbone"), row(7, "verify"), row(8, "verify", label="timeout")]
DRILL = {"event": "crash_drill", "pid": DRILL_PID, "started": 1, "before_eval_id": 4, "utc": SECRET, "search_rows": 3}
VERIFY_CRASH = row(9, "verify", label="com_error", g1=[crash(9, "verify"), restart("crash", "failed", 12)])
LIMIT_ATTEMPT = attempt(R2, "verify", 9, [restart("session_unavailable", "failed", 12)])
STD_INV = [inv(R1, True, "dry run: every check passed; no HYSYS started"), inv(R2, False, F1_TEXT)]


def folder(name, rows, attempts=(), invocations=STD_INV, start_lines=("9",), resume_lines=(), drill=True,
           g1_extra=(), manifest=True, extra_ledger=""):
    run = root / "runs" / name
    s = run / "search" / SID
    (s / "g1").mkdir(parents=True)
    if manifest:
        (run / "run_manifest.json").write_text(json.dumps({"invocations": list(invocations)}), encoding="utf-8")
    (s / "evaluations.jsonl").write_text("".join(json.dumps(r) + NL for r in rows) + extra_ledger, encoding="utf-8")
    if drill:
        (s / "a4_events.jsonl").write_text(json.dumps(DRILL) + NL, encoding="utf-8")
    for r in rows:
        if r.get("g1_events"):
            body = {"search_id": SID, "row": r, "sha256": SECRET}
            (s / "g1" / (str(r["eval_id"]) + ".json")).write_text(json.dumps(body), encoding="utf-8")
    for fname, body in g1_extra:
        (s / "g1" / fname).write_text(json.dumps(body), encoding="utf-8")
    if attempts:
        (s / "g1" / "restart_attempts").mkdir()
        for n, a in enumerate(attempts):
            (s / "g1" / "restart_attempts" / (f"{n:08x}" + "e" * 24 + ".json")).write_text(json.dumps(a), encoding="utf-8")
    logs = root / "runs" / (name + "_logs")
    logs.mkdir()
    bom = bytes([239, 187, 191])
    text = "line A started " + SECRET + chr(13) + NL + "".join("launcher exit " + x + " at 03:00:00 UTC" + chr(13) + NL
                                                              for x in start_lines)
    (logs / "start.txt").write_bytes(bom + text.encode("ascii"))
    if resume_lines:
        (logs / "resume.txt").write_bytes(bom + "".join("launcher exit " + x + " at 09:00:00 UTC" + chr(13) + NL
                                                        for x in resume_lines).encode("ascii"))
    return run


folder("A_crash", BASE + [VERIFY_CRASH])
folder("B_timeout", BASE + [row(9, "verify", label="timeout")], [LIMIT_ATTEMPT])
folder("C_both", BASE + [VERIFY_CRASH], [LIMIT_ATTEMPT])
folder("D_lost_save", BASE, [attempt(R2, "search", 6, [restart("session_unavailable", "reopened")], "SessionTimeout")],
       invocations=[STD_INV[0], inv(R2, False, "stop: F1/F2 failed: successful verify " + SECRET + " wrote no file")])
folder("E_broken", [], manifest=False, extra_ledger="{not json " + SECRET + NL + "[1, 2]" + NL)
folder("F_exit9_after_resume_old_attempt", BASE + [row(9, "verify", label="timeout"), row(10, "verify", R3)], [LIMIT_ATTEMPT],
       invocations=STD_INV + [inv(R3, False, F1_TEXT)], resume_lines=("9",))
folder("G_search_crash_at_limit", BASE + [row(9, "search", label="com_error", g1=[crash(9, "search"), restart("crash", "failed", 12)])],
       invocations=[STD_INV[0], inv(R2, False, "error exit: launcher: " + SECRET)])
folder("H_attempt_of_another_run_id", BASE + [row(9, "verify", label="timeout")], [attempt(R1, "verify", 9, [restart("session_unavailable", "failed", 12)])])
folder("I_first_design_crash_at_limit", BASE + [row(9, "init", label="com_error", g1=[crash(9, "init"), restart("crash", "failed", 12)])])
folder("J_first_design_crash_beside_drill", BASE + [row(9, "init", label="com_error", g1=[crash(9, "init"), restart("crash", "unknown")]),
                                                    row(10, "verify", label="timeout")], [LIMIT_ATTEMPT])
k = folder("K_two_search_folders", BASE + [row(9, "verify", label="timeout")], [LIMIT_ATTEMPT])
shutil.copytree(k / "search" / SID, k / "search" / "f6e5d4c3b2a1")
folder("L_tmp_and_orphan_checkpoint", BASE + [row(9, "verify", label="timeout")], [LIMIT_ATTEMPT],
       g1_extra=(("10.json.tmp", {"search_id": SID, "row": {"eval_id": 10}, "sha256": SECRET}),
                 ("99.json", {"search_id": SID, "row": {"eval_id": 99}, "sha256": SECRET})))
folder("M_two_exit_lines_in_start", BASE + [row(9, "verify", label="timeout")], [LIMIT_ATTEMPT], start_lines=("9", "9"))
folder("N_exit_3_with_F1_text", BASE + [row(9, "verify", label="timeout")], [LIMIT_ATTEMPT], start_lines=("3",))
folder("O_no_drill_line", BASE + [row(9, "verify", label="timeout")], [LIMIT_ATTEMPT], drill=False)
print("mocks written:", len([p for p in (root / "runs").iterdir() if not p.name.endswith("_logs")]), "run folders")
