"""Run 2a's two linked point attempts on a caller-owned, authenticated case.

The caller owns the held, release/quiescence and stage-1/settled deadlines. This
module creates no case, application, worker or COM apartment. Each point retains
only the controlling case identity across release. Object lookups start anew.
"""

from __future__ import annotations

import hashlib
import json
import math
from dataclasses import dataclass
from fractions import Fraction

from sketch2sim.optim import cs4_study_controls as controls
from sketch2sim.optim.gate import PURITY_PIN_TOL

# Haochen's four local physical-response decisions of 1 December. The original
# 208-target comparisons and the S15 stage-1 pin are checked separately.
QUENCH_ULPS = 2
PHYSICAL_PRESSURE_ULPS = 2
PRODUCT_TEMPERATURE_TOL_C = 0.0002
RECOVERY_TOL = 0.000002


class LinkedControlError(ValueError):
    """Stop this qualification and retain the evidence available at the failure."""

    def __init__(self, message, evidence=None):
        super().__init__(message)
        self.evidence = evidence if evidence is not None else {}


def require(ok, message):
    if not ok:
        raise LinkedControlError(message)


def number(value):
    # Use the frozen producer's unknown bound, including the second sentinel.
    return type(value) in (int, float) and math.isfinite(value) and value > -32766


def exact(left, right):
    """Compare JSON structures without letting True/False stand in for numbers."""
    if isinstance(right, bool):
        return left is right
    if isinstance(right, (int, float)):
        return type(left) in (int, float) and math.isfinite(left) and left == right
    if isinstance(right, (tuple, list)):
        return (
            isinstance(left, (tuple, list))
            and len(left) == len(right)
            and all(exact(a, b) for a, b in zip(left, right))
        )
    if isinstance(right, dict):
        return (
            isinstance(left, dict)
            and left.keys() == right.keys()
            and all(exact(left[k], v) for k, v in right.items())
        )
    return type(left) is type(right) and left == right


def flag(raw):
    if type(raw) is bool or (type(raw) is int and raw in (0, 1)):
        return bool(raw)
    raise LinkedControlError(f"Unrecognized COM Boolean {raw!r}")


def names(collection):
    values = collection.Names
    require(
        isinstance(values, (list, tuple)) and all(type(v) is str for v in values),
        f"Invalid native names collection {values!r}",
    )
    return list(values)


def scalar(rv, unit):
    require(flag(rv.IsKnown), f"Unknown RealVariable requested in {unit}")
    value = rv.GetValue(unit)
    require(number(value), f"Invalid or sentinel RealVariable in {unit}: {value!r}")
    return value


def identity(dispatch):
    # Win32 Run 6 used this same controlling-IUnknown comparison for its opens.
    # Constructing/importing this module never loads or starts a COM factory.
    import pythoncom

    dispatch_type = pythoncom.TypeIIDs[pythoncom.IID_IDispatch]
    ptr = (
        dispatch
        if isinstance(dispatch, dispatch_type)
        else object.__getattribute__(dispatch, "_oleobj_")
    )
    require(isinstance(ptr, dispatch_type), "Missing native IDispatch")
    obj = ptr.QueryInterface(pythoncom.IID_IUnknown)
    require(
        isinstance(obj, pythoncom.TypeIIDs[pythoncom.IID_IUnknown]),
        "Missing controlling IUnknown",
    )
    return obj


def identity_ordinal(retained, obj):
    """Label COM identity classes local to this one synchronous census."""
    pointer = identity(obj)
    for index, witness in enumerate(retained):
        if witness == pointer:
            return index
    retained.append(pointer)
    return len(retained) - 1


def point(catalogue, phase, opening_id, attempt_id):
    require(phase in ("move", "restore"), "Unregistered linked phase")
    require(
        all(type(s) is str and s.strip() for s in (opening_id, attempt_id)),
        "Missing opening or attempt ID",
    )
    require(opening_id != attempt_id, "Opening and attempt identities coincide")
    values = {v.id: v.initial for v in catalogue.variables}
    require(
        values.get("T101_P") == 250 and values.get("quench") == controls.QUENCH_BASE,
        "Wrong catalogue base P or q",
    )
    require(
        len(catalogue.structural_tier) == 1
        and catalogue.structural_tier[0].initial == 25,
        "Wrong base tray count",
    )
    if phase == "move":
        values.update(T101_P=255.0, quench=controls.QUENCH_BASE + 0.001)
    return controls.StudyAttempt(catalogue, values, 25)


