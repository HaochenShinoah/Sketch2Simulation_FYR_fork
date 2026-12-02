"""The open case's objects by name, and what is unsolved in it.

Brief B-S1, step 6. :func:`make_lookup` is a generic form of the gate's lookup
(``gate.Lookup``): ``lookup(word, name)`` with the gate's words ``stream``,
``energy_stream``, ``column_flowsheet``, ``recycle`` and ``operation``, and the spec
loop's own words for the parts of a column: ``column_specification``,
``tray_section``, ``condenser`` and ``reboiler``, named ``<column>/<part>``. It does
not import the bench planner (``specification_exec.case_lookup``).

:func:`read_status` reads, per unit of the :class:`CasePlan`, whether its product
streams' temperature, pressure and molar flow are known, and per column whether it
converged, its degrees of freedom, ``IsValid`` and each active specification's error
(registry: ``real_variable.IsKnown.get``, ``column_flowsheet.CfsConverged.get``,
``DegreesOfFreedom.get``, ``IsValid.get``, ``column_specification.ErrorValue.get``). A
read that fails counts as unknown and is kept with its error.
"""

from __future__ import annotations

from collections.abc import Callable, Collection, Mapping, Sequence
from dataclasses import dataclass, field
from typing import Any

Lookup = Callable[[str, str], Any]
GATE_WORDS = ("stream", "energy_stream", "column_flowsheet", "recycle", "operation")
COLUMN_PART_WORDS = ("column_specification", "tray_section", "condenser", "reboiler")
WORDS = GATE_WORDS + COLUMN_PART_WORDS
STREAM_MEMBERS = ("Temperature", "Pressure", "MolarFlow")
COLUMN_TYPES = frozenset({"distillation"})


def make_lookup(
    session: Any,
    *,
    column_energy_streams: Mapping[str, str] | None = None,
    allowed: Mapping[str, Collection[str]] | None = None,
) -> Lookup:
    """The lookup over the session's open case. ``column_energy_streams`` maps an energy
    stream that lives in a column's flowsheet (``Q-Condenser``) to its column;
    ``allowed``, when given, limits the names served per word (anything else raises
    ``LookupError``, as the gate's lookup does)."""
    inner_energy = dict(column_energy_streams or {})

    def lookup(word: str, name: str) -> Any:
        if word not in WORDS:
            raise LookupError(f"the spec loop's lookup serves no object word {word!r}")
        if allowed is not None and name not in allowed.get(word, ()):
            raise LookupError(f"the spec loop's lookup serves no {word} named {name!r}")
        case = session.case
        if case is None:
            raise LookupError("no case is open: the session's HYSYS is gone")
        fs = case.Flowsheet
        if word == "stream":
            return fs.MaterialStreams.Item(name)
        if word == "energy_stream":
            if name in inner_energy:
                return fs.Operations.Item(
                    inner_energy[name]
                ).ColumnFlowsheet.EnergyStreams.Item(name)
            return fs.EnergyStreams.Item(name)
        if word in ("operation", "recycle"):
            return fs.Operations.Item(name)
        if word == "column_flowsheet":
            return fs.Operations.Item(name).ColumnFlowsheet
        column, sep, part = name.rpartition("/")  # a column's name may hold "/"
        if not sep or not part:
            raise LookupError(f"a {word} is named <column>/<part>, not {name!r}")
        cf = fs.Operations.Item(column).ColumnFlowsheet
        if word == "column_specification":
            return cf.Specifications.Item(part)
        return cf.Operations.Item(part)

    return lookup


@dataclass(frozen=True)
class UnitPlan:
    name: str
    hysys_type: str
    feeds: tuple[str, ...] = ()
    products: tuple[str, ...] = ()
    energy: str | None = None


@dataclass(frozen=True)
class CasePlan:
    """The case's units by HYSYS name, its feeds and its products (from D0's record)."""

    units: tuple[UnitPlan, ...]
    feeds: tuple[str, ...] = ()
    products: tuple[str, ...] = ()

    @property
    def columns(self) -> tuple[str, ...]:
        return tuple(u.name for u in self.units if u.hysys_type in COLUMN_TYPES)

    def unit(self, name: str) -> UnitPlan:
        for unit in self.units:
            if unit.name == name:
                return unit
        raise KeyError(name)


