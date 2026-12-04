"""The general recycle step of the chain (STRUCTURE.md section 8).

Mode ``seed`` writes the tear estimates under one hold, with no release: the caller's writes and its open-loop release
follow, so the step returns with the solver held when it wrote. For each tear the builder agent either gives the
estimate (temperature, pressure, molar flow, composition) or answers ``cold_seed``; for the answer ``cold_seed`` the
step derives the estimate by the rule :func:`cold_seed` from the inlets that the flowsheet itself holds ("seed without
an estimate"). Mode ``close`` activates one Recycle: its settings under a hold (the cap ``max_iterations``, the
call's or else the row RECYCLE-CAP-DEFAULT of step_defaults.csv; the six sensitivities only when given, else HYSYS's
own, read and logged), ``IsIgnored`` false, one release, the wait until the solver is idle, a test of every column
(one more run of a column that is not converged), then the readings. HYSYS may make as many passes of the loop's units
as the cap inside that one release, so the release, every wait before the readings (after a column's run too) and a
column's own run have a deadline that grows with the cap (:func:`recycle_release_deadline`, set on the door by
:func:`raised_release_deadline`; the run through the session's own deadline, amendment 87, 87.3). A closure that
ends unconverged or at its cap is a result, not an error: the chain decides.

The loop test (:func:`loop_through_column`, :func:`closing_order`) tells from the D0 record's connections whether a
Recycle's loop passes through a column, so that the builder closes the loops without a column before the column's
switch to its final pair and the loops through a column after it.

The places (each Recycle with its estimate stream, every column, the units and their streams, the component order)
come from the D0 record. Every COM use is named by its registry id and goes through the door's block
(``block.call(label, fn, record)``, ``hold``, ``release``, ``wait_idle``). The call order is that of step D1's blocks
``recycle_settings`` and ``close``, copied out. No case name, unit tag, component name or number of a case stands
here."""

from __future__ import annotations

import math
import time
from collections.abc import Callable, Iterator, Mapping, Sequence
from contextlib import contextmanager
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

COLD_SEED = "cold_seed"
"""The builder agent's answer for a tear that it gives no estimate for: the step derives one by :func:`cold_seed`."""
COLD_SEED_RULE = "recycle_step.cold_seed"
"""The ``ref`` of a cold seed's writes (origin ``rule``): the rule's module and function; where a walk upstream chose a
fresh feed, the first part of the ref (:func:`_cold_seed_ref`), so that a match on this prefix finds every cold seed."""
FOUND_BY = ("loop_unit_inlet", "fresh_feed_upstream")
"""How :func:`cold_seed` found its source stream (a seed's ``found_by``): an inlet of a unit of the loop that HYSYS reads
as known, or a fresh feed stream upstream of such an inlet that reads unknown, through units outside the loop."""
SEED_FRACTION_ROW = "RECYCLE-SEED-FRACTION"
"""The row of step_defaults.csv that gives the cold seed's share of its source inlet's molar flow."""
CAP_DEFAULT_ROW = "RECYCLE-CAP-DEFAULT"
"""The row of step_defaults.csv that gives the cap written by mode ``close`` when the call gives no ``max_iterations``
(origin DEFAULT): a safety net under rule 24, not HYSYS's own cap of a new Recycle (amendment 22, 22.4, item 11)."""
PASS_ROW = "RECYCLE-PASS-S"
"""The row of step_defaults.csv that gives the seconds one pass of a Recycle's loop may take where the run has
measured none (:func:`recycle_release_deadline`)."""
PASS_MARGIN_ROW = "RECYCLE-PASS-MARGIN"
"""The row of step_defaults.csv that gives the margin on a measured pass of the loop's units: at least
:data:`MARGIN_MIN` (rule 24)."""
MARGIN_MIN = 3.0
"""Rule 24: every budget, cap and deadline is a safety net of at least three times the measured need."""
DEADLINE_RULE = "recycle_step.recycle_release_deadline"
"""The ``rule`` of the deadline of a release while a Recycle iterates (a close record's ``release_deadline``)."""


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


def _operations(d0_record: Mapping[str, Any]) -> dict[str, dict[str, Any]]:
    """Every unit of the D0 record by its HYSYS name, with its feed and product streams: the units of
    ``structure_operations``, and each Recycle of ``handle_table``, which takes its inlet and gives its estimate
    stream."""
    out: dict[str, dict[str, Any]] = {}
    for name, op in (d0_record.get("structure_operations") or {}).items():
        if isinstance(op, Mapping):
            out[str(name)] = {"type": str(op.get("type") or ""), "feeds": [str(s) for s in op.get("feeds") or ()],
                              "products": [str(s) for s in op.get("products") or ()]}
    for place in recycles(d0_record).values():
        if place["inlet"]:
            out[place["hysys_name"]] = {"type": "recycle", "feeds": [place["inlet"]], "products": [place["estimate"]]}
    return out


def _reach(start: str, edges: Mapping[str, set[str]]) -> set[str]:
    seen, queue = {start}, [start]
    while queue:
        for nxt in edges.get(queue.pop(), ()):
            if nxt not in seen:
                seen.add(nxt)
                queue.append(nxt)
    return seen


