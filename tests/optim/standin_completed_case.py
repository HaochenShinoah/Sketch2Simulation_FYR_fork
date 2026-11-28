"""A strict stand-in of D0's completed cs4 case, and the guard against the real HYSYS.

For the tests of D1 (``sketch2sim/optim/specification_exec.py``), as the orchestrator's
answers of 2026-11-28 to session F2's brief name it (``orch_decisions_f2_d1.md``, point
11). It is session F2's own: it imports nothing of session B's stand-in.

**The guard.** :data:`no_real_hysys` is an autouse fixture: a test module that imports
it by name gets it in each of its tests, and no ``conftest.py`` changes. For the length
of each test it replaces the real ``DispatchEx`` and the real Windows process table in
``sketch2sim.optim.hysys`` by :func:`refuse_real_hysys`, and puts them back afterwards.
Importing this module changes nothing.

**The stand-in.** :class:`CompletedCase` holds the inventory of
``fixtures/cs4_completed/completed_case.json``: the operations and streams of the
completed case as the tracked d0 record sample reads them, the SRK package with no
reaction set, and T-101's column flowsheet after D0's resize.

- It offers exactly the COM members D1, ``HysysSession`` and the gate use. Each use is
  logged in :attr:`CompletedCase.accesses` in the registry's form
  ``object.member.access``, the member path as the code calls it (a RealVariable's
  ``Temperature.SetValue`` is ``material_stream.Temperature.SetValue.call``). Any other
  member raises AttributeError, and so does a put on a member that is not writable.
- It has no physics. A write is applied at once; a release or ``cf.Run()`` "solves":
  the column converges when exactly its three specifications are active and both stage
  pressures are written (or as ``column_converges`` says), an ignored recycle reads 2,
  a closed one ``recycle_results`` (1 by default), and every stream takes its solved
  value from :attr:`CompletedCase.values`: probe 11's oracle record
  (``tools/hysys_probes/results/probe11_cs4_oracle.json``) for the streams and duties it
  has, as the stand-in's solved state, not a prediction, and the two beds' streams
  computed by the reactor module from a law the test gives (:func:`two_bed_values`).
- ``fail_at`` makes a use raise a COM error: ``"raise"`` (DISP_E_EXCEPTION with E_FAIL),
  ``"access_denied"`` (E_ACCESSDENIED) or ``"stall"`` (the running deadline's timer is
  fired first, as a call does that HYSYS answers only when the session kills it).
  ``ignore_writes`` names uses whose write HYSYS accepts without effect.
"""

from __future__ import annotations

import copy
import json
import math
from collections.abc import Callable, Iterable, Iterator, Mapping
from pathlib import Path
from types import SimpleNamespace
from typing import Any

import pytest

from sketch2sim.optim import reactor
from sketch2sim.optim.hysys import Entry, HysysSession

HERE = Path(__file__).resolve().parent
CASE_FILE = HERE / "fixtures" / "cs4_completed" / "completed_case.json"
ORACLE_RECORD = (
    HERE.parents[1] / "tools" / "hysys_probes" / "results" / "probe11_cs4_oracle.json"
)
PID = 5151
STARTED = 134_389_377_204_924_183
CASE_PATH = "d0/standin/completed.hsc"  # never read by HYSYS
SENTINEL = -32767.0
STANDIN_Z = 1.0065
"""The compressibility the stand-in's molar densities carry (a test value, near probe
14's Zbar of 1.00654)."""

E_FAIL = -2147467259
DISP_E_EXCEPTION = -2147352567
E_ACCESSDENIED = -2147024891
RPC_S_CALL_FAILED = -2147023170

GUARDED = (
    ("sketch2sim.optim.hysys.session", "_dispatch_ex"),
    ("sketch2sim.optim.hysys.session", "WindowsProcessTable"),
    ("sketch2sim.optim.hysys.processes", "WindowsProcessTable"),
    ("sketch2sim.optim.hysys", "WindowsProcessTable"),
)


# -- the guard ------------------------------------------------------------------------


class RealHysysRefused(RuntimeError):
    """A test reached for the real HYSYS or the real Windows process table."""


def refuse_real_hysys(*args: Any, **kwargs: Any) -> Any:
    raise RealHysysRefused(
        "a test reached for the real HYSYS or the Windows process table: give the "
        "session the stand-in's table and dispatch (standin_session)"
    )


def guard_real_hysys() -> Iterator[None]:
    patch = pytest.MonkeyPatch()
    try:
        for module, name in GUARDED:
            patch.setattr(f"{module}.{name}", refuse_real_hysys)
        yield
    finally:
        patch.undo()


no_real_hysys = pytest.fixture(autouse=True, name="no_real_hysys")(guard_real_hysys)


# -- the process table, the timers and the clock --------------------------------------


class StandinTable:
    def __init__(self) -> None:
        self.threads: dict[int, int] = {}
        self.kills: list[tuple[int, int]] = []

    def listed(self) -> frozenset[int]:
        return frozenset(self.threads)

    def entries(self, pids: Iterable[int]) -> dict[int, Entry]:
        return {p: Entry(self.threads[p], STARTED) for p in pids if p in self.threads}

    def kill(self, pid: int, started: int) -> bool:
        self.kills.append((pid, started))
        if pid in self.threads and started == STARTED:
            del self.threads[pid]
        return pid not in self.threads


class _Timer:
    def __init__(self, seconds: float, action: Callable[[], Any]) -> None:
        self.seconds, self.action = seconds, action
        self.daemon = False
        self.started = self.cancelled = self.fired = False

    def start(self) -> None:
        self.started = True

    def cancel(self) -> None:
        self.cancelled = True

    def fire(self) -> None:
        self.fired = True
        self.action()


class ManualTimers:
    """``threading.Timer``'s place: a timer fires only when a test (or a stall) fires it."""

    def __init__(self) -> None:
        self.made: list[_Timer] = []

    def __call__(self, seconds: float, action: Callable[[], Any]) -> _Timer:
        timer = _Timer(seconds, action)
        self.made.append(timer)
        return timer

    def fire_running(self) -> _Timer:
        for timer in reversed(self.made):
            if timer.started and not timer.cancelled and not timer.fired:
                timer.fire()
                return timer
        raise AssertionError("no timer runs")

    def running_seconds(self) -> list[float]:
        return [
            t.seconds
            for t in self.made
            if t.started and not t.cancelled and not t.fired
        ]


class FakeClock:
    def __init__(self) -> None:
        self.now = 0.0

    def __call__(self) -> float:
        return self.now

    def sleep(self, seconds: float) -> None:
        self.now += seconds


# -- errors ---------------------------------------------------------------------------


class StandinComError(Exception):
    """What a COM call that HYSYS refuses raises in the stand-in: it carries an integer
    ``hresult`` and the exception information, as pywin32's ``com_error`` does."""

    def __init__(self, text: str, hresult: int = DISP_E_EXCEPTION, scode: int = E_FAIL):
        super().__init__(text)
        self.hresult = hresult
        self.excepinfo = (0, "stand-in", text, None, 0, scode)


# -- the values of the solved state ---------------------------------------------------


