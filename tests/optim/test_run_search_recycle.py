from __future__ import annotations

import pytest

from sketch2sim.optim import plain_base as pb

from . import a_s1_helpers as h
from . import fake_hysys as fake
from .fake_hysys import no_real_hysys  # noqa: F401  (the autouse guard)

rs = h.launcher()

KEPT = ("start", "open", "recycle", "restart", "exit")


class Handler:
    def __init__(self):
        self.calls = []

    def dump_traceback_later(self, seconds, repeat=False, file=None, exit=False):
        assert repeat is False and exit is True and file is not None
        self.calls.append(("arm", round(seconds, 6)))

    def cancel_dump_traceback_later(self):
        self.calls.append(("cancel",))


def copy_session_on_fake(tmp_path):
    backend = fake.FakeHysys()
    copy = tmp_path / "work" / "base.hsc"
    copy.parent.mkdir(parents=True)
    copy.write_bytes(b"SYNTHETIC copy")
    backend.add_case(str(copy))
    log = tmp_path / "work" / "session_log.jsonl"
    seen = []
    watch = rs.Watchdog(tmp_path / "work" / rs.WATCHDOG_FILE, handler=Handler())
    session = rs.copy_session(
        copy, pb.sha256_file(copy), log, on_pid=seen.append, watchdog=watch,
        processes=backend.table, dispatch=backend.dispatch, sleep=backend.clock.sleep,
        clock=backend.clock, timer=backend.clock.timer, poll_s=1.0,
    )
    return backend, copy, session, log, seen, watch


def records(log):
    return [(e["event"], e.get("pid")) for e in rs.session_log_events(log) if e.get("event") in KEPT]


def restarts_in_summary(events):
    use = {
        u["what"]: u["use"]
        for u in rs.use_beside_limits(
            rows=[], budget=None, wall_s=0.0, deadline_min=60.0, session_events=events,
            restart_limit=12, a4=None, a4_caps=None, backbone_runs=None, calls_per_run=None,
        )
    }
    return use["HYSYS restarts of this invocation"], use["most HYSYS restarts in a row"]


def has_recycle() -> bool:
    from sketch2sim.optim.hysys import HysysSession

    return callable(getattr(HysysSession, "recycle", None))


def test_the_copy_session_is_hysys_session_but_for_start_and_open_so_e1_reaches_the_count_and_recycle(
    tmp_path, monkeypatch
):
    from sketch2sim.optim.hysys import HysysSession, SessionError

    backend, copy, session, log, seen, watch = copy_session_on_fake(tmp_path)
    cls = type(session)
    assert cls.__bases__ == (HysysSession,)
    assert {k for k in vars(cls) if not (k.startswith("__") and k.endswith("__"))} == {"start", "open"}
    assert not {"__getattr__", "__getattribute__", "__setattr__", "__slots__"} & set(vars(cls))
    for name in ("opens_since_start", "recycle"):
        assert name not in vars(cls)
        if hasattr(HysysSession, name):
            assert getattr(cls, name) is getattr(HysysSession, name)

    def recycle(self):
        if self.own_pid is None:
            return False
        self._end_own_process(quit_first=True, event="recycle", opens=3)
        self.start()
        return True

    monkeypatch.setattr(HysysSession, "recycle", recycle, raising=False)
    bound = session.start_timeout_s + session.pid_wait_s + rs.WATCH_START_MARGIN_S
    session.start()
    try:
        first = session.own_pid
        for _ in range(3):
            session.open(copy)
        assert getattr(session, "recycle", None) is not None
        assert session.recycle() is True
        second = session.own_pid
        assert isinstance(second, int) and second != first and session.case is None
        assert watch.handler.calls == [("arm", bound), ("cancel",)] * 2
        assert seen == [first, second]
        session.open(copy)
        copy.write_bytes(b"SYNTHETIC copy, changed")
        with pytest.raises(SessionError, match="changed before its open"):
            session.open(copy)
    finally:
        session.quit()
    assert records(log) == [
        ("start", first), ("open", None), ("open", None), ("open", None),
        ("recycle", first), ("start", second), ("open", None), ("exit", second),
    ]
    assert restarts_in_summary(rs.session_log_events(log)) == (0, 0)


def test_the_summary_counts_g1_s_restarts_alone_never_a_recycle():
    events = [
        {"event": "start", "pid": 30004},
        {"event": "open"},
        {"event": "recycle", "pid": 30004, "quit": True, "killed": False, "opens": 25},
        {"event": "start", "pid": 30008},
        {"event": "open"},
        {"event": "restart", "pid": 30008, "quit": True, "killed": False, "count": 1},
        {"event": "start", "pid": 30012},
        {"event": "open"},
        {"event": "recycle", "pid": 30012, "quit": True, "killed": False, "opens": 25},
        {"event": "start", "pid": 30016},
        {"event": "exit", "pid": 30016, "quit": True, "killed": False},
    ]
    assert restarts_in_summary(events) == (1, 1)
    assert restarts_in_summary([e for e in events if e["event"] != "restart"]) == (0, 0)


@pytest.mark.skipif(not has_recycle(), reason="A-S3's recycle() (its held session part) is not on this tree")
def test_the_session_s_own_recycle_through_the_launcher_s_copy_session(tmp_path):
    from sketch2sim.optim.hysys import SessionError
    from sketch2sim.optim.hysys.processes import census

    backend, copy, session, log, seen, watch = copy_session_on_fake(tmp_path)
    found = census(backend.table)
    before = frozenset(found.running | found.unreadable)
    bound = session.start_timeout_s + session.pid_wait_s + rs.WATCH_START_MARGIN_S
    session.start()
    try:
        first = session.own_pid
        assert session.opens_since_start == 0
        for n in (1, 2, 3):
            session.open(copy)
            assert session.opens_since_start == n
        assert session.recycle() is True
        second = session.own_pid
        assert isinstance(second, int) and second != first
        assert first not in backend.table.listed()
        assert session.opens_since_start == 0 and session.case is None
        assert watch.handler.calls == [("arm", bound), ("cancel",)] * 2
        assert seen == [first, second]
        session.open(copy)
        assert session.opens_since_start == 1
        copy.write_bytes(b"SYNTHETIC copy, changed")
        with pytest.raises(SessionError, match="changed before its open"):
            session.open(copy)
        assert session.opens_since_start == 1
        backend.table.kill(second, backend.table.processes[second].started)
        logged = len(rs.session_log_events(log))
        assert session.recycle() is False
        assert len(rs.session_log_events(log)) == logged
        assert seen == [first, second] and len(watch.handler.calls) == 4
    finally:
        session.quit()
    assert [r for r in records(log) if r[0] != "open"] == [
        ("start", first), ("recycle", first), ("start", second), ("exit", second),
    ]
    assert restarts_in_summary(rs.session_log_events(log)) == (0, 0)
    assert rs.left_behind(backend.table, before, [session]) == []
