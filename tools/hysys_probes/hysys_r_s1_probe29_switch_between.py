"""R-S1 probe 29 (task 7; part P9 on whole cs4): probe 28 (frozen at 44be359) with one change (the advising session,
2 Dec, about 10:25 UTC): the switch of the column to its final specifications comes between the closures: after the
cold seeds, the downstream values and the column on its start-up set, the Recycles whose loops hold no column are
closed, then the column is switched and run, then the Recycles whose loops pass through it are closed. After each step
a snapshot: the column's state, each Recycle's state and iterations, each bed's outlet against the sheet's limit;
at the end the distance of both tears to probe 25's. A bed over its limit at the end is recorded, not resized.

Probe 28 was: probe 27 (frozen at a754466) with one change (the advising session,
2 Dec, about 10:20 UTC, try A): the column stays on its start-up specifications through the closures; after the cold
seeds, the downstream values and the column's convergence on the start-up set, the Recycles are closed one at a time,
and only then is the column switched to its final specifications and run. Recorded: each closure's iterations and the
column's state, after the switch the column's state, both tears and the Recycles' states, and each bed's outlet
temperature against the sheet's limit before the closures, after them and after the switch.

Probe 27 was: probe 26 (frozen at b8082dd) with one change, the order (the advising
session, 2 Dec, about 10:10 UTC): the cold seeds of RCY-1 and RCY-2 are written first, on the case after the reaction
step, before any downstream value and before the column, as a chain run would; then, under the same hold, the
downstream bench values and the column's setup; the release; the tee with the solver free; the column run on the open
loop the cold seeds give; then the closures, one at a time. If the column does not converge on the cold open loop, no
closure is tried: that is the result. The beds' outlet temperatures are read on the cold open loop and after the
closures, against the sheet's limit (--reactions; the beds were sized on another feed).

Probe 26 was: probe 25 (frozen at 711b376) with one change, the advising
session's experiment of 2 Dec, about 10:00 UTC: the estimates of RCY-1 and RCY-2 come from a cold-seed rule that uses
no value of the case (cold_seed; an operational starting point, not a physical value), not from the bench. Everything
else is probe 25's. A second mode, --reference-from, only reads the tear streams of probe 25's solved case
(p9w_case.hsc); the cold run compares its converged tear streams with that record (--reference-record).

Probe 25's description, which still holds but for the estimates (here the cold seeds, read after the column run) and the saved case
(here p9c_case.hsc): the bench step after P9-1, on a copy of the case
P9-1 saved (p9_case.hsc: beds sized, RCY-3 closed): the units downstream of the beds, the column by D1's order, then the
general recycle step on RCY-1 and RCY-2. Bench driver (bench inputs and cs4 names stand here); it reads the bench
manifest itself (its record says so), and no value of it goes into recycle_step.py, reaction_step.py, step_defaults.csv
or a text an agent reads. Frozen once it has run on HYSYS. The light gate, the minimal block and the plumbing are probe
24's (from probe 23c), apply_write, _flows and tee_last probe 23c's, copied.

In order, each step recorded in <try folder>/probe25_record.json, every COM call in <try folder>/events.jsonl:
  1. inputs, read only: the P9 try folder (--p9-from: its probe24_record.json must read exit 0 with RCY-3 converged,
     its p9_case.hsc must be the case it saved, the D0 record it names must hash as it read it); the bench manifest
     (--manifest, the copy with P1's names; hashed).
  2. the light gate, the case COPIED, only the copy opened.
  3. HYSYS, under one hold: the bench values of E-102, V-102, V-103, E-103 and E-105 (by "bench", each read back); the
     column's turn by D1's order: the stage pressures, every specification inactive, the goals of the start-up
     specifications and of D0's two specifications, the start-up specifications active. One release (the open loop).
     With the solver free: the split of the tee after V-102 (fact F1), read back after idle. The column run (one more
     run if it does not converge); when converged: the condenser-temperature specification created and bound to the
     condenser stage, its goal, the final specifications active, a second run (one more if needed). Then
     recycle_step.seed with the bench estimates of RCY-1 and RCY-2 (the bench block's, as D0 recorded them), the
     caller's release, and recycle_step.close for RCY-1, then RCY-2, the bench block's order (sensitivity 1 on all six,
     as the bench manifest; the cap 50, the step's maximum, where the manifest says 100). When the column does not
     converge, only RCY-1 is closed: its loop does not pass through the column. p9w_case.hsc saved when the column and
     both Recycles read converged. No model call.
  4. after: the census, the protected hashes, the marker removed only when clean, files_sha256.json.
Exit codes: 0 the column and both Recycles converged; 1 a part did not run or did not converge; 2 refused before HYSYS;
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
MANIFEST = HERE / "results" / "probe22_bench_manifest_p1_names.json"
DOWNSTREAM_UNITS = ("E-102", "V-102", "V-103", "E-103", "E-105")
OVERHEAD_TEE = "TEE_FROM_V-102_OVERHEAD"
COLUMN = "T-101"
CLOSE_ORDER = ("RCY-1", "RCY-2")  # the bench block's tears, in its order; RCY-3 was closed in try P9-1
NEEDS_NO_COLUMN = ("RCY-1",)  # its loop (the reactor, the cooler, the separator's gas, the compressor) has no column
COLD_FRACTION = 0.01  # the seed's flow: 1 % of the inlet it copies
COLD_WALK = 5  # units followed downstream from the estimate stream before the rule gives up
COLD_RULE = ("cold seed: from the unit the Recycle's estimate stream enters, following each single-inlet unit's first "
             "product to the next unit (at most COLD_WALK units), the first unit with another inlet that HYSYS reads as "
             "known gives the seed: that inlet's temperature, pressure and composition (the one with the largest molar "
             "flow when several), and COLD_FRACTION of its molar flow; an operational starting point, not a physical "
             "value: the flow is small so that the first pass barely disturbs the units the estimate feeds, and not zero "
             "so that every unit on the loop has a flow to solve; no inlet downstream of any Recycle's estimate counts, "
             "so that no seed carries a value of an estimate")
SENSITIVITY = 1.0  # the bench manifest: the base case closes at sensitivity 1 on all six members
CAP = 50  # the bench manifest says 100; 50 is the step's maximum (step_defaults.csv, RECYCLE-CAP-MAX)
BENCH = {"by": "bench", "file": "tools/hysys_probes/results/probe22_bench_manifest_p1_names.json"}
SETTLE_S, SETTLE_POLL_S, IDLE_POLL_S = 180.0, 10.0, 0.25
HOOKS: dict = {}  # stand-in tests only: "session", "census", "column_setup", "column_run", "seed", "close", "exit", "registry"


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


# -- the minimal block -----------------------------------------------------------------------------------------------


class MinimalBlock:
    """The door's block as the general steps call it: call (logged before and after; a registry id with status verified or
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


