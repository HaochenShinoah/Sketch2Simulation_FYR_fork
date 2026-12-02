"""Stand-in tests of probe 33 (stream B-S1, section H5 of its note):
``tools/hysys_probes/hysys_b_s1_probe33.py``.

The probe's parts run against a small structural stand-in written here (:class:`Case`):
a main flowsheet with one column (its tray section, its flowsheet's copies of the feeds
and products), a unit with one ``FeedStream`` fed by the column's distillate, streams that
read known once their state is written or a unit calculates it, and tees that solve by a
rule each test sets: a tee with one outlet solves as left, only after its split (1.0,), or
never. ``DeleteFeedStream`` takes the exported stream out of the main flowsheet too, or
(a test's rule) leaves it. The session is a stand-in too (:class:`Session`): its hold and
release are the solver's ``CanSolve``, as ``HysysSession``'s. Every name and number is
made up, and no id names a role.

The tests show the three parts in order: the form the fork's template builds, read back;
the structure step of ``reflux_fold`` made under the hold, its lines logged, whether
``DeleteFeedStream`` alone took the stream out; the tee with one outlet judged on a known
feed, and the split (1.0,) written with the solver free only when the tee did not solve as
left. A failed call ends its part; a fold that leaves the tee with two outlets skips part
``tee``; the template's renames that fail are recorded and the fold takes the name read
back. And the light gate holds as in probe 32: refusals before HYSYS starts, the marker
made and removed, the protected cases hashed, only a copy of the case opened and closed
without a save, a quit that failed keeping the marker. No test starts HYSYS
(``fake_hysys.no_real_hysys``).
"""

from __future__ import annotations

import hashlib
import importlib.util
import json
import sys
from collections.abc import Callable
from contextlib import contextmanager
from dataclasses import dataclass
from pathlib import Path
from types import SimpleNamespace
from typing import Any

import pytest

from sketch2sim.optim.hysys import SessionTimeout
from sketch2sim.optim.hysys.session import SessionError, StartRefused
from sketch2sim.optim.spec_loop import __main__ as command
from sketch2sim.optim.spec_loop import reflux_fold

from .fake_hysys import (
    E_FAIL,
    RPC_S_CALL_FAILED,
    FakeComError,
    hysys_error,
    no_real_hysys,  # noqa: F401 - the autouse guard
)
from .fake_spec_flowsheet import FakeSpecFlowsheet
from .standin_fork_build import FakeClock, ManualTimers

ROOT = Path(__file__).resolve().parents[2]
SCRIPT = ROOT / "tools" / "hysys_probes" / "hysys_b_s1_probe33.py"
COLUMN = "Q1"
DISTILLATE = "W3"
NEXT_UNIT = "U2"
FEED_IN = "W1"
NEXT_OUT = "W4"
TRAY = "Main Tower"
FEED_IN_STAGE = 12
COMPONENTS = ["Ca", "Cb", "Cc"]
FOLDER = "new_probe33_t1"
UNKNOWN = -32767.0
KNOWN = ("Temperature", "Pressure", "MolarFlow")


@pytest.fixture(scope="module")
def probe():
    spec = importlib.util.spec_from_file_location("_b_s1_probe33", SCRIPT)
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    try:
        spec.loader.exec_module(module)
        yield module
    finally:
        sys.modules.pop(spec.name, None)