def oracle_values() -> dict[str, Any]:
    """Probe 11's oracle record as the stand-in's solved state: every stream's T, P and
    component flows, every duty (kW)."""
    snapshot = json.loads(ORACLE_RECORD.read_text(encoding="utf-8"))["snapshot"]
    streams = {
        name: {
            "T_C": s["T_C"],
            "P_kPa": s["P_kPa"],
            "flows": dict(s["flows_kgmole_h"]),
        }
        for name, s in snapshot["streams"].items()
    }
    return {"streams": streams, "duties": dict(snapshot["duties_kW"])}


def two_bed_values(
    values: dict[str, Any],
    law: Any,
    beds: Iterable[Any],
    *,
    z: float = STANDIN_Z,
) -> None:
    """Fill the two beds' streams by the reactor module from the solved Heated Feed and
    Quench Gas, with ``law`` (a ``specification.HysysLaw``) and the beds' plans, so that
    D1's reactor check of the stand-in's reads passes by construction (on the
    concentration basis with A x z^-n). Reactor Effluent takes bed 2's outlet."""
    streams = values["streams"]
    stoichiometry = dict(zip(law.reactants, law.stoichiometry, strict=True))
    orders = {n: o for n, o in zip(law.reactants, law.forward_orders, strict=True) if o}
    a = law.A * (z ** (-law.order_sum) if law.basis == "concentration" else 1.0)
    power = reactor.PowerLaw(a, law.E / reactor.R_GAS, orders, law.basis, law.beta)
    reaction = reactor.Reaction(stoichiometry, law.base_component, power)
    beds = list(beds)
    current = streams[beds[0].inlet]
    for i, bed in enumerate(beds):
        if i > 0:
            quench = streams["Quench Gas"]
            mixed = reactor.mix(
                [_module_stream(current), _module_stream(quench)], reactor.NIST_WEBBOOK
            )
            current = _state(mixed)
            streams[bed.inlet] = current
        result = reactor.solve_bed(
            _module_stream(current),
            reaction,
            reactor.NIST_WEBBOOK,
            reactor.Bed(bed.volume, bed.pressure_drop, bed.segments),
        )
        current = _state(result.outlet)
        streams[bed.outlet] = current


def _module_stream(state: Mapping[str, Any]) -> reactor.Stream:
    return reactor.Stream(dict(state["flows"]), state["T_C"] + 273.15, state["P_kPa"])


def _state(stream: reactor.Stream) -> dict[str, Any]:
    return {"T_C": stream.T - 273.15, "P_kPa": stream.P, "flows": dict(stream.flows)}


# -- the COM object model -------------------------------------------------------------


class _Strict:
    """A stand-in COM object: a member it does not have raises AttributeError, and so
    does a put on a member that is not in ``_writable``."""

    _writable: frozenset[str] = frozenset()

    def __setattr__(self, name: str, value: Any) -> None:
        if name.startswith("_"):
            object.__setattr__(self, name, value)
        elif name in self._writable:
            self._put(name, value)
        else:
            raise AttributeError(f"{type(self).__name__}: no writable member {name!r}")

    def _put(self, name: str, value: Any) -> None:  # pragma: no cover - overridden
        raise AttributeError(name)


class _Var(_Strict):
    """A RealVariable of ``owner``: its reads and writes go through ``read`` and
    ``write`` (``write`` None: read-only)."""

    def __init__(
        self,
        world: CompletedCase,
        kind: str,
        member: str,
        read: Callable[[str], float | None],
        write: Callable[[float, str], None] | None = None,
    ) -> None:
        self._world, self._kind, self._member = world, kind, member
        self._read, self._write = read, write

    def _use(self, method: str, access: str) -> str:
        return f"{self._kind}.{self._member}.{method}.{access}"

    @property
    def IsKnown(self) -> bool:
        self._world.used(self._use("IsKnown", "get"))
        value = self._read(None)
        return value is not None and value != SENTINEL

    def GetValue(self, unit: str) -> float:
        self._world.used(self._use("GetValue", "call"))
        value = self._read(unit)
        return SENTINEL if value is None else value

    def SetValue(self, value: float, unit: str) -> None:
        use = self._use("SetValue", "call")
        self._world.used(use)
        if self._write is None:
            raise StandinComError(f"{use}: read-only", E_ACCESSDENIED, E_ACCESSDENIED)
        if use in self._world.ignore_writes:
            return
        self._write(float(value), unit)


class _Names(_Strict):
    def __init__(
        self, world: CompletedCase, use: str, names: Callable[[], Iterable[str]]
    ):
        self._world, self._use, self._names = world, use, names

    @property
    def Names(self) -> tuple[str, ...] | None:
        self._world.used(self._use)
        return self._world.names(self._names())


def _unit(unit: str | None, wanted: str) -> None:
    """A value is read in one unit only; None (an ``IsKnown`` read) names none."""
    if unit is not None and unit != wanted:
        raise StandinComError(
            f"the stand-in reads this value in {wanted!r}, not {unit!r}"
        )


class _Stream(_Strict):
    """A material stream: its specified values (written) and its solved ones."""

    def __init__(self, world: CompletedCase, name: str) -> None:
        self._world, self._name = world, name

    def _value(self, key: str, unit: str, wanted: str) -> float | None:
        _unit(unit, wanted)
        return self._world.stream_value(self._name, key)

    def _specify(self, key: str, wanted: str) -> Callable[[float, str], None]:
        def write(value: float, unit: str) -> None:
            _unit(unit, wanted)
            self._world.specified.setdefault(self._name, {})[key] = value

        return write

    @property
    def Temperature(self) -> _Var:
        return _Var(
            self._world,
            "material_stream",
            "Temperature",
            lambda u: self._value("T_C", u, "C"),
            self._specify("T_C", "C"),
        )

    @property
    def Pressure(self) -> _Var:
        return _Var(
            self._world,
            "material_stream",
            "Pressure",
            lambda u: self._value("P_kPa", u, "kPa"),
            self._specify("P_kPa", "kPa"),
        )

    @property
    def MolarFlow(self) -> _Var:
        return _Var(
            self._world,
            "material_stream",
            "MolarFlow",
            lambda u: self._value("F", u, "kgmole/h"),
            self._specify("F", "kgmole/h"),
        )

    @property
    def MolarDensity(self) -> _Var:
        def read(unit: str) -> float | None:
            _unit(unit, "kgmole/m3")
            T, P = (
                self._world.stream_value(self._name, "T_C"),
                self._world.stream_value(self._name, "P_kPa"),
            )
            if T is None or P is None:
                return None
            return P / (self._world.z * reactor.R_GAS * (T + 273.15))

        return _Var(self._world, "material_stream", "MolarDensity", read)

    @property
    def ComponentMolarFraction(self) -> _Fractions:
        return _Fractions(self._world, self._name)

    @property
    def ComponentMolarFractionValue(self) -> tuple[float, ...]:
        self._world.used("material_stream.ComponentMolarFractionValue.get")
        x = self._world.specified.get(self._name, {}).get("x")
        if x is not None:
            return tuple(x)
        flows = self._world.flows(self._name)
        if flows is None:
            return tuple(SENTINEL for _ in self._world.components)
        total = math.fsum(flows)
        return tuple(f / total for f in flows)

    @property
    def ComponentMolarFlowValue(self) -> tuple[float, ...]:
        self._world.used("material_stream.ComponentMolarFlowValue.get")
        flows = self._world.flows(self._name)
        if flows is None:
            return tuple(SENTINEL for _ in self._world.components)
        return tuple(f / 3600.0 for f in flows)  # kgmole/s (registry)


