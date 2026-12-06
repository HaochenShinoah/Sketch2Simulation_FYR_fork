"""The fold of a drawn reflux return (amendment 20, 20.2.2): one function over the fork's record.

A column of this sprint has its own condenser and reboiler, so a stream that a drawn tee
returns from the column's distillate to its top tray is the reflux that the condenser
already makes. :func:`fold_returns` finds such returns in the fork's record by structure
only (unit types, product roles, feed places and connections; never a unit's or a
stream's name or label) and folds those that the narrow rule of 20.2.2, point 2 allows.
Only the returned stream goes: from the fork's step 7 unit view, from its step 9 topology
and from the read build (``d0_driver.read_fork_build``). No unit is removed, no stream is
renamed and no inlet is re-pointed, so every unit of the fork keeps its handle (the
preferred form of 20.2.2, point 4). Every other return it finds is a named stop with a
question (20.2.2, point 3): :class:`~.d0_driver.DrawnRefluxReturn`, or
:class:`DrawnBoilupReturn` for a return from the bottoms.

Finding a return. From each feed of a column, upstream through units that are not columns,
to a product of the same column: the first tee met (with one inlet, any number of
outlets) is the way's tee, and every other unit of the way (a further tee too) has one
inlet and one outlet. A way to the column's ``distillate`` or ``overhead_vapour`` is a return
only through a tee; a way to its ``bottoms`` is a return through a tee, a heater or both.
A way to any other product (a side draw, a water draw) is not found: it stays at the
driver's stop ``two_column_feeds``, as before the fold.

The stops, each with its reason, are checked in this order: ``drawn_boilup_return``
(``bottoms_loop``) first; then ``drawn_reflux_return`` with the reasons of
:data:`REASONS`, in their order. A return that passes them all is folded: it enters the
column on tray stage 1; a tee with one inlet makes it directly; the tee's inlet comes from
the same column's distillate, directly or through units that are each a pump, a valve
or a mixer, with one inlet and one outlet (amendment 24, 24.2, item 4); the tee has
another outlet; no answer with origin ``user_added`` names the returned stream or the
tee's split; and step 7 and step 9 hold the returned stream where the build has it.

:func:`fold_returns` is pure: no HYSYS, no model call, no file written, and its inputs stay
unchanged. The same input gives the same output, and :func:`dump_json` gives the same
bytes. The structure step is the fold's one HYSYS part, two calls per fold on the work copy
of the case: :func:`structure_calls` lists them, and :func:`apply_structure` makes them and
reads back.
"""

from __future__ import annotations

import copy
import json
import re
from collections import Counter
from collections.abc import Callable, Iterable, Mapping, Sequence
from dataclasses import dataclass
from typing import Any

from ..completion import ir_graph, simple_cycles
from ..completion_exec import TRAY_SECTION, TRAY_SECTIONS
from ..hysys import SessionError
from ..hysys.com_facts import load_registry
from .d0_driver import (
    COLUMN_TYPES,
    TEE_TYPES,
    D0DriverStop,
    DrawnRefluxReturn,
    ForkBuild,
    match_stream,
    match_unit,
    traceback_text,
)

RULE = {"id": "reflux_fold", "version": 2}
"""The rule's id and version, in every fold record. Version 2 (amendment 24, 24.2): a
mixer with one inlet and one outlet passes on the way, as a pump or a valve does."""

REFLUX_CODE = DrawnRefluxReturn.code
BOILUP_CODE = "drawn_boilup_return"
BOILUP_REASON = "bottoms_loop"
REASONS = (
    "overhead_vapour",
    "unit_after_tee",
    "unit_on_the_way",
    "enters_by_position",
    "not_stage_1",
    "no_onward_outlet",
    "two_returns_one_tee",
    "user_added_answer",
    "not_in_ir",
)
"""The reasons of the code ``drawn_reflux_return``, in the order they are checked."""

TOP_ROLES = ("distillate", "overhead_vapour")
BOTTOM_ROLES = ("bottoms",)
FOLDED_ROLE = "distillate"
WAY_TYPES = frozenset({"pumpop", "valveop", "mixerop"})
"""The types of unit that may lie between the column's distillate and the tee of a folded
return: a pump, a valve or a mixer (amendment 24, 24.2, item 4). Each such unit has one
inlet and one outlet, since :func:`_trace` follows no unit with another count."""
HEATER_TYPES = frozenset({"heaterop"})
"""A way from the bottoms through one of these, without a tee, is a boil-up return too."""
FOLD_STAGE = 1
USER_ADDED = "answers_to_questions"
"""The answer sheet's list whose entries have the origin ``user_added`` (USER_SHEET.md,
section 6)."""

