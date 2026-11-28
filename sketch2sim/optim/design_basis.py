"""The design basis (C1 -> C1.1): the one reader of ``design_basis.json``.

MANIFEST_SCHEMAS.md section 1 gives the file. At M1 it is written by hand for cs4
(``tests/optim/fixtures/cs4_inputs/design_basis.json``), and from M3 C1 and C1.1
write it. This module types the parts that M1 needs, as approved by Haochen on
2026-11-27 (the brief of the basis check, points 2 and 11):

* ``components``: ``required``, the species the case must hold (D0 compares them with
  the package's names, W16.3), and the optional lists ``feeds``, ``reaction_species``,
  ``products`` and ``combustion``, with a ``note``;
* ``property_package``: the ``name`` of the package D0 sets, its ``provenance`` and a
  ``note`` (decision 15 (5));
* ``reactions``: each with its ``name``, ``type`` (``kinetic`` or ``conversion``),
  ``stoichiometry``, ``base_component``, the typed kinetics record (W4) and the
  reference ``conversion``;
* ``case``, an optional name.

The other keys of section 1 (:data:`UNTYPED_KEYS`) are allowed and kept as plain JSON,
unchecked, until C1 is built (M3). A key that section 1 does not name is refused, and so
is an unknown slot inside a typed part.

The kinetics record (:class:`Kinetics`; W4) holds ``form``, the law in prose;
``orders``, each component's exponent, a slot approved on 2026-11-27 because D1 and
the reactor module need the orders as numbers; ``regime``; ``rate_basis``;
``reactor``, the reactor the law is bound to, with its ``catalyst`` flag; ``nominal``,
the id of the set the manifest writes; and ``parameter_sets``. A set has an ``id``, a
``role``, its ``constants`` (each a ``value`` and a ``unit`` in the source's own units,
named as ``form`` names them), its ``fitted_range`` and its ``provenance``. A fitted
range is ``"unknown"``, or ``temperature``, ``pressure`` and ``other`` ranges with the
``note`` that holds the range's source. ``unknown`` is a value of ``regime``,
``rate_basis``, ``catalyst``, a set's ``role`` and ``fitted_range``, never a missing
entry: the basis check C3.1 reads it (W6).

Cross-checks:

* each reaction's stoichiometry, base component and orders name species of
  ``components.required``;
* the orders name species of their reaction, and the base component is a reactant;
* ``nominal`` names a set of its record, the ids of a record's sets are distinct, and
  every set has the constants that ``form`` names;
* ``required`` names at least one species and none twice (compared without case).

A provenance is one of the forms of MANIFEST_SCHEMAS.md (its provenance vocabulary).
The module converts nothing: values keep the units their source gives.
"""

from __future__ import annotations

import copy
import json
import math
import re
from collections.abc import Iterator, Mapping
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
    ValidationError,
    model_validator,
)

__all__ = [
    "RATE_BASES",
    "REACTION_TYPES",
    "REGIMES",
    "ROLES",
    "SECTION_1_KEYS",
    "TYPED_KEYS",
    "UNKNOWN",
    "UNTYPED_KEYS",
    "Bounds",
    "Components",
    "Constant",
    "DesignBasis",
    "DesignBasisError",
    "FittedRange",
    "FrozenMap",
    "Kinetics",
    "OtherBounds",
    "ParameterSet",
    "PropertyPackage",
    "Provenance",
    "Reaction",
    "ReactorBinding",
    "ReferenceConversion",
    "load_design_basis",
    "load_json",
    "parse_design_basis",
]

UNKNOWN = "unknown"
"""The value written where no source states a field (W4): a value, not a gap."""

REGIMES: tuple[str, ...] = ("homogeneous_gas", "heterogeneous_catalytic", UNKNOWN)
RATE_BASES: tuple[str, ...] = (
    "reactor_volume",
    "void_volume",
    "bed_volume",
    "catalyst_mass",
    UNKNOWN,
)
ROLES: tuple[str, ...] = ("measured", "converted", "simulator_calibrated", UNKNOWN)
"""The role of a parameter set (W4; ``unknown`` added by decision 15 (1))."""

