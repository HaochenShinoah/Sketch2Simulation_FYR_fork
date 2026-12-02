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
6. ``release`` with :func:`wait_quiescent`. Run 3 then reads the active law and both
   beds' sets through fresh handles. Next comes ``column_startup``: the column test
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
import uuid
from collections.abc import Callable, Iterable, Mapping
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from . import gate, spec_manifest
from .hysys import HysysSession, SessionError, SessionTimeout
from .specification import (
    BASE_CASE_FILE,
    BASIS_CODES,
    CS4_CONDITIONED_VERSION,
    CS4_PARTIAL_STOICH_VERSION,
    D1_RECORD_FILE,
    FIRST_EXECUTIONS_RUN3,
    FORK_ROOT,
    GATE_RECORD_FILE,
    GATED_MANIFEST_FILE,
    LOOKUP_WORDS,
    MATCH_REPORT_FILE,
    ORACLE_LAW_MEMBERS,
    ORACLE_LAW_VECTORS,
    RUN3_D1_VERSION,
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
    same_law_value,
    same_value,
    snapshot_readings,
)

__all__ = [
    "QUIESCENCE_POLL_S",
    "SENTINEL",
    "CS4Conditioning",
    "ConditioningEvidence",
    "ConditioningRequest",
    "D1Result",
    "observe_d1_endpoint",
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


@dataclass(frozen=True)
class ConditioningRequest:
    """Identity of the live D1 invocation passed to its one conditioning callback."""

    registration_uuid: str
    run_id: str
    manifest_sha256: str
    opened_path: Path


@dataclass(frozen=True)
class ConditioningEvidence:
    """Raw excursions and observations returned by the registered Run 6 science driver."""

    request: ConditioningRequest
    baseline: dict[str, Any]
    hot_move: dict[str, Any]
    return_move: dict[str, Any]
    returned: dict[str, Any]


@dataclass(frozen=True)
class CS4Conditioning:
    """The Run 6 host binds an authenticated D0 opening, numerical reference and hook."""

    registration_uuid: str
    opened_path: str | Path
    reference_copy: str | Path
    observe: Callable[[HysysSession, ConditioningRequest], ConditioningEvidence]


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
    if isinstance(value, float) and not math.isfinite(value):
        return str(value)
    if value is None or isinstance(value, bool | int | float | str):
        return value
    if isinstance(value, list | tuple):
        return [_short(v) for v in value][:40]
    return type(value).__name__


def _partial_values(value: Any) -> Any:
    """Freeze the complete observed prefix for a strict JSON journal, including bad raw reads."""
    if isinstance(value, Mapping):
        return {key: _partial_values(item) for key, item in value.items()}
    if isinstance(value, (tuple, list)):
        return [_partial_values(item) for item in value]
    return _short(value)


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
    observed_law: dict[str, Any] | None = None
    conditioning: dict[str, Any] | None = None
    endpoint: dict[str, Any] | None = None
    set_handle: Any = None
    last_polls: int = 0
    oracle: OracleInputs | None = None
    oracle_record: dict[str, Any] | None = None
    tags: list[dict[str, Any]] = field(default_factory=list)

    def start_endpoint(
        self, phase: str, registration_uuid: str, opened_path: str | Path
    ) -> None:
        self.endpoint = {
            "phase": phase,
            "registration_uuid": registration_uuid,
            "run_id": self.out.name,
            "opened_path": str(opened_path),
            "failed_at": "entry",
            "observations": {},
        }

    def endpoint_stage(self, stage: str, **completed: Any) -> None:
        if self.endpoint is not None:
            self.endpoint["failed_at"] = stage
            self.endpoint["observations"].update(completed)

    def endpoint_failure(self, error: BaseException) -> None:
        if self.endpoint is not None:
            self.log(
                "d1_endpoint_partial",
                _partial_values(
                    {
                        **self.endpoint,
                        "error": {"type": type(error).__name__, "message": str(error)},
                    }
                ),
            )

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
            if step.observe_law:
                try:
                    self.observed_law = _first_release_law(self)
                except Exception as error:
                    if gate.is_com_error(error):
                        raise SpecificationError(
                            f"run 3's first-release reaction evidence is unreadable: {error}"
                        ) from error
                    raise
        elif isinstance(step, BuildReactionSet):
            build_reaction_set(self, step)
        elif isinstance(step, BedGeometry):
            self.bed_geometry(step)
        elif isinstance(step, BedSet):
            try:
                self.bed_set(step)
            except Exception as error:
                version = self.plan.inputs["base_key_inputs"]["d1_version"]
                if version in (
                    RUN3_D1_VERSION,
                    CS4_PARTIAL_STOICH_VERSION,
                    CS4_CONDITIONED_VERSION,
                ) and gate.is_com_error(error):
                    raise SpecificationError(
                        f"{step.bed}: held attachment or set read-back failed: {error}"
                    ) from error
                raise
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
        if not step.matches(member, back, value):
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
    try:
        _after_end(run, step, rxn)
    except Exception as error:
        if step.run3_acceptance and gate.is_com_error(error):
            raise SpecificationError(
                f"after EndBasisChange the held set or law is unreadable: {error}"
            ) from error
        raise


def _held_stoichiometry(
    value: Any, written: tuple[float, ...], *, partial: bool
) -> str:
    """Classify a held vector without filling in any unreadable coefficient."""
    if not isinstance(value, tuple) or len(value) != len(written):
        return "mismatch"
    if any(isinstance(v, bool) or not isinstance(v, int | float) for v in value):
        return "mismatch"
    if SENTINEL not in value:
        return (
            "matched"
            if same_law_value("ReactantStoichCoefValue", value, written)
            else "mismatch"
        )
    for coefficient, expected in zip(value, written, strict=True):
        if coefficient != SENTINEL and (not partial or coefficient != expected):
            return "mismatch"
    return "deferred"


def _after_end(run: _Run, step: BuildReactionSet, rxn: Any) -> None:
    """After ``EndBasisChange``, with the solver held: the set must be the package's and
    the case's, and the law must read as written through the handle ``Reactions.Add``
    returned and then through a fresh ``Reactions.Item``. Run 3 deferred a full
    stoichiometric sentinel vector and E_FAIL on Arrhenius parameters and heat.
    The separately versioned cs4 profile also permits matching partial vectors.
    Each deferral requires a complete fresh observation after the first release."""
    law = step.law
    partial_stoichiometry = run.plan.inputs["base_key_inputs"]["d1_version"] in (
        CS4_PARTIAL_STOICH_VERSION,
        CS4_CONDITIONED_VERSION,
    )
    problems: list[str] = []

    def attempt(
        label: str,
        use: str,
        fn: Callable[[], Any],
        *,
        defer_e_fail: bool = False,
        **context: Any,
    ) -> Any:
        try:
            return run.call(use, fn, **context), None
        except Exception as error:
            codes = gate.com_codes(error)
            if codes is None or _server_gone(error):
                raise
            diagnostic = {
                "error": f"{type(error).__name__}: {error}",
                "hresult": codes[0],
                "scode": codes[1],
            }
            # com_codes returns an inner code only for DISP_E_EXCEPTION.
            if defer_e_fail and _E_FAIL in codes:
                diagnostic["deferred"] = (
                    "observed E_FAIL; mandatory after first release"
                )
            else:
                problems.append(
                    f"after EndBasisChange, {label} raised {type(error).__name__}"
                )
            return None, diagnostic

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
        members = list(law.written())
        if step.run3_acceptance:
            members.extend(
                (
                    ("BasisUnits", law.basis_units),
                    ("RateUnits", law.rate_units),
                    ("HeatOfReactionValue", None),
                )
            )
        for member, wanted in members:
            value, error = attempt(
                f"through {handle_name}, {member}",
                f"kinetic_reaction.{member}.get@after_end",
                lambda m=member, h=handle: getattr(h, m),
                handle=handle_name,
                defer_e_fail=step.run3_acceptance
                and (
                    member in ORACLE_LAW_MEMBERS.values()
                    or member == "HeatOfReactionValue"
                ),
            )
            if error is not None:
                seen[member] = error
                continue
            value = tuple(value) if isinstance(value, list | tuple) else value
            seen[member] = _short(value)
            if step.run3_acceptance and member == "ReactantStoichCoefValue":
                status = _held_stoichiometry(
                    value, law.stoichiometry, partial=partial_stoichiometry
                )
                if status == "deferred":
                    seen[member] = {
                        "value": list(value),
                        "deferred": "observed -32767 stoichiometry; mandatory after first release",
                    }
                    continue
                valid = status == "matched"
            elif member == "HeatOfReactionValue":
                valid = _number(value) is not None
            else:
                valid = step.matches(member, value, wanted)
            if not valid:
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


_E_FAIL = -2147467259


def _first_release_law(
    run: _Run, *, read_point: str = "after_first_release_quiescence"
) -> dict[str, Any]:
    """Read the one active reaction and both bed attachments on this quiescent case."""
    plan = run.plan
    first_release = read_point == "after_first_release_quiescence"
    where = "after first release" if first_release else read_point
    tag = "first_release" if first_release else read_point
    if run.session.held or run.session.case_path is None:
        raise SpecificationError(f"{where} requires the open case with the solver free")

    def require(label: str, value: Any, expected: Any) -> None:
        if not same_law_value(label, value, expected):
            raise SpecificationError(
                f"{where} {label} reads {value!r}, expected {expected!r}"
            )

    def names(label: str, value: Any) -> tuple[str, ...]:
        if isinstance(value, str):
            value = (value,)
        if not isinstance(value, list | tuple) or not all(
            isinstance(name, str) and name for name in value
        ):
            raise SpecificationError(
                f"{where} {label}: Names must return text or an ordered sequence of text names (got {type(value).__name__})"
            )
        return tuple(value)

    observed = {
        "read_point": read_point,
        "run_id": run.out.name,
        "case_path": str(run.session.case_path.resolve()),
        "d0_run_id": plan.d0.run_id,
        "manifest_sha256": plan.manifest_sha256,
        "completed_case_sha256": plan.inputs["completed_case_sha256"],
    }
    if not first_release:
        run.endpoint_stage("law", observed_law=observed)
    rpm = run.rpm()
    rset = run.call(
        "reaction_package_manager.ReactionSets.Item.get",
        lambda: rpm.ReactionSets.Item(plan.set_name),
        name=plan.set_name,
    )
    set_name = run.call("reaction_set.name.get", lambda: rset.name)
    observed["reaction_set"] = set_name
    require("reaction set", set_name, plan.set_name)
    raw_active = run.call(
        f"reaction_set.ActiveReactions.Names.get@{tag}",
        lambda: rset.ActiveReactions.Names,
    )
    observed["active_reactions"] = raw_active
    active = names("active reactions", raw_active)
    observed["active_reactions"] = list(active)
    require("active reactions", active, (plan.law.reaction,))
    reaction = observed["reaction"] = active[0]
    handle = run.call(
        "reaction_package_manager.Reactions.Item.get",
        lambda: rpm.Reactions.Item(reaction),
        name=reaction,
    )

    def read(member: str) -> Any:
        return run.call(
            f"kinetic_reaction.{member}.get@{tag}",
            lambda: _attr(handle, member),
            reaction=reaction,
            reaction_set=set_name,
        )

    values = observed["law"] = {}
    for group in (ORACLE_LAW_MEMBERS, ORACLE_LAW_VECTORS):
        for key, member in group.items():
            values[key] = read(member)
    values["reactants"] = read("Reactants.Names")
    values["reactants"] = list(names("reactants", values["reactants"]))

    # P14 resolved the COM object's default member using str(). Retain missing
    # and numeric sentinels so an unavailable endpoint name cannot look like text.
    def base_component_read():
        value = handle.BaseComponent
        if not first_release and (
            value is None or isinstance(value, (bool, int, float))
        ):
            return value
        return str(value)

    values["base_component"] = run.call(
        f"kinetic_reaction.BaseComponent.get@{tag}",
        base_component_read,
        reaction=reaction,
        reaction_set=set_name,
    )
    for key, member in (
        ("basis_code", "Basis"),
        ("basis_units", "BasisUnits"),
        ("rate_units", "RateUnits"),
        ("phase", "ReactionPhase"),
    ):
        values[key] = read(member)
    values["basis"] = next(
        (name for name, code in BASIS_CODES.items() if code == values["basis_code"]),
        None,
    )
    for key, value in values.items():
        expected = getattr(plan.law, key)
        if first_release:
            require(key, value, expected)
        elif not _law_member_observed(key, value, expected):
            raise SpecificationError(
                f"{where} {key} is unreadable or untyped: {value!r}"
            )
    heat = observed["heat_of_reaction_value"] = read("HeatOfReactionValue")
    if _number(heat) is None:
        raise SpecificationError(f"{where} HeatOfReactionValue is unreadable: {heat!r}")
    bed_sets = observed["bed_sets"] = {}
    for bed in plan.beds:
        op = run.operation(bed.hysys_name)
        attached = run.call(
            f"pfr.ReactionSet.get@{tag}",
            lambda: op.ReactionSet,
            name=bed.hysys_name,
        )
        bed_sets[bed.hysys_name] = run.call(
            "reaction_set.name.get", lambda: attached.name
        )
        if first_release:
            require(f"{bed.hysys_name}.ReactionSet", bed_sets[bed.hysys_name], set_name)
        elif (
            not isinstance(bed_sets[bed.hysys_name], str)
            or not bed_sets[bed.hysys_name].strip()
        ):
            raise SpecificationError(
                f"{where} {bed.hysys_name} has no identifiable reaction set"
            )
    return observed


def _law_member_observed(member: str, value: Any, expected: Any) -> bool:
    """A typed, attributable reading may differ from the nominal law at an endpoint."""
    if isinstance(expected, str):
        return isinstance(value, str) and bool(value.strip())
    if isinstance(expected, (tuple, list)):
        if not isinstance(value, (tuple, list)) or len(value) != len(expected):
            return False
        return all(
            _law_member_observed(member, part, wanted)
            for part, wanted in zip(value, expected, strict=True)
        )
    number = _number(value)
    return number is not None and (
        member not in ("basis_code", "phase") or number.is_integer()
    )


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


def _snapshot(
    run: _Run, *, measure_geometry: bool = False
) -> tuple[dict[str, Any], dict[str, dict[str, Any]]]:
    """D1's snapshot for the match (point 7) and the reads of the reactor check."""
    plan = run.plan
    order = plan.d0.component_order
    streams: dict[str, Any] = {}
    duties: dict[str, Any] = {}
    beds: dict[str, Any] = {}
    recycles: dict[str, Any] = {}
    reads: dict[str, dict[str, Any]] = {}
    voids: dict[str, Any] = {}
    snapshot = {
        "components": list(order),
        "streams": streams,
        "duties_kW": duties,
        "beds": beds,
        "recycles": recycles,
    }
    if measure_geometry:
        run.endpoint_stage(
            "snapshot", snapshot=snapshot, void_fractions=voids, reactor_inputs=reads
        )
    fs = run.flowsheet()
    names = _names(
        run.call(
            "flowsheet.MaterialStreams.Names.get", lambda: fs.MaterialStreams.Names
        )
    )
    for name in names:
        s = run.stream(name)
        flows = run.call(
            "material_stream.ComponentMolarFlowValue.get",
            lambda s=s: tuple(s.ComponentMolarFlowValue),
            name=name,
        )
        values = [_number(v) for v in flows]
        component_flows = None
        if len(values) == len(order) and (measure_geometry or None not in values):
            component_flows = {
                c: None if v is None else v * 3600.0
                for c, v in zip(order, values, strict=True)
            }
        state: dict[str, Any] = {}
        streams[name] = state
        if measure_geometry:
            state["flows_kgmole_h"] = component_flows
        for key, member, unit in (
            ("T_C", "Temperature", "C"),
            ("P_kPa", "Pressure", "kPa"),
            ("F_kgmole_h", "MolarFlow", "kgmole/h"),
        ):
            state[key] = _number(
                run.call(
                    f"material_stream.{member}.GetValue.call",
                    lambda s=s, member=member, unit=unit: getattr(s, member).GetValue(
                        unit
                    ),
                    name=name,
                )
            )
        state["flows_kgmole_h"] = component_flows
    energy = _names(
        run.call("flowsheet.EnergyStreams.Names.get", lambda: fs.EnergyStreams.Names)
    )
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
        }
        if not measure_geometry:
            beds[bed.hysys_name]["V_m3"] = bed.volume
        if measure_geometry:
            measured = beds[bed.hysys_name]
            measured["planned_V_m3"] = bed.volume
            volume = run.call(
                "pfr.TotalVolume.GetValue.call",
                lambda op=op: op.TotalVolume.GetValue("m3"),
                name=bed.hysys_name,
            )
            measured["V_m3"] = _number(volume)
            for key, member in (
                ("void_fraction", "VoidFraction"),
                ("dP_kPa", "PressureDropValue"),
                ("segments", "NumberOfSegments"),
            ):
                measured[key] = _number(
                    run.call(
                        f"pfr.{member}.get",
                        lambda op=op, member=member: getattr(op, member),
                        name=bed.hysys_name,
                    )
                )
                if key == "void_fraction":
                    voids[bed.hysys_name] = measured[key]
            if (
                measured["V_m3"] is None
                or measured["V_m3"] <= 0
                or measured["void_fraction"] is None
                or not 0 < measured["void_fraction"] <= 1
                or measured["dP_kPa"] is None
                or measured["segments"] is None
                or not measured["segments"].is_integer()
                or measured["segments"] < 1
            ):
                raise SpecificationError(
                    f"invalid measured geometry on {bed.hysys_name}: {measured}"
                )
        for stream in (bed.inlet, bed.outlet):
            state = streams.get(stream, {})
            entry = {
                "T_C": state.get("T_C"),
                "P_kPa": state.get("P_kPa"),
                "flows": state.get("flows_kgmole_h"),
            }
            reads[stream] = entry
            if plan.law.basis == "concentration":
                s = run.stream(stream)
                entry["molar_density"] = _number(
                    run.call(
                        "material_stream.MolarDensity.GetValue.call",
                        lambda s=s: s.MolarDensity.GetValue("kgmole/m3"),
                        name=stream,
                    )
                )
    base = plan.law.base_component
    fed = [streams.get(n, {}).get("flows_kgmole_h") for n in plan.reactor_feeds]
    out = [streams.get(n, {}).get("flows_kgmole_h") for n in plan.reactor_outlets]
    conversion = None
    if (
        fed
        and out
        and all(
            state is not None and (not measure_geometry or state.get(base) is not None)
            for state in (*fed, *out)
        )
    ):
        feed = math.fsum(f[base] for f in fed)
        conversion = (
            (feed - math.fsum(o[base] for o in out)) / feed if feed > 0 else None
        )
    snapshot["conversion"] = conversion
    for name in plan.recycles:
        op = run.operation(name)
        row = recycles[name] = {}
        row["convergence"] = run.call(
            "recycle.RecycleConvergence.get",
            lambda op=op: int(op.RecycleConvergence),
            name=name,
        )
        row["iterations"] = run.call(
            "recycle.IterationNumberValue.get",
            lambda op=op: op.IterationNumberValue,
            name=name,
        )
    # Historical snapshots retain their original field order.
    return {
        k: snapshot[k]
        for k in (
            "components",
            "conversion",
            "streams",
            "duties_kW",
            "beds",
            "recycles",
        )
    }, reads