WHY = {
    BOILUP_REASON: "it comes back from the column's bottoms (a drawn boil-up loop), which"
    " is not folded this week",
    "overhead_vapour": "the traced product is the column's overhead vapour, not its"
    " distillate",
    "unit_after_tee": "a unit lies between the tee and the column",
    "unit_on_the_way": "a unit that is not a pump, a valve or a mixer with one inlet and"
    " one outlet lies between the column and the tee",
    "enters_by_position": "it enters by a position: the template attaches such a feed"
    " another way, and its removal is not verified",
    "not_stage_1": "it enters on another stage than tray stage 1, or names no place",
    "no_onward_outlet": "the tee has no other outlet",
    "two_returns_one_tee": "one tee makes two returns",
    "user_added_answer": "an answer with origin user_added names the returned stream or"
    " the tee's split",
    "not_in_ir": "the returned stream is not where the rule expects it in step 7 or step"
    " 9: the fork's files and its build disagree",
}
ASKED = {
    REFLUX_CODE: "how a drawn reflux return of a column is handled: the fold takes only a"
    " distillate that a tee with one inlet returns to tray stage 1, through pumps, valves"
    " or mixers with one inlet and one outlet only, beside an onward outlet (amendment"
    " 20, 20.2.2; amendment 24, 24.2)",
    BOILUP_CODE: "how a drawn boil-up return of a column is handled: a return from the"
    " bottoms is not folded this week (amendment 20, 20.2.2, point 3)",
}
NO_SPLIT = (
    "none: the tee keeps one outlet, so it has no split to write, no open slot and no"
    " search variable (amendment 20, 20.2.2, point 4)"
)
SPLIT_OF_ONWARD = "the tee's split over its onward outlets"


class DrawnBoilupReturn(D0DriverStop):
    """A feed of a column comes back from the same column's bottoms through a tee, a heater
    or both (amendment 20, 20.2.2, point 3): a drawn boil-up loop, not folded this week."""

    code = BOILUP_CODE


# -- the result ------------------------------------------------------------------------------


@dataclass(frozen=True)
class FoldedReturn:
    """One folded return. ``via`` holds (unit key, unit type) pairs in flow order;
    ``names`` the build's name of each key of the fold; ``hysys`` the names that step 9
    reads back (``column``, ``tee``, ``returned``, ``onward``) and the column's
    ``tray_section``: the structure step's arguments, since the folded build no longer
    holds the returned stream. ``removed`` says what the fold took out of each file."""

    column: str
    product: str
    role: str
    via: tuple[tuple[str, str], ...]
    tee: str
    returned: str
    stage: int
    onward: tuple[str, ...]
    one_outlet_tee: bool
    names: Mapping[str, str]
    hysys: Mapping[str, Any]
    removed: Mapping[str, Any]

    def record(self) -> dict[str, Any]:
        return {
            "column": self.column,
            "product": self.product,
            "role": self.role,
            "via": [{"unit": unit, "type": type_} for unit, type_ in self.via],
            "tee": self.tee,
            "returned": self.returned,
            "stage": self.stage,
            "onward": list(self.onward),
            "one_outlet_tee": self.one_outlet_tee,
            "split": NO_SPLIT if self.one_outlet_tee else SPLIT_OF_ONWARD,
            "names": dict(self.names),
            "hysys": copy.deepcopy(dict(self.hysys)),
            "removed": copy.deepcopy(dict(self.removed)),
        }


@dataclass(frozen=True)
class NotFolded:
    """A return found and not folded: its stop's ``code`` and ``reason``, and the entry
    of ``questions.json`` that asks about it."""

    code: str
    reason: str
    column: str
    returned: str
    question: Mapping[str, Any]

    def record(self) -> dict[str, Any]:
        return {
            "code": self.code,
            "reason": self.reason,
            "column": self.column,
            "returned": self.returned,
            "question": copy.deepcopy(dict(self.question)),
        }


