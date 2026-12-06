"""D0's executor (its read side, basis change and write side), through HysysSession.

Milestone M1 (plan section 5, row D0; ``M1_RUN_PLAN.md`` section 3: "D0
(deterministic; code to be written and tested against a stand-in first)"). Stage 1's
renderings follow its brief, which Haochen approved on 2026-11-27 ("Approve as
recommended"); stage 2's follow the orchestrator's answers to session B's brief of
stage 2 (``orch_decisions_b_stage2.md``, 2026-11-28), decided in auto mode for his
confirmation, each default in one named place. The documents record them afterwards.

``HysysSession`` is the one module that touches COM (plan section 5), and this
module keeps to it. It imports no ``win32com`` and starts, opens, saves and quits
nothing: D0's entry point (:mod:`~sketch2sim.optim.completion_run`) opens, saves and
closes. Each function takes a session to which :meth:`HysysSession.open` has given a
case, and calls COM members only on ``session.case`` and on the objects reached from
it. The solver is held and released only through the session. Nothing here has a
default that builds a session, and nothing here writes a file.

- :func:`read_case`: the case as HYSYS shows it. That is the operations with their
  TypeNames, the streams on each of their ports, the names of the material and
  energy streams, the components and the property package (point 3 of the brief).
- :func:`operation_matches` and :func:`built_case_data`: the live name resolution
  of each IR unit, and the reading in the shape of
  :func:`~sketch2sim.optim.completion.built_case`.
- :func:`handle_table_inputs`: the keyword arguments of
  :func:`~sketch2sim.optim.completion.handle_table` from a reading.
- :func:`change_basis`: the one basis change under a deadline (the reaction sets
  read first), then the release under its own deadline, then P3 and
  ``component_order`` (point 4). The basis change adds the components, then removes
  them, then writes the property package.
- :func:`plan_build` (stage 2): the energy streams, the Recycles and the columns' work,
  with every name fixed before anything is written (points 1 to 5).
- :func:`completed_handle_table` and :func:`recheck_handle_table` (stage 2): the
  handle table of the completed case, with the Recycles and the specifications D0
  creates (point 11), and its check after a reopen (with :func:`read_column_specs`).
- The write side (stage 2, point 6, steps 4 to 8), each block under its own deadline:
  :func:`build_structure` (the one structural hold), :func:`release_structure`,
  :func:`tag_energy_streams`, :func:`resize_column` and :func:`create_column_specs`;
  the three boundaries with D1 (:func:`d0_estimate_writes`, :func:`d0_tags`,
  :func:`d0_resized_columns`); and step 9's check, :func:`planned_inventory` with
  :func:`inventory_diff`.

:data:`MEMBERS` lists every COM member stage 1 uses, :data:`STAGE_2_MEMBERS` those a
full run of stage 2 adds, and :data:`RECHECK_MEMBERS` the one only run 3's recheck
uses, each with its status: verified in the registry, recorded only in the fork's facts
file or a probe log, or a first execution.
"""

from __future__ import annotations

import math
import time
from collections.abc import Callable, Iterable, Mapping, Sequence
from dataclasses import dataclass
from typing import TYPE_CHECKING, Any

from .completion import (
    COLUMN_TYPES,
    PORTS,
    BuiltCase,
    Check,
    CompletionError,
    CompletionPlan,
    ComponentSets,
    NameMap,
    NameMatch,
    NameResolutionError,
    check_species,
    component_order,
    component_sets,
    handle_table,
    resolve_name,
)

if TYPE_CHECKING:  # the type only; the session comes from the caller
    from .hysys import HysysSession

Log = Callable[[str, dict], None]
"""A run's log, ``log(event, record)``, as ``HysysSession`` takes one. Run 2's driver
hands D0 its own (``orch_decisions_b_stage2.md``, point 17)."""


def note_taker(log: Log | None, event: str) -> Callable[..., None]:
    """A note-taker that sends ``log(event, record)`` at once, or nothing without a
    log: each call's result is logged as soon as it returns (the answers' general
    rule, after run 1a: a deadline that ends a later call must lose none)."""

    def note(**record: Any) -> None:
        if log is not None:
            log(event, record)

    return note


COLLECTION_PORTS = frozenset(
    {
        "Feeds",
        "Products",
        "RadInlet",
        "RadOutlet",
        "SideDraws",
        "Inlets",
        "OverheadOutlets",
    }
)
"""The port members that hold a collection of streams. Every other port member
holds one stream. Source: ``docs/HYSYS_COM_FACTS.md``, sections 2.2 (mixer, tee),
2.4 and 2.5 (vessels, reactors), 2.6 (component splitter), 3.3 to 3.5 (column
feeds, products, side draws) and 4 (fired heater)."""

NAMED_PORTS = frozenset({"RadInlet", "RadOutlet"})
"""Collections read through their ``Names`` (fork facts section 4). Where one lies
on a side, the side's other port holds what is left."""

OPERATION_RULES = ("exact", "code_page")
"""The rules by which an operation's expected name is found among those read back,
as in :func:`~sketch2sim.optim.completion.handle_table`."""


def _names(collection: Any) -> list[str]:
    """``collection.Names`` as strings. What HYSYS returns for an empty collection is
    not measured: None counts as empty, as in the helpers of probes 13 and 14."""
    raw = collection.Names
    return [] if raw is None else [str(name) for name in raw]


def _unique(names: Sequence[str], what: str) -> None:
    seen: set[str] = set()
    for name in names:
        if name in seen:
            raise CompletionError(f"the {what} {name!r} is read back twice")
        seen.add(name)


# -- reading the case -----------------------------------------------------------------


@dataclass(frozen=True)
class OperationReading:
    """One operation as read back.

    ``feeds`` and ``products`` are ``AttachedFeeds.Names`` and
    ``AttachedProducts.Names`` without the energy streams, and ``energy`` the
    energy streams on either side, each once. ``ports`` holds the material streams
    on each port member of :data:`~sketch2sim.optim.completion.PORTS` (an empty
    tuple for a free port). ``placed_by`` says how each port's streams were found:

    - ``side``: the side's one port;
    - ``names``: the collection's ``Names``;
    - ``get``: the port's get;
    - ``rest``: the side's collection port, which takes what is left;
    - ``elimination``: what was left, on a port whose get gave no stream.

    ``gets`` keeps the raw result of each port get, for run 2's row: ``stream
    <name>``, ``None``, or ``raised <error>``.
    """

    name: str
    type: str
    feeds: tuple[str, ...]
    products: tuple[str, ...]
    energy: tuple[str, ...]
    ports: Mapping[str, tuple[str, ...]]
    placed_by: Mapping[str, str]
    gets: Mapping[str, str]

    def data(self) -> dict[str, Any]:
        return {
            "type": self.type,
            "feeds": list(self.feeds),
            "products": list(self.products),
            "energy": list(self.energy),
            "ports": {p: list(s) for p, s in self.ports.items()},
            "placed_by": dict(self.placed_by),
            "gets": dict(self.gets),
        }


@dataclass(frozen=True)
class CaseReading:
    """The case as read back: its operations, keyed by HYSYS name, in the order
    ``Operations.Names`` lists them, the names of its streams, its components and
    its property package."""

    operations: Mapping[str, OperationReading]
    material_streams: tuple[str, ...]
    energy_streams: tuple[str, ...]
    components: tuple[str, ...]
    property_package: str

    def data(self) -> dict[str, Any]:
        """The reading as plain data. ``operations`` is the input of the
        ``structure`` terms (``b_invariant_term_form.md``, section 4)."""
        return {
            "operations": {n: op.data() for n, op in self.operations.items()},
            "material_streams": list(self.material_streams),
            "energy_streams": list(self.energy_streams),
            "components": list(self.components),
            "property_package": self.property_package,
        }


def _place_side(
    op: Any, name: str, type_: str, side: str, ports: Sequence[str], streams: list[str]
) -> tuple[dict[str, list[str]], dict[str, str], dict[str, str]]:
    """Put the material streams of one side on that side's ports.

    This is the rule of point 3 of the brief. A side with one port takes the
    side's streams, and a side with a named collection reads its ``Names``, its
    other port taking the rest. On any other side each single port is read by its
    get:

    - a stream named on that side places it;
    - ``None`` means the port is empty;
    - a get that raises leaves its port unread.

    What is left goes to the side's collection port, or to the one unread port
    when exactly one is unread. An unread port with nothing left is empty.
    Anything else raises :class:`CompletionError`, D0's error exit. That includes
    a leftover on a side that has both a collection port and an unread port,
    since either could hold it (the safer reading of the approved rule, review of
    stage 1, N3).
    """
    placed: dict[str, list[str]] = {}
    how: dict[str, str] = {}
    gets: dict[str, str] = {}
    where = f"{name!r} ({type_})"
    if not ports:
        if streams:
            raise CompletionError(f"{where} has no {side} port but lists {streams}")
        return placed, how, gets
    if len(ports) == 1:
        (port,) = ports
        if port not in COLLECTION_PORTS and len(streams) > 1:
            raise CompletionError(f"{where}: {port} holds one stream, not {streams}")
        placed[port], how[port] = list(streams), "side"
        return placed, how, gets

    left = list(streams)

    def take(port: str, stream: str) -> None:
        if stream not in left:
            raise CompletionError(
                f"{where}: {port} holds {stream!r}, which is not among the {side}"
                f" streams still to place, {left}"
            )
        left.remove(stream)

    singles = [p for p in ports if p not in COLLECTION_PORTS]
    named = [p for p in ports if p in NAMED_PORTS]
    rest = [p for p in ports if p in COLLECTION_PORTS and p not in NAMED_PORTS]
    if named:
        if len(singles) != 1 or rest:
            raise CompletionError(f"{where}: no rule places the {side} ports {ports}")
        for port in named:
            found = _names(getattr(op, port))
            for stream in found:
                take(port, stream)
            placed[port], how[port] = found, "names"
        (single,) = singles
        if len(left) > 1:
            raise CompletionError(f"{where}: {single} holds one stream, not {left}")
        placed[single], how[single] = list(left), "elimination"
        return placed, how, gets

    unread: list[str] = []
    for port in singles:
        try:
            value = getattr(op, port)
            stream = None if value is None else str(value.name)
        except Exception as error:  # noqa: BLE001 - a first execution: kept, decided below
            gets[port] = f"raised {type(error).__name__}: {error}"
            unread.append(port)
            continue
        gets[port] = "None" if stream is None else f"stream {stream}"
        how[port] = "get"
        placed[port] = []
        if stream is not None:
            take(port, stream)
            placed[port] = [stream]
    if len(rest) > 1:
        raise CompletionError(f"{where}: two collection ports on one side, {rest}")
    if rest:
        if unread and left:
            raise CompletionError(
                f"{where}: the {side} streams {left} cannot be placed: the ports"
                f" {unread} were not read, and {rest[0]} could hold them too"
            )
        placed[rest[0]], how[rest[0]] = list(left), "rest"
        left = []
    if left:
        if len(unread) != 1 or len(left) != 1:
            raise CompletionError(
                f"{where}: the {side} streams {left} cannot be placed"
                f" (ports not read: {unread})"
            )
        placed[unread[0]], how[unread[0]] = list(left), "elimination"
        unread, left = [], []
    for port in unread:
        placed[port], how[port] = [], "elimination"
    return placed, how, gets


