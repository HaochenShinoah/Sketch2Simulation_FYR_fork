"""Stand-in tests of FIX-LOOP's task 1 (amendment 205, 205.3, item 2): a row of the user
sheet that carries no value (a DEFAULT row).

A DEFAULT row carries no ``value`` (``ANSWERS_FORMAT.md``: ``null``, and the loader takes
an entry without the key too) but may carry a ``unit``: the user gives no value, and the
DEFAULT rule applies (``ANSWERS_FORMAT.md``, the answer entry; ``USER_SHEET.md``, section
4, point 7). Every reader of an entry's value in ``spec_loop/case.py``,
``spec_loop/answers.py`` and ``spec_loop/stage.py`` reads such a row as no value. In
``case.answers_by_slot`` it fills no slot, enters no derivation and counts as used: it is
neither in ``by_slot`` nor in ``unmapped``, and the slot it names takes its own row of
``defaults.csv`` in the fill (``values_agent.fallback_fill``), as a slot without an answer
does.

Before the mend: a row at a column's part ``condenser`` ended the mapping with a TypeError
(``float(None)``: the condenser's drop beside the top, or added to the condenser's
pressure where no top is answered); so did a row at a flash drum whose feed pressure is
known (``derive_drops``); a row at a column's part ``reboiler`` stayed in ``by_slot``
without a value, and the fill asked a question about it in place of taking the slot's own
row.

The sheets are this file's own: the answer sheet and the source sheet of the development
case Oracle 3 (``docs/optimization/sprint/dev_cases/oracle3``) with DEFAULT rows put in;
the stage's own tests run on the Oracle 2 crop's sheet with one DEFAULT row put in. The
fork's build and the case of the readers' tests are a stand-in of Oracle 3's train with
one flash drum of this file's own (``V-901``) between the bottoms pump and the bottoms
cooler, so that the drum's feed pressure is known from the pump's answered outlet
pressure. No HYSYS, no model call.
"""

from __future__ import annotations

import json
import shutil
from collections.abc import Callable
from pathlib import Path
from typing import Any

import pytest

from sketch2sim.optim import case_basis
from sketch2sim.optim.spec_loop import __main__ as command
from sketch2sim.optim.spec_loop import answers as fmt
from sketch2sim.optim.spec_loop import case as cs
from sketch2sim.optim.spec_loop import d0_driver as drv
from sketch2sim.optim.spec_loop import stage as stg
from sketch2sim.optim.spec_loop.status import CasePlan, UnitPlan
from sketch2sim.optim.spec_loop.templates import load_defaults
from sketch2sim.optim.spec_loop.values_agent import (
    UnitObjects,
    fallback_fill,
    instances_for,
)

from .test_spec_loop_stage import ORACLE2, _log, chain  # noqa: F401 - the fixture

ROOT = Path(__file__).resolve().parents[2]
ORACLE3 = ROOT / "docs" / "optimization" / "sprint" / "dev_cases" / "oracle3"
COLUMN, DRUM, FLASH = "T-101", "V-101", "V-901"
UNITS = (
    # label (also the HYSYS name), HYSYS type, feeds, products, energy: Oracle 3's train,
    # its overhead folded into the column, and a flash drum of this file's own between
    # the bottoms pump and the bottoms cooler
    ("P-101", "pumpop", ("1",), ("2",), "Q-P-101"),
    ("E-101", "heaterop", ("2",), ("3",), "Q-E-101"),
    (COLUMN, "distillation", ("3",), ("9", "13"), None),
    ("E-104", "coolerop", ("9",), ("10",), "Q-E-104"),
    ("P-103", "pumpop", ("13",), ("14",), "Q-P-103"),
    (FLASH, "flashtank", ("14",), ("18", "15"), None),
    ("E-105", "coolerop", ("15",), ("16",), "Q-E-105"),
)
STREAMS = ("1", "2", "3", "9", "10", "13", "14", "15", "16", "18")
RULES = {f"defaults.csv row {row}" for row in load_defaults()}
"""The rules that a DEFAULT row of this file's sheets may name: a row of defaults.csv."""


