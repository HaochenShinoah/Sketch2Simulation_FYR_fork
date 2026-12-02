"""R-S1 probe 23c (BRIEF_R-S1_steps.md, task 5; part P7): probe 23b (frozen at 308e7d6) with one change: the new tee's
split is written last, with the solver free, after the open-loop releases (tee_last). Probe 23b was probe 23 (frozen
at 71b31b6) with the return fraction of the new tee (RETURN_FRACTION). The general reaction step on HYSYS, open loop, on a copy of the case of a
passed D0 run. Bench driver (bench inputs and cs4 names stand here). Frozen once it has run on HYSYS.

In order, each step recorded in <try folder>/probe23c_record.json, every COM call in d0_events-style lines of
<try folder>/events.jsonl as it comes:
  0. start: sketch2sim.__file__, this folder's commit and git status (RULES.md section 6).
  1. inputs, read only: the D0 run folder (--d0-from: its d0/<run id>/d0_record.json and completed.hsc); the reactions and
     limits (--reactions, read by reaction_step.read_reactions; --reactions-ref names the git commit it came from, and its
     SHA-256 is recorded; a draft sheet makes this a part test); the bench manifest
     tests/optim/fixtures/cs4_inputs/spec_manifest.json (the feeds S1 and S3 and the units upstream of the beds).
  2. the bench writes, by code, before HYSYS (bench_writes): each with its origin. From the bench manifest (by "bench"):
     the two feeds, V-101's pressure drop, P-101A/B's outlet pressure and efficiency, E-101's and H-101's pressure drop and
     outlet temperature, C-101A/B's outlet pressure and efficiency, the splits of the compressor's tee. From the bench block
     that D0 ran (its completion.tears, by "bench"): the estimates of RCY-1 and RCY-2. Allowed by the advising session (2 Dec,
     about 08:25 UTC; "bench input chosen by R-S1, allowed by the advising session; no bench file holds it"): the new tee
     after P-101A/B with all flow forward but RETURN_FRACTION (1e-6) to the return line (probe 23b's one change: in try
     P7-1 HYSYS took the split (1.0, 0.0) without an error and both fractions then read back empty; the advising session
     allowed 1e-6, 2 Dec, about 08:50 UTC); RCY-3's estimate at zero molar flow, first at the fresh toluene feed's
     temperature and composition and P-101A/B's outlet pressure, then, after the first release, at the pump outlet's
     temperature and pressure and the drum liquid's composition as HYSYS reads them.
  3. the light gate: the marker first and exclusively, no other marker, the census, both protected oracle cases hashed;
     the D0 case COPIED into the try folder, and only the copy opened.
  4. HYSYS: the session's start check; open the copy; the bench writes but the new tee's split under one hold, one
     release, the wait until IsSolving reads false; RCY-3's estimate refined, one more release; every Recycle stays
     ignored; then (probe 23c's one change) the new tee's split written with the solver free, the wait until
     IsSolving reads false, the split read again, the flows of the tee's products read before and after; then
     reaction_step.run(block, d0_record, reactions, {}, limits=limits) with a minimal block (call, hold, release,
     wait_idle; every label must be a registry id with status verified or recorded); its record is
     <try folder>/steps/1_reaction.json. No model call. The session quit; a wall deadline (default 30 min) ends only the
     session's own HYSYS.
  5. after: the census until no new AspenHysys.exe runs (at most 3 min), the protected hashes, the marker removed only when
     clean, files_sha256.json.
Exit codes: 0 the step's record reads ok; 1 the step ran and is not ok, or a write failed; 2 refused before HYSYS;
5 a protected hash changed; 9 a HYSYS left or an error after the start (marker kept); 11 the wall deadline.
"""

from __future__ import annotations

