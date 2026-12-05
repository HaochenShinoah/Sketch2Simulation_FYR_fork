"""A stand-in flowsheet for new unit types (stream B-S1): :class:`FakeSpecFlowsheet`.

Built on ``tests/optim/fake_hysys.py``'s classes (the strict ``_Com`` objects,
``RealVariable``, ``VirtualClock``, ``FakeProcessTable`` and the COM error helpers), which
it imports and never edits. It has no physics and its numbers are fixtures, never HYSYS
results. Units solve in the order they were added, once their feed is known and their
degrees of freedom are written; until then their products read ``UNKNOWN`` (-32767) and
``IsKnown`` False. A unit given two outlet specifications solves nothing (HYSYS shows a
consistency error there). One column, ``T-101 Benzene Column``, sits in every case the
fake opens; its active specifications decide whether ``Run`` converges.

A Recycle (``recycle``) reads ignored until ``IsIgnored`` is put false; active, it writes
its inlet into its outlet (the estimate stream) at each solve, and reads converged once
its inlet is known and the iterations it needs (``recycle_needs``, by name; default
:data:`RECYCLE_ITERATIONS`) fit within its cap (``MaximumIterationsValue``, default
:data:`RECYCLE_CAP`), else it reads the cap reached. It has no physics: it never iterates
the loop. A plug-flow bed (``pfreactorop``) passes its feed on to its product unchanged.

Members are strict as in ``fake_hysys``: a member this module does not serve raises
pywin32's ``AttributeError`` (a kind the registry does not know, such as the valve) or
``UnverifiedMember``. ``unserved`` names members (``"heater.DutyValue"``) that refuse a
put, so a test can see a probe log a failed member; ``stall`` names a call
(``"column_flowsheet.Run"``) that waits until a deadline kills its process.
"""

from __future__ import annotations

from collections.abc import Callable, Iterable, Sequence
from pathlib import Path
from typing import Any

from sketch2sim.optim.hysys import Entry, HysysSession

from .fake_hysys import (
    E_ACCESSDENIED,
    E_FAIL,
    TIMES_S,
    UNKNOWN,
    Call,
    FakeProcessTable,
    RealVariable,
    Stalled,
    UnverifiedMember,
    VirtualClock,
    _Com,
    call_failed,
    hysys_error,
    property_put_failed,
)

COLUMN = "T-101 Benzene Column"
COMPONENTS = ("Hydrogen", "Methane", "Benzene", "Toluene")
# Made-up fixtures (no number of a case): molecular weights and boiling points of the
# stand-in's components, a heat capacity and the column's feed and products.
MOLECULAR_WEIGHTS = {
    "Hydrogen": 10.0,
    "Methane": 20.0,
    "Benzene": 30.0,
    "Toluene": 40.0,
}
BOILING_POINTS_C = {
    "Hydrogen": -200.0,
    "Methane": -100.0,
    "Benzene": 50.0,
    "Toluene": 100.0,
}
CP_KJ_PER_KGMOLE_K = 150.0
COLUMN_FEED_KGMOLE_H = 100.0
COLUMN_TOP_KGMOLE_H = 40.0
COLUMN_REFLUX = 3.0
SPECS = (
    # name, type, goal, active, goal unit
    ("Reflux Ratio", "clmrefluxspec", 2.0, False, ""),
    ("Distillate Rate", "clmdrawspec", 50.0, False, "kgmole/h"),
    ("Comp Fraction", "clmcompfracspec", 0.99, True, ""),
    ("Comp Recovery", "clmcomprecoveryspec", 0.95, True, ""),
    ("Condenser Temperature", "clmtempspec", 80.0, True, "C"),
)
COLUMN_DOF = 3
"""The stand-in column has a partial condenser: three specifications fix it (run 6's T-101
runs on purity, recovery and the condenser temperature: probe 20's review)."""
TIMES = {"start": 5.0, "open": 2.0, "solve": 0.05, "iteration": 4e-3}
CONVERGED_ITERATIONS = 5


class SpecVariable(RealVariable):
    """``RealVariable`` with the two members the spec loop adds: ``Erase`` and ``Value``."""

    def Erase(self) -> None:  # noqa: N802
        self._enter("Erase")
        self._backend.erase(self)

    @property
    def Value(self) -> float:  # noqa: N802
        self._enter("Value")
        return self._got(f"{self._member}.Value", self._backend.value(self))


def _var(obj: _Com, member: str, unit: str) -> SpecVariable:
    obj._enter(member)
    return obj._child(SpecVariable, obj._name, member, unit, obj._kind)


class Fractions(_Com):
    _kind = "real_variable"

    def SetValues(self, values: Sequence[float], unit: str) -> None:  # noqa: N802
        self._enter("SetValues")
        self._backend.write_fractions(self._name, values, unit)


class MaterialStream(_Com):
    _kind = "material_stream"

    @property
    def Temperature(self) -> SpecVariable:  # noqa: N802
        return _var(self, "Temperature", "C")

    @property
    def Pressure(self) -> SpecVariable:  # noqa: N802
        return _var(self, "Pressure", "kPa")

    @property
    def MolarFlow(self) -> SpecVariable:  # noqa: N802
        return _var(self, "MolarFlow", "kgmole/h")

    @property
    def ComponentMolarFraction(self) -> Fractions:  # noqa: N802
        self._enter("ComponentMolarFraction")
        return self._child(Fractions, self._name)

    @property
    def ComponentMolarFractionValue(self) -> tuple[float, ...]:  # noqa: N802
        self._enter("ComponentMolarFractionValue")
        x = self._backend.fractions.get(self._name)
        unknown = tuple(UNKNOWN for _ in self._backend.components)
        known = (
            x is not None
            and self._backend.values.get((self._name, "MolarFlow"), UNKNOWN) != UNKNOWN
        )
        return self._got("ComponentMolarFractionValue", tuple(x) if known else unknown)

    @property
    def MolecularWeightValue(self) -> float:  # noqa: N802
        self._enter("MolecularWeightValue")
        return self._got(
            "MolecularWeightValue", self._backend.molecular_weight(self._name)
        )


