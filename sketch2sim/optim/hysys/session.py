"""``HysysSession``: one HYSYS process and one open case, the one module that owns them.

The session wrapper of G1 (plan section 5, rows G1 and the black-box contract of
section 7.1): it starts HYSYS only when the start check of decision 16 allows it,
records the one process it started (its PID and its start time), opens the case and
holds or releases its solver, saves it, quits, kills only its own process when a call
outlasts its deadline, and restarts with the case reopened, ending the run after three
consecutive restarts with no completed solve (A9b; a constant in code, not a workbook
row). What a solve is and how a point is evaluated are E1's (M2); this module owns the
process and the case. It counts the cases opened in its process (``opens_since_start``)
and makes the planned restart, :meth:`HysysSession.recycle`, a new process while its own
one still runs (Haochen's word of 4 December 2026, amendment 60, 60.9; the design in
amendment 59, 59.4): each reopen in one HYSYS process takes longer than the one before,
and a new process starts it again. When to recycle is E1's.

Decision 16 is the rule for the processes: an entry with at least one thread is running,
an entry with no thread has ended, and an entry whose thread count cannot be read makes
the session refuse; the session kills only its own process, known by its PID and its
start time (:mod:`.processes`). Every step that can hold the run has a time limit:

- the start: when ``DispatchEx`` has not returned within ``start_timeout_s`` (default
  300 s, above the slowest start measured, 77 s: facts file section 1), the timer
  records the deadline and calls for a host check. A pending activation supplies no
  process identity; even a single newly listed process is left alone. If activation
  never returns, the caller's run-level watchdog ends the run;
- the reopen of a restart, under :meth:`deadline` with ``open_timeout_s`` (default
  120 s; the slowest open measured took 8.6 s: facts file section 16);
- ``Quit``: a watchdog kills the own process when ``Quit`` has not returned within
  ``quit_wait_s``. A dispatch without an authenticated process receives no ``Quit``;
- a kill: the session waits up to ``kill_wait_s`` (default 30 s) for its process to stop
  running, and when it still runs, or that cannot be told, it raises
  :class:`SessionError`, the run's error exit (A9b).

Each timer acts only while the call it guards is still waiting, decided under one lock,
so an alarm that goes off as its block ends kills nothing. After authentication, an error causes the
session to try to end its own process before propagating the error. Two
things the time limits rest on were never run against HYSYS: that a pending call on
an authenticated server fails after its termination, and the start-time and kill checks
of :mod:`.processes`. The run-level watchdog covers a call that stays blocked.

COM members it uses, each verified live (facts file sections 1, 2 and 13; the
registry ``hysys_com_facts.json``): ``DispatchEx("HYSYS.Application")``, ``Visible``
(put), ``SimulationCases.Open``, ``Activate``, ``Solver.CanSolve`` (put), ``SaveAs``,
``Close`` and ``Quit``. It does not read ``Solver.CanSolve`` back (that read is not
among the verified members); it keeps the hold state itself. It saves only with the
solver free (facts file section 13, row "saving").

The COM factory, the process table, the clock and the timer are injected, so the
session is tested against a stand-in object model, without HYSYS (decision 16).
"""

from __future__ import annotations

import threading
import time
from collections.abc import Callable, Iterator
from contextlib import contextmanager
from pathlib import Path
from typing import Any

from .processes import ProcessTable, WindowsProcessTable, census

PROG_ID = "HYSYS.Application"
_ENDED_OR_GONE = "ended_or_already_gone"
_HOST_CHECK = "Check the HYSYS processes on the host before another start."
MAX_RESTARTS_WITHOUT_SOLVE = (
    3  # A9b: three consecutive restarts with no completed solve
)

TimerFactory = Callable[[float, Callable[[], None]], Any]


class SessionError(RuntimeError):
    """The session cannot do what was asked; the message says why. Raised as such when
    the session's own process still runs, or cannot be told to have stopped, after a
    kill: the run's error exit (A9b)."""


class StartRefused(SessionError):
    """The start check of decision 16 refused, or no single new process of its own
    appeared (or its start time could not be read)."""