import argparse
import datetime as dt
import hashlib
import json
import math
import os
import shutil
import subprocess
import sys
import threading
import time
import traceback
from pathlib import Path

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[1]
MANIFEST = REPO / "tests" / "optim" / "fixtures" / "cs4_inputs" / "spec_manifest.json"
UPSTREAM_UNITS = ("V-101", "P-101A/B", "E-101", "H-101", "C-101A/B")
SPLIT_TEES = ("TEE_FROM_C-101A/B",)
FEEDS = ("S1", "S3")
NEW_TEE, NEW_TEE_FORWARD = "TEE_FROM_P-101A/B", "S2"
# Probe 23b's one change. In try P7-1 (probe 23, 2 Dec 08:37 UTC) HYSYS took the new tee's split (1.0, 0.0) without an
# error and both fractions then read back empty (-32767): a split of exactly (1, 0) is refused (an
# exact 0 on two products sits beside an exact 1, so the try cannot tell which). The advising session allowed
# 1e-6 for the return line (2 Dec, about 08:50 UTC), a bench input of this driver only.
RETURN_FRACTION = 1e-6
# Probe 23c's one change (the advising session, 2 Dec, received 09:05 UTC). In try P7-2 (probe 23b, 09:00 UTC) the split
# (0.999999, 1e-6) written under the hold read back empty too, and later held writes of Recycle outlet streams then read
# back empty as well. Here the new tee's split is written last, with the solver free, after the open-loop releases.
ALLOWED = "bench input chosen by R-S1, allowed by the advising session (2 Dec, about 08:25 UTC); no bench file holds it"
SETTLE_S, SETTLE_POLL_S, IDLE_POLL_S = 180.0, 10.0, 0.25
HOOKS: dict = {}  # stand-in tests only: "session", "census", "step", "exit", "registry"


def utc() -> str:
    return dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with open(path, "rb") as handle:
        for chunk in iter(lambda: handle.read(1 << 20), b""):
            digest.update(chunk)
    return digest.hexdigest()


def write_json(path: Path, data: object) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, indent=2, ensure_ascii=False, default=str) + "\n", encoding="utf-8")


def git(*args: str) -> str:
    out = subprocess.run(["git", "--no-optional-locks", "-C", str(REPO), *args], capture_output=True, text=True, errors="replace")
    return out.stdout.strip()


def census_now() -> dict:
    if "census" in HOOKS:
        return HOOKS["census"]()
    from sketch2sim.optim.hysys.processes import WindowsProcessTable, census

    c = census(WindowsProcessTable())
    return {"time_utc": utc(), "listed": sorted(c.listed), "running": sorted(c.running),
            "unreadable": sorted(c.unreadable), "error": c.error}


def registry_status() -> dict:
    if "registry" in HOOKS:
        return HOOKS["registry"]
    data = json.loads((REPO / "sketch2sim" / "optim" / "hysys" / "hysys_com_facts.json").read_text(encoding="utf-8"))
    return {m["id"]: m["status"] for m in data["members"]}


# -- the bench writes (pure) -----------------------------------------------------------------------------------------


def _number(entry, where):
    if not isinstance(entry, dict) or "value" not in entry:
        raise ValueError(f"{where}: no value")
    return float(entry["value"]), str(entry.get("unit") or "")


def _fractions(comp, where):
    raw = comp.get("value", comp) if isinstance(comp, dict) else None
    if not isinstance(raw, dict):
        raise ValueError(f"{where}: no composition")
    out = {k: float(v) for k, v in raw.items() if isinstance(v, (int, float)) and not isinstance(v, bool)}
    if not out or abs(sum(out.values()) - 1.0) > 1e-6:
        raise ValueError(f"{where}: fractions {out} do not sum to 1")
    return out


def _vector(fractions, order):
    unknown = sorted(set(fractions) - set(order))
    if unknown:
        raise ValueError(f"species {unknown} are not in the component order {order}")
    return [fractions.get(c, 0.0) for c in order]