def read_operation(op: Any, material: set[str], energy: set[str]) -> OperationReading:
    """Read one operation: its name, TypeName and attachments, and the stream on
    each port (:func:`_place_side`). ``material`` and ``energy`` are the case's
    stream names. An attached name that is neither raises
    :class:`CompletionError`, as does a TypeName for which
    :data:`~sketch2sim.optim.completion.PORTS` lists no ports."""
    name, type_ = str(op.name), str(op.TypeName)
    table = PORTS.get(type_)
    if table is None:
        raise CompletionError(f"{name!r} has the TypeName {type_!r}: D0 knows no ports")
    attached = {"in": _names(op.AttachedFeeds), "out": _names(op.AttachedProducts)}
    for side, listed in attached.items():
        unknown = [n for n in listed if n not in material and n not in energy]
        if unknown:
            raise CompletionError(
                f"{name!r} lists {unknown} among its {side} streams, which the"
                " flowsheet does not hold"
            )
    ports: dict[str, tuple[str, ...]] = {}
    placed_by: dict[str, str] = {}
    gets: dict[str, str] = {}
    sides = {}
    for side in ("in", "out"):
        sides[side] = [n for n in attached[side] if n in material]
        placed, how, got = _place_side(
            op, name, type_, side, list(table[side]), sides[side]
        )
        for port in table[side]:
            ports[port] = tuple(placed.get(port, ()))
        placed_by.update(how)
        gets.update(got)
    both = (*attached["in"], *attached["out"])
    return OperationReading(
        name,
        type_,
        tuple(sides["in"]),
        tuple(sides["out"]),
        tuple(dict.fromkeys(n for n in both if n in energy)),
        ports,
        placed_by,
        gets,
    )


def _open_case(session: HysysSession) -> Any:
    case = session.case
    if case is None:
        raise CompletionError(
            "no case is open: the run script opens the copy of the build with"
            " session.open() before D0 reads it"
        )
    return case


def read_case(session: HysysSession, *, log: Log | None = None) -> CaseReading:
    """Read the open case through ``session.case``. It writes nothing and does not
    need the solver: on the fork's unsolved build every read is a name.

    The fluid package is ``BasisManager.FluidPackages.Item(0)``, as probes 11, 12
    and 14 reached it; the fork's build makes one.

    ``log`` (stage 2, the answers' general rule) receives each read as it returns, one
    record per collection and per operation (event ``d0.read``), so a deadline that ends
    a later read loses none of the earlier ones; a read that raises is logged before it
    propagates. The caller runs the read under its deadline."""
    case = _open_case(session)
    call, read = _logged("d0.read", log)
    flowsheet = call("Flowsheet", lambda: case.Flowsheet)
    material = read("MaterialStreams.Names", lambda: _names(flowsheet.MaterialStreams))
    energy = read("EnergyStreams.Names", lambda: _names(flowsheet.EnergyStreams))
    _unique(material, "material stream")
    _unique(energy, "energy stream")
    both = sorted(set(material) & set(energy))
    if both:
        raise CompletionError(f"{both} are both material and energy streams")
    collection = call("Flowsheet.Operations", lambda: flowsheet.Operations)
    operations: dict[str, OperationReading] = {}
    for name in read("Operations.Names", lambda: _names(collection)):
        if name in operations:
            raise CompletionError(f"the operation {name!r} is read back twice")
        reading = read(
            f"operation {name!r}",
            lambda n=name: read_operation(
                collection.Item(n), set(material), set(energy)
            ),
        )
        if reading.name != name:
            raise CompletionError(
                f"Operations.Item({name!r}) returned the operation {reading.name!r}"
            )
        operations[name] = reading
    fluid = call(
        "BasisManager.FluidPackages.Item(0)",
        lambda: case.BasisManager.FluidPackages.Item(0),
    )
    return CaseReading(
        operations,
        tuple(material),
        tuple(energy),
        tuple(read("Components.Names", lambda: _names(fluid.Components))),
        read("PropertyPackageName", lambda: str(fluid.PropertyPackageName)),
    )


# -- the live name resolution, the built case and the handle table's inputs ----------


def operation_matches(
    reading: CaseReading, unit_names: Mapping[str, str]
) -> dict[str, NameMatch]:
    """Find each IR unit's operation among those read back.

    ``unit_names`` maps an IR id to the name the fork's build read back for it
    (``NameMap.units``, from step 9). Names are matched by the rules of
    :data:`OPERATION_RULES`. Three cases raise :class:`NameResolutionError`: a name
    that is not found, a name that matches two operations, and two IR units on one
    operation."""
    pool = list(reading.operations)
    matches: dict[str, NameMatch] = {}
    owners: dict[str, str] = {}
    for unit_id, expected in unit_names.items():
        match = resolve_name(expected, pool, rules=OPERATION_RULES)
        if match is None:
            raise NameResolutionError(
                f"the operation {expected!r} of {unit_id!r} is not among the"
                " operations read back"
            )
        if match.hysys_name in owners:
            raise NameResolutionError(
                f"{owners[match.hysys_name]!r} and {unit_id!r} both resolve to"
                f" {match.hysys_name!r}"
            )
        owners[match.hysys_name] = unit_id
        matches[unit_id] = match
    return matches


def structure_operations(reading: CaseReading) -> dict[str, dict[str, Any]]:
    """The input of the invariants' ``structure`` terms (``b_invariant_term_form.md``,
    section 4). Each operation read back is keyed by its HYSYS name, with
    ``type``, ``feeds``, ``products``, ``energy`` (a list) and ``ports`` (each port
    to a list).

    This is not :func:`built_case_data`. That one is the planning core's shape:
    keyed by IR id, with one energy name per unit (session C's hand-back,
    "B's reading shape")."""
    return {
        name: {
            "type": op.type,
            "feeds": list(op.feeds),
            "products": list(op.products),
            "energy": list(op.energy),
            "ports": {p: list(s) for p, s in op.ports.items()},
        }
        for name, op in reading.operations.items()
    }


def built_case_data(
    reading: CaseReading, unit_names: Mapping[str, str]
) -> dict[str, Any]:
    """The reading in the shape that
    :func:`~sketch2sim.optim.completion.built_case` takes, keyed by IR id. It is
    the planning core's input, with one energy name per unit; the ``structure``
    terms take :func:`structure_operations` instead.

    Two cases raise :class:`CompletionError`: an operation that no IR unit names
    (D0 could not account for its streams), and an operation with two energy
    streams."""
    matches = operation_matches(reading, unit_names)
    claimed = {m.hysys_name for m in matches.values()}
    extra = [n for n in reading.operations if n not in claimed]
    if extra:
        raise CompletionError(
            f"the case holds operations the IR does not name: {extra}"
        )
    units: dict[str, Any] = {}
    for unit_id, match in matches.items():
        op = reading.operations[match.hysys_name]
        if len(op.energy) > 1:
            raise CompletionError(
                f"{op.name!r} holds the energy streams {list(op.energy)}, not one"
            )
        units[unit_id] = {
            "name": op.name,
            "type": op.type,
            "ports": {p: list(s) for p, s in op.ports.items()},
            "energy": op.energy[0] if op.energy else None,
        }
    return {
        "units": units,
        "material_streams": list(reading.material_streams),
        "energy_streams": list(reading.energy_streams),
    }


def handle_table_inputs(
    reading: CaseReading,
    names: NameMap,
    *,
    energy_units: Sequence[str],
    plan: CompletionPlan | None = None,
) -> dict[str, Any]:
    """The keyword arguments of :func:`~sketch2sim.optim.completion.handle_table`
    from a reading.

    These are ``Operations.Names``, ``MaterialStreams.Names`` and
    ``EnergyStreams.Names`` read back, and the TypeName of each operation, which
    gives the type re-check. ``energy_units`` are the IR ids of the
    ``energy_streams`` step: each unit's operation must hold exactly one energy
    stream, which becomes ``created_energy``. A unit that ``plan`` replaces by one
    object is found by that object's name (H-101's heater may be renamed). On the
    unsolved build, before stage 2 creates them, ``energy_units`` is empty."""
    pool = list(reading.operations)
    renamed = {
        p.unit_id: p.objects[0].hysys_name
        for p in (plan.substitutions if plan is not None else ())
        if len(p.objects) == 1
    }
    created: dict[str, str] = {}
    for unit_id in energy_units:
        expected = renamed.get(unit_id, names.units.get(unit_id))
        match = (
            None
            if expected is None
            else resolve_name(expected, pool, rules=OPERATION_RULES)
        )
        if match is None:
            raise NameResolutionError(
                f"the unit {unit_id!r} of the energy_streams step is not among the"
                " operations read back"
            )
        energy = reading.operations[match.hysys_name].energy
        if len(energy) != 1:
            raise NameResolutionError(
                f"{unit_id!r} ({match.hysys_name!r}) holds {list(energy)}, not one"
                " energy stream"
            )
        created[unit_id] = energy[0]
    return {
        "operations": pool,
        "material_streams": list(reading.material_streams),
        "energy_streams": list(reading.energy_streams),
        "created_energy": created,
        "types": {n: op.type for n, op in reading.operations.items()},
    }


# -- stage 2: what the write side creates, planned before any write -------------------
#
# The names and the defaults below were decided by the orchestrator in auto mode
# (orch_decisions_b_stage2.md, 2026-11-28), for Haochen's confirmation. Each stands in
# one named place, so that overruling it is one change.

ENERGY_PREFIX = "Q-"
"""Point 5: an energy stream the manifest does not name is ``Q-`` plus the first
space-separated word of its unit's HYSYS name as read back (for H-101 the new heater's
name). Probe 11's names: ``hysys_cs4_oracle.py`` line 533."""

ESTIMATE_SUFFIX = " RCY"
"""Point 5: a tear's estimate stream is ``<the tear's HYSYS name> RCY`` (probe 11,
``hysys_cs4_oracle.py`` lines 539 and 545)."""

NAME_FROM_MANIFEST, NAME_RENDERED = "manifest", "rendered"
"""Point 5: where an energy stream's name came from, kept in the handle table as the
entry's ``name_source``: the manifest's ``units.<id>.energy_stream.hysys_name``, or the
rendering of :data:`ENERGY_PREFIX`."""

TRAY_SECTION = "Main Tower"
"""The tray section of the fork's column templates, through which a column's stage count
and feed are written (probe 11, ``hysys_cs4_oracle.py`` line 555; probe 13). The fork's
facts give "Main Tower" on five templates and "Three Phase Column" on the 3-phase one
(``docs/HYSYS_COM_FACTS.md`` section 3): :data:`TRAY_SECTIONS`."""

TRAY_SECTIONS = {"threephase": "Three Phase Column"}
"""The tray section of a column type whose template does not use :data:`TRAY_SECTION`."""

SPEC_TYPES = ("clmcompfracspec", "clmcomprecoveryspec")
"""The two specification types D0 creates and binds without a goal (plan section 8, the
M1 cell: "bind the purity and recovery specs"; point 13, item 3): one of each per
column. D1 writes their goals and the condenser-temperature specification."""

ENERGY_PORT_TYPES = frozenset({"pumpop", "compressor", "heaterop", "coolerop"})
"""The types on which ``unit_operation.EnergyStream.put`` is verified: the seven units of
the cs4 build that probe 11 gave an energy stream (registry, P11). An energy stream for a
unit of another type is refused before anything is written."""

FEED_COLLECTION_TYPES = frozenset({"tankop", "flashtank", "mixerop"})
"""The types whose ``Feeds`` take a tear's estimate by ``Feeds.Remove`` then
``Feeds.Add`` (point 1): those on which both calls are verified (registry
``vessel.Feeds.Remove.call``, P8 and P11; ``mixer.Feeds.Remove.call``, P7). A tear on
another collection port is refused before anything is written."""


