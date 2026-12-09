"""The variables of a search (C3 -> E4/E3/E1): the one reader of ``variables.json``.

MANIFEST_SCHEMAS.md section 3 gives the file: the candidate variables, the structural
tier, the constraints by class, the objectives and the reference-point policy. C3
writes it from M3. At M1 it is written by hand
(``tests/optim/fixtures/cs4_inputs/variables.json``), and code reads ``initial`` back
(A8b) and writes the entry of each outlet that D0 added (W16.1). The renderings below
were decided by the orchestrator on 2026-11-28 in auto mode, for Haochen's
confirmation (``orch_decisions_e_variables.md`` in the round's notes folder, points 1
to 7). Each default stands in one named place.

* **What is typed** (point 1). ``variables`` and ``structural_tier`` (:class:`Variable`,
  with its :class:`Handle`), ``constraints`` (one model per ``kind``:
  :class:`Outcome`, :class:`CheckEntry`, :class:`HiddenEntry`,
  :class:`EqualityEntry`), ``objectives`` (:class:`Objective`) and ``reported``. An
  unknown slot or top-level key is refused. ``identifier_rule`` and
  ``reference_point`` are kept as plain JSON copies, unchecked. An outcome entry's own
  slots are ``id``, ``kind``, ``class`` and ``note``; its other five fields are the
  catalogue's (:data:`~sketch2sim.optim.constraints.CONSTRAINT_FIELDS`), handed to
  :func:`~sketch2sim.optim.constraints.parse_constraint`.
* **Bounds** (points 1 and 1a). A bound is a number or exactly :data:`WAITING_BOUND`
  ("…", as the schemas' example writes the bed volumes' bounds). A bound that waits is
  never compared. ``lower`` and ``upper`` stand together, and two numbers must have
  ``lower < upper``. ``lower < initial < upper`` is a problem :func:`check_bounds`
  returns, not a refusal: the probe-11 base case fails it on three variables.
* **What waits** (point 2). The first cs4 file leaves out what waits for the gated base
  case or for M2. :func:`waiting` lists it per entry, and
  :func:`check_ready_for_search` refuses the file while anything waits (E1 calls it at
  M2).
* **Kinds, classes and ids** (point 3): :data:`KINDS`, :data:`CLASS_OF_KIND`,
  :data:`VARIABLE_KIND_OF_LIST`, :data:`VARIABLE_CLASSES`; an id holds none of
  :data:`ID_FORBIDDEN` and is unique across the five typed lists; the prefix
  :data:`OUTLET_PREFIX` is reserved for the outlets' entries (:func:`outlet_id`).
* **The outlet entry's writer** (point 4): :func:`outlet_entry` and
  :func:`outlet_entries`, over the ``completion.add_outlets`` items of
  ``d0_record.json`` and a base-case reader; :func:`check_outlets` checks a file
  against those items. The factor of tau comes from the term (session B's
  ``RELATIVE_TOLERANCE``); this module holds none.
* **``initial`` read back** (point 5): :func:`read_initial` and :func:`with_initial`.
* **The checks against the manifest** (point 6): :func:`check_against_manifest`, over
  session F's per-mark records as plain mappings.

The checks that C3's rules pass makes against D0's handle table and the registry of
verified COM members are not built at M1 (plan section 9.4, row A8: "M3 for (c)");
when they are built, they live here. This module reads no file but ``variables.json``
and writes none: a caller writes what it returns.
"""

from __future__ import annotations

import math
import numbers
import re
import reprlib
from collections.abc import Iterable, Mapping, Sequence
from dataclasses import dataclass
from pathlib import Path
from typing import Annotated, Any, ClassVar, Literal

from pydantic import (
    AfterValidator,
    BaseModel,
    BeforeValidator,
    ConfigDict,
    Field,
    ValidationError,
    model_validator,
)

from sketch2sim.optim.basis_check import (
    SENTINEL,
    BasisCheckError,
    RelativeTolerance,
    ZeroTerm,
    parse_terms,
)
from sketch2sim.optim.constraints import (
    CONSTRAINT_FIELDS,
    Constraint,
    ConstraintError,
    Read,
    Reader,
    UpperLimitConstraint,
    parse_constraint,
    read_value,
)
from sketch2sim.optim.design_basis import FrozenMap, Provenance, load_json

__all__ = [
    "BED_VOLUME",
    "CLASS_OF_KIND",
    "EXTENSIVE_LIST_ENTRIES",
    "FEED_MOLAR_FLOW",
    "ID_FORBIDDEN",
    "KINDS",
    "MARKS",
    "MARK_FIELDS",
    "OUTLET_PREFIX",
    "OUTLET_READ",
    "PLAIN_MAX_DEPTH",
    "REQUIRED_KEYS",
    "SEARCH_SLOTS",
    "SECTION_3_KEYS",
    "VARIABLE_CLASSES",
    "VARIABLE_KINDS",
    "VARIABLE_KIND_OF_LIST",
    "WAITING_BOUND",
    "CheckEntry",
    "EqualityEntry",
    "Handle",
    "HiddenEntry",
    "InitialReads",
    "Objective",
    "Outcome",
    "Variable",
    "VariablesError",
    "VariablesFile",
    "check_against_manifest",
    "check_bounds",
    "check_outlets",
    "check_ready_for_search",
    "extensive_tunable_problem",
    "load_variables",
    "outlet_entries",
    "outlet_entry",
    "outlet_id",
    "outlet_tolerance",
    "parse_variables",
    "read_initial",
    "waiting",
    "with_initial",
]

# -- the named places of the renderings (orch_decisions_e_variables.md) ------------------

SECTION_3_KEYS: tuple[str, ...] = (
    "variables",
    "structural_tier",
    "constraints",
    "objectives",
    "reported",
    "identifier_rule",
    "reference_point",
)
"""The top-level keys of MANIFEST_SCHEMAS.md section 3, in its order."""

REQUIRED_KEYS: tuple[str, ...] = ("variables", "structural_tier", "constraints")
"""The keys a file must hold at M1 (point 1); nothing reads the others before M2."""

KINDS: tuple[str, ...] = ("outcome", "check", "equality", "hidden")
"""The kinds of a constraint entry, the four of section 3's example (point 3)."""

