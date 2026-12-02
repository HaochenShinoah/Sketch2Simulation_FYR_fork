"""Held writes: a set of checked proposals written under the solver hold, then one release.

Brief B-S1, step 6. :func:`write_held` writes every proposal inside the hold
(``solver.CanSolve.put``: many writes, one solve on release), logs each write with its
outcome, records a COM error on one write without stopping the others, releases under a
deadline (``session.deadline``: the session kills only its own HYSYS when the release
outlasts it) and waits for the solve to settle (``solver.IsSolving.get`` read until
False, inside the same deadline). A release that outlasts its deadline is logged and its
``SessionTimeout`` raised again, for the loop to decide.

A proposal names its object by kind and HYSYS name; :data:`TARGET_WORDS` maps the kind
to the lookup's word (a unit's kind goes to ``operation``). Its member is a dotted path:
for ``put`` the last name is set, for ``call`` the last name is called with the value and
the unit (``Temperature.SetValue(value, "C")``, ``ComponentMolarFraction.SetValues(list,
"")``, ``Goal.SetValue(value, "kgmole/h")``).

Each write is logged before it is made (``write_begin``), so a write that blocks leaves
its proposal in the log. A member that HYSYS may drop under the hold
(:data:`NOT_UNDER_HOLD`: ``NumberOfTrays`` is negative there, ``CondenserType`` untested)
is never written here; it is recorded as a failed write, for the caller to write with
the solver free. The settle poll checks its own time and leaves once the deadline has
passed, so the session's deadline raises; when it does not, :class:`SessionTimeout` is
raised here. A release that raises carries the :class:`WriteResult` as the error's
``write_result``.
"""

from __future__ import annotations

import datetime as dt
import json
import math
import time
from collections.abc import Callable, Iterator, Mapping, Sequence
from contextlib import contextmanager
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from ..hysys import SessionError, SessionTimeout
from .proposals import Proposal
from .status import Lookup

TARGET_WORDS = {
    "material_stream": "stream",
    "energy_stream": "energy_stream",
    "column_flowsheet": "column_flowsheet",
    "column_specification": "column_specification",
    "tray_section": "tray_section",
    "condenser": "condenser",
    "reboiler": "reboiler",
}
SETTLE_POLL_S = 0.25
SOLVER_FREE = frozenset({"SplitsValue"})
"""Members the door writes with the solver free, after a held batch's release: a tee's
split written under a held solver can be dropped without an error, and later held writes
with it (registry ``tee.SplitsValue.put.2``, negative); with the solver free it is taken
(``tee.SplitsValue.put.3``). After such writes the door waits until the solver is idle,
then reads back; a read-back that is empty or differs is a failed write."""
NOT_UNDER_HOLD = frozenset({"NumberOfTrays", "CondenserType"})
"""Members not written under the hold: ``tray_section.NumberOfTrays.put.4`` is negative
under it (registry) and ``condenser.CondenserType.put`` was verified only with the
solver running (P2)."""


@dataclass
class WriteOutcome:
    proposal: Proposal
    ok: bool
    error: dict[str, Any] | None = None
    began_utc: str | None = None

    def record(self) -> dict[str, Any]:
        return {**self.proposal.record(), "ok": self.ok, "error": self.error}


@dataclass
class WriteResult:
    outcomes: list[WriteOutcome] = field(default_factory=list)
    release_s: float | None = None
    settle_reads: int = 0
    timed_out: bool = False

    @property
    def failed(self) -> list[WriteOutcome]:
        return [o for o in self.outcomes if not o.ok]

    def record(self) -> dict[str, Any]:
        return {
            "writes": [o.record() for o in self.outcomes],
            "failed": len(self.failed),
            "release_s": self.release_s,
            "settle_reads": self.settle_reads,
            "timed_out": self.timed_out,
        }


def _utc() -> str:
    return dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%S.%fZ")