class _Fractions(_Strict):
    def __init__(self, world: CompletedCase, name: str) -> None:
        self._world, self._name = world, name

    def SetValues(self, values: Iterable[float], unit: str) -> None:
        use = "material_stream.ComponentMolarFraction.SetValues.call"
        self._world.used(use)
        values = tuple(float(v) for v in values)
        if len(values) != len(self._world.components):
            raise StandinComError(
                f"{use}: {len(values)} fractions for {len(self._world.components)} components"
            )
        if use not in self._world.ignore_writes:
            self._world.specified.setdefault(self._name, {})["x"] = values


class _EnergyStream(_Strict):
    def __init__(self, world: CompletedCase, name: str) -> None:
        self._world, self._name = world, name

    @property
    def HeatFlow(self) -> _Var:
        def read(unit: str) -> float | None:
            _unit(unit, "kW")
            return (
                self._world.values["duties"].get(self._name)
                if self._world.solved
                else None
            )

        return _Var(self._world, "energy_stream", "HeatFlow", read)

    def SetUtilityTagName(self, tag: str) -> None:
        use = "energy_stream.SetUtilityTagName.call"
        self._world.used(use)
        if tag in self._world.unknown_tags:
            raise StandinComError(f"{use}: HYSYS knows no utility {tag!r}")
        if use not in self._world.ignore_writes:
            self._world.tags[self._name] = tag

    def GetUtilityTagName(self) -> str:
        self._world.used("energy_stream.GetUtilityTagName.call")
        return self._world.tags.get(self._name, "")


class _ReactionSetRef(_Strict):
    """What a PFR's ``ReactionSet`` returns: the set, read by its ``name``."""

    def __init__(self, world: CompletedCase, name: str) -> None:
        self._world, self._set_name = world, name

    @property
    def name(self) -> str:
        self._world.used("reaction_set.name.get")
        return self._set_name


class _Operation(_Strict):
    """An operation of the main flowsheet, its members by its TypeName."""

    _MEMBERS = {
        "heaterop": {"PressureDrop", "DutyValue"},
        "coolerop": {"PressureDrop"},
        "pumpop": {"AdiabaticEfficiencyValue"},
        "compressor": {"CompAdiabaticEffValue"},
        "tankop": {"VesselPressureDrop"},
        "flashtank": {"VesselPressureDrop"},
        "teeop": {"AttachedProducts", "SplitsValue"},
        "mixerop": set(),
        "pfreactorop": {
            "PressureDropValue",
            "TubeDiameterValue",
            "TubeLengthValue",
            "NumberOfTubes",
            "NumberOfSegments",
            "VoidFraction",
            "ReactionSet",
            "HeatFlow",
        },
        "recycle": {
            "IsIgnored",
            "RecycleConvergence",
            "MaximumIterationsValue",
            "IterationNumberValue",
            "FlowSensitivityValue",
            "TempSensitivityValue",
            "PresSensitivityValue",
            "CompSensitivityValue",
            "EnthSensitivityValue",
            "VapFracSensitivityValue",
        },
        "distillation": {"ColumnFlowsheet"},
    }
    _PUTS = {
        "pumpop": {"AdiabaticEfficiencyValue"},
        "compressor": {"CompAdiabaticEffValue"},
        "teeop": {"SplitsValue"},
        "pfreactorop": {
            "PressureDropValue",
            "TubeDiameterValue",
            "TubeLengthValue",
            "NumberOfSegments",
            "ReactionSet",
        },
        "recycle": {
            "IsIgnored",
            "MaximumIterationsValue",
            "FlowSensitivityValue",
            "TempSensitivityValue",
            "PresSensitivityValue",
            "CompSensitivityValue",
            "EnthSensitivityValue",
            "VapFracSensitivityValue",
        },
    }
    _KIND = {
        "heaterop": "heater",
        "coolerop": "cooler",
        "pumpop": "pump",
        "compressor": "compressor",
        "tankop": "vessel",
        "flashtank": "vessel",
        "teeop": "tee",
        "mixerop": "mixer",
        "pfreactorop": "pfr",
        "recycle": "recycle",
        "distillation": "column",
    }

    def __init__(self, world: CompletedCase, name: str) -> None:
        self._world, self._name = world, name
        self._type = world.operations[name]["type"]
        self._kind = self._KIND[self._type]
        self._writable = frozenset(self._PUTS.get(self._type, ()))

    @property
    def _state(self) -> dict[str, Any]:
        return self._world.state[self._name]

    def __getattr__(self, member: str) -> Any:
        if member.startswith("_") or member not in self._MEMBERS.get(self._type, ()):
            raise AttributeError(
                f"{self._type} {self._name!r}: the stand-in has no member {member!r}"
            )
        world = self._world
        if member in ("PressureDrop", "VesselPressureDrop"):

            def read(unit: str) -> float | None:
                _unit(unit, "kPa")
                return self._state.get(member)

            def write(value: float, unit: str) -> None:
                _unit(unit, "kPa")
                self._state[member] = value

            return _Var(world, self._kind, member, read, write)
        if member == "HeatFlow":

            def heat(unit: str) -> float | None:
                _unit(unit, "kW")
                return 0.0 if world.solved else None

            return _Var(world, self._kind, member, heat)
        if member == "AttachedProducts":
            return _Names(
                world,
                "unit_operation.AttachedProducts.Names.get",
                lambda: world.operations[self._name]["products"],
            )
        if member == "ColumnFlowsheet":
            world.used("column.ColumnFlowsheet.get")
            return _ColumnFlowsheet(world, self._name)
        use = f"{self._kind}.{member}.get"
        world.used(use)
        if member == "DutyValue":
            energy = world.operations[self._name]["energy"]
            return (
                world.values["duties"].get(energy[0], SENTINEL)
                if world.solved and energy
                else SENTINEL
            )
        if member == "RecycleConvergence":
            return world.recycle_state(self._name)
        if member == "IterationNumberValue":
            return 2 if world.solved else 0
        if member == "ReactionSet":
            name = self._state.get("ReactionSet")
            if name is None:
                raise StandinComError(f"{use}: no reaction set is attached")
            if world.after_end_law == "p18":
                raise StandinComError(f"{use}: after the write on SRK (E_FAIL, run 1c)")
            return _ReactionSetRef(world, name)
        value = self._state.get(member)
        if value is None:
            raise StandinComError(f"{use}: never written (the stand-in's empty value)")
        return value

    def _put(self, member: str, value: Any) -> None:
        use = f"{self._kind}.{member}.put"
        self._world.used(use)
        if use in self._world.ignore_writes:
            return
        if member == "ReactionSet":
            if not isinstance(value, _SetHandle):
                raise StandinComError(f"{use}: takes a reaction set object")
            if value._set_name not in self._world.reaction_sets:
                raise StandinComError(
                    f"{use}: no reaction set {value._set_name!r} in the case"
                )
            value = value._set_name
        elif member == "SplitsValue":
            value = tuple(float(v) for v in value)
            if len(value) != len(self._world.operations[self._name]["products"]):
                raise StandinComError(f"{use}: one split per product")
        elif member == "NumberOfSegments":
            self._world.segment_writes.append((self._name, value, self._world.held))
        self._state[member] = value


