"""HysysSession and its start check (decision 16), against a stand-in object model.

No HYSYS and no Windows process is touched: the process table, the COM factory, the
clock and the timer are stand-ins, and the tests of the real table replace
``subprocess.run``. The stand-in object model offers only the members the session uses,
each verified live (facts file sections 1, 2 and 13). The stand-in table keeps a start
time beside each thread count and kills as the real table does (the identity first);
its actions can be put off to a later listing, so that a process can appear or leave
some polls late. The stand-in timer fires only when a test fires it, inside a block or
after it has ended (the alarm thread that had passed ``threading.Timer``'s own check).
"""

from __future__ import annotations

import inspect
import linecache
import subprocess
import sys
import threading
import time
from pathlib import Path

import pytest

from sketch2sim.optim.hysys import (
    MAX_RESTARTS_WITHOUT_SOLVE,
    Entry,
    HysysSession,
    ProcessTableError,
    RestartLimit,
    SessionError,
    SessionTimeout,
    StartRefused,
    WindowsProcessTable,
    census,
)
from sketch2sim.optim.hysys import processes as proc

# probe 13's log (tools/hysys_probes/results/probe13_20261126_131901.jsonl): the two
# entries this laptop lists with no thread
DEAD = {16716: 0, 24848: 0}
TASKLIST_ROWS = (
    '"AspenHysys.exe","16716","Console","1","32 K"\r\n'
    '"AspenHysys.exe","24848","Console","1","32 K"\r\n'
)
START = 134_389_377_204_924_182  # a start time as the Get-Process call writes it


# --------------------------------------------------------------------------- stand-ins
class ComError(Exception):
    """What a COM call raises once its server has been killed, or when HYSYS refuses it."""


class FakeTable:
    """AspenHysys.exe entries: PID -> thread count (None when it cannot be read) and
    PID -> start time (None when it cannot be read)."""

    def __init__(self, threads=None):
        self.threads = {}
        self.started = {}
        self.fail_list = False
        self.fail_threads = False
        self.kill_fails = False
        self.kill_lag = 0  # listings a killed process still runs for (0: none)
        self.killed = []  # the PIDs a kill ended
        self.kill_calls = []  # every kill asked for: (pid, start time)
        self.listings = 0
        self._due = []
        self._ticks = 0
        for pid, n in (threads or {}).items():
            self.spawn(pid, n)

    def later(self, listings, action):
        """Run ``action`` just before the ``listings``-th listing from now answers."""
        self._due.append((self.listings + listings, action))

    def listed(self):
        self.listings += 1
        due = [action for at, action in self._due if at <= self.listings]
        self._due = [(at, action) for at, action in self._due if at > self.listings]
        for action in due:
            action()
        if self.fail_list:
            raise ProcessTableError("tasklist exit code 1")
        return frozenset(self.threads)

    def entries(self, pids):
        if self.fail_threads:
            raise ProcessTableError("powershell exit code 1")
        wanted = set(pids)
        return {
            p: Entry(n, self.started.get(p))
            for p, n in self.threads.items()
            if p in wanted and n is not None
        }

    def kill(self, pid, started):
        """As WindowsProcessTable.kill: the identity first, then the kill."""
        self.kill_calls.append((pid, started))
        if self.kill_fails:
            return False  # taskkill failed: nothing changes
        try:
            entry = self.entries([pid]).get(pid)
        except ProcessTableError:
            return False
        if entry is None or entry.threads == 0:
            return True
        if entry.started is None:
            return False
        if entry.started != started:
            return True  # another process has the PID now: it is not touched

        def end():
            self.threads[pid] = 0  # ended, but still listed while a handle is held

        if self.kill_lag:
            self.later(self.kill_lag, end)
        else:
            end()
        self.killed.append(pid)
        return True

    def spawn(self, pid, threads=40, started=None):
        self._ticks += 1
        self.threads[pid] = threads
        self.started[pid] = START + self._ticks if started is None else started
        return self.started[pid]

    def leave(self, pid):
        self.threads.pop(pid, None)
        self.started.pop(pid, None)

    def running(self):
        return {p for p, n in self.threads.items() if n}


class FakeSolver:
    def __init__(self, log):
        self._log = log
        self._can_solve = True

    @property
    def CanSolve(self):  # noqa: N802 - COM member name
        raise AssertionError(
            "the session must not read CanSolve back (not a verified get)"
        )

    @CanSolve.setter
    def CanSolve(self, value):  # noqa: N802 - COM member name
        self._log.append(("CanSolve", value))
        self._can_solve = value


class FakeCase:
    def __init__(self, path, log):
        self.path = path
        self.log = log
        self.Solver = FakeSolver(log)
        self.activated = False

    def Activate(self):  # noqa: N802
        self.activated = True
        self.log.append(("Activate", self.path))

    def SaveAs(self, path):  # noqa: N802
        self.log.append(("SaveAs", path))

    def Close(self, save):  # noqa: N802
        self.log.append(("Close", save))


class FakeCases:
    def __init__(self, log):
        self.log = log

    def Open(self, path):  # noqa: N802
        self.log.append(("Open", path))
        return FakeCase(path, self.log)


class FakeApp:
    def __init__(self, table, pid, quit_ends=True, *, quit_lag=0, fail_visible=False):
        self.table, self.pid, self.quit_ends = table, pid, quit_ends
        self.quit_lag = quit_lag
        self.fail_visible = fail_visible
        self.log = []
        self.SimulationCases = FakeCases(self.log)
        self._visible = None
        self.quit_calls = 0

    @property
    def Visible(self):  # noqa: N802 - COM member name
        return self._visible

    @Visible.setter
    def Visible(self, value):  # noqa: N802 - COM member name
        if self.fail_visible:
            raise ComError("Call was rejected by callee.")
        self._visible = value

    def Quit(self):  # noqa: N802
        self.quit_calls += 1
        if not self.quit_ends:
            return
        if self.quit_lag:
            self.table.later(self.quit_lag, lambda: self.table.leave(self.pid))
        else:
            self.table.leave(self.pid)


class Factory:
    """The COM factory: each call starts a process (new PIDs from ``pids``)."""

    def __init__(
        self,
        table,
        pids=tuple(range(5001, 5021)),
        *,
        extra=(),
        raise_after=False,
        quit_ends=True,
        quit_lag=0,
        fail_visible=False,
        on_app=None,
    ):
        self.table = table
        self.pids = list(pids)
        # more new entries at each start: PIDs (40 threads each) or PID -> thread count
        if not isinstance(extra, dict):
            extra = dict.fromkeys(extra, 40)
        self.extra = dict(extra)
        self.raise_after = raise_after
        self.quit_ends = quit_ends
        self.quit_lag = quit_lag
        self.fail_visible = fail_visible
        self.on_app = on_app
        self.apps = []

    def __call__(self, prog_id):
        assert prog_id == "HYSYS.Application"
        pid = self.pids.pop(0)
        self.table.spawn(pid)
        for other, threads in self.extra.items():
            self.table.spawn(other, threads)
        if self.raise_after:
            raise RuntimeError("the server did not register in time")
        app = FakeApp(
            self.table,
            pid,
            self.quit_ends,
            quit_lag=self.quit_lag,
            fail_visible=self.fail_visible,
        )
        if self.on_app is not None:
            self.on_app(app)
        self.apps.append(app)
        return app


class Clock:
    def __init__(self):
        self.now = 0.0

    def __call__(self):
        return self.now

    def sleep(self, seconds):
        self.now += seconds


class Timers:
    """A stand-in for threading.Timer that fires only when told to."""

    def __init__(self):
        self.made = []

    def __call__(self, seconds, function):
        timer = _Timer(seconds, function)
        self.made.append(timer)
        return timer


class _Timer:
    def __init__(self, seconds, function):
        self.seconds, self.function = seconds, function
        self.daemon = False
        self.started = self.cancelled = False

    def start(self):
        self.started = True

    def cancel(self):
        self.cancelled = True

    def fire(self):
        self.function()


def make_session(table, factory=None, **kw):
    clock = Clock()
    events = []
    session = HysysSession(
        table,
        factory or Factory(table),
        log=kw.pop("log", lambda event, record: events.append((event, record))),
        sleep=kw.pop("sleep", clock.sleep),
        clock=clock,
        timer=kw.pop("timer", Timers()),
        **kw,
    )
    return session, events


def hang_then_fail(timers):
    """A COM call that hangs until the newest timer fires (its kill ends the server)."""

    def call(*args):
        timers.made[-1].fire()
        raise ComError("the RPC server is unavailable")

    return call


# --------------------------------------------------------------------------- the census
def test_the_census_sorts_every_listed_entry():
    table = FakeTable({1: 12, 2: 0, 3: None})
    c = census(table)
    assert (c.running, c.ended, c.unreadable) == ({1}, {2}, {3})
    assert set(c.started) == {1, 2}  # 3 has no count, so nothing of it was read
    assert not c.may_start
    assert "PID 1" in c.refusal() and "PID 3" in c.refusal()


def test_a_start_time_that_cannot_be_read_leaves_the_entry_running_without_one():
    table = FakeTable({1: 12})
    table.started[1] = None
    c = census(table)
    assert c.running == {1} and c.started == {} and not c.may_start


def test_ended_entries_alone_do_not_stop_a_start():
    c = census(FakeTable(DEAD))
    assert c.may_start and c.ended == set(DEAD) and not c.running


def test_a_failed_listing_never_reads_as_none_running():
    table = FakeTable()
    table.fail_list = True
    c = census(table)
    assert c.error and not c.may_start
    assert "could not be listed" in c.refusal()


def test_an_unreadable_thread_count_counts_as_running():
    table = FakeTable(DEAD)
    table.fail_threads = True
    c = census(table)
    assert c.unreadable == set(DEAD) and not c.may_start


