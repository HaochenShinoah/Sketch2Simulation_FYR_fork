from __future__ import annotations

import csv
import json
import math
import re
import time
from collections.abc import Callable, Mapping, Sequence
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Any

from pydantic import ValidationError

from .design_basis import Reaction

SESSION_ERRORS = ("SessionError", "SessionTimeout", "StartRefused", "RestartLimit")

FORMAT = "s2s-reactions-1"
STEP = "reaction"
R_GAS = 8.314462618
SENTINEL = -32767.0
PFR_TYPE = "pfreactorop"
DEFAULTS_PATH = Path(__file__).with_name("step_defaults.csv")
FIRST_VOLUME_RULE = "first_volume_inlet_rate"
BASIS_CODES: Mapping[str, int] = {"concentration": 3, "partial_pressure": 2}
BASIS_UNITS: Mapping[str, tuple[str, str]] = {
    "concentration": ("kgmole/m3", "kgmole/m3-s"),
    "partial_pressure": ("kPa", "kgmole/m3-s"),
}
VAPOUR_PHASE = 0
GAS_REGIMES = ("homogeneous_gas", "heterogeneous_catalytic")
RATE_VOLUMES = ("bed_volume", "reactor_volume")
BED_KEYS = ("volume_m3", "diameter_m", "pressure_drop_kPa", "segments")
PARAM_KEYS = ("beds", "trial_budget")
MODES = ("build", "closed_loop")
REFERENCE_KEY = "volume_reference_m3"
GUARD_KEY = "loop_guard"
CEILING_KEY = "move_ceiling_doublings"
PREVIOUS_KEY = "previous"
PREVIOUS_FIELDS = ("volume_m3", "outlet_temperature_C", "conversion", "short_of_band", "met")
CLOSED_LOOP_KEYS = ("trial_budget", REFERENCE_KEY, GUARD_KEY, CEILING_KEY, PREVIOUS_KEY)
CALLER_KEYS = (REFERENCE_KEY, GUARD_KEY, CEILING_KEY, PREVIOUS_KEY)
PASSES_ROW = "BED-PASSES-MAX"
PASS_TIME_ROW = "BED-PASS-TIME-MARGIN"
PASS_TIME_MIN = 3.0
VOLUME_RATIO_ROW = "BED-VOLUME-MAX-RATIO"
PASSES_ENDS = ("settled", "no_base_component", "max_passes", "time_left", "no_bed_moved", "loop_fell")
CONV_ROW = "BED-CONV-FULL"
TRACE_ROW = "BED-BASE-TRACE"
BUDGET_MIN_ROW = "BED-TRIALS-MIN"
FIRST_STEP_ROW = "BED-FIRST-STEP-DOUBLINGS"
HALVINGS_ROW = "BED-LOOP-HALVINGS-MAX"
HALVINGS_MAX = 29
USED_UP = "used_up_by_an_earlier_bed"
NO_BASE = "no_base_component_reaches_the_reactor"
FIRST_BASE_ABSENT = "first_base_component_absent"
NO_BED = "no_plug_flow_bed"
VOLUME_CAP = "volume_cap"
EXIT_LEVELLED = "exit_levelled"
PAST_LIMIT_BOUND = "past_limit_bound"
BOUND_GAP_KEY = "bound_gap_doublings"
CONVERTED_AT_START = "converted_at_start"
LOOP_BOUND = "loop_bound"
LOOP_FELL = "loop_fell"
HELD_SHORT = "held_short"
NO_SEARCH = (USED_UP, NO_BASE, FIRST_BASE_ABSENT)
PREVIOUS_VOLUME_RULE = "first_volume_of_the_bed_before"
SHORT_OF_BAND = ("base_component_converted", "exit_no_closer", "exit_levelling_off", USED_UP, "conversion_levelling_off",
                 "short_at_full_conversion")
SEARCH_ENDS = ("in_band", "trial_budget_used", "two_steps_no_closer", "unknown_twice", "unknown_at_start", "no_limit",
               USED_UP, NO_BASE, FIRST_BASE_ABSENT, VOLUME_CAP, EXIT_LEVELLED, PAST_LIMIT_BOUND, CONVERTED_AT_START,
               LOOP_BOUND, LOOP_FELL, HELD_SHORT)
LAW_MEMBERS = (
    "ReactantStoichCoefValue",
    "ComponentForwardOrderValue",
    "ComponentReverseOrderValue",
    "Basis",
    "ForwardFrequencyFactor",
    "ForwardActivationEnergy",
    "ForwardTemperatureExponent",
    "ReverseFrequencyFactor",
    "ReverseActivationEnergy",
    "ReverseTemperatureExponent",
    "ReactionPhase",
)
READ_BACK_REL_TOL = 1e-9
STEP_TIE_REL = 1e-9


class ReactionStepError(ValueError):
    def __init__(self, problems: str | Sequence[str]) -> None:
        self.problems = (problems,) if isinstance(problems, str) else tuple(problems)
        super().__init__("; ".join(self.problems))


@dataclass(frozen=True)
class Limit:
    id: str
    quantity: str
    unit_label: str
    bound: str
    value: float
    unit: str


def read_reactions(path: str | Path) -> tuple[tuple[Reaction, ...], tuple[Limit, ...]]:
    data = json.loads(Path(path).read_text(encoding="utf-8"))
    problems: list[str] = []
    if not isinstance(data, Mapping) or data.get("format") != FORMAT:
        raise ReactionStepError(f"{path}: not a reactions file of format {FORMAT!r}")
    reactions = []
    for i, entry in enumerate(data.get("reactions") or ()):
        try:
            reactions.append(Reaction.model_validate(entry))
        except ValidationError as error:
            problems.append(f"reactions[{i}]: {error.errors()[0].get('msg')}")
    if not reactions:
        problems.append("reactions: none")
    limits = []
    for i, entry in enumerate(data.get("limits") or ()):
        where = f"limits[{i}]"
        try:
            location = entry["location"]
            limit = Limit(
                str(entry["id"]),
                str(entry["quantity"]),
                str(location["label"]),
                str(entry["bound"]),
                float(entry["value"]),
                str(entry["unit"]),
            )
        except (KeyError, TypeError, ValueError) as error:
            problems.append(f"{where}: {type(error).__name__}: {error}")
            continue
        if location.get("kind") != "unit":
            problems.append(f"{where}: a limit is placed at a unit")
        if limit.quantity not in ("temperature", "pressure"):
            problems.append(f"{where}: quantity {limit.quantity!r}")
        if limit.bound not in ("max", "min"):
            problems.append(f"{where}: bound {limit.bound!r}")
        limits.append(limit)
    if problems:
        raise ReactionStepError(problems)
    return tuple(reactions), tuple(limits)


_AMOUNT = {"kmol": 1.0, "kgmole": 1.0, "kgmol": 1.0, "mol": 1e-3, "gmol": 1e-3, "lbmol": 0.45359237}
_LENGTH = {"m": 1.0, "dm": 0.1, "cm": 0.01, "mm": 1e-3, "ft": 0.3048}
_LITRE = {"L": 1e-3, "l": 1e-3}
_TIME = {"s": 1.0, "min": 60.0, "h": 3600.0, "hr": 3600.0}
_PRESSURE = {"kPa": 1.0, "Pa": 1e-3, "MPa": 1e3, "bar": 100.0, "atm": 101.325}
_ENERGY_PER_AMOUNT = {
    "kJ/kmol": 1.0,
    "kJ/kgmole": 1.0,
    "J/mol": 1.0,
    "kJ/mol": 1e3,
    "cal/mol": 4.184,
    "kcal/mol": 4184.0,
    "kcal/kmol": 4.184,
}
_TOKEN = re.compile(r"^([A-Za-z]+)(?:\^|\*\*)?(-?\d+(?:\.\d+)?)?$")


def _dimensions(unit: str) -> tuple[tuple[float, float, float, float], float]:
    text = unit.replace("**", "^").replace("·", " ").replace("*", " ").replace("(", " ").replace(")", " ")
    text = text.replace(" ^", "^").replace("^ ", "^")
    num, _, den = text.partition("/")
    dims = [0.0, 0.0, 0.0, 0.0]
    factor = 1.0
    for part, sign in ((num, 1.0), (den, -1.0)):
        for token in part.split():
            if token == "1":
                continue
            match = _TOKEN.match(token)
            if not match:
                raise ReactionStepError(f"the unit {unit!r}: no rule reads {token!r}")
            name, power = match.group(1), float(match.group(2) or 1.0)
            if name in _LENGTH and match.group(2) is None and token[-1].isdigit():
                power = float(token[-1])
            power *= sign
            if name in _AMOUNT:
                dims[0] += power
                factor *= _AMOUNT[name] ** power
            elif name in _LITRE:
                dims[1] += 3 * power
                factor *= _LITRE[name] ** power
            elif name in _LENGTH:
                dims[1] += power
                factor *= _LENGTH[name] ** power
            elif name in _TIME:
                dims[2] += power
                factor *= _TIME[name] ** power
            elif name in _PRESSURE:
                dims[3] += power
                factor *= _PRESSURE[name] ** power
            else:
                raise ReactionStepError(f"the unit {unit!r}: no rule reads {name!r}")
    return (dims[0], dims[1], dims[2], dims[3]), factor


def frequency_factor(value: float, unit: str, order_sum: float) -> tuple[str, float]:
    dims, factor = _dimensions(unit)
    n = order_sum
    wanted = {
        "concentration": (1.0 - n, 3.0 * n - 3.0, -1.0, 0.0),
        "partial_pressure": (1.0, -3.0, -1.0, -n),
    }
    for basis, target in wanted.items():
        if all(abs(a - b) < 1e-9 for a, b in zip(dims, target)):
            return basis, float(value) * factor
    raise ReactionStepError(
        f"k0's unit {unit!r} fits neither the concentration nor the partial-pressure "
        f"basis for an order sum of {n:g}: which basis and unit does the source give?"
    )


def activation_energy(value: float, unit: str) -> float:
    if unit.strip() == "K":
        return float(value) * R_GAS
    key = unit.replace(" ", "")
    if key in _ENERGY_PER_AMOUNT:
        return float(value) * _ENERGY_PER_AMOUNT[key]
    raise ReactionStepError(f"the activation term's unit {unit!r}: no rule converts it")


@dataclass(frozen=True)
class Law:
    reaction: str
    base: str
    reactants: tuple[str, ...]
    stoichiometry: tuple[float, ...]
    forward_orders: tuple[float, ...]
    reverse_orders: tuple[float, ...]
    order_sum: float
    basis: str
    basis_code: int
    basis_units: str
    rate_units: str
    A: float
    E: float
    beta: float
    A_reverse: float
    E_reverse: float
    beta_reverse: float
    phase: int

    def arrhenius(self) -> tuple[tuple[str, float], ...]:
        return (
            ("ForwardFrequencyFactor", self.A),
            ("ForwardActivationEnergy", self.E),
            ("ForwardTemperatureExponent", self.beta),
            ("ReverseFrequencyFactor", self.A_reverse),
            ("ReverseActivationEnergy", self.E_reverse),
            ("ReverseTemperatureExponent", self.beta_reverse),
        )

    def written(self) -> dict[str, Any]:
        values = {
            "ReactantStoichCoefValue": self.stoichiometry,
            "ComponentForwardOrderValue": self.forward_orders,
            "ComponentReverseOrderValue": self.reverse_orders,
            "Basis": self.basis_code,
            "ReactionPhase": self.phase,
            **dict(self.arrhenius()),
        }
        return {member: values[member] for member in LAW_MEMBERS}

    def rate(self, T_K: float, P_kPa: float, fractions: Mapping[str, float], density: float | None) -> float:
        if self.basis == "concentration":
            if density is None:
                raise ReactionStepError("the concentration basis needs the molar density")
            scale = density
        else:
            scale = P_kPa
        r = self.A * math.exp(-self.E / (R_GAS * T_K)) * (T_K**self.beta if self.beta else 1.0)
        for name, order in zip(self.reactants, self.forward_orders):
            if order:
                r *= (max(fractions.get(name, 0.0), 0.0) * scale) ** order
        return r


