"""Stand-in tests of ``spec_loop.writer`` and ``spec_loop.status`` (stream B-S1, step 6).

On :class:`fake_spec_flowsheet.FakeSpecFlowsheet`: writes made in the hold are solved on
release; a valve with no outlet specification leaves its product unknown and the report
names it; one failed write does not stop the others; a release that outlasts its
deadline raises ``SessionTimeout`` with a logged event. Numbers are made up.
"""

from __future__ import annotations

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
            20.0,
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
            20.0,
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
    result = door.write([item], part="round0", round_=0, by="builder")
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
    door = _door(tmp_path, session, lambda w, n: None, events=events)
    door.sleep = lambda s: None
    bed = SimpleNamespace(TubeLengthValue=None)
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
    result = door.write(_split_items(stream), part="round0", round_=0, by="builder")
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
    result = door.write(_split_items(stream), part="round0", round_=0, by="builder")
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
    door.write([split, bad, good], part="round0", round_=0, by="builder")
    proposals = _jsonl(tmp_path / "loop" / "r1" / "proposals.jsonl")
    assert [p["written_seq"] for p in proposals] == [2, None, 1]
    session.held_now, session.held = True, True  # a caller inside a held block
    with pytest.raises(SessionError, match="with the solver free"):
        door.write([split], part="round0", round_=1, by="builder")
