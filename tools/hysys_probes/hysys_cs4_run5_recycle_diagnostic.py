"""Run 5. One temperature return on a private copy of the Run 4 mismatch.

The registered host is the only native entry. Importing this module performs no
COM, child-process, hardware, historical probe or filesystem operations.
"""

from __future__ import annotations

import math
from dataclasses import dataclass
from enum import IntEnum


class Exit(IntEnum):
    COMPLETE = 0
    CLEANUP = 1
    CONFIGURATION = 2
    WATCHDOG = 3
    START_REFUSED = 4
    SOURCE_INTEGRITY = 5
    BASELINE = 7
    DEADLINE = 8
    PROCEDURE = 9
    INCOMPLETE = 10


class DiagnosticStop(Exception):
    def __init__(self, code, message):
        super().__init__(message)
        self.code = code


COMPONENTS = ("Toluene", "Hydrogen", "Methane", "Benzene")
BEDS = ("R-101 Bed 1", "R-101 Bed 2")
RECYCLES = ("RCY-1", "RCY-2")
ACTIVE = {"Benzene Purity", "Benzene Recovery", "Condenser Temperature"}
SENS = {"Flow", "Temp", "Pres", "Comp", "Enth", "VapFrac"}
COMPRESSOR = "C-101AB Recycle Gas Compressor"
SUCTION = "Separator Gas RCY"
DISCHARGE = "C-101A/B outlet to tee"
GAS_TEAR = ("Separator Gas", "Separator Gas RCY")
BOTTOMS_TEAR = ("Column Bottoms", "Column Bottoms RCY")
R4_UUID = "68ce2f31-b70c-4738-b021-ae7d3160a564"
R4_D1_ID = "20261130T153921Z-631c65"
R4_PROFILE = "m1-d1-2-cs4-partial-held-stoich"
PROFILE = "run5-cs4-r4-reopen-first-heater-return-v1"
CASE_SHA = "16ce6abce60eae4b94efde45edb7c4c8ed17efeb4b6852b845472224d5b9a8e1"
P16_NUMERIC = "7e2160c545fc4639c91d114e0982b6bf3a0890fda8aaf3a499f9a6cc6dc4027e"
P16_SOURCE = "332a3d9b5f3ab216f6f87397f6d174c75ed488af83c4708f80b1e1081b0bb972"
P16_JOURNAL = "5618dbf3f3aabee770090027a6037910d7cd7e8202b0bddcf56cd3b1c4f2bdf2"
SESSION_SHA = "f3dc74f3678f29efcc51a2ab7e246aa09798ba1049ba0eef754b935569d780a8"


def number(value):
    return type(value) in (int, float) and math.isfinite(value) and value != -32767


def required(ok, text, code=Exit.SOURCE_INTEGRITY):
    if not ok:
        raise DiagnosticStop(code, text)


def key_for(label):
    parts = label.split(":")
    if parts == ["conversion"]:
        return label
    if len(parts) == 2 and parts[0] == "bed_exit_T_C" and parts[1] in BEDS:
        return "bed/" + parts[1] + "/T_out_C"
    if len(parts) == 2 and parts[0] == "duty_kW":
        return "duty/" + parts[1]
    if parts[0] == "stream" and (
        (len(parts) == 3 and parts[2] in ("T_C", "P_kPa", "F_kgmole_h"))
        or (len(parts) == 4 and parts[2] == "flow" and parts[3] in COMPONENTS)
    ):
        return "/".join(parts)
    raise DiagnosticStop(Exit.SOURCE_INTEGRITY, f"Invalid Run 4 reading key {label!r}")


def flatten(snapshot):
    """The 208 eligible P16 keys. Retain unavailable readings for the comparison."""
    from collections.abc import Mapping

    def fields(value):
        return value if isinstance(value, Mapping) else {}

    out = {"conversion": fields(snapshot.get("reactor")).get("conversion")}
    for name, state in fields(snapshot.get("streams")).items():
        values = fields(state)
        for key in ("T_C", "P_kPa", "F_kgmole_h"):
            out[f"stream/{name}/{key}"] = values.get(key)
        for comp in COMPONENTS:
            out[f"stream/{name}/flow/{comp}"] = fields(
                values.get("flows_kgmole_h")
            ).get(comp)
    for name, value in fields(snapshot.get("duties_kW")).items():
        out["duty/" + name] = value
    beds = fields(fields(snapshot.get("reactor")).get("beds"))
    for name in BEDS:
        out["bed/" + name + "/T_out_C"] = fields(beds.get(name)).get("T_out_C")
    for key, sample in fields(snapshot.get("partial_readings")).items():
        out[key] = sample["observed"]
    return out