def build_law(reaction: Reaction) -> Law:
    problems: list[str] = []
    kin = reaction.kinetics
    if reaction.type != "kinetic" or kin is None:
        raise ReactionStepError(f"{reaction.name}: the step builds kinetic reactions only")
    if kin.regime not in GAS_REGIMES:
        problems.append(f"{reaction.name}: regime {kin.regime!r}: is the reaction in the gas phase?")
    if kin.rate_basis not in RATE_VOLUMES:
        problems.append(
            f"{reaction.name}: rate per {kin.rate_basis!r}: no rule yet (the step takes a "
            "law per bed or reactor volume)"
        )
    sets = {p.id: p for p in kin.parameter_sets}
    nominal = sets.get(kin.nominal)
    if nominal is None:
        raise ReactionStepError(problems + [f"{reaction.name}: no parameter set {kin.nominal!r}"])
    orders = {str(k): float(v) for k, v in kin.orders.items()}
    order_sum = math.fsum(orders.values())
    activation = [k for k, c in nominal.constants.items() if c.unit.strip() == "K" or c.unit.replace(" ", "") in _ENERGY_PER_AMOUNT]
    exponent = [k for k, c in nominal.constants.items() if k == "beta" and c.unit.strip() in ("", "1")]
    others = [k for k in nominal.constants if k not in activation and k not in exponent]
    if len(activation) != 1 or len(others) != 1:
        problems.append(
            f"{reaction.name}: the set {nominal.id!r} must hold one frequency factor and one "
            f"activation term in K or an energy per amount (found {sorted((k, c.unit) for k, c in nominal.constants.items())}): which constant is which, in which unit?"
        )
    if any(name not in reaction.stoichiometry for name in orders):
        problems.append(f"{reaction.name}: an order names a species outside the reaction")
    if problems:
        raise ReactionStepError(problems)
    k0 = nominal.constants[others[0]]
    basis, a = frequency_factor(k0.value, k0.unit, order_sum)
    act = nominal.constants[activation[0]]
    energy = activation_energy(act.value, act.unit)
    beta = float(nominal.constants[exponent[0]].value) if exponent else 0.0
    base = reaction.base_component
    reactants = (base, *(n for n in reaction.stoichiometry if n != base))
    units = BASIS_UNITS[basis]
    return Law(
        reaction=reaction.name,
        base=base,
        reactants=reactants,
        stoichiometry=tuple(float(reaction.stoichiometry[n]) for n in reactants),
        forward_orders=tuple(orders.get(n, 0.0) for n in reactants),
        reverse_orders=tuple(0.0 for _ in reactants),
        order_sum=order_sum,
        basis=basis,
        basis_code=BASIS_CODES[basis],
        basis_units=units[0],
        rate_units=units[1],
        A=a,
        E=energy,
        beta=beta,
        A_reverse=0.0,
        E_reverse=energy,
        beta_reverse=0.0,
        phase=VAPOUR_PHASE,
    )


@dataclass(frozen=True)
class Bed:
    name: str
    unit_id: str
    inlet: str
    outlet: str


def reactor_beds(d0_record: Mapping[str, Any]) -> dict[str, tuple[Bed, ...]]:
    out: dict[str, tuple[Bed, ...]] = {}
    for sub in (d0_record.get("completion") or {}).get("substitute_units") or ():
        beds = [
            Bed(o["hysys_name"], str(sub["unit_id"]), (o.get("feeds") or [""])[0], (o.get("products") or [""])[0])
            for o in sub.get("objects") or ()
            if o.get("type") == PFR_TYPE
        ]
        if beds:
            out[str(sub["unit_id"])] = tuple(beds)
    return out


def _one_reactor(d0_record: Mapping[str, Any]) -> tuple[str, tuple[Bed, ...]]:
    groups = reactor_beds(d0_record)
    if len(groups) > 1:
        raise ReactionStepError(f"the step takes one reactor at a time; the D0 record holds {sorted(groups)}")
    if not groups or not any(groups.values()):
        raise ReactionStepError(f"{NO_BED}: the D0 record holds no plug-flow bed of a reactor (met is never true "
                                "for an empty list of beds)")
    [(unit_id, beds)] = groups.items()
    return unit_id, beds


def load_defaults(path: str | Path = DEFAULTS_PATH) -> dict[str, dict[str, str]]:
    with open(path, newline="", encoding="utf-8") as handle:
        rows = {row["id"]: row for row in csv.DictReader(handle)}
    for row_id, row in rows.items():
        if row.get("label") != "DEFAULT" or not (row.get("source") or "").strip():
            raise ValueError(f"step_defaults.csv row {row_id!r} is not labelled DEFAULT with a source")
    return rows


def _number(rows: Mapping[str, Mapping[str, str]], row_id: str) -> float:
    return float(rows[row_id]["value"])


def _budget_min(rows: Mapping[str, Mapping[str, str]]) -> int:
    try:
        least, most = (float(rows[row]["value"]) for row in (BUDGET_MIN_ROW, "BED-TRIALS-MAX"))
    except (KeyError, TypeError, ValueError) as error:
        raise ReactionStepError(f"step_defaults.csv row {BUDGET_MIN_ROW}: no number, or no row BED-TRIALS-MAX "
                                f"({type(error).__name__})") from error
    if not (math.isfinite(least) and least == int(least) and 1 <= least <= most):
        raise ReactionStepError(f"step_defaults.csv row {BUDGET_MIN_ROW}: {least!r} is not a whole number from 1 to "
                                f"the row BED-TRIALS-MAX ({most:g})")
    return int(least)


def _budget(params: Mapping[str, Any], rows: Mapping[str, Mapping[str, str]]) -> int:
    return max(int(params.get("trial_budget") or _number(rows, "BED-TRIALS")), _budget_min(rows))


def _passes_cap(rows: Mapping[str, Mapping[str, str]]) -> int:
    try:
        cap = float(rows[PASSES_ROW]["value"])
    except (KeyError, TypeError, ValueError) as error:
        raise ReactionStepError(f"step_defaults.csv row {PASSES_ROW}: no number ({type(error).__name__})") from error
    if not (math.isfinite(cap) and cap == int(cap) and cap >= 1):
        raise ReactionStepError(f"step_defaults.csv row {PASSES_ROW}: {cap!r} is not a whole number of at least 1")
    return int(cap)


def _pass_time_margin(rows: Mapping[str, Mapping[str, str]]) -> float:
    try:
        margin = float(rows[PASS_TIME_ROW]["value"])
    except (KeyError, TypeError, ValueError) as error:
        raise ReactionStepError(f"step_defaults.csv row {PASS_TIME_ROW}: no number ({type(error).__name__})") from error
    if not (math.isfinite(margin) and margin >= PASS_TIME_MIN):
        raise ReactionStepError(f"step_defaults.csv row {PASS_TIME_ROW}: {margin!r} is not a number of at least "
                                f"{PASS_TIME_MIN:g} (rule 24)")
    return margin


def _volume_ratio(rows: Mapping[str, Mapping[str, str]]) -> float:
    try:
        ratio = float(rows[VOLUME_RATIO_ROW]["value"])
    except (KeyError, TypeError, ValueError) as error:
        raise ReactionStepError(f"step_defaults.csv row {VOLUME_RATIO_ROW}: no number ({type(error).__name__})") from error
    if not (math.isfinite(ratio) and ratio > 1.0):
        raise ReactionStepError(f"step_defaults.csv row {VOLUME_RATIO_ROW}: {ratio!r} is not a number above 1")
    return ratio


def _time_left(io: Any) -> Callable[[], Any] | None:
    fn = getattr(getattr(io.block, "door", None), "time_left", None)
    return fn if callable(fn) else None


def _seconds_left(time_left: Callable[[], Any]) -> float | None:
    value = time_left()
    try:
        left = float(value)
    except (TypeError, ValueError):
        return None
    return None if math.isnan(left) else left


def _trace(rows: Mapping[str, Mapping[str, str]]) -> float:
    try:
        value = float(rows[TRACE_ROW]["value"])
    except (KeyError, TypeError, ValueError) as error:
        raise ReactionStepError(f"step_defaults.csv row {TRACE_ROW}: no number ({type(error).__name__})") from error
    if not (math.isfinite(value) and 0.0 <= value < 1.0):
        raise ReactionStepError(f"step_defaults.csv row {TRACE_ROW}: {value!r} is not a mole fraction from 0 up to 1")
    return value


def _first_step(rows: Mapping[str, Mapping[str, str]]) -> float:
    try:
        value = float(rows[FIRST_STEP_ROW]["value"])
    except (KeyError, TypeError, ValueError) as error:
        raise ReactionStepError(f"step_defaults.csv row {FIRST_STEP_ROW}: no number ({type(error).__name__})") from error
    if not (math.isfinite(value) and 0.0 < value <= 1.0):
        raise ReactionStepError(f"step_defaults.csv row {FIRST_STEP_ROW}: {value!r} is not a number above 0 and at "
                                "most 1")
    return value


def _halvings(rows: Mapping[str, Mapping[str, str]]) -> int:
    try:
        value = float(rows[HALVINGS_ROW]["value"])
    except (KeyError, TypeError, ValueError) as error:
        raise ReactionStepError(f"step_defaults.csv row {HALVINGS_ROW}: no number ({type(error).__name__})") from error
    if not (math.isfinite(value) and value == int(value) and 0 <= value <= HALVINGS_MAX):
        raise ReactionStepError(f"step_defaults.csv row {HALVINGS_ROW}: {value!r} is not a whole number from 0 to "
                                f"{HALVINGS_MAX}")
    return int(value)


def _all_converted(read: Mapping[str, Any], laws: Sequence[Law], trace: float, full: float) -> bool:
    if not read["known"]:
        return False
    fed_flows, left_flows = read["inlet"].get("flows") or {}, read["outlet"].get("flows") or {}
    total = sum(v for v in fed_flows.values() if v is not None)
    if not total > 0:
        return False
    left_total = sum(v for v in left_flows.values() if v is not None)
    for base in dict.fromkeys(law.base for law in laws):
        fed, left = fed_flows.get(base) or 0.0, left_flows.get(base)
        if not fed > trace * total:
            if left is None or not left_total > 0 or left > trace * left_total:
                return False
            continue
        if left is None or not 1.0 - left / fed >= full:
            return False
    return True


def _bound_lapse(earlier: Sequence[Mapping[str, Any]], start: Mapping[str, Any], sign: float,
                 tol: float, since: int | None = None, *, limit: float | None = None) -> dict[str, Any] | None:
    length, now = start["length_m"], start["outlet_temperature_C"]
    if not start["known"] or length is None or now is None:
        return None
    same = [t for t in earlier if t["known"] and t["length_m"] is not None and t["outlet_temperature_C"] is not None
            and t.get("loop_whole") is not False and abs(t["length_m"] - length) <= READ_BACK_REL_TOL * length
            and (since is None or t.get("pass") is None or t["pass"] >= since)
            and (limit is None or sign * (t["outlet_temperature_C"] - limit) <= 0.0)]
    if not same:
        return None
    before = same[0]["outlet_temperature_C"]
    if sign * (before - now) > tol:
        return {"length_m": length, "read_before_C": before, "read_now_C": now, "pass_before": same[0].get("pass")}
    return None


