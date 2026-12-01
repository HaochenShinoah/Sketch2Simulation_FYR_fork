"""Tests of D0's executor, stage 1 (sketch2sim.optim.completion_exec), on the stand-in.

The stand-in (``standin_fork_build.py``) is the fork's unsolved cs4 build as HYSYS
shows it when it is opened. No HYSYS and no Windows process is touched. The guard
``no_real_hysys``, imported by name below, is autouse in this module: in each test
the real ``DispatchEx`` and the real process table refuse. The renderings tested are
those of the brief of D0's executor, stage 1, approved by Haochen on 2026-11-27.
"""

from __future__ import annotations

import ast
import copy
import inspect
import json
import sys
from pathlib import Path

import pytest

from sketch2sim.optim import completion_exec
from sketch2sim.optim.completion import (
    CompletionError,
    NameResolutionError,
    built_case,
    handle_table,
    ir_graph,
    name_map,
    plan_completion,
)
from sketch2sim.optim.completion_exec import (
    MEMBERS,
    VERIFIED,
    built_case_data,
    change_basis,
    handle_table_inputs,
    operation_matches,
    read_case,
    structure_operations,
)
from sketch2sim.optim.hysys import HysysSession, SessionTimeout
from tests.optim import standin_fork_build as standin
from tests.optim.standin_fork_build import (
    GUARDED,
    PID,
    RealHysysRefused,
    StandinComError,
    StandinTable,
    load_inventory,
    no_real_hysys,  # noqa: F401 - the autouse guard
    refuse_real_hysys,
    standin_session,
)

FIXTURES = Path(__file__).parent / "fixtures" / "cs4"
REGISTRY = Path(completion_exec.__file__).parent / "hysys" / "hysys_com_facts.json"

# components.required of the design basis (MANIFEST_SCHEMAS.md section 1)
CS4_REQUIRED = ["Hydrogen", "Methane", "Benzene", "Toluene"]
# the seven energy streams probe 11 created (probe11_20261113_011736.jsonl, record
# A.substituted), keyed by IR unit id
CS4_ENERGY = {
    "P-101A/B": "Q-P-101AB",
    "E-101": "Q-E-101",
    "H-101": "Q-H-101",
    "C-101A/B": "Q-C-101AB",
    "E-102": "Q-E-102",
    "E-103": "Q-E-103",
    "E-105": "Q-E-105",
}
R101_STREAMS = {"feed": "S6", "cold_shot": "S7", "product": "S9"}


def load(name: str):
    return json.loads((FIXTURES / name).read_text(encoding="utf-8"))


@pytest.fixture(scope="module")
def graph():
    return ir_graph(load("step7_unit_view.json"))


@pytest.fixture(scope="module")
def topology():
    return load("step9_topology.json")["units"]


@pytest.fixture()
def opened():
    return standin_session()


@pytest.fixture()
def reading(opened):
    session, _ = opened
    return read_case(session)


@pytest.fixture()
def names(graph, topology, reading):
    return name_map(graph, topology, reading.energy_streams)


@pytest.fixture()
def built(reading, names):
    return built_case(built_case_data(reading, names.units))


@pytest.fixture()
def plan(graph, names, built):
    block = copy.deepcopy(load("completion_block.json"))
    for entry in block["substitute_units"]:
        if entry["unit_id"] == "R-101":
            entry["streams"] = dict(R101_STREAMS)
    return plan_completion(graph, names, built, block, CS4_REQUIRED, built_names(built))


def built_names(built):
    # the components of the package as read back: the stand-in's eight
    return load("standin_fork_case.json")["fluid_packages"][0]["components"]


# -- the guard ----------------------------------------------------------------------


def test_a_session_built_without_arguments_is_refused_at_construction():
    # the default process table is the real one: refused before any table call
    with pytest.raises(RealHysysRefused):
        HysysSession()


def test_the_real_dispatch_is_refused_too():
    table = StandinTable()
    session = HysysSession(table)  # no dispatch given: the default is the real one
    with pytest.raises(RealHysysRefused):
        session.start()
    assert table.threads == {}


def test_the_guard_replaces_every_name_for_the_length_of_a_test():
    import importlib

    for module, name in GUARDED:
        assert getattr(importlib.import_module(module), name) is refuse_real_hysys


# -- the stand-in is strict ------------------------------------------------------------


def test_the_stand_in_offers_only_the_members_d0_uses(opened, tmp_path):
    session, world = opened
    case = session.case
    flowsheet = case.Flowsheet
    pump = flowsheet.Operations.Item("P-101AB Toluene Feed Pumps")
    with pytest.raises(AttributeError):
        pump.FeedStream  # a single-port side is read by elimination, not by a get
    with pytest.raises(StandinComError):
        pump.FeedStream = "Drum Liquid"  # a put takes a stream object, not a name
    with pytest.raises(AttributeError):
        pump.Product = flowsheet.MaterialStreams.Item("Drum Liquid")  # no such port
    with pytest.raises(AttributeError):
        case.Solver.CanSolve  # not a verified get
    with pytest.raises(StandinComError):
        flowsheet.Operations.Add("Tee 2", "teeop")  # D0 adds no tee
    with pytest.raises(StandinComError):
        flowsheet.MaterialStreams.Add("toluene")  # taken, compared without case
    package = case.BasisManager.FluidPackages.Item(0)
    with pytest.raises(StandinComError):
        package.Components.Add("Benzene")  # verified only inside a basis change
    with pytest.raises(StandinComError):
        case.BasisManager.FluidPackages.Item(1)


