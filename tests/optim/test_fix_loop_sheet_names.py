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
gives them to a column that the drawing does not label. No HYSYS, no model call.
"""

from __future__ import annotations

from typing import Any

from sketch2sim.optim.spec_loop import answers as fmt
from sketch2sim.optim.spec_loop import case as cs
from sketch2sim.optim.spec_loop import d0_driver as drv
from sketch2sim.optim.spec_loop.status import CasePlan, UnitPlan
from sketch2sim.optim.spec_loop.values_agent import UnitObjects

from . import test_fix_loop_default_rows as rows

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
