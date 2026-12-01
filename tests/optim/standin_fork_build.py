"""A strict stand-in of the fork's unsolved cs4 build, and the guard against the real HYSYS.

This is for the tests of D0's executor (``sketch2sim/optim/completion_exec.py``) and of
its entry point (``sketch2sim/optim/completion_run.py``): stage 1 (the brief approved by
Haochen on 2026-11-27, points 2 to 4) and stage 2 (``orch_decisions_b_stage2.md``,
2026-11-28, decided in auto mode for his confirmation).

**The guard.** :data:`no_real_hysys` is an autouse fixture: a test module that imports
it by name gets it in each of its tests, and no ``conftest.py`` changes. For the
length of each test it replaces four names by :func:`refuse_real_hysys`, and it puts
the real ones back afterwards:

- ``sketch2sim.optim.hysys.session._dispatch_ex``;
- ``sketch2sim.optim.hysys.session.WindowsProcessTable``;
- ``sketch2sim.optim.hysys.processes.WindowsProcessTable``;
- ``sketch2sim.optim.hysys.WindowsProcessTable``.

Importing this module changes nothing in ``sketch2sim.optim.hysys``. That matters
because it is collected beside ``tests/optim/test_hysys_session.py``, which calls the
real ``WindowsProcessTable``. Probe 14's stand-in patched at import, which suits a
process of its own; this one does not.

**The stand-in.** :class:`StandinHysys` holds an inventory: by default
``fixtures/cs4/standin_fork_case.json``, the fork's unsolved build as HYSYS shows it
when it is opened, and :data:`COLUMNS`, T-101's column flowsheet.

- It offers exactly the COM members that D0 and ``HysysSession`` use. Each use is
  logged in :attr:`StandinHysys.accesses`, in the registry's form
  ``object.member.access`` (with the registry's suffix where a condition tells
  entries apart, such as ``heater.ProductStream.put.2`` under the hold), and each
  write in :attr:`StandinHysys.calls`.
- Any other member raises AttributeError, and so does a put on a member that is not
  writable. A put takes only a stream object of this flowsheet; a name or a stream of
  the column flowsheet raises :class:`StandinComError`.
- What a get returns on an empty port is not measured (point 3 of stage 1's brief).
  The stand-in returns None by default, and raises :class:`StandinComError` with
  ``empty_port="raise"``.
- It has no physics: it proves order, connections and refusals, not HYSYS
  (``orch_brief_B_d0_executor_stage1.md``). A write is applied at once; ``NumberOfTrays``
  written under the hold is dropped (registry ``tray_section.NumberOfTrays.put.4``); a
  save under the hold writes no file after a structural write (``SaveAs.call.4``) and
  writes it on an unmodified case (``.call.3``).
- A material stream joins at most one inlet and one outlet, and an energy stream one
  unit: a second attachment raises. What HYSYS does then is not recorded; both measured
  tear insertions detach the tear first (P7, P11), so the strict choice is to refuse.
- A Close ends the case's handles, a removed operation's or stream's handle raises, and
  an Open restores what was saved at that path, or the inventory the stand-in was built
  with (registry ``simulation_case.Close.call``: a Close then an Open resets the case).
- On the unsolved cs4 build after the switch to SRK, run 2 read Column Feed at stage
  5 of 10 on T-101's Main Tower and at 12 immediately after the resize to 25. For
  other resizes the stand-in scales the feed stage in proportion and rounds a half up.
  This also gives the readings from P11 and P13. Other half-stage ties are unmeasured.
- The stand-in keeps the stage pressures during a resize. An increase erased the
  bottom pressure on cs5's absorber (P12). The stage pressures read the unknown
  sentinel unless the test sets them.
- ``fail_at`` makes a member raise, or stall until a deadline's timer fires and then
  raise as a killed server does (:meth:`StandinHysys.used`); with ``dead_after_kill``
  every later use raises too, as a server that is gone.
- A new specification starts active (what HYSYS gives right after
  ``Specifications.Add`` is not recorded), and so does each template specification.
- A cooler's energy stream is listed among its products, every other unit's among its
  feeds (probe 1: a heater's energy among its feeds, a cooler's among its products).
- A save writes its bytes with LF line ends, so its size and sha256 are the same on
  every machine.
- A save into the working tree is refused (rule 4: tests write only under ``tmp_path``).
"""

from __future__ import annotations

import copy
import json
from collections.abc import Callable, Iterable, Iterator, Mapping
from pathlib import Path
from typing import Any

import pytest

from sketch2sim.optim.hysys import Entry, HysysSession
from sketch2sim.optim.run_folder import FORK_OUTPUT_DIR

FIXTURES = Path(__file__).parent / "fixtures" / "cs4"
CASE_FILE = FIXTURES / "standin_fork_case.json"
PID = 4242
STARTED = 134_389_377_204_924_182  # a start time as a Windows FILETIME (any value)
CASE_PATH = f"{FORK_OUTPUT_DIR}/Toluene Hydrodealkylation.hsc"  # never read by HYSYS
"""The run folder's copy of the build (``run_folder.FORK_OUTPUT_DIR``)."""

GUARDED = (
    ("sketch2sim.optim.hysys.session", "_dispatch_ex"),
    ("sketch2sim.optim.hysys.session", "WindowsProcessTable"),
    ("sketch2sim.optim.hysys.processes", "WindowsProcessTable"),
    ("sketch2sim.optim.hysys", "WindowsProcessTable"),
)
"""The names the guard replaces: the real ``DispatchEx`` and the real process table."""


# -- the guard ------------------------------------------------------------------------


class RealHysysRefused(RuntimeError):
    """A test reached for the real HYSYS or the real Windows process table."""


def refuse_real_hysys(*args: Any, **kwargs: Any) -> Any:
    raise RealHysysRefused(
        "a test reached for the real HYSYS or the Windows process table: give the"
        " session the stand-in's table and dispatch (standin_session)"
    )


def guard_real_hysys() -> Iterator[None]:
    """The guard's body: patch, yield, put the real names back. It is a generator, so
    that a test can drive it as pytest drives the fixture."""
    patch = pytest.MonkeyPatch()
    try:
        for module, name in GUARDED:
            patch.setattr(f"{module}.{name}", refuse_real_hysys)
        yield
    finally:
        patch.undo()


no_real_hysys = pytest.fixture(autouse=True, name="no_real_hysys")(guard_real_hysys)
"""The guard as an autouse fixture: import it by name into a test module."""


# -- the process table, the timers and the clock --------------------------------------


class StandinTable:
    """The process table as the session sees it: the stand-in's one AspenHysys.exe
    runs from the dispatch until ``Quit`` or a kill."""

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
    """``threading.Timer``'s place: a timer fires only when a test fires it."""

    def __init__(self) -> None:
        self.made: list[_Timer] = []

    def __call__(self, seconds: float, action: Callable[[], Any]) -> _Timer:
        timer = _Timer(seconds, action)
        self.made.append(timer)
        return timer

    def fire_running(self) -> _Timer:
        """Fire the newest timer that runs (started, not cancelled, not fired)."""
        for timer in reversed(self.made):
            if timer.started and not timer.cancelled and not timer.fired:
                timer.fire()
                return timer
        raise AssertionError("no timer runs")