class _Collection(_Strict):
    def __init__(
        self,
        world: CompletedCase,
        prefix: str,
        items: Callable[[], Iterable[str]],
        make: Callable[[str], Any],
    ):
        self._world, self._prefix, self._items, self._make = world, prefix, items, make

    @property
    def Names(self) -> tuple[str, ...] | None:
        self._world.used(f"{self._prefix}.Names.get")
        return self._world.names(self._items())

    def Item(self, name: Any) -> Any:
        self._world.used(f"{self._prefix}.Item.get")
        if self._world.closed:
            raise StandinComError("the case is closed: this handle is gone")
        if name not in tuple(self._items()):
            raise StandinComError(f"{self._prefix}: no item {name!r}")
        return self._make(name)


class _Flowsheet(_Strict):
    def __init__(self, world: CompletedCase) -> None:
        self._world = world

    @property
    def Operations(self) -> _Collection:
        return _Collection(
            self._world,
            "flowsheet.Operations",
            lambda: self._world.operations,
            lambda n: _Operation(self._world, n),
        )

    @property
    def MaterialStreams(self) -> _Collection:
        return _Collection(
            self._world,
            "flowsheet.MaterialStreams",
            lambda: self._world.material_streams,
            lambda n: _Stream(self._world, n),
        )

    @property
    def EnergyStreams(self) -> _Collection:
        return _Collection(
            self._world,
            "flowsheet.EnergyStreams",
            lambda: self._world.energy_streams,
            lambda n: _EnergyStream(self._world, n),
        )


class _Stage(_Strict):
    def __init__(self, world: CompletedCase, name: str) -> None:
        self._world, self._stage = world, name

    @property
    def name(self) -> str:
        self._world.used("separation_stage.name.get")
        return self._stage


class _TraySection(_Strict):
    def __init__(self, world: CompletedCase, column: str) -> None:
        self._world, self._column = world, column

    @property
    def _col(self) -> dict[str, Any]:
        return self._world.columns[self._column]

    @property
    def NumberOfTrays(self) -> int:
        self._world.used("tray_section.NumberOfTrays.get")
        return self._col["trays"]

    @property
    def FeedStages(self) -> _Names:
        return _Names(
            self._world,
            "tray_section.FeedStages.Names.get",
            lambda: self._col["feed_stages"],
        )

    def _pressure(self, key: str, member: str) -> _Var:
        def read(unit: str) -> float | None:
            _unit(unit, "kPa")
            return self._col[key]

        def write(value: float, unit: str) -> None:
            _unit(unit, "kPa")
            self._col[key] = value

        return _Var(self._world, "tray_section", member, read, write)

    @property
    def TopStagePressure(self) -> _Var:
        return self._pressure("top_kPa", "TopStagePressure")

    @property
    def BottomStagePressure(self) -> _Var:
        return self._pressure("bottom_kPa", "BottomStagePressure")


class _Condenser(_Strict):
    def __init__(self, world: CompletedCase, column: str) -> None:
        self._world, self._column = world, column

    @property
    def SeparationStage(self) -> _Stage:
        self._world.used("condenser.SeparationStage.get")
        return _Stage(self._world, "Condenser")


_GOAL_FACTORS = {"": 1.0, "C": 1.0, "kgmole/h": 1.0 / 3600.0}


class _Spec(_Strict):
    """A column specification. ``GoalValue`` reads raise while the column has not run
    (registry ``column_specification.GoalValue.get.2``)."""

    _writable = frozenset({"IsActive", "GoalValue", "SpecifiedStage"})

    def __init__(self, world: CompletedCase, column: str, name: str) -> None:
        self._world, self._column, self._spec_name = world, column, name

    @property
    def _record(self) -> dict[str, Any]:
        return self._world.columns[self._column]["spec_state"][self._spec_name]

    @property
    def GoalValue(self) -> float:
        use = "column_specification.GoalValue.get"
        self._world.used(use)
        if not self._world.column_ran or self._record.get("goal") is None:
            raise StandinComError(f"{use}: the spec is empty or the column unsolved")
        return self._record["goal"]

    @property
    def Goal(self) -> _Var:
        def write(value: float, unit: str) -> None:
            if unit not in _GOAL_FACTORS:
                raise StandinComError(f"no goal in {unit!r}")
            self._record["goal"] = value * _GOAL_FACTORS[unit]

        return _Var(
            self._world,
            "column_specification",
            "Goal",
            lambda u: self._record.get("goal"),
            write,
        )

    @property
    def SpecifiedStage(self) -> _Stage:
        self._world.used("column_specification.SpecifiedStage.get")
        stage = self._record.get("stage")
        if stage is None:
            raise StandinComError("column_specification.SpecifiedStage.get: not bound")
        return _Stage(self._world, stage)

    def _put(self, member: str, value: Any) -> None:
        use = f"column_specification.{member}.put"
        self._world.used(use)
        if use in self._world.ignore_writes:
            return
        if member == "IsActive":
            self._record["active"] = bool(value)
        elif member == "GoalValue":
            self._record["goal"] = float(value)
        else:
            if not isinstance(value, _Stage):
                raise StandinComError(f"{use}: takes a stage object")
            self._record["stage"] = value._stage


class _ColumnFlowsheet(_Strict):
    def __init__(self, world: CompletedCase, column: str) -> None:
        self._world, self._column = world, column

    @property
    def _col(self) -> dict[str, Any]:
        return self._world.columns[self._column]

    @property
    def Operations(self) -> _Collection:
        col = self._col

        def make(name: str) -> Any:
            if name == col["tray_section"]:
                return _TraySection(self._world, self._column)
            return _Condenser(self._world, self._column)

        return _Collection(
            self._world,
            "column_flowsheet.Operations",
            lambda: (col["tray_section"], col["condenser"]),
            make,
        )

    @property
    def Specifications(self) -> _Specifications:
        return _Specifications(self._world, self._column)

    @property
    def EnergyStreams(self) -> _Collection:
        return _Collection(
            self._world,
            "column_flowsheet.EnergyStreams",
            lambda: self._col["energy_streams"],
            lambda n: _EnergyStream(self._world, n),
        )

    @property
    def ActiveSpecifications(self) -> _Names:
        return _Names(
            self._world,
            "column_flowsheet.ActiveSpecifications.Names.get",
            lambda: [n for n, s in self._col["spec_state"].items() if s["active"]],
        )

    @property
    def CfsConverged(self) -> bool:
        self._world.used("column_flowsheet.CfsConverged.get")
        return self._world.column_converged

    @property
    def SolvingStatus(self) -> bool:
        self._world.used("column_flowsheet.SolvingStatus.get")
        if self._world.column_solving_reads > 0:
            self._world.column_solving_reads -= 1
            return True
        return False

    @property
    def DegreesOfFreedom(self) -> int:
        self._world.used("column_flowsheet.DegreesOfFreedom.get")
        active = sum(s["active"] for s in self._col["spec_state"].values())
        return 3 - active

    def Run(self) -> None:
        self._world.used("column_flowsheet.Run.call")
        self._world.runs += 1
        self._world.solve()


