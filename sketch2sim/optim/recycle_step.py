"""The general recycle step of the chain (STRUCTURE.md section 8).

Mode ``seed`` writes the tear estimates the builder agent gives, each estimate stream's temperature, pressure, molar
flow and composition, under one hold, with no release: the caller's writes and its open-loop release follow, so the
step returns with the solver held when it wrote. Mode ``close`` activates one Recycle: its settings under a hold
(``max_iterations`` and the six sensitivities, each only when given; a value left out keeps HYSYS's own, read and
logged), ``IsIgnored`` false, one release under the block's deadline, the wait until the solver is idle, a test of
every column (one more run of a column that is not converged), then the readings. A closure that ends unconverged
or at its cap is a result, not an error: the chain decides.

The places (each Recycle with its estimate stream, every column, the component order) come from the D0 record. Every
COM use is named by its registry id and goes through the door's block (``block.call(label, fn, record)``,
``hold``, ``release``, ``wait_idle``). The call order is that of step D1's blocks ``recycle_settings`` and
``close``, copied out. No case name, unit tag, component name or number of a case stands here."""

from __future__ import annotations

import math
import time
from collections.abc import Callable, Mapping, Sequence
from typing import Any

from .reaction_step import (
    SESSION_ERRORS,
    _known,
    _number,
    _same,
    _server_gone,
    load_defaults,
)

STEP = "recycle"
MODES = ("seed", "close")
SEED_KEYS = ("estimates",)
CLOSE_KEYS = ("recycle", "max_iterations", "sensitivity")
ESTIMATE_KEYS = ("T_C", "P_kPa", "molar_flow_kgmole_h", "composition")
COMPOSITION_SUM_TOL = 1e-6
STATES = {0: "unconverged", 1: "converged", 2: "ignored", 3: "max_iterations"}
"""``RecycleConvergence``: Unconverged 0, Converged 1, Ignored 2, MaxIterations 3 (registry recycle.RecycleConvergence.get)."""

SENSITIVITIES = (
    ("flow", "FlowSensitivityValue", "recycle.FlowSensitivityValue.put.2"),
    ("temperature", "TempSensitivityValue", "recycle.TempSensitivityValue.put"),
    ("pressure", "PresSensitivityValue", "recycle.PresSensitivityValue.put"),
    ("composition", "CompSensitivityValue", "recycle.CompSensitivityValue.put"),
    ("enthalpy", "EnthSensitivityValue", "recycle.EnthSensitivityValue.put"),
    ("vapour_fraction", "VapFracSensitivityValue", "recycle.VapFracSensitivityValue.put"),
)
"""The six sensitivities: the parameter's key, the member, the registry id of its write under the hold."""

# the estimate stream's writes under the hold, each with the registry id of its read-back
STREAM_WRITES = (
    ("T_C", "Temperature", "C", "material_stream.Temperature.SetValue.call.3", "material_stream.Temperature.GetValue.call"),
    ("P_kPa", "Pressure", "kPa", "material_stream.Pressure.SetValue.call", "material_stream.Pressure.GetValue.call"),
    ("molar_flow_kgmole_h", "MolarFlow", "kgmole/h", "material_stream.MolarFlow.SetValue.call.2",
     "material_stream.MolarFlow.GetValue.call"),
)


class RecycleStepError(ValueError):
    """A named stop of the recycle step; ``problems`` lists what stopped it."""

    def __init__(self, *problems: str) -> None:
        super().__init__("; ".join(problems))
        self.problems = list(problems)


def recycles(d0_record: Mapping[str, Any]) -> dict[str, dict[str, str]]:
    """Each Recycle of the D0 record by its id, in the record's order: its HYSYS name, its estimate stream (the
    Recycle's product), its inlet and its tear stream."""
    out: dict[str, dict[str, str]] = {}
    for uid, entry in ((d0_record.get("handle_table") or {}).get("units") or {}).items():
        if not isinstance(entry, Mapping) or entry.get("type") != "recycle":
            continue
        estimate = (entry.get("estimate") or {}).get("hysys_name")
        if entry.get("hysys_name") and estimate:
            out[str(uid)] = {"hysys_name": str(entry["hysys_name"]), "estimate": str(estimate),
                             "inlet": str(entry.get("inlet") or ""), "tear_stream": str(entry.get("tear_stream") or "")}
    return out