class FakeClock:
    def __init__(self) -> None:
        self.now = 0.0

    def __call__(self) -> float:
        return self.now

    def sleep(self, seconds: float) -> None:
        self.now += seconds


# -- the COM object model -------------------------------------------------------------


class StandinComError(Exception):
    """What a COM call that HYSYS refuses raises in the stand-in."""


class _Strict:
    """A stand-in COM object. A member it does not have raises AttributeError, and so
    does a put on any member but those in ``_writable``."""

    _writable: frozenset[str] = frozenset()

    def __setattr__(self, name: str, value: Any) -> None:
        if name.startswith("_"):
            object.__setattr__(self, name, value)
        elif name in self._writable:
            self._put(name, value)
        else:
            raise AttributeError(
                f"{type(self).__name__}: the stand-in has no writable member {name!r}"
            )

    def _put(self, name: str, value: Any) -> None:
        raise AttributeError(name)


class _Names(_Strict):
    """A collection that offers only ``Names``."""

    def __init__(self, world: StandinHysys, member: str, names: Iterable[str]) -> None:
        self._world, self._member, self._names = world, member, tuple(names)

    @property
    def Names(self) -> tuple[str, ...]:
        self._world.used(f"{self._member}.Names.get")
        return self._names


class _Stream(_Strict):
    """A material stream of the main flowsheet."""

    def __init__(self, world: StandinHysys, name: str) -> None:
        self._world, self._name = world, name

    @property
    def name(self) -> str:
        self._world.used("material_stream.name.get")
        return self._name


class _EnergyStream(_Strict):
    """An energy stream of the main flowsheet, with its utility tag."""

    def __init__(self, world: StandinHysys, name: str) -> None:
        self._world, self._name = world, name

    @property
    def name(self) -> str:
        self._world.used("energy_stream.name.get")
        return self._name

    def SetUtilityTagName(self, tag: str) -> None:
        world = self._world
        world.used("energy_stream.SetUtilityTagName.call")
        world.calls.append(("SetUtilityTagName", self._name, tag))
        world.require_stream(self._name, energy=True)
        if tag in world.unknown_utilities:
            raise StandinComError(f"no utility {tag!r} (the test's choice)")
        world.utility_tags[self._name] = world.utility_read_back.get(tag, tag)

    def GetUtilityTagName(self) -> str:
        world = self._world
        world.used("energy_stream.GetUtilityTagName.call")
        return world.utility_tags.get(self._name, "")


PORT_OBJECT = {
    "tankop": "vessel",
    "flashtank": "vessel",
    "conversionreactorop": "conversion_reactor",
    "distillation": "column",
    "dynamicfiredheaterop": "fired_heater",
    "heaterop": "heater",
    "coolerop": "cooler",
    "pumpop": "pump",
    "compressor": "compressor",
    "recycle": "recycle",
    "pfreactorop": "pfr",
    "mixerop": "mixer",
}
"""The registry's object for a TypeName's port members."""

PORT_GETS = {
    "tankop": ("VapourProduct", "LiquidProduct"),
    "flashtank": ("VapourProduct", "LiquidProduct"),
    "conversionreactorop": ("VapourProduct", "LiquidProduct"),
    "distillation": (
        "TopVapourProduct",
        "TopLiquidProduct",
        "TopWaterProduct",
        "BtmLiquidProduct",
    ),
}
"""The port gets the stand-in offers: the single ports of the sides that have more than
one port, on cs4's types (point 3 of stage 1's brief)."""

NAMED_PORTS = {"dynamicfiredheaterop": ("RadInlet", "RadOutlet")}
"""The collections read through ``Names`` (fork facts section 4)."""

PUTS = {
    **dict.fromkeys(
        ("heaterop", "coolerop", "pumpop", "compressor"),
        {"FeedStream": "in", "ProductStream": "out"},
    ),
    "recycle": {"FeedStream": "in", "ProductStream": "out"},
    "pfreactorop": {"Product": "out"},
    "mixerop": {"Product": "out"},
    "tankop": {"VapourProduct": "out", "LiquidProduct": "out"},
    "flashtank": {"VapourProduct": "out", "LiquidProduct": "out"},
}
"""The single ports a put writes, by TypeName, with their side."""

FEEDS = frozenset({"pfreactorop", "mixerop", "tankop", "flashtank"})
"""The types whose ``Feeds`` collection takes ``Add`` and ``Remove``."""

ENERGY_TYPES = frozenset({"heaterop", "coolerop", "pumpop", "compressor"})
"""The types whose ``EnergyStream`` takes a put (registry ``unit_operation.EnergyStream.put``,
probe 11)."""

ADDABLE = frozenset({"heaterop", "pfreactorop", "mixerop", "recycle"})
"""The types ``Operations.Add`` serves: those D0 creates."""

PUT_CONDITIONS = {
    ("heater", "ProductStream"): (".put.2", ".put.3"),
    ("recycle", "ProductStream"): (".put.2", ".put"),
}
"""The registry's entries told apart by the solver's state: (held, free)."""

TEMPLATE_SPECS = {
    "Reflux Ratio": "clmrefluxspec",
    "Ovhd Vap Rate": "clmdrawspec",
    "Distillate Rate": "clmdrawspec",
    "Btms Prod Rate": "clmdrawspec",
    "Reflux Rate": "clmliquidflowspec",
}
"""The distillation template's specifications (registry
``column_flowsheet.Specifications.get``)."""

COLUMNS = {
    "T-101 Benzene Column": {
        "tray_section": "Main Tower",
        "trays": 10,
        "feed_stage": 5,
        "internal_streams": [
            "Column Feed",
            "Drum Gas",
            "Benzene Product",
            "Column Bottoms",
        ],
        "specs": TEMPLATE_SPECS,
        "pressures_kPa": [None, None],
    }
}
"""T-101's column flowsheet on the fork's build: 10 trays with the feed on 5__Main Tower
(probe 11, record A.column); the column-internal copies of its feed and products; the
template's specifications. The stage pressures the fork wrote are not recorded: by
default they read the unknown sentinel."""

SENTINEL = -32767.0
SPEC_ADD_TYPES = ("clmcompfracspec", "clmcomprecoveryspec")
"""The type strings the stand-in's ``Specifications.Add`` takes: D0's two (the brief's
Appendix A, the stand-in item (4)); class-style names raise, as registry
``column_flowsheet.Specifications.Add.call.2`` records, and so does D1's
``clmtempspec``."""

REPOSITORY = Path(__file__).resolve().parents[2]
"""The fork's working tree: a save into it is refused (rule 4)."""


def _held_list(value: Any) -> list[str]:
    if value is None:
        return []
    return [value] if isinstance(value, str) else list(value)