# -- the stand-in's write side: one test per behaviour it models from the registry ------


def column_of(session):
    flowsheet = session.case.Flowsheet
    col = flowsheet.Operations.Item("T-101 Benzene Column")
    cf = col.ColumnFlowsheet
    return flowsheet, col, cf, cf.Operations.Item("Main Tower")


def test_a_held_save_writes_only_on_an_unmodified_case(tmp_path):
    # registry SaveAs.call.3 (held, unmodified: the file is written) and .call.4 (held
    # after structural changes: no file); .call.2 with the solver free
    session, world = standin_session()
    session.hold()
    session.case.SaveAs(str(tmp_path / "unmodified.hsc"))
    assert (tmp_path / "unmodified.hsc").is_file()
    session.case.Flowsheet.MaterialStreams.Add("New")
    session.case.SaveAs(str(tmp_path / "held.hsc"))
    assert not (tmp_path / "held.hsc").exists()
    session.release()
    session.save_as(tmp_path / "free.hsc")
    assert (tmp_path / "free.hsc").is_file()
    saves = [a for a in world.accesses if a.startswith("simulation_case.SaveAs")]
    assert saves == [
        "simulation_case.SaveAs.call.3",
        "simulation_case.SaveAs.call.4",
        "simulation_case.SaveAs.call.2",
    ]


def test_a_save_into_the_working_tree_is_refused():
    session, world = standin_session()
    target = Path(__file__).parent / "never_written.hsc"
    with pytest.raises(StandinComError, match="working tree"):
        session.save_as(target)
    assert not target.exists()


def test_the_held_stage_count_is_dropped_and_the_free_one_moves_the_feed():
    session, world = standin_session()
    _, _, _, tray = column_of(session)
    session.hold()
    tray.NumberOfTrays = 42  # registry tray_section.NumberOfTrays.put.4
    assert tray.NumberOfTrays == 10
    session.release()
    tray.NumberOfTrays = 42  # .put.2: 5 -> 21 for 10 -> 42, as probe 11 read
    assert tray.NumberOfTrays == 42
    assert list(tray.FeedStages.Names) == ["21__Main Tower"]
    assert "tray_section.NumberOfTrays.put.4" in world.accesses
    assert "tray_section.NumberOfTrays.put.2" in world.accesses


@pytest.mark.parametrize(
    ("package", "old_trays", "feed_stage", "new_trays", "expected_stage"),
    [
        ("SRK", 10, 5, 25, 12),  # run 2, T-101 on the unsolved cs4 build
        ("Peng-Robinson", 42, 20, 29, 14),  # P13, the three B.resize readings
        ("Peng-Robinson", 42, 20, 27, 13),
        ("Peng-Robinson", 42, 20, 25, 12),
        ("SRK", 10, 1, 25, 3),  # unmeasured tie: the stand-in rounds 2.5 up
        ("Peng-Robinson", 10, 5, 25, 13),  # unmeasured on this package
    ],
)
def test_the_stand_in_feed_stage_immediately_after_a_free_resize(
    package, old_trays, feed_stage, new_trays, expected_stage
):
    inventory = load_inventory()
    inventory["fluid_packages"][0]["property_package"] = package
    columns = copy.deepcopy(standin.COLUMNS)
    columns["T-101 Benzene Column"].update(trays=old_trays, feed_stage=feed_stage)
    session, _ = standin_session(inventory, columns=columns)
    _, _, _, tray = column_of(session)
    tray.NumberOfTrays = new_trays
    assert list(tray.FeedStages.Names) == [f"{expected_stage}__Main Tower"]


def test_the_feed_is_deleted_with_its_stream_and_re_added_at_a_stage():
    # registry tray_section.DeleteFeedStream.call, FeedStreams.Item.get.2 and
    # AddFeedStream.call; then E-103's ProductStream put back (heater.ProductStream.put.3)
    session, world = standin_session()
    flowsheet, col, cf, tray = column_of(session)
    tray.NumberOfTrays = 25  # with the solver free, as D0 resizes first (point 2)
    with pytest.raises(StandinComError, match="FeedStreams.Item"):
        tray.DeleteFeedStream(cf.MaterialStreams.Item("Column Feed"))
    tray.DeleteFeedStream(cf.FeedStreams.Item("Column Feed"))
    assert "Column Feed" not in flowsheet.MaterialStreams.Names
    assert list(col.AttachedFeeds.Names) == []
    e103 = flowsheet.Operations.Item("E-103 Tower Feed Heater")
    assert list(e103.AttachedProducts.Names) == []
    with pytest.raises(StandinComError):
        cf.FeedStreams.Item("Column Feed")
    with pytest.raises(StandinComError):
        cf.MaterialStreams.Item("Column Feed")  # its internal copy went with it
    assert world.accesses[-2:] == [
        "column_flowsheet.FeedStreams.Item.get.2",
        "column_flowsheet.MaterialStreams.Item.get",
    ]
    tray.AddFeedStream("Column Feed", 12, False)
    assert list(tray.FeedStages.Names) == ["12__Main Tower"]
    e103.ProductStream = flowsheet.MaterialStreams.Item("Column Feed")
    assert list(e103.AttachedProducts.Names) == ["Column Feed"]
    assert list(col.AttachedFeeds.Names) == ["Column Feed"]
    assert "heater.ProductStream.put.3" in world.accesses


