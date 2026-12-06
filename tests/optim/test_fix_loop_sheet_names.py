"""Stand-in tests of FIX-LOOP's task 3 (amendment 205, 205.3, item 2; the advising
session's order): a sheet whose labels are not the fork's names, because the drawing
prints none (``ANSWERS_FORMAT.md``, the location: ``label`` is "the label as the drawing
prints it, or a name the source sheet gives where the drawing prints none").

``case.answers_by_slot`` meets a sheet's label to the fork's build by ``match_unit`` (the
build's key, or the first word of its name). Where the drawing prints no label on the
column, the fork names it by words of its own, and a sheet's label of the column meets
neither: every value at the column then filled no slot and was listed as unused, so the
loop ran the column without the user's pressures. THE COLUMN'S FALL-BACK: a value at a
column whose label meets no unit is at the case's column where the fork's build holds one
column and the sheet one column entry, with this label (as D0 takes the sheet's column
entry: ``d0_driver._column_answer``, amendment 70, 70.7, item 1 (d)).

The sheet is the development case Oracle 3's own (``docs/optimization/sprint/dev_cases/
oracle3``), loaded as in ``test_fix_loop_default_rows``; the build is the stand-in of
Oracle 3's train there, with the column's key and name of this file's own, as the fork
gives them to a column that the drawing does not label. The guards: with a label that
meets the build, two columns, or no one column entry of this label, nothing changes; and
the development cases map as at 9a0297f (Oracle 3 on the stand-in; cs4 on the fork's
builds of cs4 that the repository keeps; the sheets of cs4's separation section on the
crop's fork and D0). No HYSYS, no model call.
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import pytest

from sketch2sim.optim.spec_loop import answers as fmt
from sketch2sim.optim.spec_loop import case as cs
from sketch2sim.optim.spec_loop import d0_driver as drv
from sketch2sim.optim.spec_loop.status import CasePlan, UnitPlan
from sketch2sim.optim.spec_loop.values_agent import UnitObjects, instances_for

from . import test_fix_loop_default_rows as rows
from .test_spec_loop_case import _case, crop  # noqa: F401 - the crop's fixture

ROOT = Path(__file__).resolve().parents[2]
FIXTURES = ROOT / "tests" / "optim" / "fixtures"
DEV_CASES = ROOT / "docs" / "optimization" / "sprint" / "dev_cases"

COLUMN = rows.COLUMN
"""The sheet's label of its column, as Oracle 3's drawing prints it."""
FEED = "1"
"""The sheet's label of its feed, as Oracle 3's drawing prints it."""
UNLABELLED = "Distillation column"
"""The column's key and name in this file's build, as the fork names a column that the
drawing does not label: neither meets the sheet's label."""
COLUMN_VALUES = {"a14", "a15", "a16"}
"""Oracle 3's values at its column (the top, the bottom, the condenser)."""


def stand_in(
    *,
    column: tuple[str, str] = (COLUMN, COLUMN),
    feed: tuple[str, str] = (f"S{FEED}", FEED),
) -> tuple[drv.ForkBuild, cs.CaseObjects]:
    """The stand-in of Oracle 3's train (``test_fix_loop_default_rows.stand_in``) with
    the column's build key and HYSYS name ``column`` and the feed stream's build key and
    name ``feed``; the defaults are those that the sheet's labels meet."""
    column_key, column_name = column
    feed_key, feed_name = feed
    units = []
    for label, kind, feeds, products, energy in rows.UNITS:
        name = label
        if label == COLUMN:
            label, name = column_key, column_name
        feeds = tuple(feed_name if s == FEED else s for s in feeds)
        units.append((label, name, kind, feeds, products, energy))
    streams = {f"S{s}": s for s in rows.STREAMS if s != FEED}
    streams[feed_key] = feed_name
    build = drv.ForkBuild(
        units={label: drv.ForkUnit(label, name, kind) for label, name, kind, *_ in units},
        streams=streams,
        column_products={column_key: {"distillate": "S9", "bottoms": "S13"}},
    )
    plan = CasePlan(
        tuple(UnitPlan(name, kind, f, p, e) for _, name, kind, f, p, e in units),
        (feed_name,),
        ("10", "16", "18"),
    )
    case = cs.CaseObjects(
        plan,
        [UnitObjects(name, kind, label, f, p, e) for label, name, kind, f, p, e in units],
        {feed_name: cs._label(feed_key)},
        column=column_name,
        column_label=column_key,
        spec_names={**cs.TEMPLATE_SPEC_NAMES, "purity": "Made-up Purity"},
        partial=False,
        component_order=[],
        labels={name: label for label, name, *_ in units},
        folded_overhead={"E-102", rows.DRUM, "P-102"},
        drum=rows.DRUM,
    )
    return build, case