class _Specifications(_Strict):
    def __init__(self, world: CompletedCase, column: str) -> None:
        self._world, self._column = world, column

    @property
    def _state(self) -> dict[str, Any]:
        return self._world.columns[self._column]["spec_state"]

    @property
    def Names(self) -> tuple[str, ...] | None:
        self._world.used("column_flowsheet.Specifications.Names.get")
        return self._world.names(self._state)

    def Item(self, name: str) -> _Spec:
        self._world.used("column_flowsheet.Specifications.Item.get")
        if name not in self._state:
            raise StandinComError(f"no specification {name!r}")
        return _Spec(self._world, self._column, name)

    def Add(self, name: str, kind: str) -> _Spec:
        use = "column_flowsheet.Specifications.Add.call"
        self._world.used(use)
        if kind != "clmtempspec" or name in self._state:
            raise StandinComError(f"{use}: the stand-in adds only a new clmtempspec")
        self._state[name] = {"type": kind, "active": False, "goal": None, "stage": None}
        return _Spec(self._world, self._column, name)


class _KineticReaction(_Strict):
    _writable = frozenset(
        {
            "ReactantStoichCoefValue",
            "ComponentForwardOrderValue",
            "ComponentReverseOrderValue",
            "Basis",
            "ReactionPhase",
            "ForwardFrequencyFactor",
            "ForwardActivationEnergy",
            "ForwardTemperatureExponent",
            "ReverseFrequencyFactor",
            "ReverseActivationEnergy",
            "ReverseTemperatureExponent",
        }
    )
    _UNITS = {2: ("kPa", "kgmole/m3-s"), 3: ("kgmole/m3", "kgmole/m3-s")}

    def __init__(self, world: CompletedCase, name: str) -> None:
        self._world, self._rxn = world, name

    @property
    def _state(self) -> dict[str, Any]:
        return self._world.reactions[self._rxn]

    @property
    def Reactants(self) -> _Adder:
        def add(name: str) -> None:
            if name not in self._world.components:
                raise StandinComError(f"no component {name!r}")
            self._state["reactants"].append(name)

        return _Adder(self._world, "kinetic_reaction.Reactants.Add.call", add)

    def __getattr__(self, member: str) -> Any:
        if member.startswith("_") or (
            member not in self._writable and member not in ("BasisUnits", "RateUnits")
        ):
            raise AttributeError(
                f"kinetic reaction: the stand-in has no member {member!r}"
            )
        use = f"kinetic_reaction.{member}.get"
        self._world.used(use)
        state = self._state
        if member in ("BasisUnits", "RateUnits"):
            units = self._world.basis_units.get(
                state.get("Basis"), self._UNITS.get(state.get("Basis"), ("", ""))
            )
            return units[0] if member == "BasisUnits" else units[1]
        if member not in state:
            raise StandinComError(
                f"{use}: never written (DISP_E_EXCEPTION with E_FAIL)"
            )
        if self._world.after_end_law == "p18" and state.get("_ended"):
            # run 1c (probe 18): after EndBasisChange, the solver held, on SRK
            if member == "ReactantStoichCoefValue":
                return tuple(SENTINEL for _ in state["reactants"])
            if member.startswith(("Forward", "Reverse")):
                raise StandinComError(f"{use}: after EndBasisChange (E_FAIL, run 1c)")
        value = state[member]
        return tuple(value) if isinstance(value, list) else value

    def _put(self, member: str, value: Any) -> None:
        use = f"kinetic_reaction.{member}.put"
        self._world.used(use)
        if use in self._world.ignore_writes:
            return
        if isinstance(value, tuple | list):
            value = [float(v) for v in value]
            if len(value) != len(self._state["reactants"]):
                raise StandinComError(f"{use}: one value per reactant")
        self._state[member] = value


class _Adder(_Strict):
    def __init__(
        self, world: CompletedCase, use: str, add: Callable[[str], Any]
    ) -> None:
        self._world, self._use, self._add = world, use, add

    def Add(self, name: str) -> Any:
        self._world.used(self._use)
        return self._add(name)


class _ActiveReactions(_Strict):
    """A set's active reactions: ``Add`` and ``Names``."""

    def __init__(
        self, world: CompletedCase, set_name: str, add: Callable[[str], Any]
    ) -> None:
        self._world, self._set_name, self._add = world, set_name, add

    def Add(self, name: str) -> Any:
        self._world.used("reaction_set.ActiveReactions.Add.call")
        return self._add(name)

    @property
    def Names(self) -> tuple[str, ...] | None:
        self._world.used("reaction_set.ActiveReactions.Names.get")
        return self._world.names(self._world.reaction_sets.get(self._set_name, ()))


class _SetHandle(_Strict):
    """A reaction set, as ``ReactionSets.Add`` and ``ReactionSets.Item`` return it."""

    def __init__(self, world: CompletedCase, name: str) -> None:
        self._world, self._set_name = world, name

    @property
    def ActiveReactions(self) -> _ActiveReactions:
        def add(name: str) -> None:
            if name not in self._world.reactions:
                raise StandinComError(f"no reaction {name!r}")
            self._world.reaction_sets[self._set_name].append(name)
            # probe 10: the activation sets Basis 3 and ReactionPhase 1 (liquid)
            reaction = self._world.reactions[name]
            reaction.update(Basis=3, ReactionPhase=1)
            if self._world.activation_resets_orders:  # what probe 14's re-read guards
                reaction["ComponentForwardOrderValue"] = [
                    1.0 for _ in reaction["reactants"]
                ]

        if "reaction_set.ActiveReactions.Add.call" in self._world.ignore_writes:
            return _ActiveReactions(self._world, self._set_name, lambda name: None)
        return _ActiveReactions(self._world, self._set_name, add)

    def AssociateFluidPackage(self, package: Any) -> None:
        use = "reaction_set.AssociateFluidPackage.call"
        self._world.used(use)
        if not isinstance(package, _Package):
            raise StandinComError(f"{use}: takes the fluid package")
        self._world.package_sets.append(self._set_name)


class _RPM(_Strict):
    def __init__(self, world: CompletedCase) -> None:
        self._world = world

    @property
    def ReactionSets(self) -> _ReactionSets:
        return _ReactionSets(self._world)

    @property
    def Reactions(self) -> _Reactions:
        return _Reactions(self._world)