def loop_units(d0_record: Mapping[str, Any], recycle: str, *, closed: Sequence[str] = ()) -> list[str]:
    """The units of a Recycle's loop, by their HYSYS names, in the D0 record's order: the units that lie both
    downstream of the unit its estimate stream enters and upstream of the unit that makes its inlet, in the graph of
    the D0 record's connections (an edge from A to B when a product stream of A is a feed stream of B). This Recycle,
    and each Recycle in ``closed`` (those closed before it), passes its inlet to its estimate stream. Every other
    Recycle is still ignored when this one closes: its estimate acts as a fixed feed, so it has no edge and the loop
    does not run through it. A unit on a side branch that leaves the loop and never returns is not in both sets."""
    places = recycles(d0_record)
    problems = [f"{u!r} is not a Recycle of the D0 record" for u in (recycle, *closed) if u not in places]
    if problems:
        raise RecycleStepError(*problems)
    live = {places[recycle]["hysys_name"], *(places[u]["hysys_name"] for u in closed)}
    ops = _operations(d0_record)
    cut = ({p["hysys_name"] for p in places.values()} | {n for n, op in ops.items() if op["type"] == "recycle"}) - live
    graph = {name: op for name, op in ops.items() if name not in cut}
    taker = {s: name for name, op in graph.items() for s in op["feeds"]}
    maker = {s: name for name, op in graph.items() for s in op["products"]}
    place = places[recycle]
    start, end = taker.get(place["estimate"]), maker.get(place["inlet"])
    if start is None or end is None:
        raise RecycleStepError(f"{recycle}: the D0 record's connections hold no unit that takes its estimate stream "
                               f"{place['estimate']!r} or no unit that makes its inlet {place['inlet']!r}")
    down = _reach(start, {n: {taker[s] for s in op["products"] if s in taker} for n, op in graph.items()})
    up = _reach(end, {n: {maker[s] for s in op["feeds"] if s in maker} for n, op in graph.items()})
    return [name for name in graph if name in down and name in up]


def loop_through_column(d0_record: Mapping[str, Any], recycle: str, *, closed: Sequence[str] = ()) -> bool:
    """The loop test: whether the Recycle's loop (:func:`loop_units`, with the Recycles in ``closed`` closed before
    it) holds a unit listed under the D0 record's ``columns``. It needs no name and no value of a case."""
    found = set(columns(d0_record))
    return any(unit in found for unit in loop_units(d0_record, recycle, closed=closed))


def closing_order(d0_record: Mapping[str, Any], order: Sequence[str] | None = None) -> dict[str, Any]:
    """The Recycles split for the long order of the build: ``without_column`` (closed before the column's switch to
    its final pair, in this order) and ``through_column`` (closed after it, in this order). ``order`` is the order of
    the tears (default: the D0 record's ``completion.tears``, then any other Recycle of its ``handle_table``). Each
    Recycle is tested with the loops without a column before it closed, as they are when it closes; a loop that
    passes through a column with fewer Recycles closed still does with more, so a Recycle found through a column
    stays there. ``loops`` gives each Recycle's units and columns; ``columns`` lists the columns the D0 record names
    (none: every loop is without a column)."""
    places = recycles(d0_record)
    if order is None:
        tears = [str(t.get("recycle_unit")) for t in (d0_record.get("completion") or {}).get("tears") or ()
                 if isinstance(t, Mapping)]
        order = [u for u in tears if u in places] + [u for u in places if u not in tears]
    problems = [f"{u!r} is not a Recycle of the D0 record" for u in order if u not in places]
    problems += [f"{u!r} stands more than once in the order" for u in sorted(set(order)) if list(order).count(u) > 1]
    if problems:
        raise RecycleStepError(*problems)
    found = columns(d0_record)
    without: list[str] = []
    through: list[str] = []
    loops: dict[str, Any] = {}
    for uid in order:
        units = loop_units(d0_record, uid, closed=without)
        hit = [c for c in found if c in units]
        loops[uid] = {"units": units, "columns": hit, "closed_before": list(without)}
        (through if hit else without).append(uid)
    return {"order": list(order), "without_column": without, "through_column": through, "loops": loops,
            "columns": list(found)}


def _unpack(value: Any) -> Any:
    """A one-element tuple or list as its element: HYSYS V11 answered the get of a Recycle's iteration count with
    one (R-S1's try P9-1)."""
    return value[0] if isinstance(value, list | tuple) and len(value) == 1 else value


def _finite(value: Any) -> bool:
    return isinstance(value, int | float) and not isinstance(value, bool) and math.isfinite(value)