def test_a_feed_added_under_a_taken_name_is_exported_with_a_suffix():
    # docs/HYSYS_COM_FACTS.md section 3.3, "Name collision": the export is name_2
    session, world = standin_session()
    flowsheet, col, cf, tray = column_of(session)
    tray.DeleteFeedStream(cf.FeedStreams.Item("Column Feed"))
    flowsheet.MaterialStreams.Add("Column Feed")
    tray.AddFeedStream("Column Feed", 5, False)
    assert list(col.AttachedFeeds.Names) == ["Column Feed_2"]


def test_a_specification_takes_only_d0s_types_and_a_free_name():
    session, world = standin_session()
    _, _, cf, _ = column_of(session)
    specs = cf.Specifications
    for type_ in ("clmtempspec", "ColumnComponentFractionSpec"):
        with pytest.raises(StandinComError, match="no specification type"):
            specs.Add("Spec", type_)
    with pytest.raises(StandinComError, match="taken"):
        specs.Add("reflux ratio", "clmcompfracspec")
    spec = specs.Add("Benzene Purity", "clmcompfracspec")
    assert spec.TypeName == "clmcompfracspec"
    assert "Benzene Purity" in specs.Names


def test_a_draw_is_a_column_internal_copy_of_a_product():
    # registry SpecifiedDraw.put.2 (a product), .put (the vapour draw, P9) and .put.3
    session, world = standin_session()
    flowsheet, _, cf, _ = column_of(session)
    spec = cf.Specifications.Add("Benzene Purity", "clmcompfracspec")
    for wrong in (
        flowsheet.MaterialStreams.Item("Benzene Product"),  # the main-flowsheet stream
        cf.MaterialStreams.Item("Column Feed"),  # the feed's internal copy
        cf.FeedStreams.Item("Column Feed"),
        "Benzene Product",
    ):
        with pytest.raises(StandinComError, match=".put.3"):
            spec.SpecifiedDraw = wrong
    spec.SpecifiedDraw = cf.MaterialStreams.Item("Drum Gas")
    spec.SpecifiedDraw = cf.MaterialStreams.Item("Benzene Product")
    assert spec.SpecifiedDraw.name == "Benzene Product"
    draws = [
        a
        for a in world.accesses
        if a.startswith("column_specification.SpecifiedDraw.put")
    ]
    assert draws == [
        *["column_specification.SpecifiedDraw.put.3"] * 4,
        "column_specification.SpecifiedDraw.put",
        "column_specification.SpecifiedDraw.put.2",
    ]


def test_a_stream_joins_one_inlet_and_one_outlet_and_an_energy_stream_one_unit():
    session, world = standin_session()
    flowsheet = session.case.Flowsheet
    ops, streams, energy = (
        flowsheet.Operations,
        flowsheet.MaterialStreams,
        flowsheet.EnergyStreams,
    )
    compressor = ops.Item("C-101AB Recycle Gas Compressor")
    with pytest.raises(StandinComError, match="attached to 'P-101AB"):
        compressor.FeedStream = streams.Item("Drum Liquid")  # P-101's feed already
    drum = ops.Item("V-101 Toluene Storage Drum")
    with pytest.raises(StandinComError, match="attached to 'V-101"):
        drum.VapourProduct = streams.Item("Toluene")  # its own feed
    with pytest.raises(StandinComError, match="attached"):
        drum.Feeds.Add(streams.Item("Quench Gas"))  # R-101's feed already
    with pytest.raises(StandinComError, match="does not feed"):
        drum.Feeds.Remove(streams.Item("Quench Gas"))
    q = energy.Add("Q-Test")
    ops.Item("E-101 Feed Preheater").EnergyStream = q
    with pytest.raises(StandinComError, match="attached to 'E-101"):
        ops.Item("E-103 Tower Feed Heater").EnergyStream = q
    # the tear's measured order: detach it first, then the Recycle takes it (P7, P11)
    estimate = streams.Add("Separator Gas RCY")
    compressor.FeedStream = estimate
    recycle = ops.Add("RCY-1", "recycle")
    recycle.FeedStream = streams.Item("Separator Gas")
    recycle.ProductStream = estimate
    assert list(compressor.AttachedFeeds.Names) == ["Separator Gas RCY"]


def test_a_removed_operation_or_stream_and_a_closed_case_end_their_handles():
    session, world = standin_session()
    flowsheet = session.case.Flowsheet
    ops, streams = flowsheet.Operations, flowsheet.MaterialStreams
    reactor = ops.Item("R-101 Reactor")
    ops.Remove("R-101 Reactor")
    with pytest.raises(StandinComError, match="gone"):
        reactor.TypeName
    vent = streams.Add("V-101 Vent")
    streams.Remove("V-101 Vent")
    with pytest.raises(StandinComError, match="no material stream"):
        ops.Item("V-101 Toluene Storage Drum").VapourProduct = vent
    q = flowsheet.EnergyStreams.Add("Q-Test")
    q.SetUtilityTagName("LP Steam")
    flowsheet.EnergyStreams.Remove("Q-Test")
    assert "Q-Test" not in world.utility_tags
    case = session.case
    session.close()
    with pytest.raises(StandinComError, match="closed"):
        case.Flowsheet