def columns(d0_record: Mapping[str, Any]) -> list[str]:
    """The HYSYS name of every column of the D0 record."""
    return [str(c["hysys_name"]) for c in (d0_record.get("columns") or {}).values() if isinstance(c, Mapping) and c.get("hysys_name")]


def _unpack(value: Any) -> Any:
    """A one-element tuple or list as its element: HYSYS V11 answered the get of a Recycle's iteration count with
    one (R-S1's try P9-1)."""
    return value[0] if isinstance(value, list | tuple) and len(value) == 1 else value


def _finite(value: Any) -> bool:
    return isinstance(value, int | float) and not isinstance(value, bool) and math.isfinite(value)


def _estimate_problems(name: str, estimate: Any, order: Sequence[str]) -> list[str]:
    where = f"params.estimates.{name}"
    if not isinstance(estimate, Mapping) or not estimate:
        return [f"{where}: not an object with at least one of {ESTIMATE_KEYS}"]
    problems = [f"{where}: unknown key {k!r}" for k in estimate if k not in ESTIMATE_KEYS]
    for key, check, text in (("T_C", lambda v: v > -273.15, "above absolute zero"), ("P_kPa", lambda v: v > 0, "above 0"),
                             ("molar_flow_kgmole_h", lambda v: v >= 0, "not below 0")):
        if key in estimate and not (_finite(estimate[key]) and check(estimate[key])):
            problems.append(f"{where}.{key}: {estimate[key]!r} is not a finite number {text}")
    if "composition" in estimate:
        x = estimate["composition"]
        if not isinstance(x, Mapping) or not x:
            problems.append(f"{where}.composition: not an object of component fractions")
        else:
            problems += [f"{where}.composition: {c!r} is not a component of the case" for c in x if c not in order]
            bad = [c for c, v in x.items() if not (_finite(v) and 0.0 <= v <= 1.0)]
            problems += [f"{where}.composition.{c}: {x[c]!r} is not a fraction" for c in bad]
            if not bad and abs(sum(float(v) for v in x.values()) - 1.0) > COMPOSITION_SUM_TOL:
                problems.append(f"{where}.composition: the fractions sum to {sum(float(v) for v in x.values())!r}, not 1")
    return problems


def check_params(mode: str, params: Mapping[str, Any], d0_record: Mapping[str, Any], *,
                 defaults: Mapping[str, Mapping[str, str]] | None = None) -> list[str]:
    """The problems of a parameter set (empty: valid). Mode ``seed``: ``estimates``, a Recycle id of the D0 record to
    its estimate (``T_C``, ``P_kPa``, ``molar_flow_kgmole_h``, ``composition`` as component to fraction; each
    optional). Mode ``close``: ``recycle`` (one Recycle id), ``max_iterations`` (a whole number inside the rows
    RECYCLE-CAP-MIN and RECYCLE-CAP-MAX) and ``sensitivity`` (one number for all six, or a mapping by name), both
    optional."""
    if mode not in MODES:
        return [f"mode {mode!r} is not one of {MODES}"]
    if not isinstance(params, Mapping):
        return ["params: not an object"]
    known = recycles(d0_record)
    problems: list[str] = []
    if not known:
        problems.append("the D0 record holds no Recycle with an estimate stream")
    if mode == "seed":
        problems += [f"params: unknown key {k!r}" for k in params if k not in SEED_KEYS]
        estimates = params.get("estimates") or {}
        if not isinstance(estimates, Mapping):
            return problems + ["params.estimates: not an object"]
        order = [str(c) for c in d0_record.get("component_order") or ()]
        for name, estimate in estimates.items():
            if name not in known:
                problems.append(f"params.estimates: {name!r} is not a Recycle of the D0 record")
            else:
                problems += _estimate_problems(name, estimate, order)
        return problems
    rows = load_defaults() if defaults is None else defaults
    problems += [f"params: unknown key {k!r}" for k in params if k not in CLOSE_KEYS]
    if not isinstance(params.get("recycle"), str) or params["recycle"] not in known:
        problems.append(f"params.recycle: {params.get('recycle')!r} is not a Recycle of the D0 record")
    if params.get("max_iterations") is not None:
        cap, low, high = params["max_iterations"], _number(rows, "RECYCLE-CAP-MIN"), _number(rows, "RECYCLE-CAP-MAX")
        if not (_finite(cap) and float(cap) == int(cap) and low <= cap <= high):
            problems.append(f"params.max_iterations: {cap!r} is not a whole number from {low:g} to {high:g}")
    sensitivity = params.get("sensitivity")
    if sensitivity is not None:
        values = sensitivity if isinstance(sensitivity, Mapping) else {key: sensitivity for key, _, _ in SENSITIVITIES}
        names = {key for key, _, _ in SENSITIVITIES}
        problems += [f"params.sensitivity: unknown key {k!r}" for k in values if k not in names]
        problems += [f"params.sensitivity.{k}: {v!r} is not a finite number above 0" for k, v in values.items()
                     if k in names and not (_finite(v) and v > 0)]
    return problems


