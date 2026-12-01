"""The constraint catalogue (A8a): typed outcome constraints and their signed slacks.

A measurable constraint is an entry of kind ``outcome`` in ``variables.json``. It
carries no free text. It names its ``type``, one of the six types of a closed
catalogue (:data:`CONSTRAINT_TYPES`), the HYSYS read (``read``), the limit
(``limit``) with its ``source``, and the ``slack_scale`` (MANIFEST_SCHEMAS.md
section 3; plan section 9.4, item A8a). C3 picks the type and fills its slots. This
module validates the entry and computes two numbers from the values read:

* the signed slack, which is zero or positive when the constraint is met
  (:func:`is_met`), in the unit of the read, or in K for a difference of
  temperatures (:func:`difference_unit`);
* the scaled slack, the signed slack divided by ``slack_scale.value``, which is the
  number the engine uses (plan section 7.1, scale discipline).

The signed slack per type (MANIFEST_SCHEMAS.md section 3, the type table):

* ``upper_limit``: limit - read.
* ``lower_limit``: read - limit.
* ``ratio_limit``: ratio - ``min``, or ``max`` - ratio, the ratio being numerator /
  denominator.
* ``temperature_approach``: read - ``supply_T`` - ``dT_min`` on ``side`` ``above``
  (a condenser on cooling water), ``supply_T`` - read - ``dT_min`` on ``side``
  ``below`` (a reboiler on steam).
* ``duty_sign``: the duty in its required direction, so the read on ``sign``
  ``positive`` and minus the read on ``sign`` ``negative``; the limit is zero.
* ``purity_min``: read - ``purity_min``.

The module owns the five fields of :data:`CONSTRAINT_FIELDS`. The entry's ``id``,
``kind``, ``class`` and ``note`` belong to the variables part, which imports this
module. So does the check of each read against D0's handle table and the registry of
verified COM members (MANIFEST_SCHEMAS.md section 3, C3's rules pass).

The slot names inside ``read`` and ``limit`` are a rendering of A8a, fixed here at M1
and approved by Haochen on 2026-11-27. The documents record them separately:

* ``read`` (:class:`Read`): ``object``, ``name``, ``member``, ``unit`` and the
  optional ``components`` and ``note``, the shape of a variable's ``hysys_handle``.
  A read that names components is the sum of those components.
* The read of a ``ratio_limit`` (:class:`RatioRead`): ``numerator`` and
  ``denominator``, each with ``object``, ``name``, ``member`` and ``components``,
  plus the ratio's ``unit``. Both terms read the same member, so their units cancel.
* The read of a ``purity_min`` names exactly one component, the product.
* ``limit``: ``value`` and ``unit`` (:class:`ValueLimit`); for ``ratio_limit``
  exactly one of ``min`` and ``max`` (:class:`RatioBound`); for
  ``temperature_approach`` ``supply_T``, ``dT_min`` and ``side``
  (:class:`ApproachLimit`); for ``duty_sign`` ``value`` 0 and ``sign``
  (:class:`DutyLimit`). ``source`` stands beside ``limit`` at the entry level.
* ``slack_scale`` (:class:`SlackScale`): ``value``, ``unit`` and ``from``.

Besides the shapes, validation refuses:

* an unknown slot;
* a read and a limit in different unit strings;
* a scale that is not in the slack's unit;
* a scale that differs from its rule of plan section 7.1 where the entry alone fixes
  it: 1 - ``purity_min``, the ratio limit itself, the ``dT_min`` of a
  ``temperature_approach``. The tolerance is relative, :data:`SCALE_RULE_REL_TOL`.

The scale is taken as a resolved number. The module reads no design basis and no base
case. The scale of a ``duty_sign``, the base-case magnitude of that duty, is put in by
whoever writes the entry: by hand at M1, C3 from M3.

A reader (:data:`Reader`) is what the module calls for each value it needs. It takes
a :class:`Read` or a :class:`RatioTerm` and returns what HYSYS gives: a number in the
read's unit or, when the read names components, a mapping from component name to
number. E1 passes a reader bound to the live case. The tests pass a dict, the fake
backend. A value that is not a finite number, a missing component, a ratio
denominator that is not above 0, or a ratio or slack that comes out infinite raises
:class:`ConstraintError`, so no slack is invented. An error the reader raises itself
reaches the caller unchanged. The module never calls HYSYS, and it does not know the
unknown sentinel of HYSYS (-32767): a caller tests the reader's raw output for it.

The slack on the flow of a completion outlet (W16.1) needs no type of its own
(approved by Haochen on 2026-11-27). It is an ``upper_limit`` on the outlet's
``MolarFlow`` in kgmole/h. Its limit and its scale are both tau = 1e-6 x the
base-case flow of the vessel's drawn outlet, so the scaled slack is 1 at no flow and
0 at the limit. Code of the variables part writes the entry, one per ``add_outlets``
entry of the gated manifest. This module only validates it and computes its slack.
"""