class EnergyStream(_Com):
    _kind = "energy_stream"

    @property
    def HeatFlow(self) -> SpecVariable:  # noqa: N802
        return _var(self, "HeatFlow", "kW")


class Unit(_Com):
    """A unit with one feed, one product and maybe an energy stream."""

    _kind = "unit_operation"

    def _put(self, member: str, value: Any) -> None:
        self._backend.unit_put(self, member, value)

    @property
    def TypeName(self) -> str:  # noqa: N802
        self._enter("TypeName")
        return self._got("TypeName", self._backend.units[self._name]["type"])

    @property
    def PressureDrop(self) -> SpecVariable:  # noqa: N802
        return _var(self, "PressureDrop", "kPa")

    def _put_FeedStream(self, value: Any) -> None:  # noqa: N802
        self._put("FeedStream", value)

    def _put_ProductStream(self, value: Any) -> None:  # noqa: N802
        self._put("ProductStream", value)


class Valve(Unit):
    _kind = "valve"

    def _put_PressureDropValue(self, value: Any) -> None:  # noqa: N802
        self._put("PressureDropValue", value)


class _Powered(Unit):
    def _put_EnergyStream(self, value: Any) -> None:  # noqa: N802
        self._put("EnergyStream", value)


class Heater(_Powered):
    _kind = "heater"

    @property
    def DutyValue(self) -> float:  # noqa: N802
        self._enter("DutyValue")
        return self._got("DutyValue", self._backend.duty(self._name))

    def _put_DutyValue(self, value: Any) -> None:  # noqa: N802
        self._put("DutyValue", value)


class Pump(_Powered):
    _kind = "pump"

    def _put_AdiabaticEfficiencyValue(self, value: Any) -> None:  # noqa: N802
        self._put("AdiabaticEfficiencyValue", value)

    def _put_ProductPressureValue(self, value: Any) -> None:  # noqa: N802
        self._put("ProductPressureValue", value)


class Compressor(_Powered):
    _kind = "compressor"

    def _put_CompAdiabaticEffValue(self, value: Any) -> None:  # noqa: N802
        self._put("CompAdiabaticEffValue", value)

    def _put_ProductPressureValue(self, value: Any) -> None:  # noqa: N802
        self._put("ProductPressureValue", value)


class _Ports(_Com):
    """A unit's collection port (``Feeds``, ``Products``): ``Add(stream)``."""

    _kind = "collection"

    def Add(self, stream: Any) -> None:  # noqa: N802
        self._enter("Add")
        unit, port = self._name.rsplit(".", 1)
        self._backend.units[unit]["ports"].setdefault(port, []).append(stream._name)
        self._backend._after_write()


class Flash(Unit):
    """A two-phase flash drum (``flashtank``): ``Feeds.Add``, ``VapourProduct``,
    ``LiquidProduct`` and its vessel pressure drop (HYSYS's 0 when not written)."""

    _kind = "vessel"

    @property
    def Feeds(self) -> _Ports:  # noqa: N802
        self._enter("Feeds")
        return self._child(_Ports, f"{self._name}.Feeds")

    @property
    def VesselPressureDrop(self) -> SpecVariable:  # noqa: N802
        return _var(self, "VesselPressureDrop", "kPa")

    def _put_VapourProduct(self, value: Any) -> None:  # noqa: N802
        self._put("VapourProduct", value)

    def _put_LiquidProduct(self, value: Any) -> None:  # noqa: N802
        self._put("LiquidProduct", value)


class Tee(Unit):
    """A tee (``teeop``): ``FeedStream``, ``Products.Add``, ``AttachedProducts.Names``
    (its products in the order of ``Products.Add``, registry
    ``unit_operation.AttachedProducts.Names.get``), ``SplitsValue``."""

    _kind = "tee"

    @property
    def Products(self) -> _Ports:  # noqa: N802
        self._enter("Products")
        return self._child(_Ports, f"{self._name}.Products")

    @property
    def AttachedProducts(self) -> Named:  # noqa: N802
        self._enter("AttachedProducts")
        ports = self._backend.units[self._name]["ports"]
        return self._child(
            Named,
            f"{self._name}.AttachedProducts",
            names=lambda: list(ports.get("Products", ())),
        )

    @property
    def SplitsValue(self) -> tuple:  # noqa: N802
        self._enter("SplitsValue")
        return self._got(
            "SplitsValue",
            tuple(self._backend.units[self._name]["puts"].get("SplitsValue", ())),
        )

    def _put_SplitsValue(self, value: Any) -> None:  # noqa: N802
        self._backend.units[self._name]["puts"]["SplitsValue"] = tuple(
            float(v) for v in value
        )
        self._backend._after_write()


RECYCLE_ITERATIONS = 3  # a fixture: the iterations a stand-in Recycle needs by default
RECYCLE_CAP = 10  # a fixture: a stand-in Recycle's cap before any write


class Recycle(Unit):
    """A Recycle (``recycle``): its inlet (``FeedStream``) and its estimate stream
    (``ProductStream``). ``IsIgnored`` reads True until a put makes it False (D0 inserts
    its Recycles ignored). While ignored the estimate stream keeps what was written to
    it; once active, the solve copies the inlet into it. ``RecycleConvergence`` reads 2
    (Ignored) while ignored, else 1 (Converged) when the inlet is known and 0
    (Unconverged) when it is not; ``IterationNumberValue`` reads
    :data:`RECYCLE_ITERATIONS` once converged, else 0; ``MaximumIterationsValue`` is put
    and read. Numbers as HYSYS gives them (floats); no physics."""

    _kind = "recycle"

    def _puts(self) -> dict:
        return self._backend.units[self._name]["puts"]

    @property
    def IsIgnored(self) -> bool:  # noqa: N802
        self._enter("IsIgnored")
        return self._got("IsIgnored", bool(self._puts().get("IsIgnored", True)))

    def _put_IsIgnored(self, value: Any) -> None:  # noqa: N802
        self._puts()["IsIgnored"] = bool(value)
        self._backend._after_write()

    @property
    def RecycleConvergence(self) -> int:  # noqa: N802
        self._enter("RecycleConvergence")
        return self._got("RecycleConvergence", self._backend.recycle_state(self._name))

    @property
    def IterationNumberValue(self) -> float:  # noqa: N802
        self._enter("IterationNumberValue")
        return self._got(
            "IterationNumberValue", self._backend.recycle_iterations(self._name)
        )

    @property
    def MaximumIterationsValue(self) -> float:  # noqa: N802
        self._enter("MaximumIterationsValue")
        return self._got(
            "MaximumIterationsValue",
            float(self._puts().get("MaximumIterationsValue", RECYCLE_CAP)),
        )

    def _put_MaximumIterationsValue(self, value: Any) -> None:  # noqa: N802
        self._puts()["MaximumIterationsValue"] = float(value)
        self._backend._after_write()


