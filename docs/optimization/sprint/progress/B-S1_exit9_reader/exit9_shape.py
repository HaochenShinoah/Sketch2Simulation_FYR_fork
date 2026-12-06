"""B-S1 (amendment 190, 190.6, item 4; amendment 194, 194.6, item 2): which shape an exit 9 of line A has, read from the
run folder's own records alone; it prints labels, counts and row ids, never a value of a point, an error's text, a hash or
a run_id. Usage: python -I exit9_shape.py <run folder of line A>   (the folder that holds run_manifest.json and search/)
It reads: run_manifest.json; search/<id>/evaluations.jsonl (the ledger), search/<id>/a4_events.jsonl (the drill's line),
search/<id>/g1/ (checkpoints, their temporary files, restart_attempts/*.json); and, beside the run folder,
<run folder>_logs/start.txt and resume.txt for the person's lines "launcher exit N". It writes nothing.
The two shapes (A-S1's note at 5c478090, read at fb3a9eff, the code of the tag 81450c55):
- the crash path: a verify row (origin verify) holds a G1 crash event and its restart (trigger crash) failed at the
  session's restart limit (outcome failed, error_type RestartLimit); the record check's item 6 (A4 line 2) then fails;
- the timeout path: no such row; the restart refused at the limit is kept in g1/restart_attempts/<uuid>.json (its
  events' restart with error_type RestartLimit, trigger session_unavailable), and the subject at the limit has no row.
194.6, item 2: only the ledger rows whose run_id is that of the last invocation that is no dry run (the reference), and
only the attempt files whose registration.run_id equals it, are counted for a shape; a shape is printed only where
start.txt holds exactly one line "launcher exit", that exit is 9, and the last invocation's ended begins with F1's text
of the restart limit; where resume.txt holds a line "launcher exit" or the manifest more than two invocations, the one
resume is used; the crash rows that are not reopened are counted as A4 line 2 counts them (every row of the ledger, the
drill's own row left out), and the init rows in a count of their own; two more counts: g1/*.json.tmp, and the
checkpoints g1/N.json whose N is no eval_id of the ledger (both 0 before a resume, 194.6, item 3)."""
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


def exit_label(value):
    return value if isinstance(value, str) and re.fullmatch(r"-?[0-9]{1,6}", value) else "(not an exit)"


def an_id(value):
    return value if isinstance(value, int) and not isinstance(value, bool) else None


def events(row):
    ev = row.get("g1_events") if isinstance(row, dict) else None
    return [e for e in ev if isinstance(e, dict)] if isinstance(ev, list) else []


def crash_of(row):
    return next((e for e in events(row) if e.get("event") == "crash"), None)


def restart_of(row):
    return next((e for e in events(row) if e.get("event") == "restart" and e.get("trigger") == "crash"), None)


def counts(counter):
    return ", ".join(f"{k} {v}" for k, v in sorted(counter.items())) or "none"


def read_lines(path):
    """JSON objects of a .jsonl file, and the count of lines that are not one."""
    rows, bad = [], 0
    if path.is_file():
        for line in path.read_bytes().decode("utf-8", errors="replace").splitlines():
            if not line.strip():
                continue
            try:
                obj = json.loads(line)
            except ValueError:
                bad += 1
                continue
            if isinstance(obj, dict):
                rows.append(obj)
            else:
                bad += 1
    return rows, bad


def ended_kind(ended):
    if not isinstance(ended, str):
        return "no ended"
    if ended.startswith(F1_LIMIT):
        return "begins with F1's text of the restart limit"
    if ended.startswith("done:"):
        return "begins with done:"
    if ended.startswith("dry run:"):
        return "begins with dry run:"
    return "begins with another text"


