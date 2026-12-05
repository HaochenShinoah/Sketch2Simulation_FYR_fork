"""Stand-in tests of ``spec_loop.writer`` and ``spec_loop.status`` (stream B-S1, step 6).

On :class:`fake_spec_flowsheet.FakeSpecFlowsheet`: writes made in the hold are solved on
release; a valve with no outlet specification leaves its product unknown and the report
names it; one failed write does not stop the others; a release that outlasts its
deadline raises ``SessionTimeout`` with a logged event. Numbers are made up.
"""

from __future__ import annotations

import json
import math
from contextlib import contextmanager
from dataclasses import replace
from types import SimpleNamespace

import pytest

from sketch2sim.optim.hysys import SessionError, SessionTimeout
from sketch2sim.optim.spec_loop import status as st
from sketch2sim.optim.spec_loop.proposals import Proposal
from sketch2sim.optim.spec_loop.writer import write_held

from .fake_hysys import no_real_hysys  # noqa: F401 - the autouse guard
from .fake_spec_flowsheet import COLUMN, FakeSpecFlowsheet

FRACTIONS = [
    0.0,
    0.0,
    0.5,
    0.5,
]  # the stand-in's order: Hydrogen, Methane, Benzene, Toluene


def _open(tmp_path, fake):
    events = []
    session = fake.session(log=lambda e, r: events.append((e, r)))
    session.start()
    case = tmp_path / "case.hsc"
    case.write_bytes(b"a stand-in case")
    session.open(case)
    return session, events


def _build(session, units):
    """The fork's build, by hand: streams and units attached under the hold."""
    fs = session.case.Flowsheet
    session.hold()
    for name, type_, feed, product, energy in units:
        for stream in (feed, product):
            if stream not in session.case.Flowsheet.MaterialStreams.Names:
                fs.MaterialStreams.Add(stream)
        unit = fs.Operations.Add(name, type_)
        unit.FeedStream = fs.MaterialStreams.Item(feed)
        unit.ProductStream = fs.MaterialStreams.Item(product)
        if energy:
            unit.EnergyStream = fs.EnergyStreams.Add(energy)
    session.release()


def _feed(name, *, ref="a"):
    return [
        Proposal(
            "material_stream",
            name,
            "Temperature.SetValue",
            "call",
            50.0,
            "C",
            "answer",
            ref,
            "temperature",
        ),
        Proposal(
            "material_stream",
            name,
            "Pressure.SetValue",
            "call",
            500.0,
            "kPa",
            "answer",
            ref,
            "pressure",
        ),
        Proposal(
            "material_stream",
            name,
            "MolarFlow.SetValue",
            "call",
            100.0,
            "kgmole/h",
            "answer",
            ref,
            "molar_flow",
        ),
        Proposal(
            "material_stream",
            name,
            "ComponentMolarFraction.SetValues",
            "call",
            FRACTIONS,
            "",
            "answer",
            ref,
            "composition",
        ),
    ]


def _plan():
    return st.plan_from_units(
        [
            {
                "name": "E-1",
                "type": "heaterop",
                "feeds": ["S1"],
                "products": ["S2"],
                "energy": "Q-E-1",
            },
            {"name": "VLV-1", "type": "valveop", "feeds": ["S2"], "products": ["S3"]},
        ],
        feeds=["S1"],
        products=["S3"],
    )


def test_writes_in_the_hold_are_solved_on_release(tmp_path):
    fake = FakeSpecFlowsheet()
    session, _ = _open(tmp_path, fake)
    _build(
        session,
        [
            ("E-1", "heaterop", "S1", "S2", "Q-E-1"),
            ("VLV-1", "valveop", "S2", "S3", None),
        ],
    )
    lookup = st.make_lookup(session)
    log = []
    proposals = _feed("S1") + [
        Proposal(
            "heater",
            "E-1",
            "PressureDrop.SetValue",
            "call",
            41.0,
            "kPa",
            "DEFAULT",
            "HX-DP",
            "pressure_drop",
        ),
        Proposal(
            "material_stream",
            "S2",
            "Temperature.SetValue",
            "call",
            120.0,
            "C",
            "llm",
            "c1",
            "outlet_temperature",
        ),
        Proposal(
            "material_stream",
            "S3",
            "Pressure.SetValue",
            "call",
            300.0,
            "kPa",
            "answer",
            "a2",
            "outlet_pressure",
        ),
    ]
    before = st.read_status(lookup, _plan())
    assert set(before.unknown_streams) == {"S2", "S3"}
    result = write_held(
        session,
        lookup,
        proposals,
        release_deadline_s=60.0,
        log=lambda e, r: log.append((e, r)),
        sleep=fake.clock.sleep,
        clock=fake.clock,
    )
    assert not result.failed and result.settle_reads >= 1
    assert [e for e, _ in log].count("write") == len(proposals)
    assert [e for e, _ in log][-1] == "release"
    report = st.read_status(lookup, _plan())
    assert report.solved and report.unknown_streams == []


def test_an_unspecified_valve_leaves_its_product_unknown_and_is_named(tmp_path):
    fake = FakeSpecFlowsheet()
    session, _ = _open(tmp_path, fake)
    _build(
        session,
        [
            ("E-1", "heaterop", "S1", "S2", "Q-E-1"),
            ("VLV-1", "valveop", "S2", "S3", None),
        ],
    )
    lookup = st.make_lookup(session)
    proposals = _feed("S1") + [
        Proposal(
            "heater",
            "E-1",
            "PressureDrop.SetValue",
            "call",
            41.0,
            "kPa",
            "DEFAULT",
            "HX-DP",
            "pressure_drop",
        ),
        Proposal(
            "material_stream",
            "S2",
            "Temperature.SetValue",
            "call",
            120.0,
            "C",
            "llm",
            "c1",
            "outlet_temperature",
        ),
    ]
    write_held(
        session,
        lookup,
        proposals,
        release_deadline_s=60.0,
        log=lambda e, r: None,
        sleep=fake.clock.sleep,
        clock=fake.clock,
    )
    report = st.read_status(lookup, _plan())
    assert report.unknown_streams == ["S3"] and report.unsolved_units == ["VLV-1"]
    assert not report.solved
    assert report.record()["unknown_streams"] == ["S3"]


def test_one_failed_write_does_not_stop_the_others(tmp_path):
    fake = FakeSpecFlowsheet()
    session, _ = _open(tmp_path, fake)
    _build(session, [("E-1", "heaterop", "S1", "S2", "Q-E-1")])
    lookup = st.make_lookup(session)
    proposals = [
        Proposal(
            "material_stream",
            "NO-SUCH-STREAM",
            "Temperature.SetValue",
            "call",
            50.0,
            "C",
            "answer",
            "a",
            "temperature",
        ),
        *_feed("S1"),
    ]
    log = []
    result = write_held(
        session,
        lookup,
        proposals,
        release_deadline_s=60.0,
        log=lambda e, r: log.append((e, r)),
        sleep=fake.clock.sleep,
        clock=fake.clock,
    )
    assert (
        len(result.failed) == 1
        and result.failed[0].proposal.object_name == "NO-SUCH-STREAM"
    )
    assert result.failed[0].error["class"] == "FakeComError"
    assert len([o for o in result.outcomes if o.ok]) == 4


def test_a_release_past_its_deadline_raises_and_is_logged(tmp_path):
    fake = FakeSpecFlowsheet(stall="solver.release")
    session, _ = _open(tmp_path, fake)
    lookup = st.make_lookup(session)
    log = []
    with pytest.raises(SessionTimeout):
        write_held(
            session,
            lookup,
            [],
            release_deadline_s=30.0,
            log=lambda e, r: log.append((e, r)),
            sleep=fake.clock.sleep,
            clock=fake.clock,
        )
    assert [e for e, _ in log][-1] == "release_timeout"
    assert fake.table.killed  # the session's own process, killed by its deadline


def test_the_column_parts_and_specifications_are_written(tmp_path):
    fake = FakeSpecFlowsheet()
    session, _ = _open(tmp_path, fake)
    lookup = st.make_lookup(session)
    proposals = [
        Proposal(
            "tray_section",
            f"{COLUMN}/Main Tower",
            "TopStagePressure.SetValue",
            "call",
            250.0,
            "kPa",
            "answer",
            "a17",
            "top_pressure",
        ),
        Proposal(
            "tray_section",
            f"{COLUMN}/Main Tower",
            "BottomStagePressure.SetValue",
            "call",
            280.0,
            "kPa",
            "llm",
            "c2",
            "bottom_pressure",
        ),
        Proposal(
            "condenser",
            f"{COLUMN}/Condenser",
            "VesselPressureDropValue",
            "put",
            0.0,
            "kPa",
            "DEFAULT",
            "CONDENSER-DP",
            "condenser_pressure_drop",
        ),
        Proposal(
            "column_specification",
            f"{COLUMN}/Reflux Ratio",
            "GoalValue",
            "put",
            2.5,
            "",
            "llm",
            "c3",
            "start_reflux_ratio",
        ),
        Proposal(
            "column_specification",
            f"{COLUMN}/Distillate Rate",
            "Goal.SetValue",
            "call",
            40.0,
            "kgmole/h",
            "llm",
            "c3",
            "start_distillate_rate",
        ),
        Proposal(
            "column_specification",
            f"{COLUMN}/Comp Fraction",
            "IsActive",
            "put",
            False,
            "",
            "repair",
            "r1",
            "switch",
        ),
        Proposal(
            "column_specification",
            f"{COLUMN}/Comp Recovery",
            "IsActive",
            "put",
            False,
            "",
            "repair",
            "r1",
            "switch",
        ),
        Proposal(
            "column_specification",
            f"{COLUMN}/Reflux Ratio",
            "IsActive",
            "put",
            True,
            "",
            "repair",
            "r1",
            "switch",
        ),
        Proposal(
            "column_specification",
            f"{COLUMN}/Distillate Rate",
            "IsActive",
            "put",
            True,
            "",
            "repair",
            "r1",
            "switch",
        ),
    ]
    result = write_held(
        session,
        lookup,
        proposals,
        release_deadline_s=60.0,
        log=lambda e, r: None,
        sleep=fake.clock.sleep,
        clock=fake.clock,
    )
    assert not result.failed
    assert fake.values[(f"{COLUMN}/Main Tower", "TopStagePressure")] == 250.0
    assert (
        fake.specs["Distillate Rate"]["goal"] == 40.0
        and fake.specs["Reflux Ratio"]["active"]
    )
    plan = st.CasePlan((st.UnitPlan(COLUMN, "distillation"),))
    report = st.read_status(lookup, plan)
    column = report.columns[COLUMN]
    assert (
        column["converged"] is True
        and column["degrees_of_freedom"] == 0
        and column["valid"] is True
    )
    assert sorted(column["errors"]) == [
        "Condenser Temperature",
        "Distillate Rate",
        "Reflux Ratio",
    ]
    assert report.solved


