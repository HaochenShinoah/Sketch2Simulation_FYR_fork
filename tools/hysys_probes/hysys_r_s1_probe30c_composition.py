"""R-S1 probe 30c: probe 30b (frozen at d96c317) with one change (the advising session, 2 Dec, about 10:42 UTC; try
P9ZB-1 ended with one bed 5.8 K over its limit after one bed-by-bed sizing on the closed loop): after the last
closure the closed-loop sizing runs as an outer pass: the beds sized in order (resize_beds), every bed's outlet read
again, and another pass while any bed is over its limit or more than the step's band under it, at most MAX_PASSES
passes; then the column and every Recycle checked once more. The exit follows the end snapshot: 0 only if every bed is
within its limit and the column and all Recycles read converged.

Probe 30b was: probe 30 (frozen at 22c61dd) with one change (try P9Z-1 stopped at the switch: the beds sized on
the cold open loop came out small, 4.65 and 0.05 m3, ran at 610 and 597 C once the gas loop closed, and the column's
final specifications did not converge on that feed): the reaction step's own sizing runs once more right after the
Recycles without a column are closed and before the switch (resize_beds); the final sizing after the last closure
stays. Probe 30 was: the composition run the advising session asked for (2 Dec,
about 10:30 UTC), from a fresh copy of the passed D0 case, with no bed volume taken from an earlier closed loop. In
order, a snapshot after each step (the column's state, each Recycle's state and iterations, each bed's volume and outlet
temperature against the sheet's limit):
  1. the bench values upstream of the beds under one hold (probe 23c's, without its tear estimates);
  2. the cold seeds of RCY-1, RCY-2 and RCY-3 (probe 26's rule), written by recycle_step.seed under that hold; the release;
     the new tee's split with the solver free (fact F1);
  3. the reaction step (it builds the set and sizes the beds on the cold open loop, with its own first-volume rule);
  4. the bench values downstream of the beds and the column's setup under one hold; the release; the tee after V-102
     with the solver free;
  5. the column on its start-up set; the Recycles whose loops hold no column closed (RCY-1, RCY-3); the column switched
     to its final set; the Recycle through the column closed (RCY-2);
  6. the reaction step's own sizing again on the closed loop (its trial search, its default rows, the same limit, on the
     set and beds it built; resize_beds);
  7. the column and the Recycles checked once more.
At the end: the distance of the tears to probe 25's (--reference-record) and of the bed volumes to the P7 try's that
probe 25's case carried (--reference-beds). A step that fails ends the run there, recorded. Bench driver (bench inputs and
cs4 names stand here; it reads the bench manifest itself). Frozen once run. The gate, the block and the pieces are
probe 29's and probe 23c's, copied.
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
CLOSE_ORDER = ("RCY-1", "RCY-2", "RCY-3")  # the bench block's tears, in its order; RCY-3 was closed in try P9-1
NEEDS_NO_COLUMN = ("RCY-1", "RCY-3")  # its loop (the reactor, the cooler, the separator's gas, the compressor) has no column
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
FEEDS = ("S1", "S3")
UPSTREAM_UNITS = ("V-101", "P-101A/B", "E-101", "H-101", "C-101A/B")
SPLIT_TEES = ("TEE_FROM_C-101A/B",)
NEW_TEE, NEW_TEE_FORWARD = "TEE_FROM_P-101A/B", "S2"
RETURN_FRACTION = 1e-6  # the new tee's return fraction (probe 23b; a fraction of exactly 0 is not written)
ALLOWED = "bench input chosen by R-S1, allowed by the advising session (2 Dec, about 08:25 UTC); no bench file holds it"
MAX_PASSES = 4  # operational limit: each pass is at most two beds times BED-TRIALS releases of the closed loop; four
#                passes stay inside the run's 30-minute wall deadline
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


def upstream_writes(manifest: dict, d0_record: dict) -> list[dict]:
    """Probe 23c's bench writes upstream of the beds, without its tear estimates (the cold seeds replace them)."""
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
    bench = dict(BENCH)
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
    return writes