CLASS_OF_KIND: Mapping[str, str | None] = FrozenMap(
    {"outcome": "measurable", "check": "hidden", "equality": None, "hidden": "hidden"}
)
"""The ``class`` each kind holds, as the example has it; the equality has none."""

VARIABLE_KIND_OF_LIST: Mapping[str, str] = FrozenMap(
    {"variables": "continuous", "structural_tier": "integer"}
)
"""The ``kind`` of an entry of each list of variables (point 1)."""

VARIABLE_KINDS: tuple[str, ...] = tuple(dict.fromkeys(VARIABLE_KIND_OF_LIST.values()))
"""The kinds a variable takes, those of :data:`VARIABLE_KIND_OF_LIST`."""

VARIABLE_CLASSES: tuple[str, ...] = ("hard", "heuristic", "guess")
"""A variable's ``class``: schemas section 9 (``hard`` / ``heuristic``) and plan row C3
(``guess``-class rows, with no source) (point 3)."""

WAITING_BOUND = "…"
"""The one string a bound may hold: "…", a bound that waits (points 1 and 1a)."""

ID_FORBIDDEN: tuple[str, ...] = (".", ":")
"""What an id never holds: a ``.`` breaks the dotted key of schemas section 11, a ``:``
the register's id ``<class>:<object>:<key>`` (point 3)."""

OUTLET_PREFIX = "outlet_"
"""The prefix of the entry of an outlet D0 added, reserved for those entries."""

OUTLET_READ: Mapping[str, str] = FrozenMap(
    {"object": "stream", "member": "MolarFlow", "unit": "kgmole/h"}
)
"""The read of an outlet's slack, and of its tolerance's ``of``, but for the name: the
outlet's ``MolarFlow`` in kgmole/h (``constraints_outlet_brief.md``, points 1 and 2)."""

OUTLET_SOURCE = (
    "W16.1: an outlet that D0 adds carries no flow (constraints_outlet_brief.md, "
    "approved on 2026-11-27); written by code from d0_record.json, "
    "completion.add_outlets.{address}"
)
OUTLET_LIMIT_NOTE = (
    "tau = {factor!r} x |{value!r}| kgmole/h: the factor and the base-case MolarFlow "
    "of {drawn} are those of the term {term} of d0_record.json"
)
OUTLET_SCALE_FROM = "the limit itself, tau (constraints_outlet_brief.md, point 3)"

SEARCH_SLOTS: Mapping[str, tuple[str, ...]] = FrozenMap(
    {
        "variables": (
            "lower",
            "upper",
            "initial",
            "provenance",
            "confidence",
            "class",
            "justification",
            "opposed_by",
        ),
        "structural_tier": ("lower", "upper", "initial"),
    }
)
"""The slots an entry must hold before a search, those of section 3's example: what
:func:`waiting` lists when they are left out or wait (point 2)."""

MARKS: tuple[str, ...] = ("tunable", "structural")
"""The two marks of the manifest that a variable answers (schemas section 2)."""

MARK_FIELDS: tuple[str, ...] = (
    "variable_id",
    "mark",
    "unit",
    "extensive",
    "list_entry",
)
"""The fields of session F's mark record that :func:`check_against_manifest` reads; it
ignores the others (``path``, ``value``) (point 6)."""

BED_VOLUME = "bed_volume"
FEED_MOLAR_FLOW = "feed_molar_flow"
EXTENSIVE_LIST_ENTRIES: tuple[str, ...] = (BED_VOLUME, FEED_MOLAR_FLOW)
"""The entries of session F's list of extensive values on which a tunable may stand: a
kinetic reactor's bed volume at the reference feed (A2), and a feed's molar flow written
as an intensive variable (point 6; :func:`extensive_tunable_problem` holds the rule)."""

PLAIN_MAX_DEPTH = 100
"""How deep the plain parts (``identifier_rule``, ``reference_point``) may nest: a guard
that keeps their copy clear of the interpreter's recursion limit (the example's nest one
level)."""

_MEMBER = re.compile(r"[A-Za-z_][A-Za-z0-9_]*")


class VariablesError(ValueError):
    """A file, or an input of a check, that this module refuses; ``problems`` lists
    each problem. A single string is one problem."""

    def __init__(self, problems: str | list[str] | tuple[str, ...]) -> None:
        if isinstance(problems, str):
            problems = (problems,)
        self.problems: tuple[str, ...] = tuple(problems)
        super().__init__("; ".join(self.problems))

    def __reduce__(self) -> tuple[type[VariablesError], tuple[tuple[str, ...]]]:
        return (type(self), (self.problems,))


# -- slot types ------------------------------------------------------------------------------


def _not_blank(value: str) -> str:
    if not value.strip():
        raise ValueError("must not be blank")
    return value


def _id(value: str) -> str:
    _not_blank(value)
    held = [c for c in ID_FORBIDDEN if c in value]
    if held:
        raise ValueError(
            f"{value!r} holds {' and '.join(repr(c) for c in held)}: an id holds no "
            f"{' and no '.join(repr(c) for c in ID_FORBIDDEN)} (the dotted key of "
            "schemas section 11; the register's ids)"
        )
    return value


def _list_or_tuple(value: Any) -> Any:
    if not isinstance(value, list | tuple):
        raise ValueError(f"must be a list, not {type(value).__name__}")
    return value


def _finite(value: Any) -> bool:
    """Whether a value is a finite real number (a bool is not one)."""
    if isinstance(value, bool) or not isinstance(value, numbers.Real):
        return False
    try:
        return math.isfinite(float(value))
    except OverflowError:
        return False


def _shown(value: Any) -> str:
    """A refused value as a message prints it: shortened, and never raising. A deep
    nesting, or an integer too long to print, is described instead."""
    if isinstance(value, int) and not isinstance(value, bool):
        try:
            text = repr(value)
        except ValueError:
            return "an integer too long to print"
        return text if len(text) <= 40 else f"{text[:20]}... ({len(text)} digits)"
    try:
        return reprlib.repr(value)
    except (RecursionError, ValueError):
        return f"a {type(value).__name__}"


def _one_of(choices: tuple[str, ...], what: str) -> Any:
    def check(value: str) -> str:
        if value not in choices:
            raise ValueError(f"{_shown(value)} is not {what} ({', '.join(choices)})")
        return value

    return check


