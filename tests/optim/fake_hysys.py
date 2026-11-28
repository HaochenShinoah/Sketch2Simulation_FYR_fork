"""The fake HYSYS backend of M2: a COM layer in-process, with a fault-injection contract.

Plan section 8, the M2 cell: "a fake HYSYS backend ... with a fault-injection contract
(seeded failure regions, timeouts, write refusals, partial ``IsKnown`` propagation) so
the evaluator, the ladder and the stopping rules run in pytest without a licence".
Built by session G and finished by session H under ``orch_decisions_g_fake_backend.md``
(auto mode, for Haochen's confirmation).

It has no physics. Its numbers are fixtures, never HYSYS results; its failures take the
forms the facts file, the registry and the probe logs record, and a behaviour no probe
records is refused (:class:`UnverifiedMember` for a member, :class:`UnrecordedInput` for
a value) or built only as a kind marked ``synthetic``. It is never more forgiving than
HYSYS. Nothing in ``sketch2sim/`` imports this module, and it imports no other session's
test module.

The fork's fake COM layer (``STUB`` in ``tests/test_generated_script_runs.py``) is not
imported, wrapped or changed (what "extending" it means is held for Haochen). This module
follows its conventions: objects are reached by name through collections, and units are
attached by name. It differs where ``HysysSession`` and the gate need more: members are
strict, ``SimulationCases.Open`` and ``Close(False)`` exist, errors carry ``hresult``,
values carry ``IsKnown``, and a release solves.

Strict members: a served member behaves as recorded; a member of the registry's
``tlb`` status, or one the registry knows for another access only, or one the fake does
not serve, raises :class:`UnverifiedMember`; a member the registry does not know on that
kind of object, or records as not existing, raises pywin32's ``AttributeError``. An
object keeps the process and the case it came from: after a kill, a quit or a reopen it
reaches nothing in the new state (the post-kill forms of point 6, or
:class:`UnverifiedMember` for a closed case's handle).

Log citations are lines of ``tools/hysys_probes/results/*.jsonl`` (P1 is
``probe_20261029_041746.jsonl``, P3 ``probe3_20261029_043116.jsonl``, P10
``probe10_20261112_182030.jsonl``, P11 ``probe11_20261113_011736.jsonl``); a dotted id
(``solver.CanSolve.put.3``) is an entry of the registry ``hysys_com_facts.json``.
"""

from __future__ import annotations

import math
import random
from collections.abc import Callable, Iterator, Mapping
from dataclasses import dataclass, field, replace
from pathlib import Path
from typing import Any

import pytest

from sketch2sim.optim.hysys import Entry, HysysSession
from sketch2sim.optim.hysys.com_facts import load_registry

# -- the guard: no test may start HYSYS (orch_rules.md rule 7) ---------------------------

GUARDED: tuple[tuple[str, str], ...] = (
    ("sketch2sim.optim.hysys.session", "_dispatch_ex"),
    ("sketch2sim.optim.hysys.session", "WindowsProcessTable"),
    ("sketch2sim.optim.hysys.processes", "WindowsProcessTable"),
    ("sketch2sim.optim.hysys", "WindowsProcessTable"),
)
"""The names the guard replaces: the real ``DispatchEx`` and the real Windows process
table (copied from ``tests/optim/standin_fork_build.py``'s ``GUARDED``)."""


class RealHysysRefused(RuntimeError):
    """A test reached for the real HYSYS or the real Windows process table."""


def refuse_real_hysys(*args: Any, **kwargs: Any) -> Any:
    raise RealHysysRefused(
        "a test reached for the real HYSYS or the Windows process table: give the "
        "session the fake backend's process table and dispatch"
    )


def guard_real_hysys() -> Iterator[None]:
    """Patch the guarded names, yield, put the real names back (a generator, so that a
    test can drive it as pytest drives the fixture)."""
    patch = pytest.MonkeyPatch()
    try:
        for module, name in GUARDED:
            patch.setattr(f"{module}.{name}", refuse_real_hysys)
        yield
    finally:
        patch.undo()


no_real_hysys = pytest.fixture(autouse=True, name="no_real_hysys")(guard_real_hysys)
"""The guard as an autouse fixture: import it by name into each test module."""


# -- COM errors in the forms the probe logs record (point 7) -----------------------------

DISP_E_EXCEPTION = -2147352567
"""HYSYS raises its own errors under this HRESULT, with its code as the ``scode``, the
sixth item of ``excepinfo`` (``gate.DISP_E_EXCEPTION``)."""
E_ACCESSDENIED = -2147024891
"""A refused write of a calculated value (P1:23, ``fail.overspecify``)."""
E_INVALIDARG = -2147024809
"""A temperature below absolute zero (P1:19, ``fail.below_absolute_zero``)."""
E_FAIL = -2147467259
"""A spec read while the column is unsolved (``column_specification.CurrentValue.get.2``,
``GoalValue.get.2``; P11:57)."""
DISP_E_TYPEMISMATCH = -2147352571
"""A bare HRESULT with ``argerror`` 1 and no ``excepinfo`` (P8:4, :5)."""
RPC_S_CALL_FAILED = -2147023170
"""The pending call when its HYSYS is killed, bare (P15:42, P14:19)."""
RPC_S_SERVER_UNAVAILABLE = -2147023174
"""A later call through a member used before the kill (P15:42's read-back, P15:44)."""

STRERROR: dict[int, str] = {
    DISP_E_EXCEPTION: "发生意外。",
    DISP_E_TYPEMISMATCH: "类型不匹配。",
    RPC_S_CALL_FAILED: "远程过程调用失败。",
    RPC_S_SERVER_UNAVAILABLE: "RPC 服务器不可用。",
}
"""The texts the logs record (``str(com_error)`` on the probe machine's locale): "Exception
occurred.", "Type mismatch.", "The remote procedure call failed.", "The RPC server is
unavailable." The gate reads only ``hresult`` and the ``scode``."""


class FakeComError(Exception):
    """The shape of pywin32's ``pywintypes.com_error``: ``args`` are ``(hresult,
    strerror, excepinfo, argerror)``, and each is an attribute too."""

    def __init__(
        self,
        hresult: int,
        strerror: str | None = None,
        excepinfo: tuple | None = None,
        argerror: int | None = None,
    ) -> None:
        super().__init__(hresult, strerror, excepinfo, argerror)
        self.hresult = hresult
        self.strerror = strerror
        self.excepinfo = excepinfo
        self.argerror = argerror


def hysys_error(scode: int) -> FakeComError:
    """HYSYS's own error: ``excepinfo`` is ``(0, None, None, None, 0, scode)``, the
    shape of every ``excepinfo`` the logs record."""
    return FakeComError(
        DISP_E_EXCEPTION,
        STRERROR[DISP_E_EXCEPTION],
        (0, None, None, None, 0, scode),
        None,
    )


def type_mismatch(argerror: int = 1) -> FakeComError:
    return FakeComError(
        DISP_E_TYPEMISMATCH, STRERROR[DISP_E_TYPEMISMATCH], None, argerror
    )


def call_failed() -> FakeComError:
    return FakeComError(RPC_S_CALL_FAILED, STRERROR[RPC_S_CALL_FAILED], None, None)


def server_unavailable() -> FakeComError:
    return FakeComError(
        RPC_S_SERVER_UNAVAILABLE, STRERROR[RPC_S_SERVER_UNAVAILABLE], None, None
    )


def member_lookup_failed(name: str) -> AttributeError:
    """pywin32's failed lookup of a member to get or call (P1:36 "Item.Pressure")."""
    return AttributeError(name)


def property_put_failed(name: str) -> AttributeError:
    """pywin32's failed lookup of a member to put (P1:35; ``dynamic.py`` line 699)."""
    return AttributeError(f"Property '{name}' can not be set.")


class FakeRefusal(RuntimeError):
    """The fake refuses to pretend: no COM error, so the gate passes it through."""


class UnverifiedMember(FakeRefusal):
    """A member the registry marks ``tlb``, has no entry for at this access, or the fake
    does not serve, or a handle the fake cannot honour (a closed case's)."""


class UnrecordedInput(FakeRefusal):
    """A value no probe records HYSYS's answer to (:data:`DOMAINS`): waits for a probe."""


class Stalled(RuntimeError):
    """A call stalled while no deadline could kill its process: HYSYS would hang here."""


# -- the served members (point 3) ---------------------------------------------------------

REGISTRY = load_registry()
"""The COM registry, read once: the strict members follow its statuses."""

SENSITIVITIES: tuple[str, ...] = ("Flow", "Temp", "Pres", "Comp", "Enth", "VapFrac")
"""A recycle's six sensitivities, ``<name>SensitivityValue`` (P11:52's ``rcy`` record)."""