def render_name(base: str, taken: Iterable[str]) -> str:
    """``base``, or ``base`` with `` 2``, `` 3``... added when it is taken (compared
    without case), as :func:`~sketch2sim.optim.completion.outlet_name` does."""
    used = {t.casefold() for t in taken}
    name, n = base, 1
    while name.casefold() in used:
        n += 1
        name = f"{base} {n}"
    return name


def energy_stream_name(operation: str) -> str:
    """The rendering of point 5 for the unit whose HYSYS name is ``operation``."""
    words = operation.split()
    if not words:
        raise CompletionError(f"no energy stream name renders from {operation!r}")
    return ENERGY_PREFIX + words[0]


@dataclass(frozen=True)
class PlannedEnergy:
    """An energy stream the structural block creates and attaches (points 3 and 5).
    ``tag`` is the HYSYS utility tag the tag block writes (the workbook's
    ``hysys_utility_tag``), None when ``needs_tag`` is False: that unit is skipped
    (decided in auto mode on 2026-11-28, for Haochen's confirmation)."""

    unit_id: str
    operation: str
    hysys_name: str
    source: str
    utility: str
    tag: str | None
    needs_tag: bool


@dataclass(frozen=True)
class PlannedRecycle:
    """A Recycle at a tear (point 1). ``port`` is the member of ``destination`` that
    holds the tear; a collection port takes ``Feeds.Remove`` then ``Feeds.Add``, a single
    port a put."""

    recycle_unit: str
    stream_id: str
    tear: str
    estimate: str
    destination: str
    port: str
    collection: bool


@dataclass(frozen=True)
class PlannedSpec:
    """A specification D0 creates and binds, with no goal (point 13, item 3)."""

    name: str
    type: str
    component: str
    draw: str


@dataclass(frozen=True)
class PlannedColumn:
    """A column's resize, feed re-creation and specifications (points 2 and 4).
    ``feed`` is its one feed stream and ``feeder`` the operation whose product it is,
    through ``feeder_port``; both are None for a feed of the flowsheet, which no unit
    produces (a column fed from the border of the drawing): D0 re-creates it and it
    stays a feed of the flowsheet (FIX-D0E, 6 December 2026; probe 8,
    ``feed_stage.move``). ``tray_section`` is the column operation that holds its
    stages."""

    unit_id: str
    hysys_name: str
    tray_section: str
    feed: str
    feeder: str | None
    feeder_port: str | None
    stages: int
    feed_stage: int
    specs: tuple[PlannedSpec, ...]


@dataclass(frozen=True)
class CompletionBuild:
    """What the write side creates beyond the substitutions and the outlets of the
    :class:`~sketch2sim.optim.completion.CompletionPlan`, with every name fixed before
    anything is written."""

    energy: tuple[PlannedEnergy, ...]
    recycles: tuple[PlannedRecycle, ...]
    columns: tuple[PlannedColumn, ...]


def _holding_port(unit: Any, stream: str) -> str | None:
    return next((p for p, held in unit.ports.items() if stream in held), None)


def plan_build(
    reading: CaseReading,
    names: NameMap,
    built: BuiltCase,
    plan: CompletionPlan,
    *,
    energy_units: Sequence[str],
    tears: Sequence[tuple[str, str]],
    energy_streams: Mapping[str, Mapping[str, Any]],
    columns: Mapping[str, Mapping[str, Any]],
    column_specs: Mapping[str, Sequence[str]],
) -> CompletionBuild:
    """Plan the energy streams, the Recycles and the columns' work, before any write.

    ``energy_units`` are the block's ``energy_streams`` units, ``tears`` its (stream id,
    ``recycle_unit``) pairs, in the block's order; ``energy_streams`` and ``columns`` are
    point 13's arguments (items 4, 3 and 6), as session F's ``d0_arguments`` hands them;
    ``column_specs`` the names of each column's specifications as read back before any
    write (:func:`read_spec_names`), by the column's IR id. Every entry that does not
    fit the case raises :class:`CompletionError`, D0's error exit before anything is
    written. Names (point 5):

    - an energy stream takes the name the manifest gives, and a given name that is
      taken, or given twice, is refused; the given names are reserved first, and every
      other energy stream then takes the rendering of :func:`energy_stream_name`, with
      `` 2``, `` 3``... when taken;
    - an estimate stream is the tear's HYSYS name plus :data:`ESTIMATE_SUFFIX`, with
      `` 2``, `` 3``... when taken;
    - a Recycle takes the block's ``recycle_unit``, and a taken name is refused;
    - a specification takes the name the arguments give, and a name its column holds
      already is refused; its draw must be one of the column's products.

    Names are compared without case against every name the case reads back (removed
    ones included, as for an added outlet) and every name planned before.

    A column's one feed is the product of a unit that stays, on a single port, or a
    feed of the flowsheet that no unit produces (the border of the drawing): D0
    re-creates it and puts it back on its source's port, or leaves it a feed of the
    flowsheet. A tear, a feed of a unit that D0 removes and a feed on a collection
    port (a tee's ``Products``) are refused.
    """
    removed = {u for p in plan.substitutions for u in p.remove_units}
    replaced = {p.unit_id: p for p in plan.substitutions}
    streams_taken = [
        *reading.material_streams,
        *reading.energy_streams,
        *(s for p in plan.substitutions for _, s in p.internal_streams),
        *(o.hysys_name for o in plan.outlets),
    ]
    ops_taken = [
        *reading.operations,
        *(o.hysys_name for p in plan.substitutions for o in p.objects),
    ]
    problems: list[str] = []

    operations: dict[str, str] = {}
    for unit_id in energy_units:
        sub = replaced.get(unit_id)
        if sub is not None and len(sub.objects) == 1:
            operation, type_ = sub.objects[0].hysys_name, sub.objects[0].type
        elif sub is not None or unit_id in removed or unit_id not in built.units:
            problems.append(
                f"{unit_id!r} of energy_streams is no single operation of the completed"
                " case"
            )
            continue
        else:
            unit = built.units[unit_id]
            operation, type_ = unit.name, unit.type
            if unit.energy is not None:
                problems.append(
                    f"{unit_id!r} holds the energy stream {unit.energy!r} already"
                )
                continue
        if type_ not in ENERGY_PORT_TYPES:
            problems.append(
                f"{unit_id!r} is a {type_}: an energy stream is attached only to"
                f" {sorted(ENERGY_PORT_TYPES)} (verified, probe 11)"
            )
            continue
        operations[unit_id] = operation
    given = {
        u: energy_streams[u]["hysys_name"]
        for u in operations
        if energy_streams[u].get("hysys_name") is not None
    }
    for unit_id, wanted in given.items():  # the manifest's names first (point 5)
        if wanted.casefold() in {t.casefold() for t in streams_taken}:
            problems.append(
                f"the energy stream name {wanted!r} given for {unit_id!r} is taken"
            )
        streams_taken.append(wanted)
    energy: list[PlannedEnergy] = []
    for unit_id, operation in operations.items():
        if unit_id in given:
            name, source = given[unit_id], NAME_FROM_MANIFEST
        else:
            name = render_name(energy_stream_name(operation), streams_taken)
            source = NAME_RENDERED
            streams_taken.append(name)
        given_argument = energy_streams[unit_id]
        energy.append(
            PlannedEnergy(
                unit_id,
                operation,
                name,
                source,
                given_argument["utility"],
                given_argument["hysys_utility_tag"],
                given_argument["needs_tag"],
            )
        )

    recycles: list[PlannedRecycle] = []
    tear_names = {names.stream(stream_id) for stream_id, _ in tears}
    for stream_id, recycle_unit in tears:
        tear = names.stream(stream_id)
        destination = built.destination_of(tear)
        if destination is None or destination in removed:
            problems.append(
                f"the tear {stream_id!r} ({tear!r}) enters no unit that stays: D0"
                " inserts a Recycle only before a unit it does not replace"
            )
            continue
        unit = built.units[destination]
        port = _holding_port(unit, tear)
        collection = port in COLLECTION_PORTS
        if port is None or (
            collection and (port != "Feeds" or unit.type not in FEED_COLLECTION_TYPES)
        ):
            problems.append(
                f"the tear {stream_id!r} enters {destination!r} ({unit.type}) through"
                f" {port!r}: D0 replaces a tear by a put on a single port or by"
                " Feeds.Remove and Feeds.Add on the Feeds of a"
                f" {sorted(FEED_COLLECTION_TYPES)} (point 1)"
            )
            continue
        if recycle_unit.casefold() in {o.casefold() for o in ops_taken}:
            problems.append(f"the Recycle name {recycle_unit!r} is taken")
            continue
        ops_taken.append(recycle_unit)
        estimate = render_name(tear + ESTIMATE_SUFFIX, streams_taken)
        streams_taken.append(estimate)
        recycles.append(
            PlannedRecycle(
                recycle_unit, stream_id, tear, estimate, unit.name, port, collection
            )
        )

    planned_columns: list[PlannedColumn] = []
    column_units = [
        u
        for u, unit in built.units.items()
        if unit.type in COLUMN_TYPES and u not in removed
    ]
    if set(column_units) != set(columns):
        problems.append(
            f"D0 resizes and specifies the columns {sorted(column_units)}, and the"
            f" arguments give {sorted(columns)}"
        )
    for unit_id in column_units:
        if unit_id not in columns:
            continue
        unit = built.units[unit_id]
        feeds = list(unit.ports.get("Feeds", ()))
        if len(feeds) != 1:
            problems.append(
                f"{unit_id!r} has the feeds {feeds}: D0 re-creates one feed"
            )
            continue
        (feed,) = feeds
        feeder = built.source_of(feed)  # None: a feed of the flowsheet
        feeder_port = (
            None if feeder is None else _holding_port(built.units[feeder], feed)
        )
        if feed in tear_names or (
            feeder is not None
            and (
                feeder in removed
                or feeder_port is None
                or feeder_port in COLLECTION_PORTS
            )
        ):
            problems.append(
                f"{unit_id!r}'s feed {feed!r} is neither a feed of the flowsheet nor"
                " the single product of a unit that stays, or is a tear: D0 re-creates"
                " the feed and puts it back on its source's port, or leaves it a feed"
                " of the flowsheet"
            )
            continue
        held = {n.casefold() for n in column_specs.get(unit_id, ())}
        products = unit.outlets()
        specs = []
        for s in columns[unit_id]["specs"]:
            if s["name"].casefold() in held:
                problems.append(
                    f"{unit_id!r} holds a specification named {s['name']!r} already"
                )
            if s["draw"] not in products:
                problems.append(
                    f"the specification {s['name']!r} draws {s['draw']!r}, which is no"
                    f" product of {unit_id!r} ({products})"
                )
            specs.append(PlannedSpec(s["name"], s["type"], s["component"], s["draw"]))
        planned_columns.append(
            PlannedColumn(
                unit_id,
                unit.name,
                TRAY_SECTIONS.get(unit.type, TRAY_SECTION),
                feed,
                None if feeder is None else built.units[feeder].name,
                feeder_port,
                int(columns[unit_id]["stages"]),
                int(columns[unit_id]["feed_stage"]),
                tuple(specs),
            )
        )
    if problems:
        raise CompletionError("; ".join(problems))
    return CompletionBuild(tuple(energy), tuple(recycles), tuple(planned_columns))


