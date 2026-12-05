"""G1's run-level part at M2: the error exit (A9b) of plan rule 4 (plan section 5, row G1;
section 7.1, "Failure handling inside the loop (G1/G2)"; ``orch_decisions_l_ladder.md``,
points 6, 7 and 9, and M3).

A run finishes, stops with a question, or exits with an error: "a crash, a HYSYS that
cannot be restarted, or an LLM output rejected three times" (rule 4, A9b). An error exit
asks nothing, and a re-run reuses what is stored (A11, A12).

:func:`error_exit` is the guard of a run. The run's driver enters it right after C0 has
recorded the invocation, and runs everything after C0 inside it: C1, C1.1 and C2 (from M3),
the start of HYSYS, D0 to D1.2, C3 and C3.1, the Evaluator and the search. The session and
each Evaluator register with it as they are made (:meth:`Guard.register`). On leaving the
guard, for every ``BaseException`` and on a normal end, it ends each registered own HYSYS
(``session.quit()``, which kills only the session's own process) and then closes each
registered Evaluator (``close()``, which releases the ledger's lock), each in its own try,
so that no failure there masks another. Then:

- **Any ``Exception`` except ``EvaluatorStop`` is the error exit** (:data:`EXIT_KINDS`
  names its kind). The guard writes ``ended`` = "error exit: <kind>: <message>" into the
  invocation's entry of ``run_manifest.json`` through ``RunFolder.update_invocation``, as
  C0 writes its stops, and raises :class:`ErrorExit` (exit code :data:`EXIT_CODE`) from the
  original. It writes no ``questions.json`` and no ``report.md``.
- **An ``ended`` already recorded is never overwritten** (amendment (a)): a stop of the run
  (b), (c) or (e), or the driver's "finished", recorded before an error, stands, and the
  :class:`ErrorExit` names it as ``recorded_end``. A stop is never an error exit. When the
  manifest cannot be read, so that a recorded end cannot be ruled out, nothing is written.
- **An interrupt** (a ``BaseException`` that is no ``Exception``, such as
  ``KeyboardInterrupt``) writes nothing and is raised again unchanged, after the cleanup
  (amendment (b)): an own HYSYS left running would make the next start check refuse
  (decision 16). When the cleanup failed, one line on standard error says so (session L's
  rendering).
- **An ``EvaluatorStop``** (``BudgetSpent``, a stop of the loop) passes through unchanged,
  after the cleanup. The guard writes neither "finished" nor a stop: those are the driver's
  (amendment (c)).
- **A cleanup that fails on a normal end or on a stop** (an own HYSYS that cannot be ended,
  an Evaluator that cannot be closed) is itself the error exit, of kind ``hysys`` or
  ``evaluator`` by what failed (session L's rendering).

No ``report.md`` at an error exit, and the exit code 5, are renderings for Haochen's
confirmation (point 7). Section 6 (plan line 231) gives ``questions.json`` and a
``report.md`` to the five stops, while the same line reads "Whichever rule ends the
optimization loop, F1 runs and the report is written" (A13b: "Whichever rule ends the loop,
F1 runs and the report is written."). This module reads an error exit as ending the run, not
as a rule that ends the loop; F1 is M4's. C0's CLI uses the exit codes 2, 3 and 4.

What M2 can reach (point 7): ``RestartLimit`` (B7); every other ``SessionError``, among
them a HYSYS that cannot restart or reopen its base (B7); ``EvaluatorError``, among them an error of E2's engine and a failure of the ladder;
``GateError``; ``RunFolderError``; and any other ``Exception`` (kind ``unexpected``). The
third trigger of A9b, an LLM output rejected three times, is M3's: such an agent raises
:class:`ErrorExit` with the kind :data:`LLM_REJECTED`, which the guard records as given.

:func:`guarded_search` is the thin wrapper of point M3: it registers the Evaluator, runs the
search over E1 (``search(evaluator.evaluate, lambda: evaluator.ledger.rows, **kwargs)``; the
driver passes the engine's ``run_search``) and closes the Evaluator, whatever happens. The
engine imports neither this module nor ``recovery``; this module imports no engine.

Built and tested on the fake HYSYS backend only: no HYSYS run has used it.

**A4, the observer of a run** (stream A-S3, ``BRIEF_A-S3_self_correction.md``, step 2;
amendment 6). :class:`A4Observer` wraps E1's ``evaluate`` (``guarded_search``'s keyword
``observer``). After each stored row it looks for a trigger (a crash of HYSYS; later a
cluster of failed points and a base case that does not converge); a trigger found after
row N is decided at the start of the call for row N+1, so HYSYS is idle while A4 thinks and
a ``stop`` raises :class:`A4Stop` before the next point. A4 chooses from a closed menu
(``agents.a4_correction``); code checks and applies the choice. A fault in A4's own code is
logged as ``a4_error`` and the search goes on; an error of HYSYS or E1 inside an applied
action is not caught. Without an observer nothing here runs and every output is unchanged.
"""

from __future__ import annotations

import sys
import time
import traceback
from collections import deque
from collections.abc import Callable, Iterator, Mapping, Sequence
from contextlib import contextmanager
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Any

from sketch2sim.optim.agents import a4_correction as a4
from sketch2sim.optim.evaluator import (
    SEARCH_ORIGINS,
    EvaluationMonitor,
    EvaluatorError,
    EvaluatorStop,
)
from sketch2sim.optim.gate import GateError
from sketch2sim.optim.hysys import (
    MAX_RESTARTS_WITHOUT_SOLVE,
    RestartLimit,
    SessionError,
    StartRefused,
)
from sketch2sim.optim.hysys.processes import census
from sketch2sim.optim.run_folder import RunFolder, RunFolderError, write_json_atomic

__all__ = [
    "ERROR_EXIT_PREFIX",
    "EXIT_CODE",
    "EXIT_KINDS",
    "LLM_REJECTED",
    "UNEXPECTED",
    "A4Observer",
    "A4Settings",
    "A4Stop",
    "CrashDrill",
    "TriggerScanner",
    "ErrorExit",
    "EvaluationMonitor",
    "Guard",
    "error_exit",
    "exit_kind",
    "guarded_search",
]

EXIT_CODE = 5
"""The exit code of the error exit (point 7, for Haochen's confirmation): C0's CLI uses 2
(settings), 3 (blank required rows) and 4 (the run folder)."""

ERROR_EXIT_PREFIX = "error exit"
"""The start of the ``ended`` text the guard writes: "error exit: <kind>: <message>"."""

LLM_REJECTED = "llm_rejected"
"""The kind an LLM agent's error exit carries at M3 (A9a: "C1, C2, C3: error exit")."""

EXIT_KINDS: tuple[tuple[type[BaseException], str], ...] = (
    (RestartLimit, "restart_limit"),
    (StartRefused, "start_refused"),
    (SessionError, "hysys"),
    (EvaluatorError, "evaluator"),
    (GateError, "gate"),
    (RunFolderError, "run_folder"),
)
"""The kind of an error exit by the error's class, the first match winning (subclasses
included: a ``SessionTimeout`` is ``hysys``); the names are session L's rendering."""

UNEXPECTED = "unexpected"
"""The kind of an ``Exception`` none of :data:`EXIT_KINDS` names (session L's rendering;
not "crash", which rule 4 and E1's R3.1 use for a HYSYS that has gone)."""


