"""D0 on the fork's build of a new case: its arguments, then ``completion_run.run_d0``.

Brief B-S1, step 9, with amendment 4, items 3, 6 and 7. The fork's build is read by code
only (RULES.md rule 16): its generated script ``fork/outputs/hysys_combined_latest.py``
is parsed with :mod:`ast` (never run, never shown to a model) for the units and their
HYSYS types, the streams, the connections, the energy streams, the columns' feeds and
products, and any value the build wrote. The answer sheet is read through
:mod:`.answers` only (amendment 4, item 1).

D0's arguments for a new case:

- ``package``: the answer sheet's package through :data:`PACKAGE_ALIASES` (the spelling
  that reads back from HYSYS); an unknown name is the named stop :class:`UnknownPackage`;
- ``required``: the answer sheet's components, which replace the fork's guessed list in
  full;
- ``columns``: per column, D0's two specifications (``clmcompfracspec`` and
  ``clmcomprecoveryspec``, on the answer sheet's product component, drawn on the column
  product that the product stream comes from), and each column's stage count and feed
  stage from the basis block (``hysys_stages`` and ``hysys_feed_stage``, the tray
  section's numbers, which stage ``basis`` chose or copied from the sheet); a basis
  block with no entry for a column is the named stop :class:`StageInputsMissing`; a
  column without exactly one feed is the named stop :class:`TwoColumnFeeds`, through
  :func:`check_column_feeds`, which stage ``basis`` also calls (amendment 29, 29.4,
  item 2);
- ``energy_streams``: per unit of the basis block's ``energy_streams`` (code's part of
  the block, made from the unit types after substitution), its utility by the DEFAULT
  rule :func:`utility_for` (``utility_by_temperature``) from an answered outlet
  temperature, with the settings workbook's own utility rows and ``sizing.dT_min_C``. A
  heater or cooler whose outlet temperature is not answered (in the long order it is a
  slot value of round 0, set after D0) takes the provisional rule
  :func:`utility_without_outlet`; the export chooses its utility again with
  :func:`utility_for` from the solved outlet (``stage.energy_stream_entry``; R-S1's
  request 13 (a));
- ``block``: the basis block's completion block as written, no key added and none
  replaced, so that the D0 record's ``inputs.hashes.completion_block`` equals
  ``read_block(<the basis block's block>).sha256`` (P3's pass rule; request 13 (b)). A
  unit D0 would have to substitute (a fired heater, a reactor) and that the block does
  not substitute is the named stop :class:`UnsupportedUnit`; the block's energy units and
  the build's must agree (:class:`EnergyUnitsDiffer`).

A named stop writes ``questions.json`` at the run folder's root (:func:`write_questions`)
and raises :class:`D0DriverStop`; nothing is written into HYSYS. Two named stops come from
the fork's build itself, which no answer of the sheet changes (:func:`stop_on_fork_build`,
which stage ``loop`` calls too): a stream that the fork's script left unconnected
(:class:`ForkSkipped`) and a Recycle block that the drawing holds (:class:`DrawnRecycle`).
"""

from __future__ import annotations

import ast
import hashlib
import json
import os
import re
import traceback
from collections.abc import Callable, Mapping, Sequence
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from .answers import AnswerSheet

SCRIPT_NAME = "hysys_combined_latest.py"
ENERGY_TYPES = frozenset({"pumpop", "compressor", "heaterop", "coolerop"})
"""The types whose ``EnergyStream`` takes a put (registry ``unit_operation.EnergyStream.put``;
``completion_exec.ENERGY_PORT_TYPES``)."""
COLUMN_TYPES = frozenset({"distillation"})
"""The column type this sprint handles: one distillation column with one feed, a
condenser and a reboiler (FREEZE.md rule 19)."""
SUBSTITUTED_TYPES = frozenset(
    {
        "dynamicfiredheaterop",
        "conversionreactorop",
        "equilibriumreactorop",
        "gibbsreactorop",
        "kineticreactorop",
        "pfreactorop",
    }
)
"""Types that a new case of this sprint cannot hold (no reaction; a fired heater needs
D0's substitution, which a new case does not plan)."""
HEATING, COOLING, POWER = "heating", "cooling", "power"
KIND_OF_TYPE = {
    "heaterop": HEATING,
    "coolerop": COOLING,
    "pumpop": POWER,
    "compressor": POWER,
}

PACKAGE_ALIASES: Mapping[str, str] = {
    "srk": "SRK",
    "soave-redlich-kwong": "SRK",
    "soave redlich kwong": "SRK",
    "peng-robinson": "Peng-Robinson",
    "peng robinson": "Peng-Robinson",
    "pr": "Peng-Robinson",
}
"""The package name a basis block may give, keyed without case, to the name D0
writes. "SRK" reads back "SRK" (registry ``fluid_package.PropertyPackageName.put.2``).
The Peng-Robinson name is the HYSYS list's; its read-back is not in the registry yet."""

SPEC_NAMES = ("{component} Purity", "{component} Recovery")
SPEC_TYPES = ("clmcompfracspec", "clmcomprecoveryspec")
VALUE_MEMBERS = frozenset(
    {
        "SetValue",
        "SetValues",
        "GoalValue",
        "IsActive",
        "DutyValue",
        "PressureDropValue",
        "ProductPressureValue",
    }
)
"""Members through which a build script would write a value (amendment 4, item 7);
besides these, a put of ``Value`` or of any member whose name ends in ``Value``, and a
``setattr`` call, count as writes (:func:`is_value_member`)."""

HELPERS = frozenset(
    {
        "add_unit",
        "add_stream",
        "connect",
        "connect_energy",
        "connect_column_feed",
        "connect_column_product",
        "skip",
    }
)
"""The fork's build helpers whose module-level calls the driver reads. Each argument is
bound by position or by keyword to the helper's parameter names (:data:`_PARAMS`). A call
of one of them that is not fully read (an unknown keyword, an argument given twice or
unpacked with ``*`` or ``**``, a value that is not a literal, too few or too many
arguments, a type that is not a ``TYPES`` key, a stage, position or phase that the
helper would refuse) stops the driver: :class:`ForkBuildUnreadable`; so does every call
of a helper that the script defines with other parameters than the fork's template."""


def is_value_member(name: str) -> bool:
    """A member through which a build script writes a value (a ``Get...`` member reads)."""
    return name in VALUE_MEMBERS or (
        name.endswith("Value") and not name.startswith(("Get", "get"))
    )


class D0DriverStop(RuntimeError):
    """A named stop before D0: ``questions`` go to ``questions.json``."""

    code = "stop"

    def __init__(self, message: str, questions: Sequence[Mapping[str, Any]] = ()):
        super().__init__(message)
        self.questions = [dict(q) for q in questions]


class UnknownPackage(D0DriverStop):
    code = "unknown_package"


class TwoColumnFeeds(D0DriverStop):
    code = "two_column_feeds"


class DrawnRefluxReturn(D0DriverStop):
    """The fork's build feeds a column's top product back to the column's top through a
    tee (:func:`reflux_returns`; REHEARSALS.md, C-R's request 4). D0 builds one feed per
    column, and the column's own condenser makes its reflux; how such a return is handled
    waits for the advising session's ruling."""

    code = "drawn_reflux_return"


class ForkSkipped(D0DriverStop):
    """The fork's script left a listed stream unconnected (its call ``skip(unit, stream,
    reason)``, read into ``ForkBuild.skips``), so D0 would build the case without that
    connection (REVIEW_C's R24; amendment 21A). One question per distinct skip, in the
    order of ``skips`` (:func:`skip_questions`). No code reads an answer to it: the way on
    is a drawing in which the stream has its place, then a new fork run (amendment 26,
    26.6, item 6; ``STRUCTURE.md``, section 11, limit 20). Raised by
    :func:`stop_on_fork_build`, before :class:`DrawnRecycle`: in :func:`d0_arguments` after
    the fold and the check of a drawn reflux return, before every other check."""

    code = "fork_skipped"


def skip_question(
    build: ForkBuild, unit: str, stream: str, reason: str
) -> dict[str, Any]:
    """The question of one skip of the fork's build: the unit's and the stream's keys and
    HYSYS names (None where the build has no such unit or stream) and the fork's reason."""
    found = build.units.get(unit)
    return {
        "id": f"q_skip_{unit}_{stream}",
        "about": unit,
        "asked": (
            f"the fork's script left stream {stream} unconnected at unit {unit} ({reason})."
            " No answer to this question is read: the way on is a drawing in which the"
            " stream has its place (for a fired heater: one burner feed, or none), then a"
            " new fork run"
        ),
        "unit": unit,
        "unit_name": found.name if found is not None else None,
        "stream": stream,
        "stream_name": build.streams.get(stream),
        "reason": reason,
    }


def skip_questions(build: ForkBuild) -> list[dict[str, Any]]:
    """The questions of :class:`ForkSkipped`, in the order of ``build.skips``, with no two
    of one id: a skip that the script repeats with the same reason is asked once, and a
    pair (unit, stream) skipped again for another reason takes a count in its id
    (``q_skip_<unit>_<stream>_2``). The fork's ``skip()`` keeps every call, repeats too."""
    questions: list[dict[str, Any]] = []
    asked: dict[tuple[str, str], int] = {}
    for unit, stream, reason in dict.fromkeys(tuple(skip) for skip in build.skips):
        question = skip_question(build, unit, stream, reason)
        count = asked[(unit, stream)] = asked.get((unit, stream), 0) + 1
        if count > 1:
            question["id"] = f"{question['id']}_{count}"
        questions.append(question)
    return questions


RECYCLE_TYPES = frozenset({"recycle"})
"""The HYSYS type of a Recycle block, as the fork's ``TYPES`` holds it (``"recycle":
["recycle"]``). In the fork's build such a unit is a block that the drawing itself holds:
D0 places its own Recycles later, in its record (``recycles``), never in the fork's
build."""


class DrawnRecycle(D0DriverStop):
    """The fork's build holds a unit of type ``recycle``: a Recycle block that the drawing
    itself holds (amendment 26, 26.6, item 4; ``STRUCTURE.md``, section 11, limit 19). D0
    places its own Recycle on every loop that it tears, so such a loop would hold two, and
    no order of the chain closes or reads the drawn one. One question per such unit, in
    the build's order (:func:`recycle_questions`); raised by :func:`stop_on_fork_build`
    after :class:`ForkSkipped`. Its code is not ``long_order``, whose question asks for
    R-S1's step."""

    code = "drawn_recycle"