def _bound(value: Any) -> float | str | None:
    # null stands for an absent bound, as an absent optional slot does elsewhere
    if value is None:
        return None
    if isinstance(value, str) and value == WAITING_BOUND:
        return WAITING_BOUND
    if not _finite(value):
        raise ValueError(
            f"must be a finite number, or {WAITING_BOUND!r} while the bound waits, "
            f"not {_shown(value)}"
        )
    return float(value)


Text = Annotated[str, AfterValidator(_not_blank)]
Id = Annotated[str, AfterValidator(_id)]
Bound = Annotated[Any, AfterValidator(_bound)]
"""A bound: a number, or :data:`WAITING_BOUND`."""
Names = Annotated[
    tuple[Text, ...], BeforeValidator(_list_or_tuple), Field(strict=False)
]
Confidence = Annotated[float, Field(ge=0, le=1)]


class _Slots(BaseModel):
    """Strict slots: no unknown key, no coercion, finite numbers, immutable."""

    model_config = ConfigDict(
        extra="forbid",
        strict=True,
        frozen=True,
        allow_inf_nan=False,
        populate_by_name=False,
    )


# -- variables ---------------------------------------------------------------------------------


class Handle(_Slots):
    """Where a variable is written in HYSYS (section 3's ``hysys_handle``).

    ``object``, ``name`` and ``member`` are text, not checked against D0's handle table
    or the registry at M1 (point 1); the example's ``R101_V1`` holds prose in its
    member. ``index`` names an item of a vector member, ``spec`` a column
    specification, ``setter`` the call that writes, and ``written_as`` how the value is
    written when it is not the member's own value.
    """

    object: Text
    name: Text
    member: Text
    setter: Text | None = None
    index: Annotated[int, Field(ge=0)] | None = None
    spec: Text | None = None
    written_as: Text | None = None

    def key(self) -> tuple[str, str, str | None, str, int | None]:
        """What two handles that write the same value share (point 1): ``object``,
        ``name`` and ``spec`` without case, the member's leading identifier, and
        ``index`` as written."""
        match = _MEMBER.match(self.member.strip())
        member = match.group(0) if match else self.member.strip()
        spec = self.spec.casefold() if self.spec is not None else None
        return (self.object.casefold(), self.name.casefold(), spec, member, self.index)


class Variable(_Slots):
    """An entry of ``variables`` or ``structural_tier``, with the example's slots.

    Only ``id``, ``equipment``, ``kind``, ``unit`` and ``hysys_handle`` are required at
    M1; :func:`waiting` lists the others that a search needs (:data:`SEARCH_SLOTS`).
    """

    LIST: ClassVar[str] = ""

    id: Id
    equipment: Text
    kind: Annotated[str, AfterValidator(_one_of(VARIABLE_KINDS, "a kind of variable"))]
    unit: Text
    lower: Bound = None
    upper: Bound = None
    initial: float | None = None
    hysys_handle: Handle
    provenance: Provenance | None = None
    confidence: Confidence | None = None
    class_: (
        Annotated[str, AfterValidator(_one_of(VARIABLE_CLASSES, "a class of variable"))]
        | None
    ) = Field(None, alias="class")
    justification: Text | None = None
    status: Text | None = None
    opposed_by: Names | None = None
    note: Text | None = None

    @model_validator(mode="after")
    def _entry(self) -> Variable:
        problems = []
        wanted = VARIABLE_KIND_OF_LIST.get(self.LIST)
        if wanted is not None and self.kind != wanted:
            problems.append(
                f"kind {self.kind!r}: an entry of {self.LIST} is {wanted} "
                f"({', '.join(f'{k}: {v}' for k, v in VARIABLE_KIND_OF_LIST.items())})"
            )
        if (self.lower is None) != (self.upper is None):
            problems.append("lower and upper stand together, or neither stands")
        elif self.numeric_bounds() is not None:
            lower, upper = self.numeric_bounds()
            if not lower < upper:
                problems.append(f"lower {lower!r} is not below upper {upper!r}")
        if problems:
            raise VariablesError(problems)
        return self

    def numeric_bounds(self) -> tuple[float, float] | None:
        """The two bounds when both are numbers; None when either is absent or waits."""
        if isinstance(self.lower, float) and isinstance(self.upper, float):
            return (self.lower, self.upper)
        return None

    def as_entry(self) -> dict[str, Any]:
        """The entry as it stands in ``variables.json``."""
        return self.model_dump(mode="json", by_alias=True, exclude_none=True)


class _CandidateVariable(Variable):
    LIST: ClassVar[str] = "variables"


class _StructuralVariable(Variable):
    LIST: ClassVar[str] = "structural_tier"


# -- constraints ---------------------------------------------------------------------------------


class _Classed(_Slots):
    """An entry whose ``class`` follows its ``kind`` (:data:`CLASS_OF_KIND`)."""

    @model_validator(mode="after")
    def _class_of_kind(self) -> _Classed:
        wanted = CLASS_OF_KIND[self.kind]
        if self.class_ != wanted:
            raise VariablesError(
                f"class {_shown(self.class_)}: an entry of kind {self.kind} holds the "
                f"class {wanted} (point 3)"
            )
        return self


class _OutcomeSlots(_Classed):
    id: Id
    kind: Literal["outcome"]
    class_: Text = Field(alias="class")
    note: Text | None = None


class CheckEntry(_Classed):
    """An entry of kind ``check``: a test that code enforces (``handled_by``)."""

    id: Id
    kind: Literal["check"]
    class_: Text = Field(alias="class")
    handled_by: Text

    def as_entry(self) -> dict[str, Any]:
        return self.model_dump(mode="json", by_alias=True, exclude_none=True)


class HiddenEntry(_Classed):
    """An entry of kind ``hidden``: a hidden constraint (``handled_by``)."""

    id: Id
    kind: Literal["hidden"]
    class_: Text = Field(alias="class")
    handled_by: Text

    def as_entry(self) -> dict[str, Any]:
        return self.model_dump(mode="json", by_alias=True, exclude_none=True)


class EqualityEntry(_Slots):
    """An entry of kind ``equality``: the production target (``enforced_by``)."""

    id: Id
    kind: Literal["equality"]
    enforced_by: Text

    def as_entry(self) -> dict[str, Any]:
        return self.model_dump(mode="json", by_alias=True, exclude_none=True)