# --------------------------------------------------------------------------- start
def test_the_session_starts_beside_ended_entries_and_records_its_own_process():
    table = FakeTable(DEAD)
    factory = Factory(table)
    session, events = make_session(table, factory)
    session.start()
    assert session.own_pid == 5001 and session.own_started == table.started[5001]
    assert factory.apps[0].Visible is False
    kinds = [e for e, _ in events]
    assert kinds == ["ended_listed", "start"]
    assert events[0][1]["pids"] == sorted(DEAD)
    assert events[-1] == (
        "start",
        {"pid": 5001, "started": table.started[5001], "seconds": 0.0},
    )
    assert table.kill_calls == []  # an ended entry is never touched


def test_the_time_limits_have_their_defaults_and_must_be_positive():
    session = HysysSession(FakeTable(), Factory(FakeTable()))
    assert (session.start_timeout_s, session.open_timeout_s, session.kill_wait_s) == (
        300.0,
        120.0,
        30.0,
    )
    for name in ("start_timeout_s", "open_timeout_s", "quit_wait_s"):
        with pytest.raises(ValueError, match=name):
            HysysSession(FakeTable(), Factory(FakeTable()), **{name: 0})
    with pytest.raises(ValueError, match="kill_wait_s"):
        HysysSession(FakeTable(), Factory(FakeTable()), kill_wait_s=-1.0)


@pytest.mark.parametrize(
    "threads",
    [{777: 25}, {16716: 0, 777: 3}],
    ids=["a live HYSYS", "a live HYSYS beside an ended one"],
)
def test_the_session_refuses_to_start_beside_a_running_hysys(threads):
    table = FakeTable(threads)
    factory = Factory(table)
    session, events = make_session(table, factory)
    with pytest.raises(StartRefused, match="running"):
        session.start()
    assert factory.apps == [] and events[0][0] == "refused"
    assert table.kill_calls == []


def test_the_session_refuses_when_tasklist_fails():
    table = FakeTable()
    table.fail_list = True
    session, _ = make_session(table)
    with pytest.raises(StartRefused, match="could not be listed"):
        session.start()


def test_the_session_refuses_when_a_thread_count_cannot_be_read():
    table = FakeTable({16716: None})
    session, _ = make_session(table)
    with pytest.raises(StartRefused, match="could not be read"):
        session.start()


@pytest.mark.parametrize("first_poll", ["unreadable server", "two then one"])
def test_ordinary_discovery_never_terminates_the_unrelated_survivor(first_poll):
    table = FakeTable(DEAD)
    factory = Factory(table, pids=(5151,), extra=(7777,))

    def dispatch(prog_id):
        app = factory(prog_id)
        if first_poll == "unreadable server":
            table.threads[5151] = None  # trace 1: only unrelated 7777 is readable
        else:
            table.later(2, lambda: table.leave(5151))  # trace 2: 7777 survives
        return app

    session, events = make_session(
        table, dispatch, pid_wait_s=3, poll_s=1, quit_wait_s=1
    )
    try:
        session.start()
    except StartRefused:
        pass
    else:
        session.quit()  # exposes the wrong fallback kill if startup claimed 7777
    assert table.kill_calls == [] and 7777 in table.running()
    assert factory.apps[0].quit_calls == 0
    assert session.own_pid is None and session.app is None
    assert events[-1][0] == "start_failed"
    assert "ownership_refusal" in events[-1][1]


@pytest.mark.parametrize("completion", ["returns", "raises"])
@pytest.mark.parametrize(
    "first_poll",
    [
        "unreadable server",
        "two candidates",
        "listing fails",
        "threads fail",
        "missing birth",
        "old PID running",
    ],
)
def test_start_timer_refusal_survives_a_clean_singleton_at_recovery(
    first_poll, completion
):
    table = FakeTable(DEAD)
    timers = Timers()
    factory = Factory(table, pids=(5151,))

    def dispatch(prog_id):
        app = factory(prog_id)
        if first_poll == "unreadable server":
            table.spawn(7777)
            table.threads[5151] = None
        elif first_poll == "two candidates":
            table.spawn(7777)
        elif first_poll == "listing fails":
            table.fail_list = True
        elif first_poll == "threads fail":
            table.fail_threads = True
        elif first_poll == "missing birth":
            table.started[5151] = None
        else:
            table.spawn(16716)  # a pre-start ended PID is running beside 5151
        timers.made[-1].fire()  # trace 3: deadline observes the uncertain census
        table.fail_list = table.fail_threads = False
        table.leave(5151)
        table.threads[16716] = 0
        if 7777 not in table.threads:
            table.spawn(7777)
        if completion == "raises":
            raise ComError("server unavailable")
        return app

    session, events = make_session(table, dispatch, timer=timers)
    with pytest.raises(SessionTimeout, match="nothing was killed"):
        session.start()
    assert table.kill_calls == [] and 7777 in table.running()
    assert factory.apps[0].quit_calls == 0
    assert session.app is None and session.own_pid is None
    record = events[-1][1]
    assert record["pid"] is None and record["quit"] is None and not record["killed"]
    assert record["start_timeout"]["ownership_refusal"] == record["ownership_refusal"]


def test_wedged_dispatch_emits_the_timeout_before_returning_or_outer_watchdog_action():
    table = FakeTable(DEAD)
    timers = Timers()
    factory = Factory(table, pids=(5151,))
    entered = threading.Event()
    release = threading.Event()
    errors = []

    def dispatch(prog_id):
        app = factory(prog_id)
        entered.set()
        assert release.wait(5.0)
        return app

    session, events = make_session(table, dispatch, timer=timers)

    def run():
        try:
            session.start()
        except SessionTimeout as error:
            errors.append(error)

    worker = threading.Thread(target=run, daemon=True)
    worker.start()
    try:
        assert entered.wait(5.0)
        session._clock.now = 300.25
        timers.made[0].fire()
        assert worker.is_alive()
        event, record = events[-1]
        assert event == "start_timeout"
        assert record["seconds"] == 300.0 and record["elapsed_s"] == 300.25
        assert record["pid"] is None and record["killed"] is False
        assert "host" in record["host_follow_up"]
        assert table.listings == 1 and not table.kill_calls
    finally:
        release.set()
        worker.join(5.0)
    assert not worker.is_alive() and len(errors) == 1
    assert events[-1][0] == "start_failed" and events[-1][1]["start_timeout"] == record
    assert factory.apps[0].quit_calls == 0 and table.running() == {5151}


@pytest.mark.parametrize("failure_point", ["discovery", "recovery", "timer"])
def test_an_interrupted_census_cannot_be_replaced_by_a_clean_looking_survivor(
    failure_point,
):
    table = FakeTable(DEAD)
    timers = Timers()
    factory = Factory(table, pids=(5151,), extra=(7777,))

    def bad_listing():
        table.leave(5151)
        raise OSError("interrupted census")

    def dispatch(prog_id):
        app = factory(prog_id)
        table.later(1, bad_listing)
        if failure_point == "timer":
            timers.made[-1].fire()
        elif failure_point == "recovery":
            raise ComError("dispatch failed")
        return app

    session, events = make_session(table, dispatch, timer=timers)
    if failure_point == "discovery":
        with pytest.raises(OSError, match="interrupted census"):
            session.start()
        assert table.listings == 2 and table.running() == {7777}
        assert "interrupted census" in events[-1][1]["ownership_refusal"]
    else:
        error = SessionTimeout if failure_point == "timer" else ComError
        with pytest.raises(error):
            session.start()
        assert table.listings == 1 and table.running() == {5151, 7777}
    assert table.kill_calls == [] and factory.apps[0].quit_calls == 0
    assert events[-1][0] == "start_failed" and "host" in events[-1][1]["host_follow_up"]


def test_refusal_is_retained_if_its_log_fails_as_one_of_two_candidates_leaves():
    table = FakeTable(DEAD)
    factory = Factory(table, pids=(5151,), extra=(7777,))
    events = []

    def log(event, record):
        if event == "refused":
            table.leave(5151)
            raise OSError("full log")
        events.append((event, record))

    session, _ = make_session(table, factory, log=log)
    with pytest.raises(OSError, match="full log"):
        session.start()
    assert table.kill_calls == [] and table.running() == {7777}
    assert factory.apps[0].quit_calls == 0
    assert events[-1][1]["pid"] is None
    assert "5151, 7777" in events[-1][1]["ownership_refusal"]


def test_timeout_before_a_late_exclusive_server_leaves_that_server_untouched():
    table = FakeTable(DEAD)
    timers = Timers()
    factory = Factory(table, pids=(5151,), quit_ends=False)

    def dispatch(prog_id):
        timers.made[-1].fire()
        return factory(prog_id)  # positive identification in failed-start recovery

    session, events = make_session(table, dispatch, timer=timers)
    with pytest.raises(SessionTimeout, match="nothing was killed"):
        session.start()
    assert not table.kill_calls and table.running() == {5151}
    assert factory.apps[0].quit_calls == 0
    assert events[-1][1]["pid"] is None and events[-1][1]["killed"] is False


def test_interrupt_after_an_ambiguous_census_cannot_reassign_ownership_to_its_survivor():
    table = FakeTable(DEAD)
    factory = Factory(table, pids=(5151,), extra=(7777,))
    session, events = make_session(table, factory)
    observe_code = session._observe_start.__func__.__code__
    reached = []

    def interrupt(frame, event, arg):
        if frame.f_code is observe_code and event == "line":
            if frame.f_locals.get("new") == {5151, 7777}:
                reached.append(True)
                table.leave(5151)
                raise KeyboardInterrupt("census decision interrupted")
        return interrupt

    previous_trace = sys.gettrace()
    try:
        sys.settrace(interrupt)
        with pytest.raises(KeyboardInterrupt, match="decision interrupted"):
            session.start()
    finally:
        sys.settrace(previous_trace)
    assert reached == [True]
    assert not table.kill_calls and table.running() == {7777}
    assert factory.apps[0].quit_calls == 0 and session.own_pid is None
    assert events[-1][1]["pid"] is None and "host_follow_up" in events[-1][1]


