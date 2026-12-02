"""Stand-in tests of ``spec_loop.writer`` and ``spec_loop.status`` (stream B-S1, step 6).

On :class:`fake_spec_flowsheet.FakeSpecFlowsheet`: writes made in the hold are solved on
release; a valve with no outlet specification leaves its product unknown and the report
names it; one failed write does not stop the others; a release that outlasts its
deadline raises ``SessionTimeout`` with a logged event. Numbers are made up.
"""

from __future__ import annotations

from contextlib import contextmanager
from types import SimpleNamespace

import pytest

from sketch2sim.optim.hysys import SessionTimeout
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