@dataclass(frozen=True)
class References:
    targets: dict
    hot: dict
    probe: dict
    r4_snapshot: dict


def references(probe, match, journal):
    """Bind the saved values, reopened anchor and matching first return separately."""
    required(
        probe["stamp"] == "20261129_203638" and probe["script_sha256"] == P16_SOURCE,
        "Wrong P16 run",
    )
    bands = probe["acceptance_tolerance"]["per_reading"]["tightened"]
    saved = flatten(probe["snapshot"])
    targets = {}
    for r in match["readings"]:
        key = key_for(r["reading"])
        b = bands[key]
        v = b["values"]
        required(
            key not in targets and b["n"] == len(v) == 9 and all(number(x) for x in v),
            f"Duplicate or incomplete P16 return vector {key}",
        )
        required(
            all(
                number(x)
                for x in (
                    r["oracle"],
                    r["d1"],
                    r["distance"],
                    r["tolerance"],
                    saved[key],
                )
            )
            and saved[key] == v[0] == b["oracle"] == r["oracle"]
            and r["tolerance"]
            == b["max_abs_from_oracle"]
            == max(abs(x - v[0]) for x in v)
            and r["distance"] == abs(r["d1"] - r["oracle"]),
            f"Invalid R4/P16 evidence {key}",
        )
        targets[key] = {
            "label": r["reading"],
            "saved": saved[key],
            "reopened": v[0],
            "first_return": v[1],
            "band": r["tolerance"],
            "r4": r["d1"],
        }
    required(
        len(targets) == 208
        and set(targets) == set(saved)
        and sum(r["band"] == 0 for r in targets.values()) == 55,
        "Historical roster or exact requirements differ",
    )
    events = [
        r
        for r in journal
        if r.get("step") == "8.warm"
        and r.get("block") in ("8.move.tightened.1.1", "8.move.tightened.1.2")
    ]
    required(
        len(events) == 2
        and [r["value"] for r in events] == [605.0, 600.0]
        and [r["at_oracle_inputs"] for r in events] == [False, True]
        and all(
            r["round"] == 1 and r["kind"] == "T" and r["setting"] == "sensitivity 1"
            for r in events
        ),
        "Wrong P16 moves",
    )
    required(
        all(
            number(value)
            for value in (
                events[0].get("conversion"),
                *(events[0].get("exits", {}).get(bed) for bed in BEDS),
            )
        ),
        "Missing P16 numerical evidence at 605 C",
    )
    for name in ("conversion", *BEDS):
        key = "conversion" if name == "conversion" else "bed/" + name + "/T_out_C"
        warm = (
            events[1]["conversion"]
            if name == "conversion"
            else events[1]["exits"][name]
        )
        required(warm == targets[key]["first_return"], f"Wrong P16 checkpoint {key}")
    return References(targets, events[0], probe["snapshot"], match["snapshot"])


def comparison(snapshot, refs, checkpoint):
    """Every prescribed row survives missing/sentinel readings. Use each official band unmodified."""
    flat = flatten(snapshot)
    out = []
    for key, reference in refs.targets.items():
        observed = flat.get(key)
        row = {
            "key": key,
            "label": reference["label"],
            "observed": observed if number(observed) else None,
            "raw": observed,
            "band": reference["band"],
        }
        if "partial_readings" in snapshot:
            row["attempted"] = key in snapshot["partial_readings"]
        unavailable = snapshot.get("unavailable_readings", {})
        if not number(observed) and key in unavailable:
            row["source"] = unavailable[key]["source"]
            row["raw"] = unavailable[key]["raw"]
        for dest in (
            "saved",
            "reopened" if checkpoint == "reopened" else "first_return",
            "r4",
        ):
            target = reference[dest]
            delta = observed - target if number(observed) else None
            row[dest] = {
                "target": target,
                "signed_delta": delta,
                "distance": abs(delta) if delta is not None else None,
                "within": abs(delta) <= reference["band"]
                if delta is not None
                else None,
            }
        out.append(row)
    return out


def counts(rows, target):
    states = [r[target]["within"] for r in rows]
    return {
        "within": sum(v is True for v in states),
        "outside": sum(v is False for v in states),
        "missing": sum(v is None for v in states),
    }