class _Feeds(_Strict):
    """An operation's ``Feeds`` collection: ``Add`` and ``Remove`` of stream objects."""

    def __init__(self, op: _Operation) -> None:
        self._op = op

    def _log(self, access: str) -> str:
        world, record = self._op._world, self._op._record
        world.used(f"{PORT_OBJECT[record['type']]}.Feeds.{access}")
        self._op._require_live()
        return record["name"]

    def Add(self, stream: Any) -> None:
        name = self._log("Add.call")
        world = self._op._world
        stream_name = world.stream_of(stream)
        world.calls.append(("Feeds.Add", name, stream_name))
        feeds = self._op._record["ports"].setdefault("Feeds", [])
        world.require_unattached(stream_name, "in", self._op._record)
        feeds.append(stream_name)
        self._op._attach("in", stream_name)

    def Remove(self, stream: Any) -> None:
        name = self._log("Remove.call")
        world = self._op._world
        stream_name = world.stream_of(stream)
        world.calls.append(("Feeds.Remove", name, stream_name))
        feeds = self._op._record["ports"].get("Feeds") or []
        if stream_name not in feeds:
            raise StandinComError(f"{stream_name!r} does not feed {name!r}")
        feeds.remove(stream_name)
        self._op._detach(stream_name)


class _Operation(_Strict):
    def __init__(self, world: StandinHysys, record: dict[str, Any]) -> None:
        self._world, self._record = world, record

    def _require_live(self) -> None:
        world = self._world
        if world.closed or world.operations.get(self._record["name"]) is not self:
            raise StandinComError(
                f"the operation {self._record['name']!r} is gone (removed, or its case"
                " closed)"
            )

    # -- reads ---------------------------------------------------------------
    @property
    def name(self) -> str:
        self._world.used("unit_operation.name.get")
        self._require_live()
        return self._record["name"]

    @property
    def TypeName(self) -> str:
        self._world.used("unit_operation.TypeName.get")
        self._require_live()
        return self._record["type"]

    @property
    def AttachedFeeds(self) -> _Names:
        self._require_live()
        feeds = self._record["attached_feeds"]
        return _Names(self._world, "unit_operation.AttachedFeeds", feeds)

    @property
    def AttachedProducts(self) -> _Names:
        self._require_live()
        products = self._record["attached_products"]
        return _Names(self._world, "unit_operation.AttachedProducts", products)

    def __getattr__(self, member: str) -> Any:
        if member.startswith("_"):
            raise AttributeError(member)
        self._require_live()
        record, world = self._record, self._world
        type_ = record["type"]
        if member in PORT_GETS.get(type_, ()):
            world.used(f"{PORT_OBJECT[type_]}.{member}.get")
            if (record["name"], member) in world.raise_on:
                raise StandinComError(f"{member}: the get raised (the test's choice)")
            stream = record["ports"].get(member)
            if stream is None:
                if world.empty_port == "raise":
                    raise StandinComError(f"{member} holds no stream")
                return None
            return _Stream(world, stream)
        if member in NAMED_PORTS.get(type_, ()):
            streams = record["ports"].get(member) or ()
            return _Names(world, f"{PORT_OBJECT[type_]}.{member}", streams)
        if member == "Feeds" and type_ in FEEDS:
            return _Feeds(self)
        if member == "IsIgnored" and type_ == "recycle":
            world.used("recycle.IsIgnored.get")
            return bool(record.get("ignored", False))
        if member == "RecycleConvergence" and type_ == "recycle":
            ignored = bool(record.get("ignored", False))
            world.used("recycle.RecycleConvergence.get" + (".2" if ignored else ""))
            return 2 if ignored else 0
        if member == "ColumnFlowsheet" and type_ == "distillation":
            world.used("column.ColumnFlowsheet.get")
            return _ColumnFlowsheet(world, record)
        raise AttributeError(
            f"the stand-in's {type_} {record['name']!r} has no member {member!r}"
        )

    # -- writes --------------------------------------------------------------
    def __setattr__(self, name: str, value: Any) -> None:
        if name.startswith("_"):
            object.__setattr__(self, name, value)
            return
        self._require_live()
        record, world = self._record, self._world
        type_ = record["type"]
        side = PUTS.get(type_, {}).get(name)
        if side is not None:
            self._put_port(name, side, value)
        elif name == "EnergyStream" and type_ in ENERGY_TYPES:
            self._put_energy(value)
        elif name == "IsIgnored" and type_ == "recycle":
            world.used("recycle.IsIgnored.put")
            world.calls.append(("IsIgnored", record["name"], value))
            record["ignored"] = bool(value)
        else:
            raise AttributeError(
                f"the stand-in's {type_} {record['name']!r} has no writable member"
                f" {name!r}"
            )

    def _put_port(self, port: str, side: str, value: Any) -> None:
        record, world = self._record, self._world
        object_ = PORT_OBJECT[record["type"]]
        held, free = PUT_CONDITIONS.get((object_, port), (".put", ".put"))
        world.used(f"{object_}.{port}" + (free if world.can_solve else held))
        stream = world.stream_of(value)
        world.calls.append(("put", record["name"], port, stream))
        old = record["ports"].get(port)
        if old is not None:
            record["ports"][port] = None
            self._detach(old)
        world.require_unattached(stream, side, record)
        record["ports"][port] = stream
        self._attach(side, stream)

    def _put_energy(self, value: Any) -> None:
        record, world = self._record, self._world
        world.used("unit_operation.EnergyStream.put")
        if not isinstance(value, _EnergyStream) or value._world is not world:
            raise StandinComError("EnergyStream takes an energy stream of this case")
        world.require_stream(value._name, energy=True)
        world.calls.append(("put", record["name"], "EnergyStream", value._name))
        old = record.get("energy")
        if old is not None:
            self._detach(old)
        world.require_unattached(value._name, "energy", record)
        record["energy"] = value._name
        self._attach("out" if record["type"] == "coolerop" else "in", value._name)

    def _attach(self, side: str, stream: str) -> None:
        key = "attached_feeds" if side == "in" else "attached_products"
        if stream not in self._record[key]:
            self._record[key].append(stream)

    def _detach(self, stream: str) -> None:
        record = self._record
        held = [p for p, v in record["ports"].items() if stream in _held_list(v)]
        if held:  # still on another port of this operation
            return
        for key in ("attached_feeds", "attached_products"):
            if stream in record[key]:
                record[key].remove(stream)
        if record.get("energy") == stream:
            record["energy"] = None