def _sha(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def _refused() -> FakeComError:
    return hysys_error(E_FAIL)


# -- the structural stand-in -------------------------------------------------------------


class _Names:
    def __init__(self, names: list[str]) -> None:
        self.Names = tuple(names)


class _Variable:
    def __init__(self, stream: Stream, member: str) -> None:
        self._stream, self._member = stream, member

    def SetValue(self, value: float, unit: str) -> None:  # noqa: N802
        self._stream.case.check("SetValue")
        self._stream.written[self._member] = float(value)
        self._stream.case.changed()

    def GetValue(self, unit: str) -> float:  # noqa: N802
        value = self._stream.value(self._member)
        return UNKNOWN if value is None else value

    @property
    def IsKnown(self) -> bool:  # noqa: N802
        return self._stream.value(self._member) is not None


class _Fractions:
    def __init__(self, stream: Stream) -> None:
        self._stream = stream

    def SetValues(self, values: list[float], unit: str) -> None:  # noqa: N802
        self._stream.case.check("SetValues")
        self._stream.fractions = [float(v) for v in values]
        self._stream.case.changed()


class Stream:
    """A main-flowsheet stream: known once its temperature, pressure, molar flow and
    fractions are written, or once a unit calculated it."""

    def __init__(self, case: Case, name: str) -> None:
        self.case, self._name = case, name
        self.written: dict[str, float] = {}
        self.fractions: list[float] | None = None
        self.calculated: dict[str, float] | None = None

    def _get_name(self) -> str:
        return self._name

    def _put_name(self, value: str) -> None:
        if self.case.rules.get("stream_name") == "stuck":
            raise _refused()
        self.case.rename(self, value)

    name = property(_get_name, _put_name)
    Name = property(_get_name, _put_name)

    @property
    def Temperature(self) -> _Variable:  # noqa: N802
        return _Variable(self, "Temperature")

    @property
    def Pressure(self) -> _Variable:  # noqa: N802
        return _Variable(self, "Pressure")

    @property
    def MolarFlow(self) -> _Variable:  # noqa: N802
        return _Variable(self, "MolarFlow")

    @property
    def ComponentMolarFraction(self) -> _Fractions:  # noqa: N802
        return _Fractions(self)

    def value(self, member: str) -> float | None:
        if all(m in self.written for m in KNOWN) and self.fractions is not None:
            return self.written[member]
        if self.calculated is not None:
            return self.calculated[member]
        return None


class Copy:
    """The column flowsheet's copy of a feed (``stage``) or a product (``stage`` None),
    tied to its exported main-flowsheet stream."""

    def __init__(self, case: Case, name: str, stage: int | None, main: Stream) -> None:
        self.case, self._name, self.stage, self.main = case, name, stage, main

    def _get_name(self) -> str:
        return self._name

    def _put_name(self, value: str) -> None:
        if self.case.rules.get("copy_name") == "stuck":
            raise _refused()
        self._name = value

    name = property(_get_name, _put_name)
    Name = property(_get_name, _put_name)


class Unit:
    """A unit with one ``FeedStream`` and its products."""

    def __init__(self, case: Case, name: str) -> None:
        self.case, self.unit_name = case, name
        self.feed: Stream | None = None
        self.products: list[Stream] = []

    def _get_feed(self) -> Stream | None:
        return self.feed

    def _put_feed(self, stream: Stream) -> None:
        self.case.check("FeedStream")
        if stream not in self.case.streams.values():
            raise _refused()
        self.case.detach(stream, feeds=True)
        self.feed = stream
        self.case.changed()

    FeedStream = property(_get_feed, _put_feed)

    @property
    def AttachedFeeds(self) -> _Names:  # noqa: N802
        return _Names([] if self.feed is None else [self.feed.name])

    @property
    def AttachedProducts(self) -> _Names:  # noqa: N802
        return _Names([s.name for s in self.products])


class _Products:
    def __init__(self, tee: Tee) -> None:
        self._tee = tee

    def Add(self, stream: Stream) -> None:  # noqa: N802
        case = self._tee.case
        case.check("Products.Add")
        if stream not in case.streams.values():
            raise _refused()
        case.detach(stream, feeds=False)
        self._tee.products.append(stream)
        case.changed()


class Tee(Unit):
    def __init__(self, case: Case, name: str) -> None:
        super().__init__(case, name)
        self.split: tuple[float, ...] | None = None

    @property
    def Products(self) -> _Products:  # noqa: N802
        return _Products(self)

    def _get_split(self) -> tuple[float, ...]:
        if self.split is None:
            return tuple([UNKNOWN] * max(1, len(self.products)))
        return self.split

    def _put_split(self, value: tuple[float, ...]) -> None:
        self.case.check("SplitsValue")
        self.case.events.append(("SplitsValue", self.case.held))
        self.split = tuple(float(v) for v in value)
        self.case.changed()

    SplitsValue = property(_get_split, _put_split)


class _Items:
    def __init__(self, items: dict[str, Any]) -> None:
        self._items = items

    def Item(self, name: str) -> Any:  # noqa: N802
        if name not in self._items:
            raise _refused()
        return self._items[name]


class _Copies:
    def __init__(self, case: Case, *, feeds_only: bool) -> None:
        self._case, self._feeds_only = case, feeds_only

    def _listed(self) -> list[Copy]:
        return [
            c for c in self._case.copies if c.stage is not None or not self._feeds_only
        ]

    def Item(self, name: str) -> Copy:  # noqa: N802
        for copy in self._listed():
            if copy.name == name:
                return copy
        raise _refused()

    @property
    def Names(self) -> tuple[str, ...]:  # noqa: N802
        return tuple(c.name for c in self._listed())


class TraySection:
    def __init__(self, case: Case) -> None:
        self.case = case

    def AddFeedStream(self, name: str, stage: int, flag: bool) -> None:  # noqa: N802
        case = self.case
        case.check("AddFeedStream")
        if case.rules.get("add_feed") == "fails":
            raise _refused()
        main = case.add_stream(name)
        case.copies.append(Copy(case, name, int(stage), main))
        case.changed()

    def DeleteFeedStream(self, copy: Copy) -> None:  # noqa: N802
        case = self.case
        case.check("DeleteFeedStream")
        case.events.append(("DeleteFeedStream", case.held))
        if case.rules.get("delete") == "session_error":
            raise SessionError("a stand-in deadline in DeleteFeedStream")
        if copy not in case.copies or copy.stage is None:
            raise _refused()
        case.copies.remove(copy)
        if case.rules.get("delete_removes_main", True):
            case.remove(copy.main)
        case.changed()

    @property
    def FeedStages(self) -> _Names:  # noqa: N802
        stages = sorted({c.stage for c in self.case.copies if c.stage is not None})
        return _Names([f"{stage}__{TRAY}" for stage in stages])


class ColumnFlowsheet:
    def __init__(self, case: Case) -> None:
        self.case = case
        self.tray = TraySection(case)

    @property
    def Operations(self) -> _Items:  # noqa: N802
        return _Items({TRAY: self.tray})

    @property
    def FeedStreams(self) -> _Copies:  # noqa: N802
        return _Copies(self.case, feeds_only=True)

    @property
    def MaterialStreams(self) -> _Copies:  # noqa: N802
        return _Copies(self.case, feeds_only=False)

    @property
    def CfsConverged(self) -> bool:  # noqa: N802
        return False


class Column:
    def __init__(self, case: Case) -> None:
        self.case = case
        self.flowsheet = ColumnFlowsheet(case)

    @property
    def ColumnFlowsheet(self) -> ColumnFlowsheet:  # noqa: N802
        return self.flowsheet

    @property
    def AttachedFeeds(self) -> _Names:  # noqa: N802
        return _Names(
            [
                c.main.name
                for c in self.case.copies
                if c.stage is not None and c.main in self.case.streams.values()
            ]
        )


class _Operations:
    def __init__(self, case: Case) -> None:
        self._case = case

    def Item(self, name: str) -> Any:  # noqa: N802
        if name not in self._case.ops:
            raise _refused()
        return self._case.ops[name]

    def Add(self, name: str, type_name: str) -> Tee:  # noqa: N802
        self._case.check("Operations.Add")
        if type_name != "teeop" or name in self._case.ops:
            raise _refused()
        tee = self._case.ops[name] = Tee(self._case, name)
        return tee


class _Streams:
    def __init__(self, case: Case) -> None:
        self._case = case

    def Item(self, name: str) -> Stream:  # noqa: N802
        if name not in self._case.streams:
            raise _refused()
        return self._case.streams[name]

    def Add(self, name: str) -> Stream:  # noqa: N802
        self._case.check("MaterialStreams.Add")
        return self._case.add_stream(name)

    def Remove(self, name: str) -> None:  # noqa: N802
        case = self._case
        case.check("MaterialStreams.Remove")
        case.events.append(("MaterialStreams.Remove", case.held))
        if name not in case.streams or case.rules.get("remove") == "fails":
            raise _refused()
        case.remove(case.streams[name])
        case.changed()

    @property
    def Names(self) -> tuple[str, ...]:  # noqa: N802
        return tuple(self._case.streams)


class Flowsheet:
    def __init__(self, case: Case) -> None:
        self.Operations = _Operations(case)
        self.MaterialStreams = _Streams(case)


class Solver:
    """``CanSolve`` and ``IsSolving``; the holds and the releases are counted, so that a
    test's rule can fail the n-th of them or keep the solve going from the n-th release
    on."""

    def __init__(self, case: Case) -> None:
        self._case = case
        self.holds = self.releases = 0

    def _get(self) -> bool:
        self._case.check("CanSolve")
        if self._case.rules.get("can_solve_reads") == "held":
            return False
        return not self._case.held

    def _put(self, value: bool) -> None:
        case = self._case
        case.check("CanSolve")
        if value:
            self.releases += 1
            if case.rules.get("release_fails_at") == self.releases:
                raise _refused()
        else:
            self.holds += 1
            if case.rules.get("hold_fails_at") == self.holds:
                raise _refused()
        case.held = not value
        case.changed()

    CanSolve = property(_get, _put)

    @property
    def IsSolving(self) -> bool:  # noqa: N802
        self._case.check("IsSolving")
        stuck = self._case.rules.get("stuck_from_release")
        return stuck is not None and self.releases >= stuck


class Case:
    """The case: ``W1`` feeds the column on stage 12; the column's distillate ``W3``
    feeds the unit ``U2``, whose product is ``W4``. Rules: ``one_outlet`` (``as_left``,
    ``split_one`` or ``never``), ``delete_removes_main`` (True), ``copy_name`` (``manual``,
    ``follows``: renaming a main stream renames its copy, or ``stuck``), ``stream_name``
    (``stuck``), ``add_feed`` (``fails``), ``delete`` (``session_error``), ``remove``
    (``fails``), ``gone_at`` (a call after which HYSYS is gone), ``killed_at`` (the same,
    by the session's deadline, which then raises), ``hold_fails_at`` and
    ``release_fails_at`` (the n-th), ``stuck_from_release`` (``IsSolving`` reads true from
    the n-th release on), ``can_solve_reads`` (``held``)."""

    def __init__(self, **rules: Any) -> None:
        self.rules = rules
        self.held = False
        self.gone = self.killed = False
        self.streams: dict[str, Stream] = {}
        self.ops: dict[str, Any] = {}
        self.copies: list[Copy] = []
        self.events: list[tuple[str, bool]] = []
        self.Solver = Solver(self)
        self.Flowsheet = Flowsheet(self)
        feed = self.add_stream(FEED_IN)
        self.copies.append(Copy(self, FEED_IN, FEED_IN_STAGE, feed))
        distillate = self.add_stream(DISTILLATE)
        self.copies.append(Copy(self, DISTILLATE, None, distillate))
        self.ops[COLUMN] = Column(self)
        unit = self.ops[NEXT_UNIT] = Unit(self, NEXT_UNIT)
        unit.feed = distillate
        unit.products = [self.add_stream(NEXT_OUT)]

    def check(self, call: str) -> None:
        if self.gone:
            raise FakeComError(RPC_S_CALL_FAILED, "The remote procedure call failed.")
        if call in (self.rules.get("gone_at"), self.rules.get("killed_at")):
            self.gone = True
            self.killed = self.rules.get("killed_at") == call
            raise FakeComError(RPC_S_CALL_FAILED, "The remote procedure call failed.")

    def add_stream(self, name: str) -> Stream:
        if name in self.streams:
            raise _refused()
        stream = self.streams[name] = Stream(self, name)
        return stream

    def rename(self, stream: Stream, name: str) -> None:
        if name in self.streams:
            raise _refused()
        old = stream._name
        self.streams = {
            (name if key == old else key): value for key, value in self.streams.items()
        }
        stream._name = name
        if self.rules.get("copy_name") == "follows":
            for copy in self.copies:
                if copy.main is stream:
                    copy._name = name

    def detach(self, stream: Stream, *, feeds: bool) -> None:
        for op in self.ops.values():
            if not isinstance(op, Unit):
                continue
            if feeds and op.feed is stream:
                op.feed = None
            if not feeds and stream in op.products:
                op.products.remove(stream)

    def remove(self, stream: Stream) -> None:
        self.streams.pop(stream.name, None)
        self.detach(stream, feeds=True)
        self.detach(stream, feeds=False)

    def changed(self) -> None:
        """The solve: with the solver free, each tee whose feed is known calculates its
        outlets by its split, or (one outlet) by the case's rule."""
        if self.held:
            return
        rule = self.rules.get("one_outlet", "as_left")
        for op in self.ops.values():
            if not isinstance(op, Tee):
                continue
            for stream in op.products:
                stream.calculated = None
            feed = op.feed
            if feed is None or any(feed.value(m) is None for m in KNOWN):
                continue
            if len(op.products) == 1:
                fractions: tuple[float, ...] | None = (1.0,)
                solves = rule == "as_left" or (
                    rule == "split_one" and op.split == (1.0,)
                )
            else:
                fractions = op.split
                solves = fractions is not None and len(fractions) == len(op.products)
            if not solves or fractions is None:
                continue
            for stream, share in zip(op.products, fractions):
                stream.calculated = {
                    "Temperature": feed.value("Temperature"),
                    "Pressure": feed.value("Pressure"),
                    "MolarFlow": feed.value("MolarFlow") * share,
                }


class Session:
    """``HysysSession``'s members that the probe uses; its hold and release are the
    solver's ``CanSolve``, as the session's."""

    def __init__(
        self,
        case: Case,
        *,
        start_error: BaseException | None = None,
        quit_error: BaseException | None = None,
        on_open: Callable[[], None] | None = None,
        clock: FakeClock | None = None,
        start_s: float = 0.0,
    ) -> None:
        self._case = case
        self.clock, self.start_s = clock, start_s
        self.case: Case | None = None
        self.held = False
        self.start_timeout_s = 60.0
        self.own_pid: int | None = None
        self.own_started: int | None = None
        self.start_error, self.quit_error, self.on_open = (
            start_error,
            quit_error,
            on_open,
        )
        self.opened: list[Path] = []
        self.deadlines: list[float] = []
        self.closed = self.quits = 0

    def start(self) -> None:
        if self.clock is not None:
            self.clock.sleep(self.start_s)
        if self.start_error is not None:
            raise self.start_error
        self.own_pid, self.own_started = 4242, 1_700_000_000

    def open(self, path: Path) -> Case:
        self.opened.append(Path(path))
        if self.on_open is not None:
            self.on_open()
        self.case = self._case
        return self.case

    def close(self) -> None:
        self.closed += 1
        self.case = None

    def quit(self) -> None:
        self.quits += 1
        if self.quit_error is not None:
            raise self.quit_error

    def hold(self) -> None:
        self.case.Solver.CanSolve = False
        self.held = True

    def release(self) -> None:
        self.case.Solver.CanSolve = True
        self.held = False

    @contextmanager
    def deadline(self, seconds: float):
        """As the session's: a block whose process the deadline killed ends in
        ``SessionTimeout``, and the session holds no case then."""
        self.deadlines.append(seconds)
        yield
        if self._case.killed:
            self.case, self.held = None, False
            raise SessionTimeout(f"a stand-in deadline of {seconds} s ended the block")


# -- the parts on the stand-in -----------------------------------------------------------


def _measure(probe, case: Case) -> tuple[dict, Any, list, Session]:
    session = Session(case)
    session.open(Path("a-made-up-copy.hsc"))
    clock = FakeClock()
    logged: list[tuple[str, dict]] = []
    rec = probe.Recorder(
        lambda event, record: logged.append((event, dict(record))), clock=clock
    )
    args = SimpleNamespace(column=COLUMN, distillate=DISTILLATE, next_unit=NEXT_UNIT)
    found: dict[str, Any] = {}
    probe.measure(
        rec,
        session,
        args,
        [1.0 / len(COMPONENTS)] * len(COMPONENTS),
        found,
        clock=clock,
        sleep=clock.sleep,
    )
    return found, rec, logged, session


def _calls(rec, part: str) -> list[str]:
    return [c["call"] for c in rec.calls if c["part"] == part]


def test_the_build_reads_back_the_form_the_template_makes(probe):
    found, rec, _, _ = _measure(probe, Case())
    build = found["build"]
    assert build["complete"] and build["built"] is True
    assert all(step["ok"] for step in build["steps"])
    assert build["names"] == {
        "column": COLUMN,
        "returned": probe.RETURNED,
        "tray_section": TRAY,
        "tee": probe.TEE,
        "onward": [probe.ONWARD],
    }
    assert build["renamed"] == "name" and build["renamed_copy"] == "name"
    under = build["under_hold"]
    assert under["tee_feeds"] == [DISTILLATE]
    assert under["tee_outlets"] == [probe.ONWARD, probe.RETURNED]
    assert under["next_unit_feeds"] == [probe.ONWARD]
    assert under["column_feeds"] == [FEED_IN, probe.RETURNED]
    assert under["feed_stages"] == [f"1__{TRAY}", f"{FEED_IN_STAGE}__{TRAY}"]
    assert under["returned_feed_found"] is True
    assert all(build["checks"].values())
    calls = _calls(rec, "build")
    order = [
        f"Operations.Add({probe.TEE!r}, 'teeop')",
        f"MaterialStreams.Add({probe.ONWARD!r})",
        f"{NEXT_UNIT}.FeedStream put {probe.ONWARD!r}",
        f"{probe.TEE}.FeedStream put {DISTILLATE!r}",
        f"{probe.TEE}.Products.Add({probe.ONWARD!r})",
        f"{COLUMN}/{TRAY}.AddFeedStream({probe.TMP!r}, 1, False)",
        f"MaterialStreams.Item({probe.TMP!r})",
        f"{probe.TEE}.Products.Add({probe.TMP!r})",
        f"exported stream.name put {probe.RETURNED!r}",
        f"column_flowsheet.MaterialStreams.Item({probe.TMP!r})",
        f"column flowsheet's copy.name put {probe.RETURNED!r}",
    ]
    assert [calls.index(c) for c in order] == sorted(calls.index(c) for c in order)
    assert calls[0] == "hold" and "release" in calls


def test_the_fold_makes_the_structure_step_under_the_hold_and_reads_back(probe):
    case = Case()
    found, _, logged, _ = _measure(probe, case)
    fold = found["fold"]
    assert [line["call"]["member"] for line in fold["lines"]] == [
        "DeleteFeedStream",
        "MaterialStreams.Remove",
    ]
    first, second = fold["lines"]
    assert first["made"] and first["ok"]
    assert first["read_back"]["attached_feeds"] == [FEED_IN]
    assert first["read_back"]["feed_stages"] == [f"{FEED_IN_STAGE}__{TRAY}"]
    assert second["made"] is False and second["ok"]
    assert second["note"] == reflux_fold.GONE_BEFORE
    assert second["read_back"]["tee_outlets"] == [probe.ONWARD]
    assert fold["structure_ok"] is True and fold["delete_removes_stream"] is True
    assert fold["folded"] is True and all(fold["checks"].values())
    assert [e for e, _ in logged].count("fold_structure") == 2
    assert ("DeleteFeedStream", True) in case.events
    assert fold["release"]["released"] and fold["release"]["settle"]["idle"]


def test_a_delete_that_leaves_the_stream_has_the_removal_made(probe):
    case = Case(delete_removes_main=False)
    found, _, _, _ = _measure(probe, case)
    fold = found["fold"]
    second = fold["lines"][1]
    assert second["made"] is True and second["ok"] and "note" not in second
    assert fold["delete_removes_stream"] is False and fold["structure_ok"] is True
    assert ("MaterialStreams.Remove", True) in case.events
    assert fold["folded"] is True


def test_a_tee_with_one_outlet_that_solves_as_left(probe):
    case = Case(one_outlet="as_left")
    found, rec, _, _ = _measure(probe, case)
    tee = found["tee"]
    assert tee["complete"] and tee["solves_as_left"] is True
    assert tee["form"] == "as_left" and tee["solves_after_split"] is None
    state = tee["as_left"]["streams"]
    assert state[probe.ONWARD]["molar_flow"] == state[probe.FEED]["molar_flow"] == 100.0
    assert not any("SplitsValue put" in c for c in _calls(rec, "tee"))
    assert not any(event == "SplitsValue" for event, _ in case.events)


def test_a_tee_with_one_outlet_that_solves_only_after_the_split(probe):
    case = Case(one_outlet="split_one")
    found, rec, _, _ = _measure(probe, case)
    tee = found["tee"]
    assert tee["solves_as_left"] is False and tee["solves_after_split"] is True
    assert tee["form"] == "split_one"
    assert tee["as_left"]["tee_split"] == [UNKNOWN]
    assert tee["split_one"]["put"] is True
    assert tee["split_one"]["state"]["tee_split"] == [1.0]
    # the split is written with the solver free, as the door writes one (F1)
    assert ("SplitsValue", False) in case.events
    assert any("SplitsValue put (1.0,)" in c for c in _calls(rec, "tee"))


def test_a_tee_with_one_outlet_that_never_solves(probe):
    found, _, _, _ = _measure(probe, Case(one_outlet="never"))
    tee = found["tee"]
    assert tee["solves_as_left"] is False and tee["solves_after_split"] is False
    assert tee["form"] is None and tee["complete"]


def test_the_feed_of_part_tee_is_written_as_the_door_writes_a_stream(probe):
    case = Case()
    found, rec, _, _ = _measure(probe, case)
    calls = _calls(rec, "tee")
    assert calls[0] == "hold"
    for member, (value, unit) in probe.FEED_STATE.items():
        assert f"{probe.FEED}.{member}.SetValue({value}, {unit!r})" in calls
    assert case.streams[probe.FEED].fractions == [1.0 / 3] * 3
    assert found["tee"]["as_left"]["tee_feeds"] == [probe.FEED]


def test_a_failed_build_call_ends_the_build_and_nothing_is_folded(probe):
    found, rec, _, session = _measure(probe, Case(add_feed="fails"))
    build = found["build"]
    assert (
        build["failed_at"] == f"{COLUMN}/{TRAY}.AddFeedStream({probe.TMP!r}, 1, False)"
    )
    assert build["built"] is False and "names" not in build
    assert build["release"]["released"] is True and session.case.held is False
    assert "fold" not in found and "tee" not in found
    assert not any(c["part"] == "fold" for c in rec.calls)


def test_a_copy_that_keeps_its_first_name_stops_the_step_at_its_argument(probe):
    found, _, _, _ = _measure(probe, Case(copy_name="stuck"))
    build = found["build"]
    assert build["renamed"] == "name" and build["renamed_copy"] is None
    assert build["checks"]["returned_found_by_feed_streams_item"] is False
    assert build["built"] is False
    fold = found["fold"]
    assert len(fold["lines"]) == 1
    assert fold["lines"][0]["made"] is False and fold["lines"][0]["error"]
    assert fold["structure_ok"] is False and fold["delete_removes_stream"] is None
    assert found["tee"] == {
        "reached": False,
        "why": "the tee does not read one outlet after the fold",
    }


def test_a_copy_renamed_with_its_stream_is_recorded_and_the_fold_goes_on(probe):
    found, rec, _, _ = _measure(probe, Case(copy_name="follows"))
    build = found["build"]
    item = f"column_flowsheet.MaterialStreams.Item({probe.TMP!r})"
    assert [c["ok"] for c in rec.calls if c["call"] == item] == [False]
    assert build["renamed_copy"] is None and build["built"] is True
    assert found["fold"]["structure_ok"] is True


def test_a_rename_that_fails_folds_by_the_name_read_back(probe):
    found, _, _, _ = _measure(probe, Case(stream_name="stuck", copy_name="stuck"))
    build = found["build"]
    assert build["renamed"] is None and build["renamed_copy"] is None
    assert build["names"]["returned"] == probe.TMP
    assert build["checks"]["returned_listed_tmp_not"] is False
    assert found["fold"]["structure_ok"] is True
    assert found["fold"]["calls"][1]["args"] == [probe.TMP]


def _shape(value: Any) -> Any:
    """A call's form without its names: the keys, the members, the kinds, the types."""
    if isinstance(value, dict):
        return {key: _shape(item) for key, item in value.items()}
    if isinstance(value, list):
        return [_shape(item) for item in value]
    return type(value).__name__


def test_the_step_is_given_names_of_the_form_a_fold_record_holds(probe, tmp_path):
    # the fold of the fold module's own neutral build: its record's names for the step
    from .test_spec_loop_reflux_fold import record

    _, fork_build, view, topology = record(tmp_path)
    (made,) = reflux_fold.fold_returns(view, topology, fork_build).folds
    found, _, _, _ = _measure(probe, Case())
    names = found["build"]["names"]
    assert _shape(names) == _shape(dict(made.hysys))
    assert names["tray_section"] == made.hysys["tray_section"] == TRAY
    assert len(names["onward"]) == len(made.hysys["onward"]) == 1
    calls = found["fold"]["calls"]
    expected = reflux_fold.structure_calls(SimpleNamespace(folds=(made,)))
    assert _shape(calls) == _shape(expected)
    for got, want in zip(calls, expected):
        assert (got["object_kind"], got["member"], got["access"]) == (
            want["object_kind"],
            want["member"],
            want["access"],
        )
    assert calls[0]["object"] == f"{COLUMN}/{TRAY}"
    assert calls[0]["args"][0]["args"] == [probe.RETURNED]
    assert calls[1]["expect"]["tee_outlets"] == [probe.ONWARD]


# -- the verdicts, read alone ---------------------------------------------------------------

STEP = [{"member": "DeleteFeedStream"}, {"member": "MaterialStreams.Remove"}]
RETURN = "R9"


def _line(
    member: str,
    *,
    made: bool = True,
    ok: bool = True,
    note: str | None = None,
    before: list[str] | None = None,
    error: str | None = None,
) -> dict:
    line = {
        "call": {"member": member},
        "made": made,
        "ok": ok,
        "read_back": {},
        "error": error,
    }
    if note is not None:
        line["note"] = note
    if before is not None:
        line["read_back"]["material_streams_before"] = before
    return line


@pytest.mark.parametrize(
    "second, verdicts",
    [
        # not made: gone before the call, and the read-back as expected
        (
            {"made": False, "note": reflux_fold.GONE_BEFORE, "before": ["W1"]},
            (True, False, True),
        ),
        # not made for GONE_BEFORE, but the read-back not as expected
        (
            {
                "made": False,
                "ok": False,
                "note": reflux_fold.GONE_BEFORE,
                "before": ["W1"],
            },
            (False, False, None),
        ),
        # made: the stream was still listed after DeleteFeedStream
        ({"before": ["W1", RETURN]}, (True, True, False)),
        # the removal failed with the stream still listed
        (
            {"made": False, "ok": False, "before": [RETURN], "error": "refused"},
            (False, True, False),
        ),
        # the streams were not read before the removal
        ({"made": False, "ok": False, "error": "not read"}, (False, None, None)),
    ],
)
def test_the_structure_verdicts(probe, second, verdicts):
    lines = [_line("DeleteFeedStream"), _line("MaterialStreams.Remove", **second)]
    got = probe.structure_verdicts(STEP, lines, RETURN)
    assert (
        got["structure_ok"],
        got["listed_after_delete"],
        got["delete_removes_stream"],
    ) == verdicts


@pytest.mark.parametrize(
    "lines",
    [[], [_line("DeleteFeedStream", made=False, ok=False, error="refused")]],
)
def test_a_step_ended_before_its_second_call_says_nothing_of_the_stream(probe, lines):
    assert probe.structure_verdicts(STEP, lines, RETURN) == {
        "structure_ok": False,
        "listed_after_delete": None,
        "delete_removes_stream": None,
    }


KNOWN_FLOW = {
    "found": True,
    "Temperature": True,
    "Pressure": True,
    "MolarFlow": True,
    "molar_flow": 100.0,
}


@pytest.mark.parametrize(
    "feed, out, solved",
    [
        (KNOWN_FLOW, KNOWN_FLOW, True),
        # the feed not known: the tee is not judged (an unknown flow reads -32767)
        ({**KNOWN_FLOW, "MolarFlow": False, "molar_flow": UNKNOWN}, KNOWN_FLOW, None),
        ({**KNOWN_FLOW, "Temperature": False}, KNOWN_FLOW, None),
        ({**KNOWN_FLOW, "Pressure": None}, KNOWN_FLOW, None),
        ({**KNOWN_FLOW, "molar_flow": None}, KNOWN_FLOW, None),
        ({"found": False}, KNOWN_FLOW, None),
        # the feed known: the outlet unknown, of another flow, or not found
        (KNOWN_FLOW, {**KNOWN_FLOW, "MolarFlow": False, "molar_flow": UNKNOWN}, False),
        (KNOWN_FLOW, {**KNOWN_FLOW, "Pressure": False}, False),
        (KNOWN_FLOW, {**KNOWN_FLOW, "molar_flow": UNKNOWN}, False),
        (KNOWN_FLOW, {**KNOWN_FLOW, "molar_flow": 60.0}, False),
        (KNOWN_FLOW, {**KNOWN_FLOW, "molar_flow": None}, False),
        (KNOWN_FLOW, {"found": False}, False),
    ],
)
def test_the_tee_is_judged_only_on_a_known_feed(probe, feed, out, solved):
    state = {"streams": {probe.FEED: feed, probe.ONWARD: out}}
    assert probe.tee_solved(state) is solved


# -- the parts' guards on the stand-in --------------------------------------------------------


def test_a_removal_that_fails_leaves_the_stream_listed_and_the_tee_unjudged(probe):
    case = Case(delete_removes_main=False, remove="fails")
    found, _, _, _ = _measure(probe, case)
    fold = found["fold"]
    second = fold["lines"][1]
    assert second["made"] is False and second["ok"] is False and second["error"]
    assert fold["listed_after_delete"] is True
    assert fold["delete_removes_stream"] is False and fold["structure_ok"] is False
    assert fold["folded"] is False
    assert found["tee"] == {
        "reached": False,
        "why": "the tee does not read one outlet after the fold",
    }
    assert probe.answers(found)["delete_removes_stream"] is False
    assert probe.answers(found)["one_outlet_form"] is None


def test_a_hold_that_fails_in_part_fold_makes_no_call_of_the_step(probe):
    case = Case(hold_fails_at=2)
    found, _, _, _ = _measure(probe, case)
    fold = found["fold"]
    assert fold["reached"] is False and fold["held"] is False
    assert fold["lines"] == [] and "release" not in fold
    assert fold["structure_ok"] is False and fold["delete_removes_stream"] is None
    assert not any(event == "DeleteFeedStream" for event, _ in case.events)
    assert found["tee"] == {"reached": False, "why": "the structure step was not made"}
    assert probe.answers(found)["structure_ok"] is None


def test_a_release_that_fails_in_part_tee_leaves_the_tee_unjudged(probe):
    # the third release is part tee's: build, fold, tee
    case = Case(one_outlet="split_one", release_fails_at=3)
    found, rec, _, _ = _measure(probe, case)
    tee = found["tee"]
    assert tee["release"]["released"] is False
    assert tee["solves_as_left"] is None and tee["solves_after_split"] is None
    assert tee["form"] is None and "split_one" not in tee
    assert not any("SplitsValue put" in c for c in _calls(rec, "tee"))
    assert not any(event == "SplitsValue" for event, _ in case.events)


def test_a_solve_that_does_not_settle_leaves_the_tee_unjudged(probe):
    case = Case(one_outlet="split_one", stuck_from_release=3)
    found, _, _, _ = _measure(probe, case)
    tee = found["tee"]
    settle = tee["release"]["settle"]
    assert tee["release"]["released"] is True and settle["idle"] is False
    assert settle["seconds"] >= probe.SETTLE_S
    assert tee["solves_as_left"] is None and "split_one" not in tee
    assert tee["form"] is None
    assert not any(event == "SplitsValue" for event, _ in case.events)


def test_no_split_is_written_while_the_solver_does_not_read_free(probe):
    case = Case(one_outlet="split_one", can_solve_reads="held")
    found, rec, _, _ = _measure(probe, case)
    tee = found["tee"]
    assert tee["solves_as_left"] is False
    assert tee["split_one"] == {"put": False, "why": "the solver does not read free"}
    assert tee["solves_after_split"] is None and tee["form"] is None
    assert "Solver.CanSolve before the split" in _calls(rec, "tee")
    assert not any(event == "SplitsValue" for event, _ in case.events)


def test_the_answers_are_given_only_on_the_templates_form(probe):
    found, _, _, _ = _measure(probe, Case())
    assert probe.answers(found) == {
        "built": True,
        "structure_ok": True,
        "delete_removes_stream": True,
        "folded": True,
        "solves_as_left": True,
        "solves_after_split": None,
        "one_outlet_form": "as_left",
    }
    found, _, _, _ = _measure(probe, Case(copy_name="stuck"))
    assert probe.answers(found) == {
        "built": False,
        "structure_ok": None,
        "delete_removes_stream": None,
        "folded": None,
        "solves_as_left": None,
        "solves_after_split": None,
        "one_outlet_form": None,
    }


# -- the run: the gate and the session ---------------------------------------------------


@dataclass
class Setup:
    case: Path
    protected_dir: Path
    protected: dict[str, str]
    marker: Path
    runs: Path
    results: Path


@pytest.fixture
def setup(tmp_path):
    case = tmp_path / "main" / "runs" / "new_made_up" / "d0" / "r1" / "completed.hsc"
    case.parent.mkdir(parents=True)
    case.write_bytes(b"a made-up completed case")
    (case.parent / "d0_record.json").write_text(
        json.dumps({"component_order": COMPONENTS}), encoding="utf-8"
    )
    protected_dir = tmp_path / "main" / "tools" / "hysys_probes" / "results"
    protected_dir.mkdir(parents=True)
    protected = {}
    for name in command.PROTECTED:
        data = f"made-up {name}".encode()
        (protected_dir / name).write_bytes(data)
        protected[name] = _sha(data)
    return Setup(
        case=case,
        protected_dir=protected_dir,
        protected=protected,
        marker=tmp_path / "main" / "logs" / "notes_B" / "HYSYS_IN_USE_B-S1.md",
        runs=tmp_path / "main" / "runs",
        results=tmp_path / "results",
    )


def _argv(s: Setup, **over: str) -> list[str]:
    args = {
        "--case": str(s.case),
        "--column": COLUMN,
        "--distillate": DISTILLATE,
        "--next-unit": NEXT_UNIT,
        "--run-folder": str(s.runs / FOLDER),
        "--marker": str(s.marker),
        "--account": "a stand-in account",
        "--deadline-min": "20",
        **{f"--{k.replace('_', '-')}": v for k, v in over.items()},
    }
    return [part for pair in args.items() for part in pair]


def _hooks(
    probe,
    s: Setup,
    session: Any,
    made: list | None = None,
    *,
    clock: FakeClock | None = None,
):
    """The hooks around ``session``; ``clock`` is shared with a session that takes time
    to start."""
    clock = FakeClock() if clock is None else clock

    def factory(events):
        if made is not None:
            made.append(events)
        return session

    return probe.Hooks(
        session_factory=factory,
        protected_dir=s.protected_dir,
        protected=s.protected,
        results_dir=s.results,
        timer=ManualTimers(),
        exit_fn=lambda code: None,
        sleep=clock.sleep,
        clock=clock,
    )


def _log(folder: Path) -> list[dict]:
    text = (folder / "probe33_log.jsonl").read_text(encoding="utf-8")
    return [json.loads(line) for line in text.splitlines()]


def _result(folder: Path) -> dict:
    return json.loads((folder / "probe33_result.json").read_text(encoding="utf-8"))


def test_the_run_opens_only_a_copy_writes_its_records_and_ends_clean(probe, setup):
    session = Session(Case())
    code = probe.main(_argv(setup), hooks=_hooks(probe, setup, session))
    folder = setup.runs / FOLDER
    assert code == command.EXIT["ok"]
    assert session.opened == [folder / "case.hsc"]
    assert (folder / "case.hsc").read_bytes() == setup.case.read_bytes()
    assert session.closed == 1 and session.quits == 1
    assert len(session.deadlines) == 1
    # the session's own start timer never acts before the wall deadline (20 min)
    assert session.start_timeout_s == 20 * 60.0
    assert not setup.marker.exists()
    result = _result(folder)
    assert result["exit"] == 0 and result["format"] == "b-s1-probe33-1"
    assert result["answers"]["one_outlet_form"] == "as_left"
    assert set(result["parts"]) == {"build", "fold", "tee"}
    assert result["parts"]["fold"]["delete_removes_stream"] is True
    assert result["parts"]["tee"]["form"] == "as_left"
    assert result["feed"]["fractions"] == [1.0 / 3] * 3
    assert result["case_sha256"] == _sha(setup.case.read_bytes())
    (line_file,) = setup.results.glob("probe33_*.jsonl")
    lines = [json.loads(x) for x in line_file.read_text(encoding="utf-8").splitlines()]
    assert lines[:-1] == result["calls"]
    assert lines[-1]["parts"] == result["parts"]
    events = [line["event"] for line in _log(folder)]
    assert events.count("fold_structure") == 2
    for event in (
        "protected_before",
        "protected_after",
        "case_copied",
        "closed",
        "quit",
    ):
        assert event in events
    for name, digest in setup.protected.items():
        assert _sha((setup.protected_dir / name).read_bytes()) == digest


@pytest.mark.parametrize(
    "over, text",
    [
        ({"marker": "HYSYS_IN_USE_B-S1.md"}, "absolute"),
        ({"column": " "}, "--column is empty"),
        ({"distillate": ""}, "--distillate is empty"),
        ({"next_unit": COLUMN}, "three objects"),
        ({"next_unit": "P33 tee"}, "the probe's own objects"),
        ({"deadline_min": "31"}, "--deadline-min"),
        ({"deadline_min": "0"}, "--deadline-min"),
    ],
)
def test_refusals_before_hysys(probe, setup, over, text, capsys):
    made: list = []
    session = Session(Case())
    code = probe.main(_argv(setup, **over), hooks=_hooks(probe, setup, session, made))
    assert code == command.EXIT["refused"]
    assert text in capsys.readouterr().err
    assert made == [] and not (setup.runs / FOLDER).exists()
    assert not setup.marker.exists()


def test_a_marker_of_another_stream_and_a_run_folder_elsewhere_are_refused(
    probe, setup, capsys
):
    other = setup.marker.with_name("HYSYS_IN_USE_B-S2.md")
    code = probe.main(
        _argv(
            setup,
            marker=str(other),
            run_folder=str(setup.runs.parent / "elsewhere" / FOLDER),
        ),
        hooks=_hooks(probe, setup, Session(Case())),
    )
    err = capsys.readouterr().err
    assert code == command.EXIT["refused"]
    assert "not B-S1" in err and "in a folder runs" in err


def test_an_existing_run_folder_and_a_protected_case_are_refused(probe, setup, capsys):
    (setup.runs / FOLDER).mkdir(parents=True)
    protected_case = setup.protected_dir / next(iter(setup.protected))
    code = probe.main(
        _argv(setup, case=str(protected_case)),
        hooks=_hooks(probe, setup, Session(Case())),
    )
    err = capsys.readouterr().err
    assert code == command.EXIT["refused"]
    assert "exists" in err and "protected case" in err


@pytest.mark.parametrize("record", [None, {"component_order": []}, "not json"])
def test_a_case_without_d0s_record_is_refused(probe, setup, record, capsys):
    path = setup.case.parent / "d0_record.json"
    if record is None:
        path.unlink()
    elif isinstance(record, str):
        path.write_text(record, encoding="utf-8")
    else:
        path.write_text(json.dumps(record), encoding="utf-8")
    code = probe.main(_argv(setup), hooks=_hooks(probe, setup, Session(Case())))
    assert code == command.EXIT["refused"]
    assert "D0's record" in capsys.readouterr().err
    assert not (setup.runs / FOLDER).exists()


def test_a_build_that_fails_ends_with_exit_8_and_a_clean_end(probe, setup):
    session = Session(Case(add_feed="fails"))
    code = probe.main(_argv(setup), hooks=_hooks(probe, setup, session))
    folder = setup.runs / FOLDER
    assert code == command.EXIT["error"]
    assert "fold_not_reached" in [line["event"] for line in _log(folder)]
    assert session.closed == 1 and session.quits == 1 and not setup.marker.exists()
    assert _result(folder)["parts"]["build"]["built"] is False


def test_hysys_gone_ends_the_probe_with_a_session_error(probe, setup):
    session = Session(Case(gone_at="AddFeedStream"))
    code = probe.main(_argv(setup), hooks=_hooks(probe, setup, session))
    result = _result(setup.runs / FOLDER)
    assert code == command.EXIT["session"]
    assert "HYSYS is gone" in result["stopped"]
    assert result["parts"]["build"]["complete"] is False
    assert session.quits == 1


def test_a_session_error_in_the_structure_step_keeps_its_lines(probe, setup):
    session = Session(Case(delete="session_error"))
    code = probe.main(_argv(setup), hooks=_hooks(probe, setup, session))
    result = _result(setup.runs / FOLDER)
    assert code == command.EXIT["session"]
    (line,) = result["parts"]["fold"]["lines"]
    assert "stand-in deadline" in line["error"]
    assert result["parts"]["fold"]["complete"] is False
    assert result["error"]["class"] == "SessionError"


def test_a_start_refused_opens_nothing(probe, setup):
    session = Session(Case(), start_error=StartRefused("a stand-in refusal"))
    code = probe.main(_argv(setup), hooks=_hooks(probe, setup, session))
    assert code == command.EXIT["start_refused"]
    assert session.opened == [] and session.quits == 1
    assert not setup.marker.exists()


def test_a_quit_that_fails_keeps_the_marker_and_names_what_may_be_left(probe, setup):
    session = Session(Case(), quit_error=RuntimeError("a stand-in quit failure"))
    code = probe.main(_argv(setup), hooks=_hooks(probe, setup, session))
    folder = setup.runs / FOLDER
    assert code == command.EXIT["hysys_left"]
    assert setup.marker.exists()
    left = json.loads((folder / "hysys_left.json").read_text(encoding="utf-8"))
    assert "probe33" in json.dumps(left) and "4242" in json.dumps(left)


def test_a_start_that_failed_before_its_process_was_known_keeps_the_marker(
    probe, setup
):
    made: list = []

    class Failing(Session):
        def start(self) -> None:
            made[0]("start_failed", {"pid": None, "why": "a stand-in"})
            raise SessionError("a stand-in start failure")

    session = Failing(Case())
    code = probe.main(_argv(setup), hooks=_hooks(probe, setup, session, made))
    assert code == command.EXIT["hysys_left"]
    assert setup.marker.exists()
    assert (setup.runs / FOLDER / "hysys_left.json").is_file()


def test_a_protected_case_changed_during_the_run_gives_exit_5(probe, setup):
    name = next(iter(setup.protected))

    def change() -> None:
        (setup.protected_dir / name).write_bytes(b"changed during the run")

    session = Session(Case(), on_open=change)
    code = probe.main(_argv(setup), hooks=_hooks(probe, setup, session))
    assert code == command.EXIT["hash_after"]
    assert _result(setup.runs / FOLDER)["exit"] == command.EXIT["hash_after"]


def test_a_fold_not_reached_ends_with_exit_8(probe, setup):
    session = Session(Case(hold_fails_at=2))
    code = probe.main(_argv(setup), hooks=_hooks(probe, setup, session))
    folder = setup.runs / FOLDER
    result = _result(folder)
    assert code == command.EXIT["error"] == result["exit"]
    assert "fold_not_reached" in [line["event"] for line in _log(folder)]
    assert result["parts"]["fold"]["reached"] is False
    assert result["answers"]["built"] is True
    assert result["answers"]["structure_ok"] is None
    assert session.closed == 1 and session.quits == 1 and not setup.marker.exists()


@pytest.mark.parametrize(
    "rules, part",
    [
        ({"delete_removes_main": False, "gone_at": "MaterialStreams.Remove"}, "fold"),
        ({"gone_at": "SetValues"}, "tee"),
    ],
)
def test_hysys_gone_in_part_fold_or_tee_ends_with_exit_4(probe, setup, rules, part):
    session = Session(Case(**rules))
    code = probe.main(_argv(setup), hooks=_hooks(probe, setup, session))
    result = _result(setup.runs / FOLDER)
    assert code == command.EXIT["session"] == result["exit"]
    assert "HYSYS is gone" in result["stopped"]
    assert result["parts"][part]["complete"] is False
    assert session.quits == 1 and not setup.marker.exists()
    if part == "fold":  # the step logged its line before the release met HYSYS gone
        first, second = result["parts"]["fold"]["lines"]
        assert first["ok"] and second["error"].startswith("FakeComError")
        assert result["answers"]["structure_ok"] is None


def test_a_kill_by_the_sessions_deadline_in_the_step_ends_with_exit_4(probe, setup):
    session = Session(Case(killed_at="DeleteFeedStream"))
    code = probe.main(_argv(setup), hooks=_hooks(probe, setup, session))
    folder = setup.runs / FOLDER
    result = _result(folder)
    assert code == command.EXIT["session"] == result["exit"]
    (line,) = result["parts"]["fold"]["lines"]
    assert line["made"] is False and line["error"].startswith("FakeComError")
    assert "HYSYS is gone" in result["stopped"]
    assert result["error"]["class"] == "SessionTimeout"
    assert result["parts"]["fold"]["complete"] is False
    assert session.closed == 0 and session.quits == 1  # no case is left to close
    assert not setup.marker.exists()
    events = [line["event"] for line in _log(folder)]
    assert "probe_stopped" in events and "probe_error" in events


def test_too_little_time_after_the_start_opens_nothing(probe, setup):
    clock = FakeClock()
    session = Session(Case(), clock=clock)
    # 270 s of wall: less than the end's reserve and a minute of work
    code = probe.main(
        _argv(setup, deadline_min="4.5"),
        hooks=_hooks(probe, setup, session, clock=clock),
    )
    folder = setup.runs / FOLDER
    assert code == command.EXIT["wall"] == _result(folder)["exit"]
    events = [line["event"] for line in _log(folder)]
    assert "no_time_left" in events and "quit" in events
    assert session.opened == [] and session.quits == 1
    assert not setup.marker.exists()


def test_the_starts_own_time_is_taken_from_the_work(probe, setup):
    clock = FakeClock()
    # 330 s of wall: 90 s of work before the start, 30 s after a start of 60 s
    session = Session(Case(), clock=clock, start_s=60.0)
    code = probe.main(
        _argv(setup, deadline_min="5.5"),
        hooks=_hooks(probe, setup, session, clock=clock),
    )
    folder = setup.runs / FOLDER
    assert code == command.EXIT["wall"]
    (work,) = [line for line in _log(folder) if line["event"] == "work"]
    assert work["work_s"] == pytest.approx(330.0 - 60.0 - probe.END_RESERVE_S)
    assert work["work_s"] < probe.MIN_WORK_S <= 330.0 - probe.END_RESERVE_S
    assert session.opened == []


class _Ended(BaseException):
    """``os._exit``'s place: nothing of the probe runs on, but its finally blocks."""


def test_the_wall_watchdog_ends_only_the_probes_own_hysys(probe, setup):
    # the session is HysysSession on the spec loop's COM stand-in, as in probe 32's test
    fake = FakeSpecFlowsheet(column=COLUMN)
    timers = ManualTimers()
    ended: list[int] = []

    def exit_fn(code: int) -> None:
        ended.append(code)
        raise _Ended

    def factory(log):
        session = fake.session(log=log)
        opened = session.open

        def open_then_the_wall(path):
            case = opened(path)
            timers.fire_running()  # the wall deadline falls just after the open
            return case

        session.open = open_then_the_wall
        return session

    hooks = probe.Hooks(
        session_factory=factory,
        protected_dir=setup.protected_dir,
        protected=setup.protected,
        results_dir=setup.results,
        timer=timers,
        exit_fn=exit_fn,
        sleep=fake.clock.sleep,
        clock=fake.clock,
    )
    with pytest.raises(_Ended):
        probe.main(_argv(setup), hooks=hooks)
    assert ended == [command.EXIT["wall"]]
    folder = setup.runs / FOLDER
    lines = _log(folder)
    (started,) = [x for x in lines if x["event"] == "started"]
    (wall,) = [x for x in lines if x["event"] == "wall_deadline"]
    assert wall["stage"] == "probe33" and wall["pid"] == started["pid"]
    assert fake.table.killed == [started["pid"]]
    (kill,) = [x for x in lines if x["event"] == "wall_kill"]
    assert kill["gone"] is True
    assert not (folder / "probe33_result.json").exists()
    for name, digest in setup.protected.items():
        assert _sha((setup.protected_dir / name).read_bytes()) == digest
