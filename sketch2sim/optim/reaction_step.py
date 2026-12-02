"""The reaction step of the build stage (STRUCTURE.md, section 8).

One reaction set is built from the user's kinetics inside one basis change, under a new
name made from the reactor's unit id. It is attached to every plug-flow bed of that
reactor. Each bed's volume is written through its tube length. After the release the
beds are read, and each bed is sized by trial towards the bed-exit temperature limit of
the user sheet: one trial is hold, write the length, release, read.

The step holds no write of its own: every COM call goes through the door's block,
``block.call(label, fn, record)``, with the registry id of the member as its label, and
the solver is held and released only through ``block.hold()`` and ``block.release()``.
It reads only what the caller passes: the D0 record, the reactions and limits of
``reactions.json`` (:func:`read_reactions`) and the parameters (:func:`check_params`).
A value the step cannot convert by a named rule is a named stop with a question.
"""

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
"""The session's errors (``sketch2sim.optim.hysys``), told by name so that the step
imports nothing of the session: after one of them the case is gone (``fatal``)."""

FORMAT = "s2s-reactions-1"
STEP = "reaction"
R_GAS = 8.314462618
"""The molar gas constant in kJ/(kmol K), which is also kPa m3/(kmol K) (CODATA 2018)."""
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


class ReactionStepError(ValueError):
    """A named stop of the step: each problem says what is missing or cannot be
    converted, as a question for the user or the agent."""

    def __init__(self, problems: str | Sequence[str]) -> None:
        self.problems = (problems,) if isinstance(problems, str) else tuple(problems)
        super().__init__("; ".join(self.problems))


# -- the user sheet: reactions.json ---------------------------------------------------------


@dataclass(frozen=True)
class Limit:
    id: str
    quantity: str
    unit_label: str
    bound: str
    value: float
    unit: str


def read_reactions(path: str | Path) -> tuple[tuple[Reaction, ...], tuple[Limit, ...]]:
    """Read ``reactions.json`` (format ``s2s-reactions-1``, USER_SHEET.md 2.2): each entry
    of ``reactions`` checked with ``design_basis.Reaction``; the ``limits``."""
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


# -- named unit rules -------------------------------------------------------------------------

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
"""Activation energy to kJ/kmol: the thermochemical calorie is 4.184 J exactly."""
_TOKEN = re.compile(r"^([A-Za-z]+)(?:\^|\*\*)?(-?\d+(?:\.\d+)?)?$")


def _dimensions(unit: str) -> tuple[tuple[float, float, float, float], float]:
    """A unit text as exponents of (amount, length, time, pressure) and the factor to
    (kmol, m, s, kPa). Raises ReactionStepError for a part no rule knows."""
    text = unit.replace("·", " ").replace("*", " ").replace("(", " ").replace(")", " ")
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
    """The basis that the unit of k0 implies and A in HYSYS's units: rate in kmol per m3
    per s; on the concentration basis concentrations in kmol/m3, on the partial-pressure
    basis pressures in kPa. A unit that fits neither basis is a named stop."""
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
    """E in kJ/kmol: from E/R in K (times R), or from an energy per amount."""
    if unit.strip() == "K":
        return float(value) * R_GAS
    key = unit.replace(" ", "")
    if key in _ENERGY_PER_AMOUNT:
        return float(value) * _ENERGY_PER_AMOUNT[key]
    raise ReactionStepError(f"the activation term's unit {unit!r}: no rule converts it")


# -- the law in HYSYS's values ------------------------------------------------------------------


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
        """The forward rate at a state, kmol per m3 per s (the law as HYSYS takes it)."""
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
    """The user's kinetic reaction as HYSYS's values, on the basis its k0 unit gives."""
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


# -- the D0 record: the reactors and their beds ---------------------------------------------------


@dataclass(frozen=True)
class Bed:
    name: str
    unit_id: str
    inlet: str
    outlet: str


def reactor_beds(d0_record: Mapping[str, Any]) -> dict[str, tuple[Bed, ...]]:
    """Per reactor unit id, its plug-flow beds in flow order (the order of the objects of
    D0's substitution, which D0 builds from the feed to the product)."""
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


def load_defaults(path: str | Path = DEFAULTS_PATH) -> dict[str, dict[str, str]]:
    with open(path, newline="", encoding="utf-8") as handle:
        rows = {row["id"]: row for row in csv.DictReader(handle)}
    for row_id, row in rows.items():
        if row.get("label") != "DEFAULT" or not (row.get("source") or "").strip():
            raise ValueError(f"step_defaults.csv row {row_id!r} is not labelled DEFAULT with a source")
    return rows


