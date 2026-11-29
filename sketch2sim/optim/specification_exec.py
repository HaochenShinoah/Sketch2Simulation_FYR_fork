"""D1, the specification writer, by its protocol: the COM side (milestone M1, case cs4).

:func:`run_d1` runs the plan of :func:`~sketch2sim.optim.specification.plan_d1` over a
started ``HysysSession``, on the completed case that run 3's caller has reopened (the
orchestrator's answers of 2026-11-28, ``orch_decisions_f2_d1.md``, point 8: the caller
starts HYSYS, reopens the case, rechecks the handle table and reads ``IsIgnored``; then
:func:`run_d1`; then ``basis_check.validate`` inside one ``session.deadline``, with the
lookup of :func:`case_lookup`). D1 starts, opens, closes and quits nothing; it leaves the
case open for the validator.

The steps (point 1), each block under its own ``HysysSession.deadline`` whose seconds are
a required field of :class:`~sketch2sim.optim.specification.D1Timeouts`, each call's
result logged as soon as it returns:

1. ``read_start``: the package, the reaction sets and reactions, the recycles, the beds,
   T-101's stage count, feed stage, stage pressures, D0's specifications and its two
   energy streams, read and compared with the manifest and D0's record; a difference is
   the error exit, nothing written.
2. ``tags``: the column's two energy streams tagged (solver free).
3. ``segments``: a bed's segment count written only where step 1 read another value
   (solver running, then :func:`wait_quiescent`, then read back).
4. ``reaction_set``: the hold, then :func:`build_reaction_set`, one basis change, and
   after ``EndBasisChange`` the association and the law read again.
5. ``writes``: every value of ``solve_order`` under the hold, each read back, the goals
   later. ``specification.REACTION_SET_FIRST`` False swaps 4 and 5 into schemas section
   2's order.
6. ``release`` with :func:`wait_quiescent`, then ``column_startup``: the column test
   (plan section 7.1), one ``cf.Run()`` when it fails.
7. ``final_specs``: the condenser-temperature specification created, every goal read
   back, the final specifications active, ``cf.Run()``, the column test (with
   ``COLUMN_RETRIES`` retries from the start-up specifications, 0 at M1).
8. ``recycle_settings``: under the hold, the six sensitivities and the cap.
9. ``close:RCY-n`` and ``column:RCY-n``, in the closure order.

Then the gate (D1.1, stage 1 only, ``read_guard`` the gate's deadline around all its
reads, the solver's among them, never a deadline around ``run_gate``), and on stage 1
"ok" the save of ``base.hsc`` with the solver free, the manifest's copy, the snapshot,
the reactor check and the match report.

What a failure does: a COM error or a ``SessionTimeout`` in a block becomes the gate's
outcome, ``write``, ``solve`` or ``read`` by the call that raised (each call names its
step: a write ``write``; the release, ``cf.Run()`` and the quiescence wait ``solve``;
any other read ``read``); after it D1 makes no further COM call (no release, no save, no
Close) and returns ``failed``; the caller ends HYSYS. A column or a recycle that fails
stops the protocol and the gate labels it. A read-back or a start state that differs, a
name outside the lookup (``LookupError``) or any other ``SessionError`` is the error
exit: D1's record is written and the error raised. Every solve is timed, a failed one
too (its outcome ``error`` or ``timeout``).

D1 uses ``session.hold()`` and ``session.release()`` only, never ``session.holding()``,
which releases also when its block raises. It imports nothing of session B's modules and
nothing of ``basis_check``.
"""

from __future__ import annotations

import hashlib
import json
import math
import time
from collections.abc import Callable, Iterable, Mapping
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from . import gate, spec_manifest
from .hysys import HysysSession, SessionError, SessionTimeout
from .specification import (
    BASE_CASE_FILE,
    D1_RECORD_FILE,
    D1_VERSION,
    FIRST_EXECUTIONS_RUN3,
    FORK_ROOT,
    GATE_RECORD_FILE,
    GATED_MANIFEST_FILE,
    LOOKUP_WORDS,
    MATCH_REPORT_FILE,
    TRAY_SECTION,
    Activate,
    AddTemperatureSpec,
    BedGeometry,
    BedSet,
    BuildReactionSet,
    Check,
    ColumnTest,
    D1Plan,
    D1Timeouts,
    Goal,
    Hold,
    OracleInputs,
    ReadGoals,
    RecycleTest,
    Release,
    Segments,
    SpecificationError,
    Tag,
    Target,
    TeeSplits,
    Write,
    _thaw,
    match_report,
    oracle_match_inputs,
    reactor_check,
    same_value,
)

__all__ = [
    "QUIESCENCE_POLL_S",
    "SENTINEL",
    "D1Result",
    "build_reaction_set",
    "case_lookup",
    "run_d1",
    "wait_quiescent",
]

QUIESCENCE_POLL_S = 0.2
"""The pause between two status snapshots of :func:`wait_quiescent` (a code shape; the
wait is bounded by its block's deadline, and by its own bound past it)."""

SENTINEL = -32767.0
"""What HYSYS reads for an unknown value."""

Log = Callable[[str, dict], None]

_PLAIN_MEMBERS = frozenset(
    {
        "CfsConverged",
        "DegreesOfFreedom",
        "SolvingStatus",
        "RecycleConvergence",
        "IsSolving",
        "IsIgnored",
        "TypeName",
        "name",
    }
)
"""Members the logged lookup reads as plain values; a member ending in ``Value`` is plain
too, and any other is taken for a RealVariable (``GetValue``, ``IsKnown``)."""


class _ProtocolStop(Exception):
    """A column or a recycle failed: the protocol stops and the gate labels it."""

    def __init__(self, block: str, reason: str) -> None:
        super().__init__(f"{block}: {reason}")
        self.block, self.reason = block, reason


@dataclass(frozen=True)
class D1Result:
    """How D1 ended: ``ok`` when stage 1 passed and ``base.hsc`` was saved, else
    ``failed`` with the gate's label (or None when the protocol stopped and the gate
    found nothing), and the paths it wrote."""

    status: str
    failure_label: str | None
    stopped_at: str | None
    gate_record: Path
    d1_record: Path
    match_report: Path | None
    base_case: Path | None
    verdict: str | None


def _attr(obj: Any, path: str) -> Any:
    for part in path.split("."):
        obj = getattr(obj, part)
    return obj


def _number(value: Any) -> float | None:
    """A number read, or None for -32767 or a value that is not finite."""
    if isinstance(value, bool) or not isinstance(value, int | float):
        return None
    try:
        number = float(value)
    except OverflowError:
        return None
    return None if not math.isfinite(number) or number == SENTINEL else number


def _names(value: Any) -> tuple[str, ...]:
    """A collection's ``Names`` as a tuple: a Names that returns nothing reads as empty
    (the registry's ``ReactionSets.Names.get.2``: "[] ... or a Names that returned
    nothing")."""
    if value is None:
        return ()
    if isinstance(value, str):
        return (value,)
    return tuple(str(v) for v in value)


def _short(value: Any) -> Any:
    """A JSON-safe short form of a call's result, for the log."""
    if value is None or isinstance(value, bool | int | float | str):
        return value
    if isinstance(value, list | tuple):
        return [_short(v) for v in value][:40]
    return type(value).__name__


class _Recorder:
    """The log of the calls the validator's reads make through :func:`case_lookup`
    after :func:`run_d1` has returned: each use, its result or its error."""

    def __init__(self, log: Log) -> None:
        self.log = log
        self.uses: list[str] = []

    def call(
        self, use: str, fn: Callable[[], Any], *, step: str = "read", **context: Any
    ) -> Any:
        self.uses.append(use)
        record = {"block": "lookup", "use": use, "step": step, **context}
        try:
            result = fn()
        except BaseException as error:
            self.log("d1", {**record, "error": f"{type(error).__name__}: {error}"})
            raise
        self.log("d1", {**record, "result": _short(result)})
        return result