@dataclass(frozen=True)
class FoldResult:
    """The folded step 7 (``unit_view``), step 9 (``topology``) and build, each equal to
    its input when nothing is folded; the folds; the returns not folded (the boil-up
    returns first); the fork's writes dropped with their object; the sheet's entries that
    named a removed object; the cycles of the unit view before and after, which only the
    fold record reads. When a return is not folded, ``cycles`` is empty: :meth:`stop`
    raises, stage ``d0`` writes no record, and ``completion.ir_graph`` does not run on a
    step 7 that a stop may have refused (R38: step 7's ends check, ``not_in_ir``)."""

    unit_view: dict[str, Any]
    topology: dict[str, Any]
    build: ForkBuild
    folds: tuple[FoldedReturn, ...]
    not_folded: tuple[NotFolded, ...]
    dropped_writes: tuple[dict[str, Any], ...]
    sheet_entries: tuple[dict[str, Any], ...]
    cycles: dict[str, list[list[str]]]

    def record(self) -> dict[str, Any]:
        """The fold record without the file hashes and the structure step (stage ``d0``
        adds ``folder``, ``hashes`` and ``structure``)."""
        return {
            "rule": dict(RULE),
            "folds": [fold.record() for fold in self.folds],
            "not_folded": [item.record() for item in self.not_folded],
            "dropped_writes": copy.deepcopy(list(self.dropped_writes)),
            "sheet_entries": copy.deepcopy(list(self.sheet_entries)),
            "cycles": copy.deepcopy(self.cycles),
        }

    def stop(self) -> None:
        """Raise the named stop of the first entry of ``not_folded``, with every entry's
        question; return when every return found was folded."""
        if not self.not_folded:
            return
        first = self.not_folded[0]
        kind = DrawnBoilupReturn if first.code == BOILUP_CODE else DrawnRefluxReturn
        listed = ", ".join(
            f"{item.column} <- {item.returned} ({item.code}: {item.reason})"
            for item in self.not_folded
        )
        raise kind(
            f"the fork's build returns a column's product to the column, and the fold of"
            f" amendment 20 does not take it: {listed}",
            [item.question for item in self.not_folded],
        )


# -- finding the returns ---------------------------------------------------------------------


@dataclass(frozen=True)
class _Way:
    """A return found: the column's feed ``returned``, traced to the column's ``product``
    of ``role``. ``via`` lies between the product and the tee (every unit of the way when
    there is no tee), ``after`` between the tee and the column, both in flow order;
    ``tee_outlet`` is the tee's outlet on the way; ``streams`` the way's streams in flow
    order."""

    column: str
    returned: str
    product: str
    role: str
    via: tuple[str, ...]
    tee: str | None
    tee_outlet: str | None
    after: tuple[str, ...]
    streams: tuple[str, ...]
    place: Mapping[str, Any]


def _products(build: ForkBuild, column: str) -> dict[str, str]:
    """The column's product streams with their roles (:meth:`ForkBuild.products_of`, the
    one table that the product trace of D0 reads too)."""
    return build.products_of(column)


def _trace(build: ForkBuild, column: str, feed: str) -> _Way | None:
    """The way from a feed of ``column`` back to one of its products, if the feed is a
    return (see the module's text); else None."""
    products = _products(build, column)
    stream, tee, tee_outlet = feed, None, None
    # going upstream, ``near`` gets the units met before the tee (between the tee and the
    # column), ``far`` those met after it (between the product and the tee)
    near: list[str] = []
    far: list[str] = []
    streams = [feed]
    while stream not in products:
        unit = build.producer(stream)
        if unit is None or unit not in build.units:
            return None
        type_ = build.units[unit].type
        if type_ in COLUMN_TYPES or unit in build.column_products:
            return None
        inlets = build.inlets(unit)
        if len(inlets) != 1:
            return None
        if type_ in TEE_TYPES and tee is None:
            tee, tee_outlet = unit, stream
        elif len(build.outlets(unit)) != 1:
            return None
        else:
            (near if tee is None else far).append(unit)
        stream = inlets[0]
        if stream in streams:
            return None
        streams.append(stream)
    role = products[stream]
    heater = any(build.units[u].type in HEATER_TYPES for u in near)
    if not (
        (role in TOP_ROLES and tee is not None)
        or (role in BOTTOM_ROLES and (tee is not None or heater))
    ):
        return None
    if tee is None:
        via, after = tuple(reversed(near)), ()
    else:
        via, after = tuple(reversed(far)), tuple(reversed(near))
    place = dict(build.feed_places.get(column, {}).get(feed, {}))
    return _Way(
        column,
        feed,
        stream,
        role,
        via,
        tee,
        tee_outlet,
        after,
        tuple(reversed(streams)),
        place,
    )


def _ways(build: ForkBuild) -> list[_Way]:
    """Every return of the build, by column and feed in the build's order."""
    found = []
    for column, feeds in build.column_feeds.items():
        for feed in feeds:
            way = _trace(build, column, feed)
            if way is not None:
                found.append(way)
    return found


def _onward(build: ForkBuild, way: _Way) -> list[str]:
    return [s for s in build.outlets(way.tee) if s != way.tee_outlet] if way.tee else []


def _typed(build: ForkBuild, units: Iterable[str]) -> list[dict[str, str]]:
    return [{"unit": u, "type": build.units[u].type} for u in units]


def _user_added(sheet: Any, build: ForkBuild, way: _Way) -> list[dict[str, Any]]:
    """The entries under ``answers_to_questions`` that name the returned stream or the
    tee (its split)."""
    if sheet is None:
        return []
    hits = []
    for where, entry in sheet.entries():
        if not str(where).startswith(USER_ADDED) or not isinstance(entry, Mapping):
            continue
        location = entry.get("location")
        if not isinstance(location, Mapping):
            continue
        kind, label = location.get("kind"), str(location.get("label", ""))
        if kind == "stream" and match_stream(build, label) == way.returned:
            names = "the returned stream"
        elif kind == "unit" and way.tee and match_unit(build, label) == way.tee:
            names = "the tee's split"
        else:
            continue
        hits.append({"where": str(where), "id": entry.get("id"), "names": names})
    return hits