def test_the_lookup_refuses_what_it_does_not_serve(tmp_path):
    fake = FakeSpecFlowsheet()
    session, _ = _open(tmp_path, fake)
    lookup = st.make_lookup(session, allowed={"stream": {"S1"}})
    with pytest.raises(LookupError):
        lookup("pump_curve", "P-1")
    with pytest.raises(LookupError):
        lookup("stream", "S9")
    with pytest.raises(LookupError):
        st.make_lookup(session)("tray_section", "no part named")
    session.close()
    with pytest.raises(LookupError):
        st.make_lookup(session)("stream", "S1")


# -- review 2 of the writer and the status (2 December) -------------------------------------


class _Clock:
    def __init__(self):
        self.now = 0.0

    def __call__(self):
        return self.now

    def sleep(self, seconds):
        self.now += seconds


class _HeldSession:
    """A session whose solve never settles and whose deadline never fires (its kill
    failed): only the poll's own time check can end the wait."""

    def __init__(self):
        self.case = SimpleNamespace(Solver=SimpleNamespace(IsSolving=True))
        self.holds = self.releases = 0

    def hold(self):
        self.holds += 1

    def release(self):
        self.releases += 1

    @contextmanager
    def deadline(self, seconds):
        yield


def _tray_count():
    return Proposal(
        "tray_section",
        f"{COLUMN}/Main Tower",
        "NumberOfTrays",
        "put",
        30,
        "",
        "answer",
        "a",
        "stages",
    )


def test_the_settle_poll_ends_at_its_deadline_and_keeps_the_writes():
    session, clock, log, looked = _HeldSession(), _Clock(), [], []

    def lookup(word, name):
        looked.append((word, name))
        return SimpleNamespace(Temperature=SimpleNamespace(SetValue=lambda v, u: None))

    proposals = [_tray_count(), *_feed("S1")[:1]]
    with pytest.raises(SessionTimeout) as raised:
        write_held(
            session,
            lookup,
            proposals,
            release_deadline_s=30.0,
            log=lambda e, r: log.append((e, r)),
            sleep=clock.sleep,
            clock=clock,
        )
    result = raised.value.write_result
    assert result.timed_out and clock.now <= 31.0
    first, second = result.outcomes
    assert not first.ok and first.error["class"] == "NotUnderHold"
    assert second.ok and looked == [
        ("stream", "S1")
    ]  # the tray count was never written
    events = [e for e, _ in log]
    assert events.index("write_begin") < events.index("write", 2)
    assert events[-1] == "release_timeout"


def test_a_release_error_carries_the_writes():
    from sketch2sim.optim.hysys import SessionError

    session = _HeldSession()

    def release():
        raise SessionError("HYSYS is not started")

    session.release = release
    with pytest.raises(SessionError) as raised:
        write_held(
            session,
            lambda word, name: None,
            [_tray_count()],
            release_deadline_s=30.0,
            log=lambda e, r: None,
        )
    assert len(raised.value.write_result.outcomes) == 1


def test_any_error_of_the_release_carries_the_writes_and_is_logged():
    """The P4 re-run's review, should-fix 2: a COM error at the release, not only a
    :class:`SessionError`, carries the writes made and is logged as ``release_error``."""
    session = _HeldSession()

    def release():  # what a call raises once the wall watchdog has ended HYSYS
        raise _ComError(-2147023174)  # RPC_S_SERVER_UNAVAILABLE

    session.release = release
    events = []
    with pytest.raises(_ComError) as raised:
        write_held(
            session,
            lambda word, name: SimpleNamespace(),
            [_tray_count()],
            release_deadline_s=30.0,
            log=lambda e, r: events.append((e, r)),
        )
    assert len(raised.value.write_result.outcomes) == 1
    assert [e for e, _ in events][-1] == "release_error"
    assert events[-1][1]["error"]["class"] == "_ComError"


def test_a_column_name_with_a_slash_is_split_at_its_last_slash():
    seen = []

    def item(name):
        seen.append(name)
        return SimpleNamespace(
            ColumnFlowsheet=SimpleNamespace(
                Operations=SimpleNamespace(Item=lambda part: ("part", part))
            )
        )

    session = SimpleNamespace(
        case=SimpleNamespace(
            Flowsheet=SimpleNamespace(Operations=SimpleNamespace(Item=item))
        )
    )
    lookup = st.make_lookup(session)
    assert lookup("condenser", "T-101/A/Condenser") == ("part", "Condenser")
    assert seen == ["T-101/A"]


# -- the door: write log, read-back, proposals before the door, logged_block (task 4) ----

from sketch2sim.optim.hysys.com_facts import load_registry  # noqa: E402
from sketch2sim.optim.spec_loop import templates as tpl  # noqa: E402
from sketch2sim.optim.spec_loop import writer as wr  # noqa: E402

FEED_SLOTS = {s.name: s for s in tpl.TEMPLATES["feed"]}


def _door(tmp_path, session, lookup, *, book="closed", events=None):
    return wr.Door(
        session,
        lookup,
        tmp_path / "loop" / "r1",
        registry=load_registry(),
        defaults=tpl.load_defaults(),
        log=(lambda e, r: events.append((e, r)))
        if events is not None
        else (lambda e, r: None),
        book=book,
        release_deadline_s=60.0,
    )


def _jsonl(path):
    import json

    return [json.loads(x) for x in path.read_text(encoding="utf-8").splitlines()]


def _feed_items(name="S1"):
    return [
        wr.DoorItem(p, FEED_SLOTS[p.slot], "from the answer sheet") for p in _feed(name)
    ]


def test_the_door_logs_one_line_per_write_attempt_and_reads_back(tmp_path):
    fake = FakeSpecFlowsheet()
    session, _ = _open(tmp_path, fake)
    _build(session, [("E-1", "heaterop", "S1", "S2", "Q-E-1")])
    door = _door(tmp_path, session, st.make_lookup(session))
    items = _feed_items()
    result = door.write(items, part="round0", round_=0, by="builder", call_id="c1")
    lines = _jsonl(tmp_path / "loop" / "r1" / "write_log.jsonl")
    proposals = _jsonl(tmp_path / "loop" / "r1" / "proposals.jsonl")
    assert len(lines) == len(items) == len(proposals)
    assert [x["seq"] for x in lines] == [1, 2, 3, 4]
    assert [p["written_seq"] for p in proposals] == [1, 2, 3, 4]
    assert all(p["problems"] == [] and p["reason"] for p in proposals)
    assert all(x["ok"] and x["read_back_ok"] is True for x in lines)
    assert all(
        x["hold"] == 1 and x["by"] == "builder" and x["call_id"] == "c1" for x in lines
    )
    assert lines[0]["read_back"] == pytest.approx(50.0)
    assert not result.failed and not result.refused


def test_a_release_that_raises_a_com_error_logs_the_writes_made_as_made(tmp_path):
    """The P4 re-run's review, should-fix 2: when the wall watchdog ends HYSYS during a
    held release, the writes made before it stay ``ok`` in the write log (not
    ``NotWritten``), unread, and the error goes on to the caller."""
    fake = FakeSpecFlowsheet()
    session, _ = _open(tmp_path, fake)
    _build(session, [("E-1", "heaterop", "S1", "S2", "Q-E-1")])
    events = []
    door = _door(tmp_path, session, st.make_lookup(session), events=events)

    def release():
        raise _ComError(-2147023174)  # RPC_S_SERVER_UNAVAILABLE

    session.release = release
    with pytest.raises(_ComError):
        door.write(_feed_items(), part="round0", round_=0, by="builder", call_id="c1")
    lines = _jsonl(tmp_path / "loop" / "r1" / "write_log.jsonl")
    assert len(lines) == 4
    assert all(x["ok"] and x["error"] is None for x in lines)
    assert all(x["read_back"] is None and x["read_back_ok"] is None for x in lines)
    assert "release_error" in [e for e, _ in events]


class _Var:
    """A real variable that keeps a value of its own whatever is written."""

    def __init__(self, value):
        self.value = value

    def SetValue(self, value, unit):  # noqa: N802
        pass

    def GetValue(self, unit):  # noqa: N802
        return self.value


class _FreeSession:
    def __init__(self):
        self.case = SimpleNamespace(Solver=SimpleNamespace(IsSolving=False))
        self.holds = self.releases = 0

    def hold(self):
        self.holds += 1

    def release(self):
        self.releases += 1

    @contextmanager
    def deadline(self, seconds):
        yield


def test_a_read_back_that_differs_is_a_failed_write(tmp_path):
    stream = SimpleNamespace(Temperature=_Var(12.0))
    door = _door(tmp_path, _FreeSession(), lambda word, name: stream)
    item = _feed_items()[0]  # 50 C written; the stream keeps 12 C
    result = door.write([item], part="round0", round_=0, by="builder")
    (line,) = result.lines
    assert line["ok"] is True and line["read_back"] == 12.0
    assert line["read_back_ok"] is False and result.failed == [line]


def test_a_refused_proposal_is_logged_and_not_written(tmp_path):
    stream = SimpleNamespace(Temperature=_Var(12.0))
    touched = []
    door = _door(
        tmp_path, _FreeSession(), lambda word, name: touched.append(name) or stream
    )
    good = _feed_items()[0]
    wrong_unit = wr.DoorItem(
        replace(good.proposal, unit="K"), good.slot, "a wrong unit"
    )
    outside = wr.DoorItem(
        replace(good.proposal, source="guess"), good.slot, "no origin"
    )
    result = door.write([wrong_unit, outside], part="round0", round_=0, by="builder")
    assert len(result.refused) == 2 and result.lines == []
    proposals = _jsonl(tmp_path / "loop" / "r1" / "proposals.jsonl")
    assert [p["written_seq"] for p in proposals] == [None, None]
    assert any("unit" in x for x in proposals[0]["problems"])
    assert any("source 'guess'" in x for x in proposals[1]["problems"])
    assert touched == [] and not (tmp_path / "loop" / "r1" / "write_log.jsonl").exists()