def read_spec_names(
    session: HysysSession, columns: Mapping[str, str], *, log: Log | None = None
) -> dict[str, list[str]]:
    """The names of each column's specifications, read before any write so that
    :func:`plan_build` can refuse a taken name (``Specifications.Names``, verified, P7).
    ``columns`` maps a column's IR id to its HYSYS name; ``log`` receives each column's
    names as they are read (event ``d0.read``, as :func:`read_case`)."""
    case = _open_case(session)
    call, read = _logged("d0.read", log)
    flowsheet = call("Flowsheet", lambda: case.Flowsheet)
    operations = call("Flowsheet.Operations", lambda: flowsheet.Operations)
    return {
        unit_id: read(
            f"{name}.Specifications.Names",
            lambda n=name: _names(operations.Item(n).ColumnFlowsheet.Specifications),
        )
        for unit_id, name in columns.items()
    }


# -- stage 2: the handle table of the completed case ---------------------------------


def _live(wanted: str, pool: Sequence[str], what: str) -> NameMatch:
    match = resolve_name(wanted, pool, rules=OPERATION_RULES)
    if match is None:
        raise NameResolutionError(
            f"the {what} {wanted!r} is not among the names read back"
        )
    return match


def completed_handle_table(
    names: NameMap,
    plan: CompletionPlan,
    built: BuiltCase,
    reading: CaseReading,
    build: CompletionBuild,
    *,
    specs: Mapping[str, Sequence[Mapping[str, str]]],
) -> dict[str, Any]:
    """The handle table of the completed case (point 11).

    It is :func:`~sketch2sim.optim.completion.handle_table` on ``reading`` (with the
    TypeName re-check), plus:

    - each energy stream D0 created, with ``name_source`` (point 5); its name must be
      the planned one;
    - each Recycle under ``units.<recycle_unit>`` (the manifest's address):
      ``{hysys_name, type: "recycle", rule, tear_stream, inlet, estimate: {hysys_name,
      rule}}``, its inlet read from ``AttachedFeeds`` and its estimate from
      ``AttachedProducts``. The inlet must be the tear stream's handle and the
      estimate the planned stream;
    - each column's specifications D0 created, under ``units.<column>.specs`` as
      ``{name, type, rule}``, as the specification block read them back (``specs``,
      keyed by the column's IR id, a key for every planned column and no other). Their
      names and types must be the planned ones, in the planned order.

    A name that is not found or does not match raises :class:`NameResolutionError`,
    D0's error exit."""
    inputs = handle_table_inputs(
        reading, names, energy_units=[e.unit_id for e in build.energy], plan=plan
    )
    table = handle_table(names, plan, built, **inputs)
    for planned in build.energy:
        entry = table["energy_streams"][planned.unit_id]
        if entry["hysys_name"] != planned.hysys_name:
            raise NameResolutionError(
                f"{planned.unit_id!r} holds the energy stream {entry['hysys_name']!r},"
                f" not the planned {planned.hysys_name!r}"
            )
        entry["name_source"] = planned.source
    operations, streams = list(reading.operations), list(reading.material_streams)
    for planned in build.recycles:
        if planned.recycle_unit in table["units"]:
            raise NameResolutionError(
                f"the Recycle {planned.recycle_unit!r} has the key of an IR unit"
            )
        match = _live(planned.recycle_unit, operations, "Recycle")
        op = reading.operations[match.hysys_name]
        if op.type != "recycle":
            raise NameResolutionError(
                f"{match.hysys_name!r} reads back as TypeName {op.type!r}, not 'recycle'"
            )
        tear = table["streams"].get(planned.stream_id)
        estimate = _live(planned.estimate, streams, "estimate stream")
        if tear is None or list(op.feeds) != [tear["hysys_name"]]:
            raise NameResolutionError(
                f"{match.hysys_name!r} takes {list(op.feeds)}, not the tear"
                f" {planned.stream_id!r}"
            )
        if list(op.products) != [estimate.hysys_name]:
            raise NameResolutionError(
                f"{match.hysys_name!r} gives {list(op.products)}, not the estimate"
                f" stream {estimate.hysys_name!r}"
            )
        table["units"][planned.recycle_unit] = {
            "hysys_name": match.hysys_name,
            "type": "recycle",
            "rule": match.rule,
            "tear_stream": planned.stream_id,
            "inlet": op.feeds[0],
            "estimate": {"hysys_name": estimate.hysys_name, "rule": estimate.rule},
        }
    if set(specs) != {c.unit_id for c in build.columns}:
        raise NameResolutionError(
            f"specifications are given for {sorted(specs)}, and D0 plans them for"
            f" {sorted(c.unit_id for c in build.columns)}"
        )
    for planned in build.columns:
        created = [dict(s) for s in specs[planned.unit_id]]
        wanted = [(s.name, s.type) for s in planned.specs]
        if [(s.get("name"), s.get("type")) for s in created] != wanted or any(
            set(s) != {"name", "type", "rule"} for s in created
        ):
            raise NameResolutionError(
                f"{planned.unit_id!r} reads back the specifications {created}, not the"
                f" planned {wanted} (each {{name, type, rule}})"
            )
        table["units"][planned.unit_id]["specs"] = created
    return table


def recheck_handle_table(
    table: Mapping[str, Any],
    reading: CaseReading,
    *,
    specs: Mapping[str, Mapping[str, str]] | None = None,
) -> list[str]:
    """Check a stored handle table against a fresh :func:`read_case`, for run 3's
    caller after it reopens the completed case (point 11): every name must be read back
    exactly, and every operation's TypeName must equal its ``type``. ``specs`` maps a
    column's IR id to its specifications as :func:`read_column_specs` reads them (name
    to TypeName); without it the columns' ``specs`` are not checked. Returns the
    problems found; an empty list means the table holds."""
    problems: list[str] = []
    ops = reading.operations
    materials, energies = set(reading.material_streams), set(reading.energy_streams)

    def operation(key: str, name: str, type_: str) -> None:
        if name not in ops:
            problems.append(f"{key}: the operation {name!r} is not read back")
        elif ops[name].type != type_:
            problems.append(
                f"{key}: {name!r} reads back as TypeName {ops[name].type!r}, not {type_!r}"
            )

    def material(key: str, name: str) -> None:
        if name not in materials:
            problems.append(f"{key}: the stream {name!r} is not read back")

    for key, entry in table.get("units", {}).items():
        where = f"units.{key}"
        if "objects" in entry:
            for obj in entry["objects"]:
                operation(where, obj["hysys_name"], obj["type"])
            for stream in entry.get("internal_streams", ()):
                material(where, stream["hysys_name"])
            continue
        operation(where, entry["hysys_name"], entry["type"])
        for outlet in entry.get("added_outlets", ()):
            material(where, outlet["hysys_name"])
        if "tear_stream" in entry:  # a Recycle D0 inserted (an IR unit holds none)
            material(where, entry["inlet"])
            material(where, entry["estimate"]["hysys_name"])
        if specs is not None and "specs" in entry:
            read = specs.get(key, {})
            for spec in entry["specs"]:
                if read.get(spec["name"]) != spec["type"]:
                    problems.append(
                        f"{where}: the specification {spec['name']!r} reads back as"
                        f" {read.get(spec['name'])!r}, not {spec['type']!r}"
                    )
    for key, entry in table.get("streams", {}).items():
        material(f"streams.{key}", entry["hysys_name"])
    for key, entry in table.get("energy_streams", {}).items():
        if entry["hysys_name"] not in energies:
            problems.append(
                f"energy_streams.{key}: the energy stream {entry['hysys_name']!r} is not"
                " read back"
            )
    return problems


def read_column_specs(session: HysysSession, column: str) -> dict[str, str]:
    """A column's specifications as read back, name to TypeName, for
    :func:`recheck_handle_table` after a reopen: ``Specifications.Item(name).TypeName``,
    recorded for five P2 specifications (journal line 11) and all seven T-101
    specifications at R4 reopening (journal line 40). R4 lines 394-406 show
    the later held named lookups and IsActive writes."""
    case = _open_case(session)
    collection = case.Flowsheet.Operations.Item(column).ColumnFlowsheet.Specifications
    return {name: str(collection.Item(name).TypeName) for name in _names(collection)}


# -- the basis change -----------------------------------------------------------------


def _attempt(call: Callable[[], Any]) -> str:
    try:
        call()
    except Exception as error:  # noqa: BLE001 - recorded; the read-back decides
        return f"{type(error).__name__}: {error}"
    return "ok"


def _package_write_outcome(
    before: str, package: str, write: str | None, after: str
) -> str | None:
    """The package write in plain words, for the record beside its raw result
    ``writes["package"]`` when that result is an error text (the advising session's
    ruling of 3 Dec 2026, 09:25 UTC); None when the write returned ``ok`` or none is
    recorded, so such a record stays as it was.

    On machine A, HYSYS refuses a write of the name the package already holds
    (``com_error`` -2147352567 with the inner code -2147024809, E_INVALIDARG), so a
    passed record held an error text there. The read-back decides, not the write.
    The words are read from the record's own values only."""
    if write is None or write == "ok":
        return None
    if after != package:
        return (
            f"The write of {package} raised; its error is kept in writes.package. The"
            f" package reads back {after}, not the choice ({package}): the basis"
            " change is the error exit."
        )
    if before == package:
        return (
            f"The package was already {package}. HYSYS refused the write of the same"
            " name; its error is kept in writes.package. The read-back equals the"
            f" choice ({package}), and the read-back decides."
        )
    return (
        f"The write of {package} raised; its error is kept in writes.package. The"
        f" package reads back {package}, the choice, and the read-back decides."
    )


@dataclass(frozen=True)
class BasisChange:
    """What the one basis change wrote and what it read back.

    ``reaction_sets`` holds the sets read before the switch (empty, or D0 would have
    stopped). ``writes`` maps ``add:<species>``, ``remove:<species>`` and
    ``package`` to ``ok`` or the error the call raised. When ``writes["package"]``
    is an error text, the record adds ``package_write_outcome`` beside ``writes``:
    the package write in plain words (:func:`_package_write_outcome`); ``writes``
    keeps the raw result, and a record whose package write returned ``ok`` is
    unchanged."""

    names_before: tuple[str, ...]
    package_before: str
    reaction_sets: tuple[str, ...]
    package: str
    writes: Mapping[str, str]
    names_after: tuple[str, ...]
    package_after: str

    def record(self) -> dict[str, Any]:
        record: dict[str, Any] = {
            "components_before": list(self.names_before),
            "package_before": self.package_before,
            "reaction_sets": list(self.reaction_sets),
            "package_written": self.package,
            "writes": dict(self.writes),
        }
        outcome = _package_write_outcome(
            self.package_before,
            self.package,
            self.writes.get("package"),
            self.package_after,
        )
        if outcome is not None:  # beside the error text it explains
            record["package_write_outcome"] = outcome
        record["components_after"] = list(self.names_after)
        record["package_after"] = self.package_after
        return record


@dataclass(frozen=True)
class BasisResult:
    """The basis change and P3 on its read-back.

    ``added`` maps each species added to its stored name. ``component_order`` is
    the package's order of the required species; it is None when P3 failed, which
    is stop (b)."""

    change: BasisChange
    sets: ComponentSets
    species: Check
    added: Mapping[str, str]
    component_order: tuple[str, ...] | None


def _positive_seconds(name: str, value: Any) -> None:
    number = isinstance(value, (int, float)) and not isinstance(value, bool)
    if not number or not math.isfinite(value) or value <= 0:
        raise ValueError(f"{name} must be a positive number of seconds, not {value!r}")


