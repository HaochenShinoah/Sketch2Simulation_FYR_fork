"""FIX-D0E, task 1 (Sunday 6 December 2026): D0 completes a column whose one feed comes
straight from the border of the drawing, with no unit before it.

Until this fix ``completion_exec.plan_build`` refused such a column ("is not the single
product of a unit that stays"), and ``resize_column`` always put the re-created feed back
on its source's port. A column alone, or a column whose only other unit is drawn after
it, has no source for its feed.

These stand-in tests build their own small made-up case: a distillation column, its feed
from the border, its distillate and its bottoms to the border (and, for the pin of a
refusal that stays, a tee before the column). No name, value or label of any case is
used. A column fed by a unit keeps its tests in ``test_completion_exec.py`` and
``test_completion_run.py``.

What HYSYS does with such a feed was measured by probe 8 (29 October 2026,
``tools/hysys_probes/results/probe8_20261029_052034.jsonl``, record
``feed_stage.move``, the driver ``tools/hysys_probes/hysys_spec_bind_probe.py``): on a
column whose feed had no unit before it, ``DeleteFeedStream(cf.FeedStreams.Item(name))``
removed the feed and its main-flowsheet stream, and ``AddFeedStream(name, 7, False)``
made a main-flowsheet stream of the same name again (no suffix), the column's only feed,
with its state unknown. Nothing is put back: the stream stays a feed of the flowsheet.
The fork's build writes no stream value (its script adds units, adds streams and
connects them), so at D0 nothing of the feed is lost.
"""

from __future__ import annotations

import copy
import json
from pathlib import Path

import pytest

from sketch2sim.optim.completion import (
    CompletionError,
    built_case,
    ir_graph,
    name_map,
    plan_completion,
)
from sketch2sim.optim.completion_exec import (
    built_case_data,
    plan_build,
    read_case,
    resize_column,
)
from sketch2sim.optim.completion_run import (
    D0_DIR,
    RECORD_FILE,
    D0Timeouts,
    load_ir,
    load_json,
    run_d0,
)
from sketch2sim.optim.run_folder import FORK_OUTPUT_DIR, RunFolder
from tests.optim.standin_fork_build import (
    TEMPLATE_SPECS,
    no_real_hysys,  # noqa: F401 - the autouse guard
    standin_session,
)

COLUMN, FEED, TOP, BOTTOM = "C-1 Column", "Feed 1", "Top 1", "Bottom 1"
"""The made-up column's HYSYS name and its three streams."""

PACKAGE_BEFORE = ["Alpha", "Beta", "Gamma"]
REQUIRED = ["Alpha", "Beta"]
"""Made-up species: the package as the fork's build holds it, and the design basis's
``components.required`` (D0 removes Gamma)."""

SPECS = [
    {"name": "Top Fraction", "type": "clmcompfracspec", "component": "Alpha"},
    {"name": "Top Recovery", "type": "clmcomprecoveryspec", "component": "Alpha"},
]
STAGES, FEED_STAGE = 20, 9
"""Point 13's column argument: made-up numbers (10 trays on the build, 20 after D0)."""

RUN_ID = "20261206T120000Z-fixd0e"


def column_flowsheet(internal):
    """The stand-in's column flowsheet of the made-up column: 10 trays, the feed on
    stage 5, the template's specifications, the stage pressures unknown."""
    return {
        COLUMN: {
            "tray_section": "Main Tower",
            "trays": 10,
            "feed_stage": 5,
            "internal_streams": list(internal),
            "specs": dict(TEMPLATE_SPECS),
            "pressures_kPa": [None, None],
        }
    }


def column_record(feeds):
    return {
        "name": COLUMN,
        "type": "distillation",
        "attached_feeds": list(feeds),
        "attached_products": [BOTTOM, TOP],
        "ports": {
            "Feeds": list(feeds),
            "TopVapourProduct": None,
            "TopLiquidProduct": TOP,
            "TopWaterProduct": None,
            "BtmLiquidProduct": BOTTOM,
        },
    }


def alone():
    """The column alone, as the fork's build holds it: the inventory, the column
    flowsheet, step 7's unit view and step 9's topology."""
    inventory = {
        "operations": [column_record([FEED])],
        "material_streams": [FEED, TOP, BOTTOM],
        "energy_streams": [],
        "fluid_packages": [
            {"property_package": "Peng-Robinson", "components": list(PACKAGE_BEFORE)}
        ],
    }
    unit_view = {
        "units_unit_view": [
            {
                "unit_id": "C-1",
                "unit_name": COLUMN,
                "streams_in": [{"id": "S1", "name": FEED, "from_unit": None}],
                "streams_out": [
                    {"id": "S2", "name": TOP, "to_unit": None},
                    {"id": "S3", "name": BOTTOM, "to_unit": None},
                ],
            }
        ]
    }
    topology = {
        "units": {"C-1": {"name": COLUMN, "feeds": [FEED], "products": [BOTTOM, TOP]}},
        "failed": [],
        "notes": [],
        "energy": [],
    }
    return inventory, column_flowsheet([FEED, TOP, BOTTOM]), unit_view, topology


