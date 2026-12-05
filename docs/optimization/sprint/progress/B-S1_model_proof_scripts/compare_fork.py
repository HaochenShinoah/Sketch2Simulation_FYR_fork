"""B-S1, amendment 185, 185.4, item 3: the model proof's fork beside a stored fork, read only.
Usage: python -I compare_fork.py <proof fork folder> <stored fork folder> <detail json out>
Each folder is a run's fork folder (fork_input.json, logs/, outputs/). Read: (a) fork_input.json
(start, end, exit, code commit, the drawing's SHA-256); (b) logs/llm_calls.jsonl, every field of
every call but its text; (c) the graph of the last executor log ([unit] lines: id and HYSYS type)
and logs/step9_topology.json (each unit's feeds and products by stream name): the units by type
and count, the streams' count, and the connections (from unit, to unit) through every stream, a
stream with no producer from '<feed>', one with no consumer to '<product>'; unit names compared
once as written and once with case, spaces and the marks - _ / ( ) . dropped, so that names that
differ only in spelling are listed apart; (d) the basis: the property package of the last executor
log's [basis] line and the components of the code that ran last (outputs/hysys_combined_latest.py),
read by the statements between its `components = [...]` and its `for ... in components:` loop
without running them; (e) the executor runs, the fixer's calls, each run's exit, its solver lines,
and logs/step9_executor_summary.txt. The detail file holds every name; what this prints for the
note holds counts, the HYSYS types and the verdict alone."""

import ast
import collections
import datetime as dt
import json
import pathlib
import re
import sys

A = pathlib.Path(sys.argv[1])
B = pathlib.Path(sys.argv[2])
OUT = pathlib.Path(sys.argv[3])
assert not OUT.exists(), OUT
TEXT_KEYS = {"prompt", "response", "messages", "output", "text", "input", "content", "instructions"}


def minutes(start, end):
    f = "%Y-%m-%dT%H:%M:%SZ"
    try:
        return round((dt.datetime.strptime(end, f) - dt.datetime.strptime(start, f)).total_seconds() / 60.0, 1)
    except (TypeError, ValueError):
        return None


def fork_input(folder):
    p = folder / "fork_input.json"
    if not p.is_file():
        return {"missing": True}
    r = json.loads(p.read_text(encoding="utf-8"))
    return {
        "start_utc": r.get("start_utc"),
        "end_utc": r.get("end_utc"),
        "minutes": minutes(r.get("start_utc"), r.get("end_utc")),
        "exit_code": r.get("exit_code"),
        "code_commit": r.get("code_commit"),
        "image_sha256": (r.get("image") or {}).get("sha256"),
    }


def calls(folder):
    p = folder / "logs" / "llm_calls.jsonl"
    rows = []
    if p.is_file():
        for raw in p.read_text(encoding="utf-8").splitlines():
            if raw.strip():
                r = json.loads(raw)
                rows.append({k: v for k, v in r.items() if k not in TEXT_KEYS})
    return rows


def last_executor_log(folder):
    logs = sorted((folder / "logs").glob("executor_run_*.log"))
    return logs, (logs[-1] if logs else None)


UNIT = re.compile(r"^\[unit\] (.+?) = '(.*)' \(([^,)]+)")
BASIS = re.compile(r"^\[basis\] property package: '([^']*)' \(requested '([^']*)'\)")
EXIT = re.compile(r"^Exit Code: (-?\d+)")


def executor(path):
    text = path.read_text(encoding="utf-8", errors="replace").replace(chr(13), "")
    units, package, solver, summary, code, saved = {}, None, [], [], None, False
    for line in text.split(chr(10)):
        m = UNIT.match(line)
        if m:
            units[m.group(1)] = m.group(3).strip()
            continue
        m = BASIS.match(line)
        if m:
            package = {"used": m.group(1), "requested": m.group(2)}
        if line.startswith("[solver]"):
            solver.append(line)
        if line.startswith("[summary]") and "written to" not in line:
            summary.append(line)
        if line.startswith("Simulation saved at"):
            saved = True
        m = EXIT.match(line)
        if m:
            code = int(m.group(1))
    return {"units": units, "package": package, "solver": solver, "summary": summary, "exit_code": code, "saved": saved}