def _ir_problems(
    way: _Way,
    build: ForkBuild,
    unit_view: Mapping[str, Any],
    topology: Mapping[str, Any],
) -> list[str]:
    """Where step 7, step 9 or the build's own skips disagree with the build about the
    returned stream: step 7 lists it once in the tee's ``streams_out`` (to the column) and
    once in the column's ``streams_in`` (from the tee), and nowhere else; step 9 holds its
    name (the build's) once in the tee's ``products`` and once in the column's ``feeds``,
    and nowhere else; no ``skip`` of the build names it."""
    key, tee, column = way.returned, str(way.tee), way.column
    problems = []
    name = build.streams.get(key)
    if name is None:
        problems.append(f"the build declares no stream {key!r} (add_stream)")
    records = (
        unit_view.get("units_unit_view") if isinstance(unit_view, Mapping) else None
    )
    units = {str(u.get("unit_id")): u for u in records or [] if isinstance(u, Mapping)}
    held = sorted(
        (unit_id, side)
        for unit_id, unit in units.items()
        for side in ("streams_in", "streams_out")
        for s in unit.get(side) or []
        if isinstance(s, Mapping) and str(s.get("id")) == key
    )
    wanted = sorted([(tee, "streams_out"), (column, "streams_in")])
    if held != wanted:
        problems.append(
            f"step 7 lists {key!r} at {held}, not once in the tee's streams_out and once"
            " in the column's streams_in"
        )
    else:
        out = next(s for s in units[tee]["streams_out"] if str(s.get("id")) == key)
        into = next(s for s in units[column]["streams_in"] if str(s.get("id")) == key)
        if out.get("to_unit") != column or into.get("from_unit") != tee:
            problems.append(
                f"step 7's ends of {key!r} are {out.get('to_unit')!r} and"
                f" {into.get('from_unit')!r}, not the column and the tee"
            )
    rows = topology.get("units") if isinstance(topology, Mapping) else None
    rows = rows if isinstance(rows, Mapping) else {}
    for unit in (tee, column):
        row = rows.get(unit)
        if not isinstance(row, Mapping) or not str(row.get("name") or "").strip():
            problems.append(f"step 9 has no row with a name for the unit {unit!r}")
    counts = {
        (str(unit_id), side): list(row.get(side) or []).count(name)
        for unit_id, row in rows.items()
        if isinstance(row, Mapping)
        for side in ("feeds", "products")
    }
    places = sorted(place for place, n in counts.items() for _ in range(n))
    if name is not None and places != sorted([(tee, "products"), (column, "feeds")]):
        problems.append(
            f"step 9 holds the name {name!r} at {places}, not once in the tee's products"
            " and once in the column's feeds"
        )
    skipped = [list(s) for s in build.skips if s[1] == key]
    if skipped:
        problems.append(f"the build skips a connection of {key!r}: {skipped}")
    return problems


def _verdict(
    way: _Way,
    build: ForkBuild,
    tees: Mapping[str, int],
    ways: Sequence[_Way],
    sheet: Any,
    unit_view: Mapping[str, Any],
    topology: Mapping[str, Any],
) -> tuple[str, str, dict[str, Any]] | None:
    """The stop of a return (its code, its reason and what the question adds), or None
    when the rule folds it."""
    if way.role in BOTTOM_ROLES:
        return BOILUP_CODE, BOILUP_REASON, {}
    if way.role != FOLDED_ROLE:
        return REFLUX_CODE, "overhead_vapour", {}
    if way.after:
        return REFLUX_CODE, "unit_after_tee", {"units": _typed(build, way.after)}
    odd = [u for u in way.via if build.units[u].type not in WAY_TYPES]
    if odd:
        return REFLUX_CODE, "unit_on_the_way", {"units": _typed(build, odd)}
    if way.place.get("position") is not None:
        return REFLUX_CODE, "enters_by_position", {}
    if way.place.get("stage") != FOLD_STAGE:
        return REFLUX_CODE, "not_stage_1", {}
    if not _onward(build, way):
        return REFLUX_CODE, "no_onward_outlet", {}
    if tees[str(way.tee)] > 1:
        others = [w.returned for w in ways if w.tee == way.tee and w is not way]
        return REFLUX_CODE, "two_returns_one_tee", {"other_returns": others}
    hits = _user_added(sheet, build, way)
    if hits:
        return REFLUX_CODE, "user_added_answer", {"entries": hits}
    problems = _ir_problems(way, build, unit_view, topology)
    if problems:
        return REFLUX_CODE, "not_in_ir", {"problems": problems}
    return None


