"""D0's planning core, without COM (milestone M1; plan section 5, row D0).

Pure functions over values: name lists, an IR graph, the built case as read
back, and the manifest's completion mapping. Nothing here imports ``win32com``,
opens a file or starts HYSYS; the readers and the COM executor built later feed
these functions unchanged. The renderings follow the brief Haochen approved on
2026-11-27 ("Approve as recommended"), and the tolerance rules of the invariant
terms the brief of D0's executor, stage 1 (point 1), approved the same day; the
documents record them afterwards.

The steps, in the approved order:

1. the IR graph (:func:`ir_graph`), the names the fork's build read back
   (:func:`name_map`, from ``step9_topology.json``) and the built case
   (:class:`BuiltCase`: each unit's TypeName and port attachments);
2. P1, no unit of a column's overhead or bottoms left outside the column
   (:func:`check_column_units`);
3. the component sets of W16.3 (:func:`component_sets`);
4. the substitutions, only from D0's closed list (:data:`CLOSED_LIST`,
   :func:`plan_substitutions`), each invariant held as data;
5. the outlets D0 adds (W16.1), then P2, the port check, on what remains
   (:func:`plan_ports`);
6. P4, the tears against the cycles of the IR graph (:func:`check_tears`);
7. the verdict (:class:`Preflight`), or stop (b) with its question records
   (:func:`questions_file`); P3 is decided once the executor has added the
   species (:func:`classify_added`, :func:`check_species`);
8. after the executor: the handle table (:func:`handle_table`),
   ``component_order`` (:func:`component_order`) and ``d0_record.json``
   (:func:`d0_record`).

:func:`plan_completion` runs steps 2 to 6. A preflight failure is no error: it
is stop (b), with ``questions.json``. :class:`CompletionError` marks an input
that is malformed or a completion entry that does not fit the built case, and
:class:`NameResolutionError` a name that resolves to no object or to more than
one; both end D0 in the error exit (plan section 6).
"""

from __future__ import annotations

import copy
import functools
import math
import unicodedata
from collections import Counter
from collections.abc import Callable, Iterable, Mapping, Sequence
from dataclasses import dataclass, field
from typing import Any


class CompletionError(ValueError):
    """An input of D0's planning core is malformed, or does not fit the case."""


def _reader(function: Callable[..., Any]) -> Callable[..., Any]:
    """Raise a malformed input's KeyError, TypeError or AttributeError as
    :class:`CompletionError`, as the module promises (the original is chained)."""

    @functools.wraps(function)
    def read(*args: Any, **kwargs: Any) -> Any:
        try:
            return function(*args, **kwargs)
        except (KeyError, TypeError, AttributeError) as error:
            raise CompletionError(
                f"{function.__name__}: a malformed input"
                f" ({type(error).__name__}: {error})"
            ) from error

    return read


class NameResolutionError(CompletionError):
    """A name resolves to no object read back, or to more than one."""


# -- the unit types and their ports (docs/HYSYS_COM_FACTS.md sections 1 and 2) --

COLUMN_TYPES = frozenset(
    {
        "distillation",
        "absorber",
        "reboiledabsorber",
        "refluxedabsorber",
        "threephase",
        "liqliqextractor",
    }
)
"""The column type strings of the fork, each equal to its TypeName."""

LOOP_TYPES = frozenset(
    {
        "heaterop",
        "coolerop",
        "aircoolerop",
        "heatexop",
        "flashtank",
        "tankop",
        "sep3op",
        "pumpop",
        "teeop",
        "mixerop",
    }
)
"""Exchangers, vessels, pumps, tees and mixers: what P1 lets a loop hold."""

MAX_LOOP_UNITS = 3
"""The most units besides the column in a loop that P1 flags.

Column -> condenser -> drum -> pump is the longest chain the fork itself folds
into a column (``sketch2sim/coupling_normalizer.py``).
"""

PHASE_OUTLET_TYPES = frozenset(
    {
        "flashtank",
        "tankop",
        "conversionreactorop",
        "equilibriumreactorop",
        "gibbsreactorop",
        "kineticreactorop",
    }
)
"""The vessels and reactors with exactly two phase outlets (W16.1)."""

PHASE_OUTLETS = {
    "VapourProduct": ("vapour", "Vent"),
    "LiquidProduct": ("liquid", "Liquid"),
}
"""Each phase outlet, with the outlet word and the suffix of an added outlet's name."""

REQUIRED, TOP, OPTIONAL = "required", "top", "optional"
"""A port that must hold a stream, one of the top products of a column, or neither."""

_SINGLE = {"in": {"FeedStream": REQUIRED}, "out": {"ProductStream": REQUIRED}}
_TWO_PHASE = {
    "in": {"Feeds": REQUIRED},
    "out": {"VapourProduct": REQUIRED, "LiquidProduct": REQUIRED},
}
_COLUMN = {
    "in": {"Feeds": REQUIRED},
    "out": {
        "TopVapourProduct": TOP,
        "TopLiquidProduct": TOP,
        "TopWaterProduct": OPTIONAL,
        "BtmLiquidProduct": REQUIRED,
        "SideDraws": OPTIONAL,
    },
}
_NO_PORTS: dict[str, dict[str, str]] = {"in": {}, "out": {}}

PORTS: dict[str, dict[str, dict[str, str]]] = {
    **dict.fromkeys(
        (
            "pumpop",
            "compressor",
            "expandop",
            "valveop",
            "heaterop",
            "coolerop",
            "aircoolerop",
            "recycle",
            "pipeseg",
        ),
        _SINGLE,
    ),
    "mixerop": {"in": {"Feeds": REQUIRED}, "out": {"Product": REQUIRED}},
    "teeop": {"in": {"FeedStream": REQUIRED}, "out": {"Products": REQUIRED}},
    **dict.fromkeys(sorted(PHASE_OUTLET_TYPES), _TWO_PHASE),
    "sep3op": {
        "in": {"Feeds": REQUIRED},
        "out": {
            "VapourProduct": REQUIRED,
            "LiquidProduct": REQUIRED,
            "HeavyLiquidProduct": REQUIRED,
        },
    },
    "pfreactorop": {"in": {"Feeds": REQUIRED}, "out": {"Product": REQUIRED}},
    "heatexop": {
        "in": {"TubeSideFeed": REQUIRED, "ShellSideFeed": REQUIRED},
        "out": {"TubeSideProduct": REQUIRED, "ShellSideProduct": REQUIRED},
    },
    "fractop": {
        "in": {"Inlets": REQUIRED},
        "out": {"OverheadOutlets": REQUIRED, "BottomOutlets": REQUIRED},
    },
    "dynamicfiredheaterop": {
        "in": {"RadInlet": REQUIRED, "BurnerFeed": OPTIONAL},
        "out": {"RadOutlet": REQUIRED, "CombustionProduct": OPTIONAL},
    },
    **dict.fromkeys(sorted(COLUMN_TYPES), _COLUMN),
    **dict.fromkeys(("adjust", "setop", "spreadsheetop", "shdistop"), _NO_PORTS),
}
"""The material ports of each type string (= TypeName), by side.

From ``docs/HYSYS_COM_FACTS.md``: section 2 (the port members of each family),
section 3.4 (the four product members of a column; ``TopWaterProduct`` only for
a water draw) and section 2.7 (no stream port on the logical operations and the
shortcut column). Energy ports are left out: energy streams are not outlets,
and they are the ``energy_streams`` step's.
"""


# -- step 1: the IR graph -------------------------------------------------------


@dataclass(frozen=True)
class Stream:
    """One material stream of the IR: its id, its IR name and its two ends.

    ``from_unit`` is None for a feed of the flowsheet, ``to_unit`` None for a
    product; both are IR unit ids.
    """

    id: str
    name: str
    from_unit: str | None
    to_unit: str | None


@dataclass(frozen=True)
class IRGraph:
    """The IR as a directed multigraph: units are nodes, streams are edges.

    ``units`` maps an IR unit id to its IR name, in the order of the IR;
    ``streams`` maps an IR stream id to its :class:`Stream`.
    """

    units: Mapping[str, str]
    streams: Mapping[str, Stream]

    def edges(self) -> list[Stream]:
        """The streams with a unit at both ends (the edges a cycle can use)."""
        return [
            s
            for s in self.streams.values()
            if s.from_unit is not None and s.to_unit is not None
        ]


@_reader
def ir_graph(unit_view: Mapping[str, Any]) -> IRGraph:
    """Build the IR graph from the fork's unit view (``step7_unit_view.json``).

    Every stream appears in the ``streams_out`` of the unit it leaves and in the
    ``streams_in`` of the unit it enters; the two records must agree on the
    stream's name and ends, or :class:`CompletionError` is raised.
    """
    try:
        unit_records = unit_view["units_unit_view"]
    except (KeyError, TypeError) as error:
        raise CompletionError("the unit view has no 'units_unit_view' list") from error
    units: dict[str, str] = {}
    seen: dict[str, dict[str, Any]] = {}

    def note(stream_id: str, name: str, key: str, unit: str | None) -> None:
        record = seen.setdefault(stream_id, {"name": name})
        if record["name"] != name:
            raise CompletionError(
                f"stream {stream_id!r} is named {record['name']!r} and {name!r}"
            )
        if key in record and record[key] != unit:
            raise CompletionError(
                f"stream {stream_id!r} has two {key} values: {record[key]!r} and {unit!r}"
            )
        record[key] = unit

    for unit in unit_records:
        unit_id = str(unit["unit_id"])
        if unit_id in units:
            raise CompletionError(f"unit {unit_id!r} appears twice in the unit view")
        units[unit_id] = str(unit.get("unit_name", unit_id))
        # a None end is noted too, so that it must agree with the other record
        for stream in unit.get("streams_in", []) or []:
            sid, name = str(stream["id"]), str(stream.get("name", stream["id"]))
            note(sid, name, "to_unit", unit_id)
            source = stream.get("from_unit")
            note(sid, name, "from_unit", None if source is None else str(source))
        for stream in unit.get("streams_out", []) or []:
            sid, name = str(stream["id"]), str(stream.get("name", stream["id"]))
            note(sid, name, "from_unit", unit_id)
            target = stream.get("to_unit")
            note(sid, name, "to_unit", None if target is None else str(target))
    return _graph(units, seen)