REACTION_TYPES: tuple[str, ...] = ("kinetic", "conversion")

TYPED_KEYS: tuple[str, ...] = ("case", "components", "property_package", "reactions")
"""The keys of section 1 that this module types and checks."""

UNTYPED_KEYS: tuple[str, ...] = (
    "source_run",
    "product",
    "feeds",
    "operating_windows",
    "utilities",
    "prices",
    "notes",
    "missing",
    "stop_rule",
    "drawing_facts",
)
"""The keys of section 1 kept as plain JSON, unchecked, until C1 (M3)."""

SECTION_1_KEYS: tuple[str, ...] = TYPED_KEYS + UNTYPED_KEYS

_PROVENANCE_WORDS = ("drawing", "user", "missing")
_PROVENANCE_PREFIXES = (
    "drawing:",
    "workbook:",
    "kb:",
    "lit:",
    "default:",
    "derived:",
)


class DesignBasisError(ValueError):
    """A design basis that the reader refuses; ``problems`` lists each problem.

    A single string is one problem.
    """

    def __init__(self, problems: str | list[str] | tuple[str, ...]) -> None:
        if isinstance(problems, str):
            problems = (problems,)
        self.problems: tuple[str, ...] = tuple(problems)
        super().__init__("; ".join(self.problems))

    def __reduce__(self) -> tuple[type[DesignBasisError], tuple[tuple[str, ...]]]:
        return (type(self), (self.problems,))


# -- slot types ---------------------------------------------------------------------


class FrozenMap(Mapping[str, Any]):
    """A read-only mapping that compares, copies and pickles like the dict it holds.

    The mapping slots of the readers are held in it. Unlike ``types.MappingProxyType``,
    it survives ``copy.deepcopy`` and pickling (the review of session C's round-2
    fixes, 2026-11-28). Like any mapping that compares by value, it is not hashable.
    """

    __slots__ = ("_data",)

    def __init__(self, data: Mapping[str, Any] | None = None) -> None:
        object.__setattr__(self, "_data", dict(data or {}))

    def __getitem__(self, key: str) -> Any:
        return self._data[key]

    def __iter__(self) -> Iterator[str]:
        return iter(self._data)

    def __len__(self) -> int:
        return len(self._data)

    def __setattr__(self, name: str, value: Any) -> None:
        raise AttributeError(f"{type(self).__name__} is read-only")

    def __repr__(self) -> str:
        return f"{type(self).__name__}({self._data!r})"

    def __reduce__(self) -> tuple[type[FrozenMap], tuple[dict[str, Any]]]:
        return (type(self), (self._data,))


def _plain_copy(value: Any) -> Any:
    # An untyped value is kept as a copy of what was given. A value that cannot be
    # copied, or that nests too deeply to copy, is refused with the module's error.
    try:
        return copy.deepcopy(value)
    except RecursionError:
        raise ValueError("nests too deeply to be read") from None
    except TypeError as exc:
        raise ValueError(f"must be plain JSON, which can be copied ({exc})") from None


def _not_blank(value: str) -> str:
    if not value.strip():
        raise ValueError("must not be blank")
    return value


def _provenance(value: str) -> str:
    if value in _PROVENANCE_WORDS:
        return value
    for prefix in _PROVENANCE_PREFIXES:
        if value.startswith(prefix) and value[len(prefix) :].strip():
            return value
    forms = ", ".join(
        [*_PROVENANCE_WORDS, *(f"{p}<...>" for p in _PROVENANCE_PREFIXES)]
    )
    raise ValueError(f"must be a provenance of MANIFEST_SCHEMAS.md ({forms})")


def _list_or_tuple(value: Any) -> Any:
    if not isinstance(value, list | tuple):
        raise ValueError(f"must be a list, not {type(value).__name__}")
    return value


