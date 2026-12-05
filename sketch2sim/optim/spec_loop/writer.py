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
raised here. A release that raises, whatever the error (a :class:`SessionError`, or a
COM error once the wall watchdog has ended HYSYS), is logged as ``release_error`` and
carries the :class:`WriteResult` as the error's ``write_result``, so the door logs the
writes that were made as made.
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
BLOCK_OPERATION_KINDS = frozenset(
    {
        "heater",
        "cooler",
        "pump",
        "compressor",
        "valve",
        "vessel",
        "tee",
        "mixer",
        "pfr",
        "recycle",
    }
)
"""Object kinds of a block's write that the read-back reaches by name through the
lookup's ``operation`` word (the flowsheet's ``Operations.Item``)."""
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
    before_release: Callable[[], Any] | None = None,
) -> WriteResult:
    """Write ``proposals`` under one hold and release once (see the module's text).
    ``before_release`` runs after the writes, under the same hold, before the release
    (:meth:`Door.write`'s ``under_hold``); the release is made whatever it does, and an
    error of it carries the writes made (``write_result``) to the caller."""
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
        if before_release is not None:
            try:
                before_release()
            except Exception as error:
                error.write_result = result  # type: ignore[attr-defined]
                raise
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
        except Exception as error:  # SessionError, or a COM error once HYSYS is gone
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


def solver_free(proposal: Proposal) -> bool:
    """Whether the door writes this member with the solver free (:data:`SOLVER_FREE`)."""
    return proposal.member.split(".")[-1] in SOLVER_FREE


def _writes_value(member: str, access: str) -> bool:
    """Whether a call writes a value (amendment 12, 12.2, item 1): a ``put``, or a call
    of ``<x>.SetValue`` or ``SetValues``. Any other call (``Reset``, ``Run``, ``Erase``,
    an ``Add``) writes none, and its line keeps ``read_back`` null."""
    return access == "put" or (
        access == "call" and member.rsplit(".", 1)[-1] in ("SetValue", "SetValues")
    )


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
    under_hold: Any = None
    """What the step run under the write's hold returned (:meth:`Door.write`'s
    ``under_hold``); None without one."""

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


SERVER_GONE = frozenset({-2147023170, -2147023174, -2147417848})
"""RPC_S_CALL_FAILED, RPC_S_SERVER_UNAVAILABLE and RPC_E_DISCONNECTED: the HRESULTs of a
call to a HYSYS that a deadline's kill has ended. A read that raises one tells nothing of
the write: its line reads null, not false."""


def _server_gone(error: BaseException) -> bool:
    hresult = getattr(error, "hresult", None)
    if hresult is None and error.args and isinstance(error.args[0], int):
        hresult = error.args[0]
    info = getattr(error, "excepinfo", None)
    scode = info[5] if isinstance(info, tuple) and len(info) > 5 else None
    return hresult in SERVER_GONE or scode in SERVER_GONE


def _plain(value: Any) -> bool:
    """A value that the read-back compares as it is: not an object of the case."""
    return value is None or isinstance(value, (str, int, float, bool, list, tuple))