def _loop_whole(state: Any, hold: Any) -> bool:
    if (hold is None or not isinstance(state, Mapping) or "error" in state or "not_read" in state
            or state.get("hold") != hold):
        return False
    members = state.get("members")
    return isinstance(members, Mapping) and bool(members) and all(value is True for value in members.values())


def _read_past(trials: Sequence[Mapping[str, Any]], target: Limit | None) -> list[float]:
    if target is None:
        return []
    sign = 1.0 if target.bound == "max" else -1.0
    return [t["length_m"] for t in trials if t["known"] and t["length_m"] is not None
            and t.get("loop_whole") is not False
            and t["outlet_temperature_C"] is not None and sign * (t["outlet_temperature_C"] - target.value) > 0.0]


def _held(previous: Any, start: Mapping[str, Any], inlet_T: float | None, target: Limit, tol: float,
          full: float) -> str | None:
    if not isinstance(previous, Mapping):
        return None
    why, volume = previous.get("short_of_band"), previous.get("volume_m3")
    T_then, x_then = previous.get("outlet_temperature_C"), previous.get("conversion")
    now, T_now, x_now = start.get("volume_m3"), start.get("outlet_temperature_C"), start.get("conversion")
    if why in (None, USED_UP) or previous.get("met") is False or any(v is None for v in (volume, now, T_then, T_now)):
        return None
    if not (start["known"] and abs(now - volume) <= READ_BACK_REL_TOL * volume and (x_now or 0.0) > 0.0
            and abs(T_now - T_then) <= tol and (x_now or 0.0) >= (x_then or 0.0) - (1.0 - full)
            and _short(T_now, target, tol) and _short(inlet_T, target, tol)):
        return None
    return why


def check_params(
    params: Mapping[str, Any], d0_record: Mapping[str, Any], reactions: Sequence[Reaction],
    *, defaults: Mapping[str, Mapping[str, str]] | None = None, mode: str = "build",
    max_passes: int | None = None,
) -> list[str]:
    rows = load_defaults() if defaults is None else defaults
    problems: list[str] = []
    if mode not in MODES:
        return [f"mode {mode!r} is not one of {MODES}"]
    if not isinstance(params, Mapping):
        return ["params: not an object"]
    keys = PARAM_KEYS if mode == "build" else CLOSED_LOOP_KEYS
    problems += [f"params: unknown key {k!r}" + (" (mode closed_loop keeps each bed's geometry; beds are given in mode build)"
                                                 if k == "beds" else "") for k in params if k not in keys]
    if mode == "build" and max_passes is not None:
        problems.append("max_passes: only mode closed_loop sizes in passes")
    if mode == "closed_loop":
        try:
            cap = _passes_cap(rows)
            if max_passes is not None and (isinstance(max_passes, bool) or not isinstance(max_passes, int)
                                           or not 1 <= max_passes <= cap):
                problems.append(f"max_passes: {max_passes!r} is not a whole number from 1 to {cap} (row {PASSES_ROW})")
        except ReactionStepError as error:
            problems += list(error.problems)
        for row_reader in (_pass_time_margin, _first_step, _halvings):
            try:
                row_reader(rows)
            except ReactionStepError as error:
                problems += list(error.problems)
    for row_reader in (_trace, _budget_min, _volume_ratio):
        try:
            row_reader(rows)
        except ReactionStepError as error:
            problems += list(error.problems)
    beds = {b.name for group in reactor_beds(d0_record).values() for b in group}
    if not beds:
        problems.append(f"{NO_BED}: the D0 record holds no plug-flow bed of a reactor (met is never true for an "
                        "empty list of beds)")
    given = params.get(REFERENCE_KEY) if mode == "closed_loop" else None
    if given is not None and not isinstance(given, Mapping):
        problems.append(f"{REFERENCE_KEY}: not an object of bed name to volume")
    for name, value in (given.items() if isinstance(given, Mapping) else ()):
        where = f"{REFERENCE_KEY}.{name}"
        if name not in beds:
            problems.append(f"{where}: not a plug-flow bed of the D0 record")
        elif value is not None and (isinstance(value, bool) or not isinstance(value, int | float)
                                    or not math.isfinite(value) or not value > 0):
            problems.append(f"{where}: not a number above 0")
    if mode == "closed_loop":
        problems += _guard_problems(params, beds, rows)
    for name, values in ((params.get("beds") or {}) if mode == "build" else {}).items():
        if name not in beds:
            problems.append(f"beds.{name}: not a plug-flow bed of the D0 record")
            continue
        if not isinstance(values, Mapping):
            problems.append(f"beds.{name}: not an object")
            continue
        for key, value in values.items():
            where = f"beds.{name}.{key}"
            if key not in BED_KEYS:
                problems.append(f"{where}: unknown key")
            elif value is None:
                continue
            elif isinstance(value, bool) or not isinstance(value, int | float) or not math.isfinite(value):
                problems.append(f"{where}: not a number")
            elif key == "segments" and (value != int(value) or not 1 <= value <= _number(rows, "PFR-SEGMENTS-MAX")):
                problems.append(f"{where}: a whole number from 1 to {rows['PFR-SEGMENTS-MAX']['value']}")
            elif key == "pressure_drop_kPa" and value < 0:
                problems.append(f"{where}: below 0")
            elif key in ("volume_m3", "diameter_m") and value <= 0:
                problems.append(f"{where}: not above 0")
    budget = params.get("trial_budget")
    if budget is not None and (
        isinstance(budget, bool) or not isinstance(budget, int) or not 1 <= budget <= _number(rows, "BED-TRIALS-MAX")
    ):
        problems.append(f"trial_budget: a whole number from 1 to {rows['BED-TRIALS-MAX']['value']}")
    order = list(d0_record.get("component_order") or ())
    for reaction in reactions:
        try:
            build_law(reaction)
        except ReactionStepError as error:
            problems += list(error.problems)
        missing = [n for n in reaction.stoichiometry if n not in order]
        if missing:
            problems.append(f"{reaction.name}: species {missing} are not in the D0 record's components")
    return problems


def _guard_problems(params: Mapping[str, Any], beds: set[str], rows: Mapping[str, Mapping[str, str]]) -> list[str]:
    problems: list[str] = []
    guard = params.get(GUARD_KEY)
    if guard is not None and not isinstance(guard, bool):
        problems.append(f"{GUARD_KEY}: not true or false")
    try:
        floor = 2.0 ** -_halvings(rows)
    except ReactionStepError:
        floor = None
    ceilings = params.get(CEILING_KEY)
    if ceilings is not None and not isinstance(ceilings, Mapping):
        problems.append(f"{CEILING_KEY}: not an object of bed name to doublings")
    for name, value in (ceilings.items() if isinstance(ceilings, Mapping) else ()):
        where = f"{CEILING_KEY}.{name}"
        if name not in beds:
            problems.append(f"{where}: not a plug-flow bed of the D0 record")
        elif value is not None and (isinstance(value, bool) or not isinstance(value, int | float)
                                    or not math.isfinite(value) or not value <= 1.0
                                    or not value >= (floor or 0.0) * (1.0 - READ_BACK_REL_TOL) or not value > 0):
            problems.append(f"{where}: not a number from 2**-H to 1 (H the row {HALVINGS_ROW})")
    previous = params.get(PREVIOUS_KEY)
    if previous is not None and not isinstance(previous, Mapping):
        problems.append(f"{PREVIOUS_KEY}: not an object of bed name to the bed as the last call left it")
    for name, then in (previous.items() if isinstance(previous, Mapping) else ()):
        where = f"{PREVIOUS_KEY}.{name}"
        if name not in beds:
            problems.append(f"{where}: not a plug-flow bed of the D0 record")
            continue
        if then is None:
            continue
        if not isinstance(then, Mapping):
            problems.append(f"{where}: not an object")
            continue
        for key in PREVIOUS_FIELDS[:3]:
            value = then.get(key)
            if value is not None and (isinstance(value, bool) or not isinstance(value, int | float)
                                      or not math.isfinite(value) or (key == "volume_m3" and not value > 0)):
                problems.append(f"{where}.{key}: not a number" + (" above 0" if key == "volume_m3" else ""))
        why = then.get("short_of_band")
        if why is not None and why not in SHORT_OF_BAND:
            problems.append(f"{where}.short_of_band: not None and not one of {SHORT_OF_BAND}")
        if then.get("met") is not None and not isinstance(then.get("met"), bool):
            problems.append(f"{where}.met: not true or false")
    return problems


def first_volume(laws: Sequence[Law], inlet: Mapping[str, Any]) -> float:
    flows = inlet["flows"]
    total = sum(flows.values())
    if not total > 0:
        raise ReactionStepError("the bed's inlet has no flow")
    fractions = {k: v / total for k, v in flows.items()}
    volumes = []
    for law in laws:
        fed = flows.get(law.base, 0.0)
        r = law.rate(inlet["T_C"] + 273.15, inlet["P_kPa"], fractions, inlet.get("molar_density"))
        if fed > 0 and r > 0:
            volumes.append(fed / r)
    if not volumes:
        raise ReactionStepError("no reaction runs at the bed's inlet: which first volume?")
    return min(volumes)


def _no_reaction(inlet: Mapping[str, Any], laws: Sequence[Law], trace: float) -> str | None:
    flows = inlet.get("flows")
    total = sum(flows.values()) if flows else 0.0
    if not total > 0:
        return None
    above = {c: (flows.get(c) or 0.0) > trace * total for c in dict.fromkeys(law.base for law in laws)}
    if not any(above.values()):
        return "none"
    return None if above[laws[0].base] else "first_absent"


def _conversion(read: Mapping[str, Any], laws: Sequence[Law], trace: float) -> float | None:
    if not read["known"]:
        return None
    base, flows = laws[0].base, read["inlet"]["flows"]
    fed = flows.get(base) or 0.0
    if not fed > trace * sum(flows.values()):
        return None
    return 1.0 - read["outlet"]["flows"][base] / fed


def _reacted(conversion: float | None, full: float) -> bool:
    return conversion is not None and conversion >= 1.0 - full


def _same(a: Any, b: Any) -> bool:
    if isinstance(a, list | tuple) and isinstance(b, list | tuple):
        return len(a) == len(b) and all(_same(x, y) for x, y in zip(a, b))
    try:
        a, b = float(a), float(b)
    except (TypeError, ValueError):
        return a == b
    return abs(a - b) <= READ_BACK_REL_TOL * max(1.0, abs(b))


def _names(value: Any) -> list[str]:
    if value is None:
        return []
    if isinstance(value, str):
        return [value]
    return [str(v) for v in value]


def _known(value: Any) -> float | None:
    try:
        number = float(value)
    except (TypeError, ValueError):
        return None
    return None if number == SENTINEL or not math.isfinite(number) else number


_SERVER_GONE = frozenset({-2147023170, -2147023174, -2147417848})


def _server_gone(error: BaseException) -> bool:
    info = getattr(error, "excepinfo", None)
    scode = info[5] if isinstance(info, tuple) and len(info) > 5 else None
    return getattr(error, "hresult", None) in _SERVER_GONE or scode in _SERVER_GONE