class _Calls:
    """The step's calls, each through ``block.call`` with its registry id; the solver held and released only through
    the block; a held solver is released after an error."""

    def __init__(self, block: Any) -> None:
        self.block = block
        self.case = block.case
        self.held = False
        self.writes = 0
        self.released = False  # a release was started: the case may have solved since
        self.activated = False  # a Recycle's IsIgnored was written false

    def call(self, label: str, fn: Callable[[], Any], **record: Any) -> Any:
        return self.block.call(label, fn, {"step": STEP, **record})

    def put(self, obj: Any, member: str, value: Any, *, label: str, source: str, ref: str, **record: Any) -> Any:
        self.writes += 1
        self.call(label, lambda: setattr(obj, member, value), object_kind="recycle", member=member, access="put",
                  value=value, source=source, ref=ref, **record)
        back = _unpack(self.call(f"recycle.{member}.get", lambda: getattr(obj, member), **record))
        if not _same(back, value):
            raise RecycleStepError(f"{record.get('name', 'recycle')}.{member}: read back {back!r} after {value!r}")
        return back

    def set_stream(self, stream: Any, member: str, value: float, unit: str, label: str, read: str, *, source: str,
                   ref: str, name: str) -> float:
        self.writes += 1
        self.call(label, lambda: getattr(stream, member).SetValue(value, unit), member=member, access="put",
                  value=value, unit=unit, source=source, ref=ref, name=name)
        back = self.call(read, lambda: getattr(stream, member).GetValue(unit), name=name)
        if not _same(back, value):
            raise RecycleStepError(f"{name}.{member}: read back {back!r} after {value!r} {unit}")
        return back

    def set_fractions(self, stream: Any, values: list[float], *, source: str, ref: str, name: str) -> list[float]:
        self.writes += 1
        self.call("material_stream.ComponentMolarFraction.SetValues.call",
                  lambda: stream.ComponentMolarFraction.SetValues(values, ""), member="ComponentMolarFraction",
                  access="put", value=values, source=source, ref=ref, name=name)
        back = list(self.call("material_stream.ComponentMolarFractionValue.get",
                              lambda: stream.ComponentMolarFractionValue, name=name))
        if not _same(back, values):
            raise RecycleStepError(f"{name}.ComponentMolarFraction: read back {back!r} after {values!r}")
        return back

    def hold(self) -> None:
        self.block.hold()
        self.held = True

    def release(self) -> Any:
        # marked first: a release that raises (its deadline, a COM error) is not started a second time by undo
        self.held, self.released = False, True
        return self.block.release()

    def undo(self) -> dict[str, Any]:
        done: dict[str, Any] = {}
        if self.held:
            try:
                self.release()
                done["released"] = True
            except Exception as error:  # noqa: BLE001
                done["released"] = f"{type(error).__name__}: {error}"
        return done

    def operation(self, name: str) -> Any:
        fs = self.call("simulation_case.Flowsheet.get", lambda: self.case.Flowsheet)
        return self.call("flowsheet.Operations.Item.get", lambda: fs.Operations.Item(name), name=name)

    def stream(self, name: str) -> Any:
        fs = self.call("simulation_case.Flowsheet.get", lambda: self.case.Flowsheet)
        return self.call("collection.Item.get", lambda: fs.MaterialStreams.Item(name), name=name,
                         collection="flowsheet.MaterialStreams")

    def recycle_state(self, op: Any, name: str) -> dict[str, Any]:
        ignored = self.call("recycle.IsIgnored.get", lambda: op.IsIgnored, name=name)
        code = self.call("recycle.RecycleConvergence.get", lambda: op.RecycleConvergence, name=name)
        number = _known(_unpack(code))
        return {"is_ignored": bool(ignored), "code": None if number is None else int(number),
                "state": STATES.get(int(number), f"code {number}") if number is not None else "unknown"}

    def stream_reads(self, stream: Any, name: str) -> dict[str, Any]:
        return {key: _known(self.call(read, lambda m=member, u=unit: getattr(stream, m).GetValue(u), name=name))
                for key, member, unit, _, read in STREAM_WRITES}