def mapped(sheet: Any, build: drv.ForkBuild, case: cs.CaseObjects) -> cs.SlotAnswers:
    """``answers_by_slot`` as the stage calls it (``test_fix_loop_default_rows.mapped``),
    on ``build`` and ``case``."""
    defaults = rows.load_defaults()
    return cs.answers_by_slot(
        case,
        sheet,
        build,
        slot_ids={i.id for i in rows.instances(case)},
        condenser_drop=("CONDENSER-DP", float(defaults["CONDENSER-DP"].value or 0.0)),
        condenser_tolerance=(
            "CONDENSER-P-TOL",
            float(defaults["CONDENSER-P-TOL"].value or 0.0),
        ),
        to_kpa_abs=rows.case_basis.to_kpa_abs,
    )


def with_values(sheet: fmt.AnswerSheet, *added: dict[str, Any]) -> fmt.AnswerSheet:
    """The sheet with answers of this file's own added: answers at places the source sheet
    does not hold, so they are kept out of its checks (the stand-in's own answers)."""
    data = {**sheet.data, "values": [*sheet.data["values"], *added]}
    return fmt.AnswerSheet(path=sheet.path, sha256=sheet.sha256, data=data)


def moved(sheet: fmt.AnswerSheet, ident: str, new: str, **location: str) -> dict[str, Any]:
    """The sheet's answer ``ident`` under the id ``new`` at ``location``."""
    entry = next(e for _, e in sheet.entries() if e.get("id") == ident)
    return {**entry, "id": new, "location": location}


def test_the_one_column_takes_its_pressures_named_by_a_label_the_fork_does_not_give(
    tmp_path,
):
    sheet = rows.load(tmp_path, lambda d: None)
    build, case = stand_in(column=(UNLABELLED, UNLABELLED))
    assert drv.match_unit(build, COLUMN) is None  # neither the key nor the name meets it
    out = mapped(sheet, build, case)
    assert out.by_slot[f"{UNLABELLED}:top_pressure"]["id"] == "a14"
    assert out.by_slot[f"{UNLABELLED}:bottom_pressure"]["id"] == "a15"
    assert out.by_slot[f"{UNLABELLED}:condenser_pressure_drop"]["id"] == "a14-a16"
    assert COLUMN_VALUES.isdisjoint(rows._listed(out))


def test_the_one_column_takes_the_drops_at_its_parts_named_by_such_a_label(tmp_path):
    """The drops answered at the column's condenser and reboiler fill the column's slots;
    with no top answered (a14 out), the top is the condenser's pressure plus the answered
    drop, as for a column whose label meets the build."""
    sheet = rows.load(tmp_path, lambda d: rows._drop(d["values"], "a14"))
    sheet = with_values(
        sheet,
        moved(sheet, "a13", "x01", kind="column", label=COLUMN, part="condenser"),
        moved(sheet, "a19", "x02", kind="column", label=COLUMN, part="reboiler"),
    )
    build, case = stand_in(column=(UNLABELLED, UNLABELLED))
    out = mapped(sheet, build, case)
    assert out.by_slot[f"{UNLABELLED}:condenser_pressure_drop"]["id"] == "x01"
    assert out.by_slot[f"{UNLABELLED}:reboiler_pressure_drop"]["id"] == "x02"
    assert out.by_slot[f"{UNLABELLED}:top_pressure"]["id"] == "a16+x01"
    assert out.by_slot[f"{UNLABELLED}:bottom_pressure"]["id"] == "a15"
    assert {"x01", "x02", "a15", "a16"}.isdisjoint(rows._listed(out))


# -- the guards: the fall-back acts only where today's code lists the value (each passes at
# -- 9a0297f too) ----------------------------------------------------------------------------


def _column_values_listed(out: cs.SlotAnswers, column: str) -> None:
    """The values at the column fill none of its slots and are listed, as before."""
    assert COLUMN_VALUES <= rows._listed(out)
    slots = ("top_pressure", "bottom_pressure", "condenser_pressure_drop")
    assert not {f"{column}:{s}" for s in slots} & set(out.by_slot)


def test_oracle3_whose_label_meets_the_build_maps_as_before(tmp_path):
    """Oracle 3's own label meets its column: the same slots as at the ruled commit
    (``test_fix_loop_default_rows``, the guard there)."""
    out = mapped(rows.load(tmp_path, lambda d: None), *stand_in())
    assert out.record()["by_slot"] == {
        **rows.AS_GIVEN,
        f"{COLUMN}:top_pressure": "a14",
        f"{COLUMN}:condenser_pressure_drop": "a14-a16",
    }
    assert out.unmapped == []