@pytest.mark.parametrize("boundary", ["cancel", "before lock", "in lock barrier"])
def test_interrupt_at_timer_cancellation_cannot_race_an_ambiguous_callback(boundary):
    table = FakeTable(DEAD)
    factory = Factory(table, pids=(5151,), extra=(7777,))
    timers = Timers()
    recording = threading.Event()
    release = threading.Event()
    workers = []
    events = []

    def log(event, record):
        if event == "start_timeout":
            recording.set()
            release.wait(0.4)
        events.append((event, record))

    def dispatch(prog_id):
        app = factory(prog_id)
        timer = timers.made[-1]
        original_cancel = timer.cancel

        def interrupt_after_cancel():
            original_cancel()
            table.leave(5151)
            if boundary == "cancel":
                raise KeyboardInterrupt("start timer settlement interrupted")

        timer.cancel = interrupt_after_cancel
        worker = threading.Thread(target=timer.fire, daemon=True)
        workers.append(worker)
        worker.start()
        assert recording.wait(5.0)
        return app

    def interrupt(frame, event, arg):
        target = "settle" if boundary == "before lock" else "_seal"
        if (
            boundary != "cancel"
            and event == "line"
            and frame.f_code.co_name == target
            and timers.made
            and timers.made[0].cancelled
        ):
            raise KeyboardInterrupt("start timer settlement interrupted")
        return interrupt

    session, _ = make_session(table, dispatch, timer=timers, log=log)
    previous_trace = sys.gettrace()
    try:
        sys.settrace(interrupt)
        with pytest.raises(KeyboardInterrupt, match="settlement interrupted"):
            session.start()
    finally:
        sys.settrace(previous_trace)
        release.set()
        workers[0].join(5.0)
    assert events[-1][1]["start_timeout"]["pid"] is None
    assert table.listings == 1
    assert not table.kill_calls and table.running() == {7777}
    assert factory.apps[0].quit_calls == 0 and session.own_pid is None
    assert "host_follow_up" in events[-1][1]


@pytest.mark.parametrize("completion", ["returns", "raises"])
@pytest.mark.parametrize("change", ["reused", "already gone"])
def test_timed_out_start_cannot_terminate_or_claim_an_absent_or_recycled_pid(
    change, completion
):
    table = FakeTable(DEAD)
    factory = Factory(table, pids=(5151,))
    timers = Timers()

    def dispatch(prog_id):
        app = factory(prog_id)
        if change == "reused":
            table.spawn(5151)
        else:
            table.leave(5151)
        timers.made[-1].fire()
        if completion == "raises":
            raise ComError("dispatch ended")
        return app

    session, events = make_session(table, dispatch, timer=timers)
    with pytest.raises(SessionTimeout, match="nothing was killed"):
        session.start()
    assert not table.kill_calls and factory.apps[0].quit_calls == 0
    assert table.running() == ({5151} if change == "reused" else set())
    record = events[-1][1]
    for receipt in (record, record["start_timeout"]):
        assert receipt["pid"] is None and receipt["killed"] is False


@pytest.mark.parametrize("change", ["reused", "already gone"])
def test_authenticated_startup_cleanup_only_attests_its_recorded_identity_ended(change):
    table = FakeTable(DEAD)
    factory = Factory(table, pids=(5151,), fail_visible=True, quit_ends=False)
    real_kill = table.kill

    def replace_before_kill(pid, started):
        if change == "reused":
            table.spawn(pid)
        else:
            table.leave(pid)
        return real_kill(pid, started)

    table.kill = replace_before_kill
    session, events = make_session(table, factory)
    with pytest.raises(ComError):
        session.start()
    assert len(table.kill_calls) == 1 and table.killed == []
    assert table.running() == ({5151} if change == "reused" else set())
    assert events[-1][1]["killed"] is None
    assert events[-1][1]["termination_status"] == "ended_or_already_gone"


@pytest.mark.parametrize(
    "boundary",
    ["before construction", "before arm", "arming", "after arm", "before factory"],
)
def test_foreign_pid_is_untouchable_if_interrupt_precedes_factory_entry(boundary):
    table = FakeTable(DEAD)
    timers = Timers()
    factory = Factory(table, pids=(5151,))

    def make_timer(seconds, action):
        timer = timers(seconds, action)
        original_start = timer.start

        def arm():
            original_start()
            if boundary in {"arming", "after arm"}:
                table.spawn(7777)
                if boundary == "arming":
                    timer.fire()
                raise KeyboardInterrupt("arm interrupted")

        timer.start = arm
        return timer

    session, events = make_session(table, factory, timer=make_timer)
    lines, first = inspect.getsourcelines(session.start)
    statement = {
        "before construction": "timer = _Alarm(",
        "before arm": "timer.start()",
    }.get(boundary, "self.app = self._dispatch(PROG_ID)")
    stop = next(first + i for i, line in enumerate(lines) if statement in line)

    def interrupt(frame, event, arg):
        if (
            boundary in {"before construction", "before arm", "before factory"}
            and event == "line"
        ):
            if (
                frame.f_code is session.start.__func__.__code__
                and frame.f_lineno == stop
            ):
                table.spawn(7777)
                raise KeyboardInterrupt("factory not entered")
        return interrupt

    previous = sys.gettrace()
    try:
        sys.settrace(interrupt)
        with pytest.raises(KeyboardInterrupt):
            session.start()
    finally:
        sys.settrace(previous)
    if timers.made:
        timers.made[0].fire()  # a delayed timer may wake after its cancel
        assert timers.made[0].cancelled
    assert factory.apps == [] and not table.kill_calls and table.running() == {7777}
    assert session.app is None and session.own_pid is None
    assert events[-1][0] == "start_failed" and "host_follow_up" in events[-1][1]


def test_timer_expiry_while_arming_cannot_launch_a_late_factory_or_kill_another_pid():
    table = FakeTable(DEAD)
    timers = Timers()
    factory = Factory(table, pids=(5151,))

    def make_timer(seconds, action):
        timer = timers(seconds, action)
        real_start = timer.start

        def expire_immediately():
            real_start()
            table.spawn(7777)
            timer.fire()

        timer.start = expire_immediately
        return timer

    session, events = make_session(table, factory, timer=make_timer)
    with pytest.raises(SessionTimeout):
        session.start()
    assert factory.apps == []
    assert (
        timers.made[0].cancelled and not table.kill_calls and table.running() == {7777}
    )
    assert events[-1][1]["pid"] is None and "host_follow_up" in events[-1][1]


@pytest.mark.parametrize("expired", [False, True])
def test_interrupted_factory_prologue_cannot_claim_a_process_before_activation(expired):
    table = FakeTable(DEAD)
    activated = []
    timers = Timers()

    def before_activation():
        table.spawn(7777)
        if expired:
            timers.made[0].fire()
        raise KeyboardInterrupt("lazy import interrupted before COM activation")

    def dispatch(prog_id):
        before_activation()
        activated.append(True)
        return FakeApp(table, 5151)

    session, events = make_session(table, dispatch, timer=timers)
    with pytest.raises(KeyboardInterrupt, match="lazy import interrupted"):
        session.start()
    assert not activated and not table.kill_calls and table.running() == {7777}
    assert events[-1][1]["pid"] is None and "host_follow_up" in events[-1][1]


def test_startup_deadline_elapsed_during_timer_arming_prevents_factory_invocation():
    table = FakeTable(DEAD)
    timers = Timers()
    factory = Factory(table, pids=(5151,))

    def timer_factory(seconds, action):
        timer = timers(seconds, action)
        real_start = timer.start

        def arm():
            real_start()
            table.spawn(7777)
            session._clock.now = seconds + 1

        timer.start = arm
        return timer

    session, events = make_session(table, factory, timer=timer_factory)
    with pytest.raises(SessionTimeout):
        session.start()
    assert factory.apps == [] and not table.kill_calls and table.running() == {7777}
    assert events[-1][1]["start_timeout"]["elapsed_s"] == 301.0


def test_missing_application_handle_cannot_authorize_a_pid_claim():
    table = FakeTable(DEAD)

    def dispatch(prog_id):
        table.spawn(7777)
        return None

    session, events = make_session(table, dispatch)
    with pytest.raises(StartRefused, match="no application handle"):
        session.start()
    assert not table.kill_calls and table.listings == 1 and table.running() == {7777}
    assert events[-1][1]["pid"] is None and "host_follow_up" in events[-1][1]


@pytest.mark.parametrize("elapsed", [299.999, 300.0, 301.0])
@pytest.mark.parametrize("completion", ["returns", "raises"])
def test_start_checks_its_elapsed_deadline_even_if_timer_has_not_had_cpu(
    elapsed, completion
):
    table = FakeTable(DEAD)
    factory = Factory(table, pids=(5151,))

    def dispatch(prog_id):
        app = factory(prog_id)
        session._clock.now = elapsed
        if completion == "raises":
            raise ComError("activation failed")
        return app

    session, events = make_session(table, dispatch)
    if elapsed < session.start_timeout_s and completion == "returns":
        session.start()
        assert session.own_pid == 5151
        session.quit()
        assert factory.apps[0].quit_calls == 1
    elif elapsed < session.start_timeout_s:
        with pytest.raises(ComError):
            session.start()
        assert factory.apps[0].quit_calls == 0
    else:
        with pytest.raises(SessionTimeout):
            session.start()
        immediate = [record for event, record in events if event == "start_timeout"]
        assert len(immediate) == 1 and immediate[0]["elapsed_s"] == elapsed
        assert events[-1][1]["start_timeout"] == immediate[0]
        assert session.own_pid is None and 5151 in table.running()
        assert factory.apps[0].quit_calls == 0 and table.kill_calls == []