@dataclass(frozen=True)
class Outcome:
    """An entry of kind ``outcome``: its own slots and the catalogue's parsed model."""

    id: str
    constraint: Constraint
    note: str | None = None
    class_: str = CLASS_OF_KIND["outcome"]
    kind: str = "outcome"

    def as_entry(self) -> dict[str, Any]:
        """The entry as it stands in ``variables.json``."""
        five = self.constraint.as_entry()
        entry = {"id": self.id, "kind": self.kind, "type": five.pop("type")}
        entry["class"] = self.class_
        entry.update(five)
        if self.note is not None:
            entry["note"] = self.note
        return entry


ConstraintEntry = Outcome | CheckEntry | HiddenEntry | EqualityEntry
_KIND_MODELS: Mapping[str, type[_Slots]] = FrozenMap(
    {"check": CheckEntry, "equality": EqualityEntry, "hidden": HiddenEntry}
)


class Objective(_Slots):
    """An objective: its id (the ledger's metric key), direction and unit."""

    id: Id
    direction: Literal["min", "max"]
    unit: Text


# -- the file -----------------------------------------------------------------------------------


@dataclass(frozen=True)
class VariablesFile:
    """``variables.json`` as typed at M1 (point 1). The plain parts
    (``identifier_rule``, ``reference_point``) are frozen copies of plain JSON: a
    mapping is a :class:`~sketch2sim.optim.design_basis.FrozenMap`, a list a tuple."""

    variables: tuple[Variable, ...]
    structural_tier: tuple[Variable, ...]
    constraints: tuple[ConstraintEntry, ...]
    objectives: tuple[Objective, ...] | None = None
    reported: tuple[str, ...] | None = None
    identifier_rule: Any = None
    reference_point: Any = None

    def all_variables(self) -> tuple[Variable, ...]:
        """The entries of ``variables``, then those of ``structural_tier``."""
        return self.variables + self.structural_tier

    def outcome_entries(self) -> tuple[Outcome, ...]:
        """The entries of kind ``outcome``, in the file's order."""
        return tuple(e for e in self.constraints if isinstance(e, Outcome))

    def variable(self, variable_id: str) -> Variable | None:
        """The entry of either list with that id, or None."""
        return next((v for v in self.all_variables() if v.id == variable_id), None)

    def outcome_constraints(self) -> dict[str, Constraint]:
        """Stage 2's input: each outcome entry's id with its parsed catalogue model,
        in the file's order (``gate.measure``; ``gate.py``, docstring, point 8)."""
        return {e.id: e.constraint for e in self.constraints if isinstance(e, Outcome)}

    def as_json(self) -> dict[str, Any]:
        """The file as plain JSON; :func:`parse_variables` reads it back unchanged."""
        out: dict[str, Any] = {
            "variables": [v.as_entry() for v in self.variables],
            "structural_tier": [v.as_entry() for v in self.structural_tier],
            "constraints": [e.as_entry() for e in self.constraints],
        }
        if self.objectives is not None:
            out["objectives"] = [o.model_dump(mode="json") for o in self.objectives]
        if self.reported is not None:
            out["reported"] = list(self.reported)
        if self.identifier_rule is not None:
            out["identifier_rule"] = _thaw(self.identifier_rule)
        if self.reference_point is not None:
            out["reference_point"] = _thaw(self.reference_point)
        return out


class _NotPlain(ValueError):
    """A plain part that is not plain JSON."""


def _freeze(value: Any, depth: int = 0) -> Any:
    """A frozen copy of a plain JSON value; anything else raises :class:`_NotPlain`."""
    if depth > PLAIN_MAX_DEPTH:
        raise _NotPlain(f"nests more than {PLAIN_MAX_DEPTH} levels")
    if value is None or isinstance(value, bool | str):
        return value
    if isinstance(value, int):
        return value
    if isinstance(value, float):
        if not math.isfinite(value):
            raise _NotPlain(f"holds {value!r}, which JSON does not")
        return value
    if isinstance(value, Mapping):
        strange = [k for k in value if not isinstance(k, str)]
        if strange:
            raise _NotPlain(
                f"holds the key {_shown(strange[0])}; JSON keys are strings"
            )
        return FrozenMap({k: _freeze(v, depth + 1) for k, v in value.items()})
    if isinstance(value, list | tuple):
        return tuple(_freeze(v, depth + 1) for v in value)
    raise _NotPlain(f"holds a {type(value).__name__}, which JSON does not")


def _thaw(value: Any) -> Any:
    """The plain JSON of a frozen copy (:func:`_freeze`)."""
    if isinstance(value, FrozenMap):
        return {k: _thaw(v) for k, v in value.items()}
    if isinstance(value, tuple):
        return [_thaw(v) for v in value]
    return value


def _plain(data: Mapping[str, Any], key: str, problems: list[str]) -> Any:
    # identifier_rule and reference_point: kept unchecked, as frozen plain JSON
    if data.get(key) is None:
        return None
    try:
        return _freeze(data[key])
    except _NotPlain as exc:
        problems.append(f"{key}: {exc}")
        return None


def _problems(exc: ValidationError, where: str) -> list[str]:
    problems = []
    for error in exc.errors(include_url=False):
        place = ".".join([where, *(str(p) for p in error["loc"])])
        cause = error.get("ctx", {}).get("error")
        if isinstance(cause, VariablesError):
            messages = list(cause.problems)
        else:
            messages = [error["msg"].removeprefix("Value error, ")]
        problems.extend(f"{place}: {m}" for m in messages)
    return problems


def _items(data: Mapping[str, Any], key: str, problems: list[str]) -> list[Any]:
    value = data.get(key)
    if value is None:
        if key in REQUIRED_KEYS:
            problems.append(f"{key}: missing; a file holds {', '.join(REQUIRED_KEYS)}")
        return []
    if not isinstance(value, list | tuple):
        problems.append(f"{key}: must be a list, not {type(value).__name__}")
        return []
    return list(value)


def _parse_model(model: type[_Slots], given: Any, where: str, problems: list[str]):
    try:
        return model.model_validate(given)
    except ValidationError as exc:
        problems.extend(_problems(exc, where))
        return None


