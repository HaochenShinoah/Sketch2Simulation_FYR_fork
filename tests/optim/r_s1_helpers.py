"""R-S1's stand-ins: a fake case with a reaction package and plug-flow beds, the door's
block as the reaction step calls it, an invented case, and the stand-in token list.

Bench test helper (RULES.md rule 22 allows cs4 names here). The fake extends
``FakeHysys`` by subclassing (``StepFakeHysys``); ``fake_hysys.py`` is not edited. Its
numbers are fixtures, not HYSYS results: a bed's exit temperature rises with its volume
as ``T_in + DT * (1 - exp(-V / V_SCALE))``, so that the trial search can be tested.
"""

from __future__ import annotations

import importlib.util
import math
import re
import sys
from collections.abc import Callable, Mapping
from pathlib import Path
from typing import Any

import pytest

from sketch2sim.optim.design_basis import Reaction
from sketch2sim.optim.hysys.com_facts import load_registry
from sketch2sim.optim.hysys.session import SessionError
from tests.optim.fake_hysys import FakeHysys

R_GAS = 8.314462618
SENTINEL = -32767.0

# -- the stand-in token list (until tools/paper/no_cs4_tokens.txt of P-S1 is on sprint/int-gen-1)
CS4_NAME_TOKENS = (
    "cs4", "CS4", "HDA", "R-101", "H-101", "T-101", "V-101", "V-102", "V-103", "C-101",
    "E-101", "P-101", "RCY-1", "RCY-2", "m1_cs4", "run6", "run 6", "probe11", "probe16",
    "probe 16", "oracle", "Quench", "Heated Feed", "Reactor Effluent",
)
CS4_SPECIES_TOKENS = ("toluene", "hydrogen", "methane", "benzene", "diphenyl")
CS4_NUMBER_TOKENS = ("655", "1.5", "2.3", "2.8", "0.6")


def cs4_hits(text: str) -> list[str]:
    """The cs4 tokens in a text: names as written, species in any case, numbers alone."""
    hits = [t for t in CS4_NAME_TOKENS if t in text]
    low = text.lower()
    hits += [t for t in CS4_SPECIES_TOKENS if re.search(rf"\b{t}\b", low)]
    hits += [t for t in CS4_NUMBER_TOKENS if re.search(rf"(?<![\w.]){re.escape(t)}(?![\w.]*\d)", text)]
    return hits


# -- the fake COM objects ------------------------------------------------------------------------


class Names(list):
    @property
    def Names(self) -> list[str]:  # noqa: N802
        return [getattr(x, "name", x) for x in self]


class Collection:
    def __init__(self, make: Callable[..., Any] | None = None) -> None:
        self.items: dict[str, Any] = {}
        self.make = make

    @property
    def Names(self) -> list[str]:  # noqa: N802
        return list(self.items)

    def Item(self, name: Any) -> Any:  # noqa: N802
        if isinstance(name, int):
            return list(self.items.values())[name]
        return self.items[name]

    def Add(self, name: str, *args: Any) -> Any:  # noqa: N802
        obj = self.make(name, *args) if self.make else name
        self.items[name] = obj
        return obj


class Variable:
    def __init__(self, value: float | None, unit: str) -> None:
        self.value, self.unit = value, unit

    @property
    def IsKnown(self) -> bool:  # noqa: N802
        return self.value is not None

    def GetValue(self, unit: str = "") -> float:  # noqa: N802
        return SENTINEL if self.value is None else self.value


class Stream:
    def __init__(self, name: str, order: tuple[str, ...]) -> None:
        self.name, self.order = name, order
        self.T: float | None = None
        self.P: float | None = None
        self.flows: dict[str, float] | None = None  # kmol/s

    def set(self, T: float, P: float, flows: Mapping[str, float]) -> None:
        self.T, self.P, self.flows = T, P, {c: float(flows.get(c, 0.0)) for c in self.order}

    def clear(self) -> None:
        self.T = self.P = self.flows = None

    @property
    def Temperature(self) -> Variable:  # noqa: N802
        return Variable(self.T, "C")

    @property
    def Pressure(self) -> Variable:  # noqa: N802
        return Variable(self.P, "kPa")

    @property
    def MolarFlow(self) -> Variable:  # noqa: N802
        return Variable(None if self.flows is None else sum(self.flows.values()), "kgmole/s")

    @property
    def MolarDensity(self) -> Variable:  # noqa: N802
        if self.T is None:
            return Variable(None, "kgmole/m3")
        return Variable(self.P / (R_GAS * (self.T + 273.15)), "kgmole/m3")

    @property
    def ComponentMolarFlowValue(self) -> list[float]:  # noqa: N802
        return [SENTINEL] * len(self.order) if self.flows is None else [self.flows[c] for c in self.order]