def _named_streams(build: ForkBuild, streams: Sequence[str]) -> str:
    return (
        " and ".join(f"{build.streams.get(s) or s} ({s})" for s in streams)
        or "no stream"
    )


def recycle_question(build: ForkBuild, unit: str) -> dict[str, Any]:
    """The question of one Recycle block of the drawing: the block's key and HYSYS name,
    its inlets and outlets (stream keys, in the build's order) with their HYSYS names (None
    where the build declares no such stream), and what to change in the drawing."""
    inlets, outlets = build.inlets(unit), build.outlets(unit)
    name = build.units[unit].name
    return {
        "id": f"q_drawn_recycle_{unit}",
        "about": unit,
        "asked": (
            f"the drawing holds a Recycle block {name} ({unit}) from"
            f" {_named_streams(build, inlets)} to {_named_streams(build, outlets)}. D0"
            " places its own Recycle on each loop that it tears, so no order of this"
            " chain closes or reads a drawn one, and no answer to this question is read:"
            " draw the two streams as one, without the block, then a new fork run"
        ),
        "unit": unit,
        "unit_name": name,
        "inlets": inlets,
        "outlets": outlets,
        "stream_names": {s: build.streams.get(s) for s in (*inlets, *outlets)},
    }


def recycle_questions(build: ForkBuild) -> list[dict[str, Any]]:
    """The questions of :class:`DrawnRecycle`: one per unit of a type of
    :data:`RECYCLE_TYPES`, in the order of the build's units (the script's ``add_unit``
    calls)."""
    return [
        recycle_question(build, key)
        for key, unit in build.units.items()
        if unit.type in RECYCLE_TYPES
    ]


def stop_on_fork_build(build: ForkBuild) -> None:
    """The named stops of the fork's build itself, which no answer of the sheet changes: a
    stream that the fork's script left unconnected (:class:`ForkSkipped`; REVIEW_C's R24),
    then a Recycle block that the drawing holds (:class:`DrawnRecycle`; amendment 26, 26.6,
    item 4). One helper for both (26.6, item 5): stage ``d0`` calls it in
    :func:`d0_arguments` on the folded build, after the fold and the check of a drawn
    reflux return and before every other check; stage ``loop`` calls it after it has read
    the fork record and before its session. It reads the build only and writes nothing."""
    if build.skips:
        raise ForkSkipped(
            "the fork's build leaves streams unconnected that its script lists: "
            + "; ".join(
                f"{stream} at {unit} ({reason})"
                for unit, stream, reason in dict.fromkeys(
                    tuple(skip) for skip in build.skips
                )
            )
            + ". D0 would build the case without these connections",
            skip_questions(build),
        )
    questions = recycle_questions(build)
    if questions:
        raise DrawnRecycle(
            "the fork's build holds Recycle blocks that the drawing itself holds: "
            + "; ".join(f"{q['unit']} ({q['unit_name']})" for q in questions)
            + ". D0 places its own Recycle on each loop that it tears, and no order of"
            " the chain closes or reads a drawn one",
            questions,
        )


class UnsupportedUnit(D0DriverStop):
    code = "unsupported_unit"


class NoUtility(D0DriverStop):
    code = "no_utility"


class ForkBuildUnreadable(D0DriverStop):
    code = "fork_build_unreadable"


class StageInputsMissing(D0DriverStop):
    code = "stage_inputs_missing"


class NoBasisBlock(D0DriverStop):
    """The run folder holds no basis block: stage ``basis`` has not run."""

    code = "no_basis_block"


class BadBasisBlock(D0DriverStop):
    """The basis block is not of its format (``STRUCTURE.md`` 4.3)."""

    code = "bad_basis_block"


class UntracedProduct(D0DriverStop):
    """The answer sheet's product stream cannot be followed back to one of the
    column's products through single-inlet units (or one side of a unit with two sides,
    :data:`TWO_SIDES`), so the purity and recovery specifications would have no known
    draw."""

    code = "untraced_product"


class TooManyColumns(D0DriverStop):
    """A new case of this sprint has one distillation column (brief, step 9)."""

    code = "too_many_columns"


class EnergyStreamPresent(D0DriverStop):
    """The fork's build attached an energy stream (``connect_energy``) to a unit that D0
    gives one; D0 refuses a unit that holds one already."""

    code = "energy_stream_present"


class EnergyUnitsDiffer(D0DriverStop):
    """The basis block's ``energy_streams`` and the fork's build disagree: the block names
    a unit the build lacks, or one whose type (after substitution) takes no energy
    stream, or leaves out a unit whose type takes one and that holds none (D0 would build
    it without its duty)."""

    code = "energy_units_differ"


# -- the fork's build, read by code ------------------------------------------------------------


@dataclass(frozen=True)
class ForkUnit:
    key: str
    name: str
    type: str


@dataclass
class ForkBuild:
    """What the fork's generated script builds (its own calls, after its helpers)."""

    units: dict[str, ForkUnit] = field(default_factory=dict)
    streams: dict[str, str] = field(default_factory=dict)
    connections: list[tuple[str, str, str]] = field(default_factory=list)
    energy: dict[str, str | None] = field(default_factory=dict)
    column_feeds: dict[str, list[str]] = field(default_factory=dict)
    column_products: dict[str, dict[str, str]] = field(default_factory=dict)
    feed_places: dict[str, dict[str, dict[str, Any]]] = field(default_factory=dict)
    """Column, then feed stream: the ``stage`` and ``position`` that the script gave its
    ``connect_column_feed`` call (``None`` where it gave none)."""
    product_places: dict[str, dict[str, dict[str, Any]]] = field(default_factory=dict)
    """Column, then product stream: the ``role``, ``stage`` and ``phase`` of its
    ``connect_column_product`` call (``None`` where it gave none)."""
    skips: list[tuple[str, str, str]] = field(default_factory=list)
    writes: list[dict[str, Any]] = field(default_factory=list)
    unread: list[dict[str, Any]] = field(default_factory=list)

    def inlets(self, unit: str) -> list[str]:
        return [s for u, s, role in self.connections if u == unit and _is_inlet(role)]

    def outlets(self, unit: str) -> list[str]:
        return [
            s for u, s, role in self.connections if u == unit and not _is_inlet(role)
        ]

    def products_of(self, column: str) -> dict[str, str]:
        """The column's product streams with their roles: every ``connect_column_product``
        call, from ``product_places`` (by stream), then ``column_products`` (by role, so it
        holds only the last of two side draws)."""
        found = {
            stream: str(place.get("role"))
            for stream, place in self.product_places.get(column, {}).items()
        }
        for role, stream in self.column_products.get(column, {}).items():
            found.setdefault(stream, role)
        return found

    def producer(self, stream: str) -> str | None:
        for unit, s, role in self.connections:
            if s == stream and not _is_inlet(role):
                return unit
        for column in {**self.product_places, **self.column_products}:
            if stream in self.products_of(column):
                return column
        return None


def _is_inlet(role: str) -> bool:
    return role.endswith("_in")


def _literal(node: ast.AST) -> Any:
    try:
        return ast.literal_eval(node)
    except (ValueError, SyntaxError, TypeError):
        return None


def _call_name(node: ast.Call) -> str | None:
    return node.func.id if isinstance(node.func, ast.Name) else None


def read_fork_build(script: Path) -> ForkBuild:
    """Parse the fork's generated script (never run it). Its helper functions are
    skipped; its module-level calls are read in order. A helper call that is not fully
    read is the named stop :class:`ForkBuildUnreadable`."""
    try:
        tree = ast.parse(Path(script).read_text(encoding="utf-8"))
    except (OSError, SyntaxError, UnicodeDecodeError) as error:
        raise ForkBuildUnreadable(
            f"{script}: the fork's script cannot be read ({error})"
        ) from error
    types: dict[str, list[str]] = {}
    for node in tree.body:
        if isinstance(node, ast.Assign) and any(
            isinstance(t, ast.Name) and t.id == "TYPES" for t in node.targets
        ):
            value = _literal(node.value)
            if isinstance(value, dict):
                types = {str(k): list(v) for k, v in value.items()}
    build = ForkBuild()
    other = _helpers_defined_otherwise(tree)
    for node in tree.body:
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
            continue
        for call in [n for n in ast.walk(node) if isinstance(n, ast.Call)]:
            _read_call(call, types, build, other)
        for sub in ast.walk(node):
            target = None
            if isinstance(sub, ast.Assign):
                target = next(
                    (t for t in sub.targets if isinstance(t, ast.Attribute)), None
                )
            if isinstance(target, ast.Attribute) and is_value_member(target.attr):
                build.writes.append(
                    {
                        "member": target.attr,
                        "line": sub.lineno,
                        "code": ast.unparse(sub)[:200],
                    }
                )
    if build.unread:
        raise ForkBuildUnreadable(
            f"{script}: {len(build.unread)} call(s) of the fork's build helpers are not fully read",
            [
                {
                    "id": f"q_unread_line_{item['line']}",
                    "about": item["helper"],
                    "asked": "a build script whose helper calls take literal arguments, "
                    "by position or by the helper's parameter names",
                    "line": item["line"],
                    "code": item["code"],
                    "why": item["why"],
                }
                for item in build.unread
            ],
        )
    return build


def _unread(call: ast.Call, build: ForkBuild, why: str) -> None:
    build.unread.append(
        {
            "helper": _call_name(call),
            "line": call.lineno,
            "code": ast.unparse(call)[:200],
            "why": why,
        }
    )


_PARAMS: dict[str, tuple[tuple[str, ...], int]] = {
    "add_unit": (("key", "name", "type_names"), 3),
    "add_stream": (("key", "name"), 2),
    "connect": (("unit_key", "stream_key", "role"), 3),
    "connect_energy": (("unit_key", "name"), 1),
    "connect_column_feed": (("unit_key", "stream_key", "stage", "position"), 2),
    "connect_column_product": (
        ("unit_key", "stream_key", "role", "stage", "phase"),
        3,
    ),
    "skip": (("unit_key", "stream_key", "reason"), 3),
}
"""Each build helper's parameters in order, and how many of them have no default, as the
fork's template defines them (``sketch2sim/instructions/hysys_template_base.py``, which
rule 10 keeps unchanged; the generated script holds the same definitions). A call's
arguments are bound to these names by position and by keyword."""

POSITIONS = ("top", "bottom")
"""The ``position`` values of ``connect_column_feed`` (the template fails any other)."""