SERVED: tuple[tuple[str, str, str], ...] = (
    ("application", "Visible", "put"),
    ("application", "SimulationCases.Open", "call"),
    ("application", "Quit", "call"),
    ("simulation_case", "Activate", "call"),
    ("simulation_case", "Close", "call"),
    ("simulation_case", "SaveAs", "call"),
    ("solver", "CanSolve", "put"),
    ("solver", "IsSolving", "get"),
    ("column_flowsheet", "CfsConverged", "get"),
    ("column_flowsheet", "DegreesOfFreedom", "get"),
    ("column_flowsheet", "SolvingStatus", "get"),
    ("column_flowsheet", "Run", "call"),
    ("column_flowsheet", "Reset", "call"),
    ("column_flowsheet", "MaximumIterations", "get"),
    ("column_flowsheet", "MaximumIterations", "put"),
    ("column_flowsheet", "ColumnAlgorithm", "get"),
    ("column_flowsheet", "Operations.Item", "get"),
    ("column_flowsheet", "MaterialStreams.Item", "get"),
    ("column_specification", "GoalValue", "get"),
    ("column_specification", "GoalValue", "put"),
    ("column_specification", "CurrentValue", "get"),
    ("tray_section", "NumberOfTrays", "get"),
    ("tray_section", "NumberOfTrays", "put"),
    ("tray_section", "TopStagePressure.SetValue", "call"),
    ("tray_section", "BottomStagePressure.SetValue", "call"),
    ("recycle", "RecycleConvergence", "get"),
    ("recycle", "MaximumIterationsValue", "get"),
    ("recycle", "MaximumIterationsValue", "put"),
    *(
        ("recycle", f"{s}SensitivityValue", access)
        for s in SENSITIVITIES
        for access in ("get", "put")
    ),
    ("material_stream", "MolarFlow", "get"),
    ("material_stream", "Temperature", "get"),
    ("material_stream", "Temperature.SetValue", "call"),
    ("material_stream", "ComponentMolarFlowValue", "get"),
    ("material_stream", "ComponentMolarFractionValue", "get"),
    ("energy_stream", "HeatFlow.GetValue", "call"),
    ("real_variable", "IsKnown", "get"),
    ("real_variable", "GetValue", "call"),
    ("real_variable", "SetValue", "call"),
    ("tee", "SplitsValue", "get"),
    ("tee", "SplitsValue", "put"),
    ("pfr", "TubeLengthValue", "get"),
    ("pfr", "TubeLengthValue", "put"),
    ("heater", "DutyValue", "get"),
)
"""Every member the fake serves, as (object kind, member, access); a test checks that the
registry marks each ``verified`` (``load_registry().check``), except :data:`OVERRIDES`."""

OVERRIDES: dict[tuple[str, str, str], str] = {
    ("column_flowsheet", "Specifications.Item", "get"): (
        "the registry marks it tlb, but facts section 5 lists Item from P2 and probe 11 "
        "wrote GoalValue through it (hysys_cs4_oracle.py lines 667 and 863)"
    ),
    ("simulation_case", "Solver", "get"): (
        "no registry entry, but every probe and HysysSession.hold reach the solver "
        "through case.Solver (facts section 2; registry solver.CanSolve.put)"
    ),
    ("material_stream", "MolarFlow.SetValue", "call"): (
        "the registry records only E_ACCESSDENIED on a calculated stream (P1), while "
        "real_variable.SetValue.call records writes in kgmole/h (P1, P2); "
        "variables.json writes the fresh hydrogen's flow so"
    ),
}
"""Members served though the registry does not mark them verified, each with its source."""

HOLD_ONLY_PUTS: dict[str, str] = {
    "MaximumIterationsValue": "recycle.MaximumIterationsValue.put, .put.2",
    **{
        f"{s}SensitivityValue": f"recycle.{s}SensitivityValue.put"
        for s in SENSITIVITIES
        if s != "Flow"
    },
}
"""Recycle members whose put the registry verifies only under the hold (P11, P15);
``FlowSensitivityValue`` also with the solver running (P5)."""

UNVERIFIED: dict[tuple[str, str, str], str] = {
    ("column_flowsheet", "ClearAllEstimates", "call"): "registry tlb",
    ("column_flowsheet", "UpdateFromSolution", "call"): "registry tlb",
    ("column_flowsheet", "DampingFactor", "get"): "registry tlb",
    ("column_flowsheet", "DampingFactor", "put"): "no registry entry",
    ("column_flowsheet", "ColumnAlgorithm", "put"): "no registry entry",
    ("heater", "DutyValue", "put"): "registry tlb",
    ("column_copy", "values", "get"): (
        "the column-internal copy's values: no probe separates them from the main "
        "stream's (waits for a probe)"
    ),
}
"""Members the fake refuses with :class:`UnverifiedMember`, each with its reason; any
other unserved member is judged by the registry (:meth:`_Com._unserved`)."""


def unverified(kind: str, member: str, access: str) -> UnverifiedMember:
    reason = UNVERIFIED.get((kind, member, access), "no registry entry")
    return UnverifiedMember(f"{kind}.{member}.{access}: {reason}")


# -- fixtures of the fake flowsheet (point 4) ----------------------------------------------

COMPONENTS: tuple[str, ...] = ("Toluene", "Hydrogen", "Methane", "Benzene")
"""cs4's component order (D0's sample handle table)."""

MOLECULAR_WEIGHTS: dict[str, float] = {
    "Toluene": 92.14,
    "Hydrogen": 2.016,
    "Methane": 16.043,
    "Benzene": 78.113,
}
"""Fixture molecular weights, rounded so that toluene + hydrogen gives benzene + methane
with the mass balance closed exactly (92.14 + 2.016 = 16.043 + 78.113)."""

TOLUENE_FEED_KGMOLE_H = 108.7
"""The fresh toluene feed (``variables.json``, H2_to_tol_fresh: "written as ratio x 108.7
kgmole/h")."""


@dataclass(frozen=True)
class Variable:
    """One cs4 search variable: its ``variables.json`` id and a test box around a base
    value. The base values are schemas section 7's example ``x`` (illustrative; not
    probe 11's oracle, which is at the old basis); the boxes are fixtures."""

    id: str
    base: float
    lower: float
    upper: float


CS4_VARIABLES: tuple[Variable, ...] = (
    Variable("H101_Tout", 627.5, 580.0, 640.0),
    Variable("purge", 0.084, 0.05, 0.2),
    Variable("H2_to_tol_fresh", 2.87, 2.0, 4.0),
    Variable("T101_rec", 0.985, 0.95, 0.995),
    Variable("T101_P", 236.0, 170.0, 340.0),
    Variable("E102_Tout", 41.0, 35.0, 50.0),
    Variable("R101_V1", 29.82, 10.0, 60.0),
    Variable("R101_V2", 11.19, 5.0, 40.0),
)

STREAMS: tuple[str, ...] = (
    "Toluene",
    "Hydrogen",
    "Preheated Feed",
    "Heated Feed",
    "R-101 Bed 1 Outlet",
    "Reactor Effluent",
    "Cooled Reactor Effluent",
    "Separator Gas",
    "Separator Gas RCY",
    "Column Feed",
    "Benzene Product",
    "Benzene",
    "Column Bottoms",
    "Column Bottoms RCY",
    "S16",
)
"""Main-flowsheet streams the fake serves (cs4's names, D0's sample handle table)."""

DOWNSTREAM: dict[str, tuple[str, ...]] = {
    "R-101": (
        "R-101 Bed 1 Outlet",
        "Reactor Effluent",
        "Cooled Reactor Effluent",
        "Separator Gas",
        "Column Feed",
        "Benzene Product",
        "Benzene",
        "Column Bottoms",
        "S16",
    ),
    "T-101 Benzene Column": ("Benzene Product", "Benzene", "Column Bottoms"),
}
"""The streams a failure of each unit leaves unknown: its products and every stream after
them in the fake's topology (point 8). The facts' counts belong to the real flowsheet."""

COLUMN = "T-101 Benzene Column"
TRAY_SECTION = f"{COLUMN}/Main Tower"
"""The tray section's name as ``variables.json`` writes it."""
COLUMN_PRODUCTS: tuple[str, ...] = ("Benzene Product", "Column Bottoms")
RECYCLES: tuple[str, ...] = ("RCY-1", "RCY-2")
RECYCLE_STREAMS: dict[str, tuple[str, str]] = {
    "RCY-1": ("Separator Gas", "Separator Gas RCY"),
    "RCY-2": ("Column Bottoms", "Column Bottoms RCY"),
}
CONVERGED = 1
"""``RecycleConvergence`` codes: 0 Unconverged, 1 Converged, 3 MaxIterations (facts
section 7; ``recycle.RecycleConvergence.get``)."""

ENERGY_STREAMS: dict[str, tuple[tuple[str, ...], float]] = {
    "Q-P-101AB": ((), 3.0),
    "Q-E-101": ((), 5100.0),
    "Q-H-101": (("Heated Feed",), 8400.0),
    "Q-C-101AB": ((), 180.0),
    "Q-E-102": (("Cooled Reactor Effluent",), 9100.0),
    "Q-E-103": (("Column Feed",), 900.0),
    "Q-E-105": (("Benzene",), 120.0),
    "Q-Condenser": (COLUMN_PRODUCTS, 2300.0),
    "Q-Reboiler": (COLUMN_PRODUCTS, 2450.0),
}
"""cs4's seven unit energy streams (D0's sample handle table) and the column's two: the
streams whose unknown makes the duty unknown (the unit's products in the fake's topology;
both products for the column's duties), and the duty at the base in kW. The duties of
H-101, E-102, the condenser and the reboiler are schemas section 7's example
(illustrative); the other five are fixtures."""

HEATERS: dict[str, str] = {
    "H-101 Feed Heater": "Q-H-101",
    "E-101 Feed Preheater": "Q-E-101",
    "E-103 Tower Feed Heater": "Q-E-103",
}
"""cs4's heaters (``heaterop``) and their energy streams: ``DutyValue`` reads that duty."""

HEATER_INLET_C: dict[str, float] = {"H-101 Feed Heater": 210.0}
"""H-101's inlet temperature, "Preheated Feed" (a fixture): an outlet written below it
solves to a negative duty with every value known (P1:21; facts section 3)."""

WRITES: dict[tuple[str, str], str] = {
    ("Heated Feed", "Temperature"): "H101_Tout",
    ("Cooled Reactor Effluent", "Temperature"): "E102_Tout",
    ("Hydrogen", "MolarFlow"): "H2_to_tol_fresh",
    (TRAY_SECTION, "TopStagePressure"): "T101_P",
}
"""The specified values the fake models a write of, and the variable each sets."""