class _SeenVariable:
    """A RealVariable reached through the logged lookup: ``IsKnown`` and ``GetValue``
    logged as the uses ``<kind>.<member>.IsKnown.get`` and ``.GetValue.call``."""

    __slots__ = ("_obj", "_member", "_kind", "_name", "_rec")

    def __init__(self, obj: Any, member: str, kind: str, name: str, rec: Any) -> None:
        self._obj, self._member, self._kind = obj, member, kind
        self._name, self._rec = name, rec

    @property
    def IsKnown(self) -> Any:  # noqa: N802 (HYSYS's name)
        return self._rec.call(
            f"{self._kind}.{self._member}.IsKnown.get",
            lambda: getattr(self._obj, self._member).IsKnown,
            name=self._name,
        )

    def GetValue(self, unit: Any = None) -> Any:  # noqa: N802 (HYSYS's name)
        return self._rec.call(
            f"{self._kind}.{self._member}.GetValue.call",
            lambda: getattr(self._obj, self._member).GetValue(unit),
            name=self._name,
            unit=unit,
        )


class _Seen:
    """A COM object reached through the logged lookup: each member read is logged as
    ``<kind>.<member>.get``, a RealVariable's methods through :class:`_SeenVariable`."""

    __slots__ = ("_obj", "_kind", "_name", "_rec")

    def __init__(self, obj: Any, kind: str, name: str, rec: Any) -> None:
        self._obj, self._kind, self._name, self._rec = obj, kind, name, rec

    def __getattr__(self, member: str) -> Any:
        if member.startswith("_"):
            raise AttributeError(member)
        if member in _PLAIN_MEMBERS or member.endswith("Value"):
            return self._rec.call(
                f"{self._kind}.{member}.get",
                lambda: getattr(self._obj, member),
                name=self._name,
            )
        return _SeenVariable(self._obj, member, self._kind, self._name, self._rec)


class _SeenSolver:
    """The case's solver for the gate, fetched on its first read, inside the gate's own
    read guard (its deadline), each read logged."""

    __slots__ = ("_rec", "_case", "_solver")

    def __init__(self, rec: Any, case: Callable[[], Any]) -> None:
        self._rec, self._case, self._solver = rec, case, None

    def __getattr__(self, member: str) -> Any:
        if member.startswith("_"):
            raise AttributeError(member)
        if self._solver is None:
            self._solver = self._rec.call(
                "simulation_case.Solver.get", lambda: self._case().Solver
            )
        solver = self._solver
        return self._rec.call(f"solver.{member}.get", lambda: getattr(solver, member))