def stand_in() -> tuple[drv.ForkBuild, cs.CaseObjects]:
    """The fork's build and the case of the stand-in train (a total condenser)."""
    build = drv.ForkBuild(
        units={label: drv.ForkUnit(label, label, kind) for label, kind, *_ in UNITS},
        streams={f"S{name}": name for name in STREAMS},
        column_products={COLUMN: {"distillate": "S9", "bottoms": "S13"}},
    )
    plan = CasePlan(
        tuple(UnitPlan(label, kind, f, p, e) for label, kind, f, p, e in UNITS),
        ("1",),
        ("10", "16", "18"),
    )
    case = cs.CaseObjects(
        plan,
        [UnitObjects(label, kind, label, f, p, e) for label, kind, f, p, e in UNITS],
        {"1": "1"},
        column=COLUMN,
        column_label=COLUMN,
        spec_names={**cs.TEMPLATE_SPEC_NAMES, "purity": "Made-up Purity"},
        partial=False,
        component_order=[],
        labels={label: label for label, *_ in UNITS},
        folded_overhead={"E-102", DRUM, "P-102"},
        drum=DRUM,
    )
    return build, case


def instances(case: cs.CaseObjects) -> list[Any]:
    """The case's slots as the stage takes them (the loop's own slots left out)."""
    return [
        i
        for i in instances_for(
            case.units,
            case.feeds,
            partial_condenser=case.partial,
            spec_names=case.spec_names,
        )
        if i.slot.name not in stg.LOOP_OWNED
    ]


def default_row(
    ident: str,
    quantity: str,
    location: dict[str, Any],
    unit: str,
    row: str,
    *,
    with_value_key: bool = True,
    **bases: str,
) -> dict[str, Any]:
    """A DEFAULT row as the format writes it: no value (null, or with
    ``with_value_key=False`` no key at all), a unit, its bases, the rule naming a row."""
    entry: dict[str, Any] = {"id": ident, "quantity": quantity, "location": location}
    if with_value_key:
        entry["value"] = None
    entry.update(unit=unit, **bases, source="DEFAULT", rule=f"defaults.csv row {row}")
    return entry


def _at(kind: str, label: str, **more: str) -> dict[str, str]:
    return {"kind": kind, "label": label, **more}


def _replace(values: list[dict[str, Any]], ident: str, entry: dict[str, Any]) -> None:
    """Put ``entry`` in the place of the sheet's entry ``ident``."""
    index = next(i for i, e in enumerate(values) if e["id"] == ident)
    values[index] = entry


def _drop(values: list[dict[str, Any]], ident: str) -> None:
    values[:] = [e for e in values if e["id"] != ident]


def load(tmp_path: Path, change: Callable[[dict[str, Any]], None]) -> fmt.AnswerSheet:
    """The changed copy of Oracle 3's sheet, loaded by the chain's loader with the rules
    of defaults.csv, after checks 1 to 6 against Oracle 3's own source sheet: a sheet of
    the format."""
    data = json.loads((ORACLE3 / "answers.json").read_text(encoding="utf-8"))
    change(data)
    folder = tmp_path / "sheet"
    folder.mkdir(exist_ok=True)
    path = folder / "answers.json"
    path.write_text(json.dumps(data, indent=1), encoding="utf-8")
    source = folder / "source.json"
    shutil.copyfile(ORACLE3 / "source.json", source)
    sheet = fmt.load_answers(path, known_rules=RULES)
    source_data, sha = fmt.load_source(source)
    assert fmt.check_against_source(sheet.data, source_data, sha) == []
    return sheet