class _Operations(_Strict):
    def __init__(self, world: StandinHysys) -> None:
        self._world = world

    @property
    def Names(self) -> tuple[str, ...]:
        self._world.used("flowsheet.Operations.Names.get")
        return tuple(self._world.operations)

    def Item(self, name: str) -> _Operation:
        self._world.used("flowsheet.Operations.Item.get")
        if name not in self._world.operations:
            raise StandinComError(f"no operation {name!r}")
        return self._world.operations[name]

    def Add(self, name: str, type_: str) -> _Operation:
        world = self._world
        world.used("flowsheet.Operations.Add.call")
        world.calls.append(("Operations.Add", name, type_))
        if type_ not in ADDABLE:
            raise StandinComError(f"the stand-in does not add a {type_!r}")
        if name.casefold() in {n.casefold() for n in world.operations}:
            raise StandinComError(f"the operation name {name!r} is taken")
        ports: dict[str, Any] = {p: None for p in PUTS[type_]}
        if type_ in FEEDS:
            ports["Feeds"] = []
        record = {
            "name": name,
            "type": type_,
            "attached_feeds": [],
            "attached_products": [],
            "ports": ports,
        }
        world.case_data["operations"].append(record)
        world.operations[name] = _Operation(world, record)
        return world.operations[name]

    def Remove(self, name: str) -> None:
        world = self._world
        world.used("flowsheet.Operations.Remove.call")
        world.calls.append(("Operations.Remove", name))
        if name not in world.operations:
            raise StandinComError(f"no operation {name!r}")
        record = world.operations.pop(name)._record
        world.case_data["operations"].remove(record)


class _MaterialStreams(_Strict):
    def __init__(self, world: StandinHysys) -> None:
        self._world = world

    @property
    def Names(self) -> tuple[str, ...]:
        self._world.used("flowsheet.MaterialStreams.Names.get")
        return tuple(self._world.case_data["material_streams"])

    def Item(self, name: str) -> _Stream:
        self._world.used("collection.Item.get")
        self._world.require_stream(name, energy=False)
        return _Stream(self._world, name)

    def Add(self, name: str) -> _Stream:
        world = self._world
        world.used("collection.Add.call")
        world.calls.append(("MaterialStreams.Add", name))
        world.require_free_name(name)
        world.case_data["material_streams"].append(name)
        return _Stream(world, name)

    def Remove(self, name: str) -> None:
        world = self._world
        world.used("flowsheet.MaterialStreams.Remove.call")
        world.calls.append(("MaterialStreams.Remove", name))
        world.require_stream(name, energy=False)
        world.drop_stream(name, energy=False)


class _EnergyStreams(_Strict):
    def __init__(self, world: StandinHysys) -> None:
        self._world = world

    @property
    def Names(self) -> tuple[str, ...]:
        self._world.used("flowsheet.EnergyStreams.Names.get")
        return tuple(self._world.case_data["energy_streams"])

    def Item(self, name: str) -> _EnergyStream:
        self._world.used("flowsheet.EnergyStreams.Item.get")
        self._world.require_stream(name, energy=True)
        return _EnergyStream(self._world, name)

    def Add(self, name: str) -> _EnergyStream:
        world = self._world
        world.used("flowsheet.EnergyStreams.Add.call")
        world.calls.append(("EnergyStreams.Add", name))
        world.require_free_name(name)
        world.case_data["energy_streams"].append(name)
        return _EnergyStream(world, name)

    def Remove(self, name: str) -> None:
        world = self._world
        world.used("flowsheet.EnergyStreams.Remove.call")
        world.calls.append(("EnergyStreams.Remove", name))
        world.require_stream(name, energy=True)
        world.drop_stream(name, energy=True)


class _Flowsheet(_Strict):
    def __init__(self, world: StandinHysys) -> None:
        self._world = world

    @property
    def Operations(self) -> _Operations:
        return _Operations(self._world)

    @property
    def MaterialStreams(self) -> _MaterialStreams:
        return _MaterialStreams(self._world)

    @property
    def EnergyStreams(self) -> _EnergyStreams:
        return _EnergyStreams(self._world)


# -- the column flowsheet -------------------------------------------------------------


class _InternalStream(_Strict):
    """A stream of a column's flowsheet (the column-internal copy of a product)."""

    def __init__(self, world: StandinHysys, column: str, name: str) -> None:
        self._world, self._column, self._name = world, column, name

    @property
    def name(self) -> str:
        self._world.used("material_stream.name.get")
        return self._name


class _FeedStream(_InternalStream):
    """A column's feed as ``cf.FeedStreams.Item`` returns it: the argument
    ``DeleteFeedStream`` takes (registry ``tray_section.DeleteFeedStream.call``)."""


class _RealVariable(_Strict):
    def __init__(self, world: StandinHysys, value: float | None) -> None:
        self._world, self._value = world, value

    def GetValue(self, unit: str) -> float:
        self._world.used("real_variable.GetValue.call")
        if unit != "kPa":
            raise StandinComError(
                f"the stand-in reads stage pressures in kPa, not {unit!r}"
            )
        return SENTINEL if self._value is None else float(self._value)


class _TraySection(_Strict):
    _writable = frozenset({"NumberOfTrays"})

    def __init__(self, world: StandinHysys, column: dict[str, Any]) -> None:
        self._world, self._column = world, column

    @property
    def NumberOfTrays(self) -> int:
        self._world.used("tray_section.NumberOfTrays.get")
        return self._column["trays"]

    def _put(self, name: str, value: Any) -> None:
        world, column = self._world, self._column
        held = not world.can_solve
        world.used("tray_section.NumberOfTrays" + (".put.4" if held else ".put.2"))
        world.calls.append(("NumberOfTrays", value, "held" if held else "free"))
        if held:  # the held write returns and is dropped (registry .put.4)
            return
        old, new = column["trays"], int(value)
        stage = column["feed_stage"]
        if (
            (old, stage, new) == (10, 5, 25)
            and column["name"] == "T-101 Benzene Column"
            and column["tray_section"] == "Main Tower"
            and column["feed"] == "Column Feed"
            and world.package == "SRK"
        ):
            column["feed_stage"] = 12  # R2, d0.column, before DeleteFeedStream
        elif stage is not None:
            column["feed_stage"] = max(1, int(stage * new / old + 0.5))
        column["trays"] = new

    @property
    def FeedStages(self) -> _Names:
        self._world.used("tray_section.FeedStages.get")
        column = self._column
        stages = (
            []
            if column["feed_stage"] is None
            else [f"{column['feed_stage']}__{column['tray_section']}"]
        )
        return _Names(self._world, "tray_section.FeedStages", stages)

    def DeleteFeedStream(self, feed: Any) -> None:
        world, column = self._world, self._column
        world.used("tray_section.DeleteFeedStream.call")
        if not isinstance(feed, _FeedStream) or feed._name != column.get("feed"):
            raise StandinComError(
                "DeleteFeedStream takes the column's feed as cf.FeedStreams.Item gives it"
            )
        world.calls.append(("DeleteFeedStream", feed._name))
        # the feed and its exported main-flowsheet stream go (registry, P8, P11, P13)
        exported = column.get("exported") or feed._name
        world.drop_stream(exported, energy=False)
        if feed._name in column["internal_streams"]:
            column["internal_streams"].remove(feed._name)
        column["feed"], column["feed_stage"], column["exported"] = None, None, None

    def AddFeedStream(self, name: str, stage: int, flag: bool) -> None:
        world, column = self._world, self._column
        world.used("tray_section.AddFeedStream.call")
        world.calls.append(("AddFeedStream", name, stage, flag))
        if column.get("feed") is not None:
            raise StandinComError("the stand-in's column takes one feed")
        if not 1 <= stage <= column["trays"]:
            raise StandinComError(f"no stage {stage} on {column['trays']} trays")
        # a main-flowsheet stream of that name already there: HYSYS exports name_2
        # (docs/HYSYS_COM_FACTS.md section 3.3, "Name collision")
        taken = {n.casefold() for n in world.case_data["material_streams"]}
        exported = f"{name}_2" if name.casefold() in taken else name
        world.require_free_name(exported)
        world.case_data["material_streams"].append(exported)
        column["internal_streams"].append(name)
        column["feed"], column["feed_stage"], column["exported"] = name, stage, exported
        op = world.operations[column["name"]]
        op._record["ports"]["Feeds"] = [exported]
        op._attach("in", exported)

    @property
    def TopStagePressure(self) -> _RealVariable:
        self._world.used("tray_section.TopStagePressure.get")
        return _RealVariable(self._world, self._column["pressures_kPa"][0])

    @property
    def BottomStagePressure(self) -> _RealVariable:
        self._world.used("tray_section.BottomStagePressure.get")
        return _RealVariable(self._world, self._column["pressures_kPa"][1])


