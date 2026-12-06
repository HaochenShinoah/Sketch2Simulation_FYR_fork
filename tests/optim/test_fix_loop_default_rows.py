"""Stand-in tests of FIX-LOOP's task 1 (amendment 205, 205.3, item 2): a row of the user
sheet that carries no value.

A DEFAULT row carries no ``value`` (``ANSWERS_FORMAT.md``: ``null``, and the loader takes
an entry without the key too) but may carry a ``unit``: the user gives no value, and the
DEFAULT rule that the row names applies (``ANSWERS_FORMAT.md``, the answer entry;
``USER_SHEET.md``, section 4, point 7). Every reader of an entry's value in
``spec_loop/case.py``, ``spec_loop/answers.py`` and ``spec_loop/stage.py`` reads such a
row as no value: it fills no slot as an answer and enters no derivation; where it names a
pressure drop whose slot takes the row of ``defaults.csv`` that its rule names, the slot
takes that row as its DEFAULT; any other such row is listed with why, never dropped
silently. Before the mend ``case._kpa`` did ``float(entry["value"])`` on every pressure
row, so a DEFAULT row of a pressure drop ended stage ``loop`` with a TypeError (a KeyError
where the row holds no key ``value``).

The sheets are this file's own: the answer sheet and the source sheet of the development
case Oracle 3 (``docs/optimization/sprint/dev_cases/oracle3``), with DEFAULT rows put in
for each quantity class that the format allows as DEFAULT; the stage's own tests run on
the Oracle 2 crop's sheet with one DEFAULT row put in. The fork's build and the case of
the readers' tests are a stand-in of Oracle 3's train, with one flash drum of this file's
own (``V-901``) on the bottoms line, so that a vessel's drop has a slot. No HYSYS, no
model call.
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
    # its overhead folded into the column, and a flash drum of this file's own after the
    # bottoms cooler
    ("P-101", "pumpop", ("1",), ("2",), "Q-P-101"),
    ("E-101", "heaterop", ("2",), ("3",), "Q-E-101"),
    (COLUMN, "distillation", ("3",), ("9", "13"), None),
    ("E-104", "coolerop", ("9",), ("10",), "Q-E-104"),
    ("P-103", "pumpop", ("13",), ("14",), "Q-P-103"),
    ("E-105", "coolerop", ("14",), ("15",), "Q-E-105"),
    (FLASH, "flashtank", ("15",), ("16", "17"), None),
)
STREAMS = ("1", "2", "3", "9", "10", "13", "14", "15", "16", "17")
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
        ("10", "16", "17"),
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
    # the cooler's product goes into the flash drum: its slot's own row is HX-DP-PHASE
    _replace(values, "a21", default_row("d05", "pressure_drop", _at("unit", "E-105"), "kPa", "HX-DP"))
    _replace(values, "a20", default_row("d06", "temperature", _at("unit", "E-105", port="outlet"), "C", "HX-DP"))
    _replace(
        values,
        "a17",
        default_row("d07", "pressure", _at("unit", "P-103", port="outlet"), "bar", "VESSEL-DP", pressure_basis="gauge"),
    )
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


TAKEN = {
    f"{COLUMN}:reboiler_pressure_drop": ("d02", "REBOILER-DP"),
    f"{FLASH}:pressure_drop": ("d03", "VESSEL-DP"),
    "E-105:pressure_drop": ("d05", "HX-DP"),
}
"""The slots that the DEFAULT rows of :func:`every_quantity` name and that no answer
fills, with the row each names."""
LISTED = {"d01", "d04", "d06", "d07", "d08", "d09", "d10", "d11"}
"""The DEFAULT rows listed among the answers that fill no slot, with why."""
TAKEN_BY_D0 = {"d12", "d13", "d14", "d15", "d16"}
"""Those of what D0 takes (stage count, feed stage, condenser type, package, component),
which fill no slot of the loop and are not listed, as an answered one."""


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


def _named(out: cs.SlotAnswers) -> dict[str, tuple[str, str]]:
    return {slot: (e["id"], e["row"]) for slot, e in out.defaults.items()}


def _reasons(out: cs.SlotAnswers) -> dict[str, str]:
    return {u["id"]: u["reason"] for u in out.unmapped}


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


# -- case.answers_by_slot (relate_condenser and derive_drops inside it) ----------------------


def test_no_default_row_fills_a_slot_or_enters_a_derivation(tmp_path):
    out = mapped(load(tmp_path, every_quantity))
    _carry_values(out)
    ids = {i for e in [*out.by_slot.values(), *out.derived.values()] for i in cs.ids_of(str(e["id"]))}
    assert ids.isdisjoint(LISTED | TAKEN_BY_D0 | {d for d, _ in TAKEN.values()})
    reasons = _reasons(out)
    assert LISTED <= set(reasons)
    assert set(reasons).isdisjoint(TAKEN_BY_D0)
    for ident in LISTED:  # each names its rule and why it fills no slot
        assert "DEFAULT" in reasons[ident] and "defaults.csv row" in reasons[ident]
    # the sheet's answers fill their slots as before
    assert out.by_slot[f"{COLUMN}:top_pressure"]["id"] == "a14"
    assert out.by_slot["E-101:pressure_drop"]["id"] == "a13"
    assert f"{COLUMN}:bottom_pressure" not in out.by_slot  # d08 gives no pressure
    assert f"{COLUMN}:final_purity" not in out.by_slot  # d11 gives no purity
    assert not {"1:molar_flow", "1:composition", "E-105:outlet_temperature"} & set(out.by_slot)
    assert "P-103:outlet_pressure" not in out.by_slot  # d07, a gauge row


def test_each_slot_that_a_default_drop_names_is_kept_with_its_row(tmp_path):
    out = mapped(load(tmp_path, every_quantity))
    assert _named(out) == TAKEN
    assert out.record()["defaults"] == {
        slot: {"id": ident, "row": row} for slot, (ident, row) in TAKEN.items()
    }
    assert set(_reasons(out)).isdisjoint(d for d, _ in TAKEN.values())


def test_a_default_condenser_drop_beside_the_answered_pressures_does_not_act(tmp_path):
    """The top (a14) and the condenser's pressure (a16) are answered: their difference
    fills the condenser's drop, as where the sheet gives no drop (amendment 26, 26.4,
    item 5); the DEFAULT row's rule does not act there and is listed with why."""
    sheet = load(tmp_path, every_quantity)
    out = mapped(sheet)
    held = out.by_slot[f"{COLUMN}:condenser_pressure_drop"]
    entries = {e["id"]: e for _, e in sheet.entries()}
    assert held["id"] == "a14-a16"
    assert held["value"] == pytest.approx(cs._kpa(entries["a14"]) - cs._kpa(entries["a16"]))
    assert f"{COLUMN}:condenser_pressure_drop" not in out.defaults
    assert "a14-a16" in _reasons(out)["d01"]