def mapped(sheet: fmt.AnswerSheet) -> cs.SlotAnswers:
    """``answers_by_slot`` as the stage calls it, on the stand-in."""
    build, case = stand_in()
    defaults = load_defaults()
    return cs.answers_by_slot(
        case,
        sheet,
        build,
        slot_ids={i.id for i in instances(case)},
        condenser_drop=("CONDENSER-DP", float(defaults["CONDENSER-DP"].value or 0.0)),
        condenser_tolerance=(
            "CONDENSER-P-TOL",
            float(defaults["CONDENSER-P-TOL"].value or 0.0),
        ),
        to_kpa_abs=case_basis.to_kpa_abs,
    )


def _carry_values(out: cs.SlotAnswers) -> None:
    for slot, entry in {**out.by_slot, **out.derived}.items():
        assert entry.get("value") is not None, slot


def _filled_by(out: cs.SlotAnswers) -> set[str]:
    """The sheet's ids that fill a slot or enter a derivation."""
    return {
        i
        for e in [*out.by_slot.values(), *out.derived.values()]
        for i in cs.ids_of(str(e["id"]))
    }


def _listed(out: cs.SlotAnswers) -> set[str]:
    return {str(u["id"]) for u in out.unmapped}


def _fill(out: cs.SlotAnswers) -> tuple[dict[str, Any], list[dict[str, Any]], list[Any]]:
    """The fallback fill of the stand-in's slots from ``out``: proposals by slot, the
    questions, the slots."""
    _, case = stand_in()
    slots = instances(case)
    result = fallback_fill(slots, out.by_slot, load_defaults())
    return {p.slot: p for p in result.proposals}, result.questions, slots


def _takes_its_own_row(out: cs.SlotAnswers, slot: str, ident: str) -> None:
    """The fill gives ``slot`` its own row of defaults.csv, as a slot without an answer,
    and asks no question about it or about the DEFAULT row ``ident``."""
    proposals, questions, slots = _fill(out)
    inst = next(i for i in slots if i.id == slot)
    row = load_defaults()[inst.slot.default]
    assert row.value is not None  # the row gives a value: the fill writes it
    taken = proposals[slot]
    assert (taken.source, taken.ref, taken.value) == ("DEFAULT", row.id, row.value)
    assert all(q["slot"] != slot for q in questions)
    assert all(q.get("answer") != ident for q in questions)


# -- case._kpa ------------------------------------------------------------------------------


@pytest.mark.parametrize("with_value_key", [True, False], ids=["null", "no key"])
@pytest.mark.parametrize(
    "quantity, unit, bases",
    [
        ("pressure", "kPa", {"pressure_basis": "absolute"}),
        ("pressure", "bar", {"pressure_basis": "absolute"}),
        ("pressure", "MPa", {"pressure_basis": "absolute"}),
        ("pressure_drop", "kPa", {}),
        ("pressure_drop", "bar", {}),
        ("pressure_drop", "MPa", {}),
    ],
)
def test_a_default_row_gives_no_pressure_in_kpa(quantity, unit, bases, with_value_key):
    entry = default_row(
        "d01", quantity, _at("unit", FLASH), unit, "VESSEL-DP",
        with_value_key=with_value_key, **bases,
    )
    assert cs._kpa(entry) is None
    answered = {**entry, "value": 2, "source": "drawing", "source_ref": "made-up"}
    answered.pop("rule")
    assert cs._kpa(answered) == 2 * cs.PRESSURE_TO_KPA[unit]  # as before


# -- case.absolute_pressures ----------------------------------------------------------------


def test_a_default_gauge_pressure_is_neither_converted_nor_left_as_an_error(tmp_path):
    sheet = load(
        tmp_path,
        lambda d: _replace(
            d["values"],
            "a17",
            default_row(
                "d07", "pressure", _at("unit", "P-103", port="outlet"), "bar",
                "VESSEL-DP", pressure_basis="gauge",
            ),
        ),
    )
    converted, left = cs.absolute_pressures(sheet, case_basis.to_kpa_abs)
    assert "d07" not in converted and [x["id"] for x in left] == []
    assert {"a10", "a11"} <= set(converted)  # the answered gauge pressures, as before
    out = mapped(sheet)
    assert "d07" not in _filled_by(out) | _listed(out)
    assert "P-103:outlet_pressure" not in out.by_slot