class _ReactionSets(_Strict):
    def __init__(self, world: CompletedCase) -> None:
        self._world = world

    @property
    def Names(self) -> tuple[str, ...] | None:
        self._world.used("reaction_package_manager.ReactionSets.Names.get")
        if self._world.case_sets_hidden:
            return self._world.names(())
        return self._world.names(self._world.reaction_sets)

    def Add(self, name: str) -> _SetHandle:
        use = "reaction_package_manager.ReactionSets.Add.call"
        self._world.used(use)
        if not self._world.in_basis_change:
            raise StandinComError(f"{use}: outside a basis change")
        if name in self._world.reaction_sets:
            raise StandinComError(f"{use}: {name!r} exists")
        self._world.reaction_sets[name] = []
        return _SetHandle(self._world, name)

    def Item(self, name: str) -> _SetHandle:
        use = "reaction_package_manager.ReactionSets.Item.get"
        self._world.used(use)
        if name not in self._world.reaction_sets:
            raise StandinComError(f"{use}: no set {name!r}")
        return _SetHandle(self._world, name)


class _Reactions(_Strict):
    def __init__(self, world: CompletedCase) -> None:
        self._world = world

    def Add(self, name: str, kind: str) -> _KineticReaction:
        use = "reaction_package_manager.Reactions.Add.call"
        self._world.used(use)
        if not self._world.in_basis_change:
            raise StandinComError(f"{use}: outside a basis change")
        if kind != "kineticrxn" or name in self._world.reactions:
            raise StandinComError(f"{use}: the stand-in adds only a new kineticrxn")
        self._world.reactions[name] = {"reactants": []}
        return _KineticReaction(self._world, name)

    @property
    def Names(self) -> tuple[str, ...] | None:
        self._world.used("reaction_package_manager.Reactions.Names.get")
        return self._world.names(self._world.reactions)

    def Item(self, name: str) -> _KineticReaction:
        use = "reaction_package_manager.Reactions.Item.get"
        self._world.used(use)
        if name not in self._world.reactions:
            raise StandinComError(f"{use}: no reaction {name!r}")
        return _KineticReaction(self._world, name)


class _Package(_Strict):
    def __init__(self, world: CompletedCase) -> None:
        self._world = world

    @property
    def PropertyPackageName(self) -> str:
        self._world.used("fluid_package.PropertyPackageName.get")
        return self._world.package

    @property
    def Components(self) -> _Names:
        return _Names(
            self._world,
            "fluid_package.Components.Names.get",
            lambda: self._world.components,
        )

    @property
    def ReactionPackage(self) -> _PackageSets:
        return _PackageSets(self._world)


class _PackageSets(_Strict):
    def __init__(self, world: CompletedCase) -> None:
        self._world = world

    @property
    def ReactionSets(self) -> _Names:
        return _Names(
            self._world,
            "fluid_package.ReactionPackage.ReactionSets.Names.get",
            lambda: self._world.package_sets,
        )


class _FluidPackages(_Strict):
    def __init__(self, world: CompletedCase) -> None:
        self._world = world

    def Item(self, index: Any) -> _Package:
        self._world.used("basis_manager.FluidPackages.Item.get")
        if index != 0:
            raise StandinComError("the case holds one fluid package, Item(0)")
        return _Package(self._world)


class _BasisManager(_Strict):
    def __init__(self, world: CompletedCase) -> None:
        self._world = world

    @property
    def FluidPackages(self) -> _FluidPackages:
        return _FluidPackages(self._world)

    @property
    def ReactionPackageManager(self) -> _RPM:
        self._world.used("simulation_case.BasisManager.ReactionPackageManager.get")
        return _RPM(self._world)

    def StartBasisChange(self) -> None:
        self._world.used("basis_manager.StartBasisChange.call")
        self._world.in_basis_change = True

    def EndBasisChange(self) -> None:
        self._world.used("basis_manager.EndBasisChange.call")
        self._world.in_basis_change = False
        if self._world.after_end_sets == "package_lost":
            self._world.package_sets.clear()
        elif self._world.after_end_sets == "case_lost":
            self._world.case_sets_hidden = True
        for reaction in self._world.reactions.values():
            reaction["_ended"] = True


class _Solver(_Strict):
    _writable = frozenset({"CanSolve"})

    def __init__(self, world: CompletedCase) -> None:
        self._world = world

    @property
    def IsSolving(self) -> bool:
        self._world.used("solver.IsSolving.get")
        if self._world.solving_reads > 0:
            self._world.solving_reads -= 1
            return True
        return False

    def _put(self, name: str, value: Any) -> None:
        self._world.used("solver.CanSolve.put")
        was_held = self._world.held
        self._world.held = not value
        if was_held and value:
            self._world.releases += 1
            self._world.solve()


class _Case(_Strict):
    def __init__(self, world: CompletedCase) -> None:
        self._world = world

    @property
    def Flowsheet(self) -> _Flowsheet:
        self._world.used("simulation_case.Flowsheet.get")
        return _Flowsheet(self._world)

    @property
    def BasisManager(self) -> _BasisManager:
        self._world.used("simulation_case.BasisManager.get")
        return _BasisManager(self._world)

    @property
    def Solver(self) -> _Solver:
        self._world.used("simulation_case.Solver.get")
        return _Solver(self._world)

    def Activate(self) -> None:
        self._world.used("simulation_case.Activate.call")

    def SaveAs(self, path: str) -> None:
        self._world.used("simulation_case.SaveAs.call")
        self._world.saves.append((path, self._world.held))
        if self._world.held or not self._world.save_writes:
            return  # registry simulation_case.SaveAs.call.4: held after structural changes, no file
        Path(path).write_bytes(b"stand-in base case\n")

    def Close(self, save: bool) -> None:
        self._world.used("simulation_case.Close.call")
        self._world.closed = True


class _Cases(_Strict):
    def __init__(self, world: CompletedCase) -> None:
        self._world = world

    def Open(self, path: str) -> _Case:
        self._world.used("application.SimulationCases.Open.call")
        self._world.closed = False
        return _Case(self._world)


class _App(_Strict):
    _writable = frozenset({"Visible"})

    def __init__(self, world: CompletedCase) -> None:
        self._world = world

    @property
    def SimulationCases(self) -> _Cases:
        return _Cases(self._world)

    def _put(self, name: str, value: Any) -> None:
        self._world.used("application.Visible.put")

    def Quit(self) -> None:
        self._world.used("application.Quit.call")
        self._world.table.threads.pop(PID, None)


# -- the stand-in's state -------------------------------------------------------------


def load_inventory() -> dict[str, Any]:
    return json.loads(CASE_FILE.read_text(encoding="utf-8"))