class ErrorExit(Exception):
    """The run's error exit (A9b): its ``kind``, its ``message``, the ``exit_code``
    (:data:`EXIT_CODE`), the ``ended`` value already recorded for the invocation when there
    was one (``recorded_end``; then the guard wrote nothing), and the ``problems`` met on
    the way (the cleanup's, the record's, and those of an error exit raised inside). The
    original error is its ``__cause__``."""

    def __init__(
        self,
        kind: str,
        message: str,
        *,
        recorded_end: str | None = None,
        problems: Sequence[str] = (),
    ) -> None:
        if not isinstance(kind, str) or not kind.strip():
            raise ValueError("an error exit's kind is a non-blank string")
        if isinstance(problems, str):
            raise ValueError("an error exit's problems are a collection of texts")
        self.kind = kind
        self.message = str(message)
        self.exit_code = EXIT_CODE
        self.recorded_end = recorded_end
        self.problems = tuple(str(p) for p in problems)
        text = f"{ERROR_EXIT_PREFIX}: {kind}: {self.message}"
        if recorded_end is not None:
            text += f" (the invocation had already ended: {recorded_end})"
        super().__init__(text)


def _describe(error: BaseException) -> str:
    text = str(error)
    return f"{type(error).__name__}: {text}" if text else type(error).__name__


def _warn(problems: Sequence[tuple[str, str]]) -> None:
    """One line on standard error after an interrupt whose cleanup failed, since nothing
    is written then (session L's rendering); it names the Task Manager when an own HYSYS
    may still run."""
    texts = "; ".join(text for _, text in problems)
    line = f"{ERROR_EXIT_PREFIX}: the cleanup after an interrupt failed: {texts}."
    if any(kind == "hysys" for kind, _ in problems):
        line += " End the own HYSYS in the Task Manager."
    print(line, file=sys.stderr)


def exit_kind(error: BaseException) -> str | None:
    """The kind of the error exit an error is, or None for one that is no error exit: an
    ``EvaluatorStop`` (a stop of the loop) or a ``BaseException`` that is no ``Exception``
    (an interrupt)."""
    if not isinstance(error, Exception) or isinstance(error, EvaluatorStop):
        return None
    if isinstance(error, ErrorExit):
        return error.kind
    for cls, kind in EXIT_KINDS:
        if isinstance(error, cls):
            return kind
    return UNEXPECTED


class Guard:
    """What the guard of a run holds: its ``RunFolder`` (with the invocation's ``run_id``)
    and the sessions and Evaluators registered with it."""

    def __init__(self, run_folder: RunFolder) -> None:
        if getattr(run_folder, "run_id", None) is None:
            raise ValueError(
                "the guard needs the RunFolder of the invocation C0 began (its run_id): "
                "update_invocation matches the folder's own run_id"
            )
        self.run_folder = run_folder
        self.sessions: list[Any] = []
        self.evaluators: list[Any] = []
        self.noted: list[tuple[str, str]] = []  # (kind, problem) met outside cleanup()

    def register(self, *, session: Any = None, evaluator: Any = None) -> None:
        """Register the run's ``HysysSession`` or an ``Evaluator`` as it is made; each is
        ended (``quit()``) or closed (``close()``) when the guard is left."""
        if session is not None and all(s is not session for s in self.sessions):
            self.sessions.append(session)
        if evaluator is not None and all(e is not evaluator for e in self.evaluators):
            self.evaluators.append(evaluator)

    def cleanup(self) -> list[tuple[str, str]]:
        """End each own HYSYS, then close each Evaluator, each in its own try; returns the
        problems met, as (kind, text). An interrupt during one of them is raised again
        after the others have run. Once run, the registrations are spent."""
        problems, self.noted = list(self.noted), []
        sessions, self.sessions = self.sessions, []
        evaluators, self.evaluators = self.evaluators, []
        pending: BaseException | None = None
        for session in sessions:
            try:
                session.quit()
            except BaseException as error:  # noqa: BLE001 - every one is kept
                problems.append(
                    ("hysys", f"the own HYSYS could not be ended: {_describe(error)}")
                )
                if not isinstance(error, Exception) and pending is None:
                    pending = error
        for evaluator in evaluators:
            try:
                evaluator.close()
            except BaseException as error:  # noqa: BLE001 - every one is kept
                problems.append(
                    (
                        "evaluator",
                        f"an Evaluator could not be closed: {_describe(error)}",
                    )
                )
                if not isinstance(error, Exception) and pending is None:
                    pending = error
        if pending is not None:
            _warn(problems)
            raise pending
        return problems

    def recorded_end(self) -> str | None:
        """The ``ended`` value already recorded for the invocation, or None."""
        manifest = self.run_folder.read_manifest() or {}
        for entry in reversed(manifest.get("invocations", [])):
            if entry.get("run_id") == self.run_folder.run_id:
                ended = entry.get("ended")
                return None if ended is None else str(ended)
        return None

    def exit(self, kind: str, message: str, problems: Sequence[str] = ()) -> ErrorExit:
        """Record the error exit, unless the invocation has ended already or the manifest
        cannot be read, and return the :class:`ErrorExit` to raise."""
        problems = list(problems)
        try:
            recorded = self.recorded_end()
        except Exception as error:  # noqa: BLE001 - a recorded end cannot be ruled out
            problems.append(
                "ended was not written: the run manifest could not be read: "
                f"{_describe(error)}"
            )
            return ErrorExit(kind, message, problems=problems)
        if recorded is None:
            text = f"{ERROR_EXIT_PREFIX}: {kind}: {message}"
            if problems:  # session L's rendering: the problems ride along in ended
                text += f" (problems: {'; '.join(problems)})"
            try:
                self.run_folder.update_invocation(ended=text)
            except Exception as error:  # noqa: BLE001 - kept on the ErrorExit
                problems.append(f"ended could not be written: {_describe(error)}")
        return ErrorExit(kind, message, recorded_end=recorded, problems=problems)


def _cleanup_kind(problems: Sequence[tuple[str, str]]) -> str:
    """The kind of an error exit that a failed cleanup alone gives: ``hysys`` when an own
    HYSYS could not be ended, else ``evaluator``."""
    return "hysys" if any(kind == "hysys" for kind, _ in problems) else "evaluator"


@contextmanager
def error_exit(run_folder: RunFolder) -> Iterator[Guard]:
    """The guard of a run (point 7 with its amendments (a) to (c)); see the module's
    docstring. Use it as ``with error_exit(folder) as guard:``."""
    guard = Guard(run_folder)
    try:
        yield guard
    except BaseException as error:
        problems = guard.cleanup()
        texts = [text for _, text in problems]
        kind = exit_kind(error)
        if kind is not None:
            message = _describe(error)
            if isinstance(error, ErrorExit):
                message = error.message
                texts = list(error.problems) + texts
            raise guard.exit(kind, message, texts) from error
        if problems and isinstance(error, EvaluatorStop):
            raise guard.exit(_cleanup_kind(problems), "; ".join(texts)) from error
        if problems:  # an interrupt: nothing is written; one line says what is left
            _warn(problems)
        raise
    problems = guard.cleanup()
    if problems:
        texts = [text for _, text in problems]
        raise guard.exit(_cleanup_kind(problems), "; ".join(texts))