# -- case.answers_by_slot: the three places (a column's parts, a unit) ------------------------


def _condenser(data: dict[str, Any]) -> None:
    """A DEFAULT drop at the column's part ``condenser``, and no top pressure answered
    (a14 out): the top is the condenser's pressure (a16) plus the condenser's drop."""
    _drop(data["values"], "a14")
    data["values"].append(
        default_row("d01", "pressure_drop", _at("column", COLUMN, part="condenser"), "kPa", "CONDENSER-DP")
    )


def _reboiler(data: dict[str, Any]) -> None:
    """A DEFAULT drop at the column's part ``reboiler``."""
    data["values"].append(
        default_row("d02", "pressure_drop", _at("column", COLUMN, part="reboiler"), "bar", "REBOILER-DP")
    )


def _flash(data: dict[str, Any]) -> None:
    """A DEFAULT drop at the flash drum, whose feed pressure is known (the bottoms pump's
    answered outlet pressure, a17)."""
    data["values"].append(
        default_row("d03", "pressure_drop", _at("unit", FLASH), "MPa", "VESSEL-DP")
    )


PLACES = [
    pytest.param("d01", f"{COLUMN}:condenser_pressure_drop", _condenser, id="condenser"),
    pytest.param("d02", f"{COLUMN}:reboiler_pressure_drop", _reboiler, id="reboiler"),
    pytest.param("d03", f"{FLASH}:pressure_drop", _flash, id="unit"),
]


@pytest.mark.parametrize("ident, slot, change", PLACES)
def test_a_default_row_fills_no_slot_and_is_not_listed(tmp_path, ident, slot, change):
    out = mapped(load(tmp_path, change))
    _carry_values(out)
    assert ident not in _filled_by(out)
    assert ident not in _listed(out)
    assert slot not in out.by_slot


@pytest.mark.parametrize("ident, slot, change", PLACES)
def test_the_slot_a_default_row_names_takes_its_own_row(tmp_path, ident, slot, change):
    _takes_its_own_row(mapped(load(tmp_path, change)), slot, ident)


def test_a_default_condenser_drop_leaves_the_top_to_the_condensers_own_row(tmp_path):
    """No top pressure answered: the top is the condenser's pressure plus the row
    CONDENSER-DP, as where the sheet gives no drop."""
    out = mapped(load(tmp_path, _condenser))
    top = out.by_slot[f"{COLUMN}:top_pressure"]
    assert top["id"] == "a16+CONDENSER-DP"


def test_a_default_drop_naming_another_row_leaves_the_slot_its_own_row(tmp_path):
    """The slot takes its own row whatever row the DEFAULT row's rule names: the rule is
    not read for a value."""

    def change(data: dict[str, Any]) -> None:
        data["values"].append(
            default_row("d03", "pressure_drop", _at("unit", FLASH), "kPa", "HX-DP")
        )

    out = mapped(load(tmp_path, change))
    assert "d03" not in _filled_by(out) | _listed(out)
    _takes_its_own_row(out, f"{FLASH}:pressure_drop", "d03")


def test_a_default_pressure_at_a_stream_enters_no_drop_derivation(tmp_path):
    """derive_drops: a pressure that is a DEFAULT row is no known pressure, so the cooler
    between two such rows gets no derived drop, and its slot takes its own row."""

    def change(data: dict[str, Any]) -> None:
        values = data["values"]
        _drop(values, "a21")  # the cooler's answered drop
        values += [
            default_row(
                "d17", "pressure", _at("stream", "15", role="internal"), "bar",
                "VESSEL-DP", pressure_basis="absolute",
            ),
            default_row(
                "d18", "pressure", _at("stream", "16", role="product"), "kPa",
                "VESSEL-DP", pressure_basis="absolute",
            ),
        ]

    out = mapped(load(tmp_path, change))
    _carry_values(out)
    assert not {"d17", "d18"} & (_filled_by(out) | _listed(out))
    assert "E-105:pressure_drop" not in out.by_slot
    _takes_its_own_row(out, "E-105:pressure_drop", "d17")