@dataclass
class _Run:
    session: HysysSession
    plan: D1Plan
    timeouts: D1Timeouts
    log: Log
    sleep: Callable[[float], None]
    clock: Callable[[], float]
    poll_s: float
    out: Path
    block: str = ""
    block_seconds: float = 0.0
    step_word: str = "read"
    uses: list[str] = field(default_factory=list)
    objects: dict[str, dict[str, Any]] = field(default_factory=dict)
    reads: dict[tuple[str, str], Any] = field(default_factory=dict)
    solves: list[dict[str, Any]] = field(default_factory=list)
    blocks: list[dict[str, Any]] = field(default_factory=list)
    law_read_back: dict[str, Any] = field(default_factory=dict)
    law_after_end: dict[str, Any] = field(default_factory=dict)
    set_handle: Any = None
    last_polls: int = 0
    oracle: OracleInputs | None = None
    oracle_record: dict[str, Any] | None = None
    tags: list[dict[str, Any]] = field(default_factory=list)

    # -- the log
    def call(
        self,
        use: str | tuple[str, ...],
        fn: Callable[[], Any],
        *,
        step: str = "read",
        **context: Any,
    ) -> Any:
        """Make one COM call of the step ``step`` (``write``, ``solve`` or ``read``: the
        gate's outcome if it raises), record its use(s), and log its result as soon as
        it returns (or its error, before raising it)."""
        names = (use,) if isinstance(use, str) else use
        self.uses.extend(names)
        self.step_word = step
        record = {"block": self.block, "use": names[-1], "step": step, **context}
        try:
            result = fn()
        except BaseException as error:
            self.log("d1", {**record, "error": f"{type(error).__name__}: {error}"})
            raise
        self.log("d1", {**record, "result": _short(result)})
        return result

    def note(self, label: str, kind: str, **entry: Any) -> None:
        """Add to the status record of one object (point 9): a write with its read-back,
        or the values read."""
        record = self.objects.setdefault(label, {"writes": [], "reads": {}})
        if kind == "writes":
            record["writes"].append(entry)
        else:
            record["reads"].update(entry)

    @property
    def case(self) -> Any:
        case = self.session.case
        if case is None:
            raise SessionError("no case is open (the session's HYSYS is gone)")
        return case

    # -- getting to the objects
    def flowsheet(self, step: str = "read") -> Any:
        return self.call(
            "simulation_case.Flowsheet.get", lambda: self.case.Flowsheet, step=step
        )

    def operation(self, name: str, step: str = "read") -> Any:
        fs = self.flowsheet(step)
        return self.call(
            "flowsheet.Operations.Item.get",
            lambda: fs.Operations.Item(name),
            step=step,
            name=name,
        )

    def stream(self, name: str) -> Any:
        fs = self.flowsheet()
        return self.call(
            "flowsheet.MaterialStreams.Item.get",
            lambda: fs.MaterialStreams.Item(name),
            name=name,
        )

    def column_flowsheet(self, column: str, step: str = "read") -> Any:
        op = self.operation(column, step)
        return self.call(
            "column.ColumnFlowsheet.get",
            lambda: op.ColumnFlowsheet,
            step=step,
            name=column,
        )

    def basis_manager(self) -> Any:
        return self.call(
            "simulation_case.BasisManager.get", lambda: self.case.BasisManager
        )

    def package(self) -> Any:
        bm = self.basis_manager()
        return self.call(
            "basis_manager.FluidPackages.Item.get", lambda: bm.FluidPackages.Item(0)
        )

    def rpm(self) -> Any:
        bm = self.basis_manager()
        return self.call(
            "simulation_case.BasisManager.ReactionPackageManager.get",
            lambda: bm.ReactionPackageManager,
        )

    def spec(self, column: str, name: str) -> Any:
        cf = self.column_flowsheet(column)
        return self.call(
            "column_flowsheet.Specifications.Item.get",
            lambda: cf.Specifications.Item(name),
            spec=name,
        )

    def resolve(self, target: Target) -> Any:
        kind, name = target.kind, target.name
        if kind == "stream":
            return self.stream(name)
        if kind == "operation":
            return self.operation(name)
        if kind == "column":
            return self.column_flowsheet(name)
        if kind == "tray_section":
            cf = self.column_flowsheet(name)
            return self.call(
                "column_flowsheet.Operations.Item.get",
                lambda: cf.Operations.Item(TRAY_SECTION),
                name=TRAY_SECTION,
            )
        if kind == "column_energy_stream":
            cf = self.column_flowsheet(name)
            return self.call(
                "column_flowsheet.EnergyStreams.Item.get",
                lambda: cf.EnergyStreams.Item(target.item),
                name=target.item,
            )
        if kind == "fluid_package":
            return self.package()
        if kind == "reaction_package_manager":
            return self.rpm()
        raise SpecificationError(f"the plan names an unknown target {target!r}")

    # -- the session's solver
    def hold(self) -> None:
        if not self.session.held:
            self.call(
                ("simulation_case.Solver.get", "solver.CanSolve.put"),
                self.session.hold,
                step="write",
                hold=True,
            )

    def _timed(self, label: str, kind: str, start: Callable[[], Any]) -> None:
        """One solve (a release or a ``cf.Run()``) and its quiescence wait, timed and
        recorded whatever its outcome: ``ok``, ``error`` or ``timeout``."""
        entry: dict[str, Any] = {"label": label, "kind": kind, "block": self.block}
        begun = self.clock()
        called = None
        try:
            start()
            called = self.clock()
            self.last_polls = 0
            entry["polls"] = wait_quiescent(self)
            entry["outcome"] = "ok"
        except SessionTimeout as error:
            entry["outcome"] = f"timeout: {error}"
            raise
        except BaseException as error:
            entry["outcome"] = f"error: {type(error).__name__}: {error}"
            raise
        finally:
            ended = self.clock()
            entry["call_s"] = round(
                (called if called is not None else ended) - begun, 6
            )
            entry["wait_s"] = None if called is None else round(ended - called, 6)
            entry.setdefault("polls", self.last_polls if called is not None else 0)
            self.solves.append(entry)

    def release(self, label: str) -> None:
        self._timed(
            label,
            "release",
            lambda: self.call(
                ("simulation_case.Solver.get", "solver.CanSolve.put"),
                self.session.release,
                step="solve",
                release=label,
            ),
        )

    def run_column(self, cf: Any, label: str) -> None:
        self._timed(
            label,
            "cf.Run",
            lambda: self.call(
                "column_flowsheet.Run.call", cf.Run, step="solve", run=label
            ),
        )

    def status_snapshot(self, step: str = "read") -> tuple[Any, ...]:
        solver = self.call(
            "simulation_case.Solver.get", lambda: self.case.Solver, step=step
        )
        solving = self.call(
            "solver.IsSolving.get", lambda: bool(solver.IsSolving), step=step
        )
        cf = self.column_flowsheet(self.plan.column, step)
        column_solving = self.call(
            "column_flowsheet.SolvingStatus.get",
            lambda: bool(cf.SolvingStatus),
            step=step,
        )
        converged = self.call(
            "column_flowsheet.CfsConverged.get",
            lambda: bool(cf.CfsConverged),
            step=step,
        )
        recycles = []
        for name in self.plan.recycles:
            op = self.operation(name, step)
            recycles.append(
                self.call(
                    "recycle.RecycleConvergence.get",
                    lambda op=op: int(op.RecycleConvergence),
                    step=step,
                    name=name,
                )
            )
        return (solving, column_solving, converged, tuple(recycles))

    # -- the steps
    def check(self, step: Check, problems: list[str]) -> None:
        obj = self.resolve(step.target)
        if step.how == "get":
            value = self.call(step.use, lambda: _attr(obj, step.member))
        elif step.how == "get_value":
            value = _number(
                self.call(step.use, lambda: _attr(obj, step.member).GetValue(step.unit))
            )
        elif step.how == "is_known":
            value = bool(self.call(step.use, lambda: _attr(obj, step.member).IsKnown))
        elif step.how == "names":
            value = _names(self.call(step.use, lambda: _attr(obj, step.member).Names))
        else:
            raise SpecificationError(f"the plan names an unknown read {step.how!r}")
        label = step.target.item or step.target.name
        self.reads[(label, step.member)] = value
        self.note(label, "reads", **{step.member: _short(value)})
        if step.record_only:
            return
        if step.contains:
            missing = sorted(set(step.expect) - set(value))
            if missing:
                problems.append(
                    f"{label}.{step.member}: {missing} are not among {list(value)}"
                )
        elif step.lacks:
            present = sorted(set(step.expect) & set(value))
            if present:
                problems.append(
                    f"{label}.{step.member}: {present} are already there ({list(value)})"
                )
        elif not same_value(value, step.expect):
            problems.append(
                f"{label}.{step.member}: read {value!r}, expected {step.expect!r}"
            )

    def write(self, step: Write) -> None:
        obj = self.resolve(step.target)
        if step.how == "set_value":
            self.call(
                step.use,
                lambda: _attr(obj, step.member).SetValue(step.value, step.unit),
                step="write",
            )
            back = _number(
                self.call(
                    step.read_back, lambda: _attr(obj, step.member).GetValue(step.unit)
                )
            )
        elif step.how == "set_values":
            self.call(
                step.use,
                lambda: _attr(obj, step.member).SetValues(step.value, step.unit),
                step="write",
            )
            back = tuple(
                self.call(step.read_back, lambda: obj.ComponentMolarFractionValue)
            )
        else:
            self.call(
                step.use, lambda: setattr(obj, step.member, step.value), step="write"
            )
            back = self.call(step.read_back, lambda: _attr(obj, step.member))
            if isinstance(back, list):
                back = tuple(back)
        ok = same_value(back, step.value)
        label = step.target.name
        self.note(
            label,
            "writes",
            member=step.member,
            value=_short(step.value),
            unit=step.unit,
            read_back=_short(back),
            ok=ok,
        )
        if not ok:
            raise SpecificationError(
                f"{label}.{step.member}: read back {back!r} after {step.value!r} was "
                "written (a write HYSYS accepts without effect: the error exit)"
            )

    def tag(self, step: Tag) -> None:
        name = step.target.item
        if not step.needs_tag:
            self.tags.append(
                {"energy_stream": name, "utility": step.utility, "skipped": True}
            )
            return
        stream = self.resolve(step.target)
        self.call(
            "energy_stream.SetUtilityTagName.call@column",
            lambda: stream.SetUtilityTagName(step.tag),
            step="write",
            name=name,
        )
        back = str(
            self.call(
                "energy_stream.GetUtilityTagName.call@column",
                lambda: stream.GetUtilityTagName(),
                name=name,
            )
        )
        self.tags.append(
            {
                "energy_stream": name,
                "utility": step.utility,
                "tag": step.tag,
                "read_back": back,
            }
        )
        if back != step.tag:
            raise SpecificationError(
                f"{name}: the tag reads back {back!r} after {step.tag!r}"
            )

    def segments(self, step: Segments) -> None:
        read = self.reads.get((step.bed, "NumberOfSegments"))
        if same_value(read, step.value):
            self.note(
                step.bed,
                "writes",
                member="NumberOfSegments",
                value=step.value,
                written=False,
                read=read,
            )
            return
        if self.session.held:
            raise SpecificationError(
                "a segment count is written with the solver running"
            )
        op = self.operation(step.bed)
        self.call(
            "pfr.NumberOfSegments.put@never_solved",
            lambda: setattr(op, "NumberOfSegments", step.value),
            step="write",
            name=step.bed,
        )
        polls = wait_quiescent(self)
        back = self.call(
            "pfr.NumberOfSegments.get", lambda: op.NumberOfSegments, name=step.bed
        )
        ok = same_value(back, step.value)
        self.note(
            step.bed,
            "writes",
            member="NumberOfSegments",
            value=step.value,
            written=True,
            read=read,
            read_back=_short(back),
            ok=ok,
            polls=polls,
        )
        if not ok:
            raise SpecificationError(
                f"{step.bed}.NumberOfSegments: read back {back!r} after {step.value!r}"
            )

    def bed_geometry(self, step: BedGeometry) -> None:
        op = self.operation(step.bed)
        tubes = self.call(
            "pfr.NumberOfTubes.get", lambda: op.NumberOfTubes, name=step.bed
        )
        count = _number(tubes)
        if count is None or count < 1 or count != int(count):
            raise SpecificationError(
                f"{step.bed}.NumberOfTubes reads {tubes!r}, not a whole number >= 1"
            )
        length = step.volume / (math.pi / 4.0 * step.diameter**2 * count)
        self.call(
            "pfr.TubeLengthValue.put",
            lambda: setattr(op, "TubeLengthValue", length),
            step="write",
            name=step.bed,
        )
        back = self.call(
            "pfr.TubeLengthValue.get", lambda: op.TubeLengthValue, name=step.bed
        )
        ok = same_value(back, length)
        self.note(
            step.bed,
            "writes",
            member="TubeLengthValue",
            value=length,
            volume=step.volume,
            tubes=_short(tubes),
            read_back=_short(back),
            ok=ok,
        )
        if not ok:
            raise SpecificationError(
                f"{step.bed}.TubeLengthValue: read back {back!r} after {length!r}"
            )

    def bed_set(self, step: BedSet) -> None:
        if step.handle == "add_handle":
            if self.set_handle is None:
                raise SpecificationError(
                    f"{step.bed}: no handle from ReactionSets.Add to write the set with"
                )
            rset = self.set_handle
        elif step.handle == "item_after_end":
            rpm = self.rpm()
            rset = self.call(
                "reaction_package_manager.ReactionSets.Item.get",
                lambda: rpm.ReactionSets.Item(step.set_name),
                name=step.set_name,
            )
        else:
            raise SpecificationError(f"{step.bed}: no way {step.handle!r} to the set")
        op = self.operation(step.bed)
        self.call(
            "pfr.ReactionSet.put@srk_held",
            lambda: setattr(op, "ReactionSet", rset),
            step="write",
            name=step.bed,
        )
        ref = self.call(
            "pfr.ReactionSet.get@srk_held", lambda: op.ReactionSet, name=step.bed
        )
        back = str(self.call("reaction_set.name.get", lambda: ref.name))
        ok = back == step.set_name
        self.note(
            step.bed,
            "writes",
            member="ReactionSet",
            value=step.set_name,
            handle=step.handle,
            read_back=back,
            ok=ok,
        )
        if not ok:
            raise SpecificationError(
                f"{step.bed}.ReactionSet: reads {back!r} after {step.set_name!r}"
            )

    def tee_splits(self, step: TeeSplits) -> None:
        op = self.operation(step.tee)
        products = _names(
            self.call(
                "unit_operation.AttachedProducts.Names.get",
                lambda: op.AttachedProducts.Names,
                name=step.tee,
            )
        )
        if set(products) != set(step.splits) or len(products) != len(step.splits):
            raise SpecificationError(
                f"{step.tee}: gives {list(products)}, the manifest splits to "
                f"{sorted(step.splits)}"
            )
        values = tuple(step.splits[p] for p in products)
        self.call(
            "tee.SplitsValue.put",
            lambda: setattr(op, "SplitsValue", values),
            step="write",
            name=step.tee,
        )
        back = tuple(
            self.call("tee.SplitsValue.get", lambda: op.SplitsValue, name=step.tee)
        )
        ok = same_value(back, values)
        self.note(
            step.tee,
            "writes",
            member="SplitsValue",
            value=list(values),
            products=list(products),
            read_back=list(back),
            ok=ok,
        )
        if not ok:
            raise SpecificationError(
                f"{step.tee}.SplitsValue: read back {back!r} after {values!r}"
            )

    def activate(self, step: Activate) -> None:
        cf = self.column_flowsheet(step.column)
        names = _names(
            self.call(
                "column_flowsheet.Specifications.Names.get",
                lambda: cf.Specifications.Names,
            )
        )
        missing = sorted(set(step.active) - set(names))
        if missing:
            raise SpecificationError(
                f"{step.column}: no specification {missing} to make active"
            )
        for name in names:
            spec = self.call(
                "column_flowsheet.Specifications.Item.get",
                lambda n=name: cf.Specifications.Item(n),
                spec=name,
            )
            self.call(
                "column_specification.IsActive.put",
                lambda s=spec, n=name: setattr(s, "IsActive", n in step.active),
                step="write",
                spec=name,
            )
        use = "column_flowsheet.ActiveSpecifications.Names.get"
        back = _names(
            self.call(
                use if step.active else f"{use}@none_active",
                lambda: cf.ActiveSpecifications.Names,
            )
        )
        ok = set(back) == set(step.active)
        self.note(
            step.column,
            "writes",
            member="active specifications",
            value=list(step.active),
            read_back=list(back),
            ok=ok,
        )
        if not ok:
            raise SpecificationError(
                f"{step.column}: the active specifications read {list(back)}, not "
                f"{list(step.active)}"
            )

    def goal(self, step: Goal) -> None:
        spec = self.spec(step.column, step.spec)
        if step.unit is None:
            self.call(
                "column_specification.GoalValue.put",
                lambda: setattr(spec, "GoalValue", step.value),
                step="write",
                spec=step.spec,
            )
        else:
            self.call(
                "column_specification.Goal.SetValue.call",
                lambda: spec.Goal.SetValue(step.value, step.unit),
                step="write",
                spec=step.spec,
            )
        self.note(
            step.column,
            "writes",
            member=f"{step.spec}.goal",
            value=step.value,
            unit=step.unit,
            read_back="after the column's first run",
        )

    def add_temperature_spec(self, step: AddTemperatureSpec) -> None:
        cf = self.column_flowsheet(step.column)
        spec = self.call(
            "column_flowsheet.Specifications.Add.call",
            lambda: cf.Specifications.Add(step.name, "clmtempspec"),
            step="write",
            spec=step.name,
        )
        condenser = self.call(
            "column_flowsheet.Operations.Item.get",
            lambda: cf.Operations.Item(step.stage),
            name=step.stage,
        )
        stage = self.call(
            "condenser.SeparationStage.get", lambda: condenser.SeparationStage
        )
        self.call(
            "column_specification.SpecifiedStage.put",
            lambda: setattr(spec, "SpecifiedStage", stage),
            step="write",
            spec=step.name,
        )
        bound = self.call(
            "column_specification.SpecifiedStage.get",
            lambda: spec.SpecifiedStage,
            spec=step.name,
        )
        name = str(self.call("separation_stage.name.get", lambda: bound.name))
        if name != step.stage:
            raise SpecificationError(
                f"{step.name}: bound to {name!r}, not the {step.stage}"
            )
        self.call(
            "column_specification.Goal.SetValue.call",
            lambda: spec.Goal.SetValue(step.value, step.unit),
            step="write",
            spec=step.name,
        )
        self.note(
            step.column,
            "writes",
            member=f"{step.name} (created)",
            value=step.value,
            unit=step.unit,
            stage=name,
            read_back="after the column's first run",
        )

    def read_goals(self, step: ReadGoals) -> None:
        for name, wanted in step.goals:
            spec = self.spec(step.column, name)
            back = self.call(
                "column_specification.GoalValue.get",
                lambda s=spec: s.GoalValue,
                spec=name,
            )
            ok = same_value(back, wanted)
            self.note(
                step.column,
                "writes",
                member=f"{name}.goal (read back)",
                value=wanted,
                read_back=_short(back),
                ok=ok,
            )
            if not ok:
                raise SpecificationError(
                    f"{step.column}: the goal of {name!r} reads {back!r}, not {wanted!r}"
                )

    def column_ok(self, cf: Any, products: Iterable[str]) -> bool:
        converged = self.call(
            "column_flowsheet.CfsConverged.get", lambda: bool(cf.CfsConverged)
        )
        known = []
        for name in products:
            stream = self.stream(name)
            known.append(
                self.call(
                    "material_stream.MolarFlow.IsKnown.get",
                    lambda s=stream: bool(s.MolarFlow.IsKnown),
                    name=name,
                )
            )
        return converged and all(known)

    def column_test(self, step: ColumnTest) -> None:
        cf = self.column_flowsheet(step.column)
        runs = 0
        if step.run_first:
            self.run_column(cf, f"{self.block}: the column run")
            runs += 1
        ok = self.column_ok(cf, step.products)
        if not ok and runs == 0:
            self.run_column(cf, f"{self.block}: one cf.Run() after the release")
            runs += 1
            ok = self.column_ok(cf, step.products)
        retries = 0
        while not ok and retries < step.retries and step.final:
            retries += 1
            label = f"{self.block}: retry {retries} from the start-up specifications"
            self.activate(Activate(step.column, step.startup))
            self.run_column(cf, f"{label}, start-up")
            self.activate(Activate(step.column, step.final))
            self.run_column(cf, f"{label}, final")
            runs += 2
            ok = self.column_ok(cf, step.products)
        self.note(
            step.column,
            "reads",
            **{
                f"{self.block}.converged": ok,
                f"{self.block}.runs": runs,
                f"{self.block}.retries": retries,
            },
        )
        if not ok:
            raise _ProtocolStop(
                self.block,
                f"{step.column} is not converged after {runs} cf.Run() and {retries} "
                f"retries (COLUMN_RETRIES = {step.retries})",
            )

    def recycle_test(self, step: RecycleTest) -> None:
        op = self.operation(step.recycle)
        code = self.call(
            "recycle.RecycleConvergence.get",
            lambda: int(op.RecycleConvergence),
            name=step.recycle,
        )
        self.note(step.recycle, "reads", **{f"{self.block}.RecycleConvergence": code})
        if code != gate.CONVERGED:
            raise _ProtocolStop(
                self.block,
                f"{step.recycle} reads RecycleConvergence {code}, not 1 (Converged)",
            )

    def run_step(self, step: Any, problems: list[str]) -> None:
        if isinstance(step, Check):
            self.check(step, problems)
        elif isinstance(step, Write):
            self.write(step)
        elif isinstance(step, Tag):
            self.tag(step)
        elif isinstance(step, Segments):
            self.segments(step)
        elif isinstance(step, Hold):
            self.hold()
        elif isinstance(step, Release):
            self.release(step.label)
        elif isinstance(step, BuildReactionSet):
            build_reaction_set(self, step)
        elif isinstance(step, BedGeometry):
            self.bed_geometry(step)
        elif isinstance(step, BedSet):
            self.bed_set(step)
        elif isinstance(step, TeeSplits):
            self.tee_splits(step)
        elif isinstance(step, Activate):
            self.activate(step)
        elif isinstance(step, Goal):
            self.goal(step)
        elif isinstance(step, AddTemperatureSpec):
            self.add_temperature_spec(step)
        elif isinstance(step, ReadGoals):
            self.read_goals(step)
        elif isinstance(step, ColumnTest):
            self.column_test(step)
        elif isinstance(step, RecycleTest):
            self.recycle_test(step)
        else:
            raise SpecificationError(f"the plan holds an unknown step {step!r}")