DRAW_PHASES = ("vapour", "vapor", "gas", "liquid", "water")
"""The phase names of ``connect_column_product`` (the template's ``_DRAW_PHASES``, any
case; it also takes a whole number)."""

_NOT_LITERAL = object()


def _literal_option(node: ast.AST) -> Any:
    """A literal value (``None`` included), else :data:`_NOT_LITERAL`."""
    try:
        return ast.literal_eval(node)
    except (ValueError, SyntaxError, TypeError):
        return _NOT_LITERAL


def _helpers_defined_otherwise(tree: ast.Module) -> dict[str, str]:
    """The helpers that the script defines at module level with other parameters than
    :data:`_PARAMS` (other names or order, another count of defaults, ``*args``,
    ``**kwargs`` or keyword-only parameters), each with its parameters as written."""
    other: dict[str, str] = {}
    for node in tree.body:
        if not isinstance(node, ast.FunctionDef) or node.name not in _PARAMS:
            continue
        a = node.args
        names = tuple(p.arg for p in (*a.posonlyargs, *a.args))
        expected, required = _PARAMS[node.name]
        if (
            names != expected
            or len(names) - len(a.defaults) != required
            or a.vararg
            or a.kwarg
            or a.kwonlyargs
        ):
            other[node.name] = ast.unparse(a)
    return other


def _bind(call: ast.Call, name: str, build: ForkBuild) -> dict[str, ast.AST] | None:
    """The call's arguments by the helper's parameter names; ``None`` (and the call
    listed as unread) when they cannot all be bound."""
    names, required = _PARAMS[name]
    if any(isinstance(a, ast.Starred) for a in call.args) or any(
        k.arg is None for k in call.keywords
    ):
        _unread(call, build, "arguments unpacked with * or **")
        return None
    if len(call.args) > len(names):
        _unread(call, build, f"more than {len(names)} arguments")
        return None
    bound: dict[str, ast.AST] = dict(zip(names, call.args))
    for keyword in call.keywords:
        if keyword.arg not in names:
            _unread(call, build, f"an unknown keyword argument {keyword.arg!r}")
            return None
        if keyword.arg in bound:
            _unread(call, build, f"the argument {keyword.arg!r} given twice")
            return None
        bound[keyword.arg] = keyword.value
    missing = [n for n in names[:required] if n not in bound]
    if missing:
        _unread(
            call, build, f"fewer than {required} arguments (no {', '.join(missing)})"
        )
        return None
    return bound


def _options(
    call: ast.Call, name: str, bound: Mapping[str, ast.AST], build: ForkBuild
) -> dict[str, Any] | None:
    """The values of the parameters that have a default (``None`` where not given);
    ``None`` (and the call listed as unread) when one is not a literal or is a value
    that the helper would refuse."""
    names, required = _PARAMS[name]
    values: dict[str, Any] = {}
    for key in names[required:]:
        value = _literal_option(bound[key]) if key in bound else None
        if value is _NOT_LITERAL:
            _unread(call, build, f"an argument {key!r} that is not a literal")
            return None
        values[key] = value
    stage = values.get("stage")
    if stage is not None and (
        isinstance(stage, bool) or not isinstance(stage, int) or stage < 1
    ):
        _unread(
            call, build, f"a stage {stage!r} that is not a whole number of 1 or more"
        )
        return None
    position = values.get("position")
    if position is not None and position not in POSITIONS:
        _unread(call, build, f"a position {position!r} that is not 'top' or 'bottom'")
        return None
    phase = values.get("phase")
    if phase is not None and not (
        (isinstance(phase, str) and phase.lower() in DRAW_PHASES)
        or (isinstance(phase, int) and not isinstance(phase, bool))
    ):
        _unread(call, build, f"a phase {phase!r} that the helper does not take")
        return None
    label = values.get("name")
    if name == "connect_energy" and label is not None and not isinstance(label, str):
        _unread(call, build, "an energy stream name that is not a literal string")
        return None
    return values


def _read_call(
    call: ast.Call,
    types: Mapping[str, list[str]],
    build: ForkBuild,
    other: Mapping[str, str] | None = None,
) -> None:
    name = _call_name(call)
    if (
        isinstance(call.func, ast.Attribute) and is_value_member(call.func.attr)
    ) or name == "setattr":
        build.writes.append(
            {
                "member": call.func.attr if name is None else name,
                "line": call.lineno,
                "code": ast.unparse(call)[:200],
            }
        )
        return
    if name not in HELPERS:
        return
    if other and name in other:
        _unread(
            call,
            build,
            f"the script defines {name}({other[name]}), not the fork template's "
            f"{name}({', '.join(_PARAMS[name][0])})",
        )
        return
    bound = _bind(call, name, build)
    if bound is None:
        return
    names, required = _PARAMS[name]
    args = {key: _literal(bound[key]) for key in names[:required]}
    checked = [
        value
        for key, value in args.items()
        if not (name == "add_unit" and key == "type_names")  # a TYPES subscript, below
    ]
    if not all(isinstance(a, str) for a in checked):
        _unread(call, build, "an argument that is not a literal string")
        return
    options = _options(call, name, bound, build)
    if options is None:
        return
    if name == "add_unit":
        type_ = None
        node = bound["type_names"]
        if (
            isinstance(node, ast.Subscript)
            and isinstance(node.value, ast.Name)
            and node.value.id == "TYPES"
        ):
            kind = _literal(node.slice)
            type_ = (types.get(kind) or [None])[0]
        elif isinstance(args["type_names"], (list, tuple)) and args["type_names"]:
            type_ = args["type_names"][0]
        if not isinstance(type_, str):
            _unread(call, build, "a unit type that is not a key of TYPES")
            return
        build.units[args["key"]] = ForkUnit(args["key"], args["name"], type_)
    elif name == "add_stream":
        build.streams[args["key"]] = args["name"]
    elif name == "connect":
        build.connections.append((args["unit_key"], args["stream_key"], args["role"]))
    elif name == "connect_energy":
        build.energy[args["unit_key"]] = options["name"]
    elif name == "connect_column_feed":
        column, stream = args["unit_key"], args["stream_key"]
        build.column_feeds.setdefault(column, []).append(stream)
        build.feed_places.setdefault(column, {})[stream] = options
    elif name == "connect_column_product":
        column, stream, role = args["unit_key"], args["stream_key"], args["role"]
        build.column_products.setdefault(column, {})[role] = stream
        build.product_places.setdefault(column, {})[stream] = {"role": role, **options}
    elif name == "skip":
        build.skips.append((args["unit_key"], args["stream_key"], args["reason"]))


# -- the basis block (STRUCTURE.md 4.3; BRIEF_B-S1_builder.md, task 5 (c)) -----------------

BASIS_FORMAT = "s2s-basis-block-1"
BASIS_FILE = "basis_block.json"
STAGE_BASES = ("theoretical", "trays")


@dataclass(frozen=True)
class BasisBlock:
    """The basis block of a run (``basis/<run_id>/basis_block.json``), as written by stage
    ``basis``: the package, the completion block, the required components, the columns'
    stage counts (``hysys_stages`` and ``hysys_feed_stage`` as the tray section takes
    them: the basis stage converts a theoretical count with :func:`hysys_stages`), the
    choices and the inputs."""

    path: Path
    run_id: str
    sha256: str
    data: dict

    @property
    def package(self) -> str:
        return str(self.data["package"])

    @property
    def block(self) -> dict:
        return dict(self.data["block"])

    @property
    def required(self) -> list[str]:
        return [str(c) for c in self.data["required"]]

    @property
    def columns(self) -> dict[str, dict]:
        return {str(k): dict(v) for k, v in self.data["columns"].items()}

    def record(self) -> dict[str, Any]:
        return {"path": str(self.path), "run_id": self.run_id, "sha256": self.sha256}


def basis_problems(data: Any) -> list[str]:
    """What keeps a file from being a basis block of ``STRUCTURE.md`` 4.3."""
    if not isinstance(data, Mapping):
        return ["the basis block is not a JSON object"]
    problems = []
    if data.get("format") != BASIS_FORMAT:
        problems.append(f"format is not {BASIS_FORMAT!r}")
    if not isinstance(data.get("package"), str) or not data.get("package"):
        problems.append("package is not a name")
    block = data.get("block")
    if not isinstance(block, Mapping):
        problems.append("block is not an object")
    else:
        to = (block.get("property_package") or {}).get("to")
        if to != data.get("package"):
            problems.append(f"block.property_package.to {to!r} is not the package")
    required = data.get("required")
    if not (
        isinstance(required, list)
        and required
        and all(isinstance(c, str) and c for c in required)
    ):
        problems.append("required is not a list of component names")
    columns = data.get("columns")
    if not isinstance(columns, Mapping):
        problems.append("columns is not an object")
    else:
        for key, column in columns.items():
            if not isinstance(column, Mapping):
                problems.append(f"columns.{key} is not an object")
                continue
            whole = [
                k
                for k in ("stages", "feed_stage", "hysys_stages", "hysys_feed_stage")
                if not (
                    isinstance(column.get(k), int)
                    and not isinstance(column.get(k), bool)
                )
            ]
            if whole:
                problems.append(f"columns.{key}: {whole} are not whole numbers")
            elif not 1 <= column["hysys_feed_stage"] <= column["hysys_stages"]:
                problems.append(f"columns.{key}: the feed tray lies outside the trays")
            if column.get("stages_basis") not in STAGE_BASES:
                problems.append(
                    f"columns.{key}: stages_basis is not one of {STAGE_BASES}"
                )
    return problems


def load_basis_block(folder: Path) -> BasisBlock:
    """The complete basis block with the greatest run id in ``basis/`` (``STRUCTURE.md``
    3.1: a stage reads the complete result with the greatest run id; never by folder
    time), or a named stop."""
    found = sorted(
        Path(folder, "basis").glob(f"*/{BASIS_FILE}"), key=lambda p: p.parent.name
    )
    if not found:
        raise NoBasisBlock(
            f"{Path(folder) / 'basis'} holds no {BASIS_FILE}: run stage basis first",
            [
                {
                    "id": "q_basis",
                    "about": "basis",
                    "asked": "a basis block of this run folder",
                }
            ],
        )
    path = found[-1]
    raw = path.read_bytes()
    try:
        data = json.loads(raw.decode("utf-8"))
    except (UnicodeDecodeError, ValueError) as error:
        raise BadBasisBlock(f"{path}: not JSON ({error})") from error
    problems = basis_problems(data)
    if problems:
        raise BadBasisBlock(
            f"{path}: " + "; ".join(problems),
            [
                {
                    "id": "q_basis_format",
                    "about": "basis",
                    "asked": "a basis block of its format",
                    "problems": problems,
                }
            ],
        )
    return BasisBlock(
        path, path.parent.name, hashlib.sha256(raw).hexdigest(), dict(data)
    )


