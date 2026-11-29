"""The model and the one reader of ``spec_manifest.json`` (milestone M1; schemas section 2).

``spec_manifest.json`` holds what HYSYS needs for each stream and unit of the fork's IR:
D0 completes the fork's case from its ``completion`` block, D1 writes the rest by its
protocol, and D1.1 gates the result (plan section 5, rows D0, D1 and D1.1). This module
types and checks that rest, keeps the ``completion`` block opaque (session B's module
reads it), and hands plain values on to the modules that need them.

The renderings are the orchestrator's answers of 2026-11-28
(``orch_decisions_f_manifest.md`` in the round's notes folder), decided in auto mode
under Haochen's delegation of 2026-11-27, for his confirmation, and the renderings this
module adds where those answers are silent (listed in ``f_manifest_handback.md``). Each
default sits in one named place of this module, and the code reads it from there. No
document records them yet.

What the module does:

* :func:`parse_specification` and :func:`read_specification` take the manifest without
  its ``completion`` block, the hand-written part of a case (cs4:
  ``tests/optim/fixtures/cs4_inputs/spec_manifest.json``). :func:`assemble` adds a
  ``completion`` block given as a mapping (from session B's reader) and the hash, and
  is the only path to a whole manifest.
* :func:`parse_manifest` and :func:`read_manifest` take a whole manifest, its hash
  included: the one reader of a run folder's ``spec_manifest.json``.
* The checks, each returning its problems: :func:`extensive_problems` (the list of
  extensive values of plan section 7.1 and A2's two assertions), :func:`ir_problems`
  (the cross-checks over the IR's ids and names, passed as plain arguments) and
  :func:`completion_problems` (the block against the rest, over plain values from
  session B's reader). :func:`validate`, :func:`check_completion` and :func:`check_ready`
  raise :class:`SpecManifestError` instead; :func:`check_ready` refuses a manifest that
  is not ready for HYSYS.
* The hand-overs, each a function that returns plain values: :func:`purity_pin`,
  :func:`marks`, :func:`void_fractions`, :func:`closure_order`, :func:`d0_arguments`
  and :func:`waiting`; :func:`utility_tag` gives a utility's HYSYS tag from the
  workbook's utilities table, passed in as a plain mapping, for D0's and D1's tags.
* :func:`manifest_sha256`, the hash of a whole manifest.

The module reads no file but a manifest, starts nothing, imports no module of another
session and nothing of ``sketch2sim.optim.hysys`` (pydantic and the standard library).
A check against another file (the IR, the design basis, the workbook) takes that file's
values as plain arguments.

The models are frozen against reassignment. The dicts and lists they hold are copies of
the input; the hand-overs return new plain values.
"""

from __future__ import annotations

import hashlib
import json
import math
import re
from collections.abc import Iterable, Iterator, Mapping, Sequence
from dataclasses import dataclass
from pathlib import Path
from typing import Annotated, Any, NamedTuple

from pydantic import (
    AfterValidator,
    BaseModel,
    ConfigDict,
    Discriminator,
    Field,
    Tag,
    ValidationError,
    model_validator,
)

__all__ = [
    "ACTIVE_SPECS",
    "BED_DIAMETER",
    "BED_SPEC_KEYS",
    "BED_VOLUME",
    "COLUMN_SPEC_TYPES",
    "DERIVED_PREFIX",
    "DOF_RULES",
    "ENERGY_STREAM_OPTIONAL",
    "EXTENSIVE_KINDS",
    "EXTENSIVE_LIST",
    "FEED_MOLAR_FLOW",
    "FILLED_BY_CODE",
    "HASH_LEFT_OUT",
    "HASH_LEFT_OUT_EVERYWHERE",
    "HYSYS_NAME_OPTIONAL",
    "MARK_FIELDS",
    "MODES",
    "NEW_SPEC_KEYS",
    "ORACLE_RECORD_PATH",
    "POSITIVE_ENTRIES",
    "PROVENANCE_PREFIXES",
    "PROVENANCE_WORDS",
    "ROLE_WORDS",
    "SECTION_2_KEYS",
    "SPEC_KEYS",
    "STARTUP_GOAL",
    "STARTUP_PREFIX",
    "SUM_TOLERANCE",
    "UNITS",
    "UTILITY_TAG_KEYS",
    "Bed",
    "Column",
    "ColumnSpec",
    "EnergyStream",
    "PlainUnit",
    "PurityPin",
    "Reactor",
    "Recycle",
    "SpecManifest",
    "SpecManifestError",
    "Specification",
    "Stream",
    "Tee",
    "UtilityTag",
    "Value",
    "assemble",
    "canonical_json",
    "check_completion",
    "check_ready",
    "closure_order",
    "completion_problems",
    "d0_arguments",
    "extensive_problems",
    "ir_problems",
    "load_json",
    "manifest_sha256",
    "marks",
    "parse_manifest",
    "parse_specification",
    "purity_pin",
    "read_manifest",
    "read_specification",
    "role_word",
    "utility_tag",
    "validate",
    "void_fractions",
    "waiting",
]


class SpecManifestError(ValueError):
    """A manifest that the reader or a check refuses; ``problems`` lists each problem.

    A single string is one problem.
    """

    def __init__(self, problems: str | list[str] | tuple[str, ...]) -> None:
        if isinstance(problems, str):
            problems = (problems,)
        self.problems: tuple[str, ...] = tuple(problems)
        super().__init__("; ".join(self.problems))

    def __reduce__(self) -> tuple[type[SpecManifestError], tuple[tuple[str, ...]]]:
        return (type(self), (self.problems,))


# -- the defaults decided in auto mode, each in one named place ----------------------------

SECTION_2_KEYS: tuple[str, ...] = (
    "manifest_sha256",
    "name_map_source",
    "component_order",
    "completion",
    "streams",
    "units",
    "reaction_sets",
    "dof_ledger",
    "solve_order",
    "solve_order_source",
)
"""The top-level keys of MANIFEST_SCHEMAS.md section 2's example; no other is read."""

FILLED_BY_CODE: tuple[str, ...] = ("manifest_sha256", "component_order")
"""The two fields code fills (point 3): absent from a hand-written file."""

HASH_LEFT_OUT: tuple[str, ...] = ("manifest_sha256", "component_order")
"""The top-level keys :func:`manifest_sha256` leaves out (point 3)."""

HASH_LEFT_OUT_EVERYWHERE: tuple[str, ...] = ()
"""Keys the hash leaves out at every depth: none, so prose is hashed (point 3). Naming
``note`` here is the one change that would stop a changed note from changing the hash."""

UNITS: Mapping[str, str] = {
    "C": "temperature",
    "K": "temperature",
    "kPa": "pressure",
    "bar": "pressure",
    "%": "percent",
    "mol fraction": "fraction",
    "kgmole/h": "molar_flow",
    "kg/h": "mass_flow",
    "kW": "power",
    "m3": "volume",
    "m": "length",
    "m2": "area",
}
"""The closed table of units, each with the kind of quantity it measures (point 1). A
unit outside it is refused; a value with no unit is a count, a fraction or a ratio."""

EXTENSIVE_KINDS: frozenset[str] = frozenset(
    {"molar_flow", "mass_flow", "power", "volume", "length", "area"}
)
"""The kinds of :data:`UNITS` that are extensive (point 1)."""

FEED_MOLAR_FLOW = "feed_molar_flow"
"""A list entry: the ``molar_flow`` of a stream among the IR's feed ids, which the check
takes as a required plain argument; a ``molar_flow`` on any other stream is refused."""

BED_VOLUME = "bed_volume"
"""A list entry: a kinetic bed's ``volume``, the reactor volume at the reference feed
(A2), ``tunable`` or ``fixed``."""

BED_DIAMETER = "bed_diameter"
"""A list entry: a bed's ``diameter``, ``fixed``, beside its volume (probe 10: the
volume is written through the tube length at this diameter)."""

STARTUP_GOAL = "startup_goal"
"""A list entry: the goal of an inactive column specification whose role is
``startup only: ...`` (A3's start-up specifications), never one of role ``fixed``."""

EXTENSIVE_LIST: tuple[str, ...] = (
    FEED_MOLAR_FLOW,
    BED_VOLUME,
    BED_DIAMETER,
    STARTUP_GOAL,
)
"""The list of extensive values a manifest may hold (plan section 7.1; point 1). An entry
left out of this tuple no longer stands on the list. A3's declared exception, an active
overhead vapour rate, is not on it."""

POSITIVE_ENTRIES: frozenset[str] = frozenset(
    {FEED_MOLAR_FLOW, BED_VOLUME, BED_DIAMETER}
)
"""The list entries whose value must be above 0: a reference feed, a volume and a
diameter of 0 or below break exact scaling (a rendering this module adds)."""