def bench_writes(manifest: dict, d0_record: dict) -> list[dict]:
    """Every value written before the reaction step, in order, each with its target, member, value, unit and origin."""
    ht = d0_record["handle_table"]
    order = list(d0_record["component_order"])
    ops = d0_record["structure_operations"]

    def stream(sid):
        return ht["streams"][sid]["hysys_name"]

    def unit(uid):
        entry = ht["units"][uid]
        return entry["hysys_name"] if "hysys_name" in entry else entry["objects"][0]["hysys_name"]

    def stream_writes(name, T, P, flow, x, origin, flow_label="material_stream.MolarFlow.SetValue.call.2"):
        return [
            {"kind": "stream", "name": name, "member": "Temperature", "how": "set_value", "value": T[0], "unit": T[1],
             "label": "material_stream.Temperature.SetValue.call.3", "read": "material_stream.Temperature.GetValue.call",
             "origin": origin},
            {"kind": "stream", "name": name, "member": "Pressure", "how": "set_value", "value": P[0], "unit": P[1],
             "label": "material_stream.Pressure.SetValue.call", "origin": origin},
            {"kind": "stream", "name": name, "member": "MolarFlow", "how": "set_value", "value": flow[0], "unit": flow[1],
             "label": flow_label, "origin": origin},
            {"kind": "stream", "name": name, "member": "ComponentMolarFraction", "how": "set_values", "value": _vector(x, order),
             "unit": "", "label": "material_stream.ComponentMolarFraction.SetValues.call", "origin": origin},
        ]

    writes: list[dict] = []
    bench = {"by": "bench", "file": "tests/optim/fixtures/cs4_inputs/spec_manifest.json"}
    for sid in FEEDS:
        s = manifest["streams"][sid]
        writes += stream_writes(stream(sid), _number(s["T"], sid), _number(s["P"], sid), _number(s["molar_flow"], sid),
                                _fractions(s["composition"], sid), {**bench, "ref": f"streams.{sid}"})
    for uid in UPSTREAM_UNITS:
        specs = manifest["units"][uid].get("specs") or {}
        name = unit(uid)
        products = ops[name]["products"]
        for key, entry in specs.items():
            value, u = _number(entry, f"{uid}.{key}")
            origin = {**bench, "ref": f"units.{uid}.specs.{key}"}
            if key == "PressureDrop":
                writes.append({"kind": "operation", "name": name, "member": "PressureDrop", "how": "set_value", "value": value,
                               "unit": u, "label": "heater.PressureDrop.SetValue.call", "origin": origin})
            elif key == "VesselPressureDrop":
                writes.append({"kind": "operation", "name": name, "member": "VesselPressureDrop", "how": "set_value",
                               "value": value, "unit": u, "label": "vessel.VesselPressureDrop.SetValue.call",
                               "read": "vessel.VesselPressureDrop.GetValue.call.2", "origin": origin})
            elif key in ("product_temperature", "product_pressure"):
                member = "Temperature" if key == "product_temperature" else "Pressure"
                writes.append({"kind": "stream", "name": products[0], "member": member, "how": "set_value", "value": value,
                               "unit": u, "label": f"material_stream.{member}.SetValue.call", "origin": origin})
            elif key == "efficiency":
                kind = "pump" if ops[name]["type"] == "pumpop" else "compressor"
                member = "AdiabaticEfficiencyValue" if kind == "pump" else "CompAdiabaticEffValue"
                writes.append({"kind": "operation", "name": name, "member": member, "how": "put", "value": value, "unit": u,
                               "label": f"{kind}.{member}.put", "origin": origin})
            else:
                raise ValueError(f"{uid}.{key}: the driver writes no such spec")
    for uid in SPLIT_TEES:
        splits = {stream(s["to"]): float(s["fraction"]) for s in manifest["units"][uid]["splits"]}
        writes.append({"kind": "operation", "name": unit(uid), "member": "SplitsValue", "how": "splits", "value": splits,
                       "unit": "", "label": "tee.SplitsValue.put", "origin": {**bench, "ref": f"units.{uid}.splits"}})
    forward = stream(NEW_TEE_FORWARD)
    tee_name = unit(NEW_TEE)
    writes.append({"kind": "operation", "name": tee_name, "member": "SplitsValue", "how": "splits",
                   "value": {p: (1.0 - RETURN_FRACTION * (len(ops[tee_name]["products"]) - 1) if p == forward else RETURN_FRACTION)
                             for p in ops[tee_name]["products"]}, "unit": "",
                   "label": "tee.SplitsValue.put",
                   "origin": {"by": "allowed", "text": ALLOWED, "reason": "the drawing prints no flow on the feed-pump return line, so the tee starts with all flow forward but 1e-6 to the return line: a split of exactly (1, 0) is refused by HYSYS (try P7-1); the 1e-6 allowed by the advising session (2 Dec, about 08:50 UTC)"}})
    tears = {t["recycle_unit"]: t for t in d0_record["completion"]["tears"]}
    for rcy in ("RCY-1", "RCY-2"):
        est = tears[rcy]["estimate"]
        name = ht["units"][rcy]["estimate"]["hysys_name"]
        writes += stream_writes(name, (float(est["T"]), est["unit_T"]), (float(est["P"]), est["unit_P"]),
                                (float(est["molar_flow"]), "kgmole/h"), _fractions(est["composition"], rcy),
                                {"by": "bench", "file": "the bench block that D0 ran (d0_record.json, completion.tears)", "ref": rcy})
    s1 = manifest["streams"]["S1"]
    pump_p = _number(manifest["units"]["P-101A/B"]["specs"]["product_pressure"], "P-101A/B")
    writes += stream_writes(ht["units"]["RCY-3"]["estimate"]["hysys_name"], _number(s1["T"], "S1"), pump_p, (0.0, "kgmole/h"),
                            _fractions(s1["composition"], "S1"),
                            {"by": "allowed", "text": ALLOWED, "pass": "seed",
                             "ref": "temperature and composition: streams.S1 of the bench manifest; pressure: units.P-101A/B.specs.product_pressure",
                             "reason": "a zero-flow estimate leaves the drum's balance as it is; its state is refined from the solved open loop"})
    return writes