class KineticReaction:
    def __init__(self, name: str, kind: str) -> None:
        if kind != "kineticrxn":
            raise ValueError(f"type string {kind!r} refused")
        self.name = name
        self.Reactants = Names()
        self.ReactantStoichCoefValue = ()
        self.ComponentForwardOrderValue = ()
        self.ComponentReverseOrderValue = ()
        self._basis = 3
        for member in ("ForwardFrequencyFactor", "ForwardActivationEnergy", "ForwardTemperatureExponent",
                       "ReverseFrequencyFactor", "ReverseActivationEnergy", "ReverseTemperatureExponent"):
            setattr(self, member, 0.0)
        self.ReactionPhase = 0
        self.Reactants.Add = self.Reactants.append  # type: ignore[attr-defined]

    @property
    def Basis(self) -> int:  # noqa: N802
        return self._basis

    @Basis.setter
    def Basis(self, value: int) -> None:  # noqa: N802
        self._basis = int(value)

    @property
    def BasisUnits(self) -> str:  # noqa: N802
        return "kgmole/m3" if self._basis == 3 else "kPa"

    @property
    def RateUnits(self) -> str:  # noqa: N802
        return "kgmole/m3-s"

    @property
    def BaseComponent(self) -> str:  # noqa: N802
        return self.Reactants[0]


class ReactionSet:
    def __init__(self, name: str) -> None:
        self.name = name
        self.ActiveReactions = Collection()
        self.package = None

    def AssociateFluidPackage(self, package: Any) -> None:  # noqa: N802
        self.package = package
        package.ReactionPackage.ReactionSets.items[self.name] = self


class Package:
    def __init__(self, order: tuple[str, ...]) -> None:
        self.Components = Collection()
        for c in order:
            self.Components.Add(c)
        self.PropertyPackageName = "Package-X"
        self.ReactionPackage = type("RP", (), {})()
        self.ReactionPackage.ReactionSets = Collection()


class BasisManager:
    def __init__(self, package: Package) -> None:
        self.FluidPackages = Collection()
        self.FluidPackages.items["pkg"] = package
        self.ReactionPackageManager = type("RPM", (), {})()
        self.ReactionPackageManager.ReactionSets = Collection(ReactionSet)
        self.ReactionPackageManager.Reactions = Collection(KineticReaction)
        self.in_change = False

    def StartBasisChange(self) -> None:  # noqa: N802
        self.in_change = True

    def EndBasisChange(self) -> None:  # noqa: N802
        self.in_change = False


class PFR:
    def __init__(self, name: str) -> None:
        self.name = name
        self.ReactionSet = None
        self.TubeLengthValue = 0.0
        self.TubeDiameterValue = 1.0
        self.NumberOfTubes = 1
        self.VoidFraction = 1.0
        self.NumberOfSegments = 20
        self.PressureDropValue = 0.0

    @property
    def volume(self) -> float:
        return math.pi / 4.0 * self.TubeDiameterValue**2 * self.TubeLengthValue * self.NumberOfTubes


class Case:
    def __init__(self, order: tuple[str, ...]) -> None:
        self.package = Package(order)
        self.BasisManager = BasisManager(self.package)
        self.Flowsheet = type("FS", (), {})()
        self.Flowsheet.Operations = Collection()
        self.Flowsheet.MaterialStreams = Collection()