from __future__ import annotations

import math
import numbers
from collections.abc import Callable, Mapping
from typing import Annotated, Any, Literal

from pydantic import (
    AfterValidator,
    BaseModel,
    BeforeValidator,
    ConfigDict,
    Field,
    TypeAdapter,
    ValidationError,
    model_validator,
)

__all__ = [
    "CONSTRAINT_FIELDS",
    "CONSTRAINT_TYPES",
    "SCALE_RULE_REL_TOL",
    "TEMPERATURE_UNITS",
    "ApproachLimit",
    "Constraint",
    "ConstraintError",
    "DutyLimit",
    "DutySignConstraint",
    "Handle",
    "LowerLimitConstraint",
    "PurityMinConstraint",
    "RatioBound",
    "RatioLimitConstraint",
    "RatioRead",
    "RatioTerm",
    "Read",
    "ReadValue",
    "Reader",
    "SlackScale",
    "SourcedValue",
    "TemperatureApproachConstraint",
    "UpperLimitConstraint",
    "ValueLimit",
    "difference_unit",
    "is_met",
    "parse_constraint",
    "read_value",
]

CONSTRAINT_TYPES: tuple[str, ...] = (
    "upper_limit",
    "lower_limit",
    "ratio_limit",
    "temperature_approach",
    "duty_sign",
    "purity_min",
)
"""The closed catalogue of A8a, in the order of MANIFEST_SCHEMAS.md section 3."""

CONSTRAINT_FIELDS: tuple[str, ...] = (
    "type",
    "read",
    "limit",
    "source",
    "slack_scale",
)
"""The fields of an outcome entry that this module owns."""

TEMPERATURE_UNITS: tuple[str, ...] = ("C", "K")
"""Temperature units as the schemas write them: a difference of either is in K."""

SCALE_RULE_REL_TOL = 1e-9
"""Relative tolerance of the scale rules: float rounding only (approved 2026-11-27)."""


class ConstraintError(ValueError):
    """An entry or a read that the catalogue refuses; ``problems`` lists each one.

    A single string is one problem.
    """

    def __init__(self, problems: str | list[str] | tuple[str, ...]) -> None:
        if isinstance(problems, str):
            problems = (problems,)
        self.problems: tuple[str, ...] = tuple(problems)
        super().__init__("; ".join(self.problems))

    def __reduce__(self) -> tuple[type[ConstraintError], tuple[tuple[str, ...]]]:
        # Pickling and copying rebuild the error from its problems, not from args.
        return (type(self), (self.problems,))


def _not_blank(value: str) -> str:
    if not value.strip():
        raise ValueError("must not be blank")
    return value


def _list_or_tuple(value: Any) -> Any:
    # JSON gives a list. A set or a generator has no order of its own, so the stored
    # order, and so as_entry(), would depend on the hash seed.
    if not isinstance(value, list | tuple):
        raise ValueError(
            f"must be a list of component names, not {type(value).__name__}"
        )
    return value


def _distinct(components: tuple[str, ...]) -> tuple[str, ...]:
    if not components:
        raise ValueError("must name at least one component")
    repeated = sorted({c for c in components if components.count(c) > 1})
    if repeated:
        raise ValueError(f"names {', '.join(repeated)} more than once")
    return components


Text = Annotated[str, AfterValidator(_not_blank)]
"""A string that is not blank."""

# strict=False on the container only: a JSON list becomes a tuple, and every item
# must still be a string. Only a list or a tuple is taken.
Components = Annotated[
    tuple[Text, ...],
    BeforeValidator(_list_or_tuple),
    Field(strict=False),
    AfterValidator(_distinct),
]
"""Component names as HYSYS stores them: a list, at least one, none twice."""