def test_web_is_refused_in_a_closed_book_run_and_taken_in_an_open_one(tmp_path):
    stream = SimpleNamespace(Temperature=_Var(50.0))
    good = _feed_items()[0]
    web = wr.DoorItem(
        replace(good.proposal, source="web", ref="sha256-of-a-saved-page"),
        good.slot,
        "a saved page",
    )
    closed = _door(tmp_path / "closed", _FreeSession(), lambda w, n: stream)
    refused = closed.write([web], part="round0", round_=0, by="builder")
    assert refused.refused and "closed-book" in refused.refused[0][1][0]
    opened = _door(tmp_path / "open", _FreeSession(), lambda w, n: stream, book="open")
    taken = opened.write([web], part="round0", round_=0, by="builder")
    assert not taken.refused and taken.lines[0]["source"] == "web"


def test_a_code_action_without_a_slot_needs_source_repair(tmp_path):
    spec = SimpleNamespace(IsActive=True)
    session = _FreeSession()
    door = _door(tmp_path, session, lambda w, n: spec)
    switch = Proposal(
        "column_specification",
        f"{COLUMN}/Reflux Ratio",
        "IsActive",
        "put",
        False,
        "",
        "repair",
        "pair:test",
        "switch",
    )
    result = door.write([wr.DoorItem(switch)], part="column", round_=0, by="code")
    assert not result.refused and spec.IsActive is False
    agent = wr.DoorItem(replace(switch, source="llm", ref="c9"))
    refused = door.write([agent], part="column", round_=1, by="builder")
    assert refused.refused and "no template slot" in refused.refused[0][1][0]


def test_writes_with_the_solver_free_carry_hold_0(tmp_path):
    stream = SimpleNamespace(Temperature=_Var(50.0))
    session = _FreeSession()
    door = _door(tmp_path, session, lambda w, n: stream)
    result = door.write(
        _feed_items()[:1], part="column", round_=0, by="code", held=False
    )
    assert result.lines[0]["hold"] == 0 and session.holds == 0


def test_a_logged_block_logs_each_call_and_refuses_an_unverified_member(tmp_path):
    events = []
    door = _door(tmp_path, _FreeSession(), lambda w, n: None, events=events)
    calls = []
    record = {
        "object_kind": "material_stream",
        "object_name": "S1",
        "member": "Temperature.SetValue",
        "access": "call",
        "value": 40.0,
        "unit": "C",
        "source": "rule",
        "ref": "a_step",
    }
    with door.block(
        "a step's sequence", part="reaction", round_=2, by="step:reaction"
    ) as block:
        assert block.call("first", lambda: calls.append(1) or "done", record) == "done"
        with pytest.raises(wr.DoorRefused):
            block.call(
                "unverified",
                lambda: calls.append(2),
                {**record, "object_kind": "made_up_kind", "member": "MadeUp"},
            )
        with pytest.raises(RuntimeError):
            block.call(
                "raises", lambda: (_ for _ in ()).throw(RuntimeError("COM")), record
            )
    lines = _jsonl(tmp_path / "loop" / "r1" / "write_log.jsonl")
    assert [x["label"] for x in lines] == ["first", "unverified", "raises"]
    assert [x["ok"] for x in lines] == [True, False, False]
    assert all(
        x["block"] == "a step's sequence" and x["by"] == "step:reaction" for x in lines
    )
    assert calls == [1]
    kinds = [e for e, _ in events]
    assert kinds[0] == "block_begin" and kinds[-1] == "block_end"
    assert kinds.count("block_call_begin") == 2 and "block_call_refused" in kinds


class _Unreadable:
    """An object whose reads raise, as HYSYS does for some reads in some states."""

    def __init__(self, member):
        object.__setattr__(self, "member", member)

    def __setattr__(self, name, value):
        pass

    def __getattr__(self, name):
        raise RuntimeError(f"E_FAIL on {name}")


def test_a_read_back_that_the_registry_records_as_failing_is_not_a_failed_write(
    tmp_path,
):
    """GoalValue's read is negative while the column is unsolved (round 0): not read."""
    door = _door(tmp_path, _FreeSession(), lambda w, n: _Unreadable("GoalValue"))
    goal = Proposal(
        "column_specification",
        f"{COLUMN}/Comp Fraction",
        "GoalValue",
        "put",
        0.9,
        "",
        "answer",
        "a1",
        "x:final_purity",
    )
    slot = tpl.slot("distillation", "final_purity")
    result = door.write(
        [wr.DoorItem(goal, slot)], part="round0", round_=0, by="builder"
    )
    (line,) = result.lines
    assert line["ok"] and line["read_back_ok"] is None
    assert "column_specification.GoalValue.get.2" in line["read_back"]["negative"]
    assert not result.failed


def test_a_read_back_without_a_recorded_failure_that_raises_is_a_failed_write(tmp_path):
    door = _door(tmp_path, _FreeSession(), lambda w, n: _Unreadable("SplitsValue"))
    split = Proposal(
        "tee",
        "TEE-1",
        "SplitsValue",
        "put",
        [0.9, 0.1],
        "",
        "llm",
        "c3",
        "TEE-1:splits",
    )
    item = wr.DoorItem(split, tpl.slot("teeop", "splits"), "a made-up split")
    result = door.write([item], part="round0", round_=0, by="builder", call_id="c3")
    (line,) = result.lines
    assert line["read_back_ok"] is False and result.failed == [line]


class _TimeoutSession(_FreeSession):
    """A session whose deadline fires at its n-th use (review 4, item 1)."""

    def __init__(self, fire_at, *, at_entry=False):
        super().__init__()
        self.uses, self.fire_at, self.at_entry = 0, fire_at, at_entry

    @contextmanager
    def deadline(self, seconds):
        self.uses += 1
        if self.uses == self.fire_at and self.at_entry:
            raise TimeoutError("the stand-in's deadline, before the block")
        yield
        if self.uses == self.fire_at:
            raise TimeoutError("the stand-in's deadline")


def test_a_deadline_on_free_writes_still_leaves_a_line_per_attempt(tmp_path):
    stream = SimpleNamespace(Temperature=_Var(50.0))
    door = _door(tmp_path, _TimeoutSession(fire_at=1), lambda word, name: stream)
    with pytest.raises(TimeoutError):
        door.write(_feed_items()[:1], part="column", round_=0, by="rule", held=False)
    lines = _jsonl(tmp_path / "loop" / "r1" / "write_log.jsonl")
    proposals = _jsonl(tmp_path / "loop" / "r1" / "proposals.jsonl")
    assert [x["seq"] for x in lines] == [p["written_seq"] for p in proposals] == [1]
    assert lines[0]["ok"] is True and lines[0]["read_back"] is None


def test_a_deadline_on_the_read_back_still_leaves_a_line_per_attempt(tmp_path):
    stream = SimpleNamespace(Temperature=_Var(50.0))
    session = _TimeoutSession(fire_at=2, at_entry=True)  # the read-back's deadline
    door = _door(tmp_path, session, lambda word, name: stream)
    with pytest.raises(TimeoutError):
        door.write(_feed_items()[:1], part="column", round_=0, by="rule", held=False)
    lines = _jsonl(tmp_path / "loop" / "r1" / "write_log.jsonl")
    assert [x["seq"] for x in lines] == [1] and lines[0]["read_back_ok"] is None


class _SolvingSession(_FreeSession):
    """A session whose solve settles after a given number of reads."""

    def __init__(self, solving_reads=2):
        super().__init__()
        self.left = solving_reads
        outer = self

        class _Solver:
            @property
            def IsSolving(self):  # noqa: N802 - the COM name
                outer.left -= 1
                return outer.left > 0

        self.case = SimpleNamespace(Solver=_Solver(), Flowsheet="the flowsheet")


def test_the_block_serves_the_steps_calls_hold_release_and_wait(tmp_path):
    """Review 4, item 2 (R-S1's request 1): the reaction step's ``_Steps`` form."""
    events = []
    session = _SolvingSession()
    bed = SimpleNamespace(TubeLengthValue=None)
    door = _door(
        tmp_path,
        session,
        lambda w, n: bed if (w, n) == ("operation", "Bed 1") else None,
        events=events,
    )
    door.sleep = lambda s: None
    with door.block("reaction", part="reaction", round_=1, by="step:reaction") as block:
        assert block.case is session.case
        # a read through a registry id: an event, no write-log line
        assert (
            block.call(
                "simulation_case.Flowsheet.get", lambda: block.case.Flowsheet, {}
            )
            == "the flowsheet"
        )
        assert block.hold() == 1
        block.call(
            "pfr.TubeLengthValue.put",
            lambda: setattr(bed, "TubeLengthValue", 2.5),
            {"step": "reaction", "name": "Bed 1", "value": 2.5},
        )
        with pytest.raises(wr.DoorRefused, match="with the solver free"):
            block.call(
                "condenser.CondenserType.put",
                lambda: None,
                {"name": "C-1/Condenser", "value": 1},
            )
        timing = block.release()
        assert (
            set(timing) == {"seconds", "settle_reads"} and timing["settle_reads"] >= 1
        )
        session.left = 2
        assert block.wait_idle()["settle_reads"] >= 1
        with pytest.raises(wr.DoorRefused, match="closed-book"):
            block.call(
                "pfr.TubeLengthValue.put",
                lambda: None,
                {"name": "Bed 1", "value": 3.0, "source": "web", "ref": "a page"},
            )
        with pytest.raises(wr.DoorRefused, match="needs its ref"):
            block.call(
                "pfr.TubeLengthValue.put", lambda: None, {"name": "Bed 1", "ref": " "}
            )
        with pytest.raises(ValueError, match="no registry id"):
            block.call("a free label", lambda: None, {"name": "Bed 1"})
    assert bed.TubeLengthValue == 2.5 and session.holds == 1 and session.releases == 1
    lines = _jsonl(tmp_path / "loop" / "r1" / "write_log.jsonl")
    assert [(x["object_kind"], x["member"], x["access"]) for x in lines] == [
        ("pfr", "TubeLengthValue", "put"),
        ("condenser", "CondenserType", "put"),
        ("pfr", "TubeLengthValue", "put"),
        ("pfr", "TubeLengthValue", "put"),
    ]
    first = lines[0]
    assert (first["object_name"], first["value"], first["hold"], first["ok"]) == (
        "Bed 1",
        2.5,
        1,
        True,
    )
    assert first["source"] == "rule" and first["ref"] == "reaction"
    # read back after the block's release (amendment 12, 12.2, item 1)
    assert first["read_back"] == 2.5 and first["read_back_ok"] is True
    assert [x["ok"] for x in lines] == [True, False, False, False]
    kinds = [e for e, _ in events]
    assert "block_read" in kinds and "block_hold" in kinds and "block_release" in kinds
    assert "block_idle" in kinds


