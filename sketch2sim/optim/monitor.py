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
"""

from __future__ import annotations

import sys
from collections.abc import Callable, Iterator, Sequence
from contextlib import contextmanager
from typing import Any

from sketch2sim.optim.evaluator import EvaluationMonitor, EvaluatorError, EvaluatorStop
from sketch2sim.optim.gate import GateError
from sketch2sim.optim.hysys import RestartLimit, SessionError, StartRefused
from sketch2sim.optim.run_folder import RunFolder, RunFolderError

__all__ = [
    "ERROR_EXIT_PREFIX",
    "EXIT_CODE",
    "EXIT_KINDS",
    "LLM_REJECTED",
    "UNEXPECTED",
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
    **kwargs: Any,
) -> Any:
    """Run the search over E1 inside the guard (point M3): register the Evaluator, call
    ``search(evaluator.evaluate, lambda: evaluator.ledger.rows, **kwargs)`` and close the
    Evaluator whatever happens; returns what the search returns. A failure of the close
    never replaces the search's error or result: it is noted on the guard, whose end
    records it as kind ``evaluator``. The driver passes the engine's ``run_search``."""
    guard.register(evaluator=evaluator)
    try:
        result = search(evaluator.evaluate, lambda: evaluator.ledger.rows, **kwargs)
    finally:
        try:
            evaluator.close()
        except Exception as error:  # noqa: BLE001 - kept for the guard's record
            guard.noted.append(
                ("evaluator", f"an Evaluator could not be closed: {_describe(error)}")
            )
    return result