class _Slots(BaseModel):
    """Strict slots: no unknown key, no coercion, finite numbers, immutable."""

    model_config = ConfigDict(
        extra="forbid", strict=True, frozen=True, allow_inf_nan=False
    )


# -- reads ---------------------------------------------------------------------


class Read(_Slots):
    """One HYSYS read, in the shape of a variable's ``hysys_handle``.

    ``unit`` is the unit the value is read in, and so the unit of the slack (K for a
    difference of temperatures). With ``components`` the member is indexed by
    component (``ComponentMolarFlowValue``, ``ComponentMolarFractionValue``) and the
    read is the sum of the listed components.
    """

    object: Text
    name: Text
    member: Text
    unit: Text
    components: Components | None = None
    note: str | None = None


class RatioTerm(_Slots):
    """One term of a ratio: a component-indexed member summed over ``components``.

    A term has no unit and no note of its own. Both terms read the same member, so
    their units cancel and the ratio carries the unit and the note of its
    :class:`RatioRead`.
    """

    object: Text
    name: Text
    member: Text
    components: Components


class RatioRead(_Slots):
    """The read of a ``ratio_limit``: ``numerator`` / ``denominator``, in ``unit``."""

    numerator: RatioTerm
    denominator: RatioTerm
    unit: Text
    note: str | None = None

    @model_validator(mode="after")
    def _same_member(self) -> RatioRead:
        if self.numerator.member != self.denominator.member:
            raise ValueError(
                "numerator and denominator must read the same member, so that their "
                f"units cancel (numerator {self.numerator.member!r}, denominator "
                f"{self.denominator.member!r})"
            )
        return self


Handle = Read | RatioTerm
"""What a reader is asked for: a read, or one term of a ratio."""

ReadValue = float | Mapping[str, float]
"""What a reader returns: a number, or a mapping from component name to number."""

Reader = Callable[[Handle], ReadValue]
"""A callable that returns the HYSYS value of a handle (the fake backend is a dict)."""


def _label(handle: Handle) -> str:
    return f"{handle.object} {handle.name!r}, member {handle.member}"


def _number(value: Any, label: str) -> float:
    if isinstance(value, bool) or not isinstance(value, numbers.Real):
        raise ConstraintError([f"{label}: the read is not a number ({value!r})"])
    try:
        number = float(value)
    except OverflowError:
        raise ConstraintError([f"{label}: the read is too large for a float"]) from None
    if not math.isfinite(number):
        raise ConstraintError([f"{label}: the read is not finite ({number!r})"])
    return number


def read_value(handle: Handle, reader: Reader) -> float:
    """The value of one read: the reader's number, or the sum of the named components.

    Raises :class:`ConstraintError` when the reader gives no finite number, or no
    mapping where the read names components, or no value for a named component.
    """
    raw = reader(handle)
    label = _label(handle)
    if handle.components is None:
        return _number(raw, label)
    if not isinstance(raw, Mapping):
        raise ConstraintError(
            [
                f"{label}: the read names components, so the reader must return a "
                f"mapping from component name to value, not {type(raw).__name__}"
            ]
        )
    missing = [c for c in handle.components if c not in raw]
    if missing:
        raise ConstraintError(
            [f"{label}: the reader returned no value for {', '.join(missing)}"]
        )
    values = [_number(raw[c], f"{label}, component {c}") for c in handle.components]
    try:
        return math.fsum(values)
    except OverflowError:
        # fsum overflows on a partial sum; summing scaled values decides the sum
        scale = max(abs(v) for v in values)
        total = math.fsum(v / scale for v in values) * scale
        if math.isfinite(total):
            return total
        raise ConstraintError(
            [f"{label}: the sum of the components is not finite"]
        ) from None


# -- limits and scale ---------------------------------------------------------------


class ValueLimit(_Slots):
    """The limit of an ``upper_limit``, a ``lower_limit`` or a ``purity_min``."""

    value: float
    unit: Text
    note: str | None = None


class RatioBound(_Slots):
    """The limit of a ``ratio_limit``: exactly one of ``min`` and ``max``, above 0."""

    min: float | None = None
    max: float | None = None
    unit: Text

    @model_validator(mode="after")
    def _one_bound(self) -> RatioBound:
        if (self.min is None) == (self.max is None):
            raise ValueError(
                "must hold exactly one of min and max; a window is two entries"
            )
        if not self.bound > 0:
            slot = "min" if self.max is None else "max"
            raise ValueError(
                f"{slot} must be above 0, not {self.bound!r}: the scale of a ratio "
                "limit is the limit itself, and a scale is above 0 (plan section 7.1)"
            )
        return self

    @property
    def bound(self) -> float:
        """The one bound the limit holds."""
        return self.max if self.min is None else self.min