def test_an_open_restores_what_was_saved_or_the_build(tmp_path):
    # registry simulation_case.Close.call: a Close then an Open resets the case
    session, world = standin_session()
    session.case.Flowsheet.Operations.Remove("R-101 Reactor")
    session.close()
    session.open(standin.CASE_PATH)
    assert "R-101 Reactor" in session.case.Flowsheet.Operations.Names
    session.case.Flowsheet.Operations.Remove("R-101 Reactor")
    saved = tmp_path / "completed.hsc"
    session.save_as(saved)
    session.hold()
    session.close()
    session.open(saved)
    assert "R-101 Reactor" not in session.case.Flowsheet.Operations.Names
    assert world.can_solve is True and not session.held


def test_a_recycle_reads_ignored_and_the_tags_read_back():
    session, world = standin_session(
        unknown_utilities=["Power"], utility_read_back={"MP Steam": "LP Steam"}
    )
    flowsheet = session.case.Flowsheet
    recycle = flowsheet.Operations.Add("RCY-1", "recycle")
    assert recycle.RecycleConvergence == 0  # not ignored: no physics, unconverged
    recycle.IsIgnored = True
    assert recycle.IsIgnored is True and recycle.RecycleConvergence == 2
    q = flowsheet.EnergyStreams.Add("Q-Test")
    q.SetUtilityTagName("HP Steam")
    assert q.GetUtilityTagName() == "HP Steam"
    q.SetUtilityTagName("MP Steam")
    assert q.GetUtilityTagName() == "LP Steam"
    with pytest.raises(StandinComError, match="no utility 'Power'"):
        q.SetUtilityTagName("Power")
    assert "recycle.RecycleConvergence.get.2" in world.accesses


def test_the_solver_reads_solving_as_often_as_the_test_says():
    session, world = standin_session(solving_reads=2)
    reads = [session.case.Solver.IsSolving for _ in range(3)]
    assert reads == [True, True, False]


def test_a_member_can_be_made_to_raise_or_to_stall_at_its_nth_use():
    session, world = standin_session(
        fail_at={"flowsheet.Operations.Names.get": ("raise", 2)}
    )
    operations = session.case.Flowsheet.Operations
    operations.Names
    with pytest.raises(StandinComError, match="raised"):
        operations.Names
    session, world = standin_session(
        fail_at={"flowsheet.Operations.Names.get": "stall"}
    )
    with pytest.raises(SessionTimeout):
        with session.deadline(30.0):
            session.case.Flowsheet.Operations.Names
    assert PID not in world.table.threads


def test_the_stand_in_refuses_an_inventory_hysys_could_not_show():
    data = load_inventory()
    pump = next(op for op in data["operations"] if op["name"].startswith("P-101"))
    pump["attached_feeds"].append("Toluene")  # V-101's feed too
    with pytest.raises(ValueError, match="two operations"):
        standin_session(data)
    data = load_inventory()
    pump = next(op for op in data["operations"] if op["name"].startswith("P-101"))
    pump["attached_products"].append("Drum Liquid")  # its own feed
    with pytest.raises(ValueError, match="both sides"):
        standin_session(data)


# -- the read side -------------------------------------------------------------------


def with_every_port(units):
    """The build fixture with each port of PORTS present (a column's SideDraws)."""
    from sketch2sim.optim.completion import PORTS

    for unit in units.values():
        for side in PORTS[unit["type"]].values():
            for port in side:
                unit["ports"].setdefault(port, [])
    return units


def test_the_reading_reproduces_the_build_from_com_reads(reading, names, built):
    assert list(reading.operations) == [
        op["name"] for op in load_inventory()["operations"]
    ]
    assert reading.components == (
        "Toluene",
        "Hydrogen",
        "Methane",
        "Ethane",
        "Propane",
        "n-Butane",
        "Nitrogen",
        "Air",
    )
    assert reading.property_package == "Peng-Robinson"
    assert reading.energy_streams == ("E-R-101 Reactor",)
    fixture = load("cs4_fork_build.json")
    fixture["units"] = with_every_port(fixture["units"])
    assert built == built_case(fixture)
    r101 = reading.operations["R-101 Reactor"]
    assert r101.energy == ("E-R-101 Reactor",)
    assert r101.feeds == ("Heated Feed", "Quench Gas")
    assert r101.products == ("Reactor Effluent",)


