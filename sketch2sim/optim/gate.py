"""D1.1: the two-stage convergence and plausibility gate (plan section 5, row D1.1).

The gate judges one solved HYSYS case in two stages (plan section 7.1, the
evaluation's ``gate_hidden`` and ``gate_measurable``):

* **Stage 1, hidden failures** (:func:`classify`). From the solve outcome
  (:class:`SolveOutcome`: the COM error or ``HysysSession``'s ``SessionTimeout``
  that the write, the solve or the read raised, or none) and a read snapshot
  (:class:`Snapshot`), it gives the status, one ``failure_label`` of
  :data:`FAILURE_LABELS` and the ``hidden`` block of ``gate_record.json``
  (MANIFEST_SCHEMAS.md section 6). Only these labels train the feasibility
  classifier. A failure is a label, never a value, and the gate raises nothing on a
  failed status.
* **Stage 2, measurable slacks** (:func:`measure`). The signed and the scaled slack
  of every parsed entry of the constraint catalogue (``sketch2sim.optim.constraints``),
  over the catalogue's ``Reader``. Stage 2 applies no feed scaling and reads no COM
  object: both are behind the reader. A measurable violation is a negative slack,
  never a label. At the base-case build the gate applies stage 1 only.

:func:`read_snapshot` reads what stage 1 needs, through an injected lookup
(:data:`Lookup`) and with members the COM registry lists as verified
(:data:`SNAPSHOT_MEMBERS`); :func:`live_reader` is the catalogue's ``Reader`` bound to
a live case; :func:`gate_record` and :func:`write_gate_record` give the record; and
:func:`run_gate` puts the steps together. The module starts nothing and never builds
a ``HysysSession``: the caller passes the lookup and the case's ``Solver`` object.

The feed scaling of plan section 7.1 (``results = scale(results, s)`` before
``gate_measurable``) is E1's (M2). :func:`run_gate` measures stage 2 on the snapshot as
solved, at the reference feed, unless its caller passes a ``stage2_reader`` that puts
the scaling behind the reader; which reads scale, and the basis of an outlet's
tolerance and of a duty's scale, are E1's to fix.

The renderings below are those of the gate's brief (``d_gate_brief.md`` in the
round's notes folder), approved by Haochen on 2026-11-27, every point as
recommended:

1. **The mass balance** is in mass: each stream's ``ComponentMolarFlowValue`` times a
   molecular weight per component, passed in as data. Each recycle's own mismatch
   (outlet - inlet), which ``RecycleConvergence`` already judges, is subtracted, and
   the label ``balance`` is given when |products - feeds - recycle mismatches| /
   feeds exceeds :data:`BALANCE_REL_TOL`. On probe 11's oracle that residual is
   2.07e-7, while the raw feed-against-product balance is open by 5.58e-5, all but
   that residual being the two recycles' tear mismatch (desk calculation on the
   recorded streams).
2. **One label per point**, the first of :data:`LABEL_PRECEDENCE` that applies; every
   flag stays in ``hidden``. A column that did not converge is the cause
   (``column_unconverged``) only when all its feeds read known; with an unknown feed
   it is a victim, and the unknown read gives ``sentinel``.
3. **``over_specified``**: a COM error that a write raised with E_ACCESSDENIED (HYSYS
   refused to write a value it calculates; facts file section 3, P1), or a column
   whose ``DegreesOfFreedom`` reads below 0 (a negative reading is a first
   execution). Every other COM error is ``com_error``.
4. **The pinned purity** is met when |x - pin| <= :data:`PURITY_PIN_TOL`, x being the
   ``ComponentMolarFractionValue`` of the pin's stream at its component
   (MANIFEST_SCHEMAS.md section 3, ``purity_spec_met``). With no pin there is no test.
5. **Unknown reads** give ``sentinel``, on every read the snapshot holds: the
   products, the feeds, the duties, each column's feeds and products, the recycles'
   streams, the pin, the extra reads (the completion block's ``read`` terms) and, on
   an evaluated point, every read of every catalogue entry (the rule of
   ``constraints_outlet_brief.md``, point 7). A RealVariable is known when its
   ``IsKnown`` reads True and its value is not -32767; a ``*Value`` vector, which has
   no ``IsKnown``, when its stream's ``MolarFlow.IsKnown`` reads True and no listed
   entry is -32767, whatever object word the read uses; a scalar ``*Value`` member,
   a plain number with no ``IsKnown``, when it is not -32767. Stage 2 takes its values
   from the snapshot, so it uses exactly the values stage 1 tested.
6. **The live reader** converts by member: a RealVariable is read with
   ``GetValue(unit)``; a ``*Value`` member through the closed table
   :data:`VALUE_MEMBERS`; a ratio term in its member's own unit. An unknown read is
   returned as exactly -32767 (or -32767 for each named component), never as a
   converted value, so that a caller's sentinel test holds (stated before the
   approval, in the closing message of the brief's turn).
7. **The snapshot** is a JSON object (:meth:`Snapshot.to_json`), which E1 reuses at M2.
8. **The inputs** are plain values (:class:`GateInputs`); stage 2 takes a mapping from
   entry id to a parsed constraint; the outcome is (exception, step). A
   ``SessionTimeout`` raised by the write, the solve or the read gives ``timeout``.
9. **The record** holds ``slacks`` (signed, in the slack's unit) and
   ``scaled_slacks`` keyed by entry id, both ``null`` when stage 2 did not run;
   ``hidden`` gains ``unknown``, ``degrees_of_freedom``, ``product_flow_kgmole_h`` and
   ``over_specified``; every key is present, and a value not read is ``null``
   (:data:`RECORD_KEYS`, :data:`HIDDEN_KEYS`).
10. **A slack that cannot be computed** (``ConstraintError``) is ``null``, with its
    problems in ``slack_errors``; the status and the label stay as stage 1 gave them.

Details that follow from these points, or that they leave open, and that the brief does
not state (listed in ``d_gate_handback.md`` for Haochen's confirmation):

* a value read that is not a finite number counts as unknown, like -32767;
* ``hidden.timeout`` is True only for a ``SessionTimeout``; a solver that was still
  solving gives the label ``timeout`` with ``solver_idle`` False;
* a column's flag in ``hidden.columns`` is ``CfsConverged`` and every product known
  (the task's "``CfsConverged`` together with ``IsKnown`` on its products";
  registry ``column_flowsheet.CfsConverged.get.2``);
* a feed of no mass: with mass leaving or a tear mismatch, the relative error is
  unbounded and point 1 gives ``balance``; with nothing entering, leaving or
  mismatched (0/0, which point 1 leaves undefined) the code also gives ``balance``.
  Both write ``balance_rel_error`` as ``null``, since the record holds no infinity;
* ``slack_errors`` is ``null`` when stage 2 did not run, like the two slack maps;
* ``no_product`` tests exactly ``== 0`` (plan section 7.1), so a negative product flow
  passes stage 1, as a trace does;
* :func:`run_gate`'s ``read_guard`` and ``stage2_reader`` default to none: the gate's
  own read then has no time limit, and stage 2 measures at the solved feed (s = 1),
  while plan section 7.1 orders it after the feed scaling, which is E1's.
"""