ROLE_WORDS: tuple[str, ...] = ("fixed", "tunable", "structural", "derived", "estimate")
"""The five roles of schemas section 2 (decided)."""

DERIVED_PREFIX = "derived:"
"""``derived:<rule>`` is role ``derived`` with its rule, as the example's
``derived:top+30``."""

STARTUP_PREFIX = "startup only:"
"""The example's role of a start-up specification (``startup only: ...``), accepted on an
inactive column specification only (point 2a, parked for Haochen: whether a role may only
be one of the five words is his to say)."""

PROVENANCE_WORDS: tuple[str, ...] = ("drawing", "user", "missing")
PROVENANCE_PREFIXES: tuple[str, ...] = (
    "drawing:",
    "workbook:",
    "kb:",
    "lit:",
    "default:",
    "derived:",
)
"""The schemas' provenance vocabulary, as forms of a ``provenance`` slot."""

SUM_TOLERANCE = 1e-9
"""How far a composition's fractions and a tee's splits may sum from 1 (point 2)."""

MODES: tuple[str, ...] = ("adiabatic",)
"""The reactor modes M1 accepts (A2's second assertion; point 1). A reactor specified by
its outlet temperature is not built."""

ACTIVE_SPECS: Mapping[str, int] = {"total": 2, "partial": 3}
"""Active column specifications by condenser type: 2, plus 1 per additional overhead
product (A3)."""

COLUMN_SPEC_TYPES: tuple[str, ...] = (
    "clmcompfracspec",
    "clmcomprecoveryspec",
    "clmtempspec",
    "template",
)
"""The column specification types M1 writes (schemas section 2's example)."""

NEW_SPEC_KEYS: Mapping[str, str] = {
    "product_pressure": "pressure",
    "efficiency": "percent",
    "VesselPressureDrop": "pressure",
}
"""The ``specs`` keys the schemas' example does not show, for the units it leaves out
(point 2): a pump's or compressor's outlet pressure and efficiency, a vessel's pressure
drop."""

SPEC_KEYS: Mapping[str, str] = {
    "PressureDrop": "pressure",
    "product_temperature": "temperature",
    **NEW_SPEC_KEYS,
}
"""The closed table of a unit's ``specs`` keys, each with the kind of its unit (point 2):
the example's two and :data:`NEW_SPEC_KEYS`. D1 maps each key to its COM member (part 2)."""

BED_SPEC_KEYS: Mapping[str, str] = {
    "PressureDrop": "pressure",
    "segments": "count",
    "diameter": "length",
    "void_fraction": "fraction",
    "volume": "volume",
}
"""The ``specs`` of a bed: all five are required (schemas section 2; decision 15 (1))."""

HYSYS_NAME_OPTIONAL: tuple[str, ...] = ("reactor", "recycle")
"""The unit kinds on which ``hysys_name`` may be left out: a unit that D0 replaces by
several objects (cs4's R-101, whose beds hold the names) and a recycle (point 2). Every
other kind must name it."""

ENERGY_STREAM_OPTIONAL: tuple[str, ...] = ("utility", "provenance", "confidence")
"""The slots an energy stream may leave out; it must hold the others (``hysys_name``).
``provenance`` and ``confidence`` are point 2's; ``utility`` is this module's: a utility
left out waits (:func:`waiting`) and keeps the manifest from HYSYS (:func:`check_ready`)."""

DOF_RULES: Mapping[str, tuple[str, frozenset[str], frozenset[str]]] = {
    "heaterop": (
        "unit",
        frozenset({"PressureDrop", "product_temperature"}),
        frozenset(),
    ),
    "coolerop": (
        "unit",
        frozenset({"PressureDrop", "product_temperature"}),
        frozenset(),
    ),
    "pumpop": ("unit", frozenset({"product_pressure", "efficiency"}), frozenset()),
    "compressor": ("unit", frozenset({"product_pressure", "efficiency"}), frozenset()),
    "flashtank": ("unit", frozenset(), frozenset({"VesselPressureDrop"})),
    "tankop": ("unit", frozenset(), frozenset({"VesselPressureDrop"})),
    "mixerop": ("unit", frozenset(), frozenset()),
    "teeop": ("tee", frozenset(), frozenset()),
    "distillation": ("column", frozenset(), frozenset()),
    "recycle": ("recycle", frozenset(), frozenset()),
}
"""Row C2's degree-of-freedom table, by built TypeName: the entry's kind, the spec keys it
must hold, and the further keys it may hold (point 2). A TypeName outside the table is not
checked."""

MARK_FIELDS: tuple[str, ...] = (
    "variable_id",
    "mark",
    "path",
    "value",
    "unit",
    "extensive",
    "list_entry",
)
"""The fields of a mark record, in order (point 7): the hand-over to session E."""

ORACLE_RECORD_PATH = Path("tools/hysys_probes/results/probe16_cs4_oracle.json")
"""The oracle's record (probe 16, run 1e), which gave cs4's two bed volumes (point 4),
relative to the fork's root: the one named setting for the oracle's path, which D1 reads
when it is called (``specification_exec``). This module never opens it; the cs4 file's
provenance names it, and a test checks the file against it."""

UNIT_KINDS: tuple[str, ...] = ("reactor", "column", "tee", "recycle", "unit")


# -- slot types ---------------------------------------------------------------------------


def _not_blank(value: str) -> str:
    if not value.strip():
        raise ValueError("must not be blank")
    return value


def _number(value: Any) -> Any:
    if isinstance(value, bool) or not isinstance(value, int | float):
        raise ValueError(f"must be a number, not {value!r}")
    try:
        finite = math.isfinite(value)
    except OverflowError:  # an int too large for a float
        finite = False
    if not finite:
        raise ValueError("must be a finite number that fits a float")
    return value


def _unit_name(value: str) -> str:
    if value not in UNITS:
        raise ValueError(f"{value!r} is not in the table of units ({', '.join(UNITS)})")
    return value


def role_word(role: str) -> str:
    """The word of a role: one of :data:`ROLE_WORDS`, or ``startup`` for the form
    ``startup only: ...``."""
    if role in ROLE_WORDS:
        return role
    if role.startswith(DERIVED_PREFIX) and role[len(DERIVED_PREFIX) :].strip():
        return "derived"
    if role.startswith(STARTUP_PREFIX) and role[len(STARTUP_PREFIX) :].strip():
        return "startup"
    raise ValueError(
        f"{role!r} is not a role: one of {', '.join(ROLE_WORDS)}, "
        f"'{DERIVED_PREFIX}<rule>' or, on an inactive column specification, "
        f"'{STARTUP_PREFIX} <text>'"
    )


def _role(value: str) -> str:
    role_word(value)
    return value


def _provenance(value: str) -> str:
    if value in PROVENANCE_WORDS:
        return value
    for prefix in PROVENANCE_PREFIXES:
        if value.startswith(prefix) and value[len(prefix) :].strip():
            return value
    forms = ", ".join([*PROVENANCE_WORDS, *(f"{p}<...>" for p in PROVENANCE_PREFIXES)])
    raise ValueError(f"must be a provenance of MANIFEST_SCHEMAS.md ({forms})")


def _plain_copy(value: Any, where: str = "") -> Any:
    """A copy of ``value`` as plain JSON: objects with text keys, lists (a tuple becomes
    one), text that UTF-8 can hold, finite numbers, booleans and null. Anything else
    raises ``ValueError`` naming its place."""
    here = where or "the value"
    if isinstance(value, Mapping):
        out = {}
        for key, item in value.items():
            if not isinstance(key, str):
                raise ValueError(f"{here}: a key {key!r} that is not text")
            out[key] = _plain_copy(item, f"{where}.{key}" if where else key)
        return out
    if isinstance(value, list | tuple):
        return [_plain_copy(item, f"{here}[{i}]") for i, item in enumerate(value)]
    if isinstance(value, str):
        try:
            value.encode("utf-8")
        except UnicodeEncodeError:
            raise ValueError(f"{here}: text that UTF-8 cannot hold") from None
        return value
    if value is None or isinstance(value, bool):
        return value
    if isinstance(value, int | float):
        try:
            _number(value)
        except ValueError as error:
            raise ValueError(f"{here}: {error}") from None
        return value
    raise ValueError(f"{here}: {type(value).__name__} is not plain JSON")


def _json_object(value: Any) -> dict[str, Any]:
    if not isinstance(value, Mapping):
        raise ValueError(f"must be a JSON object, not {type(value).__name__}")
    return _plain_copy(value)


def _sha256_text(value: str) -> str:
    if len(value) != 64 or any(c not in "0123456789abcdef" for c in value):
        raise ValueError("must be a sha256 in 64 lower-case hexadecimal digits")
    return value


