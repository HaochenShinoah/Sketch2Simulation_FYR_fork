"""The register of modelling choices: the one reader of ``modelling_register.json``.

MANIFEST_SCHEMAS.md section 13 gives the file (W5): each modelling choice of a run,
with its class, its source, what could be run in its place, the result of its check
and the user's decision where one was asked. At M1 and M2 it is written by hand with
the acceptance manifest (``tests/optim/fixtures/cs4_inputs/modelling_register.json``
is the first version for cs4). The rules of the basis check C3.1 read it
(``basis_check.py``).

The renderings fixed here were approved by Haochen on 2026-11-27 (the brief of the
basis check, points 1, 3, 6 and 7):

* ``id`` is ``<class>:<object>:<key>``: its first two parts equal the entry's ``class``
  and ``object``, its key holds no colon, and no two entries share an id.
* ``alternatives`` is a list of ``{statement, needs}``, ``needs`` being ``HYSYS`` or
  ``E2``.
* ``invariant``, on a ``representation`` entry only, and required there: a pointer to
  the terms D0 computed, ``{file: "d0_record.json", key}``, where the substitution is
  on D0's closed list; prose where it is not (the letdown of V-103). A list item in
  the key is named by its ``unit_id`` or, for an added outlet, by
  ``<unit_id>:<port>`` (session B's address of an ``add_outlets`` entry).
* ``reference_gap``: ``{quantity, model, reference, explanation, evidence, label}``;
  ``label`` is ``unexplained`` or ``by_construction``; an explanation needs its
  evidence, and only the label ``unexplained`` exempts a gap from its explanation.
* ``check``: a list of items ``{trigger, status, found}``, one per trigger found,
  with the status ``accepted``, ``stop`` or ``unknown``; with nothing found, one item
  with no trigger, ``passed`` or ``not_checked``. So a check is never empty, names a
  trigger once at most, and holds an item with no trigger only on its own. An item
  with status ``stop`` also holds ``question``, the id its stop-(e) question would
  have at M3. C3.1 writes it; at M1 it lives only in the validator's report.
* ``decision``: ``{kind: "accept", trigger, parameter_set, fields, reason,
  provenance: "user"}``. ``parameter_set`` is required for the four triggers on the
  kinetics record and absent for ``invariant_failed``; ``fields`` lists what the
  acceptance covers (:meth:`Decision.covers`).
"""

from __future__ import annotations

import re
from collections.abc import Iterable, Mapping
from pathlib import Path
from typing import Annotated, Any, Literal

from pydantic import (
    AfterValidator,
    BaseModel,
    BeforeValidator,
    ConfigDict,
    Discriminator,
    Field,
    Tag,
    ValidationError,
    model_validator,
)

from sketch2sim.optim.design_basis import load_json

__all__ = [
    "BASIS_UNKNOWN_FIELDS",
    "CLASSES",
    "GAP_LABELS",
    "KINETICS_TRIGGERS",
    "NEEDS",
    "QUESTION_PREFIX",
    "STATUSES",
    "TERMS_FILE",
    "TRIGGERS",
    "Alternative",
    "CheckItem",
    "Decision",
    "Entry",
    "InvariantRef",
    "ReferenceGap",
    "Register",
    "RegisterError",
    "kinetics_entry_id",
    "load_register",
    "parse_register",
    "question_id",
]

CLASSES: tuple[str, ...] = (
    "numerical_method",
    "representation",
    "uncertain_physics",
    "design_alternative",
)
"""The four classes of a modelling choice (W2)."""

TRIGGERS: tuple[str, ...] = (
    "regime_mismatch",
    "rate_basis_mismatch",
    "basis_unknown",
    "range_exceeded_at_base",
    "invariant_failed",
)
"""The closed list of the triggers of C3.1 (W6)."""

KINETICS_TRIGGERS: tuple[str, ...] = TRIGGERS[:4]
"""The triggers on the kinetics record, found on the entry of a rate law."""

STATUSES: tuple[str, ...] = ("passed", "accepted", "stop", "unknown", "not_checked")
"""The status of a check item (approved 2026-11-27, point 7)."""

BASIS_UNKNOWN_FIELDS: tuple[str, ...] = (
    "regime",
    "rate_basis",
    "catalyst",
    "fitted_range",
)
"""The fields of the kinetics record that ``basis_unknown`` reads."""