def _names(build: ForkBuild, way: _Way) -> dict[str, str]:
    """The build's name of each unit and stream of a way, by key."""
    units = [way.column, *way.via, *([way.tee] if way.tee else []), *way.after]
    streams = [*way.streams, *_onward(build, way)]
    names = {u: build.units[u].name for u in units if u in build.units}
    names.update({s: build.streams.get(s, s) for s in streams})
    return names


def _question(
    way: _Way, build: ForkBuild, code: str, reason: str, detail: Mapping[str, Any]
) -> dict[str, Any]:
    word = "boilup" if code == BOILUP_CODE else "reflux"
    return {
        "id": f"q_{word}_return_{way.column}_{way.returned}",
        "about": way.column,
        "asked": ASKED[code],
        "why": f"{way.returned!r} comes back to the column {way.column!r} from its"
        f" {way.role} {way.product!r}: {WHY[reason]}",
        "code": code,
        "reason": reason,
        "column": way.column,
        "returned": way.returned,
        "product": way.product,
        "role": way.role,
        "via": _typed(build, way.via),
        "tee": way.tee,
        "after": _typed(build, way.after),
        "onward": _onward(build, way),
        "streams": list(way.streams),
        "place": dict(way.place),
        "names": _names(build, way),
        **copy.deepcopy(dict(detail)),
    }


# -- the fold --------------------------------------------------------------------------------


def _fold(
    way: _Way,
    build: ForkBuild,
    view: dict[str, Any],
    topo: dict[str, Any],
    folded: ForkBuild,
) -> dict[str, Any]:
    """Take the returned stream out of the copies (step 7, step 9, the build); return what
    was taken out."""
    key, tee, column = way.returned, str(way.tee), way.column
    name = build.streams[key]
    units = {str(u.get("unit_id")): u for u in view["units_unit_view"]}
    step7 = []
    for unit, side in ((tee, "streams_out"), (column, "streams_in")):
        units[unit][side] = [s for s in units[unit][side] if str(s.get("id")) != key]
        step7.append({"unit": unit, "list": side, "id": key})
    step9 = []
    for unit, side in ((tee, "products"), (column, "feeds")):
        topo["units"][unit][side].remove(name)
        step9.append({"unit": unit, "list": side, "name": name})
    gone = [list(c) for c in folded.connections if c[1] == key]
    folded.connections = [c for c in folded.connections if c[1] != key]
    folded.streams.pop(key)
    folded.column_feeds[column] = [s for s in folded.column_feeds[column] if s != key]
    place = folded.feed_places.get(column, {}).pop(key, None)
    return {
        "step7": step7,
        "step9": step9,
        "build": {
            "streams": [key],
            "connections": gone,
            "column_feeds": [{"column": column, "stream": key}],
            "feed_places": [{"column": column, "stream": key, "place": place}],
        },
    }


def _quoted(word: str) -> str:
    return r"""\[\s*(['"])""" + re.escape(word) + r"""\1\s*\]"""


def _item(word: str) -> str:
    return r"""\.Item\(\s*(['"])""" + re.escape(word) + r"""\1\s*\)"""


def _dropped_reason(
    write: Mapping[str, Any], way: _Way, build: ForkBuild
) -> str | None:
    """Why a write of the fork's build goes with the fold, if it does: it writes the
    returned stream, or the split of the tee (which names the removed outlet)."""
    code = str(write.get("code", ""))
    key, tee = way.returned, str(way.tee)
    name = build.streams.get(key, key)
    if re.search(r"streams" + _quoted(key), code) or re.search(_item(name), code):
        return "its object, the returned stream, is removed by the fold"
    tee_name = build.units[tee].name if tee in build.units else tee
    on_tee = re.search(r"units" + _quoted(tee), code) or re.search(
        _item(tee_name), code
    )
    if on_tee and "split" in f"{write.get('member', '')} {code}".lower():
        return (
            "it writes the tee's split, which names the removed outlet; the column's"
            " reflux specification carries the split (amendment 20, 20.2.2, point 14)"
        )
    return None


def _sheet_entries(sheet: Any, build: ForkBuild, way: _Way) -> list[dict[str, Any]]:
    """The sheet's entries that name the returned stream, and what became of each."""
    if sheet is None:
        return []
    found = []
    for where, entry in sheet.entries():
        location = entry.get("location") if isinstance(entry, Mapping) else None
        if (
            isinstance(location, Mapping)
            and location.get("kind") == "stream"
            and match_stream(build, str(location.get("label", ""))) == way.returned
        ):
            found.append(
                {
                    "where": str(where),
                    "id": entry.get("id"),
                    "names": way.returned,
                    "became": "it fills no slot: it names the returned stream, which"
                    " the fold removed; the column's reflux specification carries the"
                    " split (amendment 20, 20.2.2, point 14)",
                }
            )
    product = getattr(sheet, "product", None)
    label = product.get("stream") if isinstance(product, Mapping) else None
    if label is not None and match_stream(build, str(label)) == way.returned:
        found.append(
            {
                "where": "product.stream",
                "id": None,
                "names": way.returned,
                "became": "the sheet's product names the returned stream, which the fold"
                " removed: D0 then traces no product (untraced_product)",
            }
        )
    return found