def test_how_each_port_was_placed(reading):
    v101 = reading.operations["V-101 Toluene Storage Drum"]
    assert v101.gets == {"VapourProduct": "None", "LiquidProduct": "stream Drum Liquid"}
    assert v101.placed_by == {
        "Feeds": "side",
        "VapourProduct": "get",
        "LiquidProduct": "get",
    }
    assert v101.ports["VapourProduct"] == ()
    h101 = reading.operations["H-101 Feed Heater"]
    assert h101.gets == {}
    assert h101.placed_by == {
        "RadInlet": "names",
        "BurnerFeed": "elimination",
        "RadOutlet": "names",
        "CombustionProduct": "elimination",
    }
    assert h101.ports["BurnerFeed"] == ("Burner feed to H-101",)
    t101 = reading.operations["T-101 Benzene Column"]
    assert t101.gets["TopWaterProduct"] == "None"
    assert t101.ports["BtmLiquidProduct"] == ("Column Bottoms",)
    assert t101.placed_by["SideDraws"] == "rest" and t101.ports["SideDraws"] == ()
    pump = reading.operations["P-101AB Toluene Feed Pumps"]
    assert pump.gets == {} and set(pump.placed_by.values()) == {"side"}
    json.dumps(reading.data())


def test_an_empty_port_whose_get_raises_is_placed_by_elimination(names):
    session, _ = standin_session(empty_port="raise")
    reading = read_case(session)
    v101 = reading.operations["V-101 Toluene Storage Drum"]
    assert v101.gets["VapourProduct"].startswith("raised StandinComError")
    assert v101.placed_by["VapourProduct"] == "elimination"
    assert v101.ports["VapourProduct"] == ()
    fixture = load("cs4_fork_build.json")
    fixture["units"] = with_every_port(fixture["units"])
    assert built_case(built_case_data(reading, names.units)) == built_case(fixture)


def test_one_filled_port_whose_get_raises_is_placed_by_elimination():
    v102 = "V-102 High-Pressure Phase Separator"
    session, _ = standin_session(raise_on={(v102, "VapourProduct")})
    op = read_case(session).operations[v102]
    assert op.placed_by["VapourProduct"] == "elimination"
    assert op.ports["VapourProduct"] == ("V-102 outlet to tee (overhead)",)


def test_two_unread_ports_with_streams_left_are_the_error_exit():
    v102 = "V-102 High-Pressure Phase Separator"
    session, _ = standin_session(
        raise_on={(v102, "VapourProduct"), (v102, "LiquidProduct")}
    )
    with pytest.raises(CompletionError, match="cannot be placed"):
        read_case(session)


def test_a_get_that_returns_a_stream_of_the_other_side_is_refused():
    data = load_inventory()
    v103 = next(
        op
        for op in data["operations"]
        if op["type"] == "flashtank" and op["name"].startswith("V-103")
    )
    v103["ports"]["VapourProduct"] = "Separator Liquid"  # its feed
    session, _ = standin_session(data, check=False)
    with pytest.raises(CompletionError, match="not among the out streams"):
        read_case(session)


def test_an_attached_name_the_flowsheet_does_not_hold_is_refused():
    data = load_inventory()
    data["operations"][0]["attached_feeds"].append("Ghost")
    session, _ = standin_session(data, check=False)
    with pytest.raises(CompletionError, match="does not hold"):
        read_case(session)


def test_a_typename_without_ports_is_refused():
    data = load_inventory()
    data["operations"][0]["type"] = "lngop"
    session, _ = standin_session(data)
    with pytest.raises(CompletionError, match="knows no ports"):
        read_case(session)


def test_reading_needs_an_open_case():
    session, _ = standin_session()
    session.close()
    with pytest.raises(CompletionError, match="no case is open"):
        read_case(session)


# -- the live name resolution ----------------------------------------------------------


def test_operations_are_found_by_their_read_back_names(reading, names):
    matches = operation_matches(reading, names.units)
    assert len(matches) == 16 and {m.rule for m in matches.values()} == {"exact"}


def test_a_code_page_name_is_found_and_the_rule_recorded(names):
    data = load_inventory()
    tee = next(op for op in data["operations"] if op["name"] == "Tee from C-101AB")
    tee["name"] = "Tee from C?101AB"  # as cs8 stores CO₂: one character per mangled one
    session, _ = standin_session(data)
    reading = read_case(session)
    expected = {**names.units, "TEE_FROM_C-101A/B": "Tee from C–101AB"}
    match = operation_matches(reading, expected)["TEE_FROM_C-101A/B"]
    assert (match.hysys_name, match.rule) == ("Tee from C?101AB", "code_page")


def test_a_missing_an_extra_or_a_shared_operation_is_refused(reading, names):
    with pytest.raises(NameResolutionError, match="not among the operations"):
        operation_matches(reading, {**names.units, "V-101": "V-101 Somewhere Else"})
    shared = {**names.units, "E-105": names.units["E-103"]}
    with pytest.raises(NameResolutionError, match="both resolve"):
        operation_matches(reading, shared)
    fewer = {u: n for u, n in names.units.items() if u != "E-105"}
    with pytest.raises(CompletionError, match="does not name"):
        built_case_data(reading, fewer)


# -- the handle table's inputs and the TypeName re-check ------------------------------