def every_quantity(data: dict[str, Any]) -> None:
    """Oracle 3's sheet with a DEFAULT row of each quantity class that the format allows
    as DEFAULT, each with a unit of the format (d01 to d16)."""
    values = data["values"]
    values += [
        # beside the answered top (a14) and the condenser's answered pressure (a16)
        default_row("d01", "pressure_drop", _at("column", COLUMN, part="condenser"), "kPa", "CONDENSER-DP"),
        default_row("d02", "pressure_drop", _at("column", COLUMN, part="reboiler"), "bar", "REBOILER-DP"),
        default_row("d03", "pressure_drop", _at("unit", FLASH), "MPa", "VESSEL-DP"),
        default_row("d04", "pressure_drop", _at("column", COLUMN), "kPa", "REBOILER-DP"),
    ]
    _replace(values, "a21", default_row("d05", "pressure_drop", _at("unit", "E-105"), "kPa", "HX-DP"))
    _replace(values, "a20", default_row("d06", "temperature", _at("unit", "E-105", port="outlet"), "C", "HX-DP"))
    _replace(
        values,
        "a15",
        default_row("d08", "pressure", _at("column", COLUMN, part="bottom"), "bar", "VESSEL-DP", pressure_basis="absolute"),
    )
    _replace(values, "a07", default_row("d09", "flow", _at("stream", "1", role="feed"), "t/h", "VESSEL-DP"))
    _replace(
        values,
        "a08",
        default_row("d10", "composition", _at("stream", "1", role="feed"), "fraction", "VESSEL-DP", basis="mass"),
    )
    data["product"]["purity"] = default_row(
        "d11", "purity", _at("stream", "10", role="product"), "fraction", "VESSEL-DP", basis="mole"
    )
    data["columns"][0].update(
        stages=default_row("d12", "stage_count", _at("column", COLUMN), "", "COLUMN-STAGES-MIN"),
        feed_stage=default_row("d13", "feed_stage", _at("column", COLUMN), "", "COLUMN-STAGES-MIN"),
        condenser_type=default_row(
            "d14", "condenser_type", _at("column", COLUMN, part="condenser"), "", "CONDENSER-DP"
        ),
    )
    data["property_package"] = default_row("d15", "property_package", _at("case", "oracle3"), "", "VESSEL-DP")
    data["components"].append(default_row("d16", "component_name", _at("case", "oracle3"), "", "VESSEL-DP"))


EVERY = {f"d{n:02d}" for n in range(1, 17)} - {"d07"}
"""The DEFAULT rows of :func:`every_quantity`."""


def test_no_default_row_of_any_class_fills_a_slot_or_is_listed(tmp_path):
    out = mapped(load(tmp_path, every_quantity))
    _carry_values(out)
    assert EVERY.isdisjoint(_filled_by(out) | _listed(out))
    # the sheet's answers fill their slots as before
    assert out.by_slot[f"{COLUMN}:top_pressure"]["id"] == "a14"
    assert out.by_slot[f"{COLUMN}:condenser_pressure_drop"]["id"] == "a14-a16"
    assert out.by_slot["E-101:pressure_drop"]["id"] == "a13"
    for slot in (
        f"{COLUMN}:bottom_pressure",  # d08 gives no pressure, d04 no drop
        f"{COLUMN}:final_purity",  # d11 gives no purity
        "1:molar_flow",
        "1:composition",
        "E-105:outlet_temperature",
    ):
        assert slot not in out.by_slot, slot
    proposals, questions, _ = _fill(out)
    assert not any(q.get("answer") in EVERY for q in questions)
    for slot, ident in (
        (f"{COLUMN}:reboiler_pressure_drop", "d02"),
        (f"{FLASH}:pressure_drop", "d03"),
        ("E-105:pressure_drop", "d05"),
    ):
        _takes_its_own_row(out, slot, ident)