Text = Annotated[str, AfterValidator(_not_blank)]
Number = Annotated[Any, AfterValidator(_number)]
UnitName = Annotated[str, AfterValidator(_unit_name)]
Role = Annotated[str, AfterValidator(_role)]
Provenance = Annotated[str, AfterValidator(_provenance)]
Plain = Annotated[Any, AfterValidator(_json_object)]
Sha256 = Annotated[str, AfterValidator(_sha256_text)]


class _Strict(BaseModel):
    """Strict slots: no unknown key, no coercion, finite numbers, no reassignment, and no
    null: a slot is left out, never written as null (``c_basis_check_brief.md``, point 3:
    "left out, not written with null values")."""

    model_config = ConfigDict(
        extra="forbid", strict=True, frozen=True, allow_inf_nan=False
    )

    @model_validator(mode="before")
    @classmethod
    def _no_null(cls, data: Any) -> Any:
        if isinstance(data, Mapping):
            nulls = sorted(str(k) for k, v in data.items() if v is None)
            if nulls:
                raise ValueError(
                    f"{', '.join(nulls)}: a slot is left out, never written as null"
                )
        return data


def _name_problems(kind: str, hysys_name: str | None) -> list[str]:
    if hysys_name is None and kind not in HYSYS_NAME_OPTIONAL:
        return [f"hysys_name: a unit of kind {kind} names its HYSYS object"]
    return []


def _raise(problems: list[str]) -> None:
    if problems:
        raise SpecManifestError(problems)


# -- the models --------------------------------------------------------------------------


class Value(_Strict):
    """One value as the example writes it: ``{value, unit, role, ...}``.

    ``value`` left out is a value that waits (point 4): no null, no new slot. A
    ``tunable`` or ``structural`` value names its ``variable_id``; no other role does.
    """

    value: Number | None = None
    unit: UnitName | None = None
    role: Role
    variable_id: Text | None = None
    note: Text | None = None
    provenance: Provenance | None = None
    source: Text | None = None
    status: Text | None = None

    @model_validator(mode="after")
    def _marks(self) -> Value:
        _check_mark(role_word(self.role), self.variable_id, "a value")
        return self


class StageCount(Value):
    """A column's stage count: a value that may also state its ``lower_bound_rule``."""

    lower_bound_rule: Text | None = None


def _check_mark(word: str, variable_id: str | None, what: str) -> None:
    if word == "startup":
        raise ValueError(
            f"'{STARTUP_PREFIX} ...' is the role of an inactive column specification, "
            f"not of {what}"
        )
    if word in ("tunable", "structural") and variable_id is None:
        raise ValueError(f"a {word} value names its variable_id")
    if word not in ("tunable", "structural") and variable_id is not None:
        raise ValueError(f"a value of role {word} names no variable_id")


def _kind_problems(where: str, value: Value, kind: str) -> list[str]:
    """The problems of a value whose key wants the given kind of quantity."""
    if kind == "count":
        problems = []
        if value.unit is not None:
            problems.append(f"{where}: a count has no unit, not {value.unit!r}")
        if value.value is not None and (
            not isinstance(value.value, int) or value.value < 1
        ):
            problems.append(f"{where}: a count is an integer of 1 or more")
        return problems
    if kind == "fraction":
        problems = []
        if value.unit not in (None, "mol fraction"):
            problems.append(f"{where}: a fraction has no unit, not {value.unit!r}")
        if value.value is not None and not 0 < value.value <= 1:
            problems.append(f"{where}: must lie in (0, 1]")
        return problems
    if value.unit is None or UNITS[value.unit] != kind:
        return [f"{where}: wants a unit of {kind}, not {value.unit!r}"]
    if kind == "percent" and value.value is not None and not 0 < value.value <= 100:
        return [f"{where}: a percentage lies in (0, 100]"]
    return []


def _specs_problems(
    specs: Mapping[str, Value], table: Mapping[str, str], what: str
) -> list[str]:
    problems = []
    for key, value in specs.items():
        if key not in table:
            problems.append(
                f"specs.{key}: is not a spec key of {what} ({', '.join(table)})"
            )
            continue
        problems.extend(_kind_problems(f"specs.{key}", value, table[key]))
    return problems


class EnergyStream(_Strict):
    """An energy stream with its utility tag. It must hold every slot that
    :data:`ENERGY_STREAM_OPTIONAL` does not name."""

    hysys_name: Text | None = None
    utility: Text | None = None
    provenance: Provenance | None = None
    confidence: Annotated[float, Field(ge=0, le=1)] | None = None

    @model_validator(mode="after")
    def _required(self) -> EnergyStream:
        missing = [
            name
            for name in type(self).model_fields
            if name not in ENERGY_STREAM_OPTIONAL and getattr(self, name) is None
        ]
        _raise([f"{name}: an energy stream holds it" for name in missing])
        return self


class PlainUnit(_Strict):
    """A unit with ``specs`` (a closed table of keys) and an optional energy stream."""

    hysys_name: Text | None = None
    type: Text | None = None
    specs: dict[Text, Value] = Field(default_factory=dict)
    energy_stream: EnergyStream | None = None
    note: Text | None = None

    @model_validator(mode="after")
    def _keys(self) -> PlainUnit:
        problems = _name_problems("unit", self.hysys_name)
        problems += _specs_problems(self.specs, SPEC_KEYS, "a unit")
        _raise(problems)
        return self


class Bed(_Strict):
    """One kinetic bed: its HYSYS name and its five ``specs``."""

    hysys_name: Text
    specs: dict[Text, Value]

    @model_validator(mode="after")
    def _keys(self) -> Bed:
        problems = _specs_problems(self.specs, BED_SPEC_KEYS, "a bed")
        missing = [k for k in BED_SPEC_KEYS if k not in self.specs]
        if missing:
            problems.append(f"specs: a bed holds {', '.join(missing)}")
        _raise(problems)
        return self


class QuenchMixer(_Strict):
    hysys_name: Text
    type: Text | None = None
    note: Text | None = None


class Reactor(_Strict):
    """A reactor that D0 replaces by kinetic beds (cs4's R-101, decision 15 (1))."""

    hysys_name: Text | None = None
    type: Text | None = None
    reaction_set: Text
    mode: Text
    beds: list[Bed] = Field(min_length=1)
    quench_mixer: QuenchMixer | None = None
    note: Text | None = None

    @model_validator(mode="after")
    def _mode(self) -> Reactor:
        problems = _name_problems("reactor", self.hysys_name)
        if self.mode not in MODES:
            problems.append(
                f"mode: {self.mode!r} is not built at M1 (only {', '.join(MODES)})"
            )
        names = [b.hysys_name for b in self.beds]
        if len(set(names)) != len(names):
            problems.append("beds: two beds share a hysys_name")
        _raise(problems)
        return self


class Goal(_Strict):
    value: Number
    unit: UnitName | None = None


def _goal(value: Any) -> Any:
    if isinstance(value, Mapping):
        return Goal.model_validate(value)
    return _number(value)


class ColumnSpec(_Strict):
    """One column specification, active or a start-up specification of A3."""

    name: Text
    type: Text
    component: Text | None = None
    draw: Text | None = None
    stage: Text | None = None
    goal: Annotated[Any, AfterValidator(_goal)]
    active: bool
    role: Role
    variable_id: Text | None = None
    source: Text | None = None
    note: Text | None = None
    status: Text | None = None

    @property
    def goal_value(self) -> float:
        return self.goal.value if isinstance(self.goal, Goal) else self.goal

    @property
    def goal_unit(self) -> str | None:
        return self.goal.unit if isinstance(self.goal, Goal) else None

    @model_validator(mode="after")
    def _consistent(self) -> ColumnSpec:
        problems = []
        if self.type not in COLUMN_SPEC_TYPES:
            problems.append(
                f"type: {self.type!r} is not one of {', '.join(COLUMN_SPEC_TYPES)}"
            )
        word = role_word(self.role)
        if word == "startup" and self.active:
            problems.append(f"role: '{STARTUP_PREFIX} ...' is refused on an active one")
        try:
            if word != "startup":
                _check_mark(word, self.variable_id, "a column specification")
            elif self.variable_id is not None:
                raise ValueError("a start-up specification names no variable_id")
        except ValueError as error:
            problems.append(f"role: {error}")
        if self.type in ("clmcompfracspec", "clmcomprecoveryspec"):
            for slot in ("component", "draw"):
                if getattr(self, slot) is None:
                    problems.append(f"{slot}: a {self.type} names its {slot}")
            unit = self.goal_unit
            if unit not in (None, "mol fraction") or not 0 < self.goal_value <= 1:
                problems.append("goal: a fraction in (0, 1], with no unit")
        if self.type == "clmtempspec":
            if self.stage is None:
                problems.append("stage: a clmtempspec names its stage")
            if self.goal_unit is None or UNITS[self.goal_unit] != "temperature":
                problems.append("goal: a clmtempspec's goal is a temperature")
        _raise(problems)
        return self