class _Included(_Strict):
    def __init__(self, world: StandinHysys, spec: dict[str, Any]) -> None:
        self._world, self._spec = world, spec

    def Add(self, component: str) -> None:
        world = self._world
        world.used("column_specification.IncludedComponents.Add.call")
        world.calls.append(("IncludedComponents.Add", self._spec["name"], component))
        if component not in world.components:
            raise StandinComError(f"no component {component!r} in the package")
        self._spec["components"].append(component)

    @property
    def Names(self) -> tuple[str, ...]:
        self._world.used("column_specification.IncludedComponents.Names.get")
        return tuple(self._spec["components"])


class _Spec(_Strict):
    _writable = frozenset({"SpecifiedDraw", "IsActive"})

    def __init__(self, world: StandinHysys, column: str, spec: dict[str, Any]) -> None:
        self._world, self._column, self._spec = world, column, spec

    @property
    def TypeName(self) -> str:
        self._world.used("column_specification.TypeName.get")
        return self._spec["type"]

    @property
    def IncludedComponents(self) -> _Included:
        return _Included(self._world, self._spec)

    @property
    def SpecifiedDraw(self) -> _InternalStream | None:
        self._world.used("column_specification.SpecifiedDraw.get")
        draw = self._spec.get("draw")
        return (
            None if draw is None else _InternalStream(self._world, self._column, draw)
        )

    @property
    def IsActive(self) -> bool:
        self._world.used("column_specification.IsActive.get")
        return self._spec["active"]

    def _put(self, name: str, value: Any) -> None:
        world, spec = self._world, self._spec
        if name == "IsActive":
            world.used("column_specification.IsActive.put")
            world.calls.append(("IsActive", spec["name"], value))
            spec["active"] = bool(value)
            return
        record = world.operations[self._column]._record
        products = record["attached_products"]
        if (
            type(value) is not _InternalStream
            or value._column != self._column
            or value._name not in products
        ):
            world.used("column_specification.SpecifiedDraw.put.3")
            raise StandinComError(
                "SpecifiedDraw takes the column-internal copy of one of the column's"
                " products (registry .put.3: a main-flowsheet stream or another"
                " internal stream raises)"
            )
        vapour = record["ports"].get("TopVapourProduct")
        # the registry keeps the vapour draw (Drum Gas, P9) as .put, a product as .put.2
        world.used(
            "column_specification.SpecifiedDraw"
            + (".put" if value._name == vapour else ".put.2")
        )
        world.calls.append(("SpecifiedDraw", spec["name"], value._name))
        spec["draw"] = value._name


class _Specifications(_Strict):
    def __init__(self, world: StandinHysys, column: dict[str, Any]) -> None:
        self._world, self._column = world, column

    @property
    def Names(self) -> tuple[str, ...]:
        self._world.used("column_flowsheet.Specifications.Names.get")
        return tuple(self._column["specs"])

    def Item(self, name: str) -> _Spec:
        self._world.used("column_flowsheet.Specifications.Item.get")
        if name not in self._column["specs"]:
            raise StandinComError(f"no specification {name!r}")
        return _Spec(self._world, self._column["name"], self._column["specs"][name])

    def Add(self, name: str, type_: str) -> _Spec:
        world, specs = self._world, self._column["specs"]
        world.used("column_flowsheet.Specifications.Add.call")
        world.calls.append(("Specifications.Add", name, type_))
        if type_ not in SPEC_ADD_TYPES:
            raise StandinComError(
                f"no specification type {type_!r} (registry .Add.call.2)"
            )
        if name.casefold() in {n.casefold() for n in specs}:
            raise StandinComError(f"the specification name {name!r} is taken")
        specs[name] = {
            "name": name,
            "type": type_,
            "components": [],
            "draw": None,
            "active": True,
        }
        return _Spec(world, self._column["name"], specs[name])


class _ColumnStreams(_Strict):
    def __init__(self, world: StandinHysys, column: dict[str, Any]) -> None:
        self._world, self._column = world, column

    def Item(self, name: str) -> _InternalStream:
        self._world.used("column_flowsheet.MaterialStreams.Item.get")
        if name not in self._column["internal_streams"]:
            raise StandinComError(f"no stream {name!r} in the column flowsheet")
        return _InternalStream(self._world, self._column["name"], name)


class _ColumnFeeds(_Strict):
    def __init__(self, world: StandinHysys, column: dict[str, Any]) -> None:
        self._world, self._column = world, column

    def Item(self, name: str) -> _FeedStream:
        if name != self._column.get("feed"):
            self._world.used("column_flowsheet.FeedStreams.Item.get.2")
            raise StandinComError(f"no feed {name!r} (registry .get.2 after a delete)")
        self._world.used("column_flowsheet.FeedStreams.Item.get")
        return _FeedStream(self._world, self._column["name"], name)


class _ColumnOperations(_Strict):
    def __init__(self, world: StandinHysys, column: dict[str, Any]) -> None:
        self._world, self._column = world, column

    def Item(self, name: str) -> _TraySection:
        self._world.used("column_flowsheet.Operations.Item.get")
        if name != self._column["tray_section"]:
            raise StandinComError(f"no column operation {name!r}")
        return _TraySection(self._world, self._column)


