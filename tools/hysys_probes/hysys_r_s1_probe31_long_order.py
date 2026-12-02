"""R-S1 probe 31: one bench run of the whole long order of STRUCTURE.md 6.1 (amendment 11, 11.3, item 4) through the
general steps' public functions only: recycle_step.seed (the answer cold_seed for every tear, under round 0's hold),
recycle_step.closing_order (the loop test), recycle_step.close, and reaction_step.run in mode build and in mode
closed_loop. No private function of a step is called from here.

On a fresh copy of the passed D0 case (no bed volume from an earlier closed loop), the parts in their fixed order, each
with its pass test; a part that fails its pass test ends the run there, recorded (a bench driver has no free rounds):
  1. round0: under one hold every slot value but the column's specifications, the tee splits and the tears' estimates
     (the bench manifest's values upstream and downstream of the beds, the column's stage pressures), every column
     specification made inactive (a bench difference: 6.1's round 0 leaves the specifications alone; this is the
     bench's stand-in for rule 16's deactivation of the fork's specifications, so that the reaction step's releases
     run with the column at rest; part 3 makes the start pair active); then under the same hold recycle_step.seed with
     the answer cold_seed for every Recycle (held_by_caller); one release; then each tee's split with the solver free
     (fact F1). Pass: every write reads back, the seed step reads ok and found a seed for every Recycle, every split
     reads back.
  2. reaction: reaction_step.run, mode build (the set, the beds sized on the open loop). Pass: every bed solved, met.
  3. column_start: the column on its start pair only (the bench manifest's start-up specifications and goals, D1's
     order), one release, the run. Pass: converged, the degrees of freedom read 0, every product's flow known.
  4. open_loop: no action. Pass (the bench's stand-in for status.read_status): the column converged, every Recycle
     ignored, every bed's outlet known.
  5. recycle:<name> for each loop without a column (closing_order's without_column, in the tears' order):
     recycle_step.close. Pass: this Recycle and every earlier one converged; the column converged.
  6. reaction_resize: reaction_step.run, mode closed_loop, max_passes 1. Pass: every bed solved, each bed's own sizing
     met (sizings_met).
  7. column_final: the switch to the final pair and a run (the bench manifest's final specifications; D1's retry from
     the start pair once; a bench difference: as in probe 30c and D1, the switch's writes are made with the solver
     free, where the builder's column step holds them). Pass: converged, the degrees of freedom read 0, every
     product's flow known, the final pair active.
  8. recycle:<name> for each loop through a column (closing_order's through_column): recycle_step.close. Pass as 5.
  9. reaction_closed: reaction_step.run, mode closed_loop (its cap BED-PASSES-MAX); then the column and every Recycle
     read once more. Pass: the step's met (its end snapshot), the column converged, every Recycle converged.
 10. done: the case saved with the solver free (the bench's stand-in for loop_result.json: the saved file's hash).
After each part a snapshot (the column, each Recycle's state and iterations, each bed's volume and outlet against the
sheet's limit); no checkpoint case per part (a bench driver). At the end the distance of the tears to probe 25's
(--reference-record) and of the bed volumes to the P7 try's (--reference-beds). Bench driver: the bench inputs and cs4
names stand here (it reads the bench manifest itself); the steps get none of them but the close settings that probes
25 to 30c used (sensitivity 1, the manifest's value, and the cap 50). Before the marker: the inputs, the loop test
over every Recycle, a temperature limit at the reactor, and each step's own parameter check for every call the run
makes. Frozen once run. The gate, the block and the bench pieces are probe 30c's, copied; probe 30c's driver-side cold
seed, resize and outer pass are gone (the steps hold them now).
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
HOOKS: dict = {}  # stand-in tests only: "session", "census", "registry", "seed", "split", "close", "step",
#                   "column_pressures", "column_start", "column_switch", "column_check", "exit"


class PartFailed(RuntimeError):
    """A part's pass test did not hold: the run ends there (a bench driver has no free rounds); ``test`` is the test's
    record, as a passed part keeps it."""

    def __init__(self, part: str, test: dict) -> None:
        super().__init__(f"part {part}: the pass test did not hold")
        self.part, self.test = part, test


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


def tee_free(block, w, tol=1e-6) -> dict:
    """A tee's split written with the solver free (fact F1; STRUCTURE.md 7, entry 3), probe 23c's tee_last: the flows of
    its products read before and after, and the split read again once IsSolving reads false."""
    products = list(w["value"])
    before = _flows(block, products)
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
    rec["products_before"], rec["products_after"] = before, _flows(block, products)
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


# -- the readings: streams, tears, beds, Recycles, the distance to probe 25 ------------------------------------------------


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


def tear_states(block, d0_record: dict) -> dict:
    """Each Recycle's inlet (the tear stream) and estimate stream as HYSYS holds them."""
    from sketch2sim.optim import recycle_step

    order = list(d0_record["component_order"])
    return {uid: {"inlet": _state(block, place["inlet"], order), "estimate": _state(block, place["estimate"], order)}
            for uid, place in recycle_step.recycles(d0_record).items()}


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