class SourcedValue(_Slots):
    """A number of a limit, with where it comes from (``from``)."""

    value: float
    unit: Text
    from_: Text = Field(alias="from")


class ApproachLimit(_Slots):
    """The limit of a ``temperature_approach``.

    ``supply_T`` is the second temperature, the supply temperature of a utility.
    ``dT_min`` is the minimum approach. ``side`` is the side of ``supply_T`` on which
    the read must lie, by at least ``dT_min``:

    * ``above``: a stream cooled by a utility, such as a condenser on cooling water;
    * ``below``: a stream heated by a utility, such as a reboiler on steam.
    """

    supply_T: SourcedValue
    dT_min: SourcedValue
    side: Literal["above", "below"]

    @model_validator(mode="after")
    def _approach_above_zero(self) -> ApproachLimit:
        if not self.dT_min.value > 0:
            raise ValueError(f"dT_min.value must be above 0, not {self.dT_min.value!r}")
        return self


class DutyLimit(_Slots):
    """The limit of a ``duty_sign``: zero, and the sign the read duty must have.

    The sign is that of the member read, as HYSYS gives it.
    """

    value: float
    unit: Text
    sign: Literal["positive", "negative"]

    @model_validator(mode="after")
    def _zero(self) -> DutyLimit:
        if self.value != 0:
            raise ValueError(
                f"value must be 0, the limit of a duty sign, not {self.value!r}"
            )
        return self


class SlackScale(_Slots):
    """The fixed scale of a slack: a resolved number above 0, with its ``from``."""

    value: Annotated[float, Field(gt=0)]
    unit: Text
    from_: Text = Field(alias="from")


def difference_unit(unit: str) -> str:
    """The unit of a difference of two values in ``unit``: K for C or K."""
    return "K" if unit in TEMPERATURE_UNITS else unit


def is_met(signed_slack: float) -> bool:
    """Whether a constraint is met: its signed slack is zero or positive."""
    return signed_slack >= 0.0


def _same(a: float, b: float) -> bool:
    return math.isclose(a, b, rel_tol=SCALE_RULE_REL_TOL, abs_tol=0.0)


# -- the six types ------------------------------------------------------------------


class _Constraint(_Slots):
    """The five fields this module owns, and what the six types share."""

    type: str
    read: Any
    limit: Any
    source: Text
    slack_scale: SlackScale

    @model_validator(mode="after")
    def _check_entry(self) -> _Constraint:
        # Runs once every slot is valid. Raised as a ConstraintError, which pydantic
        # keeps in the error's context, so that _problems lists each problem apart.
        problems = self._unit_problems() + self._rule_problems()
        if problems:
            raise ConstraintError(problems)
        return self

    @property
    def slack_unit(self) -> str:
        """The unit of the signed slack: the read's unit, K for a temperature."""
        return difference_unit(self.read.unit)

    def _units_of_the_limit(self) -> dict[str, str]:
        """The limit's units that must equal the read's unit, by slot."""
        return {"limit.unit": self.limit.unit}

    def _unit_problems(self) -> list[str]:
        problems = [
            f"{slot} {unit!r} differs from read.unit {self.read.unit!r}"
            for slot, unit in self._units_of_the_limit().items()
            if unit != self.read.unit
        ]
        if self.slack_scale.unit != self.slack_unit:
            problems.append(
                f"slack_scale.unit {self.slack_scale.unit!r} is not the unit of the "
                f"slack, {self.slack_unit!r}"
            )
        return problems

    def _rule_problems(self) -> list[str]:
        return []

    def reads(self) -> tuple[Handle, ...]:
        """The handles whose values the slack needs, in the order they are read."""
        return (self.read,)

    def signed_slack(self, reader: Reader) -> float:
        """The signed slack: zero or positive when the constraint is met.

        A slack that is not finite raises :class:`ConstraintError`, even from finite
        reads (an overflow, a ratio over a denominator near 0).
        """
        return self._finite(self._signed_slack(reader), "slack")

    def _signed_slack(self, reader: Reader) -> float:
        raise NotImplementedError

    def _finite(self, value: float, what: str) -> float:
        if not math.isfinite(value):
            raise ConstraintError(
                [f"{self.type}: the {what} is not finite ({value!r})"]
            )
        return value

    def scale(self, signed_slack: float) -> float:
        """A signed slack divided by the entry's ``slack_scale.value``.

        A result that is not finite raises :class:`ConstraintError`.
        """
        return self._finite(signed_slack / self.slack_scale.value, "scaled slack")

    def scaled_slack(self, reader: Reader) -> float:
        """The signed slack divided by ``slack_scale.value`` (plan section 7.1)."""
        return self.scale(self.signed_slack(reader))

    def as_entry(self) -> dict[str, Any]:
        """The five fields as they stand in ``variables.json``."""
        return self.model_dump(mode="json", by_alias=True, exclude_none=True)