_P16_REFERENCE_SHA256 = (
    "7e2160c545fc4639c91d114e0982b6bf3a0890fda8aaf3a499f9a6cc6dc4027e"
)


def _conditioned_identity(
    session: HysysSession, plan: D1Plan, registration_uuid: str, opened_path: str | Path
) -> Path:
    if plan.inputs["base_key_inputs"]["d1_version"] != CS4_CONDITIONED_VERSION:
        raise SpecificationError("this observation requires the Run 6 cs4 procedure")
    try:
        valid_uuid = (
            isinstance(registration_uuid, str)
            and str(uuid.UUID(registration_uuid)) == registration_uuid
        )
    except ValueError:
        valid_uuid = False
    if not valid_uuid:
        raise SpecificationError("Run 6 requires a canonical registration UUID")
    opened = Path(opened_path).resolve()
    if (
        session.case is None
        or session.held
        or session.case_path is None
        or session.case_path.resolve() != opened
    ):
        raise SpecificationError(
            "Run 6 requires the registered open case with solver free"
        )
    return opened


def _free_idle(run: _Run) -> None:
    solver = _SeenSolver(run, lambda: run.case)
    if solver.CanSolve is not True or solver.IsSolving is not False:
        raise SpecificationError(f"{run.block} requires an observed free, idle solver")