class Pressures(_Strict):
    top: Value
    bottom: Value


class ColumnEnergy(_Strict):
    condenser: EnergyStream
    reboiler: EnergyStream


class Column(_Strict):
    """A distillation column: its condenser type, pressures, stages and specifications."""

    hysys_name: Text | None = None
    type: Text | None = None
    condenser_type: Text
    dof_rule: Text | None = None
    pressures: Pressures
    stages: StageCount
    feed_stage: Value
    specs: list[ColumnSpec] = Field(min_length=1)
    energy_streams: ColumnEnergy
    note: Text | None = None

    @model_validator(mode="after")
    def _consistent(self) -> Column:
        problems = _name_problems("column", self.hysys_name)
        if self.condenser_type not in ACTIVE_SPECS:
            problems.append(
                f"condenser_type: {self.condenser_type!r} is not one of "
                f"{', '.join(ACTIVE_SPECS)}"
            )
        for where, value in (
            ("pressures.top", self.pressures.top),
            ("pressures.bottom", self.pressures.bottom),
        ):
            problems.extend(_kind_problems(where, value, "pressure"))
        problems.extend(_kind_problems("stages", self.stages, "count"))
        problems.extend(_kind_problems("feed_stage", self.feed_stage, "count"))
        stages, feed = self.stages.value, self.feed_stage.value
        if isinstance(stages, int) and isinstance(feed, int) and feed > stages:
            problems.append(f"feed_stage: {feed} lies beyond the {stages} stages")
        names = [s.name for s in self.specs]
        if len(set(names)) != len(names):
            problems.append("specs: two specifications share a name")
        active = sum(s.active for s in self.specs)
        wanted = ACTIVE_SPECS.get(self.condenser_type)
        if wanted is not None and active != wanted:
            problems.append(
                f"specs: a {self.condenser_type} condenser takes {wanted} active "
                f"specifications, not {active}"
            )
        if sum(_is_pin(s) for s in self.specs) > 1:
            problems.append("specs: more than one active, fixed clmcompfracspec")
        _raise(problems)
        return self


class Split(_Strict):
    """One split of a tee. A split with no ``role`` is the complement of the others."""

    to: Text
    fraction: Number
    role: Role | None = None
    variable_id: Text | None = None
    provenance: Provenance | None = None
    source: Text | None = None
    note: Text | None = None

    @model_validator(mode="after")
    def _consistent(self) -> Split:
        if not 0 <= self.fraction <= 1:
            raise ValueError("fraction must lie in [0, 1]")
        if self.role is None:
            if self.variable_id is not None:
                raise ValueError("a split with no role names no variable_id")
        else:
            _check_mark(role_word(self.role), self.variable_id, "a split")
        return self


class Tee(_Strict):
    hysys_name: Text | None = None
    type: Text | None = None
    splits: list[Split] = Field(min_length=2)
    note: Text | None = None

    @model_validator(mode="after")
    def _consistent(self) -> Tee:
        problems = _name_problems("tee", self.hysys_name)
        targets = [s.to for s in self.splits]
        if len(set(targets)) != len(targets):
            problems.append("splits: two splits go to one stream")
        if sum(s.role is None for s in self.splits) > 1:
            problems.append("splits: at most one split has no role (the complement)")
        total = math.fsum(s.fraction for s in self.splits)
        if abs(total - 1) > SUM_TOLERANCE:
            problems.append(f"splits: the fractions sum to {total!r}, not 1")
        _raise(problems)
        return self


class Recycle(_Strict):
    hysys_name: Text | None = None
    type: Text | None = None
    tear_stream: Text
    max_iterations: Annotated[int, Field(ge=1)]
    sensitivities: Text | None = None
    note: Text | None = None

    @model_validator(mode="after")
    def _name(self) -> Recycle:
        _raise(_name_problems("recycle", self.hysys_name))
        return self


_KIND_OF_MODEL: Mapping[type, str] = {}  # filled below, once the models exist

_KIND_KEYS: tuple[tuple[str, frozenset[str]], ...] = (
    ("reactor", frozenset({"beds", "reaction_set", "mode", "quench_mixer"})),
    (
        "column",
        frozenset(
            {
                "stages",
                "condenser_type",
                "pressures",
                "feed_stage",
                "energy_streams",
                "dof_rule",
            }
        ),
    ),
    ("tee", frozenset({"splits"})),
    ("recycle", frozenset({"tear_stream", "max_iterations", "sensitivities"})),
)
"""How a unit entry's kind is told from the slots it holds: the first kind any of whose
keys it holds (a recycle also by ``"type": "recycle"``); else a plain unit."""


def _unit_kind(value: Any) -> str:
    """The kind of a unit entry, decided by the slots it holds (point 2), or by its class
    when it is a model already."""
    if isinstance(value, BaseModel):
        return _KIND_OF_MODEL.get(type(value), "unit")
    if isinstance(value, Mapping):
        for kind, keys in _KIND_KEYS:
            if keys & set(value):
                return kind
        if value.get("type") == "recycle":
            return "recycle"
    return "unit"


Unit = Annotated[
    Annotated[Reactor, Tag("reactor")]
    | Annotated[Column, Tag("column")]
    | Annotated[Tee, Tag("tee")]
    | Annotated[Recycle, Tag("recycle")]
    | Annotated[PlainUnit, Tag("unit")],
    Discriminator(_unit_kind),
]


class Stream(_Strict):
    """A stream: its HYSYS name and, on a feed, its conditions and composition."""

    hysys_name: Text
    T: Value | None = None
    P: Value | None = None
    molar_flow: Value | None = None
    composition: dict[Text, Number] | None = None

    @model_validator(mode="after")
    def _consistent(self) -> Stream:
        problems = []
        for key, kind in (("T", "temperature"), ("P", "pressure")):
            value = getattr(self, key)
            if value is not None:
                problems.extend(_kind_problems(key, value, kind))
        if self.molar_flow is not None:
            problems.extend(_kind_problems("molar_flow", self.molar_flow, "molar_flow"))
        if self.composition is not None:
            fractions = list(self.composition.values())
            if not fractions:
                problems.append("composition: names no component")
            elif any(not 0 <= f <= 1 for f in fractions):
                problems.append("composition: each mole fraction lies in [0, 1]")
            elif abs(math.fsum(fractions) - 1) > SUM_TOLERANCE:
                problems.append(
                    f"composition: the fractions sum to {math.fsum(fractions)!r}, not 1"
                )
        _raise(problems)
        return self


class ReactionSet(_Strict):
    reactions: list[Text] = Field(min_length=1)
    fluid_package: Text


def _status(value: str) -> str:
    if value in ("PROVIDED", "MISSING") or (
        value.startswith("DEFAULT:") and value[len("DEFAULT:") :].strip()
    ):
        return value
    raise ValueError("must be PROVIDED, MISSING or DEFAULT:<value>")


class LedgerEntry(_Strict):
    unit_id: Text
    needs: list[Text]
    status: Annotated[str, AfterValidator(_status)]
    note: Text | None = None


class Specification(_Strict):
    """The manifest without its ``completion`` block: the part this module types."""

    name_map_source: Text
    streams: dict[Text, Stream]
    units: dict[Text, Unit]
    reaction_sets: dict[Text, ReactionSet]
    dof_ledger: list[LedgerEntry]
    solve_order: list[Text]
    solve_order_source: Text | None = None

    @model_validator(mode="after")
    def _across(self) -> Specification:
        problems = []
        for unit_id, unit in self.units.items():
            if (
                isinstance(unit, Reactor)
                and unit.reaction_set not in self.reaction_sets
            ):
                problems.append(
                    f"units.{unit_id}.reaction_set: {unit.reaction_set!r} is not a key "
                    "of reaction_sets"
                )
        # a ledger entry may name a unit the abbreviated example leaves out (its V-101):
        # ir_problems checks the ids against the IR's units
        seen: set[str] = set()
        for i, entry in enumerate(self.dof_ledger):
            if entry.unit_id in seen:
                problems.append(f"dof_ledger[{i}]: {entry.unit_id!r} appears twice")
            seen.add(entry.unit_id)
        recycles = [u for u, unit in self.units.items() if isinstance(unit, Recycle)]
        closed = _closes(self.solve_order)
        for unit_id in closed:
            if unit_id not in recycles:
                problems.append(f"solve_order: close:{unit_id} names no recycle")
        for unit_id in recycles:
            if closed.count(unit_id) != 1:
                problems.append(
                    f"solve_order: the recycle {unit_id} is closed "
                    f"{closed.count(unit_id)} times, not once"
                )
        ids: dict[str, list[str]] = {}
        for slot in _slots(self, feeds=None):
            if slot.variable_id is not None:
                ids.setdefault(slot.variable_id, []).append(_dotted(slot.path))
        for variable_id, paths in ids.items():
            if len(paths) > 1:
                problems.append(
                    f"the variable_id {variable_id} is marked twice: {', '.join(paths)}"
                )
        _raise(problems)
        return self