def _error(error: BaseException) -> dict[str, Any]:
    record: dict[str, Any] = {"class": type(error).__name__, "text": str(error)[:300]}
    hresult = getattr(error, "hresult", None)
    if hresult is not None:
        record["hresult"] = hresult
    excepinfo = getattr(error, "excepinfo", None)
    if isinstance(excepinfo, tuple) and len(excepinfo) > 5:
        record["scode"] = excepinfo[5]
    return record


def target(lookup: Lookup, proposal: Proposal) -> Any:
    return lookup(
        TARGET_WORDS.get(proposal.object_kind, "operation"), proposal.object_name
    )


def apply(obj: Any, proposal: Proposal) -> None:
    """Write one proposal on its object (no hold handling here)."""
    *path, last = proposal.member.split(".")
    for name in path:
        obj = getattr(obj, name)
    value = proposal.value
    if proposal.access == "put":
        setattr(obj, last, tuple(value) if isinstance(value, list) else value)
    elif proposal.access == "call":
        getattr(obj, last)(
            list(value) if isinstance(value, tuple) else value, proposal.unit
        )
    else:
        raise ValueError(f"access {proposal.access!r} is neither put nor call")


def write_held(
    session: Any,
    lookup: Lookup,
    proposals: Sequence[Proposal],
    *,
    release_deadline_s: float,
    log: Callable[[str, dict], None],
    sleep: Callable[[float], None] = time.sleep,
    clock: Callable[[], float] = time.monotonic,
) -> WriteResult:
    """Write ``proposals`` under one hold and release once (see the module's text)."""
    result = WriteResult()
    log("hold", {"proposals": len(proposals)})
    session.hold()
    try:
        for proposal in proposals:
            last = proposal.member.split(".")[-1]
            if last in NOT_UNDER_HOLD | SOLVER_FREE:
                outcome = WriteOutcome(
                    proposal,
                    False,
                    {
                        "class": "NotUnderHold",
                        "text": f"{last} is written with the solver free, not under the hold",
                    },
                )
                result.outcomes.append(outcome)
                log("write", outcome.record())
                continue
            log("write_begin", proposal.record())
            began = _utc()
            try:
                apply(target(lookup, proposal), proposal)
            except Exception as error:  # noqa: BLE001 - one failed write does not stop the others
                outcome = WriteOutcome(proposal, False, _error(error), began)
            else:
                outcome = WriteOutcome(proposal, True, None, began)
            result.outcomes.append(outcome)
            log("write", outcome.record())
    finally:
        started = clock()
        try:
            still_solving = False
            with session.deadline(release_deadline_s):
                session.release()
                while True:
                    result.settle_reads += 1
                    if not bool(session.case.Solver.IsSolving):
                        break
                    if clock() - started > release_deadline_s:
                        still_solving = True  # the session's deadline raises on leaving
                        break
                    sleep(SETTLE_POLL_S)
            if still_solving:
                raise SessionTimeout(
                    f"the solve had not settled {release_deadline_s} s after the release"
                    " (IsSolving still true)"
                )
        except SessionTimeout as error:
            result.timed_out = True
            result.release_s = round(clock() - started, 3)
            log(
                "release_timeout",
                {"seconds": release_deadline_s, "error": _error(error)},
            )
            error.write_result = result  # type: ignore[attr-defined]
            raise
        except SessionError as error:
            result.release_s = round(clock() - started, 3)
            log("release_error", {"error": _error(error)})
            error.write_result = result  # type: ignore[attr-defined]
            raise
        result.release_s = round(clock() - started, 3)
        log(
            "release",
            {"seconds": result.release_s, "settle_reads": result.settle_reads},
        )
    return result


def _solver_free(proposal: Proposal) -> bool:
    """Whether the door writes this member with the solver free (:data:`SOLVER_FREE`)."""
    return proposal.member.split(".")[-1] in SOLVER_FREE