def _heater_at(raw: Any, target: float) -> bool:
    value = _number(raw)
    return value is not None and abs(value - target) <= 1e-9


def _conditioning_snapshot(
    section: Mapping[str, Any], oracle: OracleInputs, plan: D1Plan
) -> None:
    """Check the complete recorded roster, including misses in an untouched baseline."""
    if section["problems"] != []:
        raise SpecificationError("Run 6 checkpoint reported failed fixed controls")
    controls, snapshot = section["controls"], section["snapshot"]
    if (
        controls.get("read_errors")
        or controls["can_solve"] is not True
        or controls["is_solving"] is not False
        or snapshot["converged"] is not True
        or snapshot["column"]["converged"] is not True
        or snapshot["column"]["products_known"] is not True
    ):
        raise SpecificationError("Run 6 checkpoint lacks a free, idle, converged case")
    if (
        snapshot["package"] != "SRK"
        or tuple(snapshot["components"]) != plan.d0.component_order
        or snapshot["unknown_streams"] != []
        or not _heater_at(snapshot["streams"]["Heated Feed"]["T_C"], 600.0)
        or set(snapshot["recycles"]) != set(plan.recycles)
    ):
        raise SpecificationError("Run 6 checkpoint lacks its registered nominal state")
    sensitivity_names = {"Flow", "Temp", "Pres", "Comp", "Enth", "VapFrac"}
    for name, read in snapshot["recycles"].items():
        values = read["sensitivities"]
        if (
            read["ignored"] is not False
            or _number(read["convergence"]) != 1
            or _number(read["max"]) != 100
            or set(values) != sensitivity_names
            or any(_number(x) != 1 for x in values.values())
        ):
            raise SpecificationError(
                f"Run 6 checkpoint has invalid recycle settings on {name}"
            )
    readings = section["readings"]
    if len(readings) != len(oracle.readings) or {
        row["label"] for row in readings
    } != set(oracle.readings):
        raise SpecificationError("Run 6 checkpoint lacks the complete P16 roster")
    reactor = snapshot["reactor"]
    physical = snapshot_readings(
        {
            **snapshot,
            "conversion": reactor["conversion"],
            "beds": {
                bed.hysys_name: {
                    "outlet_T_C": reactor["beds"][bed.hysys_name]["T_out_C"]
                }
                for bed in plan.beds
            },
        }
    )
    for row in readings:
        label, observed = row["label"], _number(row["observed"])
        target, band = oracle.readings[label], oracle.tolerances[label]
        saved = row["saved"]
        if (
            observed is None
            or _number(physical.get(label)) != observed
            or _number(row["band"]) != band
            or _number(saved["target"]) != target
            or isinstance(saved["signed_delta"], bool)
            or saved["signed_delta"] != observed - target
            or saved["within"] is not (abs(observed - target) <= band)
        ):
            raise SpecificationError(
                f"Run 6 checkpoint invalid P16 observation for {label}"
            )