def changes(reopened, returned, refs):
    """Track whether each historical departure persisted, appeared or cleared, using its original band."""
    after = {r["key"]: r for r in returned}
    rows = []
    for old in reopened:
        key = old["key"]
        new = after[key]
        ref = refs.targets[key]
        before = old["saved"]
        final = new["saved"]
        rows.append(
            {
                "key": key,
                "band": ref["band"],
                "r4_outside": abs(ref["r4"] - ref["saved"]) > ref["band"],
                "reopened_within": before["within"],
                "returned_within": final["within"],
                "return_minus_reopening": new["observed"] - old["observed"]
                if new["observed"] is not None and old["observed"] is not None
                else None,
                "change_in_distance_to_saved": final["distance"] - before["distance"]
                if before["distance"] is not None and final["distance"] is not None
                else None,
            }
        )
    return rows


def numeric_state(snap):
    """Extremes and invalid data must survive JSON serialization as evidence."""
    if isinstance(snap, dict):
        return {str(k): numeric_state(v) for k, v in snap.items()}
    if isinstance(snap, (tuple, list)):
        return [numeric_state(v) for v in snap]
    if isinstance(snap, float) and not math.isfinite(snap):
        return {"invalid_number": str(snap)}
    return snap


def instrument(snapshot, compressor):
    streams = snapshot.get("streams", {})
    pairs = {}
    for inlet, outlet in (GAS_TEAR, BOTTOMS_TEAR):
        sides = [streams.get(name, {}) for name in (inlet, outlet)]
        residuals = {}
        for field in ("T_C", "P_kPa", "F_kgmole_h", *COMPONENTS):
            values = [
                s.get(field)
                if field not in COMPONENTS
                else s.get("flows_kgmole_h", {}).get(field)
                for s in sides
            ]
            residuals[field] = (
                values[0] - values[1] if all(number(x) for x in values) else None
            )
        pairs[inlet] = {
            "inlet": sides[0],
            "outlet": sides[1],
            "inlet_minus_outlet": residuals,
        }
    return {
        "recycle_stream_pairs": pairs,
        "recycles": snapshot.get("recycles"),
        "compressor": {
            "object": COMPRESSOR,
            "inlet": streams.get(SUCTION),
            "outlet": streams.get(DISCHARGE),
            "adiabatic_efficiency_pct": compressor,
            "duty_kW": snapshot.get("duties_kW", {}).get("Q-C-101AB"),
        },
    }


def baseline_problems(snapshot, refs, controls):
    """Check fixed inputs and case/solver identity. Output drift is the diagnostic."""
    problems = []

    def same(label, observed, expected):
        if type(expected) is float:
            ok = number(observed) and abs(observed - expected) <= 1e-9
        else:
            ok = type(observed) is type(expected) and observed == expected
        if not ok:
            problems.append(
                {"field": label, "expected": expected, "observed": observed}
            )

    same("components", snapshot.get("components"), list(COMPONENTS))
    same("package", snapshot.get("package"), "SRK")
    same("solver free", controls.get("can_solve"), True)
    same("solver idle", controls.get("is_solving"), False)
    same("complete converged case", snapshot.get("converged"), True)
    col = snapshot.get("column", {})
    same("T-101 trays", col.get("trays"), 25.0)
    same("T-101 feed", col.get("feed_stages"), ["12__Main Tower"])
    same("column top kPa", col.get("top_kPa"), 250.0)
    same("column bottom kPa", col.get("bottom_kPa"), 280.0)
    same("column active", sorted(col.get("active") or []), sorted(ACTIVE))
    spec_goals = {
        "Benzene Purity": 0.995,
        "Benzene Recovery": 0.99,
        "Condenser Temperature": 80.0,
    }
    for name, value in spec_goals.items():
        same(name + " goal", col.get("specs", {}).get(name, {}).get("goal"), value)
    for name in RECYCLES:
        row = snapshot.get("recycles", {}).get(name, {})
        same(name + " ignored", row.get("ignored"), False)
        same(name + " converged", row.get("convergence"), 1.0)
        same(name + " maximum iterations", row.get("max"), 100.0)
        sens = row.get("sensitivities", {})
        same(name + " sensitivity keys", sorted(sens), sorted(SENS))
        for field in sorted(SENS):
            same(name + " " + field, sens.get(field), 1.0)
    same("column converged", col.get("converged"), True)
    same("column products known", col.get("products_known"), True)
    same("unknown streams", snapshot.get("unknown_streams"), [])
    for name in BEDS:
        bed = snapshot.get("reactor", {}).get("beds", {}).get(name, {})
        source = refs.probe["reactor"]["beds"][name]
        for key in (
            "L_m",
            "V_m3",
            "D_m",
            "dP_kPa",
            "segments",
            "void_fraction",
            "tubes",
        ):
            same(name + " " + key, bed.get(key), float(source[key]))
        same(name + " set", bed.get("reaction_set"), "HDA Catalytic Set")
    stream = snapshot.get("streams", {}).get("Heated Feed", {})
    same("H-101 outlet at reopening", stream.get("T_C"), 600.0)
    same("C-101 adiabatic efficiency", controls.get("efficiency"), 75.0)
    for name in ("Liquid Feed", "Flash Gas"):
        same(
            "V-103 " + name + " pressure (kPa)",
            snapshot.get("streams", {}).get(name, {}).get("P_kPa"),
            280.0,
        )
    same(
        "C-101 delivery target (kPa)",
        snapshot.get("streams", {}).get(DISCHARGE, {}).get("P_kPa"),
        2550.0,
    )
    same("T-101 maximum iterations", col.get("cap"), float(refs.probe["column"]["cap"]))
    return problems