def wait_quiescent(run: _Run) -> int:
    """The one named wait of point 1 (a): ``IsSolving`` False and T-101's
    ``SolvingStatus`` False, then two identical consecutive status snapshots (IsSolving,
    SolvingStatus, CfsConverged, each recycle's RecycleConvergence), polled every
    ``poll_s``; plan section 7.1's "wait until quiescent". Its reads are of the step
    ``solve``. It is bounded by the deadline of the block it runs in and, should the
    reads go on answering after that deadline's kill, by its own bound, the block's
    seconds and the session's ``kill_wait_s`` past its start (a ``SessionError``).
    Returns the number of snapshots read."""
    limit = run.clock() + run.block_seconds + float(run.session.kill_wait_s)
    polls, last = 0, None
    while True:
        snapshot = run.status_snapshot(step="solve")
        polls += 1
        run.last_polls = polls
        if not snapshot[0] and not snapshot[1]:
            if snapshot == last:
                return polls
            last = snapshot
        else:
            last = None
        if run.clock() > limit:
            raise SessionError(
                f"{run.block}: the quiescence wait went on past its block's deadline "
                f"({run.block_seconds} s) and the session's kill wait"
            )
        run.sleep(run.poll_s)


def build_reaction_set(run: _Run, step: BuildReactionSet) -> None:
    """The reaction set's block (point 1; ``specification.REACTION_SET_CALLS``): one basis
    change with the solver held, the set and the kinetic reaction in probe 10's order,
    each write read back, the orders read again after the activation and written again
    when it changed them, the basis's units checked, ``ReactionPhase`` last, the
    association, ``EndBasisChange``; then, the solver still held, the package's and the
    case's sets and the law read again, through the handle ``Reactions.Add`` returned and
    through a fresh ``Reactions.Item`` (each read recorded, a read that raises too). The
    law as read back must equal the law written (``READ_BACK_REL_TOL``), before and
    after ``EndBasisChange``. What run 1c's outcomes change here:
    ``specification.RUN_1C_OUTCOMES``. A COM error inside the basis change propagates
    with the basis change open and the solver held: the caller ends HYSYS."""
    law = step.law
    bm = run.basis_manager()
    rpm = run.rpm()
    package = run.package()
    run.call("basis_manager.StartBasisChange.call", bm.StartBasisChange, step="write")
    rset = run.call(
        "reaction_package_manager.ReactionSets.Add.call@completed_srk",
        lambda: rpm.ReactionSets.Add(step.set_name),
        step="write",
        name=step.set_name,
    )
    run.set_handle = rset
    rxn = run.call(
        "reaction_package_manager.Reactions.Add.call@completed_srk",
        lambda: rpm.Reactions.Add(law.reaction, "kineticrxn"),
        step="write",
        name=law.reaction,
    )
    for component in law.reactants:
        run.call(
            "kinetic_reaction.Reactants.Add.call",
            lambda c=component: rxn.Reactants.Add(c),
            step="write",
            name=component,
        )
    read_back: dict[str, Any] = {}

    def put(member: str, value: Any, use: str | None = None) -> None:
        run.call(
            use or f"kinetic_reaction.{member}.put",
            lambda: setattr(rxn, member, value),
            step="write",
        )
        back = run.call(f"kinetic_reaction.{member}.get", lambda: getattr(rxn, member))
        back = tuple(back) if isinstance(back, list | tuple) else back
        read_back[member] = back
        if not same_value(back, value):
            raise SpecificationError(
                f"{law.reaction}.{member}: read back {back!r} after {value!r}"
            )

    vectors = (
        ("ReactantStoichCoefValue", law.stoichiometry),
        ("ComponentForwardOrderValue", law.forward_orders),
        ("ComponentReverseOrderValue", law.reverse_orders),
    )
    for member, value in vectors:
        put(member, value)
    run.call(
        "reaction_set.ActiveReactions.Add.call",
        lambda: rset.ActiveReactions.Add(law.reaction),
        step="write",
    )
    active = _names(
        run.call(
            "reaction_set.ActiveReactions.Names.get",
            lambda: rset.ActiveReactions.Names,
        )
    )
    read_back["ActiveReactions"] = list(active)
    if law.reaction not in active:
        raise SpecificationError(
            f"{step.set_name}: the active reactions read {list(active)} after "
            f"{law.reaction!r} was activated"
        )
    for member, value in vectors[1:]:
        again = run.call(
            f"kinetic_reaction.{member}.get", lambda m=member: getattr(rxn, m)
        )
        again = tuple(again) if isinstance(again, list | tuple) else again
        if not same_value(again, value):
            put(member, value)
    put("Basis", law.basis_code, f"kinetic_reaction.Basis.put@{law.basis}")
    units = (
        str(run.call("kinetic_reaction.BasisUnits.get", lambda: rxn.BasisUnits)),
        str(run.call("kinetic_reaction.RateUnits.get", lambda: rxn.RateUnits)),
    )
    read_back["BasisUnits"], read_back["RateUnits"] = units
    if units != (law.basis_units, law.rate_units):
        raise SpecificationError(
            f"{law.reaction}: BasisUnits and RateUnits read {units}, not "
            f"{(law.basis_units, law.rate_units)}: D1 writes A only in those units"
        )
    for member, value in law.arrhenius():
        use = None
        if member == "ForwardTemperatureExponent" and value != 0.0:
            use = "kinetic_reaction.ForwardTemperatureExponent.put@new_reaction"
        put(member, value, use)
    put("ReactionPhase", law.phase)
    run.call(
        "reaction_set.AssociateFluidPackage.call@completed_srk",
        lambda: rset.AssociateFluidPackage(package),
        step="write",
        name=step.set_name,
    )
    run.call("basis_manager.EndBasisChange.call", bm.EndBasisChange, step="write")
    run.law_read_back = {
        k: list(v) if isinstance(v, tuple) else v for k, v in read_back.items()
    }
    run.note(
        step.set_name,
        "writes",
        member="the kinetic law",
        value=law.as_json(),
        read_back=run.law_read_back,
        ok=True,
    )
    _after_end(run, step, rxn)