@_reader
def ir_graph_from_structure(structure: Mapping[str, Any]) -> IRGraph:
    """Build the IR graph from the fork's structure (``step4B``/``step4C`` files).

    The structure lists ``units`` and the ``feed_streams``,
    ``intermediate_streams`` and ``product_streams``; a stream id listed twice
    raises :class:`CompletionError`.
    """
    try:
        units = {str(u["id"]): str(u.get("name", u["id"])) for u in structure["units"]}
    except (KeyError, TypeError) as error:
        raise CompletionError("the structure has no 'units' list") from error
    seen: dict[str, dict[str, Any]] = {}
    lists = (
        ("feed_streams", False, True),
        ("intermediate_streams", True, True),
        ("product_streams", True, False),
    )
    for key, has_from, has_to in lists:
        for stream in structure.get(key, []) or []:
            sid = str(stream["id"])
            if sid in seen:
                raise CompletionError(
                    f"stream {sid!r} is listed twice in the structure"
                )
            seen[sid] = {
                "name": str(stream.get("name", sid)),
                "from_unit": str(stream["from_unit"]) if has_from else None,
                "to_unit": str(stream["to_unit"]) if has_to else None,
            }
    return _graph(units, seen)


def _graph(units: dict[str, str], seen: dict[str, dict[str, Any]]) -> IRGraph:
    streams: dict[str, Stream] = {}
    for sid, record in seen.items():
        for key in ("from_unit", "to_unit"):
            end = record.get(key)
            if end is not None and end not in units:
                raise CompletionError(f"stream {sid!r}: {key} {end!r} is not a unit")
        streams[sid] = Stream(
            sid, record["name"], record.get("from_unit"), record.get("to_unit")
        )
    return IRGraph(units, streams)


def simple_cycles(graph: IRGraph, *, limit: int = 10_000) -> list[tuple[str, ...]]:
    """Every elementary cycle of the graph, as a tuple of stream ids.

    A cycle visits each unit at most once; parallel streams between the same
    two units give separate cycles. Each cycle is listed once, starting with the
    stream that leaves its earliest unit in the IR's order, and the list is
    sorted by that unit's position and then by the stream ids. More than
    ``limit`` cycles raise :class:`CompletionError`. The limit bounds the number
    of cycles, not the search: on a graph with few cycles and many parallel
    streams the search can still take long (about 0.3 s at 20 units in the
    review of 2026-11-27, about four times longer for every two units more), far
    above any flowsheet the fork builds.
    """
    order = {unit_id: i for i, unit_id in enumerate(graph.units)}
    outgoing: dict[str, list[Stream]] = {unit_id: [] for unit_id in graph.units}
    for stream in graph.edges():
        outgoing[stream.from_unit].append(stream)
    for streams in outgoing.values():
        streams.sort(key=lambda s: (order[s.to_unit], s.id))

    cycles: list[tuple[str, ...]] = []
    for start in graph.units:
        rank = order[start]
        path: list[str] = []
        on_path = {start}

        def walk(unit_id: str) -> None:
            for stream in outgoing[unit_id]:
                nxt = stream.to_unit
                if order[nxt] < rank:
                    continue
                if nxt == start:
                    cycles.append((*path, stream.id))
                    if len(cycles) > limit:
                        raise CompletionError(f"the IR graph has over {limit} cycles")
                elif nxt not in on_path:
                    on_path.add(nxt)
                    path.append(stream.id)
                    walk(nxt)
                    path.pop()
                    on_path.discard(nxt)

        walk(start)
    return cycles


# -- step 1: the built case and the names it reads back ---------------------------


@dataclass(frozen=True)
class BuiltUnit:
    """One operation of the built case, keyed by its IR id in :class:`BuiltCase`.

    ``name`` is its HYSYS name, ``type`` its TypeName, ``ports`` the material
    streams attached to each port member of :data:`PORTS` (an empty tuple for a
    free port) and ``energy`` the attached energy stream, if any.
    """

    name: str
    type: str
    ports: Mapping[str, tuple[str, ...]]
    energy: str | None = None

    def side(self, side: str) -> list[str]:
        """The streams attached to the ports of one side (``in`` or ``out``)."""
        return [s for port in PORTS[self.type][side] for s in self.ports.get(port, ())]

    def inlets(self) -> list[str]:
        return self.side("in")

    def outlets(self) -> list[str]:
        return self.side("out")


@dataclass(frozen=True)
class BuiltCase:
    """The built case as read back: units by IR id, and the stream names."""

    units: Mapping[str, BuiltUnit]
    material_streams: tuple[str, ...]
    energy_streams: tuple[str, ...] = ()

    def source_of(self, stream: str) -> str | None:
        """The IR id of the unit whose outlet holds ``stream``, if any."""
        return next(
            (u for u, unit in self.units.items() if stream in unit.outlets()), None
        )

    def destination_of(self, stream: str) -> str | None:
        """The IR id of the unit whose inlet holds ``stream``, if any."""
        return next(
            (u for u, unit in self.units.items() if stream in unit.inlets()), None
        )

    def readback_units(self) -> dict[str, dict[str, Any]]:
        """Each unit's name, feeds and products, in the shape of step 9's units."""
        return {
            u: {"name": unit.name, "feeds": unit.inlets(), "products": unit.outlets()}
            for u, unit in self.units.items()
        }


@_reader
def built_case(data: Mapping[str, Any]) -> BuiltCase:
    """Build a :class:`BuiltCase` from a plain mapping, checking it.

    The mapping holds ``units`` (IR id -> ``name``, ``type``, ``ports``,
    optional ``energy``), ``material_streams`` and ``energy_streams``. A type
    outside :data:`PORTS`, a port its type does not have, a stream that is not a
    material stream of the case, or a stream on two outlets or two inlets raises
    :class:`CompletionError`.
    """
    materials = tuple(str(n) for n in data.get("material_streams", ()))
    energies = tuple(str(n) for n in data.get("energy_streams", ()))
    units: dict[str, BuiltUnit] = {}
    for unit_id, record in data.get("units", {}).items():
        type_name = str(record["type"])
        if type_name not in PORTS:
            raise CompletionError(
                f"unit {unit_id!r} has the unknown type {type_name!r}"
            )
        known = {**PORTS[type_name]["in"], **PORTS[type_name]["out"]}
        ports: dict[str, tuple[str, ...]] = {}
        for port, streams in (record.get("ports") or {}).items():
            if port not in known:
                raise CompletionError(
                    f"unit {unit_id!r} ({type_name}) has no port {port!r}"
                )
            ports[port] = tuple(str(s) for s in streams)
            for s in ports[port]:
                if s not in materials:
                    raise CompletionError(
                        f"unit {unit_id!r}: {s!r} is no material stream of the case"
                    )
        energy = record.get("energy")
        if energy is not None and str(energy) not in energies:
            raise CompletionError(f"unit {unit_id!r}: {energy!r} is no energy stream")
        units[str(unit_id)] = BuiltUnit(
            str(record["name"]),
            type_name,
            ports,
            None if energy is None else str(energy),
        )
    case = BuiltCase(units, materials, energies)
    for side in ("in", "out"):
        holders: dict[str, str] = {}
        for unit_id, unit in units.items():
            for s in unit.side(side):
                if s in holders:
                    raise CompletionError(
                        f"stream {s!r} is on the {side}let of {holders[s]!r} and {unit_id!r}"
                    )
                holders[s] = unit_id
    return case


@dataclass(frozen=True)
class NameMatch:
    """A name as HYSYS stores it, and the rule by which it was found."""

    hysys_name: str
    rule: str


NAME_RULES = ("exact", "code_page", "ir_id", "by_elimination", "suffix_2")
"""How an expected name finds the name HYSYS stores, strongest first.

``exact``; ``code_page``: each non-ASCII character of the expected name matches
any one character (the fork's cs8 build reads ``Fresh Feed CO₂`` back as
``Fresh Feed CO?``, ``logs/cs8_1/step9_topology.json``); ``ir_id``: the stored
name is the IR id (the fork stored cs4's IR stream ``Fuel Gas``, S16, as
``S16``, since ``Fuel gas`` was taken); ``by_elimination``: the one name left at
that unit and side; ``suffix_2``: the expected name with ``_2`` appended, the
name HYSYS gives a column's exported stream when the name is taken
(``docs/HYSYS_COM_FACTS.md`` sections 3.3 and 3.5).
"""
_RULE_RANK = {rule: i for i, rule in enumerate(NAME_RULES)}


def code_page_equal(wanted: str, stored: str) -> bool:
    """True when ``stored`` is ``wanted`` read through a narrow code page.

    ``wanted`` must hold a non-ASCII character; each such character matches any
    one character of ``stored``, and every other character must be equal.
    """
    return (
        len(wanted) == len(stored)
        and any(ord(c) > 127 for c in wanted)
        and all(w == s or ord(w) > 127 for w, s in zip(wanted, stored))
    )