class ConnectionLost(DiagnosticStop):
    def __init__(self, message):
        super().__init__(Exit.PROCEDURE, message)


def available(value):
    """Use the same numerical unknown threshold as the frozen producer."""
    return number(value) and value > -32766


class Readings:
    """Record the native getter used by P16, before it discards unknowns or converts units."""

    STREAM_FIELDS = {
        "Temperature": ("T_C", "C"),
        "Pressure": ("P_kPa", "kPa"),
        "MolarFlow": ("F_kgmole_h", "kgmole/h"),
    }
    OUTLET = {BEDS[0]: "R-101 Bed 1 Outlet", BEDS[1]: "Reactor Effluent"}

    def __init__(self):
        self.samples = {}
        self.components = COMPONENTS
        self.toluene = {}
        self.control_errors = {}
        self.recycles = {}

    def scalar(self, key, source, raw, factor=1.0):
        self.samples[key] = {
            "source": source,
            "raw": raw,
            "observed": float(raw) * factor if available(raw) else None,
        }

    def record(self, path, role, raw):
        if len(path) < 4 or role == "auxiliary":
            return
        collection, name, member = path[-3:]
        if (
            role == "move"
            and collection == "Operations"
            and name in RECYCLES
            and member == "RecycleConvergence"
        ):
            self.recycles[name] = raw
            return
        if collection in ("EnergyStreams", "FeedStreams") and member == "HeatFlow":
            owner = "ColumnFlowsheet" if "ColumnFlowsheet" in path else "Flowsheet"
            source = f"{owner}.{collection}.Item({name!r}).HeatFlow.GetValue('kW')"
            self.scalar("duty/" + name, source, raw)
            return
        if collection != "MaterialStreams":
            return
        source = f"Flowsheet.MaterialStreams.Item({name!r}).{member}"
        if member == "ComponentMolarFlowValue":
            for i, component in enumerate(self.components):
                if isinstance(raw, (tuple, list)):
                    item = raw[i] if i < len(raw) else None
                else:
                    item = raw
                origin = f"{source}[{i}] (kgmole/s)"
                if role == "snapshot":
                    self.scalar(f"stream/{name}/flow/{component}", origin, item, 3600.0)
                elif role == "conversion" and component == "Toluene":
                    self.toluene[name] = (origin, item)
        elif member in self.STREAM_FIELDS:
            field, unit = self.STREAM_FIELDS[member]
            source += f".GetValue({unit!r})"
            if role == "snapshot":
                self.scalar(f"stream/{name}/{field}", source, raw)
            elif member == "Temperature" and self.OUTLET.get(role) == name:
                self.scalar(f"bed/{role}/T_out_C", source, raw)

    def conversion(self, value):
        inputs = list(self.toluene.values())
        missing = [(source, raw) for source, raw in inputs if not available(raw)]
        used = missing or inputs
        self.samples["conversion"] = {
            "source": [source for source, _ in used],
            "raw": [raw for _, raw in used],
            "observed": value if number(value) else None,
        }

    def unavailable(self):
        return {
            key: {"raw": row["raw"], "source": row["source"]}
            for key, row in self.samples.items()
            if row["observed"] is None
        }