def stamp(attempt, phase, opening_id, attempt_id):
    return dict(
        phase=phase,
        opening_id=opening_id,
        attempt_id=attempt_id,
        x=dict(attempt.x),
        coordinate_units={v.id: v.unit for v in attempt.catalogue.variables},
        stages=attempt.stages,
    )


def key(handle):
    return f"{handle.subject}.{handle.member} [{handle.unit}]"


def read_source(handle):
    if handle in (controls.ACTIVE, controls.FEED_STAGES, controls.ATTACHED):
        return f"{handle.subject}.{handle.member}.Names"
    if handle in (controls.COND_T, controls.COND_P, controls.BOTTOM_DRAW):
        return (
            f"Flowsheet.Operations.Item({controls.COLUMN!r}).ColumnFlowsheet"
            f".MaterialStreams.Item({handle.subject!r}).{handle.member}.GetValue({handle.unit!r})"
        )
    if handle in (controls.INLET, *controls.OUTLETS, controls.FEED_P, *controls.FLOWS):
        return f"Flowsheet.MaterialStreams.Item({handle.subject!r}).{handle.member}.GetValue({handle.unit!r})"
    if handle.unit in ("kPa", "kgmole/h", "C"):
        return f"{handle.subject}.{handle.member}.GetValue({handle.unit!r})"
    return f"{handle.subject}.{handle.member}"