# -- the arguments -----------------------------------------------------------------------------


def resolve_package(name: str) -> str:
    """The name D0 writes for an answer sheet's package; :class:`UnknownPackage` else."""
    key = " ".join(str(name).strip().lower().split())
    if key in PACKAGE_ALIASES:
        return PACKAGE_ALIASES[key]
    raise UnknownPackage(
        f"the package {name!r} is not in the alias table",
        [
            {
                "id": "q_package",
                "about": "property_package",
                "asked": "the package's HYSYS name",
            }
        ],
    )


def _norm(label: str) -> str:
    return re.sub(r"[^0-9a-z]+", "", str(label).lower())


def match_unit(build: ForkBuild, label: str) -> str | None:
    """The fork's unit key for a label of the answer sheet: the key equal after
    normalizing, else the one unit whose name's first word is the label; None when no
    unit or more than one matches."""
    want = _norm(label)
    if not want:
        return None
    exact = [k for k in build.units if _norm(k) == want]
    if len(exact) == 1:
        return exact[0]
    first = [
        k
        for k, u in build.units.items()
        if str(u.name).split() and _norm(str(u.name).split()[0]) == want
    ]
    return first[0] if len(first) == 1 else None


def match_stream(build: ForkBuild, label: str) -> str | None:
    """The fork's stream key for a stream label of the answer sheet: the key itself, the
    key ``S<label>``, or the stream's name."""
    for candidate in (str(label), f"S{label}"):
        if candidate in build.streams:
            return candidate
    want = _norm(label)
    for key, name in build.streams.items():
        if _norm(name) == want:
            return key
    return None


def answered_outlet_temperature(
    sheet: AnswerSheet, build: ForkBuild, unit: str
) -> float | None:
    """A unit's outlet temperature in C from the answer sheet: an entry at the unit's
    outlet, or at the stream the unit produces."""
    outlets = set(build.outlets(unit))
    for _, entry in sheet.entries():
        if entry.get("quantity") != "temperature" or entry.get("value") is None:
            continue
        loc = entry["location"]
        if (
            loc["kind"] == "unit"
            and match_unit(build, loc["label"]) == unit
            and loc.get("port") in (None, "outlet")
        ):
            return float(entry["value"])
        if loc["kind"] == "stream" and match_stream(build, loc["label"]) in outlets:
            return float(entry["value"])
    return None


@dataclass(frozen=True)
class Utility:
    name: str
    tag: str | None
    needs_tag: bool
    supply_C: float | None
    return_C: float | None


PROVISIONAL_RULE = "utility_without_outlet"
"""The rule name of a utility that D0 takes before the unit's outlet temperature is
known (:func:`utility_without_outlet`); the export chooses it again."""


def _utility_question(kind: str, unit: str | None, asked: str) -> dict[str, Any]:
    return {
        "id": f"q_utility_{unit}" if unit else f"q_utility_{kind}",
        "about": unit or kind,
        "kind": kind,
        "asked": asked,
    }


def utility_for(
    kind: str,
    outlet_C: float | None,
    utilities: Mapping[str, Utility],
    dT_min: float,
    *,
    unit: str | None = None,
) -> tuple[str, str]:
    """The DEFAULT rule ``utility_by_temperature`` (a rule, no constant of its own; the
    rows and ``dT_min`` are the settings workbook's): power takes Electricity; heating
    takes the steam row of the lowest supply temperature at least ``dT_min`` above the
    outlet, else Fired Heat; cooling takes Cooling Water when the outlet lies at least
    ``dT_min`` above its supply temperature, and Refrigeration otherwise. It follows the
    outlet end of A-S2's ``screening_sizing.utility_for_duty`` (the costing checks the
    inlet end too, at each solved point). Returns the utility and the reason. A named
    stop's question names ``unit`` when it is given (R-S1's request 13 (a))."""
    if kind == POWER:
        return (
            "Electricity",
            "DEFAULT utility_by_temperature: a pump or compressor runs on electricity",
        )
    if outlet_C is None:
        raise NoUtility(
            f"no outlet temperature is known for {unit or 'the unit'}, so no utility can"
            " be chosen",
            [_utility_question(kind, unit, "the unit's outlet temperature")],
        )
    if kind == HEATING:
        steams = sorted(
            (
                u
                for u in utilities.values()
                if u.name.endswith("Steam") and u.supply_C is not None
            ),
            key=lambda u: u.supply_C,
        )
        for steam in steams:
            if steam.supply_C >= outlet_C + dT_min:
                return steam.name, (
                    f"DEFAULT utility_by_temperature: the lowest steam supply ({steam.supply_C} C)"
                    f" at least dT_min {dT_min} K above the outlet {outlet_C} C"
                )
        if "Fired Heat" in utilities:
            return (
                "Fired Heat",
                f"DEFAULT utility_by_temperature: no steam reaches {outlet_C} C + dT_min",
            )
        raise NoUtility(
            f"no heating utility reaches {outlet_C} C",
            [
                _utility_question(
                    kind, unit, "a heating utility of the settings workbook"
                )
            ],
        )
    cw = utilities.get("Cooling Water")
    if cw is not None and cw.supply_C is not None and outlet_C - cw.supply_C >= dT_min:
        return "Cooling Water", (
            f"DEFAULT utility_by_temperature: the outlet {outlet_C} C lies at least dT_min {dT_min} K"
            f" above the cooling water's supply {cw.supply_C} C"
        )
    if "Refrigeration" in utilities:
        return (
            "Refrigeration",
            "DEFAULT utility_by_temperature: cooling water cannot reach the outlet",
        )
    raise NoUtility(
        f"no cooling utility reaches {outlet_C} C",
        [_utility_question(kind, unit, "a cooling utility of the settings workbook")],
    )


def condenser_utility_for(
    temperature_C: float | None,
    utilities: Mapping[str, Utility],
    dT_min: float,
    *,
    unit: str | None = None,
) -> tuple[str, str]:
    """The utility of a column's condenser by the plan's own rule for a cooling duty
    (A-S2's ``screening_sizing.utility_for_duty``: cooling water only when both of its
    ends clear the process by ``dT_min``, else the workbook's refrigeration row, a
    fallback). A condenser is isothermal (the screening sizing takes it at one
    temperature), so both process ends are ``temperature_C``: the cooling-water row
    serves it when the temperature lies at least ``dT_min`` above the row's supply and,
    where the row gives a return temperature, at least ``dT_min`` above its return; a
    row with a blank return is tested on its supply alone, as :func:`utility_for` tests
    a cooler's outlet. Otherwise the refrigeration row (``utility_fallback``). The rows
    and ``dT_min`` are the settings workbook's, found as :func:`utility_for` finds them;
    its stops stand: no temperature, or no row that serves, raises :class:`NoUtility`
    with the same question. The export takes it for the condenser alone
    (``stage.export_parts``), so the one utility that the search holds for the condenser
    serves every row whose top drifts by less than ``dT_min`` (order FIX-COND)."""
    if temperature_C is None:  # utility_for's own stop: no temperature, no utility
        return utility_for(COOLING, None, utilities, dT_min, unit=unit)
    cw = utilities.get("Cooling Water")
    if cw is not None and cw.supply_C is not None:
        ends = [("supply", cw.supply_C)]
        if cw.return_C is not None:
            ends.append(("return", cw.return_C))
        short = [(end, value) for end, value in ends if temperature_C - value < dT_min]
        if not short:
            return "Cooling Water", (
                "DEFAULT utility_by_temperature on both ends: the condenser is isothermal"
                f" at {temperature_C} C, at least dT_min {dT_min} K above the cooling"
                " water's "
                + " and ".join(f"{end} {value} C" for end, value in ends)
                + ("" if cw.return_C is not None else " (the row gives no return)")
            )
        why = (
            f"it lies less than dT_min {dT_min} K above the cooling water's "
            + " and ".join(f"{end} {value} C" for end, value in short)
            + ", so cooling water cannot serve it by the approach rule"
        )
    else:
        why = "the settings workbook gives no supply temperature of cooling water"
    if "Refrigeration" in utilities:
        return "Refrigeration", (
            "DEFAULT utility_fallback: the condenser is isothermal at"
            f" {temperature_C} C; {why}, and the refrigeration row is taken"
        )
    raise NoUtility(
        f"no cooling utility reaches {temperature_C} C",
        [
            _utility_question(
                COOLING, unit, "a cooling utility of the settings workbook"
            )
        ],
    )


def _taggable(row: Utility | None) -> bool:
    """D0 tags each energy stream whose utility needs a tag (``check_arguments``, point
    3): a row that needs one and gives none cannot be D0's."""
    return row is not None and (not row.needs_tag or bool(row.tag))


def utility_without_outlet(
    kind: str, utilities: Mapping[str, Utility], *, unit: str | None = None
) -> tuple[str, str]:
    """The DEFAULT rule ``utility_without_outlet`` for a heater or cooler whose outlet
    temperature is not answered: in the long order it is a slot value of round 0, set
    after D0, and D0 needs a utility for each energy stream it adds
    (``completion_run.check_arguments``, point 3). It takes the utility of the settings
    workbook that serves any outlet: heating Fired Heat, else the steam row of the highest
    supply temperature; cooling Refrigeration, else Cooling Water; a row that D0 cannot tag
    is passed over. The choice is provisional: the export takes :func:`utility_for` on
    the solved outlet temperature, which the cost reads (``stage.energy_stream_entry``).
    Power takes Electricity, as in :func:`utility_for`. R-S1's request 13 (a)."""
    if kind == POWER:
        return utility_for(POWER, None, utilities, 0.0)
    if kind == HEATING:
        steams = sorted(
            (
                u
                for u in utilities.values()
                if u.name.endswith("Steam") and u.supply_C is not None
            ),
            key=lambda u: -u.supply_C,
        )
        candidates = [utilities.get("Fired Heat"), *steams]
    else:
        candidates = [utilities.get("Refrigeration"), utilities.get("Cooling Water")]
    for row in candidates:
        if _taggable(row):
            return row.name, (
                f"DEFAULT {PROVISIONAL_RULE}: no outlet temperature is answered before"
                f" round 0, so D0 takes the {kind} utility that serves any outlet"
                f" ({row.name}), provisional until the export chooses by the solved"
                " outlet (utility_by_temperature)"
            )
    raise NoUtility(
        f"the settings workbook has no {kind} utility that D0 can tag",
        [_utility_question(kind, unit, f"a {kind} utility row with its HYSYS tag")],
    )