def _names(value) -> list[str]:
    if value is None:
        return []
    if isinstance(value, str):
        return [value]
    return [str(v) for v in value]


def downstream_writes(manifest: dict, d0_record: dict) -> list[dict]:
    """The bench values of the units downstream of the beds, each with its target, member, value, unit and origin."""
    ht, ops = d0_record["handle_table"], d0_record["structure_operations"]
    writes: list[dict] = []
    for uid in DOWNSTREAM_UNITS:
        name = ht["units"][uid]["hysys_name"]
        kind, products = ops[name]["type"], ops[name]["products"]
        for key, entry in (manifest["units"][uid].get("specs") or {}).items():
            value, u = _number(entry, f"{uid}.{key}")
            origin = {**BENCH, "ref": f"units.{uid}.specs.{key}"}
            if key == "PressureDrop":
                k = "cooler" if kind == "coolerop" else "heater"
                writes.append({"kind": "operation", "name": name, "member": "PressureDrop", "how": "set_value", "value": value,
                               "unit": u, "label": f"{k}.PressureDrop.SetValue.call", "read": f"{k}.PressureDrop.GetValue.call",
                               "origin": origin})
            elif key == "VesselPressureDrop":
                writes.append({"kind": "operation", "name": name, "member": "VesselPressureDrop", "how": "set_value",
                               "value": value, "unit": u, "label": "vessel.VesselPressureDrop.SetValue.call",
                               "read": "vessel.VesselPressureDrop.GetValue.call.2", "origin": origin})
            elif key == "product_temperature":
                writes.append({"kind": "stream", "name": products[0], "member": "Temperature", "how": "set_value",
                               "value": value, "unit": u, "label": "material_stream.Temperature.SetValue.call",
                               "read": "material_stream.Temperature.GetValue.call", "origin": origin})
            else:
                raise ValueError(f"{uid}.{key}: the driver writes no such spec")
    return writes


def tee_write(manifest: dict, d0_record: dict) -> dict:
    """The split of the tee after V-102, by the bench manifest; written with the solver free (fact F1)."""
    ht = d0_record["handle_table"]
    splits = {ht["streams"][s["to"]]["hysys_name"]: float(s["fraction"]) for s in manifest["units"][OVERHEAD_TEE]["splits"]}
    return {"kind": "operation", "name": ht["units"][OVERHEAD_TEE]["hysys_name"], "member": "SplitsValue", "how": "splits",
            "value": splits, "unit": "", "label": "tee.SplitsValue.put", "origin": {**BENCH, "ref": f"units.{OVERHEAD_TEE}.splits"}}


def tear_estimates(d0_record: dict) -> dict:
    """The bench estimates of RCY-1 and RCY-2: the bench block's, as D0 recorded them (completion.tears)."""
    tears = {t["recycle_unit"]: t for t in d0_record["completion"]["tears"]}
    order = list(d0_record["component_order"])
    out = {}
    for rcy in CLOSE_ORDER:
        est = tears[rcy]["estimate"]
        if est.get("unit_T") != "C" or est.get("unit_P") != "kPa":
            raise ValueError(f"{rcy}: the estimate's units are {est.get('unit_T')!r} and {est.get('unit_P')!r}, not C and kPa")
        x = _fractions(est["composition"], rcy)
        _vector(x, order)
        total = sum(x.values())
        out[rcy] = {"T_C": float(est["T"]), "P_kPa": float(est["P"]), "molar_flow_kgmole_h": float(est["molar_flow"]),
                    "composition": {c: v / total for c, v in x.items()}}
    return out


GOAL_UNITS = (None, "kgmole/h", "C")