def _hits(rule: str, wanted: str, pool: Sequence[str], ir_id: str | None) -> list[str]:
    if rule == "exact":
        return [n for n in pool if n == wanted]
    if rule == "code_page":
        return [n for n in pool if code_page_equal(wanted, n)]
    if rule == "ir_id":
        return [n for n in pool if ir_id is not None and n == ir_id != wanted]
    if rule == "suffix_2":
        target = wanted + "_2"
        return [n for n in pool if n == target or code_page_equal(target, n)]
    raise CompletionError(f"unknown name rule {rule!r}")


def resolve_name(
    wanted: str,
    stored: Iterable[str],
    *,
    ir_id: str | None = None,
    rules: Sequence[str] = ("exact", "code_page", "ir_id", "suffix_2"),
) -> NameMatch | None:
    """Find the stored name that ``wanted`` stands for, by the first rule that hits.

    Returns None when no rule hits; a rule that hits two names raises
    :class:`NameResolutionError`. ``by_elimination`` needs the other names of a
    unit's side, so only :func:`name_map` applies it.
    """
    pool = list(stored)
    for rule in rules:
        hits = _hits(rule, wanted, pool, ir_id)
        if len(hits) > 1:
            raise NameResolutionError(f"{wanted!r} matches {hits} by the rule {rule}")
        if hits:
            return NameMatch(hits[0], rule)
    return None


@dataclass(frozen=True)
class NameMap:
    """IR id -> the name the fork's build read back (step 9).

    ``units`` maps an IR unit id to its operation's name; ``streams`` maps an
    IR stream id to a :class:`NameMatch`; ``unclaimed`` lists names read back
    that no IR stream took; ``unattached`` the IR streams that no unit lists,
    named from ``MaterialStreams.Names`` (P2 stops on them).
    """

    units: Mapping[str, str]
    streams: Mapping[str, NameMatch]
    unclaimed: tuple[str, ...] = ()
    unattached: tuple[str, ...] = ()

    def stream(self, stream_id: str) -> str:
        """The read-back name of an IR stream; an unknown id raises."""
        try:
            return self.streams[stream_id].hysys_name
        except KeyError as error:
            raise CompletionError(f"{stream_id!r} is no stream of the IR") from error

    def stream_id(self, hysys_name: str) -> str | None:
        """The IR id of a read-back stream name, if any."""
        return next(
            (s for s, m in self.streams.items() if m.hysys_name == hysys_name), None
        )


@_reader
def name_map(
    graph: IRGraph,
    readback_units: Mapping[str, Mapping[str, Any]],
    energy_names: Iterable[str] = (),
    material_streams: Iterable[str] | None = None,
) -> NameMap:
    """Join the IR's streams to the names the build read back, unit by unit.

    ``readback_units`` has the shape of the ``units`` of ``step9_topology.json``
    (IR unit id -> ``name``, ``feeds``, ``products``, all as HYSYS stores them);
    ``energy_names`` are left out of the feeds and products (step 9 lists cs4's
    ``E-R-101 Reactor`` among R-101's feeds and its products). At each unit and
    side the rules ``exact``, ``code_page`` and ``ir_id`` are tried in turn for
    every stream, then ``by_elimination``, until no stream changes; where two IR
    streams at one side share a name, ``ir_id`` is tried first for them, since
    the fork stores the later of them under its id.

    An IR stream that no unit lists (the fork left it unattached) is looked up in
    ``material_streams`` (``MaterialStreams.Names``), among the names no unit
    lists, by ``exact``, ``code_page`` and ``ir_id``. When it is found there it is
    recorded in ``unattached``, and P2 stops on it (stop (b)). A stream left
    without a name, two ends that disagree or a name taken twice raise
    :class:`NameResolutionError`.
    """
    energy = {str(n) for n in energy_names}
    units: dict[str, str] = {}
    for unit_id in graph.units:
        record = readback_units.get(unit_id)
        if record is None:
            raise NameResolutionError(f"unit {unit_id!r} is not in the read-back")
        units[unit_id] = str(record["name"])

    sides: list[tuple[list[str], list[str]]] = []
    for unit_id in graph.units:
        record = readback_units[unit_id]
        for key, end in (("feeds", "to_unit"), ("products", "from_unit")):
            ids = [s.id for s in graph.streams.values() if getattr(s, end) == unit_id]
            names = [str(n) for n in record.get(key) or [] if str(n) not in energy]
            sides.append((ids, names))

    found: dict[str, NameMatch] = {}

    def assign(stream_id: str, match: NameMatch) -> None:
        prior = found.get(stream_id)
        if prior is not None and prior.hysys_name != match.hysys_name:
            raise NameResolutionError(
                f"stream {stream_id!r} reads back as {prior.hysys_name!r} at one end"
                f" and as {match.hysys_name!r} at the other"
            )
        if prior is None or _RULE_RANK[match.rule] < _RULE_RANK[prior.rule]:
            found[stream_id] = match

    for ids, names in sides:
        free = list(names)
        matched: set[str] = set()
        counts = Counter(graph.streams[s].name for s in ids)
        shared = [s for s in ids if counts[graph.streams[s].name] > 1]
        passes = [
            ("ir_id", shared),
            *((r, ids) for r in ("exact", "code_page", "ir_id")),
        ]
        for rule, pool in passes:
            for stream_id in pool:
                if stream_id in matched:
                    continue
                stream = graph.streams[stream_id]
                hits = _hits(rule, stream.name, free, stream.id)
                if len(hits) > 1:
                    raise NameResolutionError(
                        f"stream {stream_id!r} matches {hits} by the rule {rule}"
                    )
                if hits:
                    free.remove(hits[0])
                    matched.add(stream_id)
                    assign(stream_id, NameMatch(hits[0], rule))
    changed = True
    while changed:
        changed = False
        for ids, names in sides:
            taken = {found[s].hysys_name for s in ids if s in found}
            open_ids = [s for s in ids if s not in found]
            free = [n for n in names if n not in taken]
            if len(open_ids) == 1 and len(free) == 1:
                assign(open_ids[0], NameMatch(free[0], "by_elimination"))
                changed = True

    missing = [s for s in graph.streams if s not in found]
    unattached: list[str] = []
    if missing and material_streams is not None:
        listed = {n for _, names in sides for n in names}
        claimed = {m.hysys_name for m in found.values()}
        pool = [str(n) for n in material_streams if n not in listed | claimed]
        for stream_id in missing:
            stream = graph.streams[stream_id]
            rules = ("exact", "code_page", "ir_id")
            match = resolve_name(stream.name, pool, ir_id=stream.id, rules=rules)
            if match is not None:
                found[stream_id] = match
                pool.remove(match.hysys_name)
                unattached.append(stream_id)
        missing = [s for s in missing if s not in found]
    if missing:
        raise NameResolutionError(f"no read-back name for the IR streams {missing}")
    for ids, names in sides:
        for stream_id in ids:
            if stream_id in unattached:
                continue
            if found[stream_id].hysys_name not in names:
                raise NameResolutionError(
                    f"stream {stream_id!r} reads back as {found[stream_id].hysys_name!r},"
                    f" which one of its units does not list ({names})"
                )
    owners: dict[str, list[str]] = {}
    for stream_id, match in found.items():
        owners.setdefault(match.hysys_name, []).append(stream_id)
    twice = {n: ids for n, ids in owners.items() if len(ids) > 1}
    if twice:
        raise NameResolutionError(f"names taken by two IR streams: {twice}")
    unclaimed = tuple(
        dict.fromkeys(n for _, names in sides for n in names if n not in owners)
    )
    streams = {s: found[s] for s in graph.streams}
    return NameMap(units, streams, unclaimed, tuple(unattached))


# -- the preflight checks ---------------------------------------------------------

PREFLIGHT_ITEMS = {
    "P1": {
        "plan": "no standalone condenser / reboiler units",
        "schemas": "no column with external condenser or reboiler units",
    },
    "P2": {"plan": "no unattached ports", "schemas": "no unattached streams"},
    "P3": {
        "plan": "every required species present or addable",
        "schemas": "every product and reaction species in the package",
    },
    "P4": {
        "plan": "a tear that does not cut its cycle (the key failure mode)",
        "schemas": "every tear cuts a cycle of the IR graph",
    },
}
"""The four checks of D0's preflight, with the plan's and the schemas' wording."""


@dataclass(frozen=True)
class Check:
    """The verdict of one preflight check.

    ``passed`` is None while the check waits for the executor (P3 before the
    species are added); ``objects`` are the IR ids involved; ``questions`` are
    the stop (b) records of a failed check.
    """

    id: str
    passed: bool | None
    objects: tuple[str, ...] = ()
    questions: tuple[Mapping[str, Any], ...] = ()
    detail: Mapping[str, Any] = field(default_factory=dict)

    def record(self) -> dict[str, Any]:
        return {
            "id": self.id,
            "item": dict(PREFLIGHT_ITEMS[self.id]),
            "passed": self.passed,
            "objects": list(self.objects),
            "detail": copy.deepcopy(dict(self.detail)),
        }


def _question(
    key: str,
    preflight: str,
    objects: Iterable[str],
    why: str,
    targets: Sequence[Mapping[str, Any]] = (),
    candidates: Sequence[Mapping[str, Any]] = (),
) -> dict[str, Any]:
    """One stop (b) record in the schema of ``MANIFEST_SCHEMAS.md`` section 11.

    It adds ``preflight`` (P1 to P4) and ``objects`` (IR ids), as stop (e) adds
    ``trigger``; its id is ``D0:spec_manifest:<key>``.
    """
    return {
        "id": f"D0:spec_manifest:{key}",
        "stage": "D0",
        "state": "open",
        "preflight": preflight,
        "objects": list(dict.fromkeys(objects)),
        "why": why,
        "searched": [],
        "candidates": [dict(c) for c in candidates],
        "targets": [dict(t) for t in targets],
    }