@pytest.mark.parametrize("elapsed", [299.0, 300.0, 301.0])
@pytest.mark.parametrize("boundary", ["before settle", "after cancel"])
def test_interrupt_while_settling_checks_the_original_deadline_once(elapsed, boundary):
    table = FakeTable(DEAD)
    timers = Timers()
    factory = Factory(table, pids=(5151,), extra=(7777,))
    interrupt = KeyboardInterrupt("original Ctrl+C")
    reached = []

    def dispatch(prog_id):
        app = factory(prog_id)
        session._clock.now = elapsed
        return app

    session, events = make_session(table, dispatch, timer=timers)
    target = "start" if boundary == "before settle" else "settle"
    statement = (
        "timer.settle("
        if boundary == "before settle"
        else "self._seal(deadline_passed)"
    )

    def trace(frame, event, arg):
        if event == "line" and frame.f_code.co_name == target and not reached:
            if statement in linecache.getline(frame.f_code.co_filename, frame.f_lineno):
                reached.append(True)
                raise interrupt
        return trace

    previous = sys.gettrace()
    try:
        sys.settrace(trace)
        with pytest.raises(KeyboardInterrupt) as caught:
            session.start()
    finally:
        sys.settrace(previous)
    assert reached == [True] and caught.value is interrupt
    assert timers.made[0].cancelled
    assert not table.kill_calls and factory.apps[0].quit_calls == 0
    assert session.own_pid is None and table.running() == {5151, 7777}
    assert events[-1][0] == "start_failed"
    receipts = [record for event, record in events if event == "start_timeout"]
    if elapsed >= 300:
        assert len(receipts) == 1 and receipts[0]["elapsed_s"] == elapsed
        assert events[-1][1]["start_timeout"] == receipts[0]
    else:
        assert not receipts and "start_timeout" not in events[-1][1]
    completed = list(events)
    timers.made[0].fire()
    assert events == completed  # no late write to a caller's already closed journal


@pytest.mark.parametrize("elapsed", [299.0, 300.0, 301.0])
def test_missing_handle_after_the_deadline_is_a_timeout_and_before_it_a_refusal(
    elapsed,
):
    table = FakeTable(DEAD)

    def dispatch(prog_id):
        table.spawn(7777)
        session._clock.now = elapsed
        return None

    session, events = make_session(table, dispatch)
    expected = StartRefused if elapsed < 300 else SessionTimeout
    with pytest.raises(expected):
        session.start()
    assert (
        not table.kill_calls and table.running() == {7777} and session.own_pid is None
    )
    assert sum(event == "start_timeout" for event, _ in events) == int(elapsed >= 300)
    assert ("start_timeout" in events[-1][1]) == (elapsed >= 300)


def test_timeout_receipt_failure_cannot_allow_recovery_to_claim_a_live_pid():
    table = FakeTable(DEAD)
    factory = Factory(table, pids=(5151,))
    timers = Timers()
    events = []

    def log(event, record):
        if event == "start_timeout":
            raise OSError("timeout log refused")
        events.append((event, record))

    def dispatch(prog_id):
        app = factory(prog_id)
        timers.made[0].fire()
        return app

    session, _ = make_session(table, dispatch, timer=timers, log=log)
    with pytest.raises(SessionTimeout):
        session.start()
    assert not table.kill_calls and factory.apps[0].quit_calls == 0
    assert table.listings == 1 and table.running() == {5151}
    assert "timeout log refused" in events[-1][1]["start_timeout"]["error"]


def test_failed_dispatch_with_an_unreadable_server_cannot_claim_a_readable_neighbor():
    table = FakeTable(DEAD)

    def dispatch(prog_id):
        table.spawn(5151, threads=None)
        table.spawn(7777)
        raise ComError("dispatch failed")

    session, events = make_session(table, dispatch)
    with pytest.raises(ComError, match="dispatch failed"):
        session.start()
    assert table.kill_calls == [] and 7777 in table.running()
    assert table.listings == 1 and events[-1][1]["pid"] is None
    assert "host" in events[-1][1]["host_follow_up"]


def test_an_ambiguous_attempt_does_not_taint_a_separate_start_after_the_host_is_clear():
    table = FakeTable(DEAD)
    factory = Factory(table, pids=(5151, 5152), extra=(7777,))
    session, _ = make_session(table, factory)
    with pytest.raises(StartRefused):
        session.start()
    table.leave(5151)
    table.leave(7777)
    factory.extra.clear()
    session.start()
    assert session.own_pid == 5152 and session.own_started == table.started[5152]
    session.quit()
    assert [app.quit_calls for app in factory.apps] == [0, 1]
    assert not table.kill_calls and not table.running()


def test_two_new_processes_leave_the_session_without_a_pid_of_its_own():
    table = FakeTable()
    factory = Factory(table, extra=(6001,))
    session, events = make_session(table, factory)
    with pytest.raises(StartRefused, match="no single new"):
        session.start()
    assert factory.apps[0].quit_calls == 0 and session.app is None
    assert table.kill_calls == []  # it kills nothing it cannot call its own
    reason = "no single new AspenHysys.exe appeared after the start (new: [5001, 6001])"
    assert ("refused", {"reason": reason, "new": [5001, 6001]}) in events


def test_an_unidentified_dispatch_never_enters_quit_or_its_watchdog():
    table = FakeTable()
    timers = Timers()
    factory = Factory(
        table,
        extra=(6001,),
        on_app=lambda app: setattr(app, "Quit", hang_then_fail(timers)),
    )
    session, events = make_session(table, factory, timer=timers)
    with pytest.raises(StartRefused):
        session.start()
    assert len(timers.made) == 1 and timers.made[0].cancelled  # only the start timer
    assert table.kill_calls == [] and {5001, 6001} <= table.running()
    assert events[-1][0] == "start_failed" and events[-1][1]["pid"] is None


def test_a_process_that_never_shows_up_is_not_waited_for_forever():
    table = FakeTable()

    def dispatch(prog_id):
        return FakeApp(table, 0, True)  # no entry appears in the table

    session, events = make_session(table, dispatch, pid_wait_s=10.0, poll_s=2.0)
    with pytest.raises(StartRefused):
        session.start()
    assert session._clock.now == 10.0  # it looked for pid_wait_s, then gave up
    assert table.kill_calls == []


def test_the_own_pid_is_found_when_it_is_listed_only_after_a_few_looks():
    table = FakeTable(DEAD)
    apps = []

    def dispatch(prog_id):
        table.later(3, lambda: table.spawn(5001))  # listed from the third look on
        apps.append(FakeApp(table, 5001))
        return apps[-1]

    session, events = make_session(table, dispatch, pid_wait_s=10.0, poll_s=2.0)
    session.start()
    assert session.own_pid == 5001
    assert events[-1] == (
        "start",
        {"pid": 5001, "started": table.started[5001], "seconds": 4.0},
    )


def test_a_new_entry_with_no_thread_is_left_out_when_the_own_pid_is_identified():
    table = FakeTable(DEAD)
    timers = Timers()
    factory = Factory(table, extra={6001: 0})  # appears beside it, with no thread
    session, events = make_session(table, factory, timer=timers)
    session.start()
    assert session.own_pid == 5001
    assert [e for e, _ in events] == ["ended_listed", "start"]
    with pytest.raises(SessionTimeout):
        with session.deadline(60.0):
            timers.made[-1].fire()
            raise ComError("the RPC server is unavailable")
    assert table.killed == [5001] and table.threads[6001] == 0  # never touched


def test_a_new_entry_with_no_thread_alone_is_not_taken_for_the_own_process():
    table = FakeTable(DEAD)

    def dispatch(prog_id):
        table.spawn(7001, threads=0)  # the only new entry has no thread
        return FakeApp(table, 7001)

    session, _ = make_session(table, dispatch)
    with pytest.raises(StartRefused, match="no single new"):
        session.start()
    assert session.own_pid is None and table.kill_calls == []


def test_a_new_process_whose_start_time_cannot_be_read_is_not_taken_for_its_own():
    table = FakeTable(DEAD)
    factory = Factory(table)

    def dispatch(prog_id):
        app = factory(prog_id)
        table.started[5001] = None
        return app

    session, _ = make_session(table, dispatch)
    with pytest.raises(StartRefused, match=r"start time .* \(PID 5001\) could not be"):
        session.start()
    assert factory.apps[0].quit_calls == 0 and table.kill_calls == []
    assert session.app is None and session.own_pid is None


def test_a_dispatch_error_without_a_handle_leaves_a_new_pid_for_host_review():
    table = FakeTable(DEAD)
    factory = Factory(table, raise_after=True)
    session, events = make_session(table, factory)
    with pytest.raises(RuntimeError, match="did not register"):
        session.start()
    assert not table.kill_calls and table.running() == {5001}
    assert session.own_pid is None and session.app is None
    event, record = events[-1]
    assert (
        event == "start_failed" and record["pid"] is None and record["killed"] is False
    )
    assert "host" in record["host_follow_up"]


def test_a_dispatch_that_raises_beside_a_second_new_process_kills_nothing():
    table = FakeTable(DEAD)
    factory = Factory(table, extra=(6001,), raise_after=True)
    session, events = make_session(table, factory)
    with pytest.raises(RuntimeError, match="did not register"):
        session.start()
    assert table.kill_calls == [] and {5001, 6001} <= table.running()
    assert session.own_pid is None
    assert table.listings == 1 and events[-1][1]["pid"] is None


def test_a_second_start_is_refused():
    table = FakeTable()
    session, _ = make_session(table)
    session.start()
    with pytest.raises(SessionError, match="already started"):
        session.start()