def norm(name):
    return re.sub(r"[\s\-_/().]", "", name).upper()


def graph(folder):
    logs, last = last_executor_log(folder)
    ex = executor(last) if last else {"units": {}}
    topo_path = folder / "logs" / "step9_topology.json"
    topo = json.loads(topo_path.read_text(encoding="utf-8")) if topo_path.is_file() else {"units": {}}
    units = topo.get("units") or {}
    producers, consumers = collections.defaultdict(list), collections.defaultdict(list)
    for uid, u in units.items():
        for s in u.get("products") or []:
            producers[s].append(uid)
        for s in u.get("feeds") or []:
            consumers[s].append(uid)
    streams = sorted(set(producers) | set(consumers))
    pairs = collections.Counter()
    for s in streams:
        for f in producers.get(s) or ["<feed>"]:
            for t in consumers.get(s) or ["<product>"]:
                pairs[(f, t)] += 1
    types = collections.Counter(ex["units"].get(uid, "<no [unit] line>") for uid in units)
    return {
        "executor_log": last.name if last else None,
        "units": {uid: ex["units"].get(uid) for uid in units},
        "types": dict(sorted(types.items())),
        "streams": streams,
        "pairs": sorted([list(k) + [v] for k, v in pairs.items()]),
        "unlisted_types": sorted(set(ex["units"]) - set(units)),
    }


def components_of(code):
    """The components list after the statements between `components = [...]` and the loop over it."""
    tree = ast.parse(code)
    body = tree.body
    start = None
    for i, s in enumerate(body):
        if (isinstance(s, ast.Assign) and len(s.targets) == 1 and isinstance(s.targets[0], ast.Name)
                and s.targets[0].id == "components" and isinstance(s.value, ast.List)):
            start = i
            break
    if start is None:
        return None, "no module-level `components = [...]`"
    comps, env, notes = [], {}, []

    def strs(node):
        if isinstance(node, (ast.List, ast.Tuple)) and all(isinstance(e, ast.Constant) and isinstance(e.value, str) for e in node.elts):
            return [e.value for e in node.elts]
        if isinstance(node, ast.Name) and node.id in env:
            return list(env[node.id])
        return None

    def run(stmts):
        for s in stmts:
            if (isinstance(s, ast.Assign) and len(s.targets) == 1 and isinstance(s.targets[0], ast.Name)
                    and s.targets[0].id == "components" and ast.unparse(s.value) == "list(dict.fromkeys(components))"):
                comps[:] = list(dict.fromkeys(comps))  # the order-keeping removal of repeats
                notes.append("repeats removed by list(dict.fromkeys(components))")
                continue
            if isinstance(s, ast.Assign) and len(s.targets) == 1 and isinstance(s.targets[0], ast.Name):
                vals = strs(s.value)
                if vals is None:
                    return "stop: " + ast.unparse(s)[:60]
                if s.targets[0].id == "components":
                    comps[:] = vals
                else:
                    env[s.targets[0].id] = vals
                continue
            if isinstance(s, ast.If):
                t = s.test
                if (isinstance(t, ast.Compare) and len(t.ops) == 1 and isinstance(t.ops[0], (ast.In, ast.NotIn))
                        and isinstance(t.left, ast.Constant) and isinstance(t.comparators[0], ast.Name)
                        and t.comparators[0].id == "components"):
                    hit = (t.left.value in comps) == isinstance(t.ops[0], ast.In)
                elif isinstance(t, ast.UnaryOp) and isinstance(t.op, ast.Not) and isinstance(t.operand, ast.Name) and t.operand.id in env:
                    hit = not env[t.operand.id]
                else:
                    return "stop: " + ast.unparse(t)[:60]
                r = run(s.body if hit else s.orelse)
                if r is not None:
                    return r
                continue
            if (isinstance(s, ast.Expr) and isinstance(s.value, ast.Call) and isinstance(s.value.func, ast.Attribute)
                    and isinstance(s.value.func.value, ast.Name) and s.value.func.value.id == "components"):
                m, args = s.value.func.attr, s.value.args
                if m == "remove" and len(args) == 1 and isinstance(args[0], ast.Constant):
                    if args[0].value in comps:
                        comps.remove(args[0].value)
                    continue
                if m in ("extend", "append") and len(args) == 1:
                    vals = strs(args[0]) if m == "extend" else ([args[0].value] if isinstance(args[0], ast.Constant) else None)
                    if vals is None:
                        return "stop: " + ast.unparse(s)[:60]
                    comps.extend(vals)
                    continue
                return "stop: " + ast.unparse(s)[:60]
            if isinstance(s, ast.Raise):
                return "raise: " + ast.unparse(s)[:80]
            if isinstance(s, ast.For) and isinstance(s.iter, ast.Name) and s.iter.id == "components":
                return None
            if isinstance(s, ast.Expr) and isinstance(s.value, ast.Constant):
                continue
            return "stop: " + ast.unparse(s)[:60]
        return None

    end = run(body[start:])
    return comps, end