def _record(mode: str, params: Mapping[str, Any]) -> dict[str, Any]:
    return {"step": STEP, "mode": mode, "params": dict(params), "result": None, "ok": False, "seconds": 0.0,
            "error": None}


def _fail(record: dict[str, Any], io: _Calls, error: Exception) -> None:
    gone = _server_gone(error) or any(c.__name__ in SESSION_ERRORS for c in type(error).__mro__)
    undo = {} if gone else io.undo()
    if isinstance(error, RecycleStepError):
        record["error"] = {"class": "stop", "problems": list(error.problems)}
    else:
        record["error"] = {"class": type(error).__name__, "text": str(error)}
    # released: a release was started, so the case may have solved; activated: a Recycle's IsIgnored was written false
    record["error"].update(fatal=gone or any(v is not True for v in undo.values()), undo=undo, case_changed=io.writes > 0,
                           released=io.released, activated=io.activated)


def seed(block: Any, d0_record: Mapping[str, Any], params: Mapping[str, Any], *,
         defaults: Mapping[str, Mapping[str, str]] | None = None,
         clock: Callable[[], float] = time.monotonic) -> dict[str, Any]:
    """Mode ``seed``. Reads every Recycle's state; writes each given estimate under one hold and reads it back; reads
    and logs the estimate stream of a Recycle with no estimate (HYSYS's own values are kept). No release: when it
    wrote, the step returns with the solver held (``result.held``), and the caller's writes and release follow. After
    an error a held solver is released."""
    begun = clock()
    record = _record("seed", params)
    problems = check_params("seed", params, d0_record, defaults=defaults)
    if problems:
        record["error"] = {"class": "refused", "problems": problems, "fatal": False, "case_changed": False}
        record["seconds"] = round(clock() - begun, 6)
        return record
    io = _Calls(block)
    order = [str(c) for c in d0_record.get("component_order") or ()]
    estimates = params.get("estimates") or {}
    try:
        result: dict[str, Any] = {"recycles": {}, "held": False}
        for uid, place in recycles(d0_record).items():
            op = io.operation(place["hysys_name"])
            entry = {"estimate_stream": place["estimate"], **io.recycle_state(op, place["hysys_name"])}
            stream = io.stream(place["estimate"])
            given = estimates.get(uid)
            if given:
                if not io.held:
                    io.hold()
                written: dict[str, Any] = {}
                for key, member, unit, label, read in STREAM_WRITES:
                    if key in given:
                        written[key] = io.set_stream(stream, member, float(given[key]), unit, label, read, source="llm",
                                                     ref=f"params.estimates.{uid}.{key}", name=place["estimate"])
                if "composition" in given:
                    x = [float(given["composition"].get(c, 0.0)) for c in order]
                    written["composition"] = dict(zip(order, io.set_fractions(
                        stream, x, source="llm", ref=f"params.estimates.{uid}.composition", name=place["estimate"])))
                entry["written"] = written
            else:
                entry["kept"] = io.stream_reads(stream, place["estimate"])
            result["recycles"][uid] = entry
        result["held"] = io.held
        record["result"] = result
        record["ok"] = True
    except Exception as error:  # noqa: BLE001 - recorded; the caller decides
        _fail(record, io, error)
    record["seconds"] = round(clock() - begun, 6)
    return record