def unit_cycles(unit_view: Mapping[str, Any]) -> list[list[str]]:
    """The cycles of the unit view's graph (``completion.ir_graph``,
    ``completion.simple_cycles``), each as its unit ids starting at its smallest id; each
    cycle once (parallel streams give one), sorted."""
    graph = ir_graph(unit_view)
    found = set()
    for cycle in simple_cycles(graph):
        units = [str(graph.streams[s].from_unit) for s in cycle]
        start = units.index(min(units))
        found.add(tuple(units[start:] + units[:start]))
    return [list(cycle) for cycle in sorted(found)]


def fold_returns(
    unit_view: Mapping[str, Any],
    topology: Mapping[str, Any],
    build: ForkBuild,
    *,
    sheet: Any = None,
) -> FoldResult:
    """Find the drawn returns of the fork's record and fold those that the rule allows (see
    the module's text). ``unit_view`` and ``topology`` are the parsed
    ``step7_unit_view.json`` and ``step9_topology.json``; ``build`` is the read build;
    ``sheet`` the answer sheet (``answers.AnswerSheet``; None: no stop on a ``user_added``
    answer and no sheet entries in the record). Works on copies."""
    view = copy.deepcopy(dict(unit_view))
    topo = copy.deepcopy(dict(topology))
    folded = copy.deepcopy(build)
    ways = _ways(build)
    tees = Counter(str(w.tee) for w in ways if w.tee is not None)
    folds: list[FoldedReturn] = []
    stops: list[NotFolded] = []
    dropped: list[dict[str, Any]] = []
    entries: list[dict[str, Any]] = []
    for way in ways:
        verdict = _verdict(way, build, tees, ways, sheet, unit_view, topology)
        if verdict is not None:
            code, reason, detail = verdict
            question = _question(way, build, code, reason, detail)
            stops.append(NotFolded(code, reason, way.column, way.returned, question))
            continue
        removed = _fold(way, build, view, topo, folded)
        kept = []
        for write in folded.writes:
            why = _dropped_reason(write, way, build)
            if why is None:
                kept.append(write)
            else:
                dropped.append(
                    {
                        "line": write.get("line"),
                        "member": write.get("member"),
                        "origin": "fork_build",
                        "column": way.column,
                        "returned": way.returned,
                        "reason": why,
                    }
                )
        folded.writes = kept
        entries.extend(_sheet_entries(sheet, build, way))
        rows = topology["units"]
        name = build.streams[way.returned]
        onward = _onward(build, way)
        tee = str(way.tee)
        column_type = build.units[way.column].type
        folds.append(
            FoldedReturn(
                column=way.column,
                product=way.product,
                role=way.role,
                via=tuple((u, build.units[u].type) for u in way.via),
                tee=tee,
                returned=way.returned,
                stage=FOLD_STAGE,
                onward=tuple(onward),
                one_outlet_tee=len(onward) == 1,
                names=_names(build, way),
                hysys={
                    "column": str(rows[way.column]["name"]),
                    "tray_section": TRAY_SECTIONS.get(column_type, TRAY_SECTION),
                    "tee": str(rows[tee]["name"]),
                    "returned": name,
                    "onward": [str(n) for n in rows[tee]["products"] if n != name],
                },
                removed=removed,
            )
        )
    stops.sort(key=lambda item: item.code != BOILUP_CODE)
    # The cycles only without a stop: with one, no record is written, and ir_graph raises
    # on step 7's ends that disagree before the stop not_in_ir is given (R38, case (c)).
    cycles = (
        {} if stops else {"before": unit_cycles(unit_view), "after": unit_cycles(view)}
    )
    return FoldResult(
        unit_view=view,
        topology=topo,
        build=folded,
        folds=tuple(folds),
        not_folded=tuple(stops),
        dropped_writes=tuple(dropped),
        sheet_entries=tuple(entries),
        cycles=cycles,
    )


def dump_json(obj: Any) -> bytes:
    """A folded JSON file's bytes: two-space indent, UTF-8, one line end at the end.
    Nothing is sorted, so the fork's order stays."""
    return (json.dumps(obj, indent=2, ensure_ascii=False) + "\n").encode("utf-8")


# -- the structure step ----------------------------------------------------------------------