class SessionTimeout(SessionError):
    """A startup or COM call exceeded its deadline. An unverified startup process
    receives no termination request."""


class RestartLimit(SessionError):
    """The session's limit of consecutive restarts with no completed solve (three by
    default) is reached: the run ends in the error exit (A9b)."""


def _dispatch_ex(prog_id: str) -> Any:
    from win32com.client import DispatchEx  # pywin32; Windows only

    return DispatchEx(prog_id)


class _Alarm:
    """A timer whose action runs only while the block it guards has not ended. Whether
    it acts is decided under one lock: :meth:`settle` (the end of the block) waits for an
    action in progress, and after it the action does nothing, also when the timer thread
    had already passed ``threading.Timer``'s own check, which ``cancel()`` alone cannot
    stop. The action runs in the timer thread. An error in it is kept,
    not lost to ``threading.excepthook``."""

    def __init__(
        self, timer: TimerFactory, seconds: float, action: Callable[[], Any]
    ) -> None:
        self._lock = threading.Lock()
        self._over = False
        self._action = action
        self.fired = False
        self.result: Any = None
        self.error: str | None = None
        self._timer = timer(seconds, self._expire)
        self._timer.daemon = True

    def _expire(self) -> None:
        with self._lock:
            self._fire_once()

    def _fire_once(self) -> None:
        """Called under the lock from the timer or the final elapsed-time check."""
        if self._over or self.fired:
            return
        self.fired = True
        try:
            self.result = self._action()
        except Exception as error:  # noqa: BLE001 - kept for the record
            self.error = f"{type(error).__name__}: {error}"

    def start(self) -> None:
        self._timer.start()

    def settle(self, deadline_passed: Callable[[], bool] | None = None) -> bool:
        """Finish the alarm, recording an elapsed deadline even if its thread ran late."""
        try:
            self._timer.cancel()
            self._seal(deadline_passed)
        except BaseException:
            # Cancellation or waiting for the action can be interrupted on Windows.
            # Finish the same barrier before propagating the original exception.
            while not self._over:
                try:
                    self._seal(deadline_passed)
                except (KeyboardInterrupt, SystemExit):
                    continue
                except Exception:
                    # An unreadable clock cannot prove expiry. Still close the alarm.
                    deadline_passed = None
            raise
        return self.fired

    def settle_after_error(self, deadline_passed: Callable[[], bool]) -> None:
        """An interrupt may have prevented entry into settle on the dispatch path."""
        while not self._over:
            try:
                self.settle(deadline_passed)
            except BaseException:
                # Preserve the caller's original failure. settle seals an interrupted
                # cancellation, and a further interrupt before entry can be retried.
                continue

    def _seal(self, deadline_passed: Callable[[], bool] | None = None) -> None:
        with self._lock:
            if deadline_passed is not None and not self.fired and deadline_passed():
                self._fire_once()
            self._over = True