def _target(key: str, type_: str, current: Any = None) -> dict[str, Any]:
    return {
        "artifact": "spec_manifest",
        "key": key,
        "type": type_,
        "unit": None,
        "current": current,
        "answer": None,
    }


# -- step 2: P1, the units of a column's overhead or bottoms ----------------------


def column_loops(
    graph: IRGraph, types: Mapping[str, str], column: str
) -> list[tuple[tuple[str, ...], tuple[str, ...]]]:
    """The loops of ``column`` that P1 flags, each as (units, streams).

    A loop leaves the column and returns to it through at most
    :data:`MAX_LOOP_UNITS` other units, each of a type in :data:`LOOP_TYPES`.
    """
    outgoing: dict[str, list[Stream]] = {}
    for stream in graph.edges():
        outgoing.setdefault(stream.from_unit, []).append(stream)
    loops: list[tuple[tuple[str, ...], tuple[str, ...]]] = []

    def walk(unit_id: str, units: list[str], streams: list[str]) -> None:
        for stream in outgoing.get(unit_id, []):
            nxt = stream.to_unit
            if nxt == column and units:
                loops.append((tuple(units), (*streams, stream.id)))
            elif (
                nxt != column
                and nxt not in units
                and types.get(nxt) in LOOP_TYPES
                and len(units) < MAX_LOOP_UNITS
            ):
                walk(nxt, [*units, nxt], [*streams, stream.id])

    walk(column, [], [])
    return loops


def check_column_units(graph: IRGraph, types: Mapping[str, str]) -> Check:
    """P1: no unit of a column's overhead or bottoms left outside the column.

    ``types`` maps IR unit ids to TypeNames. A unit that lies in a loop of
    :func:`column_loops` fails the check, with one question per unit, whose
    answer says whether it belongs to the column's condenser or reboiler system.
    """
    flagged: dict[str, dict[str, list]] = {}
    for column in graph.units:
        if types.get(column) not in COLUMN_TYPES:
            continue
        for units, streams in column_loops(graph, types, column):
            for unit_id in units:
                entry = flagged.setdefault(unit_id, {"columns": [], "loops": []})
                if column not in entry["columns"]:
                    entry["columns"].append(column)
                entry["loops"].append(list(streams))
    questions = []
    for unit_id, entry in flagged.items():
        columns = entry["columns"]
        key = f"completion.column_units.{unit_id}"
        loops = "; ".join(" -> ".join(loop) for loop in entry["loops"])
        why = (
            f"{unit_id} ({types.get(unit_id)}) lies in a loop with the column"
            f" {' and '.join(columns)} (streams {loops}); a drawn condenser or"
            " reboiler is folded into its column before D0 completes the case"
        )
        target = _target(key, "enum: condenser | reboiler | neither")
        questions.append(_question(key, "P1", [unit_id, *columns], why, [target]))
    objects = [o for q in questions for o in q["objects"]]
    detail = {u: e["columns"] for u, e in flagged.items()}
    return Check(
        "P1", not flagged, tuple(dict.fromkeys(objects)), tuple(questions), detail
    )


# -- step 3 and P3: the component sets of W16.3 ----------------------------------


def component_key(name: str) -> str:
    """The second-stage matching key: compatibility forms, case, spaces and
    punctuation ignored.

    HYSYS read ``Components.Add("Biphenyl")`` back as ``BiPhenyl`` (probe 10;
    ``docs/optimization/HYSYS_COM_OPTIMIZATION_FACTS.md``). NFKC first, so that
    ``CO₂`` (cs8's IR) and HYSYS's ``CO2`` match: Haochen approved this extension of
    the key rule on 2026-11-27 ("Fix this", review finding B6).
    """
    folded = unicodedata.normalize("NFKC", name).casefold()
    return "".join(c for c in folded if c.isalnum())


def _unique_names(names: Sequence[str], what: str) -> list[str]:
    out: list[str] = []
    keys: dict[str, str] = {}
    for name in (str(n) for n in names):
        if name in out:
            raise CompletionError(f"{what} lists {name!r} twice")
        key = component_key(name)
        if key in keys:
            raise CompletionError(
                f"{what} names {keys[key]!r} and {name!r} match the same key {key!r}"
            )
        keys[key] = name
        out.append(name)
    return out


def _find_component(name: str, pool: Sequence[str]) -> str | None:
    if name in pool:
        return name
    hits = [p for p in pool if component_key(p) == component_key(name)]
    if len(hits) > 1:
        raise CompletionError(
            f"{name!r} matches {hits} on the key {component_key(name)!r}"
        )
    return hits[0] if hits else None


@dataclass(frozen=True)
class ComponentSets:
    """What D0 adds to and removes from the package (W16.3).

    ``add`` holds the required species that match no package name, in the
    order of the required list; ``remove`` the package names that match no
    required species, in the package's order; ``present`` maps each required
    species found in the package to the name the package holds it under.
    """

    add: tuple[str, ...]
    remove: tuple[str, ...]
    present: Mapping[str, str] = field(default_factory=dict)


def component_sets(
    required: Sequence[str], package_names: Sequence[str]
) -> ComponentSets:
    """Compare the required species with the names read back from the package.

    ``required`` is the design basis's ``components.required``; ``package_names``
    is ``pkg.Components.Names`` read back. Names match exactly first, then on
    :func:`component_key`; two names of one list that share a key raise
    :class:`CompletionError`, since a match would be ambiguous.
    """
    req = _unique_names(required, "the required species")
    free = _unique_names(package_names, "the package")
    present: dict[str, str] = {}
    for exact in (True, False):
        for name in req:
            if name in present:
                continue
            hit = name if exact and name in free else None
            if not exact:
                hit = _find_component(name, free)
            if hit is not None:
                present[name] = hit
                free.remove(hit)
    add = tuple(n for n in req if n not in present)
    return ComponentSets(add, tuple(free), {n: present[n] for n in req if n in present})


def classify_added(
    requested: str, names_before: Sequence[str], names_after: Sequence[str]
) -> str | None:
    """The name HYSYS stored a requested species under, or None if not added.

    ``names_before`` and ``names_after`` are ``pkg.Components.Names`` read
    before and after the executor's ``Components.Add`` inside the basis change.
    A species already present keeps its name; otherwise it must match exactly
    one new name, exactly or on :func:`component_key`.
    """
    before = [str(n) for n in names_before]
    present = _find_component(requested, before)
    if present is not None:
        return present
    new = [str(n) for n in names_after if str(n) not in before]
    return _find_component(requested, new)


def check_species(
    sets: ComponentSets, names_before: Sequence[str], names_after: Sequence[str]
) -> tuple[Check, dict[str, str]]:
    """P3, decided after the executor's add: each species added, or stop (b).

    Returns the check and the stored name of each species added, which is what
    ``add_components`` and ``component_order`` hold.
    """
    added: dict[str, str] = {}
    questions = []
    new = [str(n) for n in names_after if str(n) not in names_before]
    pending = []
    for species in sets.add:  # every species first, so that no order decides
        stored = classify_added(species, names_before, names_after)
        if stored is None:
            pending.append(species)
        else:
            added[species] = stored
    for species in pending:
        key = f"completion.component_names.{species}"
        why = (
            f"{species} is a required species (components.required), and after"
            f" Components.Add the package read back no new name that matches it"
        )
        candidates = [
            {
                "value": n,
                "source": "derived:a new name in Components.Names after the add",
            }
            for n in new
            if n not in added.values()
        ]
        target = _target(key, "string")
        questions.append(_question(key, "P3", [], why, [target], candidates))
    detail = {"added": dict(added), "not_added": [q["id"] for q in questions]}
    return Check("P3", not questions, (), tuple(questions), detail), added


def component_order(names_after: Sequence[str], required: Sequence[str]) -> list[str]:
    """``component_order``: ``pkg.Components.Names`` as read after completion.

    The package must then hold every required species and nothing else, or
    :class:`CompletionError` is raised.
    """
    order = _unique_names(names_after, "the package")
    sets = component_sets(required, order)
    if sets.add or sets.remove:
        raise CompletionError(
            f"after completion the package lacks {list(sets.add)}"
            f" and still holds {list(sets.remove)}"
        )
    return order


# -- step 4: D0's closed list of substitutions, each invariant as data -------------

WHEN_BASE_CASE = ("base_case",)
WHEN_EVERY_POINT = ("base_case", "every_point")
TERM_KINDS = {
    "structure": ("connections", "energy_stream", "port"),
    "read": ("zero", "positive", "balance"),
    "accounting": ("fired_heat_fuel",),
}
"""The kinds of invariant term and the forms each kind takes."""

READ_SLOTS = ("object", "name", "member", "unit")
"""The read shape of the constraint catalogue (approved 2026-11-27), optionally
with ``components`` and ``note``."""


def read_slot(object_: str, name: str, member: str, unit: str) -> dict[str, str]:
    """One HYSYS read in the catalogue's shape."""
    return {"object": object_, "name": name, "member": member, "unit": unit}


RELATIVE_TOLERANCE = 1e-6
"""The factor r of the tolerance rule ``relative``, and its one home: C3.1 and the
outlet's constraint entry take it from the term, never from a constant of their
own. tau = r x |the base-case value of the read ``of``| (approved 2026-11-27: the
outlet slack's brief, point 2, and the brief of D0's executor, stage 1, point 1).
r has no literature source; it is a set value, the same for every case."""

TOLERANCE_RULES = ("relative", "absolute")
"""The two forms of the tolerance of a ``zero`` or ``balance`` term: ``relative``
(``factor`` and the read ``of``, evaluated at the base case) and ``absolute``
(``value``, in the unit of the term's read). A ``positive`` term holds none."""


