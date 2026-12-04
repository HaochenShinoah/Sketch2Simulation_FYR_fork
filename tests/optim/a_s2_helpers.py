"""Stand-in inputs for the screening CapEx tests (stream A-S2).

Two D0-shaped records with made-up names and round, invented readings: no
number of a test case or of the oracle (RULES.md section 3, rule 4). The first
plant has the shape of the development case (a feed drum with a vent, a pump, a
mixer, a steam heater, a fired heater, two reactor beds with a quench mixer, a
compressor, two tees, two coolers, two flash drums, a feed heater, a column with
a partial condenser and two recycles); the second is a small plant of another
shape (feed pump, heater, valve, flash drum, compressor, cooler, one column).
"""

from __future__ import annotations

import shutil
from pathlib import Path

from sketch2sim.optim.settings import load_settings

from .conftest import FIXED_NOW, WorkbookEditor, fill_run

ROOT = Path(__file__).resolve().parents[2]
BENCH_WORKBOOK = ROOT / "tools" / "bench" / "cs4_settings" / "optim_settings.xlsx"
"""The cs4 bench workbook (part P12b): the settings template as it stood before the split,
byte for byte, with the rows written for cs4. The stand-ins of these tests price their feeds
from its rows, so they do not change when the shipped template becomes the general one."""


def loaded_template(
    folder: Path,
    source: Path = BENCH_WORKBOOK,
    *,
    run: dict | None = None,
    rows: dict[str, list[dict]] | None = None,
) -> dict:
    """A settings workbook (the bench workbook by default) with a named run, loaded
    through C0 (its ``data``). ``run`` replaces run inputs of ``conftest.CS4_RUN`` and
    ``rows`` appends rows to named tables, both in the copy in ``folder`` only."""
    path = folder / "optim_settings.xlsx"
    shutil.copyfile(source, path)
    fill_run(path, **(run or {}))
    if rows:
        with WorkbookEditor(path) as book:
            for table, values in rows.items():
                for row in values:
                    book.add_row(table, row)
    return load_settings(path, now=FIXED_NOW).data


def _op(type_name, ports, energy=()):
    return {"type": type_name, "ports": ports, "energy": list(energy)}