# --------------------------------------------------------------------------- a start that fails after the dispatch
@pytest.mark.parametrize(
    "quit_ends", [True, False], ids=["Quit ends it", "Quit does not"]
)
def test_an_error_after_the_dispatch_ends_the_own_process_and_is_raised_again(
    quit_ends,
):
    table = FakeTable(DEAD)
    factory = Factory(table, fail_visible=True, quit_ends=quit_ends)
    session, events = make_session(table, factory)
    with pytest.raises(ComError, match="rejected by callee"):
        session.start()
    assert factory.apps[0].quit_calls == 1
    assert table.killed == ([] if quit_ends else [5001])  # a kill only after the wait
    assert 5001 not in table.running()
    assert session.app is None and session.own_pid is None
    record = {
        "cause": "ComError: Call was rejected by callee.",
        "quit": True,
        "killed": False if quit_ends else None,
        "pid": 5001,
    }
    if not quit_ends:
        record["termination_status"] = "ended_or_already_gone"
    assert events[-1] == ("start_failed", record)
    following, _ = make_session(table, Factory(table, pids=(5002,)))
    following.start()  # nothing of the failed start is left running
    assert following.own_pid == 5002


@pytest.mark.parametrize("failing", ["start", "refused"])
def test_a_log_that_fails_during_the_start_still_ends_the_own_process(failing):
    table = FakeTable(DEAD)
    factory = Factory(table, extra=(6001,) if failing == "refused" else ())
    events = []

    def log(event, record):
        if event == failing:
            raise OSError(28, "No space left on device")
        events.append((event, record))

    session, _ = make_session(table, factory, log=log)
    with pytest.raises(OSError, match="No space left"):
        session.start()
    assert table.kill_calls == []
    if failing == "refused":
        assert factory.apps[0].quit_calls == 0 and table.running() == {5001, 6001}
    else:
        assert factory.apps[0].quit_calls == 1 and 5001 not in table.threads
    assert events[-1][0] == "start_failed"
    assert session.app is None and session.own_pid is None


def test_an_interrupt_during_the_pid_wait_still_ends_the_process_the_start_made():
    table = FakeTable(DEAD)
    apps = []

    def dispatch(prog_id):
        table.later(2, lambda: table.spawn(5001))  # listed only after the first look
        apps.append(FakeApp(table, 5001))
        return apps[-1]

    def sleep(seconds):
        raise KeyboardInterrupt

    session, events = make_session(table, dispatch, sleep=sleep)
    with pytest.raises(KeyboardInterrupt):
        session.start()
    assert apps[0].quit_calls == 1 and 5001 not in table.threads
    assert events[-1] == (
        "start_failed",
        {"cause": "KeyboardInterrupt: ", "quit": True, "killed": False, "pid": 5001},
    )


def test_a_start_that_fails_inside_with_leaves_nothing_running():
    table = FakeTable(DEAD)
    factory = Factory(table, fail_visible=True)
    session, _ = make_session(table, factory)
    ran = []
    with pytest.raises(ComError):
        with session:
            ran.append(True)
    assert ran == [] and factory.apps[0].quit_calls == 1
    assert table.running() == set() and session.own_pid is None


# --------------------------------------------------------------------------- the start timer
def test_dispatch_error_after_start_timeout_preserves_the_unverified_server():
    table = FakeTable(DEAD)
    timers = Timers()

    def dispatch(prog_id):
        table.spawn(5001)  # DispatchEx has started its process, and waits
        timers.made[-1].fire()  # the start timer goes off while DispatchEx waits
        raise ComError("the server process ended")  # what the pending call raises

    session, events = make_session(table, dispatch, timer=timers)
    with pytest.raises(SessionTimeout, match="within 300.0 s"):
        session.start()
    start_timer = timers.made[0]
    assert start_timer.seconds == 300.0 and start_timer.daemon and start_timer.cancelled
    assert not table.kill_calls and table.running() == {5001}
    assert session.app is None and session.own_pid is None
    event, record = events[-1]
    assert (
        event == "start_failed" and record["pid"] is None and record["killed"] is False
    )
    assert record["start_timeout"] == events[-2][1]
    assert events[-2][0] == "start_timeout"


def test_the_start_timer_kills_nothing_without_a_single_new_process():
    table = FakeTable(DEAD)
    timers = Timers()

    def dispatch(prog_id):
        table.spawn(5001)
        table.spawn(6001)  # another HYSYS starts at the same moment
        timers.made[-1].fire()
        raise ComError("the server did not register")

    session, events = make_session(table, dispatch, timer=timers)
    with pytest.raises(SessionTimeout, match="nothing was killed"):
        session.start()
    assert table.kill_calls == [] and {5001, 6001} <= table.running()
    timeout = events[-1][1]["start_timeout"]
    assert timeout["pid"] is None and timeout["killed"] is False
    assert table.listings == 1 and "verified" in timeout["ownership_refusal"]


def test_a_dispatch_that_returns_after_the_start_timer_fired_is_a_timeout():
    table = FakeTable(DEAD)
    timers = Timers()
    factory = Factory(table)

    def dispatch(prog_id):
        app = factory(prog_id)
        timers.made[-1].fire()  # the timer acted just before DispatchEx returned
        return app

    session, events = make_session(table, dispatch, timer=timers)
    with pytest.raises(SessionTimeout, match="nothing was killed"):
        session.start()
    assert (
        not table.kill_calls
        and table.running() == {5001}
        and factory.apps[0].quit_calls == 0
    )
    assert session.app is None and session.own_pid is None
    assert (
        events[-1][1]["killed"] is False and "host" in events[-1][1]["host_follow_up"]
    )


def test_timers_that_go_off_after_their_call_returned_kill_nothing():
    table = FakeTable(DEAD)
    timers = Timers()
    session, events = make_session(table, timer=timers)
    session.start()
    timers.made[0].fire()  # the start timer, after DispatchEx returned
    assert table.kill_calls == [] and session.app is not None
    session.quit()
    timers.made[-1].fire()  # the Quit watchdog, after Quit returned
    assert table.kill_calls == []
    assert events[-1] == ("exit", {"quit": True, "killed": False, "pid": 5001})


# --------------------------------------------------------------------------- the case
def test_open_hold_release_save_and_close_use_the_verified_members():
    table = FakeTable()
    factory = Factory(table)
    session, _ = make_session(table, factory)
    session.start()
    case = session.open("runs/cs4/base.hsc")
    assert case.activated and session.case_path.name == "base.hsc"
    with session.holding():
        assert session.held
    session.save_as("runs/cs4/copy.hsc")
    session.close()
    base, copy = (
        str(Path("runs/cs4/base.hsc").resolve()),
        str(Path("runs/cs4/copy.hsc").resolve()),
    )
    assert factory.apps[0].log == [
        (
            "Open",
            base,
        ),  # absolute: HYSYS reads a relative path against its own directory
        ("Activate", base),
        ("CanSolve", False),
        ("CanSolve", True),
        ("SaveAs", copy),
        ("Close", False),
    ]


def test_opening_a_second_case_closes_the_first():
    table = FakeTable()
    factory = Factory(table)
    session, _ = make_session(table, factory)
    session.start()
    session.open("a.hsc")
    second = session.open("b.hsc")
    a, b = str(Path("a.hsc").resolve()), str(Path("b.hsc").resolve())
    assert factory.apps[0].log == [
        ("Open", a),
        ("Activate", a),
        ("Close", False),
        ("Open", b),
        ("Activate", b),
    ]
    assert session.case is second


def test_holding_releases_the_solver_when_the_block_raises():
    table = FakeTable()
    factory = Factory(table)
    session, _ = make_session(table, factory)
    session.start()
    session.open("base.hsc")
    with pytest.raises(ComError):
        with session.holding():
            raise ComError("E_FAIL")
    assert not session.held
    assert factory.apps[0].log[-2:] == [("CanSolve", False), ("CanSolve", True)]
    session.save_as("copy.hsc")  # the solver is free again


def test_a_deadline_that_fires_inside_holding_ends_in_a_timeout():
    table = FakeTable(DEAD)
    timers = Timers()
    session, _ = make_session(table, timer=timers)
    session.start()
    session.open("base.hsc")
    with pytest.raises(SessionTimeout):
        with session.holding():
            with session.deadline(60.0):
                timers.made[-1].fire()
                raise ComError("the RPC server is unavailable")
    assert session.case is None and not session.held


def test_saving_with_the_solver_held_is_refused():
    table = FakeTable()
    session, _ = make_session(table)
    session.start()
    session.open("base.hsc")
    session.hold()
    with pytest.raises(SessionError, match="release the solver"):
        session.save_as("copy.hsc")


def test_case_calls_need_a_started_session_and_an_open_case():
    session, _ = make_session(FakeTable())
    with pytest.raises(SessionError, match="not started"):
        session.open("base.hsc")
    session.start()
    with pytest.raises(SessionError, match="no case is open"):
        session.hold()


# --------------------------------------------------------------------------- quit
def test_quit_ends_the_process_without_a_kill():
    table = FakeTable(DEAD)
    factory = Factory(table)
    session, events = make_session(table, factory)
    session.start()
    session.quit()
    assert factory.apps[0].quit_calls == 1 and table.kill_calls == []
    assert events[-1] == ("exit", {"quit": True, "killed": False, "pid": 5001})
    assert set(table.threads) == set(DEAD)


def test_a_process_that_leaves_some_polls_after_quit_is_waited_for_not_killed():
    table = FakeTable(DEAD)
    factory = Factory(table, quit_lag=3)  # gone from the third look after Quit
    session, events = make_session(table, factory, quit_wait_s=90.0, poll_s=2.0)
    session.start()
    before = session._clock.now
    session.quit()
    assert table.kill_calls == []
    assert events[-1] == ("exit", {"quit": True, "killed": False, "pid": 5001})
    assert session._clock.now - before == 4.0  # two polls, far inside quit_wait_s


def test_quit_kills_only_its_own_process_when_it_outlives_the_wait():
    table = FakeTable(DEAD)
    factory = Factory(table, quit_ends=False)
    session, events = make_session(table, factory, quit_wait_s=90.0, poll_s=2.0)
    session.start()
    own = session.own_started
    table.spawn(7777)  # a HYSYS the user starts meanwhile
    session.quit()
    assert table.kill_calls == [(5001, own)] and table.killed == [5001]
    assert 7777 in table.running()
    assert session._clock.now >= 90.0  # killed only after the wait
    assert events[-1] == ("exit", {"quit": True, "killed": True, "pid": 5001})