def planned_state(data, plan, names):
    """A copy of the unsolved build's inventory, edited to the state the cs4 plan
    leaves: what stage 2 builds, as names, TypeNames and attachments."""
    data = copy.deepcopy(data)
    removed_ops = {o for p in plan.substitutions for o in p.remove_operations}
    removed = {s for p in plan.substitutions for s in p.remove_streams}
    removed_energy = {e for p in plan.substitutions for e in p.remove_energy_streams}
    operations = [op for op in data["operations"] if op["name"] not in removed_ops]
    for sub in plan.substitutions:
        for obj in sub.objects:
            if obj.type == "heaterop":
                ports = {"FeedStream": obj.feeds[0], "ProductStream": obj.products[0]}
            else:  # pfreactorop and mixerop: Feeds and Product
                ports = {"Feeds": list(obj.feeds), "Product": obj.products[0]}
            operations.append(
                {
                    "name": obj.hysys_name,
                    "type": obj.type,
                    "attached_feeds": list(obj.feeds),
                    "attached_products": list(obj.products),
                    "ports": ports,
                }
            )
    by_name = {op["name"]: op for op in operations}
    for outlet in plan.outlets:
        op = by_name[outlet.unit_name]
        op["attached_products"].append(outlet.hysys_name)
        op["ports"][outlet.port] = outlet.hysys_name
    renamed = {
        p.unit_id: p.objects[0].hysys_name
        for p in plan.substitutions
        if len(p.objects) == 1
    }
    for unit_id, energy in CS4_ENERGY.items():
        op_name = renamed.get(unit_id, names.units[unit_id])
        by_name[op_name]["attached_feeds"].append(energy)
    data["operations"] = operations
    data["material_streams"] = [
        *(s for s in data["material_streams"] if s not in removed),
        *(s for p in plan.substitutions for _, s in p.internal_streams),
        *(o.hysys_name for o in plan.outlets),
    ]
    data["energy_streams"] = [
        *(e for e in data["energy_streams"] if e not in removed_energy),
        *CS4_ENERGY.values(),
    ]
    return data


def test_the_unsolved_build_is_refused_by_the_cs4_plan(reading, names, built, plan):
    inputs = handle_table_inputs(reading, names, energy_units=())
    assert inputs["types"]["H-101 Feed Heater"] == "dynamicfiredheaterop"
    # the first object the plan finds missing on the unsolved build is V-101's vent
    with pytest.raises(NameResolutionError, match="'V-101 Vent' is not among"):
        handle_table(names, plan, built, **inputs)


def test_the_typename_recheck_refuses_an_operation_of_the_old_type(names, built, plan):
    # the planned state, but with H-101 still read back as the fired heater
    data = planned_state(load_inventory(), plan, names)
    heater = next(op for op in data["operations"] if op["name"] == "H-101 Feed Heater")
    heater["type"] = "dynamicfiredheaterop"
    heater["ports"] = {"RadInlet": ["Preheated Feed"], "RadOutlet": ["Heated Feed"]}
    session, _ = standin_session(data)
    inputs = handle_table_inputs(
        read_case(session), names, energy_units=list(CS4_ENERGY)
    )
    with pytest.raises(NameResolutionError, match="TypeName 'dynamicfiredheaterop'"):
        handle_table(names, plan, built, **inputs)


def test_the_planned_state_passes_the_typename_recheck(names, built, plan):
    session, _ = standin_session(planned_state(load_inventory(), plan, names))
    planned = read_case(session)
    inputs = handle_table_inputs(planned, names, energy_units=list(CS4_ENERGY))
    assert inputs["created_energy"] == CS4_ENERGY
    table = handle_table(names, plan, built, **inputs)
    units = table["units"]
    assert len(units) == 15 and "MIXER_TO_H-101_BURNER" not in units
    assert units["H-101"]["objects"][0]["type"] == "heaterop"
    assert [o["type"] for o in units["R-101"]["objects"]] == [
        "pfreactorop",
        "mixerop",
        "pfreactorop",
    ]
    assert units["V-101"]["added_outlets"] == [
        {"port": "VapourProduct", "hysys_name": "V-101 Vent", "rule": "exact"}
    ]
    assert len(table["streams"]) == 23 and set(table["energy_streams"]) == set(
        CS4_ENERGY
    )


def test_the_structure_terms_pass_on_the_planned_state_in_the_basis_check(
    names, built, plan
):
    # the contract with C3.1 (session C's hand-back, "B's reading shape"): the
    # structure terms are checked against structure_operations, energy as a list
    # skipped only when the module is absent: an error raised inside it fails here
    import importlib.util

    if importlib.util.find_spec("sketch2sim.optim.basis_check") is None:
        pytest.skip("sketch2sim.optim.basis_check is not in place")
    from sketch2sim.optim.basis_check import check_term

    session, _ = standin_session(planned_state(load_inventory(), plan, names))
    operations = structure_operations(read_case(session))
    assert operations["H-101 Feed Heater"]["energy"] == ["Q-H-101"]
    terms = [t for p in plan.substitutions for t in p.invariant]
    terms += [t for o in plan.outlets for t in o.invariant()]
    structure = [t for t in terms if t["kind"] == "structure"]
    assert len(structure) == 8  # H-101: 2, R-101: 5, V-101: 1
    results = {t["id"]: check_term(t, None, operations).status for t in structure}
    assert set(results.values()) == {"passed"}, results
    # on the unsolved build the planned objects are absent: the terms fail
    unsolved = structure_operations(read_case(standin_session()[0]))
    assert check_term(structure[0], None, unsolved).status == "failed"