class UpperLimitConstraint(_Constraint):
    """``upper_limit``: the read must not exceed the limit; slack = limit - read."""

    type: Literal["upper_limit"]
    read: Read
    limit: ValueLimit

    def _signed_slack(self, reader: Reader) -> float:
        return self.limit.value - read_value(self.read, reader)


class LowerLimitConstraint(_Constraint):
    """``lower_limit``: the read must not fall below the limit; slack = read - limit."""

    type: Literal["lower_limit"]
    read: Read
    limit: ValueLimit

    def _signed_slack(self, reader: Reader) -> float:
        return read_value(self.read, reader) - self.limit.value


class RatioLimitConstraint(_Constraint):
    """``ratio_limit``: slack = ratio - ``min``, or ``max`` - ratio.

    The scale must equal the limit itself (plan section 7.1).
    """

    type: Literal["ratio_limit"]
    read: RatioRead
    limit: RatioBound

    def _rule_problems(self) -> list[str]:
        if not _same(self.slack_scale.value, self.limit.bound):
            return [
                f"slack_scale.value {self.slack_scale.value!r} must equal the ratio "
                f"limit itself, {self.limit.bound!r} (plan section 7.1)"
            ]
        return []

    def reads(self) -> tuple[Handle, ...]:
        return (self.read.numerator, self.read.denominator)

    def ratio(self, reader: Reader) -> float:
        """Numerator / denominator; a denominator that is not above 0 raises, and so
        does a ratio that is not finite."""
        numerator = read_value(self.read.numerator, reader)
        denominator = read_value(self.read.denominator, reader)
        if not denominator > 0:
            raise ConstraintError(
                [
                    f"ratio_limit: the denominator ({_label(self.read.denominator)}) "
                    f"reads {denominator!r}; a ratio needs a denominator above 0"
                ]
            )
        return self._finite(numerator / denominator, "ratio")

    def _signed_slack(self, reader: Reader) -> float:
        ratio = self.ratio(reader)
        if self.limit.min is not None:
            return ratio - self.limit.min
        return self.limit.bound - ratio


class TemperatureApproachConstraint(_Constraint):
    """``temperature_approach``: the margin by which the read clears ``supply_T``.

    On ``side`` ``above`` the slack is read - ``supply_T`` - ``dT_min``; on ``side``
    ``below`` it is ``supply_T`` - read - ``dT_min``. The scale must equal
    ``dT_min`` (plan section 7.1).
    """

    type: Literal["temperature_approach"]
    read: Read
    limit: ApproachLimit

    def _units_of_the_limit(self) -> dict[str, str]:
        return {"limit.supply_T.unit": self.limit.supply_T.unit}

    def _rule_problems(self) -> list[str]:
        problems = []
        if self.limit.dT_min.unit != self.slack_unit:
            problems.append(
                f"limit.dT_min.unit {self.limit.dT_min.unit!r} is not the unit of "
                f"the slack, {self.slack_unit!r}"
            )
        if not _same(self.slack_scale.value, self.limit.dT_min.value):
            problems.append(
                f"slack_scale.value {self.slack_scale.value!r} must equal "
                f"limit.dT_min.value, {self.limit.dT_min.value!r} (plan section 7.1)"
            )
        return problems

    def _signed_slack(self, reader: Reader) -> float:
        temperature = read_value(self.read, reader)
        supply = self.limit.supply_T.value
        approach = self.limit.dT_min.value
        if self.limit.side == "above":
            return temperature - supply - approach
        return supply - temperature - approach