def _settle(door: Any, *, release: bool) -> dict[str, Any]:
    """Release the solver (when asked) and read ``solver.IsSolving`` until it is False,
    under the door's release deadline (as :func:`write_held` does after its writes)."""
    session, clock = door.session, door.clock
    started, reads, still_solving = clock(), 0, False
    with session.deadline(door.release_deadline_s):
        if release:
            session.release()
        while True:
            reads += 1
            if not bool(session.case.Solver.IsSolving):
                break
            if clock() - started > door.release_deadline_s:
                still_solving = True  # the session's deadline raises on leaving
                break
            door.sleep(SETTLE_POLL_S)
    seconds = round(clock() - started, 3)
    if still_solving:
        raise SessionTimeout(
            f"the solve had not settled {door.release_deadline_s} s after the"
            f" {'release' if release else 'write'} (IsSolving still true)"
        )
    return {"seconds": seconds, "settle_reads": reads}


# -- the door (STRUCTURE.md, section 7; BRIEF_B-S1_builder.md, task 4) ---------------------

READ_BACK_S = 60.0
"""The deadline of the read-back after a release (an operational limit)."""
REL_TOL = 1e-6
"""The tolerance of the read-back's comparison: B-S1's save-and-reopen tolerance."""
WRITE_LOG = "write_log.jsonl"
PROPOSALS_LOG = "proposals.jsonl"


class DoorRefused(RuntimeError):
    """A block call whose member the registry does not verify for its kind and access."""


@dataclass
class DoorItem:
    """One value offered to the door: the proposal, its template slot (None only for a
    code action of source ``repair``: a switch, an activation, a cap) and its reason."""

    proposal: Proposal
    slot: Any = None
    reason: str = ""
    by: str | None = None
    call_id: str | None = None


@dataclass
class DoorResult:
    """What one passage through the door did: the write-log lines by sequence number,
    the refused items with their problems, and the release's own record."""

    lines: list[dict[str, Any]] = field(default_factory=list)
    refused: list[tuple[DoorItem, list[str]]] = field(default_factory=list)
    write: WriteResult | None = None
    passed: list[DoorItem] = field(default_factory=list)

    @property
    def written(self) -> list[Proposal]:
        """The proposals whose write did not raise."""
        return [
            item.proposal for item, line in zip(self.passed, self.lines) if line["ok"]
        ]

    @property
    def failed(self) -> list[dict[str, Any]]:
        """Lines whose write raised, or whose read-back differs from the written value."""
        return [
            line
            for line in self.lines
            if not line["ok"] or line["read_back_ok"] is False
        ]


def same_value(written: Any, read: Any) -> bool:
    """A written value against its read-back: numbers within ``REL_TOL``, lists item by
    item, anything else by equality."""
    if isinstance(written, (list, tuple)) and isinstance(read, (list, tuple)):
        return len(written) == len(read) and all(
            same_value(a, b) for a, b in zip(written, read)
        )
    if isinstance(written, bool) or isinstance(read, bool):
        return bool(written) == bool(read)
    if isinstance(written, (int, float)) and isinstance(read, (int, float)):
        return math.isclose(float(written), float(read), rel_tol=REL_TOL, abs_tol=1e-9)
    return written == read


