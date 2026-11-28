"""``HysysSession``: one HYSYS process and one open case, the one module that owns them.

The session wrapper of G1 (plan section 5, rows G1 and the black-box contract of
section 7.1): it starts HYSYS only when the start check of decision 16 allows it,
records the one process it started (its PID and its start time), opens the case and
holds or releases its solver, saves it, quits, kills only its own process when a call
outlasts its deadline, and restarts with the case reopened, ending the run after three
consecutive restarts with no completed solve (A9b; a constant in code, not a workbook
row). What a solve is and how a point is evaluated are E1's (M2); this module owns the
process and the case.

Decision 16 is the rule for the processes: an entry with at least one thread is running,
an entry with no thread has ended, and an entry whose thread count cannot be read makes
the session refuse; the session kills only its own process, known by its PID and its
start time (:mod:`.processes`). Every step that can hold the run has a time limit:

- the start: when ``DispatchEx`` has not returned within ``start_timeout_s`` (default
  300 s, above the slowest start measured, 77 s: facts file section 1), exactly one new
  running AspenHysys.exe is taken for the session's own and killed (the rule of probe
  13's watchdog), and none when there is not exactly one;
- the reopen of a restart, under :meth:`deadline` with ``open_timeout_s`` (default
  120 s; the slowest open measured took 8.6 s: facts file section 16);
- ``Quit``: a watchdog kills the own process when ``Quit`` has not returned within
  ``quit_wait_s`` (with no own process identified, as after a refused identification,
  it can kill nothing, and a ``Quit`` that never returns is left to the run-level
  watchdog);
- a kill: the session waits up to ``kill_wait_s`` (default 30 s) for its process to stop
  running, and when it still runs, or that cannot be told, it raises
  :class:`SessionError`, the run's error exit (A9b).

Each timer acts only while the call it guards is still waiting, decided under one lock,
so an alarm that goes off as its block ends kills nothing. Any error after
``DispatchEx`` has returned ends the session's own process before it is raised. Two
things the time limits rest on were never run against HYSYS: that a pending COM call,
``DispatchEx`` included, fails once the process it waits on has been killed (when it
does not, nothing in the session can end the call, and the run-level watchdog of the M1
run plan ends the run), and the start-time and kill checks of :mod:`.processes`.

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

from .processes import Census, ProcessTable, WindowsProcessTable, census

PROG_ID = "HYSYS.Application"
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
    """A call or the start outlasted its time limit: the session killed its own HYSYS
    process (at the start: unless there was not exactly one new process to kill)."""


class RestartLimit(SessionError):
    """Three consecutive restarts with no completed solve: the run ends in the error exit (A9b)."""


def _dispatch_ex(prog_id: str) -> Any:
    from win32com.client import DispatchEx  # pywin32; Windows only

    return DispatchEx(prog_id)


class _Alarm:
    """A timer whose action runs only while the block it guards has not ended. Whether
    it acts is decided under one lock: :meth:`settle` (the end of the block) waits for an
    action in progress, and after it the action does nothing, also when the timer thread
    had already passed ``threading.Timer``'s own check, which ``cancel()`` alone cannot
    stop. The action runs in the timer thread and never logs; an error in it is kept,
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
            if self._over:
                return  # the block has ended: a late alarm does nothing
            self.fired = True
            try:
                self.result = self._action()
            except Exception as error:  # noqa: BLE001 - kept for the record
                self.error = f"{type(error).__name__}: {error}"

    def start(self) -> None:
        self._timer.start()

    def settle(self) -> bool:
        """End the block; True when the alarm had acted before (its action complete)."""
        self._timer.cancel()
        with self._lock:
            self._over = True
            return self.fired