class ReadView:
    """Pass each selected COM access through once and retain its value at that call."""

    BRANCHES = {
        "Solver",
        "Flowsheet",
        "Operations",
        "ColumnFlowsheet",
        "MaterialStreams",
        "EnergyStreams",
        "FeedStreams",
        "Temperature",
        "Pressure",
        "MolarFlow",
        "HeatFlow",
    }

    def __init__(self, native, readings, role="snapshot", path=()):
        self.native = native
        self.readings = readings
        self.role = role
        self.path = path

    def recording(self, role):
        return ReadView(self.native, self.readings, role, self.path)

    def flag(self, member):
        # P16 coerces these reads with bool(). An unknown sentinel must not become True.
        value = getattr(self.native, member)
        if type(value) is bool or (number(value) and value in (0, 1, -1)):
            return value
        source = ".".join(str(part) for part in (*self.path, member))
        self.readings.control_errors[member] = control_failure(
            source, value, "Invalid Boolean readback"
        )
        raise DiagnosticStop(Exit.INCOMPLETE, "Invalid Boolean readback for " + source)

    @property
    def CanSolve(self):
        return self.flag("CanSolve")

    @CanSolve.setter
    def CanSolve(self, value):
        self.native.CanSolve = value

    def __getattr__(self, member):
        if member in ("IsSolving", "CfsConverged"):
            return self.flag(member)
        path = self.path + (member,)
        try:
            native = getattr(self.native, member)
        except Exception as error:
            self.readings.record(path, self.role, {"error": str(error)})
            raise
        if member == "Item":

            def item(name):
                return ReadView(
                    native(name), self.readings, self.role, self.path + (name,)
                )

            return item
        if member == "GetValue":

            def get(unit):
                try:
                    raw = native(unit)
                except Exception as error:
                    self.readings.record(self.path, self.role, {"error": str(error)})
                    raise
                self.readings.record(self.path, self.role, raw)
                return raw

            return get
        if member in ("ComponentMolarFlowValue", "RecycleConvergence"):
            self.readings.record(path, self.role, native)
        if member in self.BRANCHES:
            return ReadView(native, self.readings, self.role, path)
        return native


CONTROL_SOURCES = {
    "can_solve": "Solver.CanSolve",
    "is_solving": "Solver.IsSolving",
    "efficiency": f"Flowsheet.Operations.Item({COMPRESSOR!r}).CompAdiabaticEffValue",
}


def live(probe):
    if hasattr(probe, "alive") and not probe.alive():
        raise ConnectionLost(
            "HYSYS connection was lost at " + str(probe.APP["gone_at"])
        )


def control_failure(source, raw, error, disconnected=False):
    return {
        "source": source,
        "raw": raw,
        "error": str(error),
        "disconnected": disconnected,
    }