class CompletedCase:
    """The stand-in's state: the inventory, the process table, the timers, the clock,
    the solve model and the log of every member used (``accesses``)."""

    def __init__(
        self,
        inventory: dict[str, Any] | None = None,
        *,
        values: dict[str, Any] | None = None,
        fail_at: Mapping[str, Any] | None = None,
        ignore_writes: Iterable[str] = (),
        column_converges: bool | None = None,
        recycle_results: Mapping[str, int] | None = None,
        segments: int | None = None,
        unknown_tags: Iterable[str] = (),
        basis_units: Mapping[int, tuple[str, str]] | None = None,
        save_writes: bool = True,
        solving_reads: int = 0,
        z: float = STANDIN_Z,
        empty_names_none: bool = False,
        column_solving_reads: int = 0,
        products_known: bool | None = None,
        after_end_law: str = "kept",
        bed_physics: bool = True,
        after_solve: Callable[[CompletedCase], None] | None = None,
        activation_resets_orders: bool = False,
        after_end_sets: str = "kept",
    ) -> None:
        """``column_converges`` None follows the active specifications, a bool fixes the
        column's result, a list gives one result per solve (its last one kept);
        ``empty_names_none`` makes an empty collection's ``Names`` return None (the
        registry's "a Names that returned nothing"); ``column_solving_reads`` the number
        of reads of ``SolvingStatus`` that read True; ``products_known`` False keeps the
        column's products unknown whatever ``CfsConverged`` reads (two facts, registry
        ``column_flowsheet.CfsConverged.get.2``); ``after_end_law`` ``"p18"`` reads the
        law after ``EndBasisChange`` and a bed's ``ReactionSet`` as run 1c did;
        ``bed_physics`` solves each bed from what was written to it (its tube length,
        count and diameter, its pressure drop and segments, the law of its set);
        ``after_solve`` runs after each solve; ``activation_resets_orders`` makes
        ``ActiveReactions.Add`` set every forward order to 1; ``after_end_sets``
        ``"package_lost"`` or ``"case_lost"`` drops the set from the package's or the
        case's sets at ``EndBasisChange``."""
        data = copy.deepcopy(inventory if inventory is not None else load_inventory())
        self.package = data["package"]["name"]
        self.components = list(data["package"]["components"])
        self.package_sets: list[str] = list(data["package"]["reaction_sets"])
        self.operations: dict[str, dict[str, Any]] = data["operations"]
        self.material_streams: list[str] = data["material_streams"]
        self.energy_streams: list[str] = data["energy_streams"]
        self.columns: dict[str, dict[str, Any]] = data["columns"]
        for column in self.columns.values():
            column["spec_state"] = {
                name: {
                    "type": kind,
                    "active": name in column["active_specs"],
                    "goal": None,
                    "stage": None,
                }
                for name, kind in column["specs"].items()
            }
        self.state: dict[str, dict[str, Any]] = {}
        for name, op in self.operations.items():
            if op["type"] == "pfreactorop":
                self.state[name] = dict(data["pfr_defaults"])
                if segments is not None:
                    self.state[name]["NumberOfSegments"] = segments
            elif op["type"] == "recycle":
                self.state[name] = dict(data["recycle_defaults"])
            elif op["type"] == "teeop":
                # the fork's build splits a tee evenly until D1 writes it (test data)
                share = 1.0 / len(op["products"])
                self.state[name] = {"SplitsValue": tuple(share for _ in op["products"])}
            else:
                self.state[name] = {}
        self.values = values if values is not None else oracle_values()
        self.fail_at = dict(fail_at or {})
        self.ignore_writes = set(ignore_writes)
        self.column_converges = column_converges
        self.recycle_results = dict(recycle_results or {})
        self.unknown_tags = set(unknown_tags)
        self.basis_units = dict(basis_units or {})
        self.save_writes = save_writes
        self.solving_reads = solving_reads
        self.z = z
        self.empty_names_none = empty_names_none
        self.column_solving_reads = column_solving_reads
        self.products_known = products_known
        self.after_end_law = after_end_law
        self.bed_physics = bed_physics
        self.after_solve = after_solve
        self.activation_resets_orders = activation_resets_orders
        self.after_end_sets = after_end_sets
        self.case_sets_hidden = False
        self.specified: dict[str, dict[str, Any]] = {}
        self.tags: dict[str, str] = {}
        self.reaction_sets: dict[str, list[str]] = {}
        self.reactions: dict[str, dict[str, Any]] = {}
        self.segment_writes: list[tuple[str, Any, bool]] = []
        self.saves: list[tuple[str, bool]] = []
        self.held = False
        self.in_basis_change = False
        self.closed = False
        self.solved = False
        self.column_ran = False
        self.column_converged = False
        self.releases = 0
        self.runs = 0
        self.accesses: list[str] = []
        self.table = StandinTable()
        self.timers = ManualTimers()
        self.clock = FakeClock()

    # -- the process
    def dispatch(self, prog_id: str) -> _App:
        self.table.threads[PID] = 1
        return _App(self)

    # -- the log and the failures
    def used(self, use: str) -> None:
        """Log a use. A use named in ``fail_at`` raises at its chosen use (1 by default):
        ``"raise"``, ``"access_denied"`` or ``"stall"``."""
        if PID not in self.table.threads:
            raise StandinComError(
                f"{use}: the server is gone", RPC_S_CALL_FAILED, RPC_S_CALL_FAILED
            )
        self.accesses.append(use)
        plan = self.fail_at.get(use)
        if plan is None:
            return
        kind, n = (plan, 1) if isinstance(plan, str) else plan
        if self.accesses.count(use) != n:
            return
        if kind == "stall":
            self.timers.fire_running()
            raise StandinComError(
                f"{use}: the server was killed (the test's stall)",
                RPC_S_CALL_FAILED,
                RPC_S_CALL_FAILED,
            )
        if kind == "access_denied":
            raise StandinComError(
                f"{use}: E_ACCESSDENIED (the test's choice)",
                E_ACCESSDENIED,
                E_ACCESSDENIED,
            )
        raise StandinComError(f"{use} raised (the test's choice)")

    def names(self, items: Iterable[str]) -> tuple[str, ...] | None:
        names = tuple(items)
        return None if not names and self.empty_names_none else names

    # -- the solve model (the beds by the reactor module, no other physics)
    def _column_ok(self) -> bool:
        if isinstance(self.column_converges, list):
            if len(self.column_converges) > 1:
                return self.column_converges.pop(0)
            return self.column_converges[0]
        if self.column_converges is not None:
            return self.column_converges
        for column in self.columns.values():
            active = [s for s in column["spec_state"].values() if s["active"]]
            if (
                len(active) != 3
                or column["top_kPa"] is None
                or column["bottom_kPa"] is None
            ):
                return False
        return True

    def solve(self) -> None:
        if self.held:
            return
        self.solved = True
        self.column_ran = True
        self.column_converged = self._column_ok()
        if self.bed_physics:
            self._solve_beds()
        if self.after_solve is not None:
            self.after_solve(self)

    def _written_law(self, beds: list[str]) -> Any:
        """The law of the one set every bed holds, as written; None when it is not
        complete or not one the stand-in models (a reverse term, a liquid phase)."""
        sets = {self.state[b].get("ReactionSet") for b in beds}
        if len(sets) != 1 or None in sets:
            return None
        reactions = self.reaction_sets.get(next(iter(sets))) or []
        if len(reactions) != 1:
            return None
        r = self.reactions[reactions[0]]
        try:
            orders = [float(v) for v in r["ComponentForwardOrderValue"]]
            basis = {3: "concentration", 2: "partial_pressure"}[r["Basis"]]
            if r["ReverseFrequencyFactor"] != 0.0 or r["ReactionPhase"] != 0:
                return None
            return SimpleNamespace(
                reactants=tuple(r["reactants"]),
                stoichiometry=tuple(float(v) for v in r["ReactantStoichCoefValue"]),
                forward_orders=tuple(orders),
                order_sum=math.fsum(orders),
                basis=basis,
                A=float(r["ForwardFrequencyFactor"]),
                E=float(r["ForwardActivationEnergy"]),
                beta=float(r["ForwardTemperatureExponent"]),
                base_component=r["reactants"][0],
            )
        except (KeyError, TypeError, ValueError, IndexError):
            return None

    def _solve_beds(self) -> None:
        """Each bed's outlet by the reactor module from what was written to the bed and
        its set; a bed that cannot be solved leaves its outlet unknown."""
        beds = [n for n, op in self.operations.items() if op["type"] == "pfreactorop"]
        if not beds:
            return
        law = self._written_law(beds)
        plans = []
        for name in beds:
            s, op = self.state[name], self.operations[name]
            try:
                volume = (
                    math.pi
                    / 4.0
                    * float(s["TubeDiameterValue"]) ** 2
                    * float(s["NumberOfTubes"])
                    * float(s["TubeLengthValue"])
                )
                plans.append(
                    SimpleNamespace(
                        inlet=op["feeds"][0],
                        outlet=op["products"][0],
                        volume=volume,
                        pressure_drop=float(s["PressureDropValue"]),
                        segments=int(s["NumberOfSegments"]),
                    )
                )
            except (KeyError, TypeError, ValueError):
                plans = []
                break
        if law is None or not plans:
            for name in beds:
                self.values["streams"].pop(self.operations[name]["products"][0], None)
            return
        two_bed_values(self.values, law, plans, z=self.z)

    def recycle_state(self, name: str) -> int:
        if self.state[name]["IsIgnored"]:
            return 2
        if not self.solved:
            return 0
        if not self.column_converged:
            return 0
        return self.recycle_results.get(name, 1)

    def column_products(self) -> set[str]:
        return {
            n
            for op in self.operations.values()
            if op["type"] == "distillation"
            for n in op["products"]
        }

    def stream_value(self, name: str, key: str) -> float | None:
        given = self.specified.get(name, {})
        if key in given:
            return given[key]
        if not self.solved or (
            not self.products_are_known() and name in self.column_products()
        ):
            return None
        state = self.values["streams"].get(name)
        if state is None:
            return None
        if key == "F":
            return math.fsum(state["flows"].values())
        return state.get(key)

    def products_are_known(self) -> bool:
        if self.products_known is not None:
            return self.products_known
        return self.column_converged

    def flows(self, name: str) -> list[float] | None:
        if not self.solved or (
            not self.products_are_known() and name in self.column_products()
        ):
            return None
        state = self.values["streams"].get(name)
        if state is None:
            return None
        return [float(state["flows"].get(c, 0.0)) for c in self.components]