from __future__ import annotations

import contextlib
import json
import math
import numbers
import os
import tempfile
from collections.abc import Callable, Iterable, Mapping, Sequence
from contextlib import AbstractContextManager
from dataclasses import dataclass, field
from pathlib import Path
from typing import Annotated, Any, Literal, get_args

from pydantic import (
    AfterValidator,
    BaseModel,
    BeforeValidator,
    ConfigDict,
    Field,
    model_validator,
)

from .constraints import Constraint, ConstraintError, Handle, RatioTerm, Read, Reader
from .hysys import SessionTimeout

__all__ = [
    "BALANCE_REL_TOL",
    "CONVERGED",
    "DISP_E_EXCEPTION",
    "E_ACCESSDENIED",
    "FAILURE_LABELS",
    "HIDDEN_KEYS",
    "LABEL_PRECEDENCE",
    "PURITY_PIN_TOL",
    "RECORD_KEYS",
    "RECYCLE_STATES",
    "SENTINEL",
    "SNAPSHOT_MEMBERS",
    "STEPS",
    "VALUE_MEMBERS",
    "Column",
    "ColumnState",
    "GateError",
    "GateInputs",
    "Lookup",
    "Pin",
    "Product",
    "ReadRow",
    "Recycle",
    "Slacks",
    "SolveOutcome",
    "SolverState",
    "Snapshot",
    "Stage1",
    "classify",
    "com_codes",
    "gate_record",
    "is_com_error",
    "is_sentinel",
    "is_timeout",
    "live_reader",
    "measure",
    "no_product",
    "read_snapshot",
    "recycle_state",
    "run_gate",
    "write_gate_record",
]

# -- constants ---------------------------------------------------------------------------

FAILURE_LABELS: tuple[str, ...] = (
    "com_error",
    "timeout",
    "recycle_unconverged",
    "column_unconverged",
    "sentinel",
    "balance",
    "over_specified",
    "spec_not_met",
    "no_product",
)
"""The values of ``failure_label`` for hidden failures, as MANIFEST_SCHEMAS.md section 6
lists them."""

LABEL_PRECEDENCE: tuple[str, ...] = (
    "timeout",
    "com_error",
    "over_specified",
    "column_unconverged",
    "sentinel",
    "recycle_unconverged",
    "balance",
    "spec_not_met",
    "no_product",
)
"""The order in which the labels win when several checks fail (approved 2026-11-27)."""

SENTINEL = -32767.0
"""What HYSYS reads for an unsolved or unspecified value; its ``IsKnown`` is then False
(facts file section 3)."""

CONVERGED = 1
"""``RecycleConvergence`` of a closed loop (facts file section 7)."""

RECYCLE_STATES: dict[int, str] = {
    0: "Unconverged",
    1: "Converged",
    2: "Ignored",
    3: "MaxIterations",
}
"""The enumeration of ``RecycleConvergence`` (facts file section 7)."""

DISP_E_EXCEPTION = -2147352567
"""The HRESULT with which HYSYS raises its own errors; its code is then the ``scode``
of the exception information (the probe logs, for example probe 11's)."""

E_ACCESSDENIED = -2147024891
"""HYSYS's code when a write targets a value it calculates (facts file section 3, P1)."""

BALANCE_REL_TOL = 1e-4
"""The mass balance's relative threshold, after the recycles' mismatches: a set value,
about 500 times the 2.07e-7 left on probe 11's oracle (approved 2026-11-27)."""

PURITY_PIN_TOL = 1e-4
"""The pinned purity's absolute tolerance, in mole fraction (MANIFEST_SCHEMAS.md
section 3, ``purity_spec_met``)."""

STEPS: tuple[str, ...] = ("write", "solve", "read")
"""The steps that can raise the error of a :class:`SolveOutcome`."""

VALUE_MEMBERS: dict[str, tuple[str, dict[str, float]]] = {
    "ComponentMolarFlowValue": ("vector", {"kgmole/h": 3600.0}),
    "ComponentMolarFractionValue": ("vector", {"mol fraction": 1.0}),
    "DutyValue": ("scalar", {"kW": 1.0}),
}
"""The closed table of the ``*Value`` members the gate reads (approved 2026-11-27): each
member's shape and the factor from the member's own unit to the one unit a read may
name (registry: ``ComponentMolarFlowValue`` in kgmole/s, ``DutyValue`` in kW). Any
other ``*Value`` member or unit is refused, not guessed."""

SNAPSHOT_MEMBERS: tuple[tuple[str, str, str], ...] = (
    ("solver", "IsSolving", "get"),
    ("column_flowsheet", "CfsConverged", "get"),
    ("column_flowsheet", "DegreesOfFreedom", "get"),
    ("column_flowsheet", "SolvingStatus", "get"),
    ("recycle", "RecycleConvergence", "get"),
    ("material_stream", "MolarFlow", "get"),
    ("material_stream", "ComponentMolarFlowValue", "get"),
    ("material_stream", "ComponentMolarFractionValue", "get"),
    ("energy_stream", "HeatFlow.GetValue", "call"),
    ("real_variable", "IsKnown", "get"),
    ("real_variable", "GetValue", "call"),
)
"""The COM members the snapshot itself uses, as (object kind, member, access) of the
registry ``hysys_com_facts.json``; each is verified there. A catalogue read or an extra
read adds its own member, which this module does not check against the registry: a
catalogue read's member is the variables part's to check (C3's rules pass,
MANIFEST_SCHEMAS.md section 3; not built at M1), and an extra read's member (the
completion block's ``read`` terms, which D0 writes into ``d0_record.json``) is checked
by no module at M1. ``d_gate_handback.md`` lists cs4's with their registry status."""

RECORD_KEYS: tuple[str, ...] = (
    "status",
    "failure_label",
    "hidden",
    "slacks",
    "scaled_slacks",
    "slack_errors",
    "plausibility_flags",
)
"""The keys of ``gate_record.json``, in order."""

HIDDEN_KEYS: tuple[str, ...] = (
    "solver_idle",
    "sentinels",
    "unknown",
    "columns",
    "degrees_of_freedom",
    "recycles",
    "balance_rel_error",
    "purity_spec_met",
    "product_flow_kgmole_h",
    "over_specified",
    "com_error",
    "timeout",
)
"""The keys of the record's ``hidden`` block, in order."""

Lookup = Callable[[str, str], Any]
"""What the caller passes to reach a COM object: ``lookup(object, name)``. The gate
asks with the object words ``stream``, ``energy_stream``, ``column_flowsheet`` (the
column's ``ColumnFlowsheet``) and ``recycle``, and with each catalogue read's or extra
read's own ``object`` (``operation`` for a unit, as in the completion block's terms).
``stream`` names the main flowsheet's material stream of that name, as D0's handle
table holds it, never a column-internal copy (``ColumnFlowsheet.MaterialStreams``):
for the gate's own reads, the extra reads and the catalogue reads alike. Name
resolution is the caller's (session B's read side); a name it cannot resolve should
raise its own error, not a COM error, which the gate would take for the case's."""