def _after_end(run: _Run, step: BuildReactionSet, rxn: Any) -> None:
    """After ``EndBasisChange``, with the solver held: the set must be the package's and
    the case's, and the law must read as written through the handle ``Reactions.Add``
    returned and then through a fresh ``Reactions.Item``. Each read is recorded, one
    that raises a COM error too (its error, not its value), before D1 decides; a server
    that is gone ends the block as any COM error does."""
    law = step.law
    problems: list[str] = []

    def attempt(label: str, use: str, fn: Callable[[], Any], **context: Any) -> Any:
        try:
            return run.call(use, fn, **context), None
        except Exception as error:
            if not gate.is_com_error(error) or _server_gone(error):
                raise
            problems.append(
                f"after EndBasisChange, {label} raised {type(error).__name__}"
            )
            return None, {"error": f"{type(error).__name__}: {error}"}

    sets: dict[str, Any] = {}
    package = run.package()
    rpm = run.rpm()
    for label, use, fn in (
        (
            "the package's sets",
            "fluid_package.ReactionPackage.ReactionSets.Names.get",
            lambda: package.ReactionPackage.ReactionSets.Names,
        ),
        (
            "the case's sets",
            "reaction_package_manager.ReactionSets.Names.get",
            lambda: rpm.ReactionSets.Names,
        ),
    ):
        names, error = attempt(label, use, fn)
        if error is not None:
            sets[label] = error
            continue
        sets[label] = list(_names(names))
        if step.set_name not in sets[label]:
            problems.append(
                f"after EndBasisChange {label} are {sets[label]}, without "
                f"{step.set_name!r}"
            )
    for handle_name in ("the Add handle", "a fresh Item"):
        handle = rxn
        if handle_name == "a fresh Item":
            handle, error = attempt(
                "Reactions.Item",
                "reaction_package_manager.Reactions.Item.get",
                lambda: rpm.Reactions.Item(law.reaction),
                name=law.reaction,
            )
            if error is not None:
                run.law_after_end[handle_name] = error
                continue
        seen: dict[str, Any] = {}
        for member, wanted in law.written():
            value, error = attempt(
                f"through {handle_name}, {member}",
                f"kinetic_reaction.{member}.get@after_end",
                lambda m=member, h=handle: getattr(h, m),
                handle=handle_name,
            )
            if error is not None:
                seen[member] = error
                continue
            value = tuple(value) if isinstance(value, list | tuple) else value
            seen[member] = _short(value)
            if not same_value(value, wanted):
                problems.append(
                    f"after EndBasisChange, through {handle_name}, {member} reads "
                    f"{value!r}, not {wanted!r}"
                )
        run.law_after_end[handle_name] = seen
    run.note(
        step.set_name,
        "reads",
        **{f"after EndBasisChange: {label}": value for label, value in sets.items()},
    )
    if problems:
        raise SpecificationError(problems)


