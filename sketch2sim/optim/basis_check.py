"""The basis check C3.1 (W6): its rules, run at M1 as the validator of the hand-written files.

C3.1 checks the modelling choices recorded in the register against the design basis,
the manifest and the base case (MANIFEST_SCHEMAS.md section 13; plan section 7.6).
Here, at M1, its rules validate the hand-written cs4 files: :func:`validate` returns a
:class:`Report` and writes nothing. The stop itself, stop (e), and its questions are
built at M3. The renderings were approved by Haochen on 2026-11-27 (the brief of the
basis check, points 4, 5, 7, 8 and 12), and the terms of an invariant follow session
B's approved note on their form.

The five triggers, a closed list:

* ``regime_mismatch``: a law of regime ``homogeneous_gas`` bound to a reactor with
  ``catalyst`` true, or a ``heterogeneous_catalytic`` law bound to one with ``catalyst``
  false.
* ``rate_basis_mismatch``: the ``rate_basis`` does not match the void fraction of a bed
  (:func:`rate_basis_matches`, point 4). The void fractions arrive as values, by
  reactor and bed, since no model of the manifest is built at M1.
* ``basis_unknown``: ``regime``, ``rate_basis``, ``catalyst`` or the nominal set's
  ``fitted_range`` is ``unknown`` on a law that sizes costed equipment, which is every
  law of a ``kinetic`` reaction (point 8).
* ``range_exceeded_at_base``: a base-case read lies outside the nominal set's
  ``fitted_range`` (point 5).
* ``invariant_failed``: a term of a substitution's invariant fails at the base case
  (point 12).

A finding is accepted when the entry's ``decision`` covers it
(:meth:`~sketch2sim.optim.register.Decision.covers`): it is then recorded and does not
stop. Otherwise its status is ``stop``, with the id its question would have at M3.

Base-case reads go through a reader of the catalogue (:data:`~sketch2sim.optim.
constraints.Reader`). A read whose value is HYSYS's unknown sentinel, -32767
(:data:`SENTINEL`), or None makes its check ``unknown``, never ``passed``: stage 1 of
the gate may not have covered that read when the base case was built. The module
defines no tolerance of its own: an invariant term carries its own.

Bad input raises :class:`BasisCheckError` (the error exit): a void fraction that is
missing or outside (0, 1], a read in another unit than its range, a malformed term, a
key of the register that the terms' record does not hold, or a kinetic reaction whose
entry the register lacks.
"""

from __future__ import annotations

import hashlib
import math
import numbers
from collections import Counter
from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from pathlib import Path
from typing import Annotated, Any, Literal

from pydantic import (
    AfterValidator,
    BaseModel,
    BeforeValidator,
    ConfigDict,
    Discriminator,
    Field,
    PlainSerializer,
    Tag,
    TypeAdapter,
    ValidationError,
    model_validator,
)

from sketch2sim.optim.constraints import ConstraintError, Read, Reader, read_value
from sketch2sim.optim.design_basis import (
    UNKNOWN,
    Bounds,
    DesignBasis,
    FittedRange,
    FrozenMap,
    Kinetics,
    Reaction,
)
from sketch2sim.optim.register import (
    TRIGGERS,
    CheckItem,
    Entry,
    InvariantRef,
    Register,
    kinetics_entry_id,
    question_id,
)

__all__ = [
    "SENTINEL",
    "VALIDATOR",
    "BasisCheckError",
    "InputRecord",
    "NotChecked",
    "RangeResult",
    "RelativeTolerance",
    "Report",
    "TermResult",
    "ZeroTerm",
    "check_term",
    "input_record",
    "parse_terms",
    "range_exceeded",
    "rate_basis_matches",
    "rate_basis_mismatches",
    "regime_mismatch",
    "resolve_terms",
    "unknown_fields",
    "validate",
]

SENTINEL = -32767.0
"""What HYSYS reads for an unsolved or unspecified value (facts file, the "unknown
sentinel" row; probes P1 and P2)."""

VALIDATOR = "C3.1 at M1: the rules of the basis check as the validator of the hand-written files"


class BasisCheckError(ValueError):
    """Input the basis check refuses; ``problems`` lists each problem."""

    def __init__(self, problems: str | list[str] | tuple[str, ...]) -> None:
        if isinstance(problems, str):
            problems = (problems,)
        self.problems: tuple[str, ...] = tuple(problems)
        super().__init__("; ".join(self.problems))

    def __reduce__(self) -> tuple[type[BasisCheckError], tuple[tuple[str, ...]]]:
        return (type(self), (self.problems,))


# -- base-case reads ---------------------------------------------------------------------


def _is_sentinel(value: Any) -> bool:
    if isinstance(value, bool) or not isinstance(value, numbers.Real):
        return False
    try:
        return float(value) == SENTINEL
    except OverflowError:
        return False


def _value(read: Read, reader: Reader) -> float | None:
    """The base-case value of a read, or None when HYSYS does not know it.

    The reader is called once. -32767 or None, for the read or for one of its
    components, means unknown; anything else is checked by the catalogue's
    :func:`~sketch2sim.optim.constraints.read_value`.
    """
    raw = reader(read)
    if raw is None or _is_sentinel(raw):
        return None
    if read.components is not None and isinstance(raw, Mapping):
        named = [raw[c] for c in read.components if c in raw]
        if any(v is None or _is_sentinel(v) for v in named):
            return None
    try:
        return read_value(read, lambda _handle: raw)
    except ConstraintError as exc:
        raise BasisCheckError(exc.problems) from exc