def _number(rows: Mapping[str, Mapping[str, str]], row_id: str) -> float:
    return float(rows[row_id]["value"])


def check_params(
    params: Mapping[str, Any], d0_record: Mapping[str, Any], reactions: Sequence[Reaction],
    *, defaults: Mapping[str, Mapping[str, str]] | None = None,
) -> list[str]:
    """The problems of a parameter set (empty: valid). ``params``: ``beds`` (bed name to
    ``volume_m3``, ``diameter_m``, ``pressure_drop_kPa``, ``segments``, each optional) and
    ``trial_budget``. A value left out keeps HYSYS's own or takes the first-volume rule."""
    rows = load_defaults() if defaults is None else defaults
    problems: list[str] = []
    if not isinstance(params, Mapping):
        return ["params: not an object"]
    problems += [f"params: unknown key {k!r}" for k in params if k not in PARAM_KEYS]
    beds = {b.name for group in reactor_beds(d0_record).values() for b in group}
    if not beds:
        problems.append("the D0 record holds no plug-flow bed")
    for name, values in (params.get("beds") or {}).items():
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


# -- the first-volume rule ---------------------------------------------------------------------


def first_volume(laws: Sequence[Law], inlet: Mapping[str, Any]) -> float:
    """Rule ``first_volume_inlet_rate``: the smallest F / r over the reactions, F the base
    component's molar flow into the bed (kmol/s) and r the law's rate at the inlet state
    (kmol per m3 per s): the volume in which the inlet rate would use up the base fed."""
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


# -- the COM part, through the door's block -------------------------------------------------------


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


class _Steps:
    """The step's calls, each through ``block.call`` with its registry id."""

    def __init__(self, block: Any) -> None:
        self.block = block
        self.case = block.case

    def call(self, label: str, fn: Callable[[], Any], **record: Any) -> Any:
        return self.block.call(label, fn, {"step": STEP, **record})

    def put(self, obj: Any, kind: str, member: str, value: Any, **record: Any) -> Any:
        self.call(f"{kind}.{member}.put", lambda: setattr(obj, member, value), value=value, **record)
        back = self.call(f"{kind}.{member}.get", lambda: getattr(obj, member), **record)
        back = tuple(back) if isinstance(back, list | tuple) else back
        if not _same(back, value):
            raise ReactionStepError(f"{record.get('name', kind)}.{member}: read back {back!r} after {value!r}")
        return back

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
) -> dict[str, Any]:
    """The step (STRUCTURE.md section 8). Returns the record of STRUCTURE.md 4.6 (``step``,
    ``params``, ``result``, ``ok``, ``seconds``, ``error``); the caller writes it."""
    begun = clock()
    record: dict[str, Any] = {"step": STEP, "params": dict(params), "result": None, "ok": False, "seconds": 0.0, "error": None}
    rows = load_defaults() if defaults is None else defaults
    problems = check_params(params, d0_record, reactions, defaults=rows)
    if problems:
        record["error"] = {"class": "refused", "problems": problems}
        record["seconds"] = round(clock() - begun, 6)
        return record
    try:
        record["result"] = _execute(_Steps(block), d0_record, reactions, params, limits, rows)
        record["ok"] = bool(record["result"]["met"])
    except ReactionStepError as error:
        record["error"] = {"class": "stop", "problems": list(error.problems)}
    except Exception as error:  # noqa: BLE001 - a COM error ends the step; the caller decides
        fatal = any(c.__name__ in SESSION_ERRORS for c in type(error).__mro__)
        record["error"] = {"class": type(error).__name__, "text": str(error), "fatal": fatal}
    record["seconds"] = round(clock() - begun, 6)
    return record