class PlugFlow(Unit):
    """A plug-flow bed (``pfreactorop``) of the stand-in: no kinetics, it passes its
    known feed to its product unchanged (the reaction step's stand-in reports the
    bed)."""

    _kind = "pfreactor"


UNIT_TYPES: dict[str, type[Unit]] = {
    "valveop": Valve,
    "heaterop": Heater,
    "coolerop": Heater,
    "pumpop": Pump,
    "compressor": Compressor,
    "flashtank": Flash,
    "teeop": Tee,
    "recycle": Recycle,
    "pfreactorop": PlugFlow,
}
FLASH_VAPOUR_SHARE = 0.5  # a fixture: the stand-in's flash sends half the feed overhead
STANDIN_TRAYS = 23  # a fixture: the stand-in column's tray count


class ColumnSpec(_Com):
    _kind = "column_specification"

    def _spec(self) -> dict:
        return self._backend.specs[self._name]

    @property
    def TypeName(self) -> str:  # noqa: N802
        self._enter("TypeName")
        return self._got("TypeName", self._spec()["type"])

    @property
    def Goal(self) -> SpecVariable:  # noqa: N802
        self._enter("Goal")
        return self._child(
            SpecVariable, self._name, "Goal", self._spec()["unit"], self._kind
        )

    @property
    def ErrorValue(self) -> float:  # noqa: N802
        self._enter("ErrorValue")
        column = self._backend.column
        return self._got("ErrorValue", 0.0 if column["converged"] else -1.0)

    @property
    def GoalValue(self) -> float:  # noqa: N802
        """The goal as written (``column_specification.GoalValue.get``); E_FAIL while the
        specification is empty or the column unsolved (``GoalValue.get.2``)."""
        self._enter("GoalValue")
        goal = self._spec().get("goal")
        if goal is None or not self._backend.column["converged"]:
            raise hysys_error(E_FAIL)
        return self._got("GoalValue", float(goal))

    @property
    def CurrentValue(self) -> float:  # noqa: N802
        """The specification's value on the solved column
        (``column_specification.CurrentValue.get``), in HYSYS's internal unit (a draw
        rate in kgmole/s); E_FAIL while the column is unsolved
        (``CurrentValue.get.2``)."""
        self._enter("CurrentValue")
        if not self._backend.column["converged"]:
            raise hysys_error(E_FAIL)
        return self._got("CurrentValue", float(self._backend.spec_current(self._name)))

    def _put_GoalValue(self, value: Any) -> None:  # noqa: N802
        self._backend.spec_put(self._name, "goal", float(value))

    def _put_IsActive(self, value: Any) -> None:  # noqa: N802
        self._backend.spec_put(self._name, "active", bool(value))


class Named(_Com):
    """A collection reached by name: ``Add``, ``Item``, ``Names``."""

    _kind = "collection"

    def __init__(self, backend, name, *, add=None, item=None, names=None, **kwargs):
        super().__init__(backend, name, **kwargs)
        object.__setattr__(self, "_add", add)
        object.__setattr__(self, "_item", item)
        object.__setattr__(self, "_names", names)

    def Add(self, *args: Any) -> Any:  # noqa: N802
        self._enter("Add")
        if self._add is None:
            raise UnverifiedMember(f"{self._name}.Add is not served")
        return self._add(self, *args)

    def Item(self, key: Any) -> Any:  # noqa: N802
        self._enter("Item")
        return self._item(self, key)

    @property
    def Names(self) -> tuple[str, ...]:  # noqa: N802
        self._enter("Names")
        return self._got("Names", tuple(self._names()))


class TraySection(_Com):
    _kind = "tray_section"

    @property
    def TopStagePressure(self) -> SpecVariable:  # noqa: N802
        return _var(self, "TopStagePressure", "kPa")

    @property
    def BottomStagePressure(self) -> SpecVariable:  # noqa: N802
        return _var(self, "BottomStagePressure", "kPa")

    @property
    def NumberOfTrays(self) -> int:  # noqa: N802
        self._enter("NumberOfTrays")
        return self._got("NumberOfTrays", STANDIN_TRAYS)


STANDIN_VESSEL_DP_KPA = 0.0  # a fixture: a column part's pressure drop before a write


def _vessel_dp(part: _Com, key: str) -> float:
    """A column part's ``VesselPressureDropValue`` get (verified by probe 32, registry
    section 33): what its put wrote, else :data:`STANDIN_VESSEL_DP_KPA`."""
    part._enter("VesselPressureDropValue")
    value = part._backend.column.get(key, STANDIN_VESSEL_DP_KPA)
    return part._got("VesselPressureDropValue", value)


class Condenser(_Com):
    _kind = "condenser"

    def _put_CondenserType(self, value: Any) -> None:  # noqa: N802
        self._backend.column["condenser_type"] = int(value)

    @property
    def VesselPressureDropValue(self) -> float:  # noqa: N802
        return _vessel_dp(self, "condenser_dp")

    def _put_VesselPressureDropValue(self, value: Any) -> None:  # noqa: N802
        self._backend.column["condenser_dp"] = float(value)


class Reboiler(_Com):
    _kind = "reboiler"

    @property
    def VesselPressureDropValue(self) -> float:  # noqa: N802
        return _vessel_dp(self, "reboiler_dp")

    def _put_VesselPressureDropValue(self, value: Any) -> None:  # noqa: N802
        self._backend.column["reboiler_dp"] = float(value)