def basis(folder):
    logs, last = last_executor_log(folder)
    ex = executor(last) if last else {"package": None}
    code_path = folder / "outputs" / "hysys_combined_latest.py"
    comps, end = (None, "no outputs/hysys_combined_latest.py")
    if code_path.is_file():
        comps, end = components_of(code_path.read_text(encoding="utf-8", errors="replace"))
    first = folder / "logs" / "step5_basis_latest_code.py"
    comps5, end5 = (None, "no logs/step5_basis_latest_code.py")
    if first.is_file():
        comps5, end5 = components_of(first.read_text(encoding="utf-8", errors="replace"))
    return {"package": ex["package"], "components_ran": comps, "components_ran_end": end,
            "components_basis_step": comps5, "components_basis_step_end": end5}


def fixer(folder, rows):
    logs, last = last_executor_log(folder)
    runs = []
    for p in logs:
        e = executor(p)
        runs.append({"log": p.name, "exit_code": e["exit_code"], "solver": e["solver"], "summary": e["summary"], "saved": e["saved"]})
    s = folder / "logs" / "step9_executor_summary.txt"
    status = None
    if s.is_file():
        for line in s.read_text(encoding="utf-8", errors="replace").replace(chr(13), "").split(chr(10)):
            if line.startswith("Status:") or line.startswith("Exit Code:"):
                status = (status + "; " if status else "") + line.strip()
    return {"executor_runs": runs, "fixer_calls": sum(1 for r in rows if r.get("label") == "fixer"), "summary_status": status}


def side(folder):
    rows = calls(folder)
    return {"folder": str(folder), "fork_input": fork_input(folder), "calls": rows, "graph": graph(folder),
            "basis": basis(folder), "fixer": fixer(folder, rows)}


a, b = side(A), side(B)
ga, gb = a["graph"], b["graph"]
ua, ub = set(ga["units"]), set(gb["units"])
na = collections.defaultdict(list)
nb = collections.defaultdict(list)
for u in ua:
    na[norm(u)].append(u)
for u in ub:
    nb[norm(u)].append(u)
spelling = sorted([sorted(na[k]), sorted(nb[k])] for k in set(na) & set(nb) if sorted(na[k]) != sorted(nb[k]))
pa = collections.Counter({(norm(f), norm(t)): n for f, t, n in ga["pairs"]})
pb = collections.Counter({(norm(f), norm(t)): n for f, t, n in gb["pairs"]})
only_a = sorted(list(k) + [pa[k]] for k in pa if k not in pb)
only_b = sorted(list(k) + [pb[k]] for k in pb if k not in pa)
count_diff = sorted(list(k) + [pa[k], pb[k]] for k in pa if k in pb and pa[k] != pb[k])
units_only_a = sorted(u for k in set(na) - set(nb) for u in na[k])
units_only_b = sorted(u for k in set(nb) - set(na) for u in nb[k])
type_by_norm_a = {norm(u): t for u, t in ga["units"].items()}
type_by_norm_b = {norm(u): t for u, t in gb["units"].items()}
type_diff = sorted([k, type_by_norm_a[k], type_by_norm_b[k]] for k in set(type_by_norm_a) & set(type_by_norm_b) if type_by_norm_a[k] != type_by_norm_b[k])
ca, cb = a["basis"]["components_ran"], b["basis"]["components_ran"]
comp_only_a = sorted(set(ca or []) - set(cb or [])) if ca is not None and cb is not None else None
comp_only_b = sorted(set(cb or []) - set(ca or [])) if ca is not None and cb is not None else None
same = (not units_only_a and not units_only_b and not only_a and not only_b and not count_diff and not type_diff
        and ga["types"] == gb["types"] and len(ga["streams"]) == len(gb["streams"]))