class SpecManifest(Specification):
    """A whole manifest: the specification, its ``completion`` block and the fields code
    fills. The block is opaque: a plain-JSON copy of the object given, never read here."""

    completion: Plain
    manifest_sha256: Sha256
    component_order: list[Text] | None = None


_KIND_OF_MODEL = {
    Reactor: "reactor",
    Column: "column",
    Tee: "tee",
    Recycle: "recycle",
    PlainUnit: "unit",
}


# -- reading ---------------------------------------------------------------------------

_SUBPLACE = re.compile(r"^[A-Za-z_][\w\[\]]*(?:\.[\w\[\]-]+)*: ")


def _dotted(path: Sequence[Any]) -> str:
    out = ""
    for part in path:
        if isinstance(part, int):
            out += f"[{part}]"
        else:
            out += f".{part}" if out else str(part)
    return out


def _problems(exc: ValidationError) -> list[str]:
    """One problem per item, each with its place: the tags of the unit kinds dropped, and
    a model validator's own place (``stages: ...``) joined on with a dot."""
    problems = []
    for error in exc.errors(include_url=False):
        loc = list(error["loc"])
        place: list[Any] = []
        for i, part in enumerate(loc):
            if i == 2 and loc[0] == "units" and part in UNIT_KINDS:
                continue
            if part == "[key]":
                part = "(a key)"
            place.append(part)
        cause = error.get("ctx", {}).get("error")
        if isinstance(cause, SpecManifestError):
            messages = list(cause.problems)
        else:
            messages = [error["msg"].removeprefix("Value error, ")]
        where = _dotted(place)
        for message in messages:
            if where and _SUBPLACE.match(message):
                problems.append(f"{where}.{message}")
            elif where:
                problems.append(f"{where}: {message}")
            else:
                problems.append(message)
    return problems


def _top_level(data: Any, what: str) -> list[str]:
    if not isinstance(data, Mapping):
        raise SpecManifestError(
            f"{what} must be a JSON object, not {type(data).__name__}"
        )
    try:
        _plain_copy(data)
    except ValueError as error:
        raise SpecManifestError(f"{what} is not plain JSON: {error}") from error
    unknown = sorted(set(data) - set(SECTION_2_KEYS))
    return (
        [
            f"the keys {', '.join(repr(k) for k in unknown)} are not keys of "
            "MANIFEST_SCHEMAS.md section 2"
        ]
        if unknown
        else []
    )


def parse_specification(data: Mapping[str, Any]) -> Specification:
    """Validate the manifest without its ``completion`` block (a hand-written part, such
    as cs4's file) and return its typed model.

    It holds neither ``completion`` (session B's block, added by :func:`assemble`) nor a
    field code fills (``manifest_sha256``, ``component_order``). Raises
    :class:`SpecManifestError` with one problem per item.
    """
    problems = _top_level(data, "a specification")
    for key in ("completion", *FILLED_BY_CODE):
        if key in data:
            problems.append(
                f"{key}: a hand-written specification does not hold it "
                "(assemble() adds the completion block and the hash; D0 writes "
                "component_order)"
            )
    left_out = ("completion", *FILLED_BY_CODE)
    known = {k: v for k, v in data.items() if k in SECTION_2_KEYS and k not in left_out}
    try:
        model = Specification.model_validate(known)
    except ValidationError as exc:
        raise SpecManifestError(problems + _problems(exc)) from exc
    _raise(problems)
    return model


def parse_manifest(data: Mapping[str, Any]) -> SpecManifest:
    """Validate a whole manifest and return its typed model (the one reader's core).

    A manifest without ``completion`` is refused with a message that names the block: a
    file without it is a hand-written specification, which :func:`assemble` completes.
    A whole manifest holds its ``manifest_sha256`` (``assemble()`` fills it, and it is
    the only path to a whole manifest), which must equal :func:`manifest_sha256` of the
    data.
    """
    problems = _top_level(data, "a manifest")
    if "completion" not in data:
        raise SpecManifestError(
            problems
            + [
                "completion: the manifest has no completion block; a file without it "
                "is a hand-written specification (read_specification), and assemble() "
                "makes the whole manifest from it and session B's block"
            ]
        )
    known = {k: v for k, v in data.items() if k in SECTION_2_KEYS}
    try:
        model = SpecManifest.model_validate(known)
    except ValidationError as exc:
        raise SpecManifestError(problems + _problems(exc)) from exc
    if data["manifest_sha256"] != manifest_sha256(data):
        problems.append(
            "manifest_sha256: the stored hash is not the hash of the manifest "
            f"({manifest_sha256(data)})"
        )
    _raise(problems)
    return model


def _no_constant(name: str) -> None:
    raise ValueError(f"{name} is not a JSON number")


def _finite_float(text: str) -> float:
    value = float(text)
    if not math.isfinite(value):
        raise ValueError(f"{text[:24]} is too large for a float")
    return value


def _fitting_int(text: str) -> int:
    value = int(text)
    try:
        float(value)
    except OverflowError:
        raise ValueError(f"{text[:24]}... is too large for a float") from None
    return value


def _pairs(pairs: list[tuple[str, Any]]) -> dict[str, Any]:
    out: dict[str, Any] = {}
    for key, value in pairs:
        if key in out:
            raise ValueError(f"the key {key!r} appears twice in one object")
        out[key] = value
    return out


def load_json(path: str | Path) -> Any:
    """Read a JSON file strictly: no NaN or Infinity, no number too large for a float, and
    no key twice in an object; a UTF-8 byte-order mark is allowed (RFC 8259). A file that
    is not such JSON raises ``ValueError``."""
    text = Path(path).read_text(encoding="utf-8-sig")
    try:
        return json.loads(
            text,
            object_pairs_hook=_pairs,
            parse_constant=_no_constant,
            parse_float=_finite_float,
            parse_int=_fitting_int,
        )
    except RecursionError:
        raise ValueError("the JSON nests too deeply to be read") from None


def _read(path: str | Path) -> Any:
    try:
        return load_json(path)
    except (OSError, ValueError) as error:
        raise SpecManifestError(f"{path}: {error}") from error


def read_specification(path: str | Path) -> Specification:
    """Read a hand-written specification file (the manifest without its block)."""
    return parse_specification(_read(path))


def read_manifest(path: str | Path) -> SpecManifest:
    """Read ``spec_manifest.json``: the one reader of that file."""
    return parse_manifest(_read(path))


# -- the hash and assemble() --------------------------------------------------------------


def canonical_json(obj: Any) -> bytes:
    """Sorted keys, no whitespace, no NaN: the settings hash's canonical form, mirrored
    (``sketch2sim.optim.settings.loader.canonical_json``; a test checks they agree)."""
    return json.dumps(
        obj, sort_keys=True, separators=(",", ":"), ensure_ascii=False, allow_nan=False
    ).encode("utf-8")


def _strip(value: Any) -> Any:
    if isinstance(value, Mapping):
        return {
            k: _strip(v) for k, v in value.items() if k not in HASH_LEFT_OUT_EVERYWHERE
        }
    if isinstance(value, list | tuple):
        return [_strip(item) for item in value]
    return value


def manifest_sha256(manifest: Mapping[str, Any]) -> str:
    """The sha256 of the canonical JSON of a whole manifest, every key except those of
    :data:`HASH_LEFT_OUT` at the top and of :data:`HASH_LEFT_OUT_EVERYWHERE` at any
    depth (point 3)."""
    payload = {k: v for k, v in manifest.items() if k not in HASH_LEFT_OUT}
    try:
        return hashlib.sha256(canonical_json(_strip(payload))).hexdigest()
    except (TypeError, ValueError) as error:
        raise SpecManifestError(f"the manifest is not plain JSON: {error}") from error