# -- the minimal block -----------------------------------------------------------------------------------------------


class MinimalBlock:
    """The door's block as reaction_step calls it: call (logged before and after; a registry id with status verified or
    recorded), hold, release (then IsSolving read until false, under a deadline), wait_idle."""

    def __init__(self, session, log, registry, deadline_s: float):
        self.session, self.log, self.registry, self.deadline_s = session, log, registry, deadline_s
        self.case = session.case
        self.hold_no = 0
        self.seq = 0

    def call(self, label, fn, record):
        if self.registry.get(label) not in ("verified", "recorded"):
            raise RuntimeError(f"{label!r} is not a verified registry id")
        self.seq += 1
        seq = self.seq
        self.log("call_begin", {"seq": seq, "label": label, "hold": self.hold_no if self.session.held else 0,
                                "object_name": dict(record).get("name"), **dict(record)})
        try:
            result = fn()
        except Exception as error:
            self.log("call_end", {"seq": seq, "label": label, "ok": False, "error": f"{type(error).__name__}: {error}"})
            raise
        self.log("call_end", {"seq": seq, "label": label, "ok": True, "result": repr(result)[:300]})
        return result

    def hold(self):
        self.session.hold()
        self.hold_no += 1
        self.log("hold", {"hold": self.hold_no})
        return self.hold_no

    def _settle(self):
        begun, reads = time.monotonic(), 0
        while True:
            solver = self.call("simulation_case.Solver.get", lambda: self.session.case.Solver, {})
            busy = bool(self.call("solver.IsSolving.get", lambda: solver.IsSolving, {}))
            reads += 1
            if not busy:
                return {"seconds": round(time.monotonic() - begun, 3), "settle_reads": reads}
            time.sleep(IDLE_POLL_S)

    def release(self):
        with self.session.deadline(self.deadline_s):
            self.session.release()
            out = self._settle()
        self.log("release", out)
        return out

    def wait_idle(self):
        with self.session.deadline(self.deadline_s):
            out = self._settle()
        self.log("wait_idle", out)
        return out