class GateError(ValueError):
    """An input or a read the gate refuses: the message says which and why. The pydantic
    models of this module raise pydantic's ``ValidationError`` (a ValueError too)."""


# -- the solve outcome: a timeout or a COM error --------------------------------------


def is_timeout(error: BaseException | None) -> bool:
    """Whether ``error`` is ``HysysSession``'s timeout: a call outlasted its deadline,
    and the session killed its own HYSYS (plan rule B7)."""
    return isinstance(error, SessionTimeout)


def _integer(value: Any) -> int | None:
    if isinstance(value, bool) or not isinstance(value, numbers.Integral):
        return None
    return int(value)


def com_codes(error: BaseException | None) -> tuple[int, int | None] | None:
    """The HRESULT of a COM error and, when HYSYS wrapped its own code in
    :data:`DISP_E_EXCEPTION`, that code (the ``scode``, the sixth item of the exception
    information); None when ``error`` is not a COM error.

    A COM error is an exception that carries an integer ``hresult``, as pywin32's
    ``pywintypes.com_error`` does.
    """
    if not isinstance(error, BaseException):
        return None
    hresult = _integer(getattr(error, "hresult", None))
    if hresult is None:
        return None
    scode = None
    info = getattr(error, "excepinfo", None)
    if hresult == DISP_E_EXCEPTION and isinstance(info, tuple) and len(info) >= 6:
        scode = _integer(info[5])
    return hresult, scode


def is_com_error(error: BaseException | None) -> bool:
    """Whether ``error`` is a COM error (:func:`com_codes`)."""
    return com_codes(error) is not None


@dataclass(frozen=True)
class SolveOutcome:
    """How the solve ended: no error, or the error that ``step`` raised (``write``,
    ``solve`` or ``read``; :data:`STEPS`). The step matters for ``over_specified``:
    E_ACCESSDENIED from a write is a refused write, while a read can raise the same
    code (probe 8's log, ``SpecifiedStage`` before the binding)."""

    error: BaseException | None = None
    step: str | None = None

    def __post_init__(self) -> None:
        if self.error is None:
            if self.step is not None:
                raise GateError(
                    f"step {self.step!r} names where an error was raised, but there is "
                    "no error"
                )
            return
        if not isinstance(self.error, BaseException):
            raise GateError(
                f"the error must be an exception, not {type(self.error).__name__}"
            )
        if self.step not in STEPS:
            raise GateError(
                f"the step that raised must be one of {', '.join(STEPS)}, not "
                f"{self.step!r}"
            )


# -- the checks whose test the documents fix --------------------------------------------


def is_sentinel(value: Any) -> bool:
    """Whether a value read is HYSYS's sentinel for an unknown value, -32767."""
    if isinstance(value, bool) or not isinstance(value, numbers.Real):
        return False
    return float(value) == SENTINEL


def recycle_state(code: Any) -> str:
    """The name of a ``RecycleConvergence`` code; a code outside the enumeration is
    named by its value."""
    number = _integer(code)
    if number is not None and number in RECYCLE_STATES:
        return RECYCLE_STATES[number]
    return f"code {code!r}"


def no_product(product_flow: float) -> bool:
    """Whether a converged point has no product flow: the flow reads exactly zero (plan
    section 7.1, the evaluation: ``product_rate(results) == 0``; rule B1). A trace is a
    flow."""
    return product_flow == 0.0


# -- the inputs -----------------------------------------------------------------------------


def _not_blank(value: str) -> str:
    if not value.strip():
        raise ValueError("must not be blank")
    return value


def _distinct(values: tuple[str, ...]) -> tuple[str, ...]:
    repeated = sorted({v for v in values if values.count(v) > 1})
    if repeated:
        raise ValueError(f"names {', '.join(repeated)} more than once")
    return values


def _not_empty(values: tuple[Any, ...]) -> tuple[Any, ...]:
    if not values:
        raise ValueError("must name at least one")
    return values


def _positive_finite(value: float) -> float:
    if not (math.isfinite(value) and value > 0):
        raise ValueError(f"must be a finite number above 0, not {value!r}")
    return value


def _list_or_tuple(value: Any) -> Any:
    """Only a list or a tuple: an order taken from a set or a generator would depend on
    the hash seed or be spent (the rule of ``constraints.Components``)."""
    if not isinstance(value, (list, tuple)):
        raise ValueError(
            f"must be a list or a tuple, whose order is kept, not {type(value).__name__}"
        )
    return value


Name = Annotated[str, AfterValidator(_not_blank)]
"""A name as HYSYS stores it: a string that is not blank."""

# strict=False on the container only: a JSON list becomes a tuple, and every item must
# still be of its own type; a set or a generator is refused before that.
Names = Annotated[
    tuple[Name, ...],
    BeforeValidator(_list_or_tuple),
    Field(strict=False),
    AfterValidator(_distinct),
]
"""Names, none twice, in their given order; may be empty."""

SomeNames = Annotated[Names, AfterValidator(_not_empty)]
"""Names, none twice, at least one."""


class _Strict(BaseModel):
    """Strict slots: no unknown key, no coercion, finite numbers, immutable."""

    model_config = ConfigDict(
        extra="forbid", strict=True, frozen=True, allow_inf_nan=False
    )


class Column(_Strict):
    """A column: the name of its operation, and its feed and product streams on the
    main flowsheet."""

    name: Name
    feeds: SomeNames
    products: SomeNames


class Recycle(_Strict):
    """A recycle: its name, the stream it takes in (``inlet``, its ``FeedStream``) and
    the stream it puts out (``outlet``, its ``ProductStream``, the tear estimate)."""

    name: Name
    inlet: Name
    outlet: Name

    @model_validator(mode="after")
    def _two_streams(self) -> Recycle:
        if self.inlet == self.outlet:
            raise ValueError(f"inlet and outlet are both {self.inlet!r}")
        return self


class Product(_Strict):
    """The product: its stream and the product component."""

    stream: Name
    component: Name


class Pin(_Strict):
    """The purity pin: the stream, the component and the pinned mole fraction."""

    stream: Name
    component: Name
    value: float

    @model_validator(mode="after")
    def _fraction(self) -> Pin:
        if not 0 < self.value < 1:
            raise ValueError(
                f"value must lie strictly between 0 and 1, not {self.value!r}"
            )
        return self


