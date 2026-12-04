"""The launcher's side of the planned HYSYS restart, the "recycle" (A-S1's proposal at
a202393; A-S3's names at 1bff9c4, point 3; A-S2's four changes at 0040176). HELD on the
local branch sprint/a-s1-recycle-held: it is pushed only after the advising session's line
that the check on HYSYS has passed.

The launcher needs no code for it. Its session is ``copy_session``'s ``CopySession``, a
direct subclass of ``HysysSession`` that overrides ``start`` (the watchdog's start bound)
and ``open`` (the working copy's guard) and nothing else. E1 holds that object itself: the
search's E1 and F1's both come from ``start`` and ``build`` in ``run_search.run``. So the
session's reopen count ``opens_since_start`` and its ``recycle()`` reach E1 as
``HysysSession`` defines them. A recycle's ``self.start()`` runs under the watchdog's start
bound. The new process id in its next record ``start`` reaches ``on_pid``, which writes it
into the marker. The summary counts the records ``restart`` (G1's restarts) and never a
``recycle``.

Fake HYSYS only (``tests/optim/fake_hysys.py``); the autouse guard refuses a real start.
The test of the session's own ``recycle()`` runs only on a tree that holds A-S3's session
part; the others run on every tree.
"""

from __future__ import annotations

import pytest

from sketch2sim.optim import plain_base as pb

from . import a_s1_helpers as h
from . import fake_hysys as fake
from .fake_hysys import no_real_hysys  # noqa: F401  (the autouse guard)

rs = h.launcher()  # skips where the tree has no A-S2's cost_engine.py (D3), as test_run_search.py

KEPT = ("start", "open", "recycle", "restart", "exit")
"""The session log's records that these tests compare (``ended_listed`` and the like left out)."""


class Handler:
    """``faulthandler``'s two calls, recorded (no real timer)."""

    def __init__(self):
        self.calls = []

    def dump_traceback_later(self, seconds, repeat=False, file=None, exit=False):
        assert repeat is False and exit is True and file is not None
        self.calls.append(("arm", round(seconds, 6)))

    def cancel_dump_traceback_later(self):
        self.calls.append(("cancel",))


def copy_session_on_fake(tmp_path):
    """The launcher's session over a fake HYSYS that holds the working copy, with the
    session's log, a recorded watchdog and each start's id handed on as the launcher hands
    it to the marker: (backend, copy, session, log, seen, watch)."""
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
    """The summary's two restart lines (``paper_summary.json``) over these session events."""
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
    # a direct subclass with no proxy: every member but start and open is HysysSession's own
    assert cls.__bases__ == (HysysSession,)
    assert {k for k in vars(cls) if not (k.startswith("__") and k.endswith("__"))} == {"start", "open"}
    assert not {"__getattr__", "__getattribute__", "__setattr__", "__slots__"} & set(vars(cls))
    for name in ("opens_since_start", "recycle"):
        assert name not in vars(cls)
        if hasattr(HysysSession, name):  # a tree with A-S3's session part
            assert getattr(cls, name) is getattr(HysysSession, name)

    def recycle(self):
        """A stand-in of the agreed shape (1bff9c4, point 3): the own process ended as
        restart() ends it, under the record recycle, then self.start()."""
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
            session.open(copy)  # each one reaches HysysSession.open, which writes "open"
        assert getattr(session, "recycle", None) is not None  # E1's one read of it
        assert session.recycle() is True
        second = session.own_pid
        assert isinstance(second, int) and second != first and session.case is None
        # the recycle's start ran under the watchdog's start bound, and its id was handed on
        assert watch.handler.calls == [("arm", bound), ("cancel",)] * 2
        assert seen == [first, second]
        session.open(copy)  # E1's reopen after it passes the working copy's guard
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
    # G1's restart between two recycles: one restart, the most in a row 1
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
    before = frozenset(found.running | found.unreadable)  # as the launcher takes it
    bound = session.start_timeout_s + session.pid_wait_s + rs.WATCH_START_MARGIN_S
    session.start()
    try:
        first = session.own_pid
        assert session.opens_since_start == 0
        for n in (1, 2, 3):
            session.open(copy)
            assert session.opens_since_start == n  # the copy session's opens are counted
        assert session.recycle() is True
        second = session.own_pid
        assert isinstance(second, int) and second != first
        assert first not in backend.table.listed()  # the old process is ended
        assert session.opens_since_start == 0 and session.case is None
        assert watch.handler.calls == [("arm", bound), ("cancel",)] * 2  # its start, bounded
        assert seen == [first, second]  # the marker gets the new id from its record start
        session.open(copy)  # E1's reopen after it passes the working copy's guard
        assert session.opens_since_start == 1
        copy.write_bytes(b"SYNTHETIC copy, changed")
        with pytest.raises(SessionError, match="changed before its open"):
            session.open(copy)
        assert session.opens_since_start == 1  # an open the guard refused is not counted
        # a dead own process is never recycled: nothing ended, nothing started, no record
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
    assert rs.left_behind(backend.table, before, [session]) == []  # nothing left behind