COLUMN_PARTS = {"Main Tower": TraySection, "Condenser": Condenser, "Reboiler": Reboiler}


class ColumnFlowsheet(_Com):
    _kind = "column_flowsheet"

    @property
    def Operations(self) -> Named:  # noqa: N802
        self._enter("Operations")
        column = self._name

        def item(c, name):
            if name not in COLUMN_PARTS:
                raise hysys_error(E_FAIL)
            return c._child(COLUMN_PARTS[name], f"{column}/{name}")

        return self._child(
            Named, "Operations", item=item, names=lambda: list(COLUMN_PARTS)
        )

    @property
    def IsValid(self) -> bool:  # noqa: N802
        return self._column("IsValid")

    @property
    def Specifications(self) -> Named:  # noqa: N802
        self._enter("Specifications")
        backend = self._backend
        return self._child(
            Named,
            "Specifications",
            item=lambda c, n: c._child(ColumnSpec, backend.spec_name(n)),
            names=lambda: list(backend.specs),
        )

    @property
    def ActiveSpecifications(self) -> Named:  # noqa: N802
        self._enter("ActiveSpecifications")
        backend = self._backend
        return self._child(
            Named,
            "ActiveSpecifications",
            item=lambda c, n: c._child(ColumnSpec, backend.spec_name(n)),
            names=lambda: [n for n, s in backend.specs.items() if s["active"]],
        )

    def _column(self, member: str) -> Any:
        self._enter(member)
        return self._got(member, self._backend.column_read(member))

    @property
    def CfsConverged(self) -> bool:  # noqa: N802
        return self._column("CfsConverged")

    @property
    def DegreesOfFreedom(self) -> int:  # noqa: N802
        return self._column("DegreesOfFreedom")

    @property
    def RefluxRatio(self) -> float:  # noqa: N802
        return self._column("RefluxRatio")

    @property
    def CurrentIteration(self) -> int:  # noqa: N802
        return self._column("CurrentIteration")

    @property
    def MaximumIterations(self) -> int:  # noqa: N802
        return self._column("MaximumIterations")

    def _put_MaximumIterations(self, value: Any) -> None:  # noqa: N802
        self._backend.column["cap"] = int(value)

    def Run(self) -> None:  # noqa: N802
        self._enter("Run")
        self._backend.run_column()

    def Reset(self) -> None:  # noqa: N802
        self._enter("Reset")
        self._backend.column.update(converged=False, iteration=0)


class Column(_Com):
    _kind = "column"

    @property
    def ColumnFlowsheet(self) -> ColumnFlowsheet:  # noqa: N802
        self._enter("ColumnFlowsheet")
        return self._child(ColumnFlowsheet, self._name)

    @property
    def TopLiquidProduct(self) -> MaterialStream:  # noqa: N802
        self._enter("TopLiquidProduct")
        return self._child(MaterialStream, f"{self._name} Distillate")


class Component(_Com):
    _kind = "component"

    @property
    def MolecularWeight(self) -> SpecVariable:  # noqa: N802
        return _var(self, "MolecularWeight", "")

    @property
    def NormalBoilingPoint(self) -> SpecVariable:  # noqa: N802
        return _var(self, "NormalBoilingPoint", "C")


class FluidPackage(_Com):
    _kind = "fluid_package"

    @property
    def Components(self) -> Named:  # noqa: N802
        self._enter("Components")
        names = self._backend.components
        return self._child(
            Named,
            "Components",
            item=lambda c, k: c._child(
                Component, names[k] if isinstance(k, int) else str(k)
            ),
            names=lambda: list(names),
        )


class BasisManager(_Com):
    _kind = "basis_manager"

    @property
    def FluidPackages(self) -> Named:  # noqa: N802
        self._enter("FluidPackages")
        return self._child(
            Named,
            "FluidPackages",
            item=lambda c, k: c._child(FluidPackage, "Basis-1"),
            names=lambda: ["Basis-1"],
        )


class Flowsheet(_Com):
    _kind = "flowsheet"

    @property
    def MaterialStreams(self) -> Named:  # noqa: N802
        self._enter("MaterialStreams")
        b = self._backend
        return self._child(
            Named,
            "MaterialStreams",
            add=b.add_stream,
            item=b.get_stream,
            names=lambda: list(b.streams),
        )

    @property
    def EnergyStreams(self) -> Named:  # noqa: N802
        self._enter("EnergyStreams")
        b = self._backend
        return self._child(
            Named,
            "EnergyStreams",
            add=b.add_energy,
            item=b.get_energy,
            names=lambda: list(b.energy),
        )

    @property
    def Operations(self) -> Named:  # noqa: N802
        self._enter("Operations")
        b = self._backend
        return self._child(
            Named,
            "Operations",
            add=b.add_unit,
            item=b.get_unit,
            names=lambda: [b.column_name, *b.units],
        )


class Solver(_Com):
    _kind = "solver"

    @property
    def IsSolving(self) -> bool:  # noqa: N802
        self._enter("IsSolving")
        return self._got("IsSolving", False)

    def _put_CanSolve(self, value: Any) -> None:  # noqa: N802
        self._backend.can_solve(bool(value))


class Case(_Com):
    _kind = "simulation_case"

    @property
    def Solver(self) -> Solver:  # noqa: N802
        self._enter("Solver")
        return self._child(Solver, "Solver")

    @property
    def Flowsheet(self) -> Flowsheet:  # noqa: N802
        self._enter("Flowsheet")
        return self._child(Flowsheet, "Flowsheet")

    @property
    def BasisManager(self) -> BasisManager:  # noqa: N802
        self._enter("BasisManager")
        return self._child(BasisManager, "BasisManager")

    def Activate(self) -> None:  # noqa: N802
        self._enter("Activate")

    def Close(self, save: bool) -> None:  # noqa: N802
        self._enter("Close")
        self._backend.case_gen += 1
        self._backend.case_open = False

    def SaveAs(self, path: str) -> None:  # noqa: N802
        self._enter("SaveAs")
        self._backend.save(str(path))