def behind_a_tee():
    """The same column fed through a tee's ``Products`` (a collection port)."""
    inventory, columns, unit_view, topology = alone()
    inventory["operations"].insert(
        0,
        {
            "name": "T-1 Tee",
            "type": "teeop",
            "attached_feeds": ["Feed 0"],
            "attached_products": [FEED, "Side 1"],
            "ports": {"FeedStream": "Feed 0", "Products": [FEED, "Side 1"]},
        },
    )
    inventory["material_streams"] = ["Feed 0", "Side 1", *inventory["material_streams"]]
    unit_view["units_unit_view"].insert(
        0,
        {
            "unit_id": "T-1",
            "unit_name": "T-1 Tee",
            "streams_in": [{"id": "S0", "name": "Feed 0", "from_unit": None}],
            "streams_out": [
                {"id": "S1", "name": FEED, "to_unit": "C-1"},
                {"id": "S4", "name": "Side 1", "to_unit": None},
            ],
        },
    )
    unit_view["units_unit_view"][1]["streams_in"][0]["from_unit"] = "T-1"
    topology["units"] = {
        "T-1": {"name": "T-1 Tee", "feeds": ["Feed 0"], "products": [FEED, "Side 1"]},
        **topology["units"],
    }
    return inventory, columns, unit_view, topology


def block():
    """The completion block of the made-up case: nothing to substitute, no energy
    stream to attach and no tear."""
    return {
        "property_package": {"to": "SRK"},
        "substitute_units": [],
        "energy_streams": [],
        "tears": [],
    }


def column_argument():
    specs = [{**s, "draw": TOP} for s in SPECS]
    return {"C-1": {"specs": specs, "stages": STAGES, "feed_stage": FEED_STAGE}}


def planned(case, tears=()):
    """D0's plan of the write side on the stand-in, as ``_from_open`` makes it;
    ``tears`` goes to ``plan_build`` as the block's (stream id, Recycle) pairs."""
    inventory, columns, unit_view, topology = case
    session, world = standin_session(inventory, columns=columns)
    reading = read_case(session)
    graph = ir_graph(unit_view)
    names = name_map(
        graph, topology["units"], [], material_streams=reading.material_streams
    )
    built = built_case(built_case_data(reading, names.units))
    plan = plan_completion(graph, names, built, block(), REQUIRED, reading.components)
    assert not plan.preflight().stopped  # P1, P2 and P4 pass; P3 waits for the change
    build = plan_build(
        reading,
        names,
        built,
        plan,
        energy_units=(),
        tears=tears,
        energy_streams={},
        columns=column_argument(),
        column_specs={"C-1": list(TEMPLATE_SPECS)},
    )
    return built, build


# -- the plan --------------------------------------------------------------------------


def test_the_plan_takes_a_column_whose_feed_comes_from_the_border():
    built, build = planned(alone())
    assert built.source_of(FEED) is None  # no unit before the column
    (column,) = build.columns
    assert (column.unit_id, column.hysys_name, column.tray_section) == (
        "C-1",
        COLUMN,
        "Main Tower",
    )
    assert (column.feed, column.feeder, column.feeder_port) == (FEED, None, None)
    assert (column.stages, column.feed_stage) == (STAGES, FEED_STAGE)
    assert [(s.name, s.type, s.draw) for s in column.specs] == [
        ("Top Fraction", "clmcompfracspec", TOP),
        ("Top Recovery", "clmcomprecoveryspec", TOP),
    ]
    assert build.energy == () and build.recycles == ()


def test_a_feed_that_leaves_a_collection_port_is_still_refused():
    # a pin of what does not change: a tee's Products would need Products.Add with the
    # solver free, which no probe measured, so D0 still refuses it before any write
    with pytest.raises(CompletionError, match="'C-1''s feed 'Feed 1'"):
        planned(behind_a_tee())


def test_a_border_feed_named_as_a_tear_is_still_refused():
    # a pin of what does not change (the advising session's review of 6 December
    # 2026): a feed of the flowsheet that the block names as a tear is refused before
    # any write, as before the fix; plan_build is given the tear directly, since P4
    # stops a tear that cuts no cycle earlier on the way through run_d0
    with pytest.raises(CompletionError) as error:
        planned(alone(), tears=(("S1", "RCY-1"),))
    assert "'C-1''s feed 'Feed 1' is neither a feed of the flowsheet" in str(
        error.value
    )
    assert "or is a tear" in str(error.value)


# -- the resize ------------------------------------------------------------------------