SPECIFIED: frozenset[tuple[str, str]] = frozenset(
    {*WRITES, ("Toluene", "MolarFlow"), ("Column Feed", "Temperature")}
)
"""Every specified value the fake knows (the rest are calculated: a write raises
E_ACCESSDENIED, P1:23); Column Feed's temperature is specified (P13), the fresh toluene's
flow too; the fake does not model a write of either (:class:`UnverifiedMember`)."""

SPECS: dict[str, str | None] = {"Benzene Recovery": "T101_rec", "Benzene Purity": None}
"""T-101's two specs (D0's sample handle table): the recovery is the variable T101_rec;
the purity is pinned (:data:`PURITY_GOAL`), and the fake models no write of it."""

PURITY_GOAL = 0.995
"""The pinned purity (P11:57 reads goal 0.995)."""

CAP_SHORTFALL: dict[str, float] = {
    "Benzene Recovery": 5.7e-4,
    "Benzene Purity": 3.05e-3,
}
"""How far a spec's current value stays below its goal at the cap (P11:52: recovery
0.98943 against 0.99, purity 0.99694 against 0.99999): fixtures with their source."""

BED_VOLUMES: dict[str, str] = {"R-101 Bed 1": "R101_V1", "R-101 Bed 2": "R101_V2"}
BASE_LENGTHS_M: dict[str, float] = {"R-101 Bed 1": 10.0, "R-101 Bed 2": 5.0}
"""Fixture bed lengths at the base volumes: a length write sets the bed volume in
proportion (``variables.json``: the volume is "written as" a tube length)."""

BASE_TRAYS, BASE_FEED_STAGE = 25, 12
"""T-101's 25 trays with the feed on 12 (decision 15; P13's resize 42 to 25 put the feed
from 20 on 12: ``tray_section.NumberOfTrays.put.3``)."""

UNKNOWN = -32767.0
"""HYSYS's sentinel of an unknown value (facts section 3)."""

ABSOLUTE_ZERO_C = -273.15


def _positive(v: float) -> bool:
    return v > 0


DOMAINS: dict[str, tuple[Callable[[Any], bool], str]] = {
    "H2_to_tol_fresh": (
        lambda v: 150 <= v <= 600,
        "a fresh hydrogen flow from 150 to 600 kgmole/h (variables.json, written_as)",
    ),
    "T101_rec": (lambda v: 0 < v < 1, "a recovery goal inside (0, 1)"),
    "pressure": (_positive, "a stage pressure above 0 kPa"),
    "trays": (
        lambda v: isinstance(v, int) and not isinstance(v, bool) and 25 <= v <= 42,
        "a whole stage count from 25 to 42, cs4's recorded span (NumberOfTrays.put.2, "
        ".put.3: 42, 29, 27, 25)",
    ),
    "column_cap": (
        lambda v: isinstance(v, int) and not isinstance(v, bool) and v >= 1,
        "a whole iteration cap of at least 1",
    ),
    "MaximumIterationsValue": (
        lambda v: v >= 1 and float(v).is_integer(),
        "a whole recycle maximum of at least 1",
    ),
    "sensitivity": (
        lambda v: 1 <= v <= 10,
        "a sensitivity from 1 to 10, where the bands are recorded (P11:51)",
    ),
    "purge": (
        lambda v: v == 0 or 0.05 <= v <= 0.2,
        "a purge of 0 (P3:8) or from 0.05 to 0.2, the purges P3:7 solved",
    ),
}
"""The values whose answer the fake models, per written quantity, outside of which a write
raises :class:`UnrecordedInput` (waits for a probe). Recorded edges are modelled, not
refused: -300 C raises E_INVALIDARG (P1:19); a heater outlet below its inlet solves to a
negative duty (P1:21); a bed length of 0 or -10 is accepted and fails (P10:56, P11:57); a
purge of 0 runs RCY-1 to its maximum (P3:8). Non-finite values are refused everywhere."""

# -- time (point 10) and repeatability (point 9) --------------------------------------------

TIMES_S: dict[str, float] = {
    "start": 77.0,  # the longest of the nine DispatchEx times of facts section 1
    "first_open": 8.6,  # P13
    "reopen_step": 1.1,  # each later open in one process (SimulationCases.Open.call.2)
    "warm_solve": 0.8,  # P11's warm re-solves, 0.26 to 1.47 s
    "quit_gone": 5.0,  # application.Quit.call: returns at once, the PID gone after ~5 s
    "kinetic_call": 0.006,  # P10:62, release_s 0.0063
    "kinetic_settle": 7.9,  # P10:62, solve_s 7.924
    "slow_settle": 7.4,  # P1:18, a healthy evaluation's 7.424 s wait
    "close": 0.05,  # simulation_case.Close.call: 0.03 to 0.06 s
    "save": 0.2,  # simulation_case.SaveAs.call: 0.2 s
    "zero_length_release": 0.010,  # solver.CanSolve.put.3; P11:57 total_s
    "zero_length_run": 0.007,  # column_flowsheet.Run.call.6; P11:57 column s
    "column_run": 0.0199,  # T-101's 5 iterations (P11:53, :55) at 3.98e-3 s (P11:54)
    "resize": 0.04,  # tray_section.NumberOfTrays.put.3: 0.04 s each
    "recycle_iteration": 0.15,  # cs4's RCY-1: 0.253 s at 1, 0.354 at 2, 0.817 at 5
    # iterations (P11:48, :47, :40), about 0.10 to 0.15 s per iteration
    "sleep_min": 1e-3,  # a fixture: a sleep of 0 cannot freeze the clock
    "read": 1e-3,  # a fixture: a value read (held writes "about 1 ms each": CanSolve.put)
}
"""The fake clock's modelled times, each a fixture with its record. On cs4 a P3 or P2
time is a fixture taken from another flowsheet."""

ITERATIONS_NEEDED: dict[str, int] = {"column": 5, "recycle": 5}
"""The iterations a cs4 solve needs, the most recorded: T-101 5 after a release
(P11:53, :55; 3 at P11:58, 2 at ``MaximumIterations.put.2``), RCY-1 up to 5 (P11:40) and
RCY-2 5 (``recycle.IterationNumberValue.get``). A cap or a maximum below it stops the
unit there, unconverged (P11:52; ``RecycleConvergence.get``: 3 at the maximum)."""

CAP_TIMES_S: dict[int, tuple[float, float]] = {
    10000: (39.791, 39.335),  # P11:52: the release, then cf.Run()
    1000: (3.587, 3.98),  # P11:54
}
"""A column run to its cap: (release, cf.Run()) in s at the two recorded caps. Any other
cap takes :data:`PER_ITERATION_S` per iteration for both."""

PER_ITERATION_S = 3.98e-3
"""The largest recorded time per iteration at the cap (P11:54's cf.Run(), 3.98 s at
1000); ``column_flowsheet.Run.call.6``: "about 4 ms per iteration"."""

SAVED_SETTINGS: dict[str, float] = {
    "column_cap": 10000,
    "recycle_sensitivity": 1.0,
    "recycle_maximum": 100,
}
"""What a reopened base reads (P14:16; P15 and P17, step 1)."""


def base_settings() -> dict[str, float]:
    """The base's settings by member: the column's cap, and each recycle's maximum and
    six sensitivities (:data:`SAVED_SETTINGS`)."""
    out: dict[str, float] = {"column_cap": SAVED_SETTINGS["column_cap"]}
    for rcy in RECYCLES:
        out[f"{rcy}.MaximumIterationsValue"] = SAVED_SETTINGS["recycle_maximum"]
        for s in SENSITIVITIES:
            out[f"{rcy}.{s}SensitivityValue"] = SAVED_SETTINGS["recycle_sensitivity"]
    return out


CONVERSION_BANDS: dict[float, float] = {1.0: 1.9e-4, 10.0: 2.7e-3}
"""The spread of re-solved conversions by recycle sensitivity (P11:51; facts section 11,
item 11): fixtures with their source. The band follows the largest of the twelve
sensitivities; one between the two takes the larger band, one below 1 the band at 1."""

BASE_CONVERSION = 0.75
"""The toluene conversion of the probe-11 oracle (facts section 13), the fake's base."""

POST_KILL_FORMS: tuple[str, ...] = ("cache", "unavailable", "lookup")
"""How calls after a kill fail (point 6). ``cache``, the default: a member used before on
that object raises RPC_S_SERVER_UNAVAILABLE, one never used raises pywin32's lookup
``AttributeError`` (an inference from pywin32's caching that fits P14 and P15);
``unavailable`` and ``lookup`` give one form to every call."""


# -- failure regions (point 5) --------------------------------------------------------------

KINDS: dict[str, bool] = {
    "recycle_max_iterations": False,  # P3:8; facts section 9
    "column_cap": False,  # P11:52
    "incomplete_kinetics": False,  # P10:62; registry solver.CanSolve.put.5
    "slow_settle": False,  # P1:18 (a healthy point)
    "balance_off": True,
    "no_product": True,
    "negative_dof": True,
}
"""The region kinds and whether each is ``synthetic`` (no probe records it in x). A
bed length of 0 or less and a purge of 0 are no regions: they follow the written value
(P11:57, P3:8). A stall is set by naming the call (``FakeHysys.stall``) and is synthetic
too: no probe places one in x. During ``incomplete_kinetics`` and ``slow_settle``,
``IsSolving`` reads True after the release returns: no probe records that reading (the
harsher of two unrecorded readings, decision 8). Not built: a write refusal or an invalid
value placed in x, ``spec_not_met`` and P1:43's vector state."""


@dataclass(frozen=True)
class Region:
    """A box in [0, 1] of the variables' test boxes (missing ids span [0, 1])."""

    kind: str
    box: Mapping[str, tuple[float, float]]
    recycle: str = "RCY-1"

    def __post_init__(self) -> None:
        if self.kind not in KINDS:
            raise ValueError(f"unknown region kind {self.kind!r}")
        if self.recycle not in RECYCLES:
            raise ValueError(f"unknown recycle {self.recycle!r}")

    @property
    def synthetic(self) -> bool:
        return KINDS[self.kind]

    def contains(self, unit_x: Mapping[str, float]) -> bool:
        return all(lo <= unit_x[k] <= hi for k, (lo, hi) in self.box.items())