def assemble(rest: Mapping[str, Any], completion: Mapping[str, Any]) -> dict[str, Any]:
    """The whole manifest: the hand-written specification ``rest``, the ``completion``
    block (a mapping from session B's reader, kept opaque) and the hash (point 6).

    Both inputs are copied as plain JSON (a tuple becomes a list); the result has
    ``manifest_sha256`` filled and passes :func:`parse_manifest`. Part 1 writes no file:
    run 3's caller writes it.
    """
    parse_specification(rest)
    try:
        block = _json_object(completion)
    except ValueError as error:
        raise SpecManifestError(f"completion: {error}") from error
    manifest = _plain_copy(rest)
    manifest["completion"] = block
    manifest["manifest_sha256"] = manifest_sha256(manifest)
    parse_manifest(manifest)
    return manifest


# -- the slots that hold numbers ----------------------------------------------------------


@dataclass(frozen=True)
class _Slot:
    path: tuple[Any, ...]
    value: Any
    unit: str | None
    role: str | None
    variable_id: str | None
    entry: str | None


def _is_pin(spec: ColumnSpec) -> bool:
    return (
        spec.type == "clmcompfracspec"
        and spec.active
        and role_word(spec.role) == "fixed"
    )


def _closes(solve_order: Sequence[str]) -> list[str]:
    return [item[len("close:") :] for item in solve_order if item.startswith("close:")]


def _listed(entry: str | None) -> str | None:
    return entry if entry in EXTENSIVE_LIST else None


def _value_slot(path: tuple[Any, ...], value: Value, entry: str | None) -> _Slot:
    return _Slot(
        path, value.value, value.unit, value.role, value.variable_id, _listed(entry)
    )


_BED_ENTRIES: Mapping[str, str] = {"volume": BED_VOLUME, "diameter": BED_DIAMETER}


def _slots(spec: Specification, *, feeds: frozenset[str] | None) -> Iterator[_Slot]:
    """Every slot of the manifest that holds a number, with its path from the root and
    the entry of :data:`EXTENSIVE_LIST` it stands on (None off the list)."""
    for stream_id, stream in spec.streams.items():
        for key in ("T", "P", "molar_flow"):
            value = getattr(stream, key)
            if value is None:
                continue
            entry = None
            if key == "molar_flow" and feeds is not None and stream_id in feeds:
                entry = FEED_MOLAR_FLOW
            yield _value_slot(("streams", stream_id, key), value, entry)
    for unit_id, unit in spec.units.items():
        base = ("units", unit_id)
        if isinstance(unit, PlainUnit):
            for key, value in unit.specs.items():
                yield _value_slot((*base, "specs", key), value, None)
        elif isinstance(unit, Reactor):
            for i, bed in enumerate(unit.beds):
                for key, value in bed.specs.items():
                    path = (*base, "beds", i, "specs", key)
                    yield _value_slot(path, value, _BED_ENTRIES.get(key))
        elif isinstance(unit, Column):
            yield _value_slot((*base, "pressures", "top"), unit.pressures.top, None)
            yield _value_slot(
                (*base, "pressures", "bottom"), unit.pressures.bottom, None
            )
            yield _value_slot((*base, "stages"), unit.stages, None)
            yield _value_slot((*base, "feed_stage"), unit.feed_stage, None)
            for i, s in enumerate(unit.specs):
                startup = not s.active and role_word(s.role) == "startup"
                yield _Slot(
                    (*base, "specs", i, "goal"),
                    s.goal_value,
                    s.goal_unit,
                    s.role,
                    s.variable_id,
                    _listed(STARTUP_GOAL if startup else None),
                )
        elif isinstance(unit, Tee):
            for i, split in enumerate(unit.splits):
                yield _Slot(
                    (*base, "splits", i, "fraction"),
                    split.fraction,
                    None,
                    split.role,
                    split.variable_id,
                    None,
                )


def _is_extensive(unit: str | None) -> bool:
    return unit is not None and UNITS[unit] in EXTENSIVE_KINDS


# -- plain arguments ----------------------------------------------------------------------


def _names(values: Any, what: str, *, optional: bool = False) -> frozenset[str] | None:
    """A list of names given as a plain argument: an iterable of text, never one string
    or bytes; None only where ``optional``."""
    if values is None and optional:
        return None
    if isinstance(values, str | bytes) or not isinstance(values, Iterable):
        raise SpecManifestError(f"{what} must be a list of names")
    out = list(values)
    if not all(isinstance(v, str) for v in out):
        raise SpecManifestError(f"{what} must be a list of names")
    return frozenset(out)


def _mapping(value: Any, what: str) -> Mapping[Any, Any]:
    if not isinstance(value, Mapping):
        raise SpecManifestError(f"{what} must be a mapping")
    return value


# -- the checks ---------------------------------------------------------------------------


def extensive_problems(spec: Specification, *, feeds: Iterable[str]) -> list[str]:
    """The list of extensive values (plan section 7.1) and A2's two assertions (point 1).

    ``feeds`` are the IR's feed ids: a ``molar_flow`` stands on the list only on one of
    them. A value with an extensive unit off :data:`EXTENSIVE_LIST` is a problem, with its
    path; so is a bed's diameter that is not ``fixed``, a bed's volume that is neither
    ``tunable`` nor ``fixed``, and a value of :data:`POSITIVE_ENTRIES` of 0 or below. A2:
    every bed holds a ``fixed`` ``PressureDrop``, and its reactor is ``adiabatic`` with no
    energy stream (no slot for one exists, so that holds by the model).
    """
    feed_ids = _names(feeds, "feeds")
    problems = []
    for slot in _slots(spec, feeds=feed_ids):
        where = _dotted(slot.path)
        if _is_extensive(slot.unit) and slot.entry is None:
            problems.append(
                f"{where}: {slot.unit} is an extensive value off the list "
                f"({', '.join(EXTENSIVE_LIST)})"
            )
        word = role_word(slot.role) if slot.role is not None else None
        if slot.entry == BED_DIAMETER and word != "fixed":
            problems.append(f"{where}: a bed's diameter is fixed")
        if slot.entry == BED_VOLUME and word not in ("tunable", "fixed"):
            problems.append(f"{where}: a bed's volume is tunable or fixed")
        if (
            slot.entry in POSITIVE_ENTRIES
            and slot.value is not None
            and not slot.value > 0
        ):
            problems.append(f"{where}: must be above 0")
    for unit_id, unit in spec.units.items():
        if not isinstance(unit, Reactor):
            continue
        if unit.mode not in MODES:
            problems.append(
                f"units.{unit_id}.mode: A2 holds only for {', '.join(MODES)}"
            )
        for i, bed in enumerate(unit.beds):
            drop = bed.specs.get("PressureDrop")
            if drop is None or role_word(drop.role) != "fixed":
                problems.append(
                    f"units.{unit_id}.beds[{i}].specs.PressureDrop: A2 wants a fixed "
                    "pressure drop"
                )
    return problems


def validate(spec: Specification, *, feeds: Iterable[str], **ir: Any) -> None:
    """Raise :class:`SpecManifestError` with every problem of :func:`extensive_problems`
    and, when the IR's values are given as keyword arguments, of :func:`ir_problems`."""
    feed_ids = _names(feeds, "feeds")
    problems = extensive_problems(spec, feeds=feed_ids)
    if ir:
        problems += ir_problems(spec, feeds=feed_ids, **ir)
    _raise(problems)


def _kind_of(unit: Any) -> str:
    return _KIND_OF_MODEL[type(unit)]