def utilities_from_workbook(content: Any) -> tuple[dict[str, Utility], float]:
    """The utility rows and ``sizing.dT_min_C`` of a loaded workbook (``loader.read_workbook``)."""
    from ..settings.catalogue import UTILITY_RULES

    rows = {}
    for row in content.wide["tbl_utilities"]:
        name = row.get("utility")
        rule = UTILITY_RULES.get(name)
        rows[name] = Utility(
            name,
            row.get("hysys_utility_tag") or None,
            bool(rule.needs_tag) if rule is not None else True,
            row.get("supply_T_C"),
            row.get("return_T_C"),
        )
    row = content.long.get("sizing.dT_min_C")
    dT_min = row.get("value") if row is not None else None
    if not isinstance(dT_min, (int, float)) or dT_min <= 0:
        raise NoUtility("the settings workbook gives no sizing.dT_min_C", [])
    return rows, float(dT_min)


def energy_name(unit: str) -> str:
    return "Q-" + re.sub(r"[^0-9A-Za-z-]+", "", unit)


@dataclass
class D0Arguments:
    block: dict[str, Any]
    required: list[str]
    package: str
    columns: dict[str, dict[str, Any]]
    energy_streams: dict[str, dict[str, Any]]
    defaults: list[dict[str, Any]] = field(default_factory=list)
    fork_writes: list[dict[str, Any]] = field(default_factory=list)
    fold: Any = None
    """``reflux_fold.FoldResult`` when the fork's step 7 and step 9 were given (stage
    ``d0``), else None. Its ``folds`` empty: the fork's record as it is."""

    def record(self) -> dict[str, Any]:
        return {
            "block": self.block,
            "required": self.required,
            "package": self.package,
            "columns": self.columns,
            "energy_streams": self.energy_streams,
            "defaults": self.defaults,
            # the line and the member only: the code text carries the build's values
            # (RULES.md rule 16; review 3, should-fix 8 (a))
            "fork_writes": [
                {"line": w.get("line"), "member": w.get("member")}
                for w in self.fork_writes
            ],
        }


TWO_SIDES: Mapping[str, Mapping[str, str]] = {
    "heatexop": {
        "tube_in": "tube",
        "tube_out": "tube",
        "shell_in": "shell",
        "shell_out": "shell",
    },
    "dynamicfiredheaterop": {
        "fired_in": "process",
        "fired_out": "process",
        "fuel_in": "fuel",
        "flue_gas_out": "fuel",
    },
}
"""The types with two sides, and the side of each role of the build's ``connect`` calls
(the fork template's ``PORTS``): the same table as ``agents.basis_agent.TWO_SIDES``. A
stream that leaves one side comes from the inlet on that side, never from the other."""


def same_side_inlets(build: ForkBuild, unit: str, outlet: str) -> list[str]:
    """The inlets of ``unit`` on the side that its outlet ``outlet`` leaves, when the unit's
    type has two sides (:data:`TWO_SIDES`) and the build's ``connect`` roles give the
    outlet one side; else an empty list."""
    known = build.units.get(unit)
    table = TWO_SIDES.get(known.type) if known is not None else None
    if table is None:
        return []
    sides = {
        table.get(role)
        for u, s, role in build.connections
        if u == unit and s == outlet and not _is_inlet(role)
    }
    if len(sides) != 1 or None in sides:
        return []
    (side,) = sides
    return [
        s
        for u, s, role in build.connections
        if u == unit and _is_inlet(role) and table.get(role) == side
    ]


def _column_draw(
    build: ForkBuild, column: str, product_stream: str | None, label: str
) -> str:
    """The column product (its stream's name) that the answer sheet's product comes from,
    followed upstream through single-inlet units that are not columns; through a unit
    with two sides (:data:`TWO_SIDES`) and more inlets, through the one inlet on the side
    that the stream leaves (:func:`same_side_inlets`). Every product of the column counts,
    each of two side draws included (:meth:`ForkBuild.products_of`). Anything else is the
    named stop :class:`UntracedProduct`: the product's stream is not in the build, the
    trace meets a unit with no or several inlets (on the stream's side), another column or
    a loop, or it ends without reaching one of the column's products."""
    by_stream = build.products_of(column)

    def stop(why: str) -> UntracedProduct:
        return UntracedProduct(
            f"the product stream {label!r} cannot be traced to a product of {column!r}: {why}",
            [
                {
                    "id": f"q_draw_{column}",
                    "about": column,
                    "asked": "which product of the column the answer sheet's product comes from",
                    "why": why,
                    "products": sorted(build.streams.get(s, s) for s in by_stream),
                }
            ],
        )

    if product_stream is None:
        raise stop("no stream of the fork's build has this label")
    stream, seen = product_stream, set()
    while True:
        if stream in by_stream:
            return build.streams.get(stream, stream)
        if stream in seen:
            raise stop(f"the trace runs in a loop at {stream!r}")
        seen.add(stream)
        unit = build.producer(stream)
        if unit is None:
            raise stop(f"{stream!r} has no producer in the fork's build")
        if unit in build.column_products or (
            unit in build.units and build.units[unit].type in COLUMN_TYPES
        ):
            raise stop(f"{stream!r} comes from another column, {unit!r}")
        inlets = build.inlets(unit)
        way = inlets if len(inlets) == 1 else same_side_inlets(build, unit, stream)
        if len(way) != 1:
            raise stop(f"{unit!r} on the way has {len(inlets)} inlets, not one")
        stream = way[0]


TEE_TYPES = frozenset({"teeop"})
TOP_PRODUCT_ROLES = ("distillate", "overhead_vapour")


@dataclass(frozen=True)
class RefluxReturn:
    """A drawn reflux return: the column's top product (``product``, of ``role``) runs,
    through the units ``via`` (each with one inlet and one outlet, in flow order), into
    the tee ``tee``, whose outlet ``returned`` feeds the same column at its top (``place``:
    the ``stage`` and ``position`` of that feed call) while its other outlets ``onward``
    go on."""

    column: str
    product: str
    role: str
    via: tuple[str, ...]
    tee: str
    returned: str
    onward: tuple[str, ...]
    place: dict[str, Any]

    def question(self, build: ForkBuild) -> dict[str, Any]:
        streams = (self.product, self.returned, *self.onward)
        units = (*self.via, self.tee)
        return {
            "id": f"q_reflux_return_{self.column}_{self.returned}",
            "about": self.column,
            "asked": "how a drawn reflux return of a column is handled "
            "(REHEARSALS.md, C-R's request 4)",
            "why": f"{self.returned!r} leaves the tee {self.tee!r}, whose inlet comes from "
            f"the column's {self.role} {self.product!r}, and feeds the column at its "
            "top: a second feed and a loop beside the reflux of the column's condenser",
            "product": self.product,
            "role": self.role,
            "via": list(self.via),
            "tee": self.tee,
            "returned": self.returned,
            "onward": list(self.onward),
            "place": dict(self.place),
            "names": {
                **{s: build.streams.get(s, s) for s in streams},
                **{u: build.units[u].name for u in units if u in build.units},
            },
        }


def reflux_returns(build: ForkBuild) -> list[RefluxReturn]:
    """Each feed of a column that is a drawn reflux return, read by code: the feed enters
    at the column's top (``stage`` 1 or ``position`` "top"), a tee makes it, and the tee's
    one inlet comes from the same column's distillate or overhead vapour, directly or
    through units with one inlet and one outlet that are not columns."""
    found: list[RefluxReturn] = []
    for column, feeds in build.column_feeds.items():
        top = {
            stream: role
            for role, stream in build.column_products.get(column, {}).items()
            if role in TOP_PRODUCT_ROLES
        }
        for feed in feeds:
            place = build.feed_places.get(column, {}).get(feed, {})
            if place.get("stage") != 1 and place.get("position") != "top":
                continue
            tee = build.producer(feed)
            unit = build.units.get(tee) if tee is not None else None
            if unit is None or unit.type not in TEE_TYPES:
                continue
            inlets = build.inlets(tee)
            if len(inlets) != 1:
                continue
            traced = _trace_to(build, inlets[0], top)
            if traced is None:
                continue
            product, via = traced
            found.append(
                RefluxReturn(
                    column=column,
                    product=product,
                    role=top[product],
                    via=via,
                    tee=tee,
                    returned=feed,
                    onward=tuple(s for s in build.outlets(tee) if s != feed),
                    place=dict(place),
                )
            )
    return found


def _trace_to(
    build: ForkBuild, stream: str, targets: Mapping[str, str]
) -> tuple[str, tuple[str, ...]] | None:
    """Follow ``stream`` upstream through units with one inlet and one outlet that are not
    columns until a stream of ``targets``: that stream and the units passed (in flow
    order), else ``None``."""
    via: list[str] = []
    seen: set[str] = set()
    while stream not in targets:
        if stream in seen:
            return None
        seen.add(stream)
        unit = build.producer(stream)
        if unit is None or unit not in build.units:
            return None
        if build.units[unit].type in COLUMN_TYPES or unit in build.column_products:
            return None
        inlets, outlets = build.inlets(unit), build.outlets(unit)
        if len(inlets) != 1 or len(outlets) != 1:
            return None
        via.append(unit)
        stream = inlets[0]
    return stream, tuple(reversed(via))


def fork_fold(
    build: ForkBuild,
    sheet: AnswerSheet | None,
    unit_view: Mapping[str, Any],
    topology: Mapping[str, Any],
) -> Any:
    """The fork's record through ``reflux_fold.fold_returns``, the one fold function
    (amendment 20, 20.2.2, point 5), as stage ``d0`` and stage ``loop`` read it: the
    ``FoldResult``, or the named stop of the first return that the fold does not take
    (``FoldResult.stop``). Nothing is written and the inputs stay as they are."""
    from . import reflux_fold  # it imports this module

    fold = reflux_fold.fold_returns(unit_view, topology, build, sheet=sheet)
    fold.stop()
    return fold