def recycle_states(block, d0_record: dict) -> dict:
    """Each Recycle's state and iteration count as HYSYS reads them now."""
    from sketch2sim.optim import recycle_step

    fs = block.call("simulation_case.Flowsheet.get", lambda: block.case.Flowsheet, {})
    out = {}
    for uid, place in recycle_step.recycles(d0_record).items():
        name = place["hysys_name"]
        op = block.call("flowsheet.Operations.Item.get", lambda n=name: fs.Operations.Item(n), {"name": name})
        code = block.call("recycle.RecycleConvergence.get", lambda: op.RecycleConvergence, {"name": name})
        n = block.call("recycle.IterationNumberValue.get", lambda: op.IterationNumberValue, {"name": name})
        code = code[0] if isinstance(code, (list, tuple)) and len(code) == 1 else code
        n = n[0] if isinstance(n, (list, tuple)) and len(n) == 1 else n
        out[uid] = {"code": code, "state": {0: "unconverged", 1: "converged", 2: "ignored", 3: "max_iterations"}.get(code, f"code {code}"),
                    "iterations": n}
    return out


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


def column_pressures(block, d0_record: dict, manifest: dict) -> dict:
    """Round 0, under its hold: the column's stage pressures (slot values, read back) and every specification inactive."""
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
    out["active"] = _activate(block, cf, name, ())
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


def column_start(block, d0_record: dict, manifest: dict) -> dict:
    """Part 3: under one hold the goals of the start-up specifications and of D0's two specifications, the start-up
    specifications active and every other inactive (D1's _column_writes); one release; the run on the start pair only
    (one more run if it does not converge)."""
    spec = manifest["units"][COLUMN]
    col, name, cf = _column(block, d0_record)
    block.hold()
    startup, goals = [], []
    for s in spec["specs"]:
        role = str(s.get("role", ""))
        if role.startswith("startup") or s["type"] in ("clmcompfracspec", "clmcomprecoveryspec"):
            goals.append(_goal(block, cf, s["name"], s["goal"], {**BENCH, "ref": f"units.{COLUMN}.specs: {s['name']}"}))
            if role.startswith("startup"):
                startup.append(s["name"])
    out: dict = {"goals": goals, "startup_names": startup, "active": _activate(block, cf, name, tuple(startup))}
    out["release"] = block.release()
    out["startup"] = _run(block, cf, name)
    return out


def column_switch(block, d0_record: dict, manifest: dict) -> dict:
    """Part 7, with the solver free: each temperature specification created and bound to its stage with its goal, the
    final specifications active, a run (D1's retry from the start-up set when it fails)."""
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
    out["final_names"] = list(final)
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


def column_converged(block, d0_record: dict) -> bool:
    col, name, cf = _column(block, d0_record)
    return bool(block.call("column_flowsheet.CfsConverged.get", lambda: cf.CfsConverged, {"name": name}))


def column_check(block, d0_record: dict) -> dict:
    """6.1's column test: converged, the degrees of freedom read 0, every product's molar flow known."""
    col, name, cf = _column(block, d0_record)
    converged = bool(block.call("column_flowsheet.CfsConverged.get", lambda: cf.CfsConverged, {"name": name}))
    dof = block.call("column_flowsheet.DegreesOfFreedom.get", lambda: cf.DegreesOfFreedom, {"name": name})
    dof = dof[0] if isinstance(dof, (list, tuple)) and len(dof) == 1 else dof
    flows = _flows(block, d0_record["structure_operations"][name]["products"])
    known = {s: isinstance(f, (int, float)) and not isinstance(f, bool) and f != -32767 and math.isfinite(f)
             for s, f in flows.items()}
    return {"converged": converged, "degrees_of_freedom": dof, "products": flows, "products_known": all(known.values()),
            "ok": converged and isinstance(dof, (int, float)) and not isinstance(dof, bool) and dof == 0 and all(known.values())}