class Door:
    """The only code of the build stage that changes the open case (``STRUCTURE.md``
    section 7). Every value is checked first (``check_proposal`` for a value on a slot;
    for a code action of source ``repair`` without a slot, the registry and the
    reference), logged in ``proposals.jsonl`` before any write (with ``problems`` and the
    ``written_seq`` it will get), written (under one hold with one release, or with the
    solver free), read back after the release through a member the registry verifies
    for the read, and logged as one line of ``write_log.jsonl`` per write attempt. A
    read-back that differs counts as a failed write; a member without a verified read
    gets ``read_back`` null. ``web`` is refused in a closed-book run. A step's sequence of
    calls goes through :meth:`block`."""

    def __init__(
        self,
        session: Any,
        lookup: Lookup,
        out_dir: Path,
        *,
        registry: Any,
        defaults: Mapping[str, Any],
        log: Callable[[str, dict], None],
        book: str = "closed",
        release_deadline_s: float = 120.0,
        read_back_s: float = READ_BACK_S,
        sleep: Callable[[float], None] = time.sleep,
        clock: Callable[[], float] = time.monotonic,
    ) -> None:
        if book not in ("closed", "open"):
            raise ValueError(f"book {book!r} is neither closed nor open")
        self.session, self.lookup, self.out_dir = session, lookup, Path(out_dir)
        self.registry, self.defaults, self.log, self.book = (
            registry,
            defaults,
            log,
            book,
        )
        self.release_deadline_s, self.read_back_s = release_deadline_s, read_back_s
        self.sleep, self.clock = sleep, clock
        self.seq = 0
        self.holds = 0
        self.out_dir.mkdir(parents=True, exist_ok=True)

    # -- the checks -------------------------------------------------------------------
    def problems(self, item: DoorItem) -> list[str]:
        from .proposals import SOURCES, check_proposal

        p = item.proposal
        problems: list[str] = []
        if p.source == "web" and self.book != "open":
            problems.append("origin web is refused in a closed-book run")
        if item.slot is None:
            if p.source != "repair":
                problems.append(
                    f"{p.object_kind}.{p.member}: no template slot; only a code action of"
                    " source repair is written without one"
                )
            if p.source not in SOURCES:
                problems.append(f"source {p.source!r} is not one of {SOURCES}")
            if not p.ref:
                problems.append("the proposal names no reference")
            if not self.registry.is_verified(p.object_kind, p.member, p.access):
                problems.append(
                    f"{p.object_kind}.{p.member} ({p.access}) is not verified in the registry"
                )
            return problems
        return problems + check_proposal(p, self.registry, item.slot, self.defaults)

    # -- the logs ---------------------------------------------------------------------
    def _append(self, name: str, record: Mapping[str, Any]) -> None:
        with open(self.out_dir / name, "a", encoding="utf-8", newline="\n") as handle:
            handle.write(json.dumps(dict(record), default=str) + "\n")

    # -- the read-back ----------------------------------------------------------------
    def _column_of(self, proposal: Proposal) -> str:
        return proposal.object_name.rsplit("/", 1)[0]

    def read_back(self, proposal: Proposal) -> tuple[Any, bool | None]:
        """The value read after the release, and whether it equals the written value;
        (None, None) when the registry verifies no read of the member."""
        kind, member, access = proposal.object_kind, proposal.member, proposal.access
        verified = self.registry.is_verified
        try:
            if kind == "column_specification" and member == "IsActive":
                if not verified(
                    "column_flowsheet", "ActiveSpecifications.Names", "get"
                ):
                    return None, None
                column = self._column_of(proposal)
                names = self.lookup(
                    "column_flowsheet", column
                ).ActiveSpecifications.Names
                names = (
                    ()
                    if names is None
                    else ((names,) if isinstance(names, str) else tuple(names))
                )
                spec = proposal.object_name.rsplit("/", 1)[1]
                read = spec in {str(n) for n in names}
                return read, read == bool(proposal.value)
            obj = target(self.lookup, proposal)
            if member == "ComponentMolarFraction.SetValues":
                if not verified(kind, "ComponentMolarFractionValue", "get"):
                    return None, None
                read = [float(v) for v in obj.ComponentMolarFractionValue]
                return read, same_value(list(proposal.value), read)
            if access == "call" and member.endswith(".SetValue"):
                head = member[: -len(".SetValue")]
                if not (
                    verified(kind, f"{head}.GetValue", "call")
                    or verified(kind, head, "get")
                ):
                    return None, None
                for name in head.split("."):
                    obj = getattr(obj, name)
                read = float(obj.GetValue(proposal.unit))
                return read, same_value(proposal.value, read)
            if access == "put":
                if not verified(kind, member, "get"):
                    return None, None
                *path, last = member.split(".")
                for name in path:
                    obj = getattr(obj, name)
                read = getattr(obj, last)
                if isinstance(read, tuple):
                    read = list(read)
                written = proposal.value
                if isinstance(written, tuple):
                    written = list(written)
                return read, same_value(written, read)
        except Exception as error:  # noqa: BLE001 - unreadable: unknown or a failed read-back
            negative = self._negative_read(proposal)
            if negative:
                # the registry records this read as failing under a condition (for a
                # goal: while the column is unsolved, as in round 0): not read
                return {"error": _error(error), "negative": negative}, None
            return {"error": _error(error)}, False
        return None, None

    def _negative_read(self, proposal: Proposal) -> list[str]:
        """The registry's negative entries of the read that the read-back makes. A column
        specification's goal is one value whether read as ``GoalValue`` or through
        ``Goal``: a read of ``Goal`` takes ``GoalValue``'s negative entries too
        (``GoalValue.get.2``: E_FAIL while the specification is empty or the column
        unsolved; review 4)."""
        kind, member = proposal.object_kind, proposal.member
        if proposal.access == "call" and member.endswith(".SetValue"):
            head = member[: -len(".SetValue")]
            found = self.registry.find(
                kind, f"{head}.GetValue", "call"
            ) + self.registry.find(kind, head, "get")
            if kind == "column_specification" and head == "Goal":
                found += self.registry.find(kind, "GoalValue", "get")
        elif member == "ComponentMolarFraction.SetValues":
            found = self.registry.find(kind, "ComponentMolarFractionValue", "get")
        else:
            found = self.registry.find(kind, member, "get")
        return [m.id for m in found if m.status == "negative"]

    # -- writes -----------------------------------------------------------------------
    def write(
        self,
        items: Sequence[DoorItem],
        *,
        part: str,
        round_: int,
        by: str,
        call_id: str | None = None,
        held: bool = True,
    ) -> DoorResult:
        """Check, log, write (under one hold, or with the solver free), read back, log."""
        result = DoorResult()
        passed: list[tuple[DoorItem, int]] = []
        checked = [(item, self.problems(item)) for item in items]
        # a member written with the solver free (SOLVER_FREE) goes after the held ones;
        # the write-log lines and their seq keep the order of the writes
        clean = [n for n, (_, problems) in enumerate(checked) if not problems]
        seqs: dict[int, int] = {}
        for n in [n for n in clean if not _solver_free(checked[n][0].proposal)] + [
            n for n in clean if _solver_free(checked[n][0].proposal)
        ]:
            self.seq += 1
            seqs[n] = self.seq
            passed.append((checked[n][0], self.seq))
        for n, (item, problems) in enumerate(checked):
            seq = seqs.get(n)
            if problems:
                result.refused.append((item, problems))
            self._append(
                PROPOSALS_LOG,
                {
                    "round": round_,
                    "part": part,
                    "by": item.by or by,
                    "call_id": item.call_id if item.by else call_id,
                    **item.proposal.record(),
                    "reason": item.reason,
                    "problems": problems,
                    "written_seq": seq,
                },
            )
        result.passed = [item for item, _ in passed]
        if not passed:
            return result
        held_items = [
            (i, q) for i, q in passed if held and not _solver_free(i.proposal)
        ]
        free_items = [(i, q) for i, q in passed if not held or _solver_free(i.proposal)]
        written, hold, holds = WriteResult(), 0, {}
        if held_items:
            self.holds += 1
            hold = self.holds
            holds = {q: hold for _, q in held_items}
            try:
                batch = write_held(
                    self.session,
                    self.lookup,
                    [i.proposal for i, _ in held_items],
                    release_deadline_s=self.release_deadline_s,
                    log=self.log,
                    sleep=self.sleep,
                    clock=self.clock,
                )
            except (
                Exception
            ) as error:  # the release failed: log what was written, then raise
                partial = getattr(error, "write_result", None)
                self._log_lines(
                    result,
                    passed,
                    partial,
                    hold,
                    part,
                    round_,
                    by,
                    call_id,
                    read=False,
                    holds=holds,
                )
                raise
            written.outcomes.extend(batch.outcomes)
            written.release_s, written.settle_reads = (
                batch.release_s,
                batch.settle_reads,
            )
        if free_items and getattr(self.session, "held", False):
            raise SessionError(
                "the door writes these values with the solver free, but it is held"
            )
        if free_items:
            try:
                with self.session.deadline(self.release_deadline_s):
                    for item, _ in free_items:
                        proposal = item.proposal
                        self.log("write_begin", proposal.record())
                        began = _utc()
                        try:
                            apply(target(self.lookup, proposal), proposal)
                        except Exception as error:  # noqa: BLE001 - one failed write does not stop the others
                            outcome = WriteOutcome(
                                proposal, False, _error(error), began
                            )
                        else:
                            outcome = WriteOutcome(proposal, True, None, began)
                        written.outcomes.append(outcome)
                        self.log("write", outcome.record())
                if any(_solver_free(i.proposal) for i, _ in free_items):
                    # wait until the solver is idle before the read-back (fact F1)
                    timing = _settle(self, release=False)
                    self.log(
                        "solver_free_writes",
                        {
                            "count": sum(
                                1 for i, _ in free_items if _solver_free(i.proposal)
                            ),
                            **timing,
                        },
                    )
            except BaseException as error:  # a deadline: a line for every attempt
                self.log("solver_free_timeout", {"error": _error(error)})
                self._log_lines(
                    result,
                    passed,
                    written,
                    hold,
                    part,
                    round_,
                    by,
                    call_id,
                    read=False,
                    holds=holds,
                )
                raise
        result.write = written
        self._log_lines(
            result,
            passed,
            written,
            hold,
            part,
            round_,
            by,
            call_id,
            read=True,
            holds=holds,
        )
        return result

    def _log_lines(
        self,
        result: DoorResult,
        passed: Sequence[tuple[DoorItem, int]],
        written: WriteResult | None,
        hold: int,
        part: str,
        round_: int,
        by: str,
        call_id: str | None,
        *,
        read: bool,
        holds: Mapping[int, int] | None = None,
    ) -> None:
        outcomes = list(written.outcomes) if written is not None else []
        reads: dict[int, tuple[Any, bool | None]] = {}
        failure: BaseException | None = None
        if read:
            try:
                with self.session.deadline(self.read_back_s):
                    for (item, seq), outcome in zip(passed, outcomes):
                        if outcome.ok:
                            reads[seq] = self.read_back(item.proposal)
            except BaseException as error:  # a deadline: the lines first (review 4)
                failure = error
        for index, (item, seq) in enumerate(passed):
            outcome = outcomes[index] if index < len(outcomes) else None
            back, back_ok = reads.get(seq, (None, None))
            line = {
                "seq": seq,
                "time_utc": outcome.began_utc if outcome is not None else None,
                "part": part,
                "round": round_,
                "hold": hold if holds is None else holds.get(seq, 0),
                **item.proposal.record(),
                "by": item.by or by,
                "call_id": item.call_id if item.by else call_id,
                "ok": bool(outcome.ok) if outcome is not None else False,
                "error": (
                    outcome.error
                    if outcome is not None
                    else {
                        "class": "NotWritten",
                        "text": "the release failed before this write",
                    }
                ),
                "read_back": back,
                "read_back_ok": back_ok,
            }
            self._append(WRITE_LOG, line)
            result.lines.append(line)
        if failure is not None:
            raise failure

    # -- a step's sequence of calls ----------------------------------------------------
    @contextmanager
    def block(
        self,
        label: str,
        *,
        part: str,
        round_: int,
        by: str,
        call_id: str | None = None,
        held: bool = False,
    ) -> Iterator[LoggedBlock]:
        """``logged_block``: a step's verified sequence of calls (for example a reaction
        set built inside one basis change). Each ``block.call(label, fn, record)`` is
        logged before and after and gives one write-log line; under ``held=True`` the
        block runs inside one hold and ends with one release under its deadline."""
        block = LoggedBlock(
            self, label, part=part, round_=round_, by=by, call_id=call_id, hold=0
        )
        if held:
            block.hold()
        self.log(
            "block_begin",
            {
                "label": label,
                "part": part,
                "round": round_,
                "by": by,
                "hold": block.hold_no,
            },
        )
        try:
            yield block
        finally:
            if block.hold_no:
                block.release()
            self.log("block_end", {"label": label, "calls": block.calls})