NEEDS: tuple[str, ...] = ("HYSYS", "E2")
GAP_LABELS: tuple[str, ...] = ("unexplained", "by_construction")
TERMS_FILE = "d0_record.json"
"""The file that holds the invariant terms D0 computed (session B's note)."""

QUESTION_PREFIX = "C3.1:modelling_register:entries."
"""The id of a stop-(e) question is this prefix and the entry's id (section 11)."""

_RANGE_FIELD = re.compile(r"(temperature|pressure)\.(min|max)|other\.[^.]+\.(min|max)")

Trigger = Literal[
    "regime_mismatch",
    "rate_basis_mismatch",
    "basis_unknown",
    "range_exceeded_at_base",
    "invariant_failed",
]
Status = Literal["passed", "accepted", "stop", "unknown", "not_checked"]


def question_id(entry_id: str) -> str:
    """The id the stop-(e) question about an entry has (MANIFEST_SCHEMAS.md 11)."""
    return QUESTION_PREFIX + entry_id


def kinetics_entry_id(reaction: str) -> str:
    """The id of the entry of a reaction's rate law, ``uncertain_physics:<name>:kinetics``."""
    return f"uncertain_physics:{reaction}:kinetics"


class RegisterError(ValueError):
    """A register that the reader refuses; ``problems`` lists each problem.

    A single string is one problem.
    """

    def __init__(self, problems: str | list[str] | tuple[str, ...]) -> None:
        if isinstance(problems, str):
            problems = (problems,)
        self.problems: tuple[str, ...] = tuple(problems)
        super().__init__("; ".join(self.problems))

    def __reduce__(self) -> tuple[type[RegisterError], tuple[tuple[str, ...]]]:
        return (type(self), (self.problems,))


def _not_blank(value: str) -> str:
    if not value.strip():
        raise ValueError("must not be blank")
    return value


def _list_or_tuple(value: Any) -> Any:
    if not isinstance(value, list | tuple):
        raise ValueError(f"must be a list, not {type(value).__name__}")
    return value


Text = Annotated[str, AfterValidator(_not_blank)]


class _Slots(BaseModel):
    """Strict slots: no unknown key, no coercion, finite numbers, immutable."""

    model_config = ConfigDict(
        extra="forbid", strict=True, frozen=True, allow_inf_nan=False
    )


class Alternative(_Slots):
    """What would be run in a choice's place, and what that needs."""

    statement: Text
    needs: Literal["HYSYS", "E2"]


class ReferenceGap(_Slots):
    """A compared quantity that differs from the reference case (W3)."""

    quantity: Text
    model: Text
    reference: Text
    explanation: Text | None = None
    evidence: Text | None = None
    label: Literal["unexplained", "by_construction"] | None = None

    @model_validator(mode="after")
    def _explained(self) -> ReferenceGap:
        if self.explanation is not None and self.evidence is None:
            raise ValueError("an explanation needs its evidence")
        if self.label != "unexplained" and self.explanation is None:
            raise ValueError("a gap needs an explanation, or the label unexplained")
        return self


class InvariantRef(_Slots):
    """Where the typed terms of a substitution's invariant lie (point 6)."""

    file: Literal["d0_record.json"]
    key: Text


class CheckItem(_Slots):
    """One item of an entry's ``check``: a trigger found, or why nothing was."""

    trigger: Trigger | None
    status: Status
    found: Text
    question: Text | None = None

    @model_validator(mode="after")
    def _item(self) -> CheckItem:
        if self.trigger is None and self.status not in ("passed", "not_checked"):
            raise ValueError(
                f"an item with no trigger is passed or not_checked, not {self.status}"
            )
        if self.trigger is not None and self.status in ("passed", "not_checked"):
            raise ValueError(
                "an item that names a trigger is accepted, stop or unknown, not "
                f"{self.status}"
            )
        if (self.status == "stop") != (self.question is not None):
            raise ValueError(
                "an item holds its question id when, and only when, it is stop"
            )
        return self


def _distinct(values: tuple[str, ...]) -> tuple[str, ...]:
    repeated = sorted({v for v in values if values.count(v) > 1})
    if repeated:
        raise ValueError(f"names {', '.join(repeated)} more than once")
    return values