def guarded_search(
    guard: Guard,
    evaluator: Any,
    search: Callable[..., Any],
    /,
    *,
    observer: A4Observer | None = None,
    **kwargs: Any,
) -> Any:
    """Run the search over E1 inside the guard (point M3): register the Evaluator, call
    ``search(evaluator.evaluate, lambda: evaluator.ledger.rows, **kwargs)`` and close the
    Evaluator whatever happens; returns what the search returns. A failure of the close
    never replaces the search's error or result: it is noted on the guard, whose end
    records it as kind ``evaluator``. The driver passes the engine's ``run_search``.

    With an ``observer`` (A4, stream A-S3) the search gets ``observer.wrap(evaluate)``
    instead, and ``observer.close`` runs in the ``finally``, before the Evaluator is
    closed; it is told whether the search returned (a trigger still open then is logged
    ``not_decided``) or was left by an exception (a trigger stays open for a resume).
    Without one, nothing changes."""
    guard.register(evaluator=evaluator)
    returned = False
    try:
        evaluate = evaluator.evaluate
        if observer is not None:
            evaluate = observer.wrap(evaluate)
        result = search(evaluate, lambda: evaluator.ledger.rows, **kwargs)
        returned = True
    finally:
        if observer is not None:
            try:
                observer.close(search_returned=returned)
            except Exception as error:  # noqa: BLE001 - A4 never stops a search
                print(
                    f"A4: the observer could not be closed: {_describe(error)}",
                    file=sys.stderr,
                )
        try:
            evaluator.close()
        except Exception as error:  # noqa: BLE001 - kept for the guard's record
            guard.noted.append(
                ("evaluator", f"an Evaluator could not be closed: {_describe(error)}")
            )
    return result


# -- A4: the observer of a run (stream A-S3) --------------------------------------------------


class A4Stop(EvaluatorStop):
    """A stop of the search by A4: the action ``stop``, or the switch for the tries of
    record when the drill's crash trigger got no decision from the model: the crash
    trigger whose ``at_eval_id`` is the ``before_eval_id`` of the ``crash_drill`` line. A
    crash that HYSYS suffers of itself beside the drill never ends a try of record this
    way (amendment 155, 155.3). Like the wall deadline, a resumable stop of the launcher
    (amendment 6, decision 5 of the list "A-S3"); the engine gets no new stop rule, so
    the record's ``stop_rule`` stays None."""

    def __init__(self, reason: str) -> None:
        self.reason = str(reason)
        super().__init__(f"A4: {self.reason}")


@dataclass(frozen=True)
class A4Settings:
    """A4's settings, decided on 1 December (amendment 6, decision 9): settings, not
    handbook values; none changes without Haochen's word. ``try_deadline_s`` and
    ``tries_per_call`` are the 120 s per try of decision 9 and the harness's three tries:
    they set only the reserve for the crash trigger."""

    cluster_window: int = 10
    cluster_threshold: int = 3
    cooldown_rows: int = 10
    max_calls: int = 6
    max_restarts_by_a4: int = 2
    a4_wall_cap_s: float = 600.0
    outcome_window: int = 10
    try_deadline_s: float = 120.0
    tries_per_call: int = 3

    def __post_init__(self) -> None:
        for name in (
            "cluster_window",
            "cluster_threshold",
            "cooldown_rows",
            "max_calls",
            "outcome_window",
            "tries_per_call",
        ):
            value = getattr(self, name)
            if isinstance(value, bool) or not isinstance(value, int) or value < 1:
                raise ValueError(f"A4Settings.{name} is a whole number of at least 1")
        if (
            isinstance(self.max_restarts_by_a4, bool)
            or not isinstance(self.max_restarts_by_a4, int)
            or self.max_restarts_by_a4 < 0
        ):
            raise ValueError(
                "A4Settings.max_restarts_by_a4 is a whole number of at least 0"
            )
        if self.cluster_threshold > self.cluster_window:
            raise ValueError("A4Settings: the cluster threshold exceeds its window")
        for name in ("a4_wall_cap_s", "try_deadline_s"):
            value = getattr(self, name)
            if (
                isinstance(value, bool)
                or not isinstance(value, (int, float))
                or not value > 0
            ):
                raise ValueError(f"A4Settings.{name} is a number of seconds above 0")

    def as_json(self) -> dict[str, Any]:
        return asdict(self)


class CrashDrill:
    """The crash drill (brief step 5; amendment 6, decision 5, and the list "A-S3", item
    8): once per search folder, when ``after_rows`` search rows are stored, end the run's
    own HYSYS by the identity-checked kill of ``hysys/processes.py``, and only that
    process; the next point then meets a gone HYSYS and G1 records the crash and
    restarts (``evaluator.py``, ``_recover_crash``). It logs the process id, its start
    time, the eval_id of the next row and the UTC time before it acts, and never runs
    twice: a ``crash_drill`` line in ``a4_events.jsonl`` means it has run. If the process
    still runs ``session.kill_wait_s`` after the kill, or its identity cannot be checked,
    it raises ``SessionError`` (the error exit). It is used on cs4 only, never in a
    test's command, and only when the launcher's ``--crash-drill-after`` sets it."""

    def __init__(
        self,
        after_rows: int,
        *,
        sleep: Callable[[float], None] | None = None,
        clock: Callable[[], float] | None = None,
        poll_s: float = 1.0,
    ) -> None:
        if (
            isinstance(after_rows, bool)
            or not isinstance(after_rows, int)
            or after_rows < 1
        ):
            raise ValueError(
                "the crash drill's row count is a whole number of at least 1"
            )
        self.after_rows = after_rows
        self._sleep = sleep
        self._clock = clock
        self.poll_s = float(poll_s)

    def run_if_due(self, observer: A4Observer) -> bool:
        """Run the drill when it is due; True when it ended the process now."""
        events, evaluator, session = (
            observer.events,
            observer.evaluator,
            observer.session,
        )
        if events.of("crash_drill"):
            return False  # once per search folder, also across a resume
        rows = int(evaluator.ledger.search_row_count())
        if rows < self.after_rows:
            return False
        if getattr(session, "app", None) is None:
            return self._wait(
                observer, rows, "HYSYS has gone already: G1 restarts it at the next point"
            )
        pid, started = session.own_pid, session.own_started
        if not isinstance(pid, int) or not isinstance(started, int):
            raise SessionError(
                "crash drill: the session has no identified own HYSYS process; nothing "
                "is ended"
            )
        # Not running, or not told apart as the own process: the drill waits for a later
        # call, so that its line is always followed by a kill that the identity check
        # allows and a crash that E1 sees (reviews of 2 December: the first review's
        # fix 2; delta review, nit 3).
        before = census(session.processes)
        if before.error is not None:
            return self._wait(observer, rows, f"the census failed: {before.error}")
        if pid not in before.running:
            return self._wait(
                observer,
                rows,
                "the census does not show the own process running (ended, absent, or "
                "its thread count cannot be read)",
            )
        if before.started.get(pid) != started:
            return self._wait(
                observer,
                rows,
                "the census does not show the own start time (it cannot be read, or "
                "the process id is another process's now)",
            )
        events.append(
            {
                "event": "crash_drill",
                "pid": pid,
                "started": started,
                "before_eval_id": evaluator.ledger.next_eval_id(),
                "search_rows": rows,
                "after_rows": self.after_rows,
            }
        )
        if not session.processes.kill(pid, started):
            raise SessionError(
                f"crash drill: the identity of the own HYSYS (PID {pid}) could not be "
                "checked, so nothing was ended"
            )
        # the session's own clock and sleep (a stand-in's are virtual), unless given
        clock = self._clock or getattr(session, "_clock", None) or time.monotonic
        sleep = self._sleep or getattr(session, "_sleep", None) or time.sleep
        wait_s = float(getattr(session, "kill_wait_s", 30.0))
        begun = clock()
        give_up = begun + wait_s
        while not _own_gone(census(session.processes), pid, started):
            if clock() >= give_up:
                raise SessionError(
                    f"crash drill: the own HYSYS (PID {pid}) still runs {wait_s:g} s "
                    "after the kill; end it in the Task Manager"
                )
            sleep(self.poll_s)
        try:  # the census saw it gone: the evidence that the drill ended it (review H1)
            events.append(
                {
                    "event": "crash_drill_ended",
                    "pid": pid,
                    "started": started,
                    "wait_s": round(max(0.0, clock() - begun), 3),
                }
            )
        except Exception as error:  # noqa: BLE001 - a log line never stops the drill
            observer._fault("crash_drill_ended line", error)
        return True

    def _wait(self, observer: A4Observer, rows: int, reason: str) -> bool:
        """The drill is due but waits for a later call: one ``crash_drill_waiting`` line
        with the reason, once per search folder, so that a run whose drill never acts
        shows why (delta review, nit 6). A fault of the line never stops the drill."""
        if not observer.events.of("crash_drill_waiting"):
            try:
                observer.events.append(
                    {
                        "event": "crash_drill_waiting",
                        "search_rows": rows,
                        "after_rows": self.after_rows,
                        "reason": reason,
                    }
                )
            except Exception as error:  # noqa: BLE001 - a log line never stops the drill
                observer._fault("crash_drill_waiting line", error)
        return False