def ir_problems(
    spec: Specification,
    *,
    streams: Mapping[str, str],
    units: Mapping[str, str | None],
    feeds: Iterable[str],
    recycles: Iterable[str] = (),
    outlets: Mapping[str, Sequence[str]] | None = None,
    types: Mapping[str, str | None] | None = None,
    components: Iterable[str] | None = None,
    stream_names: Iterable[str] | None = None,
    utilities: Iterable[str] | None = None,
    reactions: Iterable[str] | None = None,
) -> list[str]:
    """The cross-checks over the IR's values, passed as plain arguments (point 2).

    * ``streams`` and ``units``: the IR ids that remain after completion, each with step
      9's HYSYS name (None for a unit D0 replaces). Every one has an entry, and no other
      key stands in the manifest except the ``recycles`` (the completeness check); a
      ``hysys_name`` present equals step 9's name; each ``dof_ledger`` entry names one of
      these units or a recycle.
    * ``feeds``: each feed holds T, P, molar_flow and composition (row C2's table).
    * ``outlets``: a tee's splits go to exactly its outlets.
    * ``types``: the built TypeNames; each unit has the kind and keys of :data:`DOF_RULES`.
    * ``components``, ``stream_names``, ``utilities``, ``reactions``: the design basis's
      required species, the main flowsheet's stream names, the workbook's utility names
      and the design basis's reaction names, checked only when given.
    """
    streams = _mapping(streams, "streams")
    units = _mapping(units, "units")
    feed_ids = _names(feeds, "feeds")
    recycle_ids = _names(recycles, "recycles")
    outlets = None if outlets is None else _mapping(outlets, "outlets")
    types = None if types is None else _mapping(types, "types")
    components_ = _names(components, "components", optional=True)
    stream_names_ = _names(stream_names, "stream_names", optional=True)
    utilities_ = _names(utilities, "utilities", optional=True)
    reactions_ = _names(reactions, "reactions", optional=True)
    problems = []
    for what, wanted, have in (
        ("streams", set(streams), set(spec.streams)),
        ("units", set(units) | recycle_ids, set(spec.units)),
    ):
        for key in sorted(wanted - have):
            problems.append(f"{what}.{key}: the IR id has no entry")
        for key in sorted(have - wanted):
            problems.append(f"{what}.{key}: is no IR id that remains after completion")
    for stream_id, stream in spec.streams.items():
        name = streams.get(stream_id)
        if name is not None and stream.hysys_name != name:
            problems.append(
                f"streams.{stream_id}.hysys_name: {stream.hysys_name!r} is not step "
                f"9's {name!r}"
            )
        if components_ is not None and stream.composition:
            for component in sorted(set(stream.composition) - components_):
                problems.append(
                    f"streams.{stream_id}.composition: {component!r} is not a "
                    "required component"
                )
    for feed in sorted(feed_ids):
        stream = spec.streams.get(feed)
        if stream is None:
            problems.append(f"streams.{feed}: the feed has no entry")
            continue
        for key in ("T", "P", "molar_flow", "composition"):
            if getattr(stream, key) is None:
                problems.append(f"streams.{feed}.{key}: a feed holds it")
    for unit_id, unit in spec.units.items():
        name = units.get(unit_id)
        own = getattr(unit, "hysys_name", None)
        if name is not None and own is not None and own != name:
            problems.append(
                f"units.{unit_id}.hysys_name: {own!r} is not step 9's {name!r}"
            )
        if isinstance(unit, Recycle):
            if unit_id not in recycle_ids:
                problems.append(f"units.{unit_id}: a recycle the caller does not name")
            if unit.tear_stream not in streams:
                problems.append(
                    f"units.{unit_id}.tear_stream: {unit.tear_stream!r} is not an IR "
                    "stream"
                )
        if isinstance(unit, Tee) and outlets is not None and unit_id in outlets:
            targets = _names(outlets[unit_id], f"outlets[{unit_id!r}]")
            if {s.to for s in unit.splits} != targets:
                problems.append(
                    f"units.{unit_id}.splits: go to {sorted(s.to for s in unit.splits)}, "
                    f"not to the tee's outlets {sorted(targets)}"
                )
        if isinstance(unit, Column):
            for i, s in enumerate(unit.specs):
                if components_ is not None and s.component is not None:
                    if s.component not in components_:
                        problems.append(
                            f"units.{unit_id}.specs[{i}].component: {s.component!r} is "
                            "not a required component"
                        )
                if stream_names_ is not None and s.draw is not None:
                    if s.draw not in stream_names_:
                        problems.append(
                            f"units.{unit_id}.specs[{i}].draw: {s.draw!r} is not a "
                            "stream of the flowsheet"
                        )
        if utilities_ is not None:
            for path, energy in _energy_streams(unit_id, unit):
                if energy.utility is not None and energy.utility not in utilities_:
                    problems.append(
                        f"{_dotted(path)}.utility: {energy.utility!r} is not a utility "
                        "of the workbook"
                    )
        if types is not None:
            type_name = types.get(unit_id)
            if type_name is not None and not isinstance(type_name, str):
                raise SpecManifestError(f"types[{unit_id!r}] must be a TypeName")
            if type_name in DOF_RULES:
                problems.extend(_dof_problems(unit_id, unit, type_name))
    for i, entry in enumerate(spec.dof_ledger):
        if entry.unit_id not in units and entry.unit_id not in recycle_ids:
            problems.append(f"dof_ledger[{i}]: {entry.unit_id!r} is no IR unit")
    if reactions_ is not None:
        for name, rset in spec.reaction_sets.items():
            for reaction in rset.reactions:
                if reaction not in reactions_:
                    problems.append(
                        f"reaction_sets.{name}.reactions: {reaction!r} is not a "
                        "reaction of the design basis"
                    )
    return problems


def _dof_problems(unit_id: str, unit: Any, type_name: str) -> list[str]:
    kind, required, further = DOF_RULES[type_name]
    if _kind_of(unit) != kind:
        return [f"units.{unit_id}: a {type_name} is an entry of kind {kind}"]
    if kind != "unit":
        return []
    keys = set(unit.specs)
    problems = [
        f"units.{unit_id}.specs: a {type_name} holds {key}"
        for key in sorted(required - keys)
    ]
    problems += [
        f"units.{unit_id}.specs.{key}: is no spec of a {type_name}"
        for key in sorted(keys - required - further)
    ]
    return problems


def _energy_streams(unit_id: str, unit: Any) -> Iterator[tuple[tuple, EnergyStream]]:
    if isinstance(unit, PlainUnit) and unit.energy_stream is not None:
        yield ("units", unit_id, "energy_stream"), unit.energy_stream
    if isinstance(unit, Column):
        yield (
            ("units", unit_id, "energy_streams", "condenser"),
            unit.energy_streams.condenser,
        )
        yield (
            ("units", unit_id, "energy_streams", "reboiler"),
            unit.energy_streams.reboiler,
        )


def completion_problems(
    spec: Specification,
    *,
    beds: Mapping[str, Sequence[str]],
    tears: Mapping[str, str],
    energy_units: Iterable[str],
) -> list[str]:
    """The ``completion`` block against the rest, over plain values from session B's
    reader (point 6); this module never reads the block's entries.

    * ``beds``: each substituted reactor's object names (cs4's R-101: its two beds and its
      quench mixer); they equal the reactor's beds and quench mixer here, and every
      reactor here is one the block substitutes.
    * ``tears``: each recycle unit with its tear stream id; they equal the recycles here.
    * ``energy_units``: the units whose energy stream D0 creates; exactly those units
      hold an ``energy_stream`` here.
    """
    beds = _mapping(beds, "beds")
    tears = _mapping(tears, "tears")
    wanted = _names(energy_units, "energy_units")
    problems = []
    for unit_id, names in beds.items():
        given = _names(names, f"beds[{unit_id!r}]")
        unit = spec.units.get(unit_id)
        if not isinstance(unit, Reactor):
            problems.append(
                f"units.{unit_id}: the block substitutes beds for no reactor"
            )
            continue
        here = {b.hysys_name for b in unit.beds}
        if unit.quench_mixer is not None:
            here.add(unit.quench_mixer.hysys_name)
        if here != given:
            problems.append(
                f"units.{unit_id}: the objects {sorted(here)} are not the block's "
                f"{sorted(given)}"
            )
    for unit_id, unit in spec.units.items():
        if isinstance(unit, Reactor) and unit_id not in beds:
            problems.append(f"units.{unit_id}: the block substitutes no beds for it")
    recycles = {
        u: unit.tear_stream
        for u, unit in spec.units.items()
        if isinstance(unit, Recycle)
    }
    if dict(tears) != recycles:
        problems.append(
            f"units: the recycles {recycles} are not the block's tears {dict(tears)}"
        )
    have = {
        u
        for u, unit in spec.units.items()
        if isinstance(unit, PlainUnit) and unit.energy_stream is not None
    }
    for unit_id in sorted(wanted - have):
        problems.append(f"units.{unit_id}.energy_stream: the block creates one")
    for unit_id in sorted(have - wanted):
        problems.append(f"units.{unit_id}.energy_stream: the block creates none")
    return problems


def check_completion(
    spec: Specification,
    *,
    beds: Mapping[str, Sequence[str]],
    tears: Mapping[str, str],
    energy_units: Iterable[str],
) -> None:
    """Raise :class:`SpecManifestError` with every problem of :func:`completion_problems`
    (the name point 6 gives the check)."""
    _raise(completion_problems(spec, beds=beds, tears=tears, energy_units=energy_units))


def waiting(spec: Specification) -> list[dict[str, Any]]:
    """Every slot that waits (point 4): a value with ``value`` left out, and an energy
    stream with no ``utility``. Each record is ``{path, what}``, ``path`` the list of keys
    and indices from the root."""
    out = [
        {"path": list(slot.path), "what": "value"}
        for slot in _slots(spec, feeds=None)
        if slot.value is None
    ]
    for unit_id, unit in spec.units.items():
        for path, energy in _energy_streams(unit_id, unit):
            if energy.utility is None:
                out.append({"path": list(path), "what": "utility"})
    return out