# -- the clock, its timers and the process table (points 6 and 10) --------------------------


class VirtualTimer:
    """``threading.Timer``'s surface on the virtual clock: it falls due at start + s."""

    def __init__(self, clock: VirtualClock, seconds: float, action: Callable[[], Any]):
        self.clock, self.seconds, self.action = clock, seconds, action
        self.daemon = False
        self.due: float | None = None
        self.cancelled = False
        self.fired = False

    def start(self) -> None:
        self.due = self.clock.now + self.seconds
        self.clock.timers.append(self)

    def cancel(self) -> None:
        self.cancelled = True

    @property
    def running(self) -> bool:
        return self.due is not None and not self.cancelled and not self.fired


class VirtualClock:
    """A clock that only ``sleep`` and modelled calls advance; due timers fire in order.
    It never moves back, also when a timer's action advances it."""

    def __init__(self) -> None:
        self.now = 0.0
        self.timers: list[VirtualTimer] = []

    def __call__(self) -> float:
        return self.now

    def timer(self, seconds: float, action: Callable[[], Any]) -> VirtualTimer:
        return VirtualTimer(self, seconds, action)

    def sleep(self, seconds: float) -> None:
        self.advance(max(seconds, TIMES_S["sleep_min"]))

    def advance(self, seconds: float) -> None:
        target = self.now + max(seconds, 0.0)
        while True:
            due = [t for t in self.timers if t.running and t.due <= target]
            if not due:
                break
            first = min(due, key=lambda t: t.due)
            self.now = max(self.now, first.due)
            first.fired = True
            first.action()
        self.now = max(self.now, target)

    def next_deadline(self) -> float | None:
        dues = [t.due for t in self.timers if t.running]
        return min(dues) if dues else None


class FakeProcessTable:
    """``ProcessTable`` over the backend's processes; it starts with the two dead
    entries listed on the laptop (PIDs 16716 and 24848, no thread: AGENTS.md). Its
    ``kill`` answers as ``WindowsProcessTable.kill`` does: True when it ended the process
    or the process is gone (also when another process has the PID now)."""

    def __init__(self, clock: VirtualClock) -> None:
        self.clock = clock
        self.processes: dict[int, Entry] = {16716: Entry(0), 24848: Entry(0)}
        self.gone_at: dict[int, float] = {}
        self.killed: list[int] = []
        self.on_kill: Callable[[int], None] = lambda pid: None

    def _settle(self) -> None:
        for pid, at in list(self.gone_at.items()):
            if self.clock.now >= at:
                self.processes.pop(pid, None)
                del self.gone_at[pid]

    def listed(self) -> frozenset[int]:
        self._settle()
        return frozenset(self.processes)

    def entries(self, pids) -> dict[int, Entry]:
        self._settle()
        return {p: self.processes[p] for p in pids if p in self.processes}

    def kill(self, pid: int, started: int) -> bool:
        self._settle()
        entry = self.processes.get(pid)
        if entry is None or entry.threads == 0 or entry.started != started:
            return True  # gone, ended, or the PID is another process's now
        self.processes[pid] = Entry(0, entry.started)
        self.gone_at.pop(pid, None)
        self.killed.append(pid)
        self.on_kill(pid)
        return True


# -- the COM objects (point 3) -----------------------------------------------------------------


@dataclass
class Call:
    """One entry of the call record (point 11): the object's name and its kind."""

    t: float
    pid: int | None
    object: str
    member: str
    kind: str
    value: Any = None
    object_kind: str = ""


class _Com:
    """A strict COM object. It keeps the process (PID) and the case generation it came
    from; a call through it after a kill or a quit raises the post-kill form, and one
    after a reopen raises :class:`UnverifiedMember`. A put is served by a method
    ``_put_<member>``."""

    _kind = "object"

    def __init__(
        self,
        backend: FakeHysys,
        name: str,
        *,
        username: str = "<unknown>",
        pid: int | None = None,
        gen: int | None = None,
    ) -> None:
        for key, value in (
            ("backend", backend),
            ("name", name),
            ("username", username),
            ("pid", backend.pid if pid is None else pid),
            ("gen", gen),
            ("used", set()),
            ("record_kind", self._kind),
            ("registry", (self._kind, "")),
        ):
            object.__setattr__(self, "_" + key, value)

    def _child(self, cls: type, *args: Any, **kwargs: Any) -> Any:
        """An object reached through this one: it keeps this one's process and case."""
        gen = self._gen if self._gen is not None else self._backend.case_gen
        return cls(self._backend, *args, pid=self._pid, gen=gen, **kwargs)

    def _dead(self) -> bool:
        backend = self._backend
        return self._pid != backend.pid or not backend.alive

    def _post_kill(self, member: str, put: bool, used: bool) -> Exception:
        form = self._backend.post_kill
        if form == "unavailable" or (form == "cache" and used):
            return server_unavailable()
        name = f"{self._username}.{member}"
        return property_put_failed(name) if put else member_lookup_failed(name)

    def _enter(self, member: str, put: bool = False) -> None:
        if self._dead():
            raise self._post_kill(member, put, member in self._used)
        if self._gen is not None and self._gen != self._backend.case_gen:
            raise UnverifiedMember(
                f"{self._kind} {self._name!r}.{member}: a handle of a case closed or "
                "reopened since; no probe records what it does (look the object up again)"
            )
        self._used.add(member)
        self._backend.stall_point(f"{self._kind}.{member}")

    def _got(self, member: str, value: Any) -> Any:
        """A value read: it costs :data:`TIMES_S` ``read`` on the clock (a deadline can
        fire on a poll, and two snapshots of a solve that has not settled differ), and it
        is recorded when the backend's ``record_reads`` is set."""
        backend = self._backend
        backend._spend(TIMES_S["read"])
        if backend.record_reads:
            backend.calls.append(
                Call(
                    backend.clock.now,
                    backend.pid,
                    self._name,
                    member,
                    "read",
                    value,
                    self._record_kind,
                )
            )
        return value

    def _unserved(self, name: str, access: str) -> Exception:
        """The error of a member the fake does not serve. A dead object gives the
        post-kill form (pywin32 caches only members it found, so the member counts as
        never used); else :data:`UNVERIFIED`'s reason, else the registry's statuses."""
        put = access == "put"
        if self._dead():
            return self._post_kill(name, put, used=False)
        if (self._kind, name, access) in UNVERIFIED:
            return unverified(self._kind, name, access)
        if access == "get" and (self._kind, name, "call") in UNVERIFIED:
            return unverified(self._kind, name, "call")
        kind, prefix = self._registry  # a collection's members are its parent's
        found = REGISTRY.find(kind, prefix + name)
        absent = all(
            m.status == "negative" and "does not exist" in m.result.lower()
            for m in found
        )
        if absent:  # no record of it on this kind, or recorded as not existing
            full = f"{self._username}.{name}"
            return property_put_failed(full) if put else member_lookup_failed(full)
        statuses = sorted({m.status for m in found if m.access == access})
        return UnverifiedMember(
            f"{kind}.{prefix}{name}.{access}: the registry records "
            f"{', '.join(statuses) or 'no entry at this access'}; the fake does not "
            "serve it"
        )

    def __getattr__(self, name: str) -> Any:
        if name.startswith("_"):
            raise AttributeError(name)
        raise self._unserved(name, "get")

    def __setattr__(self, name: str, value: Any) -> None:
        put = getattr(type(self), f"_put_{name}", None)
        if put is None:
            raise self._unserved(name, "put")
        self._enter(name, put=True)
        put(self, value)


class RealVariable(_Com):
    """A HYSYS RealVariable: ``IsKnown``, ``GetValue(unit)``, ``SetValue(value, unit)``.
    Its record names its owner (``Heated Feed``) and the owner's member."""

    _kind = "real_variable"

    def __init__(
        self, backend, owner: str, member: str, unit: str, owner_kind: str, **kwargs
    ) -> None:
        super().__init__(backend, owner, **kwargs)
        for key, value in (
            ("member", member),
            ("unit", unit),
            ("record_kind", owner_kind),
        ):
            object.__setattr__(self, "_" + key, value)

    @property
    def IsKnown(self) -> bool:  # noqa: N802 - the COM name
        self._enter("IsKnown")
        known = self._backend.value(self) != UNKNOWN
        return self._got(f"{self._member}.IsKnown", known)

    def GetValue(self, unit: str) -> float:  # noqa: N802
        self._enter("GetValue")
        if unit != self._unit:
            raise UnverifiedMember(
                f"GetValue({unit!r}): only {self._unit!r} is modelled"
            )
        return self._got(f"{self._member}.GetValue", self._backend.value(self))

    def SetValue(self, value: float, unit: str) -> None:  # noqa: N802
        self._enter("SetValue")
        self._backend.write_variable(self, value, unit)


class MaterialStream(_Com):
    _kind = "material_stream"

    def _variable(self, member: str, unit: str) -> RealVariable:
        self._enter(member)
        return self._child(RealVariable, self._name, member, unit, self._kind)

    @property
    def Temperature(self) -> RealVariable:  # noqa: N802
        return self._variable("Temperature", "C")

    @property
    def MolarFlow(self) -> RealVariable:  # noqa: N802
        return self._variable("MolarFlow", "kgmole/h")

    @property
    def ComponentMolarFlowValue(self) -> tuple[float, ...]:  # noqa: N802
        self._enter("ComponentMolarFlowValue")
        value = self._backend.vector(self._name, per_second=True)
        return self._got("ComponentMolarFlowValue", value)

    @property
    def ComponentMolarFractionValue(self) -> tuple[float, ...]:  # noqa: N802
        self._enter("ComponentMolarFractionValue")
        value = self._backend.fractions(self._name)
        return self._got("ComponentMolarFractionValue", value)