def _reaction_sets(fluid: Any) -> tuple[str, ...]:
    """``pkg.ReactionPackage.ReactionSets.Names``. A read that raises is the error
    exit, with the error as its record (orch_decisions_a_p16.md, point 6)."""
    try:
        return tuple(_names(fluid.ReactionPackage.ReactionSets))
    except Exception as error:  # noqa: BLE001 - the record of the error exit
        raise CompletionError(
            "the reaction sets of the fluid package could not be read before the"
            f" switch ({type(error).__name__}: {error})"
        ) from error


def change_basis(
    session: HysysSession,
    *,
    required: Sequence[str],
    package: str,
    change_timeout_s: float,
    release_timeout_s: float,
    log: Log | None = None,
) -> BasisResult:
    """Point 4 of the brief, with the orchestrator's point 6 of 2026-11-28
    (``orch_decisions_a_p16.md``, decided in auto mode, for Haochen's
    confirmation).

    1. Check both timeouts. A bad timeout is refused before anything is read or
       written.
    2. Under ``session.deadline(change_timeout_s)``, the whole basis change. Run 1a
       found that the write of the package name, not only the release, can wait
       on HYSYS (a message box on an invisible HYSYS: facts file section 19). It
       runs in this order:
       - read the package's components, its property package and its reaction
         sets (``ReactionPackage.ReactionSets.Names``). A set attached, or a read
         that raises, is the error exit before anything is written (B1 of the
         stage-1 review; D0 detaches nothing, point 6 (4)). So is a bad list of
         species;
       - hold the solver, then ``StartBasisChange``;
       - add the species ``required`` lacks, then remove the ones it does not name
         (W16.3, :func:`~sketch2sim.optim.completion.component_sets`; probe 11's
         order);
       - write ``PropertyPackageName = package`` every time (decision 15 (5));
       - ``EndBasisChange``, in a ``finally``;
       - read the components and the property package back.
    3. Release the solver under ``session.deadline(release_timeout_s)``.

    ``required`` and ``package`` are plain values from the design basis. Both
    timeouts come from the run plan and have no default.

    An Add, a Remove or the package write that raises is recorded, not raised;
    the read-back decides. After the release:

    - a package that reads back other than ``package``, or a species still in it
      that should have been removed, raises :class:`CompletionError` (the error
      exit);
    - a species that was not added fails P3 (stop (b));
    - otherwise ``component_order`` follows the read-back.

    A deadline that expires ends the session's HYSYS (``SessionTimeout``). Any
    other error propagates with the solver still held; the error exit ends HYSYS.
    Each write is verified on its own. Together, on the unsolved build, they are a
    first execution, and so is the read of the reaction sets on a package with
    none.

    ``log`` (stage 2, the general rule of ``orch_decisions_b_stage2.md``) receives
    each read and each write's result as soon as it returns, so a deadline that
    ends a later call loses none of them."""
    _positive_seconds("change_timeout_s", change_timeout_s)
    _positive_seconds("release_timeout_s", release_timeout_s)
    case = _open_case(session)
    note = note_taker(log, "d0.basis_change")
    writes: dict[str, str] = {}

    def write(key: str, call: Callable[[], Any]) -> None:
        writes[key] = _attempt(call)
        note(call=key, result=writes[key])

    with session.deadline(change_timeout_s):
        manager = case.BasisManager
        fluid = manager.FluidPackages.Item(0)
        before = tuple(_names(fluid.Components))
        note(read="components_before", components=list(before))
        package_before = str(fluid.PropertyPackageName)
        note(read="package_before", package=package_before)
        sets = component_sets(required, before)  # refuses before anything is written
        attached = _reaction_sets(fluid)
        note(read="reaction_sets", sets=list(attached))
        if attached:
            raise CompletionError(
                f"the fluid package holds the reaction sets {list(attached)}: HYSYS"
                " would detach them behind a message box at the switch of the"
                " property package (run 1a, facts file section 19), and D0 detaches"
                " nothing (orch_decisions_a_p16.md, point 6)"
            )
        session.hold()
        note(call="hold", result="ok")
        manager.StartBasisChange()
        note(call="StartBasisChange", result="ok")
        try:
            for species in sets.add:
                write(f"add:{species}", lambda s=species: fluid.Components.Add(s))
            for species in sets.remove:
                write(f"remove:{species}", lambda s=species: fluid.Components.Remove(s))
            write("package", lambda: setattr(fluid, "PropertyPackageName", package))
        finally:
            manager.EndBasisChange()
            note(call="EndBasisChange", result="returned")
        after = tuple(_names(fluid.Components))
        note(read="components_after", components=list(after))
        package_after = str(fluid.PropertyPackageName)
        note(read="package_after", package=package_after)
    with session.deadline(release_timeout_s):
        session.release()
    note(call="release", result="ok")
    change = BasisChange(
        before, package_before, attached, package, writes, after, package_after
    )
    if package_after != package:
        raise CompletionError(
            f"the property package reads back {package_after!r} after {package!r}"
            f" was written (the write: {writes['package']})"
        )
    kept = {s: writes[f"remove:{s}"] for s in sets.remove if s in after}
    if kept:
        raise CompletionError(
            f"{sorted(kept)} are still in the package after their removal: {kept}"
        )
    species, added = check_species(sets, before, after)
    order = tuple(component_order(after, required)) if species.passed else None
    return BasisResult(change, sets, species, added, order)


# -- stage 2: the boundaries between D0 and D1 ------------------------------------------
#
# Three choices sit where the approved texts disagree (orch_decisions_b_stage2.md, points
# 1 to 3, decided in auto mode). The orchestrator put them to Haochen, who answered "Yes
# happy with the 1 and 2" (2026-11-28) without reading the 17 answers one by one: they
# stay for his confirmation. Each is one named function, so that the split is read in one
# place (moving the tear estimates' writes takes more: see d0_estimate_writes).


def d0_estimate_writes(planned: PlannedRecycle) -> tuple[tuple[str, float, str], ...]:
    """Point 1: the values D0 writes on a tear's estimate stream, as ``(member, value,
    unit)`` for ``member.SetValue(value, unit)``: none. D1 writes the estimate's
    temperature, pressure, flow and composition (plan section 5, row D1: "tear estimates
    written on the Recycle product streams"; MANIFEST_SCHEMAS.md section 2), taking the
    values from ``d0_record.json`` ``completion.tears`` and the stream's name from the
    handle table (``units.<recycle_unit>.estimate.hysys_name``). D0 leaves both estimate
    streams empty, with ``IsIgnored`` True on both Recycles, and writes no cap and no
    sensitivity. Moving these writes to D0 would take more than this function: the
    composition is written by ``ComponentMolarFraction.SetValues`` in the package's
    order, which this form cannot express, and :class:`PlannedRecycle` holds no estimate
    values."""
    return ()


def d0_tags(build: CompletionBuild) -> tuple[PlannedEnergy, ...]:
    """Point 3: the energy streams D0 tags: the ones it creates (plan section 5, row D0:
    "creates and attaches energy streams ... and tags their utility"). D1 tags the
    column's Q-Condenser and Q-Reboiler, which come with the column template
    (MANIFEST_SCHEMAS.md section 2: D1 "writes unit specs and utility tags"). Of these,
    :func:`tag_energy_streams` skips a unit whose utility needs no tag."""
    return build.energy


def d0_resized_columns(build: CompletionBuild) -> tuple[PlannedColumn, ...]:
    """Point 2: the columns whose stage count D0 writes and whose feed D0 re-creates
    (:func:`resize_column`): every column of the build (plan section 8, the M1 cell:
    "feed re-creation"). D1 writes the beds' segment count and the columns' stage
    pressures, with the goals; D1 or G3 can call :func:`resize_column` later for a stage
    count of their own (M1_RUN_PLAN.md section 4)."""
    return build.columns


# -- stage 2: the write side ------------------------------------------------------------
#
# Every block runs under its own deadline of HysysSession, whose timeout is a required
# argument with no default, and logs each call's result as soon as it returns. A call
# that raises is the error exit at once (point 16): it is logged after every earlier
# result, and its error propagates with the solver as it was (held, in the structural
# block): no release, no Close, no save. The driver ends the session's HYSYS.

IDLE_POLL_S = 0.25
"""How often the release's wait reads ``Solver.IsSolving`` (point 6, step 5). The wait is
bounded by the release's deadline and, should the deadline's kill fail, by its own clock
over the same seconds (:data:`_clock`)."""

UNKNOWN = -32767.0
"""HYSYS's value of an unknown real variable (AGENTS.md section 5): a stage pressure that
reads it is recorded as null."""

TAG_WRITTEN, TAG_SKIPPED = "written", "skipped"
"""The outcome of each unit in ``d0_record.json`` ``tags``: its tag written and read back,
or skipped because its utility needs no tag (``needs_tag`` False: Electricity), as the
orchestrator decided in auto mode on 2026-11-28, for Haochen's confirmation."""

_sleep = time.sleep
"""The release's pause between two reads of ``IsSolving``; a test replaces it."""

_clock = time.monotonic
"""The release's own clock for its wait (review of task 2, F4); a test replaces it."""


def _plain(value: Any) -> Any:
    if value is None or isinstance(value, (bool, int, float, str)):
        return value
    if isinstance(value, (list, tuple)):
        return [_plain(v) for v in value]
    if isinstance(value, Mapping):
        return {str(k): _plain(v) for k, v in value.items()}
    if isinstance(value, OperationReading):
        return _plain(value.data())
    return repr(value)


def _logged(event: str, log: Log | None) -> tuple[Callable, Callable]:
    """``call(label, fn)`` and ``read(label, fn)``: run one COM call or read, log its
    result as soon as it returns (``{call, result}`` or ``{read, value}``, as
    :func:`change_basis` logs), and let an error propagate once it is logged (point
    16)."""
    note = note_taker(log, event)

    def run(key: str, label: str, fn: Callable[[], Any]) -> Any:
        try:
            value = fn()
        except Exception as error:
            note(**{key: label}, result=f"raised {type(error).__name__}: {error}")
            raise
        if key == "call":
            note(call=label, result="ok")
        else:
            note(read=label, value=_plain(value))
        return value

    def call(label: str, fn: Callable[[], Any]) -> Any:
        return run("call", label, fn)

    def read(label: str, fn: Callable[[], Any]) -> Any:
        return run("read", label, fn)

    return call, read


def _single_port(type_: str, side: str) -> str:
    ports = list(PORTS.get(type_, {}).get(side, ()))
    if len(ports) != 1:
        raise CompletionError(
            f"D0 creates no {type_}: its {side} side has the ports {ports}, not one"
        )
    return ports[0]


def _is_true(value: Any) -> bool:
    return value is True or (type(value) is int and value == 1)