def test_the_resize_leaves_a_feed_of_the_flowsheet_where_it_is():
    inventory, columns, _, _ = alone()
    session, world = standin_session(inventory, columns=columns)
    events = []
    record = resize_column(
        session,
        column=COLUMN,
        tray_section="Main Tower",
        stages=STAGES,
        feed=FEED,
        feed_stage=FEED_STAGE,
        feeder=None,
        feeder_port=None,
        timeout_s=60.0,
        log=lambda event, entry: events.append((event, entry)),
    )
    assert record == {
        "hysys_name": COLUMN,
        "tray_section": "Main Tower",
        "trays_before": 10,
        "feed_stages_before": ["5__Main Tower"],
        "trays_after_resize": STAGES,
        "feed_stages_after_resize": ["10__Main Tower"],  # the stand-in's proportion
        "feed": FEED,
        "feed_stage": FEED_STAGE,
        "trays": STAGES,
        "feed_stages": [f"{FEED_STAGE}__Main Tower"],
        "attached_feeds": [FEED],
        "top_kPa": None,
        "bottom_kPa": None,
    }
    # the stage count, the delete and the add: nothing is put on any port
    assert world.calls == [
        ("NumberOfTrays", STAGES, "free"),
        ("DeleteFeedStream", FEED),
        ("AddFeedStream", FEED, FEED_STAGE, False),
    ]
    assert [a for a in world.accesses if ".put" in a] == [
        "tray_section.NumberOfTrays.put.2"
    ]
    assert FEED in world.case_data["material_streams"]
    operations = world.case_data["operations"]
    assert [op["attached_feeds"] for op in operations] == [[FEED]]
    assert all(FEED not in op["attached_products"] for op in operations)
    assert events and all(e == "d0.column" for e, _ in events)


@pytest.mark.parametrize(
    ("feeder", "feeder_port"), [("C-1 Column", None), (None, "ProductStream")]
)
def test_a_source_given_without_its_port_is_refused_before_any_write(
    feeder, feeder_port
):
    inventory, columns, _, _ = alone()
    session, world = standin_session(inventory, columns=columns)
    with pytest.raises(CompletionError, match="given together"):
        resize_column(
            session,
            column=COLUMN,
            tray_section="Main Tower",
            stages=STAGES,
            feed=FEED,
            feed_stage=FEED_STAGE,
            feeder=feeder,
            feeder_port=feeder_port,
            timeout_s=60.0,
            log=None,
        )
    assert world.calls == []


# -- the whole of D0 ---------------------------------------------------------------------


def timeouts() -> D0Timeouts:
    return D0Timeouts(
        open_s=60.0,
        read_s=60.0,
        change_s=60.0,
        basis_release_s=60.0,
        structure_s=60.0,
        structure_release_s=60.0,
        tags_s=60.0,
        column_s=60.0,
        specs_s=60.0,
        save_s=60.0,
        save_wait_s=60.0,
        close_s=60.0,
    )


def test_d0_completes_a_column_alone_whose_feed_comes_from_the_border(tmp_path):
    inventory, columns, unit_view, topology = alone()
    folder = RunFolder(tmp_path, "made_up_column")
    case = folder.path / FORK_OUTPUT_DIR / "Made Up Column.hsc"
    case.parent.mkdir(parents=True)
    case.write_bytes(b"the fork's build of a made-up column")
    folder.fork_log_dir.mkdir(parents=True)
    for name, value in (
        ("step7_unit_view.json", unit_view),
        ("step9_topology.json", topology),
    ):
        (folder.fork_log_dir / name).write_text(json.dumps(value), encoding="utf-8")
    session, world = standin_session(
        copy.deepcopy(inventory), opened=False, columns=columns
    )
    events = []
    result = run_d0(
        session,
        folder=folder,
        run_id=RUN_ID,
        case_path=case,
        ir=load_ir(folder),
        block=block(),
        required=REQUIRED,
        package="SRK",
        columns=column_argument(),
        energy_streams={},
        timeouts=timeouts(),
        log=lambda event, record: events.append((event, record)),
    )
    assert result.outcome == "completed" and result.close == "returned"
    out = folder.path / D0_DIR / RUN_ID
    assert result.case == out / "completed.hsc" and result.case.is_file()
    record = load_json(out / RECORD_FILE)
    column = record["columns"]["C-1"]
    assert column["feed"] == FEED and column["attached_feeds"] == [FEED]
    assert (column["trays"], column["feed_stages"]) == (
        STAGES,
        [f"{FEED_STAGE}__Main Tower"],
    )
    assert [s["name"] for s in column["specs"]] == ["Top Fraction", "Top Recovery"]
    assert record["handle_table"]["streams"]["S1"]["hysys_name"] == FEED
    operation = record["structure_operations"][COLUMN]
    assert operation["feeds"] == [FEED]
    # the feed stays a feed of the flowsheet: no operation holds it as a product
    assert all(
        FEED not in op["products"] for op in record["structure_operations"].values()
    )
    assert not [c for c in world.calls if c[0] == "put"]
    assert world.package == "SRK" and world.components == REQUIRED
    assert Path(case).read_bytes() == b"the fork's build of a made-up column"