def _label(read: Read) -> str:
    return f"{read.object} {read.name!r}, member {read.member}"


# -- the triggers on the kinetics record ------------------------------------------------


def regime_mismatch(kinetics: Kinetics) -> str | None:
    """What contradicts between the regime and the catalyst flag, or None."""
    flag = kinetics.reactor.catalyst
    if (kinetics.regime, flag) in (
        ("homogeneous_gas", True),
        ("heterogeneous_catalytic", False),
    ):
        return (
            f"a law of regime {kinetics.regime} is bound to {kinetics.reactor.unit_id}, "
            f"whose catalyst flag is {str(flag).lower()}"
        )
    return None


def unknown_fields(kinetics: Kinetics) -> tuple[str, ...]:
    """The fields of the record that ``basis_unknown`` finds unknown, in order."""
    found = []
    if kinetics.regime == UNKNOWN:
        found.append("regime")
    if kinetics.rate_basis == UNKNOWN:
        found.append("rate_basis")
    if kinetics.reactor.catalyst == UNKNOWN:
        found.append("catalyst")
    if kinetics.nominal_set.fitted_range == UNKNOWN:
        found.append("fitted_range")
    return tuple(found)


def rate_basis_matches(rate_basis: str, void_fraction: float) -> bool:
    """Whether a rate basis matches the void fraction a bed hands to HYSYS (point 4).

    ``bed_volume`` and ``reactor_volume`` match only a void fraction of 1;
    ``void_volume`` matches any in (0, 1]; ``catalyst_mass`` matches none, because
    the comparison needs the catalyst's bulk density, which no manifest field holds.
    Untested in HYSYS: the rule assumes that HYSYS applies a kinetic rate to the void
    volume, V x void fraction.
    """
    if rate_basis in ("bed_volume", "reactor_volume"):
        return void_fraction == 1
    if rate_basis == "void_volume":
        return 0 < void_fraction <= 1
    if rate_basis == "catalyst_mass":
        return False
    raise BasisCheckError(f"no rule compares the rate basis {rate_basis!r}")


def _all_void_fractions(void_fractions: Any) -> dict[str, dict[str, float]]:
    # Every fraction given is checked, whether or not a law needs it (point 4).
    if void_fractions is None:
        return {}
    if not isinstance(void_fractions, Mapping):
        raise BasisCheckError("void_fractions must map a reactor to its beds")
    out: dict[str, dict[str, float]] = {}
    problems = []
    for unit, beds in void_fractions.items():
        if not isinstance(beds, Mapping):
            problems.append(
                f"the void fractions of {unit!r} must map each bed to its fraction, "
                f"not {beds!r}"
            )
            continue
        for bed, fraction in beds.items():
            bad = isinstance(fraction, bool) or not isinstance(fraction, numbers.Real)
            if bad or not 0 < fraction <= 1:
                problems.append(
                    f"the void fraction of {bed!r} must be a number in (0, 1], not "
                    f"{fraction!r}"
                )
        out[str(unit)] = (
            {str(b): float(f) for b, f in beds.items()} if not problems else {}
        )
    if problems:
        raise BasisCheckError(problems)
    return out


def _void_fractions(
    kinetics: Kinetics, void_fractions: Mapping[str, Mapping[str, float]] | None
) -> dict[str, float]:
    unit = kinetics.reactor.unit_id
    beds = _all_void_fractions(void_fractions).get(unit)
    if not beds:
        raise BasisCheckError(
            f"no void fraction is given for the beds of {unit}, whose law has the rate "
            f"basis {kinetics.rate_basis}"
        )
    return beds


def rate_basis_mismatches(
    kinetics: Kinetics, void_fractions: Mapping[str, Mapping[str, float]] | None
) -> tuple[str, ...]:
    """The beds of the law's reactor whose void fraction the rate basis does not match.

    ``void_fractions`` maps a reactor's unit id to its beds and their void fractions;
    a reactor missing from it, or a fraction outside (0, 1], raises
    :class:`BasisCheckError`. An ``unknown`` rate basis has no mismatch: it is
    ``basis_unknown``'s.
    """
    if kinetics.rate_basis == UNKNOWN:
        _all_void_fractions(void_fractions)
        return ()
    beds = _void_fractions(kinetics, void_fractions)
    return tuple(
        bed
        for bed, fraction in beds.items()
        if not rate_basis_matches(kinetics.rate_basis, fraction)
    )


@dataclass(frozen=True)
class RangeResult:
    """What the range check found: slots exceeded, reads unknown, ranges not checked."""

    exceeded: tuple[str, ...]
    found: tuple[str, ...]
    unknown: tuple[str, ...]
    not_checked: tuple[str, ...]


def _reads(raw: Any, state: str) -> list[Read]:
    if isinstance(raw, str | bytes) or not isinstance(raw, Sequence):
        raise BasisCheckError(f"the reads that stand for the {state} must be a list")
    reads = []
    for given in raw:
        if isinstance(given, Read):
            reads.append(given)
            continue
        try:
            reads.append(Read.model_validate(given))
        except ValidationError as exc:
            raise BasisCheckError(
                [
                    f"a read that stands for the {state} is not a read of the "
                    f"catalogue: {message}"
                    for message in _messages(exc)
                ]
            ) from exc
    return reads