class _UnsolvedGoal:
    """A specification whose goal, read through ``Goal``, raises while the column is
    unsolved (as ``GoalValue`` does: registry ``GoalValue.get.2``)."""

    def __init__(self):
        self.written = []
        outer = self

        class _Goal:
            def SetValue(self, value, unit):  # noqa: N802 - the COM name
                outer.written.append((value, unit))

            def GetValue(self, unit):  # noqa: N802 - the COM name
                raise RuntimeError("E_FAIL")

        self.Goal = _Goal()


def test_a_goal_written_through_goal_is_not_failed_when_its_read_raises(tmp_path):
    """Review 4: the start pair's goal on a column the release did not solve."""
    spec = _UnsolvedGoal()
    door = _door(tmp_path, _FreeSession(), lambda w, n: spec)
    goal = Proposal(
        "column_specification",
        f"{COLUMN}/Distillate Rate",
        "Goal.SetValue",
        "call",
        105.0,
        "kgmole/h",
        "rule",
        "templates.start_pair",
        "T-1:start_distillate_rate",
    )
    slot = tpl.slot("distillation", "start_distillate_rate")
    result = door.write([wr.DoorItem(goal, slot)], part="column", round_=0, by="rule")
    (line,) = result.lines
    assert spec.written == [(105.0, "kgmole/h")]
    assert line["ok"] is True and line["read_back_ok"] is None and not result.failed
    assert "column_specification.GoalValue.get.2" in line["read_back"]["negative"]


class _HoldingSession(_FreeSession):
    """A session that knows whether the solver is held (for a stand-in tee that drops a
    split written under the hold, as fact F1 of R-S1's note records)."""

    def __init__(self):
        super().__init__()
        self.held_now = False

    def hold(self):
        super().hold()
        self.held_now = True

    def release(self):
        super().release()
        self.held_now = False


class _DroppingTee:
    """A tee whose split written under a held solver is dropped without an error (it
    then reads back empty); with the solver free it is taken."""

    def __init__(self, session, *, always_drop=False):
        object.__setattr__(self, "session", session)
        object.__setattr__(self, "split", None)
        object.__setattr__(self, "always_drop", always_drop)
        object.__setattr__(self, "writes", [])

    @property
    def SplitsValue(self):  # noqa: N802 - the COM name
        return (-32767.0, -32767.0) if self.split is None else tuple(self.split)

    def __setattr__(self, name, value):
        if name != "SplitsValue":
            raise AttributeError(name)
        self.writes.append(("held" if self.session.held_now else "free", tuple(value)))
        if not (self.session.held_now or self.always_drop):
            object.__setattr__(self, "split", list(value))


def _split_items(stream):
    split = Proposal(
        "tee",
        "TEE-1",
        "SplitsValue",
        "put",
        [0.9, 0.1],
        "",
        "llm",
        "c-1",
        "TEE-1:splits",
    )
    return [
        wr.DoorItem(split, tpl.slot("teeop", "splits"), "a made-up split"),
        _feed_items()[0],
    ]


def test_a_tees_split_is_written_with_the_solver_free_after_the_held_batch(tmp_path):
    """R-S1's fact F1: a held split can be dropped silently; the door writes it after the
    batch's release, waits until the solver is idle, then reads it back."""
    session, events = _HoldingSession(), []
    stream = SimpleNamespace(Temperature=_Var(50.0))
    tee = _DroppingTee(session)
    door = _door(
        tmp_path,
        session,
        lambda word, name: tee if name == "TEE-1" else stream,
        events=events,
    )
    result = door.write(
        _split_items(stream), part="round0", round_=0, by="builder", call_id="c-1"
    )
    assert tee.writes == [("free", (0.9, 0.1))] and tee.split == [0.9, 0.1]
    lines = _jsonl(tmp_path / "loop" / "r1" / "write_log.jsonl")
    assert [x["member"] for x in lines] == ["Temperature.SetValue", "SplitsValue"]
    assert [x["seq"] for x in lines] == [1, 2]
    assert lines[0]["hold"] == 1 and lines[1]["hold"] == 0
    assert (
        all(x["ok"] and x["read_back_ok"] is True for x in lines) and not result.failed
    )
    names = [e for e, _ in events]
    assert names.index("release") < names.index("solver_free_writes")


def test_a_split_that_reads_back_empty_is_a_failed_write(tmp_path):
    session = _HoldingSession()
    stream = SimpleNamespace(Temperature=_Var(50.0))
    tee = _DroppingTee(session, always_drop=True)
    door = _door(
        tmp_path, session, lambda word, name: tee if name == "TEE-1" else stream
    )
    result = door.write(
        _split_items(stream), part="round0", round_=0, by="builder", call_id="c-1"
    )
    (failed,) = result.failed
    assert failed["member"] == "SplitsValue" and failed["ok"] is True
    assert (
        failed["read_back"] == [-32767.0, -32767.0] and failed["read_back_ok"] is False
    )


def test_a_split_is_refused_under_a_held_block_and_in_write_held(tmp_path):
    """The split path's review, SHOULD 1: F1's silent drop cannot come back through a
    held block or a direct ``write_held``."""
    session = _HoldingSession()
    tee = _DroppingTee(session)
    door = _door(tmp_path, session, lambda word, name: tee)
    with door.block("a step", part="column", round_=1, by="step:x", held=True) as block:
        with pytest.raises(wr.DoorRefused, match="with the solver free"):
            block.call(
                "tee.SplitsValue.put",
                lambda: setattr(tee, "SplitsValue", (0.9, 0.1)),
                {"name": "TEE-1", "value": [0.9, 0.1]},
            )
    split = Proposal(
        "tee",
        "TEE-1",
        "SplitsValue",
        "put",
        [0.9, 0.1],
        "",
        "llm",
        "c-1",
        "TEE-1:splits",
    )
    result = wr.write_held(
        session,
        lambda w, n: tee,
        [split],
        release_deadline_s=60.0,
        log=lambda e, r: None,
    )
    assert result.outcomes[0].ok is False and tee.writes == []


def test_a_refused_item_between_others_keeps_the_seqs_and_the_free_writes_need_a_free_solver(
    tmp_path,
):
    session = _HoldingSession()
    stream = SimpleNamespace(Temperature=_Var(50.0))
    tee = _DroppingTee(session)
    door = _door(
        tmp_path, session, lambda word, name: tee if name == "TEE-1" else stream
    )
    split, good = _split_items(stream)
    bad = wr.DoorItem(replace(good.proposal, source="guess"), good.slot, "no origin")
    door.write([split, bad, good], part="round0", round_=0, by="builder", call_id="c-1")
    proposals = _jsonl(tmp_path / "loop" / "r1" / "proposals.jsonl")
    assert [p["written_seq"] for p in proposals] == [2, None, 1]
    session.held_now, session.held = True, True  # a caller inside a held block
    with pytest.raises(SessionError, match="with the solver free"):
        door.write([split], part="round0", round_=1, by="builder", call_id="c-1")


# -- the read-back of a block's writes (amendment 12, 12.2, item 1) -----------------------


class _Bed:
    """A bed whose length written under a held solver is dropped at the release when
    ``drop`` is set (it then reads the value it had)."""

    def __init__(self, session, length=1.0, *, drop=False):
        self.session, self.TubeLengthValue, self.drop = session, length, drop
        self.kept = length
        session.on_release.append(self._released)

    def __setattr__(self, name, value):
        object.__setattr__(self, name, value)
        if name == "TubeLengthValue" and not getattr(self, "drop", False):
            object.__setattr__(self, "kept", value)

    def _released(self):
        object.__setattr__(self, "TubeLengthValue", self.kept)


class _ReleasingSession(_HoldingSession):
    """A holding session that runs hooks at each release and counts solver reads."""

    def __init__(self):
        super().__init__()
        self.on_release, self.reads = [], 0
        outer = self

        class _Solver:
            @property
            def IsSolving(self):  # noqa: N802 - the COM name
                outer.reads += 1
                return False

        self.case = SimpleNamespace(Solver=_Solver())

    def release(self):
        super().release()
        for hook in self.on_release:
            hook()


class _Stream:
    """A stream whose temperature keeps what ``SetValue`` writes."""

    def __init__(self):
        outer = self
        self.value = None

        class _T:
            def SetValue(self, value, unit):  # noqa: N802 - the COM name
                outer.value = value

            def GetValue(self, unit):  # noqa: N802 - the COM name
                return outer.value

        self.Temperature = _T()


def _block_door(tmp_path, session, objects, events=None):
    return _door(
        tmp_path, session, lambda word, name: objects.get((word, name)), events=events
    )


def test_a_put_in_a_free_block_is_read_back_once_the_solver_is_idle(tmp_path):
    """Seq 3 of the P4 run (a put inside a block) gets its read-back on the line."""
    events, session = [], _ReleasingSession()
    bed = _Bed(session)
    door = _block_door(tmp_path, session, {("operation", "Bed 1"): bed}, events)
    log = tmp_path / "loop" / "r1" / "write_log.jsonl"
    with door.block("geometry", part="reaction", round_=1, by="step:reaction") as block:
        block.call(
            "pfr.TubeLengthValue.put",
            lambda: setattr(bed, "TubeLengthValue", 2.5),
            {"name": "Bed 1", "value": 2.5, "unit": "m", "ref": "a rule"},
        )
        assert not log.exists()  # the line waits for its read-back
    (line,) = _jsonl(log)
    assert line["ok"] is True and line["hold"] == 0
    assert line["read_back"] == 2.5 and line["read_back_ok"] is True
    names = [e for e, _ in events]
    assert (
        names.index("block_idle")
        < names.index("block_read_back")
        < names.index("block_end")
    )
    assert session.reads >= 1