DELETE_FEED = "DeleteFeedStream"
REMOVE_STREAM = "MaterialStreams.Remove"
READS: Mapping[str, tuple[tuple[str, str, str], ...]] = {
    DELETE_FEED: (
        ("column", "AttachedFeeds", "get"),
        ("tray_section", "FeedStages.Names", "get"),
    ),
    REMOVE_STREAM: (
        ("flowsheet", "MaterialStreams.Names", "get"),
        ("unit_operation", "AttachedProducts.Names", "get"),
    ),
}
"""The two calls of the structure step, each with the registry entries of what is read
back after it (and, for the removal of the stream, before it)."""
GONE_BEFORE = (
    "not made: the stream was gone before the call; the tray section's DeleteFeedStream"
    " removes the feed and its exported main-flowsheet stream (registry"
    " tray_section.DeleteFeedStream.call)"
)


def structure_calls(fold: FoldResult) -> list[dict[str, Any]]:
    """The structure step's COM calls on the work copy of the case, in order: per fold,
    the removal of the returned feed from the column's tray section
    (``DeleteFeedStream`` of the column flowsheet's ``FeedStreams.Item``), then the removal
    of the returned stream from the main flowsheet. The names are those that step 9 reads
    back. ``expect`` holds what :func:`apply_structure` reads back."""
    calls = []
    for item in fold.folds:
        column, stream = item.hysys["column"], item.hysys["returned"]
        calls.append(
            {
                "object_kind": "tray_section",
                "object": f"{column}/{item.hysys['tray_section']}",
                "member": DELETE_FEED,
                "access": "call",
                "args": [
                    {
                        "object_kind": "column_flowsheet",
                        "object": column,
                        "member": "FeedStreams.Item",
                        "access": "get",
                        "args": [stream],
                    }
                ],
                "expect": {"column": column, "not_attached": stream},
            }
        )
        calls.append(
            {
                "object_kind": "flowsheet",
                "object": "",
                "member": REMOVE_STREAM,
                "access": "call",
                "args": [stream],
                "expect": {
                    "gone": stream,
                    "tee": item.hysys["tee"],
                    "tee_outlets": list(item.hysys["onward"]),
                },
            }
        )
    return calls


def _uses(call: Mapping[str, Any]) -> list[tuple[str, str, str]]:
    uses = [(str(call["object_kind"]), str(call["member"]), str(call["access"]))]
    for arg in call.get("args") or []:
        if isinstance(arg, Mapping):
            uses += _uses(arg)
    return uses


def _refused(call: Mapping[str, Any], registry: Any) -> list[str]:
    """Why a call may not be made: it is not one of the step's two calls, or a member it
    calls or reads back is not verified in the registry."""
    member = call.get("member")
    if member not in READS:
        return [f"{member!r} is not a call of the structure step ({sorted(READS)})"]
    return list(registry.check([*_uses(call), *READS[str(member)]]))


def refusals(calls: Sequence[Mapping[str, Any]], registry: Any) -> list[str]:
    """Why the structure step's ``calls`` may not be made, call by call: what
    :func:`apply_structure` refuses on, for a caller that checks before it opens the case
    (stage ``d0``'s ``make_fold``). Empty when every call may be made."""
    return [problem for call in calls for problem in _refused(call, registry)]


def _object(case: Any, lookup: Callable[[str, str], Any], kind: str, name: str) -> Any:
    if kind == "flowsheet":
        return case.Flowsheet
    if kind in ("tray_section", "column_flowsheet"):
        return lookup(kind, name)
    return lookup("operation", name)


def _make(case: Any, lookup: Callable[[str, str], Any], call: Mapping[str, Any]) -> Any:
    target = _object(case, lookup, str(call["object_kind"]), str(call["object"]))
    args = [
        _make(case, lookup, arg) if isinstance(arg, Mapping) else arg
        for arg in call.get("args") or []
    ]
    *path, last = str(call["member"]).split(".")
    for part in path:
        target = getattr(target, part)
    if call["access"] == "call" or args:
        return getattr(target, last)(*args)
    return getattr(target, last)


def _listed(collection: Any) -> list[str]:
    """``collection.Names`` as strings (None counts as empty)."""
    raw = collection.Names
    return [] if raw is None else [str(name) for name in raw]


def _error(error: BaseException) -> str:
    return f"{type(error).__name__}: {error}"[:300]


def _read(
    line: dict[str, Any],
    key: str,
    read: Callable[[], list[str]],
    *,
    place: bool = True,
) -> list[str] | None:
    """One read-back into ``line``; a failed read is recorded with the place of its raise
    (``traceback``), a session error raised. ``place=False`` for a read whose failure
    fails no check: its text alone, so that a tolerated read never gives the stage's
    public record a code place."""
    try:
        value = read()
    except SessionError:
        raise
    except Exception as error:  # a COM error or a failed lookup: recorded
        entry = {"error": _error(error)}
        if place:
            entry["traceback"] = traceback_text(error)
        line["read_back"][key] = entry
        return None
    line["read_back"][key] = value
    return value