def _range_reads(range_reads: Any) -> dict[str, dict[str, list[Read]]]:
    if range_reads is None:
        return {}
    if not isinstance(range_reads, Mapping):
        raise BasisCheckError("range_reads must map a reactor to its states")
    out = {}
    for unit, states in range_reads.items():
        if not isinstance(states, Mapping):
            raise BasisCheckError(
                f"the range reads of {unit!r} must map each state to its reads"
            )
        out[str(unit)] = {str(s): _reads(r, str(s)) for s, r in states.items()}
    return out


def range_exceeded(
    fitted_range: FittedRange,
    reads: Mapping[str, Sequence[Read | Mapping[str, Any]]],
    reader: Reader,
) -> RangeResult:
    """Compare the base-case reads that stand for each state with a fitted range.

    ``reads`` maps ``temperature`` and ``pressure`` to the reads that stand for that
    state (point 5: the feed and the product of each bed of the reactor), each in the
    range slot's own unit. A value below ``min`` or above ``max`` exceeds the range; a
    value on a bound is inside, and there is no tolerance. The ranges in ``other`` are
    not checked at M1.
    """
    exceeded, found, unknown, not_checked = [], [], [], []
    for state in ("temperature", "pressure"):
        bounds: Bounds | None = getattr(fitted_range, state)
        if bounds is None:
            continue
        given = reads.get(state) if isinstance(reads, Mapping) else None
        if not given:
            raise BasisCheckError(
                f"the range has a {state}, but no read stands for that state"
            )
        for read in _reads(given, state):
            if read.unit != bounds.unit:
                raise BasisCheckError(
                    f"{_label(read)} is read in {read.unit!r}, not in the range's unit "
                    f"{bounds.unit!r}"
                )
            value = _value(read, reader)
            if value is None:
                unknown.append(f"{_label(read)} is unknown (-32767 or not read)")
                continue
            if bounds.min is not None and value < bounds.min:
                slot, side, bound = f"{state}.min", "below", bounds.min
            elif bounds.max is not None and value > bounds.max:
                slot, side, bound = f"{state}.max", "above", bounds.max
            else:
                continue
            if slot not in exceeded:
                exceeded.append(slot)
            found.append(
                f"{slot}: {_label(read)} reads {value!r} {read.unit}, {side} the "
                f"range's {slot.split('.')[1]} of {bound!r}"
            )
    for other in fitted_range.other:
        not_checked.append(
            f"the range of {other.quantity!r} is not checked at M1 (no read stands for "
            "it)"
        )
    return RangeResult(
        tuple(exceeded), tuple(found), tuple(unknown), tuple(not_checked)
    )


# -- invariant terms (session B's note) ---------------------------------------------------


def _list_or_tuple(value: Any) -> Any:
    if not isinstance(value, list | tuple):
        raise ValueError(f"must be a list, not {type(value).__name__}")
    return value


def _not_blank(value: str) -> str:
    if not value.strip():
        raise ValueError("must not be blank")
    return value


Text = Annotated[str, AfterValidator(_not_blank)]
Names = Annotated[
    tuple[Text, ...], BeforeValidator(_list_or_tuple), Field(strict=False)
]
When = Annotated[
    tuple[Literal["base_case", "every_point"], ...],
    BeforeValidator(_list_or_tuple),
    Field(strict=False, min_length=1),
]


class _Slots(BaseModel):
    model_config = ConfigDict(
        extra="forbid", strict=True, frozen=True, allow_inf_nan=False
    )


class RelativeTolerance(_Slots):
    """tau = factor x |the base-case value of ``of``|; the factor comes with the term."""

    rule: Literal["relative"]
    factor: Annotated[float, Field(gt=0)]
    of: Read


class AbsoluteTolerance(_Slots):
    """tau = value, in the unit of the term's read."""

    rule: Literal["absolute"]
    value: Annotated[float, Field(ge=0)]


def _rule(value: Any) -> str:
    return value.get("rule", "") if isinstance(value, Mapping) else ""


_RULES = ("relative", "absolute")

Tolerance = Annotated[
    Annotated[RelativeTolerance, Tag("relative")]
    | Annotated[AbsoluteTolerance, Tag("absolute")],
    Discriminator(_rule),
]


class _Term(_Slots):
    id: Text
    when: When


class _OperationTerm(_Term):
    kind: Literal["structure"]
    object: Literal["operation"]
    name: Text


class ConnectionsTerm(_OperationTerm):
    form: Literal["connections"]
    feeds: Names
    products: Names


class EnergyStreamTerm(_OperationTerm):
    form: Literal["energy_stream"]
    attached: bool


class PortTerm(_OperationTerm):
    form: Literal["port"]
    port: Text
    streams: Names


def _same_units(term_id: str, unit: str, reads: Sequence[Read]) -> None:
    other = sorted({r.unit for r in reads if r.unit != unit})
    if other:
        raise ValueError(
            f"the reads of the term {term_id!r} must share the unit {unit!r}, not "
            f"{', '.join(repr(u) for u in other)}"
        )


class ZeroTerm(_Term):
    kind: Literal["read"]
    form: Literal["zero"]
    read: Read
    tolerance: Tolerance | None

    @model_validator(mode="after")
    def _units(self) -> ZeroTerm:
        if isinstance(self.tolerance, RelativeTolerance):
            _same_units(self.id, self.read.unit, [self.tolerance.of])
        return self