def main(argv):
    if len(argv) != 2:
        raise SystemExit("usage: python -I exit9_shape.py <run folder of line A>")
    run = pathlib.Path(argv[1])
    say("== 190.6, item 4, and 194.6, item 2: the shape of an exit 9 of line A, from the run folder's records (B-S1; "
        "labels and counts only)")
    say("run folder:", run.name, "(exists)" if run.is_dir() else "(NOT FOUND)")
    if not run.is_dir():
        return 2
    reports = []
    logs = run.parent / (run.name + "_logs")
    exits = {}
    for name in ("start.txt", "resume.txt"):
        p = logs / name
        if p.is_file():
            text = p.read_bytes().decode("utf-8-sig", errors="replace")
            exits[name] = re.findall(r"(?m)^launcher exit (\S+) at \d\d:\d\d:\d\d UTC\s*$", text)
            say(f"the person's {name}: lines 'launcher exit': {len(exits[name])}"
                + (f"; exits {', '.join(exit_label(x) for x in exits[name])}" if exits[name] else ""))
        else:
            exits[name] = []
            say(f"the person's {name}: none")
    inv, ref_run_id, last_kind = [], None, "no invocation"
    manifest = run / "run_manifest.json"
    if manifest.is_file():
        try:
            got = json.loads(manifest.read_bytes().decode("utf-8-sig")).get("invocations")
        except (ValueError, AttributeError) as error:
            got = None
            say("run_manifest.json: not readable as JSON (" + type(error).__name__ + ")")
        inv = [i for i in got if isinstance(i, dict)] if isinstance(got, list) else []
        dry = [isinstance(i.get("launcher"), dict) and i["launcher"].get("dry_run") is True for i in inv]
        say(f"run_manifest.json: invocations {len(inv)} (dry runs {sum(dry)}, others {len(inv) - sum(dry)})")
        ref = max((n for n in range(len(inv)) if not dry[n]), default=None)
        for n, i in enumerate(inv):
            say(f"  invocation {n + 1}: {'a dry run' if dry[n] else 'no dry run'}; ended {ended_kind(i.get('ended'))}"
                + ("; THE REFERENCE (the last that is no dry run)" if n == ref else ""))
        if ref is not None and isinstance(inv[ref].get("run_id"), str) and inv[ref].get("run_id"):
            ref_run_id = inv[ref]["run_id"]
        if inv:
            last_kind = ended_kind(inv[-1].get("ended")) + (" (a dry run)" if dry[-1] else "")
    else:
        say("run_manifest.json: none")
    if ref_run_id is None:
        reports.append("no invocation that is no dry run with a run_id: report")
    if exits["resume.txt"] or len(inv) > 2:
        reports.append("the one resume is used: report (194.6, item 2: never step 5b)")
    if not (len(exits["start.txt"]) == 1 and exits["start.txt"][0] == "9"
            and last_kind == "begins with F1's text of the restart limit"):
        reports.append("NOT THE EXIT 9 OF THE RULING: report (start.txt holds " + str(len(exits["start.txt"]))
                       + " lines 'launcher exit'" + (", exit " + exit_label(exits["start.txt"][0]) if len(exits["start.txt"]) == 1 else "")
                       + "; the last invocation's ended " + last_kind + ")")
    searches = sorted(p for p in (run / "search").glob("*") if p.is_dir()) if (run / "search").is_dir() else []
    say(f"search folders: {len(searches)}")
    if len(searches) != 1:
        reports.append(f"{len(searches)} search folders, not one: report")
    crash_shape, timeout_shape, not_clean = [], [], []
    for k, s in enumerate(searches, 1):
        say(f"  search folder {k}:")
        all_rows, bad = read_lines(s / "evaluations.jsonl")
        rows = [r for r in all_rows if ref_run_id is not None and r.get("run_id") == ref_run_id]
        say(f"  ledger: {'found' if (s / 'evaluations.jsonl').is_file() else 'NONE'}; rows {len(all_rows)}, of them of "
            f"the reference run_id {len(rows)} (only these count for a shape), others {len(all_rows) - len(rows)}; "
            f"lines not read as a row {bad}")
        say("  rows of the reference by origin:", counts(collections.Counter(label(r.get("origin")) for r in rows)))
        verify = [r for r in rows if r.get("origin") == "verify"]
        say(f"  verify rows of the reference: {len(verify)}; by failure label:",
            counts(collections.Counter(label((r.get("gate") or {}).get("failure_label")) for r in verify)))
        crashed = [r for r in rows if crash_of(r) is not None]
        say(f"  rows of the reference with a G1 crash event: {len(crashed)}; by origin and its restart's outcome:",
            counts(collections.Counter(label(r.get("origin")) + "/" + label((restart_of(r) or {}).get("outcome"))
                                       for r in crashed)))
        for r in crashed:
            rs = restart_of(r) or {}
            if rs.get("outcome") == "failed" and rs.get("error_type") == LIMIT:
                eid = an_id(r.get("eval_id"))
                say(f"  a crash whose restart failed at the restart limit: eval_id {eid if eid is not None else '(not an id)'}, "
                    f"origin {label(r.get('origin'))}, failure label {label((r.get('gate') or {}).get('failure_label'))}")
                if r.get("origin") == "verify":
                    crash_shape.append(eid)
        # A4 line 2 (a4_correction.py at the tag, lines 1272 to 1283): every row of the ledger; the drill's own row is the
        # row of the single crash_drill line's before_eval_id; every other crash row must show its restart reopened
        a4, a4_bad = read_lines(s / "a4_events.jsonl")
        drills = [e for e in a4 if e.get("event") == "crash_drill"]
        before = an_id(drills[0].get("before_eval_id")) if len(drills) == 1 else None
        drill_row = next((r for r in all_rows if before is not None and r.get("eval_id") == before), None)
        say(f"  a4_events.jsonl: {'found' if (s / 'a4_events.jsonl').is_file() else 'none'}; crash_drill lines "
            f"{len(drills)}; lines not read {a4_bad}; the drill's row: "
            + (f"eval_id {before}, origin {label(drill_row.get('origin'))}, a crash event "
               f"{'yes' if crash_of(drill_row) else 'no'}, its restart {label((restart_of(drill_row) or {}).get('outcome'))}"
               if drill_row is not None else "none found (every crash row is counted below)"))
        others = [r for r in all_rows if r is not drill_row and crash_of(r) is not None]
        bad_others = [r for r in others if (restart_of(r) or {}).get("outcome") != "reopened"]
        say(f"  crash rows not reopened, the drill's own row left out, in every row of the ledger as A4 line 2 reads it: "
            f"{len(bad_others)}; by origin: {counts(collections.Counter(label(r.get('origin')) for r in bad_others))}; "
            f"of them init rows (the first design): {sum(1 for r in bad_others if r.get('origin') == 'init')}")
        for r in bad_others:
            eid = an_id(r.get("eval_id"))
            say(f"    eval_id {eid if eid is not None else '(not an id)'}, origin {label(r.get('origin'))}, label "
                f"{label((r.get('gate') or {}).get('failure_label'))}, restart {label((restart_of(r) or {}).get('outcome'))}")
        g1 = s / "g1"
        tmp = sorted(g1.glob("*.json.tmp")) if g1.is_dir() else []
        tmp_attempts = sorted((g1 / "restart_attempts").glob("*.tmp")) if (g1 / "restart_attempts").is_dir() else []
        ids = {an_id(r.get("eval_id")) for r in all_rows} - {None}
        ckpt, orphan, other_files = 0, 0, 0
        for f in (sorted(g1.glob("*.json")) if g1.is_dir() else []):
            stem = f.name[:-5]
            if re.fullmatch(r"[1-9][0-9]{0,8}", stem):
                ckpt += 1
                if int(stem) not in ids:
                    orphan += 1
            else:
                other_files += 1
        say(f"  194.6, item 2, the two new counts: files g1/*.json.tmp {len(tmp)}; checkpoints g1/N.json whose N is no "
            f"eval_id of the ledger {orphan} (of {ckpt} checkpoints; other .json files in g1 {other_files}; "
            f"temporary files in g1/restart_attempts {len(tmp_attempts)})")
        attempts_dir = g1 / "restart_attempts"
        files = sorted(attempts_dir.glob("*.json")) if attempts_dir.is_dir() else []
        unread, ours, by_origin, triggers, errors, limit_files = 0, 0, collections.Counter(), collections.Counter(), collections.Counter(), 0
        for f in files:
            try:
                data = json.loads(f.read_bytes().decode("utf-8"))
            except ValueError:
                unread += 1
                continue
            if not isinstance(data, dict):
                unread += 1
                continue
            reg = data.get("registration") if isinstance(data.get("registration"), dict) else {}
            if ref_run_id is None or reg.get("run_id") != ref_run_id:
                continue
            ours += 1
            refused = [e for e in events(data) if e.get("event") == "restart" and e.get("error_type") == LIMIT]
            by_origin[label(reg.get("origin"))] += 1
            errors[label((data.get("error") or {}).get("type") if isinstance(data.get("error"), dict) else None)] += 1
            for e in refused:
                triggers[label(e.get("trigger"))] += 1
            if refused:
                limit_files += 1
                if reg.get("origin") == "verify":
                    timeout_shape.append(f.name[:8])
        say(f"  restart attempts without a row (g1/restart_attempts): files {len(files)}, not readable {unread}, of the "
            f"reference run_id {ours} (only these count), others {len(files) - unread - ours}; of the reference, by the "
            f"attempt's origin: {counts(by_origin)}; by the error's type: {counts(errors)}")
        say(f"  of the reference's attempts, with a restart refused at the restart limit: {limit_files}; that restart's "
            f"trigger: {counts(triggers)}")
        if len(drills) != 1:
            not_clean.append(f"{len(drills)} crash_drill lines, not one (A4 line 1 fails)")
        if bad_others:
            not_clean.append(f"{len(bad_others)} crash rows not reopened beside the drill's (A4 line 2 fails on them)")
        if tmp:
            not_clean.append(f"{len(tmp)} files g1/*.json.tmp")
        if orphan:
            not_clean.append(f"{orphan} checkpoints with no row")
    if reports:
        for r in reports:
            say(r)
        say("SHAPE: none printed (194.6, item 2); never step 5b")
        say("what follows: B-S1 reports the exit, this output and 194.6, item 3's lines in its note; the advising session rules")
        return 0
    if crash_shape and not timeout_shape:
        shape = "THE CRASH PATH"
        follows = ("no resume; line A runs again in a new run folder on the advising session's word, from the same chain "
                   "folder, and the stopped folder stays as a record (the record check's item 6, A4 line 2, fails on it "
                   "for good)")
    elif timeout_shape and not crash_shape and not not_clean:
        shape = "THE TIMEOUT PATH"
        follows = ("step 5b, the resume, on the advising session's word alone; the two new counts are 0 and no crash row "
                   "beside the drill's is left without a reopened restart (194.6, item 3)")
    elif timeout_shape and not crash_shape:
        shape = ("NOT CLEAN: a verify's attempt file refused at the restart limit, but " + "; ".join(not_clean)
                 + ": report")
        follows = "not one of the two shapes of the ruling: the advising session reads it; never step 5b"
    elif crash_shape and timeout_shape:
        shape = "BOTH SHAPES FOUND: report"
        follows = "not one of the two shapes of the ruling: the advising session reads it; never step 5b"
    else:
        shape = ("NEITHER SHAPE: no verify row and no restart attempt of a verify of the reference holds a restart "
                 "refused at the limit: report")
        follows = "not one of the two shapes of the ruling: the advising session reads it; never step 5b"
    say("SHAPE:", shape)
    say("what follows by 190.6, item 4, and 194.6 (the advising session's ruling, its word alone):", follows)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