class HysysSession:
    """One HYSYS process and one open case.

    ``processes`` is the process table (default: :class:`WindowsProcessTable`);
    ``dispatch`` makes the application object (default: pywin32's ``DispatchEx``,
    which starts a new AspenHysys.exe); ``log`` receives ``(event, record)`` pairs.
    The startup timer can write ``start_timeout`` while activation is pending, so a
    shared log sink must accept a call from the timer thread. The time
    limits, in seconds: ``start_timeout_s`` for ``DispatchEx``, ``open_timeout_s`` for the
    reopen of a restart, ``quit_wait_s`` for ``Quit`` and for the process to leave after
    it, ``kill_wait_s`` for the process to stop after a kill; after ``DispatchEx`` has
    returned, the session looks for its new process for up to ``pid_wait_s``, every
    ``poll_s``, as it does in every wait.
    """

    def __init__(
        self,
        processes: ProcessTable | None = None,
        dispatch: Callable[[str], Any] | None = None,
        *,
        visible: bool = False,
        log: Callable[[str, dict], None] | None = None,
        pid_wait_s: float = 10.0,
        quit_wait_s: float = 90.0,
        poll_s: float = 2.0,
        start_timeout_s: float = 300.0,
        open_timeout_s: float = 120.0,
        kill_wait_s: float = 30.0,
        sleep: Callable[[float], None] = time.sleep,
        clock: Callable[[], float] = time.monotonic,
        timer: TimerFactory = threading.Timer,
        max_restarts_without_solve: int = MAX_RESTARTS_WITHOUT_SOLVE,
        restart_wait_step_s: float = 0.0,
        restart_wait_max_s: float = 120.0,
    ) -> None:
        if (
            isinstance(max_restarts_without_solve, bool)
            or not isinstance(max_restarts_without_solve, int)
            or max_restarts_without_solve < 1
        ):
            raise ValueError(
                "max_restarts_without_solve must be a positive integer, got "
                f"{max_restarts_without_solve!r}"
            )
        for name, value in (
            ("restart_wait_step_s", restart_wait_step_s),
            ("restart_wait_max_s", restart_wait_max_s),
        ):
            if (
                isinstance(value, bool)
                or not isinstance(value, (int, float))
                or not 0 <= value < float("inf")
            ):
                raise ValueError(
                    f"{name} must be a finite number of seconds, not negative, "
                    f"got {value!r}"
                )
        for name, value in (
            ("quit_wait_s", quit_wait_s),
            ("start_timeout_s", start_timeout_s),
            ("open_timeout_s", open_timeout_s),
        ):
            if not value > 0:
                raise ValueError(f"{name} must be positive, got {value!r}")
        for name, value in (
            ("pid_wait_s", pid_wait_s),
            ("poll_s", poll_s),
            ("kill_wait_s", kill_wait_s),
        ):
            if not value >= 0:
                raise ValueError(f"{name} must not be negative, got {value!r}")
        self.processes = processes if processes is not None else WindowsProcessTable()
        self._dispatch = dispatch if dispatch is not None else _dispatch_ex
        self.visible = visible
        self._log_sink = log
        self.pid_wait_s = pid_wait_s
        self.quit_wait_s = quit_wait_s
        self.poll_s = poll_s
        self.start_timeout_s = start_timeout_s
        self.open_timeout_s = open_timeout_s
        self.kill_wait_s = kill_wait_s
        self._sleep = sleep
        self._clock = clock
        self._timer = timer
        self.app: Any = None
        self.case: Any = None
        self.case_path: Path | None = None
        self.own_pid: int | None = None
        # the own process's start time, a Windows FILETIME in UTC (:mod:`.processes`)
        self.own_started: int | None = None
        self.held = False
        # the cases opened (Activate returned) in the own process since its start
        self.opens_since_start = 0
        self.restarts_without_solve = 0
        self.max_restarts_without_solve = max_restarts_without_solve
        self.restart_wait_step_s = float(restart_wait_step_s)
        self.restart_wait_max_s = float(restart_wait_max_s)
        self._before: frozenset[int] = frozenset()
        self._start_refusal: str | None = None
        self._ended_at_start: frozenset[int] = frozenset()

    # ------------------------------------------------------------------ helpers
    def _log(self, event: str, **record: Any) -> None:
        if self._log_sink is not None:
            self._log_sink(event, record)

    def _require_app(self) -> None:
        if self.app is None:
            raise SessionError("HYSYS is not started (call start())")

    def _require_case(self) -> None:
        self._require_app()
        if self.case is None:
            raise SessionError("no case is open (call open())")

    def _observe_start(self) -> frozenset[int]:
        """Read one post-dispatch census while ownership is undecided.

        The main thread observes only after the factory returned an application and
        the startup timer settled without firing. A refusal lasts until the next start.
        Only a complete census with no candidate leaves the question open.
        """
        # Fail closed before reading: an interrupt can arrive between *any* two
        # operations, including after the census returned but before classification.
        self._start_refusal = "the post-dispatch ownership observation did not finish"
        try:
            now = census(self.processes)
        except BaseException as error:
            self._start_refusal = f"the post-dispatch process census did not finish ({type(error).__name__}: {error})"
            raise
        new = (now.running | now.unreadable) - self._before
        revived = now.running & self._before
        if now.error is not None:
            self._start_refusal = (
                f"the HYSYS processes could not be listed ({now.error})"
            )
        elif now.unreadable:
            self._start_refusal = (
                "the thread count of a listed AspenHysys.exe could not be read "
                f"(PIDs: {sorted(now.unreadable)})"
            )
        elif revived:
            self._start_refusal = f"a PID listed as ended before dispatch is running (PIDs: {sorted(revived)})"
        elif len(new) > 1:
            self._start_refusal = f"no single new AspenHysys.exe appeared after the start (new: {sorted(new)})"
        elif new:
            (pid,) = new
            started = now.started.get(pid)
            if started is None:
                self._start_refusal = f"the start time of the new AspenHysys.exe (PID {pid}) could not be read"
            else:
                self.own_pid, self.own_started = pid, started
                self._start_refusal = None
        else:
            self._start_refusal = None  # complete census without a candidate
        return new

    def _own_state(self) -> str | None:
        """None when the session's own process no longer runs (or none is recorded);
        otherwise why it counts as running: it runs, or that cannot be told (decision 16
        fails closed)."""
        pid = self.own_pid
        if pid is None:
            return None
        now = census(self.processes)
        if now.error is not None:
            return f"the HYSYS processes could not be listed ({now.error})"
        if pid in now.unreadable:
            return f"the thread count of PID {pid} could not be read"
        if pid not in now.running:
            return None  # not listed, or listed with no thread: it has ended
        started = now.started.get(pid)
        if started is None:
            return f"the start time of PID {pid} could not be read"
        if started != self.own_started:
            return None  # another process has the PID now: the own one has ended
        return f"PID {pid} is still running"

    def _wait_own_ended(self, seconds: float) -> str | None:
        """Look every ``poll_s``, for up to ``seconds`` and at least once, until the own
        process no longer runs; None when it has stopped, else why it still counts as
        running."""
        deadline = self._clock() + seconds
        while True:
            state = self._own_state()
            if state is None or self._clock() >= deadline:
                return state
            self._sleep(self.poll_s)

    def _kill(self, pid: int | None, started: int | None) -> bool:
        """Kill the session's own process through the table: that PID, only while it has
        that start time. False when there is nothing to identify it by, or the kill failed
        or was refused."""
        if pid is None or started is None:
            return False
        try:
            return bool(self.processes.kill(pid, started))
        except Exception:  # noqa: BLE001 - the table's kill never raises; read as failed
            return False

    def _make_sure_own_ended(
        self, wait_s: float, killed: bool
    ) -> tuple[bool, str | None]:
        """Wait up to ``wait_s`` for the own process to stop running; while it still runs,
        kill it and wait up to ``kill_wait_s``. ``killed`` says whether a kill that a timer
        made was reported done already. Returns whether a kill reported done preceded the
        end, and, when the process did not end, why."""
        if self.own_pid is None:
            return False, None
        if self._wait_own_ended(wait_s) is None:
            return killed, None
        done = self._kill(self.own_pid, self.own_started)
        state = self._wait_own_ended(self.kill_wait_s)
        if state is None:
            return killed or done, None
        how = "reported done" if done else "refused or failed"
        return False, f"{state} {self.kill_wait_s} s after a kill ({how})"

    def _end_own_process(
        self, quit_first: bool, event: str, *, killed: bool = False, **extra: Any
    ) -> dict[str, Any]:
        """End the session's own process and write the record ``event`` in a finally
        block. ``Quit`` the application (when asked and possible) under the Quit
        watchdog, which kills the own process when ``Quit`` has not returned within
        ``quit_wait_s``; wait for the process to leave (``quit_wait_s`` after a ``Quit``
        that returned, ``kill_wait_s`` after a kill a timer made); kill it if it still
        runs. Only the own process (its PID and start time) is ever killed; with none
        recorded, nothing is. ``killed`` in the record is True when a kill by the session,
        the watchdog's included (``by``), preceded the end. Raises SessionError when the
        own process still runs, or cannot be told to have stopped, after the kill; the
        PID is then kept, so that :meth:`quit` can try again. Returns the record as
        written."""
        app, pid, started = self.app, self.own_pid, self.own_started
        self.app = self.case = None
        self.held = False
        record: dict[str, Any] = {**extra, "quit": None, "killed": False, "pid": pid}
        try:
            by_watchdog = False
            if (
                quit_first
                and app is not None
                and pid is not None
                and started is not None
            ):
                watchdog = _Alarm(
                    self._timer, self.quit_wait_s, lambda: self._kill(pid, started)
                )
                watchdog.start()
                try:
                    app.Quit()
                    record["quit"] = True
                except Exception as error:  # a dead server raises; ended below
                    record["quit"] = f"{type(error).__name__}: {error}"
                finally:
                    by_watchdog = watchdog.settle() and watchdog.result is True
            killed = killed or by_watchdog
            if killed:
                wait = self.kill_wait_s
            else:
                wait = self.quit_wait_s if record["quit"] is True else 0.0
            killed, problem = self._make_sure_own_ended(wait, killed)
            record["killed"] = killed
            if killed and by_watchdog:
                record["by"] = "watchdog"
            if problem is not None:
                record["error"] = problem
                raise SessionError(
                    f"the session's own HYSYS (PID {pid}) could not be ended: {problem}. "
                    "End it in the Task Manager; the run ends in the error exit (A9b)"
                )
            self.own_pid = self.own_started = None
        finally:
            # The table reports success both for ending the process and for an
            # identity already gone (including a reused PID). Preserve that evidence.
            if event == "start_failed" and record["killed"]:
                record["killed"] = None
                record["termination_status"] = _ENDED_OR_GONE
            self._log(event, **record)
        return record

    # ------------------------------------------------------------------ lifecycle
    def start(self) -> None:
        """Start HYSYS after the start check of decision 16, and record its process (PID
        and start time). ``DispatchEx`` has ``start_timeout_s``: when it has not returned by
        then, the timer logs the timeout while the call is pending. It leaves every
        unverified process untouched. If the call returns late, the start raises
        :class:`SessionTimeout`. An error writes the record
        ``start_failed`` and is raised again. An error of that clean-up itself, above all
        a SessionError because the process still runs after the kill, takes its place;
        the first stays attached as its context. Once the own process is identified, the
        count ``opens_since_start`` is 0."""
        if self.app is not None:
            raise SessionError("HYSYS is already started")
        before = census(self.processes)
        if not before.may_start:
            self._log(
                "refused",
                reason=before.refusal(),
                listed=sorted(before.listed),
                running=sorted(before.running),
                ended=sorted(before.ended),
                unreadable=sorted(before.unreadable),
                error=before.error,
            )
            raise StartRefused(before.refusal())
        if before.ended:
            self._log(
                "ended_listed",
                pids=sorted(before.ended),
                note="listed entries with no thread: not running HYSYS processes; not "
                "touched and left out when the session's own process is identified",
            )
        self._before = before.listed
        self._start_refusal = (
            "a timely HYSYS application return has not been established"
        )
        self._ended_at_start = before.ended
        self.own_pid = self.own_started = None
        begun = self._clock()
        deadline = begun + self.start_timeout_s

        def deadline_passed() -> bool:
            return self._clock() >= deadline

        timer: _Alarm | None = None
        try:
            timer = _Alarm(
                self._timer,
                self.start_timeout_s,
                lambda: self._record_start_timeout(begun),
            )
            try:
                timer.start()
                if timer.fired or deadline_passed():
                    raise SessionTimeout(self._start_timeout_text())
                self.app = self._dispatch(PROG_ID)
            finally:
                try:
                    timer.settle(deadline_passed)
                except BaseException:
                    if self._start_refusal is None:
                        self._start_refusal = "start timer settlement was interrupted"
                    raise
            if timer.fired:  # DispatchEx returned, but only after the start timer acted
                raise SessionTimeout(self._start_timeout_text())
            if self.app is None:
                self._start_refusal = "the HYSYS factory returned no application handle"
                raise StartRefused(self._start_refusal)
            self._start_refusal = None  # the application returned before the deadline
            self._identify_own_process()
            # a new process of its own: no case opened in it yet
            self.opens_since_start = 0
            self.app.Visible = self.visible
            self._log(
                "start",
                pid=self.own_pid,
                started=self.own_started,
                seconds=round(self._clock() - begun, 3),
            )
        except BaseException as error:
            if timer is not None:
                timer.settle_after_error(deadline_passed)
            self._end_failed_start(error, timer)
            if (
                timer is not None
                and timer.fired
                and isinstance(error, Exception)
                and not isinstance(error, SessionError)
            ):
                raise SessionTimeout(self._start_timeout_text()) from error
            raise

    def _record_start_timeout(self, begun: float) -> dict[str, Any]:
        """Write the timeout from the timer even when the activation never returns."""
        self._start_refusal = (
            "the startup deadline expired without a verified process owner"
        )
        record = {
            "seconds": self.start_timeout_s,
            "elapsed_s": round(self._clock() - begun, 3),
            "ownership_refusal": self._start_refusal,
            "pid": None,
            "killed": False,
            "host_follow_up": _HOST_CHECK,
        }
        self._log("start_timeout", **record)
        return record

    def _start_timeout_text(self) -> str:
        return (
            f"HYSYS startup did not complete within {self.start_timeout_s} s. "
            f"Process ownership was unverified, so nothing was killed. {_HOST_CHECK}"
        )

    def _identify_own_process(self) -> None:
        """Look every ``poll_s``, for up to ``pid_wait_s``, for exactly one new running
        AspenHysys.exe whose start time can be read, and record it as the session's own;
        StartRefused when there is none."""
        deadline = self._clock() + self.pid_wait_s
        while True:
            new = self._observe_start()
            if self.own_pid is not None:
                return
            if self._start_refusal is not None or self._clock() >= deadline:
                break
            self._sleep(self.poll_s)
        if self._start_refusal is None:
            self._start_refusal = f"no single new AspenHysys.exe appeared after the start (new: {sorted(new)})"
        self._log("refused", reason=self._start_refusal, new=sorted(new))
        raise StartRefused(
            f"{self._start_refusal}; without its own process identified the session cannot "
            "enforce a deadline. Check the HYSYS processes on the host before another start."
        )

    def _end_failed_start(self, error: BaseException, timer: _Alarm | None) -> None:
        """Recover an authenticated process after a timely, completed activation."""
        extra: dict[str, Any] = {"cause": f"{type(error).__name__}: {error}"}
        if timer is not None and timer.fired:
            extra["start_timeout"] = timer.result or {
                "seconds": self.start_timeout_s,
                "ownership_refusal": self._start_refusal,
                "error": timer.error,
                "host_follow_up": _HOST_CHECK,
            }
        try:
            if self.own_pid is None and self._start_refusal is None:
                new = self._observe_start()
                if self.own_pid is None:
                    extra["new"] = sorted(new)
        finally:
            # A partial identity or an interrupted settlement cannot authorize cleanup.
            if self._start_refusal is not None:
                self.own_pid = self.own_started = None
            if self.own_pid is None:
                extra["ownership_refusal"] = (
                    self._start_refusal or "no new running AspenHysys.exe"
                )
                extra["host_follow_up"] = _HOST_CHECK
            self._end_own_process(quit_first=True, event="start_failed", **extra)

    def quit(self) -> None:
        """Quit HYSYS; kill the session's own process (and only that one) when it still
        runs ``quit_wait_s`` after ``Quit``, or when ``Quit`` has not returned by then.
        Writes the record ``exit``; SessionError when the own process could not be
        ended."""
        if self.app is None and self.own_pid is None:
            return
        self._end_own_process(quit_first=True, event="exit")

    def __enter__(self) -> HysysSession:
        try:
            self.start()
        except BaseException:
            self.quit()  # start() has ended its own process already; a guard
            raise
        return self

    def __exit__(self, *exc: object) -> None:
        self.quit()

    # ------------------------------------------------------------------ the case
    def open(self, path: str | Path) -> Any:
        """Open a case and activate it; the handle that ``Open`` returns is the one to use
        (facts file section 1: a handle from ``SimulationCases.Item(0)`` after a reopen
        raised E_FAIL). The path is made absolute first: HYSYS would read a relative one
        against its own working directory, not this process's. Once ``Activate`` has
        returned, the open counts in ``opens_since_start``."""
        self._require_app()
        if self.case is not None:
            self.close()
        full = Path(path).resolve()
        case = self.app.SimulationCases.Open(str(full))
        case.Activate()
        self.case, self.case_path, self.held = case, full, False
        self.opens_since_start += 1
        self._log("open", path=str(full))
        return case

    def close(self) -> None:
        self._require_case()
        self.case.Close(False)
        self.case, self.held = None, False

    def hold(self) -> None:
        """Hold the solver: values written now are solved together on release."""
        self._require_case()
        self.case.Solver.CanSolve = False
        self.held = True

    def release(self) -> None:
        self._require_case()
        self.case.Solver.CanSolve = True
        self.held = False

    @contextmanager
    def holding(self) -> Iterator[None]:
        """Hold the solver for a block of writes and release it afterwards, also when the
        block raises. When the case is gone by then (a deadline in the block killed the
        process), there is nothing to release, and the block's error is not masked."""
        self.hold()
        try:
            yield
        finally:
            if self.case is not None:
                self.release()

    def save_as(self, path: str | Path) -> None:
        """Save the open case under a new name, with the solver free (facts file section
        13: one save with the solver held after structural changes wrote no file)."""
        self._require_case()
        if self.held:
            raise SessionError(
                "release the solver before saving (facts file section 13)"
            )
        full = Path(path).resolve()
        self.case.SaveAs(str(full))
        self._log("save_as", path=str(full))

    # ------------------------------------------------------------------ deadlines and restarts
    @contextmanager
    def deadline(self, seconds: float) -> Iterator[None]:
        """Run a block under a hard timeout: when it expires while the block still runs,
        the session kills its own HYSYS process (only that one, by its PID and start time),
        which ends a COM call that waits on it, and the block ends in
        :class:`SessionTimeout` once the process is seen to have stopped (SessionError,
        the error exit, when it still runs after the kill). An alarm that goes off as the
        block ends kills nothing. A block cannot be ended at the deadline any other way:
        when the kill fails, a call that waits on HYSYS goes on waiting."""
        self._require_app()
        if not seconds > 0:
            raise ValueError(f"a deadline must be positive, got {seconds!r}")
        pid, started = self.own_pid, self.own_started
        alarm = _Alarm(self._timer, seconds, lambda: self._kill(pid, started))
        alarm.start()
        try:
            yield
        except BaseException as error:
            if not alarm.settle():
                raise
            self._after_timeout(seconds, alarm.result is True)
            if isinstance(error, Exception):
                raise SessionTimeout(
                    f"no answer within {seconds} s: PID {pid} killed"
                ) from error
            raise
        if alarm.settle():  # the block returned, but only after the process was killed
            self._after_timeout(seconds, alarm.result is True)
            raise SessionTimeout(f"no answer within {seconds} s: PID {pid} killed")

    def _after_timeout(self, seconds: float, killed: bool) -> None:
        """The alarm of a deadline acted: the application and the case are gone. Make sure
        the own process has stopped (a kill the alarm could not make is tried once more)
        and write the record ``timeout`` in a finally block; SessionError when the process
        still runs after the kill. The PID stays recorded for the restart's record."""
        self.app = self.case = None
        self.held = False
        record: dict[str, Any] = {
            "pid": self.own_pid,
            "seconds": seconds,
            "killed": False,
        }
        try:
            killed, problem = self._make_sure_own_ended(
                self.kill_wait_s if killed else 0.0, killed
            )
            record["killed"] = killed
            if problem is not None:
                record["error"] = problem
                raise SessionError(
                    f"no answer within {seconds} s, and the session's own HYSYS (PID "
                    f"{self.own_pid}) could not be ended: {problem}. End it in the Task "
                    "Manager; the run ends in the error exit (A9b)"
                )
        finally:
            self._log("timeout", **record)

    def completed_solve(self) -> None:
        """Report a completed solve: the count of consecutive restarts starts again."""
        self.restarts_without_solve = 0

    def restart(self) -> Any:
        """End the session's own process, start HYSYS again after the start check, and
        reopen the case that was open, under a deadline of ``open_timeout_s``. The restart
        is counted before the old process is ended, so a restart that fails on the way (a
        kill that fails, a start that is refused or times out, a reopen that times out)
        counts too. The restart after ``max_restarts_without_solve`` consecutive restarts
        with no completed solve in between (3 by default: the fourth) is refused: the run
        ends in the error exit (A9b), as it does on a SessionError that says the own process
        could not be ended. The n-th restart in a row waits ``restart_wait_step_s`` times
        (n - 1) seconds, at most ``restart_wait_max_s``, between ending the old process and
        the start (no wait by default), logged as ``restart_wait``."""
        if self.restarts_without_solve >= self.max_restarts_without_solve:
            self._log("restart_limit", restarts=self.restarts_without_solve)
            raise RestartLimit(
                f"{self.restarts_without_solve} consecutive restarts with no completed solve"
            )
        path = self.case_path
        wait_s = min(
            self.restart_wait_max_s,
            self.restart_wait_step_s * self.restarts_without_solve,
        )
        self.restarts_without_solve += 1
        self._end_own_process(
            quit_first=True, event="restart", count=self.restarts_without_solve
        )
        if wait_s > 0:
            self._log(
                "restart_wait", count=self.restarts_without_solve, wait_s=wait_s
            )
            self._sleep(wait_s)
        self.start()
        if path is None:
            return None
        with self.deadline(self.open_timeout_s):
            return self.open(path)

    def recycle(self) -> bool:
        """The planned restart: end the session's own process and start HYSYS again, so
        that the reopens of the case start again in a new process (Haochen's word of 4
        December 2026, amendment 60, 60.9; the design in amendment 59, 59.4). E1 calls
        it where it opens the case anyway, outside a :meth:`deadline`, and opens the
        case itself afterwards.

        First the census: the recycle goes on only while it shows the own process
        running with its start time (as the crash drill reads it). Otherwise (no process
        of its own, or one that has ended, whose PID is another process's now, or that
        the census cannot tell) nothing is ended, nothing is started, no record is
        written, and it returns False. A HYSYS that died between two rows is then met by
        E1's next COM call as a crash, with its row, G1's count and A4's question.

        Otherwise it ends the own process as :meth:`restart` does and writes the record
        ``recycle`` in the restart's shape (the old PID, ``quit``, ``killed``, and
        ``opens``, the cases opened in that process), starts HYSYS through :meth:`start`
        (its record ``start`` names the new process), and returns True. The case is left
        closed and ``case_path`` is kept. No limit is checked, nothing is waited, and
        neither ``restarts_without_solve`` nor :meth:`completed_solve` is touched.

        A process whose ``Quit`` raised, or that the Quit watchdog had to kill (``by``
        in the record), did not quit cleanly: it was not healthy, a crash that the
        census did not show yet or a hang. It is ended, no new HYSYS is started, and
        SessionTimeout is raised, with ``app`` None, so that E1 sends it down G1's path
        (its counted restart, which reopens the case) as it sends a start that timed
        out. It raises what :meth:`restart` raises: SessionError when the own process
        could not be ended (the error exit, A9b), and StartRefused, SessionTimeout or
        SessionError from the start, with ``app`` None."""
        if not self._own_runs():
            return False
        ended = self._end_own_process(
            quit_first=True, event="recycle", opens=self.opens_since_start
        )
        if ended["quit"] is not True or ended.get("by") == "watchdog":
            how = (
                f"Quit had not returned within {self.quit_wait_s} s: killed by the "
                "watchdog"
                if ended.get("by") == "watchdog"
                else f"Quit raised {ended['quit']}"
            )
            raise SessionTimeout(
                f"the planned restart: the session's own HYSYS (PID "
                f"{ended['pid']}) did not quit cleanly ({how}); it is ended, and "
                "no new HYSYS was started"
            )
        self.start()
        return True

    def _own_runs(self) -> bool:
        """Whether the session holds an application and the census shows its own process
        running with the recorded start time; a census that cannot tell is False."""
        pid, started = self.own_pid, self.own_started
        if self.app is None or pid is None or started is None:
            return False
        now = census(self.processes)
        return (
            now.error is None and pid in now.running and now.started.get(pid) == started
        )