class EnergyStream(_Com):
    _kind = "energy_stream"

    @property
    def HeatFlow(self) -> RealVariable:  # noqa: N802
        self._enter("HeatFlow")
        return self._child(RealVariable, self._name, "HeatFlow", "kW", self._kind)


class Heater(_Com):
    """A heater (``heaterop``): ``DutyValue`` reads its energy stream's duty in kW
    (``heater.DutyValue.get``); its put is ``tlb``."""

    _kind = "heater"

    @property
    def DutyValue(self) -> float:  # noqa: N802
        self._enter("DutyValue")
        value = self._backend.duty(HEATERS[self._name])
        return self._got("DutyValue", value)


class Tee(_Com):
    _kind = "tee"

    @property
    def SplitsValue(self) -> tuple[float, float]:  # noqa: N802
        self._enter("SplitsValue")
        purge = self._backend.written("purge")
        return self._got("SplitsValue", (1.0 - purge, purge))

    def _put_SplitsValue(self, value: Any) -> None:  # noqa: N802
        self._backend.write_splits(value, self)


class Pfr(_Com):
    _kind = "pfr"

    @property
    def TubeLengthValue(self) -> float:  # noqa: N802
        self._enter("TubeLengthValue")
        return self._got("TubeLengthValue", self._backend.lengths[self._name])

    def _put_TubeLengthValue(self, value: Any) -> None:  # noqa: N802
        self._backend.write_length(self._name, value, self)


class ColumnSpecification(_Com):
    _kind = "column_specification"

    @property
    def GoalValue(self) -> float:  # noqa: N802
        self._enter("GoalValue")
        return self._got("GoalValue", self._backend.spec_value(self._name, "goal"))

    @property
    def CurrentValue(self) -> float:  # noqa: N802
        self._enter("CurrentValue")
        value = self._backend.spec_value(self._name, "current")
        return self._got("CurrentValue", value)

    def _put_GoalValue(self, value: Any) -> None:  # noqa: N802
        self._backend.write_goal(self._name, value, self)


class TraySection(_Com):
    _kind = "tray_section"

    @property
    def NumberOfTrays(self) -> int:  # noqa: N802
        self._enter("NumberOfTrays")
        return self._got("NumberOfTrays", self._backend.trays)

    def _pressure(self, member: str) -> RealVariable:
        self._enter(member)
        return self._child(RealVariable, self._name, member, "kPa", self._kind)

    @property
    def TopStagePressure(self) -> RealVariable:  # noqa: N802
        return self._pressure("TopStagePressure")

    @property
    def BottomStagePressure(self) -> RealVariable:  # noqa: N802
        return self._pressure("BottomStagePressure")

    def _put_NumberOfTrays(self, value: Any) -> None:  # noqa: N802
        self._backend.write_trays(value, self)


class _Items(_Com):
    """A collection reached by name: ``Item(name)``. A name it does not hold raises
    :class:`UnverifiedMember`: the registry's failed reads through ``Item`` do not
    separate ``Item`` from what it returned (``ReactionSets.Item.get.2``)."""

    _kind = "collection"

    def __init__(self, backend, name: str, make: Callable[[str], Any], **kwargs):
        super().__init__(backend, name, **kwargs)
        object.__setattr__(self, "_make", make)

    def Item(self, name: str) -> Any:  # noqa: N802
        self._enter("Item")
        found = self._make(name)
        if found is None:
            raise UnverifiedMember(
                f"{self._name}.Item({name!r}): the collection holds no such name, and "
                "no probe records the form of that error"
            )
        object.__setattr__(found, "_username", "Item")  # P1:36 "Item.Pressure"
        return found


class ColumnCopy(_Com):
    """The column-internal copy of a stream: reachable, but its values are refused."""

    _kind = "column_copy"

    def __getattr__(self, name: str) -> Any:
        if name.startswith("_"):
            raise AttributeError(name)
        if self._dead():
            raise self._post_kill(name, False, used=False)
        raise unverified("column_copy", "values", "get")


class ColumnFlowsheet(_Com):
    _kind = "column_flowsheet"

    @property
    def CfsConverged(self) -> bool:  # noqa: N802
        self._enter("CfsConverged")
        return self._got("CfsConverged", self._backend.state.column_converged)

    @property
    def DegreesOfFreedom(self) -> int:  # noqa: N802
        self._enter("DegreesOfFreedom")
        return self._got("DegreesOfFreedom", self._backend.state.dof)

    @property
    def SolvingStatus(self) -> bool:  # noqa: N802
        self._enter("SolvingStatus")
        return self._got("SolvingStatus", False)  # False after Run() returns (P2)

    @property
    def MaximumIterations(self) -> int:  # noqa: N802
        self._enter("MaximumIterations")
        return self._got("MaximumIterations", self._backend.settings["column_cap"])

    @property
    def ColumnAlgorithm(self) -> int:  # noqa: N802
        self._enter("ColumnAlgorithm")
        return self._got("ColumnAlgorithm", 0)  # 0, HYSIM Inside-Out (registry, P2)

    def Run(self) -> None:  # noqa: N802
        self._enter("Run")
        self._backend.column_run(self)

    def Reset(self) -> None:  # noqa: N802
        self._enter("Reset")
        self._backend.column_reset(self)

    def _collection(self, member: str, make: Callable[[str], Any]) -> _Items:
        self._enter(member)
        items = self._child(_Items, f"{self._name}.{member}", make)
        object.__setattr__(items, "_registry", ("column_flowsheet", f"{member}."))
        return items

    @property
    def Operations(self) -> _Items:  # noqa: N802
        def item(name: str) -> TraySection | None:
            return (
                cf._child(TraySection, TRAY_SECTION) if name == "Main Tower" else None
            )

        cf = self
        return self._collection("Operations", item)

    @property
    def Specifications(self) -> _Items:  # noqa: N802
        def item(name: str) -> ColumnSpecification | None:
            return cf._child(ColumnSpecification, name) if name in SPECS else None

        cf = self
        return self._collection("Specifications", item)

    @property
    def MaterialStreams(self) -> _Items:  # noqa: N802
        def item(name: str) -> ColumnCopy | None:
            return cf._child(ColumnCopy, name) if name in COLUMN_PRODUCTS else None

        cf = self
        return self._collection("MaterialStreams", item)

    def _put_MaximumIterations(self, value: Any) -> None:  # noqa: N802
        self._backend.write_setting("column_cap", "column_cap", value, self)


class Recycle(_Com):
    """A recycle: ``RecycleConvergence``, ``MaximumIterationsValue`` and the six
    sensitivities, each read back as written (:data:`HOLD_ONLY_PUTS`)."""

    _kind = "recycle"
    _settings = (
        "MaximumIterationsValue",
        *(f"{s}SensitivityValue" for s in SENSITIVITIES),
    )

    @property
    def RecycleConvergence(self) -> int:  # noqa: N802
        self._enter("RecycleConvergence")
        return self._got("RecycleConvergence", self._backend.state.recycles[self._name])

    def __getattr__(self, name: str) -> Any:
        if name in Recycle._settings:
            self._enter(name)
            return self._got(name, self._backend.settings[f"{self._name}.{name}"])
        return super().__getattr__(name)

    def __setattr__(self, name: str, value: Any) -> None:
        if name not in Recycle._settings:
            return super().__setattr__(name, value)
        self._enter(name, put=True)
        if name in HOLD_ONLY_PUTS and not self._backend.held:
            raise UnverifiedMember(
                f"recycle.{name}.put with the solver running: {HOLD_ONLY_PUTS[name]} "
                "verify it only under the hold"
            )
        domain = "MaximumIterationsValue" if name.startswith("Max") else "sensitivity"
        self._backend.write_setting(f"{self._name}.{name}", domain, value, self)


class Solver(_Com):
    _kind = "solver"

    @property
    def IsSolving(self) -> bool:  # noqa: N802
        self._enter("IsSolving")
        backend = self._backend
        return self._got("IsSolving", backend.clock.now < backend.state.settles_at)

    def _put_CanSolve(self, value: Any) -> None:  # noqa: N802
        self._backend.can_solve(bool(value), self)


class Case(_Com):
    _kind = "simulation_case"

    @property
    def Solver(self) -> Solver:  # noqa: N802
        self._enter("Solver")
        return self._child(Solver, "Solver")

    def Activate(self) -> None:  # noqa: N802
        self._enter("Activate")

    def Close(self, save: bool) -> None:  # noqa: N802
        self._enter("Close")
        self._backend.close(self, save)

    def SaveAs(self, path: str) -> None:  # noqa: N802
        self._enter("SaveAs")
        self._backend.save(str(path), self)


class Cases(_Com):
    _kind = "application"

    def Open(self, path: str) -> Case:  # noqa: N802
        self._enter("SimulationCases.Open")
        return self._backend.open(str(path), self)


class Application(_Com):
    _kind = "application"

    @property
    def SimulationCases(self) -> Cases:  # noqa: N802
        self._enter("SimulationCases")
        cases = Cases(self._backend, "SimulationCases", pid=self._pid)
        object.__setattr__(cases, "_registry", ("application", "SimulationCases."))
        return cases

    def Quit(self) -> None:  # noqa: N802
        self._enter("Quit")
        self._backend.quit(self)

    def _put_Visible(self, value: Any) -> None:  # noqa: N802
        self._backend.record(self, "Visible", "setting", bool(value))


# -- the state of one solve ----------------------------------------------------------------