def _conditioning_move(row: Mapping[str, Any], target: float, plan: D1Plan) -> None:
    """Check the held and released readbacks and the solved column and recycles."""
    release = row["release"]
    follow = row.get("column")
    targets = [
        row[name] for name in ("target_C", "held_read_C", "read_after_release_C")
    ]
    recycle = row["recycles"]
    if (
        row["checkpoint_reached"] is not True
        or row["held"] is not False
        or "error" in row
        or row.get("control_errors")
        or row.get("unavailable_readings")
        or any(not _heater_at(value, target) for value in targets)
        or release["can_solve"] is not True
        or _number(release["idle_s"]) is None
        or release["idle_s"] < 0
        or row["column_converged"] is not True
        or row["products_known"] is not True
        or set(recycle) != set(plan.recycles)
        or any(_number(value) != 1 for value in recycle.values())
        or _number(row["conversion"]) is None
        or any(_number(row["exits"][bed.hysys_name]) is None for bed in plan.beds)
        or (
            follow is not None
            and (
                follow["run"] != "ok"
                or follow["converged"] is not True
                or _number(follow["idle"]) is None
                or follow["idle"] < 0
            )
        )
    ):
        raise SpecificationError(f"Run 6 lacks a complete verified {target:g} C move")


def _condition_after_recycles(run: _Run, protocol: CS4Conditioning) -> None:
    """Use only the result of the callback for this case and this invocation."""
    if run.observed_law is None or run.oracle is None:
        raise SpecificationError(
            "conditioning requires the verified P16 copy and first-release law observation"
        )
    case = run.case
    opened = _conditioned_identity(
        run.session, run.plan, protocol.registration_uuid, protocol.opened_path
    )
    request = ConditioningRequest(
        protocol.registration_uuid, run.out.name, run.plan.manifest_sha256, opened
    )
    run.block = "conditioning"
    evidence = protocol.observe(run.session, request)
    if (
        not isinstance(evidence, ConditioningEvidence)
        or evidence.request is not request
        or evidence.baseline is evidence.returned
        or run.case is not case
        or run.session.case_path != opened
    ):
        raise SpecificationError(
            "Run 6 conditioning did not return evidence for this open case"
        )
    try:
        _conditioning_snapshot(evidence.baseline, run.oracle, run.plan)
        _conditioning_move(evidence.hot_move, 605.0, run.plan)
        _conditioning_move(evidence.return_move, 600.0, run.plan)
        _conditioning_snapshot(evidence.returned, run.oracle, run.plan)
    except (KeyError, TypeError, AttributeError) as error:
        raise SpecificationError(
            f"incomplete Run 6 conditioning evidence: {error}"
        ) from error
    move = evidence.return_move
    survey = evidence.returned["snapshot"]["reactor"]
    if move["conversion"] != survey["conversion"] or any(
        move["exits"][bed.hysys_name] != survey["beds"][bed.hysys_name]["T_out_C"]
        for bed in run.plan.beds
    ):
        raise SpecificationError("returned move contradicts the settled nominal survey")
    run.conditioning = {
        "registration_uuid": request.registration_uuid,
        "run_id": request.run_id,
        "opened_path": str(opened),
        "manifest_sha256": request.manifest_sha256,
        "baseline": evidence.baseline,
        "hot_move": evidence.hot_move,
        "return_move": evidence.return_move,
        "returned": evidence.returned,
    }
    with run.session.deadline(run.timeouts.read_s):
        _free_idle(run)
    if run.session.held:
        raise SpecificationError("Run 6 conditioning left the session hold active")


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
    conditioning: CS4Conditioning | None = None,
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
    conditioned = (
        plan.inputs["base_key_inputs"]["d1_version"] == CS4_CONDITIONED_VERSION
    )
    if conditioned:
        if not isinstance(conditioning, CS4Conditioning) or not callable(
            conditioning.observe
        ):
            raise SpecificationError(
                "Run 6 requires its registered conditioning procedure"
            )
        _conditioned_identity(
            session, plan, conditioning.registration_uuid, conditioning.opened_path
        )
        tail = plan.blocks[-4:]
        expected_blocks = ("close:RCY-1", "column:RCY-1", "close:RCY-2", "column:RCY-2")
        if (
            plan.closure_order != ("RCY-1", "RCY-2")
            or tuple(block.name for block in tail) != expected_blocks
            or any(
                block.steps[-1:] != (RecycleTest(name),)
                for block, name in zip(tail[1::2], plan.recycles, strict=True)
            )
        ):
            raise SpecificationError(
                "Run 6 requires both ordered recycle closure tests"
            )
        oracle, oracle_record = _conditioned_oracle(conditioning.reference_copy)
    else:
        if conditioning is not None:
            raise SpecificationError("conditioning supplied to an ordinary D1 plan")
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
    else:
        if conditioning is not None:
            try:
                _condition_after_recycles(run, conditioning)
            except Exception as error:
                _write_record(
                    run,
                    status="error",
                    error=error,
                    stop=None,
                    gate_record=None,
                    base=None,
                    check=None,
                )
                raise
    return _finish(run, outcome, stop)