class Native:
    """Acquire handles solely from the supplied case, without early-bound caches."""

    def __init__(self, case):
        self.case = case

    def stream(self, name):
        return self.case.Flowsheet.MaterialStreams.Item(name)

    def op(self, name):
        return self.case.Flowsheet.Operations.Item(name)

    def column(self):
        return self.op(controls.COLUMN).ColumnFlowsheet

    def section(self):
        return self.column().Operations.Item("Main Tower")

    def spec(self, name):
        return self.column().Specifications.Item(name)

    def resolve(self, h):
        if h.object == "stream":
            return self.stream(h.name)
        if h.object == "operation":
            return self.op(h.name)
        if h.object == "column_spec":
            return self.spec(h.spec)
        if h.object == "tray_section":
            return self.section()
        raise LinkedControlError(f"Unregistered primary handle {h.object!r}")

    def read(self, h):
        c = controls
        if h in (c.HOLD, c.SOLVING):
            return flag(getattr(self.case.Solver, h.member))
        if h in (c.COLUMN_SOLVING, c.CONVERGED):
            return flag(getattr(self.column(), h.member))
        if h == c.PRODUCTS:
            return names(self.op(c.TEE).AttachedProducts)
        if h == c.SPLITS:
            return list(self.op(c.TEE).SplitsValue)
        if h == c.ACTIVE:
            return names(self.column().ActiveSpecifications)
        if h == c.COUNT:
            return self.section().NumberOfTrays
        if h == c.FEED_STAGES:
            return names(self.section().FeedStages)
        if h == c.ATTACHED:
            return names(self.op(c.COLUMN).AttachedFeeds)
        if h == c.HEATER_PRODUCT:
            return self.op(h.subject).ProductStream.Name
        if h in (c.SEPARATOR_FEEDS, c.SEPARATOR_PRODUCTS):
            return names(getattr(self.op(h.subject), h.member.split(".")[0]))
        if h in (c.TOP, c.BOTTOM):
            return scalar(getattr(self.section(), h.member), h.unit)
        if h == c.DROP:
            return scalar(self.op(h.subject).VesselPressureDrop, h.unit)
        if h in (c.COND_P, c.COND_T, c.BOTTOM_DRAW):
            draw = self.column().MaterialStreams.Item(h.subject)
            return scalar(getattr(draw, h.member), h.unit)
        if h.subject.startswith(c.COLUMN + "/") and h.subject != c.SECTION:
            spec = self.spec(h.subject.split("/")[-1])
            if h.member == "Goal":
                return scalar(spec.Goal, h.unit)
            if h.member == "GoalValue":
                return spec.GoalValue
            if h.member == "IncludedComponents.Names":
                return names(spec.IncludedComponents)
            if h.member in ("SpecifiedStage.Name", "SpecifiedDraw.Name"):
                return getattr(spec, h.member.split(".")[0]).Name
        if h in (
            c.INLET,
            *c.OUTLETS,
            c.FEED_P,
            *c.FLOWS,
        ):
            return scalar(getattr(self.stream(h.subject), h.member), h.unit)
        raise LinkedControlError(f"Unregistered linked observation {key(h)}")

    def binding(self, attempt):
        beds = {}
        for var in attempt.catalogue.variables:
            if var.id in ("R101_V1", "R101_V2"):
                obj = self.resolve(var.hysys_handle)
                beds[var.id] = {
                    "diameter_m": obj.TubeDiameterValue,
                    "tubes": obj.NumberOfTubes,
                }
        return {
            "bed_geometry": beds,
            "toluene_kgmole_h": scalar(self.stream("Toluene").MolarFlow, "kgmole/h"),
            "purge_products": names(
                self.op("Tee from V-102 (overhead)").AttachedProducts
            ),
        }

    def primary(self, var, value=None):
        """The concrete native handle. Values have already been converted as E1 does."""
        h = var.hysys_handle
        obj = self.resolve(h)
        unit = "kgmole/h" if var.id == "H2_to_tol_fresh" else var.unit
        if h.setter == "SetValue":
            target = getattr(obj, h.member)
            if value is None:
                return scalar(target, unit)
            target.SetValue(value, unit)
        elif value is None:
            result = getattr(obj, h.member)
            return list(result) if h.member == "SplitsValue" else result
        else:
            if h.member == "SplitsValue":
                require(
                    len(getattr(obj, h.member)) == 2,
                    "Native tee does not have two outlets",
                )
                value = tuple(value)
            setattr(obj, h.member, value)

    def derived(self, h, value):
        if h == controls.BOTTOM:
            target = self.section().BottomStagePressure
        elif h == controls.COND_GOAL:
            target = self.spec(controls.SPECS[2]).Goal
        elif h == controls.DROP:
            target = self.op(h.subject).VesselPressureDrop
        else:
            raise LinkedControlError(f"Unknown derived target {key(h)}")
        target.SetValue(value, h.unit)

    def stage_census(self, result):
        cf = self.column()
        stages = cf.ColumnStages
        result["names"] = names(stages)
        result["raw_pressure"] = list(cf.PressuresValue)
        expected = [
            "Condenser",
            *(f"{i}__Main Tower" for i in range(1, 26)),
            "Reboiler",
        ]
        require(
            result["names"] == expected and len(result["raw_pressure"]) == 27,
            "Wrong stage census/array extent",
        )
        observed = result["stages"] = []
        # The ordinal is the position in Names and the raw pressure array.
        # The native collection is addressed only by its own returned name.
        witnesses = []
        for index, stage_name in enumerate(result["names"]):
            row = {"index": index}
            observed.append(row)
            by_name = stages.Item(stage_name)
            row["named_name"] = by_name.Name
            stage = by_name.SeparationStage
            row["named_identity"] = identity_ordinal(witnesses, stage)
            pressure = stage.Pressure
            row["kPa"] = scalar(pressure, "kPa")
            row["Pa"] = scalar(pressure, "Pa")

    def quality(self):
        components = names(self.case.BasisManager.FluidPackages.Item(0).Components)
        fractions = list(self.stream("Benzene").ComponentMolarFractionValue)
        return {
            "components": components,
            "mole_fractions": fractions,
            "recovery_current": self.spec("Benzene Recovery").CurrentValue,
        }


QUALITY_SOURCES = {
    "components": "BasisManager.FluidPackages.Item(0).Components.Names",
    "mole_fractions": "S15 Benzene.ComponentMolarFractionValue [mol/mol]",
    "recovery_current": "T-101 Benzene Column/Benzene Recovery.CurrentValue [-]",
}


def settled_boundary(native):
    """Reacquire the four solver flags and four live attachment checks."""
    return {
        key(h): native.read(h)
        for h in (
            controls.HOLD,
            controls.SOLVING,
            controls.COLUMN_SOLVING,
            controls.CONVERGED,
            controls.COUNT,
            controls.FEED_STAGES,
            controls.ATTACHED,
            controls.HEATER_PRODUCT,
        )
    }