class GateInputs(_Strict):
    """What the gate is given, as plain values, with the names as HYSYS stores them
    (approved 2026-11-27; no model of the manifest or of ``variables.json`` exists in
    this round).

    ``feeds`` and ``products`` are the streams that enter and leave the flowsheet: the
    mass balance's terms. ``extra_reads`` are reads whose sentinels stage 1 also tests,
    such as the completion block's ``read`` terms at the base-case build.
    """

    columns: Annotated[
        tuple[Column, ...], BeforeValidator(_list_or_tuple), Field(strict=False)
    ] = ()
    recycles: Annotated[
        tuple[Recycle, ...], BeforeValidator(_list_or_tuple), Field(strict=False)
    ] = ()
    feeds: SomeNames
    products: SomeNames
    energy_streams: Names = ()
    product: Product
    pin: Pin | None = None
    component_order: SomeNames
    molecular_weights: dict[Name, Annotated[float, AfterValidator(_positive_finite)]]
    extra_reads: Annotated[
        tuple[Read, ...], BeforeValidator(_list_or_tuple), Field(strict=False)
    ] = ()

    @model_validator(mode="after")
    def _consistent(self) -> GateInputs:
        problems = []
        for what, names in (
            ("column", [c.name for c in self.columns]),
            ("recycle", [r.name for r in self.recycles]),
        ):
            repeated = sorted({n for n in names if names.count(n) > 1})
            if repeated:
                problems.append(f"{what} names {', '.join(repeated)} more than once")
        both = sorted(set(self.feeds) & set(self.products))
        if both:
            problems.append(f"{', '.join(both)} cannot be both a feed and a product")
        boundary = set(self.feeds) | set(self.products)
        for recycle in self.recycles:
            for stream in (recycle.inlet, recycle.outlet):
                if stream in boundary:
                    problems.append(
                        f"recycle {recycle.name}: {stream!r} is a feed or a product of "
                        "the flowsheet, not a tear stream"
                    )
        # a stream has one destination and one source; one recycle's outlet may still
        # be another's inlet (two recycles in series)
        for what, streams in (
            ("inlet", [r.inlet for r in self.recycles]),
            ("outlet", [r.outlet for r in self.recycles]),
        ):
            repeated = sorted({s for s in streams if streams.count(s) > 1})
            if repeated:
                problems.append(
                    f"{', '.join(repeated)} is the {what} of more than one recycle"
                )
        if self.product.stream not in self.products:
            problems.append(
                f"the product stream {self.product.stream!r} is not among the products"
            )
        components = set(self.component_order)
        for what, component in (
            ("product", self.product.component),
            ("pin", self.pin.component if self.pin else None),
        ):
            if component is not None and component not in components:
                problems.append(
                    f"the {what} component {component!r} is not in the component order"
                )
        missing = [c for c in self.component_order if c not in self.molecular_weights]
        if missing:
            problems.append(f"no molecular weight for {', '.join(missing)}")
        extra = sorted(set(self.molecular_weights) - components)
        if extra:
            problems.append(
                f"molecular weights for {', '.join(extra)}, which the component order "
                "does not name"
            )
        if problems:
            raise ValueError("; ".join(problems))
        return self


# -- the reads -------------------------------------------------------------------------------


def _label(handle: Handle | ReadRow) -> str:
    return f"{handle.object} {handle.name!r}, member {handle.member}"


def _key(handle: Handle | ReadRow) -> tuple[Any, ...]:
    """What identifies a read: its slots without the note. A ratio term has no unit."""
    return (
        handle.object,
        handle.name,
        handle.member,
        getattr(handle, "unit", None),
        handle.components,
    )


def _known_read(stream: str) -> Read:
    """The read that tells whether a stream is solved: its ``MolarFlow``."""
    return Read(object="stream", name=stream, member="MolarFlow", unit="kgmole/h")


def _flows_read(stream: str, component_order: Sequence[str]) -> Read:
    """A stream's component flows, for the mass balance and the product flow."""
    return Read(
        object="stream",
        name=stream,
        member="ComponentMolarFlowValue",
        unit="kgmole/h",
        components=tuple(component_order),
    )


def _duty_read(energy_stream: str) -> Read:
    return Read(
        object="energy_stream", name=energy_stream, member="HeatFlow", unit="kW"
    )


def _pin_read(pin: Pin) -> Read:
    return Read(
        object="stream",
        name=pin.stream,
        member="ComponentMolarFractionValue",
        unit="mol fraction",
        components=(pin.component,),
    )


@dataclass(frozen=True)
class _Value:
    known: bool
    value: float | dict[str, float] | None


_UNKNOWN = _Value(known=False, value=None)


def _flag(value: Any) -> bool:
    if isinstance(value, bool):
        return value
    number = _integer(value)
    if number in (0, 1):
        return bool(number)
    raise GateError(f"expected a COM boolean, read {value!r}")


def _real(value: Any, label: str) -> float | None:
    """A number read, or None when it is not finite (counted as unknown)."""
    if isinstance(value, bool) or not isinstance(value, numbers.Real):
        raise GateError(f"{label}: the read is not a number ({value!r})")
    number = float(value)
    return number if math.isfinite(number) else None


def _count(value: Any, label: str) -> int:
    number = _integer(value)
    if number is None and isinstance(value, float) and value.is_integer():
        number = int(value)
    if number is None:
        raise GateError(f"{label}: expected a whole number, read {value!r}")
    return number


def _read_variable(handle: Handle, obj: Any) -> _Value:
    label = _label(handle)
    if isinstance(handle, RatioTerm) or handle.components is not None:
        raise GateError(
            f"{label}: a read that names components reads a *Value vector "
            f"({', '.join(m for m, (s, _) in VALUE_MEMBERS.items() if s == 'vector')}), "
            "not a RealVariable"
        )
    variable = getattr(obj, handle.member)
    if not _flag(variable.IsKnown):
        return _UNKNOWN
    value = _real(variable.GetValue(handle.unit), label)
    if value is None or is_sentinel(value):
        return _UNKNOWN
    return _Value(known=True, value=value)


def _read_value_member(
    handle: Handle, obj: Any, component_order: tuple[str, ...]
) -> _Value:
    label = _label(handle)
    entry = VALUE_MEMBERS.get(handle.member)
    if entry is None:
        raise GateError(
            f"{label}: no conversion is known for {handle.member}; the gate reads only "
            f"{', '.join(VALUE_MEMBERS)} of the *Value members"
        )
    shape, units = entry
    if isinstance(handle, RatioTerm):
        factor = 1.0  # a ratio term stays in its member's own unit: the units cancel
    else:
        factor = units.get(handle.unit)
        if factor is None:
            raise GateError(
                f"{label}: {handle.member} is read in {' or '.join(units)}, not "
                f"{handle.unit!r}"
            )
    if shape == "scalar":
        if handle.components is not None:
            raise GateError(f"{label}: {handle.member} is not indexed by component")
        raw = _real(getattr(obj, handle.member), label)
        if raw is None or is_sentinel(raw):
            return _UNKNOWN
        return _Value(known=True, value=raw * factor)
    if handle.components is None:
        raise GateError(f"{label}: a read of {handle.member} names its components")
    absent = [c for c in handle.components if c not in component_order]
    if absent:
        raise GateError(
            f"{label}: {', '.join(absent)} not in the component order "
            f"({', '.join(component_order)})"
        )
    # both vector members are a material stream's (registry): its MolarFlow tells
    # whether it is solved, whatever object word the read uses
    molar_flow = getattr(obj, "MolarFlow", None)
    if molar_flow is None:
        raise GateError(
            f"{label}: {handle.member} is read on a material stream, which has "
            "MolarFlow; this object has none"
        )
    if not _flag(molar_flow.IsKnown):
        return _UNKNOWN
    vector = getattr(obj, handle.member)
    if isinstance(vector, (str, bytes)) or not isinstance(vector, Iterable):
        raise GateError(f"{label}: {handle.member} did not read as a vector")
    items = tuple(vector)
    if len(items) != len(component_order):
        raise GateError(
            f"{label}: {handle.member} has {len(items)} entries, the component order "
            f"{len(component_order)}"
        )
    values: dict[str, float] = {}
    for component in handle.components:
        raw = _real(
            items[component_order.index(component)], f"{label}, component {component}"
        )
        if raw is None or is_sentinel(raw):
            return _UNKNOWN
        values[component] = raw * factor
    return _Value(known=True, value=values)


