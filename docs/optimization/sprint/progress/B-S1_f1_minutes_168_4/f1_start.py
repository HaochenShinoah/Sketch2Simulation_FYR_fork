"""B-S1, amendment 168, 168.4, item 2: the numbers for the top line when F1 starts, read from
copies of the run's records (the run itself is not touched):
(a) the minutes from the search's start to F1's start, with the two records the times come from;
(b) within them, the minutes of A2's calls and of A4's calls with their waits, and the number of
    calls of each;
(c) the minutes that the crash drill and each restart took.
Prints times (UTC), counts and seconds only, no case value.

Usage: python -I f1_start.py <folder of copies> <run_id of the search invocation>
The folder holds copies of: watchdog.txt and session_log.jsonl (from work/<run_id>/),
a4_events.jsonl (from search/<id>/), llm_calls.jsonl (from agents/), run_manifest.json;
optionally paper_ledger.jsonl and a g1/ folder (from search/<id>/).

Sources and meanings (read from the build's code at ced449f, run_search.py):
- watchdog.txt: one line "<UTC> armed for <s> s: <why>" each time the launcher arms its
  watchdog: "the run's limit" when the search invocation starts, "a HYSYS start" before each
  HYSYS start, "the run's limit again" after it, and "F1's cold verification" when F1 starts
  (pareto F1 is called right after the search returns; its watch is armed first).
- session_log.jsonl: the HYSYS session's events: start (with the seconds the start took),
  restart (G1 after a crash, with the count), recycle (a planned new process every N opens),
  exit.
- a4_events.jsonl: A4's trigger, decision (with a4_s), applied and outcome lines, each with
  its UTC; the crash drill's kill and its end.
- llm_calls.jsonl: one line per try of a model call: agent, call_id, try, timestamp_utc
  (the try's start), duration_s (the try's wall time), llm_duration_s (the model's part).
"""

import datetime as dt
import json
import pathlib
import sys

UTC = dt.timezone.utc
src = pathlib.Path(sys.argv[1])
run_id = sys.argv[2]
FILETIME_EPOCH = dt.datetime(1601, 1, 1, tzinfo=UTC)


def t(s):
    s = str(s).strip()
    if s.endswith("Z"):
        s = s[:-1] + "+00:00"
    return dt.datetime.fromisoformat(s).astimezone(UTC)