Text = Annotated[str, AfterValidator(_not_blank)]
Provenance = Annotated[str, AfterValidator(_provenance)]
Numbers = Annotated[
    dict[Text, float],
    AfterValidator(FrozenMap),
    PlainSerializer(dict, return_type=dict),
]
"""A JSON object of numbers, held as a read-only mapping (:class:`FrozenMap`)."""
Plain = Annotated[Any, AfterValidator(_plain_copy)]
"""Plain JSON kept unchecked, as a copy of what was given."""
Names = Annotated[
    tuple[Text, ...], BeforeValidator(_list_or_tuple), Field(strict=False)
]
Confidence = Annotated[float, Field(ge=0, le=1)]


class _Slots(BaseModel):
    """Strict slots: no unknown key, no coercion, finite numbers, no reassignment.

    A mapping slot is a read-only view, so a model that holds one is not hashable.
    """

    model_config = ConfigDict(
        extra="forbid", strict=True, frozen=True, allow_inf_nan=False
    )


def _word(value: Any) -> str:
    # The discriminator of a slot that holds either the word "unknown" or a value.
    return "word" if isinstance(value, str) else "value"


# -- components and the property package ----------------------------------------------


class Components(_Slots):
    """The species of the case. ``required`` is what D0 makes the package hold."""

    required: Names
    feeds: Names | None = None
    reaction_species: Names | None = None
    products: Names | None = None
    combustion: Names | None = None
    note: Text | None = None

    @model_validator(mode="after")
    def _required(self) -> Components:
        if not self.required:
            raise ValueError("required must name at least one species")
        keys = [name.casefold() for name in self.required]
        repeated = sorted({n for n in self.required if keys.count(n.casefold()) > 1})
        if repeated:
            raise ValueError(
                f"required names {', '.join(repeated)} more than once (compared "
                "without case)"
            )
        return self


class PropertyPackage(_Slots):
    """The package D0 sets and its source (decision 15 (5))."""

    name: Text
    provenance: Provenance
    note: Text | None = None


# -- the kinetics record (W4) -----------------------------------------------------------


class Constant(_Slots):
    """A constant of a parameter set, in the units its source gives."""

    value: float
    unit: Text


class Bounds(_Slots):
    """A range of one quantity: ``min``, ``max`` or both, in ``unit``."""

    min: float | None = None
    max: float | None = None
    unit: Text

    @model_validator(mode="after")
    def _bounds(self) -> Bounds:
        if self.min is None and self.max is None:
            raise ValueError("must hold min, max or both")
        if self.min is not None and self.max is not None and self.min > self.max:
            raise ValueError(f"min {self.min!r} lies above max {self.max!r}")
        return self


class OtherBounds(Bounds):
    """A range of a quantity other than temperature and pressure."""

    quantity: Text


OtherRanges = Annotated[
    tuple[OtherBounds, ...], BeforeValidator(_list_or_tuple), Field(strict=False)
]

_OWN_SLOTS = ("temperature", "pressure")
"""The two quantities of a fitted range that have a slot of their own."""


class FittedRange(_Slots):
    """The range in which a set was fitted, as its source states it (W4).

    ``note`` holds the range's source, as the keys of the question example of
    MANIFEST_SCHEMAS.md section 11 show (``fitted_range.note``).
    """

    temperature: Bounds | None = None
    pressure: Bounds | None = None
    other: OtherRanges = ()
    note: Text

    @model_validator(mode="after")
    def _some_range(self) -> FittedRange:
        if self.temperature is None and self.pressure is None and not self.other:
            raise ValueError("must hold a temperature, a pressure or another range")
        # quantity names are compared without case, as the required species are
        quantities = [o.quantity for o in self.other]
        keys = [q.casefold() for q in quantities]
        problems = []
        twice = sorted({q for q, k in zip(quantities, keys) if keys.count(k) > 1})
        if twice:
            problems.append(
                f"other names {', '.join(twice)} more than once (compared without case)"
            )
        own = sorted({q for q, k in zip(quantities, keys) if k in _OWN_SLOTS})
        if own:
            problems.append(
                f"other names {', '.join(own)}, which has its own slot (temperature, "
                "pressure)"
            )
        if problems:
            raise DesignBasisError(problems)
        return self