_SERVER_GONE = frozenset({-2147023170, -2147023174, -2147417848})
"""RPC_S_CALL_FAILED, RPC_S_SERVER_UNAVAILABLE and RPC_E_DISCONNECTED: the server is
gone (after a kill), and no read after it can be recorded."""


def _server_gone(error: BaseException) -> bool:
    hresult = getattr(error, "hresult", None)
    scode = None
    info = getattr(error, "excepinfo", None)
    if isinstance(info, tuple) and len(info) > 5:
        scode = info[5]
    return hresult in _SERVER_GONE or scode in _SERVER_GONE


def _navigate(case: Any, word: str, name: str, plan: D1Plan, rec: Any) -> Any:
    """The lookup's own way to an object, each step logged when ``rec`` is given."""

    def get(use: str, fn: Callable[[], Any], **context: Any) -> Any:
        return fn() if rec is None else rec.call(use, fn, **context)

    fs = get("simulation_case.Flowsheet.get", lambda: case.Flowsheet)
    if word == "stream":
        return get(
            "flowsheet.MaterialStreams.Item.get",
            lambda: fs.MaterialStreams.Item(name),
            name=name,
        )
    if word == "energy_stream" and name in plan.lookup_names["column_energy_stream"]:
        op = get(
            "flowsheet.Operations.Item.get",
            lambda: fs.Operations.Item(plan.column),
            name=plan.column,
        )
        cf = get(
            "column.ColumnFlowsheet.get", lambda: op.ColumnFlowsheet, name=plan.column
        )
        return get(
            "column_flowsheet.EnergyStreams.Item.get",
            lambda: cf.EnergyStreams.Item(name),
            name=name,
        )
    if word == "energy_stream":
        return get(
            "flowsheet.EnergyStreams.Item.get",
            lambda: fs.EnergyStreams.Item(name),
            name=name,
        )
    op = get(
        "flowsheet.Operations.Item.get", lambda: fs.Operations.Item(name), name=name
    )
    if word == "column_flowsheet":
        return get("column.ColumnFlowsheet.get", lambda: op.ColumnFlowsheet, name=name)
    return op


def _kind(word: str, name: str, plan: D1Plan) -> str:
    """The registry's object kind of what the lookup returns, for the logged uses."""
    if word == "stream":
        return "material_stream"
    if word in ("energy_stream", "column_flowsheet", "recycle"):
        return word
    return plan.operation_kinds.get(name, "unit_operation")


def case_lookup(
    session: HysysSession,
    plan: D1Plan,
    *,
    log: Log | None = None,
    _recorder: Any = None,
) -> gate.Lookup:
    """The gate's lookup over the open case (point 5), for D1.1 and for run 3's call of
    ``basis_check.validate``: exactly the object words of ``d_gate_handback.md`` section
    8 (``specification.LOOKUP_WORDS``), and only the names of the handle table, the
    objects D0 built, their internal streams and the column's energy streams. Any other
    word or name raises ``LookupError``, the lookup's own error, which ``run_gate`` raises
    again: the error exit, with no gate record. With ``log`` (or inside :func:`run_d1`)
    every COM call the lookup and the reads through its objects make is logged with its
    use, as D1's own calls are."""
    names = plan.lookup_names
    rec = (
        _recorder
        if _recorder is not None
        else (None if log is None else _Recorder(log))
    )

    def lookup(word: str, name: str) -> Any:
        if word not in LOOKUP_WORDS:
            raise LookupError(
                f"D1's lookup serves no object word {word!r} (only {LOOKUP_WORDS})"
            )
        if name not in names.get(word, frozenset()):
            raise LookupError(f"D1's lookup serves no {word} named {name!r}")
        case = session.case
        if case is None:
            raise LookupError("no case is open: the session's HYSYS is gone")
        obj = _navigate(case, word, name, plan, rec)
        return obj if rec is None else _Seen(obj, _kind(word, name, plan), name, rec)

    return lookup