def _block_entry(run: _Run, begun: float, outcome: str) -> dict[str, Any]:
    return {
        "block": run.block,
        "deadline_s": run.block_seconds,
        "seconds": round(run.clock() - begun, 6),
        "outcome": outcome,
    }


def _match_observations(
    run: _Run, *, phase: str | None = None, registration_uuid: str | None = None
) -> dict[str, Any]:
    """Read this case and compare the observed law and values with the numerical reference."""
    run.block = f"{phase}_endpoint" if phase is not None else "snapshot"
    run.block_seconds = run.timeouts.snapshot_s
    with run.session.deadline(run.timeouts.snapshot_s):
        run.endpoint_stage("law")
        law = (
            run.observed_law
            if phase is None
            else _first_release_law(run, read_point=run.block)
        )
        snapshot, reads = _snapshot(run, measure_geometry=phase is not None)
    if phase is not None and law is None:
        raise SpecificationError(f"{phase}: no fresh endpoint law observation")
    # The approved reactor fixture uses the specified law and bed geometry.
    # Its independent stream conditions and the oracle law comparison are observed.
    run.endpoint_stage("reactor_check")
    check = reactor_check(run.plan.law, run.plan.beds, reads)
    run.endpoint_stage("comparison", reactor_check=check)
    oracle = run.oracle
    report = match_report(
        snapshot,
        oracle=None if oracle is None else oracle.readings,
        tolerances=None if oracle is None else oracle.tolerances,
        record_exists=oracle is not None,
        reactor=check,
        law=law["law"] if law is not None else None,
        oracle_law=None if oracle is None else oracle.law,
        observed_bed_sets=law["bed_sets"] if phase is not None else None,
        expected_bed_sets={bed.hysys_name: run.plan.set_name for bed in run.plan.beds}
        if phase is not None
        else None,
    )
    if oracle is not None and law is None:
        report["verdict"] = "incomplete"
        report["reason"] = (
            "no first-release observation of the active law and both bed sets"
        )
    report.update(
        oracle_record_read=run.oracle_record,
        oracle_keys_unmapped=None if oracle is None else list(oracle.unmapped),
        oracle_readings_bad=None if oracle is None else list(oracle.bad),
        snapshot=snapshot,
    )
    if phase is not None:
        report.update(
            phase=phase,
            registration_uuid=registration_uuid,
            run_id=run.out.name,
            oracle_record=run.oracle_record["path"],
            opened_path=law["case_path"],
            observed_law=law,
            void_fractions={
                name: bed["void_fraction"] for name, bed in snapshot["beds"].items()
            },
            reactor_inputs=reads,
        )
        run.endpoint_stage("comparison", match_report=report)
        if report["verdict"] == "incomplete":
            run.endpoint_failure(SpecificationError(report["reason"]))
    return report