class PositiveTerm(_Term):
    kind: Literal["read"]
    form: Literal["positive"]
    read: Read


class BalanceTerm(_Term):
    kind: Literal["read"]
    form: Literal["balance"]
    total: Read
    parts: Annotated[
        tuple[Read, ...],
        BeforeValidator(_list_or_tuple),
        Field(strict=False, min_length=1),
    ]
    tolerance: Tolerance | None

    @model_validator(mode="after")
    def _units(self) -> BalanceTerm:
        reads = list(self.parts)
        if isinstance(self.tolerance, RelativeTolerance):
            reads.append(self.tolerance.of)
        _same_units(self.id, self.total.unit, reads)
        return self


class AccountingTerm(_Term):
    kind: Literal["accounting"]
    form: Literal["fired_heat_fuel"]
    owner: Text
    object: Literal["operation"]
    name: Text
    settings: Names


def _kind_form(value: Any) -> str:
    if isinstance(value, Mapping):
        return f"{value.get('kind')}/{value.get('form')}"
    return ""


Term = Annotated[
    Annotated[ConnectionsTerm, Tag("structure/connections")]
    | Annotated[EnergyStreamTerm, Tag("structure/energy_stream")]
    | Annotated[PortTerm, Tag("structure/port")]
    | Annotated[ZeroTerm, Tag("read/zero")]
    | Annotated[PositiveTerm, Tag("read/positive")]
    | Annotated[BalanceTerm, Tag("read/balance")]
    | Annotated[AccountingTerm, Tag("accounting/fired_heat_fuel")],
    Discriminator(_kind_form),
]
_TERMS: TypeAdapter[Any] = TypeAdapter(
    Annotated[tuple[Term, ...], BeforeValidator(_list_or_tuple), Field(strict=False)]
)


def parse_terms(data: Any, where: str = "terms") -> tuple[Any, ...]:
    """Validate a list of invariant terms in the form of session B's note.

    A malformed term, an unknown kind or form, or an id given twice raises
    :class:`BasisCheckError`.
    """
    try:
        terms = _TERMS.validate_python(data)
    except ValidationError as exc:
        raise BasisCheckError(_term_problems(exc, where)) from exc
    ids = [t.id for t in terms]
    repeated = sorted({i for i in ids if ids.count(i) > 1})
    if repeated:
        raise BasisCheckError(f"{where}: the term ids {', '.join(repeated)} repeat")
    return terms


def _term_problems(exc: ValidationError, where: str) -> list[str]:
    problems = []
    for error in exc.errors(include_url=False):
        loc: list[str] = []
        for part in (str(p) for p in error["loc"]):
            # drop the tags of the two discriminated unions from the place
            if "/" in part or (loc and loc[-1] == "tolerance" and part in _RULES):
                continue
            loc.append(part)
        place = ".".join([where, *loc])
        if error["type"] == "union_tag_invalid":
            tag = error.get("ctx", {}).get("tag")
            given = error.get("input")
            if not isinstance(given, Mapping):
                message = f"must be an object, not {type(given).__name__}"
            elif loc and loc[-1] == "tolerance":
                message = f"a tolerance rule is relative or absolute, not {tag!r}"
            else:
                message = f"{tag!r} is not a kind and form of an invariant term"
        else:
            message = error["msg"].removeprefix("Value error, ")
        problems.append(f"{place}: {message}")
    return problems


def resolve_terms(record: Mapping[str, Any], key: str) -> Any:
    """The value at ``key`` in a record, in the key convention of schemas section 11.

    A key is dotted. In a mapping a part is a key; in a list a part names one item,
    by its ``unit_id`` or, for an item that has a ``port``, by ``<unit_id>:<port>``
    (session B's address of an ``add_outlets`` entry). A part that names nothing, or
    more than one item, raises :class:`BasisCheckError`.
    """
    node: Any = record
    walked: list[str] = []
    for part in key.split("."):
        walked.append(part)
        if isinstance(node, Mapping):
            if part not in node:
                raise BasisCheckError(f"the record holds no {'.'.join(walked)!r}")
            node = node[part]
            continue
        if isinstance(node, list | tuple):
            hits = [item for item in node if _item_name(item) == part]
            if len(hits) != 1:
                raise BasisCheckError(
                    f"{len(hits)} items of the record are named {'.'.join(walked)!r}"
                )
            node = hits[0]
            continue
        raise BasisCheckError(f"the record holds no {'.'.join(walked)!r}")
    return node


def _item_name(item: Any) -> str | None:
    if not isinstance(item, Mapping) or not isinstance(item.get("unit_id"), str):
        return None
    if "port" in item:
        port = item["port"]
        return f"{item['unit_id']}:{port}" if isinstance(port, str) else None
    return item["unit_id"]


@dataclass(frozen=True)
class TermResult:
    """The result of one term at the base case."""

    status: Literal["passed", "failed", "unknown", "not_checked"]
    found: str


def _tolerance(term: Any, reader: Reader) -> float | None:
    rule = term.tolerance
    if isinstance(rule, AbsoluteTolerance):
        return rule.value
    of = _value(rule.of, reader)
    return None if of is None else rule.factor * abs(of)


def _reading(operations: Mapping[str, Any], name: str, key: str) -> Any:
    operation = operations.get(name)
    if operation is None:
        return None
    return operation.get(key) if isinstance(operation, Mapping) else None