def column_inputs(d0_record: dict, manifest: dict) -> list[str]:
    """The column's inputs, checked before the marker: D0's column with its tray section and its two specifications,
    the bench pressures, every goal with a unit the driver writes, the temperature specification on the condenser."""
    problems = []
    col = (d0_record.get("columns") or {}).get(COLUMN) or {}
    if not col.get("hysys_name") or not col.get("tray_section"):
        problems.append(f"the D0 record's columns.{COLUMN} lacks hysys_name or tray_section")
    spec = manifest["units"].get(COLUMN) or {}
    for which in ("top", "bottom"):
        try:
            _number((spec.get("pressures") or {}).get(which), f"{COLUMN}.pressures.{which}")
        except ValueError as error:
            problems.append(str(error))
    made = {s.get("name") for s in col.get("specs") or ()}
    for s in spec.get("specs") or ():
        goal = s.get("goal")
        unit = goal.get("unit") if isinstance(goal, dict) else None
        value = goal.get("value") if isinstance(goal, dict) else goal
        if not isinstance(value, (int, float)) or isinstance(value, bool) or unit not in GOAL_UNITS:
            problems.append(f"{COLUMN} specification {s.get('name')!r}: goal {goal!r} is not a number in {GOAL_UNITS}")
        if s.get("type") == "clmtempspec" and s.get("stage") != "Condenser":
            problems.append(f"{COLUMN} specification {s.get('name')!r}: the driver binds a temperature spec to the Condenser only")
        if s.get("type") in ("clmcompfracspec", "clmcomprecoveryspec") and s.get("name") not in made:
            problems.append(f"{COLUMN} specification {s.get('name')!r}: D0 created no such specification")
    return problems


# -- probe 26's change: the cold seed, the tear states, the distance to probe 25 -------------------------------------------


def _state(block, name: str, order: list) -> dict:
    """A stream's temperature (C), pressure (kPa), molar flow (kgmole/h) and composition as HYSYS holds them."""
    fs = block.call("simulation_case.Flowsheet.get", lambda: block.case.Flowsheet, {})
    s = block.call("collection.Item.get", lambda: fs.MaterialStreams.Item(name), {"name": name})
    T = block.call("material_stream.Temperature.GetValue.call", lambda: s.Temperature.GetValue("C"), {"name": name})
    P = block.call("material_stream.Pressure.GetValue.call", lambda: s.Pressure.GetValue("kPa"), {"name": name})
    F = block.call("material_stream.MolarFlow.GetValue.call", lambda: s.MolarFlow.GetValue("kgmole/h"), {"name": name})
    x = list(block.call("material_stream.ComponentMolarFractionValue.get", lambda: s.ComponentMolarFractionValue, {"name": name}))

    def ok(v):
        return isinstance(v, (int, float)) and not isinstance(v, bool) and v != -32767 and math.isfinite(v)

    total = sum(float(v) for v in x) if len(x) == len(order) and all(ok(v) for v in x) else 0.0
    known = all(ok(v) for v in (T, P, F)) and total > 0
    return {"name": name, "known": known, "T": T, "P": P, "flow": F,
            "x": {c: float(v) / total for c, v in zip(order, x)} if known else None}


def downstream_of_estimates(d0_record: dict) -> set:
    """Every stream that a Recycle's estimate stream reaches through the units (the estimates included): their values
    carry an estimate's, so the cold seed takes none of them."""
    ht, ops = d0_record["handle_table"], d0_record["structure_operations"]
    queue = [u["estimate"]["hysys_name"] for u in ht["units"].values()
             if isinstance(u, dict) and u.get("type") == "recycle" and (u.get("estimate") or {}).get("hysys_name")]
    seen = set(queue)
    while queue:
        stream = queue.pop()
        for op in ops.values():
            if stream in (op.get("feeds") or ()):
                for product in op.get("products") or ():
                    if product not in seen:
                        seen.add(product)
                        queue.append(product)
    return seen


def cold_seed(block, d0_record: dict, rcy: str) -> dict:
    """COLD_RULE, read from the live flowsheet with the solver free."""
    ht, ops = d0_record["handle_table"], d0_record["structure_operations"]
    order = list(d0_record["component_order"])
    tainted = downstream_of_estimates(d0_record)
    stream, path = ht["units"][rcy]["estimate"]["hysys_name"], []
    for _ in range(COLD_WALK):
        unit = next((n for n, o in ops.items() if stream in (o.get("feeds") or ())), None)
        if unit is None:
            break
        path.append(unit)
        found = [st for st in (_state(block, f, order) for f in ops[unit]["feeds"] if f != stream and f not in tainted)
                 if st["known"] and st["flow"] > 0]
        if found:
            src = max(found, key=lambda st: st["flow"])
            return {"values": {"T_C": float(src["T"]), "P_kPa": float(src["P"]),
                               "molar_flow_kgmole_h": COLD_FRACTION * float(src["flow"]), "composition": src["x"]},
                    "source": src["name"], "unit": unit, "path": path,
                    "origin": {"by": "rule", "rule": COLD_RULE, "note": "an operational starting point, not a physical value"}}
        products = ops[unit].get("products") or []
        if not products:
            break
        stream = products[0]
    raise RuntimeError(f"{rcy}: the cold-seed rule found no known inlet within {COLD_WALK} units ({path})")


def tear_states(block, d0_record: dict) -> dict:
    """Each closed Recycle's inlet (the tear stream) and estimate stream as HYSYS holds them."""
    ht, order = d0_record["handle_table"], list(d0_record["component_order"])
    return {rcy: {"inlet": _state(block, ht["units"][rcy]["inlet"], order),
                  "estimate": _state(block, ht["units"][rcy]["estimate"]["hysys_name"], order)} for rcy in CLOSE_ORDER}