def check_boundary(observed):
    c = controls
    expected = {
        key(c.HOLD): True,
        key(c.SOLVING): False,
        key(c.COLUMN_SOLVING): False,
        key(c.CONVERGED): True,
        key(c.COUNT): 25,
        key(c.FEED_STAGES): ["12__Main Tower"],
        key(c.ATTACHED): [c.FEED],
        key(c.HEATER_PRODUCT): c.FEED,
    }
    require(
        exact(observed, expected),
        "Column solver state or physical feed attachment changed",
    )


def check_binding(binding):
    expected = {
        "toluene_kgmole_h": 108.7,
        "purge_products": ["Separator Gas", "S16"],
        "bed_geometry": {
            k: {"diameter_m": 2.3, "tubes": 1} for k in ("R101_V1", "R101_V2")
        },
    }
    require(
        exact(binding, expected),
        "Reference S1, purge attachments or fixed bed geometry differs",
    )


def primary_value(var, value, binding):
    if var.id == "H2_to_tol_fresh":
        return value * binding["toluene_kgmole_h"]
    if var.id in ("R101_V1", "R101_V2"):
        bed = binding["bed_geometry"][var.id]
        return value / (math.pi / 4 * bed["diameter_m"] ** 2 * bed["tubes"])
    if var.hysys_handle.member == "SplitsValue":
        return [1.0 - value, value]
    return value


def derived_targets(command):
    return {
        controls.BOTTOM: command.bottom_kpa,
        controls.COND_GOAL: command.condenser_c,
        controls.DROP: command.separator_drop_kpa,
    }


class _Port:
    """Capture each live member or consume exactly those observations during replay."""

    def __init__(self, attempt, phase, reads, binding, native=None):
        self.attempt = attempt
        self.phase = phase
        self.reads = reads
        self.binding = binding
        self.native = native
        self.seen = set()
        self.writes = []

    def read(self, attempt, phase, h):
        require(
            attempt is self.attempt and phase == self.phase, "Stale native port access"
        )
        k, source = key(h), read_source(h)
        if self.native is not None:
            self.reads[k] = {"source": source}
            self.reads[k]["value"] = self.native.read(h)
        row = self.reads[k]
        require(
            set(row) == {"source", "value"} and row["source"] == source,
            f"Wrong source for {k}",
        )
        self.seen.add(k)
        return controls.Reading(attempt, phase, h, row["value"], source)

    def write_primary(self, attempt, var, value):
        require(attempt is self.attempt and self.phase == "held", "Stale primary write")
        issued = primary_value(var, value, self.binding)
        h = var.hysys_handle
        name = h.name if h.spec is None else f"{h.name}/{h.spec}"
        unit = {"H2_to_tol_fresh": "kgmole/h", "R101_V1": "m", "R101_V2": "m"}.get(
            var.id, var.unit
        )
        self.writes.append(
            {
                "primary": var.id,
                "target": f"{name}.{h.member}",
                "native_unit": unit,
                "native": issued,
            }
        )
        if self.native is not None:
            self.native.primary(var, issued)

    def write_derived(self, attempt, h, value):
        require(attempt is self.attempt and self.phase == "held", "Stale derived write")
        self.writes.append({"derived": key(h), "native": value})
        if self.native is not None:
            self.native.derived(h, value)


def check_configured(native, command, binding, configured):
    expected = {}
    for var in command.attempt.catalogue.variables:
        expected[var.id] = primary_value(var, command.attempt.x[var.id], binding)
        if native is not None:
            configured[var.id] = native.primary(var)
    for h, target in derived_targets(command).items():
        expected[key(h)] = target
        if native is not None:
            configured[key(h)] = native.read(h)
    require(
        exact(configured, expected),
        f"Configured controls differ from the issued native targets: {configured!r}",
    )


def flow_fraction(hot, cold):
    """Round cold/(hot+cold) once from its two observed binary64 flow readings."""
    require(
        all(number(x) and x >= 0 for x in (hot, cold)), "Invalid measured branch flow"
    )
    s5 = Fraction.from_float(float(hot))
    s7 = Fraction.from_float(float(cold))
    require(s5 + s7 > 0, "The two measured branch flows total zero")
    return float(s7 / (s5 + s7))