def test_a_quit_that_hangs_is_ended_by_killing_the_own_process():
    table = FakeTable(DEAD)
    timers = Timers()
    factory = Factory(table)
    session, events = make_session(table, factory, timer=timers)
    session.start()
    table.spawn(7777)
    seen = []

    def hang():
        timers.made[-1].fire()  # the watchdog fires while Quit is still waiting
        seen.extend(table.killed)  # the watchdog made the kill, not the wait after Quit
        raise ComError("the RPC server is unavailable")

    factory.apps[0].Quit = hang
    session.quit()
    assert seen == [5001] and table.killed == [5001]  # its own process, nothing else
    assert 7777 in table.running()
    assert timers.made[-1].daemon and timers.made[-1].cancelled
    assert events[-1] == (
        "exit",
        {
            "quit": "ComError: the RPC server is unavailable",
            "killed": True,
            "pid": 5001,
            "by": "watchdog",
        },
    )


def test_a_kill_that_fails_at_quit_is_the_error_exit_and_its_record_is_written():
    table = FakeTable(DEAD)
    factory = Factory(table, quit_ends=False)
    session, events = make_session(table, factory)
    session.start()
    table.kill_fails = True
    with pytest.raises(SessionError, match=r"\(PID 5001\) could not be ended"):
        session.quit()
    assert events[-1] == (
        "exit",
        {
            "quit": True,
            "killed": False,
            "pid": 5001,
            "error": "PID 5001 is still running 30.0 s after a kill (refused or failed)",
        },
    )
    assert session.own_pid == 5001 and session.app is None  # kept for another try
    table.kill_fails = False
    session.quit()
    assert table.killed == [5001] and session.own_pid is None
    assert events[-1] == ("exit", {"quit": None, "killed": True, "pid": 5001})


@pytest.mark.parametrize("path", ["quit", "deadline"])
def test_a_killed_process_that_takes_a_few_looks_to_stop_is_waited_for(path):
    table = FakeTable(DEAD)
    timers = Timers()
    table.kill_lag = 3  # still running at the first two looks after the kill
    factory = Factory(table, quit_ends=False)
    session, events = make_session(table, factory, timer=timers)
    session.start()
    if path == "quit":
        session.quit()
        assert events[-1] == ("exit", {"quit": True, "killed": True, "pid": 5001})
    else:
        with pytest.raises(SessionTimeout, match="PID 5001 killed"):
            with session.deadline(60.0):
                timers.made[-1].fire()
                raise ComError("the RPC server is unavailable")
        assert events[-1] == (
            "timeout",
            {"pid": 5001, "seconds": 60.0, "killed": True},
        )
    assert len(table.kill_calls) == 1  # one kill, then the wait for it to take
    assert table.killed == [5001] and 5001 not in table.running()


@pytest.mark.parametrize("failure", ["fail_list", "fail_threads"])
def test_a_table_that_cannot_tell_at_quit_is_the_error_exit(failure):
    table = FakeTable(DEAD)
    factory = Factory(table, quit_ends=False)
    session, events = make_session(table, factory)
    session.start()
    setattr(table, failure, True)
    with pytest.raises(SessionError, match="could not be ended"):
        session.quit()
    event, record = events[-1]
    assert event == "exit" and record["quit"] is True and record["killed"] is False
    assert "30.0 s after a kill" in record["error"]
    # the kill is made only while its identity can be checked (Get-Process still works
    # when only tasklist fails)
    assert table.killed == ([5001] if failure == "fail_list" else [])
    assert session._clock.now >= 90.0 + 30.0


# --------------------------------------------------------------------------- deadline
def test_a_call_past_its_deadline_kills_the_own_process_and_ends_in_a_timeout():
    table = FakeTable(DEAD)
    timers = Timers()
    session, events = make_session(table, timer=timers)
    session.start()
    session.open("base.hsc")
    table.spawn(7777)
    with pytest.raises(SessionTimeout, match="PID 5001 killed"):
        with session.deadline(60.0):
            timers.made[-1].fire()  # the solve hangs; the alarm fires
            raise ComError("the RPC server is unavailable")
    assert table.killed == [5001] and session.app is None
    assert 7777 in table.running()
    assert timers.made[-1].daemon and timers.made[-1].cancelled
    assert ("timeout", {"pid": 5001, "seconds": 60.0, "killed": True}) in events


def test_a_call_inside_its_deadline_kills_nothing():
    table = FakeTable()
    timers = Timers()
    session, _ = make_session(table, timer=timers)
    session.start()
    with session.deadline(60.0):
        pass
    assert timers.made[-1].cancelled and table.kill_calls == []


def test_an_alarm_that_goes_off_after_the_block_has_ended_kills_nothing():
    table = FakeTable(DEAD)
    timers = Timers()
    session, events = make_session(table, timer=timers)
    session.start()
    with session.deadline(60.0):
        pass
    timers.made[-1].fire()  # the alarm thread had passed Timer.run's check at cancel()
    assert table.kill_calls == [] and session.app is not None
    assert "timeout" not in [e for e, _ in events]


def test_the_end_of_a_block_waits_for_a_kill_in_progress():
    table = FakeTable(DEAD)
    timers = Timers()
    session, _ = make_session(table, timer=timers)
    session.start()
    kill_begun, kills_begun, kills_done, at_timeout = threading.Event(), [], [], []
    real_kill = table.kill

    def slow_kill(pid, started):
        kills_begun.append(threading.current_thread().name)
        kill_begun.set()
        time.sleep(0.2)  # taskkill takes a moment
        done = real_kill(pid, started)
        kills_done.append(threading.current_thread().name)
        return done

    table.kill = slow_kill
    threads = []
    try:
        with session.deadline(60.0):
            threads.append(threading.Thread(target=timers.made[-1].fire, name="alarm"))
            threads[0].start()
            assert kill_begun.wait(5.0)  # the alarm thread is inside its kill
            # the block returns now, while the kill is still running
    except SessionTimeout:
        at_timeout.extend(kills_done)
    threads[0].join(5.0)
    assert at_timeout == ["alarm"]  # SessionTimeout came only after the alarm's kill
    # the end of the block waited for that kill and made none of its own
    assert kills_begun == ["alarm"]
    assert table.killed == [5001]


def test_a_block_that_returns_after_the_alarm_fired_ends_in_a_timeout():
    table = FakeTable(DEAD)
    timers = Timers()
    session, events = make_session(table, timer=timers)
    session.start()
    session.open("base.hsc")
    with pytest.raises(SessionTimeout, match="PID 5001 killed"):
        with session.deadline(60.0):
            timers.made[-1].fire()  # the call returns just after the alarm's kill
    assert session.app is None and session.case is None
    assert table.killed == [5001]
    assert ("timeout", {"pid": 5001, "seconds": 60.0, "killed": True}) in events


def test_an_interrupt_in_a_block_whose_alarm_fired_is_raised_as_it_is():
    table = FakeTable(DEAD)
    timers = Timers()
    session, events = make_session(table, timer=timers)
    session.start()
    with pytest.raises(KeyboardInterrupt):
        with session.deadline(60.0):
            timers.made[-1].fire()
            raise KeyboardInterrupt
    assert session.app is None and table.killed == [5001]
    assert ("timeout", {"pid": 5001, "seconds": 60.0, "killed": True}) in events


def test_an_error_inside_the_deadline_that_is_not_a_timeout_passes_through():
    table = FakeTable()
    session, _ = make_session(table)
    session.start()
    with pytest.raises(ComError):
        with session.deadline(60.0):
            raise ComError("E_ACCESSDENIED")
    assert table.kill_calls == []


@pytest.mark.parametrize("seconds", [0, 0.0, -5.0, float("nan")])
def test_a_deadline_must_be_positive(seconds):
    table = FakeTable()
    timers = Timers()
    session, _ = make_session(table, timer=timers)
    session.start()
    made = len(timers.made)
    with pytest.raises(ValueError, match="positive"):
        with session.deadline(seconds):
            pass
    assert len(timers.made) == made and table.kill_calls == []


def test_a_deadline_whose_kill_fails_is_the_error_exit_and_its_record_is_written():
    table = FakeTable(DEAD)
    timers = Timers()
    session, events = make_session(table, timer=timers)
    session.start()
    own = session.own_started
    table.kill_fails = True
    with pytest.raises(SessionError, match="could not be ended") as caught:
        with session.deadline(60.0):
            timers.made[-1].fire()
            raise ComError("the RPC server is unavailable")
    assert not isinstance(caught.value, SessionTimeout)  # no claim that it was killed
    assert table.kill_calls == [(5001, own), (5001, own)]  # the alarm's, and once more
    assert 5001 in table.running()
    assert events[-1] == (
        "timeout",
        {
            "pid": 5001,
            "seconds": 60.0,
            "killed": False,
            "error": "PID 5001 is still running 30.0 s after a kill (refused or failed)",
        },
    )
    assert session.app is None and session.own_pid == 5001
    table.kill_fails = False
    session.quit()  # once a kill works, quit() ends what the deadline could not
    assert table.killed == [5001] and session.own_pid is None
    assert events[-1] == ("exit", {"quit": None, "killed": True, "pid": 5001})


def test_quit_after_a_timeout_writes_the_exit_record():
    table = FakeTable(DEAD)
    timers = Timers()
    session, events = make_session(table, timer=timers)
    session.start()
    with pytest.raises(SessionTimeout):
        with session.deadline(60.0):
            timers.made[-1].fire()
            raise ComError("the RPC server is unavailable")
    session.quit()
    assert events[-1] == ("exit", {"quit": None, "killed": False, "pid": 5001})
    assert table.killed == [5001] and session.own_pid is None