def development_shaped_record() -> dict:
    """A D0 record with the development case's shape and made-up names."""
    ops = {
        "Feed Drum": _op(
            "tankop",
            {
                "Feeds": ["Fresh Liquid", "Bottoms Return"],
                "VapourProduct": ["Drum Vent"],
                "LiquidProduct": ["Drum Out"],
            },
        ),
        "Feed Pump": _op(
            "pumpop",
            {"FeedStream": ["Drum Out"], "ProductStream": ["Pumped"]},
            ["Q-Pump"],
        ),
        "Junction 1": _op(
            "mixerop",
            {"Feeds": ["Gas Feed", "Pumped", "Gas Return"], "Product": ["Mixed"]},
        ),
        "Preheater": _op(
            "heaterop", {"FeedStream": ["Mixed"], "ProductStream": ["Warm"]}, ["Q-Pre"]
        ),
        "Furnace": _op(
            "heaterop",
            {"FeedStream": ["Warm"], "ProductStream": ["Hot"]},
            ["Q-Furnace"],
        ),
        "Bed 1": _op("pfreactorop", {"Feeds": ["Hot"], "Product": ["Bed 1 Out"]}),
        "Quench Mix": _op(
            "mixerop", {"Feeds": ["Bed 1 Out", "Quench"], "Product": ["Bed 2 In"]}
        ),
        "Bed 2": _op("pfreactorop", {"Feeds": ["Bed 2 In"], "Product": ["Effluent"]}),
        "Gas Compressor": _op(
            "compressor",
            {"FeedStream": ["Gas Loop In"], "ProductStream": ["Compressed"]},
            ["Q-Comp"],
        ),
        "Splitter 1": _op(
            "teeop",
            {"FeedStream": ["Compressed"], "Products": ["Gas Return", "Quench"]},
        ),
        "Effluent Cooler": _op(
            "coolerop",
            {"FeedStream": ["Effluent"], "ProductStream": ["Cooled"]},
            ["Q-Cool"],
        ),
        "HP Flash": _op(
            "flashtank",
            {
                "Feeds": ["Cooled"],
                "VapourProduct": ["Flash Vapour"],
                "LiquidProduct": ["Flash Liquid"],
            },
        ),
        "Splitter 2": _op(
            "teeop", {"FeedStream": ["Flash Vapour"], "Products": ["Gas Loop", "Purge"]}
        ),
        "LP Flash": _op(
            "flashtank",
            {
                "Feeds": ["Flash Liquid"],
                "VapourProduct": ["LP Gas"],
                "LiquidProduct": ["LP Liquid"],
            },
        ),
        "Column Preheater": _op(
            "heaterop",
            {"FeedStream": ["LP Liquid"], "ProductStream": ["Column In"]},
            ["Q-Col-Pre"],
        ),
        "Column 1": _op(
            "distillation",
            {
                "Feeds": ["Column In"],
                "TopVapourProduct": ["Top Gas"],
                "TopLiquidProduct": ["Top Product"],
                "TopWaterProduct": [],
                "BtmLiquidProduct": ["Bottoms"],
                "SideDraws": [],
            },
        ),
        "Product Cooler": _op(
            "coolerop",
            {"FeedStream": ["Top Product"], "ProductStream": ["Product"]},
            ["Q-Prod"],
        ),
        "Loop 1": _op(
            "recycle", {"FeedStream": ["Gas Loop"], "ProductStream": ["Gas Loop In"]}
        ),
        "Loop 2": _op(
            "recycle", {"FeedStream": ["Bottoms"], "ProductStream": ["Bottoms Return"]}
        ),
    }
    units = {
        "DRUM": {"hysys_name": "Feed Drum", "type": "tankop"},
        "PUMP": {"hysys_name": "Feed Pump", "type": "pumpop"},
        "MIX": {"hysys_name": "Junction 1", "type": "mixerop"},
        "PREHEAT": {"hysys_name": "Preheater", "type": "heaterop"},
        "FURNACE": {
            "substituted_by": "fired_heater_as_heater",
            "objects": [
                {"role": "heater", "hysys_name": "Furnace", "type": "heaterop"}
            ],
        },
        "REACTOR": {
            "substituted_by": "conversion_reactor_as_two_beds",
            "objects": [
                {"role": "bed_1", "hysys_name": "Bed 1", "type": "pfreactorop"},
                {"role": "quench_mixer", "hysys_name": "Quench Mix", "type": "mixerop"},
                {"role": "bed_2", "hysys_name": "Bed 2", "type": "pfreactorop"},
            ],
        },
        "COMP": {"hysys_name": "Gas Compressor", "type": "compressor"},
        "SPLIT1": {"hysys_name": "Splitter 1", "type": "teeop"},
        "COOL1": {"hysys_name": "Effluent Cooler", "type": "coolerop"},
        "FLASH1": {"hysys_name": "HP Flash", "type": "flashtank"},
        "SPLIT2": {"hysys_name": "Splitter 2", "type": "teeop"},
        "FLASH2": {"hysys_name": "LP Flash", "type": "flashtank"},
        "COLPRE": {"hysys_name": "Column Preheater", "type": "heaterop"},
        "COLUMN": {"hysys_name": "Column 1", "type": "distillation"},
        "COOL2": {"hysys_name": "Product Cooler", "type": "coolerop"},
        "LOOP1": {"hysys_name": "Loop 1", "type": "recycle"},
        "LOOP2": {"hysys_name": "Loop 2", "type": "recycle"},
    }
    tags = {
        "PREHEAT": {"utility": "HP Steam"},
        "FURNACE": {"utility": "Fired Heat"},
        "COOL1": {"utility": "Cooling Water"},
        "COLPRE": {"utility": "LP Steam"},
        "COOL2": {"utility": "Cooling Water"},
        "PUMP": {"utility": "Electricity"},
        "COMP": {"utility": "Electricity"},
    }
    return {
        "handle_table": {"units": units, "streams": {}, "energy_streams": {}},
        "structure_operations": ops,
        "tags": tags,
    }


def small_plant_record() -> dict:
    """A small plant of another shape: feed, pump, heater, valve, flash drum,
    compressor, cooler and one column."""
    ops = {
        "Feed pump": _op(
            "pumpop", {"FeedStream": ["Feed"], "ProductStream": ["Feed P"]}, ["Q-P"]
        ),
        "Feed heater": _op(
            "heaterop",
            {"FeedStream": ["Feed P"], "ProductStream": ["Feed hot"]},
            ["Q-H"],
        ),
        "Letdown": _op(
            "valveop", {"FeedStream": ["Feed hot"], "ProductStream": ["Flash in"]}
        ),
        "Flash": _op(
            "flashtank",
            {
                "Feeds": ["Flash in"],
                "VapourProduct": ["Flash gas"],
                "LiquidProduct": ["Flash liq"],
            },
        ),
        "Gas compressor": _op(
            "compressor",
            {"FeedStream": ["Flash gas"], "ProductStream": ["Gas out"]},
            ["Q-K"],
        ),
        "Gas cooler": _op(
            "coolerop",
            {"FeedStream": ["Gas out"], "ProductStream": ["Gas product"]},
            ["Q-C"],
        ),
        "Splitter": _op(
            "distillation",
            {
                "Feeds": ["Flash liq"],
                "TopVapourProduct": [],
                "TopLiquidProduct": ["Light"],
                "BtmLiquidProduct": ["Heavy"],
            },
        ),
    }
    units = {
        "PUMP": {"hysys_name": "Feed pump", "type": "pumpop"},
        "HEATER": {"hysys_name": "Feed heater", "type": "heaterop"},
        "VALVE": {"hysys_name": "Letdown", "type": "valveop"},
        "FLASH": {"hysys_name": "Flash", "type": "flashtank"},
        "COMP": {"hysys_name": "Gas compressor", "type": "compressor"},
        "COOLER": {"hysys_name": "Gas cooler", "type": "coolerop"},
        "COLUMN": {"hysys_name": "Splitter", "type": "distillation"},
    }
    return {
        "handle_table": {"units": units},
        "structure_operations": ops,
        "tags": {
            "HEATER": {"utility": "LP Steam"},
            "COOLER": {"utility": "Cooling Water"},
        },
    }