def test_a_held_blocks_values_are_read_back_after_its_release(tmp_path):
    """A value dropped at the release (as fact F1's split was) reads back false; a kept
    one reads back true; both lines carry the hold they were written under."""
    session = _ReleasingSession()
    dropped, kept = _Bed(session, drop=True), _Bed(session)
    stream = _Stream()
    door = _block_door(
        tmp_path,
        session,
        {
            ("operation", "Bed 1"): dropped,
            ("operation", "Bed 2"): kept,
            ("stream", "S1"): stream,
        },
    )
    with door.block(
        "sizing", part="reaction", round_=1, by="step:reaction", held=True
    ) as block:
        for name, bed in (("Bed 1", dropped), ("Bed 2", kept)):
            block.call(
                "pfr.TubeLengthValue.put",
                lambda bed=bed: setattr(bed, "TubeLengthValue", 4.0),
                {"name": name, "value": 4.0, "unit": "m"},
            )
        block.call(
            "material_stream.Temperature.SetValue.call.3",
            lambda: stream.Temperature.SetValue(40.0, "C"),
            {"name": "S1", "value": 40.0, "unit": "C"},
        )
    lines = _jsonl(tmp_path / "loop" / "r1" / "write_log.jsonl")
    assert [x["seq"] for x in lines] == [1, 2, 3] and {x["hold"] for x in lines} == {1}
    assert (lines[0]["read_back"], lines[0]["read_back_ok"]) == (1.0, False)
    assert (lines[1]["read_back"], lines[1]["read_back_ok"]) == (4.0, True)
    assert (lines[2]["read_back"], lines[2]["read_back_ok"]) == (40.0, True)
    assert session.releases == 1


def test_a_block_reads_what_its_opener_asks_after_each_release(tmp_path):
    """Amendment 107, 107.2, item 5: a block opened with ``after_release`` makes those
    reads after each release, once the solve has settled and the lines are read back,
    and logs them as ``block_after_release`` with the hold whose lines they follow and
    the seconds they took. A read that raises is logged by its error and the block goes
    on; nothing is read while a basis change of the block is open, nor after the
    release of a block that ends by an error; a block opened without them reads
    nothing more."""
    events, session = [], _ReleasingSession()
    bed = _Bed(session)
    door = _block_door(tmp_path, session, {("operation", "Bed 1"): bed}, events)
    asked: list[int] = []

    def reads():
        asked.append(len(asked) + 1)
        if len(asked) == 2:
            raise RuntimeError("a made-up E_FAIL")
        return {"column": {"converged": True}, "recycles": [{"recycle": "RCY-1"}]}

    opened = {"part": "reaction_closed", "round_": 1, "by": "step:reaction"}
    with door.block("reaction", **opened, after_release=reads) as block:
        for length in (2.0, 3.0):
            block.hold()
            block.call(
                "pfr.TubeLengthValue.put",
                lambda v=length: setattr(bed, "TubeLengthValue", v),
                {"name": "Bed 1", "value": length, "unit": "m"},
            )
            block.release()
        block.hold()
        block.basis_open = True  # made up: a basis change of the block stands open
        block.release()
        block.basis_open = False
    with pytest.raises(RuntimeError, match="the step's own error"):
        with door.block("reaction", **opened, held=True, after_release=reads):
            raise RuntimeError("the step's own error")
    with door.block("recycle", **opened, held=True):
        pass
    after = [r for e, r in events if e == "block_after_release"]
    assert [
        (r["hold"], r.get("column"), r.get("error"), r.get("not_read")) for r in after
    ] == [
        (1, {"converged": True}, None, None),
        (2, None, "RuntimeError: a made-up E_FAIL", None),
        (3, None, None, "a basis change is open"),
    ]
    assert after[0]["recycles"] == [{"recycle": "RCY-1"}] and asked == [1, 2]
    assert all(r["label"] == "reaction" and r["seconds"] >= 0 for r in after[:2])
    lines = _jsonl(tmp_path / "loop" / "r1" / "write_log.jsonl")
    assert [(x["hold"], x["value"]) for x in lines] == [(1, 2.0), (2, 3.0)]
    names = [e for e, _ in events]
    assert names.index("block_release") < names.index("block_after_release")
    assert session.releases == 5


def test_a_block_keeps_the_reads_after_its_last_release_for_the_step(tmp_path):
    """Amendment 110, 110.2, item 2: ``block.loop_state()`` gives the reads after the
    block's last release as the door logged them, with the hold they follow, and reads
    nothing itself; a read that raised and a release under an open basis change give
    their record too. None before the first release, after a release whose settle
    raised (no earlier state is left behind), and in a block opened without reads. A
    copy: a step's change of it leaves the door's record as it was."""
    events, session = [], _ReleasingSession()
    door = _block_door(tmp_path, session, {}, events)
    asked: list[int] = []

    def reads():
        asked.append(len(asked) + 1)
        if len(asked) == 2:
            raise RuntimeError("a made-up E_FAIL")
        return {"column": {"converged": True}, "recycles": [{"recycle": "RCY-1"}]}

    def lost():
        raise RuntimeError("a made-up lost solve")

    opened = {"part": "reaction_closed", "round_": 1, "by": "step:reaction"}
    seen = []
    with pytest.raises(RuntimeError, match="a made-up lost solve"):
        with door.block("reaction", **opened, after_release=reads) as block:
            seen.append(block.loop_state())
            block.hold()
            block.release()
            changed = block.loop_state()
            changed["column"]["converged"] = False  # the step's own copy
            seen.append(block.loop_state())
            block.hold()
            block.release()
            seen.append(block.loop_state())
            block.hold()
            block.basis_open = True  # made up: a basis change of the block stands open
            block.release()
            block.basis_open = False
            seen.append(block.loop_state())
            session.on_release.append(lost)
            block.hold()
            try:
                block.release()
            finally:
                seen.append(block.loop_state())
    session.on_release.clear()
    with door.block("recycle", **opened) as plain:
        plain.hold()
        plain.release()
        assert plain.loop_state() is None
    first, read_error, not_read = seen[1:4]
    assert seen[0] is None and seen[4] is None and asked == [1, 2]
    assert first["hold"] == 1 and first["column"] == {"converged": True}
    assert first["recycles"] == [{"recycle": "RCY-1"}] and first["seconds"] >= 0
    assert (read_error["hold"], read_error["error"]) == (
        2,
        "RuntimeError: a made-up E_FAIL",
    )
    assert (not_read["hold"], not_read["not_read"]) == (3, "a basis change is open")
    after = [r for e, r in events if e == "block_after_release"]
    assert [first, read_error, not_read] == after


def test_a_block_keeps_no_reads_after_a_release_that_raised_or_ended_it(tmp_path):
    """The review of ``block.loop_state()``, should-fix 1: after a release whose
    read-back raised (here its deadline) and after the door's release at an error end,
    the block gives None, with no earlier release's reads left behind. Nit 4: the reads
    are kept as the log holds them, by the log's own dump (a tuple as a list, an object
    by its text)."""
    events, session = [], _ReleasingSession()
    bed = _Bed(session)
    fired = []

    @contextmanager
    def deadline(seconds):
        if seconds == wr.READ_BACK_S and fired == ["armed"]:  # the second read-back
            fired.append(seconds)
            raise TimeoutError("the stand-in's read-back deadline")
        yield

    session.deadline = deadline
    door = _block_door(tmp_path, session, {("operation", "Bed 1"): bed}, events)
    door.release_deadline_s = wr.READ_BACK_S / 2  # the wait for the solver passes

    class _Named:
        def __str__(self):
            return "a made-up object"

    def reads():
        return {"column": {"converged": True, "pair": ("s1", "s2")}, "who": _Named()}

    def put(block, value):
        block.call(
            "pfr.TubeLengthValue.put",
            lambda: setattr(bed, "TubeLengthValue", value),
            {"name": "Bed 1", "value": value},
        )

    opened = {"part": "reaction_closed", "round_": 1, "by": "step:reaction"}
    with pytest.raises(TimeoutError, match="read-back deadline"):
        with door.block("reaction", **opened, after_release=reads) as block:
            block.hold()
            put(block, 2.0)
            block.release()
            kept = block.loop_state()
            block.hold()
            put(block, 3.0)
            fired.append("armed")
            block.release()
    assert fired == ["armed", wr.READ_BACK_S] and block.loop_state() is None
    with pytest.raises(RuntimeError, match="the step's own error"):
        with door.block("reaction", **opened, after_release=reads) as ended:
            ended.hold()
            ended.release()
            assert ended.loop_state()["hold"] == 3
            ended.hold()
            raise RuntimeError("the step's own error")
    assert ended.loop_state() is None and not session.held_now
    logged = [r for e, r in events if e == "block_after_release"]
    assert [r["hold"] for r in logged] == [1, 3]
    assert kept == json.loads(json.dumps(logged[0], default=str))
    assert kept["column"] == {"converged": True, "pair": ["s1", "s2"]}
    assert kept["who"] == "a made-up object" and kept["seconds"] >= 0