class LoggedBlock:
    """One block of the door (:meth:`Door.block`, ``logged_block``): a step's verified
    sequence of COM calls. The step makes every call through :meth:`call`; the case is
    :attr:`case`; the solver is held and released only through :meth:`hold` and
    :meth:`release`, and :meth:`wait_idle` waits for a solve started with the solver free
    (R-S1's request 1; review 4, item 2).

    ``call(label, fn, record)`` runs ``fn()`` and returns its value; an error is logged and
    raised again. The call's object kind, member and access come from ``record``
    (``object_kind``, ``member``, ``access``) or, when it does not name them, from
    ``label`` as a registry id (``<kind>.<member>.<access>`` with an optional ``.<n>``);
    the object's name is ``record["object_name"]`` or ``record["name"]``. A write (access
    ``put`` or ``call``) gives one write-log line, with ``value``, ``unit``, ``source``
    (one of the closed origins, default ``rule``; ``web`` only in an open-book run) and
    ``ref`` (default the block's label); a read (``get``) gives one event, no line. Before
    the call: the member must be verified in the registry, the origin and the ``ref``
    checked as the door checks a proposal, and a member of :data:`NOT_UNDER_HOLD` is not
    written under the hold; else :class:`DoorRefused` (logged)."""

    RECORD_KEYS = ("object_kind", "object_name", "member", "access")

    def __init__(
        self,
        door: Door,
        label: str,
        *,
        part: str,
        round_: int,
        by: str,
        call_id: str | None,
        hold: int,
    ) -> None:
        self.door, self.label, self.part, self.round_, self.by = (
            door,
            label,
            part,
            round_,
            by,
        )
        self.call_id, self.hold_no, self.calls = call_id, hold, 0

    # -- the solver ------------------------------------------------------------------
    @property
    def case(self) -> Any:
        """The open simulation case."""
        return self.door.session.case

    def hold(self) -> int:
        """Hold the solver (``solver.CanSolve`` False); returns the hold's number, which
        the write-log lines of the calls under it carry."""
        if self.hold_no:
            raise SessionError(f"block {self.label!r} holds the solver already")
        door = self.door
        door.holds += 1
        self.hold_no = door.holds
        door.session.hold()
        door.log("block_hold", {"label": self.label, "hold": self.hold_no})
        return self.hold_no

    def release(self) -> dict[str, Any]:
        """Release the solver and wait, under the door's release deadline, until it is
        idle (``solver.IsSolving`` False); returns ``seconds`` and ``settle_reads``.
        :class:`SessionTimeout` when the solve has not settled."""
        if not self.hold_no:
            raise SessionError(f"block {self.label!r} holds no solver to release")
        hold, self.hold_no = self.hold_no, 0
        timing = _settle(self.door, release=True)
        self.door.log("block_release", {"label": self.label, "hold": hold, **timing})
        return timing

    def wait_idle(self) -> dict[str, Any]:
        """Wait, under the door's release deadline, until a solve that a write with the
        solver free started is idle; returns ``seconds`` and ``settle_reads``."""
        if self.hold_no:
            raise SessionError(f"block {self.label!r} holds the solver: nothing solves")
        timing = _settle(self.door, release=False)
        self.door.log("block_idle", {"label": self.label, **timing})
        return timing

    # -- the calls -------------------------------------------------------------------
    def _record(self, label: str, record: Mapping[str, Any]) -> dict[str, Any]:
        out = dict(record)
        if not all(out.get(k) for k in ("object_kind", "member", "access")):
            parts = label.split(".")
            if parts and parts[-1].isdigit():
                parts = parts[:-1]
            if len(parts) < 3 or parts[-1] not in ("get", "put", "call"):
                raise ValueError(
                    f"block call {label!r}: no object kind, member and access in its"
                    " record, and its label is no registry id"
                )
            out.setdefault("object_kind", parts[0])
            out.setdefault("member", ".".join(parts[1:-1]))
            out.setdefault("access", parts[-1])
        out["object_name"] = (
            out.get("object_name") or out.get("name") or out["object_kind"]
        )
        return out

    def _problems(self, rec: Mapping[str, Any]) -> list[str]:
        from .proposals import SOURCES

        door, problems = self.door, []
        if not door.registry.is_verified(
            rec["object_kind"], rec["member"], rec["access"]
        ):
            problems.append("not verified in the registry")
        if rec["access"] == "get":
            return problems
        source = rec.get("source", "rule")
        if source not in SOURCES:
            problems.append(f"source {source!r} is not one of {SOURCES}")
        if source == "web" and door.book != "open":
            problems.append("origin web is refused in a closed-book run")
        if not str(rec.get("ref", self.label)).strip():
            problems.append("a value needs its ref")
        if self.hold_no and str(rec["member"]).split(".")[-1] in (
            NOT_UNDER_HOLD | SOLVER_FREE
        ):
            problems.append(f"{rec['member']} is written with the solver free")
        return problems

    def call(self, label: str, fn: Callable[[], Any], record: Mapping[str, Any]) -> Any:
        door = self.door
        rec = self._record(label, record)
        problems = self._problems(rec)
        if rec["access"] == "get":
            return self._read(label, fn, rec, problems)
        door.seq += 1
        line: dict[str, Any] = {
            "seq": door.seq,
            "time_utc": _utc(),
            "part": self.part,
            "round": self.round_,
            "hold": self.hold_no,
            "object_kind": rec["object_kind"],
            "object_name": rec["object_name"],
            "member": rec["member"],
            "access": rec["access"],
            "value": rec.get("value"),
            "unit": rec.get("unit", ""),
            "source": rec.get("source", "rule"),
            "ref": rec.get("ref", self.label),
            "slot": rec.get("slot", ""),
            "by": self.by,
            "call_id": self.call_id,
            "block": self.label,
            "label": label,
        }
        if problems:
            line.update(
                ok=False,
                error={"class": "DoorRefused", "text": "; ".join(problems)},
                read_back=None,
                read_back_ok=None,
            )
            door._append(WRITE_LOG, line)
            door.log(
                "block_call_refused",
                {
                    "label": label,
                    "problems": problems,
                    **{k: rec[k] for k in self.RECORD_KEYS},
                },
            )
            raise DoorRefused(
                f"{rec['object_kind']}.{rec['member']} ({rec['access']}): "
                + "; ".join(problems)
            )
        door.log("block_call_begin", {"label": label, "seq": line["seq"]})
        self.calls += 1
        try:
            value = fn()
        except Exception as error:
            line.update(
                ok=False, error=_error(error), read_back=None, read_back_ok=None
            )
            door._append(WRITE_LOG, line)
            door.log(
                "block_call_end", {"label": label, "seq": line["seq"], "ok": False}
            )
            raise
        line.update(ok=True, error=None, read_back=None, read_back_ok=None)
        door._append(WRITE_LOG, line)
        door.log("block_call_end", {"label": label, "seq": line["seq"], "ok": True})
        return value

    def _read(
        self,
        label: str,
        fn: Callable[[], Any],
        rec: Mapping[str, Any],
        problems: Sequence[str],
    ) -> Any:
        """A read: checked in the registry, logged as an event, no write-log line."""
        door = self.door
        names = {k: rec[k] for k in self.RECORD_KEYS}
        if problems:
            door.log(
                "block_read_refused",
                {"label": label, "problems": list(problems), **names},
            )
            raise DoorRefused(
                f"{rec['object_kind']}.{rec['member']} ({rec['access']}): "
                + "; ".join(problems)
            )
        self.calls += 1
        try:
            value = fn()
        except Exception as error:
            door.log(
                "block_read",
                {"label": label, "ok": False, "error": _error(error), **names},
            )
            raise
        door.log("block_read", {"label": label, "ok": True, **names})
        return value