class Plant:
    """Only the approved read helpers and the two explicit temperature moves."""

    def __init__(self, probe, log):
        self.probe = probe
        self.log = log

    def snapshot(self, case, label):
        p = self.probe
        ledger = Readings()
        state = {}
        controls = {}
        errors = {}
        observed = ReadView(case, ledger)
        try:
            before = p.safe(lambda: observed.Solver.IsSolving)
            idle = p.wait_idle(observed.Solver)
            self.log(
                "snapshot_settle",
                {"checkpoint": label, "is_solving_on_entry": before, "idle_s": idle},
            )
            live(p)
            required(
                number(idle) and idle >= 0,
                "Snapshot could not observe idle solver",
                Exit.INCOMPLETE,
            )
            comps = list(case.BasisManager.FluidPackages.Item(0).Components.Names)
            ledger.components = tuple(comps)
            state = p.snapshot(observed, comps, label)
        except Exception as error:
            if hasattr(p, "note_gone"):
                p.note_gone(error)
            lost = isinstance(error, ConnectionLost) or (
                hasattr(p, "alive") and not p.alive()
            )
            errors.update(ledger.control_errors)
            errors["snapshot"] = control_failure(
                "P16.snapshot / solver settle", None, error, lost
            )
            state = {"label": label, "partial_readings": ledger.samples}
        unavailable = ledger.unavailable()
        if unavailable:
            state["unavailable_readings"] = unavailable
        # This flush precedes the three ancillary COM getters, which can fail or block.
        self.log("snapshot_acquired", {"checkpoint": label, "snapshot": state})
        readers = {
            "can_solve": lambda: case.Solver.CanSolve,
            "is_solving": lambda: case.Solver.IsSolving,
            "efficiency": lambda: (
                case.Flowsheet.Operations.Item(COMPRESSOR).CompAdiabaticEffValue
            ),
        }
        if "snapshot" not in errors:
            for key, read in readers.items():
                source = CONTROL_SOURCES[key]
                try:
                    live(p)
                    raw = read()
                except Exception as error:
                    if hasattr(p, "note_gone"):
                        p.note_gone(error)
                    lost = isinstance(error, ConnectionLost) or (
                        hasattr(p, "alive") and not p.alive()
                    )
                    errors[key] = control_failure(source, None, error, lost)
                    controls[key] = None
                    if lost:
                        break
                    continue
                ok = available(raw) if key == "efficiency" else type(raw) is bool
                controls[key] = raw if ok else None
                if not ok:
                    error = (
                        raw.get("error", "Invalid control readback")
                        if isinstance(raw, dict)
                        else "Invalid control readback"
                    )
                    errors[key] = control_failure(
                        source, None if isinstance(raw, dict) else raw, error
                    )
        if errors:
            controls["read_errors"] = errors
            controls["unattempted"] = [key for key in readers if key not in controls]
        return state, controls

    def move(self, case, target):
        p = self.probe
        ledger = Readings()
        row = {"target_C": target, "checkpoint_reached": False}
        observed = ReadView(case, ledger, "move")
        try:
            fs = case.Flowsheet
            heated = fs.MaterialStreams.Item("Heated Feed").Temperature
            row["held"] = p.hold(observed)
            self.log("hold", {"target_C": target, "read_back": row["held"]})
            required(
                row["held"] is False, "Solver hold was not confirmed", Exit.PROCEDURE
            )
            heated.SetValue(target, "C")
            row["held_read_C"] = p.safe(lambda: heated.GetValue("C"))
            self.log(
                "heater_held_readback",
                {
                    "target_C": target,
                    "held": row["held"],
                    "held_read_C": row["held_read_C"],
                },
            )
            required(
                number(row["held_read_C"]) and abs(row["held_read_C"] - target) <= 1e-9,
                "Heater temperature write did not read back",
                Exit.PROCEDURE,
            )
            release = p.release_held(observed, f"H-101 outlet {target} C")
            row["release"] = release
            self.log("release", release)
            live(p)
            required(
                not ledger.control_errors, "Invalid release control", Exit.INCOMPLETE
            )
            required(
                release.get("can_solve") is True
                and number(release.get("idle_s"))
                and release["idle_s"] >= 0,
                "Release or quiescence was not observed",
                Exit.PROCEDURE,
            )
            follow = p.column_follow_up(observed, f"move T {target}")
            row["column"] = follow
            live(p)
            if follow is not None:
                required(
                    number(follow.get("idle")) and follow["idle"] >= 0,
                    "Conditional column run did not reach quiescence",
                    Exit.INCOMPLETE,
                )
            back = p.safe(lambda: heated.GetValue("C"))
            row["read_after_release_C"] = back
            row["checkpoint_reached"] = number(back) and abs(back - target) <= 1e-9
            row["recycles"] = p.recycle_flags(observed.Flowsheet)
            row["conversion"] = p.safe(lambda: p.conversion(observed, list(COMPONENTS)))
            row["exits"] = {}
            for name in BEDS:
                row["exits"][name] = p.safe(lambda: p.exit_temperature(observed, name))
            row["products_known"] = p.safe(lambda: p.products_known(fs))
            row["column_converged"] = p.safe(
                lambda: bool(
                    observed.Flowsheet.Operations.Item(
                        p.COLUMN
                    ).ColumnFlowsheet.CfsConverged
                )
            )
        except Exception as error:
            if hasattr(p, "note_gone"):
                p.note_gone(error)
            row["error"] = {"type": type(error).__name__, "message": str(error)}
            if ledger.control_errors:
                row["control_errors"] = ledger.control_errors
            if ledger.recycles and "recycles" not in row:
                row["recycles"] = ledger.recycles
            if ledger.unavailable():
                row["unavailable_readings"] = ledger.unavailable()
            self.log("move_interrupted", row)
            stop = (
                error
                if isinstance(error, DiagnosticStop)
                else DiagnosticStop(Exit.PROCEDURE, str(error))
            )
            stop.observed_move = row
            raise stop
        if ledger.unavailable():
            row["unavailable_readings"] = ledger.unavailable()
        self.log("move_observed", row)
        return row