def build_structure(
    session: HysysSession,
    plan: CompletionPlan,
    build: CompletionBuild,
    *,
    timeout_s: float,
    log: Log | None,
) -> None:
    """Point 6, step 4: the one structural hold, under one deadline, with
    ``session.hold()`` (never ``session.holding()``, which releases on a raise).

    In probe 11's order (``hysys_cs4_oracle.py`` lines 516 to 550, phase A):

    1. the removals of every substitution: their operations, then their material
       streams, then their energy streams (probe 11's ``A.removed``);
    2. each substitution's internal streams, then its objects, each added and attached
       port by port (H-101's heater; R-101's bed 1, quench mixer and bed 2, as probe 14's
       part 5 without its reaction set and geometry);
    3. the energy streams, each created and attached to its unit;
    4. the added outlets (V-101 Vent), each stream created and put on its port;
    5. the Recycles in the block's order (point 1): the estimate stream takes the tear's
       place on its destination's port, by a put on a single port or by ``Feeds.Remove``
       then ``Feeds.Add`` on a collection, and stays empty (:func:`d0_estimate_writes`);
    6. ``IsIgnored = True`` on each Recycle, read back; any other read is the error
       exit.

    No tag and no specification. The solver is still held when the block returns:
    :func:`release_structure` releases it. Every object's ports, and the number of
    streams on each single port, are checked before the hold, so an object D0 cannot
    attach is refused before any write."""
    _positive_seconds("timeout_s", timeout_s)
    case = _open_case(session)
    ports: dict[tuple[str, str], tuple[str, str]] = {}
    for sub in plan.substitutions:
        for obj in sub.objects:
            inlet, outlet = _single_port(obj.type, "in"), _single_port(obj.type, "out")
            for port, held in ((inlet, obj.feeds), (outlet, obj.products)):
                if port not in COLLECTION_PORTS and len(held) != 1:
                    raise CompletionError(
                        f"{obj.hysys_name}.{port} holds one stream, not {list(held)}"
                    )
            ports[(sub.unit_id, obj.hysys_name)] = (inlet, outlet)
    call, read = _logged("d0.structure", log)
    with session.deadline(timeout_s):
        call("hold", session.hold)
        flowsheet = call("Flowsheet", lambda: case.Flowsheet)
        ops = call("Flowsheet.Operations", lambda: flowsheet.Operations)
        streams = call("Flowsheet.MaterialStreams", lambda: flowsheet.MaterialStreams)
        energy = call("Flowsheet.EnergyStreams", lambda: flowsheet.EnergyStreams)

        def stream(name: str) -> Any:
            return call(f"MaterialStreams.Item({name!r})", lambda: streams.Item(name))

        def attach(op: Any, label: str, port: str, held: Sequence[Any]) -> None:
            if port in COLLECTION_PORTS:
                for item in held:
                    call(f"{label}.{port}.Add", lambda s=item: getattr(op, port).Add(s))
                return
            (single,) = held  # one stream: checked before the hold
            call(f"{label}.{port}", lambda: setattr(op, port, single))

        for sub in plan.substitutions:
            for name in sub.remove_operations:
                call(f"Operations.Remove({name!r})", lambda n=name: ops.Remove(n))
        for sub in plan.substitutions:
            for name in sub.remove_streams:
                call(
                    f"MaterialStreams.Remove({name!r})",
                    lambda n=name: streams.Remove(n),
                )
        for sub in plan.substitutions:
            for name in sub.remove_energy_streams:
                call(f"EnergyStreams.Remove({name!r})", lambda n=name: energy.Remove(n))
        for sub in plan.substitutions:
            created: dict[str, Any] = {}
            for _, name in sub.internal_streams:
                created[name] = call(
                    f"MaterialStreams.Add({name!r})", lambda n=name: streams.Add(n)
                )
            for obj in sub.objects:
                op = call(
                    f"Operations.Add({obj.hysys_name!r}, {obj.type!r})",
                    lambda o=obj: ops.Add(o.hysys_name, o.type),
                )
                inlet, outlet = ports[(sub.unit_id, obj.hysys_name)]
                for port, names in ((inlet, obj.feeds), (outlet, obj.products)):
                    held = [created[n] if n in created else stream(n) for n in names]
                    attach(op, obj.hysys_name, port, held)
        for planned in build.energy:
            op = call(
                f"Operations.Item({planned.operation!r})",
                lambda p=planned: ops.Item(p.operation),
            )
            new = call(
                f"EnergyStreams.Add({planned.hysys_name!r})",
                lambda p=planned: energy.Add(p.hysys_name),
            )
            call(
                f"{planned.operation}.EnergyStream",
                lambda: setattr(op, "EnergyStream", new),
            )
        for outlet in plan.outlets:
            op = call(
                f"Operations.Item({outlet.unit_name!r})",
                lambda o=outlet: ops.Item(o.unit_name),
            )
            new = call(
                f"MaterialStreams.Add({outlet.hysys_name!r})",
                lambda o=outlet: streams.Add(o.hysys_name),
            )
            call(
                f"{outlet.unit_name}.{outlet.port}",
                lambda o=outlet: setattr(op, o.port, new),
            )
        for planned in build.recycles:
            dest = call(
                f"Operations.Item({planned.destination!r})",
                lambda p=planned: ops.Item(p.destination),
            )
            label = f"{planned.destination}.{planned.port}"
            if planned.collection:
                tear = stream(planned.tear)
                call(
                    f"{label}.Remove({planned.tear!r})",
                    lambda p=planned: getattr(dest, p.port).Remove(tear),
                )
            estimate = call(
                f"MaterialStreams.Add({planned.estimate!r})",
                lambda p=planned: streams.Add(p.estimate),
            )
            for member, value, unit in d0_estimate_writes(planned):  # none (point 1)
                call(
                    f"{planned.estimate}.{member}.SetValue({value!r}, {unit!r})",
                    lambda m=member, v=value, u=unit: getattr(estimate, m).SetValue(
                        v, u
                    ),
                )
            if planned.collection:
                call(
                    f"{label}.Add({planned.estimate!r})",
                    lambda p=planned: getattr(dest, p.port).Add(estimate),
                )
            else:
                call(label, lambda p=planned: setattr(dest, p.port, estimate))
            recycle = call(
                f"Operations.Add({planned.recycle_unit!r}, 'recycle')",
                lambda p=planned: ops.Add(p.recycle_unit, "recycle"),
            )
            tear = stream(planned.tear)
            call(
                f"{planned.recycle_unit}.FeedStream",
                lambda: setattr(recycle, "FeedStream", tear),
            )
            call(
                f"{planned.recycle_unit}.ProductStream",
                lambda: setattr(recycle, "ProductStream", estimate),
            )
        for planned in build.recycles:
            recycle = call(
                f"Operations.Item({planned.recycle_unit!r})",
                lambda p=planned: ops.Item(p.recycle_unit),
            )
            call(
                f"{planned.recycle_unit}.IsIgnored = True",
                lambda: setattr(recycle, "IsIgnored", True),
            )
            back = read(f"{planned.recycle_unit}.IsIgnored", lambda: recycle.IsIgnored)
            if not _is_true(back):
                raise CompletionError(
                    f"{planned.recycle_unit!r} reads back IsIgnored {back!r} after True"
                    " was written (point 1)"
                )


def release_structure(
    session: HysysSession,
    build: CompletionBuild,
    *,
    timeout_s: float,
    log: Log | None,
) -> dict[str, Any]:
    """Point 6, step 5: release the solver under its own deadline, wait until
    ``Solver.IsSolving`` reads False, then read each Recycle's ``RecycleConvergence`` and
    ``IsIgnored`` (2, Ignored, with ``IsIgnored`` True: verified, P11). Returns
    ``d0_record.json``'s ``recycles``. A Recycle that no longer reads ``IsIgnored`` True
    is the error exit: D0 leaves both ignored (point 1); its ``RecycleConvergence`` is
    recorded as read. The release of the completed, unspecified case on SRK is a first
    execution. The wait ends at the deadline; should the deadline's kill fail, its own
    clock ends it after the same seconds with :class:`CompletionError`, so the block
    always ends (the session then reports the process it could not end)."""
    _positive_seconds("timeout_s", timeout_s)
    case = _open_case(session)
    call, read = _logged("d0.release", log)
    recycles: dict[str, Any] = {}
    with session.deadline(timeout_s):
        call("release", session.release)
        solver = call("Solver", lambda: case.Solver)
        end = _clock() + timeout_s
        while read("Solver.IsSolving", lambda: bool(solver.IsSolving)):
            if _clock() >= end:
                raise CompletionError(
                    f"Solver.IsSolving still reads True {timeout_s} s after the release"
                )
            _sleep(IDLE_POLL_S)
        flowsheet = call("Flowsheet", lambda: case.Flowsheet)
        ops = call("Flowsheet.Operations", lambda: flowsheet.Operations)
        for planned in build.recycles:
            op = call(
                f"Operations.Item({planned.recycle_unit!r})",
                lambda p=planned: ops.Item(p.recycle_unit),
            )
            convergence = read(
                f"{planned.recycle_unit}.RecycleConvergence",
                lambda: int(op.RecycleConvergence),
            )
            ignored = read(f"{planned.recycle_unit}.IsIgnored", lambda: op.IsIgnored)
            recycles[planned.recycle_unit] = {
                "hysys_name": planned.recycle_unit,
                "recycle_convergence": convergence,
                "is_ignored": _plain(ignored),
            }
    wrong = {
        n: r["is_ignored"] for n, r in recycles.items() if not _is_true(r["is_ignored"])
    }
    if wrong:
        raise CompletionError(
            f"after the release the Recycles {sorted(wrong)} read IsIgnored {wrong}: D0"
            " leaves both ignored (point 1)"
        )
    for record in recycles.values():  # a JSON true, as session F2's reader takes it
        record["is_ignored"] = True
    return recycles


def tag_energy_streams(
    session: HysysSession,
    build: CompletionBuild,
    *,
    timeout_s: float,
    log: Log | None,
) -> dict[str, Any]:
    """Point 6, step 6, with the solver free and under its own deadline: each energy
    stream of :func:`d0_tags` whose utility needs a tag is tagged with
    ``SetUtilityTagName(<its HYSYS tag>)`` and read back with ``GetUtilityTagName``
    (verified only with "LP Steam" on a column's internal Q-Reboiler, P2: each cs4 tag on
    a main-flowsheet stream is a first execution); a tag that reads back otherwise is the
    error exit. A unit whose utility needs no tag (``needs_tag``
    False) gets no COM call and is recorded as skipped. Returns ``d0_record.json``'s
    ``tags``, by IR unit id: ``{hysys_name, utility, hysys_utility_tag, needs_tag,
    outcome, read_back}``, ``outcome`` :data:`TAG_WRITTEN` or :data:`TAG_SKIPPED`."""
    _positive_seconds("timeout_s", timeout_s)
    case = _open_case(session)
    call, read = _logged("d0.tags", log)
    note = note_taker(log, "d0.tags")
    tags: dict[str, Any] = {}
    with session.deadline(timeout_s):
        flowsheet = call("Flowsheet", lambda: case.Flowsheet)
        energy = call("Flowsheet.EnergyStreams", lambda: flowsheet.EnergyStreams)
        for planned in d0_tags(build):
            entry = {
                "hysys_name": planned.hysys_name,
                "utility": planned.utility,
                "hysys_utility_tag": planned.tag,
                "needs_tag": planned.needs_tag,
            }
            if not planned.needs_tag:
                tags[planned.unit_id] = {
                    **entry,
                    "outcome": TAG_SKIPPED,
                    "read_back": None,
                }
                note(skipped=planned.hysys_name, utility=planned.utility)
                continue
            stream = call(
                f"EnergyStreams.Item({planned.hysys_name!r})",
                lambda p=planned: energy.Item(p.hysys_name),
            )
            call(
                f"{planned.hysys_name}.SetUtilityTagName({planned.tag!r})",
                lambda p=planned: stream.SetUtilityTagName(p.tag),
            )
            back = read(
                f"{planned.hysys_name}.GetUtilityTagName",
                lambda: str(stream.GetUtilityTagName()),
            )
            tags[planned.unit_id] = {**entry, "outcome": TAG_WRITTEN, "read_back": back}
            if back != planned.tag:
                raise CompletionError(
                    f"{planned.hysys_name!r} reads back the utility tag {back!r} after"
                    f" {planned.tag!r} was written (point 3)"
                )
    return tags