_DISP_E_EXCEPTION, _E_FAIL = -2147352567, -2147467259


def _unset(error: BaseException) -> bool:
    info = getattr(error, "excepinfo", None)
    scode = info[5] if isinstance(info, tuple) and len(info) > 5 else None
    return getattr(error, "hresult", None) == _DISP_E_EXCEPTION and scode == _E_FAIL


def _read_or_unset(io: _Steps, label: str, fn: Callable[[], Any], name: str) -> Any:
    try:
        return io.call(label, fn, name=name)
    except Exception as error:  # noqa: BLE001 - only the unset answer is taken; the rest is raised again
        if _unset(error):
            return None
        raise


class _Steps:
    def __init__(self, block: Any) -> None:
        self.block = block
        self.case = block.case
        self.held = False
        self.in_change = False
        self.bm: Any = None
        self.writes = 0
        self.releases = 0
        self.read_loop = False
        self.last_hold: Any = None
        self.last_loop: Any = None

    def call(self, label: str, fn: Callable[[], Any], **record: Any) -> Any:
        return self.block.call(label, fn, {"step": STEP, **record})

    def put(self, obj: Any, kind: str, member: str, value: Any, *, source: str, ref: str, unit: str = "",
            label: str | None = None, **record: Any) -> Any:
        self.writes += 1
        self.call(label or f"{kind}.{member}.put", lambda: setattr(obj, member, value), object_kind=kind,
                  member=member, access="put", value=value, unit=unit, source=source, ref=ref, **record)
        back = self.call(f"{kind}.{member}.get", lambda: getattr(obj, member), **record)
        back = tuple(back) if isinstance(back, list | tuple) else back
        if not _same(back, value):
            raise ReactionStepError(f"{record.get('name', kind)}.{member}: read back {back!r} after {value!r}")
        return back

    def hold(self) -> Any:
        self.last_hold = self.block.hold()
        self.held = True
        return self.last_hold

    def release(self) -> Any:
        self.held = False
        self.last_loop = None
        out = self.block.release()
        self.releases += 1
        if self.read_loop:
            reader = getattr(self.block, "loop_state", None)
            try:
                self.last_loop = reader() if callable(reader) else None
            except Exception as error:  # noqa: BLE001 - reads that raise read unknown (review of a1fc60b, finding 2)
                self.last_loop = {"error": f"loop_state() raised {type(error).__name__}: {error}"}
        return out

    def loop_whole(self) -> bool:
        return _loop_whole(self.last_loop, self.last_hold)

    def managers(self) -> tuple[Any, Any, Any]:
        bm = self.call("simulation_case.BasisManager.get", lambda: self.case.BasisManager)
        rpm = self.call("simulation_case.BasisManager.ReactionPackageManager.get", lambda: bm.ReactionPackageManager)
        package = self.call("basis_manager.FluidPackages.Item.get", lambda: bm.FluidPackages.Item(0))
        self.bm = bm
        return bm, rpm, package

    def start_change(self, bm: Any) -> None:
        self.call("basis_manager.StartBasisChange.call", lambda: bm.StartBasisChange())
        self.in_change = True

    def end_change(self, bm: Any) -> None:
        self.call("basis_manager.EndBasisChange.call", lambda: bm.EndBasisChange())
        self.in_change = False

    def undo(self) -> dict[str, Any]:
        done: dict[str, Any] = {}
        if self.in_change and self.bm is not None:
            try:
                self.end_change(self.bm)
                done["basis_change_ended"] = True
            except Exception as error:  # noqa: BLE001
                done["basis_change_ended"] = f"{type(error).__name__}: {error}"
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
        return self.call("collection.Item.get", lambda: fs.MaterialStreams.Item(name), name=name, collection="flowsheet.MaterialStreams")

    def state(self, name: str, order: Sequence[str], density: bool) -> dict[str, Any]:
        s = self.stream(name)
        out: dict[str, Any] = {
            "T_C": _known(self.call("material_stream.Temperature.GetValue.call", lambda: s.Temperature.GetValue("C"), name=name)),
            "P_kPa": _known(self.call("material_stream.Pressure.GetValue.call", lambda: s.Pressure.GetValue("kPa"), name=name)),
        }
        flows = self.call("material_stream.ComponentMolarFlowValue.get", lambda: s.ComponentMolarFlowValue, name=name)
        values = [_known(v) for v in (flows or ())]
        out["flows"] = dict(zip(order, values)) if len(values) == len(order) and None not in values else None
        if density:
            out["molar_density"] = _known(self.call("material_stream.MolarDensity.GetValue.call", lambda: s.MolarDensity.GetValue("kgmole/m3"), name=name))
        out["known"] = None not in (out["T_C"], out["P_kPa"]) and out["flows"] is not None and (not density or out["molar_density"] is not None)
        return out


def _set_name(unit_id: str) -> str:
    return f"{unit_id} kinetic set"


def run(
    block: Any,
    d0_record: Mapping[str, Any],
    reactions: Sequence[Reaction],
    params: Mapping[str, Any],
    *,
    limits: Sequence[Limit] = (),
    defaults: Mapping[str, Mapping[str, str]] | None = None,
    clock: Callable[[], float] = time.monotonic,
    mode: str = "build",
    max_passes: int | None = None,
) -> dict[str, Any]:
    begun = clock()
    record: dict[str, Any] = {"step": STEP, "params": dict(params) if isinstance(params, Mapping) else params,
                              "result": None, "ok": False, "seconds": 0.0, "error": None}
    rows = load_defaults() if defaults is None else defaults
    problems = check_params(params, d0_record, reactions, defaults=rows, mode=mode, max_passes=max_passes)
    called = {"mode": mode, "max_passes": max_passes}
    if problems:
        record["error"] = {"class": "refused", "problems": problems, "fatal": False, "case_changed": False, **called}
        record["seconds"] = round(clock() - begun, 6)
        return record
    io = _Steps(block)
    progress: dict[str, list[dict[str, Any]]] = {"passes": [], "trials": []}
    try:
        if mode == "closed_loop":
            cap = _passes_cap(rows) if max_passes is None else int(max_passes)
            record["result"] = _execute_closed_loop(io, d0_record, reactions, params, limits, rows, cap, progress,
                                                    clock=clock)
        else:
            record["result"] = _execute(io, d0_record, reactions, params, limits, rows, progress)
        record["ok"] = bool(record["result"]["met"])
    except Exception as error:  # noqa: BLE001 - recorded; the caller decides
        gone = _server_gone(error) or any(c.__name__ in SESSION_ERRORS for c in type(error).__mro__)
        undo = {} if gone else io.undo()
        if isinstance(error, ReactionStepError):
            record["error"] = {"class": "stop", "problems": list(error.problems)}
        else:
            record["error"] = {"class": type(error).__name__, "text": str(error)}
        record["error"].update(fatal=gone or any(v is not True for v in undo.values()), undo=undo, case_changed=io.writes > 0,
                               progress=progress, **called)
    record["seconds"] = round(clock() - begun, 6)
    return record


