"""B-S1 (amendment 190, 190.6, item 4): which shape an exit 9 of line A has, read from the run folder's own
records alone; it prints labels, counts and row ids, never a value of a point, an error's text or a hash.
Usage: python -I exit9_shape.py <run folder of line A>   (the folder that holds run_manifest.json and search/)
It reads: run_manifest.json; search/<id>/evaluations.jsonl (the ledger); search/<id>/g1/restart_attempts/*.json;
and, beside the run folder, <run folder>_logs/start.txt and resume.txt for the person's lines "launcher exit N".
It writes nothing. The two shapes (A-S1's note at 5c478090, read at fb3a9eff, the code of the tag 81450c55):
- the crash path: a verify row (origin verify) holds a G1 crash event and its restart (trigger crash) failed at the
  session's restart limit (outcome failed, error_type RestartLimit); the record check's item 6 (A4 line 2) then fails;
- the timeout path: no such row; the restart refused at the limit is kept in g1/restart_attempts/<uuid>.json (its
  events' restart with error_type RestartLimit, trigger session_unavailable), and the subject at the limit has no row."""
import collections
import json
import pathlib
import re
import sys

F1_LIMIT = "stop: F1/F2 failed: F1 stopped at the session's restart limit"
LIMIT = "RestartLimit"


def say(*parts):
    print(*parts, flush=True)


def label(value):
    """A label of the code (origin, failure label, outcome, trigger, error type) or a placeholder; never free text."""
    if value is None:
        return "none"
    if isinstance(value, str) and re.fullmatch(r"[A-Za-z_][A-Za-z0-9_]{0,40}", value):
        return value
    return "(not a label)"


def events(row):
    ev = row.get("g1_events") if isinstance(row, dict) else None
    return [e for e in ev if isinstance(e, dict)] if isinstance(ev, list) else []


def crash_of(row):
    return next((e for e in events(row) if e.get("event") == "crash"), None)


def restart_of(row):
    return next((e for e in events(row) if e.get("event") == "restart" and e.get("trigger") == "crash"), None)


def counts(counter):
    return ", ".join(f"{k} {v}" for k, v in sorted(counter.items())) or "none"