def profile_pressure(profile):
    ordered = ["Condenser", *(f"{i}__Main Tower" for i in range(1, 26)), "Reboiler"]
    require(exact(profile["names"], ordered), "Wrong stage names or order")
    raw, rows = profile["raw_pressure"], profile["stages"]
    require(
        type(raw) is list and type(rows) is list and len(raw) == len(rows) == 27,
        "Incomplete pressure vector",
    )
    for index, (name, raw_kpa, row) in enumerate(zip(ordered, raw, rows)):
        require(
            type(row["index"]) is int and row["index"] == index,
            "Wrong position in named pressure census",
        )
        require(
            row["named_name"] == name,
            "Stage name returned by the named lookup differs",
        )
        require(
            type(row["named_identity"]) is int and row["named_identity"] == index,
            "Duplicate or mismapped physical separation stage",
        )
        kpa, pa = row["kPa"], row["Pa"]
        require(
            all(number(v) and v > 0 for v in (raw_kpa, kpa, pa)),
            f"Unknown pressure at {name}",
        )
        require(raw_kpa == kpa, f"Raw array and typed kPa disagree at {name}")
        require(
            abs(pa / 1000 - kpa) <= 2 * math.ulp(kpa),
            f"Typed Pa/kPa disagree at {name}",
        )
    # Name, parent section, identity and live feed attachment were all checked.
    return raw[12]


def diagnostic_failure(exc, report):
    record = {"type": type(exc).__name__, "detail": str(exc)}
    hr = getattr(exc, "hresult", None)
    if type(hr) is int:
        record["hresult"] = hr
    report["error"] = record
    return LinkedControlError(str(exc), portable_failure(report))


def portable_failure(raw):
    """Preserve native refusal details in strict JSON even for non-finite readings."""
    if raw is None or isinstance(raw, (bool, int, str)):
        return raw
    if isinstance(raw, float):
        return raw if math.isfinite(raw) else {"nonfinite": str(raw)}
    if isinstance(raw, (tuple, list)):
        return [portable_failure(v) for v in raw]
    if isinstance(raw, dict):
        return {k: portable_failure(v) for k, v in raw.items()}
    return {"unusable_native_type": type(raw).__name__}


@dataclass
class HeldPoint:
    command: controls.Command
    case_identity: object
    held: dict
    held_sha256: str
    consumed: bool = False


def held_digest(evidence):
    encoded = json.dumps(
        evidence, sort_keys=True, separators=(",", ":"), allow_nan=False
    ).encode("utf-8")
    return hashlib.sha256(encoded).hexdigest()


def apply_point(case, catalogue, *, phase, opening_id, attempt_id):
    """Issue and reread all twelve controls with the solver already held."""
    raw = {"before": {}, "configured": {}}
    try:
        attempt = point(catalogue, phase, opening_id, attempt_id)
        raw["point"] = stamp(attempt, phase, opening_id, attempt_id)
        witness = identity(case)
        native = Native(case)
        require(native.read(controls.HOLD) is False, "Solver is not held")
        raw["binding"] = native.binding(attempt)
        check_binding(raw["binding"])
        port = _Port(attempt, "held", raw["before"], raw["binding"], native)
        raw["issued"] = port.writes
        command = controls.apply_held(attempt, port)
        check_configured(native, command, raw["binding"], raw["configured"])
        require(
            native.read(controls.HOLD) is False,
            "Solver hold was lost during linked writes",
        )
        raw["still_held"] = True
        return HeldPoint(command, witness, raw, held_digest(raw))
    except Exception as exc:
        raise diagnostic_failure(exc, raw) from exc


def replay_held(held, attempt, expected):
    require(
        exact(held["point"], expected) and held["still_held"] is True,
        "Wrong held point/phase",
    )
    check_binding(held["binding"])
    port = _Port(attempt, "held", held["before"], held["binding"])
    command = controls.apply_held(attempt, port)
    require(set(held["before"]) == port.seen, "Unidentified held readings")
    require(
        exact(held["issued"], port.writes),
        "Issued sequence differs from the nine plus three commands",
    )
    check_configured(None, command, held["binding"], held["configured"])
    return command