def test_the_reads_after_a_release_stand_under_the_read_back_deadline(tmp_path):
    """Amendment 114, 114.2, item 3: the reads after a release stand under the door's
    read-back deadline (``read_back_s``), so a read that hangs ends there and not at
    the command's watchdog. An error of the session there (the deadline's end,
    :class:`SessionTimeout`, among them) is logged in ``block_after_release`` and then
    raised, as the session is gone, and the block keeps no reads; any other error of a
    read is logged and the block goes on, as before."""
    events, session = [], _ReleasingSession()
    opened: list[float] = []

    @contextmanager
    def deadline(seconds):
        opened.append(seconds)
        try:
            yield
        finally:
            opened.pop()

    session.deadline = deadline
    door = _block_door(tmp_path, session, {}, events)
    door.release_deadline_s = wr.READ_BACK_S / 2  # the two deadlines told apart
    errors = [
        None,
        RuntimeError("a made-up E_FAIL"),
        SessionTimeout("a made-up end of the read-back deadline"),
    ]
    under: list[list[float]] = []

    def reads():
        under.append(list(opened))
        error = errors[len(under) - 1]
        if error is not None:
            raise error
        return {"column": {"converged": True}}

    opened_as = {"part": "reaction_closed", "round_": 1, "by": "step:reaction"}
    kept = []
    with pytest.raises(SessionTimeout, match="end of the read-back deadline"):
        with door.block("reaction", **opened_as, after_release=reads) as block:
            for _ in errors:
                block.hold()
                try:
                    block.release()
                finally:
                    kept.append(block.loop_state())
    assert under == [[wr.READ_BACK_S]] * 3 and opened == []
    after = [r for e, r in events if e == "block_after_release"]
    assert [(r["hold"], r.get("error")) for r in after] == [
        (1, None),
        (2, "RuntimeError: a made-up E_FAIL"),
        (3, "SessionTimeout: a made-up end of the read-back deadline"),
    ]
    assert kept[0]["column"] == {"converged": True}
    assert kept[1]["error"] == "RuntimeError: a made-up E_FAIL"
    assert kept[2] is None  # the session is gone: no reads kept


def test_a_blocks_kept_reads_stand_through_a_wait_a_free_write_and_a_hold(tmp_path):
    """Amendment 117, 117.4, item 8: the reads kept after a release stand as they were
    through a wait (``wait_idle``), a write with the solver free and its wait, and a
    hold with no release after it; the next release replaces them. A block run under a
    write's hold, which makes no release of its own, keeps none."""
    events, session = [], _ReleasingSession()
    bed = _Bed(session)
    door = _block_door(tmp_path, session, {("operation", "Bed 1"): bed}, events)
    opened = {"part": "reaction_closed", "round_": 1, "by": "step:reaction"}

    def reads():
        return {"column": {"converged": True}, "members": {"made up": True}}

    with door.block("reaction", **opened, after_release=reads) as block:
        block.hold()
        block.release()
        kept = block.loop_state()
        block.wait_idle()
        assert block.loop_state() == kept
        block.call(
            "pfr.TubeLengthValue.put",
            lambda: setattr(bed, "TubeLengthValue", 2.5),
            {"name": "Bed 1", "value": 2.5, "unit": "m", "ref": "a rule"},
        )
        block.wait_idle()
        assert block.loop_state() == kept
        block.hold()
        assert block.loop_state() == kept
        block.release()
        assert block.loop_state()["hold"] == 2
    assert kept["hold"] == 1 and kept["members"] == {"made up": True}
    under = tmp_path / "under"
    under.mkdir()
    states, seen = [], []
    session, door, seeded = _held_door(under, [])
    seed = _seed_hook(seeded, seen)

    def hook(block):
        states.append(block.loop_state())
        return seed(block)

    door.write(
        [_feed_items()[0]],
        part="round0",
        round_=0,
        by="fallback",
        under_hold=hook,
        under_hold_label="seed",
        under_hold_by="step:recycle",
    )
    assert states == [None] and seen == [("hold_no", 1, "held_now", True)]


def test_a_held_block_that_ends_normally_reads_after_its_last_release(tmp_path):
    """The review of the reads, should-fix 1: a call of ``reaction`` that returns while
    it still holds the solver is released at the block's normal end, and that release
    is read after too, once its lines are read back and before ``block_end``."""
    events, session = [], _ReleasingSession()
    bed = _Bed(session)
    door = _block_door(tmp_path, session, {("operation", "Bed 1"): bed}, events)
    asked: list[int] = []

    def reads():
        asked.append(1)
        return {"column": {"converged": True}, "recycles": []}

    opened = {"part": "reaction_closed", "round_": 1, "by": "step:reaction"}
    with door.block("reaction", **opened, held=True, after_release=reads) as block:
        block.call(
            "pfr.TubeLengthValue.put",
            lambda: setattr(bed, "TubeLengthValue", 2.0),
            {"name": "Bed 1", "value": 2.0, "unit": "m"},
        )
    after = [r for e, r in events if e == "block_after_release"]
    assert [r["hold"] for r in after] == [1] and asked == [1]
    names = [e for e, _ in events]
    assert names.index("block_read_back") < names.index("block_after_release")
    assert names.index("block_after_release") < names.index("block_end")


def test_a_call_that_writes_no_value_keeps_a_null_read_back_and_goes_in_at_once(
    tmp_path,
):
    """Seq 2 of the P4 run (a call that writes no value) may read null; it goes into the
    log at once when no earlier line waits."""
    session = _ReleasingSession()
    door = _block_door(tmp_path, session, {})
    log = tmp_path / "loop" / "r1" / "write_log.jsonl"
    with door.block("reset", part="column", round_=0, by="rule") as block:
        block.call(
            "column_flowsheet.Reset.call",
            lambda: None,
            {"object_name": "C-1", "ref": "a reset"},
        )
        (line,) = _jsonl(log)
        assert line["read_back"] is None and line["read_back_ok"] is None
    assert session.reads == 0  # nothing to read back: no wait for the solver


def test_an_object_that_no_lookup_reaches_is_named_and_a_record_may_bring_its_read(
    tmp_path,
):
    session = _ReleasingSession()
    package = SimpleNamespace(PropertyPackageName="Package A")
    door = _block_door(tmp_path, session, {})
    record = {"name": "FP-1", "value": "Package B", "ref": "a test"}
    with door.block("package", part="reaction", round_=1, by="step:reaction") as block:
        block.call(
            "fluid_package.PropertyPackageName.put",
            lambda: setattr(package, "PropertyPackageName", "Package B"),
            record,
        )
        block.call(
            "fluid_package.PropertyPackageName.put",
            lambda: None,
            {**record, "name": "FP-2", "read": lambda: package.PropertyPackageName},
        )
    unreached, read = _jsonl(tmp_path / "loop" / "r1" / "write_log.jsonl")
    assert "unreached" in unreached["read_back"] and unreached["read_back_ok"] is None
    assert read["read_back"] == "Package B" and read["read_back_ok"] is True


def test_a_kinetic_reactions_value_is_read_back_through_the_reaction_package_manager(
    tmp_path,
):
    session = _ReleasingSession()
    reaction = SimpleNamespace(ReactionPhase=0)
    asked = []

    def item(name):
        asked.append(name)
        return reaction

    session.case.BasisManager = SimpleNamespace(
        ReactionPackageManager=SimpleNamespace(Reactions=SimpleNamespace(Item=item))
    )
    door = _block_door(tmp_path, session, {})
    with door.block(
        "law", part="reaction", round_=1, by="step:reaction", held=True
    ) as block:
        block.call(
            "kinetic_reaction.ReactionPhase.put",
            lambda: setattr(reaction, "ReactionPhase", 1),
            {"name": "Rxn-1", "value": 1, "ref": "a rule"},
        )
    (line,) = _jsonl(tmp_path / "loop" / "r1" / "write_log.jsonl")
    assert line["read_back"] == 1 and line["read_back_ok"] is True
    assert asked == ["Rxn-1"]  # a fresh handle by name, after the release


def test_a_member_written_twice_before_its_read_back_names_the_later_line(tmp_path):
    session = _ReleasingSession()
    bed = _Bed(session)
    door = _block_door(tmp_path, session, {("operation", "Bed 1"): bed})
    with door.block(
        "trials", part="reaction", round_=1, by="step:reaction", held=True
    ) as block:
        for length in (2.0, 3.0):
            block.call(
                "pfr.TubeLengthValue.put",
                lambda v=length: setattr(bed, "TubeLengthValue", v),
                {"name": "Bed 1", "value": length, "unit": "m"},
            )
    first, second = _jsonl(tmp_path / "loop" / "r1" / "write_log.jsonl")
    assert first["read_back"] == {"overwritten_by": 2} and first["read_back_ok"] is None
    assert second["read_back"] == 3.0 and second["read_back_ok"] is True


def test_free_values_are_read_back_before_a_new_hold_and_lines_keep_their_order(
    tmp_path,
):
    events, session = [], _ReleasingSession()
    bed = _Bed(session)
    door = _block_door(tmp_path, session, {("operation", "Bed 1"): bed}, events)
    with door.block("steps", part="reaction", round_=1, by="step:reaction") as block:
        block.call(
            "pfr.TubeLengthValue.put",
            lambda: setattr(bed, "TubeLengthValue", 2.0),
            {"name": "Bed 1", "value": 2.0},
        )
        with pytest.raises(wr.DoorRefused):
            block.call(
                "pfr.TubeLengthValue.put", lambda: None, {"name": "Bed 1", "ref": ""}
            )
        block.hold()
        block.call(
            "pfr.TubeLengthValue.put",
            lambda: setattr(bed, "TubeLengthValue", 5.0),
            {"name": "Bed 1", "value": 5.0},
        )
        block.release()
    lines = _jsonl(tmp_path / "loop" / "r1" / "write_log.jsonl")
    assert [x["seq"] for x in lines] == [1, 2, 3]
    assert [x["read_back_ok"] for x in lines] == [True, None, True]
    assert [x["hold"] for x in lines] == [0, 0, 1]
    names = [e for e, _ in events]
    assert names.index("block_read_back") < names.index("block_hold")


def test_a_block_that_ends_by_an_error_writes_its_lines_without_a_read_back(tmp_path):
    events, session = [], _ReleasingSession()
    bed = _Bed(session)
    door = _block_door(tmp_path, session, {("operation", "Bed 1"): bed}, events)
    with pytest.raises(RuntimeError, match="the step's own error"):
        with door.block(
            "a step", part="reaction", round_=1, by="step:reaction", held=True
        ):
            raise RuntimeError("the step's own error")
    with pytest.raises(RuntimeError, match="the step's own error"):
        with door.block(
            "another", part="reaction", round_=1, by="step:reaction", held=True
        ) as block:
            block.call(
                "pfr.TubeLengthValue.put",
                lambda: setattr(bed, "TubeLengthValue", 2.0),
                {"name": "Bed 1", "value": 2.0},
            )
            raise RuntimeError("the step's own error")
    (line,) = _jsonl(tmp_path / "loop" / "r1" / "write_log.jsonl")
    assert line["ok"] is True
    assert line["read_back"] == {"not_read": "the block ended by an error"}
    assert line["read_back_ok"] is None
    assert session.releases == 2 and not session.held_now
    read = [r for e, r in events if e == "block_read_back"]
    assert read and read[-1]["read"] is False