# --------------------------------------------------------------------------- restart
def test_a_restart_after_a_timeout_starts_again_and_reopens_the_case():
    table = FakeTable(DEAD)
    timers = Timers()
    factory = Factory(table)
    session, events = make_session(table, factory, timer=timers)
    session.start()
    session.open("runs/cs4/base.hsc")
    with pytest.raises(SessionTimeout):
        with session.deadline(60.0):
            timers.made[-1].fire()
            raise ComError("the RPC server is unavailable")
    # the killed process stays listed with no thread: an ended entry, not a running one
    assert table.threads[5001] == 0
    case = session.restart()
    assert session.own_pid == 5002 and session.restarts_without_solve == 1
    assert case.path == str(Path("runs/cs4/base.hsc").resolve()) and case.activated
    assert table.killed == [5001]  # nothing else was killed
    record = {"count": 1, "quit": None, "killed": False, "pid": 5001}
    assert ("restart", record) in events
    reopen = timers.made[-1]  # the reopen ran under its deadline
    assert reopen.seconds == 120.0 and reopen.cancelled


def test_the_fourth_restart_without_a_completed_solve_ends_the_run():
    assert MAX_RESTARTS_WITHOUT_SOLVE == 3
    table = FakeTable()
    session, events = make_session(table)
    session.start()
    session.open("base.hsc")
    for _ in range(3):
        session.restart()
    with pytest.raises(RestartLimit):
        session.restart()
    assert events[-1] == ("restart_limit", {"restarts": 3})


def test_a_completed_solve_starts_the_count_again():
    table = FakeTable()
    session, _ = make_session(table)
    session.start()
    session.open("base.hsc")
    session.restart()
    session.restart()
    session.completed_solve()
    session.restart()
    session.restart()
    session.restart()
    assert session.restarts_without_solve == 3


@pytest.mark.parametrize(
    "threads, message",
    [
        (40, r"AspenHysys.exe is running \(PID 7777\)"),
        (None, r"could not be read \(PID 7777\)"),
    ],
    ids=["running", "unreadable"],
)
def test_the_start_check_runs_again_before_a_restart(threads, message):
    table = FakeTable(DEAD)
    factory = Factory(table)
    session, events = make_session(table, factory)
    session.start()
    session.open("runs/cs4/base.hsc")
    table.spawn(7777, threads=threads)
    with pytest.raises(StartRefused, match=message):
        session.restart()
    assert len(factory.apps) == 1  # no second HYSYS was started
    assert events[-1][0] == "refused"
    assert table.kill_calls == []  # its own process quit; 7777 is never touched
    assert session.app is None and session.own_pid is None
    assert session.restarts_without_solve == 1


def test_a_restart_that_cannot_list_the_processes_is_the_error_exit_before_any_dispatch():
    table = FakeTable(DEAD)
    factory = Factory(table)
    session, events = make_session(table, factory)
    session.start()
    session.open("base.hsc")
    table.fail_list = True
    with pytest.raises(SessionError, match="could not be listed"):
        session.restart()
    assert len(factory.apps) == 1 and session.restarts_without_solve == 1
    event, record = events[-1]
    assert event == "restart" and "could not be listed" in record["error"]


def test_a_restart_beside_a_foreign_hysys_kills_only_its_own_process():
    table = FakeTable(DEAD)
    factory = Factory(table, quit_ends=False)
    session, _ = make_session(table, factory)
    session.start()
    session.open("base.hsc")
    table.spawn(7777)
    with pytest.raises(StartRefused, match=r"is running \(PID 7777\)"):
        session.restart()
    assert table.killed == [5001] and 7777 in table.running()
    assert len(factory.apps) == 1


def test_a_restart_after_a_timeout_is_refused_beside_a_foreign_hysys():
    table = FakeTable(DEAD)
    timers = Timers()
    factory = Factory(table)
    session, _ = make_session(table, factory, timer=timers)
    session.start()
    session.open("runs/cs4/base.hsc")
    with pytest.raises(SessionTimeout):
        with session.deadline(60.0):
            timers.made[-1].fire()
            raise ComError("the RPC server is unavailable")
    assert table.threads[5001] == 0  # its own killed process, listed as ended
    table.spawn(7777)
    with pytest.raises(StartRefused, match=r"is running \(PID 7777\)"):
        session.restart()
    assert len(factory.apps) == 1 and table.killed == [5001]


def test_a_restart_whose_kill_fails_still_counts():
    table = FakeTable(DEAD)
    factory = Factory(table, quit_ends=False)
    session, events = make_session(table, factory)
    session.start()
    session.open("base.hsc")
    table.kill_fails = True
    with pytest.raises(SessionError, match="could not be ended"):
        session.restart()
    assert session.restarts_without_solve == 1 and len(factory.apps) == 1
    event, record = events[-1]
    assert event == "restart" and record["count"] == 1
    assert record["killed"] is False and "still running" in record["error"]


def test_a_reopen_that_hangs_ends_in_a_timeout_and_counts_toward_the_limit():
    table = FakeTable(DEAD)
    timers = Timers()

    def hang_on_reopen(app):
        if app.pid != 5001:  # every HYSYS a restart starts hangs in its reopen
            app.SimulationCases.Open = hang_then_fail(timers)

    factory = Factory(table, on_app=hang_on_reopen)
    session, _ = make_session(table, factory, timer=timers)
    session.start()
    session.open("runs/cs4/base.hsc")
    for n in (1, 2, 3):
        pid = 5001 + n
        with pytest.raises(SessionTimeout, match=rf"within 120.0 s: PID {pid} killed"):
            session.restart()
        assert table.killed == list(range(5002, pid + 1))  # only the new process
        assert session.restarts_without_solve == n
    with pytest.raises(RestartLimit):
        session.restart()


def test_a_restart_whose_quit_hangs_records_the_watchdogs_kill():
    table = FakeTable(DEAD)
    timers = Timers()
    factory = Factory(table)
    session, events = make_session(table, factory, timer=timers)
    session.start()
    session.open("base.hsc")
    factory.apps[0].Quit = hang_then_fail(timers)
    session.restart()
    assert table.killed == [5001] and session.own_pid == 5002
    assert (
        "restart",
        {
            "count": 1,
            "quit": "ComError: the RPC server is unavailable",
            "killed": True,
            "pid": 5001,
            "by": "watchdog",
        },
    ) in events


# --------------------------------------------------------------------------- a reused PID
@pytest.mark.parametrize("path", ["quit", "deadline", "restart"])
def test_a_pid_that_windows_hands_to_another_hysys_is_never_killed(path):
    table = FakeTable(DEAD)
    timers = Timers()
    factory = Factory(table)
    session, events = make_session(table, factory, timer=timers)
    session.start()
    session.open("base.hsc")
    own = session.own_started
    # the session's HYSYS crashes, and Windows hands its PID to a HYSYS the user starts
    table.leave(5001)
    other = table.spawn(5001)
    assert other != own

    def dead_server():
        raise ComError("the RPC server is unavailable")

    factory.apps[0].Quit = dead_server
    if path == "quit":
        session.quit()
        assert events[-1] == (
            "exit",
            {
                "quit": "ComError: the RPC server is unavailable",
                "killed": False,
                "pid": 5001,
            },
        )
    elif path == "deadline":
        with pytest.raises(SessionTimeout):
            with session.deadline(60.0):
                timers.made[-1].fire()
                raise ComError("the RPC server is unavailable")
    else:
        with pytest.raises(StartRefused, match=r"is running \(PID 5001\)"):
            session.restart()
    assert table.killed == []  # the other HYSYS is never hit
    assert table.threads[5001] == 40 and table.started[5001] == other


# --------------------------------------------------------------------------- the context manager
def test_the_context_manager_quits_after_the_block():
    table = FakeTable(DEAD)
    factory = Factory(table)
    session, events = make_session(table, factory)
    with session as entered:
        assert entered is session and session.own_pid == 5001
    assert factory.apps[0].quit_calls == 1
    assert session.app is None and session.own_pid is None
    assert events[-1] == ("exit", {"quit": True, "killed": False, "pid": 5001})


def test_the_context_manager_quits_when_the_block_raises():
    table = FakeTable(DEAD)
    factory = Factory(table)
    session, _ = make_session(table, factory)
    with pytest.raises(ComError, match="E_FAIL"):
        with session:
            raise ComError("E_FAIL")
    assert factory.apps[0].quit_calls == 1 and session.own_pid is None


# --------------------------------------------------------------------------- the real table
class Done:
    def __init__(self, out="", code=0):
        self.stdout, self.returncode = out.encode("mbcs"), code


def test_the_tasklist_rows_of_probe_13_parse():
    pids, rows = proc.parse_tasklist_csv(
        "\r\nImage Name...\r\n"
        + TASKLIST_ROWS
        + '"python.exe","1","Console","1","9 K"\r\n'
    )
    assert pids == set(DEAD) and len(rows) == 2


def test_a_tasklist_row_that_cannot_be_read_is_an_error():
    with pytest.raises(ProcessTableError):
        proc.parse_tasklist_csv('"AspenHysys.exe" garbage\r\n')


def test_the_entries_parse():
    text = (
        f"16716,0,\r\n24848,0,\r\nnoise\r\n5001,41,{START}\r\n"
        "7,2\r\n8,x,9\r\n9,3,1e5\r\n"
    )
    assert proc.parse_entries(text) == {
        16716: Entry(0, None),
        24848: Entry(0, None),
        5001: Entry(41, START),
    }