def _parse_constraint(given: Any, where: str, problems: list[str]):
    if not isinstance(given, Mapping):
        problems.append(f"{where}: must be an object, not {type(given).__name__}")
        return None
    kind = given.get("kind")
    if kind is None:
        problems.append(f"{where}.kind: missing; the kinds are {', '.join(KINDS)}")
        return None
    if kind not in KINDS:
        problems.append(
            f"{where}.kind: {_shown(kind)} is not a kind of section 3 ({', '.join(KINDS)})"
        )
        return None
    if kind != "outcome":
        return _parse_model(_KIND_MODELS[kind], dict(given), where, problems)
    own = {k: v for k, v in given.items() if k not in CONSTRAINT_FIELDS}
    five = {k: v for k, v in given.items() if k in CONSTRAINT_FIELDS}
    slots = _parse_model(_OutcomeSlots, own, where, problems)
    try:
        constraint = parse_constraint(five)
    except ConstraintError as exc:
        problems.extend(f"{where}: {p}" for p in exc.problems)
        return None
    if slots is None:
        return None
    return Outcome(id=slots.id, constraint=constraint, note=slots.note)


def _reported(data: Mapping[str, Any], problems: list[str]) -> tuple[str, ...] | None:
    if data.get("reported") is None:
        return None
    given = data["reported"]
    if not isinstance(given, list | tuple):
        problems.append(f"reported: must be a list, not {type(given).__name__}")
        return None
    names = []
    for i, name in enumerate(given):
        if not isinstance(name, str):
            problems.append(f"reported.{i}: must be a name, not {_shown(name)}")
            continue
        try:
            names.append(_id(name))
        except ValueError as exc:
            problems.append(f"reported.{i}: {exc}")
    return tuple(names)


def _cross_checks(file: VariablesFile, places: dict[str, list[str]]) -> list[str]:
    problems = []
    for entry_id, where in places.items():
        if len(where) > 1:
            problems.append(
                f"the id {entry_id!r} is used more than once ({', '.join(where)}): "
                "one name per quantity everywhere"
            )
    reserved = [
        f"{where[0]} ({entry_id})"
        for entry_id, where in places.items()
        if entry_id.startswith(OUTLET_PREFIX)
        and not any(e.id == entry_id for e in file.outcome_entries())
    ]
    if reserved:
        problems.append(
            f"the prefix {OUTLET_PREFIX!r} is reserved for the entries of the outlets "
            f"D0 added, which are outcome entries: {', '.join(reserved)}"
        )
    handles: dict[tuple[Any, ...], list[str]] = {}
    for variable in file.all_variables():
        handles.setdefault(variable.hysys_handle.key(), []).append(variable.id)
    for ids in handles.values():
        if len(ids) > 1:
            problems.append(
                f"the variables {', '.join(ids)} write the same handle: no two "
                "variables write the same handle"
            )
    return problems


def parse_variables(data: Mapping[str, Any]) -> VariablesFile:
    """Validate ``variables.json`` given as plain data and return its typed form.

    Raises :class:`VariablesError` with one problem per item. The checks across entries
    (ids, the reserved prefix, the handles) run once the entries are valid.
    """
    if not isinstance(data, Mapping):
        raise VariablesError(
            f"a variables file must be an object, not {type(data).__name__}"
        )
    if not all(isinstance(key, str) for key in data):
        raise VariablesError("the keys of a variables file must be strings")
    problems = []
    unknown = sorted(set(data) - set(SECTION_3_KEYS))
    if unknown:
        problems.append(
            f"the keys {', '.join(repr(k) for k in unknown)} are not keys of "
            f"MANIFEST_SCHEMAS.md section 3 ({', '.join(SECTION_3_KEYS)})"
        )
    places: dict[str, list[str]] = {}

    def place(entry: Any, where: str) -> None:
        if entry is not None:
            places.setdefault(entry.id, []).append(where)

    lists = {}
    for key, model in (
        ("variables", _CandidateVariable),
        ("structural_tier", _StructuralVariable),
    ):
        parsed = []
        for i, given in enumerate(_items(data, key, problems)):
            entry = _parse_model(model, given, f"{key}.{i}", problems)
            place(entry, f"{key}.{i}")
            parsed.append(entry)
        lists[key] = parsed
    constraints = []
    for i, given in enumerate(_items(data, "constraints", problems)):
        entry = _parse_constraint(given, f"constraints.{i}", problems)
        place(entry, f"constraints.{i}")
        constraints.append(entry)
    objectives = None
    if data.get("objectives") is not None:
        objectives = []
        for i, given in enumerate(_items(data, "objectives", problems)):
            entry = _parse_model(Objective, given, f"objectives.{i}", problems)
            place(entry, f"objectives.{i}")
            objectives.append(entry)
    reported = _reported(data, problems)
    for i, name in enumerate(reported or ()):
        places.setdefault(name, []).append(f"reported.{i}")
    plain = {
        key: _plain(data, key, problems)
        for key in ("identifier_rule", "reference_point")
    }
    if problems:
        raise VariablesError(problems)
    file = VariablesFile(
        variables=tuple(lists["variables"]),
        structural_tier=tuple(lists["structural_tier"]),
        constraints=tuple(constraints),
        objectives=None if objectives is None else tuple(objectives),
        reported=reported,
        **plain,
    )
    problems = _cross_checks(file, places)
    if problems:
        raise VariablesError(problems)
    return file


def load_variables(path: str | Path) -> VariablesFile:
    """Read ``variables.json``: the one reader of that file (``design_basis.load_json``
    refuses NaN, Infinity, a number too large for a float and a key given twice)."""
    try:
        data = load_json(path)
    except ValueError as exc:
        raise VariablesError(f"{path}: {exc}") from exc
    return parse_variables(data)


# -- what waits, and the bounds (points 1 and 2) -----------------------------------------------


def waiting(file: VariablesFile) -> dict[str, tuple[str, ...]]:
    """Per entry id, each slot of :data:`SEARCH_SLOTS` that is left out or holds
    :data:`WAITING_BOUND`, in that order; an entry with nothing waiting is not listed
    (point 2)."""
    out = {}
    for key in ("variables", "structural_tier"):
        for variable in getattr(file, key):
            values = variable.model_dump(by_alias=True)
            held = [
                slot
                for slot in SEARCH_SLOTS[key]
                if values.get(slot) is None or values[slot] == WAITING_BOUND
            ]
            if held:
                out[variable.id] = tuple(held)
    return out


def check_ready_for_search(file: VariablesFile) -> None:
    """Refuse a file while anything waits (:func:`waiting`); E1 calls it at M2."""
    held = waiting(file)
    if held:
        raise VariablesError(
            [f"{entry_id}: {', '.join(slots)} wait" for entry_id, slots in held.items()]
        )