def _estimate_problems(name: str, estimate: Any, order: Sequence[str]) -> list[str]:
    where = f"params.estimates.{name}"
    if not isinstance(estimate, Mapping) or not estimate:
        return [f"{where}: neither the answer {COLD_SEED!r} nor an object with at least one of {ESTIMATE_KEYS}"]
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
    optional) or to the answer ``cold_seed`` (the step derives the estimate: :func:`cold_seed`). Mode ``close``:
    ``recycle`` (one Recycle id), ``max_iterations`` (a whole number inside the rows RECYCLE-CAP-MIN and
    RECYCLE-CAP-MAX) and ``sensitivity`` (one number for all six, or a mapping by name), both optional; with no
    ``max_iterations`` the row RECYCLE-CAP-DEFAULT must be a whole number inside the same rows; the rows
    RECYCLE-PASS-S and RECYCLE-PASS-MARGIN must hold the numbers of :func:`recycle_release_deadline`."""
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
        cold = False
        for name, estimate in estimates.items():
            if name not in known:
                problems.append(f"params.estimates: {name!r} is not a Recycle of the D0 record")
            elif estimate == COLD_SEED:
                cold = True
            else:
                problems += _estimate_problems(name, estimate, order)
        if cold:
            try:
                _seed_fraction(load_defaults() if defaults is None else defaults)
            except RecycleStepError as error:
                problems += error.problems
        return problems
    rows = load_defaults() if defaults is None else defaults
    problems += [f"params: unknown key {k!r}" for k in params if k not in CLOSE_KEYS]
    if not isinstance(params.get("recycle"), str) or params["recycle"] not in known:
        problems.append(f"params.recycle: {params.get('recycle')!r} is not a Recycle of the D0 record")
    if params.get("max_iterations") is not None:
        cap, low, high = params["max_iterations"], _number(rows, "RECYCLE-CAP-MIN"), _number(rows, "RECYCLE-CAP-MAX")
        if not (_finite(cap) and float(cap) == int(cap) and low <= cap <= high):
            problems.append(f"params.max_iterations: {cap!r} is not a whole number from {low:g} to {high:g}")
    else:
        try:
            _default_cap(rows)
        except RecycleStepError as error:
            problems += error.problems
    try:
        _pass_rows(rows)
    except RecycleStepError as error:
        problems += error.problems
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
        # the record names the member and access as the registry entry of the label does (<Member>.SetValue, call),
        # so that a door that reads them from the record checks the entry the label names
        self.writes += 1
        self.call(label, lambda: getattr(stream, member).SetValue(value, unit), object_kind="material_stream",
                  member=f"{member}.SetValue", access="call", value=value, unit=unit, source=source, ref=ref, name=name)
        back = self.call(read, lambda: getattr(stream, member).GetValue(unit), name=name)
        if not _same(back, value):
            raise RecycleStepError(f"{name}.{member}: read back {back!r} after {value!r} {unit}")
        return back

    def set_fractions(self, stream: Any, values: list[float], *, source: str, ref: str, name: str) -> list[float]:
        self.writes += 1
        self.call("material_stream.ComponentMolarFraction.SetValues.call",
                  lambda: stream.ComponentMolarFraction.SetValues(values, ""), object_kind="material_stream",
                  member="ComponentMolarFraction.SetValues", access="call", value=values, source=source, ref=ref,
                  name=name)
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

    def state(self, name: str, order: Sequence[str]) -> dict[str, Any]:
        """A stream's temperature (C), pressure (kPa), molar flow (kgmole/h) and composition as HYSYS holds them;
        ``known`` when all four read as values and the fractions are not all zero."""
        stream = self.stream(name)
        out: dict[str, Any] = {"name": name, **self.stream_reads(stream, name)}
        raw = self.call("material_stream.ComponentMolarFractionValue.get", lambda: stream.ComponentMolarFractionValue,
                        name=name)
        values = [_known(v) for v in (raw or ())]
        whole = len(values) == len(order) and None not in values and all(v >= 0.0 for v in values)
        total = math.fsum(values) if whole else 0.0
        out["known"] = None not in (out["T_C"], out["P_kPa"], out["molar_flow_kgmole_h"]) and total > 0.0
        out["composition"] = {c: v / total for c, v in zip(order, values)} if out["known"] else None
        return out


def _seed_fraction(rows: Mapping[str, Mapping[str, str]]) -> float:
    try:
        fraction = float(rows[SEED_FRACTION_ROW]["value"])
    except (KeyError, TypeError, ValueError) as error:
        raise RecycleStepError(f"step_defaults.csv row {SEED_FRACTION_ROW}: no number ({type(error).__name__})") from error
    if not (math.isfinite(fraction) and 0.0 < fraction <= 1.0):
        raise RecycleStepError(f"step_defaults.csv row {SEED_FRACTION_ROW}: {fraction!r} is not a fraction above 0")
    return fraction


def _default_cap(rows: Mapping[str, Mapping[str, str]]) -> int:
    """The row RECYCLE-CAP-DEFAULT: a whole number inside the rows RECYCLE-CAP-MIN and RECYCLE-CAP-MAX."""
    try:
        cap, low, high = (float(rows[row]["value"]) for row in (CAP_DEFAULT_ROW, "RECYCLE-CAP-MIN", "RECYCLE-CAP-MAX"))
    except (KeyError, TypeError, ValueError) as error:
        raise RecycleStepError(f"step_defaults.csv row {CAP_DEFAULT_ROW}: no number, or no row RECYCLE-CAP-MIN or "
                               f"RECYCLE-CAP-MAX ({type(error).__name__})") from error
    if not (math.isfinite(cap) and cap == int(cap) and low <= cap <= high):
        raise RecycleStepError(f"step_defaults.csv row {CAP_DEFAULT_ROW}: {cap!r} is not a whole number from {low:g} "
                               f"to {high:g}")
    return int(cap)


def _pass_rows(rows: Mapping[str, Mapping[str, str]]) -> tuple[float, float]:
    """The rows RECYCLE-PASS-S (seconds above 0) and RECYCLE-PASS-MARGIN (at least :data:`MARGIN_MIN`, rule 24); a
    named stop where they hold no such number."""
    try:
        per_pass, margin = (float(rows[row]["value"]) for row in (PASS_ROW, PASS_MARGIN_ROW))
    except (KeyError, TypeError, ValueError) as error:
        raise RecycleStepError(f"step_defaults.csv rows {PASS_ROW} and {PASS_MARGIN_ROW}: no number, or no row "
                               f"({type(error).__name__})") from error
    problems = []
    if not (math.isfinite(per_pass) and per_pass > 0):
        problems.append(f"step_defaults.csv row {PASS_ROW}: {per_pass!r} is not a number of seconds above 0")
    if not (math.isfinite(margin) and margin >= MARGIN_MIN):
        problems.append(f"step_defaults.csv row {PASS_MARGIN_ROW}: {margin!r} is not a number of at least "
                        f"{MARGIN_MIN:g} (rule 24)")
    if problems:
        raise RecycleStepError(*problems)
    return per_pass, margin


def recycle_release_deadline(cap: float | None = None, *, pass_s: float | None = None, columns: int = 0,
                             defaults: Mapping[str, Mapping[str, str]] | None = None, door_s: float | None = None,
                             read_back_s: float | None = None) -> dict[str, Any]:
    """The deadline of each release and wait while a Recycle iterates: in its close, and in any later release before
    it has converged or stopped (a higher cap, a column's run, a pass of the reaction step's mode ``closed_loop``).
    HYSYS may make up to ``cap`` passes of the loop's units inside one release, so ``seconds`` is the cap (None: the
    row RECYCLE-CAP-DEFAULT, the cap that mode ``close`` writes when the call gives none) times the seconds one pass
    may take: the row RECYCLE-PASS-S, or, where the run has measured a pass of the units inside the loop (``pass_s``:
    the seconds of the last release that solved them, the column and the beds), RECYCLE-PASS-MARGIN times that measure
    where that is longer (rule 24). Mode ``close`` makes up to ``waits`` = 2 + ``columns`` waits under it (the release,
    the wait after it, and one wait after each column's run, for ``columns`` columns of the D0 record) and up to
    ``runs`` = ``columns`` runs of a column under it (amendment 87, 87.3). Each stands under ``call_s``: ``seconds``,
    or the door's own deadline where that is longer (``door_s``, the door's ``release_deadline_s`` when the close
    starts: the close never lowers it); and the release's read-back of the close's writes has a deadline of the
    door's own (``read_back_s``, the door's ``read_back_s``). So a clock check before a close counts ``close_s`` =
    (``waits`` + ``runs``) times ``call_s``, plus ``read_back_s``: the close's whole wait where the door's two are
    given (the review of 87.3, low 1); before any other single release ``call_s``. Reads nothing of HYSYS; a named
    stop (:class:`RecycleStepError`) where a cap, a measure or ``door_s`` is not a number above 0, ``read_back_s``
    not a number of at least 0, or ``columns`` not a whole number of at least 0. Returns ``seconds``, ``call_s``,
    ``close_s``, ``waits``, ``runs``, ``read_back_s``, ``per_pass_s``, ``cap``, ``pass_s``, ``columns`` and
    ``rule``."""
    rows = load_defaults() if defaults is None else defaults
    per_pass, margin = _pass_rows(rows)
    if cap is None:
        cap = _default_cap(rows)
    problems = []
    if not (_finite(cap) and cap > 0):
        problems.append(f"cap: {cap!r} is not a number of iterations above 0")
    if pass_s is not None and not (_finite(pass_s) and pass_s > 0):
        problems.append(f"pass_s: {pass_s!r} is not a number of seconds above 0")
    if not (isinstance(columns, int) and not isinstance(columns, bool) and columns >= 0):
        problems.append(f"columns: {columns!r} is not a whole number of at least 0")
    if door_s is not None and not (_finite(door_s) and door_s > 0):
        problems.append(f"door_s: {door_s!r} is not a number of seconds above 0")
    if read_back_s is not None and not (_finite(read_back_s) and read_back_s >= 0):
        problems.append(f"read_back_s: {read_back_s!r} is not a number of seconds of at least 0")
    if problems:
        raise RecycleStepError(*problems)
    if pass_s is not None:
        per_pass = max(per_pass, margin * float(pass_s))
    seconds = float(cap) * per_pass
    call_s = seconds if door_s is None else max(seconds, float(door_s))  # the close never lowers the door's own
    back = None if read_back_s is None else float(read_back_s)
    return {"seconds": seconds, "call_s": call_s, "close_s": (2 + 2 * columns) * call_s + (back or 0.0),
            "waits": 2 + columns, "runs": columns, "read_back_s": back, "per_pass_s": per_pass, "cap": float(cap),
            "pass_s": pass_s, "columns": columns, "rule": DEADLINE_RULE}


@contextmanager
def raised_release_deadline(door: Any, seconds: float) -> Iterator[dict[str, Any]]:
    """The door's release deadline raised to ``seconds`` for every release and wait inside the with-block, never
    lowered, and set back after, also after an error. B-S1's door reads ``door.release_deadline_s`` at each release and
    wait of its blocks (``spec_loop/writer.py``); a door without a finite one, or ``seconds`` that is not a finite
    number, leaves the deadline as it is (``applied`` false). Mode ``close`` raises it for its own release and waits; a
    caller raises it around any other release while a Recycle iterates (:func:`recycle_release_deadline`), and around
    a close with a measured pass: mode ``close`` then keeps the longer of the two. Yields ``door_s`` (the door's own),
    ``in_effect_s`` and ``applied``."""
    before = getattr(door, "release_deadline_s", None)
    if not _finite(before):
        yield {"door_s": None, "in_effect_s": None, "applied": False}
        return
    if not _finite(seconds):
        yield {"door_s": before, "in_effect_s": before, "applied": False}
        return
    door.release_deadline_s = max(float(before), float(seconds))
    try:
        yield {"door_s": before, "in_effect_s": door.release_deadline_s, "applied": True}
    finally:
        door.release_deadline_s = before


def _session_deadline_s(block: Any) -> float | None:
    """The seconds under which :func:`_under_session_deadline` runs a call made now: the door's release deadline as
    it stands (``door.release_deadline_s``, which mode ``close`` has raised by :func:`raised_release_deadline`), where
    the door has a session deadline (``door.session.deadline``) and that release deadline is a finite number above 0;
    else None, and the call runs unbounded (a stand-in). The record of a column's run names it (``run_deadline_s``,
    the review of 87.3, low 2)."""
    door = getattr(block, "door", None)
    if not callable(getattr(getattr(door, "session", None), "deadline", None)):
        return None
    seconds = getattr(door, "release_deadline_s", None)
    return float(seconds) if _finite(seconds) and seconds > 0 else None


def _under_session_deadline(block: Any, fn: Callable[[], Any]) -> Callable[[], Any]:
    """``fn`` run under the deadline in effect, through the session's own deadline (``door.session.deadline``: past
    it the session ends its own HYSYS, and the call ends in a fatal ``SessionTimeout``, or in a fatal ``SessionError``
    where the end of its HYSYS cannot be confirmed), at the seconds of :func:`_session_deadline_s` when the call
    starts. For a call that HYSYS may answer only once the Recycle's passes have run, a column's own run inside the
    close (amendment 87, 87.3): bounded as a release is, not by the wall alone. Where :func:`_session_deadline_s`
    gives None, ``fn`` runs as it is."""

    def bounded() -> Any:
        seconds = _session_deadline_s(block)
        if seconds is None:
            return fn()
        with block.door.session.deadline(seconds):
            return fn()

    return bounded


def _downstream_of_estimates(ops: Mapping[str, Mapping[str, Any]], places: Mapping[str, Mapping[str, str]]) -> set[str]:
    """Every stream that a Recycle's estimate stream reaches through the units, the estimate streams included: their
    values carry an estimate's, so the cold seed copies none of them."""
    takers: dict[str, list[str]] = {}
    for name, op in ops.items():
        for stream in op["feeds"]:
            takers.setdefault(stream, []).append(name)
    queue = [p["estimate"] for p in places.values()]
    seen = set(queue)
    while queue:
        for unit in takers.get(queue.pop(), ()):
            for product in ops[unit]["products"]:
                if product not in seen:
                    seen.add(product)
                    queue.append(product)
    return seen