FittedRangeSlot = Annotated[
    Annotated[Literal["unknown"], Tag("word")] | Annotated[FittedRange, Tag("value")],
    Discriminator(_word),
]

CatalystFlag = Annotated[
    Annotated[Literal["unknown"], Tag("word")] | Annotated[bool, Tag("value")],
    Discriminator(_word),
]


class ParameterSet(_Slots):
    """One published set of the law's constants (W4)."""

    id: Text
    role: Literal["measured", "converted", "simulator_calibrated", "unknown"]
    constants: Annotated[
        dict[Text, Constant],
        AfterValidator(FrozenMap),
        PlainSerializer(dict, return_type=dict),
    ]
    fitted_range: FittedRangeSlot
    provenance: Provenance
    note: Text | None = None

    @model_validator(mode="after")
    def _some_constant(self) -> ParameterSet:
        if not self.constants:
            raise ValueError("constants must hold at least one constant")
        return self


ParameterSets = Annotated[
    tuple[ParameterSet, ...], BeforeValidator(_list_or_tuple), Field(strict=False)
]


class ReactorBinding(_Slots):
    """The reactor a law is bound to, with its catalyst flag and its source."""

    unit_id: Text
    catalyst: CatalystFlag
    provenance: Provenance
    note: Text | None = None


def _word_in(name: str, text: str) -> bool:
    pattern = rf"(?<![A-Za-z0-9_]){re.escape(name)}(?![A-Za-z0-9_])"
    return re.search(pattern, text) is not None


class Kinetics(_Slots):
    """The typed kinetics record of a reaction (W4; MANIFEST_SCHEMAS.md section 1)."""

    form: Text
    orders: Numbers
    regime: Literal["homogeneous_gas", "heterogeneous_catalytic", "unknown"]
    rate_basis: Literal[
        "reactor_volume", "void_volume", "bed_volume", "catalyst_mass", "unknown"
    ]
    reactor: ReactorBinding
    nominal: Text
    parameter_sets: ParameterSets
    provenance: Provenance
    confidence: Confidence | None = None
    note: Text | None = None
    policy: Text | None = None

    @model_validator(mode="after")
    def _record(self) -> Kinetics:
        problems = []
        if not self.orders:
            problems.append("orders must give the order of at least one component")
        ids = [s.id for s in self.parameter_sets]
        if not ids:
            problems.append("parameter_sets must hold at least one set")
        repeated = sorted({i for i in ids if ids.count(i) > 1})
        if repeated:
            problems.append(f"parameter_sets repeat the ids {', '.join(repeated)}")
        if ids and self.nominal not in ids:
            problems.append(
                f"nominal {self.nominal!r} names no set of the record ({', '.join(ids)})"
            )
        names = {name for s in self.parameter_sets for name in s.constants}
        for parameter_set in self.parameter_sets:
            lacks = sorted(names - set(parameter_set.constants))
            if lacks:
                problems.append(
                    f"the set {parameter_set.id!r} lacks the constants "
                    f"{', '.join(lacks)}, which another set of the record holds: every "
                    "set of a record holds the same constants"
                )
        absent = sorted(n for n in names if not _word_in(n, self.form))
        if absent:
            problems.append(
                f"the constants {', '.join(absent)} are not named in form, the law in "
                "prose"
            )
        if problems:
            raise DesignBasisError(problems)
        return self

    @property
    def nominal_set(self) -> ParameterSet:
        """The set the manifest writes."""
        return next(s for s in self.parameter_sets if s.id == self.nominal)


class ReferenceConversion(_Slots):
    """The reference conversion of a reaction, with its role (section 1)."""

    value: float
    unit: Text
    provenance: Provenance
    confidence: Confidence | None = None
    role: Text | None = None