class _ColumnFlowsheet(_Strict):
    def __init__(self, world: StandinHysys, record: dict[str, Any]) -> None:
        self._world = world
        self._column = world.columns[record["name"]]

    @property
    def Specifications(self) -> _Specifications:
        self._world.used("column_flowsheet.Specifications.get")
        return _Specifications(self._world, self._column)

    @property
    def ActiveSpecifications(self) -> _Names:
        """The active specifications' names (registry
        ``column_flowsheet.ActiveSpecifications.Names.get``, P2)."""
        active = [n for n, s in self._column["specs"].items() if s["active"]]
        member = "column_flowsheet.ActiveSpecifications"
        return _Names(self._world, member, active)

    @property
    def MaterialStreams(self) -> _ColumnStreams:
        return _ColumnStreams(self._world, self._column)

    @property
    def FeedStreams(self) -> _ColumnFeeds:
        return _ColumnFeeds(self._world, self._column)

    @property
    def Operations(self) -> _ColumnOperations:
        return _ColumnOperations(self._world, self._column)


# -- the basis -------------------------------------------------------------------------


class _Components(_Strict):
    def __init__(self, world: StandinHysys) -> None:
        self._world = world

    @property
    def Names(self) -> tuple[str, ...]:
        self._world.used("fluid_package.Components.Names.get")
        return tuple(self._world.components)

    def Add(self, name: str) -> None:
        world = self._world
        world.used("fluid_package.Components.Add.call")
        world.calls.append(("Add", name))
        world.require_basis_change("Components.Add")
        if name in world.unaddable:
            raise StandinComError(f"no component {name!r} (the test's choice)")
        stored = world.stored_names.get(name, name)
        if stored in world.components:
            raise StandinComError(f"{stored!r} is in the package already")
        world.components.append(stored)

    def Remove(self, name: str) -> None:
        world = self._world
        world.used("fluid_package.Components.Remove.call")
        world.calls.append(("Remove", name))
        world.require_basis_change("Components.Remove")
        if name in world.unremovable or name not in world.components:
            raise StandinComError(f"{name!r} cannot be removed")
        world.components.remove(name)


class _FluidPackage(_Strict):
    _writable = frozenset({"PropertyPackageName"})

    def __init__(self, world: StandinHysys) -> None:
        self._world = world

    @property
    def Components(self) -> _Components:
        return _Components(self._world)

    @property
    def PropertyPackageName(self) -> str:
        self._world.used("fluid_package.PropertyPackageName.get")
        return self._world.package

    @property
    def ReactionPackage(self) -> _ReactionPackage:
        return _ReactionPackage(self._world)

    def _put(self, name: str, value: Any) -> None:
        world = self._world
        world.used("fluid_package.PropertyPackageName.put")
        world.calls.append(("PropertyPackageName", value))
        world.require_basis_change("PropertyPackageName")
        if world.on_package_write is not None:
            world.on_package_write(world)
        world.package = world.package_read_back.get(value, value)


class _ReactionPackage(_Strict):
    """``pkg.ReactionPackage``, offering only ``ReactionSets``. Without a set, as on the
    fork's cs4 build, the collection is empty: what HYSYS returns there is a first
    execution for run 2 (orch_decisions_a_p16.md, point 6)."""

    def __init__(self, world: StandinHysys) -> None:
        self._world = world

    @property
    def ReactionSets(self) -> _Names:
        world = self._world
        if world.reaction_sets_raise:
            raise StandinComError("ReactionSets could not be read (the test's choice)")
        member = "fluid_package.ReactionPackage.ReactionSets"
        return _Names(world, member, world.reaction_sets)


class _FluidPackages(_Strict):
    def __init__(self, world: StandinHysys) -> None:
        self._world = world

    def Item(self, index: Any) -> _FluidPackage:
        self._world.used("basis_manager.FluidPackages.Item.get")
        if index != 0:
            raise StandinComError(f"one fluid package, not Item({index!r})")
        return _FluidPackage(self._world)


class _BasisManager(_Strict):
    def __init__(self, world: StandinHysys) -> None:
        self._world = world

    @property
    def FluidPackages(self) -> _FluidPackages:
        return _FluidPackages(self._world)

    def StartBasisChange(self) -> None:
        world = self._world
        world.used("basis_manager.StartBasisChange.call")
        world.calls.append(("StartBasisChange",))
        if world.in_basis_change:
            raise StandinComError("a basis change is open already")
        world.in_basis_change = True

    def EndBasisChange(self) -> None:
        world = self._world
        world.used("basis_manager.EndBasisChange.call")
        world.calls.append(("EndBasisChange",))
        if not world.in_basis_change:
            raise StandinComError("no basis change is open")
        world.in_basis_change = False


# -- the case and the application ------------------------------------------------------


class _Solver(_Strict):
    _writable = frozenset({"CanSolve"})

    def __init__(self, world: StandinHysys) -> None:
        self._world = world

    @property
    def CanSolve(self) -> bool:
        raise AttributeError("CanSolve is not read back (not a verified get)")

    @property
    def IsSolving(self) -> bool:
        world = self._world
        world.used("solver.IsSolving.get")
        if world.solving_reads > 0:
            world.solving_reads -= 1
            return True
        return False

    def _put(self, name: str, value: Any) -> None:
        world = self._world
        world.used("solver.CanSolve.put")
        world.calls.append(("CanSolve", value))
        world.can_solve = bool(value)
        if value and world.on_release is not None:
            world.on_release(world)


class _Case(_Strict):
    def __init__(self, world: StandinHysys) -> None:
        self._world = world
        self._epoch = world.epoch

    def _require_open(self) -> None:
        world = self._world
        if world.closed or world.epoch != self._epoch:
            raise StandinComError("the case is closed: this handle is gone")

    @property
    def Flowsheet(self) -> _Flowsheet:
        self._world.used("simulation_case.Flowsheet.get")
        self._require_open()
        return _Flowsheet(self._world)

    @property
    def BasisManager(self) -> _BasisManager:
        self._world.used("simulation_case.BasisManager.get")
        self._require_open()
        return _BasisManager(self._world)

    @property
    def Solver(self) -> _Solver:
        self._world.used("simulation_case.Solver.get")
        self._require_open()
        return self._world.solver

    def Activate(self) -> None:
        self._world.used("simulation_case.Activate.call")
        self._require_open()

    def SaveAs(self, path: str) -> None:
        world = self._world
        self._require_open()
        target = Path(path).resolve()
        held = not world.can_solve
        changed = any(
            c[0] not in ("CanSolve", "SaveAs", "Close")
            for c in world.calls[world.calls_at_open :]
        )
        # .call.4: a held save after structural changes wrote no file; .call.3: a held
        # save of the unmodified case wrote it; .call.2: a save with the solver free
        access = ".call.4" if held and changed else ".call.3" if held else ".call.2"
        world.used("simulation_case.SaveAs" + access)
        world.calls.append(("SaveAs", path))
        if target == REPOSITORY or REPOSITORY in target.parents:
            raise StandinComError(
                f"the stand-in saves nothing into the working tree ({target})"
            )
        if (held and changed) or not world.save_writes:
            return
        if not target.parent.is_dir():
            raise StandinComError(f"no folder {target.parent}")
        target.write_bytes(world.snapshot().encode("utf-8"))
        world.saved[str(target)] = world.state()

    def Close(self, save: bool) -> None:
        self._world.used("simulation_case.Close.call")
        self._require_open()
        self._world.calls.append(("Close", save))
        self._world.closed = True