def check_bounds(file: VariablesFile) -> tuple[str, ...]:
    """The entries whose bounds do not contain their ``initial`` (``lower < initial <
    upper``; schemas section 3). A bound that waits, or a missing ``initial``, is not
    compared. Returns the problems; raises nothing."""
    problems = []
    for variable in file.all_variables():
        bounds = variable.numeric_bounds()
        if bounds is None or variable.initial is None:
            continue
        lower, upper = bounds
        if not lower < variable.initial < upper:
            problems.append(
                f"{variable.id}: initial {variable.initial!r} lies outside "
                f"({lower!r}, {upper!r}): lower < initial < upper"
            )
    return tuple(problems)


# -- the outlet entry's writer (point 4) --------------------------------------------------------


class _AddedOutlet(BaseModel):
    """An ``add_outlets`` item of ``d0_record.json``, as plain data (the slots read)."""

    model_config = ConfigDict(extra="ignore", strict=True, frozen=True)

    unit_id: Id
    port: Text
    outlet: Text
    hysys_name: Text
    invariant: Any

    @property
    def address(self) -> str:
        """Session B's address of the item, ``<unit_id>:<port>``."""
        return f"{self.unit_id}:{self.port}"


def outlet_id(unit_id: str, outlet: str) -> str:
    """The id of an outlet's entry: ``outlet_<unit_id>_<outlet>`` (point 3)."""
    entry_id = f"{OUTLET_PREFIX}{unit_id}_{outlet}"
    try:
        return _id(entry_id)
    except ValueError as exc:
        raise VariablesError(f"the outlet id {exc}") from None


def outlet_tolerance(factor: float, value: float) -> float:
    """tau = factor x |value|, the rule of ``b_invariant_term_form.md`` section 3, which
    the outlet's entry shares with its invariant (``constraints_outlet_brief.md``, point
    6). A tau that is not a finite number above 0 raises :class:`VariablesError`: the
    slack's scale is tau, and a scale lies above 0."""
    if not (_finite(factor) and factor > 0) or not _finite(value):
        raise VariablesError(
            f"tau = {_shown(factor)} x |{_shown(value)}|: the factor is a finite number "
            "above 0 and the value a finite number"
        )
    tau = float(factor) * abs(float(value))
    if not (math.isfinite(tau) and tau > 0):
        raise VariablesError(
            f"tau = {factor!r} x |{value!r}| = {tau!r}: a slack scale is a finite "
            "number above 0"
        )
    return tau


def _is_sentinel(value: Any) -> bool:
    if isinstance(value, bool) or not isinstance(value, numbers.Real):
        return False
    try:
        return float(value) == SENTINEL
    except OverflowError:
        return False


def _outlet_item(given: Any, where: str) -> _AddedOutlet:
    if not isinstance(given, Mapping):
        raise VariablesError(f"{where}: must be an object, not {type(given).__name__}")
    try:
        return _AddedOutlet.model_validate(dict(given))
    except ValidationError as exc:
        raise VariablesError(_problems(exc, where)) from exc


def _flow_term(item: _AddedOutlet, where: str) -> ZeroTerm:
    label = f"{where} ({item.address})"
    try:
        terms = parse_terms(item.invariant, f"{where}.invariant")
    except BasisCheckError as exc:
        raise VariablesError(exc.problems) from exc
    flows = [t for t in terms if isinstance(t, ZeroTerm) and "every_point" in t.when]
    if len(flows) != 1:
        raise VariablesError(
            f"{label}: {len(flows)} terms of kind read and form zero hold every_point; "
            "the outlet's flow is exactly one (b_invariant_term_form.md, section 3)"
        )
    (term,) = flows
    problems = []
    if not _is_outlet_read(term.read, item.hysys_name):
        problems.append(
            f"{label}: the term {term.id} reads {_shape(term.read)}, not the outlet's "
            f"MolarFlow in kgmole/h ({item.hysys_name!r})"
        )
    tolerance = term.tolerance
    if not isinstance(tolerance, RelativeTolerance):
        problems.append(
            f"{label}: the term {term.id} holds no relative tolerance; tau is the "
            "factor x |the base-case flow of the drawn outlet|"
        )
    elif not _is_outlet_read(tolerance.of, None):
        problems.append(
            f"{label}: the tolerance of {term.id} reads {_shape(tolerance.of)}, not a "
            "MolarFlow in kgmole/h"
        )
    if problems:
        raise VariablesError(problems)
    return term


def _is_outlet_read(read: Read, name: str | None) -> bool:
    return (
        read.object == OUTLET_READ["object"]
        and read.member == OUTLET_READ["member"]
        and read.unit == OUTLET_READ["unit"]
        and read.components is None
        and (name is None or read.name == name)
    )


def _shape(read: Read) -> str:
    summed = f" of {', '.join(read.components)}" if read.components else ""
    return (
        f"{read.object} {read.name!r}, member {read.member}{summed}, in {read.unit!r}"
    )


def _base_value(read: Read, reader: Reader, where: str) -> float:
    raw = reader(read)
    if raw is None or _is_sentinel(raw):
        shown = "nothing" if raw is None else "-32767"
        raise VariablesError(
            f"{where}: {_shape(read)} reads {shown} at the base case: unknown, so no "
            "tau is written"
        )
    try:
        return read_value(read, lambda _handle: raw)
    except ConstraintError as exc:
        raise VariablesError([f"{where}: {p}" for p in exc.problems]) from exc