def relative_tolerance(of: Mapping[str, Any]) -> dict[str, Any]:
    """tau = :data:`RELATIVE_TOLERANCE` x |the base-case value of the read ``of``|."""
    return {"rule": "relative", "factor": RELATIVE_TOLERANCE, "of": dict(of)}


def absolute_tolerance(value: float) -> dict[str, Any]:
    """tau = ``value``, in the unit of the term's read."""
    return {"rule": "absolute", "value": float(value)}


def _connections(term_id: str, name: str, feeds, products) -> dict[str, Any]:
    return {
        "id": term_id,
        "kind": "structure",
        "form": "connections",
        "object": "operation",
        "name": name,
        "feeds": list(feeds),
        "products": list(products),
        "when": list(WHEN_BASE_CASE),
    }


def _energy_term(term_id: str, name: str, attached: bool) -> dict[str, Any]:
    return {
        "id": term_id,
        "kind": "structure",
        "form": "energy_stream",
        "object": "operation",
        "name": name,
        "attached": attached,
        "when": list(WHEN_BASE_CASE),
    }


def _zero(
    term_id: str,
    read: Mapping[str, str],
    tolerance: Mapping[str, Any],
    when=WHEN_BASE_CASE,
) -> dict[str, Any]:
    return {
        "id": term_id,
        "kind": "read",
        "form": "zero",
        "read": dict(read),
        "tolerance": dict(tolerance),
        "when": list(when),
    }


def _tolerance_reads(term_id: str, form: str, tolerance: Any) -> list[Any]:
    """Check a read term's tolerance; return the read a relative rule scales by."""
    if form == "positive":
        if tolerance is not None:
            raise CompletionError(
                f"term {term_id!r}: a positive term holds no tolerance"
            )
        return []
    if not isinstance(tolerance, Mapping):
        raise CompletionError(
            f"term {term_id!r}: a {form} term needs a tolerance rule, not {tolerance!r}"
        )
    rule = tolerance.get("rule")
    if rule == "relative" and set(tolerance) == {"rule", "factor", "of"}:
        factor = tolerance["factor"]
        if not isinstance(factor, bool) and factor == RELATIVE_TOLERANCE:
            return [tolerance["of"]]
    elif rule == "absolute" and set(tolerance) == {"rule", "value"}:
        value = tolerance["value"]
        number = isinstance(value, (int, float)) and not isinstance(value, bool)
        if number and math.isfinite(value) and value >= 0:
            return []
    raise CompletionError(f"term {term_id!r}: bad tolerance {dict(tolerance)}")


def check_invariant(terms: Sequence[Mapping[str, Any]]) -> None:
    """Check the shape of an invariant; a malformed term raises CompletionError.

    A term has an ``id``, a ``kind`` of :data:`TERM_KINDS` with one of its
    forms, and ``when`` (``base_case``, ``every_point``). A read has the slots
    of :data:`READ_SLOTS`, plus ``components`` and ``note`` at most. A ``zero``
    or ``balance`` term holds its tolerance as a rule of :data:`TOLERANCE_RULES`
    (a relative one with the factor :data:`RELATIVE_TOLERANCE` and a read
    ``of``); a ``balance`` term has at least one part; a ``positive`` term holds
    no tolerance.
    """
    seen = set()
    for term in terms:
        term_id = term.get("id")
        if not term_id or term_id in seen:
            raise CompletionError(
                f"an invariant term has a missing or repeated id: {term}"
            )
        seen.add(term_id)
        kind, form = term.get("kind"), term.get("form")
        if form not in TERM_KINDS.get(kind, ()):
            raise CompletionError(f"term {term_id!r}: unknown kind/form {kind}/{form}")
        when = term.get("when") or []
        if not when or any(w not in WHEN_EVERY_POINT for w in when):
            raise CompletionError(f"term {term_id!r}: bad 'when' {when}")
        reads = []
        if kind == "read":
            if form == "balance":
                parts = term.get("parts")
                if not isinstance(parts, list) or not parts:
                    raise CompletionError(f"term {term_id!r}: a balance needs parts")
                reads = [term.get("total"), *parts]
            else:
                reads = [term.get("read")]
            reads += _tolerance_reads(term_id, form, term.get("tolerance"))
        for read in reads:
            slots = set(read) if isinstance(read, Mapping) else set()
            if not set(READ_SLOTS) <= slots or slots - {
                *READ_SLOTS,
                "components",
                "note",
            }:
                raise CompletionError(
                    f"term {term_id!r}: bad read slots {sorted(slots)}"
                )


@dataclass(frozen=True)
class PlannedObject:
    """An operation a substitution creates, with the streams on its ports."""

    role: str
    hysys_name: str
    type: str
    feeds: tuple[str, ...]
    products: tuple[str, ...]

    def record(self) -> dict[str, Any]:
        return {
            "role": self.role,
            "hysys_name": self.hysys_name,
            "type": self.type,
            "feeds": list(self.feeds),
            "products": list(self.products),
        }


@dataclass(frozen=True)
class SubstitutionPlan:
    """One substitution of D0's closed list, planned on the built case.

    ``remove_units`` are IR ids, the replaced unit first; ``remove_operations``
    their HYSYS names in the same order; ``remove_streams`` and
    ``remove_energy_streams`` HYSYS names; ``internal_streams`` the (role, name)
    pairs of the streams it creates between its objects.
    """

    unit_id: str
    member: str
    from_type: str
    objects: tuple[PlannedObject, ...]
    internal_streams: tuple[tuple[str, str], ...]
    remove_units: tuple[str, ...]
    remove_operations: tuple[str, ...]
    remove_streams: tuple[str, ...]
    remove_energy_streams: tuple[str, ...]
    invariant: tuple[Mapping[str, Any], ...]

    def record(self) -> dict[str, Any]:
        return {
            "unit_id": self.unit_id,
            "member": self.member,
            "from": self.from_type,
            "to": [o.type for o in self.objects],
            "hysys_names": [o.hysys_name for o in self.objects],
            "objects": [o.record() for o in self.objects],
            "internal_streams": [
                {"role": r, "hysys_name": n} for r, n in self.internal_streams
            ],
            "removed": {
                "units": list(self.remove_units),
                "operations": list(self.remove_operations),
                "streams": list(self.remove_streams),
                "energy_streams": list(self.remove_energy_streams),
            },
            "invariant": [copy.deepcopy(dict(t)) for t in self.invariant],
        }


def _object_names(
    entry: Mapping[str, Any], count: int, default: Sequence[str]
) -> list[str]:
    names = entry.get("hysys_names")
    if names is None:
        if len(default) != count:
            raise CompletionError(
                f"{entry.get('unit_id')!r}: the entry must name its {count} objects (hysys_names)"
            )
        return list(default)
    if isinstance(names, str):
        names = [names]
    names = [str(n) for n in names]
    if len(names) != count or len(set(names)) != count:
        raise CompletionError(
            f"{entry.get('unit_id')!r}: hysys_names must hold {count} distinct names, not {names}"
        )
    return names


def _detached_streams(built: BuiltCase, removed: set[str]) -> list[str]:
    """The material streams attached only to units in ``removed``."""
    out = []
    for stream in built.material_streams:
        ends = [built.source_of(stream), built.destination_of(stream)]
        ends = [e for e in ends if e is not None]
        if ends and all(e in removed for e in ends):
            out.append(stream)
    return out


def _fired_heater_as_heater(
    entry: Mapping[str, Any], unit_id: str, built: BuiltCase, names: NameMap
) -> SubstitutionPlan:
    """The fired heater as a heater (W2, W14 (a)): the process side only.

    The furnace's process inlet and outlet move to a heater; its burner feed
    and its flue stream go, with every unit upstream of the burner feed whose
    every outlet feeds what is removed (on cs4 the burner mixer, with Fuel gas
    and Air). The heater's energy stream is the ``energy_streams`` step's.
    """
    unit = built.units[unit_id]
    feeds, products = unit.ports.get("RadInlet", ()), unit.ports.get("RadOutlet", ())
    if len(feeds) != 1 or len(products) != 1:
        raise CompletionError(
            f"{unit_id!r}: a heater takes one process feed and one product,"
            f" not {list(feeds)} and {list(products)}"
        )
    for flue in unit.ports.get("CombustionProduct", ()):
        if built.destination_of(flue) is not None:
            raise CompletionError(
                f"{unit_id!r}: the flue stream {flue!r} feeds"
                f" {built.destination_of(flue)!r}; the substitution covers a flue"
                " stream that leaves the flowsheet"
            )
    (name,) = _object_names(entry, 1, (unit.name,))
    removed = {unit_id}
    frontier = list(unit.ports.get("BurnerFeed", ()))
    while frontier:
        source = built.source_of(frontier.pop())
        if source is None or source in removed:
            continue
        if all(
            built.destination_of(s) in removed for s in built.units[source].outlets()
        ):
            removed.add(source)
            frontier.extend(built.units[source].inlets())
    remove_units = [unit_id, *(u for u in built.units if u in removed and u != unit_id)]
    remove_streams = [
        s for s in _detached_streams(built, removed) if s not in (*feeds, *products)
    ]
    energy = [built.units[u].energy for u in remove_units if built.units[u].energy]
    invariant = (
        _connections(f"{unit_id}:heater:connections", name, feeds, products),
        _energy_term(f"{unit_id}:heater:energy_stream", name, True),
        {
            "id": f"{unit_id}:heater:duty_positive",
            "kind": "read",
            "form": "positive",
            "read": read_slot("operation", name, "DutyValue", "kW"),
            "when": list(WHEN_BASE_CASE),
        },
        {
            "id": f"{unit_id}:heater:fuel_accounting",
            "kind": "accounting",
            "form": "fired_heat_fuel",
            "owner": "E2",
            "object": "operation",
            "name": name,
            "settings": ["utilities.Fired Heat", "prices.natural_gas"],
            "when": list(WHEN_BASE_CASE),
        },
    )
    return SubstitutionPlan(
        unit_id,
        "fired_heater_as_heater",
        unit.type,
        (PlannedObject("heater", name, "heaterop", tuple(feeds), tuple(products)),),
        (),
        tuple(remove_units),
        tuple(built.units[u].name for u in remove_units),
        tuple(remove_streams),
        tuple(energy),
        invariant,
    )