def test_a_read_back_deadline_in_a_block_still_writes_every_line(tmp_path):
    session = _ReleasingSession()
    bed = _Bed(session)
    fired = []

    @contextmanager
    def deadline(seconds):
        if seconds == wr.READ_BACK_S and not fired:  # the read-back's, at its start
            fired.append(seconds)
            raise TimeoutError("the stand-in's read-back deadline")
        yield

    session.deadline = deadline
    door = _block_door(tmp_path, session, {("operation", "Bed 1"): bed})
    door.release_deadline_s = wr.READ_BACK_S / 2  # the wait for the solver passes
    with pytest.raises(TimeoutError):
        with door.block("geometry", part="reaction", round_=1, by="step:reaction") as b:
            b.call(
                "pfr.TubeLengthValue.put",
                lambda: setattr(bed, "TubeLengthValue", 2.0),
                {"name": "Bed 1", "value": 2.0},
            )
    (line,) = _jsonl(tmp_path / "loop" / "r1" / "write_log.jsonl")
    assert line["seq"] == 1 and line["ok"] is True and fired
    assert line["read_back"] == {"not_read": "the read-back ended (TimeoutError)"}
    assert line["read_back_ok"] is None


# -- the review of the read-back (amendment 12, 12.2, item 1) ------------------------------


def test_an_object_written_by_its_name_is_read_back_by_its_name(tmp_path):
    """Finding 1: a reaction set is attached as an object and logged by its name (as
    R-S1's step does); the read-back compares the object's name."""
    session = _ReleasingSession()
    beds = {name: SimpleNamespace(ReactionSet=None) for name in ("Bed 1", "Bed 2")}
    door = _block_door(
        tmp_path, session, {("operation", name): bed for name, bed in beds.items()}
    )
    with door.block(
        "attach", part="reaction", round_=1, by="step:reaction", held=True
    ) as block:
        for name, attached in (("Bed 1", "Set A"), ("Bed 2", "Set B")):
            block.call(
                "pfr.ReactionSet.put",
                lambda bed=beds[name], s=attached: setattr(
                    bed, "ReactionSet", SimpleNamespace(name=s)
                ),
                {"name": name, "value": "Set A", "ref": "the attach"},
            )
    right, wrong = _jsonl(tmp_path / "loop" / "r1" / "write_log.jsonl")
    assert (right["read_back"], right["read_back_ok"]) == ("Set A", True)
    assert (wrong["read_back"], wrong["read_back_ok"]) == ("Set B", False)


class _BasisManager:
    """A basis manager whose ``EndBasisChange`` raises ``fails`` times, and a reaction
    package manager that counts the reactions it is asked for."""

    def __init__(self, reaction, *, fails=0):
        self.fails, self.asked = fails, []

        def item(name):
            self.asked.append(name)
            return reaction

        self.ReactionPackageManager = SimpleNamespace(
            Reactions=SimpleNamespace(Item=item)
        )

    def StartBasisChange(self):  # noqa: N802 - the COM name
        pass

    def EndBasisChange(self):  # noqa: N802 - the COM name
        if self.fails:
            self.fails -= 1
            raise RuntimeError("EndBasisChange failed")


def _law_block(door, bm, reaction):
    """R-S1's order in one held block: the change, a value of the law, its end (which may
    raise: then an undo tries the end once more and releases, as R-S1's step does)."""
    with door.block(
        "law", part="reaction", round_=1, by="step:reaction", held=True
    ) as block:
        block.call("basis_manager.StartBasisChange.call", bm.StartBasisChange, {})
        block.call(
            "kinetic_reaction.ReactionPhase.put",
            lambda: setattr(reaction, "ReactionPhase", 1),
            {"name": "Rxn-1", "value": 1, "ref": "a rule"},
        )
        try:
            block.call("basis_manager.EndBasisChange.call", bm.EndBasisChange, {})
        except RuntimeError:
            with pytest.raises(RuntimeError):
                block.call("basis_manager.EndBasisChange.call", bm.EndBasisChange, {})
            block.release()


def test_nothing_is_read_while_a_basis_change_of_the_block_is_open(tmp_path):
    """Finding 2: an undo whose EndBasisChange fails releases the solver with the change
    still open; the door then reads nothing (no Reactions.Item), and says why."""
    session = _ReleasingSession()
    reaction = SimpleNamespace(ReactionPhase=0)
    bm = _BasisManager(reaction, fails=2)
    session.case.BasisManager = bm
    door = _block_door(tmp_path, session, {})
    _law_block(door, bm, reaction)
    lines = _jsonl(tmp_path / "loop" / "r1" / "write_log.jsonl")
    (law,) = [x for x in lines if x["member"] == "ReactionPhase"]
    assert law["read_back"] == {"not_read": "a basis change is open"}
    assert law["read_back_ok"] is None and bm.asked == []
    assert [x["seq"] for x in lines] == [1, 2, 3, 4] and session.releases == 1


def test_after_the_basis_change_ends_the_law_is_read_back(tmp_path):
    session = _ReleasingSession()
    reaction = SimpleNamespace(ReactionPhase=0)
    bm = _BasisManager(reaction)
    session.case.BasisManager = bm
    door = _block_door(tmp_path, session, {})
    _law_block(door, bm, reaction)
    lines = _jsonl(tmp_path / "loop" / "r1" / "write_log.jsonl")
    (law,) = [x for x in lines if x["member"] == "ReactionPhase"]
    assert law["read_back"] == 1 and law["read_back_ok"] is True
    assert bm.asked == ["Rxn-1"]


def test_a_value_write_whose_record_gives_no_value_keeps_its_read_unjudged(tmp_path):
    """Finding 3: with no value in the record the read is kept and not judged."""
    session = _ReleasingSession()
    bed = _Bed(session)
    door = _block_door(tmp_path, session, {("operation", "Bed 1"): bed})
    with door.block("geometry", part="reaction", round_=1, by="step:reaction") as block:
        block.call(
            "pfr.TubeLengthValue.put",
            lambda: setattr(bed, "TubeLengthValue", 2.0),
            {"name": "Bed 1", "unit": "m"},
        )
    (line,) = _jsonl(tmp_path / "loop" / "r1" / "write_log.jsonl")
    assert line["read_back"] == {
        "read": 2.0,
        "unjudged": "the call's record gives no value",
    }
    assert line["read_back_ok"] is None


def test_the_door_takes_no_other_write_or_block_while_a_block_is_open(tmp_path):
    """Note 4: a write or a second block inside an open block would put its lines before
    the block's waiting ones; both are refused, and the door is free after the block."""
    session = _ReleasingSession()
    bed = _Bed(session)
    door = _block_door(tmp_path, session, {("operation", "Bed 1"): bed})
    with door.block("first", part="reaction", round_=1, by="step:reaction") as block:
        block.call(
            "pfr.TubeLengthValue.put",
            lambda: setattr(bed, "TubeLengthValue", 2.0),
            {"name": "Bed 1", "value": 2.0},
        )
        with pytest.raises(SessionError, match="is open"):
            door.write([], part="reaction", round_=1, by="rule")
        with pytest.raises(SessionError, match="is open"):
            with door.block("second", part="reaction", round_=1, by="rule"):
                pass
    with door.block("third", part="reaction", round_=1, by="rule"):
        pass
    (line,) = _jsonl(tmp_path / "loop" / "r1" / "write_log.jsonl")
    assert line["seq"] == 1 and line["read_back_ok"] is True


def test_a_block_takes_no_call_and_no_hold_after_its_end(tmp_path):
    """Note 6: a call after the block's end is refused and logged at once."""
    session = _ReleasingSession()
    bed = _Bed(session)
    door = _block_door(tmp_path, session, {("operation", "Bed 1"): bed})
    with door.block("ended", part="reaction", round_=1, by="step:reaction") as block:
        pass
    with pytest.raises(wr.DoorRefused, match="the block has ended"):
        block.call(
            "pfr.TubeLengthValue.put",
            lambda: setattr(bed, "TubeLengthValue", 2.0),
            {"name": "Bed 1", "value": 2.0},
        )
    with pytest.raises(SessionError, match="has ended"):
        block.hold()
    (line,) = _jsonl(tmp_path / "loop" / "r1" / "write_log.jsonl")
    assert line["ok"] is False and "the block has ended" in line["error"]["text"]
    assert bed.TubeLengthValue == 1.0 and session.holds == 0


def test_a_free_block_whose_case_is_gone_ends_without_a_wait(tmp_path):
    """Note 7: HYSYS ended inside the block and the step caught its error; the block's
    end writes the lines without a read and raises nothing."""
    session = _ReleasingSession()
    bed = _Bed(session)
    door = _block_door(tmp_path, session, {("operation", "Bed 1"): bed})
    with door.block("geometry", part="reaction", round_=1, by="step:reaction") as block:
        block.call(
            "pfr.TubeLengthValue.put",
            lambda: setattr(bed, "TubeLengthValue", 2.0),
            {"name": "Bed 1", "value": 2.0},
        )
        session.case = None
    (line,) = _jsonl(tmp_path / "loop" / "r1" / "write_log.jsonl")
    assert line["read_back"] == {"not_read": "no case is open"}
    assert line["read_back_ok"] is None and session.reads == 0


class _ComError(Exception):
    """A COM error with its HRESULT, as pywin32's ``com_error`` carries it."""

    def __init__(self, hresult):
        super().__init__(hresult, "stand-in", None, None)
        self.hresult = hresult


def test_a_read_that_raises_because_hysys_is_gone_reads_null(tmp_path):
    """Note 7: after a deadline's kill a read raises RPC_S_CALL_FAILED; that tells nothing
    of the write."""
    session = _ReleasingSession()
    door = _block_door(tmp_path, session, {})

    def gone():
        raise _ComError(-2147023170)

    with door.block("package", part="reaction", round_=1, by="step:reaction") as block:
        block.call(
            "fluid_package.PropertyPackageName.put",
            lambda: None,
            {"name": "FP-1", "value": "Package B", "ref": "a test", "read": gone},
        )
    (line,) = _jsonl(tmp_path / "loop" / "r1" / "write_log.jsonl")
    assert line["read_back"]["not_read"] == "HYSYS is gone"
    assert line["read_back_ok"] is None