class DutySignConstraint(_Constraint):
    """``duty_sign``: the duty in its required direction; the limit is zero.

    The slack is the read on ``sign`` ``positive`` and minus the read on ``sign``
    ``negative``. The scale, the base-case magnitude of that duty, is an input.
    """

    type: Literal["duty_sign"]
    read: Read
    limit: DutyLimit

    def _signed_slack(self, reader: Reader) -> float:
        duty = read_value(self.read, reader)
        if self.limit.sign == "positive":
            return duty - self.limit.value
        return self.limit.value - duty


class PurityMinConstraint(_Constraint):
    """``purity_min``: slack = the read purity of the product - ``purity_min``.

    The read names exactly one component, the product. ``purity_min`` lies strictly
    between 0 and 1, and the scale must equal 1 - ``purity_min`` (plan section 7.1).
    A measured product fraction outside [0, 1] has no physical purity slack.
    """

    type: Literal["purity_min"]
    read: Read
    limit: ValueLimit

    def _rule_problems(self) -> list[str]:
        problems = []
        if self.read.components is None or len(self.read.components) != 1:
            problems.append(
                "read.components must name exactly one component, the product"
            )
        purity_min = self.limit.value
        if not 0 < purity_min < 1:
            problems.append(
                f"limit.value must lie strictly between 0 and 1, not {purity_min!r}"
            )
        elif not _same(self.slack_scale.value, 1 - purity_min):
            problems.append(
                f"slack_scale.value {self.slack_scale.value!r} must equal "
                f"1 - purity_min = {1 - purity_min:.12g} (plan section 7.1)"
            )
        return problems

    def _signed_slack(self, reader: Reader) -> float:
        fraction = read_value(self.read, reader)
        if not 0.0 <= fraction <= 1.0:
            raise ConstraintError(
                f"{_label(self.read)}, component {self.read.components[0]!r}: "
                f"product mole fraction {fraction!r} is outside [0, 1]"
            )
        return fraction - self.limit.value


Constraint = (
    UpperLimitConstraint
    | LowerLimitConstraint
    | RatioLimitConstraint
    | TemperatureApproachConstraint
    | DutySignConstraint
    | PurityMinConstraint
)
"""An outcome constraint of the catalogue, one model per type."""

_ADAPTER: TypeAdapter[Any] = TypeAdapter(
    Annotated[Constraint, Field(discriminator="type")]
)


def _problems(exc: ValidationError) -> list[str]:
    types = ", ".join(CONSTRAINT_TYPES)
    problems = []
    for error in exc.errors(include_url=False):
        kind = error["type"]
        if kind == "union_tag_not_found":
            problems.append(f"type: missing; the catalogue's types are {types}")
            continue
        if kind == "union_tag_invalid":
            given = error.get("input")
            tag = given.get("type") if isinstance(given, Mapping) else None
            problems.append(f"type: {tag!r} is not a type of the catalogue ({types})")
            continue
        loc = [str(part) for part in error["loc"]]
        prefix = ""
        if loc and loc[0] in CONSTRAINT_TYPES:
            prefix, loc = f"{loc[0]}: ", loc[1:]
        where = ".".join(loc)
        cause = error.get("ctx", {}).get("error")
        if isinstance(cause, ConstraintError):
            messages = list(cause.problems)
        else:
            messages = [error["msg"].removeprefix("Value error, ")]
        for message in messages:
            problems.append(
                f"{prefix}{where}: {message}" if where else prefix + message
            )
    return problems


def parse_constraint(entry: Mapping[str, Any]) -> Constraint:
    """Validate the five fields of an outcome entry and return its typed model.

    ``entry`` holds exactly the fields of :data:`CONSTRAINT_FIELDS`; the variables
    part takes its own fields (``id``, ``kind``, ``class``, ``note``) out first.
    Raises :class:`ConstraintError` with one problem per item. The checks across
    slots (the units, the scale rules) run once every slot is valid, so an entry
    with problems of both kinds shows the problems across slots only once its slots
    are fixed.
    """
    if not isinstance(entry, Mapping):
        raise ConstraintError(
            [
                "a constraint must be an object with the fields "
                f"{', '.join(CONSTRAINT_FIELDS)}, not {type(entry).__name__}"
            ]
        )
    try:
        return _ADAPTER.validate_python(dict(entry))
    except ValidationError as exc:
        raise ConstraintError(_problems(exc)) from exc