Fields = Annotated[
    tuple[Text, ...],
    BeforeValidator(_list_or_tuple),
    Field(strict=False),
    AfterValidator(_distinct),
]


class Decision(_Slots):
    """The user's acceptance of a trigger found on an entry (W6; point 1)."""

    kind: Literal["accept"]
    trigger: Trigger
    parameter_set: Text | None = None
    fields: Fields = ()
    reason: Text
    provenance: Literal["user"]

    @model_validator(mode="after")
    def _decision(self) -> Decision:
        problems = []
        if self.trigger in KINETICS_TRIGGERS and self.parameter_set is None:
            problems.append(
                f"an acceptance of {self.trigger} names its parameter_set, the set it "
                "covers"
            )
        if self.trigger == "invariant_failed" and self.parameter_set is not None:
            problems.append("an acceptance of invariant_failed names no parameter_set")
        if self.trigger in ("regime_mismatch", "rate_basis_mismatch"):
            if self.fields:
                problems.append(f"an acceptance of {self.trigger} lists no fields")
        elif not self.fields:
            problems.append(
                f"an acceptance of {self.trigger} lists the fields it covers"
            )
        if self.trigger == "basis_unknown":
            strange = [f for f in self.fields if f not in BASIS_UNKNOWN_FIELDS]
            if strange:
                problems.append(
                    f"fields {', '.join(strange)} are not fields basis_unknown reads "
                    f"({', '.join(BASIS_UNKNOWN_FIELDS)})"
                )
        if self.trigger == "range_exceeded_at_base":
            strange = [f for f in self.fields if not _RANGE_FIELD.fullmatch(f)]
            if strange:
                problems.append(
                    f"fields {', '.join(strange)} are not range slots such as "
                    "temperature.max"
                )
        if problems:
            raise RegisterError(problems)
        return self

    def covers(
        self, trigger: str, parameter_set: str | None, parts: Iterable[str]
    ) -> bool:
        """Whether this acceptance covers a finding (point 1).

        The trigger and the set must be the same, and every part of the finding must
        be among the acceptance's ``fields``; strings compare exactly.
        """
        return (
            trigger == self.trigger
            and parameter_set == self.parameter_set
            and set(parts) <= set(self.fields)
        )


def _prose_or_ref(value: Any) -> str:
    return "prose" if isinstance(value, str) else "ref"


InvariantSlot = Annotated[
    Annotated[Text, Tag("prose")] | Annotated[InvariantRef, Tag("ref")],
    Discriminator(_prose_or_ref),
]

Alternatives = Annotated[
    tuple[Alternative, ...], BeforeValidator(_list_or_tuple), Field(strict=False)
]
Checks = Annotated[
    tuple[CheckItem, ...], BeforeValidator(_list_or_tuple), Field(strict=False)
]