def state_now(block, d0_record: dict, limits) -> dict:
    """The snapshot after a part: the column, the Recycles, each bed's outlet against the limit and its volume."""
    return {"column_converged": column_converged(block, d0_record), "recycles": recycle_states(block, d0_record),
            "beds": bed_outlets(block, d0_record, limits), "bed_volumes": bed_volumes(block, d0_record)}


def upstream_writes(manifest: dict, d0_record: dict) -> list[dict]:
    """Probe 23c's bench writes upstream of the beds, without its tear estimates (the cold seeds replace them); the two
    tee splits among them are written with the solver free after round 0's release."""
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


def _brief(step: dict) -> dict:
    """A step record in a few fields for the record's part list (the whole record goes to steps/<n>_<step>.json)."""
    result = step.get("result") or {}
    beds = [{k: b.get(k) for k in ("name", "volume_m3", "outlet_temperature_C", "solved", "met", "sizing_met")}
            | {"trials": len(b.get("trials") or ())} for b in result.get("beds") or ()]
    return {"ok": step.get("ok"), "error": step.get("error"), "mode": result.get("mode"), "met": result.get("met"),
            "settled": result.get("settled"), "sizings_met": result.get("sizings_met"),
            "passes": [{"pass": p.get("pass"), "trials": p.get("trials"), "off": p.get("off")} for p in result.get("passes") or ()],
            "beds": beds}