def check_term(
    term: Any, reader: Reader | None, operations: Mapping[str, Any] | None
) -> TermResult:
    """Evaluate one invariant term at the base case (session B's note, section 2).

    ``reader`` reads the base case for the ``read`` terms. ``operations`` is the case
    read back, keyed by the operation's HYSYS name (``feeds``, ``products``,
    ``energy``, ``ports``), for the ``structure`` terms; an operation it does not
    hold fails its term, and a key it does not read leaves the term unknown. A term
    given as plain data is validated first (:func:`parse_terms`).
    """
    if isinstance(term, Mapping):
        (term,) = parse_terms([term], "term")
    elif not isinstance(term, _Term):
        raise BasisCheckError(f"a term must be an object, not {type(term).__name__}")
    if operations is not None:
        operations = _operations(operations)
    if isinstance(term, AccountingTerm):
        return TermResult(
            "not_checked", f"{term.id}: not checked by C3.1; its owner is {term.owner}"
        )
    if isinstance(term, ConnectionsTerm | EnergyStreamTerm | PortTerm):
        if operations is None:
            return TermResult("not_checked", f"{term.id}: no case read back is given")
        return _check_structure(term, operations)
    if reader is None:
        return TermResult("not_checked", f"{term.id}: no base case is given")
    if isinstance(term, PositiveTerm):
        value = _value(term.read, reader)
        if value is None:
            return TermResult("unknown", f"{term.id}: {_label(term.read)} is unknown")
        if value > 0:
            return TermResult("passed", f"{term.id}: {value!r} {term.read.unit} > 0")
        return TermResult(
            "failed", f"{term.id}: {_label(term.read)} reads {value!r}, not above 0"
        )
    if term.tolerance is None:
        return TermResult("not_checked", f"{term.id}: the term holds no tolerance")
    if isinstance(term, ZeroTerm):
        value = _value(term.read, reader)
        tau = _tolerance(term, reader)
        if value is None or tau is None:
            return TermResult(
                "unknown",
                f"{term.id}: a read of the term or of its tolerance is unknown",
            )
        if abs(value) <= tau:
            return TermResult(
                "passed", f"{term.id}: |{value!r}| <= {tau!r} {term.read.unit}"
            )
        return TermResult(
            "failed",
            f"{term.id}: {_label(term.read)} reads {value!r} {term.read.unit}, beyond "
            f"the tolerance {tau!r}",
        )
    total = _value(term.total, reader)
    parts = [_value(p, reader) for p in term.parts]
    tau = _tolerance(term, reader)
    if total is None or tau is None or any(p is None for p in parts):
        return TermResult(
            "unknown", f"{term.id}: a read of the term or of its tolerance is unknown"
        )
    try:
        gap = total - math.fsum(parts)
    except OverflowError:
        raise BasisCheckError(
            f"{term.id}: the parts of the balance sum to more than a float holds"
        ) from None
    if abs(gap) <= tau:
        return TermResult(
            "passed", f"{term.id}: |{gap!r}| <= {tau!r} {term.total.unit}"
        )
    return TermResult(
        "failed",
        f"{term.id}: the total {total!r} {term.total.unit} differs from the sum of the "
        f"parts by {gap!r}, beyond the tolerance {tau!r}",
    )


def _names(value: Any, where: str) -> list[str]:
    if isinstance(value, str | bytes) or not isinstance(value, list | tuple):
        raise BasisCheckError(f"{where} must be a list of names, not {value!r}")
    if not all(isinstance(v, str) for v in value):
        raise BasisCheckError(f"{where} must hold names, not {list(value)!r}")
    return list(value)


def _operations(operations: Any) -> dict[str, dict[str, Any]]:
    """The case read back, checked: a mapping from HYSYS name to what was read.

    Each of ``feeds``, ``products`` and ``energy`` is a list of names, and ``ports``
    maps a port member to a list of names (session B's note, section 4). A key that
    is absent was not read; any other key is kept unread.
    """
    if not isinstance(operations, Mapping):
        raise BasisCheckError("the case read back must map each operation's name")
    out: dict[str, dict[str, Any]] = {}
    for name, reading in operations.items():
        if not isinstance(reading, Mapping):
            raise BasisCheckError(f"the reading of {name!r} must be an object")
        checked: dict[str, Any] = {}
        for key in ("feeds", "products", "energy"):
            if key in reading:
                checked[key] = _names(reading[key], f"{key} of {name!r}")
        if "ports" in reading:
            ports = reading["ports"]
            if not isinstance(ports, Mapping):
                raise BasisCheckError(f"ports of {name!r} must map a port to streams")
            checked["ports"] = {
                str(port): _names(streams, f"the port {port} of {name!r}")
                for port, streams in ports.items()
            }
        out[str(name)] = checked
    return out


