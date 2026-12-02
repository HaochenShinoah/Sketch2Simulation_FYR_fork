"""The spec loop: fill, check, write held, release, read what is unsolved, repair.

Brief B-S1, step 8 (section 7 gives :func:`run_spec_loop`). Round 0 writes the filler's
proposals under one hold, runs each column once and reads the status. While something
is unsolved and fewer than ``max_rounds`` repairs were made, the filler's repair chooser
picks one action of the closed menu (``values_agent.REPAIR_MENU``): change one value
inside its range, switch the column's specification pair, reset and run the column,
raise the column's cap once, or stop. A column started on its start pair is switched to
its ``final_pair`` (purity with the reflux ratio) as soon as the start pair has solved,
in a round of its own that is not a repair; the result names the pair active at the end. The chooser is part of the filler, so that stream
A-S3 can pass its own without editing this file. Every round is a line of
``rounds.jsonl`` and every proposal a line of ``proposals.jsonl`` in ``out_dir``.
"""

from __future__ import annotations

import json
import time
from collections.abc import Callable, Mapping, Sequence
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Protocol

from ..hysys import SessionTimeout
from ..hysys.com_facts import Registry
from .proposals import Proposal
from .status import CasePlan, UnsolvedReport, make_lookup, read_status
from .templates import SPEC_PAIRS, column_cap, load_defaults, slot_for
from .values_agent import REPAIR_MENU, FillResult
from .writer import Door, DoorItem

COLUMN_RUN_S = 120.0


@dataclass(frozen=True)
class RepairAction:
    kind: str
    proposals: tuple[Proposal, ...] = ()
    pair: tuple[str, str] | None = None
    reason: str = ""

    def __post_init__(self) -> None:
        if self.kind not in REPAIR_MENU:
            raise ValueError(f"{self.kind!r} is not on the repair menu {REPAIR_MENU}")

    def record(self) -> dict[str, Any]:
        return {
            "kind": self.kind,
            "proposals": [p.record() for p in self.proposals],
            "pair": list(self.pair) if self.pair else None,
            "reason": self.reason,
        }


class ValueFiller(Protocol):
    def fill(self, report: Mapping[str, Any] | None) -> FillResult: ...

    def choose_repair(
        self, report: UnsolvedReport, round_: int, history: Sequence[RepairAction]
    ) -> RepairAction: ...


@dataclass
class SpecLoopResult:
    accepted: bool
    rounds: int
    unsolved: UnsolvedReport | None
    proposals: list[Proposal] = field(default_factory=list)
    stop_reason: str | None = None
    repairs: list[RepairAction] = field(default_factory=list)
    active_pair: tuple[str, str] | None = None

    def record(self) -> dict[str, Any]:
        return {
            "accepted": self.accepted,
            "rounds": self.rounds,
            "unsolved": None if self.unsolved is None else self.unsolved.record(),
            "proposals": len(self.proposals),
            "stop_reason": self.stop_reason,
            "repairs": [r.record() for r in self.repairs],
            "active_pair": list(self.active_pair) if self.active_pair else None,
        }


def _append(path: Path, record: Mapping[str, Any]) -> None:
    with open(path, "a", encoding="utf-8", newline="\n") as handle:
        handle.write(json.dumps(dict(record), default=str) + "\n")


def run_columns(
    session: Any,
    lookup: Any,
    plan: CasePlan,
    log: Callable[[str, dict], None],
    *,
    deadline_s: float = COLUMN_RUN_S,
) -> None:
    """``cf.Run()`` on each column once, under a deadline (``column_flowsheet.Run.call``)."""
    for column in plan.columns:
        with session.deadline(deadline_s):
            lookup("column_flowsheet", column).Run()
        log("column_run", {"column": column})


def as_names(value: Any) -> tuple[str, ...]:
    """A collection's ``Names`` as a tuple of texts (none when it returns nothing)."""
    if value is None:
        return ()
    if isinstance(value, str):
        return (value,)
    return tuple(str(v) for v in value)


def every_spec(lookup: Any, column: str) -> tuple[str, ...]:
    """Every specification of the column (``column_flowsheet.Specifications.Names.get``),
    the template's own among them."""
    return as_names(lookup("column_flowsheet", column).Specifications.Names)


def active_specs(lookup: Any, column: str) -> tuple[str, ...]:
    """The active ones (``column_flowsheet.ActiveSpecifications.Names.get``)."""
    return as_names(lookup("column_flowsheet", column).ActiveSpecifications.Names)


def wanted_specs(
    pair: tuple[str, str], spec_names: Mapping[str, str], keep: Sequence[str] = ()
) -> set[str]:
    return {spec_names[role] for role in pair} | set(keep)