def outlet_entry(
    item: Mapping[str, Any], reader: Reader, where: str = "add_outlets"
) -> dict[str, Any]:
    """The entry of one outlet that D0 added, as code writes it (point 4; W16.1).

    ``item`` is a ``completion.add_outlets`` item of ``d0_record.json`` (``unit_id``,
    ``port``, ``outlet``, ``hysys_name`` and ``invariant``, the terms); ``reader`` reads
    the gated base case. The term is the item's ``read`` / ``zero`` term whose ``when``
    holds ``every_point``; tau = its factor x |the base-case value of its ``of``|
    (:func:`outlet_tolerance`). The entry is an ``upper_limit`` on the outlet's
    ``MolarFlow`` in kgmole/h whose limit and scale are both tau. An item without that
    one term, a term of another shape, and a base-case value that is unknown (-32767 or
    None), not a finite number or 0 raise :class:`VariablesError`: no tau is invented.
    """
    parsed = _outlet_item(item, where)
    term = _flow_term(parsed, where)
    label = f"{where} ({parsed.address})"
    of = term.tolerance.of
    value = _base_value(of, reader, label)
    try:
        tau = outlet_tolerance(term.tolerance.factor, value)
    except VariablesError as exc:
        raise VariablesError(
            [f"{label}: {_shape(of)} reads {value!r}: {p}" for p in exc.problems]
        ) from exc
    unit = OUTLET_READ["unit"]
    entry = {
        "id": outlet_id(parsed.unit_id, parsed.outlet),
        "kind": "outcome",
        "type": "upper_limit",
        "class": CLASS_OF_KIND["outcome"],
        "read": term.read.model_dump(mode="json", exclude_none=True),
        "limit": {
            "value": tau,
            "unit": unit,
            "note": OUTLET_LIMIT_NOTE.format(
                factor=term.tolerance.factor, value=value, drawn=of.name, term=term.id
            ),
        },
        "source": OUTLET_SOURCE.format(address=parsed.address),
        "slack_scale": {"value": tau, "unit": unit, "from": OUTLET_SCALE_FROM},
    }
    problems: list[str] = []
    if _parse_constraint(entry, where, problems) is None:
        raise VariablesError(problems)
    return entry


def outlet_entries(
    items: Sequence[Mapping[str, Any]], reader: Reader
) -> list[dict[str, Any]]:
    """The entries of every ``add_outlets`` item, in the record's order."""
    if isinstance(items, str | bytes) or not isinstance(items, Sequence):
        raise VariablesError("the add_outlets items are a list")
    return [
        outlet_entry(item, reader, f"add_outlets.{i}") for i, item in enumerate(items)
    ]


def check_outlets(
    file: VariablesFile,
    items: Sequence[Mapping[str, Any]],
    reader: Reader | None = None,
) -> tuple[str, ...]:
    """Check a file against the ``completion.add_outlets`` items of ``d0_record.json``.

    Each item has its entry and each ``outlet_`` entry its item; each such entry is an
    ``upper_limit`` on its item's outlet with the limit equal to the scale; and, when a
    reader of the base case is given, tau equals the writer's (:func:`outlet_entry`).
    Returns the problems; a malformed item raises :class:`VariablesError`.
    """
    if isinstance(items, str | bytes) or not isinstance(items, Sequence):
        raise VariablesError("the add_outlets items are a list")
    parsed = [_outlet_item(item, f"add_outlets.{i}") for i, item in enumerate(items)]
    for i, item in enumerate(parsed):
        _flow_term(item, f"add_outlets.{i}")
    expected: dict[str, tuple[int, _AddedOutlet]] = {}
    repeated: list[str] = []
    for i, item in enumerate(parsed):
        entry_id = outlet_id(item.unit_id, item.outlet)
        if entry_id in expected:
            repeated.append(entry_id)
        expected.setdefault(entry_id, (i, item))
    present = {
        e.id: e for e in file.outcome_entries() if e.id.startswith(OUTLET_PREFIX)
    }
    problems = [
        f"two add_outlets items give the id {entry_id!r}: one entry per item"
        for entry_id in dict.fromkeys(repeated)
    ]
    for entry_id, (_, item) in expected.items():
        if entry_id not in present:
            problems.append(
                f"the add_outlets item {item.address} has no entry {entry_id!r}"
            )
    for entry_id in present:
        if entry_id not in expected:
            problems.append(f"the entry {entry_id!r} stands for no add_outlets item")
    for entry_id, (i, item) in expected.items():
        entry = present.get(entry_id)
        if entry is None:
            continue
        constraint = entry.constraint
        if not isinstance(constraint, UpperLimitConstraint):
            problems.append(f"{entry_id}: an outlet's entry is an upper_limit")
            continue
        if not _is_outlet_read(constraint.read, item.hysys_name):
            problems.append(
                f"{entry_id}: reads {_shape(constraint.read)}, not the MolarFlow of "
                f"{item.hysys_name!r} in kgmole/h"
            )
        if constraint.limit.value != constraint.slack_scale.value:
            problems.append(
                f"{entry_id}: the limit {constraint.limit.value!r} differs from the "
                f"scale {constraint.slack_scale.value!r}; both are tau"
            )
        if reader is None:
            continue
        try:
            written = outlet_entry(items[i], reader, f"add_outlets.{i}")
        except VariablesError as exc:
            problems.extend(
                f"{entry_id}: tau cannot be checked: {p}" for p in exc.problems
            )
            continue
        if written["limit"]["value"] != constraint.limit.value:
            problems.append(
                f"{entry_id}: tau {constraint.limit.value!r} is not the writer's "
                f"{written['limit']['value']!r} at this base case"
            )
    return tuple(problems)


# -- initial read back (point 5) -----------------------------------------------------------------


@dataclass(frozen=True)
class InitialReads:
    """What :func:`read_initial` read: values by id, and the entries not read with
    their reasons (unknown at the base case, or no read rule at M1)."""

    values: Mapping[str, float]
    not_read: Mapping[str, str]


def _no_read_rule(variable: Variable) -> str | None:
    handle = variable.hysys_handle
    if variable.kind != "continuous":
        return "an integer (the stage count): its read rule waits for E1 (M2)"
    held = [
        s for s in ("index", "spec", "written_as") if getattr(handle, s) is not None
    ]
    if held:
        return (
            f"the handle holds {', '.join(held)}: no read rule at M1; it waits for E1 "
            "(M2)"
        )
    if not handle.member.isidentifier():
        return "the member is not one identifier: no read rule at M1"
    return None


def read_initial(file: VariablesFile, reader: Reader) -> InitialReads:
    """Read ``initial`` back from a base case (A8b), for each ``continuous`` entry whose
    handle is a plain read: the catalogue ``Read`` {object, name, member, unit = the
    entry's unit}. -32767, None and a value that is not a finite number are unknown,
    never a value. Writes nothing (point 5)."""
    values: dict[str, float] = {}
    not_read: dict[str, str] = {}
    for variable in file.all_variables():
        reason = _no_read_rule(variable)
        if reason is not None:
            not_read[variable.id] = reason
            continue
        handle = variable.hysys_handle
        read = Read(
            object=handle.object,
            name=handle.name,
            member=handle.member,
            unit=variable.unit,
        )
        raw = reader(read)
        if raw is None or _is_sentinel(raw):
            shown = "nothing" if raw is None else "-32767"
            not_read[variable.id] = f"unknown: {_shape(read)} reads {shown}"
            continue
        if not _finite(raw):
            not_read[variable.id] = (
                f"unknown: {_shape(read)} reads {_shown(raw)}, not a finite number"
            )
            continue
        values[variable.id] = float(raw)
    return InitialReads(values=FrozenMap(values), not_read=FrozenMap(not_read))