def bed_outlets(block, d0_record: dict, limits) -> dict:
    """Each bed's outlet temperature against the temperature limit of its reactor unit (the sheet's limit)."""
    from sketch2sim.optim import reaction_step

    order, out = list(d0_record["component_order"]), {}
    for unit_id, beds in reaction_step.reactor_beds(d0_record).items():
        lim = next((x for x in limits if x.unit_label == unit_id and x.quantity == "temperature"), None)
        for bed in beds:
            st = _state(block, bed.outlet, order)
            T = float(st["T"]) if st["known"] else None
            met = None if T is None or lim is None or lim.unit != "C" else (T <= lim.value if lim.bound == "max" else T >= lim.value)
            out[bed.name] = {"outlet": bed.outlet, "T_C": T, "met": met,
                             "limit": None if lim is None else {"id": lim.id, "bound": lim.bound, "value": lim.value, "unit": lim.unit}}
    return out


def distance(reference: dict, after: dict) -> dict:
    """How far each converged tear stream (the Recycle's inlet) is from probe 25's: the flow and the absolute temperature
    as relative differences, the composition as the largest difference of a mole fraction."""
    out: dict = {}
    for rcy, sides in after.items():
        ref, got = (reference.get(rcy) or {}).get("inlet"), sides.get("inlet")
        if not (ref and got and ref.get("known") and got.get("known")):
            out[rcy] = None
            continue
        out[rcy] = {"flow_rel": abs(got["flow"] - ref["flow"]) / max(abs(ref["flow"]), 1e-12),
                    "T_rel_K": abs(got["T"] - ref["T"]) / (ref["T"] + 273.15),
                    "x_max_abs": max(abs(got["x"].get(c, 0.0) - ref["x"].get(c, 0.0)) for c in set(got["x"]) | set(ref["x"]))}
    return out


# -- the column, by D1's order (specification_exec: activate, goal, add_temperature_spec, column_test) ------------------


def _column(block, d0_record: dict):
    col = d0_record["columns"][COLUMN]
    name = col["hysys_name"]
    fs = block.call("simulation_case.Flowsheet.get", lambda: block.case.Flowsheet, {})
    op = block.call("flowsheet.Operations.Item.get", lambda: fs.Operations.Item(name), {"name": name})
    cf = block.call("column.ColumnFlowsheet.get", lambda: op.ColumnFlowsheet, {"name": name})
    return col, name, cf


def _spec(block, cf, name: str):
    return block.call("column_flowsheet.Specifications.Item.get", lambda: cf.Specifications.Item(name), {"name": name})


def _activate(block, cf, column: str, active: tuple) -> list[str]:
    names = _names(block.call("column_flowsheet.Specifications.Names.get", lambda: cf.Specifications.Names, {"name": column}))
    missing = sorted(set(active) - set(names))
    if missing:
        raise RuntimeError(f"{column}: no specification {missing} to make active (it holds {names})")
    for n in names:
        spec = _spec(block, cf, n)
        block.call("column_specification.IsActive.put", lambda s=spec, n=n: setattr(s, "IsActive", n in active),
                   {"name": n, "value": n in active})
    label = "column_flowsheet.ActiveSpecifications.Names.get" + ("" if active else ".2")
    back = _names(block.call(label, lambda: cf.ActiveSpecifications.Names, {"name": column}))
    if set(back) != set(active):
        raise RuntimeError(f"{column}: the active specifications read {back}, not {list(active)}")
    return back


def _goal(block, cf, spec_name: str, goal, origin: dict) -> dict:
    value, unit = (float(goal["value"]), str(goal["unit"])) if isinstance(goal, dict) else (float(goal), None)
    spec = _spec(block, cf, spec_name)
    if unit is None:
        block.call("column_specification.GoalValue.put", lambda: setattr(spec, "GoalValue", value),
                   {"name": spec_name, "value": value, "origin": origin})
    else:
        block.call("column_specification.Goal.SetValue.call", lambda: spec.Goal.SetValue(value, unit),
                   {"name": spec_name, "value": value, "unit": unit, "origin": origin})
    return {"spec": spec_name, "value": value, "unit": unit, "origin": origin}


def column_setup(block, d0_record: dict, manifest: dict) -> dict:
    """Under the hold: the stage pressures, every specification inactive, the goals of the start-up specifications and
    of D0's two specifications, the start-up specifications active (D1's _column_writes)."""
    spec = manifest["units"][COLUMN]
    col, name, cf = _column(block, d0_record)
    tray = block.call("column_flowsheet.Operations.Item.get", lambda: cf.Operations.Item(col["tray_section"]),
                      {"name": col["tray_section"]})
    out: dict = {"pressures": []}
    for which in ("top", "bottom"):
        value, unit = _number(spec["pressures"][which], f"{COLUMN}.pressures.{which}")
        member = f"{which.capitalize()}StagePressure"
        origin = {**BENCH, "ref": f"units.{COLUMN}.pressures.{which}"}
        block.call(f"tray_section.{member}.SetValue.call", lambda m=member, v=value, u=unit: getattr(tray, m).SetValue(v, u),
                   {"name": col["tray_section"], "value": value, "unit": unit, "origin": origin})
        back = block.call(f"tray_section.{member}.get", lambda m=member, u=unit: getattr(tray, m).GetValue(u),
                          {"name": col["tray_section"]})
        ok = isinstance(back, (int, float)) and abs(float(back) - value) <= 1e-6 * max(1.0, abs(value))
        out["pressures"].append({"member": member, "value": value, "read_back": back, "ok": ok, "origin": origin})
        if not ok:
            raise RuntimeError(f"{name}.{member}: read back {back!r} after {value!r} {unit}")
    _activate(block, cf, name, ())
    startup, goals = [], []
    for s in spec["specs"]:
        role = str(s.get("role", ""))
        if role.startswith("startup") or s["type"] in ("clmcompfracspec", "clmcomprecoveryspec"):
            goals.append(_goal(block, cf, s["name"], s["goal"], {**BENCH, "ref": f"units.{COLUMN}.specs: {s['name']}"}))
            if role.startswith("startup"):
                startup.append(s["name"])
    out.update(goals=goals, startup=startup, active=_activate(block, cf, name, tuple(startup)))
    return out