def _own_gone(observed: Any, pid: int, started: int) -> bool:
    """Whether a census shows the own process no longer running (its PID absent, ended,
    or now another process's); never when the census failed or cannot read it."""
    if observed.error is not None or pid in observed.unreadable:
        return False
    if pid not in observed.running:
        return True
    now = observed.started.get(pid)
    return now is not None and now != started


NOT_ASKED_OFF = "agents off"
NOT_ASKED_CALLS = "call cap"
NOT_ASKED_TIME = "time cap"
NOT_ASKED_RESERVE = "reserved for the crash trigger"
NOT_DECIDED_END = "search ended"
NOT_DECIDED_SUPERSEDED = "superseded on resume"
SUMMARY_FORMAT = "a-s3-a4-summary-1"
RESTART_LIMIT_FROM_SESSION = "session"
RESTART_LIMIT_DEFAULT = "default: the session names no limit"


def session_restart_limit(session: Any) -> tuple[int, str]:
    """The limit of restarts in a row that A4 is shown, and where it came from: the
    session's own ``max_restarts_without_solve`` (a keyword of ``hysys/session.py``, set by
    whoever makes the session), or the session's default (3) when the session names none
    (an older session, a stand-in). The default keeps A4's menu stricter, never
    looser, and ``a4_summary.json`` names the source (review of the restart proposal, a
    point left for its owners; Haochen's yes, amendment 22, point 1)."""
    limit = getattr(session, "max_restarts_without_solve", None)
    if limit is None:
        return MAX_RESTARTS_WITHOUT_SOLVE, RESTART_LIMIT_DEFAULT
    return int(limit), RESTART_LIMIT_FROM_SESSION


PHASES: Mapping[str, str] = {
    "base": "base row",
    "screening": "Morris screening",
    "init": "initial design (Sobol or random points)",
    "backbone": "COBYQA backbone",
    "densify": a4.LAST_PHASE,  # "trust-region BO", where stop is withheld
    "verify": a4.CHECK_PHASE,  # "check rows", where a cluster's stop is withheld too
    "eps_pair": a4.CHECK_PHASE,
    "drift_check": a4.CHECK_PHASE,
}
"""The phase of the search by the origin of a row (shown to A4)."""


def _g1_events(row: Mapping[str, Any]) -> list[Mapping[str, Any]]:
    events = row.get("g1_events")
    return (
        [e for e in events if isinstance(e, Mapping)]
        if isinstance(events, list)
        else []
    )


def _failed(row: Mapping[str, Any]) -> bool:
    """Whether stage 1 failed (a row without a readable gate counts as failed)."""
    gate = row.get("gate")
    return not (isinstance(gate, Mapping) and gate.get("status") == "ok")


def _label(row: Mapping[str, Any]) -> str | None:
    gate = row.get("gate")
    if not isinstance(gate, Mapping) or gate.get("status") == "ok":
        return None
    return str(gate.get("failure_label"))


class TriggerScanner:
    """The trigger rules of brief step 2 over stored rows in ledger order: the observer
    uses it live and on a resume, and a replay of a stored ledger uses it without a run
    (``agents.a4_correction``, ``--replay``), so both find the same triggers.

    - ``crash``: a row whose ``g1_events`` hold an event ``crash`` (any origin); its
      window is the last ``cluster_window`` rows, any origin, up to that row.
    - ``base_unconverged``: the row of origin ``base`` failed stage 1.
    - ``cluster``: at least ``cluster_threshold`` stage-1 failures among the last
      ``cluster_window`` search rows (check rows left out), at most one per
      ``cooldown_rows`` search rows.

    One trigger per row: a crash wins, and a cluster that the same row completes starts
    its cooldown without a trigger of its own. A row is seen once (by its eval_id)."""

    def __init__(
        self,
        settings: A4Settings = A4Settings(),
        view: Callable[[Mapping[str, Any]], Mapping[str, Any]] | None = None,
    ) -> None:
        self.settings = settings
        self.view = view if view is not None else (lambda row: row)
        self.found: list[a4.Trigger] = []
        self._seen: set[int] = set()
        self._recent: deque[int] = deque(maxlen=settings.cluster_window)
        self._search_recent: deque[tuple[int, bool]] = deque(
            maxlen=settings.cluster_window
        )
        self._search_rows = 0  # search rows scanned (the cooldown counts these)
        self._cluster_after = 0  # no cluster trigger before this many search rows

    def scan(self, row: Mapping[str, Any]) -> a4.Trigger | None:
        """Add one stored row to the windows; the trigger it completes, if any."""
        eval_id = int(row["eval_id"])
        if eval_id in self._seen:
            return None
        self._seen.add(eval_id)
        viewed = self.view(row)
        self._recent.append(eval_id)
        s = self.settings
        cluster = False
        if viewed.get("origin") in SEARCH_ORIGINS:  # check rows are left out
            self._search_rows += 1
            self._search_recent.append((eval_id, _failed(viewed)))
            cluster = (
                self._search_rows >= self._cluster_after
                and sum(failed for _, failed in self._search_recent)
                >= s.cluster_threshold
            )
            if cluster:
                self._cluster_after = self._search_rows + s.cooldown_rows
        trigger = None
        if any(e.get("event") == "crash" for e in _g1_events(viewed)):
            trigger = a4.Trigger("crash", tuple(self._recent), eval_id)
        elif viewed.get("origin") == "base" and _failed(viewed):
            trigger = a4.Trigger("base_unconverged", (eval_id,), eval_id)
        elif cluster:
            ids = tuple(i for i, _ in self._search_recent)
            trigger = a4.Trigger("cluster", ids, eval_id)
        if trigger is not None:
            self.found.append(trigger)
        return trigger

    def scan_all(self, rows: Sequence[Mapping[str, Any]]) -> list[a4.Trigger]:
        """Scan rows in eval_id order; the triggers found."""
        for row in sorted(
            (r for r in rows if "eval_id" in r), key=lambda r: r["eval_id"]
        ):
            self.scan(row)
        return list(self.found)


class _Observed:
    """``evaluate`` with the observer around it. ``__self__`` is what the wrapped
    function's is (the Evaluator of a bound ``evaluate``), so the engine checks its E1
    port as it does without an observer."""

    def __init__(self, observer: A4Observer, evaluate: Callable[[Any], Any]) -> None:
        self._observer = observer
        self._evaluate = evaluate
        self.__self__ = getattr(evaluate, "__self__", evaluate)
        self.__wrapped__ = evaluate

    def __call__(self, request: Any) -> Any:
        self._observer._before(request)
        result = self._evaluate(request)
        self._observer._after(result)
        return result