def move_complete(row, target):
    statuses = row.get("recycles", {})
    release = row.get("release", {})
    follow = row.get("column")
    return (
        row.get("checkpoint_reached", True) is True
        and row.get("held", False) is False
        and "error" not in row
        and all(
            number(row.get(k)) and abs(row[k] - target) <= 1e-9
            for k in ("target_C", "held_read_C", "read_after_release_C")
        )
        and release.get("can_solve") is True
        and number(release.get("idle_s"))
        and release["idle_s"] >= 0
        and (
            follow is None
            or (
                follow.get("run") == "ok"
                and follow.get("converged") is True
                and number(follow.get("idle"))
                and follow["idle"] >= 0
            )
        )
        and row.get("column_converged") is True
        and row.get("products_known") is True
        and set(statuses) == set(RECYCLES)
        and all(number(v) and v == 1 for v in statuses.values())
        and number(row.get("conversion"))
        and all(number(row.get("exits", {}).get(name)) for name in BEDS)
    )


def read_hot(row, ref):
    pairs = {"conversion": (row.get("conversion"), ref["conversion"])}
    pairs.update(
        {bed: (row.get("exits", {}).get(bed), ref["exits"][bed]) for bed in BEDS}
    )
    out = {}
    for name, (observed, historical) in pairs.items():
        out[name] = {
            "observed": observed if number(observed) else None,
            "P16": historical,
            "signed_delta": observed - historical if number(observed) else None,
        }
        key = "conversion" if name == "conversion" else f"bed/{name}/T_out_C"
        unavailable = row.get("unavailable_readings", {})
        if key in unavailable:
            out[name].update(unavailable[key])
        elif observed is not None and not number(observed):
            out[name]["raw"] = observed
    return out


def measure(session, case, plant, refs, evidence, log, stage):
    """Save each reached checkpoint before making a decision about the next one."""

    def capture(checkpoint):
        snapshot, controls = plant.snapshot(case, checkpoint)
        readings = comparison(snapshot, refs, checkpoint)
        evidence[checkpoint] = {
            "readings": readings,
            "counts": {
                key: counts(readings, key)
                for key in (
                    "saved",
                    "reopened" if checkpoint == "reopened" else "first_return",
                    "r4",
                )
            },
            "snapshot": snapshot,
            "controls": controls,
            **instrument(snapshot, controls.get("efficiency")),
        }
        log(checkpoint, evidence[checkpoint])
        if checkpoint == "return":
            evidence["changes_from_reopening"] = changes(
                evidence["reopened"]["readings"], readings, refs
            )
        errors = controls.get("read_errors", {})
        if errors:
            lost = any(error.get("disconnected") is True for error in errors.values())
            raise DiagnosticStop(
                Exit.PROCEDURE if lost else Exit.INCOMPLETE,
                "Checkpoint control or snapshot unavailable: " + ", ".join(errors),
            )
        problems = baseline_problems(snapshot, refs, controls)
        evidence[
            "baseline_problems"
            if checkpoint == "reopened"
            else "returned_setting_problems"
        ] = problems
        required(
            all(r["observed"] is not None for r in readings),
            f"Incomplete {checkpoint} snapshot",
            Exit.INCOMPLETE,
        )
        return problems

    with stage("reopened", session):
        problems = capture("reopened")
        required(
            not problems, "Reopened fixed settings or convergence differ", Exit.BASELINE
        )

    for name, target in (("hot", 605.0), ("return", 600.0)):
        with stage(name, session):
            evidence.setdefault("attempted_moves_C", []).append(target)
            interrupted = None
            try:
                row = plant.move(case, target)
            except DiagnosticStop as error:
                if not hasattr(error, "observed_move"):
                    raise
                row = error.observed_move
                interrupted = error
            evidence[name + "_move"] = row
            if name == "hot":
                evidence["hot_vs_P16"] = read_hot(row, refs.hot)
            log(
                name + "_checkpoint",
                {
                    **row,
                    "comparison": evidence.get("hot_vs_P16") if name == "hot" else None,
                },
            )
            if interrupted is not None:
                raise interrupted
            complete = move_complete(row, target)
            problems = []
            if name == "return" and row.get("checkpoint_reached", complete):
                problems = capture(name)
            required(
                complete,
                f"{target} °C checkpoint did not converge or was incomplete",
                Exit.INCOMPLETE,
            )
            required(
                not problems,
                "Final fixed settings or convergence differ",
                Exit.BASELINE,
            )
    return Exit.COMPLETE


