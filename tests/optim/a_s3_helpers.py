"""Stand-ins of stream A-S3 (agent A4 and the observer of a run): hand-made E1 rows, a
fake ledger, Evaluator and session, and a scripted decider. No HYSYS and no model call;
every number here is made up."""

from __future__ import annotations

import contextlib
from collections.abc import Callable, Iterable, Iterator, Mapping, Sequence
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

    open_timeout_s = 120.0

    def __init__(self, *, fail: str | None = None) -> None:
        self.own_pid, self.own_started = 11, 1
        self.restarts_without_solve = 0
        self.app: Any = object()
        self.case: Any = object()
        self.fail = fail
        self.log: list[str] = []
        self.deadlines: list[float] = []

    @contextlib.contextmanager
    def deadline(self, seconds: float) -> Iterator[None]:
        """``HysysSession.deadline``: here it only records the seconds of each block."""
        self.deadlines.append(seconds)
        yield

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


class FakeHarness:
    """``run_agent`` and ``record_outcome`` with the signatures of B-S2's harness
    (``BRIEF_B-S2_agents.md`` section 7; ``_harness.py`` at 936acd9), for the tests until
    the harness is merged. Each try takes the next scripted answer (a dict, or an
    exception: a failed model call); the answer goes through ``validate``; the problems of
    a refused try are put into the next prompt, as the harness does; after three failed
    tries the labelled fallback, with the reason of the last try. No model is called."""

    MAX_TRIES = 3

    def __init__(self, *answers: Any) -> None:
        self.answers = list(answers)
        self.calls: list[dict[str, Any]] = []
        self.records: dict[str, list[dict[str, Any]]] = {}

    def run_agent(
        self,
        *,
        agent: str,
        ctx: Any,
        system_prompt: str,
        user_prompt: str,
        schema: dict,
        schema_name: str,
        validate: Callable[[Any], tuple[Any, list[str]]],
        fallback: Callable[[str], Any],
        images_b64: tuple[str, ...] = (),
    ) -> Any:
        call_id = f"call-{len(self.calls) + 1}"
        prompts, errors, outcomes = [], [], []
        value, prompt = None, user_prompt
        for attempt in range(1, self.MAX_TRIES + 1):
            prompts.append(prompt)
            item = self.answers.pop(0) if self.answers else {}
            if isinstance(item, BaseException):
                outcomes.append("llm_error")
                errors.append((f"{type(item).__name__}: {item}",))
            else:
                value, problems = validate(item)
                if not problems:
                    outcomes.append("accepted")
                    errors.append(())
                    break
                outcomes.append("rejected")
                errors.append(tuple(problems))
            prompt = (
                user_prompt
                + "\n\nThe checks in code found these problems:\n"
                + ("\n".join(f"- {p}" for p in errors[-1]))
            )
        if outcomes[-1] == "accepted":
            source, reason = "llm", None
        else:
            source = "fallback"
            reason = "rejected_3" if outcomes[-1] == "rejected" else "llm_error"
            value = fallback(reason)
        self.calls.append(
            {
                "agent": agent,
                "call_id": call_id,
                "system_prompt": system_prompt,
                "prompts": prompts,
                "schema": schema,
                "schema_name": schema_name,
                "images": len(images_b64),
                "outcomes": outcomes,
            }
        )
        return SimpleNamespace(
            agent=agent,
            call_id=call_id,
            value=value,
            source=source,
            fallback_reason=reason,
            tries=len(outcomes),
            errors=tuple(errors),
        )

    def record_outcome(
        self, ctx: Any, call_id: str, outcome: Mapping[str, Any]
    ) -> None:
        self.records.setdefault(call_id, []).append(dict(outcome))