def test_the_windows_table_makes_probe_13s_calls(monkeypatch):
    calls = []

    def run(command, **kwargs):
        calls.append(command)
        if command[0] == "tasklist":
            return Done(TASKLIST_ROWS)
        if command[0] == "powershell":
            return Done(f"16716,0,\r\n24848,0,\r\n5001,41,{START}\r\n")
        return Done("")

    monkeypatch.setattr(subprocess, "run", run)
    table = WindowsProcessTable()
    assert table.listed() == set(DEAD)
    assert table.entries(DEAD) == {16716: Entry(0), 24848: Entry(0)}
    assert table.kill(5001, START) is True
    assert calls[0] == ["tasklist", "/FI", "IMAGENAME eq AspenHysys.exe", "/FO", "CSV"]
    assert calls[1][:4] == ["powershell", "-NoProfile", "-NonInteractive", "-Command"]
    assert "Threads.Count" in calls[1][4] and "StartTime.ToFileTimeUtc()" in calls[1][4]
    assert calls[2] == calls[1]  # the kill reads the identity first, in the same call
    assert calls[3] == [
        "taskkill",
        "/F",
        "/FI",
        "PID eq 5001",
        "/FI",
        "IMAGENAME eq AspenHysys.exe",
    ]


@pytest.mark.parametrize(
    "out, code, expected",
    [
        (f"5001,41,{START + 1}\r\n", 0, True),
        ("5001,41,\r\n", 0, False),
        ("", 0, True),
        (f"5001,0,{START}\r\n", 0, True),
        ("", 1, False),
    ],
    ids=[
        "another AspenHysys.exe has the PID",
        "the start time cannot be read",
        "no AspenHysys.exe has the PID",
        "listed with no thread",
        "Get-Process fails",
    ],
)
def test_the_kill_checks_the_identity_before_taskkill(monkeypatch, out, code, expected):
    calls = []

    def run(command, **kwargs):
        calls.append(command[0])
        if command[0] == "powershell":
            return Done(out, code)
        raise AssertionError("taskkill must not run")

    monkeypatch.setattr(subprocess, "run", run)
    assert WindowsProcessTable().kill(5001, START) is expected
    assert calls == ["powershell"]


@pytest.mark.parametrize("which", ["powershell", "taskkill"])
@pytest.mark.parametrize(
    "outcome",
    [1, subprocess.TimeoutExpired("x", 60.0), FileNotFoundError(2, "not found")],
    ids=["exit code 1", "timeout", "missing"],
)
def test_a_kill_that_cannot_be_made_returns_false_and_never_raises(
    monkeypatch, which, outcome
):
    def run(command, **kwargs):
        if command[0] == which:
            if isinstance(outcome, BaseException):
                raise outcome
            return Done("ERROR: access denied", outcome)
        if command[0] == "powershell":
            return Done(f"5001,41,{START}\r\n")
        raise AssertionError(command)

    monkeypatch.setattr(subprocess, "run", run)
    assert WindowsProcessTable().kill(5001, START) is False


def test_a_failing_tasklist_raises(monkeypatch):
    monkeypatch.setattr(subprocess, "run", lambda command, **kw: Done("", 1))
    with pytest.raises(ProcessTableError, match="exit code 1"):
        WindowsProcessTable().listed()


@pytest.mark.parametrize(
    "error",
    [
        subprocess.TimeoutExpired("x", 60.0),
        FileNotFoundError(2, "The system cannot find the file specified"),
        PermissionError(13, "Access is denied"),
    ],
    ids=["timeout", "missing", "denied"],
)
def test_a_listing_that_cannot_run_is_a_process_table_error(monkeypatch, error):
    def run(command, **kwargs):
        raise error

    monkeypatch.setattr(subprocess, "run", run)
    table = WindowsProcessTable()
    with pytest.raises(ProcessTableError, match="tasklist failed"):
        table.listed()
    with pytest.raises(ProcessTableError, match="powershell failed"):
        table.entries(DEAD)
    c = census(table)
    assert c.error and "tasklist failed" in c.error and not c.may_start


@pytest.mark.parametrize(
    "failure",
    [subprocess.TimeoutExpired("powershell", 60.0), 1],
    ids=["timeout", "exit"],
)
def test_a_get_process_that_fails_makes_every_listed_entry_unreadable(
    monkeypatch, failure
):
    def run(command, **kwargs):
        if command[0] == "tasklist":
            return Done(TASKLIST_ROWS)
        if isinstance(failure, BaseException):
            raise failure
        return Done("", failure)

    monkeypatch.setattr(subprocess, "run", run)
    c = census(WindowsProcessTable())
    assert c.unreadable == set(DEAD) and not c.may_start


@pytest.mark.parametrize(
    "out, unreadable",
    [("16716,0,\r\n", {24848}), ("", set(DEAD))],
    ids=["one PID not reported", "nothing reported"],
)
def test_a_pid_that_get_process_does_not_report_stays_unreadable(
    monkeypatch, out, unreadable
):
    def run(command, **kwargs):
        if command[0] == "tasklist":
            return Done(TASKLIST_ROWS)  # lists 16716 and 24848
        if command[0] == "powershell":
            return Done(out)
        raise AssertionError(command)

    monkeypatch.setattr(subprocess, "run", run)
    table = WindowsProcessTable()
    assert set(table.entries(DEAD)) == set(DEAD) - unreadable  # no count, not 0
    c = census(table)
    assert c.unreadable == unreadable and not c.may_start
    dispatched = []
    session, _ = make_session(table, lambda prog_id: dispatched.append(prog_id))
    with pytest.raises(StartRefused, match="could not be read"):
        session.start()
    assert dispatched == []


class FakeWindows:
    """``subprocess.run`` for tasklist, the Get-Process call and taskkill, over
    PID -> (thread count, start time)."""

    def __init__(self, procs):
        self.procs = dict(procs)
        self.calls = []
        self.fail = {}

    def run(self, command, **kwargs):
        self.calls.append(command)
        name = command[0]
        if name in self.fail:
            raise self.fail[name]
        if name == "tasklist":
            return Done(
                "".join(
                    f'"AspenHysys.exe","{p}","Console","1","{"32 K" if t == 0 else "524,288 K"}"\r\n'
                    for p, (t, _) in self.procs.items()
                )
            )
        if name == "powershell":
            return Done(
                "".join(
                    f"{p},{t},{'' if s is None else s}\r\n"
                    for p, (t, s) in self.procs.items()
                )
            )
        if name == "taskkill":
            pid = int(command[3].removeprefix("PID eq "))
            if pid in self.procs:
                self.procs[pid] = (0, self.procs[pid][1])
            return Done("SUCCESS")
        raise AssertionError(command)

    def taskkills(self):
        return [c[3] for c in self.calls if c[0] == "taskkill"]


def test_the_session_over_the_real_table_refuses_when_tasklist_cannot_run(monkeypatch):
    windows = FakeWindows({16716: (0, None), 24848: (0, None)})
    windows.fail["tasklist"] = subprocess.TimeoutExpired("tasklist", 60.0)
    monkeypatch.setattr(subprocess, "run", windows.run)
    dispatched = []
    session, events = make_session(
        WindowsProcessTable(), lambda prog_id: dispatched.append(prog_id)
    )
    with pytest.raises(StartRefused, match="could not be listed"):
        session.start()
    assert dispatched == [] and events[0][0] == "refused"
    assert "tasklist failed" in events[0][1]["error"]


@pytest.mark.parametrize("tasklist_fails", [False, True], ids=["listing", "no listing"])
def test_the_session_over_the_real_table_kills_only_its_own_process(
    monkeypatch, tasklist_fails
):
    windows = FakeWindows({16716: (0, None), 24848: (0, None)})
    monkeypatch.setattr(subprocess, "run", windows.run)
    apps = []

    def dispatch(prog_id):
        windows.procs[5001] = (40, START)
        apps.append(FakeApp(None, 5001, quit_ends=False))
        return apps[-1]

    session, events = make_session(WindowsProcessTable(), dispatch)
    session.start()
    assert (session.own_pid, session.own_started) == (5001, START)
    windows.procs[7777] = (25, START + 10)  # a HYSYS the user starts meanwhile
    if not tasklist_fails:
        session.quit()
        assert events[-1] == ("exit", {"quit": True, "killed": True, "pid": 5001})
    else:  # fails closed: the end of its own process cannot be seen
        windows.fail["tasklist"] = subprocess.TimeoutExpired("tasklist", 60.0)
        with pytest.raises(SessionError, match="could not be listed"):
            session.quit()
        assert events[-1][1]["killed"] is False and session.own_pid == 5001
    assert windows.taskkills() == ["PID eq 5001"]
    assert windows.procs[7777] == (25, START + 10) and windows.procs[5001][0] == 0


# --------------------------------------------------------------------------- re-verification of 2026-11-27
# Two cases the re-verifiers found that no earlier test reached.
def test_a_restart_whose_own_start_check_cannot_list_is_refused_before_any_dispatch():
    # the listing works while the old process is ended and fails only at the restart's
    # own start check: decision 16 fails closed there too, so no second HYSYS starts
    table = FakeTable(DEAD)
    factory = Factory(table)
    session, _ = make_session(table, factory)
    session.start()
    session.open("base.hsc")
    real_start = session.start

    def start_with_a_failing_listing():
        table.fail_list = True
        table.later(2, lambda: setattr(table, "fail_list", False))
        return real_start()

    session.start = start_with_a_failing_listing
    with pytest.raises(SessionError, match="could not be listed"):
        session.restart()
    assert len(factory.apps) == 1  # DispatchEx was not called again
    assert table.listings > 0


def test_quit_on_a_running_process_whose_start_time_cannot_be_read_is_the_error_exit():
    # the own process still runs after Quit, and its start time can no longer be read:
    # it counts as running (decision 16 fails closed), the kill cannot check the
    # identity, and the session ends in the error exit instead of reporting it ended
    table = FakeTable(DEAD)
    factory = Factory(table, quit_ends=False)
    session, _ = make_session(table, factory)
    session.start()
    own = session.own_pid
    table.started[own] = None
    with pytest.raises(SessionError):
        session.quit()
    assert table.threads[own] and own not in table.killed  # never killed blind