def _check_structure(term: Any, operations: Mapping[str, Any]) -> TermResult:
    if term.name not in operations:
        return TermResult(
            "failed", f"{term.id}: the case read back holds no operation {term.name!r}"
        )
    if isinstance(term, ConnectionsTerm):
        feeds = _reading(operations, term.name, "feeds")
        products = _reading(operations, term.name, "products")
        if feeds is None or products is None:
            return TermResult(
                "unknown",
                f"{term.id}: the feeds or products of {term.name!r} are not read",
            )
        if Counter(feeds) == Counter(term.feeds) and Counter(products) == Counter(
            term.products
        ):
            return TermResult("passed", f"{term.id}: the connections are as planned")
        return TermResult(
            "failed",
            f"{term.id}: {term.name!r} has the feeds {sorted(feeds)} and the products "
            f"{sorted(products)}, not {sorted(term.feeds)} and {sorted(term.products)}",
        )
    if isinstance(term, EnergyStreamTerm):
        energy = _reading(operations, term.name, "energy")
        if energy is None:
            return TermResult(
                "unknown",
                f"{term.id}: the energy streams of {term.name!r} are not read",
            )
        if len(energy) == (1 if term.attached else 0):
            return TermResult("passed", f"{term.id}: {len(energy)} energy stream(s)")
        wanted = "exactly one energy stream" if term.attached else "no energy stream"
        return TermResult(
            "failed",
            f"{term.id}: {term.name!r} has the energy streams {sorted(energy)}, not "
            f"{wanted}",
        )
    ports = _reading(operations, term.name, "ports")
    if not isinstance(ports, Mapping) or term.port not in ports:
        return TermResult(
            "unknown", f"{term.id}: the port {term.port} of {term.name!r} is not read"
        )
    if Counter(ports[term.port]) == Counter(term.streams):
        return TermResult("passed", f"{term.id}: the port holds {list(term.streams)}")
    return TermResult(
        "failed",
        f"{term.id}: the port {term.port} of {term.name!r} holds "
        f"{sorted(ports[term.port])}, not {sorted(term.streams)}",
    )


# -- the report --------------------------------------------------------------------------


class InputRecord(_Slots):
    """A file the validator read: its path and its sha256."""

    path: Text
    sha256: Annotated[str, Field(pattern=r"^[0-9a-f]{64}$")]


class NotChecked(_Slots):
    """Something the validator did not check, with the entry it belongs to."""

    entry: Text | None
    what: Text
    reason: Text


class Report(_Slots):
    """The validator's report (point 7): run 3 writes it as ``validator_report.json``."""

    validator: Text
    inputs: tuple[InputRecord, ...]
    verdict: Literal["pass", "stop", "unknown"]
    checks: Annotated[
        dict[str, tuple[CheckItem, ...]],
        AfterValidator(FrozenMap),
        PlainSerializer(dict, return_type=dict),
    ]
    not_checked: tuple[NotChecked, ...]

    def as_json(self) -> dict[str, Any]:
        """The report as plain JSON, with ``trigger`` null where no trigger is named."""
        return {
            "validator": self.validator,
            "inputs": [i.model_dump() for i in self.inputs],
            "verdict": self.verdict,
            "checks": {
                entry: [_item_json(item) for item in items]
                for entry, items in self.checks.items()
            },
            "not_checked": [n.model_dump() for n in self.not_checked],
        }


def _item_json(item: CheckItem) -> dict[str, Any]:
    out = {"trigger": item.trigger, "status": item.status, "found": item.found}
    if item.question is not None:
        out["question"] = item.question
    return out


def input_record(path: str | Path) -> InputRecord:
    """The path and the sha256 of a file the caller hands to the validator."""
    data = Path(path).read_bytes()
    return InputRecord(path=str(path), sha256=hashlib.sha256(data).hexdigest())


@dataclass(frozen=True)
class _Outcome:
    """What one trigger found on one entry, before it becomes check items."""

    trigger: str
    status: Literal["accepted", "stop", "unknown", "not_checked"]
    found: str


def _found(
    entry: Entry,
    trigger: str,
    parameter_set: str | None,
    parts: Sequence[str],
    found: str,
) -> _Outcome:
    decision = entry.decision
    if decision is not None and decision.covers(trigger, parameter_set, parts):
        return _Outcome(trigger, "accepted", found)
    return _Outcome(trigger, "stop", found)


_PRECEDENCE = ("stop", "unknown", "accepted")


def _items(
    entry: Entry, outcomes: Sequence[_Outcome], nothing_found: str
) -> tuple[list[CheckItem], list[NotChecked]]:
    """The entry's check (point 7), and what it leaves unchecked.

    One item per trigger found, with the status stop, unknown or accepted, in that
    order of precedence. With nothing found, one item with no trigger: not_checked
    when something was not checked, else passed.
    """
    items = []
    for trigger in TRIGGERS:
        group = [
            o for o in outcomes if o.trigger == trigger and o.status != "not_checked"
        ]
        if not group:
            continue
        status = next(s for s in _PRECEDENCE if any(o.status == s for o in group))
        items.append(
            CheckItem(
                trigger=trigger,
                status=status,
                found="; ".join(o.found for o in group),
                question=question_id(entry.id) if status == "stop" else None,
            )
        )
    unchecked = [o for o in outcomes if o.status == "not_checked"]
    if not items:
        texts = [o.found for o in unchecked] + (
            [nothing_found] if nothing_found else []
        )
        items.append(
            CheckItem(
                trigger=None,
                status="not_checked" if unchecked else "passed",
                found="; ".join(texts),
            )
        )
    not_checked = [
        NotChecked(entry=entry.id, what=o.trigger, reason=o.found) for o in unchecked
    ]
    return items, not_checked