class HysysSession:
    """One HYSYS process and one open case.

    ``processes`` is the process table (default: :class:`WindowsProcessTable`);
    ``dispatch`` makes the application object (default: pywin32's ``DispatchEx``,
    which starts a new AspenHysys.exe); ``log`` receives ``(event, record)`` pairs, always
    from the thread that called the session (a timer only keeps what it did). The time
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
    ) -> None:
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
        self.restarts_without_solve = 0
        self._before: frozenset[int] = frozenset()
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

    def _new_running(self) -> tuple[Census, frozenset[int]]:
        now = census(self.processes)
        return now, now.running - self._before

    def _single_new_process(self) -> tuple[tuple[int, int] | None, frozenset[int]]:
        """Decision 16's rule for the session's own process: exactly one new running
        AspenHysys.exe whose start time could be read. Returns its (PID, start time), or
        None, with the new running PIDs."""
        now, new = self._new_running()
        if len(new) == 1:
            (pid,) = new
            started = now.started.get(pid)
            if started is not None:
                return (pid, started), new
        return None, new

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
    ) -> None:
        """End the session's own process and write the record ``event`` in a finally
        block. ``Quit`` the application (when asked and possible) under the Quit
        watchdog, which kills the own process when ``Quit`` has not returned within
        ``quit_wait_s``; wait for the process to leave (``quit_wait_s`` after a ``Quit``
        that returned, ``kill_wait_s`` after a kill a timer made); kill it if it still
        runs. Only the own process (its PID and start time) is ever killed; with none
        recorded, nothing is. ``killed`` in the record is True when a kill by the session,
        the watchdog's included (``by``), preceded the end. Raises SessionError when the
        own process still runs, or cannot be told to have stopped, after the kill; the
        PID is then kept, so that :meth:`quit` can try again."""
        app, pid, started = self.app, self.own_pid, self.own_started
        self.app = self.case = None
        self.held = False
        record: dict[str, Any] = {**extra, "quit": None, "killed": False, "pid": pid}
        try:
            by_watchdog = False
            if quit_first and app is not None:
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
            self._log(event, **record)

    # ------------------------------------------------------------------ lifecycle
    def start(self) -> None:
        """Start HYSYS after the start check of decision 16, and record its process (PID
        and start time). ``DispatchEx`` has ``start_timeout_s``: when it has not returned by
        then, exactly one new running AspenHysys.exe is killed (none when there is not
        exactly one), and the start ends in :class:`SessionTimeout`. Any error once
        ``DispatchEx`` has returned, or when it raised, ends the process this start made
        (once it is identified: exactly one new running AspenHysys.exe), writes the record
        ``start_failed`` and is raised again. An error of that clean-up itself, above all
        a SessionError because the process still runs after the kill, takes its place;
        the first stays attached as its context."""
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
        self._ended_at_start = before.ended
        self.own_pid = self.own_started = None
        begun = self._clock()
        timer = _Alarm(self._timer, self.start_timeout_s, self._kill_pending_start)
        timer.start()
        try:
            try:
                self.app = self._dispatch(PROG_ID)
            finally:
                timer.settle()
            if timer.fired:  # DispatchEx returned, but only after the start timer acted
                raise SessionTimeout(self._start_timeout_text(timer))
            self._identify_own_process()
            self.app.Visible = self.visible
            self._log(
                "start",
                pid=self.own_pid,
                started=self.own_started,
                seconds=round(self._clock() - begun, 3),
            )
        except BaseException as error:
            self._end_failed_start(error, timer)
            if (
                timer.fired
                and isinstance(error, Exception)
                and not isinstance(error, SessionError)
            ):
                raise SessionTimeout(self._start_timeout_text(timer)) from error
            raise

    def _kill_pending_start(self) -> dict[str, Any]:
        """The start timer's action, in the timer thread: ``DispatchEx`` has not returned
        within ``start_timeout_s``. Exactly one new running AspenHysys.exe, its start time
        read, is taken for the session's own and killed (the rule of probe 13's watchdog
        and decision 16); with any other number, nothing is killed."""
        own, new = self._single_new_process()
        found: dict[str, Any] = {"new": sorted(new)}
        if own is not None:
            pid, started = own
            found.update(pid=pid, started=started, killed=self._kill(pid, started))
        return found

    def _start_timeout_text(self, timer: _Alarm) -> str:
        found = timer.result if isinstance(timer.result, dict) else {}
        head = f"HYSYS did not start within {self.start_timeout_s} s"
        if found.get("killed") is True:
            return f"{head}: PID {found['pid']} killed"
        if "pid" in found:
            return f"{head}: the kill of PID {found['pid']} was refused or failed"
        return (
            f"{head}: no single new AspenHysys.exe of its own, so nothing was killed "
            f"(new: {found.get('new', 'unknown')})"
        )

    def _identify_own_process(self) -> None:
        """Look every ``poll_s``, for up to ``pid_wait_s``, for exactly one new running
        AspenHysys.exe whose start time can be read, and record it as the session's own;
        StartRefused when there is none."""
        deadline = self._clock() + self.pid_wait_s
        while True:
            own, new = self._single_new_process()
            if own is not None:
                self.own_pid, self.own_started = own
                return
            if self._clock() >= deadline:
                break
            self._sleep(self.poll_s)
        if len(new) == 1:
            reason = (
                f"the start time of the new AspenHysys.exe (PID {min(new)}) "
                "could not be read"
            )
        else:
            reason = (
                "no single new AspenHysys.exe appeared after the start "
                f"(new: {sorted(new)})"
            )
        self._log("refused", reason=reason, new=sorted(new))
        raise StartRefused(
            f"{reason}; without its own process identified the session cannot enforce "
            "a deadline, so it does not run"
        )

    def _end_failed_start(self, error: BaseException, timer: _Alarm) -> None:
        """End the process a failed start made, and only that one: the process the
        session identified; else the one the start timer killed; else, when the error came
        before the identification was over (from ``DispatchEx`` itself, or an interrupt in
        the wait), exactly one new running AspenHysys.exe looked for once more. After a
        refused identification nothing is looked for again: ``Quit`` alone ends what may
        be its process. Writes the record ``start_failed``."""
        found = timer.result if timer.fired and isinstance(timer.result, dict) else {}
        extra: dict[str, Any] = {"cause": f"{type(error).__name__}: {error}"}
        if timer.fired:
            extra["start_timeout"] = dict(found) or {"error": timer.error}
        if self.own_pid is None and "pid" in found:
            self.own_pid, self.own_started = found["pid"], found["started"]
        elif self.own_pid is None and not isinstance(error, StartRefused):
            own, new = self._single_new_process()
            if own is not None:
                self.own_pid, self.own_started = own
            else:
                extra["new"] = sorted(new)
        self._end_own_process(
            quit_first=True,
            event="start_failed",
            killed=found.get("killed") is True,
            **extra,
        )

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
        against its own working directory, not this process's."""
        self._require_app()
        if self.case is not None:
            self.close()
        full = Path(path).resolve()
        case = self.app.SimulationCases.Open(str(full))
        case.Activate()
        self.case, self.case_path, self.held = case, full, False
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
        counts too. The fourth consecutive restart with no completed solve in between is
        refused: the run ends in the error exit (A9b), as it does on a SessionError that
        says the own process could not be ended."""
        if self.restarts_without_solve >= MAX_RESTARTS_WITHOUT_SOLVE:
            self._log("restart_limit", restarts=self.restarts_without_solve)
            raise RestartLimit(
                f"{self.restarts_without_solve} consecutive restarts with no completed solve"
            )
        path = self.case_path
        self.restarts_without_solve += 1
        self._end_own_process(
            quit_first=True, event="restart", count=self.restarts_without_solve
        )
        self.start()
        if path is None:
            return None
        with self.deadline(self.open_timeout_s):
            return self.open(path)