def _line(call: dict[str, Any]) -> dict[str, Any]:
    return {"call": call, "made": False, "ok": False, "read_back": {}, "error": None}


def _apply(
    case: Any,
    lookup: Callable[[str, str], Any],
    call: dict[str, Any],
    line: dict[str, Any],
) -> None:
    """Make one call and read back into ``line``."""
    expect = call.get("expect") or {}
    if call["member"] == REMOVE_STREAM:
        before = _read(
            line,
            "material_streams_before",
            lambda: _listed(case.Flowsheet.MaterialStreams),
        )
        if before is None:
            line["error"] = (
                "the main flowsheet's streams could not be read before the call"
            )
            return
        if expect.get("gone") not in before:
            line["note"] = GONE_BEFORE
    if "note" not in line:
        try:
            _make(case, lookup, call)
        except SessionError:
            raise
        except Exception as error:  # a COM error or a failed lookup ends the step
            line["error"] = _error(error)
            line["traceback"] = traceback_text(error)  # the place of the raise
            return
        line["made"] = True
    if call["member"] == DELETE_FEED:
        column = str(expect.get("column"))
        feeds = _read(
            line,
            "attached_feeds",
            lambda: _listed(lookup("operation", column).AttachedFeeds),
        )
        _read(  # read for the record; its failure fails no check
            line,
            "feed_stages",
            lambda: _listed(lookup("tray_section", str(call["object"])).FeedStages),
            place=False,
        )
        line["ok"] = feeds is not None and expect.get("not_attached") not in feeds
        if not line["ok"]:
            line["error"] = f"the column's feeds read back {feeds!r} after the call"
        return
    streams = _read(
        line, "material_streams", lambda: _listed(case.Flowsheet.MaterialStreams)
    )
    tee = str(expect.get("tee"))
    outlets = _read(
        line,
        "tee_outlets",
        lambda: _listed(lookup("operation", tee).AttachedProducts),
    )
    gone = streams is not None and expect.get("gone") not in streams
    onward = outlets is not None and sorted(outlets) == sorted(
        expect.get("tee_outlets") or []
    )
    line["ok"] = gone and onward
    if not line["ok"]:
        line["error"] = (
            f"the main flowsheet's streams read back {streams!r} and the tee's outlets"
            f" {outlets!r}; expected {expect.get('gone')!r} gone and the outlets"
            f" {expect.get('tee_outlets')!r}"
        )


def apply_structure(
    case: Any,
    calls: Sequence[Mapping[str, Any]],
    *,
    lookup: Callable[[str, str], Any],
    log: Callable[[str, dict[str, Any]], None],
    registry: Any = None,
) -> list[dict[str, Any]]:
    """Make the structure step's calls (:func:`structure_calls`) on the open work copy
    ``case`` and read back after each; one line per call, logged as ``fold_structure``:
    ``call``, ``made``, ``ok``, ``read_back``, ``error`` (and ``note`` for a call not
    made; ``traceback`` beside the ``error`` of a call or of a read that raised, the place
    of its raise, except for the read of ``FeedStages``, whose failure fails no check
    and keeps its text alone). After the tray section's removal of the feed, the column's
    ``AttachedFeeds`` must not hold the returned stream. The stream's removal is made only when
    ``MaterialStreams.Names`` still holds it (else the line is not made and says why);
    after it the stream must be gone, and the tee's ``AttachedProducts`` must be the
    onward streams.

    ``lookup`` is the spec loop's (``status.make_lookup``). ``registry`` defaults to the
    shipped one: a call whose member, or a member it reads back, is not verified there is
    refused, and then no call of the step is made. The first call that fails, or whose
    read-back is not as expected, ends the step. A session error (a deadline) is raised
    again once its line is logged, with the lines so far as the error's
    ``fold_structure``. No hold is taken and no release made: the caller decides."""
    registry = load_registry() if registry is None else registry
    copies = [copy.deepcopy(dict(call)) for call in calls]
    refused = [_refused(call, registry) for call in copies]
    lines: list[dict[str, Any]] = []
    if any(refused):
        for call, problems in zip(copies, refused):
            line = _line(call)
            line["error"] = (
                "refused before any call: " + "; ".join(problems)
                if problems
                else "not made: another call of the step was refused"
            )
            log("fold_structure", line)
            lines.append(line)
        return lines
    for call in copies:
        line = _line(call)
        try:
            _apply(case, lookup, call, line)
        except SessionError as error:
            line["error"] = _error(error)
            log("fold_structure", line)
            lines.append(line)
            error.fold_structure = lines  # type: ignore[attr-defined]
            raise
        log("fold_structure", line)
        lines.append(line)
        if not line["ok"]:
            break
    return lines