def _stream_roles(
    entry: Mapping[str, Any], roles: Sequence[str], names: NameMap
) -> dict[str, str]:
    given = entry.get("streams")
    if not isinstance(given, Mapping) or set(given) != set(roles):
        raise CompletionError(
            f"{entry.get('unit_id')!r}: 'streams' must name the IR ids of {list(roles)}"
        )
    return {role: names.stream(str(given[role])) for role in roles}


def _adiabatic_bed(unit_id: str, role: str, name: str) -> list[dict[str, Any]]:
    # absolute 0.0 kW: a PFR with no energy stream read exactly 0.0 kW four times
    # (probe 10, T1.minimal_first_solve and T1.first_solve; probe 14, part 0)
    return [
        _energy_term(f"{unit_id}:{role}:energy_stream", name, False),
        _zero(
            f"{unit_id}:{role}:adiabatic",
            read_slot("operation", name, "HeatFlow", "kW"),
            absolute_tolerance(0.0),
        ),
    ]


def _conversion_reactor_as_two_beds(
    entry: Mapping[str, Any], unit_id: str, built: BuiltCase, names: NameMap
) -> SubstitutionPlan:
    """Two adiabatic kinetic beds with a cold-shot mixer between them.

    Decision 15 (1): bed 1 takes the reactor's feed; the mixer takes bed 1's
    product and the cold shot and nothing else; bed 2 takes the mixer's product
    and gives the reactor's. The beds are PFRs with no energy stream (W16.2),
    and the mixer has no energy port. The entry names the three objects
    (``hysys_names``) and the IR ids of ``streams`` (feed, cold_shot, product);
    ``internal_streams`` defaults to probe 14's renderings, ``<bed 1> Outlet``
    and ``<bed 2> Inlet``.
    """
    unit = built.units[unit_id]
    bed1, mixer, bed2 = _object_names(entry, 3, ())
    roles = _stream_roles(entry, ("feed", "cold_shot", "product"), names)
    feed, cold, product = roles["feed"], roles["cold_shot"], roles["product"]
    if sorted(unit.inlets()) != sorted((feed, cold)) or unit.outlets() != [product]:
        raise CompletionError(
            f"{unit_id!r}: the reactor's feeds {unit.inlets()} and products"
            f" {unit.outlets()} are not the entry's {feed!r}, {cold!r} and {product!r}"
        )
    internal = dict(entry.get("internal_streams") or {})
    unknown = set(internal) - {"bed_1_outlet", "bed_2_inlet"}
    if unknown:
        raise CompletionError(
            f"{unit_id!r}: unknown internal streams {sorted(unknown)}"
        )
    bed1_out = str(internal.get("bed_1_outlet", f"{bed1} Outlet"))
    bed2_in = str(internal.get("bed_2_inlet", f"{bed2} Inlet"))
    objects = (
        PlannedObject("bed_1", bed1, "pfreactorop", (feed,), (bed1_out,)),
        PlannedObject("quench_mixer", mixer, "mixerop", (bed1_out, cold), (bed2_in,)),
        PlannedObject("bed_2", bed2, "pfreactorop", (bed2_in,), (product,)),
    )
    flow = "kgmole/h"
    total = read_slot("stream", bed2_in, "MolarFlow", flow)
    invariant = (
        *(
            _connections(
                f"{unit_id}:{o.role}:connections", o.hysys_name, o.feeds, o.products
            )
            for o in objects
        ),
        *_adiabatic_bed(unit_id, "bed_1", bed1),
        *_adiabatic_bed(unit_id, "bed_2", bed2),
        {
            # relative to the mixer's outlet flow, as probe 14's part 5 tests it
            "id": f"{unit_id}:quench_mixer:balance",
            "kind": "read",
            "form": "balance",
            "total": total,
            "parts": [
                read_slot("stream", bed1_out, "MolarFlow", flow),
                read_slot("stream", cold, "MolarFlow", flow),
            ],
            "tolerance": relative_tolerance(total),
            "when": list(WHEN_BASE_CASE),
        },
    )
    return SubstitutionPlan(
        unit_id,
        "conversion_reactor_as_two_beds",
        unit.type,
        objects,
        (("bed_1_outlet", bed1_out), ("bed_2_inlet", bed2_in)),
        (unit_id,),
        (unit.name,),
        tuple(
            s
            for s in _detached_streams(built, {unit_id})
            if s not in (feed, cold, product)
        ),
        (unit.energy,) if unit.energy else (),
        invariant,
    )


def _conversion_reactor_as_pfr(
    entry: Mapping[str, Any], unit_id: str, built: BuiltCase, names: NameMap
) -> SubstitutionPlan:
    """One adiabatic kinetic PFR with no energy stream (W16.2).

    Every feed of the reactor enters the PFR, and the reactor's one product is
    the PFR's; the PFR keeps the reactor's name unless the entry names it.
    """
    unit = built.units[unit_id]
    (name,) = _object_names(entry, 1, (unit.name,))
    products = unit.outlets()
    if len(products) != 1:
        raise CompletionError(f"{unit_id!r}: a PFR has one product, not {products}")
    feeds = tuple(unit.inlets())
    invariant = (
        _connections(f"{unit_id}:pfr:connections", name, feeds, products),
        *_adiabatic_bed(unit_id, "pfr", name),
    )
    return SubstitutionPlan(
        unit_id,
        "conversion_reactor_as_pfr",
        unit.type,
        (PlannedObject("pfr", name, "pfreactorop", feeds, tuple(products)),),
        (),
        (unit_id,),
        (unit.name,),
        tuple(
            s
            for s in _detached_streams(built, {unit_id})
            if s not in (*feeds, *products)
        ),
        (unit.energy,) if unit.energy else (),
        invariant,
    )


@dataclass(frozen=True)
class Member:
    """One member of D0's closed list: what it replaces, by what, and how."""

    id: str
    from_type: str
    to_types: tuple[str, ...]
    roles: tuple[str, ...]
    build: Callable[..., SubstitutionPlan] | None = None


ADDED_OUTLET = "added_outlet"
"""The fourth member of the list, made by :func:`plan_ports` (W16.1)."""

CLOSED_LIST: Mapping[str, Member] = {
    m.id: m
    for m in (
        Member(
            "fired_heater_as_heater",
            "dynamicfiredheaterop",
            ("heaterop",),
            ("heater",),
            _fired_heater_as_heater,
        ),
        Member(
            "conversion_reactor_as_two_beds",
            "conversionreactorop",
            ("pfreactorop", "mixerop", "pfreactorop"),
            ("bed_1", "quench_mixer", "bed_2"),
            _conversion_reactor_as_two_beds,
        ),
        Member(
            "conversion_reactor_as_pfr",
            "conversionreactorop",
            ("pfreactorop",),
            ("pfr",),
            _conversion_reactor_as_pfr,
        ),
        Member(ADDED_OUTLET, "", (), ()),
    )
}
"""D0's closed list of substitutions (W2; plan section 9.5, item 12)."""


def member_for(entry: Mapping[str, Any]) -> Member:
    """The member of the closed list a ``substitute_units`` entry asks for."""
    to = entry.get("to")
    to_types = (to,) if isinstance(to, str) else tuple(to or ())
    for member in CLOSED_LIST.values():
        if member.build and (member.from_type, member.to_types) == (
            entry.get("from"),
            to_types,
        ):
            return member
    raise CompletionError(
        f"{entry.get('unit_id')!r}: {entry.get('from')!r} -> {to!r} is not on"
        " D0's closed list of substitutions"
    )


def plan_substitutions(
    entries: Sequence[Mapping[str, Any]], built: BuiltCase, names: NameMap
) -> tuple[SubstitutionPlan, ...]:
    """Plan each ``substitute_units`` entry from D0's closed list.

    The built unit must have the entry's ``from`` type, no unit is substituted
    twice, and no name a substitution creates may be taken by an operation or a
    stream that stays (names compared without case).
    """
    plans: list[SubstitutionPlan] = []
    for entry in entries:
        unit_id = str(entry.get("unit_id"))
        if unit_id not in built.units:
            raise CompletionError(f"{unit_id!r} is no unit of the built case")
        if any(p.unit_id == unit_id or unit_id in p.remove_units for p in plans):
            raise CompletionError(f"{unit_id!r} is substituted twice")
        member = member_for(entry)
        if built.units[unit_id].type != member.from_type:
            raise CompletionError(
                f"{unit_id!r} is a {built.units[unit_id].type}, not a {member.from_type}"
            )
        plans.append(member.build(entry, unit_id, built, names))
    for plan in plans:  # whatever the order of the entries
        for other in plans:
            if other is not plan and plan.unit_id in other.remove_units:
                raise CompletionError(
                    f"{plan.unit_id!r} is substituted twice: also removed by the"
                    f" substitution of {other.unit_id!r}"
                )
    removed_ops = {o.casefold() for p in plans for o in p.remove_operations}
    removed_streams = {s.casefold() for p in plans for s in p.remove_streams}
    ops = {u.name.casefold() for u in built.units.values()} - removed_ops
    streams = {s.casefold() for s in built.material_streams} - removed_streams
    for plan in plans:
        for obj in plan.objects:
            if obj.hysys_name.casefold() in ops:
                raise CompletionError(f"the name {obj.hysys_name!r} is taken")
            ops.add(obj.hysys_name.casefold())
        for _, stream in plan.internal_streams:
            if stream.casefold() in streams:
                raise CompletionError(f"the stream name {stream!r} is taken")
            streams.add(stream.casefold())
    return tuple(plans)