def _read(handle: Handle, lookup: Lookup, component_order: tuple[str, ...]) -> _Value:
    if not isinstance(handle, (Read, RatioTerm)):
        raise GateError(
            f"a read is a constraints.Read or RatioTerm, not {type(handle).__name__}"
        )
    obj = lookup(handle.object, handle.name)
    if handle.member.endswith("Value"):
        return _read_value_member(handle, obj, component_order)
    return _read_variable(handle, obj)


def _order(component_order: Sequence[str]) -> tuple[str, ...]:
    if not isinstance(component_order, (list, tuple)):
        raise GateError(
            "the component order is a list or a tuple, whose order is kept, not "
            f"{type(component_order).__name__}"
        )
    order = tuple(component_order)
    if (
        not order
        or not all(isinstance(c, str) and c.strip() for c in order)
        or len(set(order)) != len(order)
    ):
        raise GateError(
            "the component order names each component once, as the fluid package "
            f"stores them, not {component_order!r}"
        )
    return order


def live_reader(lookup: Lookup, component_order: Sequence[str]) -> Reader:
    """The catalogue's ``Reader`` bound to a live case (approved 2026-11-27).

    ``lookup(object, name)`` returns the COM object; ``component_order`` is the fluid
    package's order of the components (``Components.Names``), which indexes the
    ``*Value`` vectors. A RealVariable member is read with ``GetValue(read.unit)``, a
    ``*Value`` member through :data:`VALUE_MEMBERS`, and a ratio term in its member's
    own unit. An unknown read is returned as exactly :data:`SENTINEL`, or as SENTINEL
    for each named component: never as a converted value. A member or unit the table
    does not hold raises :class:`GateError`; a COM error passes through.

    The caller tests what this reader returns for the sentinel (as C3.1 does): the
    catalogue would take -32767 for a number. Stage 2 is therefore not run over this
    reader but over :meth:`Snapshot.reader`, whose values stage 1 has tested.
    """
    order = _order(component_order)

    def reader(handle: Handle) -> float | dict[str, float]:
        result = _read(handle, lookup, order)
        if result.known:
            return result.value
        if handle.components is None:
            return SENTINEL
        return {component: SENTINEL for component in handle.components}

    return reader


# -- the snapshot ----------------------------------------------------------------------------


class ReadRow(_Strict):
    """One read of the snapshot: the read's slots (a ratio term has no ``unit``), whether
    it is known, and its value in the read's unit (``null`` when it is not known)."""

    object: Name
    name: Name
    member: Name
    unit: Name | None = None
    components: SomeNames | None = None
    known: bool
    value: float | dict[str, float] | None = None

    @model_validator(mode="before")
    @classmethod
    def _value_in_component_order(cls, data: Any) -> Any:
        """A JSON object's members have no order (RFC 8259): a value that names exactly
        the row's components, each once, is put back in their order."""
        if isinstance(data, Mapping):
            value, components = data.get("value"), data.get("components")
            if (
                isinstance(value, Mapping)
                and isinstance(components, (list, tuple))
                and all(isinstance(c, str) for c in components)
                and len(set(components)) == len(components) == len(value)
                and set(value) == set(components)
            ):
                data = {**data, "value": {c: value[c] for c in components}}
        return data

    @model_validator(mode="after")
    def _consistent(self) -> ReadRow:
        if self.unit is None and self.components is None:
            raise ValueError(
                "a row with no unit is a ratio term, which names components"
            )
        if not self.known:
            if self.value is not None:
                raise ValueError("an unknown read has no value")
            return self
        if self.components is None:
            if not isinstance(self.value, float):
                raise ValueError("a known read without components holds a number")
            values = [self.value]
        elif not isinstance(self.value, dict) or tuple(self.value) != self.components:
            raise ValueError(
                "a known read with components holds one value for each named "
                "component and no other"
            )
        else:
            values = list(self.value.values())
        if any(is_sentinel(v) for v in values):
            raise ValueError(
                "a known read cannot hold -32767, the sentinel of an unknown value"
            )
        return self

    @classmethod
    def of(cls, handle: Handle, result: _Value) -> ReadRow:
        return cls(
            object=handle.object,
            name=handle.name,
            member=handle.member,
            unit=getattr(handle, "unit", None),
            components=handle.components,
            known=result.known,
            value=result.value,
        )

    def handle(self) -> Handle:
        """The read this row answers: a ``Read``, or a ``RatioTerm`` when it has no unit."""
        if self.unit is None:
            return RatioTerm(
                object=self.object,
                name=self.name,
                member=self.member,
                components=self.components,
            )
        return Read(
            object=self.object,
            name=self.name,
            member=self.member,
            unit=self.unit,
            components=self.components,
        )

    def to_json(self) -> dict[str, Any]:
        out: dict[str, Any] = {
            "object": self.object,
            "name": self.name,
            "member": self.member,
        }
        if self.unit is not None:
            out["unit"] = self.unit
        if self.components is not None:
            out["components"] = list(self.components)
        out["known"] = self.known
        out["value"] = dict(self.value) if isinstance(self.value, dict) else self.value
        return out


class SolverState(_Strict):
    """Whether the solver, and each column, was still solving when the case was read."""

    is_solving: bool
    columns_solving: dict[Name, bool] = {}


class ColumnState(_Strict):
    """A column's ``CfsConverged`` and ``DegreesOfFreedom``."""

    converged: bool
    degrees_of_freedom: int