def _run(block, cf, column: str) -> dict:
    runs, ok = 0, False
    while runs < 2 and not ok:
        with block.session.deadline(block.deadline_s):  # a run that hangs ends at the release deadline
            block.call("column_flowsheet.Run.call.2", lambda: cf.Run(), {"name": column})
        runs += 1
        block.wait_idle()
        ok = bool(block.call("column_flowsheet.CfsConverged.get", lambda: cf.CfsConverged, {"name": column}))
    return {"converged": ok, "runs": runs}


def column_run(block, d0_record: dict, manifest: dict) -> dict:
    """With the solver free: the run on the start-up specifications; when converged, each temperature specification
    created and bound to its stage with its goal, the final specifications active, a second run (D1's column test)."""
    spec = manifest["units"][COLUMN]
    col, name, cf = _column(block, d0_record)
    out: dict = {"startup": _run(block, cf, name), "final": None}
    if not out["startup"]["converged"]:
        return out
    for s in (x for x in spec["specs"] if x["type"] == "clmtempspec"):
        names = _names(block.call("column_flowsheet.Specifications.Names.get", lambda: cf.Specifications.Names, {"name": name}))
        if s["name"] in names:
            tspec = _spec(block, cf, s["name"])
        else:
            tspec = block.call("column_flowsheet.Specifications.Add.call", lambda s=s: cf.Specifications.Add(s["name"], "clmtempspec"),
                               {"name": s["name"]})
        cond = block.call("column_flowsheet.Operations.Item.get", lambda s=s: cf.Operations.Item(s["stage"]), {"name": s["stage"]})
        stage = block.call("condenser.SeparationStage.get", lambda: cond.SeparationStage, {"name": s["stage"]})
        block.call("column_specification.SpecifiedStage.put", lambda: setattr(tspec, "SpecifiedStage", stage), {"name": s["name"]})
        bound = block.call("column_specification.SpecifiedStage.get", lambda: tspec.SpecifiedStage, {"name": s["name"]})
        stage_name = str(block.call("separation_stage.name.get", lambda: bound.name, {"name": s["name"]}))
        if stage_name != s["stage"]:
            raise RuntimeError(f"{s['name']}: bound to {stage_name!r}, not {s['stage']!r}")
        out.setdefault("temperature_specs", []).append(
            _goal(block, cf, s["name"], s["goal"], {**BENCH, "ref": f"units.{COLUMN}.specs: {s['name']}"}))
    final = tuple(s["name"] for s in spec["specs"] if s.get("active"))
    out["active"] = _activate(block, cf, name, final)
    out["final"] = _run(block, cf, name)
    if not out["final"]["converged"]:  # D1's column test: one retry from the start-up specifications
        startup = tuple(s["name"] for s in spec["specs"] if str(s.get("role", "")).startswith("startup"))
        _activate(block, cf, name, startup)
        retry = {"startup": _run(block, cf, name)}
        out["active"] = _activate(block, cf, name, final)
        retry["final"] = _run(block, cf, name)
        out["retry"], out["final"] = retry, retry["final"]
    goals = {}
    for n in final:
        try:
            goals[n] = block.call("column_specification.GoalValue.get", lambda n=n: _spec(block, cf, n).GoalValue, {"name": n})
        except Exception as error:  # noqa: BLE001 - recorded only
            goals[n] = f"{type(error).__name__}: {error}"
    out["goals_read"] = goals
    return out


def column_startup(block, d0_record: dict, manifest: dict) -> dict:
    """Probe 28: the run on the start-up specifications only (one more run if it does not converge); the switch to the
    final specifications waits until the Recycles are closed."""
    col, name, cf = _column(block, d0_record)
    return {"startup": _run(block, cf, name)}


def recycle_states(block, d0_record: dict) -> dict:
    """Each closed Recycle's state and iteration count as HYSYS reads them now."""
    ht, fs = d0_record["handle_table"], block.call("simulation_case.Flowsheet.get", lambda: block.case.Flowsheet, {})
    out = {}
    for rcy in CLOSE_ORDER:
        name = ht["units"][rcy]["hysys_name"]
        op = block.call("flowsheet.Operations.Item.get", lambda n=name: fs.Operations.Item(n), {"name": name})
        code = block.call("recycle.RecycleConvergence.get", lambda: op.RecycleConvergence, {"name": name})
        n = block.call("recycle.IterationNumberValue.get", lambda: op.IterationNumberValue, {"name": name})
        code = code[0] if isinstance(code, (list, tuple)) and len(code) == 1 else code
        n = n[0] if isinstance(n, (list, tuple)) and len(n) == 1 else n
        out[rcy] = {"code": code, "state": {0: "unconverged", 1: "converged", 2: "ignored", 3: "max_iterations"}.get(code, f"code {code}"),
                    "iterations": n}
    return out