def _setvalue_head(member: str) -> str | None:
    """``<x>`` of a member ``<x>.SetValue``, "" for ``SetValue`` itself, else None."""
    if member == "SetValue":
        return ""
    if member.endswith(".SetValue"):
        return member[: -len(".SetValue")]
    return None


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
        tee_products: Mapping[str, Sequence[str]] | None = None,
    ) -> None:
        if book not in ("closed", "open"):
            raise ValueError(f"book {book!r} is neither closed nor open")
        self.session, self.lookup, self.out_dir = session, lookup, Path(out_dir)
        self.tee_products: dict[str, tuple[str, ...]] = {
            tee: tuple(products) for tee, products in (tee_products or {}).items()
        }
        """Each tee's products in the order of D0's record, the order in which the fill
        and the builder were shown a tee's ``splits`` (:meth:`_tee_order`); empty, no
        tee's split is checked against the open case."""
        self.registry, self.defaults, self.log, self.book = (
            registry,
            defaults,
            log,
            book,
        )
        self.release_deadline_s, self.read_back_s = release_deadline_s, read_back_s
        self.loop_deadline_s: float | None = None
        """The release deadline that the stage has raised while a Recycle iterates
        (amendment 87, 87.3; ``stage.LoopDeadline``), while it stands; None otherwise.
        The column step's own fixed deadlines (a run, a reset) stand at least this long
        then (``column_step.own_deadline_s``)."""
        self.own_release_deadline_s: float | None = None
        """The door's own release deadline while the stage raises it
        (``stage.LoopDeadline``); None otherwise. The column step's own clock checks count
        it, not the raised one (the review of 87.3, must-fix 1:
        ``column_step.clock_write_run_s``)."""
        self.time_source: Callable[[], float] | None = None
        """The seconds left before the deadline of the door's caller: the stage gives the
        free rounds' (the wall less the end reserve) once they exist (:meth:`time_left`).
        None: no caller's deadline is known."""
        self.sleep, self.clock = sleep, clock
        self.seq = 0
        self.holds = 0
        self.written: list[Proposal] = []
        """Every proposal that :meth:`write` wrote without an error, in order (the export's
        base reads take the written slots from it)."""
        self.open_block: LoggedBlock | None = None
        """The block now open: while it is, no other write or block goes through the
        door, since its lines wait for their read-back and the seqs keep their order."""
        self.out_dir.mkdir(parents=True, exist_ok=True)

    def time_left(self) -> float:
        """The seconds left before the deadline of the door's caller (amendment 87, 87.3):
        what :attr:`time_source` gives, as a number, a negative one past the deadline;
        nan where the door has no source, or where the source gives no number or raises.
        It never raises: R-S1's step reads it before each further pass of its mode
        ``closed_loop`` (``reaction_step._time_left``), where nan holds no pass back, and
        the stage reads it before a close (``stage.close_guard``)."""
        source = self.time_source
        if source is None:
            return math.nan
        try:
            return float(source())
        except Exception:  # noqa: BLE001 - it never raises (87.3): no number, nan
            return math.nan

    def _no_open_block(self, what: str) -> None:
        if self.open_block is not None:
            raise SessionError(
                f"{what} while the door's block {self.open_block.label!r} is open: its"
                " lines wait for their read-back and the seqs would leave their order"
            )

    # -- the checks -------------------------------------------------------------------
    def problems(
        self, item: DoorItem, call_id: str | None = None, *, read_case: bool = True
    ) -> list[str]:
        """The problems of one item: ``check_proposal`` with the call id of the write
        (``call_id``), or the item's own when it names who gives it (``by``), so a value
        of source ``llm`` is written only under its call's id (amendment 26, 26.5, item
        6 (a)). ``read_case`` False leaves out the checks that read the open case
        (:meth:`_tee_order`): a check made inside an agent's call, whose harness takes
        any error for a refused try, so that a session error of such a read could not
        end the stage; :meth:`write` makes them."""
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
        else:
            problems += check_proposal(
                p,
                self.registry,
                item.slot,
                self.defaults,
                call_id=item.call_id if item.by else call_id,
            )
        if problems or not read_case:
            return problems
        return self._tee_order(p)

    def _tee_order(self, p: Proposal) -> list[str]:
        """A tee's ``SplitsValue`` takes its fractions in the order of the tee's products
        (registry ``tee.SplitsValue.put``), and a value for it is given in the order of
        D0's record (:attr:`tee_products`). Before such a write the door reads the tee's
        ``AttachedProducts.Names`` in the open case (registry
        ``unit_operation.AttachedProducts.Names.get``), logs both orders (event
        ``tee_order``), and refuses the write, naming both orders, when they differ, or
        when that order cannot be read: its fractions would land on products other than
        the ones they were given for, and no order of the value can clear that. A session
        error of the read, or a HYSYS that is gone, is raised. A tee that
        :attr:`tee_products` does not name is not checked, nor is any tee of a door made
        without them (``loop.py``'s)."""
        if p.object_kind != "tee" or p.member != "SplitsValue":
            return []
        given = self.tee_products.get(p.object_name)
        if given is None:
            return []
        member = "AttachedProducts.Names"
        if not self.registry.is_verified("unit_operation", member, "get"):
            return [
                f"tee {p.object_name}: unit_operation.{member} (get) is not verified in the"
                " registry, so the order of its products is not read before SplitsValue"
            ]
        try:
            with self.session.deadline(self.read_back_s):
                read = target(self.lookup, p).AttachedProducts.Names
        except SessionError:  # a deadline or a session that is gone: not the tee's
            raise
        except Exception as error:  # noqa: BLE001 - the refusal names any error of the read
            if _server_gone(error):
                raise SessionError(
                    f"tee {p.object_name}: HYSYS is gone at the read of its products"
                    f" ({type(error).__name__}: {error})"
                ) from error
            return [
                f"tee {p.object_name}: its products could not be read before SplitsValue"
                f" ({type(error).__name__}: {error}), so the order of its fractions is"
                " not known"
            ]
        if read is None:
            names: tuple[str, ...] = ()
        elif isinstance(read, str):
            names = (read,)
        else:
            names = tuple(str(n) for n in read)
        self.log(
            "tee_order",
            {
                "tee": p.object_name,
                "open_case": list(names),
                "d0_record": list(given),
                "same": names == given,
            },
        )
        if names != given:
            return [
                f"tee {p.object_name}: SplitsValue takes its fractions in the order of the"
                f" tee's products in the open case, {list(names)}, and this value was given"
                f" in the order of D0's record, {list(given)}; while the two orders differ"
                " the door writes no split on this tee, whatever the order of the value"
            ]
        return []

    # -- the logs ---------------------------------------------------------------------
    def _append(self, name: str, record: Mapping[str, Any]) -> None:
        with open(self.out_dir / name, "a", encoding="utf-8", newline="\n") as handle:
            handle.write(json.dumps(dict(record), default=str) + "\n")

    # -- the read-back ----------------------------------------------------------------
    def _column_of(self, proposal: Proposal) -> str:
        return proposal.object_name.rsplit("/", 1)[0]

    def verified_read(self, proposal: Proposal) -> bool:
        """Whether the registry verifies the read that checks this write: ``IsActive``
        through the column's ``ActiveSpecifications.Names``, ``SetValues`` of the
        fractions through ``ComponentMolarFractionValue``, ``<x>.SetValue`` through
        ``<x>.GetValue`` or ``<x>``, a ``put`` through the member's ``get``. False also for
        a call that writes no value (``Reset``, ``Run``, ``Erase``, an ``Add``)."""
        kind, member, access = proposal.object_kind, proposal.member, proposal.access
        verified = self.registry.is_verified
        if kind == "column_specification" and member == "IsActive":
            return verified("column_flowsheet", "ActiveSpecifications.Names", "get")
        if member == "ComponentMolarFraction.SetValues":
            return verified(kind, "ComponentMolarFractionValue", "get")
        head = _setvalue_head(member)
        if access == "call" and head is not None:
            getter = f"{head}.GetValue" if head else "GetValue"
            return verified(kind, getter, "call") or (
                bool(head) and verified(kind, head, "get")
            )
        if access == "put":
            return verified(kind, member, "get")
        return False

    def read_back(
        self,
        proposal: Proposal,
        *,
        obj: Any = None,
        read: Callable[[], Any] | None = None,
    ) -> tuple[Any, bool | None]:
        """The value read after the release, and whether it equals the written value;
        (None, None) when the registry verifies no read of the member. The object is
        ``obj`` when given, else the lookup's (``target``); ``read``, when given, reads the
        member's current value itself (a block call whose object the lookup does not
        reach, or whose read is not the member itself). The read must still be one that
        the registry verifies (:meth:`verified_read`). An object written and named by its
        name (a reaction set, a stream, a stage: the value is a string, the read an
        object of the case) is read back by its ``name``. A read that raises because HYSYS
        is gone (:data:`SERVER_GONE`) reads null."""
        kind, member, access = proposal.object_kind, proposal.member, proposal.access
        if not self.verified_read(proposal):
            return None, None
        try:
            if kind == "column_specification" and member == "IsActive":
                if read is not None:
                    got = bool(read())
                    return got, got == bool(proposal.value)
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
                got = spec in {str(n) for n in names}
                return got, got == bool(proposal.value)
            if read is None and obj is None:
                obj = target(self.lookup, proposal)
            if member == "ComponentMolarFraction.SetValues":
                raw = read() if read is not None else obj.ComponentMolarFractionValue
                got = [float(v) for v in raw]
                return got, same_value(list(proposal.value), got)
            head = _setvalue_head(member)
            if access == "call" and head is not None:
                if read is not None:
                    got = float(read())
                else:
                    for name in head.split(".") if head else ():
                        obj = getattr(obj, name)
                    got = float(obj.GetValue(proposal.unit))
                return got, same_value(proposal.value, got)
            if read is not None:
                got = read()
            else:
                *path, last = member.split(".")
                for name in path:
                    obj = getattr(obj, name)
                got = getattr(obj, last)
            written = proposal.value
            if isinstance(written, str) and not _plain(got):
                # an object written by its name: what was written is its name (the
                # review of amendment 12, 12.2, item 1, finding 1)
                got = str(got.name)
            if isinstance(got, tuple):
                got = list(got)
            if isinstance(written, tuple):
                written = list(written)
            return got, same_value(written, got)
        except Exception as error:  # noqa: BLE001 - unreadable: unknown or a failed read-back
            if _server_gone(error):
                return {"error": _error(error), "not_read": "HYSYS is gone"}, None
            negative = self._negative_read(proposal)
            if negative:
                # the registry records this read as failing under a condition (for a
                # goal: while the column is unsolved, as in round 0): not read
                return {"error": _error(error), "negative": negative}, None
            return {"error": _error(error)}, False

    def _negative_read(self, proposal: Proposal) -> list[str]:
        """The registry's negative entries of the read that the read-back makes. A column
        specification's goal is one value whether read as ``GoalValue`` or through
        ``Goal``: a read of ``Goal`` takes ``GoalValue``'s negative entries too
        (``GoalValue.get.2``: E_FAIL while the specification is empty or the column
        unsolved; review 4)."""
        kind, member = proposal.object_kind, proposal.member
        head = _setvalue_head(member)
        if proposal.access == "call" and head is not None:
            found = list(
                self.registry.find(
                    kind, f"{head}.GetValue" if head else "GetValue", "call"
                )
            )
            if head:
                found += self.registry.find(kind, head, "get")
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
        under_hold: Callable[[LoggedBlock], Any] | None = None,
        under_hold_label: str = "under the hold",
        under_hold_by: str | None = None,
    ) -> DoorResult:
        """Check, log, write (under one hold, or with the solver free), read back, log.
        :class:`SessionError` while a block of the door is open.

        ``under_hold``: a step whose calls go under the same hold, after the held writes
        and before the one release (the long order's round 0: step ``recycle``, mode
        ``seed``, ``STRUCTURE.md`` 6.1, part 1). It gets a block of the door
        (``under_hold_label``; its lines carry ``under_hold_by``, default ``by``) whose
        ``hold_no`` is the write's hold, and that takes no hold and makes no release of
        its own. Its lines take the seqs after the held writes and go into the write log
        after them, read back after the release; what it returns is the result's
        ``under_hold``. The release is made whatever the step does; when the step
        raises, every line goes in without a read-back and the error goes on. Such a
        write holds: it takes no value written with the solver free (a tee's split goes
        in a write of its own after it), and runs its step with no held value too."""
        self._no_open_block("a write")
        result = DoorResult()
        passed: list[tuple[DoorItem, int]] = []
        checked = [(item, self.problems(item, call_id)) for item in items]
        # a member written with the solver free (SOLVER_FREE) goes after the held ones;
        # the write-log lines and their seq keep the order of the writes
        clean = [n for n, (_, problems) in enumerate(checked) if not problems]
        if under_hold is not None:
            if not held:
                raise ValueError(
                    "a write with a step under its hold holds the solver (held=False)"
                )
            free = [
                checked[n][0].proposal.slot
                for n in clean
                if solver_free(checked[n][0].proposal)
            ]
            if free:
                raise ValueError(
                    f"{free}: written with the solver free after the release, in a write"
                    " of its own after the one with a step under its hold"
                )
        seqs: dict[int, int] = {}
        for n in [n for n in clean if not solver_free(checked[n][0].proposal)] + [
            n for n in clean if solver_free(checked[n][0].proposal)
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
        if under_hold is not None:
            return self._write_under_hold(
                result,
                passed,
                under_hold,
                label=under_hold_label,
                step_by=under_hold_by or by,
                part=part,
                round_=round_,
                by=by,
                call_id=call_id,
            )
        if not passed:
            return result
        held_items = [(i, q) for i, q in passed if held and not solver_free(i.proposal)]
        free_items = [(i, q) for i, q in passed if not held or solver_free(i.proposal)]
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
                if any(solver_free(i.proposal) for i, _ in free_items):
                    # wait until the solver is idle before the read-back (fact F1)
                    timing = _settle(self, release=False)
                    self.log(
                        "solver_free_writes",
                        {
                            "count": sum(
                                1 for i, _ in free_items if solver_free(i.proposal)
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
        self.written.extend(result.written)
        return result

    def _write_under_hold(
        self,
        result: DoorResult,
        passed: Sequence[tuple[DoorItem, int]],
        under_hold: Callable[[LoggedBlock], Any],
        *,
        label: str,
        step_by: str,
        part: str,
        round_: int,
        by: str,
        call_id: str | None,
    ) -> DoorResult:
        """:meth:`write` with a step under its hold (see there): the held values, the
        step in a :class:`_HeldBlock` of the same hold, the one release; then the held
        lines, read back, and the step's lines, read back, in seq order."""
        self.holds += 1
        hold = self.holds
        holds = {q: hold for _, q in passed}
        block = _HeldBlock(
            self,
            label,
            part=part,
            round_=round_,
            by=step_by,
            call_id=call_id,
            hold=hold,
        )

        def step() -> None:
            self.open_block = block
            self.log(
                "block_begin",
                {
                    "label": label,
                    "part": part,
                    "round": round_,
                    "by": step_by,
                    "hold": hold,
                },
            )
            result.under_hold = under_hold(block)

        try:
            batch = write_held(
                self.session,
                self.lookup,
                [i.proposal for i, _ in passed],
                release_deadline_s=self.release_deadline_s,
                log=self.log,
                sleep=self.sleep,
                clock=self.clock,
                before_release=step,
            )
        except Exception as error:  # the step or the release: lines first, unread
            try:
                self._log_lines(
                    result,
                    passed,
                    getattr(error, "write_result", None),
                    hold,
                    part,
                    round_,
                    by,
                    call_id,
                    read=False,
                    holds=holds,
                )
            finally:
                self._end_held_block(block, read=False)
            raise
        written = WriteResult()
        written.outcomes.extend(batch.outcomes)
        written.release_s, written.settle_reads = batch.release_s, batch.settle_reads
        result.write = written
        try:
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
        except BaseException:
            self._end_held_block(block, read=False)
            raise
        self._end_held_block(block, read=True)
        self.written.extend(result.written)
        return result

    def _end_held_block(self, block: LoggedBlock, *, read: bool) -> None:
        """The end of a step run under a write's hold, after that write's release: its
        lines into the write log (read back when ``read``), and the door open again."""
        block.hold_no = 0  # the write's release ended the hold
        try:
            block.close(read=read)
        finally:
            block.closed = True
            self.open_block = None
            self.log("block_end", {"label": block.label, "calls": block.calls})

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
        after_release: Callable[[], Mapping[str, Any]] | None = None,
    ) -> Iterator[LoggedBlock]:
        """``logged_block``: a step's verified sequence of calls (for example a reaction
        set built inside one basis change). Each ``block.call(label, fn, record)`` is
        logged before and after and gives one write-log line; under ``held=True`` the
        block runs inside one hold and ends with one release under its deadline. A line
        that writes a value is read back at the next point where the solver is idle (the
        release, a wait, a new hold, the block's end) and carries ``read_back`` and
        ``read_back_ok`` (amendment 12, 12.2, item 1); the lines go into the write log in
        their order. A block that ends by an error releases a held solver and writes its
        lines without a read-back. While a block is open, the door takes no other write
        and no other block (:class:`SessionError`); after its end the block takes no
        call. ``after_release``: reads that the opener asks for after each release of
        the block, logged as ``block_after_release`` (:meth:`LoggedBlock.release`;
        amendment 107, 107.2, item 5); reads only."""
        self._no_open_block("a block")
        block = LoggedBlock(
            self,
            label,
            part=part,
            round_=round_,
            by=by,
            call_id=call_id,
            hold=0,
            after_release=after_release,
        )
        self.open_block = block
        try:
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
            except BaseException:
                try:
                    if block.hold_no:
                        block.release(read=False)
                finally:
                    block.close(read=False)
                    self.log("block_end", {"label": label, "calls": block.calls})
                raise
            released = False
            try:
                if block.hold_no:
                    block.release()
                released = True
            finally:
                try:
                    block.close(read=released)
                finally:
                    self.log("block_end", {"label": label, "calls": block.calls})
        finally:
            block.closed = True
            self.open_block = None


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
    written under the hold; else :class:`DoorRefused` (logged).

    The read-back (amendment 12, 12.2, item 1): a line that writes a value (a ``put``, a
    ``<x>.SetValue`` or the fractions' ``SetValues``) waits until the solver is idle: at
    :meth:`release`, at :meth:`wait_idle`, before a new :meth:`hold`, or at the block's
    end (after a wait for the solver). Then the door reads the member through a read that
    the registry verifies and puts ``read_back`` and ``read_back_ok`` on the line, and
    the lines go into the write log in their order. The object is reached through
    ``record["read"]`` (a function that reads the member's value, for a read that is not
    the member itself), else ``record["obj"]``, else by its name: the lookup's word for
    the door's kinds and :data:`BLOCK_OPERATION_KINDS`, and a kinetic reaction through
    the case's reaction package manager (verified outside a basis change). An object
    that none of these reaches gives ``read_back`` ``{"unreached": ...}`` and
    ``read_back_ok`` null. When one member is written twice before its read-back, the
    earlier line reads ``{"overwritten_by": <seq>}`` with ``read_back_ok`` null. A call
    that writes no value keeps ``read_back`` null.

    Nothing is read while a basis change that the block started is open (a call of
    ``StartBasisChange`` made, its ``EndBasisChange`` not yet returned): the registry
    records reads of the reaction package inside a basis change as failing, and a half
    built law reads sentinels (the review of 12.2, item 1). A line that is not read says
    why, ``{"not_read": <why>}`` with ``read_back_ok`` null: a basis change is open, the
    block ended by an error, the solve did not settle, no case is open, the read-back's
    deadline; a read that raises because HYSYS is gone reads null too. A line whose
    record gives no ``value`` keeps its read unjudged, ``{"read": ..., "unjudged": ...}``
    with ``read_back_ok`` null. After the block's end every call is refused."""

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
        after_release: Callable[[], Mapping[str, Any]] | None = None,
    ) -> None:
        self.door, self.label, self.part, self.round_, self.by = (
            door,
            label,
            part,
            round_,
            by,
        )
        self.call_id, self.hold_no, self.calls = call_id, hold, 0
        self.after_release = after_release
        """The reads made after each release (:meth:`release`); None: none."""
        self._last_loop: dict[str, Any] | None = None
        """What the door logged as ``block_after_release`` for the block's last release,
        as the log holds it (:meth:`loop_state`); None before the first release, after
        a release whose settle or read-back raised and after the door's release at an
        error end, none of which logs reads, and after reads that ended in an error of
        the session (:class:`SessionError`, the end of the read-back deadline among
        them), which the door logs and then raises out of the release (amendment 114,
        114.2, item 3). Reads that raised another error are kept as the door logged
        them, by their ``error``."""
        self.pending: list[dict[str, Any]] = []
        """The block's write-log lines not yet in the log, in seq order: each with the
        ``proposal`` to read back (None when the line needs none) and its ``obj`` and
        ``read`` from the call's record."""
        self.basis_open = False
        """A call of ``StartBasisChange`` was made and no ``EndBasisChange`` has returned
        since: nothing is read."""
        self.closed = False
        """The block has ended: it takes no call and no hold."""

    # -- the solver ------------------------------------------------------------------
    @property
    def case(self) -> Any:
        """The open simulation case."""
        return self.door.session.case

    def hold(self) -> int:
        """Hold the solver (``solver.CanSolve`` False); returns the hold's number, which
        the write-log lines of the calls under it carry. Values written with the solver
        free and not yet read back are read back first, once the solver is idle."""
        if self.closed:
            raise SessionError(f"block {self.label!r} has ended")
        if self.hold_no:
            raise SessionError(f"block {self.label!r} holds the solver already")
        if self._to_read():
            self._settle_and_flush(release=False, event="block_idle")
        door = self.door
        door.holds += 1
        self.hold_no = door.holds
        door.session.hold()
        door.log("block_hold", {"label": self.label, "hold": self.hold_no})
        return self.hold_no

    def release(self, *, read: bool = True) -> dict[str, Any]:
        """Release the solver and wait, under the door's release deadline, until it is
        idle (``solver.IsSolving`` False); then read back the values written before it
        (``read`` False only when the block ends by an error). Returns ``seconds`` and
        ``settle_reads``. :class:`SessionTimeout` when the solve has not settled; the
        lines are then written without a read-back. Where the block's opener asked for
        reads after a release (``after_release``), they follow the read-back, except
        where the block ends by an error (:meth:`_read_after_release`); an error of the
        session in them (the end of the read-back deadline among them) is logged and
        then raised from here (amendment 114, 114.2, item 3)."""
        if not self.hold_no:
            raise SessionError(f"block {self.label!r} holds no solver to release")
        hold, self.hold_no = self.hold_no, 0
        self._last_loop = None  # a release that raises leaves no earlier state behind
        timing = self._settle_and_flush(
            release=True, event="block_release", hold=hold, read=read
        )
        if read and self.after_release is not None:
            self._read_after_release(hold, self.after_release)
        return timing

    def _read_after_release(
        self, hold: int, reads: Callable[[], Mapping[str, Any]]
    ) -> None:
        """The reads that the block's opener asked for after a release
        (``after_release``; amendment 107, 107.2, item 5: the column's and each
        Recycle's state after each release inside a call of ``reaction``), logged as
        ``block_after_release`` with the label, the hold whose release they follow (the
        hold that the write-log lines written under it carry) and the seconds they took.
        Reads only: a read that raises is logged by its error and the block goes on. The
        reads stand under the door's read-back deadline (``read_back_s``), as the
        read-back does (amendment 114, 114.2, item 3; 117.4, item 8): a read that hangs
        ends there, not at the command's watchdog. The end of that deadline, or any
        other error of the session (:class:`SessionError`), is logged the same way and
        then raised, since the session is gone; the block then keeps no reads, as after
        a release whose settle raised. Nothing is read while a basis change of the block
        is open."""
        door = self.door
        record: dict[str, Any] = {"label": self.label, "hold": hold}
        gone: SessionError | None = None
        if self.basis_open:
            record["not_read"] = "a basis change is open"
        else:
            begun = door.clock()
            try:
                with door.session.deadline(door.read_back_s):
                    record.update(reads())
            # the deadline's end among them: HYSYS is gone
            except SessionError as error:
                record["error"] = f"{type(error).__name__}: {error}"
                gone = error
            except Exception as error:  # noqa: BLE001 - reads only, logged
                record["error"] = f"{type(error).__name__}: {error}"
            record["seconds"] = round(door.clock() - begun, 3)
        door.log("block_after_release", record)
        if gone is not None:
            raise gone
        self._last_loop = json.loads(json.dumps(record, default=str))

    def loop_state(self) -> dict[str, Any] | None:
        """The reads after the block's last release (amendment 110, 110.2, item 2), as
        the door logged them in ``block_after_release``: the hold whose release they
        follow (``hold``), the column's state (``column``), each Recycle's
        (``recycles``), each member's verdict (``members``, where the opener reads it)
        and the seconds of the reads (``seconds``); reads that raised an error other than
        the session's give ``error`` in their place (with ``hold`` and ``seconds``), a
        release under an open basis change ``not_read``. None where the block's opener
        asked for no reads, before the block's first release, after a release whose
        settle or read-back raised, after reads that ended in an error of the session
        (logged, then raised out of the release: amendment 114, 114.2, item 3), and
        after the door's release at an error end. A later hold, a
        wait or a solve with the solver free leaves it as it is: ``hold`` says which
        release it follows. It reads nothing in HYSYS, and it gives a copy: a step's
        change of it leaves the door's record as it was."""
        kept = self._last_loop
        return None if kept is None else json.loads(json.dumps(kept))

    def wait_idle(self) -> dict[str, Any]:
        """Wait, under the door's release deadline, until a solve that a write with the
        solver free started is idle, then read back the values written before it;
        returns ``seconds`` and ``settle_reads``."""
        if self.hold_no:
            raise SessionError(f"block {self.label!r} holds the solver: nothing solves")
        return self._settle_and_flush(release=False, event="block_idle")

    def close(self, *, read: bool) -> None:
        """The block's end: values written with the solver free and not yet read back are
        read back once the solver is idle (``read`` True), and every line still waiting
        goes into the write log. With no case open (HYSYS ended, and the step caught its
        error), the lines go in without a read and without a wait."""
        if read and self._to_read():
            if self.door.session.case is None:
                self._flush(read=False, why="no case is open")
            else:
                self._settle_and_flush(release=False, event="block_idle")
        self._flush(read=False, why="the block ended by an error")

    # -- the read-back ----------------------------------------------------------------
    def _to_read(self) -> bool:
        return any(entry["proposal"] is not None for entry in self.pending)

    def _settle_and_flush(
        self, *, release: bool, event: str, hold: int | None = None, read: bool = True
    ) -> dict[str, Any]:
        try:
            timing = _settle(self.door, release=release)
        except BaseException as error:
            self._flush(
                read=False, why=f"the solve did not settle ({type(error).__name__})"
            )
            raise
        record = {"label": self.label, **timing}
        if hold is not None:
            record["hold"] = hold
        self.door.log(event, record)
        self._flush(read=read, why="the block ended by an error")
        return timing

    def _queue(
        self,
        line: dict[str, Any],
        proposal: Proposal | None = None,
        obj: Any = None,
        read: Callable[[], Any] | None = None,
    ) -> None:
        """Keep a line until its read-back; the lines before the first one that waits go
        into the log at once."""
        self.pending.append(
            {"line": line, "proposal": proposal, "obj": obj, "read": read}
        )
        while self.pending and self.pending[0]["proposal"] is None:
            self.door._append(WRITE_LOG, self.pending.pop(0)["line"])

    def _reach(self, proposal: Proposal) -> Any:
        """The written object by its name, for the read-back; None when no lookup of the
        door reaches its kind."""
        kind = proposal.object_kind
        if kind in TARGET_WORDS or kind in BLOCK_OPERATION_KINDS:
            return target(self.door.lookup, proposal)
        if kind == "kinetic_reaction":
            # simulation_case.BasisManager.ReactionPackageManager.get and
            # reaction_package_manager.Reactions.Item.get (verified outside a basis change)
            return self.case.BasisManager.ReactionPackageManager.Reactions.Item(
                proposal.object_name
            )
        return None

    def _read_one(self, entry: Mapping[str, Any]) -> tuple[Any, bool | None]:
        door, proposal = self.door, entry["proposal"]
        obj, read = entry["obj"], entry["read"]
        if not door.verified_read(proposal):
            return None, None
        if (
            read is None
            and obj is None
            and not (
                proposal.object_kind == "column_specification"
                and proposal.member == "IsActive"
            )
        ):
            try:
                obj = self._reach(proposal)
            except Exception as error:  # noqa: BLE001 - not reached: not a failed write
                return {"error": _error(error), "unreached": True}, None
            if obj is None:
                return {
                    "unreached": f"no lookup of the door reaches a {proposal.object_kind}"
                    " by its name: the call's record names no read"
                }, None
        back, ok = door.read_back(proposal, obj=obj, read=read)
        if proposal.value is None and ok is not None:
            # nothing to compare the read with (the review of 12.2, item 1, finding 3)
            return {"read": back, "unjudged": "the call's record gives no value"}, None
        return back, ok

    def _flush(self, *, read: bool, why: str = "") -> None:
        """Every waiting line into the write log, in order, with its read-back when
        ``read`` (under the door's read-back deadline; a deadline leaves the lines not yet
        read without one, writes them all, and is raised again). A line that the registry
        lets the door read but that is not read gets ``{"not_read": <why>}``."""
        entries, self.pending = self.pending, []
        if not entries:
            return
        door = self.door
        if read and self.basis_open:
            read, why = False, "a basis change is open"
        last: dict[tuple[str, str, str], int] = {}
        for n, entry in enumerate(entries):
            p = entry["proposal"]
            if p is not None:
                last[(p.object_kind, p.object_name, p.member)] = n
        reads: dict[int, tuple[Any, bool | None]] = {}
        failure: BaseException | None = None
        if read and any(entry["proposal"] is not None for entry in entries):
            try:
                with door.session.deadline(door.read_back_s):
                    for n, entry in enumerate(entries):
                        p = entry["proposal"]
                        if p is None:
                            continue
                        later = last[(p.object_kind, p.object_name, p.member)]
                        if later != n:
                            reads[n] = (
                                {"overwritten_by": entries[later]["line"]["seq"]},
                                None,
                            )
                        else:
                            reads[n] = self._read_one(entry)
            except BaseException as error:  # a deadline: the lines first (review 4)
                failure = error
        if read:
            why = f"the read-back ended ({type(failure).__name__})" if failure else ""
        for n, entry in enumerate(entries):
            line, p = entry["line"], entry["proposal"]
            if p is None:
                pass
            elif n in reads:
                line["read_back"], line["read_back_ok"] = reads[n]
            elif why and door.verified_read(p):
                line["read_back"], line["read_back_ok"] = {"not_read": why}, None
            else:
                line["read_back"], line["read_back_ok"] = None, None
            door._append(WRITE_LOG, line)
        waited = [e["line"] for e in entries if e["proposal"] is not None]
        if waited:
            door.log(
                "block_read_back",
                {
                    "label": self.label,
                    "read": bool(read),
                    "not_read": why or None,
                    "seqs": [x["seq"] for x in waited],
                    "true": sum(1 for x in waited if x["read_back_ok"] is True),
                    "false": sum(1 for x in waited if x["read_back_ok"] is False),
                    "null": sum(1 for x in waited if x["read_back_ok"] is None),
                    "error": _error(failure) if failure is not None else None,
                },
            )
        if failure is not None:
            raise failure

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
        if self.closed:
            problems.append("the block has ended")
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
            self._queue(line)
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
        step = str(rec["member"]).rsplit(".", 1)[-1]
        if step == "StartBasisChange":
            self.basis_open = True  # also when the call raises: no read is safe then
        try:
            value = fn()
        except Exception as error:
            line.update(
                ok=False, error=_error(error), read_back=None, read_back_ok=None
            )
            self._queue(line)
            door.log(
                "block_call_end", {"label": label, "seq": line["seq"], "ok": False}
            )
            raise
        if step == "EndBasisChange":
            self.basis_open = False
        line.update(ok=True, error=None, read_back=None, read_back_ok=None)
        proposal = None
        if _writes_value(rec["member"], rec["access"]):
            proposal = Proposal(
                rec["object_kind"],
                rec["object_name"],
                rec["member"],
                rec["access"],
                line["value"],
                line["unit"],
                line["source"],
                line["ref"],
                line["slot"],
            )
        read = rec.get("read")
        self._queue(line, proposal, rec.get("obj"), read if callable(read) else None)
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


class _HeldBlock(LoggedBlock):
    """The block of a step run under a write's own hold (:meth:`Door.write`'s
    ``under_hold``): its ``hold_no`` is the write's hold, which the door releases once,
    after the step. The step neither holds nor releases (R-S1's ``held_by_caller``)."""

    def hold(self) -> int:
        raise SessionError(
            f"block {self.label!r} runs under the write's hold: it takes no hold of its own"
        )

    def release(self, *, read: bool = True) -> dict[str, Any]:
        raise SessionError(
            f"block {self.label!r} runs under the write's hold: the door releases that"
            " hold once, after the step"
        )