class Reaction(_Slots):
    """A reaction of the design basis, with its kinetics record where it has a law."""

    name: Text
    type: Literal["kinetic", "conversion"]
    stoichiometry: Numbers
    base_component: Text
    kinetics: Kinetics | None = None
    conversion: ReferenceConversion | None = None

    @model_validator(mode="after")
    def _reaction(self) -> Reaction:
        problems = []
        coefficients = self.stoichiometry
        if any(c == 0 for c in coefficients.values()):
            zero = sorted(k for k, c in coefficients.items() if c == 0)
            problems.append(f"stoichiometry gives {', '.join(zero)} a coefficient of 0")
        if not any(c < 0 for c in coefficients.values()) or not any(
            c > 0 for c in coefficients.values()
        ):
            problems.append("stoichiometry must hold a reactant and a product")
        if not coefficients.get(self.base_component, 0) < 0:
            problems.append(
                f"base_component {self.base_component!r} is not a reactant of the "
                "stoichiometry"
            )
        if self.type == "kinetic" and self.kinetics is None:
            problems.append("a kinetic reaction needs its kinetics record")
        if self.type == "conversion" and self.conversion is None:
            problems.append("a conversion reaction needs its conversion")
        if self.kinetics is not None:
            strange = sorted(set(self.kinetics.orders) - set(coefficients))
            if strange:
                problems.append(
                    f"kinetics.orders names {', '.join(strange)}, which are not "
                    "species of the reaction"
                )
        if problems:
            raise DesignBasisError(problems)
        return self

    def species(self) -> set[str]:
        """Every species the reaction names: stoichiometry, base component, orders."""
        names = {*self.stoichiometry, self.base_component}
        if self.kinetics is not None:
            names |= set(self.kinetics.orders)
        return names


Reactions = Annotated[
    tuple[Reaction, ...], BeforeValidator(_list_or_tuple), Field(strict=False)
]


class DesignBasis(_Slots):
    """The design basis of a case, typed where M1 needs it (section 1)."""

    case: Text | None = None
    components: Components
    property_package: PropertyPackage
    reactions: Reactions
    source_run: Plain = None
    product: Plain = None
    feeds: Plain = None
    operating_windows: Plain = None
    utilities: Plain = None
    prices: Plain = None
    notes: Plain = None
    missing: Plain = None
    stop_rule: Plain = None
    drawing_facts: Plain = None

    @model_validator(mode="after")
    def _cross_checks(self) -> DesignBasis:
        problems = []
        names = [r.name for r in self.reactions]
        repeated = sorted({n for n in names if names.count(n) > 1})
        if repeated:
            problems.append(f"reactions repeat the names {', '.join(repeated)}")
        required = set(self.components.required)
        for reaction in self.reactions:
            absent = sorted(reaction.species() - required)
            if absent:
                problems.append(
                    f"the reaction {reaction.name!r} names {', '.join(absent)}, which "
                    "components.required does not hold"
                )
        if problems:
            raise DesignBasisError(problems)
        return self

    def reaction(self, name: str) -> Reaction:
        """The reaction of that name; a name the basis does not hold raises KeyError."""
        for reaction in self.reactions:
            if reaction.name == name:
                return reaction
        raise KeyError(name)


# -- reading -----------------------------------------------------------------------------


_TAG_MESSAGES = {
    ("catalyst", "word"): "must be true, false or 'unknown'",
    ("fitted_range", "word"): "must be 'unknown' or a range",
}
"""The two slots that hold the word ``unknown`` or a value, by their tags."""


def _tagged(where: list[str]) -> bool:
    """Whether the place is one of the two tagged slots: a reactor's catalyst, or a
    set's fitted range (``parameter_sets.<index>.fitted_range``)."""
    if len(where) < 2:
        return False
    if (where[-2], where[-1]) == ("reactor", "catalyst"):
        return True
    return where[-1] == "fitted_range" and where[-2].isdigit()