def _write_json(path: Path, data: Any) -> None:
    """UTF-8 JSON with LF line ends, written to a temporary file and then replaced."""
    text = json.dumps(data, indent=1, ensure_ascii=False, default=str) + "\n"
    temporary = path.with_name(path.name + ".tmp")
    temporary.write_bytes(text.encode("utf-8"))
    temporary.replace(path)


def _snapshot(run: _Run) -> tuple[dict[str, Any], dict[str, dict[str, Any]]]:
    """D1's snapshot for the match (point 7) and the reads of the reactor check."""
    plan = run.plan
    order = plan.d0.component_order
    fs = run.flowsheet()
    names = _names(
        run.call(
            "flowsheet.MaterialStreams.Names.get", lambda: fs.MaterialStreams.Names
        )
    )
    streams: dict[str, Any] = {}
    for name in names:
        s = run.stream(name)
        flows = run.call(
            "material_stream.ComponentMolarFlowValue.get",
            lambda s=s: tuple(s.ComponentMolarFlowValue),
            name=name,
        )
        values = [_number(v) for v in flows]
        streams[name] = {
            "T_C": _number(
                run.call(
                    "material_stream.Temperature.GetValue.call",
                    lambda s=s: s.Temperature.GetValue("C"),
                    name=name,
                )
            ),
            "P_kPa": _number(
                run.call(
                    "material_stream.Pressure.GetValue.call",
                    lambda s=s: s.Pressure.GetValue("kPa"),
                    name=name,
                )
            ),
            "F_kgmole_h": _number(
                run.call(
                    "material_stream.MolarFlow.GetValue.call",
                    lambda s=s: s.MolarFlow.GetValue("kgmole/h"),
                    name=name,
                )
            ),
            "flows_kgmole_h": None
            if None in values or len(values) != len(order)
            else {c: v * 3600.0 for c, v in zip(order, values, strict=True)},
        }
    energy = _names(
        run.call("flowsheet.EnergyStreams.Names.get", lambda: fs.EnergyStreams.Names)
    )
    duties: dict[str, Any] = {}
    for name in energy:
        e = run.call(
            "flowsheet.EnergyStreams.Item.get",
            lambda n=name: fs.EnergyStreams.Item(n),
            name=name,
        )
        duties[name] = _number(
            run.call(
                "energy_stream.HeatFlow.GetValue.call",
                lambda e=e: e.HeatFlow.GetValue("kW"),
                name=name,
            )
        )
    cf = run.column_flowsheet(plan.column)
    for name in sorted(plan.lookup_names["column_energy_stream"]):
        e = run.call(
            "column_flowsheet.EnergyStreams.Item.get",
            lambda n=name: cf.EnergyStreams.Item(n),
            name=name,
        )
        duties[name] = _number(
            run.call(
                "energy_stream.HeatFlow.GetValue.call",
                lambda e=e: e.HeatFlow.GetValue("kW"),
                name=name,
            )
        )
    beds = {}
    reads: dict[str, dict[str, Any]] = {}
    for bed in plan.beds:
        op = run.operation(bed.hysys_name)
        length = run.call(
            "pfr.TubeLengthValue.get",
            lambda op=op: op.TubeLengthValue,
            name=bed.hysys_name,
        )
        beds[bed.hysys_name] = {
            "outlet": bed.outlet,
            "outlet_T_C": streams.get(bed.outlet, {}).get("T_C"),
            "L_m": _number(length),
            "V_m3": bed.volume,
        }
        for stream in (bed.inlet, bed.outlet):
            state = streams.get(stream, {})
            entry = {
                "T_C": state.get("T_C"),
                "P_kPa": state.get("P_kPa"),
                "flows": state.get("flows_kgmole_h"),
            }
            if plan.law.basis == "concentration":
                s = run.stream(stream)
                entry["molar_density"] = _number(
                    run.call(
                        "material_stream.MolarDensity.GetValue.call",
                        lambda s=s: s.MolarDensity.GetValue("kgmole/m3"),
                        name=stream,
                    )
                )
            reads[stream] = entry
    base = plan.law.base_component
    fed = [streams.get(n, {}).get("flows_kgmole_h") for n in plan.reactor_feeds]
    out = [streams.get(n, {}).get("flows_kgmole_h") for n in plan.reactor_outlets]
    conversion = None
    if fed and out and None not in fed and None not in out:
        feed = math.fsum(f[base] for f in fed)
        conversion = (
            (feed - math.fsum(o[base] for o in out)) / feed if feed > 0 else None
        )
    recycles = {}
    for name in plan.recycles:
        op = run.operation(name)
        recycles[name] = {
            "convergence": run.call(
                "recycle.RecycleConvergence.get",
                lambda op=op: int(op.RecycleConvergence),
                name=name,
            ),
            "iterations": run.call(
                "recycle.IterationNumberValue.get",
                lambda op=op: op.IterationNumberValue,
                name=name,
            ),
        }
    snapshot = {
        "components": list(order),
        "conversion": conversion,
        "streams": streams,
        "duties_kW": duties,
        "beds": beds,
        "recycles": recycles,
    }
    return snapshot, reads


def run_d1(
    session: HysysSession,
    plan: D1Plan,
    *,
    out_dir: str | Path,
    timeouts: D1Timeouts,
    log: Log,
    sleep: Callable[[float], None] = time.sleep,
    clock: Callable[[], float] = time.monotonic,
    poll_s: float = QUIESCENCE_POLL_S,
) -> D1Result:
    """D1's entry point (point 8): run the plan on the completed case that run 3's caller
    has reopened, gate it, and on stage 1 "ok" save ``base.hsc`` in ``out_dir``
    (``specification.d1_out_dir``: ``d1/<run_id>/``, point 9) with the gated manifest,
    the match report and D1's record. ``log`` receives each call's result as soon as it
    returns. Before any COM access: ``out_dir`` must not exist, a case must be open and
    the solver free."""
    if not isinstance(plan, D1Plan):
        raise TypeError("plan must be a D1Plan (specification.plan_d1)")
    if not isinstance(timeouts, D1Timeouts):
        raise TypeError("timeouts must be a D1Timeouts")
    out = Path(out_dir)
    if out.exists():
        raise SpecificationError(
            f"{out} exists: D1 overwrites nothing and deletes nothing (point 9)"
        )
    if session.case is None:
        raise SpecificationError(
            "no case is open: run 3's caller reopens the completed case before D1"
        )
    if session.held:
        raise SpecificationError(
            "the solver is held: run 3's caller hands D1 the case with the solver free"
        )
    oracle, oracle_record = _read_oracle()
    out.mkdir(parents=True)
    run = _Run(session, plan, timeouts, log, sleep, clock, poll_s, out)
    run.oracle, run.oracle_record = oracle, oracle_record
    outcome: gate.SolveOutcome | None = None
    stop: _ProtocolStop | None = None
    begun = clock()
    try:
        for block in plan.blocks:
            run.block = block.name
            run.block_seconds = seconds = getattr(timeouts, block.timeout)
            begun = clock()
            problems: list[str] = []
            with session.deadline(seconds):
                for step in block.steps:
                    run.run_step(step, problems)
            if problems:
                raise SpecificationError(problems)
            run.blocks.append(_block_entry(run, begun, "ok"))
    except _ProtocolStop as error:
        stop = error
        run.blocks.append(_block_entry(run, begun, f"stopped: {error.reason}"))
    except SessionTimeout as error:
        outcome = gate.SolveOutcome(error=error, step=run.step_word)
        last = run.solves[-1] if run.solves else None
        if last and last["block"] == run.block and last["outcome"] != "ok":
            last["outcome"] = f"timeout: {error}"  # the kill's COM error came first
        run.blocks.append(_block_entry(run, begun, f"timeout: {error}"))
    except Exception as error:
        if not gate.is_com_error(error):
            run.blocks.append(
                _block_entry(run, begun, f"error: {type(error).__name__}: {error}")
            )
            _write_record(
                run,
                status="error",
                error=error,
                stop=stop,
                gate_record=None,
                base=None,
                check=None,
            )
            raise
        outcome = gate.SolveOutcome(error=error, step=run.step_word)
        run.blocks.append(
            _block_entry(run, begun, f"COM error at {run.step_word}: {error}")
        )
    return _finish(run, outcome, stop)