def check_column_feeds(build: ForkBuild) -> None:
    """D0's own test of the columns' feeds (amendment 29, 29.4, item 2): each column of
    the fork's build has exactly one feed in ``build.column_feeds``; else the named stop
    :class:`TwoColumnFeeds`, with one question for the first column, in the order of
    ``build.units``, that has not. Returns None when every column has one feed.
    :func:`d0_arguments` calls it on the build it checks (the folded build), after its
    checks of the build's units and before each column's stage inputs; stage ``basis``
    calls it on the folded build before its paid call (B-S2's
    ``basis_agent.COLUMN_FEEDS_FUNCTION`` finds it by its name), so the two stages run
    one test."""
    for key, unit in build.units.items():
        if unit.type not in COLUMN_TYPES:
            continue
        feeds = build.column_feeds.get(key, [])
        if len(feeds) != 1:
            raise TwoColumnFeeds(
                f"the column {key!r} has {len(feeds)} feeds in the fork's build;"
                " D0 takes one",
                [
                    {
                        "id": f"q_column_feeds_{key}",
                        "about": key,
                        "asked": "which single stream feeds the column. A stream"
                        " that comes back from the column's own overhead is a reflux"
                        " return, and the fold takes a return out only when its way"
                        " holds pumps, valves and mixers with one inlet",
                        "feeds": [build.streams.get(f, f) for f in feeds],
                    }
                ],
            )


def d0_arguments(
    build: ForkBuild,
    sheet: AnswerSheet,
    *,
    basis: BasisBlock,
    utilities: Mapping[str, Utility],
    dT_min: float,
    ir: Any = None,
) -> D0Arguments:
    """D0's arguments for a case, or a named stop. The package, the components, each
    column's stage count and feed stage, the substitutions, the tears and the units that
    take an energy stream come from the basis block, never from the sheet
    (``STRUCTURE.md`` 4.3), and the block goes to D0 as written; the sheet gives the
    product, its component, and any outlet temperature that the utility rule reads (a
    heater or cooler without one takes :func:`utility_without_outlet`). A unit of a type
    that D0 builds only by a substitution (a reactor, a fired heater) needs its entry in
    the block's ``substitute_units``; else it is a named stop by type.

    The fold first (amendment 20, 20.2.2, point 5; 20.10, point 11): given ``ir``, the
    fork's step 7 and step 9 (``completion_run.ForkIR``), the fork's record is read through
    :func:`fork_fold`. A return that the fold does not take is its named stop; every check
    below runs on the folded build, and the result's ``fold`` holds the fold. Without
    ``ir``, nothing is folded. Either way a drawn reflux return left in the build
    (:func:`reflux_returns`) is the named stop :class:`DrawnRefluxReturn`, before any other
    check; then the stops of the fork's build itself, through :func:`stop_on_fork_build`
    (amendment 26, 26.6, item 5): a stream that the fork's script left unconnected
    (``build.skips``) is the named stop :class:`ForkSkipped` (REVIEW_C's R24), and a unit of
    type ``recycle`` the named stop :class:`DrawnRecycle` (26.6, item 4), before every check
    that follows."""
    fold = None
    if ir is not None:
        fold = fork_fold(build, sheet, ir.unit_view, ir.topology)
        build = fold.build
    returns = reflux_returns(build)
    if returns:
        raise DrawnRefluxReturn(
            f"the fork's build returns a column's top product to its top through a tee "
            f"({', '.join(f'{r.column} <- {r.returned}' for r in returns)}): a second "
            "column feed and a loop that the column's own condenser already makes",
            [r.question(build) for r in returns],
        )
    stop_on_fork_build(build)
    block = json.loads(json.dumps(basis.block))
    substituted = {
        str(e.get("unit_id"))
        for e in block.get("substitute_units") or []
        if isinstance(e, Mapping)
    }
    odd = sorted(
        u.key
        for u in build.units.values()
        if u.type in SUBSTITUTED_TYPES and u.key not in substituted
    )
    if odd:
        raise UnsupportedUnit(
            f"the build holds {odd}, of a type that D0 builds only by a substitution of the basis block, and the block substitutes none of them",
            [
                {
                    "id": f"q_unit_{u}",
                    "about": u,
                    "asked": "a substitution of this unit in the basis block",
                    "type": build.units[u].type,
                }
                for u in odd
            ],
        )
    columns_in_build = sorted(
        k for k, u in build.units.items() if u.type in COLUMN_TYPES
    )
    if len(columns_in_build) > 1:
        raise TooManyColumns(
            f"the build holds {len(columns_in_build)} columns {columns_in_build}; a case of this chain has one",
            [
                {
                    "id": "q_columns",
                    "about": "columns",
                    "asked": "which one column the build stage completes",
                    "columns": columns_in_build,
                }
            ],
        )
    energy_units = block_energy_units(block)
    _check_energy_units(build, block, energy_units)
    attached = sorted(k for k in build.energy if k in energy_units)
    if attached:
        raise EnergyStreamPresent(
            f"the fork's build attached an energy stream to {attached}; D0 attaches them itself and refuses a unit that holds one",
            [
                {
                    "id": f"q_energy_{u}",
                    "about": u,
                    "asked": "a build without connect_energy on this unit",
                    "energy_stream": build.energy[u],
                }
                for u in attached
            ],
        )
    package = resolve_package(basis.package)
    required = basis.required
    defaults: list[dict[str, Any]] = []
    columns: dict[str, dict[str, Any]] = {}
    product = sheet.product
    product_stream = match_stream(build, product["stream"])
    # D0's own test of the columns' feeds, in the place of the lines it holds (amendment
    # 29, 29.4, item 2): one column at most comes here (TooManyColumns above), so the
    # test runs before that column's stage inputs, as those lines did
    check_column_feeds(build)
    for key, unit in build.units.items():
        if unit.type not in COLUMN_TYPES:
            continue
        given = basis.columns.get(key)
        if given is None:
            raise StageInputsMissing(
                f"the basis block gives no stage count for the column {key!r}",
                [
                    {
                        "id": f"q_stages_{key}",
                        "about": key,
                        "asked": "the column's stage count in the basis block",
                    }
                ],
            )
        draw = _column_draw(build, key, product_stream, str(product["stream"]))
        columns[key] = {
            "specs": [
                {
                    "name": name.format(component=product["component"]),
                    "type": type_,
                    "component": product["component"],
                    "draw": draw,
                }
                for name, type_ in zip(SPEC_NAMES, SPEC_TYPES)
            ],
            "stages": int(given["hysys_stages"]),
            "feed_stage": int(given["hysys_feed_stage"]),
        }
    energy_streams: dict[str, dict[str, Any]] = {}
    for key in energy_units:
        kind = KIND_OF_TYPE[type_after_substitution(build, block, key)]
        outlet = (
            answered_outlet_temperature(sheet, build, key) if kind != POWER else None
        )
        if kind != POWER and outlet is None:
            name, reason = utility_without_outlet(kind, utilities, unit=key)
            rule: dict[str, Any] = {"rule": PROVISIONAL_RULE, "kind": kind}
        else:
            name, reason = utility_for(kind, outlet, utilities, dT_min, unit=key)
            rule = {"rule": "utility_by_temperature"}
        row = utilities.get(name)
        energy_streams[key] = {
            "utility": name,
            "hysys_utility_tag": row.tag if row is not None and row.needs_tag else None,
            "needs_tag": bool(row.needs_tag)
            if row is not None
            else name != "Electricity",
            "hysys_name": energy_name(key),
        }
        defaults.append({**rule, "unit": key, "utility": name, "reason": reason})
        if rule["rule"] == PROVISIONAL_RULE:
            defaults[-1]["provisional"] = True
    # the block goes to D0 as the basis block wrote it: no key added or replaced, so
    # that P3's hash rule holds (R-S1's request 13 (b))
    return D0Arguments(
        block,
        required,
        package,
        columns,
        energy_streams,
        defaults,
        list(build.writes),
        fold,
    )


def block_energy_units(block: Mapping[str, Any]) -> list[str]:
    """The unit ids of the block's ``energy_streams``, in its order (code's part of the
    basis block, ``STRUCTURE.md`` 4.3)."""
    return [
        str(entry.get("unit_id"))
        for entry in block.get("energy_streams") or []
        if isinstance(entry, Mapping)
    ]


def type_after_substitution(
    build: ForkBuild, block: Mapping[str, Any], unit: str
) -> str | None:
    """A unit's HYSYS type as D0 builds it: the one type of its ``substitute_units``
    entry's ``to`` (a list, or a name), else the fork's type; None for a unit the block
    replaces by several objects or that the build lacks."""
    for entry in block.get("substitute_units") or []:
        if isinstance(entry, Mapping) and str(entry.get("unit_id")) == unit:
            to = entry.get("to")
            names = [to] if isinstance(to, str) else list(to or [])
            return str(names[0]) if len(names) == 1 else None
    found = build.units.get(unit)
    return found.type if found is not None else None


def _check_energy_units(
    build: ForkBuild, block: Mapping[str, Any], energy_units: Sequence[str]
) -> None:
    """The block's energy units against the build: each is a unit of the build whose
    type after substitution takes an energy stream, and each unit of such a type is
    among them (:class:`EnergyUnitsDiffer`). A unit the fork's build powered already
    stops here too when the block leaves it out: D0 would leave its stream untagged and
    its duty uncosted (the review of R-S1's request 13, item 4); when the block lists
    it, :class:`EnergyStreamPresent` stops it."""
    questions = []
    for unit in energy_units:
        if unit not in build.units:
            why = "the fork's build has no unit of this id"
        elif type_after_substitution(build, block, unit) not in ENERGY_TYPES:
            why = (
                f"its type after substitution, {type_after_substitution(build, block, unit)!r},"
                " takes no energy stream"
            )
        else:
            continue
        questions.append(
            {
                "id": f"q_energy_unit_{unit}",
                "about": unit,
                "asked": "an energy_streams entry that the build's unit types give",
                "why": why,
            }
        )
    for unit in build.units:
        if (
            type_after_substitution(build, block, unit) in ENERGY_TYPES
            and unit not in energy_units
        ):
            why = "its type takes an energy stream and the block gives it none"
            if unit in build.energy:
                why += (
                    "; the fork's build attached one, which D0 would leave untagged"
                    " and uncosted"
                )
            questions.append(
                {
                    "id": f"q_energy_unit_{unit}",
                    "about": unit,
                    "asked": "an energy_streams entry for this unit",
                    "why": why,
                }
            )
    if questions:
        raise EnergyUnitsDiffer(
            "the basis block's energy_streams and the fork's build disagree on "
            + ", ".join(q["about"] for q in questions),
            questions,
        )