def test_an_energy_unit_without_one_energy_stream_is_refused(reading, names):
    with pytest.raises(NameResolutionError, match="not one energy stream"):
        handle_table_inputs(reading, names, energy_units=["E-101"])


# -- the basis change ----------------------------------------------------------------


def test_the_basis_change_on_the_unsolved_build(opened):
    session, world = opened
    result = change_basis(
        session,
        required=CS4_REQUIRED,
        package="SRK",
        change_timeout_s=60.0,
        release_timeout_s=60.0,
    )
    removed = ["Ethane", "Propane", "n-Butane", "Nitrogen", "Air"]
    assert world.calls == [
        ("CanSolve", False),
        ("StartBasisChange",),
        ("Add", "Benzene"),
        *(("Remove", s) for s in removed),
        ("PropertyPackageName", "SRK"),
        ("EndBasisChange",),
        ("CanSolve", True),
    ]
    change = result.change
    assert change.writes == {
        "add:Benzene": "ok",
        **{f"remove:{s}": "ok" for s in removed},
        "package": "ok",
    }
    assert change.package_before == "Peng-Robinson" and change.package_after == "SRK"
    assert change.names_after == ("Toluene", "Hydrogen", "Methane", "Benzene")
    assert result.species.passed and result.added == {"Benzene": "Benzene"}
    assert result.component_order == ("Toluene", "Hydrogen", "Methane", "Benzene")
    # the whole basis change, then the release, each ran under its own deadline
    # (orch_decisions_a_p16.md, point 6), and both ended unfired
    change_deadline, release_deadline = world.timers.made[-2:]
    for deadline in (change_deadline, release_deadline):
        assert (deadline.seconds, deadline.started, deadline.cancelled) == (
            60.0,
            True,
            True,
        )
        assert not deadline.fired
    assert not session.held
    assert change.reaction_sets == () and change.record()["reaction_sets"] == []
    json.dumps(change.record())


def test_a_reaction_set_on_the_package_is_the_error_exit_before_any_write():
    # run 1a: HYSYS detaches an unsupported set behind a message box at the switch
    session, world = standin_session(reaction_sets=("HDA Set",))
    with pytest.raises(CompletionError, match="HDA Set"):
        change_basis(
            session,
            required=CS4_REQUIRED,
            package="SRK",
            change_timeout_s=60.0,
            release_timeout_s=60.0,
        )
    assert world.calls == [] and not session.held
    assert "fluid_package.ReactionPackage.ReactionSets.Names.get" in world.accesses


def test_a_reaction_set_read_that_raises_is_the_error_exit_with_its_record():
    session, world = standin_session(reaction_sets_raise=True)
    with pytest.raises(CompletionError, match="could not be read.*StandinComError"):
        change_basis(
            session,
            required=CS4_REQUIRED,
            package="SRK",
            change_timeout_s=60.0,
            release_timeout_s=60.0,
        )
    assert world.calls == []


def test_a_package_write_that_does_not_return_ends_in_the_session_timeout():
    def box(world):  # run 1a: the write waited on a message box no one could see
        world.timers.fire_running()
        raise StandinComError("the server was killed")

    session, world = standin_session(on_package_write=box)
    with pytest.raises(SessionTimeout):
        change_basis(
            session,
            required=CS4_REQUIRED,
            package="SRK",
            change_timeout_s=30.0,
            release_timeout_s=60.0,
        )
    fired = [t for t in world.timers.made if t.fired]
    assert [t.seconds for t in fired] == [30.0]  # the deadline of the basis change
    assert world.table.kills and PID not in world.table.threads
    assert session.case is None


def test_a_species_hysys_cannot_add_is_stop_b(opened):
    session, _ = standin_session(unaddable={"Unobtainium"})
    result = change_basis(
        session,
        required=[*CS4_REQUIRED, "Unobtainium"],
        package="SRK",
        change_timeout_s=60.0,
        release_timeout_s=60.0,
    )
    assert result.change.writes["add:Unobtainium"].startswith("StandinComError")
    assert result.species.passed is False and result.component_order is None
    (question,) = result.species.questions
    assert question["targets"][0]["key"] == "completion.component_names.Unobtainium"


def test_a_species_stored_under_another_name_is_recorded_so():
    session, _ = standin_session(stored_names={"Biphenyl": "BiPhenyl"})
    result = change_basis(
        session,
        required=[*CS4_REQUIRED, "Biphenyl"],
        package="SRK",
        change_timeout_s=60.0,
        release_timeout_s=60.0,
    )
    assert result.added == {"Benzene": "Benzene", "Biphenyl": "BiPhenyl"}
    assert result.component_order[-1] == "BiPhenyl"


def test_a_species_not_removed_is_the_error_exit():
    session, _ = standin_session(unremovable={"Air"})
    with pytest.raises(CompletionError, match="still in the package"):
        change_basis(
            session,
            required=CS4_REQUIRED,
            package="SRK",
            change_timeout_s=60.0,
            release_timeout_s=60.0,
        )


