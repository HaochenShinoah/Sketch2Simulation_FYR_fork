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

import time
from collections.abc import Callable, Sequence
from dataclasses import dataclass, field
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
NOT_UNDER_HOLD = frozenset({"NumberOfTrays", "CondenserType"})
"""Members not written under the hold: ``tray_section.NumberOfTrays.put.4`` is negative
under it (registry) and ``condenser.CondenserType.put`` was verified only with the
solver running (P2)."""


@dataclass
class WriteOutcome:
    proposal: Proposal
    ok: bool
    error: dict[str, Any] | None = None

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
            if last in NOT_UNDER_HOLD:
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
            try:
                apply(target(lookup, proposal), proposal)
            except Exception as error:  # noqa: BLE001 - one failed write does not stop the others
                outcome = WriteOutcome(proposal, False, _error(error))
            else:
                outcome = WriteOutcome(proposal, True)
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