def evaluate_settled(command, held, report, native=None):
    """Use the same measurement, attachment and identity rules live and on disk."""
    c = controls
    attempt = command.attempt
    port = _Port(attempt, "settled", report["observations"], held["binding"], native)
    require(
        exact(report["point"], held["point"]),
        "Held and settled point IDs or coordinates differ",
    )
    require(report["same_opening"] is True, "Settled COM opening identity differs")
    if native is not None:
        report["entry_boundary"] = settled_boundary(native)
    check_boundary(report["entry_boundary"])
    if native is not None:
        report["binding"] = native.binding(attempt)
    check_binding(report["binding"])
    check_configured(native, command, report["binding"], report["configured"])

    def receiving(same_attempt):
        require(same_attempt is attempt, "Stale receiving-tray attempt")
        if native is not None:
            native.stage_census(report["profile"])
        kpa = profile_pressure(report["profile"])
        h = c.Handle(
            c.SECTION + "/" + attempt.feed_stage, "receiving-tray pressure", "kPa"
        )
        return c.Reading(
            attempt, "settled", h, kpa, "Run 2a named stage census and typed kPa/Pa"
        )

    tray = c.TrayPressureSource(
        c.SECTION,
        c.FEED,
        25,
        attempt.feed_stage,
        "kPa",
        "Run 2a named 27-stage census on the current opening and point",
        receiving,
    )
    reads = c.inspect_settled(command, port, tray=tray)
    require(port.seen == set(report["observations"]), "Unidentified settled readings")
    # X76 records every nonzero residual. Only independently valid physical
    # readings receive the run-specific bounds. Missing target bindings fail.
    physical = (c.COND_T, c.COND_P, *c.OUTLETS)
    problems = {
        key(h): p
        for h, p in reads.problems.items()
        if not (h in physical and reads.residuals[h] is not None)
        and not (h == c.INLET and reads.inlet_minus_drop_minus_target_kpa is not None)
    }
    require(not problems, f"Incomplete or inconsistent settled controls: {problems}")
    require(
        number(reads.receiving_kpa)
        and type(reads.feed_minus_receiving_kpa) in (float, int)
        and math.isfinite(reads.feed_minus_receiving_kpa),
        "Missing contemporaneous feed or actual receiving-tray pressure",
    )
    q = attempt.x["quench"]
    for h in (
        c.TOP,
        c.BOTTOM,
        c.DROP,
        c.RECOVERY,
        c.PURITY,
        c.COND_GOAL,
    ):
        require(
            reads.residuals[h] == 0, f"Configured or pressure read differs: {key(h)}"
        )
    quench = flow_fraction(*(reads.observations[h].value for h in c.FLOWS))

    if native is not None:
        report["quality"] = native.quality()
        report["quality"]["sources"] = QUALITY_SOURCES.copy()
    quality = report["quality"]
    require(
        exact(quality["sources"], QUALITY_SOURCES),
        "Different physical quality measurement sources",
    )
    comps, fractions = quality["components"], quality["mole_fractions"]
    require(
        isinstance(comps, list)
        and isinstance(fractions, list)
        and len(comps) == len(fractions) == 4
        and set(comps) == {"Toluene", "Hydrogen", "Methane", "Benzene"}
        and all(number(v) and 0 <= v <= 1 for v in fractions),
        "Invalid actual product composition",
    )
    purity, recovery = fractions[comps.index("Benzene")], quality["recovery_current"]
    require(number(recovery) and 0 <= recovery <= 1, "Invalid actual recovery")
    # Report signed residuals and compare the actual measurement to both
    # inclusive endpoints. Subtracting Tgoal from a floating-point endpoint
    # can itself round slightly above the literal tolerance.
    responses = {
        "quench_fraction": (
            quench,
            q,
            QUENCH_ULPS * math.ulp(q),
        ),
        "product_temperature_C": (
            reads.observations[c.COND_T].value,
            command.condenser_c,
            PRODUCT_TEMPERATURE_TOL_C,
        ),
        "s15_benzene": (purity, 0.995, PURITY_PIN_TOL),
        "benzene_recovery": (recovery, attempt.x["T101_rec"], RECOVERY_TOL),
    }
    pressure_pairs = {
        key(c.OUTLETS[0]): (
            reads.observations[c.OUTLETS[0]].value,
            command.separator_target_kpa,
        ),
        key(c.OUTLETS[1]): (
            reads.observations[c.OUTLETS[1]].value,
            command.separator_target_kpa,
        ),
        "Separator Liquid minus VesselPressureDrop [kPa]": (
            reads.observations[c.INLET].value - reads.observations[c.DROP].value,
            command.separator_target_kpa,
        ),
        key(c.COND_P): (reads.observations[c.COND_P].value, attempt.x["T101_P"]),
        key(c.BOTTOM_DRAW): (
            reads.observations[c.BOTTOM_DRAW].value,
            command.bottom_kpa,
        ),
        "1__Main Tower [kPa]": (
            report["profile"]["raw_pressure"][1],
            reads.observations[c.TOP].value,
        ),
        "25__Main Tower [kPa]": (
            report["profile"]["raw_pressure"][25],
            reads.observations[c.BOTTOM].value,
        ),
    }
    for name, (value, requested) in pressure_pairs.items():
        responses[name] = (
            value,
            requested,
            PHYSICAL_PRESSURE_ULPS * math.ulp(requested),
        )
    if native is not None:
        report["exit_boundary"] = settled_boundary(native)
    check_boundary(report["exit_boundary"])
    values = {
        "residuals": {
            k: actual - target for k, (actual, target, tol) in responses.items()
        },
        "absolute_limits": {k: tol for k, (actual, target, tol) in responses.items()},
        "reconstructed_flash_outlet_minus_target_kPa": reads.inlet_minus_drop_minus_target_kpa,
        "flow_derived_quench_fraction": quench,
        "flow_ratio_method": "S7/(S5+S7) from the exact binary64 inputs, rounded once to binary64",
        "actual_s15_benzene": purity,
        "actual_recovery": recovery,
        "receiving_tray_kPa": reads.receiving_kpa,
        "feed_minus_receiving_tray_kPa": reads.feed_minus_receiving_kpa,
    }
    if native is not None:
        report["comparison"] = values
    else:
        require(
            exact(report["comparison"], values),
            "Stored comparisons differ from measured observations",
        )
    for name, (actual, target, tolerance) in responses.items():
        if name == "s15_benzene":
            passed = abs(actual - target) <= PURITY_PIN_TOL  # original stage-1 rule
        else:
            passed = target - tolerance <= actual <= target + tolerance
        require(
            passed,
            f"{name}: measured {actual!r}, requested {target!r}, tolerance {tolerance}",
        )