def bed_volumes(block, d0_record: dict) -> dict:
    """Each bed's tube count, diameter, length and volume as HYSYS holds them (None where a value is not set)."""
    from sketch2sim.optim import reaction_step

    fs = block.call("simulation_case.Flowsheet.get", lambda: block.case.Flowsheet, {})
    out = {}
    for beds in reaction_step.reactor_beds(d0_record).values():
        for bed in beds:
            op = block.call("flowsheet.Operations.Item.get", lambda n=bed.name: fs.Operations.Item(n), {"name": bed.name})
            vals = {}
            for key, member in (("tubes", "NumberOfTubes"), ("diameter_m", "TubeDiameterValue"), ("length_m", "TubeLengthValue")):
                try:
                    v = block.call(f"pfr.{member}.get", lambda m=member: getattr(op, m), {"name": bed.name})
                except Exception:  # noqa: BLE001 - a new bed answers an error for a value never written (fact F2)
                    v = None
                v = v[0] if isinstance(v, (list, tuple)) and len(v) == 1 else v
                ok = isinstance(v, (int, float)) and not isinstance(v, bool) and v != -32767 and math.isfinite(v)
                vals[key] = float(v) if ok else None
            vol = None if None in vals.values() else math.pi / 4.0 * vals["diameter_m"] ** 2 * vals["length_m"] * vals["tubes"]
            out[bed.name] = {**vals, "volume_m3": vol}
    return out


def beds_off(beds: dict, band_K: float) -> list[str]:
    """The beds off the step's band: over the limit, or more than band_K inside it, or unread."""
    off = []
    for name, v in beds.items():
        lim, T = v.get("limit"), v.get("T_C")
        if lim is None:
            continue
        if T is None:
            off.append(name)
            continue
        inside = (lim["value"] - T) if lim["bound"] == "max" else (T - lim["value"])
        if inside < 0 or inside > band_K:
            off.append(name)
    return off


def state_now(block, d0_record: dict, limits) -> dict:
    """The snapshot of probe 30: the column, the Recycles, each bed's outlet against the limit and its volume."""
    col, name, cf = _column(block, d0_record)
    return {"column_converged": bool(block.call("column_flowsheet.CfsConverged.get", lambda: cf.CfsConverged, {"name": name})),
            "recycles": recycle_states(block, d0_record), "beds": bed_outlets(block, d0_record, limits),
            "bed_volumes": bed_volumes(block, d0_record)}


def resize_beds(block, d0_record: dict, reactions, limits) -> dict:
    """The reaction step's own sizing again on the closed loop: for each bed in flow order, its trial search (the step's
    _size, its default rows BED-TRIALS and BED-SIZE-TOL-K, the same limit) from the bed's present length, on the set and
    the beds the step built; no new value."""
    from sketch2sim.optim import reaction_step as rs

    io = rs._Steps(block)
    [(unit_id, beds)] = rs.reactor_beds(d0_record).items()
    laws = [rs.build_law(r) for r in reactions]
    order = list(d0_record["component_order"])
    rows = rs.load_defaults()
    budget, tol = int(rs._number(rows, "BED-TRIALS")), rs._number(rows, "BED-SIZE-TOL-K")
    target = rs._target(limits, unit_id)
    density = any(law.basis == "concentration" for law in laws)
    results = []
    for bed in beds:
        op = io.operation(bed.name)
        held = {"tubes": io.call("pfr.NumberOfTubes.get", lambda op=op: op.NumberOfTubes, name=bed.name),
                "diameter_m": io.call("pfr.TubeDiameterValue.get", lambda op=op: op.TubeDiameterValue, name=bed.name),
                "length_m": io.call("pfr.TubeLengthValue.get", lambda op=op: op.TubeLengthValue, name=bed.name)}
        D, N, L = rs._known(held["diameter_m"]), rs._known(held["tubes"]), rs._known(held["length_m"])
        if None in (D, N, L):
            raise RuntimeError(f"{bed.name}: diameter {D}, tubes {N} or length {L} not known before the second sizing")
        geom = {"diameter_m": D, "tubes": N, "area_m2": math.pi / 4.0 * D**2 * N, "length_m": L}
        results.append(rs._size(io, bed, laws, order, density, geom, target, tol, budget, held))
    return {"beds": results, "met": all(r["met"] for r in results), "target": None if target is None else vars(target)}