def test_a_default_condenser_drop_without_a_top_gives_the_slot_its_row(tmp_path):
    """No top pressure answered: the top is the condenser's pressure plus the row
    CONDENSER-DP, as where the sheet gives no drop, and the DEFAULT row's slot takes that
    row."""

    def change(data):
        every_quantity(data)
        data["values"] = [e for e in data["values"] if e["id"] != "a14"]

    out = mapped(load(tmp_path, change))
    assert out.by_slot[f"{COLUMN}:top_pressure"]["id"] == "a16+CONDENSER-DP"
    assert _named(out)[f"{COLUMN}:condenser_pressure_drop"] == ("d01", "CONDENSER-DP")
    assert "d01" not in _reasons(out)


def test_a_default_pressure_at_a_stream_enters_no_drop_derivation(tmp_path):
    """derive_drops: a pressure that is a DEFAULT row is no known pressure, so the cooler
    between two such rows gets no derived drop, and its own DEFAULT row (d05) still
    names its slot."""

    def change(data):
        every_quantity(data)
        values = data["values"]
        _replace(values, "d07", default_row(
            "d07", "pressure", _at("stream", "14", role="internal"), "bar", "VESSEL-DP",
            pressure_basis="absolute",
        ))
        values.append(default_row(
            "d17", "pressure", _at("stream", "15", role="internal"), "kPa", "VESSEL-DP",
            pressure_basis="absolute",
        ))

    out = mapped(load(tmp_path, change))
    _carry_values(out)
    assert out.by_slot.get("E-105:pressure_drop") is None
    assert _named(out)["E-105:pressure_drop"] == ("d05", "HX-DP")
    assert {"d07", "d17"} <= set(_reasons(out))