class Entry(_Slots):
    """A W2 modelling choice or a report-only costing limitation (schemas §13)."""

    id: Text
    class_: Literal[
        "numerical_method",
        "representation",
        "uncertain_physics",
        "design_alternative",
        "costing_gap",
    ] = Field(alias="class")
    object: Text
    statement: Text
    source: Text
    alternatives: Alternatives
    invariant: InvariantSlot | None = None
    reference_gap: ReferenceGap | None = None
    check: Checks | None = None
    decision: Decision | None = None

    @model_validator(mode="after")
    def _entry(self) -> Entry:
        problems = []
        parts = self.id.split(":")
        if len(parts) != 3 or not parts[2].strip():
            problems.append(
                f"id {self.id!r} is not <class>:<object>:<key>, with no colon in the "
                "object or the key"
            )
        elif parts[0] != self.class_ or parts[1] != self.object:
            problems.append(
                f"id {self.id!r} must begin with its class and object, "
                f"{self.class_}:{self.object}:"
            )
        if self.class_ == "representation" and self.invariant is None:
            problems.append("a representation entry holds its invariant")
        if self.class_ != "representation" and self.invariant is not None:
            problems.append("only a representation entry holds an invariant")
        if self.class_ == "costing_gap":
            if (
                self.alternatives
                or self.reference_gap is not None
                or self.decision is not None
            ):
                problems.append(
                    "a costing_gap is report-only: alternatives must be empty and it has no reference comparison or acceptance"
                )
            if self.check is not None and any(
                item.trigger is not None or item.status != "passed"
                for item in self.check
            ):
                problems.append(
                    "a costing_gap may record only the ordinary no-trigger check"
                )
        decision = self.decision
        if decision is not None:
            if decision.trigger in KINETICS_TRIGGERS and not (
                self.class_ == "uncertain_physics" and parts[-1] == "kinetics"
            ):
                problems.append(
                    f"{decision.trigger} is found on the entry of a rate law "
                    "(uncertain_physics:<reaction>:kinetics), not on this entry"
                )
            if (
                decision.trigger == "invariant_failed"
                and self.class_ != "representation"
            ):
                problems.append(
                    "invariant_failed is found on a representation entry, not on this "
                    "entry"
                )
        problems += self._check_problems()
        if problems:
            raise RegisterError(problems)
        return self

    def _check_problems(self) -> list[str]:
        """The rules of point 7 on the items of ``check``, and their question ids."""
        if self.check is None:
            return []
        problems = []
        if not self.check:
            problems.append(
                "check holds one item per trigger found, or one item with no trigger: "
                "it is never empty"
            )
        triggers = [item.trigger for item in self.check if item.trigger is not None]
        twice = sorted({t for t in triggers if triggers.count(t) > 1})
        if twice:
            problems.append(
                f"check names the trigger {', '.join(twice)} more than once: one item "
                "per trigger found"
            )
        untriggered = len(self.check) - len(triggers)
        if untriggered and triggers:
            problems.append(
                "check holds an item with no trigger beside items that name one: that "
                "item stands alone, when nothing was found"
            )
        elif untriggered > 1:
            problems.append("check holds one item with no trigger, not several")
        for item in self.check:
            if item.question is not None and item.question != question_id(self.id):
                problems.append(
                    f"check: the question id of this entry is {question_id(self.id)!r}, "
                    f"not {item.question!r}"
                )
        return problems

    @property
    def key(self) -> str:
        """The last part of the id."""
        return self.id.split(":")[-1]


Entries = Annotated[
    tuple[Entry, ...], BeforeValidator(_list_or_tuple), Field(strict=False)
]


class Register(_Slots):
    """The register of a run: its entries."""

    entries: Entries

    @model_validator(mode="after")
    def _ids(self) -> Register:
        ids = [e.id for e in self.entries]
        repeated = sorted({i for i in ids if ids.count(i) > 1})
        if repeated:
            raise ValueError(f"entries repeat the ids {', '.join(repeated)}")
        return self

    def get(self, entry_id: str) -> Entry | None:
        """The entry with that id, or None."""
        return next((e for e in self.entries if e.id == entry_id), None)

    def entry(self, entry_id: str) -> Entry:
        """The entry with that id; an id the register does not hold raises KeyError."""
        found = self.get(entry_id)
        if found is None:
            raise KeyError(entry_id)
        return found


# -- reading -----------------------------------------------------------------------------


_TAGGED = {"invariant": ("prose", "ref")}


def _problems(exc: ValidationError) -> list[str]:
    problems = []
    for error in exc.errors(include_url=False):
        where: list[str] = []
        for part in (str(p) for p in error["loc"]):
            if where and part in _TAGGED.get(where[-1], ()):
                continue
            where.append(part)
        cause = error.get("ctx", {}).get("error")
        message = error["msg"].removeprefix("Value error, ")
        messages = (
            list(cause.problems) if isinstance(cause, RegisterError) else [message]
        )
        place = ".".join(where)
        problems.extend(f"{place}: {m}" if place else m for m in messages)
    return problems


def parse_register(data: Mapping[str, Any]) -> Register:
    """Validate a register given as plain data and return its typed model.

    Raises :class:`RegisterError` with one problem per item. A check across slots
    runs once the slots it reads are valid.
    """
    if not isinstance(data, Mapping):
        raise RegisterError(f"a register must be an object, not {type(data).__name__}")
    try:
        return Register.model_validate(dict(data))
    except ValidationError as exc:
        raise RegisterError(_problems(exc)) from exc


def load_register(path: str | Path) -> Register:
    """Read ``modelling_register.json``: the one reader of that file (W5)."""
    try:
        data = load_json(path)
    except ValueError as exc:
        raise RegisterError(f"{path}: {exc}") from exc
    return parse_register(data)