class Snapshot(_Strict):
    """What stage 1 reads from a solved case (approved 2026-11-27; E1 reuses it at M2).

    ``reads`` holds every stream test, every duty and every slack read as one row each,
    so one list holds every value stage 1 tested; :meth:`reader` serves stage 2 from it.
    """

    solver: SolverState
    columns: dict[Name, ColumnState] = {}
    recycles: dict[Name, int] = {}
    reads: Annotated[tuple[ReadRow, ...], Field(strict=False)] = ()

    @model_validator(mode="after")
    def _consistent(self) -> Snapshot:
        problems = []
        keys = [_key(row) for row in self.reads]
        twice = sorted(
            {_label(r) for r, k in zip(self.reads, keys) if keys.count(k) > 1}
        )
        if twice:
            problems.append(f"more than one row for {'; '.join(twice)}")
        if set(self.solver.columns_solving) != set(self.columns):
            problems.append(
                "solver.columns_solving and columns must name the same columns "
                f"({sorted(self.solver.columns_solving)} against {sorted(self.columns)})"
            )
        if problems:
            raise ValueError("; ".join(problems))
        return self

    def to_json(self) -> dict[str, Any]:
        """The snapshot as a JSON object."""
        return {
            "solver": {
                "is_solving": self.solver.is_solving,
                "columns_solving": dict(self.solver.columns_solving),
            },
            "columns": {
                name: {
                    "converged": state.converged,
                    "degrees_of_freedom": state.degrees_of_freedom,
                }
                for name, state in self.columns.items()
            },
            "recycles": dict(self.recycles),
            "reads": [row.to_json() for row in self.reads],
        }

    @classmethod
    def from_json(cls, data: Mapping[str, Any]) -> Snapshot:
        """A snapshot from its JSON object; raises pydantic's ``ValidationError``."""
        return cls.model_validate(data)

    def find(self, handle: Handle) -> ReadRow | None:
        """The row that answers ``handle``, or None."""
        key = _key(handle)
        for row in self.reads:
            if _key(row) == key:
                return row
        return None

    def reader(self) -> Reader:
        """The catalogue's ``Reader`` over this snapshot, for stage 2: it returns the value
        stage 1 tested, and raises :class:`GateError` for a read the snapshot does not
        hold or holds as unknown, so that no slack is computed from an unknown value."""
        rows = {_key(row): row for row in self.reads}

        def reader(handle: Handle) -> float | dict[str, float]:
            row = rows.get(_key(handle))
            if row is None:
                raise GateError(f"{_label(handle)}: the snapshot holds no such read")
            if not row.known:
                raise GateError(
                    f"{_label(handle)}: unknown in the snapshot (stage 1's label "
                    "sentinel)"
                )
            return dict(row.value) if isinstance(row.value, dict) else row.value

        return reader


def _snapshot_handles(inputs: GateInputs, reads: Iterable[Handle]) -> list[Handle]:
    """Every read of the snapshot, each once, in a fixed order."""
    order = inputs.component_order
    handles: list[Handle] = []
    for column in inputs.columns:
        handles += [_known_read(s) for s in (*column.feeds, *column.products)]
    for stream in (*inputs.feeds, *inputs.products):
        handles += [_known_read(stream), _flows_read(stream, order)]
    for recycle in inputs.recycles:
        for stream in (recycle.inlet, recycle.outlet):
            handles += [_known_read(stream), _flows_read(stream, order)]
    handles += [_duty_read(e) for e in inputs.energy_streams]
    if inputs.pin is not None:
        handles += [_known_read(inputs.pin.stream), _pin_read(inputs.pin)]
    handles += list(inputs.extra_reads)
    for handle in reads:
        if not isinstance(handle, (Read, RatioTerm)):
            raise GateError(
                "a read is a constraints.Read or RatioTerm, not "
                f"{type(handle).__name__}"
            )
        handles.append(handle)
    unique: dict[tuple[Any, ...], Handle] = {}
    for handle in handles:
        unique.setdefault(_key(handle), handle)
    return list(unique.values())


def read_snapshot(
    lookup: Lookup,
    solver: Any,
    inputs: GateInputs,
    reads: Iterable[Handle] = (),
) -> Snapshot:
    """Read what stage 1 needs from the solved case (approved 2026-11-27).

    ``solver`` is the case's ``Solver`` object; ``lookup`` reaches every other object
    (:data:`Lookup`). Per column ``CfsConverged``, ``DegreesOfFreedom`` and
    ``SolvingStatus``; per recycle ``RecycleConvergence``; then one row per read: each
    column's feeds and products, the flowsheet's feeds and products and the recycles'
    streams (``MolarFlow`` and the component flows), the duties, the pin, the extra
    reads of ``inputs`` and ``reads`` (on an evaluated point, the catalogue entries'
    ``reads()``). The members are those of :data:`SNAPSHOT_MEMBERS` and the members the
    reads name. A COM error passes through: the caller gives it to the gate as the
    outcome of the step ``read`` (:func:`run_gate` does).
    """
    if not isinstance(inputs, GateInputs):
        raise GateError(f"inputs must be GateInputs, not {type(inputs).__name__}")
    order = inputs.component_order
    handles = _snapshot_handles(inputs, reads)
    is_solving = _flag(solver.IsSolving)
    columns: dict[str, ColumnState] = {}
    columns_solving: dict[str, bool] = {}
    for column in inputs.columns:
        flowsheet = lookup("column_flowsheet", column.name)
        columns[column.name] = ColumnState(
            converged=_flag(flowsheet.CfsConverged),
            degrees_of_freedom=_count(
                flowsheet.DegreesOfFreedom, f"column {column.name!r}, DegreesOfFreedom"
            ),
        )
        columns_solving[column.name] = _flag(flowsheet.SolvingStatus)
    recycles = {
        recycle.name: _count(
            lookup("recycle", recycle.name).RecycleConvergence,
            f"recycle {recycle.name!r}, RecycleConvergence",
        )
        for recycle in inputs.recycles
    }
    rows = tuple(ReadRow.of(h, _read(h, lookup, order)) for h in handles)
    return Snapshot(
        solver=SolverState(is_solving=is_solving, columns_solving=columns_solving),
        columns=columns,
        recycles=recycles,
        reads=rows,
    )


# -- stage 1 ---------------------------------------------------------------------------------


@dataclass(frozen=True)
class Stage1:
    """Stage 1's result: ``ok`` or ``failed``, the label, and the ``hidden`` block."""

    status: Literal["ok", "failed"]
    failure_label: str | None
    hidden: dict[str, Any] = field(default_factory=dict)

    @property
    def ok(self) -> bool:
        return self.status == "ok"


def _message(error: BaseException) -> str:
    return str(error) or type(error).__name__


def _rows(snapshot: Snapshot) -> Callable[[Handle], ReadRow]:
    index = {_key(row): row for row in snapshot.reads}

    def row_of(handle: Handle) -> ReadRow:
        row = index.get(_key(handle))
        if row is None:
            raise GateError(
                f"{_label(handle)}: not in the snapshot; read the snapshot with "
                "read_snapshot for these inputs"
            )
        return row

    return row_of


def _mass(row: ReadRow, inputs: GateInputs) -> float | None:
    """A stream's mass flow in kg/h from its component flows, or None when unknown."""
    if not row.known:
        return None
    weights = inputs.molecular_weights
    return math.fsum(weights[c] * row.value[c] for c in inputs.component_order)