def _execute(
    io: _Steps, d0_record: Mapping[str, Any], reactions: Sequence[Reaction], params: Mapping[str, Any],
    limits: Sequence[Limit], rows: Mapping[str, Mapping[str, str]], progress: dict[str, list[dict[str, Any]]] | None = None,
) -> dict[str, Any]:
    unit_id, beds = _one_reactor(d0_record)
    laws = [build_law(r) for r in reactions]
    order = list(d0_record["component_order"])
    set_name = _set_name(unit_id)
    bed_params = params.get("beds") or {}
    budget = _budget(params, rows)
    ratio = _volume_ratio(rows)
    tol = _number(rows, "BED-SIZE-TOL-K")
    full = _number(rows, CONV_ROW)
    trace = _trace(rows)
    target = _target(limits, unit_id)
    density = any(law.basis == "concentration" for law in laws)
    bm, rpm, package = io.managers()
    components = _names(io.call("fluid_package.Components.Names.get", lambda: package.Components.Names))
    if components != order:
        raise ReactionStepError(f"the package lists the components {components}, not the D0 record's order {order}")
    if set_name in _names(io.call("reaction_package_manager.ReactionSets.Names.get", lambda: rpm.ReactionSets.Names)):
        raise ReactionStepError(
            f"the case already holds a reaction set named {set_name!r}: mode build makes its set once per case, so "
            "this call changed nothing, and the beds keep what the earlier build gave them. A reset to the part's "
            "last checkpoint takes the case back to that checkpoint: where it came before the earlier build, the "
            "set is gone after it, and one call of mode build, after any write the new build needs, builds it again "
            "with every bed value it gives. When a bed has a limit and solves at its given volume_m3, a search by "
            "trial starts there and, unless its exit already lies in the band next to the limit, tries other "
            "volumes (a larger trial_budget lets it try more); the bed ends at the trial whose exit comes nearest "
            "the limit without passing it (where its exit levels off short of the band, at the smallest volume "
            "tried whose exit lies within the tolerance of that one), or at the last trial when no trial stays "
            "within it. Without a limit, or when the bed does not solve at that volume, the bed keeps it."
        )
    present = _names(io.call("reaction_package_manager.Reactions.Names.get", lambda: rpm.Reactions.Names))
    clash = [law.reaction for law in laws if law.reaction in present]
    if clash:
        raise ReactionStepError(f"the case already holds reactions named {clash}")
    held, ops = {}, {}
    for bed in beds:
        op = ops[bed.name] = io.operation(bed.name)
        held[bed.name] = {
            "tubes": io.call("pfr.NumberOfTubes.get", lambda op=op: op.NumberOfTubes, name=bed.name),
            "void_fraction": io.call("pfr.VoidFraction.get", lambda op=op: op.VoidFraction, name=bed.name),
            "segments": io.call("pfr.NumberOfSegments.get", lambda op=op: op.NumberOfSegments, name=bed.name),
            "diameter_m": _read_or_unset(io, "pfr.TubeDiameterValue.get", lambda op=op: op.TubeDiameterValue, bed.name),
            "pressure_drop_kPa": _read_or_unset(io, "pfr.PressureDropValue.get", lambda op=op: op.PressureDropValue,
                                                bed.name),
        }
        if _known(held[bed.name]["void_fraction"]) != 1.0:
            raise ReactionStepError(f"{bed.name}: the void fraction reads {held[bed.name]['void_fraction']!r}, not 1: the law's volume is not the bed's")
    first, given_beds, previous_beds = _first_volumes(io, laws, beds, bed_params, order, density, trace)
    for bed in beds:
        wanted = (bed_params.get(bed.name) or {}).get("segments")
        if wanted is not None and not _same(held[bed.name]["segments"], wanted):
            io.put(ops[bed.name], "pfr", "NumberOfSegments", int(wanted), source="llm", ref=f"params.beds.{bed.name}.segments",
                   name=bed.name)
            io.block.wait_idle()
    io.hold()
    io.start_change(bm)
    io.writes += 1
    rset = io.call("reaction_package_manager.ReactionSets.Add.call", lambda: rpm.ReactionSets.Add(set_name), name=set_name)
    for law in laws:
        sheet = f"reactions.json:{law.reaction}"
        rxn = io.call("reaction_package_manager.Reactions.Add.call", lambda law=law: rpm.Reactions.Add(law.reaction, "kineticrxn"), name=law.reaction)
        for species in law.reactants:
            io.call("kinetic_reaction.Reactants.Add.call", lambda s=species: rxn.Reactants.Add(s), name=species)
        for member in LAW_MEMBERS[:3]:
            io.put(rxn, "kinetic_reaction", member, law.written()[member], source="answer", ref=sheet, name=law.reaction)
        io.call("reaction_set.ActiveReactions.Add.call", lambda law=law: rset.ActiveReactions.Add(law.reaction), name=law.reaction)
        if law.reaction not in _names(io.call("reaction_set.ActiveReactions.Names.get", lambda: rset.ActiveReactions.Names)):
            raise ReactionStepError(f"{law.reaction}: not active after ActiveReactions.Add")
        for member in LAW_MEMBERS[1:3]:
            again = io.call(f"kinetic_reaction.{member}.get", lambda m=member: getattr(rxn, m), name=law.reaction)
            if not _same(tuple(again or ()), law.written()[member]):
                io.put(rxn, "kinetic_reaction", member, law.written()[member], source="answer", ref=sheet, name=law.reaction)
        io.put(rxn, "kinetic_reaction", "Basis", law.basis_code, source="rule", ref="basis_from_the_unit_of_k0",
               label="kinetic_reaction.Basis.put" if law.basis_code == 2 else "kinetic_reaction.Basis.put.2", name=law.reaction)
        units = (
            str(io.call("kinetic_reaction.BasisUnits.get", lambda: rxn.BasisUnits, name=law.reaction)),
            str(io.call("kinetic_reaction.RateUnits.get", lambda: rxn.RateUnits, name=law.reaction)),
        )
        if units != (law.basis_units, law.rate_units):
            raise ReactionStepError(f"{law.reaction}: BasisUnits and RateUnits read {units}, not {(law.basis_units, law.rate_units)}")
        for member, value in law.arrhenius():
            io.put(rxn, "kinetic_reaction", member, value, source="answer", ref=sheet, name=law.reaction)
        io.put(rxn, "kinetic_reaction", "ReactionPhase", law.phase, source="rule", ref="gas_phase_from_the_regime", name=law.reaction)
    io.call("reaction_set.AssociateFluidPackage.call", lambda: rset.AssociateFluidPackage(package), name=set_name)
    io.end_change(bm)
    bm, rpm, package = io.managers()
    for label, fn in (
        ("fluid_package.ReactionPackage.ReactionSets.Names.get", lambda: package.ReactionPackage.ReactionSets.Names),
        ("reaction_package_manager.ReactionSets.Names.get", lambda: rpm.ReactionSets.Names),
    ):
        if set_name not in _names(io.call(label, fn)):
            raise ReactionStepError(f"after EndBasisChange the set {set_name!r} is not listed ({label})")
    geometry = {}
    for bed in beds:
        op = io.operation(bed.name)
        given = (bed_params.get(bed.name) or {}).get("volume_m3") is not None
        rule = PREVIOUS_VOLUME_RULE if bed.name in previous_beds else FIRST_VOLUME_RULE
        geometry[bed.name] = _geometry(io, op, bed, bed_params.get(bed.name) or {}, held[bed.name], first[bed.name], given, rows,
                                       rule)
        io.writes += 1
        io.call("pfr.ReactionSet.put", lambda op=op: setattr(op, "ReactionSet", rset), object_kind="pfr", member="ReactionSet",
                access="put", value=set_name, unit="", source="repair", ref="reaction_set_attach", name=bed.name)
        ref = io.call("pfr.ReactionSet.get", lambda op=op: op.ReactionSet, name=bed.name)
        if str(io.call("reaction_set.name.get", lambda: ref.name, name=bed.name)) != set_name:
            raise ReactionStepError(f"{bed.name}: the reaction set does not read back")
    timing = io.release()
    bm, rpm, package = io.managers()
    after = {}
    for law in laws:
        fresh = io.call("reaction_package_manager.Reactions.Item.get", lambda law=law: rpm.Reactions.Item(law.reaction), name=law.reaction)
        seen = {m: io.call(f"kinetic_reaction.{m}.get", lambda m=m: getattr(fresh, m), name=law.reaction) for m in LAW_MEMBERS}
        wrong = [m for m, v in seen.items() if not _same(tuple(v) if isinstance(v, list | tuple) else v, law.written()[m])]
        reactants = _names(io.call("kinetic_reaction.Reactants.Names.get", lambda: fresh.Reactants.Names, name=law.reaction))
        base = str(io.call("kinetic_reaction.BaseComponent.get", lambda: fresh.BaseComponent, name=law.reaction))
        units = (str(io.call("kinetic_reaction.BasisUnits.get", lambda: fresh.BasisUnits, name=law.reaction)),
                 str(io.call("kinetic_reaction.RateUnits.get", lambda: fresh.RateUnits, name=law.reaction)))
        if reactants != list(law.reactants):
            wrong.append(f"Reactants {reactants}")
        if base != law.base:
            wrong.append(f"BaseComponent {base!r}")
        if units != (law.basis_units, law.rate_units):
            wrong.append(f"units {units}")
        if wrong:
            raise ReactionStepError(f"{law.reaction}: after the release {wrong} do not read as written")
        after[law.reaction] = {**{m: (list(v) if isinstance(v, list | tuple) else v) for m, v in seen.items()},
                               "Reactants": reactants, "BaseComponent": base}
    for bed in beds:
        op = io.operation(bed.name)
        ref = io.call("pfr.ReactionSet.get", lambda op=op: op.ReactionSet, name=bed.name)
        if str(io.call("reaction_set.name.get", lambda: ref.name, name=bed.name)) != set_name:
            raise ReactionStepError(f"{bed.name}: after the release its reaction set does not read {set_name!r}")
    results = []
    reacted = False
    for i, bed in enumerate(beds):
        if i and bed.name not in given_beds:
            inlet = io.state(bed.inlet, order, density)
            if inlet["known"] and _no_reaction(inlet, laws, trace) != "none":
                first[bed.name] = first_volume(laws, inlet)
                geometry[bed.name] = _rewrite_volume(io, bed, geometry[bed.name], first[bed.name])
        results.append(_size(io, bed, laws, order, density, geometry[bed.name], target, tol, budget, held[bed.name],
                             full=full, sink=None if progress is None else progress["trials"], trace=trace,
                             reacted_before=reacted, most_length=ratio * geometry[bed.name]["length_m"]))
        reacted = reacted or _reacted(results[-1]["conversion"], full)
    return {
        "mode": "build",
        "set_name": set_name,
        "reactions": [asdict(law) for law in laws],
        "law_after_release": after,
        "first_release": timing,
        "target": None if target is None else asdict(target),
        "limits_not_applied": limits_not_applied(limits, unit_id),
        "beds": results,
        "met": bool(results) and all(r["met"] for r in results),
    }