def test_a_build_of_two_columns_takes_no_column_by_such_a_label(tmp_path):
    build, case = stand_in(column=(UNLABELLED, UNLABELLED))
    build.units["T-102"] = drv.ForkUnit("T-102", "T-102", "distillation")
    out = mapped(rows.load(tmp_path, lambda d: None), build, case)
    _column_values_listed(out, UNLABELLED)


@pytest.mark.parametrize(
    "change",
    [
        pytest.param(
            lambda d: d["columns"][0].update(label="Tower"),
            id="a column entry of another label",
        ),
        pytest.param(
            lambda d: d["columns"].append({**d["columns"][0], "label": "Tower"}),
            id="two column entries",
        ),
    ],
)
def test_a_sheet_without_one_column_entry_of_this_label_takes_no_column(
    tmp_path, change
):
    build, case = stand_in(column=(UNLABELLED, UNLABELLED))
    out = mapped(rows.load(tmp_path, change), build, case)
    _column_values_listed(out, UNLABELLED)


def _record(out: cs.SlotAnswers) -> dict[str, Any]:
    record = out.record()
    return {
        "by_slot": record["by_slot"],
        "derived": sorted(record["derived"]),
        "converted": sorted(record["converted"]),
        "unmapped": sorted(str(u["id"]) for u in record["unmapped"]),
    }


CS4 = {
    "by_slot": {"T-101:final_purity": "a05"},
    "derived": [],
    "converted": [],
    "unmapped": ["a06", "a07", "a08", "a09", "a10", "a11", "a12", "a13"],
}
"""cs4's own sheet on the fork's builds of cs4 that the repository keeps
(``tests/optim/fixtures/fork_records``) with D0's tracked record of cs4
(``tests/optim/fixtures/cs4/d0_record_sample.json``), as at 9a0297f."""
SECTION = {
    "oracle2": {
        "by_slot": {
            "9:composition": "a08",
            "9:molar_flow": "a07",
            "9:pressure": "a10",
            "9:temperature": "a09",
            "C-101A/B:outlet_pressure": "a13",
            "E-102:outlet_temperature": "a11",
            "E-102:pressure_drop": "a10-a12",
            "E-103:outlet_temperature": "a15",
            "E-103:pressure_drop": "a14-a16",
            "E-105:outlet_temperature": "a21",
            "T-101:bottom_pressure": "a19+CONDENSER-DP+a18",
            "T-101:condenser_temperature": "a23",
            "T-101:final_purity": "a06",
            "T-101:top_pressure": "a19+CONDENSER-DP",
            "V-103:pressure_drop": "a12-VESSEL-DP-a14",
        },
        "derived": [
            "a10-a12",
            "a12-VESSEL-DP-a14",
            "a14-a16",
            "a19+CONDENSER-DP",
            "a19+CONDENSER-DP+a18",
        ],
        "converted": [],
        "unmapped": ["a17", "a20", "a22"],
    },
    "cs4_separation": {
        "by_slot": {
            "9:composition": "a07",
            "9:molar_flow": "a06",
            "9:pressure": "a09",
            "9:temperature": "a08",
            "T-101:final_purity": "a05",
        },
        "derived": [],
        "converted": [],
        "unmapped": [],
    },
}
"""The sheets of cs4's separation section (the Oracle 2 crop's, and the section's own) on
the crop's fork and D0 (``test_spec_loop_case``, its fixture), as at 9a0297f."""


@pytest.mark.parametrize("fork", ["cs4_f62", "cs4_p1"])
def test_cs4_maps_as_before(fork):
    record = json.loads((FIXTURES / "cs4" / "d0_record_sample.json").read_text(encoding="utf-8"))
    sheet = fmt.load_answers(DEV_CASES / "cs4" / "answers.json")
    folder = FIXTURES / "fork_records" / fork
    build = drv.read_fork_build(folder / "hysys_combined_latest.py")
    view = json.loads((folder / "step7_unit_view.json").read_text(encoding="utf-8"))
    case = cs.case_from_d0(record, build, sheet, unit_view=view)
    ids = {
        i.id
        for i in instances_for(
            case.units,
            case.feeds,
            partial_condenser=case.partial,
            spec_names=case.spec_names,
        )
    }
    assert _record(cs.answers_by_slot(case, sheet, build, slot_ids=ids)) == CS4


@pytest.mark.parametrize(
    "name, path",
    [
        ("oracle2", rows.ORACLE2 / "answers.json"),
        ("cs4_separation", DEV_CASES / "cs4_separation" / "answers.json"),
    ],
)
def test_cs4s_separation_section_maps_as_before(crop, name, path):  # noqa: F811
    case, instances = _case(crop)
    _, build, _, _ = crop
    sheet = fmt.load_answers(path)
    out = cs.answers_by_slot(case, sheet, build, slot_ids={i.id for i in instances})
    assert _record(out) == SECTION[name]