# -- main ------------------------------------------------------------------------------------------------------------------


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--d0-from", type=Path, required=True, help="a passed D0 run folder (holds d0/<run id>/)")
    ap.add_argument("--manifest", type=Path, default=MANIFEST, help="the bench manifest (the copy with P1's names)")
    ap.add_argument("--reactions", type=Path, required=True)
    ap.add_argument("--reactions-sha256", required=True, help="refuse a reactions file of another SHA-256")
    ap.add_argument("--reference-record", type=Path, help="probe 26's reference reading (the tears of probe 25's case)")
    ap.add_argument("--reference-beds", type=Path, help="the reaction step record of the P7 try whose case probe 25 used")
    ap.add_argument("--runs-root", type=Path, required=True)
    ap.add_argument("--run-name", required=True)
    ap.add_argument("--marker", type=Path, required=True)
    ap.add_argument("--deadline-min", type=float, default=30.0)
    ap.add_argument("--release-s", type=float, default=120.0)
    ap.add_argument("--account", default="machine A, next account")
    ap.add_argument("--protected", nargs="*", default=[], help="PATH=SHA256 pairs: both oracle cases of RULES.md section 5")
    args = ap.parse_args(argv)

    import sketch2sim
    from sketch2sim.optim import reaction_step, recycle_step

    run = (args.runs_root / args.run_name).resolve()
    record: dict = {"format": "r-s1-probe31-record-1", "start_utc": utc(),
                    "sketch2sim_file": sketch2sim.__file__, "folder": str(REPO), "commit": git("rev-parse", "HEAD"),
                    "git_status": git("status", "--porcelain").splitlines(), "driver_sha256": sha256(Path(__file__)),
                    "args": {k: str(v) for k, v in vars(args).items()},
                    "steps_code": {"reaction_step": sha256(Path(reaction_step.__file__)),
                                   "recycle_step": sha256(Path(recycle_step.__file__)),
                                   "step_defaults": sha256(Path(reaction_step.DEFAULTS_PATH))}}
    problems: list[str] = []
    if not str(Path(sketch2sim.__file__).resolve()).startswith(str(REPO)):
        problems.append(f"sketch2sim resolves to {sketch2sim.__file__}, not under {REPO} (set PYTHONPATH)")
    if run.exists():
        problems.append(f"the try folder exists: {run}")
    if not args.reactions.is_file() or sha256(args.reactions) != args.reactions_sha256:
        problems.append(f"the reactions file {args.reactions} is missing or its SHA-256 is not {args.reactions_sha256}")
    records = sorted(args.d0_from.glob("d0/*/d0_record.json"))
    if len(records) != 1:
        problems.append(f"the D0 folder holds {len(records)} d0_record.json, not one")
    d0_record = manifest = ref_tears = split = None
    ref_beds: dict = {}
    try:
        reactions, limits = reaction_step.read_reactions(args.reactions)
        d0_record = json.loads(records[0].read_text(encoding="utf-8"))
        manifest = json.loads(args.manifest.read_text(encoding="utf-8"))
        up = upstream_writes(manifest, d0_record)
        held_writes = [w for w in up if w["how"] != "splits"] + downstream_writes(manifest, d0_record)
        free_splits = [w for w in up if w["how"] == "splits"] + [tee_write(manifest, d0_record)]
        if len([w for w in free_splits if w["origin"].get("by") == "allowed"]) != 1:
            problems.append("the splits hold not exactly one allowed split")
        problems += column_inputs(d0_record, manifest)
        split = HOOKS.get("split", recycle_step.closing_order)(d0_record)
        if sorted(split["without_column"] + split["through_column"]) != sorted(recycle_step.recycles(d0_record)):
            problems.append(f"the loop test did not place every Recycle: {split}")
        reactors = sorted(reaction_step.reactor_beds(d0_record))
        for unit_id in reactors:
            if not [x for x in limits if x.unit_label == unit_id and x.quantity == "temperature"]:
                problems.append(f"the reactions file holds no temperature limit at {unit_id}: the beds would not be sized")
        if not reactors:
            problems.append("the D0 record holds no plug-flow bed")
        # each step's own parameter check, for every call this run makes (a bad row of step_defaults.csv refuses here)
        cold = {"estimates": {uid: recycle_step.COLD_SEED for uid in recycle_step.recycles(d0_record)}}
        problems += [f"seed: {p}" for p in recycle_step.check_params("seed", cold, d0_record)]
        for uid in recycle_step.recycles(d0_record):
            problems += [f"close {uid}: {p}" for p in recycle_step.check_params(
                "close", {"recycle": uid, "max_iterations": CAP, "sensitivity": SENSITIVITY}, d0_record)]
        for mode, cap in (("build", None), ("closed_loop", 1), ("closed_loop", None)):
            problems += [f"reaction {mode} {cap}: {p}" for p in reaction_step.check_params(
                {}, d0_record, reactions, mode=mode, max_passes=cap)]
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
                      close_settings={"sensitivity": SENSITIVITY, "max_iterations": CAP},
                      closing_order=split)
    except Exception as error:  # noqa: BLE001
        problems.append(f"inputs: {type(error).__name__}: {error}")
    if problems:
        print(json.dumps({"refused": problems}, indent=2, default=str))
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
    shutil.copy2(Path(__file__), run / "probe31_driver.py")
    shutil.copy2(args.reactions, run / "reactions.json")
    record.update(census_before=before, protected=protected, marker=str(marker),
                  case_copy={"path": str(case_copy), "sha256": sha256(case_copy)})
    write_json(run / "probe31_record.json", record)
    events_path, lock = run / "events.jsonl", threading.Lock()

    def log(event, data) -> None:
        line = json.dumps({"t": utc(), "event": event, **dict(data)}, ensure_ascii=False, default=str)
        with lock, open(events_path, "a", encoding="utf-8") as handle:
            handle.write(line + "\n")

    from sketch2sim.optim.hysys import HysysSession

    session = HOOKS["session"](log) if "session" in HOOKS else HysysSession(log=log)
    seed_run = HOOKS.get("seed", recycle_step.seed)
    close_run = HOOKS.get("close", recycle_step.close)
    step_run = HOOKS.get("step", reaction_step.run)
    pressures_run = HOOKS.get("column_pressures", column_pressures)
    start_run = HOOKS.get("column_start", column_start)
    switch_run = HOOKS.get("column_switch", column_switch)
    check_run = HOOKS.get("column_check", column_check)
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
            write_json(run / "probe31_record.json", record)
            print(json.dumps({"wall_deadline": record["wall_deadline"], "marker_kept": str(marker)}), flush=True)
        finally:
            leave(11)

    timer = threading.Timer(args.deadline_min * 60.0, deadline)
    timer.daemon = True
    code = 9
    snaps: dict = {}
    parts: list = []
    record["snapshots"], record["parts"] = snaps, parts
    n = 0

    def step_file(step: str, data: dict, part: str) -> None:
        nonlocal n
        n += 1
        write_json(run / "steps" / f"{n}_{step}.json", {**data, "n": n, "round": 0, "part": part, "by": "driver",
                                                        "call_id": None, "block": "probe 23's minimal block"})

    def passed(part: str, begun: float, test: dict) -> None:
        parts.append({"part": part, "passed": True, "seconds": round(time.monotonic() - begun, 3), "test": test})
        snaps[part] = state_now(block, d0_record, limits)
        write_json(run / "probe31_record.json", record)

    current = {"part": "start"}  # the part that runs now: a failure of any kind is recorded under its name

    def closes(part: str, uids: list[str], closed: list[str]) -> None:
        for uid in uids:
            current["part"] = f"recycle:{uid}"
            begun = time.monotonic()
            res = close_run(block, d0_record, {"recycle": uid, "max_iterations": CAP, "sensitivity": SENSITIVITY})
            step_file("recycle", res, f"recycle:{uid}")
            closed.append(uid)
            states = recycle_states(block, d0_record)
            col = column_converged(block, d0_record)
            result = res.get("result") or {}
            test = {"order_part": part, "ok": res.get("ok"), "error": res.get("error"), "state": result.get("state"),
                    "iterations": result.get("iterations"), "column_converged": col,
                    "closed_so_far": {u: states[u]["state"] for u in closed}}
            if not (res.get("ok") and all(states[u]["state"] == "converged" for u in closed) and col):
                raise PartFailed(f"recycle:{uid}", test)
            passed(f"recycle:{uid}", begun, test)

    try:
        timer.start()
        session.start()
        record["hysys_pid"] = session.own_pid
        session.open(case_copy)
        block = MinimalBlock(session, log, registry_status(), args.release_s)
        code = 1
        # part 1: round0
        current["part"] = "round0"
        begun = time.monotonic()
        block.hold()
        done = [apply_write(block, w) for w in held_writes]
        record["round0_writes"] = done
        record["round0_column"] = pressures_run(block, d0_record, manifest)
        seeded = seed_run(block, d0_record, {"estimates": {uid: recycle_step.COLD_SEED for uid in recycle_step.recycles(d0_record)}},
                          held_by_caller=True)
        step_file("recycle", seeded, "round0")
        record["round0_release"] = block.release() if session.held else None
        record["round0_splits"] = [tee_free(block, w) for w in free_splits]
        bad = [f"{w['name']}.{w['member']}" for w in done if not w["ok"]] + [w["name"] for w in record["round0_splits"] if not w["ok"]]
        seeds = {uid: {"found": (e.get("cold_seed") or {}).get("found"), "source_stream": (e.get("cold_seed") or {}).get("source_stream"),
                       "path": (e.get("cold_seed") or {}).get("path"), "written": e.get("written")}
                 for uid, e in ((seeded.get("result") or {}).get("recycles") or {}).items()}
        test = {"writes": len(done), "not_read_back": bad, "seed_ok": seeded.get("ok"), "seed_error": seeded.get("error"),
                "seeds": seeds}
        if bad or not seeded.get("ok") or not seeds or not all(s["found"] for s in seeds.values()):
            raise PartFailed("round0", test)
        passed("round0", begun, test)
        # part 2: reaction, mode build
        current["part"] = "reaction"
        begun = time.monotonic()
        step = step_run(block, d0_record, reactions, {}, limits=limits)
        step_file("reaction", step, "reaction")
        test = _brief(step)
        if not (step.get("ok") and test["beds"] and all(b["solved"] for b in test["beds"])):
            raise PartFailed("reaction", test)
        passed("reaction", begun, test)
        # part 3: column_start
        current["part"] = "column_start"
        begun = time.monotonic()
        record["column_start"] = start_run(block, d0_record, manifest)
        test = {"run": record["column_start"].get("startup"), "check": check_run(block, d0_record)}
        if not ((record["column_start"].get("startup") or {}).get("converged") and test["check"]["ok"]):
            raise PartFailed("column_start", test)
        passed("column_start", begun, test)
        # part 4: open_loop (the bench's stand-in for status.read_status)
        current["part"] = "open_loop"
        begun = time.monotonic()
        now = state_now(block, d0_record, limits)
        test = {"column_converged": now["column_converged"], "recycles": {u: s["state"] for u, s in now["recycles"].items()},
                "beds_known": {b: v["T_C"] is not None for b, v in now["beds"].items()}}
        if not (now["column_converged"] and test["recycles"] and all(s == "ignored" for s in test["recycles"].values())
                and test["beds_known"] and all(test["beds_known"].values())):
            raise PartFailed("open_loop", test)
        passed("open_loop", begun, test)
        # part 5: the loops without a column
        closed: list[str] = []
        closes("5", split["without_column"], closed)
        # part 6: reaction_resize, mode closed_loop with one pass
        current["part"] = "reaction_resize"
        begun = time.monotonic()
        step = step_run(block, d0_record, reactions, {}, limits=limits, mode="closed_loop", max_passes=1)
        step_file("reaction", step, "reaction_resize")
        test = _brief(step)
        if not (step.get("error") is None and test["sizings_met"] and test["beds"] and all(b["solved"] for b in test["beds"])):
            raise PartFailed("reaction_resize", test)
        passed("reaction_resize", begun, test)
        # part 7: column_final
        current["part"] = "column_final"
        begun = time.monotonic()
        record["column_final"] = switch_run(block, d0_record, manifest)
        final = record["column_final"]
        test = {"run": final.get("final"), "active": final.get("active"), "final_names": final.get("final_names"),
                "check": check_run(block, d0_record)}
        if not ((final.get("final") or {}).get("converged") and test["check"]["ok"] and test["final_names"]
                and set(test["active"] or ()) == set(test["final_names"])):
            raise PartFailed("column_final", test)
        passed("column_final", begun, test)
        # part 8: the loops through a column
        closes("8", split["through_column"], closed)
        # part 9: reaction_closed, mode closed_loop; then the column and every Recycle read once more
        current["part"] = "reaction_closed"
        begun = time.monotonic()
        step = step_run(block, d0_record, reactions, {}, limits=limits, mode="closed_loop")
        step_file("reaction", step, "reaction_closed")
        test = _brief(step)
        states = recycle_states(block, d0_record)
        test.update(column_converged=column_converged(block, d0_record), recycles={u: s["state"] for u, s in states.items()})
        if not (step.get("ok") and test["met"] and test["column_converged"] and test["recycles"]
                and all(s == "converged" for s in test["recycles"].values())):
            raise PartFailed("reaction_closed", test)
        passed("reaction_closed", begun, test)
        # part 10: done
        current["part"] = "done"
        record["tears_after"] = tear_states(block, d0_record)
        if ref_tears:
            record["distance"] = distance(ref_tears, record["tears_after"])
        end = snaps["reaction_closed"]
        record["bed_volume_distance"] = {b: (None if not ref_beds.get(b) or v["volume_m3"] is None
                                             else abs(v["volume_m3"] - ref_beds[b]) / ref_beds[b])
                                         for b, v in end["bed_volumes"].items()}
        if session.held:
            raise PartFailed("done", {"held": True, "reason": "the solver is held at the end; no save"})
        saved = run / "p31_case.hsc"
        session.save_as(saved)
        for _ in range(40):
            if saved.exists():
                break
            time.sleep(0.25)
        record["saved_case"] = {"path": str(saved), "sha256": sha256(saved) if saved.exists() else None}
        parts.append({"part": "done", "passed": bool(record["saved_case"]["sha256"]), "test": record["saved_case"]})
        code = 0 if record["saved_case"]["sha256"] else 1
    except PartFailed as stop:
        record["failed_part"] = {"part": stop.part, "test": stop.test}
        parts.append({"part": stop.part, "passed": False, "test": stop.test})
        try:
            snaps[f"failed_{stop.part}"] = state_now(block, d0_record, limits)
        except Exception as error:  # noqa: BLE001 - recorded only
            record["failed_snapshot_error"] = f"{type(error).__name__}: {error}"
        code = 1
    except Exception as error:  # noqa: BLE001
        record["error"] = {"error": f"{type(error).__name__}: {error}", "traceback": traceback.format_exc()[-3000:]}
        record["failed_part"] = {"part": current["part"], "error": record["error"]["error"]}
        parts.append({"part": current["part"], "passed": False, "test": {"error": record["error"]["error"]}})
        if "block" in locals():
            try:
                snaps[f"failed_{current['part']}"] = state_now(block, d0_record, limits)
            except Exception as again:  # noqa: BLE001 - recorded only
                record["failed_snapshot_error"] = f"{type(again).__name__}: {again}"
        code = 1
    finally:
        record["held_at_quit"] = bool(getattr(session, "held", False))  # no save follows a held solver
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
    write_json(run / "probe31_record.json", record)
    write_json(run / "files_sha256.json", {str(p.relative_to(run)).replace("\\", "/"): sha256(p)
                                           for p in sorted(run.rglob("*")) if p.is_file() and p.name != "files_sha256.json"})
    if clean:
        marker.unlink()
    print(json.dumps({k: record.get(k) for k in ("parts", "failed_part", "distance", "bed_volume_distance", "error", "exit",
                                                 "hysys_running_after", "protected_equal", "marker_removed", "commit")},
                     indent=2, default=str)[:4000])
    if not equal:
        return 5
    if not clean:
        return 9
    return code


if __name__ == "__main__":
    sys.exit(main())