def _balance(
    row_of: Callable[[Handle], ReadRow], inputs: GateInputs
) -> tuple[float | None, bool]:
    """The tested relative error of the mass balance and whether it is open."""
    order = inputs.component_order

    def mass(stream: str) -> float | None:
        return _mass(row_of(_flows_read(stream, order)), inputs)

    feeds = [mass(s) for s in inputs.feeds]
    products = [mass(s) for s in inputs.products]
    tears = [(mass(r.inlet), mass(r.outlet)) for r in inputs.recycles]
    if None in feeds or None in products or any(None in t for t in tears):
        return None, False  # an unknown stream: its read gives the label sentinel
    feed_mass = math.fsum(feeds)
    if not feed_mass > 0:
        return None, True  # nothing enters: the balance cannot close
    residual = math.fsum(
        [
            *products,
            *(-f for f in feeds),
            *(i for i, _ in tears),
            *(-o for _, o in tears),
        ]
    )
    error = abs(residual) / feed_mass
    return error, error > BALANCE_REL_TOL


def _empty_hidden(inputs: GateInputs) -> dict[str, Any]:
    return {
        "solver_idle": None,
        "sentinels": None,
        "unknown": None,
        "columns": {c.name: None for c in inputs.columns},
        "degrees_of_freedom": {c.name: None for c in inputs.columns},
        "recycles": {r.name: None for r in inputs.recycles},
        "balance_rel_error": None,
        "purity_spec_met": None,
        "product_flow_kgmole_h": None,
        "over_specified": None,
        "com_error": None,
        "timeout": False,
    }


def _judge(snapshot: Snapshot, inputs: GateInputs, hidden: dict, labels: set) -> None:
    """Fill ``hidden`` from the snapshot and add every label that applies."""
    row_of = _rows(snapshot)
    order = inputs.component_order

    solving = snapshot.solver.columns_solving
    for column in inputs.columns:
        # a reading that was not taken is not False: refuse, as for every other part
        if column.name not in snapshot.columns or column.name not in solving:
            raise GateError(f"column {column.name!r}: not in the snapshot")
    hidden["solver_idle"] = not snapshot.solver.is_solving and not any(
        solving[c.name] for c in inputs.columns
    )
    if not hidden["solver_idle"]:
        labels.add("timeout")

    negative_dof = False
    for column in inputs.columns:
        state = snapshot.columns[column.name]
        products_known = all(row_of(_known_read(s)).known for s in column.products)
        feeds_known = all(row_of(_known_read(s)).known for s in column.feeds)
        converged = state.converged and products_known
        hidden["columns"][column.name] = converged
        hidden["degrees_of_freedom"][column.name] = state.degrees_of_freedom
        if state.degrees_of_freedom < 0:
            negative_dof = True
            labels.add("over_specified")
        if not converged and feeds_known:
            labels.add("column_unconverged")
    if hidden["over_specified"] is None:  # True already after a refused write
        hidden["over_specified"] = negative_dof

    unknown: list[dict[str, str]] = []
    for row in snapshot.reads:
        item = {"object": row.object, "name": row.name, "member": row.member}
        if not row.known and item not in unknown:
            unknown.append(item)
    hidden["unknown"] = unknown
    hidden["sentinels"] = len(unknown)
    if unknown:
        labels.add("sentinel")

    for recycle in inputs.recycles:
        if recycle.name not in snapshot.recycles:
            raise GateError(f"recycle {recycle.name!r}: not in the snapshot")
        code = snapshot.recycles[recycle.name]
        hidden["recycles"][recycle.name] = recycle_state(code)
        if code != CONVERGED:
            labels.add("recycle_unconverged")

    error, open_ = _balance(row_of, inputs)
    hidden["balance_rel_error"] = error
    if open_:
        labels.add("balance")

    if inputs.pin is not None:
        row = row_of(_pin_read(inputs.pin))
        if row.known:
            fraction = row.value[inputs.pin.component]
            met = abs(fraction - inputs.pin.value) <= PURITY_PIN_TOL
            hidden["purity_spec_met"] = met
            if not met:
                labels.add("spec_not_met")

    row = row_of(_flows_read(inputs.product.stream, order))
    if row.known:
        flow = row.value[inputs.product.component]
        hidden["product_flow_kgmole_h"] = flow
        if no_product(flow):
            labels.add("no_product")


def classify(
    outcome: SolveOutcome | None, snapshot: Snapshot | None, inputs: GateInputs
) -> Stage1:
    """Stage 1: the status, the label and the ``hidden`` block (approved 2026-11-27).

    After a COM error or a timeout the classifier needs no snapshot; a snapshot given
    with an error adds its flags to ``hidden``. A solve that raised nothing needs one.
    An error that is neither ``HysysSession``'s ``SessionTimeout`` nor a COM error is no
    solve outcome: it is raised again (every other ``SessionError`` is the run's error
    exit, A9b). The label is the first of :data:`LABEL_PRECEDENCE` that applies.
    """
    if not isinstance(inputs, GateInputs):
        raise GateError(f"inputs must be GateInputs, not {type(inputs).__name__}")
    outcome = outcome if outcome is not None else SolveOutcome()
    if not isinstance(outcome, SolveOutcome):
        raise GateError(f"outcome must be a SolveOutcome, not {type(outcome).__name__}")
    if snapshot is not None and not isinstance(snapshot, Snapshot):
        raise GateError(f"snapshot must be a Snapshot, not {type(snapshot).__name__}")
    hidden = _empty_hidden(inputs)
    labels: set[str] = set()
    error = outcome.error
    if error is not None:
        if is_timeout(error):
            hidden["timeout"] = True
            labels.add("timeout")
        elif is_com_error(error):
            hresult, scode = com_codes(error)
            hidden["com_error"] = {
                "hresult": hresult,
                "scode": scode,
                "message": _message(error),
                "step": outcome.step,
            }
            if outcome.step == "write" and E_ACCESSDENIED in (hresult, scode):
                hidden["over_specified"] = True
                labels.add("over_specified")
            else:
                labels.add("com_error")
        else:
            raise error
    elif snapshot is None:
        raise GateError("a solve that raised nothing is judged on a read snapshot")
    if snapshot is not None:
        _judge(snapshot, inputs, hidden, labels)
    label = next((name for name in LABEL_PRECEDENCE if name in labels), None)
    return Stage1(
        status="ok" if label is None else "failed", failure_label=label, hidden=hidden
    )


# -- stage 2: the measurable slacks -----------------------------------------------------

_CONSTRAINT_MODELS: tuple[type, ...] = get_args(Constraint)


@dataclass(frozen=True)
class Slacks:
    """Stage 2's result, by entry id: the signed slack in the slack's unit, which is zero
    or positive when the constraint is met, and the scaled slack, the signed slack
    divided by the entry's ``slack_scale.value`` (plan section 7.1, scale discipline). A
    slack that cannot be computed is None in both, and ``errors`` holds its problems."""

    signed: dict[str, float | None]
    scaled: dict[str, float | None]
    errors: dict[str, list[str]] = field(default_factory=dict)


def _checked_constraints(constraints: Mapping[str, Any]) -> dict[str, Constraint]:
    if not isinstance(constraints, Mapping):
        raise GateError(
            "stage 2 takes a mapping from entry id to a parsed constraint, not "
            f"{type(constraints).__name__}"
        )
    problems = []
    for entry_id, constraint in constraints.items():
        if not isinstance(entry_id, str) or not entry_id.strip():
            problems.append(f"an entry id must be a non-blank string, not {entry_id!r}")
        elif not isinstance(constraint, _CONSTRAINT_MODELS):
            problems.append(
                f"{entry_id}: not a parsed constraint ({type(constraint).__name__}); "
                "parse the entry with constraints.parse_constraint"
            )
    if problems:
        raise GateError("; ".join(problems))
    return dict(constraints)


