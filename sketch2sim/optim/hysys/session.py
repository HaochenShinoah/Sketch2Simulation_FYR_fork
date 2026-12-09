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
    3
)

TimerFactory = Callable[[float, Callable[[], None]], Any]


class SessionError(RuntimeError):
    pass


class StartRefused(SessionError):
    pass


class SessionTimeout(SessionError):
    pass


class RestartLimit(SessionError):
    pass


def _dispatch_ex(prog_id: str) -> Any:
    from win32com.client import DispatchEx

    return DispatchEx(prog_id)


class _Alarm:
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
        try:
            self._timer.cancel()
            self._seal(deadline_passed)
        except BaseException:
            while not self._over:
                try:
                    self._seal(deadline_passed)
                except (KeyboardInterrupt, SystemExit):
                    continue
                except Exception:
                    deadline_passed = None
            raise
        return self.fired

    def settle_after_error(self, deadline_passed: Callable[[], bool]) -> None:
        while not self._over:
            try:
                self.settle(deadline_passed)
            except BaseException:
                continue

    def _seal(self, deadline_passed: Callable[[], bool] | None = None) -> None:
        with self._lock:
            if deadline_passed is not None and not self.fired and deadline_passed():
                self._fire_once()
            self._over = True


class HysysSession:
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
        self.own_started: int | None = None
        self.held = False
        self.opens_since_start = 0
        self.restarts_without_solve = 0
        self.max_restarts_without_solve = max_restarts_without_solve
        self.restart_wait_step_s = float(restart_wait_step_s)
        self.restart_wait_max_s = float(restart_wait_max_s)
        self._before: frozenset[int] = frozenset()
        self._start_refusal: str | None = None
        self._ended_at_start: frozenset[int] = frozenset()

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
            self._start_refusal = None
        return new

    def _own_state(self) -> str | None:
        pid = self.own_pid
        if pid is None:
            return None
        now = census(self.processes)
        if now.error is not None:
            return f"the HYSYS processes could not be listed ({now.error})"
        if pid in now.unreadable:
            return f"the thread count of PID {pid} could not be read"
        if pid not in now.running:
            return None
        started = now.started.get(pid)
        if started is None:
            return f"the start time of PID {pid} could not be read"
        if started != self.own_started:
            return None
        return f"PID {pid} is still running"

    def _wait_own_ended(self, seconds: float) -> str | None:
        deadline = self._clock() + seconds
        while True:
            state = self._own_state()
            if state is None or self._clock() >= deadline:
                return state
            self._sleep(self.poll_s)

    def _kill(self, pid: int | None, started: int | None) -> bool:
        if pid is None or started is None:
            return False
        try:
            return bool(self.processes.kill(pid, started))
        except Exception:  # noqa: BLE001 - the table's kill never raises; read as failed
            return False

    def _make_sure_own_ended(
        self, wait_s: float, killed: bool
    ) -> tuple[bool, str | None]:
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
                except Exception as error:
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
            if event == "start_failed" and record["killed"]:
                record["killed"] = None
                record["termination_status"] = _ENDED_OR_GONE
            self._log(event, **record)
        return record

    def start(self) -> None:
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
            if timer.fired:
                raise SessionTimeout(self._start_timeout_text())
            if self.app is None:
                self._start_refusal = "the HYSYS factory returned no application handle"
                raise StartRefused(self._start_refusal)
            self._start_refusal = None
            self._identify_own_process()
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
            if self._start_refusal is not None:
                self.own_pid = self.own_started = None
            if self.own_pid is None:
                extra["ownership_refusal"] = (
                    self._start_refusal or "no new running AspenHysys.exe"
                )
                extra["host_follow_up"] = _HOST_CHECK
            self._end_own_process(quit_first=True, event="start_failed", **extra)

    def quit(self) -> None:
        if self.app is None and self.own_pid is None:
            return
        self._end_own_process(quit_first=True, event="exit")

    def __enter__(self) -> HysysSession:
        try:
            self.start()
        except BaseException:
            self.quit()
            raise
        return self

    def __exit__(self, *exc: object) -> None:
        self.quit()

    def open(self, path: str | Path) -> Any:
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
        self._require_case()
        self.case.Solver.CanSolve = False
        self.held = True

    def release(self) -> None:
        self._require_case()
        self.case.Solver.CanSolve = True
        self.held = False

    @contextmanager
    def holding(self) -> Iterator[None]:
        self.hold()
        try:
            yield
        finally:
            if self.case is not None:
                self.release()

    def save_as(self, path: str | Path) -> None:
        self._require_case()
        if self.held:
            raise SessionError(
                "release the solver before saving (facts file section 13)"
            )
        full = Path(path).resolve()
        self.case.SaveAs(str(full))
        self._log("save_as", path=str(full))

    @contextmanager
    def deadline(self, seconds: float) -> Iterator[None]:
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
        if alarm.settle():
            self._after_timeout(seconds, alarm.result is True)
            raise SessionTimeout(f"no answer within {seconds} s: PID {pid} killed")

    def _after_timeout(self, seconds: float, killed: bool) -> None:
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
        self.restarts_without_solve = 0

    def restart(self) -> Any:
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
        pid, started = self.own_pid, self.own_started
        if self.app is None or pid is None or started is None:
            return False
        now = census(self.processes)
        return (
            now.error is None and pid in now.running and now.started.get(pid) == started
        )