def close(block: Any, d0_record: Mapping[str, Any], params: Mapping[str, Any], *,
          defaults: Mapping[str, Mapping[str, str]] | None = None,
          clock: Callable[[], float] = time.monotonic) -> dict[str, Any]:
    """Mode ``close`` for one Recycle (D1's blocks ``recycle_settings`` and ``close``). The Recycle must read
    ``IsIgnored`` true at the start. Under one hold: the given cap and sensitivities written and read back (the rest
    read and logged), ``IsIgnored`` false and read back; one release under the block's deadline; the wait until the
    solver is idle; every column tested (one more run of a column that is not converged); then the Recycle's
    ``RecycleConvergence``, ``IterationNumberValue`` and ``MaximumIterationsValue`` read, and every other Recycle's
    state. ``ok`` says the step ran; ``result.state`` says how the Recycle closed."""
    begun = clock()
    record = _record("close", params)
    rows = load_defaults() if defaults is None else defaults
    problems = check_params("close", params, d0_record, defaults=rows)
    if problems:
        record["error"] = {"class": "refused", "problems": problems, "fatal": False, "case_changed": False}
        record["seconds"] = round(clock() - begun, 6)
        return record
    io = _Calls(block)
    uid = str(params["recycle"])
    places = recycles(d0_record)
    name = places[uid]["hysys_name"]
    try:
        op = io.operation(name)
        start = io.recycle_state(op, name)
        if not start["is_ignored"]:
            raise RecycleStepError(f"{name}: IsIgnored reads false at the start ({start['state']}); the step closes an ignored Recycle")
        before = {"max_iterations": _known(_unpack(io.call("recycle.MaximumIterationsValue.get", lambda: op.MaximumIterationsValue, name=name)))}
        for key, member, _ in SENSITIVITIES:
            before[key] = _known(_unpack(io.call(f"recycle.{member}.get", lambda m=member: getattr(op, m), name=name)))
        sensitivity = params.get("sensitivity")
        wanted = {} if sensitivity is None else (
            dict(sensitivity) if isinstance(sensitivity, Mapping) else {key: sensitivity for key, _, _ in SENSITIVITIES})
        # D1's order: the six sensitivities, then the cap, then IsIgnored; each is not a physical value (origin repair)
        io.hold()
        settings: dict[str, Any] = {}
        for key, member, label in SENSITIVITIES:
            if key in wanted:
                settings[key] = io.put(op, member, float(wanted[key]), label=label, source="repair",
                                       ref=f"params.sensitivity.{key}" if isinstance(sensitivity, Mapping) else "params.sensitivity",
                                       name=name)
        if params.get("max_iterations") is not None:
            settings["max_iterations"] = io.put(op, "MaximumIterationsValue", float(params["max_iterations"]),
                                                label="recycle.MaximumIterationsValue.put", source="repair",
                                                ref="params.max_iterations", name=name)
        io.activated = True  # from here an error leaves the Recycle possibly active: the record says so
        io.put(op, "IsIgnored", False, label="recycle.IsIgnored.put", source="repair", ref=f"recycle:{uid}", name=name)
        release = io.release()
        idle = block.wait_idle()
        tested: dict[str, Any] = {}
        for column in columns(d0_record):
            cop = io.operation(column)
            cf = io.call("column.ColumnFlowsheet.get", lambda c=cop: c.ColumnFlowsheet, name=column)
            converged = bool(io.call("column_flowsheet.CfsConverged.get", lambda f=cf: f.CfsConverged, name=column))
            runs = 0
            idle_after_run = None
            if not converged:
                io.call("column_flowsheet.Run.call.2", lambda f=cf: f.Run(), name=column)
                runs = 1
                idle_after_run = block.wait_idle()  # the solve the run starts downstream ends before the readings
                converged = bool(io.call("column_flowsheet.CfsConverged.get", lambda f=cf: f.CfsConverged, name=column))
            tested[column] = {"converged": converged, "runs": runs, "idle_after_run": idle_after_run}
        end = io.recycle_state(op, name)
        iterations = _known(_unpack(io.call("recycle.IterationNumberValue.get", lambda: op.IterationNumberValue, name=name)))
        cap = _known(_unpack(io.call("recycle.MaximumIterationsValue.get", lambda: op.MaximumIterationsValue, name=name)))
        others = {}
        for other, place in places.items():
            if other != uid:
                others[other] = io.recycle_state(io.operation(place["hysys_name"]), place["hysys_name"])["state"]
        record["result"] = {
            "recycle": uid, "hysys_name": name, "state": end["state"], "code": end["code"],
            "is_ignored": end["is_ignored"], "iterations": None if iterations is None else int(iterations),
            "max_iterations": None if cap is None else int(cap), "settings_before": before, "settings_written": settings,
            "columns_converged": {c: t["converged"] for c, t in tested.items()}, "columns": tested, "others": others,
            "start": start, "release": release, "idle": idle,
        }
        record["ok"] = True
    except Exception as error:  # noqa: BLE001 - recorded; the caller decides
        _fail(record, io, error)
    record["seconds"] = round(clock() - begun, 6)
    return record