class StepFakeHysys(FakeHysys):
    """A ``FakeHysys`` with a second, invented flowsheet for the reaction step: a feed
    stream, plug-flow beds in series (a cooled link between two beds) and their streams.
    A release solves each bed that has a reaction set and a length above zero."""

    DT_AD = 80.0  # K, the fixture's adiabatic rise
    V_SCALE = 4.0  # m3, the fixture's volume scale

    def __init__(self, *, order: tuple[str, ...], base: str, product: str, beds: list[tuple[str, str, str]],
                 feed: tuple[str, float, float, Mapping[str, float]], link_cooling_K: float = 30.0) -> None:
        super().__init__()
        self.step_order, self.step_base, self.step_product = order, base, product
        self.step_case = Case(order)
        self.step_beds = beds
        self.link_cooling_K = link_cooling_K
        self.step_held = False
        self.step_releases = 0
        for name, inlet, outlet in beds:
            self.step_case.Flowsheet.Operations.items[name] = PFR(name)
            for s in (inlet, outlet):
                self.step_case.Flowsheet.MaterialStreams.items.setdefault(s, Stream(s, order))
        name, T, P, flows = feed
        self.step_case.Flowsheet.MaterialStreams.items[name].set(T, P, flows)

    def step_solve(self) -> None:
        self.step_releases += 1
        streams = self.step_case.Flowsheet.MaterialStreams.items
        for i, (name, inlet, outlet) in enumerate(self.step_beds):
            bed = self.step_case.Flowsheet.Operations.items[name]
            source = streams[inlet]
            if i:
                previous = streams[self.step_beds[i - 1][2]]
                if previous.T is None:
                    source.clear()
                else:
                    source.set(previous.T - self.link_cooling_K, previous.P, previous.flows)
            if bed.ReactionSet is None or not bed.volume > 0 or source.T is None:
                streams[outlet].clear()
                continue
            x = 1.0 - math.exp(-bed.volume / self.V_SCALE)
            flows = dict(source.flows)
            reacted = flows[self.step_base] * x
            flows[self.step_base] -= reacted
            flows[self.step_product] += reacted
            streams[outlet].set(source.T + self.DT_AD * x, source.P - bed.PressureDropValue, flows)


class FakeBlock:
    """The door's ``logged_block`` as the step calls it: ``call(label, fn, record)``, logged
    before and after; ``hold``, ``release`` (one solve, the solver then idle), ``wait_idle``.
    Every label must be a registry id with status verified or recorded.

    ``hold``, ``release`` and ``wait_idle`` keep the door's three checks (``LoggedBlock`` of
    ``sketch2sim/optim/spec_loop/writer.py``, read at the build 02ebc53; REVIEW_C R18): a
    second hold, a release with no hold, and a wait under the block's own hold each raise
    ``SessionError`` with the door's words. ``hold`` returns the hold's number (1, 2, ...)."""

    def __init__(self, hysys: StepFakeHysys) -> None:
        self.hysys = hysys
        self.case = hysys.step_case
        self.log: list[dict[str, Any]] = []
        self.registry = {m.id: m.status for m in load_registry().members}
        self.holds = 0
        """Holds taken so far (the door counts them: each hold's number is the next one)."""
        self.hold_no = 0
        """The number of the hold the block now takes; 0 when the solver is free."""

    def call(self, label: str, fn: Callable[[], Any], record: Mapping[str, Any]) -> Any:
        status = self.registry.get(label)
        if status not in ("verified", "recorded"):
            raise AssertionError(f"{label!r} is not a verified registry id (status {status!r})")
        self.log.append({"label": label, "event": "begin", **record})
        result = fn()
        self.log.append({"label": label, "event": "end"})
        return result

    def hold(self) -> int:
        if self.hold_no:
            raise SessionError("block 'fake' holds the solver already")
        self.holds += 1
        self.hold_no = self.holds
        self.hysys.step_held = True
        self.log.append({"label": "hold"})
        return self.hold_no

    def release(self) -> dict[str, Any]:
        if not self.hold_no:
            raise SessionError("block 'fake' holds no solver to release")
        self.hold_no = 0
        self.hysys.step_held = False
        self.hysys.step_solve()
        self.log.append({"label": "release"})
        return {"seconds": 0.0, "settle_reads": 0}

    def wait_idle(self) -> dict[str, Any]:
        if self.hold_no:
            raise SessionError("block 'fake' holds the solver: nothing solves")
        self.log.append({"label": "wait_idle"})
        return {"seconds": 0.0, "settle_reads": 0}