class _Cases(_Strict):
    def __init__(self, world: StandinHysys) -> None:
        self._world = world

    def Open(self, path: str) -> _Case:
        world = self._world
        world.used("application.SimulationCases.Open.call")
        world.opened.append(path)
        # what was saved at that path, or the inventory the stand-in was built with
        world.restore(world.saved.get(str(Path(path).resolve()), world.initial))
        return _Case(world)


class _App(_Strict):
    _writable = frozenset({"Visible"})

    def __init__(self, world: StandinHysys) -> None:
        self._world = world

    @property
    def SimulationCases(self) -> _Cases:
        return _Cases(self._world)

    def _put(self, name: str, value: Any) -> None:
        self._world.used("application.Visible.put")

    def Quit(self) -> None:
        self._world.used("application.Quit.call")
        self._world.table.threads.pop(PID, None)


# -- the stand-in's state and the session ----------------------------------------------


def load_inventory() -> dict[str, Any]:
    """A fresh copy of the unsolved build's inventory, for a test to read or edit."""
    return json.loads(CASE_FILE.read_text(encoding="utf-8"))


def check_inventory(data: dict[str, Any]) -> None:
    """Refuse an inventory that HYSYS could not show. This catches the slips of a test
    that edits one. Names must be unique, an attached name must be a stream of the
    flowsheet, and a port may hold only streams attached to its operation."""
    material, energy = data["material_streams"], data["energy_streams"]
    for what, names in (("material", material), ("energy", energy)):
        if len(set(names)) != len(names):
            raise ValueError(f"two {what} streams of one name")
    names = [op["name"] for op in data["operations"]]
    if len(set(names)) != len(names):
        raise ValueError("two operations of one name")
    streams = set(material) | set(energy)
    for op in data["operations"]:
        attached = [*op["attached_feeds"], *op["attached_products"]]
        if not set(attached) <= streams:
            raise ValueError(
                f"{op['name']!r} lists a stream the flowsheet does not hold"
            )
        for port, held in op["ports"].items():
            if not set(_held_list(held)) <= set(attached):
                raise ValueError(f"{op['name']!r}: {port} holds a stream not attached")
        both = set(op["attached_feeds"]) & set(op["attached_products"]) - set(energy)
        if both:
            raise ValueError(f"{op['name']!r} lists {sorted(both)} on both sides")
    for key in ("attached_feeds", "attached_products"):
        ends = [s for op in data["operations"] for s in op[key] if s in material]
        twice = sorted({s for s in ends if ends.count(s) > 1})
        if twice:
            raise ValueError(f"{twice} are on two operations' {key}")
    if len(data["fluid_packages"]) != 1:
        raise ValueError("the stand-in holds one fluid package")