def observe_d1_endpoint(
    session: HysysSession,
    plan: D1Plan,
    *,
    registration_uuid: str,
    run_id: str,
    opened_path: str | Path,
    reference_copy: str | Path,
    phase: str,
    timeouts: D1Timeouts,
    log: Log,
) -> dict[str, Any]:
    """Read an already opened Run 6 endpoint. Gate failure ends the observation.

    This function creates no file. Its caller authenticates the opened bytes,
    performs the independent plant/C3.1 survey and closes the case.
    """
    if phase not in ("producer", "reopened"):
        raise SpecificationError("endpoint phase must be producer or reopened")
    if (
        not isinstance(run_id, str)
        or not run_id
        or run_id in (".", "..")
        or Path(run_id).name != run_id
    ):
        raise SpecificationError("Run 6 requires the D1 run id")
    if not isinstance(timeouts, D1Timeouts):
        raise TypeError("timeouts must be a D1Timeouts")
    opened = _conditioned_identity(session, plan, registration_uuid, opened_path)
    run = _Run(
        session,
        plan,
        timeouts,
        log,
        time.sleep,
        time.monotonic,
        QUIESCENCE_POLL_S,
        Path(run_id),
    )
    run.start_endpoint(phase, registration_uuid, opened)
    try:
        run.oracle, run.oracle_record = _conditioned_oracle(reference_copy)
        run.block = f"{phase}_entry"
        with session.deadline(timeouts.read_s):
            _free_idle(run)
        run.block = f"{phase}_gate"
        run.endpoint_stage("gate")
        gate_record = gate.run_gate(
            lookup=case_lookup(session, plan, _recorder=run),
            solver=_SeenSolver(run, lambda: run.case),
            inputs=plan.gate_inputs,
            read_guard=lambda: session.deadline(timeouts.gate_s),
        )
        run.endpoint_stage("gate", gate=gate_record)
        report = None
        if gate_record["status"] == "ok":
            report = _match_observations(
                run, phase=phase, registration_uuid=registration_uuid
            )
        else:
            run.endpoint_failure(
                SpecificationError(f"stage 1: {gate_record['failure_label']}")
            )
    except Exception as error:
        run.endpoint_failure(error)
        raise
    return {
        "registration_uuid": registration_uuid,
        "run_id": run_id,
        "phase": phase,
        "opened_path": str(opened),
        "gate": gate_record,
        "match_report": report,
        **{
            key: None if report is None else report[key]
            for key in (
                "observed_law",
                "void_fractions",
                "reactor_inputs",
                "reactor_check",
            )
        },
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
    if run.conditioning is not None:
        run.start_endpoint(
            "producer",
            run.conditioning["registration_uuid"],
            run.conditioning["opened_path"],
        )
        run.endpoint_stage("gate")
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
        run.endpoint_stage("gate", gate=record)
    except BaseException as error:
        run.endpoint_failure(error)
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
        run.endpoint_failure(SpecificationError(why))
        _write_json(
            match_path,
            {
                "verdict": "incomplete" if run.endpoint is not None else "failed",
                "reason": why,
                "hidden": record.get("hidden"),
            },
        )
        status = "failed"
    else:
        run.block = "save"
        run.endpoint_stage("save")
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
            if run.conditioning is None:
                report = _match_observations(run)
            else:
                report = _match_observations(
                    run,
                    phase="producer",
                    registration_uuid=run.conditioning["registration_uuid"],
                )
            check = report["reactor_check"]
            _write_json(match_path, report)
        except BaseException as error:
            run.endpoint_failure(error)
            _write_json(
                match_path,
                {
                    "verdict": "incomplete" if run.endpoint is not None else "failed",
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
        status = "failed" if report["verdict"] == "incomplete" else "ok"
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


def _conditioned_oracle(
    reference_copy: str | Path,
) -> tuple[OracleInputs, dict[str, Any]]:
    if (
        not isinstance(reference_copy, (str, Path))
        or Path(reference_copy).resolve().suffix.lower() != ".json"
    ):
        raise SpecificationError("Run 6 requires its registered numerical working copy")
    inputs, identity = _read_oracle(reference_copy)
    if (
        inputs is None
        or identity is None
        or len(inputs.readings) != 208
        or set(inputs.readings) != set(inputs.tolerances)
        or sum(value == 0 for value in inputs.tolerances.values()) != 55
        or inputs.bad
    ):
        raise SpecificationError(
            "Run 6 requires all 208 P16 bands including 55 exact values"
        )
    return inputs, identity


ORACLE_RECORD_PATH = Path("tools/hysys_probes/results/probe16_cs4_oracle.json")
"""The oracle's record (probe 16, run 1e), which gave cs4's two bed volumes (point 4),
relative to the fork's root: the one named setting for the oracle's path, which D1 reads
when it is called. Moved here from ``spec_manifest`` on 2 December (amendment 16B, H5);
``spec_manifest.ORACLE_RECORD_PATH``, when set, overrides it (:func:`oracle_record_path`)."""


def oracle_record_path() -> str | Path:
    """The path D1 reads the oracle's record from: ``spec_manifest.ORACLE_RECORD_PATH``
    when a bench run driver or a test has set it (a copy of the record), else
    :data:`ORACLE_RECORD_PATH`."""
    override = spec_manifest.ORACLE_RECORD_PATH
    return ORACLE_RECORD_PATH if override is None else override


def _read_oracle(
    reference_copy: str | Path | None = None,
) -> tuple[OracleInputs | None, dict[str, Any] | None]:
    """The oracle's record at :func:`oracle_record_path`, the one named setting, read
    when D1 is called (a test passes another path through it): its match inputs
    (``specification.oracle_match_inputs``), and its path and sha256; ``(None, None)``
    while it does not exist. A record D1 cannot read refuses before any COM access and
    before ``out_dir`` is made."""
    path = FORK_ROOT / oracle_record_path()
    if reference_copy is not None:
        path = Path(reference_copy).resolve(strict=True)
        protected = FORK_ROOT / "tools/hysys_probes/results"
        for name in (
            "probe16_cs4_oracle.json",
            "probe16_cs4_oracle.hsc",
            "probe11_cs4_oracle.hsc",
        ):
            original = protected / name
            if original.exists() and path.samefile(original):
                raise SpecificationError(
                    "Run 6 requires a distinct P16 numerical working copy"
                )
    if not path.exists():
        return None, None
    data = path.read_bytes()
    digest = hashlib.sha256(data).hexdigest()
    if reference_copy is not None and digest != _P16_REFERENCE_SHA256:
        raise SpecificationError(
            "Run 6 numerical working copy differs from registered P16"
        )
    try:
        record = json.loads(data.decode("utf-8"))
    except (UnicodeDecodeError, ValueError) as error:
        raise SpecificationError(
            f"the oracle's record {path} is not UTF-8 JSON: {error}"
        ) from error
    inputs = oracle_match_inputs(record)
    return inputs, {"path": str(path), "sha256": digest}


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
        "d1_version": plan.inputs["base_key_inputs"]["d1_version"],
        "run_id": run.out.name,
        "run_name": plan.d0.run_name,
        "d0_run_id": plan.d0.run_id,
        "inputs": _thaw(plan.inputs),
        "timeouts": run.timeouts.record(),
        "deadline_total_s": plan.deadline_total(run.timeouts),
        "law": plan.law.as_json(),
        "law_read_back": run.law_read_back or None,
        "observed_law": run.observed_law,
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
    if plan.inputs["base_key_inputs"]["d1_version"] == CS4_CONDITIONED_VERSION:
        data["conditioning"] = run.conditioning
        data["deadline_scope"] = (
            "core D1 blocks; the host bounds the science hook separately"
        )
    _write_json(path, data)
    return path