def apply_write(block, w, tol=1e-6) -> dict:
    """One bench write through the block, read back."""
    fs = block.call("simulation_case.Flowsheet.get", lambda: block.case.Flowsheet, {})
    if w["kind"] == "stream":
        obj = block.call("collection.Item.get", lambda: fs.MaterialStreams.Item(w["name"]), {"name": w["name"]})
    else:
        obj = block.call("flowsheet.Operations.Item.get", lambda: fs.Operations.Item(w["name"]), {"name": w["name"]})
    rec = {"name": w["name"], "member": w["member"], "value": w["value"], "unit": w["unit"], "origin": w["origin"]}
    where = {"name": w["name"]}
    if w["how"] == "set_value":
        block.call(w["label"], lambda: getattr(obj, w["member"]).SetValue(w["value"], w["unit"]), rec)
        read = w.get("read") or w["label"].replace(".SetValue.call.2", ".GetValue.call").replace(".SetValue.call", ".GetValue.call")
        back = block.call(read, lambda: getattr(obj, w["member"]).GetValue(w["unit"]), where)
    elif w["how"] == "set_values":
        block.call(w["label"], lambda: obj.ComponentMolarFraction.SetValues(w["value"], ""), rec)
        back = list(block.call("material_stream.ComponentMolarFractionValue.get", lambda: obj.ComponentMolarFractionValue, where))
    elif w["how"] == "put":
        block.call(w["label"], lambda: setattr(obj, w["member"], w["value"]), rec)
        back = block.call(w["label"][: -len(".put")] + ".get", lambda: getattr(obj, w["member"]), where)
    else:  # splits, in the order AttachedProducts lists the products
        names = list(block.call("unit_operation.AttachedProducts.Names.get", lambda: obj.AttachedProducts.Names, where))
        if sorted(names) != sorted(w["value"]):
            raise RuntimeError(f"{w['name']}: its products {names} are not the split's names {sorted(w['value'])}")
        vector = [w["value"][n] for n in names]
        block.call(w["label"], lambda: setattr(obj, "SplitsValue", vector), {**rec, "value": vector})
        back = list(block.call("tee.SplitsValue.get", lambda: obj.SplitsValue, where))
        rec["value"] = vector
    want = rec["value"]
    same = (all(abs(float(a) - float(b)) <= tol * max(1.0, abs(float(b))) for a, b in zip(back, want)) and len(list(back)) == len(want)
            if isinstance(want, list) else abs(float(back) - float(want)) <= tol * max(1.0, abs(float(want))))
    rec.update(read_back=list(back) if isinstance(want, list) else back, ok=bool(same))
    return rec


# -- main --------------------------------------------------------------------------------------------------------------


def _flows(block, names) -> dict:
    """The molar flows (kgmole/h) of the named streams as HYSYS holds them; -32767 is unknown."""
    fs = block.call("simulation_case.Flowsheet.get", lambda: block.case.Flowsheet, {})
    out = {}
    for name in names:
        s = block.call("collection.Item.get", lambda: fs.MaterialStreams.Item(name), {"name": name})
        out[name] = block.call("material_stream.MolarFlow.GetValue.call", lambda: s.MolarFlow.GetValue("kgmole/h"),
                               {"name": name})
    return out