def _kinetics_outcomes(
    reaction: Reaction,
    entry: Entry,
    void_fractions: Mapping[str, Mapping[str, float]],
    range_reads: Mapping[str, Mapping[str, Sequence[Any]]],
    reader: Reader | None,
) -> tuple[list[_Outcome], str]:
    kinetics = reaction.kinetics
    nominal = kinetics.nominal_set
    unit = kinetics.reactor.unit_id
    outcomes: list[_Outcome] = []
    compared = []
    mismatch = regime_mismatch(kinetics)
    if mismatch:
        outcomes.append(_found(entry, "regime_mismatch", nominal.id, (), mismatch))
    else:
        compared.append(
            f"regime {kinetics.regime} with the catalyst flag "
            f"{str(kinetics.reactor.catalyst).lower()} of {unit}"
        )
    if kinetics.rate_basis != UNKNOWN:
        beds = _void_fractions(kinetics, void_fractions)
        wrong = [
            bed
            for bed, fraction in beds.items()
            if not rate_basis_matches(kinetics.rate_basis, fraction)
        ]
        if wrong:
            found = "; ".join(
                f"rate_basis {kinetics.rate_basis} does not match the void fraction "
                f"{beds[bed]!r} of {bed!r}"
                for bed in wrong
            )
            outcomes.append(_found(entry, "rate_basis_mismatch", nominal.id, (), found))
        else:
            compared.append(
                f"rate_basis {kinetics.rate_basis} with the void fractions "
                + ", ".join(f"{b!r} {f!r}" for b, f in beds.items())
            )
    unknown = unknown_fields(kinetics)
    if unknown:
        found = (
            f"unknown on the law of {reaction.name}, which sizes costed equipment "
            f"({unit}; a kinetic reaction): "
            + ", ".join(
                f"the fitted_range of the nominal set {nominal.id}"
                if field == "fitted_range"
                else field
                for field in unknown
            )
        )
        outcomes.append(_found(entry, "basis_unknown", nominal.id, unknown, found))
    else:
        compared.append("no field of the record is unknown")
    trigger = "range_exceeded_at_base"
    if isinstance(nominal.fitted_range, FittedRange):
        if reader is None:
            outcomes.append(
                _Outcome(trigger, "not_checked", f"{trigger}: no base case is given")
            )
        else:
            result = range_exceeded(
                nominal.fitted_range, range_reads.get(unit, {}), reader
            )
            if result.exceeded:
                found = "; ".join(result.found)
                outcomes.append(
                    _found(entry, trigger, nominal.id, result.exceeded, found)
                )
            if result.unknown:
                outcomes.append(_Outcome(trigger, "unknown", "; ".join(result.unknown)))
            for text in result.not_checked:
                outcomes.append(_Outcome(trigger, "not_checked", f"{trigger}: {text}"))
            states = [
                state
                for state in ("temperature", "pressure")
                if getattr(nominal.fitted_range, state) is not None
            ]
            if states and not (result.exceeded or result.unknown):
                compared.append(
                    f"the base case lies inside the {' and '.join(states)} range of "
                    f"{nominal.id}"
                )
    else:
        compared.append(f"the nominal set {nominal.id} records no fitted range")
    for other in kinetics.parameter_sets:
        if other.id != nominal.id and isinstance(other.fitted_range, FittedRange):
            outcomes.append(
                _Outcome(
                    trigger,
                    "not_checked",
                    f"{trigger}: the fitted range of the set {other.id}, which is not "
                    "the nominal set, is reported only (point 5)",
                )
            )
    return outcomes, "compared: " + "; ".join(compared)


def _invariant_outcomes(
    entry: Entry,
    d0_record: Mapping[str, Any] | None,
    reader: Reader | None,
    operations: Mapping[str, Any] | None,
) -> tuple[list[_Outcome], str]:
    trigger = "invariant_failed"
    invariant = entry.invariant
    if not isinstance(invariant, InvariantRef):
        return [_Outcome(trigger, "not_checked", f"no typed terms: {invariant}")], ""
    if d0_record is None:
        return [_Outcome(trigger, "not_checked", f"no {invariant.file} is given")], ""
    terms = parse_terms(resolve_terms(d0_record, invariant.key), invariant.key)
    if not terms:
        text = f"the record holds no terms at {invariant.key}"
        return [_Outcome(trigger, "not_checked", text)], ""
    results = [(t, check_term(t, reader, operations)) for t in terms]
    failed = [(t, r) for t, r in results if r.status == "failed"]
    outcomes = []
    if failed:
        outcomes.append(
            _found(
                entry,
                trigger,
                None,
                [t.id for t, _ in failed],
                "; ".join(r.found for _, r in failed),
            )
        )
    outcomes += [
        _Outcome(trigger, r.status, r.found)
        for _, r in results
        if r.status in ("unknown", "not_checked")
    ]
    passed = [t.id for t, r in results if r.status == "passed"]
    summary = f"passed: {', '.join(passed)}" if passed else ""
    reported = [o for o in outcomes if o.status != "not_checked"]
    if reported and summary:
        # the passed terms are named in the item of the trigger found
        index = outcomes.index(reported[0])
        first = outcomes[index]
        outcomes[index] = _Outcome(
            first.trigger, first.status, f"{first.found} ({summary})"
        )
        summary = ""
    return outcomes, summary


def _completion_items(d0_record: Mapping[str, Any]) -> list[tuple[str, Any]]:
    if not isinstance(d0_record, Mapping):
        raise BasisCheckError("the record that holds the terms must be an object")
    # an absent block is empty; a block of the wrong type is refused, even when falsy
    completion = d0_record.get("completion")
    if completion is None:
        completion = {}
    if not isinstance(completion, Mapping):
        raise BasisCheckError("the record's completion block must be an object")
    out = []
    for block in ("substitute_units", "add_outlets"):
        items = completion.get(block)
        if items is None:
            items = []
        if not isinstance(items, list | tuple):
            raise BasisCheckError(f"the record's completion.{block} must be a list")
        out += [(block, item) for item in items]
    return out