class A4Observer:
    """The observer of one search (brief section 4, step 2). ``decide(trigger, state)``
    returns an ``A4Decision`` (``agents.a4_correction.make_decider``); with ``decide``
    None (the agents off) each trigger is logged ``not_asked: agents off`` and the drill
    still runs. ``view`` is the launcher's view of a row (so that a point the estimate
    could not size counts as failed). ``on_restart(pid)`` is told each new process id of
    the run's HYSYS (G1's restart after a crash, A4's own restart). ``stop_on_fallback``
    is the launcher's switch for the tries of record: the drill's crash trigger (the
    crash trigger whose ``at_eval_id`` is the ``before_eval_id`` of the first
    ``crash_drill`` line) that ends without a decision from the model stops the run
    before the next point, also when a resume's first request decides it. Any other
    crash trigger, a crash that HYSYS suffers of itself, that the fallback, an error or
    the caps leave without a decision from the model is counted, and the run goes on;
    with no ``crash_drill`` line the switch stops the run at no crash (amendment 155,
    155.3, item 2). The action ``stop``, where A4's menu offers it and the model chooses
    it, ends the run as before.

    ``variables`` (a parsed ``variables.json``, a ``SearchSpec`` or ``VariableView`` s)
    and ``solve_budget`` are what A4 is shown of the run; when they are not given they are
    read from the Evaluator.

    ``menu_tier`` is the highest tier of the menu offered: 1 by default (``continue``,
    ``reset``, ``restart``, ``stop``); 2 adds the bound shrink before the Morris-to-Sobol
    boundary. The brief shows tier 2 on HYSYS only after a run of record exists, so a run
    offers it only when its launcher asks for it."""

    def __init__(
        self,
        *,
        session: Any,
        evaluator: Any,
        events_path: str | Path,
        decide: Callable[[a4.Trigger, a4.A4State], a4.A4Decision] | None,
        settings: A4Settings = A4Settings(),
        view: Callable[[Mapping[str, Any]], Mapping[str, Any]] | None = None,
        drill: Any = None,
        on_restart: Callable[[int], Any] | None = None,
        stop_on_fallback: bool = False,
        clock: Callable[[], float] = time.monotonic,
        variables: Any = None,
        solve_budget: int | None = None,
        menu_tier: int = 1,
    ) -> None:
        if not isinstance(settings, A4Settings):
            raise TypeError("A4Observer: settings is an A4Settings")
        if (
            isinstance(menu_tier, bool)
            or not isinstance(menu_tier, int)
            or not 1 <= menu_tier <= a4.TIER
        ):
            raise ValueError(
                f"A4Observer: menu_tier is 1 to {a4.TIER}, not {menu_tier!r}"
            )
        self.menu_tier = menu_tier
        self.session = session
        self.evaluator = evaluator
        self.events_path = Path(events_path)
        self.events = a4.EventsLog(self.events_path)
        self.decide = decide
        self.settings = settings
        self.view = view if view is not None else (lambda row: row)
        self.drill = drill
        self.on_restart = on_restart
        self.stop_on_fallback = bool(stop_on_fallback)
        self.clock = clock
        self._variables = variables
        self._solve_budget = solve_budget
        self.problems: list[str] = []  # faults of A4 that could not be logged
        self._pending: a4.Trigger | None = None
        # the trigger that an earlier invocation left open (``_rebuild``), decided at
        # this invocation's first request: at a cluster its stop is withheld
        # (``a4.withheld_case``)
        self._resumed_id: str | None = None
        self._scanner = TriggerScanner(settings, self.view)
        self._closed = False
        called = [
            line
            for line in self.events.of("decision", "a4_error")
            if line.get("called")
        ]
        self.calls = len(called)
        self.a4_seconds = float(sum(float(line.get("a4_s") or 0.0) for line in called))
        self.restarts_by_a4 = sum(
            1
            for line in self.events.of("applied", "apply_failed")
            if line.get("action") == "restart"
        )
        self._watched: list[dict[str, Any]] = []  # applied, waiting for their outcome
        self._rebuild()

    # -- the window and the triggers ----------------------------------------------------------

    def _rebuild(self) -> None:
        """Scan the stored ledger as the live run would have (a resume): every trigger
        is found again by the same rules; one without a closing line is decided at the
        next call (``A4State.resumed``); it never asks again for a trigger that has one.
        An applied action without its outcome line is watched again."""
        rows = sorted(
            (r for r in getattr(self.evaluator.ledger, "rows", []) if "eval_id" in r),
            key=lambda r: str(r["eval_id"]).zfill(12),
        )
        for row in rows:
            try:
                self._scan(row)
            except Exception as error:  # noqa: BLE001 - as _after: never stops a search
                self._fault(f"scan of row {row.get('eval_id')!r} on resume", error)
        closed = self.events.closed()
        logged = {line.get("trigger_id") for line in self.events.of("trigger")}
        still_open = [t for t in self._found if t.trigger_id not in closed]
        if still_open:
            crashes = [t for t in still_open if t.kind == "crash"]
            keep = crashes[0] if crashes else still_open[-1]
            for trigger in still_open:
                if trigger.trigger_id not in logged:
                    self._quiet_log_trigger(trigger)
                if trigger is not keep:
                    self._quiet_log(
                        "not_decided", trigger, reason=NOT_DECIDED_SUPERSEDED
                    )
            self._pending = keep
            self._resumed_id = keep.trigger_id
        try:
            done = {line.get("trigger_id") for line in self.events.of("outcome")}
            made = {line.get("trigger_id"): line for line in self.events.of("decision")}
            windows = {
                line.get("trigger_id"): line.get("eval_ids") or []
                for line in self.events.of("trigger")
            }
            for line in self.events.of("applied"):
                tid = line.get("trigger_id")
                if tid in done or not isinstance(line.get("before_eval_id"), int):
                    continue
                self._watch(
                    trigger_id=tid,
                    kind=line.get("kind"),
                    action=line.get("action"),
                    call_id=(made.get(tid) or {}).get("call_id"),
                    before=line["before_eval_id"],
                    window=windows.get(tid, []),
                )
            self._check_outcomes(end=False)
        except Exception as error:  # noqa: BLE001 - a fault of A4 never stops a search
            self._fault("outcomes on resume", error)

    def _scan(self, row: Mapping[str, Any]) -> a4.Trigger | None:
        return self._scanner.scan(row)

    @property
    def _found(self) -> list[a4.Trigger]:
        return self._scanner.found

    # -- the wrapper --------------------------------------------------------------------------

    def wrap(self, evaluate: Callable[[Any], Any]) -> Callable[[Any], Any]:
        """``evaluate`` with A4's pre-hook before each call and its look at the row after."""
        return _Observed(self, evaluate)

    def _before(self, request: Any) -> None:
        """(a) the decision of a pending trigger and its action, then (b) the drill if
        due. A ``stop`` raises :class:`A4Stop` here, before the point and before the
        drill. The order is the review's (2 December): with the brief's order, a trigger
        found at the drill's row would be applied to a HYSYS the drill had just ended
        (``reset once`` then fails at ``Close``; ``restart`` hides the crash from E1)."""
        if self._pending is not None:
            trigger, self._pending = self._pending, None
            self._handle(trigger, request)
        if self.drill is not None:
            self.drill.run_if_due(self)

    def _after(self, result: Any) -> None:
        """(c) the stored row through ``view``; a trigger found is decided at the next call.
        A served row is never a trigger."""
        if getattr(result, "served", False):
            return
        try:
            row = result.row
            trigger = self._scan(row)
            self._restarted(row)
            if trigger is not None:
                self._pending = trigger
                self._log_trigger(trigger)
            self._check_outcomes(end=False)
        except Exception as error:  # noqa: BLE001 - a fault of A4 never stops a search
            self._fault("after a row", error)

    # -- the outcome of an applied action (brief step 4) ----------------------------------------

    def _rows_by_id(self) -> dict[int, Mapping[str, Any]]:
        return {r["eval_id"]: r for r in self.evaluator.ledger.rows if "eval_id" in r}

    def _watch(
        self,
        *,
        trigger_id: Any,
        kind: Any,
        action: Any,
        call_id: Any,
        before: int,
        window: Sequence[int],
    ) -> None:
        rows = self._rows_by_id()
        self._watched.append(
            {
                "trigger_id": trigger_id,
                "kind": kind,
                "action": action,
                "call_id": call_id,
                "before_eval_id": before,
                "failures_before": sum(
                    1 for i in window if i in rows and _failed(self.view(rows[i]))
                ),
                "rows_before": sum(1 for i in window if i in rows),
            }
        )

    def _check_outcomes(self, *, end: bool) -> None:
        """Write the outcome line of each applied action once ``outcome_window`` search
        rows have followed it, or at the end of the search; also into the harness's
        record of its call (``record_outcome``)."""
        if not self._watched:
            return
        window = self.settings.outcome_window
        rows = sorted(
            (
                r
                for r in self.evaluator.ledger.rows
                if r.get("origin") in SEARCH_ORIGINS
            ),
            key=lambda r: r["eval_id"],
        )
        waiting = []
        for watched in self._watched:
            after = [
                self.view(r) for r in rows if r["eval_id"] >= watched["before_eval_id"]
            ]
            if len(after) < window and not end:
                waiting.append(watched)
                continue
            counted = after[:window]
            outcome = {
                "failures_before": watched["failures_before"],
                "rows_before": watched["rows_before"],
                "failures_after": sum(1 for r in counted if _failed(r)),
                "rows_after": len(counted),
                "next_converged_eval_id": next(
                    (r["eval_id"] for r in after if not _failed(r)), None
                ),
                "at_end": len(counted) < window,
            }
            self.events.append(
                {
                    "event": "outcome",
                    "trigger_id": watched["trigger_id"],
                    "kind": watched["kind"],
                    "action": watched["action"],
                    "call_id": watched["call_id"],
                    "before_eval_id": watched["before_eval_id"],
                    **outcome,
                }
            )
            record = getattr(self.decide, "record_outcome", None)
            if record is not None and watched["call_id"]:
                try:
                    # the harness keeps this mapping under the record's action_outcome
                    record(watched["call_id"], {"action": watched["action"], **outcome})
                except Exception as error:  # noqa: BLE001 - the harness's record
                    self._fault(f"record_outcome({watched['call_id']})", error)
        self._watched = waiting

    def _restarted(self, row: Mapping[str, Any]) -> None:
        """Tell ``on_restart`` the new process id of each restart G1 made in this row."""
        for event in _g1_events(row):
            pid = event.get("pid")
            if (
                event.get("event") == "restart"
                and event.get("outcome") == "reopened"
                and isinstance(pid, int)
                and not isinstance(pid, bool)
            ):
                self._notify_restart(pid)

    def _notify_restart(self, pid: int | None) -> None:
        if self.on_restart is None or pid is None:
            return
        try:
            self.on_restart(pid)
        except Exception as error:  # noqa: BLE001 - the marker is the launcher's
            self._fault(f"on_restart({pid})", error)

    # -- one trigger ----------------------------------------------------------------------------

    def _handle(self, trigger: a4.Trigger, request: Any = None) -> None:
        decision: a4.A4Decision | None = None
        why_not = "not decided"
        try:
            decision, why_not = self._resolve(trigger, request)
        except Exception as error:  # noqa: BLE001 - a fault in A4's own logging
            self._fault(f"trigger {trigger.kind}", error)
            decision, why_not = None, f"a4_error: {type(error).__name__}"
        if decision is None or decision.source != "llm":
            if (
                trigger.kind == "crash"
                and self.stop_on_fallback
                and self._is_drill_crash(trigger)
            ):
                raise A4Stop(f"crash trigger not decided by the model: {why_not}")
        if decision is not None:
            self._apply(trigger, decision)

    def _is_drill_crash(self, trigger: a4.Trigger) -> bool:
        """Whether ``trigger`` is the drill's own crash trigger: its ``at_eval_id`` EQUALS
        the ``before_eval_id`` of the first ``crash_drill`` line of the events log, a
        whole number and not a bool (True would equal eval_id 1), as
        ``record_check.Folder.crash_decision`` and line 4 of ``check_a4`` find the
        drill's trigger (amendment 155, 155.3, item 2). Equal, never at or above as
        ``_reserve_held`` reads it: a crash after the drill's is one that HYSYS suffers
        of itself. With no ``crash_drill`` line no crash is the drill's."""
        drills = self.events.of("crash_drill")
        if not drills:
            return False
        before = drills[0].get("before_eval_id")
        if isinstance(before, bool) or not isinstance(before, int):
            return False
        return trigger.at_eval_id == before

    def _resolve(
        self, trigger: a4.Trigger, request: Any = None
    ) -> tuple[a4.A4Decision | None, str]:
        """Ask, or log why not; returns the checked decision (None when there is none)
        and, when it is not the model's, why. ``request`` is the one at which A4 is
        asked (``state``)."""
        reason = self._not_asked(trigger)
        if reason is not None:
            self._log("not_asked", trigger, reason=reason[0], detail=reason[1])
            return None, f"not asked: {reason[0]}"
        called, spent = False, 0.0
        try:
            state = self.state(trigger, request)
            available = a4.available_actions(trigger, state)
            # an action left out of the menu is written with why and its case, before the
            # call, so that the record shows what A4 could not choose (the advising
            # session's ruling of 4 December, amendment 87: a cluster's stop only at a live
            # search request of a phase before the last one; amendment 96, 96.5, item 3:
            # a crash's and an unconverged base's stop withheld in the last phase)
            case = a4.withheld_case(trigger, state)
            for action, why in a4.withheld_actions(trigger, state).items():
                self._log(
                    a4.WITHHELD_EVENT,
                    trigger,
                    action=action,
                    reason=why,
                    case=case,
                    phase=state.phase,
                    phase_now=state.phase_now,
                    resumed=state.resumed,
                    last_phase_stored=state.last_phase_stored,
                )
            called = True
            started = self.clock()
            try:
                decision = self.decide(trigger, state)
            finally:  # one call, counted once, whether it returned or raised
                spent = max(0.0, self.clock() - started)
                self.calls += 1
                self.a4_seconds += spent
            problems = _decision_problems(decision, available, state)
            if problems:
                raise ValueError(
                    "the decider's answer is not applicable: " + "; ".join(problems)
                )
            self._log(
                "decision",
                trigger,
                call_id=decision.call_id,
                action=decision.action,
                args=decision.args(),
                source=decision.source,
                fallback_reason=decision.fallback_reason,
                tries=decision.tries,
                reason=decision.reason,
                called=True,
                a4_s=round(spent, 3),
            )
        except Exception as error:  # noqa: BLE001 - A4's own code: logged, never raised
            self._log(
                "a4_error",
                trigger,
                error_class=type(error).__name__,
                error=str(error)[:500],
                traceback=traceback.format_exc()[-4000:],
                called=called,
                a4_s=round(spent, 3),
            )
            return None, f"a4_error: {type(error).__name__}"
        if decision.source != "llm":
            return decision, f"fallback: {decision.fallback_reason}"
        return decision, ""

    def _not_asked(self, trigger: a4.Trigger) -> tuple[str, str] | None:
        s = self.settings
        if self.decide is None:
            return NOT_ASKED_OFF, "the agents are off"
        if self.calls >= s.max_calls:
            return NOT_ASKED_CALLS, f"{self.calls} calls made, the cap is {s.max_calls}"
        if self.a4_seconds >= s.a4_wall_cap_s:
            return (
                NOT_ASKED_TIME,
                f"{self.a4_seconds:.1f} s spent, the cap is {s.a4_wall_cap_s:g} s",
            )
        if trigger.kind != "crash" and self._reserve_held():
            one_call = s.tries_per_call * s.try_deadline_s
            if not (
                self.calls + 1 < s.max_calls
                and self.a4_seconds + one_call < s.a4_wall_cap_s
            ):
                return (
                    NOT_ASKED_RESERVE,
                    f"{self.calls} calls and {self.a4_seconds:.1f} s spent; one call of "
                    f"up to {one_call:g} s is kept for the crash trigger",
                )
        return None

    def _reserve_held(self) -> bool:
        """While a drill is set and its crash trigger has no closing line (amendment 6,
        list "A-S3", item 6)."""
        if self.drill is None:
            return False
        drills = self.events.of("crash_drill")
        if not drills:
            return True
        before = drills[0].get("before_eval_id")
        closed = self.events.closed()
        return not any(
            t.kind == "crash"
            and isinstance(before, int)
            and t.at_eval_id >= before
            and t.trigger_id in closed
            for t in self._found
        )

    def state(self, trigger: a4.Trigger, request: Any = None) -> a4.A4State:
        """What A4 is shown of the run when it decides ``trigger`` (built in code).
        ``request`` is the one at which A4 is asked: the phase of its origin
        (``A4State.phase_now``; None without a request) is the phase the search is in now,
        except at a resume's first request, which replays a stored row. A trigger is
        decided at the request after its last row, so a cluster that the backbone's last
        row completes is decided at the first request of the last phase (review of 4
        December); a trigger that an earlier invocation left open is decided at the
        resume's first request (``A4State.resumed``). Whether a row of the last phase is
        stored (``A4State.last_phase_stored``) is read from the same ledger."""
        ledger = self.evaluator.ledger
        rows = {r["eval_id"]: r for r in ledger.rows if "eval_id" in r}
        window = tuple(self.view(rows[i]) for i in trigger.eval_ids if i in rows)
        source = self._variables
        if source is None:
            source = getattr(self.evaluator, "_variables", None)
        budget = self._solve_budget
        if budget is None:
            budget = getattr(self.evaluator, "_solve_budget", None)
        at = rows.get(trigger.at_eval_id, {})
        now = getattr(request, "origin", None)
        # tier 1 reads no record of the search folder (delta review, nit 4): only the
        # bound shrink of tier 2 needs spec_edits.jsonl and search.json
        tier2 = self.menu_tier >= 2
        return a4.A4State(
            trigger=trigger,
            window=window,
            variables=a4.variable_views(source),
            phase=PHASES.get(str(at.get("origin")), str(at.get("origin"))),
            budget_used=int(ledger.search_row_count()),
            budget_total=budget,
            restarts_without_solve=int(self.session.restarts_without_solve),
            max_restarts_without_solve=session_restart_limit(self.session)[0],
            restarts_by_a4=self.restarts_by_a4,
            max_restarts_by_a4=self.settings.max_restarts_by_a4,
            cold=bool(getattr(self.evaluator, "cold", False)),
            earlier=self._earlier(),
            shrunk=a4.shrunk_ids(self.events_path.parent) if tier2 else (),
            tier=self.menu_tier,
            before_boundary=self._before_boundary(rows.values()) if tier2 else False,
            phase_now=PHASES.get(str(now), str(now)) if now is not None else None,
            resumed=trigger.trigger_id == self._resumed_id,
            last_phase_stored=any(
                PHASES.get(str(r.get("origin"))) == a4.LAST_PHASE
                for r in rows.values()
            ),
        )

    def _before_boundary(self, rows: Any = None) -> bool:
        """Before the Morris-to-Sobol boundary: no Sobol, backbone or densify row is
        stored and the search folder's record holds no E4 (``_choose_kept`` has not run),
        so a bound shrink still reaches every phase after E4 (tier 2)."""
        if rows is None:
            rows = self.evaluator.ledger.rows
        return not any(
            r.get("origin") in ("init", "backbone", "densify") for r in rows
        ) and not a4.e4_chosen(self.events_path.parent)

    def _earlier(self) -> tuple[dict[str, Any], ...]:
        """The earlier decisions, each with what was applied and its outcome."""
        out = []
        for line in self.events.of("decision"):
            tid = line.get("trigger_id")
            applied = [
                a for a in self.events.of("applied") if a.get("trigger_id") == tid
            ]
            outcome = [
                o for o in self.events.of("outcome") if o.get("trigger_id") == tid
            ]
            out.append(
                {
                    "kind": line.get("kind"),
                    "action": line.get("action"),
                    "args": line.get("args"),
                    "source": line.get("source"),
                    "applied": bool(applied),
                    "outcome": {
                        k: outcome[-1].get(k)
                        for k in ("failures_before", "failures_after", "rows_after")
                    }
                    if outcome
                    else None,
                }
            )
        return tuple(out)

    # -- the actions (tier 1) -----------------------------------------------------------------

    def _apply(self, trigger: a4.Trigger, decision: a4.A4Decision) -> None:
        """Apply a checked decision. An error of HYSYS or E1 inside the action is not
        caught (G1 and the guard handle it as today); it is logged first when it can be."""
        action = decision.action
        if action == "shrink_bound":
            self._apply_shrink(trigger, decision)
            return
        if action not in ("continue", "reset", "restart", "stop"):  # tier 3
            self._quiet_log(
                "a4_error",
                trigger,
                error_class="ValueError",
                error=f"{action}: not built",
            )
            return
        before = self.evaluator.ledger.next_eval_id()
        detail: Any
        try:
            if action == "continue":
                detail = "nothing: the G2 ladder alone"
            elif action == "reset" and decision.reset_mode == "cold_rest_of_run":
                self.evaluator.cold_per_evaluation()
                detail = "every later point starts from the reopened base copy"
            elif action == "reset":
                if getattr(self.session, "case", None) is not None:
                    # under the session's own deadline, as every other call to HYSYS on
                    # this path: a Close that never returns ends the run's own HYSYS
                    # there, and the error passes through (review of the crash smoke's
                    # path, 2 December, finding 2)
                    with self.session.deadline(float(self.session.open_timeout_s)):
                        self.session.close()
                    detail = "the case was closed: the next point reopens the base copy"
                else:
                    detail = "no case was open: the next point opens the base copy"
            elif action == "restart":
                old = (self.session.own_pid, self.session.own_started)
                self.restarts_by_a4 += 1
                self.session.restart()
                detail = {
                    "old_pid": old[0],
                    "old_started": old[1],
                    "new_pid": self.session.own_pid,
                    "new_started": self.session.own_started,
                    "restarts_without_solve": self.session.restarts_without_solve,
                }
            else:
                detail = "A4Stop before the next point"
        except BaseException as error:
            self._quiet_log(
                "apply_failed",
                trigger,
                action=action,
                before_eval_id=before,
                error_class=type(error).__name__,
                error=str(error)[:500],
            )
            raise
        self._quiet_log(
            "applied", trigger, action=action, before_eval_id=before, detail=detail
        )
        try:
            self._watch(
                trigger_id=trigger.trigger_id,
                kind=trigger.kind,
                action=action,
                call_id=decision.call_id,
                before=before,
                window=trigger.eval_ids,
            )
        except Exception as error:  # noqa: BLE001 - a fault of A4 never stops a search
            self._fault("watch an outcome", error)
        if action == "restart":
            self._notify_restart(self.session.own_pid)
        if action == "stop":
            raise A4Stop(
                f"stop chosen at the {trigger.kind} trigger: {decision.reason}".rstrip(
                    ": "
                )
            )

    def _apply_shrink(self, trigger: a4.Trigger, decision: a4.A4Decision) -> None:
        """Tier 2: write the bound shrink to ``spec_edits.jsonl`` for the engine, which
        applies it to every phase after E4 (``engine/loop.py``, ``post_e4_spec``). It
        touches neither HYSYS nor E1, so a fault here is A4's own (``a4_error``) and the
        search goes on; a shrink that comes after the boundary is refused the same way."""
        before = self.evaluator.ledger.next_eval_id()
        try:
            if not self._before_boundary():
                raise ValueError(
                    "the Morris-to-Sobol boundary has passed: E4 is chosen already"
                )
            edit = a4.write_shrink(self.events_path.parent, trigger, decision)
        except Exception as error:  # noqa: BLE001 - A4's own code: logged, never raised
            self._quiet_log(
                "a4_error",
                trigger,
                error_class=type(error).__name__,
                error=str(error)[:500],
                called=False,
                a4_s=0.0,
            )
            return
        self._quiet_log(
            "applied",
            trigger,
            action="shrink_bound",
            before_eval_id=before,
            detail={"variable_id": edit["variable_id"], "new_u": edit["new_u"]},
        )
        try:
            self._watch(
                trigger_id=trigger.trigger_id,
                kind=trigger.kind,
                action="shrink_bound",
                call_id=decision.call_id,
                before=before,
                window=trigger.eval_ids,
            )
        except Exception as error:  # noqa: BLE001 - a fault of A4 never stops a search
            self._fault("watch an outcome", error)

    # -- the log ----------------------------------------------------------------------------------

    def _log(self, event: str, trigger: a4.Trigger, **fields: Any) -> dict[str, Any]:
        return self.events.append(
            {
                "event": event,
                "trigger_id": trigger.trigger_id,
                "kind": trigger.kind,
                **fields,
            }
        )

    def _quiet_log(self, event: str, trigger: a4.Trigger, **fields: Any) -> None:
        try:
            self._log(event, trigger, **fields)
        except Exception as error:  # noqa: BLE001 - a fault of A4 never stops a search
            self._fault(f"log {event}", error)

    def _log_trigger(self, trigger: a4.Trigger) -> None:
        rows = {r["eval_id"]: r for r in self.evaluator.ledger.rows if "eval_id" in r}
        at = rows.get(trigger.at_eval_id, {})
        self._log(
            "trigger",
            trigger,
            eval_ids=list(trigger.eval_ids),
            at_eval_id=trigger.at_eval_id,
            failure_labels=[
                _label(self.view(rows[i])) for i in trigger.eval_ids if i in rows
            ],
            phase=PHASES.get(str(at.get("origin")), str(at.get("origin"))),
        )

    def _quiet_log_trigger(self, trigger: a4.Trigger) -> None:
        try:
            self._log_trigger(trigger)
        except Exception as error:  # noqa: BLE001 - a fault of A4 never stops a search
            self._fault("log trigger", error)

    def _fault(self, where: str, error: BaseException) -> None:
        """A fault of A4's own code outside a trigger's decision: kept in the summary."""
        self.problems.append(f"{where}: {type(error).__name__}: {str(error)[:300]}")

    # -- the end --------------------------------------------------------------------------------

    def close(self, *, search_returned: bool = True) -> None:
        """At the end of ``guarded_search``. When the search returned, a trigger still open
        is logged ``not_decided: search ended``; when it was left by an exception (a stop
        to resume, an error exit), the trigger stays open for the next run. Then
        ``a4_summary.json``. Never raises an ``Exception``."""
        if self._closed:
            return
        self._closed = True
        if search_returned and self._pending is not None:
            trigger, self._pending = self._pending, None
            self._quiet_log("not_decided", trigger, reason=NOT_DECIDED_END)
        if search_returned:
            try:
                self._check_outcomes(end=True)
            except Exception as error:  # noqa: BLE001 - a fault of A4 never stops a search
                self._fault("outcomes at the end", error)
        try:
            write_json_atomic(
                self.events_path.with_name(a4.SUMMARY_FILE), self.summary()
            )
        except Exception as error:  # noqa: BLE001 - a fault of A4 never stops a search
            self._fault("a4_summary.json", error)

    def _restart_limit_record(self) -> dict[str, Any]:
        """``restart_limit`` of ``a4_summary.json``: the limit of restarts in a row that A4
        is shown and its source (``session_restart_limit``); a limit that cannot be read
        is named, so that the summary is still written."""
        try:
            value, source = session_restart_limit(self.session)
        except Exception as error:  # noqa: BLE001 - a fault of A4 never stops a search
            return {"value": None, "source": f"unreadable: {type(error).__name__}"}
        return {"value": value, "source": source}

    def summary(self) -> dict[str, Any]:
        """The counts of ``a4_summary.json`` (brief step 4), from the events log; the
        counts of the events are ``a4_correction.event_counts``, which ``check_a4``
        recomputes. ``restart_limit`` names the limit of restarts in a row that A4 is
        shown and where it came from (an added key; the format stays)."""
        drill = self.events.of("crash_drill")
        waiting = self.events.of("crash_drill_waiting")
        return {
            "format": SUMMARY_FORMAT,
            "settings": self.settings.as_json(),
            "menu_tier": self.menu_tier,
            "restart_limit": self._restart_limit_record(),
            **a4.event_counts(self.events.lines),
            "calls": self.calls,
            "a4_wall_s": round(self.a4_seconds, 3),
            "restarts_by_a4": self.restarts_by_a4,
            "restarts_by_g1": sum(
                1
                for row in getattr(self.evaluator.ledger, "rows", [])
                for event in _g1_events(row)
                if event.get("event") == "restart"
            ),
            "outcomes": self.events.of("outcome"),
            "drill": drill[0] if drill else None,
            "drill_waiting": waiting[0] if waiting else None,
            "problems": list(self.problems),
        }


def _decision_problems(
    decision: Any, available: Mapping[str, Mapping[str, Any]], state: a4.A4State
) -> list[str]:
    """The observer's own check of what a decider returned, before anything is applied."""
    if not isinstance(decision, a4.A4Decision):
        return [f"the decider returned {type(decision).__name__}, not an A4Decision"]
    problems = []
    if decision.source not in ("llm", "fallback"):
        problems.append(f"source {decision.source!r} is neither llm nor fallback")
    if decision.action not in available:
        problems.append(f"{decision.action!r} is not available for this trigger")
    elif decision.action == "reset" and decision.reset_mode not in available[
        "reset"
    ].get("reset_mode", ()):
        problems.append(f"reset mode {decision.reset_mode!r} is not available")
    if decision.action == "shrink_bound":  # the same rules, whatever the decider
        problems.extend(
            a4.shrink_problems(
                {
                    "variable_id": decision.variable_id,
                    "new_lower_u": decision.new_lower_u,
                    "new_upper_u": decision.new_upper_u,
                },
                state,
            )
        )
    if decision.action == "relax_limit":
        problems.append("relax_limit is not built")
    return problems