def tee_last(block, w, record, tol=1e-6) -> dict:
    """Probe 23c's one change: the new tee's split written with the solver free, after the open-loop releases; the
    flows of its products read before and after, and the split read again once IsSolving reads false."""
    products = list(w["value"])
    record["tee_products_before_split"] = _flows(block, products)
    with block.session.deadline(block.deadline_s):  # the solve downstream of the tee may run inside this write
        rec = apply_write(block, w, tol)
    rec["solver"], rec["ok_at_write"] = "free", rec["ok"]
    rec["idle"] = block.wait_idle()
    fs = block.call("simulation_case.Flowsheet.get", lambda: block.case.Flowsheet, {})
    obj = block.call("flowsheet.Operations.Item.get", lambda: fs.Operations.Item(w["name"]), {"name": w["name"]})
    back = list(block.call("tee.SplitsValue.get", lambda: obj.SplitsValue, {"name": w["name"]}))
    want = rec["value"]
    rec["read_back_idle"] = back
    rec["ok"] = len(back) == len(want) and all(
        abs(float(a) - float(b)) <= tol * max(1.0, abs(float(b))) for a, b in zip(back, want))
    record["tee_products_after_split"] = _flows(block, products)
    return rec


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--d0-from", type=Path, required=True, help="a passed D0 run folder (holds d0/<run id>/)")
    ap.add_argument("--reactions", type=Path, required=True)
    ap.add_argument("--reactions-ref", default="", help="the git commit the reactions file came from")
    ap.add_argument("--reactions-sha256", default="", help="refuse a reactions file of another SHA-256")
    ap.add_argument("--runs-root", type=Path, required=True)
    ap.add_argument("--run-name", required=True)
    ap.add_argument("--marker", type=Path, required=True)
    ap.add_argument("--deadline-min", type=float, default=30.0)
    ap.add_argument("--release-s", type=float, default=120.0)
    ap.add_argument("--account", default="machine A, first account")
    ap.add_argument("--protected", nargs="*", default=[], help="PATH=SHA256 pairs: both oracle cases of RULES.md section 5")
    args = ap.parse_args(argv)

    import sketch2sim
    from sketch2sim.optim import reaction_step

    run = (args.runs_root / args.run_name).resolve()
    record: dict = {"format": "r-s1-probe23c-record-1",
                    "change": "probe 23b at 308e7d6 with one change: the new tee's split written last, with the solver free, after the "
                              "open-loop releases (try P7-2); probe 23b: probe 23 at 71b31b6 with the new tee's return "
                              f"fraction {RETURN_FRACTION} in place of 0 (try P7-1)", "start_utc": utc(), "sketch2sim_file": sketch2sim.__file__,
                    "folder": str(REPO), "commit": git("rev-parse", "HEAD"), "git_status": git("status", "--porcelain").splitlines(),
                    "driver_sha256": sha256(Path(__file__)), "args": {k: str(v) for k, v in vars(args).items()}}
    problems: list[str] = []
    if not str(Path(sketch2sim.__file__).resolve()).startswith(str(REPO)):
        problems.append(f"sketch2sim resolves to {sketch2sim.__file__}, not under {REPO} (set PYTHONPATH)")
    if run.exists():
        problems.append(f"the try folder exists: {run}")
    if args.reactions_sha256 and args.reactions.is_file() and sha256(args.reactions) != args.reactions_sha256:
        problems.append(f"the reactions file's SHA-256 is {sha256(args.reactions)}, not {args.reactions_sha256}")
    records = sorted(args.d0_from.glob("d0/*/d0_record.json"))
    if len(records) != 1:
        problems.append(f"the D0 folder holds {len(records)} d0_record.json, not one")
    try:
        reactions, limits = reaction_step.read_reactions(args.reactions)
        record["reactions"] = {"path": str(args.reactions), "sha256": sha256(args.reactions), "ref": args.reactions_ref,
                               "note": "the custodian's sheet; a draft until Haochen has checked it: a part test"}
        record["limits"] = [vars(x) for x in limits]
        d0_record = json.loads(records[0].read_text(encoding="utf-8")) if len(records) == 1 else None
        manifest = json.loads(MANIFEST.read_text(encoding="utf-8"))
        writes = bench_writes(manifest, d0_record) if d0_record else []
    except Exception as error:  # noqa: BLE001
        problems.append(f"inputs: {type(error).__name__}: {error}")
    if problems:
        print(json.dumps({"refused": problems}, indent=2))
        return 2
    case_src = records[0].parent / "completed.hsc"
    record.update(d0_record={"path": str(records[0]), "sha256": sha256(records[0])},
                  case_source={"path": str(case_src), "sha256": sha256(case_src)},
                  manifest={"path": str(MANIFEST), "sha256": sha256(MANIFEST)}, bench_writes_planned=len(writes))
    # the light gate
    marker = args.marker.resolve()
    marker.parent.mkdir(parents=True, exist_ok=True)
    try:
        with open(marker, "x", encoding="utf-8") as handle:
            handle.write(f"stream: R-S1\naccount: {args.account}\ncommand: {' '.join(sys.argv)}\nrun folder: {run}\n"
                         f"written: {utc()}\ndeadline: {args.deadline_min} min\n"
                         "start no HYSYS on this machine, by hand included, while this file stands\n")
    except FileExistsError:
        print(json.dumps({"refused": [f"the marker exists: {marker}"]}))
        return 2
    gate = []
    if len(args.protected) < 2:
        gate.append("the light gate needs both protected oracle cases with their hashes (--protected)")
    others = sorted(p.name for p in marker.parent.glob("HYSYS_IN_USE_*.md") if p.resolve() != marker)
    if others:
        gate.append(f"marker files stand: {others}")
    before = census_now()
    if before["error"] or before["running"] or before["unreadable"]:
        gate.append(f"census before: {before}")
    protected = {}
    for pair in args.protected:
        path, _, expected = pair.partition("=")
        protected[path] = {"expected": expected, "before": sha256(Path(path)) if Path(path).is_file() else None}
        if protected[path]["before"] != expected:
            gate.append(f"protected hash before differs: {path}")
    if gate:
        marker.unlink()
        print(json.dumps({"refused": gate}, indent=2))
        return 2
    run.mkdir(parents=True)
    case_copy = run / "case_copy.hsc"
    shutil.copy2(case_src, case_copy)
    shutil.copy2(Path(__file__), run / "probe23c_driver.py")
    record.update(census_before=before, protected=protected, marker=str(marker),
                  case_copy={"path": str(case_copy), "sha256": sha256(case_copy)})
    write_json(run / "probe23c_record.json", record)
    events_path, lock = run / "events.jsonl", threading.Lock()

    def log(event, data) -> None:
        line = json.dumps({"t": utc(), "event": event, **dict(data)}, ensure_ascii=False, default=str)
        with lock, open(events_path, "a", encoding="utf-8") as handle:
            handle.write(line + "\n")

    from sketch2sim.optim.hysys import HysysSession

    session = HOOKS["session"](log) if "session" in HOOKS else HysysSession(log=log)
    step_run = HOOKS.get("step", reaction_step.run)
    leave = HOOKS.get("exit", os._exit)
    fired = threading.Event()

    def deadline() -> None:
        fired.set()
        try:
            pid, started = session.own_pid, session.own_started
            killed = bool(session.processes.kill(pid, started)) if pid else None
            for _ in range(30):
                if not pid or pid not in census_now()["running"]:
                    break
                time.sleep(0.5)
            for path, entry in protected.items():
                entry["after"] = sha256(Path(path)) if Path(path).is_file() else None
            record.update(wall_deadline={"minutes": args.deadline_min, "pid": pid, "killed": killed},
                          protected_equal=all(e.get("after") == e["expected"] for e in protected.values()))
            write_json(run / "probe23c_record.json", record)
            print(json.dumps({"wall_deadline": record["wall_deadline"], "marker_kept": str(marker)}), flush=True)
        finally:
            leave(11)

    timer = threading.Timer(args.deadline_min * 60.0, deadline)
    timer.daemon = True
    code = 9
    try:
        timer.start()
        session.start()
        record["hysys_pid"] = session.own_pid
        session.open(case_copy)
        block = MinimalBlock(session, log, registry_status(), args.release_s)
        last = [w for w in writes if w["how"] == "splits" and w["origin"].get("by") == "allowed"]
        if len(last) != 1:
            raise RuntimeError(f"probe 23c expects one allowed split (the new tee's), found {len(last)}")
        block.hold()
        done = [apply_write(block, w) for w in writes if w is not last[0]]
        record["bench_writes"] = done
        bad = [f"{w['name']}.{w['member']}" for w in done if not w["ok"]]
        if bad:
            raise RuntimeError(f"bench writes that did not read back: {bad}")
        record["open_loop_first_release"] = block.release()
        # RCY-3's estimate refined from the solved open loop (still zero flow)
        ht, ops = d0_record["handle_table"], d0_record["structure_operations"]
        pump = ht["units"]["P-101A/B"]["hysys_name"]
        outlet, suction = ops[pump]["products"][0], ops[pump]["feeds"][0]
        fs = block.call("simulation_case.Flowsheet.get", lambda: block.case.Flowsheet, {})
        s_out = block.call("collection.Item.get", lambda: fs.MaterialStreams.Item(outlet), {"name": outlet})
        s_in = block.call("collection.Item.get", lambda: fs.MaterialStreams.Item(suction), {"name": suction})
        T = block.call("material_stream.Temperature.GetValue.call", lambda: s_out.Temperature.GetValue("C"), {"name": outlet})
        P = block.call("material_stream.Pressure.GetValue.call", lambda: s_out.Pressure.GetValue("kPa"), {"name": outlet})
        x = list(block.call("material_stream.ComponentMolarFractionValue.get", lambda: s_in.ComponentMolarFractionValue, {"name": suction}))
        refine = []
        if all(isinstance(v, (int, float)) and v != -32767 and math.isfinite(v) for v in (T, P, *x)):
            est = ht["units"]["RCY-3"]["estimate"]["hysys_name"]
            origin = {"by": "allowed", "text": ALLOWED, "pass": "refined",
                      "reason": "zero flow at the pump outlet's temperature and pressure and the drum liquid's composition, as HYSYS read them in the open loop"}
            refine = [
                {"kind": "stream", "name": est, "member": "Temperature", "how": "set_value", "value": float(T), "unit": "C",
                 "label": "material_stream.Temperature.SetValue.call.3", "read": "material_stream.Temperature.GetValue.call",
                 "origin": origin},
                {"kind": "stream", "name": est, "member": "Pressure", "how": "set_value", "value": float(P), "unit": "kPa",
                 "label": "material_stream.Pressure.SetValue.call", "origin": origin},
                {"kind": "stream", "name": est, "member": "ComponentMolarFraction", "how": "set_values", "value": [float(v) for v in x],
                 "unit": "", "label": "material_stream.ComponentMolarFraction.SetValues.call", "origin": origin},
            ]
            block.hold()
            done += [apply_write(block, w) for w in refine]
            bad = [f"{w['name']}.{w['member']}" for w in done if not w["ok"]]
            if bad:
                raise RuntimeError(f"bench writes that did not read back: {bad}")
            record["open_loop_second_release"] = block.release()
        else:
            record["rcy3_refine"] = f"not refined: the pump outlet or the drum liquid read unknown ({T}, {P}, {x})"
        done.append(tee_last(block, last[0], record))
        record["bench_writes"] = done
        if not done[-1]["ok"]:
            raise RuntimeError(f"the new tee's split, written with the solver free, read back {done[-1]['read_back_idle']}")
        failed = [w for w in done if not w["ok"]]
        step_record = step_run(block, d0_record, reactions, {}, limits=limits)
        write_json(run / "steps" / "1_reaction.json", {**step_record, "n": 1, "round": 0, "by": "driver", "call_id": None,
                                                        "block": "probe 23's minimal block"})
        record["step"] = {"ok": step_record.get("ok"), "error": step_record.get("error"),
                          "met": (step_record.get("result") or {}).get("met"), "seconds": step_record.get("seconds")}
        code = 0 if step_record.get("ok") and not failed else 1
        if code == 0 and not session.held:
            saved = run / "p7_case.hsc"
            session.save_as(saved)
            for _ in range(40):
                if saved.exists():
                    break
                time.sleep(0.25)
            record["saved_case"] = {"path": str(saved), "sha256": sha256(saved) if saved.exists() else None}
    except Exception as error:  # noqa: BLE001
        record["error"] = {"error": f"{type(error).__name__}: {error}", "traceback": traceback.format_exc()[-3000:]}
        code = 1
    finally:
        try:
            session.quit()
        except Exception as error:  # noqa: BLE001
            record["quit_error"] = f"{type(error).__name__}: {error}"
        timer.cancel()
    if fired.is_set():
        if "exit" in HOOKS:
            return 11
        time.sleep(3600)
    record["end_utc"] = utc()
    censuses = [census_now()]
    settle_until = time.monotonic() + (0 if "census" in HOOKS else SETTLE_S)
    new = lambda c: sorted((set(c["running"]) | set(c["unreadable"])) - set(before["listed"]))  # noqa: E731
    while (new(censuses[-1]) or censuses[-1]["error"]) and time.monotonic() < settle_until:
        time.sleep(SETTLE_POLL_S)
        censuses.append(census_now())
    for path, entry in protected.items():
        entry["after"] = sha256(Path(path)) if Path(path).is_file() else None
    equal = all(e["after"] == e["expected"] for e in protected.values())
    left = new(censuses[-1])
    clean = equal and not left and not censuses[-1]["error"] and session.own_pid is None and "quit_error" not in record
    record.update(census_after=censuses, hysys_running_after=left, protected_equal=equal, exit=code, marker_removed=clean)
    write_json(run / "probe23c_record.json", record)
    write_json(run / "files_sha256.json", {str(p.relative_to(run)).replace("\\", "/"): sha256(p)
                                           for p in sorted(run.rglob("*")) if p.is_file() and p.name != "files_sha256.json"})
    if clean:
        marker.unlink()
    print(json.dumps({k: record.get(k) for k in ("step", "error", "exit", "hysys_running_after", "protected_equal", "marker_removed",
                                                 "commit")}, indent=2, default=str)[:3000])
    if not equal:
        return 5
    if not clean:
        return 9
    return code


if __name__ == "__main__":
    sys.exit(main())