class RecordingHarness(FakeHarness):
    """The fake harness, writing in ``ctx.log_dir`` the files that B-S2's harness writes
    there (``model_pin.json``, ``llm_calls.jsonl``, ``A4_<call_id>.json``), with ``live``
    false: no model is called, so ``check_a4``'s line 4 finds no live try."""

    MODEL = "stand-in-model"

    def run_agent(self, *, ctx: Any, **kwargs: Any) -> Any:
        import json
        from pathlib import Path

        outcome = super().run_agent(ctx=ctx, **kwargs)
        log = Path(ctx.log_dir)
        log.mkdir(parents=True, exist_ok=True)
        pin = log / "model_pin.json"
        if not pin.exists():
            entry = {"model": self.MODEL, "effort": "low", "max_output_tokens": 16000}
            pin.write_text(
                json.dumps(
                    {"agents": {"A4": {**entry, "deadline_s": 120.0, "live": False}}}
                ),
                encoding="utf-8",
            )
        with open(log / "llm_calls.jsonl", "a", encoding="utf-8") as handle:
            for n, result in enumerate(self.calls[-1]["outcomes"], start=1):
                line = {
                    "call_id": outcome.call_id,
                    "agent": "A4",
                    "try": n,
                    "outcome": result,
                    "live": False,
                    "requested_model": self.MODEL,
                }
                handle.write(json.dumps(line) + "\n")
        record = {
            "agent": "A4",
            "call_id": outcome.call_id,
            "source": outcome.source,
            "fallback_reason": outcome.fallback_reason,
            "tries": outcome.tries,
            "live": False,
        }
        (log / f"A4_{outcome.call_id}.json").write_text(json.dumps(record), "utf-8")
        return outcome

    def record_outcome(
        self, ctx: Any, call_id: str, outcome: Mapping[str, Any]
    ) -> None:
        import json
        from pathlib import Path

        super().record_outcome(ctx, call_id, outcome)
        path = Path(ctx.log_dir) / f"A4_{call_id}.json"
        record = json.loads(path.read_text("utf-8"))
        record["action_outcome"] = dict(outcome)
        path.write_text(json.dumps(record), "utf-8")


def answer(action: str = "continue", **kwargs: Any) -> dict[str, Any]:
    """A well-formed answer of A4's schema (every key present)."""
    out = {
        "action": action,
        "reset_mode": None,
        "variable_id": None,
        "new_lower_u": None,
        "new_upper_u": None,
        "limit_id": None,
        "relax_fraction": None,
        "reason": f"stand-in answer: {action}",
    }
    out.update(kwargs)
    return out


def e1(tmp_path: Any, **kwargs: Any) -> tuple[Any, Any]:
    """E1 on the fake HYSYS backend, built as ``test_evaluator.build`` builds it (its
    stand-in variables file and settings); no number is written here."""
    from .test_evaluator import build

    return build(tmp_path, **kwargs)


def at_fraction(evaluator: Any, fraction: float, origin: str = "screening") -> Any:
    """A request at the base point with the first searched candidate moved to
    ``fraction`` of its interval: a point of the stand-in without a number of a case."""
    from sketch2sim.optim.evaluator import Request

    x = dict(evaluator.base_request().x)
    variable = next(
        v
        for v in evaluator._variables.variables
        if v.opposed_by and v.numeric_bounds() is not None
    )
    lo, hi = variable.numeric_bounds()
    x[variable.id] = lo + fraction * (hi - lo)
    return Request(x=x, origin=origin)


def opens(backend: Any) -> int:
    return sum(c.kind == "open" for c in backend.calls)


def kill_own(backend: Any) -> int:
    """End the fake backend's own process, as the identity-checked kill would."""
    pid = backend.pid
    backend.table.kill(pid, backend.table.processes[pid].started)
    return pid


def killing(
    evaluate: Callable[[Any], Any], evaluator: Any, backend: Any, after: int
) -> Callable[[Any], Any]:
    """``evaluate`` that ends the backend's process once, before the call that follows
    ``after`` stored search rows (the stand-in of a crash; the drill is step 5's)."""
    done: list[int] = []

    def call(request: Any) -> Any:
        if not done and evaluator.ledger.search_row_count() >= after:
            done.append(kill_own(backend))
        return evaluate(request)

    call.killed = done  # type: ignore[attr-defined]
    return call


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