# -- step 5: the outlets D0 adds (W16.1), then P2 --------------------------------


@dataclass(frozen=True)
class AddedOutlet:
    """An outlet D0 adds to a vessel or reactor built with only its drawn one."""

    unit_id: str
    unit_name: str
    port: str
    outlet: str
    hysys_name: str
    drawn: str
    """The HYSYS name of the vessel's drawn outlet, the one the fork attached: the
    scale of the no-flow term's tolerance (the outlet slack's brief, point 2)."""

    def entry(self) -> dict[str, str]:
        """The ``add_outlets`` entry of the completion block."""
        return {
            "unit_id": self.unit_id,
            "port": self.port,
            "outlet": self.outlet,
            "hysys_name": self.hysys_name,
            "invariant": "no_flow",
        }

    def record(self) -> dict[str, Any]:
        """The entry as ``d0_record.json`` records it: ``invariant`` holds the terms."""
        return {**self.entry(), "invariant": [dict(t) for t in self.invariant()]}

    def invariant(self) -> tuple[dict[str, Any], ...]:
        """The member ``added_outlet``: attached to its port, and a flow within
        tau = :data:`RELATIVE_TOLERANCE` x the base-case flow of the drawn outlet."""
        prefix = f"{self.unit_id}:{self.port}"
        flow = "kgmole/h"
        return (
            {
                "id": f"{prefix}:attached",
                "kind": "structure",
                "form": "port",
                "object": "operation",
                "name": self.unit_name,
                "port": self.port,
                "streams": [self.hysys_name],
                "when": list(WHEN_BASE_CASE),
            },
            _zero(
                f"{prefix}:no_flow",
                read_slot("stream", self.hysys_name, "MolarFlow", flow),
                relative_tolerance(read_slot("stream", self.drawn, "MolarFlow", flow)),
                WHEN_EVERY_POINT,
            ),
        )


def outlet_name(unit_id: str, port: str, taken: Iterable[str]) -> str:
    """``<IR id> Vent`` or ``<IR id> Liquid``, with `` 2``, `` 3``... if taken."""
    used = {t.casefold() for t in taken}
    base = f"{unit_id} {PHASE_OUTLETS[port][1]}"
    name, n = base, 1
    while name.casefold() in used:
        n += 1
        name = f"{base} {n}"
    return name


def plan_ports(
    built: BuiltCase,
    substitutions: Sequence[SubstitutionPlan],
    names: NameMap,
    graph: IRGraph | None = None,
) -> tuple[tuple[AddedOutlet, ...], Check]:
    """Step 5: the outlets D0 adds, then P2 on what remains after the plan.

    A remaining unit of :data:`PHASE_OUTLET_TYPES` with exactly one of its two
    phase outlets attached gets the other one (invariant ``no_flow``). P2 then
    fails on every other required port with no stream (a column needs one of
    its top products) and on every material stream attached to no unit. A phase
    outlet the rule does not cover gets the boolean target
    ``completion.add_outlets.<unit>.<port>``. The exception is a unit that an IR
    stream leaves while the fork left that stream unattached (``names.unattached``,
    located through ``graph``): the IR has a stream for an outlet there, so D0 adds
    nothing, and the port gets no target.
    """
    broken: set[str] = set()
    if graph is not None:
        for stream_id in names.unattached:
            stream = graph.streams[stream_id]
            if stream.from_unit:  # the outlet side only (review of stage 1, N2)
                broken.add(stream.from_unit)
    removed_units = {u for p in substitutions for u in p.remove_units}
    removed_streams = {s for p in substitutions for s in p.remove_streams}
    created = [s for p in substitutions for _, s in p.internal_streams]
    taken = [*built.material_streams, *created]
    outlets: list[AddedOutlet] = []
    questions = []
    for unit_id, unit in built.units.items():
        if unit_id in removed_units:
            continue
        table = PORTS[unit.type]
        attached = {p for p in (*table["in"], *table["out"]) if unit.ports.get(p)}
        phase = [p for p in PHASE_OUTLETS if p in attached]
        free = [
            port
            for side in ("in", "out")
            for port, rule in table[side].items()
            if rule == REQUIRED and port not in attached
        ]
        tops = [p for p, rule in table["out"].items() if rule == TOP]
        if tops and not attached & set(tops):
            free.append("/".join(tops))
        for port in free:
            if (
                unit.type in PHASE_OUTLET_TYPES
                and port in PHASE_OUTLETS
                and len(phase) == 1
                and unit_id not in broken
            ):
                name = outlet_name(unit_id, port, taken)
                taken.append(name)
                drawn = unit.ports[phase[0]][0]
                outlets.append(
                    AddedOutlet(
                        unit_id, unit.name, port, PHASE_OUTLETS[port][0], name, drawn
                    )
                )
                continue
            outlet_like = port in (*PHASE_OUTLETS, "HeavyLiquidProduct")
            vessel = unit.type in PHASE_OUTLET_TYPES or unit.type == "sep3op"
            if vessel and outlet_like and unit_id not in broken:
                key = f"completion.add_outlets.{unit_id}.{port}"
                why = (
                    f"the outlet {port} of {unit_id} ({unit.type}) holds no stream;"
                    " D0 adds a missing outlet itself only to a vessel or reactor"
                    " with two phase outlets of which one is attached (W16.1)"
                )
                target = _target(key, "boolean", False)
                questions.append(_question(key, "P2", [unit_id], why, [target]))
            else:
                key = f"units.{unit_id}.ports.{port}"
                why = (
                    f"the port {port} of {unit_id} ({unit.type}) holds no stream,"
                    " and D0 repairs no such port: the IR must be rebuilt"
                )
                if unit_id in broken:
                    why += " (an IR stream of this unit is attached to no unit)"
                questions.append(_question(key, "P2", [unit_id], why))
    attached_streams: set[str] = set()
    for unit_id, unit in built.units.items():
        if unit_id not in removed_units:
            attached_streams.update(s for ss in unit.ports.values() for s in ss)
    for plan in substitutions:
        for obj in plan.objects:
            attached_streams.update((*obj.feeds, *obj.products))
    attached_streams.update(o.hysys_name for o in outlets)
    remaining = [s for s in built.material_streams if s not in removed_streams]
    for stream in [*remaining, *created]:
        if stream not in attached_streams:
            stream_id = names.stream_id(stream) or stream
            key = f"streams.{stream_id}"
            why = f"the stream {stream!r} is attached to no unit"
            questions.append(_question(key, "P2", [stream_id], why))
    objects = [o for q in questions for o in q["objects"]]
    detail = {"added_outlets": [o.entry() for o in outlets]}
    check = Check(
        "P2", not questions, tuple(dict.fromkeys(objects)), tuple(questions), detail
    )
    return tuple(outlets), check


# -- step 6: P4, the tears against the cycles of the IR graph ---------------------


@dataclass(frozen=True)
class TearCheck:
    """The verdict on a set of tears against the cycles of the IR graph.

    ``tears`` are the tears as given; ``cycles`` the elementary cycles (stream
    ids); ``cuts`` maps each tear to the indices of the cycles it lies on;
    ``off_cycle`` lists the tears on no cycle, ``unknown`` the tears that are no
    stream of the graph, and ``uncut`` the indices of the cycles no tear lies on.
    """

    tears: tuple[str, ...]
    cycles: tuple[tuple[str, ...], ...]
    cuts: Mapping[str, tuple[int, ...]]
    off_cycle: tuple[str, ...]
    unknown: tuple[str, ...]
    uncut: tuple[int, ...]

    @property
    def every_tear_cuts_a_cycle(self) -> bool:
        """The schemas' preflight item: each tear lies on a cycle of the graph."""
        return not self.off_cycle and not self.unknown

    @property
    def every_cycle_cut(self) -> bool:
        """No cycle is left without a tear (the graph minus the tears is acyclic)."""
        return not self.uncut

    def check(self) -> Check:
        """P4 as a :class:`Check`, with one question on ``completion.tears``."""
        tears = list(self.tears)
        if self.every_tear_cuts_a_cycle and self.every_cycle_cut:
            detail = {"cuts": {t: list(i) for t, i in self.cuts.items()}}
            return Check("P4", True, (), (), detail)
        parts = []
        if self.off_cycle or self.unknown:
            parts.append(
                f"the tears {[*self.off_cycle, *self.unknown]} lie on no cycle of the IR graph"
            )
        if self.uncut:
            parts.append(f"{len(self.uncut)} cycle(s) of the IR graph have no tear")
        candidates = [
            {
                "value": list(self.cycles[i]),
                "source": "derived:an elementary cycle of the IR graph that no tear cuts",
                "note": "one stream of this cycle cuts it",
            }
            for i in self.uncut
        ]
        objects = [*self.off_cycle, *self.unknown]
        objects += [s for i in self.uncut for s in self.cycles[i]]
        key = "completion.tears"
        target = _target(key, "list: stream_id", tears)
        question = _question(key, "P4", objects, "; ".join(parts), [target], candidates)
        detail = {
            "off_cycle": list(self.off_cycle),
            "uncut": [list(self.cycles[i]) for i in self.uncut],
        }
        return Check("P4", False, tuple(dict.fromkeys(objects)), (question,), detail)