def test_a_package_that_reads_back_another_name_is_the_error_exit():
    session, _ = standin_session(package_read_back={"NRTL": "NRTL - Ideal"})
    with pytest.raises(CompletionError, match="reads back 'NRTL - Ideal'"):
        change_basis(
            session,
            required=CS4_REQUIRED,
            package="NRTL",
            change_timeout_s=60.0,
            release_timeout_s=60.0,
        )


def test_a_release_that_does_not_return_ends_in_the_session_timeout():
    def stall(world):  # the deadline expires while the release waits on HYSYS
        world.timers.fire_running()
        raise StandinComError("the server was killed")

    session, world = standin_session(on_release=stall)
    with pytest.raises(SessionTimeout):
        change_basis(
            session,
            required=CS4_REQUIRED,
            package="SRK",
            change_timeout_s=60.0,
            release_timeout_s=60.0,
        )
    assert world.table.kills and PID not in world.table.threads
    assert session.case is None


def test_the_release_timeout_and_the_session_have_no_default(opened):
    for function in (read_case, change_basis):
        parameters = inspect.signature(function).parameters
        assert parameters["session"].default is inspect.Parameter.empty
    for name in ("change_timeout_s", "release_timeout_s"):
        timeout = inspect.signature(change_basis).parameters[name]
        assert timeout.default is inspect.Parameter.empty
    session, world = opened
    for name in ("change_timeout_s", "release_timeout_s"):
        for bad in (0, -1.0, float("nan"), None, True):
            timeouts = {"change_timeout_s": 60.0, "release_timeout_s": 60.0, name: bad}
            with pytest.raises(ValueError, match="positive"):
                change_basis(session, required=CS4_REQUIRED, package="SRK", **timeouts)
    # refused before anything is written: no hold, no basis change (review B1)
    with pytest.raises(CompletionError):
        change_basis(
            session,
            required=["n-Butane", "N-Butane"],
            package="SRK",
            change_timeout_s=60.0,
            release_timeout_s=60.0,
        )
    assert world.calls == [] and not session.held


def test_an_energy_unit_replaced_by_a_renamed_object_is_found_through_the_plan(
    graph, names, built
):
    # review of stage 1, B2: H-101's heater renamed by the entry's hysys_names
    block = copy.deepcopy(load("completion_block.json"))
    for entry in block["substitute_units"]:
        if entry["unit_id"] == "R-101":
            entry["streams"] = dict(R101_STREAMS)
        if entry["unit_id"] == "H-101":
            entry["hysys_names"] = ["H-101 Process Heater"]
    plan = plan_completion(graph, names, built, block, CS4_REQUIRED, built_names(built))
    session, _ = standin_session(planned_state(load_inventory(), plan, names))
    planned = read_case(session)
    with pytest.raises(NameResolutionError, match="not among the operations"):
        handle_table_inputs(planned, names, energy_units=list(CS4_ENERGY))
    inputs = handle_table_inputs(
        planned, names, energy_units=list(CS4_ENERGY), plan=plan
    )
    assert inputs["created_energy"]["H-101"] == "Q-H-101"
    table = handle_table(names, plan, built, **inputs)
    assert table["units"]["H-101"]["objects"][0]["hysys_name"] == "H-101 Process Heater"


# -- the member list and the module's imports -----------------------------------------


def test_every_member_stage_1_uses_is_listed(opened):
    session, world = opened
    read_case(session)
    change_basis(
        session,
        required=CS4_REQUIRED,
        package="SRK",
        change_timeout_s=60.0,
        release_timeout_s=60.0,
    )
    assert set(world.accesses) == {m.id for m in MEMBERS}
    assert len({m.id for m in MEMBERS}) == len(MEMBERS)


def test_the_verified_members_are_verified_in_the_registry():
    registry = json.loads(REGISTRY.read_text(encoding="utf-8"))
    status = {m["id"]: m["status"] for m in registry["members"]}
    verified = [m.id for m in MEMBERS if m.status == VERIFIED]
    assert len(verified) == 13
    assert all(status.get(i) == "verified" for i in verified)


def test_run_3_starting_handles_cite_the_measured_condition():
    registry = json.loads(REGISTRY.read_text(encoding="utf-8"))
    by_id = {member["id"]: member for member in registry["members"]}
    declared = {
        member.id: member for member in (*MEMBERS, *completion_exec.STAGE_2_MEMBERS)
    }
    for use in (
        "simulation_case.Flowsheet.get",
        "simulation_case.BasisManager.get",
        "basis_manager.FluidPackages.Item.get",
        "column.ColumnFlowsheet.get",
    ):
        entry = by_id[use]
        assert "R3" in entry["probes"] and 25 in entry["sections"]
        assert declared[use].status == entry["status"] == VERIFIED
        assert (
            "R3" in declared[use].source and entry["condition"] in declared[use].source
        )


def test_the_executor_imports_no_com():
    tree = ast.parse(Path(completion_exec.__file__).read_text(encoding="utf-8"))
    roots = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            roots |= {a.name.split(".")[0] for a in node.names}
        elif isinstance(node, ast.ImportFrom) and node.level == 0:
            roots.add(node.module.split(".")[0])
    assert roots <= set(sys.stdlib_module_names)
    relative = {
        node.module
        for node in ast.walk(tree)
        if isinstance(node, ast.ImportFrom) and node.level
    }
    assert relative == {"completion", "hysys"}