def check_ready(spec: Specification) -> None:
    """Refuse a manifest that is not ready for HYSYS (the readiness rule, point 4): any
    slot that waits, whatever the ledger says, and any ``MISSING`` ledger entry (row C2:
    "a manifest with `MISSING` entries never reaches HYSYS")."""
    problems = [
        f"{_dotted(item['path'])}: waits ({item['what']} left out)"
        for item in waiting(spec)
    ]
    problems += [
        f"dof_ledger[{i}]: {entry.unit_id} is MISSING"
        for i, entry in enumerate(spec.dof_ledger)
        if entry.status == "MISSING"
    ]
    _raise(problems)


# -- the hand-overs -----------------------------------------------------------------------


class PurityPin(NamedTuple):
    stream: str
    component: str
    value: float


def purity_pin(spec: Specification) -> PurityPin | None:
    """The purity pin (point 7): the draw, the component and the goal of a column's
    active ``clmcompfracspec`` of role ``fixed``, or None when no column holds one.

    The stream is the specification's draw, where the pin sits ("the pin sits on the
    distillate of T-101", schemas section 2); following the product through units that
    keep its composition is open (plan section 9.4, item 2). More than one pin in the
    manifest is refused: the gate takes one."""
    pins = [
        PurityPin(s.draw, s.component, s.goal_value)
        for unit in spec.units.values()
        if isinstance(unit, Column)
        for s in unit.specs
        if _is_pin(s)
    ]
    if len(pins) > 1:
        raise SpecManifestError("more than one column holds a purity pin")
    return pins[0] if pins else None


def marks(spec: Specification, *, feeds: Iterable[str]) -> list[dict[str, Any]]:
    """The ``tunable`` and ``structural`` values, as records of :data:`MARK_FIELDS`
    (point 7): ``path`` the list of keys and indices from the root, ``value`` None while
    it waits, ``extensive`` whether its unit is extensive, ``list_entry`` the entry of
    :data:`EXTENSIVE_LIST` it stands on (None for an intensive value or one off the
    list). A ``variable_id`` marked twice is refused by the model."""
    feed_ids = _names(feeds, "feeds")
    records = []
    for slot in _slots(spec, feeds=feed_ids):
        if slot.role is None:
            continue
        word = role_word(slot.role)
        if word not in ("tunable", "structural"):
            continue
        extensive = _is_extensive(slot.unit)
        values = (
            slot.variable_id,
            word,
            list(slot.path),
            slot.value,
            slot.unit,
            extensive,
            slot.entry if extensive else None,
        )
        records.append(dict(zip(MARK_FIELDS, values, strict=True)))
    return records


def void_fractions(spec: Specification) -> dict[str, dict[str, float]]:
    """Each reactor's beds with their void fractions, the shape
    ``basis_check.validate(void_fractions=...)`` takes (point 7)."""
    out: dict[str, dict[str, float]] = {}
    problems = []
    for unit_id, unit in spec.units.items():
        if not isinstance(unit, Reactor):
            continue
        out[unit_id] = {}
        for i, bed in enumerate(unit.beds):
            fraction = bed.specs["void_fraction"].value
            if fraction is None:
                problems.append(f"units.{unit_id}.beds[{i}]: its void fraction waits")
            else:
                out[unit_id][bed.hysys_name] = fraction
    _raise(problems)
    return out


def closure_order(spec: Specification) -> tuple[str, ...]:
    """The recycles in the order ``solve_order`` closes them (W16.10; point 7)."""
    return tuple(_closes(spec.solve_order))


class UtilityTag(NamedTuple):
    """A utility's HYSYS tag as the workbook's utilities table gives it: the tag, or None
    when the utility needs none, and whether it needs one."""

    hysys_utility_tag: str | None
    needs_tag: bool


UTILITY_TAG_KEYS: tuple[str, str] = ("hysys_utility_tag", "needs_tag")
"""The two keys of a utilities-table row that :func:`utility_tag` reads (decided in auto
mode on 2026-11-28, for Haochen's confirmation): ``hysys_utility_tag``, the workbook's
column of the HYSYS utility's name, and ``needs_tag``, whether HYSYS takes a tag for the
utility (False for Electricity). ``settings_resolved.json`` holds the first in each row;
the second is the settings catalogue's rule (``UTILITY_RULES[name].needs_tag``), which
the caller adds, since this module imports nothing of the settings package."""


def utility_tag(utility: str, utilities: Mapping[str, Any]) -> UtilityTag:
    """The HYSYS tag of ``utility`` from ``utilities``, the workbook's utilities table as
    a plain mapping of rows by utility name, each row holding :data:`UTILITY_TAG_KEYS`.

    A utility that needs no tag hands on no tag, whatever its row holds (Electricity's
    row holds "Power", which HYSYS is not to be given). A utility that needs one must
    hold a tag that is not blank. Raises :class:`SpecManifestError` naming the problem."""
    tag_key, needs_key = UTILITY_TAG_KEYS
    if not isinstance(utilities, Mapping):
        raise SpecManifestError(
            f"the utilities table must map each utility to its row, not "
            f"{type(utilities).__name__}"
        )
    row = utilities.get(utility)
    if row is None:
        raise SpecManifestError(
            f"the utility {utility!r} is not a row of the utilities table"
        )
    if not isinstance(row, Mapping):
        raise SpecManifestError(f"the utilities table's row {utility!r} is no object")
    needs = row.get(needs_key)
    if not isinstance(needs, bool):
        raise SpecManifestError(
            f"the utilities table's row {utility!r} must say in {needs_key!r} (true or "
            "false) whether HYSYS takes a tag for it"
        )
    if not needs:
        return UtilityTag(None, False)
    tag = row.get(tag_key)
    if not isinstance(tag, str) or not tag.strip():
        raise SpecManifestError(
            f"the utility {utility!r} needs a HYSYS tag, and its row holds no "
            f"{tag_key!r}"
        )
    return UtilityTag(tag, True)


def d0_arguments(
    spec: Specification,
    *,
    energy_units: Iterable[str],
    utilities: Mapping[str, Any],
) -> dict[str, Any]:
    """What D0 takes from outside its block (point 7; session B's point 13, items (3),
    (4) and (6)): per column, its ``clmcompfracspec`` and ``clmcomprecoveryspec`` items
    as ``{name, type, component, draw}``, its stage count and its feed stage; and for each
    of ``energy_units`` (the units of ``completion.energy_streams``, from B's reader)
    ``{utility, hysys_utility_tag, needs_tag, hysys_name}``. No pressures and no segment
    count. All utilities are required: a unit with no energy stream or no utility is
    refused (B's point 3).

    ``hysys_utility_tag`` and ``needs_tag`` come from ``utilities``, the workbook's
    utilities table as a plain mapping (:func:`utility_tag`): D0 writes the tag, not the
    utility's display name, and skips a unit whose utility needs no tag (decided in auto
    mode on 2026-11-28, for Haochen's confirmation: the display names ``Electricity``
    and ``Fired Heat`` are not the tags HYSYS knows)."""
    units = _names(energy_units, "energy_units")
    if not isinstance(utilities, Mapping):
        raise SpecManifestError(
            f"utilities must be the utilities table as a mapping, not "
            f"{type(utilities).__name__}"
        )
    problems = []
    columns = {}
    for unit_id, unit in spec.units.items():
        if not isinstance(unit, Column):
            continue
        stages, feed = unit.stages.value, unit.feed_stage.value
        if stages is None or feed is None:
            problems.append(f"units.{unit_id}: its stage count or feed stage waits")
        columns[unit_id] = {
            "specs": [
                {
                    "name": s.name,
                    "type": s.type,
                    "component": s.component,
                    "draw": s.draw,
                }
                for s in unit.specs
                if s.type in ("clmcompfracspec", "clmcomprecoveryspec")
            ],
            "stages": stages,
            "feed_stage": feed,
        }
    energy = {}
    for unit_id in sorted(units):
        unit = spec.units.get(unit_id)
        stream = unit.energy_stream if isinstance(unit, PlainUnit) else None
        if stream is None or stream.utility is None:
            problems.append(f"units.{unit_id}.energy_stream: D0 needs its utility")
            continue
        try:
            tag = utility_tag(stream.utility, utilities)
        except SpecManifestError as error:
            problems.extend(
                f"units.{unit_id}.energy_stream: {p}" for p in error.problems
            )
            continue
        energy[unit_id] = {
            "utility": stream.utility,
            "hysys_utility_tag": tag.hysys_utility_tag,
            "needs_tag": tag.needs_tag,
            "hysys_name": stream.hysys_name,
        }
    _raise(problems)
    return {"columns": columns, "energy_streams": energy}