@dataclass
class UnsolvedReport:
    streams: dict[str, dict[str, bool]] = field(default_factory=dict)
    units: dict[str, list[str]] = field(default_factory=dict)
    columns: dict[str, dict[str, Any]] = field(default_factory=dict)
    read_errors: list[dict[str, Any]] = field(default_factory=list)

    @property
    def unknown_streams(self) -> list[str]:
        return [s for s, members in self.streams.items() if not all(members.values())]

    @property
    def unsolved_units(self) -> list[str]:
        return [
            u
            for u, outs in self.units.items()
            if any(s in self.unknown_streams for s in outs)
        ]

    @property
    def unconverged_columns(self) -> list[str]:
        return [
            c
            for c, state in self.columns.items()
            if state.get("converged") is not True
            or state.get("degrees_of_freedom") != 0
        ]

    @property
    def solved(self) -> bool:
        return not self.unknown_streams and not self.unconverged_columns

    def record(self) -> dict[str, Any]:
        return {
            "solved": self.solved,
            "unknown_streams": self.unknown_streams,
            "unsolved_units": self.unsolved_units,
            "unconverged_columns": self.unconverged_columns,
            "streams": self.streams,
            "columns": self.columns,
            "read_errors": self.read_errors,
        }


def _read(report: UnsolvedReport, what: str, fn: Callable[[], Any]) -> Any:
    try:
        return fn()
    except Exception as error:  # noqa: BLE001 - a failed read counts as unknown
        report.read_errors.append(
            {"read": what, "class": type(error).__name__, "text": str(error)[:300]}
        )
        return None


def read_status(lookup: Lookup, plan: CasePlan) -> UnsolvedReport:
    """What is known and what is not, unit by unit and column by column."""
    report = UnsolvedReport()
    for unit in plan.units:
        report.units[unit.name] = list(unit.products)
        for stream in unit.products:
            if stream in report.streams:
                continue
            obj = _read(
                report, f"stream {stream}", lambda s=stream: lookup("stream", s)
            )
            known = {}
            for member in STREAM_MEMBERS:
                value = (
                    None
                    if obj is None
                    else _read(
                        report,
                        f"{stream}.{member}.IsKnown",
                        lambda m=member, o=obj: getattr(o, m).IsKnown,
                    )
                )
                known[member] = value is True
            report.streams[stream] = known
    for column in plan.columns:
        cf = _read(
            report,
            f"column_flowsheet {column}",
            lambda c=column: lookup("column_flowsheet", c),
        )
        state: dict[str, Any] = {}
        if cf is not None:
            state["converged"] = _read(
                report, f"{column}.CfsConverged", lambda: cf.CfsConverged
            )
            state["degrees_of_freedom"] = _read(
                report, f"{column}.DegreesOfFreedom", lambda: cf.DegreesOfFreedom
            )
            state["valid"] = _read(report, f"{column}.IsValid", lambda: cf.IsValid)
            active = (
                _read(
                    report,
                    f"{column}.ActiveSpecifications.Names",
                    lambda: list(cf.ActiveSpecifications.Names),
                )
                or []
            )
            state["active"] = list(active)
            state["errors"] = {
                name: _read(
                    report,
                    f"{column}/{name}.ErrorValue",
                    lambda n=name: cf.Specifications.Item(n).ErrorValue,
                )
                for name in active
            }
        report.columns[column] = state
    return report


def plan_from_units(
    units: Sequence[Mapping[str, Any]],
    *,
    feeds: Sequence[str] = (),
    products: Sequence[str] = (),
) -> CasePlan:
    """A plan from plain records ``{name, type, feeds, products, energy}``."""
    return CasePlan(
        tuple(
            UnitPlan(
                str(u["name"]),
                str(u["type"]),
                tuple(u.get("feeds") or ()),
                tuple(u.get("products") or ()),
                u.get("energy"),
            )
            for u in units
        ),
        tuple(feeds),
        tuple(products),
    )