@dataclass
class SolveState:
    column_converged: bool = True
    dof: int = 0
    recycles: dict[str, int] = field(
        default_factory=lambda: dict.fromkeys(RECYCLES, CONVERGED)
    )
    unknown: frozenset[str] = frozenset()
    settles_at: float = 0.0
    conversion: float = BASE_CONVERSION
    column_failure: str | None = None  # "cap" or "feed_unknown" (R-101 failed)
    synthetic: frozenset[str] = frozenset()


# -- the backend ------------------------------------------------------------------------------


def _key(path: Any) -> str:
    """A case file's key: its resolved path, as ``HysysSession.open`` passes it (no file
    is read or written)."""
    return str(Path(path).resolve())


def _finite(value: Any, what: str) -> float:
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise type_mismatch()  # a wrong argument type (P8:4, :5)
    if not math.isfinite(value):
        raise UnrecordedInput(f"{what} = {value!r}: no probe writes a value not finite")
    return float(value)


def check_domain(domain: str, value: Any, what: str) -> None:
    """Raise :class:`UnrecordedInput` when ``value`` lies outside :data:`DOMAINS`."""
    accepts, text = DOMAINS[domain]
    if not accepts(value):
        raise UnrecordedInput(
            f"{what} = {value!r}: the fake models only {text}; no probe records HYSYS's "
            "answer outside it (waits for a probe)"
        )