def _execute(
    io: _Steps, d0_record: Mapping[str, Any], reactions: Sequence[Reaction], params: Mapping[str, Any],
    limits: Sequence[Limit], rows: Mapping[str, Mapping[str, str]],
) -> dict[str, Any]:
    groups = reactor_beds(d0_record)
    if len(groups) != 1:
        raise ReactionStepError(f"the step takes one reactor at a time; the D0 record holds {sorted(groups)}")
    [(unit_id, beds)] = groups.items()
    laws = [build_law(r) for r in reactions]
    order = list(d0_record["component_order"])
    set_name = _set_name(unit_id)
    bed_params = params.get("beds") or {}
    budget = params.get("trial_budget") or int(_number(rows, "BED-TRIALS"))
    tol = _number(rows, "BED-SIZE-TOL-K")
    target = _target(limits, unit_id)
    density = any(law.basis == "concentration" for law in laws)
    # 1. the start reads, solver free
    bm = io.call("simulation_case.BasisManager.get", lambda: io.case.BasisManager)
    rpm = io.call("simulation_case.BasisManager.ReactionPackageManager.get", lambda: bm.ReactionPackageManager)
    package = io.call("basis_manager.FluidPackages.Item.get", lambda: bm.FluidPackages.Item(0))
    present = _names(io.call("reaction_package_manager.ReactionSets.Names.get", lambda: rpm.ReactionSets.Names))
    if set_name in present:
        raise ReactionStepError(f"the case already holds a reaction set named {set_name!r}")
    held = {}
    for bed in beds:
        op = io.operation(bed.name)
        held[bed.name] = {
            "tubes": io.call("pfr.NumberOfTubes.get", lambda op=op: op.NumberOfTubes, name=bed.name),
            "void_fraction": io.call("pfr.VoidFraction.get", lambda op=op: op.VoidFraction, name=bed.name),
            "segments": io.call("pfr.NumberOfSegments.get", lambda op=op: op.NumberOfSegments, name=bed.name),
            "diameter_m": io.call("pfr.TubeDiameterValue.get", lambda op=op: op.TubeDiameterValue, name=bed.name),
            "pressure_drop_kPa": io.call("pfr.PressureDropValue.get", lambda op=op: op.PressureDropValue, name=bed.name),
        }
        if _known(held[bed.name]["void_fraction"]) != 1.0:
            raise ReactionStepError(f"{bed.name}: the void fraction reads {held[bed.name]['void_fraction']!r}, not 1: the law's volume is not the bed's")
        wanted = (bed_params.get(bed.name) or {}).get("segments")
        if wanted is not None and not _same(held[bed.name]["segments"], wanted):
            io.call("pfr.NumberOfSegments.put", lambda op=op, w=wanted: setattr(op, "NumberOfSegments", int(w)), name=bed.name, value=int(wanted))
            io.block.wait_idle()
            if not _same(io.call("pfr.NumberOfSegments.get", lambda op=op: op.NumberOfSegments, name=bed.name), wanted):
                raise ReactionStepError(f"{bed.name}.NumberOfSegments: not read back")
    first = _first_volumes(io, laws, beds, bed_params, order, density)
    # 2. the reaction set, one basis change under the hold
    io.block.hold()
    io.call("basis_manager.StartBasisChange.call", bm.StartBasisChange)
    rset = io.call("reaction_package_manager.ReactionSets.Add.call", lambda: rpm.ReactionSets.Add(set_name), name=set_name)
    handles = {}
    for law in laws:
        rxn = io.call("reaction_package_manager.Reactions.Add.call", lambda law=law: rpm.Reactions.Add(law.reaction, "kineticrxn"), name=law.reaction)
        handles[law.reaction] = rxn
        for species in law.reactants:
            io.call("kinetic_reaction.Reactants.Add.call", lambda s=species: rxn.Reactants.Add(s), name=species)
        for member in LAW_MEMBERS[:3]:
            io.put(rxn, "kinetic_reaction", member, law.written()[member], name=law.reaction)
        io.call("reaction_set.ActiveReactions.Add.call", lambda law=law: rset.ActiveReactions.Add(law.reaction), name=law.reaction)
        if law.reaction not in _names(io.call("reaction_set.ActiveReactions.Names.get", lambda: rset.ActiveReactions.Names)):
            raise ReactionStepError(f"{law.reaction}: not active after ActiveReactions.Add")
        for member in LAW_MEMBERS[1:3]:
            again = io.call(f"kinetic_reaction.{member}.get", lambda m=member: getattr(rxn, m), name=law.reaction)
            if not _same(tuple(again or ()), law.written()[member]):
                io.put(rxn, "kinetic_reaction", member, law.written()[member], name=law.reaction)
        io.put(rxn, "kinetic_reaction", "Basis", law.basis_code, name=law.reaction)
        units = (
            str(io.call("kinetic_reaction.BasisUnits.get", lambda: rxn.BasisUnits, name=law.reaction)),
            str(io.call("kinetic_reaction.RateUnits.get", lambda: rxn.RateUnits, name=law.reaction)),
        )
        if units != (law.basis_units, law.rate_units):
            raise ReactionStepError(f"{law.reaction}: BasisUnits and RateUnits read {units}, not {(law.basis_units, law.rate_units)}")
        for member, value in law.arrhenius():
            io.put(rxn, "kinetic_reaction", member, value, name=law.reaction)
        io.put(rxn, "kinetic_reaction", "ReactionPhase", law.phase, name=law.reaction)
    io.call("reaction_set.AssociateFluidPackage.call", lambda: rset.AssociateFluidPackage(package), name=set_name)
    io.call("basis_manager.EndBasisChange.call", bm.EndBasisChange)
    for label, fn in (
        ("fluid_package.ReactionPackage.ReactionSets.Names.get", lambda: package.ReactionPackage.ReactionSets.Names),
        ("reaction_package_manager.ReactionSets.Names.get", lambda: rpm.ReactionSets.Names),
    ):
        if set_name not in _names(io.call(label, fn)):
            raise ReactionStepError(f"after EndBasisChange the set {set_name!r} is not listed ({label})")
    # 3. every bed: the set through the Add handle, then its geometry, still held
    geometry = {}
    for bed in beds:
        op = io.operation(bed.name)
        io.call("pfr.ReactionSet.put", lambda op=op: setattr(op, "ReactionSet", rset), name=bed.name)
        ref = io.call("pfr.ReactionSet.get", lambda op=op: op.ReactionSet, name=bed.name)
        if str(io.call("reaction_set.name.get", lambda: ref.name, name=bed.name)) != set_name:
            raise ReactionStepError(f"{bed.name}: the reaction set does not read back")
        geometry[bed.name] = _geometry(io, op, bed, bed_params.get(bed.name) or {}, held[bed.name], first[bed.name])
    timing = io.block.release()
    # 4. the law through a fresh handle after the first release (the reading that decides)
    after = {}
    for law in laws:
        fresh = io.call("reaction_package_manager.Reactions.Item.get", lambda law=law: rpm.Reactions.Item(law.reaction), name=law.reaction)
        seen = {m: io.call(f"kinetic_reaction.{m}.get", lambda m=m: getattr(fresh, m), name=law.reaction) for m in LAW_MEMBERS}
        wrong = [m for m, v in seen.items() if not _same(tuple(v) if isinstance(v, list | tuple) else v, law.written()[m])]
        if wrong:
            raise ReactionStepError(f"{law.reaction}: after the release {wrong} do not read as written")
        after[law.reaction] = {m: (list(v) if isinstance(v, list | tuple) else v) for m, v in seen.items()}
    # 5. each bed sized by trial in flow order
    results = []
    for i, bed in enumerate(beds):
        if i and bed.name not in first["given"]:
            inlet = io.state(bed.inlet, order, density)
            if inlet["known"]:
                first[bed.name] = first_volume(laws, inlet)
                geometry[bed.name] = _rewrite_volume(io, bed, geometry[bed.name], first[bed.name])
        results.append(_size(io, bed, laws, order, density, geometry[bed.name], target, tol, budget))
    return {
        "set_name": set_name,
        "reactions": [asdict(law) for law in laws],
        "law_after_release": after,
        "first_release": timing,
        "target": None if target is None else asdict(target),
        "beds": results,
        "met": all(r["solved"] and r["met"] for r in results),
    }