def _execute_closed_loop(
    io: _Steps, d0_record: Mapping[str, Any], reactions: Sequence[Reaction], params: Mapping[str, Any],
    limits: Sequence[Limit], rows: Mapping[str, Mapping[str, str]], cap: int,
    progress: dict[str, list[dict[str, Any]]] | None = None, *, clock: Callable[[], float] = time.monotonic,
) -> dict[str, Any]:
    progress = {"passes": [], "trials": []} if progress is None else progress
    if params.get(GUARD_KEY) is True and not callable(getattr(io.block, "loop_state", None)):
        raise ReactionStepError(f"{GUARD_KEY}: the block gives no reads of the loop (loop_state()), so no trial can be "
                                "guarded on the whole loop; nothing is written")
    margin = _pass_time_margin(rows)
    time_left = _time_left(io)
    unit_id, beds = _one_reactor(d0_record)
    laws = [build_law(r) for r in reactions]
    order = list(d0_record["component_order"])
    set_name = _set_name(unit_id)
    budget = _budget(params, rows)
    ratio = _volume_ratio(rows)
    reference = params.get(REFERENCE_KEY) or {}
    guard = params.get(GUARD_KEY) is True
    ceilings = params.get(CEILING_KEY) or {}
    previous = params.get(PREVIOUS_KEY) or {}
    finest = 2.0 ** -_halvings(rows)
    floor = finest if guard else 0.0
    tol = _number(rows, "BED-SIZE-TOL-K")
    full = _number(rows, CONV_ROW)
    trace = _trace(rows)
    first_step = _first_step(rows)
    target = _target(limits, unit_id)
    density = any(law.basis == "concentration" for law in laws)
    bm, rpm, package = io.managers()
    if set_name not in _names(io.call("reaction_package_manager.ReactionSets.Names.get", lambda: rpm.ReactionSets.Names)):
        raise ReactionStepError(f"the case holds no reaction set named {set_name!r}: mode closed_loop sizes the beds "
                                "that mode build made")
    present = _names(io.call("reaction_package_manager.Reactions.Names.get", lambda: rpm.Reactions.Names))
    missing = [law.reaction for law in laws if law.reaction not in present]
    if missing:
        raise ReactionStepError(f"the case holds no reactions named {missing}: mode closed_loop sizes the beds that "
                                "mode build made")
    for bed in beds:
        op = io.operation(bed.name)
        ref = io.call("pfr.ReactionSet.get", lambda op=op: op.ReactionSet, name=bed.name)
        held_name = None if ref is None else str(io.call("reaction_set.name.get", lambda: ref.name, name=bed.name))
        if held_name != set_name:
            raise ReactionStepError(f"{bed.name}: its reaction set reads {held_name!r}, not {set_name!r}")
    io.read_loop = True
    passes: list[dict[str, Any]] = []
    last: dict[str, dict[str, Any]] = {}
    trials: dict[str, list[dict[str, Any]]] = {bed.name: [] for bed in beds}
    remembered: dict[str, list[tuple[float, int]]] = {bed.name: [] for bed in beds}
    start: dict[str, Any] = {}
    snapshot: list[dict[str, Any]] = []
    passes_end, time_stop, longest = "max_passes", None, 0.0
    bound: dict[str, dict[str, Any]] = {}
    fell, falls = False, 0
    ends_before = None
    for k in range(1, cap + 1):
        if k > 1 and time_left is not None:
            left = _seconds_left(time_left)
            if left is not None and left < margin * longest:
                passes_end = "time_left"
                time_stop = {"before_pass": k, "time_left_s": left, "longest_pass_s": longest, "margin": margin,
                             "needed_s": margin * longest}
                break
        began = clock()
        sized = []
        reacted = False
        released, quiet = io.releases, set()
        for bed in beds:
            op = io.operation(bed.name)
            held = {
                "tubes": io.call("pfr.NumberOfTubes.get", lambda op=op: op.NumberOfTubes, name=bed.name),
                "diameter_m": io.call("pfr.TubeDiameterValue.get", lambda op=op: op.TubeDiameterValue, name=bed.name),
                "length_m": io.call("pfr.TubeLengthValue.get", lambda op=op: op.TubeLengthValue, name=bed.name),
                "void_fraction": io.call("pfr.VoidFraction.get", lambda op=op: op.VoidFraction, name=bed.name),
            }
            D, N, L = _known(held["diameter_m"]), _known(held["tubes"]), _known(held["length_m"])
            if D is None or not D > 0 or N is None or N < 1 or N != int(N) or L is None or not L > 0:
                raise ReactionStepError(f"{bed.name}: diameter {held['diameter_m']!r}, tube count {held['tubes']!r} or "
                                        f"length {held['length_m']!r} does not allow a sizing")
            geom = {"diameter_m": D, "tubes": int(N), "area_m2": math.pi / 4.0 * D**2 * N, "length_m": L}
            start.setdefault(bed.name, L * geom["area_m2"])
            base = reference.get(bed.name)
            base = start[bed.name] if base is None else float(base)
            hold_as = LOOP_BOUND if bed.name in bound else LOOP_FELL if fell else None
            at = io.releases
            one = _size(io, bed, laws, order, density, geom, target, tol, budget, held, full=full,
                        sink=progress["trials"], tag={"pass": k}, trace=trace, reacted_before=reacted,
                        most_length=ratio * base / geom["area_m2"], levelled_end=True, first_step=first_step,
                        past=[length for length, _ in remembered[bed.name]], earlier=list(trials[bed.name]),
                        since=min(remembered[bed.name])[1] if remembered[bed.name] else None,
                        guard=guard, ceiling=ceilings.get(bed.name), floor=floor, previous=previous.get(bed.name),
                        no_write=hold_as, finest=finest)
            if io.releases == at:
                quiet.add(bed.name)
            if bed.name in bound:
                one.update(bound[bed.name])
            elif hold_as is None and one["search_end"] in (LOOP_BOUND, LOOP_FELL):
                falls += 1
                kept = (*GUARD_FIELDS, *(("walk",) if "walk" in one else ()))
                bound[bed.name] = {key: one[key] for key in kept}
                fell = one["search_end"] == LOOP_FELL
            if one["bound_lapsed"] is not None:
                remembered[bed.name] = []
            remembered[bed.name] += [(length, k) for length in _read_past(one["trials"], target)]
            reacted = reacted or _reacted(one["conversion"], full)
            trials[bed.name] += [{**t, "pass": k} for t in one["trials"]]
            last[bed.name] = one
            sized.append({**{key: v for key, v in one.items() if key != "trials"}, "trial_count": len(one["trials"])})
        snapshot, reacted = [], False
        for bed in beds:
            snapshot.append(_bed_now(io, bed, laws, order, target, tol, trace, reacted))
            reacted = reacted or _reacted(snapshot[-1]["conversion"], full)
        for b in snapshot:
            one = last[b["name"]]
            if (target is not None and not b["met"] and one["short_of_band"] not in (None, USED_UP) and b["solved"]
                    and (b["conversion"] or 0.0) > 0.0 and _short(b["outlet_temperature_C"], target, tol)
                    and abs(b["outlet_temperature_C"] - one["outlet_temperature_C"]) <= tol
                    and (b["conversion"] or 0.0) >= (one["conversion"] or 0.0) - (1.0 - full)):
                b["met"] = True
        for b in snapshot:
            if fell or b["name"] in bound:
                b["met"] = False
        off = [b["name"] for b in snapshot if target is not None and (fell or b["name"] in bound or not (b["met"] or (
            b["solved"] and _within(b["outlet_temperature_C"], target, tol) and b["conversion"] is not None)))]
        if fell:
            for s in sized:
                s["met"], s["short_of_band"] = False, None
        passes.append({
            "pass": k, "beds": sized, "trials": sum(s["trial_count"] for s in sized),
            "releases": io.releases - released, "off": off,
            "after": [{key: b[key] for key in ("name", "volume_m3", "outlet_temperature_C", "solved", "met")} for b in snapshot],
        })
        progress["passes"].append(passes[-1])
        longest = max(longest, clock() - began)
        if fell:
            passes_end = LOOP_FELL
            break
        if not off:
            passes_end = "settled"
            break
        if all(s["search_end"] in (NO_BASE, FIRST_BASE_ABSENT) for s in sized):
            passes_end = "no_base_component"
            break
        if io.releases == released:
            passes_end = "no_bed_moved"
            break
        stood = all(s["volume_m3"] is not None and s["first_volume_m3"]
                    and abs(s["volume_m3"] - s["first_volume_m3"]) <= READ_BACK_REL_TOL * s["first_volume_m3"]
                    for s in sized)
        unsearched = [s["name"] for s, b in zip(sized, snapshot)
                      if s["name"] in off and s["name"] not in bound
                      and (s["name"] in quiet or _moved_since(b, last[s["name"]], tol, target, full))]
        ends = [s["search_end"] for s in sized]
        if stood and (not unsearched or ends == ends_before) and io.loop_whole():
            passes_end = "no_bed_moved"
            break
        ends_before = ends if stood and unsearched else None
    out = [{**b, "sizing_met": last[b["name"]]["met"] and not fell, "start_volume_m3": start[b["name"]],
            "trials": trials[b["name"]], "search_end": last[b["name"]]["search_end"],
            "trial_budget": last[b["name"]]["trial_budget"],
            "short_of_band": None if fell else last[b["name"]]["short_of_band"],
            "volume_cap_m3": last[b["name"]]["volume_cap_m3"],
            BOUND_GAP_KEY: last[b["name"]].get(BOUND_GAP_KEY),
            **({"walk": last[b["name"]]["walk"]} if "walk" in last[b["name"]] else {}),
            **({key: last[b["name"]][key] for key in GUARD_FIELDS} if guard else {})}
           for b in snapshot]
    result = {
        "mode": "closed_loop",
        "set_name": set_name,
        "target": None if target is None else asdict(target),
        "limits_not_applied": limits_not_applied(limits, unit_id),
        "band_K": 2 * tol,
        "max_passes": cap,
        "passes": passes,
        "passes_end": passes_end,
        "time_stop": time_stop,
        "settled": not passes[-1]["off"],
        "beds": out,
        "sizings_met": bool(out) and all(b["sizing_met"] for b in out),
        "met": bool(out) and all(b["met"] for b in out),
    }
    if guard:
        result["loop"] = {"guard": True, "end": LOOP_FELL if fell else "whole", "falls": falls, "falls_max": len(beds),
                          "write_backs": falls, "halvings_max": _halvings(rows), "ceiling_floor_doublings": floor,
                          "at_end": io.last_loop}
    return result


def _target(limits: Sequence[Limit], unit_id: str) -> Limit | None:
    found = [x for x in limits if x.quantity == "temperature" and x.unit_label == unit_id]
    if len(found) > 1:
        raise ReactionStepError(f"{unit_id}: more than one temperature limit: which one sizes the beds?")
    if found and found[0].unit != "C":
        raise ReactionStepError(f"{found[0].id}: a temperature limit in {found[0].unit!r}; the step reads C")
    return found[0] if found else None


def limits_not_applied(limits: Sequence[Limit], unit_id: str) -> list[dict[str, Any]]:
    out = []
    for x in limits:
        if x.quantity == "temperature" and x.unit_label == unit_id:
            continue
        why = (f"a limit on another unit: this call sizes the beds of {unit_id}" if x.unit_label != unit_id
               else f"a {x.quantity} limit: the step applies the temperature limit alone")
        out.append({"id": x.id, "unit_label": x.unit_label, "quantity": x.quantity, "bound": x.bound, "why": why})
    return out


def _first_volumes(io: _Steps, laws, beds, bed_params, order, density,
                   trace: float) -> tuple[dict[str, float], set[str], set[str]]:
    out: dict[str, float] = {}
    given_beds: set[str] = set()
    previous_beds: set[str] = set()
    previous = None
    for i, bed in enumerate(beds):
        given = (bed_params.get(bed.name) or {}).get("volume_m3")
        if given is not None:
            out[bed.name] = float(given)
            given_beds.add(bed.name)
        elif i == 0:
            inlet = io.state(bed.inlet, order, density)
            if not inlet["known"]:
                raise ReactionStepError(f"{bed.name}: its inlet {bed.inlet!r} is not known after the open-loop release")
            if _no_reaction(inlet, laws, trace) == "none":
                total = sum(inlet["flows"].values())
                fractions = {c: (inlet["flows"].get(c) or 0.0) / total for c in dict.fromkeys(law.base for law in laws)}
                raise ReactionStepError(
                    f"{NO_BASE}: the inlet {bed.inlet!r} of the reactor's first bed {bed.name} holds at most a trace of "
                    f"each reaction's base component (mole fractions {fractions}; a trace is at most {trace}, the row "
                    f"{TRACE_ROW} of step_defaults.csv), so no reaction can run in that bed, and the step meets no "
                    "reactor whose first bed holds none of it: the step wrote nothing, made no reaction set and sized "
                    "no bed. Which stream brings the base component to the reactor?")
            out[bed.name] = first_volume(laws, inlet)
        else:
            out[bed.name] = previous
            previous_beds.add(bed.name)
        previous = out[bed.name]
    return out, given_beds, previous_beds


def _geometry(io: _Steps, op: Any, bed: Bed, values: Mapping[str, Any], held: Mapping[str, Any], volume: float,
              given: bool, rows: Mapping[str, Mapping[str, str]] | None = None,
              rule: str = FIRST_VOLUME_RULE) -> dict[str, Any]:
    chosen: dict[str, float | None] = {}
    for key, member, unit, row in (("pressure_drop_kPa", "PressureDropValue", "kPa", "PFR-PRESSURE-DROP"),
                                   ("diameter_m", "TubeDiameterValue", "m", "PFR-DIAMETER")):
        if values.get(key) is not None:
            chosen[key] = float(values[key])
            io.put(op, "pfr", member, chosen[key], source="llm", ref=f"params.beds.{bed.name}.{key}", unit=unit, name=bed.name)
        elif _known(held[key]) is not None:
            chosen[key] = _known(held[key])
        elif rows is not None and (rows.get(row) or {}).get("value", "") != "":
            chosen[key] = float(rows[row]["value"])
            io.put(op, "pfr", member, chosen[key], source="DEFAULT", ref=f"step_defaults.csv:{row}", unit=unit, name=bed.name)
        else:
            chosen[key] = None
    diameter = chosen["diameter_m"]
    tubes = _known(held["tubes"])
    if diameter is None or not diameter > 0 or tubes is None or tubes < 1 or tubes != int(tubes):
        raise ReactionStepError(f"{bed.name}: diameter {held['diameter_m']!r} or tube count {held['tubes']!r} does not allow a length")
    area = math.pi / 4.0 * diameter**2 * tubes
    source, ref = ("llm", f"params.beds.{bed.name}.volume_m3") if given else ("rule", rule)
    io.put(op, "pfr", "TubeLengthValue", volume / area, source=source, ref=ref, unit="m", name=bed.name)
    return {"diameter_m": diameter, "tubes": int(tubes), "area_m2": area, "length_m": volume / area}


def _rewrite_volume(io: _Steps, bed: Bed, geom: dict[str, Any], volume: float) -> dict[str, Any]:
    op = io.operation(bed.name)
    io.hold()
    io.put(op, "pfr", "TubeLengthValue", volume / geom["area_m2"], source="rule", ref=FIRST_VOLUME_RULE, unit="m", name=bed.name)
    io.release()
    return {**geom, "length_m": volume / geom["area_m2"]}


def _read_bed(io: _Steps, bed: Bed, order) -> dict[str, Any]:
    inlet = io.state(bed.inlet, order, False)
    outlet = io.state(bed.outlet, order, False)
    s = io.stream(bed.outlet)
    known = bool(io.call("real_variable.IsKnown.get", lambda: s.MolarFlow.IsKnown, name=bed.outlet, variable="MolarFlow"))
    return {"inlet": inlet, "outlet": outlet, "known": known and outlet["known"] and inlet["known"]}


def _within(T: float | None, target: Limit | None, tol: float) -> bool:
    if target is None:
        return True
    if T is None:
        return False
    sign = 1.0 if target.bound == "max" else -1.0
    return sign * (T - target.value) <= 0 and abs(T - target.value) <= 2 * tol