def _orphans(
    register: Register, d0_record: Mapping[str, Any] | None
) -> list[NotChecked]:
    """The substitutions of the record whose terms no register entry points to."""
    if d0_record is None:
        return []
    pointed = {
        e.invariant.key
        for e in register.entries
        if isinstance(e.invariant, InvariantRef)
    }
    out = []
    for block, item in _completion_items(d0_record):
        key = f"completion.{block}.{_item_name(item)}.invariant"
        if key not in pointed:
            out.append(
                NotChecked(
                    entry=None,
                    what=key,
                    reason="no register entry points to these terms",
                )
            )
    return out


def _messages(exc: ValidationError) -> list[str]:
    """One message per error of a model, at its place, without pydantic's prefix."""
    messages = []
    for error in exc.errors(include_url=False):
        place = ".".join(str(p) for p in error["loc"])
        message = error["msg"].removeprefix("Value error, ")
        messages.append(f"{place}: {message}" if place else message)
    return messages


def _inputs(inputs: Any) -> tuple[InputRecord, ...]:
    if isinstance(inputs, str | bytes) or not isinstance(inputs, Sequence):
        raise BasisCheckError("inputs must be a list of input records")
    records = []
    for given in inputs:
        if isinstance(given, InputRecord):
            records.append(given)
            continue
        try:
            records.append(InputRecord.model_validate(given))
        except ValidationError as exc:
            raise BasisCheckError(
                [
                    "an input is a record of a path and its sha256 (input_record), "
                    f"not {given!r}: {message}"
                    for message in _messages(exc)
                ]
            ) from exc
    return tuple(records)


def validate(
    basis: DesignBasis,
    register: Register,
    *,
    void_fractions: Mapping[str, Mapping[str, float]] | None = None,
    reader: Reader | None = None,
    range_reads: Mapping[str, Mapping[str, Sequence[Any]]] | None = None,
    d0_record: Mapping[str, Any] | None = None,
    operations: Mapping[str, Any] | None = None,
    inputs: Sequence[InputRecord] = (),
) -> Report:
    """Run the rules of C3.1 on the hand-written files and return the report.

    * ``void_fractions``: by reactor unit id, each bed's void fraction as the manifest
      hands it to HYSYS (required for every kinetic law whose rate basis is known;
      every fraction given must lie in (0, 1]).
    * ``reader``: the base case, for ``range_exceeded_at_base`` and the ``read`` terms;
      without it those are not checked.
    * ``range_reads``: by reactor unit id and state, the reads that stand for a state
      of a fitted range (point 5).
    * ``d0_record``: the record that holds the invariant terms (``d0_record.json``);
      ``operations``: the case read back, for the ``structure`` terms (session B's
      note, section 4).
    * ``inputs``: the files the caller read, for the report (:func:`input_record`).

    The verdict is ``stop`` if any item stops, else ``unknown`` if any is unknown, else
    ``pass``; what was not checked is listed and changes no verdict.
    """
    fractions = _all_void_fractions(void_fractions)
    reads_by_unit = _range_reads(range_reads)
    if operations is not None:
        operations = _operations(operations)
    if d0_record is not None:
        _completion_items(d0_record)
    records = _inputs(inputs)
    kinetic = {}
    problems = []
    for reaction in basis.reactions:
        if reaction.type != "kinetic":
            continue
        entry_id = kinetics_entry_id(reaction.name)
        if ":" in reaction.name:
            problems.append(
                f"the reaction name {reaction.name!r} holds a colon, so no register "
                "entry can name it (<class>:<object>:<key>)"
            )
        elif register.get(entry_id) is None:
            problems.append(
                f"the register has no entry {entry_id!r} for the rate law of "
                f"{reaction.name}"
            )
        kinetic[entry_id] = reaction
    if problems:
        raise BasisCheckError(problems)
    checks: dict[str, tuple[CheckItem, ...]] = {}
    not_checked: list[NotChecked] = []
    for entry in register.entries:
        if entry.id in kinetic:
            outcomes, nothing = _kinetics_outcomes(
                kinetic[entry.id], entry, fractions, reads_by_unit, reader
            )
        elif entry.class_ == "representation":
            outcomes, nothing = _invariant_outcomes(
                entry, d0_record, reader, operations
            )
        elif entry.class_ == "uncertain_physics" and entry.key == "kinetics":
            text = (
                f"{entry.object} is no kinetic reaction of the design basis: it has no "
                "law, so it is not checked (point 8)"
            )
            outcomes, nothing = [_Outcome("check", "not_checked", text)], ""
        else:
            outcomes, nothing = [], "no trigger of C3.1 concerns this entry"
        items, unchecked = _items(entry, outcomes, nothing)
        checks[entry.id] = tuple(items)
        not_checked += unchecked
    not_checked += _orphans(register, d0_record)
    statuses = {item.status for items in checks.values() for item in items}
    verdict = (
        "stop" if "stop" in statuses else "unknown" if "unknown" in statuses else "pass"
    )
    return Report(
        validator=VALIDATOR,
        inputs=records,
        verdict=verdict,
        checks=checks,
        not_checked=tuple(not_checked),
    )