# -- main ------------------------------------------------------------------------------------------------------------------


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--d0-from", type=Path, required=True, help="a passed D0 run folder (holds d0/<run id>/)")
    ap.add_argument("--manifest", type=Path, default=MANIFEST, help="the bench manifest (the copy with P1's names)")
    ap.add_argument("--reactions", type=Path, required=True)
    ap.add_argument("--reactions-sha256", default="", help="refuse a reactions file of another SHA-256")
    ap.add_argument("--reference-record", type=Path, help="probe 26's reference reading (the tears of probe 25's case)")
    ap.add_argument("--reference-beds", type=Path, help="the reaction step record of the P7 try whose case probe 25 used")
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
    record: dict = {"format": "r-s1-probe30c-record-1", "cold_rule": COLD_RULE, "start_utc": utc(),
                    "sketch2sim_file": sketch2sim.__file__, "folder": str(REPO), "commit": git("rev-parse", "HEAD"),
                    "git_status": git("status", "--porcelain").splitlines(), "driver_sha256": sha256(Path(__file__)),
                    "args": {k: str(v) for k, v in vars(args).items()}}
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
    d0_record = manifest = ref_tears = None
    ref_beds: dict = {}
    try:
        reactions, limits = reaction_step.read_reactions(args.reactions)
        d0_record = json.loads(records[0].read_text(encoding="utf-8"))
        manifest = json.loads(args.manifest.read_text(encoding="utf-8"))
        up = upstream_writes(manifest, d0_record)
        pump_tee = [w for w in up if w["how"] == "splits" and w["origin"].get("by") == "allowed"]
        if len(pump_tee) != 1:
            problems.append(f"the upstream writes hold {len(pump_tee)} allowed splits, not one")
        up_writes = [w for w in up if w not in pump_tee]
        writes = downstream_writes(manifest, d0_record)
        tee = tee_write(manifest, d0_record)
        problems += column_inputs(d0_record, manifest)
        for rcy in CLOSE_ORDER:
            if rcy not in recycle_step.recycles(d0_record):
                problems.append(f"{rcy!r} is not a Recycle of the D0 record")
        if args.reference_record:
            ref_tears = json.loads(args.reference_record.read_text(encoding="utf-8")).get("tears_reference")
        if args.reference_beds:
            ref = json.loads(args.reference_beds.read_text(encoding="utf-8"))
            ref_beds = {b["name"]: b.get("volume_m3") for b in (ref.get("result") or {}).get("beds") or ()}
        case_src = records[0].parent / "completed.hsc"
        record.update(d0_record={"path": str(records[0]), "sha256": sha256(records[0])},
                      case_source={"path": str(case_src), "sha256": sha256(case_src)},
                      manifest={"path": str(args.manifest), "sha256": sha256(args.manifest),
                                "note": "this driver reads the bench manifest itself; no value of it goes into the general steps"},
                      reactions={"path": str(args.reactions), "sha256": sha256(args.reactions), "limits": [vars(x) for x in limits]},
                      close_settings={"sensitivity": SENSITIVITY, "max_iterations": CAP})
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
    shutil.copy2(Path(__file__), run / "probe30c_driver.py")
    record.update(census_before=before, protected=protected, marker=str(marker),
                  case_copy={"path": str(case_copy), "sha256": sha256(case_copy)})
    write_json(run / "probe30c_record.json", record)
    events_path, lock = run / "events.jsonl", threading.Lock()

    def log(event, data) -> None:
        line = json.dumps({"t": utc(), "event": event, **dict(data)}, ensure_ascii=False, default=str)
        with lock, open(events_path, "a", encoding="utf-8") as handle:
            handle.write(line + "\n")

    from sketch2sim.optim.hysys import HysysSession

    session = HOOKS["session"](log) if "session" in HOOKS else HysysSession(log=log)
    seed_run = HOOKS.get("seed", recycle_step.seed)
    step_run = HOOKS.get("step", reaction_step.run)
    resize_run = HOOKS.get("resize", resize_beds)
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
            write_json(run / "probe30c_record.json", record)
            print(json.dumps({"wall_deadline": record["wall_deadline"], "marker_kept": str(marker)}), flush=True)
        finally:
            leave(11)

    timer = threading.Timer(args.deadline_min * 60.0, deadline)
    timer.daemon = True
    code = 9
    snaps: dict = {}
    record["snapshots"] = snaps
    try:
        timer.start()
        session.start()
        record["hysys_pid"] = session.own_pid
        session.open(case_copy)
        block = MinimalBlock(session, log, registry_status(), args.release_s)
        code = 1
        # 1. upstream of the beds, under one hold
        block.hold()
        done = [apply_write(block, w) for w in up_writes]
        record["upstream_writes"] = done
        bad = [f"{w['name']}.{w['member']}" for w in done if not w["ok"]]
        if bad:
            raise RuntimeError(f"upstream writes that did not read back: {bad}")
        # 2. the cold seeds, read under the same hold (the feeds hold written values), written by the step
        seeds = {rcy: cold_seed(block, d0_record, rcy) for rcy in CLOSE_ORDER}
        record["cold_seeds"] = seeds
        seeded = seed_run(block, d0_record, {"estimates": {rcy: s["values"] for rcy, s in seeds.items()}})
        write_json(run / "steps" / "1_recycle.json", {**seeded, "n": 1, "round": 0, "by": "driver", "call_id": None,
                                                       "block": "probe 23's minimal block"})
        record["seed"] = {"ok": seeded.get("ok"), "error": seeded.get("error")}
        if not seeded.get("ok"):
            raise RuntimeError(f"mode seed did not run: {seeded.get('error')}")
        record["open_loop_release"] = block.release() if session.held else None
        flows: dict = {}
        record["pump_tee"] = tee_last(block, pump_tee[0], flows)
        record["pump_tee_flows"] = flows
        if not record["pump_tee"]["ok"]:
            raise RuntimeError(f"the new tee's split read back {record['pump_tee']['read_back_idle']}")
        snaps["open_loop"] = state_now(block, d0_record, limits)
        # 3. the reaction step on the cold open loop
        step = step_run(block, d0_record, reactions, {}, limits=limits)
        write_json(run / "steps" / "2_reaction.json", {**step, "n": 2, "round": 0, "by": "driver", "call_id": None,
                                                        "block": "probe 23's minimal block"})
        record["reaction"] = {"ok": step.get("ok"), "error": step.get("error"), "met": (step.get("result") or {}).get("met"),
                              "beds": [{k: b.get(k) for k in ("name", "volume_m3", "outlet_temperature_C", "met", "first_volume_m3")}
                                       | {"trials": len(b.get("trials") or ())} for b in (step.get("result") or {}).get("beds") or ()]}
        snaps["after_reaction_step"] = state_now(block, d0_record, limits)
        if not step.get("ok"):
            raise RuntimeError(f"the reaction step on the cold open loop did not read ok: {step.get('error')}")
        # 4. downstream of the beds and the column's setup, under one hold; the release; the tee after V-102, solver free
        block.hold()
        done = [apply_write(block, w) for w in writes]
        record["downstream_writes"] = done
        bad = [f"{w['name']}.{w['member']}" for w in done if not w["ok"]]
        if bad:
            raise RuntimeError(f"downstream writes that did not read back: {bad}")
        record["column_setup"] = setup_run(block, d0_record, manifest)
        record["downstream_release"] = block.release()
        flows = {}
        record["overhead_tee"] = tee_last(block, tee, flows)
        record["overhead_tee_flows"] = flows
        if not record["overhead_tee"]["ok"]:
            raise RuntimeError(f"the tee after V-102 read back {record['overhead_tee']['read_back_idle']}")
        # 5. the column on its start-up set; the loops without a column; the switch; the loop through the column
        record["column"] = startup_runner(block, d0_record, manifest)
        snaps["after_startup"] = state_now(block, d0_record, limits)
        if not (record["column"].get("startup") or {}).get("converged"):
            raise RuntimeError("the column did not converge on its start-up specifications")
        closes: dict = {}
        record["close"] = closes
        n = 3
        for rcy in [r for r in CLOSE_ORDER if r in NEEDS_NO_COLUMN] + [r for r in CLOSE_ORDER if r not in NEEDS_NO_COLUMN]:
            if rcy not in NEEDS_NO_COLUMN and "switch" not in record:
                # probe 30b's one change: the beds sized again on the loop the closures so far give, before the switch
                record["resize_before_switch"] = resize_run(block, d0_record, reactions, limits)
                write_json(run / "steps" / f"{n}_resize.json", {**record["resize_before_switch"], "n": n, "by": "driver"})
                n += 1
                record["resize_before_switch_summary"] = [
                    {k: b.get(k) for k in ("name", "volume_m3", "outlet_temperature_C", "met")} | {"trials": len(b.get("trials") or ())}
                    for b in record["resize_before_switch"].get("beds") or ()]
                snaps["after_resize_before_switch"] = state_now(block, d0_record, limits)
                record["switch"] = switch_runner(block, d0_record, manifest)
                snaps["after_switch"] = state_now(block, d0_record, limits)
                if not (record["switch"].get("final") or {}).get("converged"):
                    raise RuntimeError("the column did not converge on its final specifications")
            closed = close_run(block, d0_record, {"recycle": rcy, "max_iterations": CAP, "sensitivity": SENSITIVITY})
            write_json(run / "steps" / f"{n}_recycle.json", {**closed, "n": n, "round": 0, "by": "driver", "call_id": None,
                                                              "block": "probe 23's minimal block"})
            n += 1
            result = closed.get("result") or {}
            closes[rcy] = {"ok": closed.get("ok"), "error": closed.get("error"), "state": result.get("state"),
                           "iterations": result.get("iterations"), "columns_converged": result.get("columns_converged")}
            snaps[f"after_close_{rcy}"] = state_now(block, d0_record, limits)
            if result.get("state") != "converged":
                raise RuntimeError(f"{rcy} did not converge: {result.get('state')} ({closed.get('error')})")
        # 6. probe 30c's one change: the closed-loop sizing as an outer pass until no bed is off the step's band
        band = 2.0 * reaction_step._number(reaction_step.load_defaults(), "BED-SIZE-TOL-K")
        passes: list = []
        record["outer_passes"], record["outer_band_K"] = passes, band
        for k in range(1, MAX_PASSES + 1):
            res = resize_run(block, d0_record, reactions, limits)
            write_json(run / "steps" / f"{n}_resize_pass{k}.json", {**res, "n": n, "pass": k, "by": "driver"})
            n += 1
            now = state_now(block, d0_record, limits)
            snaps[f"after_pass_{k}"] = now
            off = beds_off(now["beds"], band)
            passes.append({"pass": k, "trials": sum(len(b.get("trials") or ()) for b in res.get("beds") or ()),
                           "sized": [{x: b.get(x) for x in ("name", "volume_m3", "outlet_temperature_C", "met")}
                                     | {"trials": len(b.get("trials") or ())} for b in res.get("beds") or ()],
                           "read_after": {b: {"T_C": v.get("T_C"), "met": v.get("met"),
                                              "volume_m3": (now.get("bed_volumes") or {}).get(b, {}).get("volume_m3")}
                                          for b, v in now["beds"].items()},
                           "off": off, "column_converged": now.get("column_converged"),
                           "recycles": {r: s.get("state") for r, s in (now.get("recycles") or {}).items()}})
            if not off:
                break
        record["resize"] = {"passes": len(passes), "settled": not passes[-1]["off"]}
        # 7. the column and the Recycles once more
        col, name, cf = _column(block, d0_record)
        check = {"column_converged": bool(block.call("column_flowsheet.CfsConverged.get", lambda: cf.CfsConverged, {"name": name}))}
        if not check["column_converged"]:
            check["column_run"] = _run(block, cf, name)
            check["column_converged"] = check["column_run"]["converged"]
        check["recycles"] = recycle_states(block, d0_record)
        record["check"] = check
        record["tears_after"] = tear_states(block, d0_record)
        if ref_tears:
            record["distance"] = distance(ref_tears, record["tears_after"])
        final = state_now(block, d0_record, limits)
        snaps["end"] = final
        record["bed_volume_distance"] = {b: (None if not ref_beds.get(b) or v["volume_m3"] is None
                                             else abs(v["volume_m3"] - ref_beds[b]) / ref_beds[b])
                                         for b, v in final["bed_volumes"].items()}
        beds_end = {b: v.get("met") for b, v in final["beds"].items()}
        loops_end = {r: s["state"] for r, s in check["recycles"].items()}
        ok_all = (check["column_converged"] and all(s == "converged" for s in loops_end.values())
                  and all(m is True for m in beds_end.values()))
        if not ok_all:  # the exit follows the end snapshot
            record["exit_reason"] = {"column_converged": check["column_converged"], "recycles": loops_end, "beds_met": beds_end}
        code = 0 if ok_all else 1
        if code == 0 and not session.held:
            saved = run / "p9zc_case.hsc"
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
    write_json(run / "probe30c_record.json", record)
    write_json(run / "files_sha256.json", {str(p.relative_to(run)).replace("\\", "/"): sha256(p)
                                           for p in sorted(run.rglob("*")) if p.is_file() and p.name != "files_sha256.json"})
    if clean:
        marker.unlink()
    print(json.dumps({k: record.get(k) for k in ("reaction", "column", "close", "switch", "resize", "check", "exit_reason", "distance", "bed_volume_distance", "error", "exit", "hysys_running_after", "protected_equal", "marker_removed",
                                                 "commit")}, indent=2, default=str)[:3000])
    if not equal:
        return 5
    if not clean:
        return 9
    return code


if __name__ == "__main__":
    sys.exit(main())