def _block_entry(run: _Run, begun: float, outcome: str) -> dict[str, Any]:
    return {
        "block": run.block,
        "deadline_s": run.block_seconds,
        "seconds": round(run.clock() - begun, 6),
        "outcome": outcome,
    }


def _finish(
    run: _Run, outcome: gate.SolveOutcome | None, stop: _ProtocolStop | None
) -> D1Result:
    """The gate, then on stage 1 "ok" the save, the gated manifest, the snapshot, the
    reactor check and the match report; D1's record in every case."""
    session, plan, timeouts = run.session, run.plan, run.timeouts
    gate_path = run.out / GATE_RECORD_FILE
    run.block = "gate"
    run.block_seconds = timeouts.gate_s
    reading = outcome is None
    try:
        record = gate.run_gate(
            lookup=case_lookup(session, plan, _recorder=run),
            solver=_SeenSolver(run, lambda: run.case) if reading else None,
            inputs=plan.gate_inputs,
            outcome=outcome,
            constraints=None,
            path=gate_path,
            read_guard=(lambda: session.deadline(timeouts.gate_s)) if reading else None,
        )
    except BaseException as error:
        _write_record(
            run,
            status="error",
            error=error,
            stop=stop,
            gate_record=None,
            base=None,
            check=None,
        )
        raise
    passed = record["status"] == "ok" and stop is None and outcome is None
    match_path = run.out / MATCH_REPORT_FILE
    base = None
    check = None
    if not passed:
        why = (
            f"stage 1: {record['failure_label']}"
            if record["status"] != "ok"
            else f"the protocol stopped: {stop.reason if stop else outcome}"
        )
        _write_json(
            match_path,
            {"verdict": "failed", "reason": why, "hidden": record.get("hidden")},
        )
        status = "failed"
    else:
        run.block = "save"
        base = run.out / BASE_CASE_FILE
        try:
            run.block_seconds = timeouts.save_s
            with session.deadline(timeouts.save_s):
                run.call(
                    ("simulation_case.SaveAs.call",),
                    lambda: session.save_as(base),
                    step="write",
                )
            _wait_for_file(run, base)
            _write_json(run.out / GATED_MANIFEST_FILE, _thaw(plan.manifest))
            run.block = "snapshot"
            run.block_seconds = timeouts.snapshot_s
            with session.deadline(timeouts.snapshot_s):
                snapshot, reads = _snapshot(run)
            check = reactor_check(plan.law, plan.beds, reads)
            oracle = run.oracle
            report = match_report(
                snapshot,
                oracle=None if oracle is None else oracle.readings,
                tolerances=None if oracle is None else oracle.tolerances,
                record_exists=oracle is not None,
                reactor=check,
                law=plan.law.as_json(),
                oracle_law=None if oracle is None else oracle.law,
            )
            report["oracle_record_read"] = run.oracle_record
            report["oracle_keys_unmapped"] = (
                None if oracle is None else list(oracle.unmapped)
            )
            report["oracle_readings_bad"] = None if oracle is None else list(oracle.bad)
            report["snapshot"] = snapshot
            _write_json(match_path, report)
        except BaseException as error:
            _write_json(
                match_path,
                {
                    "verdict": "failed",
                    "reason": f"{run.block}: {type(error).__name__}: {error}",
                    "base_case_saved": base.exists(),
                },
            )
            _write_record(
                run,
                status="error",
                error=error,
                stop=stop,
                gate_record=record,
                base=base,
                check=check,
            )
            raise
        status = "ok"
    d1_path = _write_record(
        run,
        status=status,
        error=None,
        stop=stop,
        gate_record=record,
        base=base,
        check=check,
    )
    return D1Result(
        status=status,
        failure_label=record["failure_label"],
        stopped_at=stop.block if stop else None,
        gate_record=gate_path,
        d1_record=d1_path,
        match_report=match_path,
        base_case=base,
        verdict=json.loads(match_path.read_text(encoding="utf-8")).get("verdict"),
    )


def _read_oracle() -> tuple[OracleInputs | None, dict[str, Any] | None]:
    """The oracle's record at ``spec_manifest.ORACLE_RECORD_PATH``, the one named
    setting, read when D1 is called (a test passes another path through it): its match
    inputs (``specification.oracle_match_inputs``), and its path and sha256; ``(None,
    None)`` while it does not exist. A record D1 cannot read refuses before any COM
    access and before ``out_dir`` is made."""
    path = FORK_ROOT / spec_manifest.ORACLE_RECORD_PATH
    if not path.exists():
        return None, None
    data = path.read_bytes()
    try:
        record = json.loads(data.decode("utf-8"))
    except (UnicodeDecodeError, ValueError) as error:
        raise SpecificationError(
            f"the oracle's record {path} is not UTF-8 JSON: {error}"
        ) from error
    inputs = oracle_match_inputs(record)
    return inputs, {"path": str(path), "sha256": hashlib.sha256(data).hexdigest()}


def _wait_for_file(run: _Run, path: Path) -> None:
    """A bounded wait for the saved file (``save_wait_s``: a file check, not a COM call)."""
    deadline = run.clock() + run.timeouts.save_wait_s
    while not path.exists():
        if run.clock() >= deadline:
            raise SpecificationError(
                f"{path} did not appear within {run.timeouts.save_wait_s} s of SaveAs"
            )
        run.sleep(run.poll_s)


def _write_record(
    run: _Run,
    *,
    status: str,
    error: BaseException | None,
    stop: _ProtocolStop | None,
    gate_record: Mapping[str, Any] | None,
    base: Path | None,
    check: Mapping[str, Any] | None,
) -> Path:
    """``d1_record.json`` (point 9): the inputs and the base key's inputs (recorded, not
    combined into a key), the law, each object's status record, each block and each
    solve, the tags, the reactor check, the gate and how D1 ended."""
    plan = run.plan
    path = run.out / D1_RECORD_FILE
    used = set(run.uses)
    data = {
        "d1_version": D1_VERSION,
        "run_id": run.out.name,
        "run_name": plan.d0.run_name,
        "d0_run_id": plan.d0.run_id,
        "inputs": _thaw(plan.inputs),
        "timeouts": run.timeouts.record(),
        "deadline_total_s": plan.deadline_total(run.timeouts),
        "law": plan.law.as_json(),
        "law_read_back": run.law_read_back or None,
        "law_after_end": run.law_after_end or None,
        "objects": run.objects,
        "blocks": run.blocks,
        "solves": run.solves,
        "tags": run.tags,
        "reactor_check": check,
        "gate": None
        if gate_record is None
        else {
            "status": gate_record.get("status"),
            "failure_label": gate_record.get("failure_label"),
            "hidden": gate_record.get("hidden"),
        },
        "outcome": {
            "status": status,
            "stopped_at": stop.block if stop else None,
            "stop_reason": stop.reason if stop else None,
            "error": None if error is None else f"{type(error).__name__}: {error}",
        },
        "base_case": None
        if base is None or not base.exists()
        else {
            "path": str(base),
            "size": base.stat().st_size,
            "sha256": "taken by run 3's caller after its Close",
        },
        "oracle_record": run.oracle_record,
        "uses": sorted(used),
        "first_executions_used": [u for u in FIRST_EXECUTIONS_RUN3 if u in used],
        "since_verified": list(plan.since_verified),
    }
    _write_json(path, data)
    return path