def test_relate_condenser_holds_no_vessel_without_a_value():
    top = {"id": "a14", "quantity": "pressure", "value": 230.0, "unit": "kPa", "pressure_basis": "absolute"}
    vessel = default_row(
        "d18", "pressure", _at("column", COLUMN, part="condenser"), "kPa", "VESSEL-DP",
        pressure_basis="absolute",
    )
    answered = {**vessel, "id": "a16", "value": 220.0, "source": "drawing"}
    by_slot: dict[str, dict] = {}
    derived: dict[str, dict] = {}
    cs.relate_condenser(
        COLUMN, top, [(vessel, "a made-up vessel"), (answered, "the condenser")],
        None, ("CONDENSER-P-TOL", 1.0), by_slot, derived, {},
    )
    assert list(derived) == ["a14-a16"]
    assert derived["a14-a16"]["value"] == pytest.approx(10.0)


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


# -- stage: the feeds, the slots' rows, the purity --------------------------------------------


def test_a_feeds_default_flow_and_composition_ask_no_conversion(tmp_path):
    def change(data):
        values = data["values"]
        _replace(values, "a07", default_row("d09", "flow", _at("stream", "1", role="feed"), "t/h", "VESSEL-DP"))
        _replace(values, "a08", default_row(
            "d10", "composition", _at("stream", "1", role="feed"), "fraction", "VESSEL-DP", basis="mass",
        ))

    out = mapped(load(tmp_path, change))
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


def test_the_named_row_becomes_its_slots_default_and_the_fallback_takes_it(tmp_path):
    out = mapped(load(tmp_path, every_quantity))
    _, case = stand_in()
    slots = instances(case)
    own = {i.id: i.slot.default for i in slots}
    assert own["E-105:pressure_drop"] == "HX-DP-PHASE"  # by its service
    named = stg.named_defaults(slots, out)
    assert [i.id for i in named] == [i.id for i in slots]
    taken = {i.id: i.slot.default for i in named}
    for slot, (_, row) in TAKEN.items():
        assert taken[slot] == row
    for before, after in zip(slots, named):  # every row it may cite stays citable
        assert set(after.slot.default_rows) == set(before.slot.default_rows)
        if after.id not in TAKEN:
            assert after == before
    assert _named(out) == TAKEN  # each was taken
    result = fallback_fill(named, out.by_slot, load_defaults())
    by_slot_id = {p.slot: p for p in result.proposals}
    for slot, (_, row) in TAKEN.items():
        assert (by_slot_id[slot].source, by_slot_id[slot].ref) == ("DEFAULT", row)
    assert {q["slot"] for q in result.questions}.isdisjoint(TAKEN)
    defaults = LISTED | TAKEN_BY_D0 | {d for d, _ in TAKEN.values()}
    assert not any(q.get("answer") in defaults for q in result.questions)


def test_a_default_drop_naming_a_row_that_its_slot_does_not_take_is_listed(tmp_path):
    def change(data):
        every_quantity(data)
        _replace(
            data["values"],
            "d03",
            default_row("d03", "pressure_drop", _at("unit", FLASH), "kPa", "HX-DP"),
        )

    out = mapped(load(tmp_path, change))
    _, case = stand_in()
    named = {i.id: i for i in stg.named_defaults(instances(case), out)}
    assert named[f"{FLASH}:pressure_drop"].slot.default == "VESSEL-DP"  # its own
    assert f"{FLASH}:pressure_drop" not in out.defaults
    reason = _reasons(out)["d03"]
    assert "HX-DP" in reason and "VESSEL-DP" in reason


def test_a_sheet_without_a_default_row_maps_as_before(tmp_path):
    """Oracle 3's own sheet holds no DEFAULT row: no slot takes a named row, no listed
    answer is a DEFAULT row, and the slots keep their own rows."""
    out = mapped(load(tmp_path, lambda d: None))
    assert out.defaults == {} and out.record()["defaults"] == {}
    assert all("DEFAULT row" not in u["reason"] for u in out.unmapped)
    assert out.by_slot[f"{COLUMN}:final_purity"]["id"] == "a06"
    _, case = stand_in()
    slots = instances(case)
    assert stg.named_defaults(slots, out) == slots
    assert out.defaults == {}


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
    listed = {u["id"] for u in slots["unmapped"]}
    taken = {e["id"] for e in slots["defaults"].values()}
    assert "d01" in listed | taken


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