def _pressure(value: Any) -> float | None:
    number = float(value)
    return None if not math.isfinite(number) or number <= UNKNOWN + 1.0 else number


def resize_column(
    session: HysysSession,
    *,
    column: str,
    tray_section: str,
    stages: int,
    feed: str,
    feed_stage: int,
    feeder: str | None,
    feeder_port: str | None,
    timeout_s: float,
    log: Log | None,
) -> dict[str, Any]:
    """Point 2, as one named function D1 or G3 can call later: with the solver free and
    under its own deadline, write a column's stage count, delete its feed and add it
    again at ``feed_stage``, put the feed back on its source's port, and read back the
    stage count, the feed stages, the column's feeds and both stage pressures. Probe 11's
    phase-A order (``hysys_cs4_oracle.py`` lines 553 to 567), without its held write;
    no stage pressure and no iteration cap is written. A stage count, feed stages or
    feeds that read back otherwise are the error exit; the stage count is checked right
    after its write, before the feed is deleted. Returns ``d0_record.json``'s ``columns``
    entry; a stage pressure that reads unknown (or not a finite number) is null.

    A feed of the flowsheet, which no unit produces, has ``feeder`` and
    ``feeder_port`` None: nothing is put back, and the stream that ``AddFeedStream``
    makes under the same name stays a feed of the flowsheet (probe 8,
    ``feed_stage.move``: the delete removed the feed's main-flowsheet stream and the
    add made it again under its name, with no suffix). A source given without its port,
    or a port without its source, is refused before any write.

    For a later caller (D1 or G3): it neither holds the solver nor waits for quiescence
    after the stage count's write (plan section 7.1 re-creates the feed under the hold,
    which this function refuses); a caller that needs either adds it around the call."""
    _positive_seconds("timeout_s", timeout_s)
    if (feeder is None) != (feeder_port is None):
        raise CompletionError(
            f"{column!r}: the feed's source {feeder!r} and its port {feeder_port!r} are"
            " given together, or both None for a feed of the flowsheet"
        )
    case = _open_case(session)
    if session.held:
        raise CompletionError(
            "a stage count is written with the solver running: under the hold the"
            " write is dropped (registry tray_section.NumberOfTrays.put.4)"
        )
    call, read = _logged("d0.column", log)
    with session.deadline(timeout_s):
        main = call("Flowsheet", lambda: case.Flowsheet)
        ops = call("Flowsheet.Operations", lambda: main.Operations)
        streams = call("Flowsheet.MaterialStreams", lambda: main.MaterialStreams)
        col = call(f"Operations.Item({column!r})", lambda: ops.Item(column))
        flowsheet = call(f"{column}.ColumnFlowsheet", lambda: col.ColumnFlowsheet)
        tray = call(
            f"ColumnFlowsheet.Operations.Item({tray_section!r})",
            lambda: flowsheet.Operations.Item(tray_section),
        )
        record: dict[str, Any] = {"hysys_name": column, "tray_section": tray_section}
        record["trays_before"] = read("NumberOfTrays", lambda: int(tray.NumberOfTrays))
        record["feed_stages_before"] = read(
            "FeedStages", lambda: _names(tray.FeedStages)
        )
        call(
            f"NumberOfTrays = {stages}", lambda: setattr(tray, "NumberOfTrays", stages)
        )
        record["trays_after_resize"] = read(
            "NumberOfTrays", lambda: int(tray.NumberOfTrays)
        )
        if record["trays_after_resize"] != stages:  # before the feed is deleted
            raise CompletionError(
                f"{column!r} reads back {record['trays_after_resize']} trays after"
                f" {stages} were written (point 2; under the hold the write is dropped,"
                " registry tray_section.NumberOfTrays.put.4)"
            )
        record["feed_stages_after_resize"] = read(
            "FeedStages", lambda: _names(tray.FeedStages)
        )
        old = call(
            f"ColumnFlowsheet.FeedStreams.Item({feed!r})",
            lambda: flowsheet.FeedStreams.Item(feed),
        )
        call(f"DeleteFeedStream({feed!r})", lambda: tray.DeleteFeedStream(old))
        call(
            f"AddFeedStream({feed!r}, {feed_stage}, False)",
            lambda: tray.AddFeedStream(feed, feed_stage, False),
        )
        if feeder is not None:  # a feed of the flowsheet stays one: nothing put back
            source = call(f"Operations.Item({feeder!r})", lambda: ops.Item(feeder))
            new = call(f"MaterialStreams.Item({feed!r})", lambda: streams.Item(feed))
            call(f"{feeder}.{feeder_port}", lambda: setattr(source, feeder_port, new))
        record["feed"], record["feed_stage"] = feed, feed_stage
        record["trays"] = read("NumberOfTrays", lambda: int(tray.NumberOfTrays))
        record["feed_stages"] = read("FeedStages", lambda: _names(tray.FeedStages))
        record["attached_feeds"] = read(
            f"{column}.AttachedFeeds", lambda: _names(col.AttachedFeeds)
        )
        record["top_kPa"] = read(
            "TopStagePressure", lambda: _pressure(tray.TopStagePressure.GetValue("kPa"))
        )
        record["bottom_kPa"] = read(
            "BottomStagePressure",
            lambda: _pressure(tray.BottomStagePressure.GetValue("kPa")),
        )
    expected = {
        "trays": stages,
        "feed_stages": [f"{feed_stage}__{tray_section}"],
        "attached_feeds": [feed],
    }
    wrong = {k: record[k] for k, v in expected.items() if record[k] != v}
    if wrong:
        raise CompletionError(
            f"{column!r} reads back {wrong} after the resize, where D0 wrote {expected}"
            " (point 2)"
        )
    return record


def create_column_specs(
    session: HysysSession,
    planned: PlannedColumn,
    component_order: Sequence[str],
    *,
    timeout_s: float,
    log: Log | None,
) -> tuple[list[dict[str, str]], list[dict[str, Any]]]:
    """Point 6, step 8, with the solver free and under its own deadline: each of a
    column's specifications of point 13 created (``Specifications.Add``), given its
    component as the package stores it (``IncludedComponents.Add``, the name from
    ``component_order``), bound to its draw through the column-internal copy
    (``cf.MaterialStreams.Item``, then ``SpecifiedDraw``), then made inactive
    (``IsActive = False``), each read back: the name among ``Specifications.Names``, its
    ``TypeName`` (R2), ``IncludedComponents.Names`` (P8, R2), ``SpecifiedDraw.name``,
    and its absence from ``ActiveSpecifications.Names`` (verified, P2; the registry's
    ``IsActive.get`` is type library only). No goal is written: D1 writes the goals and
    activates the specifications (point 4). A name the column holds already, or a
    read-back that differs, is the error exit. Returns the handles (``{name, type,
    rule}``, for ``units.<column>.specs``) and ``d0_record.json``'s read-backs."""
    _positive_seconds("timeout_s", timeout_s)
    case = _open_case(session)
    if session.held:
        raise CompletionError("the specifications are created with the solver free")
    stored: dict[str, str] = {}
    for spec in planned.specs:
        present = component_sets([spec.component], component_order).present
        if spec.component not in present:
            raise CompletionError(
                f"{spec.component!r} of {spec.name!r} is not among the package's"
                f" components {list(component_order)}"
            )
        stored[spec.name] = present[spec.component]
    call, read = _logged("d0.specs", log)
    handles: list[dict[str, str]] = []
    records: list[dict[str, Any]] = []
    with session.deadline(timeout_s):
        main = call("Flowsheet", lambda: case.Flowsheet)
        ops = call("Flowsheet.Operations", lambda: main.Operations)
        col = call(
            f"Operations.Item({planned.hysys_name!r})",
            lambda: ops.Item(planned.hysys_name),
        )
        flowsheet = call(
            f"{planned.hysys_name}.ColumnFlowsheet", lambda: col.ColumnFlowsheet
        )
        specs = call("Specifications", lambda: flowsheet.Specifications)
        held = read("Specifications.Names", lambda: _names(specs))
        for spec in planned.specs:
            if spec.name.casefold() in {n.casefold() for n in held}:
                raise CompletionError(
                    f"{planned.hysys_name!r} holds a specification named {spec.name!r}"
                    " already"
                )
            component = stored[spec.name]
            sp = call(
                f"Specifications.Add({spec.name!r}, {spec.type!r})",
                lambda s=spec: specs.Add(s.name, s.type),
            )
            held = read("Specifications.Names", lambda: _names(specs))
            match = resolve_name(spec.name, held, rules=OPERATION_RULES)
            type_name = read(f"{spec.name}.TypeName", lambda: str(sp.TypeName))
            call(
                f"{spec.name}.IncludedComponents.Add({component!r})",
                lambda: sp.IncludedComponents.Add(component),
            )
            included = read(
                f"{spec.name}.IncludedComponents.Names",
                lambda: _names(sp.IncludedComponents),
            )
            draw = call(
                f"ColumnFlowsheet.MaterialStreams.Item({spec.draw!r})",
                lambda s=spec: flowsheet.MaterialStreams.Item(s.draw),
            )
            call(
                f"{spec.name}.SpecifiedDraw", lambda: setattr(sp, "SpecifiedDraw", draw)
            )
            drawn = read(
                f"{spec.name}.SpecifiedDraw.name", lambda: str(sp.SpecifiedDraw.name)
            )
            call(
                f"{spec.name}.IsActive = False",
                lambda: setattr(sp, "IsActive", False),
            )
            active = read(
                "ActiveSpecifications.Names",
                lambda: _names(flowsheet.ActiveSpecifications),
            )
            name = spec.name if match is None else match.hysys_name
            back = {
                "name": None if match is None else match.hysys_name,
                "type": type_name,
                "component": included,
                "draw": drawn,
                "active": name in active,
            }
            records.append(back)
            expected = {
                "name": name,
                "type": spec.type,
                "component": [component],
                "draw": spec.draw,
                "active": False,
            }
            wrong = {k: back[k] for k, v in expected.items() if back[k] != v}
            if wrong:
                raise CompletionError(
                    f"the specification {spec.name!r} reads back {wrong} after D0 wrote"
                    f" {expected} (point 6, step 8)"
                )
            handles.append({"name": name, "type": type_name, "rule": match.rule})
    return handles, records


# -- stage 2: the completed inventory against the plan (point 6, step 9) ---------------


def _inventory_operations(reading: CaseReading) -> dict[str, dict[str, Any]]:
    return {
        name: {
            "type": op["type"],
            "feeds": sorted(op["feeds"]),
            "products": sorted(op["products"]),
            "energy": sorted(op["energy"]),
            "ports": {p: sorted(s) for p, s in op["ports"].items()},
        }
        for name, op in structure_operations(reading).items()
    }