class Cases(_Com):
    _kind = "application"

    def Open(self, path: str) -> Case:  # noqa: N802
        self._enter("SimulationCases.Open")
        return self._backend.open(str(path))


class Application(_Com):
    _kind = "application"

    @property
    def SimulationCases(self) -> Cases:  # noqa: N802
        self._enter("SimulationCases")
        return Cases(self._backend, "SimulationCases", pid=self._pid)

    def Quit(self) -> None:  # noqa: N802
        self._enter("Quit")
        self._backend.quit()

    def _put_Visible(self, value: Any) -> None:  # noqa: N802
        self._backend.record("Visible", "setting", bool(value))


class FakeSpecFlowsheet:
    """The backend: clock, process table, the open case's streams, units and column."""

    def __init__(
        self,
        *,
        components: Iterable[str] = COMPONENTS,
        stall: str | None = None,
        unserved: Iterable[str] = (),
        running_hysys: bool = False,
        column: str = COLUMN,
        specs: Sequence[tuple] = SPECS,
        column_streams: dict[str, str] | None = None,
        product_component: str = "Benzene",
        seed: Callable[[FakeSpecFlowsheet], None] | None = None,
        out_of_reach: Iterable[tuple[str, str]] = (),
    ) -> None:
        """``column`` and ``specs`` name the stand-in column and its specifications.
        ``column_streams`` (keys ``feed``, ``distillate``, ``bottoms``, ``vapour``) wires
        the column into the flowsheet: once converged it makes its products from its
        feed, the distillate at the active purity's goal of ``product_component``.
        ``seed`` builds a case that opens with no saved state (a copy of another
        stand-in's file). ``out_of_reach`` names pairs of specifications that the column
        cannot meet together (a purity goal at a held reflux ratio, say): with both active
        it does not converge."""
        self.out_of_reach = [tuple(pair) for pair in out_of_reach]
        self.recycle_needs: dict[str, int] = {}
        """Per stand-in Recycle, the made-up iterations it needs to converge (default
        :data:`RECYCLE_ITERATIONS`): a cap below them reads MaxIterations."""
        self.column_name = column
        self.spec_rows = tuple(specs)
        self.column_streams = dict(column_streams or {})
        self.product_component = product_component
        self.seed = seed
        self.tokens = 0
        self.clock = VirtualClock()
        self.table = FakeProcessTable(self.clock)
        self.table.on_kill = self._killed
        if running_hysys:  # another HYSYS runs: the start check of decision 16 refuses
            self.table.processes[41000] = Entry(30, 1)
        self.components = tuple(components)
        self.stall = stall
        self.unserved = set(unserved)
        self.calls: list[Call] = []
        self.opened: list[str] = []
        self.saved: dict[str, dict] = {}
        self.record_reads = False
        self.post_kill = "lookup"
        self.next_pid = 50000
        self.pid: int | None = None
        self.alive = False
        self.case_gen = 0
        self.case_open = False
        self._fresh()

    # -- the case ------------------------------------------------------------------------
    def _fresh(self) -> None:
        self.held = False
        self.values: dict[tuple[str, str], float] = {}
        self.specified: set[tuple[str, str]] = set()
        self.fractions: dict[str, tuple[float, ...]] = {}
        self.streams: dict[str, dict] = {}
        self.energy: dict[str, dict] = {}
        self.units: dict[str, dict] = {}
        self.specs = {
            name: {"type": type_, "goal": goal, "active": active, "unit": unit}
            for name, type_, goal, active, unit in self.spec_rows
        }
        self.column = {
            "converged": True,
            "cap": 10000,
            "iteration": CONVERGED_ITERATIONS,
            "reflux": COLUMN_REFLUX,
            "top": COLUMN_TOP_KGMOLE_H,
            "dirty": False,
        }

    def record(self, member: str, kind: str, value: Any = None) -> None:
        self.calls.append(Call(self.clock.now, self.pid, "case", member, kind, value))

    # -- the session's side ------------------------------------------------------------
    def dispatch(self, prog_id: str) -> Application:
        self.next_pid += 4
        self.pid, self.alive = self.next_pid, True
        started = 133_000_000_000_000_000 + int(self.clock.now * 1e7)
        self.table.processes[self.pid] = Entry(40, started)
        self.stall_point("application.DispatchEx")
        self._spend(TIMES["start"])
        self.record(prog_id, "start")
        return Application(self, "HYSYS.Application", username="HYSYS.Application")

    def session(self, **kwargs: Any) -> HysysSession:
        options = {"poll_s": 1.0, **kwargs}
        return HysysSession(
            processes=self.table,
            dispatch=self.dispatch,
            sleep=self.clock.sleep,
            clock=self.clock,
            timer=self.clock.timer,
            **options,
        )

    def _killed(self, pid: int) -> None:
        if pid == self.pid:
            self.alive = False
        self.calls.append(Call(self.clock.now, pid, "AspenHysys.exe", "kill", "kill"))

    def quit(self) -> None:
        self.record("Quit", "quit")
        self.alive = False
        self.table.gone_at[self.pid] = self.clock.now + TIMES_S["quit_gone"]

    def save(self, path: str) -> None:
        """``SaveAs``: the state is kept under the path and a file written; an open of
        that path restores it. A save with the solver held writes nothing
        (``simulation_case.SaveAs.call.4``)."""
        self.record("SaveAs", "save", str(path))
        if self.held:
            return
        import copy as _copy

        key = str(Path(path).resolve())
        self.tokens += 1
        token = f"{self.tokens:06d}"
        self.saved[f"token:{token}"] = self.saved[key] = _copy.deepcopy(
            {
                k: getattr(self, k)
                for k in (
                    "values",
                    "specified",
                    "fractions",
                    "streams",
                    "energy",
                    "units",
                    "specs",
                    "column",
                )
            }
        )
        Path(path).write_bytes(
            b"a stand-in case saved by FakeSpecFlowsheet " + token.encode()
        )

    def open(self, path: str) -> Case:
        if not Path(path).is_file():
            raise hysys_error(E_FAIL)
        self._spend(TIMES["open"])
        self.case_gen += 1
        self.case_open = True
        self.opened.append(str(Path(path).resolve()))
        self._fresh()
        # the file's own token, never the path's last save: a checkpoint copied over the
        # working case opens as that checkpoint, and a file this stand-in never saved
        # (D0's case) opens as the seed builds it (review T9-r, finding 7)
        stored = None
        data = Path(path).read_bytes()
        marker = b"saved by FakeSpecFlowsheet "
        if marker in data:
            token = data.split(marker, 1)[1][:6].decode("ascii", "replace")
            stored = self.saved.get(f"token:{token}")
        if stored is not None:
            import copy as _copy

            for key, value in _copy.deepcopy(stored).items():
                setattr(self, key, value)
        elif self.seed is not None:
            self.seed(self)
        self.record("SimulationCases.Open", "open", str(path))
        return Case(self, str(path), username="Open", pid=self.pid, gen=self.case_gen)

    def stall_point(self, where: str) -> None:
        if self.stall != where:
            return
        while self.alive:
            due = self.clock.next_deadline()
            if due is None:
                raise Stalled(
                    f"{where} stalled with no deadline that kills its process"
                )
            self.clock.advance(due - self.clock.now)
        raise call_failed()

    def _spend(self, seconds: float) -> None:
        end = self.clock.now + max(seconds, 0.0)
        while True:
            due = self.clock.next_deadline()
            if due is None or due > end:
                self.clock.advance(end - self.clock.now)
                break
            self.clock.advance(due - self.clock.now)
            if self.pid is not None and not self.alive:
                raise call_failed()
        if self.pid is not None and not self.alive:
            raise call_failed()

    # -- collections -----------------------------------------------------------------------
    def add_stream(self, coll: Named, name: str) -> MaterialStream:
        self.streams[name] = {}
        return coll._child(MaterialStream, name)

    def get_stream(self, coll: Named, name: str) -> MaterialStream:
        if name not in self.streams:
            raise hysys_error(E_FAIL)
        return coll._child(MaterialStream, name)

    def add_energy(self, coll: Named, name: str) -> EnergyStream:
        self.energy[name] = {}
        return coll._child(EnergyStream, name)

    def get_energy(self, coll: Named, name: str) -> EnergyStream:
        if name not in self.energy:
            raise hysys_error(E_FAIL)
        return coll._child(EnergyStream, name)

    def add_unit(self, coll: Named, name: str, type_: str) -> Unit:
        cls = UNIT_TYPES.get(type_)
        if cls is None:
            raise hysys_error(E_FAIL)
        self.units[name] = {"type": type_, "puts": {}, "ports": {}}
        return coll._child(cls, name)

    def get_unit(self, coll: Named, name: str) -> Any:
        if name == self.column_name:
            return coll._child(Column, name)
        if name not in self.units:
            raise hysys_error(E_FAIL)
        return coll._child(UNIT_TYPES[self.units[name]["type"]], name)

    def spec_name(self, key: Any) -> str:
        if key not in self.specs:
            raise hysys_error(E_FAIL)
        return key

    # -- writes ----------------------------------------------------------------------------
    def _check_served(self, kind: str, member: str, name: str) -> None:
        if f"{kind}.{member}" in self.unserved:
            raise property_put_failed(f"{name}.{member}")

    def unit_put(self, unit: Unit, member: str, value: Any) -> None:
        self._check_served(unit._kind, member, unit._name)
        if member in (
            "FeedStream",
            "ProductStream",
            "EnergyStream",
            "VapourProduct",
            "LiquidProduct",
        ):
            value = value._name
        else:
            value = float(value)
        self.units[unit._name]["puts"][member] = value
        if member in ("DutyValue",):
            energy = self.units[unit._name]["puts"].get("EnergyStream")
            if energy is not None:
                self.values[(energy, "HeatFlow")] = value
                self.specified.add((energy, "HeatFlow"))
        self._after_write()

    def write_variable(self, var: RealVariable, value: Any, unit: str) -> None:
        if unit != var._unit:
            raise UnverifiedMember(
                f"SetValue({value!r}, {unit!r}): only {var._unit!r} is modelled"
            )
        key = (var._name, var._member)
        if key in self.values and key not in self.specified:
            raise hysys_error(
                E_ACCESSDENIED
            )  # a calculated value (MolarFlow.SetValue.call)
        if var._member == "Goal":
            self.spec_put(var._name, "goal", float(value))
            return
        self.values[key] = float(value)
        self.specified.add(key)
        self._after_write()

    def write_fractions(self, stream: str, values: Sequence[float], unit: str) -> None:
        if unit != "" or len(values) != len(self.components):
            raise hysys_error(E_FAIL)
        self.fractions[stream] = tuple(float(v) for v in values)
        self.specified.add((stream, "ComponentMolarFraction"))
        self._after_write()

    def erase(self, var: RealVariable) -> None:
        key = (var._name, var._member)
        if key not in self.specified:
            raise hysys_error(E_ACCESSDENIED)
        self.specified.discard(key)
        self.values.pop(key, None)
        if var._member == "PressureDrop":
            self.units.get(var._name, {}).get("puts", {}).pop("PressureDropValue", None)
        if var._member == "HeatFlow":
            for unit in self.units.values():
                if unit["puts"].get("EnergyStream") == var._name:
                    unit["puts"].pop("DutyValue", None)
        self._forget()  # an erased specification frees what depended on it at once
        self._after_write()

    def spec_current(self, name: str) -> float:
        """A specification's value on the solved column: the reflux ratio and the top
        draw that the column stands at (a draw in kgmole/s, HYSYS's internal unit), any
        other specification at its goal."""
        spec = self.specs[name]
        if spec["type"] == "clmrefluxspec":
            return float(self.column["reflux"])
        if spec["type"] == "clmdrawspec":
            return float(self.column["top"]) / 3600.0
        if spec.get("goal") is None:
            raise hysys_error(E_FAIL)
        return float(spec["goal"])

    def spec_put(self, name: str, field: str, value: Any) -> None:
        self.specs[name][field] = value
        self.column["dirty"] = True
        self._after_write()

    def _after_write(self) -> None:
        if not self.held:
            self.solve()

    def can_solve(self, flag: bool) -> None:
        if flag:
            self.stall_point(
                "solver.release"
            )  # a release that hangs (stall="solver.release")
        self.held = not flag
        if flag:
            self.solve()
            if self.column["dirty"]:
                self.run_column()

    # -- reads -----------------------------------------------------------------------------
    def value(self, var: RealVariable) -> float:
        if var._member == "Goal":
            goal = self.specs[var._name]["goal"]
            return UNKNOWN if goal is None else goal
        if var._member == "MolecularWeight":
            return MOLECULAR_WEIGHTS.get(var._name, UNKNOWN)
        if var._member == "NormalBoilingPoint":
            return BOILING_POINTS_C.get(var._name, UNKNOWN)
        if var._name == f"{self.column_name} Distillate" and var._member == "MolarFlow":
            return self.column["top"] if self.column["converged"] else UNKNOWN
        return self.values.get((var._name, var._member), UNKNOWN)

    def molecular_weight(self, stream: str) -> float:
        x = self.fractions.get(stream)
        if x is None:
            return UNKNOWN
        return sum(
            f * MOLECULAR_WEIGHTS.get(c, 0.0) for f, c in zip(x, self.components)
        )

    def duty(self, unit: str) -> float:
        energy = self.units[unit]["puts"].get("EnergyStream")
        return self.values.get((energy, "HeatFlow"), UNKNOWN) if energy else UNKNOWN

    def recycle_state(self, name: str) -> int:
        """``RecycleConvergence`` of a stand-in Recycle (:class:`Recycle`): 2 while
        ignored; 0 while its inlet is unknown; else 1, or 3 (MaxIterations) when the
        iterations it needs (``recycle_needs``, default :data:`RECYCLE_ITERATIONS`) are
        more than its cap."""
        puts = self.units[name]["puts"]
        if puts.get("IsIgnored", True):
            return 2
        inlet = puts.get("FeedStream")
        if inlet is None or not self._known(inlet):
            return 0
        cap = puts.get("MaximumIterationsValue", RECYCLE_CAP)
        return 1 if self.recycle_needs.get(name, RECYCLE_ITERATIONS) <= cap else 3

    def recycle_iterations(self, name: str) -> float:
        """``IterationNumberValue``: the iterations it needed once converged, its cap at
        MaxIterations, else 0."""
        state = self.recycle_state(name)
        if state == 1:
            return float(self.recycle_needs.get(name, RECYCLE_ITERATIONS))
        if state == 3:
            return float(
                self.units[name]["puts"].get("MaximumIterationsValue", RECYCLE_CAP)
            )
        return 0.0

    def column_read(self, member: str) -> Any:
        c = self.column
        if member == "CfsConverged":
            return c["converged"]
        if member == "DegreesOfFreedom":
            return COLUMN_DOF - sum(1 for s in self.specs.values() if s["active"])
        if member == "RefluxRatio":
            return c["reflux"] if c["converged"] else UNKNOWN
        if member == "CurrentIteration":
            return c["iteration"]
        if member == "MaximumIterations":
            return c["cap"]
        if member == "IsValid":
            return True
        raise KeyError(member)

    # -- the solve ---------------------------------------------------------------------------
    def _known(self, stream: str) -> bool:
        return (
            all(
                self.values.get((stream, m), UNKNOWN) != UNKNOWN
                for m in ("Temperature", "Pressure", "MolarFlow")
            )
            and stream in self.fractions
        )

    def _set_calc(self, owner: str, member: str, value: float) -> None:
        key = (owner, member)
        if key not in self.specified:
            self.values[key] = value

    def _forget(self) -> None:
        """Drop every calculated value (the solve computes them again)."""
        for key in [k for k in self.values if k not in self.specified]:
            del self.values[key]
        for stream in [
            s
            for s in self.fractions
            if (s, "ComponentMolarFraction") not in self.specified
        ]:
            del self.fractions[stream]

    def solve(self) -> None:
        self._spend(TIMES["solve"])
        self._forget()
        for _ in range(len(self.units) + 2):
            self._column_products()
            for name, unit in self.units.items():
                self._solve_unit(name, unit)

    def _column_feed_flow(self) -> float:
        feed = self.column_streams.get("feed")
        if feed and self._known(feed):
            return self.values[(feed, "MolarFlow")]
        return COLUMN_FEED_KGMOLE_H

    def _column_products(self) -> None:
        """A converged, wired column makes its products from its feed (made-up
        temperatures; the distillate at the purity goal when that is active)."""
        cs = self.column_streams
        if not cs or not self.column["converged"] or not self._known(cs["feed"]):
            return
        feed = cs["feed"]
        flow = self.values[(feed, "MolarFlow")]
        x = list(self.fractions[feed])
        i = self.components.index(self.product_component)
        top = min(self.column["top"], 0.9 * flow)
        vent = 1e-3 * flow
        purity = next(
            (
                s["goal"]
                for s in self.specs.values()
                if s["active"] and s["type"] == "clmcompfracspec"
            ),
            None,
        )
        rest = sum(f for j, f in enumerate(x) if j != i) or 1.0
        x_top = (
            [purity if j == i else (1.0 - purity) * f / rest for j, f in enumerate(x)]
            if purity is not None
            else x
        )
        bottoms = flow - top - vent
        x_bottom = [max(flow * f - top * t - vent * f, 0.0) for f, t in zip(x, x_top)]
        total = sum(x_bottom) or 1.0
        x_bottom = [f / total for f in x_bottom]
        p = self.values[(feed, "Pressure")]
        for stream, amount, fractions, t in (
            (cs["distillate"], top, x_top, 90.0),
            (cs["bottoms"], bottoms, x_bottom, 140.0),
            (cs["vapour"], vent, x, 90.0),
        ):
            self._set_calc(stream, "Temperature", t)
            self._set_calc(stream, "Pressure", p)
            self._set_calc(stream, "MolarFlow", amount)
            self.fractions[stream] = tuple(fractions)

    def _solve_flash_or_tee(self, name: str, unit: dict) -> None:
        puts, ports = unit["puts"], unit["ports"]
        if unit["type"] == "flashtank":
            feeds = ports.get("Feeds", [])
            outs = [
                (puts.get("VapourProduct"), FLASH_VAPOUR_SHARE),
                (puts.get("LiquidProduct"), 1.0 - FLASH_VAPOUR_SHARE),
            ]
            dp = self.values.get((name, "VesselPressureDrop"), 0.0)
        else:
            feeds = [puts.get("FeedStream")] if puts.get("FeedStream") else []
            splits = puts.get("SplitsValue")
            products = ports.get("Products", [])
            if not splits or len(splits) != len(products):
                return
            outs = list(zip(products, splits))
            dp = 0.0
        if len(feeds) != 1 or not self._known(feeds[0]):
            return
        feed = feeds[0]
        for stream, share in outs:
            if stream is None:
                continue
            self._set_calc(stream, "Temperature", self.values[(feed, "Temperature")])
            self._set_calc(stream, "Pressure", self.values[(feed, "Pressure")] - dp)
            self._set_calc(
                stream, "MolarFlow", self.values[(feed, "MolarFlow")] * share
            )
            self.fractions.setdefault(stream, self.fractions[feed])

    def _solve_unit(self, name: str, unit: dict) -> None:
        if unit["type"] in ("flashtank", "teeop"):
            self._solve_flash_or_tee(name, unit)
            return
        puts = unit["puts"]
        feed, out = puts.get("FeedStream"), puts.get("ProductStream")
        if feed is None or out is None or not self._known(feed):
            return
        if unit["type"] == "recycle":
            if not puts.get("IsIgnored", True):  # active: its inlet into the estimate
                for member in ("Temperature", "Pressure", "MolarFlow"):
                    self.values[(out, member)] = self.values[(feed, member)]
                self.fractions[out] = self.fractions[feed]
            return
        if unit["type"] == "pfreactorop":  # the stand-in's bed passes its feed on
            for member in ("Temperature", "Pressure", "MolarFlow"):
                self._set_calc(out, member, self.values[(feed, member)])
            self.fractions.setdefault(out, self.fractions[feed])
            return
        t_in = self.values[(feed, "Temperature")]
        p_in = self.values[(feed, "Pressure")]
        flow = self.values[(feed, "MolarFlow")]
        out_p_spec = (out, "Pressure") in self.specified
        out_t_spec = (out, "Temperature") in self.specified
        dp_spec = (
            name,
            "PressureDrop",
        ) in self.specified or "PressureDropValue" in puts
        type_ = unit["type"]
        if type_ == "valveop":
            if out_p_spec + dp_spec != 1:
                return  # unspecified, or two outlet specifications
            dp = puts.get("PressureDropValue", self.values.get((name, "PressureDrop")))
            p_out = self.values[(out, "Pressure")] if out_p_spec else p_in - dp
            t_out = t_in - 0.002 * (p_in - p_out)
        elif type_ in ("heaterop", "coolerop"):
            energy = puts.get("EnergyStream")
            duty_spec = energy is not None and (energy, "HeatFlow") in self.specified
            if not dp_spec or out_t_spec + duty_spec != 1:
                return
            dp = puts.get("PressureDropValue", self.values.get((name, "PressureDrop")))
            p_out = p_in - dp
            if duty_spec:
                t_out = t_in + self.values[(energy, "HeatFlow")] * 3600.0 / (
                    flow * CP_KJ_PER_KGMOLE_K
                )
            else:
                t_out = self.values[(out, "Temperature")]
                if energy is not None:
                    self._set_calc(
                        energy,
                        "HeatFlow",
                        flow * CP_KJ_PER_KGMOLE_K * (t_out - t_in) / 3600.0,
                    )
            self._set_calc(name, "PressureDrop", dp)
        else:  # pumpop, compressor
            ppv = "ProductPressureValue" in puts
            if out_p_spec + ppv != 1:
                return
            p_out = (
                self.values[(out, "Pressure")]
                if out_p_spec
                else puts["ProductPressureValue"]
            )
            t_out = t_in + (1.0 if type_ == "pumpop" else 0.05 * (p_out - p_in))
            energy = puts.get("EnergyStream")
            if energy is not None:
                self._set_calc(energy, "HeatFlow", 0.01 * flow * (p_out - p_in))
        self._set_calc(out, "Pressure", p_out)
        self._set_calc(out, "Temperature", t_out)
        self._set_calc(out, "MolarFlow", flow)
        self.fractions.setdefault(out, self.fractions[feed])
        if type_ == "valveop":
            self._set_calc(name, "PressureDrop", p_in - p_out)

    def run_column(self) -> None:
        c = self.column
        active = {n: s for n, s in self.specs.items() if s["active"]}
        feasible = (
            len(active) == COLUMN_DOF
            and all(self._feasible(s) for s in active.values())
            and not any(set(pair) <= set(active) for pair in self.out_of_reach)
        )
        iterations = CONVERGED_ITERATIONS if feasible else c["cap"]
        c["dirty"] = False
        self._spend(iterations * TIMES["iteration"])
        c["iteration"] = iterations
        c["converged"] = feasible
        if feasible:
            for spec in active.values():
                if spec["type"] == "clmrefluxspec":
                    c["reflux"] = spec["goal"]
                if spec["type"] == "clmdrawspec":
                    c["top"] = spec["goal"]
        if self.column_streams:
            if not feasible:
                for key in ("distillate", "bottoms", "vapour"):
                    self.fractions.pop(self.column_streams[key], None)
            self.solve()

    def _feasible(self, spec: dict) -> bool:
        goal = spec["goal"]
        if goal is None:
            return False
        if spec["type"] == "clmdrawspec":
            return 0.0 < goal < self._column_feed_flow()
        if spec["type"] == "clmrefluxspec":
            return goal > 0.0
        if spec["type"] == "clmtempspec":
            return -200.0 < goal < 1200.0
        return 0.0 < goal < 0.9999


def make_probe_session(
    fake: FakeSpecFlowsheet,
) -> Callable[[Callable[[str, dict], None]], HysysSession]:
    """A ``session_factory`` for probe 20's ``run_probe``: the fake's session with the log."""
    return lambda log: fake.session(log=log)