def _column_answer(sheet: AnswerSheet, key: str, build: ForkBuild) -> Mapping[str, Any]:
    """The sheet's entry of the column ``key``: the one whose label :func:`match_unit`
    gives as ``key``; else, when the fork's build holds this one column and the sheet one
    column entry, that entry, as stage basis takes the stage count
    (``basis_agent.sheet_column``), so that an answered condenser type is not dropped
    when the label fails ``match_unit`` (amendment 70, 70.7, item 1 (d)); else none."""
    entries = [c for c in sheet.data["columns"] if isinstance(c, Mapping)]
    for col in entries:
        if match_unit(build, col["label"]) == key:
            return col
    columns = {k for k, u in build.units.items() if u.type in COLUMN_TYPES}
    if len(entries) == 1 and columns | set(build.column_products) == {key}:
        return entries[0]
    return {}


def hysys_stages(n_stages: int, feed_stage: int, partial: bool) -> tuple[int, int]:
    """Fenske's equilibrium stages (the reboiler one, a partial condenser one, counted
    from the top: ``case_basis.StageEstimate``) as the tray section's trays and feed tray
    (HYSYS counts neither the condenser nor the reboiler)."""
    top = 1 if partial else 0
    trays = max(1, int(n_stages) - 1 - top)
    feed = min(max(1, int(feed_stage) - top), trays)
    return trays, feed


def condenser_type(build: ForkBuild, column: str, sheet: AnswerSheet) -> str:
    """Total when the fork's record shows no overhead vapour product, partial otherwise
    (amendment 4, item 4); an answered condenser type wins (the sheet's column entry:
    :func:`_column_answer`)."""
    answer = _column_answer(sheet, column, build).get("condenser_type")
    if isinstance(answer, Mapping):
        return str(answer["value"])
    return (
        "partial"
        if "overhead_vapour" in build.column_products.get(column, {})
        else "total"
    )


def write_questions(
    folder: Path, stop: D0DriverStop, *, run_id: str, stage: str = "d0_driver"
) -> Path:
    """``questions.json`` at the run folder's root for a named stop of the driver, written
    whole (a temporary file, then a rename); when the folder holds a ``questions.json``
    already (D0's, from an earlier stage), the driver's goes to
    ``questions_d0_driver_<run_id>.json`` instead."""
    path = Path(folder) / "questions.json"
    if path.exists():
        path = Path(folder) / f"questions_{stage}_{run_id}.json"
    record = {
        "format": "b-s1-questions-1",
        "run_id": run_id,
        "stage": stage,
        "stop": stop.code,
        "message": str(stop),
        "questions": stop.questions,
    }
    temporary = path.with_name(path.name + ".tmp")
    temporary.write_text(
        json.dumps(record, indent=2) + "\n", encoding="utf-8", newline="\n"
    )
    os.replace(temporary, path)
    return path


def molar_feed(
    entry_flow: Mapping[str, Any],
    entry_composition: Mapping[str, Any] | None,
    *,
    molecular_weights: Mapping[str, float],
    case_basis: Any = None,
) -> tuple[float, dict[str, float] | None]:
    """A feed's flow in kmol/h and its mole fractions: kmol/h passes through; kg/h or
    t/h, or a composition on a mass basis, goes through ``case_basis.mass_to_molar_feed``
    (amendment 4, item 6)."""
    unit = entry_flow["unit"]
    composition = dict(entry_composition["value"]) if entry_composition else None
    basis = entry_composition.get("basis") if entry_composition else "mole"
    if unit == "kmol/h" and basis == "mole":
        return float(entry_flow["value"]), composition
    if case_basis is None:
        from .. import case_basis as case_basis  # noqa: PLC0415 - arrives at merge 1
    feed = case_basis.mass_to_molar_feed(
        entry_flow["value"], unit, composition, basis, molecular_weights
    )
    return float(feed.flow_kmol_h), dict(feed.mole_fractions)


def run(
    session: Any,
    *,
    folder: Any,
    run_id: str,
    case_path: Path,
    ir: Any,
    arguments: D0Arguments,
    timeouts: Any,
    log: Callable[[str, dict], None],
) -> Any:
    """Run D0 with the arguments (``completion_run.run_d0``)."""
    from ..completion_run import run_d0

    return run_d0(
        session,
        folder=folder,
        run_id=run_id,
        case_path=case_path,
        ir=ir,
        block=arguments.block,
        required=arguments.required,
        package=arguments.package,
        columns=arguments.columns,
        energy_streams=arguments.energy_streams,
        timeouts=timeouts,
        log=log,
    )


# -- the fold of a drawn reflux return in stage d0 (amendment 20, 20.2.2) -------------------

FOLD_PREFIX = "fold_"
FOLD_RECORD = "fold_record.json"
"""The fold's folder ``fork/outputs/fold_<run id>/`` of one run of stage ``d0`` and the
fold record in it (amendment 20, 20.2.2, points 6 and 8)."""

FOLD_READS = (
    ("simulation_case", "Solver", "get"),
    ("solver", "IsSolving", "get"),
    ("column", "AttachedFeeds", "get"),
    ("tray_section", "FeedStages.Names", "get"),
    ("column_flowsheet", "FeedStreams.Names", "get"),
    ("flowsheet", "MaterialStreams.Names", "get"),
    ("unit_operation", "AttachedProducts.Names", "get"),
)
"""What the structure step reads besides ``reflux_fold.apply_structure``'s own reads: the
wait after the release, and the folded form read back after it (probe 33, part 2;
facts section 34)."""

FOLD_POLL_S = 0.25
"""The pause between two reads of ``Solver.IsSolving`` after the fold's release."""

FOLD_CHECKS = (
    "feed_gone_from_column",
    "feed_gone_from_column_flowsheet",
    "stream_gone",
    "tee_keeps_its_onward_outlets",
)
"""What the folded form must read after the release, per fold."""


@dataclass(frozen=True)
class FoldPlan:
    """A fold made ready before HYSYS starts (20.2.2, points 6 and 7): ``folder`` is
    ``fork/outputs/fold_<run id>/`` (``folder_name`` its path in the run folder), which
    holds the folded step 7 and step 9 already; ``source`` is the fork's built case, which
    the structure step opens and never saves; ``case`` is the folded copy that it saves,
    under the fork case's own file name; ``hashes`` the SHA-256 of the fork's three files
    (``original``) and of the folded step 7 and step 9 (``folded``; the folded case's is
    taken once it is saved and closed)."""

    fold: Any
    folder: Path
    folder_name: str
    source: Path
    case: Path
    hashes: Mapping[str, Mapping[str, str | None]]


def _sha256_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def _sha256_path(path: Path) -> str:
    digest = hashlib.sha256()
    with open(path, "rb") as handle:
        for chunk in iter(lambda: handle.read(1 << 20), b""):
            digest.update(chunk)
    return digest.hexdigest()


def fold_folder(fork_output_dir: Path, run_id: str) -> Path:
    """The fold's folder of the stage ``d0`` run ``run_id``."""
    return Path(fork_output_dir) / f"{FOLD_PREFIX}{run_id}"


def prepare_fold(
    folder: Any, run_id: str, fold: Any, *, case: Path, ir: Any
) -> FoldPlan | None:
    """None, and nothing written, when nothing is folded (the guard of 20.10, point 12
    (a)). Else the fold's folder, new, with the folded ``step7_unit_view.json`` and
    ``step9_topology.json`` (``reflux_fold.dump_json``: the same input gives the same
    bytes), and the plan of the structure step. Called after every check of
    :func:`d0_arguments` (20.10, point 11), before HYSYS starts. ``case`` is the fork's
    built case and ``ir`` the fork's ``ForkIR``; neither is changed."""
    if fold is None or not fold.folds:
        return None
    from ..completion_run import IR_FILES
    from . import reflux_fold

    out = fold_folder(folder.fork_output_dir, run_id)
    if out.exists():
        raise FileExistsError(
            f"{out} exists: a run of stage d0 writes its fold folder once"
        )
    out.mkdir()
    folded: dict[str, str | None] = {"case": None}
    for name, data in zip(IR_FILES, (fold.unit_view, fold.topology)):
        raw = reflux_fold.dump_json(data)
        (out / name).write_bytes(raw)
        folded[name] = _sha256_bytes(raw)
    original = {"case": _sha256_path(case), **{n: ir.files[n] for n in IR_FILES}}
    return FoldPlan(
        fold,
        out,
        out.resolve().relative_to(Path(folder.path).resolve()).as_posix(),
        Path(case),
        out / Path(case).name,
        {"original": original, "folded": folded},
    )


def fold_block(plan: FoldPlan, structure: Mapping[str, Any] | None) -> dict[str, Any]:
    """The fold record (20.2.2, point 8): ``fold_record.json`` and the block ``fold`` of
    ``d0_driver_<run_id>.json``. ``reflux_fold``'s record with ``folder``, ``hashes``
    and ``structure`` (None before the structure step). The folded case's hash is taken
    only once the step has saved and closed it; until then it is None."""
    hashes = {k: dict(v) for k, v in plan.hashes.items()}
    if structure and structure.get("saved") and structure.get("closed"):
        hashes["folded"]["case"] = _sha256_path(plan.case)
    return {
        **plan.fold.record(),
        "folder": plan.folder_name,
        "hashes": hashes,
        "structure": None if structure is None else json.loads(json.dumps(structure)),
    }


def write_fold_record(
    plan: FoldPlan, structure: Mapping[str, Any] | None
) -> dict[str, Any]:
    """``fold_record.json`` in the fold's folder; returns its block, which is also the
    block ``fold`` of the driver record (20.2.2, point 8). Stage ``d0`` writes both before
    HYSYS starts (``structure`` None), so that a start that fails leaves the folder with
    its record, and again after the structure step, whatever its outcome."""
    block = fold_block(plan, structure)
    (plan.folder / FOLD_RECORD).write_text(
        json.dumps(block, indent=2, ensure_ascii=False) + "\n", encoding="utf-8"
    )
    return block


def folded_ir(plan: FoldPlan) -> Any:
    """D0's ``ForkIR`` from the folded files, read as ``completion_run.load_ir`` reads the
    fork's, with their files' SHA-256 (20.2.2, point 7)."""
    from ..completion_run import IR_FILES, ForkIR, load_json

    paths = [plan.folder / name for name in IR_FILES]
    unit_view, topology = (load_json(p) for p in paths)
    return ForkIR(unit_view, topology, {p.name: _sha256_path(p) for p in paths})