class StandinHysys:
    """The stand-in's state: the inventory, the process table, the timers, the clock,
    and the log of the members used (``accesses``) and of the writes (``calls``).

    Options:

    - ``empty_port``: ``"none"`` or ``"raise"``.
    - ``raise_on``: the (operation, port) gets that raise.
    - ``stored_names``: the stored name of a component added (probe 10:
      ``Biphenyl`` is stored as ``BiPhenyl``).
    - ``unaddable`` and ``unremovable``: species whose Add or Remove raises.
    - ``package_read_back``: the name ``PropertyPackageName`` reads back after a
      write (by default "SRK" reads back "SRK", probe 14).
    - ``on_release``: a callable run when the solver is released.
    - ``reaction_sets``: the names of the reaction sets attached to the package
      (none by default); ``reaction_sets_raise``: their read raises.
    - ``on_package_write``: a callable run when the package name is written (run
      1a: that write waited on a message box).
    - ``columns``: the column flowsheets, by the column's name (:data:`COLUMNS`).
    - ``solving_reads``: how many reads of ``IsSolving`` return True before False.
    - ``unknown_utilities``: tags ``SetUtilityTagName`` refuses;
      ``utility_read_back``: the tag ``GetUtilityTagName`` reads back after a write.
    - ``save_writes``: False makes a save that returns but writes no file.
    - ``fail_at``: a member id (as logged) mapped to ``"raise"`` or ``"stall"``, or to
      ``(kind, n)`` for its n-th use (1 by default); see :meth:`used`.
    - ``dead_after_kill``: True makes every use after the session's kill raise, as on a
      server that is gone (review of task 2, F8).
    - ``check``: False skips :func:`check_inventory`, for an inconsistent case.
    """

    def __init__(
        self,
        case_data: dict[str, Any] | None = None,
        *,
        empty_port: str = "none",
        raise_on: Iterable[tuple[str, str]] = (),
        stored_names: dict[str, str] | None = None,
        unaddable: Iterable[str] = (),
        unremovable: Iterable[str] = (),
        package_read_back: dict[str, str] | None = None,
        on_release: Callable[[StandinHysys], Any] | None = None,
        reaction_sets: Iterable[str] = (),
        reaction_sets_raise: bool = False,
        on_package_write: Callable[[StandinHysys], Any] | None = None,
        columns: Mapping[str, Mapping[str, Any]] | None = None,
        solving_reads: int = 0,
        unknown_utilities: Iterable[str] = (),
        utility_read_back: dict[str, str] | None = None,
        save_writes: bool = True,
        fail_at: Mapping[str, Any] | None = None,
        dead_after_kill: bool = False,
        check: bool = True,
    ) -> None:
        data = copy.deepcopy(case_data if case_data is not None else load_inventory())
        if check:
            check_inventory(data)
        if empty_port not in ("none", "raise"):
            raise ValueError(
                f"empty_port must be 'none' or 'raise', not {empty_port!r}"
            )
        self.case_data = data
        self.empty_port = empty_port
        self.raise_on = set(raise_on)
        self.stored_names = dict(stored_names or {})
        self.unaddable, self.unremovable = set(unaddable), set(unremovable)
        self.package_read_back = {
            "SRK": "SRK",
            "PengRob": "Peng-Robinson",
            **(package_read_back or {}),
        }
        self.on_release = on_release
        self.reaction_sets = tuple(reaction_sets)
        self.reaction_sets_raise = reaction_sets_raise
        self.on_package_write = on_package_write
        (fluid,) = data["fluid_packages"]
        self.components: list[str] = list(fluid["components"])
        self.package: str = fluid["property_package"]
        self.operations = {
            op["name"]: _Operation(self, op) for op in data["operations"]
        }
        self.columns: dict[str, dict[str, Any]] = {}
        for name, column in copy.deepcopy(dict(columns or COLUMNS)).items():
            if name not in self.operations:
                continue
            feeds = self.operations[name]._record["ports"].get("Feeds") or []
            specs = {
                n: {
                    "name": n,
                    "type": t,
                    "components": [],
                    "draw": None,
                    "active": True,
                }
                for n, t in column["specs"].items()
            }
            self.columns[name] = {
                **column,
                "name": name,
                "feed": feeds[0] if len(feeds) == 1 else None,
                "exported": feeds[0] if len(feeds) == 1 else None,
                "specs": specs,
            }
        self.table, self.timers, self.clock = (
            StandinTable(),
            ManualTimers(),
            FakeClock(),
        )
        self.solver = _Solver(self)
        self.in_basis_change = False
        self.can_solve = True
        self.solving_reads = solving_reads
        self.unknown_utilities = set(unknown_utilities)
        self.utility_read_back = dict(utility_read_back or {})
        self.utility_tags: dict[str, str] = {}
        self.save_writes = save_writes
        self.fail_at = dict(fail_at or {})
        self.dead_after_kill = dead_after_kill
        self.accesses: list[str] = []
        self.calls: list[tuple[Any, ...]] = []
        self.opened: list[str] = []
        self.epoch, self.closed, self.calls_at_open = 0, False, 0
        self.saved: dict[str, dict[str, Any]] = {}
        self.initial = self.state()

    def state(self) -> dict[str, Any]:
        """A deep copy of what a case holds: what a save keeps and an open restores."""
        return copy.deepcopy(
            {
                "case_data": self.case_data,
                "components": self.components,
                "package": self.package,
                "columns": self.columns,
                "utility_tags": self.utility_tags,
            }
        )

    def restore(self, state: Mapping[str, Any]) -> None:
        """Open a case: its state restored, every earlier handle gone, the solver
        free."""
        state = copy.deepcopy(dict(state))
        self.case_data = state["case_data"]
        self.components = state["components"]
        self.package = state["package"]
        self.columns = state["columns"]
        self.utility_tags = state["utility_tags"]
        self.operations = {
            op["name"]: _Operation(self, op) for op in self.case_data["operations"]
        }
        self.epoch += 1
        self.closed, self.can_solve, self.in_basis_change = False, True, False
        self.calls_at_open = len(self.calls)

    def used(self, member: str) -> None:
        """Log a member's use. A member named in ``fail_at`` raises
        :class:`StandinComError` at its chosen use: ``"raise"`` at once, ``"stall"``
        after firing the running deadline's timer, as a call does that HYSYS answers
        only when the session kills it (run 1a)."""
        self.accesses.append(member)
        if self.dead_after_kill and self.table.kills and PID not in self.table.threads:
            raise StandinComError(
                f"{member}: the server is gone (the test's dead server)"
            )
        plan = self.fail_at.get(member)
        if plan is None:
            return
        kind, n = (plan, 1) if isinstance(plan, str) else plan
        if self.accesses.count(member) != n:
            return
        if kind == "stall":
            self.timers.fire_running()
            raise StandinComError(f"{member}: the server was killed (the test's stall)")
        raise StandinComError(f"{member} raised (the test's choice)")

    def require_basis_change(self, what: str) -> None:
        if not self.in_basis_change:
            raise StandinComError(f"{what} outside a basis change")

    def require_stream(self, name: str, *, energy: bool) -> None:
        key = "energy_streams" if energy else "material_streams"
        if self.closed:
            raise StandinComError("the case is closed: this handle is gone")
        if name not in self.case_data[key]:
            kind = "energy" if energy else "material"
            raise StandinComError(f"no {kind} stream {name!r}")

    def require_unattached(self, stream: str, side: str, record: dict) -> None:
        """Refuse a second attachment: a material stream joins at most one inlet and
        one outlet, never both sides of one operation nor two of its ports; an energy
        stream (``side`` "energy") joins one unit."""
        for op in self.operations.values():
            other = op._record
            if side == "energy":
                listed = (*other["attached_feeds"], *other["attached_products"])
                if stream in listed:
                    raise StandinComError(
                        f"{stream!r} is attached to {other['name']!r} already"
                    )
                continue
            same = "attached_feeds" if side == "in" else "attached_products"
            across = "attached_products" if side == "in" else "attached_feeds"
            if stream in other[same] or (other is record and stream in other[across]):
                raise StandinComError(
                    f"{stream!r} is attached to {other['name']!r} already"
                )

    def require_free_name(self, name: str) -> None:
        taken = {
            n.casefold()
            for n in (
                *self.case_data["material_streams"],
                *self.case_data["energy_streams"],
            )
        }
        if name.casefold() in taken:
            raise StandinComError(f"the stream name {name!r} is taken")

    def stream_of(self, value: Any) -> str:
        """The name of a main-flowsheet material stream object; anything else raises."""
        if not isinstance(value, _Stream) or value._world is not self:
            raise StandinComError(
                f"a port takes a stream object of this case, not {value!r}"
            )
        self.require_stream(value._name, energy=False)
        return value._name

    def drop_stream(self, name: str, *, energy: bool) -> None:
        """Remove a stream and detach it from every operation, as HYSYS does; a removed
        energy stream loses its tag, and a column's exported feed its feed."""
        key = "energy_streams" if energy else "material_streams"
        self.case_data[key].remove(name)
        self.utility_tags.pop(name, None)
        for column in self.columns.values():
            if not energy and (column.get("exported") or column.get("feed")) == name:
                column["feed"], column["feed_stage"], column["exported"] = (
                    None,
                    None,
                    None,
                )
        for op in self.operations.values():
            record = op._record
            for port, held in list(record["ports"].items()):
                if isinstance(held, list) and name in held:
                    held.remove(name)
                elif held == name:
                    record["ports"][port] = None
            op._detach(name)

    def snapshot(self) -> str:
        """The bytes a save writes: the inventory, the package and the columns."""
        state = {
            "case": self.case_data,
            "components": self.components,
            "package": self.package,
            "columns": self.columns,
            "utility_tags": self.utility_tags,
        }
        return json.dumps(state, indent=1, sort_keys=True, default=str)

    def dispatch(self, prog_id: str) -> _App:
        if prog_id != "HYSYS.Application":
            raise StandinComError(f"no such program {prog_id!r}")
        self.table.threads[PID] = 40
        return _App(self)


def standin_session(
    case_data: dict[str, Any] | None = None, *, opened: bool = True, **options: Any
) -> tuple[HysysSession, StandinHysys]:
    """A started ``HysysSession`` on the stand-in: with the copy of the build open, as
    stage 1's tests take it, or (``opened=False``) with no case open, as run 2's driver
    hands it to D0's entry point. The log starts empty."""
    world = StandinHysys(case_data, **options)
    session = HysysSession(
        world.table,
        world.dispatch,
        sleep=world.clock.sleep,
        clock=world.clock,
        timer=world.timers,
        poll_s=1.0,
    )
    session.start()
    if opened:
        session.open(CASE_PATH)
    world.accesses.clear()
    world.calls.clear()
    return session, world