def _cold_seed(io: _Calls, d0_record: Mapping[str, Any], uid: str, fraction: float) -> dict[str, Any]:
    places = recycles(d0_record)
    ops = _operations(d0_record)
    order = [str(c) for c in d0_record.get("component_order") or ()]
    reached = _downstream_of_estimates(ops, places)
    takers: dict[str, list[str]] = {}
    makers: dict[str, list[str]] = {}
    for name, op in ops.items():
        for stream in op["feeds"]:
            takers.setdefault(stream, []).append(name)
        for stream in op["products"]:
            makers.setdefault(stream, []).append(name)
    visited: list[str] = []
    upstream_visited: list[str] = []
    read: list[dict[str, Any]] = []
    out: dict[str, Any] = {"rule": COLD_SEED_RULE, "fraction": fraction, "fraction_row": SEED_FRACTION_ROW,
                           "visited": visited, "upstream_visited": upstream_visited, "read": read}
    try:  # the loop's own cycle (the other Recycles cut), then its cycles through other loops' Recycles
        own = set(loop_units(d0_record, uid))
        through = set(loop_units(d0_record, uid, closed=[u for u in places if u != uid]))
    except RecycleStepError as error:
        return {**out, "found": False, "path": [],
                "reason": f"the D0 record does not tell the loop's units ({'; '.join(error.problems)}): the Recycle "
                          "keeps HYSYS's own estimate"}
    seen: set[str] = set()
    seen_up: set[str] = set()
    states: dict[str, dict[str, Any]] = {}  # each stream read once, over every walk

    def upstream(starts: list[tuple[str, str]], units: set[str]) -> tuple[str, str, list[str], dict[str, Any]] | None:
        # from the loop unit's inlets in starts ((loop unit, inlet), each read unknown) up through the units outside the
        # loop, breadth first, each unit at most once, by name at one distance, to the fresh feed streams (those no
        # unit makes; a stream a unit makes is walked through, not read); came[unit]: the unit nearer the loop (None:
        # it makes the inlet), the loop unit and its inlet
        came: dict[str, tuple[str | None, str, str]] = {}
        level: list[str] = []
        for unit, inlet in starts:
            for maker in sorted(makers.get(inlet, ())):
                if maker not in units and maker not in came:
                    came[maker] = (None, unit, inlet)
                    level.append(maker)
        while level:
            level.sort()
            found = []
            for up in level:
                if up not in seen_up:
                    seen_up.add(up)
                    upstream_visited.append(up)
                for feed in sorted(ops[up]["feeds"]):
                    if feed in reached or feed in states or feed in makers:
                        continue
                    state = states[feed] = io.state(feed, order)
                    read.append(state)
                    if state["known"] and state["molar_flow_kgmole_h"] > 0.0:
                        found.append((up, state))
            if found:
                # the fewest units from the loop, then the largest molar flow, then the first stream by name
                up, source = min(found, key=lambda f: (-f[1]["molar_flow_kgmole_h"], f[1]["name"]))
                chain = [up]
                while (nearer := came[chain[-1]][0]) is not None:
                    chain.append(nearer)
                return came[up][1], came[up][2], chain[::-1], source
            following = []
            for up in level:
                for feed in sorted(ops[up]["feeds"]):
                    if feed in reached:
                        continue
                    for maker in sorted(makers.get(feed, ())):
                        if maker not in units and maker not in came:
                            came[maker] = (up, came[up][1], came[up][2])
                            following.append(maker)
            level = following
        return None

    def seed_from(source: dict[str, Any], unit: str, before: Mapping[str, str | None], own_loop: bool,
                  via: str | None = None, chain: Sequence[str] = ()) -> dict[str, Any]:
        path = [unit]
        while (last := before[path[-1]]) is not None:
            path.append(last)
        return {**out, "found": True, "found_by": FOUND_BY[0] if via is None else FOUND_BY[1], "path": path[::-1],
                "own_loop": own_loop, "source_stream": source["name"], "unit": unit, "via_inlet": via,
                "upstream_path": list(chain), "source_state": source,
                "values": {"T_C": source["T_C"], "P_kPa": source["P_kPa"],
                           "molar_flow_kgmole_h": fraction * source["molar_flow_kgmole_h"],
                           "composition": dict(source["composition"])}}

    for own_loop, units in ((True, own), (False, through)) if through != own else ((True, own),):
        # breadth first, each unit at most once (on a cycle the walk would otherwise come round to the units it has
        # seen); the units at one distance by name, and a unit's feeds and products by name, so that nothing depends on
        # the order in which the record lists them; before[unit]: the unit the walk came from (None: the estimate's)
        before: dict[str, str | None] = {u: None for u in takers.get(places[uid]["estimate"], ()) if u in units}
        level = sorted(before)
        while level:
            found, unknown = [], []
            for unit in level:
                if unit not in seen:
                    seen.add(unit)
                    visited.append(unit)
                for inlet in sorted(ops[unit]["feeds"]):
                    if inlet in reached or inlet in states:
                        continue
                    state = states[inlet] = io.state(inlet, order)
                    read.append(state)
                    if state["known"] and state["molar_flow_kgmole_h"] > 0.0:
                        found.append((unit, state))
                    elif not state["known"]:
                        unknown.append((unit, inlet))
            if found:
                # at the nearest distance, the largest molar flow; at equal flow, the first stream by name
                unit, source = min(found, key=lambda f: (-f[1]["molar_flow_kgmole_h"], f[1]["name"]))
                return seed_from(source, unit, before, own_loop)
            far = upstream(unknown, units) if unknown else None
            if far is not None:
                unit, via, chain, source = far
                return seed_from(source, unit, before, own_loop, via, chain)
            following = []
            for unit in level:
                for product in sorted(ops[unit]["products"]):
                    for taker in takers.get(product, ()):
                        if taker in units and taker not in before:
                            before[taker] = unit
                            following.append(taker)
            level = sorted(following)
    return {**out, "found": False, "path": [],
            "reason": "no unit of the loop has another inlet that HYSYS reads as known, with a flow, that no Recycle's "
                      "estimate reaches, and no fresh feed stream upstream of such an inlet that reads unknown does: "
                      "the Recycle keeps HYSYS's own estimate"}