def small_reactor_record() -> dict:
    """A small plant with one plug-flow reactor bed and no bed variable: feed pump,
    heater, the bed, cooler and flash drum (made-up names)."""
    ops = {
        "Charge pump": _op(
            "pumpop",
            {"FeedStream": ["Charge"], "ProductStream": ["Charge P"]},
            ["Q-CP"],
        ),
        "Charge heater": _op(
            "heaterop",
            {"FeedStream": ["Charge P"], "ProductStream": ["Charge hot"]},
            ["Q-CH"],
        ),
        "Converter bed": _op(
            "pfreactorop", {"Feeds": ["Charge hot"], "Product": ["Converted"]}
        ),
        "Product chiller": _op(
            "coolerop",
            {"FeedStream": ["Converted"], "ProductStream": ["Chilled"]},
            ["Q-PC"],
        ),
        "Knockout": _op(
            "flashtank",
            {
                "Feeds": ["Chilled"],
                "VapourProduct": ["Off gas"],
                "LiquidProduct": ["Crude"],
            },
        ),
    }
    units = {
        "PUMP": {"hysys_name": "Charge pump", "type": "pumpop"},
        "HEATER": {"hysys_name": "Charge heater", "type": "heaterop"},
        "CONVERTER": {"hysys_name": "Converter bed", "type": "pfreactorop"},
        "CHILLER": {"hysys_name": "Product chiller", "type": "coolerop"},
        "KNOCKOUT": {"hysys_name": "Knockout", "type": "flashtank"},
    }
    return {
        "handle_table": {"units": units},
        "structure_operations": ops,
        "tags": {
            "HEATER": {"utility": "LP Steam"},
            "CHILLER": {"utility": "Cooling Water"},
        },
    }


REACTOR_BED = "Converter bed"
REACTOR_BED_VOLUME_M3 = 12.0  # invented: the stand-in base folder's bed volume
REACTOR_DUTIES = {"HEATER": 900.0, "CHILLER": -700.0}
REACTOR_UTILITIES = {"HEATER": "LP Steam", "CHILLER": "Cooling Water"}
REACTOR_POWERS = {"PUMP": 4.0}
REACTOR_T = {
    "Charge P": 30.0,
    "Charge hot": 120.0,
    "Converted": 150.0,
    "Chilled": 45.0,
    "Off gas": 45.0,
}
REACTOR_P = {
    "Charge": 150.0,
    "Charge P": 900.0,
    "Charge hot": 860.0,
    "Converted": 820.0,
    "Chilled": 800.0,
    "Off gas": 800.0,
    "Crude": 800.0,
}
REACTOR_FLOWS = {
    "Off gas": {"Light": 5.0, "Heavy": 0.5},
    "Crude": {"Light": 35.0, "Heavy": 60.0},
}


def stand_in_physical(beds: list[dict]) -> dict:
    """The ``physical.json`` of a stand-in base folder (``BASE_FOLDER.md``): its beds
    with ``volume_m3`` (STRUCTURE.md, 4.6 and 4.8, change 4); the other keys empty."""
    return {
        "search_settings": [],
        "reporting_settings": [],
        "beds": [dict(b) for b in beds],
        "reference_flows_kgmole_h": {},
        "feed_materials": {},
        "credited_stream_ids": [],
        "sources": {},
    }


# Invented round readings for the small plant (two made-up components).
SMALL_WEIGHTS = {"Light": 50.0, "Heavy": 100.0}
SMALL_DUTIES = {
    "HEATER": 800.0,
    "COOLER": -350.0,
    "COLUMN/cond": -1500.0,
    "COLUMN/reb": 1600.0,
}
SMALL_UTILITIES = {
    "HEATER": "LP Steam",
    "COOLER": "Cooling Water",
    "COLUMN/cond": "Cooling Water",
    "COLUMN/reb": "LP Steam",
}
SMALL_POWERS = {"PUMP": 5.0, "COMP": 200.0}
SMALL_T = {
    "Feed P": 30.0,
    "Feed hot": 120.0,
    "Gas out": 150.0,
    "Gas product": 50.0,
    "Flash gas": 100.0,
    "Light": 60.0,
    "Heavy": 140.0,
}
SMALL_P = {
    "Feed": 150.0,
    "Feed P": 1100.0,
    "Feed hot": 1050.0,
    "Flash in": 400.0,
    "Flash gas": 400.0,
    "Flash liq": 400.0,
    "Gas out": 1200.0,
    "Gas product": 1150.0,
    "Light": 320.0,
    "Heavy": 350.0,
}
SMALL_FLOWS = {
    "Flash liq": {"Light": 50.0, "Heavy": 50.0},
    "Flash gas": {"Light": 40.0, "Heavy": 2.0},
    "Light": {"Light": 49.0, "Heavy": 1.0},
}
SMALL_COLUMNS = {"COLUMN": (20, True)}