AS_GIVEN = {
    "1:composition": "a08",
    "1:molar_flow": "a07",
    "1:pressure": "a10",
    "1:temperature": "a09",
    "E-101:outlet_temperature": "a12",
    "E-101:pressure_drop": "a13",
    "E-104:outlet_temperature": "a18",
    "E-104:pressure_drop": "a19",
    "E-105:outlet_temperature": "a20",
    "E-105:pressure_drop": "a21",
    "P-101:outlet_pressure": "a11",
    "P-103:outlet_pressure": "a17",
    f"{COLUMN}:bottom_pressure": "a15",
    f"{COLUMN}:final_purity": "a06",
}
"""The slots that Oracle 3's own sheet fills on the stand-in, by the id of each answer,
besides the top and the condenser's drop (the guard below)."""


@pytest.mark.parametrize(
    "change, top, condenser, derived",
    [
        pytest.param(
            lambda d: None, "a14", "a14-a16", ["a14-a16"], id="the sheet as given"
        ),
        pytest.param(
            lambda d: _drop(d["values"], "a14"),
            "a16+CONDENSER-DP",
            None,
            ["a16+CONDENSER-DP"],
            id="no top answered",
        ),
    ],
)
def test_a_sheet_whose_rows_all_carry_values_maps_as_before(
    tmp_path, change, top, condenser, derived
):
    """Oracle 3's own sheet holds no DEFAULT row: the mend changes nothing there. The
    same slots, derivations, conversions and listed answers as at the ruled commit
    9a0297f (this test passes there too)."""
    record = mapped(load(tmp_path, change)).record()
    expected = {**AS_GIVEN, f"{COLUMN}:top_pressure": top}
    if condenser is not None:
        expected[f"{COLUMN}:condenser_pressure_drop"] = condenser
    assert record["by_slot"] == expected
    assert sorted(record["derived"]) == derived
    assert sorted(record["converted"]) == ["a10", "a11", "a17"]  # the gauge pressures
    assert record["unmapped"] == []
    assert set(record) == {"by_slot", "derived", "converted", "unmapped"}


# -- answers.AnswerSheet --------------------------------------------------------------------


@pytest.mark.parametrize("with_value_key", [True, False], ids=["null", "no key"])
def test_the_sheets_package_and_components_read_no_value_from_a_default_row(
    tmp_path, with_value_key
):
    def change(data):
        data["property_package"] = default_row(
            "d15", "property_package", _at("case", "oracle3"), "", "VESSEL-DP",
            with_value_key=with_value_key,
        )
        data["components"].append(default_row(
            "d16", "component_name", _at("case", "oracle3"), "", "VESSEL-DP",
            with_value_key=with_value_key,
        ))

    sheet = load(tmp_path, change)
    given = json.loads((ORACLE3 / "answers.json").read_text(encoding="utf-8"))
    assert sheet.package is None  # the basis agent chooses it, as for "not given"
    assert sheet.components == tuple(e["value"] for e in given["components"])


# -- stage: the feeds, the purity -----------------------------------------------------------