detail = {
    "proof": a, "stored": b,
    "compare": {
        "units_only_proof": units_only_a, "units_only_stored": units_only_b,
        "names_differing_only_in_spelling": spelling,
        "type_differences": type_diff,
        "connections_only_proof": only_a, "connections_only_stored": only_b, "connection_count_differences": count_diff,
        "components_only_proof": comp_only_a, "components_only_stored": comp_only_b,
        "verdict": "SAME STRUCTURE" if same else "DIFFERS",
    },
}
OUT.write_text(json.dumps(detail, indent=1, ensure_ascii=False) + chr(10), encoding="utf-8", newline=chr(10))

# for the note: counts, HYSYS types and the verdict alone
for name, s in (("proof", a), ("stored", b)):
    fi, g, bs, fx = s["fork_input"], s["graph"], s["basis"], s["fixer"]
    print(f"{name}: exit {fi.get('exit_code')}, {fi.get('minutes')} min ({fi.get('start_utc')} to {fi.get('end_utc')}), code {str(fi.get('code_commit'))[:8]}, drawing {str(fi.get('image_sha256'))[:12]}")
    print(f"  calls {len(s['calls'])}: " + "; ".join(
        f"{r.get('label')} {r.get('model')} {r.get('duration_s')} s in {(r.get('usage') or {}).get('input_tokens')} out {(r.get('usage') or {}).get('output_tokens')} reasoning {((r.get('usage') or {}).get('output_tokens_details') or {}).get('reasoning_tokens')} finish {r.get('finish')} stripped {r.get('stripped_params')} omitted {r.get('omitted_params')}"
        for r in s["calls"]))
    print(f"  call fields: {sorted(set(k for r in s['calls'] for k in r))}")
    print(f"  units {len(g['units'])} by type {g['types']}; streams {len(g['streams'])}; connections {sum(n for _, _, n in g['pairs'])} ({len(g['pairs'])} distinct pairs); [unit] lines not in the topology {len(g['unlisted_types'])}")
    print(f"  basis: package {'as requested' if bs['package'] and bs['package']['used'] else bs['package']}; components that ran {len(bs['components_ran']) if bs['components_ran'] is not None else None} ({bs['components_ran_end'] or 'read to the loop'}); the basis step's {len(bs['components_basis_step']) if bs['components_basis_step'] is not None else None} ({bs['components_basis_step_end'] or 'read to the loop'})")
    print(f"  fixer calls {fx['fixer_calls']}; executor runs {len(fx['executor_runs'])}: " + "; ".join(f"exit {r['exit_code']}, solver {[l.split('=')[-1].strip() for l in r['solver']]}, saved {r['saved']}" for r in fx["executor_runs"]) + f"; summary {fx['summary_status']}")
c = detail["compare"]
print(f"compare: units only in the proof {len(c['units_only_proof'])}, only in the stored {len(c['units_only_stored'])}; names differing only in spelling {len(c['names_differing_only_in_spelling'])}; type differences {len(c['type_differences'])}; connection pairs only in the proof {len(c['connections_only_proof'])}, only in the stored {len(c['connections_only_stored'])}, with other counts {len(c['connection_count_differences'])}; components only in the proof {None if c['components_only_proof'] is None else len(c['components_only_proof'])}, only in the stored {None if c['components_only_stored'] is None else len(c['components_only_stored'])}; package same {a['basis']['package'] == b['basis']['package']}")
print("VERDICT", c["verdict"])