def _short(T: float | None, target: Limit, tol: float) -> bool:
    sign = 1.0 if target.bound == "max" else -1.0
    return T is not None and sign * (T - target.value) < -2 * tol


def _why_short(inside: Sequence[Mapping[str, Any]], best: Mapping[str, Any], end: str, sign: float, tol: float,
               full: float, target: Limit, inlet_of: Mapping[int, float | None]) -> str | None:
    def gap(t: Mapping[str, Any]) -> float:
        return sign * (best["outlet_temperature_C"] - t["outlet_temperature_C"])

    placed = sorted((t for t in inside if t["length_m"] is not None), key=lambda t: t["length_m"])
    near = [t for t in placed if gap(t) <= tol]
    if not near:
        return None
    first = near[0]["length_m"]
    after = [t for t in placed if t["length_m"] > first]
    if len(after) < 2 or any(gap(t) > tol for t in after):
        return None
    if any((t.get("conversion") or 0.0) >= full for t in inside):
        return "base_component_converted"
    if best is placed[0]:
        return _why_flat(placed, sign, tol, full, target, inlet_of)
    if end == "two_steps_no_closer":
        return "exit_no_closer"
    if end in ("trial_budget_used", VOLUME_CAP, EXIT_LEVELLED):
        a, b, c = placed[-3:]
        last = sign * (c["outlet_temperature_C"] - b["outlet_temperature_C"])
        before = sign * (b["outlet_temperature_C"] - a["outlet_temperature_C"])
        slowed = last <= before + STEP_TIE_REL * tol
        if c["length_m"] >= 4.0 * a["length_m"] * (1.0 - READ_BACK_REL_TOL) and slowed:
            return "exit_levelling_off"
    return None


def _why_flat(placed: Sequence[Mapping[str, Any]], sign: float, tol: float, full: float, target: Limit,
              inlet_of: Mapping[int, float | None]) -> str | None:
    if len(placed) < 3:
        return None
    three = placed[-3:]
    conversions = [t.get("conversion") for t in three]
    inlets = [inlet_of.get(id(t)) for t in three]
    if any(x is None or x < 1.0 - full for x in conversions) or any(t_in is None for t_in in inlets):
        return None
    rises = [sign * (t["outlet_temperature_C"] - t_in) for t, t_in in zip(three, inlets)]
    if min(rises) < 0.0:
        return None
    a, b, c = three
    x_a, x_b, x_c = conversions
    noise = (1.0 - full) / 10.0
    slowed = x_c - x_b <= x_b - x_a + noise
    plateau = abs(x_c - x_b) <= 1.0 - full
    if c["length_m"] >= 4.0 * a["length_m"] * (1.0 - READ_BACK_REL_TOL) and slowed and plateau:
        return "conversion_levelling_off"
    if min(rises) > 0.0:
        at_full = [t_in + (t["outlet_temperature_C"] - t_in) / x for t, t_in, x in zip(three, inlets, conversions)]
        if max(at_full) - min(at_full) <= tol and all(_short(e, target, tol) for e in at_full):
            return "short_at_full_conversion"
    return None


def _met(solved: bool, conversion: float | None, T: float | None, target: Limit | None, tol: float) -> bool:
    return bool(solved) and (conversion or 0.0) > 0.0 and _within(T, target, tol)


def _moved_since(now: Mapping[str, Any], sized: Mapping[str, Any], tol: float, target: Limit | None = None,
                 full: float | None = None) -> bool:
    if not now.get("solved") or not sized.get("solved"):
        return True
    rows = sized.get("trials") or []
    length = rows[-1]["length_m"] if rows else None
    before = [t for t in rows[:-1] if length is not None and t["known"] and t.get("loop_whole") is not False
              and t["length_m"] is not None and abs(t["length_m"] - length) <= READ_BACK_REL_TOL * length]
    a = now.get("outlet_temperature_C")
    reads = [sized.get("outlet_temperature_C")] + [t["outlet_temperature_C"] for t in before[-1:]]
    if a is None or any(b is None or abs(a - b) > tol for b in reads):
        return True
    if target is not None and _short(a, target, tol) != _short(sized.get("outlet_temperature_C"), target, tol):
        return True
    return full is not None and abs((now.get("conversion") or 0.0) - (sized.get("conversion") or 0.0)) > 1.0 - full


def _bed_now(io: _Steps, bed: Bed, laws: Sequence[Law], order, target: Limit | None, tol: float,
             trace: float | None = None, reacted_before: bool = False) -> dict[str, Any]:
    if trace is None:
        trace = _trace(load_defaults())
    op = io.operation(bed.name)
    read = _read_bed(io, bed, order)
    tubes = _known(io.call("pfr.NumberOfTubes.get", lambda: op.NumberOfTubes, name=bed.name))
    diameter = _known(io.call("pfr.TubeDiameterValue.get", lambda: op.TubeDiameterValue, name=bed.name))
    length = _known(io.call("pfr.TubeLengthValue.get", lambda: op.TubeLengthValue, name=bed.name))
    void = _known(io.call("pfr.VoidFraction.get", lambda: op.VoidFraction, name=bed.name))
    volume = None if None in (tubes, diameter, length) else math.pi / 4.0 * diameter**2 * length * tubes
    conversion = _conversion(read, laws, trace)
    solved = bool(read["known"])
    T = read["outlet"]["T_C"]
    kind = _no_reaction(read["inlet"], laws, trace)
    if kind == "none":
        sign = 1.0 if target is None or target.bound == "max" else -1.0
        met = reacted_before and solved and (target is None or (T is not None and sign * (T - target.value) <= 0))
    else:
        met = kind is None and _met(solved, conversion, T, target, tol)
    return {"name": bed.name, "inlet": bed.inlet, "outlet": bed.outlet, "solved": solved,
            "met": met, "volume_m3": volume, "diameter_m": diameter,
            "tubes": tubes, "void_fraction": void, "outlet_temperature_C": T, "conversion": conversion}


def _levelled_at_start(trials: Sequence[Mapping[str, Any]], target: Limit, sign: float, tol: float, full: float,
                       inlets: Sequence[float | None], closer: bool = True, every_converted: bool = False) -> bool:
    known = [t for t in trials if t["known"] and t["length_m"] is not None]
    if len(known) < 3 or not all(_short(t["outlet_temperature_C"], target, tol) for t in known):
        return False
    best = max(known, key=lambda t: sign * t["outlet_temperature_C"])
    inlet_of = {id(t): t_in for t, t_in in zip(trials, inlets)}
    why = _why_short(known, best, EXIT_LEVELLED, sign, tol, full, target, inlet_of)
    if why == "base_component_converted":
        placed = sorted(known, key=lambda t: t["length_m"])
        first = next(t for t in placed if sign * (best["outlet_temperature_C"] - t["outlet_temperature_C"]) <= tol)
        rise = sign * (best["outlet_temperature_C"] - first["outlet_temperature_C"])
        span = math.log2(placed[-1]["length_m"] / first["length_m"])
        return rise <= tol * span + STEP_TIE_REL * tol or every_converted
    if why != "exit_levelling_off" or not closer or len(trials) < 4 or len(known) < len(trials):
        return False

    def gap(t: Mapping[str, Any]) -> float:
        return sign * (best["outlet_temperature_C"] - t["outlet_temperature_C"])

    placed = sorted(trials, key=lambda t: t["length_m"])
    if [t for t in placed if gap(t) <= tol][0] is not trials[0]:
        return False
    if any(y["length_m"] < 2.0 * x["length_m"] * (1.0 - READ_BACK_REL_TOL) for x, y in zip(placed[-4:-1], placed[-3:])):
        return False
    s1, s2, s3 = (sign * (y["outlet_temperature_C"] - x["outlet_temperature_C"])
                  for x, y in zip(placed[-4:-1], placed[-3:]))
    if not (0.0 < s3 < s2 < s1 and s3 * s1 <= s2 * s2):
        return False
    r = s3 / s2
    return gap(trials[0]) + s3 * r / (1.0 - r) <= tol


class _Fell(Exception):
    pass


GUARD_FIELDS = ("fell_at", "restored", "last_whole_length_m", "move_ceiling_doublings", "loop_reads")