def test_a_feeds_default_flow_and_composition_ask_no_conversion(tmp_path):
    def change(data):
        values = data["values"]
        _replace(values, "a07", default_row("d09", "flow", _at("stream", "1", role="feed"), "t/h", "VESSEL-DP"))
        _replace(values, "a08", default_row(
            "d10", "composition", _at("stream", "1", role="feed"), "fraction", "VESSEL-DP", basis="mass",
        ))

    out = mapped(load(tmp_path, change))
    assert not {"d09", "d10"} & (_filled_by(out) | _listed(out))
    _, case = stand_in()
    logged: list[tuple[str, dict]] = []
    by_slot = dict(out.by_slot)
    assert not stg.needs_conversion(case, by_slot)
    assert stg.feed_compositions(case, by_slot, lambda e, r: logged.append((e, r))) == []
    assert stg.molar_feeds(case, by_slot, {}, case_basis, lambda e, r: logged.append((e, r))) == []
    assert by_slot == out.by_slot and logged == []


def test_an_answered_mass_flow_with_a_default_composition_is_the_named_stop(tmp_path):
    """The user gives no composition and no rule gives one: the stage asks for it by its
    named stop, as where the sheet gives no composition at all."""

    def change(data):
        _replace(data["values"], "a08", default_row(
            "d10", "composition", _at("stream", "1", role="feed"), "fraction", "VESSEL-DP", basis="mass",
        ))

    out = mapped(load(tmp_path, change))
    _, case = stand_in()
    by_slot = dict(out.by_slot)
    assert stg.needs_conversion(case, by_slot)  # the answered mass flow (a07)
    with pytest.raises(stg.LoopStop) as stop:
        stg.molar_feeds(case, by_slot, {}, case_basis, lambda e, r: None)
    assert stop.value.code == "feed_conversion"


# -- the loop stage on the Oracle 2 crop (the stage's own stand-in) ---------------------------


def _crop_sheet(tmp_path: Path, change: Callable[[dict[str, Any]], None]) -> Path:
    data = json.loads((ORACLE2 / "answers.json").read_text(encoding="utf-8"))
    change(data)
    path = tmp_path / "default_rows" / "answers.json"
    path.parent.mkdir(exist_ok=True)
    path.write_text(json.dumps(data, indent=1), encoding="utf-8")
    return path


def _loop(run: Any, answers: Path) -> int:
    """Stage ``loop`` on the crop's fork and D0 (run on the crop's own sheet) with the
    sheet ``answers``."""
    argv = list(run.argv)
    argv[argv.index("--answers") + 1] = str(answers)
    return command.main([*argv, "--stage", "loop"], hooks=run.hooks)


def test_the_loop_stage_runs_with_a_default_drop_row_in_the_sheet(chain, tmp_path):  # noqa: F811
    path = _crop_sheet(
        tmp_path,
        lambda d: d["values"].append(
            default_row(
                "d01", "pressure_drop", _at("column", "T-101", part="condenser"),
                "kPa", "CONDENSER-DP",
            )
        ),
    )
    code = _loop(chain, path)
    assert code == command.EXIT["ok"], _log(chain.folder)[-6:]
    slots = json.loads(
        next((chain.folder / "loop").glob("*/slots.json")).read_text(encoding="utf-8")
    )
    assert "d01" not in slots["by_slot"].values()
    assert "d01" not in {u["id"] for u in slots["unmapped"]}


def test_a_product_purity_without_a_value_is_a_named_stop_of_the_loop_stage(chain, tmp_path):  # noqa: F811
    """No row of defaults.csv gives a purity: the stage asks for it by D0's named stop
    ``stage_inputs_missing`` (no new stop: amendment 205, 205.3, item 3), before HYSYS."""

    def change(data):
        given = data["product"]["purity"]
        data["product"]["purity"] = default_row(
            given["id"], "purity", given["location"], given["unit"], "VESSEL-DP",
            basis=given["basis"],
        )

    code = _loop(chain, _crop_sheet(tmp_path, change))
    assert code == command.EXIT["named_stop"], _log(chain.folder)[-4:]
    stop = json.loads((chain.folder / "questions.json").read_text(encoding="utf-8"))
    assert stop["stop"] == "stage_inputs_missing"
    assert [q["id"] for q in stop["questions"]] == ["q_product_purity"]
