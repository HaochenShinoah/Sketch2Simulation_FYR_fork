"""Stand-ins of stream A-S3 (agent A4 and the observer of a run): hand-made E1 rows, a
fake ledger, Evaluator and session, and a scripted decider. No HYSYS and no model call;
every number here is made up."""

from __future__ import annotations

from collections.abc import Callable, Iterable, Mapping, Sequence
from types import SimpleNamespace
from typing import Any

from sketch2sim.optim.agents.a4_correction import A4Decision, VariableView
from sketch2sim.optim.hysys import SessionError

VARIABLES = (
    VariableView("a", "C", "guess", 0.0, 10.0, 5.0, True),
    VariableView("b", "kPa", "heuristic", 100.0, 300.0, 200.0, True),
    VariableView("c", "-", "hard", 0.0, 1.0, 0.25, False),
)
"""Three made-up candidates: two searched, one held."""


def row(
    eval_id: int,
    origin: str = "densify",
    *,
    ok: bool = True,
    label: str | None = None,
    crash: bool = False,
    restart_pid: int | None = None,
    x: Mapping[str, float] | None = None,
    rungs: Sequence[tuple[int, str, str]] = (),
    ended: str | None = None,
) -> dict[str, Any]:
    """One hand-made ledger row. ``crash`` adds G1's two events, a crash and a restart
    ``reopened`` with ``restart_pid``; such a row failed stage 1 with ``com_error``."""
    if crash:
        ok, label = False, label or "com_error"
    gate = (
        {"status": "ok"}
        if ok
        else {"status": "failed", "failure_label": label or "column_cap"}
    )
    out: dict[str, Any] = {
        "eval_id": eval_id,
        "origin": origin,
        "x": dict(x or {"a": 5.0, "b": 200.0, "c": 0.25}),
        "gate": gate,
    }
    if crash:
        out["g1_events"] = [
            {
                "event": "crash",
                "operation": "write",
                "evidence": "rpc_disconnect",
                "pid": 11,
            },
            {
                "event": "restart",
                "trigger": "crash",
                "outcome": "reopened",
                "pid": restart_pid if restart_pid is not None else 22,
                "started": 2,
            },
        ]
    if rungs or ended:
        out["recovery"] = {
            "ended": ended,
            "rungs": [
                {"rung": n, "name": name, "result": result} for n, name, result in rungs
            ],
            "start_x": {"a": 1.0},
        }
    return out


class FakeLedger:
    def __init__(self, rows: Iterable[Mapping[str, Any]] = ()) -> None:
        self.rows: list[dict[str, Any]] = [dict(r) for r in rows]

    def search_row_count(self) -> int:
        return sum(
            1
            for r in self.rows
            if r.get("origin") in ("base", "screening", "init", "backbone", "densify")
        )

    def next_eval_id(self) -> int:
        return max((r["eval_id"] for r in self.rows), default=0) + 1


class FakeEvaluator:
    """``evaluate`` stores the next scripted row (a served request returns a stored row)."""

    def __init__(
        self, rows: Iterable[Mapping[str, Any]] = (), script: Iterable[Any] = ()
    ) -> None:
        self.ledger = FakeLedger(rows)
        self.script = list(script)
        self.cold = False
        self.calls: list[Any] = []
        self.closed = 0

    def cold_per_evaluation(self) -> None:
        self.cold = True

    def evaluate(self, request: Any) -> Any:
        self.calls.append(("evaluate", request))
        item = self.script.pop(0)
        if isinstance(item, BaseException):
            raise item
        if isinstance(item, int):  # served: the stored row with this eval_id
            stored = next(r for r in self.ledger.rows if r["eval_id"] == item)
            return SimpleNamespace(row=dict(stored), served=True)
        stored = dict(item)
        self.ledger.rows.append(stored)
        return SimpleNamespace(row=dict(stored), served=False)

    def close(self) -> None:
        self.closed += 1


class FakeSession:
    """The members of ``HysysSession`` that A4 uses."""

    def __init__(self, *, fail: str | None = None) -> None:
        self.own_pid, self.own_started = 11, 1
        self.restarts_without_solve = 0
        self.case: Any = object()
        self.fail = fail
        self.log: list[str] = []

    def close(self) -> None:
        self.log.append("close")
        if self.fail == "close":
            raise SessionError("the case could not be closed (stand-in)")
        self.case = None

    def restart(self) -> Any:
        self.log.append("restart")
        self.restarts_without_solve += 1
        if self.fail == "restart":
            raise SessionError("HYSYS could not be restarted (stand-in)")
        self.own_pid, self.own_started = self.own_pid + 100, self.own_started + 1
        self.case = object()
        return self.case


class ScriptedDecider:
    """A fake decider: each call takes the next item (an ``A4Decision``, an exception to
    raise, or a callable of (trigger, state)); it records what it was asked."""

    def __init__(self, *items: Any) -> None:
        self.items = list(items)
        self.asked: list[tuple[Any, Any]] = []
        self.outcomes: list[tuple[str, Mapping[str, Any]]] = []

    def __call__(self, trigger: Any, state: Any) -> A4Decision:
        self.asked.append((trigger, state))
        item = (
            self.items.pop(0)
            if self.items
            else A4Decision("continue", reason="default")
        )
        if isinstance(item, BaseException):
            raise item
        if callable(item) and not isinstance(item, A4Decision):
            return item(trigger, state)
        return item

    def record_outcome(self, call_id: str, outcome: Mapping[str, Any]) -> None:
        self.outcomes.append((call_id, dict(outcome)))


def decision(action: str = "continue", **kwargs: Any) -> A4Decision:
    kwargs.setdefault("reason", f"stand-in: {action}")
    kwargs.setdefault("call_id", "c-stand-in")
    kwargs.setdefault("tries", 1)
    return A4Decision(action, **kwargs)


def request(origin: str = "densify") -> Any:
    from sketch2sim.optim.evaluator import Request

    return Request(x={"a": 5.0, "b": 200.0, "c": 0.25}, origin=origin)


class Clock:
    """A clock that a decider can move."""

    def __init__(self) -> None:
        self.now = 0.0

    def __call__(self) -> float:
        return self.now


def spending(
    clock: Clock, seconds: float, then: A4Decision
) -> Callable[[Any, Any], A4Decision]:
    def decide(trigger: Any, state: Any) -> A4Decision:
        clock.now += seconds
        return then

    return decide