class FakeHysys:
    """One fake HYSYS: its clock, process table, case files, flowsheet and call record.

    ``quit_frees`` False keeps the process running after ``Quit`` returns, so that a
    caller's fallback kill can be tested."""

    def __init__(
        self,
        *,
        seed: int = 0,
        variables: tuple[Variable, ...] = CS4_VARIABLES,
        regions: tuple[Region, ...] = (),
        post_kill: str = "cache",
        stall: str | None = None,
        quit_frees: bool = True,
    ) -> None:
        if post_kill not in POST_KILL_FORMS:
            raise ValueError(f"post_kill must be one of {POST_KILL_FORMS}")
        self.random = random.Random(seed)
        self.variables = {v.id: v for v in variables}
        self.regions = tuple(regions)
        for region in self.regions:
            unnamed = sorted(set(region.box) - set(self.variables))
            if unnamed or not all(
                0.0 <= lo <= hi <= 1.0 for lo, hi in region.box.values()
            ):
                raise ValueError(
                    f"region {region.kind!r}: a box is ids of the variables with bounds "
                    f"0 <= lo <= hi <= 1 (unknown ids: {unnamed})"
                )
        self.post_kill = post_kill
        self.stall = stall  # "<kind>.<member>" of the call that stalls, or None
        self.quit_frees = quit_frees
        self.clock = VirtualClock()
        self.table = FakeProcessTable(self.clock)
        self.table.on_kill = self._killed
        self.calls: list[Call] = []
        self.record_reads = False
        self.next_pid = 30000
        self.pid: int | None = None
        self.alive = False
        self.opens_in_process = 0
        self.case_gen = 0
        self.case_open = False
        self.files: dict[str, dict] = {}
        self._load(self._base())

    # -- case files and the state ------------------------------------------------------

    def _base(self) -> dict:
        x = {k: v.base for k, v in self.variables.items()}
        return {
            "x": x,
            "settings": base_settings(),
            "trays": BASE_TRAYS,
            "feed_stage": BASE_FEED_STAGE,
            "lengths": dict(BASE_LENGTHS_M),
            "p_bottom": x["T101_P"] + 20.0,  # a fixture bottom-stage pressure, kPa
            "column": (False, False, frozenset()),
            "state": None,  # the base: the solution its inputs give
        }

    def _saved(self) -> dict:
        """What a save stores: the inputs, the settings, the stages and lengths, and the
        column's own condition, so the case reopens with the solution it was saved with
        (``CfsConverged.get.3``)."""
        return {
            "x": dict(self.x),
            "settings": dict(self.settings),
            "trays": self.trays,
            "feed_stage": self.feed_stage,
            "lengths": dict(self.lengths),
            "p_bottom": self.p_bottom,
            "column": (
                self.reset_unrun,
                self.resized_unrun,
                frozenset(self.pressures_needed),
            ),
            "state": replace(
                self.state, settles_at=0.0, recycles=dict(self.state.recycles)
            ),
        }

    def add_case(self, path: str) -> str:
        """A case file the fake holds (no file on disk): the base point and settings."""
        path = _key(path)
        self.files[path] = self._base()
        return path

    def _load(self, saved: dict) -> None:
        self.x = dict(saved["x"])
        self.settings = dict(saved["settings"])
        self.trays = saved["trays"]
        self.feed_stage = saved["feed_stage"]
        self.lengths = dict(saved["lengths"])
        self.p_bottom = saved["p_bottom"]
        self.held = False
        self.held_writes = False  # any write or setting since the hold (SaveAs.call.4)
        self.pending: dict[str, float] = {}
        reset, resized, needed = saved["column"]
        self.reset_unrun, self.resized_unrun = reset, resized
        self.pressures_needed: set[str] = set(needed)
        self.last_conversion: float | None = None
        # An open runs no solve: the case reads its stored solution (CfsConverged.get.3).
        # A saved case stores the state it was saved in; the base stores the state its
        # inputs give, so a region stays deterministic in x.
        stored = saved["state"]
        if stored is None:
            self.state = self._evaluate(self._nominal_conversion())[0]
            self.state.settles_at = 0.0
        else:
            self.state = replace(stored, recycles=dict(stored.recycles))

    # -- the session's side -------------------------------------------------------------

    def dispatch(self, prog_id: str) -> Application:
        """``DispatchEx``: the process is listed at once and the call returns after the
        start time. When the process is killed meanwhile (a start timeout), the call
        raises :class:`UnverifiedMember`: no probe records DispatchEx's error after a
        kill (``session.py``'s docstring)."""
        self.next_pid += 4
        self.pid, self.alive = self.next_pid, True
        self.opens_in_process = 0
        self.case_open = False
        started = 133_000_000_000_000_000 + int(self.clock.now * 1e7)
        self.table.processes[self.pid] = Entry(40, started)
        self._spend(
            TIMES_S["start"],
            killed=lambda: UnverifiedMember(
                "DispatchEx after its process was killed: the form is not recorded "
                "(waits for a probe)"
            ),
        )
        start = Call(self.clock.now, self.pid, "HYSYS.Application", prog_id, "start")
        start.object_kind = "application"
        self.calls.append(start)
        return Application(self, "HYSYS.Application", username="HYSYS.Application")

    def session(self, **kwargs: Any) -> HysysSession:
        """A ``HysysSession`` over this backend: its table, dispatch, sleep, clock, timer."""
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
        self.calls.append(
            Call(self.clock.now, pid, "AspenHysys.exe", "kill", "kill", None, "process")
        )

    def _raise_if_killed(self) -> None:
        """A call whose process was killed while it ran fails as P15:42's pending call."""
        if self.pid is not None and not self.alive:
            raise call_failed()

    def quit(self, app: Application) -> None:
        self.record(app, "Quit", "quit")
        self.alive = False
        if self.quit_frees:
            self.table.gone_at[self.pid] = self.clock.now + TIMES_S["quit_gone"]

    def open(self, path: str, cases: Cases) -> Case:
        key = _key(path)
        if key not in self.files:
            raise UnverifiedMember(f"Open({key!r}): the fake holds no such case")
        seconds = TIMES_S["first_open"] + TIMES_S["reopen_step"] * self.opens_in_process
        self.opens_in_process += 1
        self._spend(seconds)
        self.case_gen += 1
        self.case_open = True
        self._load(self.files[key])
        self.record(cases, "SimulationCases.Open", "open", key)
        return Case(self, key, username="Open", pid=self.pid, gen=self.case_gen)

    def close(self, case: Case, save: bool) -> None:
        self._spend(TIMES_S["close"])
        self.case_gen += 1  # the case's handles reach nothing now
        self.case_open = False
        self.record(case, "Close", "close", save)

    def save(self, path: str, case: Case) -> None:
        """``SaveAs``: the case's inputs, settings, stages and lengths. A save with the
        solver held after writes stores nothing (``SaveAs.call.4``, the harsher of the
        two held records)."""
        self._spend(TIMES_S["save"])
        key = _key(path)
        if self.held and self.held_writes:
            self.record(case, "SaveAs", "save_lost", key)
            return
        self.files[key] = self._saved()
        self.record(case, "SaveAs", "save", key)

    def stall_point(self, where: str) -> None:
        """A call named by ``stall`` outlasts every deadline until one kills its process;
        then it fails as the pending call (point 6). With no deadline left, Stalled."""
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

    def record(self, obj: _Com, member: str, kind: str, value: Any = None) -> None:
        if self.held and kind in ("write", "setting"):
            self.held_writes = True
        call = Call(self.clock.now, self.pid, obj._name, member, kind, value)
        call.object_kind = obj._record_kind
        self.calls.append(call)

    # -- the lookup (point 3) -----------------------------------------------------------------

    def lookup(self, word: str, name: str) -> Any:
        """``gate.Lookup``: ``stream`` is always the main-flowsheet stream. With no case
        open (before the first open, after a close or a failed open) there is no flowsheet
        to look in: ``LookupError``. After a kill the objects come from the dead process."""
        if not self.case_open:
            raise LookupError(f"no case is open: the fake has no {word} {name!r}")
        cls: type | None = None
        if word == "stream" and name in STREAMS:
            cls = MaterialStream
        elif word == "energy_stream" and name in ENERGY_STREAMS:
            cls = EnergyStream
        elif word == "column_flowsheet" and name == COLUMN:
            cls = ColumnFlowsheet
        elif word == "recycle" and name in RECYCLES:
            cls = Recycle
        elif word == "operation" and name == "Tee from V-102 (overhead)":
            cls = Tee
        elif word == "operation" and name in BED_VOLUMES:
            cls = Pfr
        elif word == "operation" and name in HEATERS:
            cls = Heater
        if cls is not None:
            return cls(self, name, gen=self.case_gen)
        if word in ("tray_section", "column_spec"):
            raise LookupError(f"{word} {name!r}: waits for E1")
        raise LookupError(f"the fake has no {word} {name!r}")

    # -- writes (point 7) -----------------------------------------------------------------------

    def written(self, key: str) -> float:
        """A written member reads back its new value under the hold (P10:53)."""
        return self.pending.get(key, self.x[key])

    def write_x(
        self, key: str, value: float, obj: _Com, member: str, shown: Any = None
    ) -> None:
        self.record(obj, member, "write", value if shown is None else shown)
        if self.held:
            self.pending[key] = value
        else:
            self.x[key] = value
            self.solve()

    def write_variable(self, var: RealVariable, value: Any, unit: str) -> None:
        what = f"{var._name}.{var._member}"
        value = _finite(value, what)
        if unit != var._unit:
            raise UnverifiedMember(
                f"SetValue in {unit!r}: only {var._unit!r} is modelled"
            )
        target = (var._name, var._member)
        if target not in SPECIFIED and var._member != "BottomStagePressure":
            raise hysys_error(E_ACCESSDENIED)  # a calculated value (P1:23)
        if var._member == "Temperature" and value < ABSOLUTE_ZERO_C:
            raise hysys_error(E_INVALIDARG)  # below absolute zero (P1:19)
        if var._member.endswith("StagePressure"):
            check_domain("pressure", value, what)
            self.pressures_needed.discard(var._member)
        if var._member == "BottomStagePressure":
            self.p_bottom = value
            self.record(var, "BottomStagePressure.SetValue", "write", value)
            if not self.held:
                self.solve()
            return
        key = WRITES.get(target)
        if key is None:
            raise UnverifiedMember(
                f"{what}.SetValue: a specified value the fake does not model"
            )
        shown = value  # the record holds the value written, in its unit
        if key == "H2_to_tol_fresh":
            check_domain(key, value, what)
            value = value / TOLUENE_FEED_KGMOLE_H  # kgmole/h to the ratio
        effluent = self.written("H101_Tout") + 40.0 * self.state.conversion
        if key == "E102_Tout" and value > effluent:
            raise UnrecordedInput(
                f"{what} = {value!r}: a cooler outlet above its inlet; no probe records it"
            )
        self.write_x(key, value, var, f"{var._member}.SetValue", shown)

    def write_splits(self, value: Any, obj: Tee) -> None:
        try:
            splits = tuple(_finite(v, "SplitsValue") for v in value)
        except TypeError:
            raise type_mismatch() from None
        if len(splits) != 2 or abs(sum(splits) - 1.0) > 1e-9 or min(splits) < 0:
            raise UnrecordedInput(
                f"SplitsValue = {splits!r}: the fake models only two splits in [0, 1] "
                "summing to 1; no probe records HYSYS's answer otherwise"
            )
        check_domain("purge", splits[1], "the purge split")
        self.write_x("purge", splits[1], obj, "SplitsValue")

    def write_length(self, bed: str, value: Any, obj: Pfr) -> None:
        value = _finite(value, f"{bed}.TubeLengthValue")
        self.record(obj, "TubeLengthValue", "write", value)
        self.lengths[bed] = max(value, 0.0)  # -10 reads back 0.0 (P10:56)
        key = BED_VOLUMES[bed]
        volume = self.lengths[bed] * self.variables[key].base / BASE_LENGTHS_M[bed]
        if self.held:
            self.pending[key] = volume
        else:
            self.x[key] = volume
            self.solve()

    def write_goal(self, spec: str, value: Any, obj: ColumnSpecification) -> None:
        key = SPECS[spec]
        if key is None:
            raise UnverifiedMember(
                f"{spec}.GoalValue: the purity is pinned; the fake models only the "
                "recovery goal"
            )
        value = _finite(value, f"{spec}.GoalValue")
        check_domain(key, value, f"{spec}.GoalValue")
        self.write_x(key, value, obj, "GoalValue")

    def write_trays(self, trays: Any, obj: TraySection) -> None:
        check_domain("trays", trays, "NumberOfTrays")
        self.record(obj, "NumberOfTrays", "write", trays)
        if self.held:
            return  # dropped: reads back unchanged (tray_section.NumberOfTrays.put.4)
        if trays == self.trays:
            return
        if trays > self.trays:  # the cs5 record (P12) applied to cs4
            self.pressures_needed = {"TopStagePressure", "BottomStagePressure"}
        # HYSYS moves the feed in proportion, to a whole stage (P13: 20 on 42 to 12 on 25)
        self.feed_stage = round(self.feed_stage * trays / self.trays)
        self.trays = trays
        self.resized_unrun = True
        self._spend(TIMES_S["resize"])
        self.state = self._evaluate(self.state.conversion)[0]
        self.record_solve()  # the flowsheet re-solves, the products unknown (P13)

    def write_setting(self, key: str, domain: str, value: Any, obj: _Com) -> None:
        member = key.rsplit(".", 1)[-1] if "." in key else "MaximumIterations"
        if domain != "column_cap":
            value = _finite(value, member)
        check_domain(domain, value, member)
        self.settings[key] = value
        self.record(obj, member, "setting", value)

    # -- the solve (points 5, 8 and 9) ------------------------------------------------------------

    def can_solve(self, on: bool, solver: Solver) -> None:
        self.record(solver, "CanSolve", "release" if on else "hold", on)
        if not on:
            self.held, self.held_writes = True, False
            return
        self.held = False
        self.x.update(self.pending)
        self.pending = {}
        self.solve()

    def unit_x(self) -> dict[str, float]:
        out = {}
        for key, var in self.variables.items():
            span = var.upper - var.lower
            out[key] = (self.x[key] - var.lower) / span if span else 0.0
        return out

    def _nominal_conversion(self) -> float:
        volume = self.x["R101_V1"] + self.x["R101_V2"]
        base = self.variables["R101_V1"].base + self.variables["R101_V2"].base
        k = -math.log(1.0 - BASE_CONVERSION) / base
        return 1.0 - math.exp(-k * volume)

    def _band(self) -> float:
        s = max(v for k, v in self.settings.items() if k.endswith("SensitivityValue"))
        larger = [b for v, b in CONVERSION_BANDS.items() if v >= s]
        return min(larger) if larger else max(CONVERSION_BANDS.values())

    def _cap_seconds(self, release: bool) -> float:
        cap = self.settings["column_cap"]
        recorded = CAP_TIMES_S.get(cap)
        if recorded is not None:
            return recorded[0] if release else recorded[1]
        return PER_ITERATION_S * cap

    def _evaluate(self, conversion: float | None = None) -> tuple[SolveState, float]:
        """The state the current inputs give, and the release's time. With
        ``conversion`` given (a column run, a reset, a resize) no new draw is made."""
        now = self.clock.now
        state = SolveState()
        active = [r for r in self.regions if r.contains(self.unit_x())]
        kinds = {r.kind for r in active}
        if conversion is None:
            nominal = self._nominal_conversion()
            band = self._band()
            path = 0.0
            if self.last_conversion is not None and nominal != self.last_conversion:
                path = math.copysign(band / 2, self.last_conversion - nominal)
            conversion = nominal + self.random.uniform(-band / 2, band / 2) + path
        state.conversion = conversion
        seconds = TIMES_S["warm_solve"]
        # A recycle runs to its maximum (RecycleConvergence 3, nothing unknown, no
        # exception: P3:8, facts section 9) in a region, at a purge of 0 (P3:8, applied
        # to cs4's RCY-1), or when its maximum is below the iterations cs4 needs.
        maxed = {r.recycle for r in active if r.kind == "recycle_max_iterations"}
        if self.x["purge"] == 0.0:
            maxed.add("RCY-1")
        for rcy in RECYCLES:
            limit = self.settings[f"{rcy}.MaximumIterationsValue"]
            if limit < ITERATIONS_NEEDED["recycle"]:
                maxed.add(rcy)
        for rcy in sorted(maxed):
            state.recycles[rcy] = 3
            limit = self.settings[f"{rcy}.MaximumIterationsValue"]
            seconds += TIMES_S["recycle_iteration"] * limit
        capped = self.settings["column_cap"] < ITERATIONS_NEEDED["column"]
        if min(self.lengths.values()) <= 0.0 or "incomplete_kinetics" in kinds:
            # R-101's products unknown: the cs4 record of P11:57 (pfr.TubeLengthValue
            # .put.3): T-101 unconverged with its feed unknown, both recycles 0
            state.column_failure = "feed_unknown"
            state.column_converged = False
            state.recycles = dict.fromkeys(RECYCLES, 0)
            state.unknown = frozenset(DOWNSTREAM["R-101"])
            seconds = TIMES_S["zero_length_release"]
        elif "column_cap" in kinds or capped:  # P11:52, :54; a cap below the need
            state.column_failure = "cap"
            state.column_converged = False
            state.recycles["RCY-2"] = 0
            state.unknown = frozenset(DOWNSTREAM[COLUMN])
            seconds += self._cap_seconds(release=True) - TIMES_S["warm_solve"]
        if "incomplete_kinetics" in kinds:  # P10:62; CanSolve.put.5
            seconds = TIMES_S["kinetic_call"]
            state.settles_at = now + seconds + TIMES_S["kinetic_settle"]
        elif "slow_settle" in kinds:  # P1:18, a healthy point
            state.settles_at = now + seconds + TIMES_S["slow_settle"]
        if "negative_dof" in kinds:  # synthetic
            state.dof = -1
        # The column's own condition stays until cf.Run(): a reset clears the solution
        # (column_flowsheet.Reset.call); a resize leaves CfsConverged True and the
        # products unknown (CfsConverged.get.2, NumberOfTrays.put.3). RCY-2 then reads
        # as in P11:52, where T-101's products were unknown.
        if self.reset_unrun:
            state.column_converged = False
        if self.reset_unrun or self.resized_unrun:
            state.unknown = state.unknown | frozenset(DOWNSTREAM[COLUMN])
            state.recycles["RCY-2"] = 0
        synthetic = {k for k in kinds if KINDS[k]}
        if self.written("T101_P") > self.p_bottom:
            synthetic.add("pressure_inverted")  # a top above the bottom: no record
        if self.x["E102_Tout"] > self.x["H101_Tout"] + 40.0 * conversion:
            synthetic.add("cooler_above_inlet")  # no record (only P1:21's heater)
        state.synthetic = frozenset(synthetic)
        return state, seconds

    def _spend(self, seconds: float, killed: Callable[[], Exception] = call_failed):
        """Advance the clock by a call's modelled time. A deadline that kills the process
        meanwhile fails the call at once, as P15:42's pending call."""
        end = self.clock.now + max(seconds, 0.0)
        while True:
            due = self.clock.next_deadline()
            if due is None or due > end:
                self.clock.advance(end - self.clock.now)
                break
            self.clock.advance(due - self.clock.now)
            if self.pid is not None and not self.alive:
                raise killed()
        if self.pid is not None and not self.alive:
            raise killed()

    def solve(self) -> None:
        state, seconds = self._evaluate()
        self._spend(seconds)  # a deadline may fire during a long release
        self.state = state
        self.last_conversion = self._nominal_conversion()
        self.record_solve()

    def record_solve(self) -> None:
        self.calls.append(
            Call(self.clock.now, self.pid, "Solver", "solve", "solve", None, "solver")
        )

    def _refuse_under_hold(self, member: str) -> None:
        if self.held:
            raise UnverifiedMember(
                f"column_flowsheet.{member} under the hold: the registry records it "
                "with the solver running only"
            )

    def column_run(self, cf: ColumnFlowsheet) -> None:
        """``cf.Run()`` runs the column: it ends a reset, and a resize once both stage
        pressures are written again (P12, P13); then the point gives what it gives. At
        the cap it runs to the cap again (``Run.call.6``), with R-101's products unknown
        it fails in 0.007 s (P11:57)."""
        self._refuse_under_hold("Run")
        self.reset_unrun = False
        if not self.pressures_needed:
            self.resized_unrun = False
        state = self._evaluate(self.state.conversion)[0]
        seconds = {
            "cap": self._cap_seconds(release=False),
            "feed_unknown": TIMES_S["zero_length_run"],
        }.get(state.column_failure, TIMES_S["column_run"])
        self._spend(seconds)
        state.settles_at = self.state.settles_at
        self.state = state
        self.record(cf, "Run", "solve")

    def column_reset(self, cf: ColumnFlowsheet) -> None:
        self._refuse_under_hold("Reset")
        self.record(cf, "Reset", "rung")
        self.reset_unrun = True
        settles_at = self.state.settles_at
        self.state = self._evaluate(self.state.conversion)[0]
        self.state.settles_at = settles_at

    def spec_value(self, spec: str, which: str) -> float:
        """A spec's goal or current value. A column not run since a reset or a resize
        raises E_FAIL (``GoalValue.get.2``, ``CurrentValue.get.2``); at the cap both read,
        the current below the goal (P11:52, :54); with R-101's products unknown the
        recovery's current raises E_FAIL and the purity's reads its goal (P11:57). The
        current value is the solved state's: a held goal write moves only the goal."""
        if self.reset_unrun or self.resized_unrun:
            raise hysys_error(E_FAIL)
        key = SPECS[spec]
        if which == "goal":
            return PURITY_GOAL if key is None else self.written(key)
        solved = PURITY_GOAL if key is None else self.x[key]
        failure = self.state.column_failure
        if failure == "cap":
            return solved - CAP_SHORTFALL[spec]
        if failure == "feed_unknown" and key is not None:
            raise hysys_error(E_FAIL)
        return solved

    # -- the values the reads return (point 4) ----------------------------------------------------

    def _flows(self, stream: str) -> tuple[float, ...] | None:
        """Component flows in kgmole/h, or None when the stream is unknown."""
        if stream in self.state.unknown:
            return None
        # Until the solve settles (point 8), values drift, so two snapshots differ; the
        # drift's size is a fixture.
        drift = 1.0 + 1e-4 * max(self.state.settles_at - self.clock.now, 0.0)
        tol = TOLUENE_FEED_KGMOLE_H * drift
        h2 = self.x["H2_to_tol_fresh"] * tol
        extent = self.state.conversion * tol
        rec = self.x["T101_rec"] * extent
        slip = rec * (1 - PURITY_GOAL) / PURITY_GOAL
        if "balance_off" in self.state.synthetic and stream == "S16":
            h2 = h2 * 1.01
        feed = (tol, 4.84 * tol, 50.0, 0.0)  # fixture recycle content
        table = {
            "Toluene": (tol, 0.0, 0.0, 0.0),
            "Hydrogen": (0.0, h2, 0.0, 0.0),
            "Benzene": (slip, 0.0, 0.0, rec),
            "Benzene Product": (slip, 0.0, 0.0, rec),
            "S16": (tol - extent - slip, h2 - extent, extent, extent - rec),
            "Preheated Feed": feed,
            "Heated Feed": feed,
        }
        if "no_product" in self.state.synthetic:  # synthetic: the product goes to S16
            table["S16"] = tuple(a + b for a, b in zip(table["S16"], table["Benzene"]))
            table["Benzene"] = (0.0, 0.0, 0.0, 0.0)
        return table.get(stream, (tol, h2, extent, extent))

    def temperature(self, stream: str) -> float:
        """A stream's temperature in C (fixtures; the condenser at 80 C at the base:
        variables.json's note). A written outlet reads back its new value under the hold;
        the values that depend on it are the old state's (P10:53)."""
        conversion = self.state.conversion
        return {
            "Preheated Feed": HEATER_INLET_C["H-101 Feed Heater"],
            "Heated Feed": self.written("H101_Tout"),
            "Cooled Reactor Effluent": self.written("E102_Tout"),
            "R-101 Bed 1 Outlet": self.x["H101_Tout"] + 30.0 * conversion,
            "Reactor Effluent": self.x["H101_Tout"] + 40.0 * conversion,
            "Benzene Product": 80.0 + 0.2 * (self.x["T101_P"] - 236.0),
        }.get(stream, 40.0)

    def value(self, var: RealVariable) -> float:
        owner, member = var._name, var._member
        if member == "HeatFlow":
            return self.duty(owner)
        if member == "TopStagePressure":
            return self.written("T101_P")
        if member == "BottomStagePressure":
            return UNKNOWN if member in self.pressures_needed else self.p_bottom
        key = WRITES.get((owner, member))
        if key is not None:  # a specified value reads what was written (P10:53)
            value = self.written(key)
            return value * TOLUENE_FEED_KGMOLE_H if key == "H2_to_tol_fresh" else value
        flows = self._flows(owner)
        if flows is None:
            return UNKNOWN
        if member == "MolarFlow":
            return sum(flows)  # kgmole/h
        return self.temperature(owner)

    def duty(self, energy_stream: str) -> float:
        """A duty in kW, unknown when a stream it depends on is (:data:`ENERGY_STREAMS`).
        H-101's follows its outlet against its inlet, so an outlet below the inlet gives
        a negative duty (P1:21); E-102's follows its inlet against its outlet; the
        column's follow the benzene recovered; the rest are constant fixtures."""
        depends, base = ENERGY_STREAMS[energy_stream]
        if any(s in self.state.unknown for s in depends):
            return UNKNOWN
        x, ref = self.x, {k: v.base for k, v in self.variables.items()}
        if energy_stream == "Q-H-101":
            t_in = HEATER_INLET_C["H-101 Feed Heater"]
            return base * (x["H101_Tout"] - t_in) / (ref["H101_Tout"] - t_in)
        if energy_stream == "Q-E-102":
            t_in = self.temperature("Reactor Effluent")
            t_in_ref = ref["H101_Tout"] + 40.0 * BASE_CONVERSION
            return base * (t_in - x["E102_Tout"]) / (t_in_ref - ref["E102_Tout"])
        if energy_stream in ("Q-Condenser", "Q-Reboiler"):
            recovered = x["T101_rec"] * self.state.conversion
            return base * recovered / (ref["T101_rec"] * BASE_CONVERSION)
        return base

    def vector(self, stream: str, per_second: bool) -> tuple[float, ...]:
        flows = self._flows(stream)
        if flows is None:
            return (UNKNOWN,) * len(COMPONENTS)
        return tuple(f / 3600.0 for f in flows) if per_second else flows

    def fractions(self, stream: str) -> tuple[float, ...]:
        flows = self._flows(stream)
        if flows is None:
            return (UNKNOWN,) * len(COMPONENTS)
        total = sum(flows)
        return tuple(f / total if total else 0.0 for f in flows)

    # -- what the tests see (point 11) ------------------------------------------------------------

    def solves(self) -> list[Call]:
        return [c for c in self.calls if c.kind == "solve"]

    def writes(self) -> list[Call]:
        return [c for c in self.calls if c.kind == "write"]


def place_regions(
    backend_seed: int, kinds: tuple[str, ...], size: float = 0.2
) -> tuple[Region, ...]:
    """Regions placed by a seeded generator: one box of side ``size`` per kind, in the
    reactor volumes' unit square (the locations are fixtures)."""
    draw = random.Random(backend_seed)
    out = []
    for kind in kinds:
        lo1, lo2 = draw.uniform(0, 1 - size), draw.uniform(0, 1 - size)
        box = {"R101_V1": (lo1, lo1 + size), "R101_V2": (lo2, lo2 + size)}
        out.append(Region(kind, box))
    return tuple(out)