def snapshot(block, d0_record: dict, limits) -> dict:
    """Probe 29: the column's state, each Recycle's state and iterations, each bed's outlet against the limit."""
    col, name, cf = _column(block, d0_record)
    return {"column_converged": bool(block.call("column_flowsheet.CfsConverged.get", lambda: cf.CfsConverged, {"name": name})),
            "recycles": recycle_states(block, d0_record), "beds": bed_outlets(block, d0_record, limits)}


def column_switch(block, d0_record: dict, manifest: dict) -> dict:
    """Probe 28: after the closures, with the solver free: each temperature specification created and bound to its
    stage with its goal, the final specifications active, a run (D1's retry from the start-up set when it fails)."""
    spec = manifest["units"][COLUMN]
    col, name, cf = _column(block, d0_record)
    out: dict = {"final": None}
    for s in (x for x in spec["specs"] if x["type"] == "clmtempspec"):
        names = _names(block.call("column_flowsheet.Specifications.Names.get", lambda: cf.Specifications.Names, {"name": name}))
        if s["name"] in names:
            tspec = _spec(block, cf, s["name"])
        else:
            tspec = block.call("column_flowsheet.Specifications.Add.call", lambda s=s: cf.Specifications.Add(s["name"], "clmtempspec"),
                               {"name": s["name"]})
        cond = block.call("column_flowsheet.Operations.Item.get", lambda s=s: cf.Operations.Item(s["stage"]), {"name": s["stage"]})
        stage = block.call("condenser.SeparationStage.get", lambda: cond.SeparationStage, {"name": s["stage"]})
        block.call("column_specification.SpecifiedStage.put", lambda: setattr(tspec, "SpecifiedStage", stage), {"name": s["name"]})
        bound = block.call("column_specification.SpecifiedStage.get", lambda: tspec.SpecifiedStage, {"name": s["name"]})
        stage_name = str(block.call("separation_stage.name.get", lambda: bound.name, {"name": s["name"]}))
        if stage_name != s["stage"]:
            raise RuntimeError(f"{s['name']}: bound to {stage_name!r}, not {s['stage']!r}")
        out.setdefault("temperature_specs", []).append(
            _goal(block, cf, s["name"], s["goal"], {**BENCH, "ref": f"units.{COLUMN}.specs: {s['name']}"}))
    final = tuple(s["name"] for s in spec["specs"] if s.get("active"))
    out["active"] = _activate(block, cf, name, final)
    out["final"] = _run(block, cf, name)
    if not out["final"]["converged"]:  # D1's column test: one retry from the start-up specifications
        startup = tuple(s["name"] for s in spec["specs"] if str(s.get("role", "")).startswith("startup"))
        _activate(block, cf, name, startup)
        retry = {"startup": _run(block, cf, name)}
        out["active"] = _activate(block, cf, name, final)
        retry["final"] = _run(block, cf, name)
        out["retry"], out["final"] = retry, retry["final"]
    goals = {}
    for n in final:
        try:
            goals[n] = block.call("column_specification.GoalValue.get", lambda n=n: _spec(block, cf, n).GoalValue, {"name": n})
        except Exception as error:  # noqa: BLE001 - recorded only
            goals[n] = f"{type(error).__name__}: {error}"
    out["goals_read"] = goals
    return out