def measure(constraints: Mapping[str, Constraint], reader: Reader) -> Slacks:
    """Stage 2: the signed and the scaled slack of each parsed catalogue entry.

    ``reader`` is the catalogue's :data:`~sketch2sim.optim.constraints.Reader`. Each
    entry's values are read once; the scaled slack is the signed slack divided by its
    scale. A ``ConstraintError`` (after stage 1, a ratio denominator that is not above
    0) leaves that entry's slacks None, with its problems in ``errors``, and raises
    nothing (approved 2026-11-27). The entries keep the mapping's order.
    """
    checked = _checked_constraints(constraints)
    signed: dict[str, float | None] = {}
    scaled: dict[str, float | None] = {}
    errors: dict[str, list[str]] = {}
    for entry_id, constraint in checked.items():
        try:
            value = constraint.signed_slack(reader)
            scaled_value = constraint.scale(value)
            if not (math.isfinite(value) and math.isfinite(scaled_value)):
                raise ConstraintError(
                    [
                        f"the slack is not finite (signed {value!r}, scaled "
                        f"{scaled_value!r})"
                    ]
                )
        except ConstraintError as error:
            signed[entry_id] = scaled[entry_id] = None
            errors[entry_id] = list(error.problems)
            continue
        signed[entry_id] = value
        scaled[entry_id] = scaled_value
    return Slacks(signed=signed, scaled=scaled, errors=errors)


# -- the record ------------------------------------------------------------------------------


def gate_record(stage1: Stage1, slacks: Slacks | None = None) -> dict[str, Any]:
    """``gate_record.json`` as a dict (MANIFEST_SCHEMAS.md section 6, with the renderings
    approved on 2026-11-27): :data:`RECORD_KEYS`, ``hidden`` with :data:`HIDDEN_KEYS`.

    ``slacks``, ``scaled_slacks`` and ``slack_errors`` are None when stage 2 did not run
    (at the base-case build, or after a stage-1 failure); ``plausibility_flags`` is
    empty (F1 writes them, M4).
    """
    if not isinstance(stage1, Stage1):
        raise GateError(f"stage1 must be a Stage1, not {type(stage1).__name__}")
    if slacks is not None and not stage1.ok:
        raise GateError(
            f"stage 2 does not run after a stage-1 failure ({stage1.failure_label})"
        )
    hidden = json.loads(json.dumps(stage1.hidden, allow_nan=False))
    return {
        "status": stage1.status,
        "failure_label": stage1.failure_label,
        "hidden": {key: hidden[key] for key in HIDDEN_KEYS},
        "slacks": None if slacks is None else dict(slacks.signed),
        "scaled_slacks": None if slacks is None else dict(slacks.scaled),
        "slack_errors": None
        if slacks is None
        else {k: list(v) for k, v in slacks.errors.items()},
        "plausibility_flags": [],
    }


def write_gate_record(record: Mapping[str, Any], path: str | os.PathLike[str]) -> Path:
    """Write ``record`` as JSON to ``path`` (UTF-8, a final line end), replacing any file
    there in one step. The folder must exist: the caller names the path (the run
    folder's layout is not this module's)."""
    if not isinstance(record, Mapping) or tuple(record) != RECORD_KEYS:
        raise GateError(
            f"a gate record has the keys {', '.join(RECORD_KEYS)}, in that order"
        )
    target = Path(path)
    if not target.parent.is_dir():
        raise GateError(f"{target.parent} is not a folder")
    text = json.dumps(record, ensure_ascii=False, allow_nan=False, indent=1) + "\n"
    descriptor, temporary = tempfile.mkstemp(
        prefix=f".{target.name}.", suffix=".tmp", dir=target.parent
    )
    try:
        with os.fdopen(descriptor, "w", encoding="utf-8", newline="\n") as handle:
            handle.write(text)
        os.replace(temporary, target)
    except BaseException:
        with contextlib.suppress(OSError):
            os.unlink(temporary)
        raise
    return target


# -- the gate ----------------------------------------------------------------------------------


def run_gate(
    *,
    lookup: Lookup,
    solver: Any,
    inputs: GateInputs,
    outcome: SolveOutcome | None = None,
    constraints: Mapping[str, Constraint] | None = None,
    path: str | os.PathLike[str] | None = None,
    read_guard: Callable[[], AbstractContextManager[Any]] | None = None,
    stage2_reader: Callable[[Snapshot], Reader] | None = None,
) -> dict[str, Any]:
    """The gate on one solve: read the snapshot (unless the solve raised), classify,
    measure the slacks when stage 1 passed and ``constraints`` is given, and return the
    record, written to ``path`` when one is given.

    ``constraints`` is None at the base-case build, where the gate applies stage 1
    only; on an evaluated point it maps each entry id to a parsed constraint, whose
    reads the snapshot then covers.

    A COM error or a ``SessionTimeout`` raised while reading becomes the outcome of the
    step ``read`` (point 8 of the approved brief); any other error passes through. To
    bound the reads in time, pass ``read_guard``, a factory of the context that wraps
    the read, for example ``lambda: session.deadline(seconds)``: its timeout then
    arises inside the gate and gives ``timeout``. Do not wrap ``run_gate`` itself in a
    deadline: the kill's COM error would be classified, and written, as ``com_error``
    before the deadline raised its timeout.

    Stage 2 runs over ``stage2_reader(snapshot)`` when it is given, else over
    ``snapshot.reader()``, the values as solved, at the reference feed. E1 passes a
    reader that applies the feed scaling of plan section 7.1 (M2); it is called only
    after stage 1 has passed, so the product's flow is known and not exactly 0
    (``no_product`` tests ``== 0``). Its sign is not tested: a scaling reader tests it
    before it computes s = target / flow.
    """
    checked = None if constraints is None else _checked_constraints(constraints)
    outcome = outcome if outcome is not None else SolveOutcome()
    snapshot = None
    if outcome.error is None:
        reads = (
            () if checked is None else [h for c in checked.values() for h in c.reads()]
        )
        guard = read_guard() if read_guard is not None else contextlib.nullcontext()
        try:
            with guard:
                snapshot = read_snapshot(lookup, solver, inputs, reads)
        except Exception as error:
            if not (is_com_error(error) or is_timeout(error)):
                raise
            snapshot, outcome = None, SolveOutcome(error=error, step="read")
    stage1 = classify(outcome, snapshot, inputs)
    slacks = None
    if stage1.ok and checked is not None:
        reader = (
            stage2_reader(snapshot) if stage2_reader is not None else snapshot.reader()
        )
        slacks = measure(checked, reader)
    record = gate_record(stage1, slacks)
    if path is not None:
        write_gate_record(record, path)
    return record