def inspect_point(case, ticket, *, opening_id, attempt_id):
    """Read a fresh settled point after the caller's release, wait and stage-1 pass."""
    raw = {"observations": {}, "configured": {}, "profile": {}}
    try:
        require(
            isinstance(ticket, HeldPoint) and not ticket.consumed,
            "Held ticket missing or previously used",
        )
        ticket.consumed = True
        require(
            held_digest(ticket.held) == ticket.held_sha256,
            "Held evidence changed after native writes",
        )
        expected = stamp(
            ticket.command.attempt,
            ticket.held["point"]["phase"],
            opening_id,
            attempt_id,
        )
        require(exact(expected, ticket.held["point"]), "Stale opening or attempt")
        raw["point"] = expected
        raw["same_opening"] = identity(case) == ticket.case_identity
        require(
            raw["same_opening"], "Freshly supplied case is a different native opening"
        )
        evaluate_settled(ticket.command, ticket.held, raw, Native(case))
        return raw
    except Exception as exc:
        raise diagnostic_failure(exc, raw) from exc


def verify_point_evidence(held, settled, catalogue, *, phase, opening_id, attempt_id):
    """Reconstruct this point from its captured raw readings without native access."""
    try:
        require(
            "error" not in held and "error" not in settled,
            "Failed native evidence cannot qualify",
        )
        attempt = point(catalogue, phase, opening_id, attempt_id)
        command = replay_held(
            held, attempt, stamp(attempt, phase, opening_id, attempt_id)
        )
        evaluate_settled(command, held, settled)
    except (AttributeError, KeyError, TypeError, ValueError, OverflowError) as exc:
        raise LinkedControlError(f"Run 2a evidence refused: {exc}") from exc