def _cold_seed_ref(seed: Mapping[str, Any]) -> str:
    """The ``ref`` of the write-log lines of a cold seed: the rule's name, :data:`COLD_SEED_RULE`; where a walk
    upstream chose a fresh feed (``found_by`` ``fresh_feed_upstream``), the rule's name, that word and the fresh feed's
    name, ``recycle_step.cold_seed:fresh_feed_upstream:<stream>``, so that the write log names the stream whose
    temperature, pressure and composition the seed copies (amendment 85, 85.4, item 5). A seed copied from an inlet of
    a unit of the loop keeps the rule's name alone; the step's record names that inlet (``source_stream``)."""
    if seed.get("found_by") == FOUND_BY[1]:
        return f"{COLD_SEED_RULE}:{FOUND_BY[1]}:{seed['source_stream']}"
    return COLD_SEED_RULE


def cold_seed(block: Any, d0_record: Mapping[str, Any], recycle: str, *,
              defaults: Mapping[str, Mapping[str, str]] | None = None) -> dict[str, Any]:
    """The rule "seed without an estimate" (origin ``rule``, ``ref`` ``recycle_step.cold_seed``, and where a walk
    upstream chose a fresh feed ``recycle_step.cold_seed:fresh_feed_upstream:<stream>``), reads only. The walk
    goes downstream breadth first from the unit that the Recycle's estimate stream enters: every product of a unit, to
    every unit that takes it, each unit at most once, by distance from the estimate stream and by name among the units
    at one distance (a unit's feeds and products by name too), so that the result does not depend on the order in
    which the D0 record lists units, streams or Recycles. It walks only the units of the Recycle's loop
    (:func:`loop_units`): first its own cycle, the other Recycles cut; then, where no inlet qualifies there, its cycles
    through other loops' Recycles. A branch that leaves the loop and never returns to its inlet is not walked. It
    stops at the nearest distance at which a unit has another inlet that HYSYS reads as known, with a flow above zero,
    that no Recycle's estimate stream reaches; when several qualify there, the one with the largest molar flow, and at
    equal flow the first by name. Where none qualifies at a distance, each inlet there that no estimate reaches and
    that reads unknown (a stream that a unit outside the loop makes, which a held solver has not yet calculated) is
    followed upstream, breadth first through the units outside the loop (each at most once, by name at one distance),
    to the fresh feed streams that feed it: the streams that no unit of the D0 record makes (the streams between are
    walked through, not read). Where such a fresh feed reads as known with a flow above zero, the walk stops at that
    distance of the loop and takes the one fewest units upstream, then the one with the largest molar flow, then the
    first by name; else it goes on to the next distance of the loop. An inlet that reads known, with a flow above zero,
    at that distance comes before any fresh feed upstream. The seed is the source stream's temperature, pressure and
    composition, and the share ``RECYCLE-SEED-FRACTION`` of step_defaults.csv of its molar flow: an operational
    starting point, not a physical value (a fresh feed's temperature and pressure are those before the units outside
    the loop change them). ``found_by`` (:data:`FOUND_BY`): ``loop_unit_inlet`` where the source is an inlet of a unit
    of the loop, ``fresh_feed_upstream`` where it is a fresh feed upstream; ``via_inlet``: for the latter, the loop
    unit's inlet that read unknown, else None; ``upstream_path``: for the latter, the units outside the loop from the
    one that makes ``via_inlet`` to the one that takes the fresh feed, else empty. ``unit``: the loop unit whose inlet
    is copied or followed; ``path``: the units from the one that the estimate stream enters to that unit, as the walk
    first reached it; ``own_loop``: whether that unit lies on the loop's own cycle; ``visited``: every unit of the loop
    the walk came to, each once, in order; ``upstream_visited``: every unit outside the loop that a walk upstream came
    to, each once, in order; ``read``: each stream read, each once. ``found`` false: no such stream, ``path`` empty, and
    the Recycle keeps HYSYS's own estimate. Mode ``seed`` uses this rule for each tear whose estimate is
    the answer ``cold_seed``, before its first write; in round 0 of the long order that is under the caller's hold,
    after the other slot values are written, so that the inlets it reads hold those values. An inlet that reads known
    is taken as it reads: on a case solved before, a calculated stream can still hold an earlier solution."""
    if recycle not in recycles(d0_record):
        raise RecycleStepError(f"{recycle!r} is not a Recycle of the D0 record")
    fraction = _seed_fraction(load_defaults() if defaults is None else defaults)
    return _cold_seed(_Calls(block), d0_record, recycle, fraction)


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
         defaults: Mapping[str, Mapping[str, str]] | None = None, held_by_caller: bool = False,
         clock: Callable[[], float] = time.monotonic) -> dict[str, Any]:
    """Mode ``seed``. Reads every Recycle's state; for each tear whose estimate is the answer ``cold_seed``, derives the
    seed by :func:`cold_seed` (all of them before any write); writes each estimate, given (origin ``llm``, ``ref`` its
    parameter) or derived (origin ``rule``, ``ref`` the rule's name, and where a walk upstream chose a fresh feed the
    rule's name, ``fresh_feed_upstream`` and that feed's name: :func:`_cold_seed_ref`), under one hold and reads it
    back; reads and logs the estimate stream of a Recycle with no estimate, or with a cold seed that found no inlet
    (HYSYS's own values are kept). No release: when it wrote, the step returns with the solver held (``result.held``),
    and the caller's writes and release follow. ``held_by_caller``: the caller holds the solver already (round 0 of the
    long order writes the seeds under its own hold); the step then takes no hold of its own and leaves the release to
    the caller. After an error the step releases only a hold it took itself."""
    begun = clock()
    record = _record("seed", params)
    rows = load_defaults() if defaults is None else defaults
    problems = check_params("seed", params, d0_record, defaults=rows)
    if problems:
        record["error"] = {"class": "refused", "problems": problems, "fatal": False, "case_changed": False}
        record["seconds"] = round(clock() - begun, 6)
        return record
    io = _Calls(block)
    order = [str(c) for c in d0_record.get("component_order") or ()]
    estimates = params.get("estimates") or {}
    try:
        result: dict[str, Any] = {"recycles": {}, "held": False}
        places = recycles(d0_record)
        derived = {uid: _cold_seed(io, d0_record, uid, _seed_fraction(rows))
                   for uid in places if estimates.get(uid) == COLD_SEED}
        for uid, place in places.items():
            op = io.operation(place["hysys_name"])
            entry = {"estimate_stream": place["estimate"], **io.recycle_state(op, place["hysys_name"])}
            stream = io.stream(place["estimate"])
            given, source, rule_ref = estimates.get(uid), "llm", COLD_SEED_RULE
            if given == COLD_SEED:
                entry["cold_seed"] = derived[uid]
                given, source = (derived[uid]["values"] if derived[uid]["found"] else None), "rule"
                rule_ref = _cold_seed_ref(derived[uid])
            if given:
                if not (io.held or held_by_caller):
                    io.hold()
                written: dict[str, Any] = {}
                for key, member, unit, label, read in STREAM_WRITES:
                    if key in given:
                        ref = rule_ref if source == "rule" else f"params.estimates.{uid}.{key}"
                        written[key] = io.set_stream(stream, member, float(given[key]), unit, label, read, source=source,
                                                     ref=ref, name=place["estimate"])
                if "composition" in given:
                    x = [float(given["composition"].get(c, 0.0)) for c in order]
                    ref = rule_ref if source == "rule" else f"params.estimates.{uid}.composition"
                    written["composition"] = dict(zip(order, io.set_fractions(
                        stream, x, source=source, ref=ref, name=place["estimate"])))
                entry["written"] = written
                entry["source"] = source
            else:
                entry["kept"] = io.stream_reads(stream, place["estimate"])
            result["recycles"][uid] = entry
        result["held"] = io.held or held_by_caller
        result["held_by_caller"] = held_by_caller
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
    ``IsIgnored`` true at the start. Under one hold: the given sensitivities written and read back (the rest read and
    logged), the cap written and read back (the given one, origin ``repair``; else the row RECYCLE-CAP-DEFAULT, origin
    ``DEFAULT``; the cap read before is logged), ``IsIgnored`` false and read back; one release; the
    wait until the solver is idle; every column tested (one more run of a column that is not converged); then the
    Recycle's ``RecycleConvergence``, ``IterationNumberValue`` and ``MaximumIterationsValue`` read, and every other
    Recycle's state. ``ok`` says the step ran; ``result.state`` says how the Recycle closed. Every release and wait of
    the step (the wait after a column's run too, and the release of the undo after an error, when the Recycle may
    already iterate) runs under the deadline of :func:`recycle_release_deadline` for the cap to be written and the
    columns of the D0 record (the row RECYCLE-PASS-S for each pass), set on the door by
    :func:`raised_release_deadline`, never under less than the door's own: a caller that has measured a pass raises
    the door's deadline around the call, and the longer one holds. A column's own run stands under the same deadline,
    through the session's (:func:`_under_session_deadline`, amendment 87, 87.3): HYSYS may answer it only once the
    Recycle's passes have run, and past the deadline the session ends its own HYSYS (a fatal ``SessionTimeout``; a
    fatal ``SessionError`` where the end of its HYSYS cannot be confirmed). The record's ``release_deadline`` says
    which deadline was in effect, also after an error, and its ``close_s`` the close's whole wait with the door's
    own deadline and read-back; each tested column's ``run_deadline_s`` says the seconds its run stood under (None:
    no run, or a door without a session deadline)."""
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
    # the deadline for the cap to be written (check_params has checked the cap, or the row, and the pass rows), and
    # the close's whole wait with the door's own two deadlines where it gives them (the review of 87.3, low 1)
    door = getattr(block, "door", None)
    own, back = getattr(door, "release_deadline_s", None), getattr(door, "read_back_s", None)
    deadline = record["release_deadline"] = recycle_release_deadline(
        params.get("max_iterations"), columns=len(columns(d0_record)), defaults=rows,
        door_s=float(own) if _finite(own) and own > 0 else None,
        read_back_s=float(back) if _finite(back) and back >= 0 else None)
    with raised_release_deadline(door, deadline["seconds"]) as in_effect:
        deadline.update(in_effect)
        _close(record, io, op_name=name, uid=uid, places=places, d0_record=d0_record, params=params, rows=rows,
               block=block)
    record["seconds"] = round(clock() - begun, 6)
    return record


def _close(record: dict[str, Any], io: _Calls, *, op_name: str, uid: str, places: Mapping[str, Mapping[str, str]],
           d0_record: Mapping[str, Any], params: Mapping[str, Any], rows: Mapping[str, Mapping[str, str]],
           block: Any) -> None:
    """The calls of mode ``close``, inside the raised deadline; an error is recorded there, so that the undo's release
    runs under the same deadline."""
    name = op_name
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
        else:  # no cap given: the row, not the cap the case holds (HYSYS's own for a new Recycle)
            settings["max_iterations"] = io.put(op, "MaximumIterationsValue", float(_default_cap(rows)),
                                                label="recycle.MaximumIterationsValue.put", source="DEFAULT",
                                                ref=f"step_defaults.csv:{CAP_DEFAULT_ROW}", name=name)
        io.activated = True  # from here an error leaves the Recycle possibly active: the record says so
        io.put(op, "IsIgnored", False, label="recycle.IsIgnored.put", source="repair", ref=f"recycle:{uid}", name=name)
        # HYSYS may make as many passes of the loop's units as the cap inside this release: the raised deadline
        release = io.release()
        idle = block.wait_idle()
        tested: dict[str, Any] = {}
        for column in columns(d0_record):
            cop = io.operation(column)
            cf = io.call("column.ColumnFlowsheet.get", lambda c=cop: c.ColumnFlowsheet, name=column)
            converged = bool(io.call("column_flowsheet.CfsConverged.get", lambda f=cf: f.CfsConverged, name=column))
            runs = 0
            idle_after_run = None
            run_deadline_s = None  # the seconds the run stood under; None: no run, or a door without the deadline
            if not converged:  # the run may start the Recycle's passes again: it and its wait under the same deadline
                run_deadline_s = _session_deadline_s(block)  # the review of 87.3, low 2: the record says it
                run = _under_session_deadline(block, lambda f=cf: f.Run())  # amendment 87, 87.3
                io.call("column_flowsheet.Run.call.2", run, name=column)
                runs = 1
                idle_after_run = block.wait_idle()  # the solve the run starts downstream ends before the readings
                converged = bool(io.call("column_flowsheet.CfsConverged.get", lambda f=cf: f.CfsConverged,
                                         name=column))
            tested[column] = {"converged": converged, "runs": runs, "idle_after_run": idle_after_run,
                              "run_deadline_s": run_deadline_s}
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
        _fail(record, io, error)  # inside the raised deadline: the undo's release with the Recycle active too