def planned_inventory(
    reading: CaseReading,
    plan: CompletionPlan,
    build: CompletionBuild,
    *,
    package: str,
    components: Sequence[str],
) -> dict[str, Any]:
    """The completed case as the plan says it reads (point 6, step 9): ``reading``, the
    build as read before any write, with the plan and the build applied. Every operation
    in :func:`structure_operations`' shape with each list sorted (the order in which
    HYSYS lists names is not recorded); the material and energy streams sorted;
    ``package``, the one D0 wrote; ``components``, the package's components as the basis
    change read them back. A column's feed keeps its name: D0 deletes it and adds it
    again under that name, and puts it back on its source's port; a feed of the
    flowsheet stays one."""
    operations = _inventory_operations(reading)
    for sub in plan.substitutions:
        for name in sub.remove_operations:
            del operations[name]
    removed = {s for p in plan.substitutions for s in p.remove_streams}
    removed_energy = {e for p in plan.substitutions for e in p.remove_energy_streams}
    for sub in plan.substitutions:
        for obj in sub.objects:
            ports: dict[str, list[str]] = {
                p: [] for side in PORTS[obj.type].values() for p in side
            }
            ports[_single_port(obj.type, "in")] = sorted(obj.feeds)
            ports[_single_port(obj.type, "out")] = sorted(obj.products)
            operations[obj.hysys_name] = {
                "type": obj.type,
                "feeds": sorted(obj.feeds),
                "products": sorted(obj.products),
                "energy": [],
                "ports": ports,
            }
    for outlet in plan.outlets:
        op = operations[outlet.unit_name]
        op["products"] = sorted([*op["products"], outlet.hysys_name])
        op["ports"][outlet.port] = [outlet.hysys_name]
    for planned in build.energy:
        op = operations[planned.operation]
        op["energy"] = sorted([*op["energy"], planned.hysys_name])
    for planned in build.recycles:
        op = operations[planned.destination]
        swap = {planned.tear: planned.estimate}
        op["feeds"] = sorted(swap.get(s, s) for s in op["feeds"])
        op["ports"][planned.port] = sorted(
            swap.get(s, s) for s in op["ports"][planned.port]
        )
        operations[planned.recycle_unit] = {
            "type": "recycle",
            "feeds": [planned.tear],
            "products": [planned.estimate],
            "energy": [],
            "ports": {
                "FeedStream": [planned.tear],
                "ProductStream": [planned.estimate],
            },
        }
    material = [
        *(s for s in reading.material_streams if s not in removed),
        *(s for p in plan.substitutions for _, s in p.internal_streams),
        *(o.hysys_name for o in plan.outlets),
        *(r.estimate for r in build.recycles),
    ]
    energy = [
        *(e for e in reading.energy_streams if e not in removed_energy),
        *(e.hysys_name for e in build.energy),
    ]
    return {
        "operations": operations,
        "material_streams": sorted(material),
        "energy_streams": sorted(energy),
        "property_package": package,
        "components": list(components),
    }


def inventory_diff(planned: Mapping[str, Any], reading: CaseReading) -> list[str]:
    """Every difference between the planned completed inventory
    (:func:`planned_inventory`) and the case as read back (point 6, step 9): an
    operation missing or not planned; for each operation its TypeName, feeds, products,
    energy streams and the streams on each port; the material and energy streams; the
    package; the components. An empty list means the case is the planned one."""
    have = _inventory_operations(reading)
    want = planned["operations"]
    problems = [
        f"the operation {n!r} is missing" for n in sorted(set(want) - set(have))
    ]
    problems += [
        f"the operation {n!r} is not planned" for n in sorted(set(have) - set(want))
    ]
    for name in sorted(set(want) & set(have)):
        for key in ("type", "feeds", "products", "energy", "ports"):
            if want[name][key] != have[name][key]:
                problems.append(
                    f"{name!r}: {key} reads {have[name][key]!r}, planned"
                    f" {want[name][key]!r}"
                )
    actual = {
        "material_streams": sorted(reading.material_streams),
        "energy_streams": sorted(reading.energy_streams),
        "property_package": reading.property_package,
        "components": list(reading.components),
    }
    for key, value in actual.items():
        if planned[key] != value:
            problems.append(f"{key} reads {value!r}, planned {planned[key]!r}")
    return problems


# -- the member list ------------------------------------------------------------------

VERIFIED, RECORDED, FIRST_EXECUTION = "verified", "recorded", "first_execution"


@dataclass(frozen=True)
class ComMember:
    """A COM member stage 1 uses: its id in the registry's form
    (``object.member.access``) and its status. A verified member's id is its
    registry entry. A recorded or first-execution member cites where it was seen,
    or why it has not been seen."""

    id: str
    status: str
    source: str


_MEMBER_TABLE = """
simulation_case.Flowsheet.get | verified | registry (P11; R3; facts section 25)
flowsheet.Operations.Names.get | recorded | recorded (P11; P14)
flowsheet.Operations.Item.get | recorded | recorded (P11)
unit_operation.name.get | recorded | recorded
unit_operation.TypeName.get | recorded | recorded (section 1)
unit_operation.AttachedFeeds.Names.get | recorded | registry (section 2)
unit_operation.AttachedProducts.Names.get | recorded | recorded (P11; section 2)
flowsheet.MaterialStreams.Names.get | recorded | recorded (section 7)
flowsheet.EnergyStreams.Names.get | recorded | recorded (P14)
fired_heater.RadInlet.Names.get | recorded | recorded (section 4)
fired_heater.RadOutlet.Names.get | recorded | recorded (section 4)
vessel.VapourProduct.get | recorded | recorded (P11)
vessel.LiquidProduct.get | first_execution | first execution (section 5)
conversion_reactor.VapourProduct.get | first_execution | first execution
conversion_reactor.LiquidProduct.get | recorded | recorded (P12)
column.TopVapourProduct.get | first_execution | first execution (section 3)
column.TopLiquidProduct.get | first_execution | first execution
column.TopWaterProduct.get | first_execution | first execution
column.BtmLiquidProduct.get | first_execution | first execution
material_stream.name.get | recorded | recorded
simulation_case.BasisManager.get | verified | registry (P11; R3; facts section 25)
basis_manager.FluidPackages.Item.get | verified | registry (P11; P12; P14; R3; facts section 25)
fluid_package.Components.Names.get | verified | registry
fluid_package.PropertyPackageName.get | verified | registry
fluid_package.ReactionPackage.ReactionSets.Names.get | verified | registry (P2; R2)
fluid_package.PropertyPackageName.put | verified | registry (P14; P15)
fluid_package.Components.Add.call | verified | registry
fluid_package.Components.Remove.call | verified | registry
basis_manager.StartBasisChange.call | verified | registry
basis_manager.EndBasisChange.call | verified | registry
simulation_case.Solver.get | verified | registry (P1; P2; R2)
solver.CanSolve.put | verified | registry (P14)
"""

MEMBERS: tuple[ComMember, ...] = tuple(
    ComMember(*(part.strip() for part in line.split(" | ")))
    for line in _MEMBER_TABLE.strip().splitlines()
)
"""Every COM member stage 1 uses on cs4's types, grouped by object. On other types
the read side would also get a sep3op's HeavyLiquidProduct, a heat exchanger's four
ports or a component splitter's BottomOutlets: first executions (review of stage 1,
S1)."""

_STAGE_2_TABLE = """
application.SimulationCases.Open.call | verified | registry
simulation_case.Activate.call | verified | registry
column.ColumnFlowsheet.get | verified | registry (P11; R3; facts section 25; section 3)
column_flowsheet.Specifications.get | verified | registry
column_flowsheet.Specifications.Names.get | verified | registry (P7)
flowsheet.Operations.Remove.call | verified | registry (P6; P11)
flowsheet.MaterialStreams.Remove.call | verified | registry (P11)
flowsheet.EnergyStreams.Remove.call | verified | registry (P11)
flowsheet.Operations.Add.call | verified | registry (P2; P6; P10; P11; P3; P7)
collection.Item.get | verified | registry (P11)
heater.FeedStream.put | verified | registry (P11; R2)
heater.ProductStream.put.2 | verified | registry (P11)
collection.Add.call | verified | registry (P11; P12)
pfr.Feeds.Add.call | verified | registry (P10; P11)
pfr.Product.put | verified | registry (P10; P11)
mixer.Feeds.Add.call | verified | registry (P7)
mixer.Product.put | verified | registry (P3; P7; P16; R2)
flowsheet.EnergyStreams.Add.call | verified | registry (P11; R2)
unit_operation.EnergyStream.put | verified | registry (P11)
vessel.VapourProduct.put | verified | registry (P11; R1)
compressor.FeedStream.put | verified | registry (P8; P11)
recycle.FeedStream.put | verified | registry (P7; P8; P11)
recycle.ProductStream.put.2 | verified | registry (P11)
vessel.Feeds.Remove.call | verified | registry (P8; P11)
vessel.Feeds.Add.call | verified | registry (P8; P11)
recycle.IsIgnored.put | verified | registry (P11)
recycle.IsIgnored.get | verified | registry (P11; P16; R2)
solver.IsSolving.get | verified | registry (P1; P2)
recycle.RecycleConvergence.get.2 | verified | registry (P11)
flowsheet.EnergyStreams.Item.get | verified | registry (P11; P14; R2)
energy_stream.SetUtilityTagName.call | verified | registry (P2)
energy_stream.GetUtilityTagName.call | verified | registry (P2)
column_flowsheet.Operations.Item.get | verified | registry (P2; P11)
tray_section.NumberOfTrays.get | verified | registry (P11)
tray_section.FeedStages.get | verified | registry (P2; P8; P11)
tray_section.FeedStages.Names.get | verified | registry (P8)
tray_section.NumberOfTrays.put.2 | verified | registry (P2; P11)
column_flowsheet.FeedStreams.Item.get | verified | registry (P8; P11)
tray_section.DeleteFeedStream.call | verified | registry (P8; P11)
tray_section.AddFeedStream.call | verified | registry (P8; P11)
heater.ProductStream.put.3 | verified | registry (P11)
tray_section.TopStagePressure.get | verified | registry (P2)
real_variable.GetValue.call | verified | registry (P1; P2; P4; P5)
tray_section.BottomStagePressure.get | verified | registry (P2; P12)
column_flowsheet.Specifications.Add.call | verified | registry (P7; P8; P9; P11)
column_specification.TypeName.get | verified | registry (R2)
column_specification.IncludedComponents.Add.call | verified | registry (P8; P9; P11)
column_specification.IncludedComponents.Names.get | verified | registry (P8; R2)
column_flowsheet.MaterialStreams.Item.get | verified | registry (P9; P11)
column_specification.SpecifiedDraw.put.2 | verified | registry (P9; P11)
column_specification.SpecifiedDraw.get | verified | registry (P9)
column_specification.IsActive.put | verified | registry (P2; P11)
column_flowsheet.ActiveSpecifications.Names.get | verified | registry (P2)
simulation_case.SaveAs.call.2 | verified | registry (P11)
simulation_case.Close.call | verified | registry
"""

STAGE_2_MEMBERS: tuple[ComMember, ...] = tuple(
    ComMember(*(part.strip() for part in line.split(" | ")))
    for line in _STAGE_2_TABLE.strip().splitlines()
)
"""The COM members a full run of stage 2 adds (``orch_decisions_b_stage2.md``), each with
its status, in the order of first use: the open, the read of the columns' specification
names, the structural block, its release, the tags, the column block, the specifications
block, the save and the Close. A full run on the stand-in uses exactly :data:`MEMBERS`
and these. A member verified in the registry is listed as verified; where its use on the
cs4 build goes beyond what the registry records, the source says so. The first-execution notes describe run 2 as planned. Facts section
23 records the structural calls it completed on SRK."""

_RECHECK_TABLE = """
column_flowsheet.Specifications.Item.get | verified | registry (P2; P11; R4)
"""

RECHECK_MEMBERS: tuple[ComMember, ...] = tuple(
    ComMember(*(part.strip() for part in line.split(" | ")))
    for line in _RECHECK_TABLE.strip().splitlines()
)
"""The COM member only run 3's recheck uses (:func:`read_column_specs`), beside members of
:data:`MEMBERS` and :data:`STAGE_2_MEMBERS`; a run of D0 does not use it."""