def _size(io: _Steps, bed: Bed, laws, order, density, geom, target: Limit | None, tol: float, budget: int,
          held: Mapping[str, Any], *, full: float | None = None, sink: list[dict[str, Any]] | None = None,
          tag: Mapping[str, Any] | None = None, trace: float | None = None, reacted_before: bool = False,
          most_length: float | None = None, levelled_end: bool = False, first_step: float | None = None,
          past: Sequence[float] = (), earlier: Sequence[Mapping[str, Any]] | None = None,
          since: int | None = None, guard: bool = False, ceiling: float | None = None, floor: float = 0.0,
          previous: Mapping[str, Any] | None = None, no_write: str | None = None,
          finest: float | None = None) -> dict[str, Any]:
    if full is None:
        full = _number(load_defaults(), CONV_ROW)
    if trace is None:
        trace = _trace(load_defaults())
    op = io.operation(bed.name)
    trials: list[dict[str, Any]] = []
    inlets: list[float | None] = []
    held_in: list[Mapping[str, Any]] = []
    reads: list[Mapping[str, Any]] = []
    loops: list[Any] = []
    sign = 1.0 if target is None or target.bound == "max" else -1.0
    gap: dict[str, Any] = {}
    fall: dict[str, Any] = {"fell_at": None, "restored": None, "last_whole_length_m": None,
                            "move_ceiling_doublings": ceiling, "loop_reads": None}

    def write(length: float | None, walk_step: int | None = None) -> float | None:
        state, whole = None, None
        if length is not None:
            number = io.hold()
            io.put(op, "pfr", "TubeLengthValue", length, source="rule", ref="bed_sizing_by_trial", unit="m", name=bed.name)
            io.release()
            if guard:
                state = io.last_loop
                whole = _loop_whole(state, number)
        read = _read_bed(io, bed, order)
        current = _known(io.call("pfr.TubeLengthValue.get", lambda: op.TubeLengthValue, name=bed.name))
        row = {"length_m": current, "volume_m3": None if current is None else current * geom["area_m2"],
               "outlet_temperature_C": read["outlet"]["T_C"], "known": read["known"]}
        conversion = _conversion(read, laws, trace)
        if conversion is not None:
            row["conversion"] = conversion
        if whole is not None:
            row["loop_whole"] = whole
        if walk_step is not None:
            row["walk_step"] = walk_step
        trials.append(row)
        inlets.append(read["inlet"]["T_C"])
        held_in.append(read["inlet"])
        reads.append(read)
        loops.append(state)
        if sink is not None:
            sink.append({"bed": bed.name, **(tag or {}), **row})
        if not read["known"] or target is None:
            return None
        return sign * (read["outlet"]["T_C"] - (target.value - sign * tol))

    def trial(length: float | None, walk_step: int | None = None) -> float | None:
        f = write(length, walk_step)
        if trials[-1].get("loop_whole") is False:
            raise _Fell
        return f

    def fall_back(before: str | None) -> str:
        fallen, prior = trials[-1], trials[-2]
        gone = fallen["length_m"]
        whole = [t for t in trials[:-1]
                 if t["known"] and t["length_m"] is not None and t.get("loop_whole") is not False
                 and (gone is None or abs(t["length_m"] - gone) > READ_BACK_REL_TOL * gone)]
        inside = [t for t in whole if sign * (t["outlet_temperature_C"] - target.value) <= 0.0]
        back = (inside or whole)[-1]["length_m"] if whole else prior["length_m"]
        move = (abs(math.log2(fallen["length_m"] / prior["length_m"]))
                if fallen["length_m"] and prior["length_m"] else None)
        given = 1.0 if ceiling is None else ceiling
        fall.update(fell_at={"pass": (tag or {}).get("pass"), "trial": len(trials) - 1, "length_m": fallen["length_m"],
                             "move_doublings": move, "search_end": before},
                    last_whole_length_m=back,
                    move_ceiling_doublings=max(floor, (given if move is None else min(move, given)) / 2.0))
        fell_state = loops[-1]
        write(back)
        fall.update(restored=trials[-1].get("loop_whole") is True,
                    loop_reads={"fell": fell_state, "after_write_back": loops[-1]})
        return LOOP_BOUND if fall["restored"] else LOOP_FELL

    walked: dict[str, Any] | None = None

    def keep(length: float) -> None:
        nonlocal walked
        here = trials[-1]["length_m"]
        span = abs(math.log2(length / here)) if ceiling is not None and length and here else 0.0
        if ceiling is None or span <= ceiling * (1.0 + READ_BACK_REL_TOL):
            trial(length)
            return
        steps = math.ceil(span / ceiling - READ_BACK_REL_TOL)
        move = span / steps
        towards = 1.0 if length > here else -1.0
        walked = {"kept_length_m": length, "steps": 0, "reached": False}
        for n in range(1, steps + 1):
            walked["steps"] = n
            trial(length if n == steps else here * 2.0 ** (towards * n * move), walk_step=n)
        walked["reached"] = True

    f0 = trial(None)
    kind = _no_reaction(held_in[0], laws, trace)
    lapsed, why_held = None, None
    if no_write is not None:
        end = no_write
    elif kind == "none":
        end = USED_UP if reacted_before else NO_BASE
    elif kind == "first_absent":
        end = FIRST_BASE_ABSENT
    elif target is None:
        end = "no_limit"
    elif f0 is None:
        end = "unknown_at_start"
    elif (why_held := _held(previous, trials[0], inlets[0], target, tol, full)) is not None:
        end = HELD_SHORT
    elif (levelled_end and _short(trials[0]["outlet_temperature_C"], target, tol) and _short(inlets[0], target, tol)
          and _all_converted(reads[0], laws, trace, full)):
        end = CONVERTED_AT_START
    else:
        if earlier is not None and past:
            lapsed = _bound_lapse(earlier, trials[0], sign, tol, since, limit=target.value)
            past = () if lapsed is not None else past

        def levelled_now(closer: bool) -> bool:
            latest = next((r for r in reversed(reads) if r["known"]), None)
            every = latest is not None and _all_converted(latest, laws, trace, full)
            return _levelled_at_start(trials, target, sign, tol, full, inlets, closer, every)

        try:
            end = _search(trial, geom["length_m"], f0, tol, budget, most=most_length,
                          levelled=levelled_now if levelled_end else None, first_step=first_step, past=past,
                          ceiling=ceiling, finest=finest, ended=gap)
        except _Fell:
            end = fall_back(None)
    usable = [t for t in trials if t["known"]]
    why, levelled = None, None
    if end == CONVERTED_AT_START:
        why, levelled = "base_component_converted", trials[0]["outlet_temperature_C"]
    elif end == HELD_SHORT:
        why, levelled = why_held, previous["outlet_temperature_C"]
    elif end not in NO_SEARCH and end not in (LOOP_BOUND, LOOP_FELL) and target is not None and usable:
        inside = [t for t in usable if sign * (t["outlet_temperature_C"] - target.value) <= 0]
        best = max(inside, key=lambda t: sign * t["outlet_temperature_C"]) if inside else None
        if best is not None and all(_short(t["outlet_temperature_C"], target, tol) for t in usable):
            inlet_of = {id(t): t_in for t, t_in in zip(trials, inlets)}
            why = _why_short(inside, best, end, sign, tol, full, target, inlet_of)
            if why is not None:
                levelled = best["outlet_temperature_C"]
                near = [t for t in inside if t["length_m"] is not None
                        and sign * (best["outlet_temperature_C"] - t["outlet_temperature_C"]) <= tol]
                best = min(near, key=lambda t: t["length_m"]) if near else best
        if best is not None and best is not trials[-1]:
            try:
                keep(best["length_m"])
            except _Fell:
                end = fall_back(end)
    last = trials[-1]
    solved = bool(last["known"])
    met = _met(solved, last.get("conversion"), last["outlet_temperature_C"], target, tol)
    short_of_band = None
    if end in (LOOP_BOUND, LOOP_FELL):
        met = False
    elif end in NO_SEARCH:
        T = last["outlet_temperature_C"]
        met = end == USED_UP and solved and (target is None or (T is not None and sign * (T - target.value) <= 0))
        short_of_band = USED_UP if met and target is not None and _short(T, target, tol) else None
    elif target is not None and solved and _within(last["outlet_temperature_C"], target, tol):
        end = "in_band"
    elif (why is not None and solved and (last.get("conversion") or 0.0) > 0.0
          and (walked is None or walked["reached"])
          and _short(last["outlet_temperature_C"], target, tol) and abs(last["outlet_temperature_C"] - levelled) <= tol
          and _short(inlets[-1], target, tol)):
        met, short_of_band = True, why
    tubes = _known(io.call("pfr.NumberOfTubes.get", lambda: op.NumberOfTubes, name=bed.name))
    diameter = _known(io.call("pfr.TubeDiameterValue.get", lambda: op.TubeDiameterValue, name=bed.name))
    length = _known(io.call("pfr.TubeLengthValue.get", lambda: op.TubeLengthValue, name=bed.name))
    void = _known(io.call("pfr.VoidFraction.get", lambda: op.VoidFraction, name=bed.name))
    volume = None if None in (tubes, diameter, length) else math.pi / 4.0 * diameter**2 * length * tubes
    return {
        "name": bed.name, "inlet": bed.inlet, "outlet": bed.outlet, "solved": solved, "met": met,
        "volume_m3": volume, "diameter_m": diameter, "tubes": tubes, "void_fraction": void,
        "outlet_temperature_C": last["outlet_temperature_C"], "conversion": last.get("conversion"),
        "first_volume_m3": geom["length_m"] * geom["area_m2"], "trials": trials,
        "volume_cap_m3": None if most_length is None else most_length * geom["area_m2"],
        "hysys_read_at_start": {k: (v if isinstance(v, int | float | str) or v is None else str(v)) for k, v in held.items()},
        "search_end": end,
        "short_of_band": short_of_band,
        "trial_budget": budget,
        **({"bound_lapsed": lapsed} if earlier is not None else {}),
        **({BOUND_GAP_KEY: gap.get(BOUND_GAP_KEY) if end == PAST_LIMIT_BOUND else None} if earlier is not None else {}),
        **({"walk": walked} if ceiling is not None else {}),
        **(fall if guard else {}),
    }


def _search(trial: Callable[[float | None], float | None], start: float, f_start: float, tol: float, budget: int,
            *, most: float | None = None, levelled: Callable[[bool], bool] | None = None,
            first_step: float | None = None, past: Sequence[float] = (), ceiling: float | None = None,
            finest: float | None = None, ended: dict[str, Any] | None = None) -> str:
    lo, f_lo, used = start, f_start, 0
    hi, f_hi = None, None
    up = f_lo < 0
    step = 2.0 if up else 0.5
    cap = None
    away = 0
    bound = min(past) if first_step is not None and up and past else None
    if bound is not None and finest is None:
        finest = 2.0 ** -_halvings(load_defaults())
    reach, prev, f_best = first_step, None, f_lo
    by_travel = ceiling is not None and ceiling < 1.0 - READ_BACK_REL_TOL
    travel, f_mark = 0.0, f_lo

    def ahead() -> float:
        if first_step is None:
            return lo * step
        size = reach
        if prev is not None:
            span = math.log2(lo / prev[0])
            slope = (f_lo - prev[1]) / span if span != 0.0 else 0.0
            if slope != 0.0 and math.isfinite(slope):
                want = -f_lo / slope
                if math.isfinite(want) and want != 0.0 and (want > 0.0) == up:
                    size = min(abs(want), reach)
        if ceiling is not None:
            size = min(size, ceiling)
        return lo * 2.0 ** (size if up else -size)

    def bounded(x: float) -> float | None:
        if cap is not None and (x >= cap if up else x <= cap):
            x = (lo + cap) / 2.0
        if bound is not None and x >= bound * (1.0 - READ_BACK_REL_TOL):
            gap = math.log2(bound / lo)
            if gap <= finest * (1.0 + READ_BACK_REL_TOL):
                if ended is not None:
                    ended[BOUND_GAP_KEY] = gap
                return None
            x = math.sqrt(lo * bound)
            if x >= bound * (1.0 - READ_BACK_REL_TOL):
                if ended is not None:
                    ended[BOUND_GAP_KEY] = gap
                return None
        if ceiling is not None:
            x = min(max(x, lo * 2.0 ** -ceiling), lo * 2.0 ** ceiling)
        return x

    while used < budget and abs(f_lo) > tol:
        x = bounded(ahead())
        if x is None:
            return PAST_LIMIT_BOUND
        if most is not None and up and x > most * (1.0 + READ_BACK_REL_TOL):
            return VOLUME_CAP
        f = trial(x)
        used += 1
        if f is None:
            cap = x
            continue
        if first_step is not None and abs(f) <= tol:
            return "in_band"
        if (f < 0) == (f_lo < 0):
            doubling = False
            if first_step is None:
                away = away + 1 if abs(f) >= abs(f_lo) else 0
            else:
                doubling = abs(math.log2(x / lo)) >= 1.0 - READ_BACK_REL_TOL
                gain = f - f_best if up else f_best - f
                if by_travel:
                    travel += abs(math.log2(x / lo))
                    doubling = travel >= 1.0 - READ_BACK_REL_TOL
                    gain = f - f_mark if up else f_mark - f
                if doubling:
                    away = 0 if gain > tol else away + 1
                f_best = max(f_best, f) if up else min(f_best, f)
                if by_travel and doubling:
                    travel, f_mark = 0.0, f_best
                prev, reach = (lo, f_lo), min(2.0 * reach, 1.0)
            lo, f_lo = x, f
            if levelled is not None and up and levelled(away == 0 and (doubling or first_step is None)):
                return EXIT_LEVELLED
            if away >= 2:
                return "two_steps_no_closer"
            continue
        hi, f_hi = x, f
        break
    if hi is None:
        if abs(f_lo) <= tol:
            return "in_band"
        x = bounded(ahead())
        if x is None:
            return PAST_LIMIT_BOUND
        if most is not None and up and x > most * (1.0 + READ_BACK_REL_TOL):
            return VOLUME_CAP
        return "trial_budget_used"
    g_lo, g_hi, side = f_lo, f_hi, 0
    while used < budget:
        x = (lo * g_hi - hi * g_lo) / (g_hi - g_lo)
        f = trial(x)
        used += 1
        if f is None:
            x = (lo + x) / 2.0
            f = trial(x)
            used += 1
            if f is None:
                return "unknown_twice"
        if abs(f) <= tol:
            return "in_band"
        if (f < 0) == (g_hi < 0):
            hi, g_hi = x, f
            if side == 1:
                g_lo /= 2.0
            side = 1
        else:
            lo, g_lo = x, f
            if side == -1:
                g_hi /= 2.0
            side = -1
    return "trial_budget_used"