def _target(limits: Sequence[Limit], unit_id: str) -> Limit | None:
    found = [x for x in limits if x.quantity == "temperature" and x.unit_label == unit_id]
    if len(found) > 1:
        raise ReactionStepError(f"{unit_id}: more than one temperature limit: which one sizes the beds?")
    if found and found[0].unit != "C":
        raise ReactionStepError(f"{found[0].id}: a temperature limit in {found[0].unit!r}; the step reads C")
    return found[0] if found else None


def _first_volumes(io: _Steps, laws, beds, bed_params, order, density) -> dict[str, Any]:
    out: dict[str, Any] = {"given": set()}
    previous = None
    for i, bed in enumerate(beds):
        given = (bed_params.get(bed.name) or {}).get("volume_m3")
        if given is not None:
            out[bed.name] = float(given)
            out["given"].add(bed.name)
        elif i == 0:
            inlet = io.state(bed.inlet, order, density)
            if not inlet["known"]:
                raise ReactionStepError(f"{bed.name}: its inlet {bed.inlet!r} is not known after the open-loop release")
            out[bed.name] = first_volume(laws, inlet)
        else:
            out[bed.name] = previous
        previous = out[bed.name]
    return out


def _geometry(io: _Steps, op: Any, bed: Bed, values: Mapping[str, Any], held: Mapping[str, Any], volume: float) -> dict[str, Any]:
    for key, member in (("pressure_drop_kPa", "PressureDropValue"), ("diameter_m", "TubeDiameterValue")):
        if values.get(key) is not None:
            io.put(op, "pfr", member, float(values[key]), name=bed.name)
    diameter = float(values["diameter_m"]) if values.get("diameter_m") is not None else _known(held["diameter_m"])
    tubes = _known(held["tubes"])
    if diameter is None or not diameter > 0 or tubes is None or tubes < 1 or tubes != int(tubes):
        raise ReactionStepError(f"{bed.name}: diameter {held['diameter_m']!r} or tube count {held['tubes']!r} does not allow a length")
    area = math.pi / 4.0 * diameter**2 * tubes
    io.put(op, "pfr", "TubeLengthValue", volume / area, name=bed.name)
    return {"diameter_m": diameter, "tubes": int(tubes), "area_m2": area, "length_m": volume / area}