FIXTURES = HERE / "fixtures"
SAMPLE_FILE = FIXTURES / "cs4" / "d0_record_sample.json"
BLOCK_FILE = FIXTURES / "cs4" / "cs4_completion.json"
SPEC_FILE = FIXTURES / "cs4_inputs" / "spec_manifest.json"
BASIS_FILE = FIXTURES / "cs4_inputs" / "design_basis.json"

TEST_VOLUMES = (30.0, 11.0)
"""The beds' volumes of the test manifest (m3): test values, never predictions (the cs4
file leaves them out: they wait for the oracle)."""
TEST_UTILITIES = {"E-103": "MP Steam", "reboiler": "MP Steam"}
"""The two utilities of the test manifest: test values (both wait for Haochen)."""

UTILITIES = {
    "LP Steam": {"hysys_utility_tag": "LP Steam", "needs_tag": True},
    "MP Steam": {"hysys_utility_tag": "MP Steam", "needs_tag": True},
    "HP Steam": {"hysys_utility_tag": "HP Steam", "needs_tag": True},
    "Cooling Water": {"hysys_utility_tag": "Cooling Water", "needs_tag": True},
    "Refrigeration": {"hysys_utility_tag": "Refrigerant 1", "needs_tag": True},
    "Electricity": {"hysys_utility_tag": "Power", "needs_tag": False},
    "Fired Heat": {"hysys_utility_tag": "Fired Heat (1000)", "needs_tag": True},
}
"""The utilities table as the caller hands it: the template workbook's
``hysys_utility_tag`` column and the settings catalogue's ``needs_tag``."""


def load_json(path: Path) -> Any:
    return json.loads(path.read_text(encoding="utf-8-sig"))


def d0_record(case_file: Path | None = None) -> dict[str, Any]:
    """B2's tracked sample, the record a completed ``run_d0`` writes on its stand-in (its
    stage-2b keys included, ``b2_stage2b_handback.md`` section 3); ``completed_case``
    names ``case_file``'s size and sha256 when one is given."""
    import hashlib

    data = load_json(SAMPLE_FILE)
    if case_file is not None:
        content = Path(case_file).read_bytes()
        data["completed_case"] = {
            **data["completed_case"],
            "size": len(content),
            "sha256": hashlib.sha256(content).hexdigest(),
        }
    return data


def filled_rest(**changes: Any) -> dict[str, Any]:
    """The cs4 file with its waiting slots filled by labelled test values
    (:data:`TEST_VOLUMES`, :data:`TEST_UTILITIES`)."""
    rest = load_json(SPEC_FILE)
    for bed, volume in zip(rest["units"]["R-101"]["beds"], TEST_VOLUMES, strict=True):
        bed["specs"]["volume"]["value"] = volume
    rest["units"]["E-103"]["energy_stream"]["utility"] = TEST_UTILITIES["E-103"]
    rest["units"]["T-101"]["energy_streams"]["reboiler"]["utility"] = TEST_UTILITIES[
        "reboiler"
    ]
    rest.update(changes)
    return rest


def whole(rest: Mapping[str, Any]) -> dict[str, Any]:
    """The whole manifest: ``rest`` with session B's tracked block (read as plain JSON)."""
    from sketch2sim.optim import spec_manifest

    return spec_manifest.assemble(rest, load_json(BLOCK_FILE))


def write_case(folder: Path) -> Path:
    """A file that stands for the completed case (its bytes are hashed, never read)."""
    path = Path(folder) / "completed.hsc"
    path.write_bytes(b"stand-in of D0's completed cs4 case\n")
    return path


def standin_session(
    world: CompletedCase | None = None, **options: Any
) -> tuple[HysysSession, CompletedCase]:
    """A started ``HysysSession`` on the stand-in, with the completed case open (as run 3's
    caller hands it to D1 after its reopen). The log starts empty."""
    world = world if world is not None else CompletedCase(**options)
    session = HysysSession(
        world.table,
        world.dispatch,
        sleep=world.clock.sleep,
        clock=world.clock,
        timer=world.timers,
        poll_s=1.0,
    )
    session.start()
    session.open(CASE_PATH)
    world.accesses.clear()
    return session, world