def main(argv):
    if len(argv) != 2:
        raise SystemExit("usage: python -I exit9_shape.py <run folder of line A>")
    run = pathlib.Path(argv[1])
    say("== 190.6, item 4: the shape of an exit 9 of line A, from the run folder's records (B-S1; labels and counts only)")
    say("run folder:", run.name, "(exists)" if run.is_dir() else "(NOT FOUND)")
    if not run.is_dir():
        return 2
    logs = run.parent / (run.name + "_logs")
    for name in ("start.txt", "resume.txt"):
        p = logs / name
        if p.is_file():
            text = p.read_bytes().decode("utf-8-sig", errors="replace")
            exits = re.findall(r"(?m)^launcher exit (\S+) at \d\d:\d\d:\d\d UTC\s*$", text)
            say(f"the person's {name}: lines 'launcher exit': {len(exits)}" + (f"; exits {', '.join(exits)}" if exits else ""))
        else:
            say(f"the person's {name}: none")
    manifest = run / "run_manifest.json"
    if manifest.is_file():
        try:
            inv = json.loads(manifest.read_bytes().decode("utf-8-sig")).get("invocations")
        except (ValueError, AttributeError) as error:
            inv = None
            say("run_manifest.json: not readable as JSON (" + type(error).__name__ + ")")
        if isinstance(inv, list):
            dry = sum(1 for i in inv if isinstance(i, dict) and (i.get("launcher") or {}).get("dry_run") is True)
            say(f"run_manifest.json: invocations {len(inv)} (dry runs {dry}, others {len(inv) - dry})")
            for n, i in enumerate(inv, 1):
                ended = i.get("ended") if isinstance(i, dict) else None
                if not isinstance(ended, str):
                    kind = "no ended"
                elif ended.startswith(F1_LIMIT):
                    kind = "begins with F1's stop at the session's restart limit (the ended of 190.6, item 4)"
                elif ended.startswith("stop: F1/F2 failed:"):
                    kind = "F1/F2 failed, NOT at the restart limit"
                else:
                    kind = "begins '" + label(ended.split(":", 1)[0].strip().replace(" ", "_")) + ":'"
                say(f"  invocation {n}: ended {kind}")
    else:
        say("run_manifest.json: none")
    searches = sorted(p for p in (run / "search").glob("*") if p.is_dir()) if (run / "search").is_dir() else []
    say(f"search folders: {len(searches)}")
    crash_shape, timeout_shape = [], []
    for s in searches:
        ledger = s / "evaluations.jsonl"
        rows, bad = [], 0
        if ledger.is_file():
            for line in ledger.read_bytes().decode("utf-8", errors="replace").splitlines():
                if not line.strip():
                    continue
                try:
                    row = json.loads(line)
                except ValueError:
                    bad += 1
                    continue
                if isinstance(row, dict):
                    rows.append(row)
                else:
                    bad += 1
        say(f"  ledger: {'found' if ledger.is_file() else 'NONE'}; rows {len(rows)}; lines not read as a row {bad}")
        say("  rows by origin:", counts(collections.Counter(label(r.get("origin")) for r in rows)))
        verify = [r for r in rows if r.get("origin") == "verify"]
        say(f"  verify rows: {len(verify)}; by failure label:",
            counts(collections.Counter(label((r.get("gate") or {}).get("failure_label")) for r in verify)))
        crashed = [r for r in rows if crash_of(r) is not None]
        say(f"  rows with a G1 crash event: {len(crashed)}; by origin and its restart's outcome:",
            counts(collections.Counter(label(r.get("origin")) + "/" + label((restart_of(r) or {}).get("outcome"))
                                       for r in crashed)))
        at_limit = [r for r in crashed if (restart_of(r) or {}).get("outcome") == "failed"
                    and (restart_of(r) or {}).get("error_type") == LIMIT]
        for r in at_limit:
            eid = r.get("eval_id")
            eid = eid if isinstance(eid, int) and not isinstance(eid, bool) else "(not an id)"
            say(f"  a crash whose restart failed at the restart limit: eval_id {eid}, origin {label(r.get('origin'))}, "
                f"failure label {label((r.get('gate') or {}).get('failure_label'))}")
            if r.get("origin") == "verify":
                crash_shape.append(eid)
        others_not_reopened = [r for r in crashed if r.get("origin") != "init"
                               and (restart_of(r) or {}).get("outcome") != "reopened"]
        say(f"  crash rows of an origin other than init whose restart is not reopened (A4 line 2 fails on such a row): "
            f"{len(others_not_reopened)}")
        attempts_dir = s / "g1" / "restart_attempts"
        files = sorted(attempts_dir.glob("*.json")) if attempts_dir.is_dir() else []
        unread, by_origin, triggers, errors = 0, collections.Counter(), collections.Counter(), collections.Counter()
        limit_files = 0
        for f in files:
            try:
                data = json.loads(f.read_bytes().decode("utf-8"))
            except ValueError:
                unread += 1
                continue
            if not isinstance(data, dict):
                unread += 1
                continue
            refused = [e for e in events(data) if e.get("event") == "restart" and e.get("error_type") == LIMIT]
            reg = data.get("registration") if isinstance(data.get("registration"), dict) else {}
            by_origin[label(reg.get("origin"))] += 1
            errors[label((data.get("error") or {}).get("type") if isinstance(data.get("error"), dict) else None)] += 1
            for e in refused:
                triggers[label(e.get("trigger"))] += 1
            if refused:
                limit_files += 1
                if reg.get("origin") == "verify":
                    timeout_shape.append(f.name[:8])
        say(f"  restart attempts without a row (g1/restart_attempts): files {len(files)}, not readable {unread}; "
            f"by the attempt's origin: {counts(by_origin)}; by the error's type: {counts(errors)}")
        say(f"  of them with a restart refused at the restart limit: {limit_files}; that restart's trigger: {counts(triggers)}")
    if crash_shape and not timeout_shape:
        shape = "THE CRASH PATH"
        follows = ("no resume; line A runs again in a new run folder on the advising session's word, from the same chain "
                   "folder, and the stopped folder stays as a record (the record check's item 6, A4 line 2, fails on it "
                   "for good)")
    elif timeout_shape and not crash_shape:
        shape = "THE TIMEOUT PATH"
        follows = "step 5b, the resume, on the advising session's word"
    elif crash_shape and timeout_shape:
        shape = "BOTH SHAPES FOUND"
        follows = "not one of the two shapes of the ruling: the advising session reads it"
    else:
        shape = "NEITHER SHAPE: no verify row and no restart attempt of a verify holds a restart refused at the limit"
        follows = "not one of the two shapes of the ruling: the advising session reads it"
    say("SHAPE:", shape)
    say("what follows by 190.6, item 4 (the advising session's ruling, its word alone):", follows)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