def _problems(exc: ValidationError) -> list[str]:
    problems = []
    for error in exc.errors(include_url=False):
        loc = [str(part) for part in error["loc"]]
        message = error["msg"].removeprefix("Value error, ")
        where: list[str] = []
        for part in loc:
            if _tagged(where) and part in ("word", "value"):
                # drop the tag of the slot's two branches from the place
                message = _TAG_MESSAGES.get((where[-1], part), message)
                continue
            where.append(part)
        cause = error.get("ctx", {}).get("error")
        messages = (
            list(cause.problems) if isinstance(cause, DesignBasisError) else [message]
        )
        place = ".".join(where)
        problems.extend(f"{place}: {m}" if place else m for m in messages)
    return problems


def parse_design_basis(data: Mapping[str, Any]) -> DesignBasis:
    """Validate a design basis given as plain data and return its typed model.

    Raises :class:`DesignBasisError` with one problem per item. A check across slots
    runs once the slots it reads are valid.
    """
    if not isinstance(data, Mapping):
        raise DesignBasisError(
            f"a design basis must be an object, not {type(data).__name__}"
        )
    if not all(isinstance(key, str) for key in data):
        raise DesignBasisError("the keys of a design basis must be strings")
    unknown = sorted(set(data) - set(SECTION_1_KEYS))
    known = {k: v for k, v in data.items() if k in SECTION_1_KEYS}
    problems = [_unknown_keys(unknown)] if unknown else []
    try:
        basis = DesignBasis.model_validate(known)
    except ValidationError as exc:
        raise DesignBasisError(problems + _problems(exc)) from exc
    if problems:
        raise DesignBasisError(problems)
    return basis


def _unknown_keys(unknown: list[str]) -> str:
    return (
        f"the keys {', '.join(repr(k) for k in unknown)} are not keys of "
        f"MANIFEST_SCHEMAS.md section 1 ({', '.join(SECTION_1_KEYS)})"
    )


def _no_constant(name: str) -> None:
    raise ValueError(f"{name} is not a JSON number")


def _shown(text: str) -> str:
    # a number as the file spells it, shortened when it is long
    return text if len(text) <= 24 else f"{text[:12]}... ({len(text)} characters)"


def _finite_float(text: str) -> float:
    value = float(text)
    if not math.isfinite(value):
        raise ValueError(f"{_shown(text)} is too large for a float")
    return value


def _finite_int(text: str) -> int:
    # an integer is kept as an int, but one too large for a float is refused as a
    # float literal of that size is (the review of 2026-11-28)
    try:
        value = int(text)
        float(value)
    except (OverflowError, ValueError):
        # ValueError: beyond Python's digit limit for int(), far beyond a float
        raise ValueError(f"{_shown(text)} is too large for a float") from None
    return value


def _pairs(pairs: list[tuple[str, Any]]) -> dict[str, Any]:
    out: dict[str, Any] = {}
    for key, value in pairs:
        if key in out:
            raise ValueError(f"the key {key!r} appears twice in one object")
        out[key] = value
    return out


def load_json(path: str | Path) -> Any:
    """Read a JSON file strictly: no NaN or Infinity, no number too large for a float,
    and no key twice in an object.

    A file that is not such JSON, or that nests too deeply to be read, raises
    ``ValueError``; a file that cannot be read raises ``OSError``.
    """
    text = Path(path).read_text(encoding="utf-8")
    try:
        return json.loads(
            text,
            object_pairs_hook=_pairs,
            parse_constant=_no_constant,
            parse_float=_finite_float,
            parse_int=_finite_int,
        )
    except RecursionError:
        raise ValueError("the JSON nests too deeply to be read") from None


def load_design_basis(path: str | Path) -> DesignBasis:
    """Read ``design_basis.json``: the one reader of that file (W4)."""
    try:
        data = load_json(path)
    except ValueError as exc:
        raise DesignBasisError(f"{path}: {exc}") from exc
    return parse_design_basis(data)
