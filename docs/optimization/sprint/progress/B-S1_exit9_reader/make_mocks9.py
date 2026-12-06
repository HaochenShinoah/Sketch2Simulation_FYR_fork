"""B-S1: stand-in run folders for exit9_shape.py (190.6, item 4). Each holds a secret marker in every value that the
reader must never print (a point's x, an error's text, a hash). Usage: python -I make_mocks9.py <new mock folder>"""
import json
import pathlib
import sys

root = pathlib.Path(sys.argv[1])
if root.exists():
    raise SystemExit("the mock folder exists")
SECRET = "SECRETVAL_93127"
X = {"SECRETVAR_A": 93127.5, "SECRETVAR_B": 93127.25}
LIMIT_TEXT = "stop: F1/F2 failed: F1 stopped at the session's restart limit (" + SECRET + ")"
NL = chr(10)


def row(eid, origin, label=None, g1=None):
    r = {"eval_id": eid, "origin": origin, "x": dict(X), "gate": {"ok": label is None, "failure_label": label,
         "detail": SECRET}, "objectives": {"f": 93127.5}, "sha256": SECRET}
    if g1 is not None:
        r["g1_events"] = g1
    return r


def crash(eid, origin, pid=4242):
    return {"event": "crash", "operation": "solve", "evidence": SECRET, "pid": pid, "started": 1, "error": [SECRET],
            "prior_ledger_sha256": SECRET, "request": {"eval_id": eid, "origin": origin, "x": dict(X)}}


def restart(trigger, outcome, error_type=None):
    e = {"event": "restart", "trigger": trigger, "outcome": outcome, "count_before": 11, "count_after": 12}
    if error_type:
        e["error_type"] = error_type
        e["error"] = "restart refused " + SECRET
    return e


def folder(name, ended, rows, attempts=(), start_exit="9", resume_exits=(), manifest=True, extra_ledger=""):
    run = root / "runs" / name
    s = run / "search" / "a1b2c3d4"
    (s / "g1").mkdir(parents=True)
    if manifest:
        inv = [{"run_id": "r1", "launcher": {"dry_run": True}, "ended": "done: dry run " + SECRET},
               {"run_id": "r2", "launcher": {"dry_run": False}, "ended": ended}]
        (run / "run_manifest.json").write_text(json.dumps({"invocations": inv}), encoding="utf-8")
    (s / "evaluations.jsonl").write_text("".join(json.dumps(r) + NL for r in rows) + extra_ledger, encoding="utf-8")
    if attempts:
        (s / "g1" / "restart_attempts").mkdir()
        for n, a in enumerate(attempts):
            (s / "g1" / "restart_attempts" / (f"{n:08x}" + "e" * 24 + ".json")).write_text(json.dumps(a), encoding="utf-8")
    logs = root / "runs" / (name + "_logs")
    logs.mkdir()
    bom = bytes([239, 187, 191])
    (logs / "start.txt").write_bytes(bom + ("line A started " + SECRET + chr(13) + NL + "launcher exit " + start_exit
                                            + " at 03:00:00 UTC" + chr(13) + NL).encode("ascii"))
    if resume_exits:
        (logs / "resume.txt").write_bytes(bom + "".join("launcher exit " + x + " at 04:00:00 UTC" + chr(13) + NL
                                                        for x in resume_exits).encode("ascii"))


base = [row(1, "init", "com_error", [crash(1, "init"), restart("crash", "reopened")]),
        row(2, "init"), row(3, "search"), row(4, "search", "timeout"), row(5, "verify"), row(6, "verify")]
attempt_limit = {"attempt_id": "x", "search_id": "a1b2c3d4", "registration": {"origin": "verify", "x": dict(X),
                 "verifies": 3, "manifest_sha256": SECRET}, "g1_events": [restart("session_unavailable", "failed", "RestartLimit")],
                 "scientific_row": None, "error": {"type": "RestartLimit", "message": SECRET}}
attempt_search = {"attempt_id": "y", "registration": {"origin": "search", "x": dict(X)},
                  "g1_events": [restart("session_unavailable", "reopened")], "scientific_row": None,
                  "error": {"type": "SessionTimeout", "message": SECRET}}
crash_row = row(7, "verify", "com_error", [crash(7, "verify"), restart("crash", "failed", "RestartLimit")])
folder("A_crash", LIMIT_TEXT, base + [crash_row])
folder("B_timeout", LIMIT_TEXT, base + [row(7, "verify", "timeout"), row(8, "verify", "timeout")], [attempt_limit])
folder("C_both", LIMIT_TEXT, base + [crash_row], [attempt_limit])
folder("D_lost_save", "stop: F1/F2 failed: successful verify " + SECRET + " wrote no file", base, [attempt_search])
folder("E_broken", "x", [], manifest=False, extra_ledger="{not json " + SECRET + NL + "[1, 2]" + NL)
folder("F_partial_resumed", LIMIT_TEXT, base + [row(7, "verify", "timeout")], [attempt_limit], resume_exits=("9",),
       extra_ledger='{"eval_id": 8, "origin": "verify", "x": {"SECRETVAR_A": 93127')
folder("G_search_crash_at_limit", "error exit: " + SECRET,
       base + [row(7, "search", "com_error", [crash(7, "search"), restart("crash", "failed", "RestartLimit")])])
print("mocks written:", len(list((root / "runs").iterdir())), "folders")