def _rewrite_volume(io: _Steps, bed: Bed, geom: dict[str, Any], volume: float) -> dict[str, Any]:
    op = io.operation(bed.name)
    io.block.hold()
    io.put(op, "pfr", "TubeLengthValue", volume / geom["area_m2"], name=bed.name)
    io.block.release()
    return {**geom, "length_m": volume / geom["area_m2"]}


def _read_bed(io: _Steps, bed: Bed, order, density) -> dict[str, Any]:
    inlet = io.state(bed.inlet, order, False)
    outlet = io.state(bed.outlet, order, False)
    s = io.stream(bed.outlet)
    known = bool(io.call("real_variable.IsKnown.get", lambda: s.MolarFlow.IsKnown, name=bed.outlet, variable="MolarFlow"))
    return {"inlet": inlet, "outlet": outlet, "known": known and outlet["known"] and inlet["known"]}


def _size(io: _Steps, bed: Bed, laws, order, density, geom, target: Limit | None, tol: float, budget: int) -> dict[str, Any]:
    op = io.operation(bed.name)
    trials: list[dict[str, Any]] = []

    def trial(length: float | None) -> float | None:
        if length is not None:
            io.block.hold()
            io.put(op, "pfr", "TubeLengthValue", length, name=bed.name)
            io.block.release()
        read = _read_bed(io, bed, order, density)
        current = io.call("pfr.TubeLengthValue.get", lambda: op.TubeLengthValue, name=bed.name)
        row = {"length_m": _known(current), "volume_m3": None if _known(current) is None else _known(current) * geom["area_m2"],
               "outlet_temperature_C": read["outlet"]["T_C"], "known": read["known"]}
        base = laws[0].base
        if read["known"] and read["inlet"]["flows"].get(base):
            row["conversion"] = 1.0 - read["outlet"]["flows"][base] / read["inlet"]["flows"][base]
        trials.append(row)
        if not read["known"] or target is None:
            return None
        sign = 1.0 if target.bound == "max" else -1.0
        return sign * (read["outlet"]["T_C"] - (target.value - sign * tol))

    f0 = trial(None)
    if target is not None and f0 is not None:
        _search(trial, geom["length_m"], f0, tol, budget)
    usable = [t for t in trials if t["known"]]
    if target is not None and usable:
        sign = 1.0 if target.bound == "max" else -1.0
        inside = [t for t in usable if sign * (t["outlet_temperature_C"] - target.value) <= 0]
        best = max(inside, key=lambda t: sign * t["outlet_temperature_C"]) if inside else None
        if best is not None and best is not usable[-1]:
            trial(best["length_m"])
    last = trials[-1]
    solved = bool(last["known"])
    met = solved and (target is None or (
        (1.0 if target.bound == "max" else -1.0) * (last["outlet_temperature_C"] - target.value) <= 0
        and abs(last["outlet_temperature_C"] - target.value) <= 2 * tol))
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
    }


def _search(trial: Callable[[float | None], float | None], start: float, f_start: float, tol: float, budget: int) -> None:
    """Bracket from the start length by doubling or halving, then the Illinois rule; a
    trial whose exit reads unknown is bisected back towards the last known length."""
    lo, f_lo = start, f_start
    hi, f_hi = None, None
    used = 0
    step = 2.0 if f_lo < 0 else 0.5
    while used < budget and abs(f_lo) > tol:
        x = lo * step
        f = trial(x)
        used += 1
        if f is None:
            step = math.sqrt(step)
            continue
        if (f < 0) == (f_lo < 0):
            lo, f_lo = x, f
            continue
        hi, f_hi = x, f
        break
    side = 0
    while hi is not None and used < budget and min(abs(f_lo), abs(f_hi)) > tol:
        x = (lo * f_hi - hi * f_lo) / (f_hi - f_lo)
        f = trial(x)
        used += 1
        if f is None:
            hi, f_hi = (lo + hi) / 2.0, f_hi
            continue
        if (f < 0) == (f_hi < 0):
            hi, f_hi = x, f
            if side == 1:
                f_lo /= 2.0
            side = 1
        else:
            lo, f_lo = x, f
            if side == -1:
                f_hi /= 2.0
            side = -1