def new_reference_module(path, log):
    """Compile only the signed P16 read functions and their literal case constants."""
    import ast
    import hashlib
    import time
    import types
    from functools import wraps

    body = path.read_bytes()
    required(
        hashlib.sha256(body).hexdigest() == P16_SOURCE,
        "P16 read implementation changed",
    )
    functions = {
        "err",
        "note_gone",
        "alive",
        "fl",
        "plain",
        "names",
        "stream_state",
        "known_state",
        "wait_idle",
        "hold",
        "resolve",
        "gone_text",
        "release_held",
        "toluene",
        "conversion",
        "recycle_state",
        "recycle_flags",
        "unknown_streams",
        "products_known",
        "column_run",
        "column_follow_up",
        "column_duty",
        "all_converged",
        "bed_reading",
        "mixer_reading",
        "exit_temperature",
        "reflux",
        "snapshot",
    }
    constants = {
        "RPC_GONE",
        "REACTOR",
        "BED1",
        "MIXER",
        "BED2",
        "BED1_OUT",
        "BED2_IN",
        "HEATED",
        "QUENCH",
        "EFFLUENT",
        "COLUMN",
        "COLUMN_PRODUCTS",
        "RCYS",
        "SENS_MEMBERS",
    }
    probe = types.ModuleType("_run5_p16_read_helpers")
    probe.__file__ = str(path)
    # These are P16's declared defaults. Keep its setup, path changes and ambient PROBE_* overrides out.
    probe.WATCHDOG_SECONDS = 1800
    probe.VISIBLE = False
    probe.DEADLINE_S = 330.0
    probe.MONITOR_S = 5.0
    probe.time = time
    probe.APP = {"gone_at": None, "monitor": None, "wait_idle_error": None}
    probe.PATHS = {}
    selected = []
    for node in ast.parse(body, filename=str(path)).body:
        if isinstance(node, ast.FunctionDef) and node.name in functions:
            selected.append(node)
        elif isinstance(node, ast.Assign):
            names = {
                n.id
                for target in node.targets
                for n in ast.walk(target)
                if isinstance(n, ast.Name)
            }
            if names and names <= constants:
                ast.literal_eval(node.value)
                selected.append(node)
    exec(
        compile(ast.Module(body=selected, type_ignores=[]), str(path), "exec"),
        probe.__dict__,
    )
    required(
        functions | constants <= probe.__dict__.keys(),
        "P16 read implementation incomplete",
    )

    def record(event, /, **values):
        log("p16." + event, values)

    def safe_read(read):
        live(probe)
        try:
            return read()
        except DiagnosticStop:
            raise
        except Exception as error:
            probe.note_gone(error)
            if not probe.alive():
                raise ConnectionLost(
                    "HYSYS connection was lost: " + probe.err(error)
                ) from error
            return {"error": probe.err(error)}

    probe.rec = record
    probe.safe = safe_read
    probe.num = lambda value: float(value) if available(value) else None

    def scoped(function, role):
        @wraps(function)
        def read(native, *args):
            if not isinstance(native, ReadView):
                return function(native, *args)
            actual_role = args[-1] if role == "bed" else role
            try:
                result = function(native.recording(actual_role), *args)
            except Exception:
                if role == "conversion":
                    native.readings.conversion(None)
                raise
            if role == "conversion":
                native.readings.conversion(result)
            return result

        return read

    for name, role in (
        ("conversion", "conversion"),
        ("bed_reading", "bed"),
        ("exit_temperature", "bed"),
        ("mixer_reading", "auxiliary"),
        ("products_known", "auxiliary"),
        ("unknown_streams", "auxiliary"),
    ):
        setattr(probe, name, scoped(getattr(probe, name), role))
    return probe


if __name__ == "__main__":
    import hashlib
    import sys
    import types
    from pathlib import Path

    host_path = Path(__file__).resolve().with_name("hysys_owner_diagnostic_host.py")
    raw = host_path.read_bytes()
    args = sys.argv[1:]
    if args != ["--audit"]:
        if not (
            len(args) >= 3
            and args[0] in ("--host-launch", "--registered-child")
            and hashlib.sha256(Path(__file__).read_bytes()).hexdigest() == args[1]
            and hashlib.sha256(raw).hexdigest() == args[2]
        ):
            raise SystemExit(Exit.CONFIGURATION)
    module = types.ModuleType("_run5_registered_owner")
    module.__file__ = str(host_path)
    module._signed_science = sys.modules[__name__]
    exec(compile(raw, str(host_path), "exec"), module.__dict__)
    raise SystemExit(module.main(args))