def switch_pair(
    column: str,
    pair: tuple[str, str],
    spec_names: Mapping[str, str],
    keep: Sequence[str] = (),
    every: Sequence[str] = (),
) -> list[Proposal]:
    """IsActive writes that leave exactly ``pair`` (and ``keep``, the partial condenser's
    temperature) active: on every specification of the column (``every``, its
    ``Specifications.Names``, the template's other specifications among them: review 3,
    blocker 1) and on the known ones."""
    wanted = wanted_specs(pair, spec_names, keep)
    return [
        Proposal(
            "column_specification",
            f"{column}/{name}",
            "IsActive",
            "put",
            name in wanted,
            "",
            "repair",
            f"pair:{'+'.join(pair)}",
            "switch",
        )
        for name in sorted(set(every) | set(spec_names.values()) | set(keep))
    ]


def columns_converged(report: Any) -> bool:
    """Every column of the report has converged with no degree of freedom left (and the
    report has at least one column)."""
    columns = dict(getattr(report, "columns", {}) or {})
    return bool(columns) and all(
        c.get("converged") is True and c.get("degrees_of_freedom") == 0
        for c in columns.values()
    )


def run_spec_loop(
    session: Any,
    *,
    case_path: Path,
    plan: CasePlan,
    answers: Mapping[str, Any],
    filler: ValueFiller,
    registry: Registry,
    out_dir: Path,
    max_rounds: int = 3,
    release_deadline_s: float = 120.0,
    wall_deadline_s: float = 2400.0,
    log: Callable[[str, dict], None],
    spec_names: Mapping[str, str] | None = None,
    keep_specs: Sequence[str] = (),
    start_pair: tuple[str, str] | None = None,
    final_pair: tuple[str, str] | None = None,
    every: Mapping[str, Sequence[str]] | None = None,
    door: Door | None = None,
    clock: Callable[[], float] = time.monotonic,
    sleep: Callable[[float], None] = time.sleep,
) -> SpecLoopResult:
    """Fill, check, write held, release, read status; switch to ``final_pair`` once the
    start pair (``start_pair``, active when the loop begins) has solved; repair at most
    ``max_rounds`` times. ``case_path`` is opened when no case is open. ``every`` gives
    each column's specifications by name: a pair switch writes them all, and the active
    list read back after it must equal the wanted set, else the loop stops. Every write
    goes through ``door`` (``writer.Door``; one is made when none is given)."""
    for pair in (start_pair, final_pair):
        if pair is not None and pair not in SPEC_PAIRS:
            raise ValueError(f"{pair!r} is not a specification pair of {SPEC_PAIRS}")
    out_dir = Path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    started = clock()
    if session.case is None:
        with session.deadline(120.0):
            session.open(case_path)
    lookup = make_lookup(session)
    if door is None:
        door = Door(
            session,
            lookup,
            out_dir,
            registry=registry,
            defaults=load_defaults(),
            log=log,
            release_deadline_s=release_deadline_s,
            sleep=sleep,
            clock=clock,
        )
    spec_names = dict(spec_names or {})
    proposals: list[Proposal] = []
    repairs: list[RepairAction] = []
    cap_raised = False
    final_cap = column_cap(door.defaults, final=True)  # COLUMN-CAP-FINAL
    active = start_pair
    final_pending = final_pair is not None and final_pair != start_pair

    def ended(
        accepted: bool, rounds: int, report: Any, reason: str | None
    ) -> SpecLoopResult:
        return SpecLoopResult(
            accepted, rounds, report, proposals, reason, repairs, active
        )

    def switch(pair: tuple[str, str], round_: int) -> str | None:
        """Write the pair on every column; the problem when an active list differs."""
        for column in plan.columns:
            names = (every or {}).get(column, ())
            write(
                switch_pair(column, pair, spec_names, keep_specs, names),
                round_,
                part="column",
                by="rule",
            )
            if names:
                back = set(active_specs(lookup, column))
                want = wanted_specs(pair, spec_names, keep_specs)
                log(
                    "active_specs",
                    {"column": column, "read": sorted(back), "wanted": sorted(want)},
                )
                if back != want:
                    return (
                        f"specification switch on {column}: active {sorted(back)},"
                        f" wanted {sorted(want)}"
                    )
        return None

    def write(
        batch: Sequence[Proposal],
        round_: int,
        *,
        part: str,
        by: str,
        call_id: str | None = None,
        held: bool = True,
    ) -> Any:
        """Through the door: code's values (sources rule and repair) are by rule. Returns
        the door's result."""
        items = [
            DoorItem(
                p,
                slot_for(p.object_kind, p.member, p.access, p.slot),
                by="rule" if p.source in ("rule", "repair") else None,
            )
            for p in batch
        ]
        result = door.write(
            items, part=part, round_=round_, by=by, call_id=call_id, held=held
        )
        proposals.extend(result.written)
        return result

    def status(round_: int, extra: Mapping[str, Any]) -> UnsolvedReport:
        report = read_status(lookup, plan)
        _append(
            out_dir / "rounds.jsonl",
            {
                "round": round_,
                "seconds": round(clock() - started, 3),
                **extra,
                "report": report.record(),
            },
        )
        log(
            "round",
            {
                "round": round_,
                "solved": report.solved,
                "unknown": report.unknown_streams,
            },
        )
        return report

    try:
        fill = filler.fill(None)
        _append(out_dir / "fill.jsonl", {"round": 0, **fill.record()})
        if fill.questions:
            log("open_questions", {"questions": fill.questions})
        first = write(
            fill.proposals,
            0,
            part="round0",
            by="builder" if fill.source == "llm" else "fallback",
            call_id=fill.call_id,
        )
        if first.failed or first.refused:
            # a value of round 0 did not land: the round fails its pass test
            # (STRUCTURE.md 6.1; review 4, item 3), and the loop ends unsolved
            report = status(
                0,
                {
                    "action": "fill",
                    "source": fill.source,
                    "failed": [x["seq"] for x in first.failed],
                    "refused": [i.proposal.slot for i, _ in first.refused],
                },
            )
            return ended(
                False,
                0,
                report,
                f"round 0: {len(first.failed)} write(s) failed and"
                f" {len(first.refused)} were refused",
            )
        run_columns(session, lookup, plan, log)
        report = status(0, {"action": "fill", "source": fill.source})
        round_ = 0
        while True:
            if final_pending and columns_converged(report):
                # the final pair when every column has solved (STRUCTURE.md section 8,
                # the column step: "when it has solved"), not only when the whole
                # flowsheet has (P8's first HYSYS run: a tee left open by the agents
                # being off kept a converged column from its final pair)
                final_pending = False
                problem = switch(final_pair, round_)
                if problem:
                    return ended(False, round_, report, problem)
                active = final_pair
                log("final_pair", {"round": round_, "pair": list(final_pair)})
                run_columns(session, lookup, plan, log)
                report = status(
                    round_, {"action": "final_pair", "pair": list(final_pair)}
                )
                continue
            if report.solved or round_ >= max_rounds:
                break
            if clock() - started > wall_deadline_s:
                return ended(False, round_, report, "wall deadline")
            action = filler.choose_repair(report, round_ + 1, repairs)
            repairs.append(action)
            round_ += 1
            log("repair", {"round": round_, **action.record()})
            if action.kind == "stop":
                return ended(False, round_, report, f"repair: stop ({action.reason})")
            if action.kind == "change_one_value":
                if len(action.proposals) != 1:
                    raise ValueError("change_one_value changes exactly one value")
                write(list(action.proposals), round_, part="column", by="fallback")
            elif action.kind == "switch_spec_pair":
                if action.pair not in SPEC_PAIRS:
                    raise ValueError(
                        f"{action.pair!r} is not a specification pair of {SPEC_PAIRS}"
                    )
                problem = switch(action.pair, round_)
                if problem:
                    return ended(False, round_, report, problem)
                active = action.pair
            elif action.kind == "reset_and_run":
                for column in plan.columns:
                    cf = lookup("column_flowsheet", column)
                    with session.deadline(COLUMN_RUN_S):
                        with door.block(
                            "reset and run", part="column", round_=round_, by="rule"
                        ) as block:  # through the door (review 4)
                            block.call(
                                "reset",
                                cf.Reset,
                                {
                                    "object_kind": "column_flowsheet",
                                    "object_name": column,
                                    "member": "Reset",
                                    "access": "call",
                                    "source": "repair",
                                    "ref": "reset_and_run",
                                },
                            )
                    log("column_reset", {"column": column})
            elif action.kind == "raise_cap_once":
                if cap_raised:
                    return ended(
                        False, round_, report, "the cap was raised once already"
                    )
                cap_raised = True
                for column in plan.columns:
                    write(
                        [
                            Proposal(
                                "column_flowsheet",
                                column,
                                "MaximumIterations",
                                "put",
                                final_cap,
                                "",
                                "repair",
                                "raise_cap_once",
                                "cap",
                            )
                        ],
                        round_,
                        part="column",
                        by="rule",
                        held=False,
                    )
                    log("column_cap", {"column": column, "cap": final_cap})
            run_columns(session, lookup, plan, log)
            report = status(round_, {"action": action.kind})
        if report.solved:
            return ended(True, round_, report, None)
        return ended(False, round_, report, f"unsolved after {round_} repair rounds")
    except SessionTimeout as error:
        log("loop_timeout", {"error": str(error)})
        return ended(False, len(repairs), None, f"deadline: {error}")