def with_initial(file: VariablesFile, values: Mapping[str, float]) -> dict[str, Any]:
    """A copy of the file as plain JSON with ``initial`` set from ``values`` (by id);
    the caller writes it, never over the tracked file. An id that names no variable,
    or a value that is not a finite number, raises :class:`VariablesError`."""
    if not isinstance(values, Mapping):
        raise VariablesError("the values are a mapping from variable id to value")
    ids = {v.id for v in file.all_variables()}
    problems = []
    for entry_id, value in values.items():
        if entry_id not in ids:
            problems.append(f"{_shown(entry_id)} names no variable of the file")
        elif not _finite(value):
            problems.append(
                f"{entry_id}: the initial value {_shown(value)} is not a finite number"
            )
    if problems:
        raise VariablesError(problems)
    data = file.as_json()
    for key in ("variables", "structural_tier"):
        for entry in data[key]:
            if entry["id"] in values:
                entry["initial"] = float(values[entry["id"]])
    parse_variables(data)
    return data


# -- the checks against the manifest (point 6) ---------------------------------------------------


@dataclass(frozen=True)
class _Mark:
    variable_id: str
    mark: str
    unit: str | None
    extensive: bool
    list_entry: str | None


def _mark(given: Any, where: str) -> _Mark:
    if not isinstance(given, Mapping):
        raise VariablesError(
            f"{where}: a mark record is an object, not {_shown(given)}"
        )
    absent = [f for f in MARK_FIELDS if f not in given]
    if absent:
        raise VariablesError(f"{where}: the mark record lacks {', '.join(absent)}")
    problems = []
    variable_id, mark = given["variable_id"], given["mark"]
    unit, extensive, list_entry = given["unit"], given["extensive"], given["list_entry"]
    if not isinstance(variable_id, str) or not variable_id.strip():
        problems.append(f"{where}: variable_id must be a non-blank string")
    if mark not in MARKS:
        problems.append(
            f"{where}: mark {_shown(mark)} is not one of {', '.join(MARKS)}"
        )
    if unit is not None and not isinstance(unit, str):
        problems.append(f"{where}: unit must be a string or null")
    if not isinstance(extensive, bool):
        problems.append(f"{where}: extensive must be true or false")
    if list_entry is not None and not isinstance(list_entry, str):
        problems.append(f"{where}: list_entry must be a string or null")
    if problems:
        raise VariablesError(problems)
    return _Mark(variable_id, mark, unit, extensive, list_entry)


def extensive_tunable_problem(mark: Any, variable: Variable) -> str | None:
    """The production-target rule on one extensive tunable (point 6), or None when it
    passes: it stands on the list entry ``bed_volume`` (a kinetic reactor's volume at
    the reference feed, A2), or on ``feed_molar_flow`` with a handle that holds
    ``written_as`` and a variable unit that differs from the manifest value's unit (the
    variable stays intensive: section 3, ``H2_to_tol_fresh``). ``mark`` is a mark
    record, a plain mapping as :func:`check_against_manifest` takes it."""
    if not isinstance(mark, _Mark):
        mark = _mark(mark, "mark")
    if mark.list_entry == BED_VOLUME:
        return None
    if (
        mark.list_entry == FEED_MOLAR_FLOW
        and variable.hysys_handle.written_as is not None
        and variable.unit != mark.unit
    ):
        return None
    return (
        f"{variable.id}: an extensive tunable on the list entry {mark.list_entry!r} "
        f"(unit {mark.unit!r}); exact scaling allows a {BED_VOLUME}, or a "
        f"{FEED_MOLAR_FLOW} written as an intensive variable (written_as, in another "
        "unit)"
    )


def check_against_manifest(
    file: VariablesFile, marks: Iterable[Mapping[str, Any]]
) -> tuple[str, ...]:
    """Check a file against the manifest's marks (point 6).

    ``marks`` are session F's mark records, plain mappings that hold at least
    :data:`MARK_FIELDS`. The ids of ``variables`` must equal the ``tunable`` ids, and
    those of ``structural_tier`` the ``structural`` ids (schemas sections 2 and 3); the
    file holds exactly one ``equality`` entry; and each extensive tunable passes
    :func:`extensive_tunable_problem`. Returns the problems; a malformed record raises
    :class:`VariablesError`.
    """
    if isinstance(marks, str | bytes | Mapping) or not isinstance(marks, Iterable):
        raise VariablesError("the marks are a list of mark records")
    records = [_mark(given, f"marks.{i}") for i, given in enumerate(marks)]
    problems = []
    seen: dict[str, int] = {}
    for record in records:
        seen[record.variable_id] = seen.get(record.variable_id, 0) + 1
    for variable_id, count in seen.items():
        if count > 1:
            problems.append(f"the manifest marks {variable_id!r} {count} times")
    for key, mark in (("variables", "tunable"), ("structural_tier", "structural")):
        marked = {r.variable_id for r in records if r.mark == mark}
        listed = {v.id for v in getattr(file, key)}
        for variable_id in sorted(marked - listed):
            problems.append(f"the {mark} {variable_id!r} has no entry in {key}")
        for variable_id in sorted(listed - marked):
            problems.append(f"the entry {variable_id!r} of {key} is not {mark}")
    equalities = [e.id for e in file.constraints if isinstance(e, EqualityEntry)]
    if len(equalities) != 1:
        problems.append(
            f"the file holds {len(equalities)} equality entries ({', '.join(equalities)}"
            "); the production target is exactly one"
        )
    for record in records:
        if record.mark != "tunable" or not record.extensive:
            continue
        variable = next((v for v in file.variables if v.id == record.variable_id), None)
        if variable is not None:
            problem = extensive_tunable_problem(record, variable)
            if problem is not None:
                problems.append(problem)
    return tuple(problems)