def hms(x):
    if x is None:
        return "none"
    if x.microsecond:
        return x.strftime("%H:%M:%S.") + ("%03d" % (x.microsecond // 1000))
    return x.strftime("%H:%M:%S")


def m(sec):
    return "%.1f min" % (sec / 60.0)


def s1(sec):
    return "%.1f s" % sec


def jl(name):
    p = src / name
    if not p.is_file():
        return None
    return [json.loads(x) for x in p.read_text(encoding="utf-8").splitlines() if x.strip()]


def filetime(ft):
    return FILETIME_EPOCH + dt.timedelta(microseconds=int(ft) // 10)


# ---- (a) the search's start and F1's start ----
watch = []
for line in (src / "watchdog.txt").read_text(encoding="utf-8").splitlines():
    if not line.startswith("20"):
        continue  # a traceback dump, if the watchdog fired
    if " armed for " in line:
        at, rest = line.split(" armed for ", 1)
        secs, why = rest.split(" s: ", 1)
        watch.append((t(at), float(secs), why.strip()))
    elif line.rstrip().endswith(" cancelled"):
        watch.append((t(line.split(" ", 1)[0]), None, "cancelled"))

starts = [w for w in watch if w[2] == "the run's limit"]
f1s = [w for w in watch if w[2] == "F1's cold verification"]
manifest = json.loads((src / "run_manifest.json").read_text(encoding="utf-8"))
inv = [i for i in manifest.get("invocations", []) if i.get("run_id") == run_id]
print("== (a) the search's start and F1's start")
print("watchdog.txt lines:", len(watch), "| 'the run's limit':", len(starts), "| 'F1's cold verification':", len(f1s))
t0 = starts[0][0] if starts else None
f1 = f1s[0][0] if f1s else None
print("search start (watchdog.txt, first line 'armed for %s s: the run's limit'): %s" % (
    "%.0f" % starts[0][1] if starts else "?", hms(t0)))
if inv:
    print("search start (run_manifest.json, invocation %s, started_at): %s" % (run_id, inv[0].get("started_at")))
else:
    print("run_manifest.json: no invocation with run_id", run_id)
if f1 is not None:
    print("F1 start (watchdog.txt, line 'armed for %.0f s: F1's cold verification'): %s" % (f1s[0][1], hms(f1)))
    print("(a) search start to F1 start: %s (%s)" % (m((f1 - t0).total_seconds()), s1((f1 - t0).total_seconds())))
    if inv:
        tm = t(inv[0]["started_at"])
        print("    from the manifest's started_at instead: %s" % m((f1 - tm).total_seconds()))
else:
    print("F1 has not started (no line 'F1's cold verification')")
if f1 is not None:
    end = f1
else:  # F1 not started: the interval runs to the latest time that the copied records hold
    stamps = [w[0] for w in watch]
    stamps += [t(e["at"]) for e in (jl("session_log.jsonl") or []) if e.get("at")]
    stamps += [t(e["utc"]) for e in (jl("a4_events.jsonl") or []) if e.get("utc")]
    stamps += [t(c["timestamp_utc"]) + dt.timedelta(seconds=float(c.get("duration_s") or 0.0))
               for c in (jl("llm_calls.jsonl") or []) if c.get("timestamp_utc")]
    end = max(stamps)
print("interval read: %s to %s%s" % (hms(t0), hms(end), "" if f1 is not None else " (F1 not started: the latest time in the copies)"))

# ---- the HYSYS session's events ----
session = jl("session_log.jsonl") or []
kinds = {}
for e in session:
    kinds[e.get("event")] = kinds.get(e.get("event"), 0) + 1
print("session_log.jsonl events:", dict(sorted(kinds.items())))
exits = [e for e in session if e.get("event") == "exit"]
for e in exits:
    print("  HYSYS exit at %s (quit %s, killed %s)" % (hms(t(e["at"])), e.get("quit"), e.get("killed")))

# ---- (b) A2's and A4's calls ----
print("== (b) A2's and A4's calls within the interval")
calls = jl("llm_calls.jsonl") or []
by_call = {}
for c in calls:
    by_call.setdefault((c.get("agent"), c.get("call_id")), []).append(c)
for agent in ("A1", "A2", "A3", "A4"):
    inside, outside = [], []
    for (a, cid), tries in sorted(by_call.items(), key=lambda kv: kv[1][0].get("timestamp_utc") or ""):
        if a != agent:
            continue
        first = min(t(x["timestamp_utc"]) for x in tries)
        last_end = max(t(x["timestamp_utc"]) + dt.timedelta(seconds=float(x.get("duration_s") or 0.0)) for x in tries)
        rec = (cid, first, last_end, tries)
        (inside if (t0 is None or first >= t0) and first <= end else outside).append(rec)
    if not inside and not outside:
        continue
    total = sum((r[2] - r[1]).total_seconds() for r in inside)
    model = sum(float(x.get("llm_duration_s") or 0.0) for r in inside for x in r[3])
    print("%s: %d calls inside (%d tries), %s from each call's first request to its last answer (%s), the model's part %s; %d calls outside the interval" % (
        agent, len(inside), sum(len(r[3]) for r in inside), m(total), s1(total), s1(model), len(outside)))
    for cid, first, last_end, tries in inside:
        print("   %s %s to %s: %s, tries %d, outcomes %s" % (
            agent, hms(first), hms(last_end), s1((last_end - first).total_seconds()), len(tries),
            ",".join(str(x.get("outcome")) for x in tries)))
    for cid, first, last_end, tries in outside:
        print("   (outside) %s %s: %s" % (agent, hms(first), s1((last_end - first).total_seconds())))

events = jl("a4_events.jsonl") or []
trig = {}
for e in events:
    tid = e.get("trigger_id")
    if tid is None:
        continue
    trig.setdefault(tid, {})
    trig[tid].setdefault(e.get("event"), e)
waits, applied_waits, a4s, n_llm, n_fallback = [], [], [], 0, 0
print("A4 triggers (a4_events.jsonl): %d" % len(trig))
for tid, ev in sorted(trig.items(), key=lambda kv: (kv[1].get("trigger") or {}).get("utc") or ""):
    tr, de, ap = ev.get("trigger"), ev.get("decision"), ev.get("applied")
    if tr is None:
        continue
    tt = t(tr["utc"])
    if t0 is not None and tt < t0 or tt > end:
        continue
    w = (t(de["utc"]) - tt).total_seconds() if de else None
    wa = (t(ap["utc"]) - tt).total_seconds() if ap else None
    if w is not None:
        waits.append(w)
    if wa is not None:
        applied_waits.append(wa)
    if de and de.get("a4_s") is not None:
        a4s.append(float(de["a4_s"]))
    if de and de.get("source") == "llm":
        n_llm += 1
    elif de:
        n_fallback += 1
    print("   trigger %s %s (%s): decision %s by %s after %s, applied after %s" % (
        hms(tt), tr.get("kind"), tr.get("phase"), de.get("action") if de else None,
        de.get("source") if de else None, s1(w) if w is not None else "none",
        s1(wa) if wa is not None else "none"))
print("A4: %d decisions (model %d, fallback %d); the search's wait from trigger to decision %s (%s), to the applied decision %s; A4's own a4_s %s" % (
    len(waits), n_llm, n_fallback, m(sum(waits)), s1(sum(waits)), s1(sum(applied_waits)), s1(sum(a4s))))

# ---- (c) the crash drill and each restart ----
print("== (c) the crash drill and each restart")
drill = [e for e in events if e.get("event") == "crash_drill"]
drill_end = [e for e in events if e.get("event") == "crash_drill_ended"]
for d in drill:
    kill = t(d["utc"])
    print("crash drill: kill at %s (pid %s, before row %s, search rows %s)" % (hms(kill), d.get("pid"), d.get("before_eval_id"), d.get("search_rows")))
    for de in drill_end:
        print("   drill ended at %s (wait_s %s)" % (hms(t(de["utc"])), de.get("wait_s")))
    rs = [e for e in session if e.get("event") == "restart" and t(e["at"]) >= kill]
    st = [e for e in session if e.get("event") == "start" and t(e["at"]) >= kill]
    if rs:
        print("   G1 restart at %s (count %s, quit %s)" % (hms(t(rs[0]["at"])), rs[0].get("count"), rs[0].get("quit")))
    if st:
        ready = t(st[0]["at"])
        print("   new HYSYS ready at %s (start took %s s; process created %s): kill to ready %s" % (
            hms(ready), st[0].get("seconds"), hms(filetime(st[0]["started"])), s1((ready - kill).total_seconds())))
    ct = [e for e in events if e.get("event") == "trigger" and e.get("kind") == "crash" and t(e["utc"]) >= kill]
    if ct:
        tid = ct[0].get("trigger_id")
        ap = trig.get(tid, {}).get("applied")
        print("   crash row's trigger at %s: kill to trigger %s" % (hms(t(ct[0]["utc"])), s1((t(ct[0]["utc"]) - kill).total_seconds())))
        if ap:
            print("   A4's decision applied at %s: kill to the search going on %s (%s)" % (
                hms(t(ap["utc"])), s1((t(ap["utc"]) - kill).total_seconds()), m((t(ap["utc"]) - kill).total_seconds())))
if not drill:
    print("crash drill: not yet (no line 'crash_drill' in a4_events.jsonl)")

g1 = src / "g1"
if g1.is_dir():
    for f in sorted(g1.glob("*.json")):
        d = json.loads(f.read_text(encoding="utf-8"))
        evs = (d.get("row") or {}).get("g1_events") or []
        print("g1/%s: %s" % (f.name, ", ".join("%s(%s)" % (e.get("event"), e.get("outcome") or e.get("evidence")) for e in evs)))

prev = None
rows = []
for e in session:
    ev = e.get("event")
    if ev in ("restart", "recycle"):
        prev = e
    elif ev == "start" and prev is not None:
        a, b = t(prev["at"]), t(e["at"])
        rows.append((prev.get("event"), a, b, (b - a).total_seconds(), e.get("seconds"), prev.get("opens"), prev.get("count")))
        prev = None
first_start = next((e for e in session if e.get("event") == "start"), None)
if first_start is not None:
    print("first HYSYS start: ready at %s, took %s s" % (hms(t(first_start["at"])), first_start.get("seconds")))
inside_rows = [r for r in rows if (t0 is None or r[1] >= t0) and r[1] <= end]
for kind in ("restart", "recycle"):
    rr = [r for r in inside_rows if r[0] == kind]
    if rr:
        print("%s: %d within the interval, together %s (%s)" % (kind, len(rr), m(sum(r[3] for r in rr)), s1(sum(r[3] for r in rr))))
    for r in rr:
        print("   %s at %s, new HYSYS ready at %s: %s (start %s s%s)" % (
            kind, hms(r[1]), hms(r[2]), s1(r[3]), r[4],
            (", after %s opens" % r[5]) if r[5] is not None else (", count %s" % r[6] if r[6] is not None else "")))

ledger = jl("paper_ledger.jsonl")
if ledger:
    search_rows = [r for r in ledger if r.get("origin") != "verify"]
    print("paper_ledger.jsonl: %d rows, %d not verify; the last such row (origin %s) at t_since_start_s %s" % (
        len(ledger), len(search_rows), search_rows[-1].get("origin"), search_rows[-1].get("t_since_start_s")))