# -- main ------------------------------------------------------------------------------------------------------------------


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--p9-from", type=Path, help="a passed P9 try folder (p9_case.hsc, probe24_record.json): the cold run")
    ap.add_argument("--reference-from", type=Path, help="probe 25's passed folder (p9w_case.hsc): read the tear streams only")
    ap.add_argument("--reference-record", type=Path, help="the reference run's probe26_record.json, for the distance")
    ap.add_argument("--reactions", type=Path, help="the reactions file the beds were sized with (its limit)")
    ap.add_argument("--reactions-sha256", default="", help="refuse a reactions file of another SHA-256")
    ap.add_argument("--manifest", type=Path, default=MANIFEST, help="the bench manifest (the copy with P1's names)")
    ap.add_argument("--runs-root", type=Path, required=True)
    ap.add_argument("--run-name", required=True)
    ap.add_argument("--marker", type=Path, required=True)
    ap.add_argument("--deadline-min", type=float, default=30.0)
    ap.add_argument("--release-s", type=float, default=120.0)
    ap.add_argument("--account", default="machine A, first account")
    ap.add_argument("--protected", nargs="*", default=[], help="PATH=SHA256 pairs: both oracle cases of RULES.md section 5")
    args = ap.parse_args(argv)

    import sketch2sim
    from sketch2sim.optim import reaction_step, recycle_step

    run = (args.runs_root / args.run_name).resolve()
    record: dict = {"format": "r-s1-probe29-record-1", "cold_rule": COLD_RULE, "start_utc": utc(), "sketch2sim_file": sketch2sim.__file__,
                    "folder": str(REPO), "commit": git("rev-parse", "HEAD"), "git_status": git("status", "--porcelain").splitlines(),
                    "driver_sha256": sha256(Path(__file__)), "args": {k: str(v) for k, v in vars(args).items()}}
    problems: list[str] = []
    if not str(Path(sketch2sim.__file__).resolve()).startswith(str(REPO)):
        problems.append(f"sketch2sim resolves to {sketch2sim.__file__}, not under {REPO} (set PYTHONPATH)")
    if run.exists():
        problems.append(f"the try folder exists: {run}")
    reference = bool(args.reference_from)
    if reference == bool(args.p9_from):
        problems.append("give --p9-from (the cold run) or --reference-from (the reading), not both or neither")
    source = args.reference_from if reference else args.p9_from
    case_src = (source / ("p9w_case.hsc" if reference else "p9_case.hsc")) if source else Path("-")
    p9_path = (source / ("probe25_record.json" if reference else "probe24_record.json")) if source else Path("-")
    d0_record = manifest = ref_tears = None
    try:
        p9 = json.loads(p9_path.read_text(encoding="utf-8"))
        passed = (p9.get("exit") == 0 and all(c.get("state") == "converged" for c in (p9.get("close") or {}).values())
                  if reference else p9.get("exit") == 0 and (p9.get("close") or {}).get("state") == "converged")
        if not passed:
            problems.append(f"the try in {source} did not pass (exit {p9.get('exit')!r})")
        if (p9.get("saved_case") or {}).get("sha256") != (sha256(case_src) if case_src.is_file() else None):
            problems.append(f"{case_src.name} is not the case the try's record saved (SHA-256)")
        limits = ()
        if not reference:
            if not args.reactions or not args.reactions.is_file():
                problems.append("the cold run needs --reactions (the limit of the beds' check)")
            elif args.reactions_sha256 and sha256(args.reactions) != args.reactions_sha256:
                problems.append(f"the reactions file's SHA-256 is {sha256(args.reactions)}, not {args.reactions_sha256}")
            else:
                limits = reaction_step.read_reactions(args.reactions)[1]
                record["reactions"] = {"path": str(args.reactions), "sha256": sha256(args.reactions),
                                       "limits": [vars(x) for x in limits]}
        if args.reference_record:
            ref_tears = json.loads(args.reference_record.read_text(encoding="utf-8")).get("tears_reference")
            if not ref_tears:
                problems.append(f"{args.reference_record} holds no tears_reference")
        d0_path = Path(p9["d0_record"]["path"])
        if sha256(d0_path) != p9["d0_record"]["sha256"]:
            problems.append(f"the D0 record {d0_path} is not the one the P9 try read (SHA-256)")
        d0_record = json.loads(d0_path.read_text(encoding="utf-8"))
        manifest = json.loads(args.manifest.read_text(encoding="utf-8"))
        writes = downstream_writes(manifest, d0_record)
        tee = tee_write(manifest, d0_record)
        problems += column_inputs(d0_record, manifest)
        for rcy in CLOSE_ORDER:
            if rcy not in recycle_step.recycles(d0_record):
                problems.append(f"{rcy!r} is not a Recycle of the D0 record")
        record.update(p9={"path": str(p9_path), "sha256": sha256(p9_path), "commit": p9.get("commit")},
                      d0_record={"path": str(d0_path), "sha256": sha256(d0_path)},
                      case_source={"path": str(case_src), "sha256": sha256(case_src)},
                      manifest={"path": str(args.manifest), "sha256": sha256(args.manifest),
                                "note": "this driver reads the bench manifest itself; no value of it goes into recycle_step.py, "
                                        "reaction_step.py, step_defaults.csv or a text an agent reads"},
                      mode="reference" if reference else "cold",
                      close_settings={"sensitivity": SENSITIVITY, "max_iterations": CAP,
                                      "origin": {**BENCH, "ref": "units.RCY-1 and units.RCY-2: sensitivities 1, max_iterations "
                                                 "100 (50 written: the step's maximum, step_defaults.csv RECYCLE-CAP-MAX)"}})
    except Exception as error:  # noqa: BLE001
        problems.append(f"inputs: {type(error).__name__}: {error}")
    if problems:
        print(json.dumps({"refused": problems}, indent=2))
        return 2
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
    shutil.copy2(Path(__file__), run / "probe29_driver.py")
    record.update(census_before=before, protected=protected, marker=str(marker),
                  case_copy={"path": str(case_copy), "sha256": sha256(case_copy)})
    write_json(run / "probe29_record.json", record)
    events_path, lock = run / "events.jsonl", threading.Lock()

    def log(event, data) -> None:
        line = json.dumps({"t": utc(), "event": event, **dict(data)}, ensure_ascii=False, default=str)
        with lock, open(events_path, "a", encoding="utf-8") as handle:
            handle.write(line + "\n")

    from sketch2sim.optim.hysys import HysysSession

    session = HOOKS["session"](log) if "session" in HOOKS else HysysSession(log=log)
    seed_run = HOOKS.get("seed", recycle_step.seed)
    setup_run = HOOKS.get("column_setup", column_setup)
    startup_runner = HOOKS.get("column_startup", column_startup)
    switch_runner = HOOKS.get("column_switch", column_switch)
    close_run = HOOKS.get("close", recycle_step.close)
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
            write_json(run / "probe29_record.json", record)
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
        if reference:
            record["tears_reference"] = tear_states(block, d0_record)
            code = 0 if all(s["known"] for sides in record["tears_reference"].values() for s in sides.values()) else 1
        else:
            # probe 27's one change, the chain's order: the cold seeds first, on the case after the reaction step
            seeds, seed_errors = {}, {}
            for rcy in CLOSE_ORDER:
                try:
                    seeds[rcy] = cold_seed(block, d0_record, rcy)
                except RuntimeError as error:
                    seed_errors[rcy] = str(error)
            record["cold_seeds"], record["cold_seed_errors"] = seeds, seed_errors
            if not seeds:
                raise RuntimeError(f"the cold-seed rule found no seed: {seed_errors}")
            seeded = seed_run(block, d0_record, {"estimates": {rcy: s["values"] for rcy, s in seeds.items()}})
            write_json(run / "steps" / "1_recycle.json", {**seeded, "n": 1, "round": 0, "by": "driver", "call_id": None,
                                                           "block": "probe 23's minimal block"})
            record["seed"] = {"ok": seeded.get("ok"), "error": seeded.get("error"), "held": (seeded.get("result") or {}).get("held")}
            if not seeded.get("ok"):
                raise RuntimeError(f"mode seed did not run: {seeded.get('error')}")
            if not session.held:
                block.hold()
            done = [apply_write(block, w) for w in writes]
            record["downstream_writes"] = done
            bad = [f"{w['name']}.{w['member']}" for w in done if not w["ok"]]
            if bad:
                raise RuntimeError(f"bench writes that did not read back: {bad}")
            record["column_setup"] = setup_run(block, d0_record, manifest)
            record["open_loop_release"] = block.release()
            record["tee"] = tee_last(block, tee, record)
            if not record["tee"]["ok"]:
                raise RuntimeError(f"the tee's split, written with the solver free, read back {record['tee']['read_back_idle']}")
            column = startup_runner(block, d0_record, manifest)  # probe 28: the start-up set carries the closures
            record["column"] = column
            column_ok = bool((column.get("startup") or {}).get("converged"))
            record["beds_open_loop"] = bed_outlets(block, d0_record, limits)
            if not column_ok:
                record["column_failure"] = ("the column did not converge on its start-up specifications on the open loop the "
                                            "cold seeds give; no closure is tried")
            closes: dict = {}
            snapshots: dict = {"after_startup": snapshot(block, d0_record, limits)} if column_ok else {}
            record["snapshots"] = snapshots  # the same dict: kept in the record when a later step raises
            n = 2
            order = [r for r in CLOSE_ORDER if r in NEEDS_NO_COLUMN] + [r for r in CLOSE_ORDER if r not in NEEDS_NO_COLUMN]
            for rcy in order:
                if not column_ok:
                    closes[rcy] = {"tried": False, "reason": "the column did not converge on its start-up specifications"}
                    continue
                if rcy not in seeds:
                    closes[rcy] = {"tried": False, "reason": f"no cold seed: {seed_errors[rcy]}"}
                    continue
                if rcy not in NEEDS_NO_COLUMN and "switch" not in record:
                    # probe 29's one change: the switch to the final set before the first loop through the column
                    record["switch"] = switch_runner(block, d0_record, manifest)
                    snapshots["after_switch"] = snapshot(block, d0_record, limits)
                if rcy not in NEEDS_NO_COLUMN and not ((record["switch"].get("final") or {}).get("converged")):
                    closes[rcy] = {"tried": False, "reason": "the column did not converge on its final specifications"}
                    continue
                closed = close_run(block, d0_record, {"recycle": rcy, "max_iterations": CAP, "sensitivity": SENSITIVITY})
                write_json(run / "steps" / f"{n}_recycle.json", {**closed, "n": n, "round": 0, "by": "driver", "call_id": None,
                                                                  "block": "probe 23's minimal block"})
                n += 1
                result = closed.get("result") or {}
                closes[rcy] = {"tried": True, "ok": closed.get("ok"), "error": closed.get("error"), "state": result.get("state"),
                               "iterations": result.get("iterations"), "max_iterations": result.get("max_iterations"),
                               "columns_converged": result.get("columns_converged"), "others": result.get("others")}
                snapshots[f"after_close_{rcy}"] = snapshot(block, d0_record, limits)
                if not closed.get("ok"):
                    break
            record["close"] = closes
            closed_all = len(closes) == len(CLOSE_ORDER) and all(c.get("state") == "converged" for c in closes.values())
            final_ok = bool(((record.get("switch") or {}).get("final") or {}).get("converged"))
            record["tears_after"] = tear_states(block, d0_record)
            snapshots["end"] = snapshot(block, d0_record, limits) if column_ok else {"beds": bed_outlets(block, d0_record, limits)}
            record["snapshots"] = snapshots
            record["beds_over_limit_at_end"] = sorted(b for b, v in snapshots["end"]["beds"].items() if v.get("met") is False)
            if ref_tears:
                record["distance"] = distance(ref_tears, record["tears_after"])
            code = 0 if column_ok and closed_all and final_ok else 1
            if code == 0 and not session.held:
                saved = run / "p9e_case.hsc"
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
    write_json(run / "probe29_record.json", record)
    write_json(run / "files_sha256.json", {str(p.relative_to(run)).replace("\\", "/"): sha256(p)
                                           for p in sorted(run.rglob("*")) if p.is_file() and p.name != "files_sha256.json"})
    if clean:
        marker.unlink()
    print(json.dumps({k: record.get(k) for k in ("mode", "column", "cold_seeds", "close", "switch", "distance", "beds_over_limit_at_end", "error", "exit", "hysys_running_after", "protected_equal", "marker_removed",
                                                 "commit")}, indent=2, default=str)[:3000])
    if not equal:
        return 5
    if not clean:
        return 9
    return code


if __name__ == "__main__":
    sys.exit(main())