def test_a_bare_setvalue_is_read_back_through_getvalue(tmp_path):
    """Note 8: ``real_variable.SetValue`` is read back through ``GetValue``."""
    session = _ReleasingSession()
    door = _block_door(tmp_path, session, {})
    with door.block("a variable", part="column", round_=1, by="rule") as block:
        block.call(
            "real_variable.SetValue.call",
            lambda: None,
            {
                "name": "V-1",
                "value": 2.0,
                "unit": "kPa",
                "ref": "a rule",
                "obj": _Var(2.0),
            },
        )
    (line,) = _jsonl(tmp_path / "loop" / "r1" / "write_log.jsonl")
    assert line["read_back"] == 2.0 and line["read_back_ok"] is True


def test_the_door_keeps_every_proposal_it_wrote_in_order(tmp_path):
    """Task 9: the export's base reads take the written slots from ``Door.written``: every
    proposal written without an error, across the door's writes; a refused one is not."""
    stream = SimpleNamespace(Temperature=_Var(12.0))
    door = _door(tmp_path, _FreeSession(), lambda word, name: stream)
    good = _feed_items()[0]
    wrong_unit = wr.DoorItem(
        replace(good.proposal, unit="K"), good.slot, "a wrong unit"
    )
    first = door.write([good], part="round0", round_=0, by="builder")
    door.write([wrong_unit], part="round0", round_=0, by="builder")
    later = replace(good.proposal, value=60.0)
    door.write(
        [wr.DoorItem(later, good.slot, "again")], part="column", round_=1, by="builder"
    )
    assert first.written == [good.proposal]
    assert door.written == [good.proposal, later]


# -- task 11: a step's calls under a write's own hold (STRUCTURE.md 6.1, part 1) -----------


def _seed_hook(stream, seen, *, value=31.0, raise_after=False):
    """A stand-in of a step that runs inside the write's hold (the long order's seed of
    every Recycle): one value written through the block, what it saw, its record."""

    def hook(block):
        seen.append(("hold_no", block.hold_no, "held_now", block.door.session.held_now))
        block.call(
            "material_stream.Temperature.SetValue.call.3",
            lambda: stream.Temperature.SetValue(value, "C"),
            {"name": "S9", "value": value, "unit": "C", "ref": "a made-up seed"},
        )
        if raise_after:
            raise RuntimeError("a made-up failure of the step")
        return {"step": "recycle", "ok": True}

    return hook


def _held_door(tmp_path, events):
    session = _ReleasingSession()
    feed, seeded = SimpleNamespace(Temperature=_Var(50.0)), _Stream()
    objects = {"S1": feed, "S9": seeded}
    door = _door(tmp_path, session, lambda word, name: objects.get(name), events=events)
    return session, door, seeded


def test_a_step_under_a_writes_hold_runs_before_its_one_release(tmp_path):
    """Task 11 (R-S1's request line 1; STRUCTURE.md 6.1, part 1): round 0's held values,
    then the step's calls under the same hold, then one release. The step's lines take
    the seqs after the held writes, carry the write's hold and the step's ``by``, and are
    read back after the release, after the held lines; the step's return value is the
    result's ``under_hold``."""
    events, seen = [], []
    session, door, seeded = _held_door(tmp_path, events)
    result = door.write(
        [_feed_items()[0]],
        part="round0",
        round_=0,
        by="fallback",
        under_hold=_seed_hook(seeded, seen),
        under_hold_label="seed",
        under_hold_by="step:recycle",
    )
    assert seen == [("hold_no", 1, "held_now", True)]
    assert (session.holds, session.releases) == (1, 1) and not session.held_now
    assert result.under_hold == {"step": "recycle", "ok": True}
    lines = _jsonl(tmp_path / "loop" / "r1" / "write_log.jsonl")
    assert [x["seq"] for x in lines] == [1, 2] and [x["hold"] for x in lines] == [1, 1]
    assert [x["by"] for x in lines] == ["fallback", "step:recycle"]
    assert lines[1]["block"] == "seed" and lines[1]["part"] == "round0"
    assert all(x["ok"] and x["read_back_ok"] is True for x in lines)
    assert [x["seq"] for x in result.lines] == [1] and not result.failed
    names = [e for e, _ in events]
    assert (
        names.index("hold")
        < names.index("block_begin")
        < names.index("release")
        < names.index("block_read_back")
        < names.index("block_end")
    )
    assert door.open_block is None


def test_the_step_under_a_writes_hold_takes_no_hold_or_release_of_its_own(tmp_path):
    events, seen = [], []
    session, door, seeded = _held_door(tmp_path, events)
    seed = _seed_hook(seeded, seen)

    def hook(block):
        with pytest.raises(SessionError, match="hold"):
            block.release()
        with pytest.raises(SessionError, match="hold"):
            block.hold()
        return seed(block)

    door.write(
        [_feed_items()[0]], part="round0", round_=0, by="fallback", under_hold=hook
    )
    assert (session.holds, session.releases) == (1, 1)


def test_a_step_that_fails_under_a_writes_hold_still_gets_the_one_release(tmp_path):
    """The release is made whatever the step does; every line goes in without a
    read-back, and the step's error goes on to the caller."""
    events, seen = [], []
    session, door, seeded = _held_door(tmp_path, events)
    with pytest.raises(RuntimeError, match="made-up failure"):
        door.write(
            [_feed_items()[0]],
            part="round0",
            round_=0,
            by="fallback",
            under_hold=_seed_hook(seeded, seen, raise_after=True),
        )
    assert (session.holds, session.releases) == (1, 1) and not session.held_now
    lines = _jsonl(tmp_path / "loop" / "r1" / "write_log.jsonl")
    assert [x["seq"] for x in lines] == [1, 2]
    assert all(x["ok"] and x["read_back_ok"] is None for x in lines)
    assert door.open_block is None and "block_end" in [e for e, _ in events]


def test_a_step_under_a_writes_hold_runs_with_no_held_value_too(tmp_path):
    events, seen = [], []
    session, door, seeded = _held_door(tmp_path, events)
    result = door.write(
        [],
        part="round0",
        round_=0,
        by="fallback",
        under_hold=_seed_hook(seeded, seen),
    )
    assert seen == [("hold_no", 1, "held_now", True)]
    assert (session.holds, session.releases) == (1, 1)
    assert result.under_hold["ok"] is True
    (line,) = _jsonl(tmp_path / "loop" / "r1" / "write_log.jsonl")
    assert line["seq"] == 1 and line["read_back_ok"] is True


def test_a_write_with_a_step_under_its_hold_takes_no_free_value(tmp_path):
    """A tee's split goes with the solver free after the release: the caller writes it
    in a write of its own after this one (6.1, part 1), so a write with a step under its
    hold refuses it before any write; so does a write that holds nothing."""
    events, seen = [], []
    session, door, seeded = _held_door(tmp_path, events)
    hook = _seed_hook(seeded, seen)
    with pytest.raises(ValueError, match="solver free"):
        door.write(
            _split_items(seeded),
            part="round0",
            round_=0,
            by="fallback",
            call_id="c-1",
            under_hold=hook,
        )
    with pytest.raises(ValueError, match="hold"):
        door.write(
            [_feed_items()[0]],
            part="round0",
            round_=0,
            by="fallback",
            held=False,
            under_hold=hook,
        )
    assert seen == [] and (session.holds, session.releases) == (0, 0)
    assert not (tmp_path / "loop" / "r1" / "write_log.jsonl").exists()


def test_a26_the_door_holds_an_llm_values_ref_against_its_writes_call_id(tmp_path):
    """Amendment 26, 26.5, item 6 (a): the door gives the check the call id of each
    write (an item's own when it names who gives it). A value of source ``llm`` is
    written only under the ref that is that call id; under the model's own label, or in
    a write that names no call, it is refused and not written."""
    stream = SimpleNamespace(Temperature=_Var(50.0))
    good = _feed_items()[0]

    def llm(ref, **who):
        return wr.DoorItem(
            replace(good.proposal, source="llm", ref=ref),
            good.slot,
            "an estimate",
            **who,
        )

    door = _door(tmp_path, _FreeSession(), lambda w, n: stream)
    labels = {"part": "round0", "round_": 0, "by": "builder"}
    label = door.write([llm("estimate-1")], call_id="A1-2", **labels)
    assert label.lines == [] and any(
        "'A1-2'" in p and "'estimate-1'" in p for p in label.refused[0][1]
    )
    no_call = door.write([llm("A1-2")], **labels)
    assert no_call.lines == [] and any(
        "no model call" in p for p in no_call.refused[0][1]
    )
    taken = door.write([llm("A1-2")], call_id="A1-2", **labels)
    own = door.write(
        [llm("builder-3", by="builder", call_id="builder-3")], call_id="A1-2", **labels
    )
    assert not taken.refused and not own.refused
    assert [(x["ref"], x["call_id"]) for x in (*taken.lines, *own.lines)] == [
        ("A1-2", "A1-2"),
        ("builder-3", "builder-3"),
    ]


# -- the door's clock (amendment 87, 87.3) --------------------------------------------------


def test_the_doors_time_left_never_raises(tmp_path):
    """The door's ``time_left`` (amendment 87, 87.3; R-S1's (q2) reads it before each
    further pass of mode ``closed_loop``): nan with no source, and where the source gives
    no number or raises; a number as it is, a negative one or -inf past the deadline
    (R-S1's step holds a further pass back on those, none on nan). A door starts with no
    source and with no raised deadline of a loop."""
    door = _door(tmp_path, _HeldSession(), lambda word, name: None)
    assert door.time_source is None and door.loop_deadline_s is None
    assert math.isnan(door.time_left())
    for given in (12.5, -3, float("-inf"), 0):
        door.time_source = lambda g=given: g
        assert door.time_left() == float(given)

    def failing():
        raise RuntimeError("the clock fails")

    for source in (lambda: None, lambda: "soon", lambda: float("nan"), failing):
        door.time_source = source
        assert math.isnan(door.time_left())