# -- an invented case ------------------------------------------------------------------------------

ORDER = ("Comp-A", "Comp-B", "Comp-C")


def reaction(k0_unit: str = "m3/(kmol s)", k0: float = 2.0e3, orders: Mapping[str, float] | None = None,
             E: float = 50.0, E_unit: str = "kJ/mol", rate_basis: str = "bed_volume") -> Reaction:
    return Reaction.model_validate({
        "name": "Rxn-1",
        "type": "kinetic",
        "stoichiometry": {"Comp-A": -1, "Comp-B": -1, "Comp-C": 1},
        "base_component": "Comp-A",
        "kinetics": {
            "form": "r = k0 exp(-E / (R T)) c_A c_B",
            "orders": dict(orders or {"Comp-A": 1, "Comp-B": 1}),
            "regime": "homogeneous_gas",
            "rate_basis": rate_basis,
            "reactor": {"unit_id": "RX-9", "catalyst": False, "provenance": "lit:an invented book, PDF p. 1"},
            "nominal": "set-1",
            "parameter_sets": [{
                "id": "set-1", "role": "measured", "fitted_range": "unknown",
                "constants": {"k0": {"value": k0, "unit": k0_unit}, "E": {"value": E, "unit": E_unit}},
                "provenance": "lit:an invented book, PDF p. 1",
            }],
            "provenance": "lit:an invented book, PDF p. 1",
        },
    })


def d0_record(beds: list[tuple[str, str, str]], unit_id: str = "RX-9") -> dict[str, Any]:
    objects = [{"role": f"bed_{i + 1}", "hysys_name": n, "type": "pfreactorop", "feeds": [i_], "products": [o]}
               for i, (n, i_, o) in enumerate(beds)]
    return {
        "component_order": list(ORDER),
        "completion": {"substitute_units": [{"unit_id": unit_id, "member": "conversion_reactor_as_pfr", "objects": objects}]},
        "structure_operations": {n: {"type": "pfreactorop", "feeds": [i_], "products": [o]} for n, i_, o in beds},
        "recycles": {},
    }


def fake(beds: list[tuple[str, str, str]], T: float = 300.0) -> StepFakeHysys:
    return StepFakeHysys(order=ORDER, base="Comp-A", product="Comp-C", beds=beds,
                         feed=(beds[0][1], T, 900.0, {"Comp-A": 0.02, "Comp-B": 0.05}))


ROOT = Path(__file__).resolve().parents[2]

# -- P-S1's token list (the brief, task 2: once tools/paper/no_cs4_tokens.txt is on sprint/int-gen-1, test (b) reads
# it; the stand-in list above stays as a second floor, since it also holds numbers of fewer than four digits)
NO_CS4 = ROOT / "tools" / "paper" / "audit_no_cs4.py"
NO_CS4_TOKENS = ROOT / "tools" / "paper" / "no_cs4_tokens.txt"


def p_s1_matcher(monkeypatch: Any) -> Any:
    """P-S1's ``Matcher`` over its token list, its module loaded from its file as B-S1's tests load it. Skips on a tree
    without P-S1's audit (R-S1's own branch holds neither file; the builds of sprint/int-gen-1 hold both)."""
    if not (NO_CS4.is_file() and NO_CS4_TOKENS.is_file()):
        pytest.skip("tools/paper/audit_no_cs4.py or its token list is not in this tree")
    spec = importlib.util.spec_from_file_location("_r_s1_audit_no_cs4", NO_CS4)
    audit = importlib.util.module_from_spec(spec)
    monkeypatch.setitem(sys.modules, "_r_s1_audit_no_cs4", audit)
    spec.loader.exec_module(audit)
    if not (hasattr(audit, "read_tokens") and hasattr(audit, "Matcher")):
        pytest.skip("audit_no_cs4.py has no read_tokens or Matcher in this tree")
    tokens, _digest = audit.read_tokens(NO_CS4_TOKENS)
    return audit.Matcher(tokens)