def _names_of(collection: Any) -> list[str]:
    """``collection.Names`` as strings (None counts as empty), as ``reflux_fold`` reads
    them."""
    raw = collection.Names
    return [] if raw is None else [str(name) for name in raw]


def folded_form(
    session: Any, lookup: Callable[[str, str], Any], fold: Any
) -> tuple[dict[str, Any], dict[str, bool]]:
    """Read one fold's form back after the release (probe 33, part 2) and judge it: the
    returned stream is no feed of the column or of its flowsheet and no stream of the main
    flowsheet, and the tee's outlets are its onward streams. A failed read is recorded with
    the place of its raise and fails its check; the read of ``FeedStages``, which no check
    reads, keeps its text alone (``place=False``), so that it never gives the stage's
    public record a code place. A session error is raised."""
    from ..hysys import SessionError

    names = fold.hysys
    column, tee, returned = names["column"], names["tee"], names["returned"]
    read: dict[str, Any] = {"column": column, "tee": tee, "returned": returned}

    def get(
        key: str, fn: Callable[[], Any], *, place: bool = True
    ) -> list[str] | None:
        try:
            value = _names_of(fn())
        except SessionError:
            raise
        except Exception as error:  # noqa: BLE001 - a COM error: recorded, the check fails
            entry = {"error": f"{type(error).__name__}: {error}"[:300]}
            if place:
                entry["traceback"] = traceback_text(error)
            read[key] = entry
            return None
        read[key] = value
        return value

    feeds = get("attached_feeds", lambda: lookup("operation", column).AttachedFeeds)
    get(  # read for the record; its failure fails no check
        "feed_stages",
        lambda: lookup("tray_section", f"{column}/{names['tray_section']}").FeedStages,
        place=False,
    )
    inner = get("column_feeds", lambda: lookup("column_flowsheet", column).FeedStreams)
    streams = get("material_streams", lambda: session.case.Flowsheet.MaterialStreams)
    outlets = get("tee_outlets", lambda: lookup("operation", tee).AttachedProducts)
    checks = {
        "feed_gone_from_column": feeds is not None and returned not in feeds,
        "feed_gone_from_column_flowsheet": inner is not None and returned not in inner,
        "stream_gone": streams is not None and returned not in streams,
        "tee_keeps_its_onward_outlets": outlets is not None
        and sorted(outlets) == sorted(str(n) for n in names["onward"]),
    }
    return read, checks


def _settle(
    session: Any,
    seconds: float,
    clock: Callable[[], float],
    sleep: Callable[[float], None],
) -> dict[str, Any]:
    """Read ``Solver.IsSolving`` until it reads False, at most ``seconds`` by this clock."""
    begun, looks = clock(), 0
    while True:
        looks += 1
        if not bool(session.case.Solver.IsSolving):
            return {"idle": True, "looks": looks, "seconds": round(clock() - begun, 3)}
        if clock() - begun >= seconds:
            return {"idle": False, "looks": looks, "seconds": round(clock() - begun, 3)}
        sleep(FOLD_POLL_S)


def _wait_for_file(
    path: Path,
    seconds: float,
    clock: Callable[[], float],
    sleep: Callable[[float], None],
) -> float | None:
    """Seconds until ``path`` is a file, or None after ``seconds``."""
    begun = clock()
    while not path.is_file():
        if clock() - begun >= seconds:
            return None
        sleep(FOLD_POLL_S)
    return round(clock() - begun, 3)


FOLD_DEADLINES = (
    "open_s",
    "structure_s",
    "structure_release_s",
    "read_s",
    "save_s",
    "save_wait_s",
    "close_s",
)
"""The entries of D0's deadline table that the fold's structure step runs under, one
each (:func:`make_fold`): the open, the structure, its release, the read, the save,
the wait for the saved file and the close."""


class FoldFailed(RuntimeError):
    """A part of the fold's structure step that did not hold (:func:`make_fold`): raised
    at the line that found it and caught there, so that the event ``fold_failed`` carries
    that line as its traceback (:func:`raise_record`; the chain's public stop record reads
    the file and the line from it). The step then closes the case without a save and
    returns its block, as before."""


def traceback_text(error: BaseException) -> str:
    """The traceback of a raised ``error``, its last 2000 characters (the form of the spec
    loop's ``error_record``): its last ``File "...", line N`` is the place of the raise."""
    return "".join(
        traceback.format_exception(type(error), error, error.__traceback__)
    )[-2000:]


def raise_record(error: BaseException) -> dict[str, Any]:
    """``error``'s class, its whole text and its traceback (:func:`traceback_text`)."""
    return {
        "class": type(error).__name__,
        "error": str(error),
        "traceback": traceback_text(error),
    }


def fold_floor_s(timeouts: Any) -> float:
    """The sum of the fold's deadlines (:data:`FOLD_DEADLINES`) in ``timeouts``: what a
    case with a fold adds to stage d0's floor (amendment 24, 24.8, item 2; 960 s with
    D0's own table)."""
    return float(sum(getattr(timeouts, name) for name in FOLD_DEADLINES))


def make_fold(
    session: Any,
    plan: FoldPlan,
    *,
    timeouts: Any,
    log: Callable[[str, dict], None],
    lookup: Callable[[str, str], Any] | None = None,
    registry: Any = None,
    clock: Callable[[], float] | None = None,
    sleep: Callable[[float], None] | None = None,
) -> dict[str, Any]:
    """The fold's structure step on HYSYS (20.2.2, point 4), in the form that probe 33
    showed (B-S1's note, section H5): open the fork's built case (``plan.source``, never
    saved), hold the solver, make ``reflux_fold.apply_structure``, release and wait until
    the solver is idle, read the folded form back (:func:`folded_form`), save the folded
    copy (``plan.case``) with the solver free, wait for its file, close. Each part has
    D0's deadline of its kind (``open_s``, ``structure_s``, ``structure_release_s``,
    ``read_s``, ``save_s``, ``save_wait_s``, ``close_s``).

    Returns the record's ``structure`` block; its ``ok`` is true only when every line of
    the step and every check holds and the copy is saved and closed. Each part that
    fails ends the step there, and the case is closed without a save. A member that the
    registry does not verify, of the reads here or of ``apply_structure``'s calls and
    reads, refuses the step before any call (the open included). An error (a deadline, a
    COM error) is raised again with the block so far as its ``fold_structure``.

    A part that fails raises :class:`FoldFailed` at the line that found it, caught here:
    the event ``fold_failed`` carries its class, its text (the block's ``error``) and its
    traceback (:func:`raise_record`), so that the chain's public stop record names that
    line (FIX-D0D, task 1)."""
    import time

    from ..hysys import SessionError
    from ..hysys.com_facts import load_registry
    from . import reflux_fold
    from .status import make_lookup

    clock = time.monotonic if clock is None else clock
    sleep = time.sleep if sleep is None else sleep
    registry = load_registry() if registry is None else registry
    calls = reflux_fold.structure_calls(plan.fold)
    structure: dict[str, Any] = {
        "source": plan.source.name,
        "case": plan.case.name,
        "opened": False,
        "held": False,
        "lines": [],
        "released": False,
        "settle": None,
        "read_back": [],
        "checks": [],
        "saved": False,
        "closed": False,
        "ok": False,
        "error": None,
    }

    def failed(error: FoldFailed) -> None:
        structure["error"] = str(error)
        log("fold_failed", raise_record(error))

    def close(error: FoldFailed) -> dict[str, Any]:
        failed(error)
        if session.case is not None:
            with session.deadline(timeouts.close_s):
                session.close()  # Close(False): nothing is saved
            structure["closed"] = True
        return structure

    refused = [*registry.check(FOLD_READS), *reflux_fold.refusals(calls, registry)]
    if refused:
        try:
            raise FoldFailed("refused before any call: " + "; ".join(refused))
        except FoldFailed as error:
            failed(error)
        return structure
    lookup = make_lookup(session) if lookup is None else lookup
    try:
        try:
            with session.deadline(timeouts.open_s):
                session.open(plan.source)
            structure["opened"] = True
            log("fold_open", {"path": str(plan.source)})
            with session.deadline(timeouts.structure_s):
                session.hold()
                structure["held"] = True
                try:
                    structure["lines"] = reflux_fold.apply_structure(
                        session.case, calls, lookup=lookup, log=log, registry=registry
                    )
                except SessionError as error:
                    structure["lines"] = list(getattr(error, "fold_structure", []))
                    raise
            lines = structure["lines"]
            if len(lines) != len(calls) or not all(line["ok"] for line in lines):
                raise FoldFailed(
                    "a call of the structure step failed or read back wrong"
                )
            with session.deadline(timeouts.structure_release_s):
                session.release()
                structure["released"] = True
                structure["settle"] = _settle(
                    session, timeouts.structure_release_s, clock, sleep
                )
            if not structure["settle"]["idle"]:
                raise FoldFailed(
                    f"Solver.IsSolving still read True {timeouts.structure_release_s} s"
                    " after the release"
                )
            with session.deadline(timeouts.read_s):
                for item in plan.fold.folds:
                    read, checks = folded_form(session, lookup, item)
                    structure["read_back"].append(read)
                    structure["checks"].append(checks)
            log(
                "fold_read_back",
                {"read_back": structure["read_back"], "checks": structure["checks"]},
            )
            if not all(all(c.values()) for c in structure["checks"]):
                raise FoldFailed(
                    "after the release the case does not read as the fold leaves it"
                )
            with session.deadline(timeouts.save_s):
                session.save_as(plan.case)
            waited = _wait_for_file(plan.case, timeouts.save_wait_s, clock, sleep)
            if waited is None:
                raise FoldFailed(
                    f"SaveAs returned and no file {plan.case.name} appeared within"
                    f" {timeouts.save_wait_s} s (registry simulation_case.SaveAs.call.4)"
                )
            structure["saved"] = True
            log("fold_saved", {"path": str(plan.case), "waited_s": waited})
            with session.deadline(timeouts.close_s):
                session.close()
            structure["closed"] = True
        except FoldFailed as error:
            # the close stands inside the outer try, as before: an error of the close
            # adds its text to the block's error and is raised again with the block
            return close(error)
    except Exception as error:
        text = f"{type(error).__name__}: {error}"[:300]
        before = structure["error"]
        structure["error"] = f"{before}; then {text}" if before else text
        error.fold_structure = structure  # type: ignore[attr-defined]
        raise
    structure["ok"] = True
    return structure