def check_tears(graph: IRGraph, tears: Iterable[str]) -> TearCheck:
    """Check each tear (an IR stream id) against the elementary cycles."""
    tears = list(dict.fromkeys(str(t) for t in tears))
    cycles = tuple(simple_cycles(graph))
    unknown = tuple(t for t in tears if t not in graph.streams)
    cuts = {
        t: tuple(i for i, cycle in enumerate(cycles) if t in cycle)
        for t in tears
        if t in graph.streams
    }
    off_cycle = tuple(t for t, idx in cuts.items() if not idx)
    cut = {i for idx in cuts.values() for i in idx}
    uncut = tuple(i for i in range(len(cycles)) if i not in cut)
    return TearCheck(tuple(tears), cycles, cuts, off_cycle, unknown, uncut)


# -- step 7: the verdict, or stop (b) ---------------------------------------------


@dataclass(frozen=True)
class Preflight:
    """The four checks; the run goes on only when every one has passed."""

    checks: tuple[Check, ...]

    @property
    def passed(self) -> bool:
        return all(c.passed is True for c in self.checks)

    @property
    def stopped(self) -> bool:
        """True when a check failed: stop (b)."""
        return any(c.passed is False for c in self.checks)

    def questions(self) -> list[dict[str, Any]]:
        """Deep copies: an answer filled in one document changes no other."""
        return [copy.deepcopy(dict(q)) for c in self.checks for q in c.questions]

    def record(self) -> dict[str, Any]:
        return {"passed": self.passed, "checks": [c.record() for c in self.checks]}


def questions_file(run_name: str, run_id: str, preflight: Preflight) -> dict[str, Any]:
    """``questions.json`` of stop (b) (``MANIFEST_SCHEMAS.md`` section 11)."""
    if not preflight.stopped:
        raise CompletionError("no preflight check failed: there is no stop (b)")
    return {
        "run_name": run_name,
        "run_id": run_id,
        "stop": "b",
        "stage": "D0",
        "questions": preflight.questions(),
    }


@dataclass(frozen=True)
class CompletionPlan:
    """Steps 2 to 6 on the built case: the checks and what D0 will do."""

    column_check: Check
    components: ComponentSets
    substitutions: tuple[SubstitutionPlan, ...]
    outlets: tuple[AddedOutlet, ...]
    port_check: Check
    tears: TearCheck
    completion: Mapping[str, Any]

    def preflight(self, species: Check | None = None) -> Preflight:
        """The four checks; P3 waits (``passed`` None) until it is given."""
        p3 = species or Check("P3", None, detail={"to_add": list(self.components.add)})
        return Preflight((self.column_check, self.port_check, p3, self.tears.check()))

    def completion_record(
        self, added: Mapping[str, str] | None = None
    ) -> dict[str, Any]:
        """The completion block as executed, for ``d0_record.json``.

        ``added`` maps each species added to its stored name (from
        :func:`check_species`); the package step, the energy streams and the
        tears are taken from the block as given.
        """
        add = [(added or {}).get(s, s) for s in self.components.add]
        record = {
            "add_components": add,
            "remove_components": list(self.components.remove),
            "substitute_units": [p.record() for p in self.substitutions],
            "add_outlets": [o.record() for o in self.outlets],
        }
        for key in ("property_package", "energy_streams", "tears"):
            if key in self.completion:
                record[key] = copy.deepcopy(self.completion[key])
        return record


def plan_completion(
    graph: IRGraph,
    names: NameMap,
    built: BuiltCase,
    completion: Mapping[str, Any],
    required: Sequence[str],
    package_names: Sequence[str],
) -> CompletionPlan:
    """Run steps 2 to 6 of D0 on values, in the approved order.

    ``completion`` is the manifest's completion block; ``required`` the design
    basis's ``components.required``; ``package_names`` ``pkg.Components.Names``
    read back before the basis change. Every IR unit must be a unit of the
    built case.
    """
    missing = [u for u in graph.units if u not in built.units]
    if missing:
        raise CompletionError(f"the IR units {missing} are not in the built case")
    types = {u: unit.type for u, unit in built.units.items()}
    column_check = check_column_units(graph, types)
    components = component_sets(required, package_names)
    substitutions = plan_substitutions(
        completion.get("substitute_units") or [], built, names
    )
    outlets, port_check = plan_ports(built, substitutions, names, graph)
    tears = check_tears(graph, [t["stream_id"] for t in completion.get("tears") or []])
    return CompletionPlan(
        column_check, components, substitutions, outlets, port_check, tears, completion
    )


# -- step 8: the handle table, component_order and d0_record.json ------------------


def handle_table(
    names: NameMap,
    plan: CompletionPlan,
    built: BuiltCase,
    *,
    operations: Sequence[str],
    material_streams: Sequence[str],
    energy_streams: Sequence[str] = (),
    created_energy: Mapping[str, str] | None = None,
    types: Mapping[str, str] | None = None,
) -> dict[str, Any]:
    """The handle table: IR id -> the name as HYSYS stores it after completion.

    ``operations``, ``material_streams`` and ``energy_streams`` are
    ``Operations.Names``, ``MaterialStreams.Names`` and ``EnergyStreams.Names``
    read back; ``created_energy`` maps a unit's IR id to the energy stream D0
    created for it; ``types`` maps a read-back operation name to its TypeName,
    which must equal the type expected (the re-check after a reopen). The
    expected names are the step-9 names, never the IR strings; a unit D0
    replaced keeps its key and holds its ``objects`` and ``internal_streams``,
    and a unit that got an outlet holds ``added_outlets``. A name that resolves
    to nothing, or two IR ids on one name, raise :class:`NameResolutionError`.
    """
    ops, mats, ens = list(operations), list(material_streams), list(energy_streams)
    replaced = {p.unit_id: p for p in plan.substitutions}
    removed = {u for p in plan.substitutions for u in p.remove_units if u != p.unit_id}
    removed_streams = {s for p in plan.substitutions for s in p.remove_streams}

    def live(
        wanted: str, pool: Sequence[str], what: str, rules: Sequence[str]
    ) -> NameMatch:
        match = resolve_name(wanted, pool, rules=rules)
        if match is None:
            raise NameResolutionError(
                f"the {what} {wanted!r} is not among the names read back"
            )
        return match

    def typed(name: str, expected: str) -> str:
        if types is None:
            return expected
        if types.get(name) != expected:
            raise NameResolutionError(
                f"{name!r} reads back as TypeName {types.get(name)!r}, not {expected!r}"
            )
        return expected

    op_rules, stream_rules = ("exact", "code_page"), ("exact", "code_page", "suffix_2")
    units: dict[str, Any] = {}
    for unit_id, expected in names.units.items():
        if unit_id in removed:
            continue
        if unit_id in replaced:
            sub = replaced[unit_id]
            objects = []
            for obj in sub.objects:
                m = live(obj.hysys_name, ops, "operation", op_rules)
                objects.append(
                    {
                        "role": obj.role,
                        "hysys_name": m.hysys_name,
                        "type": typed(m.hysys_name, obj.type),
                        "rule": m.rule,
                    }
                )
            internal = []
            for role, stream in sub.internal_streams:
                m = live(stream, mats, "stream", stream_rules)
                internal.append(
                    {"role": role, "hysys_name": m.hysys_name, "rule": m.rule}
                )
            units[unit_id] = {
                "substituted_by": sub.member,
                "objects": objects,
                "internal_streams": internal,
            }
            continue
        m = live(expected, ops, "operation", op_rules)
        entry: dict[str, Any] = {
            "hysys_name": m.hysys_name,
            "type": typed(m.hysys_name, built.units[unit_id].type),
            "rule": m.rule,
        }
        added = [o for o in plan.outlets if o.unit_id == unit_id]
        if added:
            entry["added_outlets"] = []
            for outlet in added:
                om = live(outlet.hysys_name, mats, "stream", stream_rules)
                entry["added_outlets"].append(
                    {"port": outlet.port, "hysys_name": om.hysys_name, "rule": om.rule}
                )
        units[unit_id] = entry
    streams: dict[str, Any] = {}
    for stream_id, match in names.streams.items():
        if match.hysys_name in removed_streams:
            continue
        m = live(match.hysys_name, mats, "stream", stream_rules)
        rule = match.rule if match.rule != "exact" else m.rule
        streams[stream_id] = {
            "hysys_name": m.hysys_name,
            "type": "material_stream",
            "rule": rule,
        }
    owners: dict[str, list[str]] = {}
    for stream_id, entry in streams.items():
        owners.setdefault(entry["hysys_name"], []).append(stream_id)
    twice = {n: ids for n, ids in owners.items() if len(ids) > 1}
    if twice:
        raise NameResolutionError(f"IR streams on one stored name: {twice}")
    energy: dict[str, Any] = {}
    for unit_id, stream in (created_energy or {}).items():
        m = live(stream, ens, "energy stream", op_rules)
        energy[unit_id] = {
            "hysys_name": m.hysys_name,
            "type": "energy_stream",
            "rule": m.rule,
        }
    return {"units": units, "streams": streams, "energy_streams": energy}


def d0_record(
    *,
    run_name: str,
    run_id: str,
    inputs: Mapping[str, Any],
    preflight: Preflight,
    completion: Mapping[str, Any],
    handle_table: Mapping[str, Any],
    component_order: Sequence[str],
    base_case_id: str | None = None,
) -> dict[str, Any]:
    """``d0_record.json`` (run plan section 3).

    ``inputs`` holds the sha256 of the ``.hsc`` and of the IR files;
    ``completion`` is :meth:`CompletionPlan.completion_record`;
    ``base_case_id`` stays None until the base-case store exists (an open hook).
    """
    return {
        "run_name": run_name,
        "run_id": run_id,
        "inputs": copy.deepcopy(dict(inputs)),
        "preflight": preflight.record(),
        "completion": copy.deepcopy(dict(completion)),
        "handle_table": copy.deepcopy(dict(handle_table)),
        "component_order": list(component_order),
        "base_case_id": base_case_id,
    }
