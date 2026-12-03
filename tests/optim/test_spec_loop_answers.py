"""Stand-in tests of the answer-sheet format (stream B-S1, step 2; amendment 4, item 1).

The refusals use a made-up sheet in the shape of ANSWERS_FORMAT.md's example
(names and numbers that belong to no case). The last tests check the committed
sheets of the development case Oracle 2 (the cs4 crop).
"""

from __future__ import annotations

import copy
import hashlib
import json
from pathlib import Path

import pytest

from sketch2sim.optim.spec_loop import answers as fmt

ROOT = Path(__file__).resolve().parents[2]
ORACLE2 = ROOT / "docs" / "optimization" / "sprint" / "oracle2"

FEED = {"kind": "stream", "label": "F-1", "role": "feed"}
PRODUCT = {"kind": "stream", "label": "P-1", "role": "product"}
CASE = {"kind": "case", "label": "example"}


def _source() -> dict:
    return {
        "format": "s2s-source-1",
        "case": "example",
        "citation": "an invented drawing",
        "values": [
            {
                "id": "p01",
                "quantity": "flow",
                "place": FEED,
                "class": "specification",
                "value": 1000,
                "unit": "kg/h",
            },
            {
                "id": "p02",
                "quantity": "temperature",
                "place": FEED,
                "class": "specification",
                "value": 40,
                "unit": "C",
            },
            {
                "id": "p03",
                "quantity": "pressure",
                "place": FEED,
                "class": "specification",
                "value": 5,
                "unit": "bar",
                "pressure_basis": "gauge",
            },
            {
                "id": "p04",
                "quantity": "purity",
                "place": PRODUCT,
                "class": "specification",
                "value": 0.95,
                "unit": "fraction",
                "basis": "mole",
            },
            {
                "id": "p05",
                "quantity": "duty",
                "place": {"kind": "column", "label": "COL-1", "part": "condenser"},
                "class": "comparison only",
                "value": 500,
                "unit": "kW",
            },
            {
                "id": "p06",
                "quantity": "flow",
                "place": PRODUCT,
                "class": "production target",
                "value": 400,
                "unit": "kg/h",
            },
            {
                "id": "p07",
                "quantity": "property_package",
                "place": CASE,
                "class": "specification",
                "value": "Package-X",
                "unit": "",
                "reading": "user",
            },
            {
                "id": "p08",
                "quantity": "component_name",
                "place": CASE,
                "class": "specification",
                "value": "Comp-A",
                "unit": "",
                "reading": "user",
            },
            {
                "id": "p09",
                "quantity": "component_name",
                "place": CASE,
                "class": "specification",
                "value": "Comp-B",
                "unit": "",
                "reading": "user",
            },
            {
                "id": "p10",
                "quantity": "composition",
                "place": FEED,
                "class": "specification",
                "value": {"Comp-A": 0.5, "Comp-B": 0.5},
                "unit": "fraction",
                "basis": "mass",
            },
        ],
        "not_given": [
            {
                "quantity": "stage_count",
                "place": {"kind": "column", "label": "COL-1"},
                "answer": "not given",
            }
        ],
    }


def _sha(source: dict) -> str:
    return hashlib.sha256(json.dumps(source).encode("utf-8")).hexdigest()


def _sheet(source: dict) -> dict:
    def entry(id_, ref, **extra):
        line = next(v for v in source["values"] if v["id"] == ref)
        e = {
            "id": id_,
            "quantity": line["quantity"],
            "location": line["place"],
            "value": line["value"],
            "unit": line["unit"],
        }
        for key in ("basis", "pressure_basis"):
            if key in line:
                e[key] = line[key]
        e.update(source="answer", source_ref=ref)
        e.update(extra)
        return e

    return {
        "format": "s2s-answers-1",
        "case": "example",
        "version": 1,
        "status": "draft",
        "source_sheet_sha256": _sha(source),
        "property_package": entry("a01", "p07"),
        "components": [entry("a02", "p08"), entry("a03", "p09")],
        "product": {
            "stream": "P-1",
            "component": "Comp-A",
            "purity": entry("a04", "p04", source="drawing"),
        },
        "values": [
            entry("a05", "p01", source="drawing"),
            entry("a06", "p02", source="drawing"),
            entry("a07", "p03", source="drawing"),
            entry("a08", "p10", source="drawing"),
            {
                "id": "a09",
                "quantity": "pressure_drop",
                "location": {"kind": "unit", "label": "H-1"},
                "value": None,
                "unit": "kPa",
                "source": "DEFAULT",
                "rule": "defaults.csv row HX-DP",
            },
        ],
        "columns": [
            {
                "label": "COL-1",
                "stages": "not given",
                "feed_stage": "not given",
                "condenser_type": "not given",
            }
        ],
    }


def _codes(sheet) -> list[str]:
    return [code for code, _ in fmt.check_answers(sheet)]


def test_the_made_up_sheet_passes():
    source = _source()
    sheet = _sheet(source)
    assert fmt.check_answers(sheet) == []
    assert fmt.check_source(source) == []
    assert fmt.check_against_source(sheet, source, _sha(source)) == []


def test_a_unit_outside_the_list_is_refused_with_a_named_error(tmp_path):
    sheet = _sheet(_source())
    sheet["values"][1]["unit"] = "K"
    path = tmp_path / "answers.json"
    path.write_text(json.dumps(sheet), encoding="utf-8")
    with pytest.raises(fmt.UnitNotAllowed):
        fmt.load_answers(path)


def test_an_entry_without_source_is_refused_with_a_named_error(tmp_path):
    sheet = _sheet(_source())
    del sheet["values"][0]["source"]
    path = tmp_path / "answers.json"
    path.write_text(json.dumps(sheet), encoding="utf-8")
    with pytest.raises(fmt.MissingSource):
        fmt.load_answers(path)


def test_an_answer_entry_without_source_ref_is_refused():
    sheet = _sheet(_source())
    del sheet["components"][0]["source_ref"]
    assert "source" in _codes(sheet)


@pytest.mark.parametrize("quantity", ["duty", "power", "reflux", "boil_up", "other"])
def test_a_comparison_only_quantity_is_refused(quantity):
    sheet = _sheet(_source())
    sheet["values"][1]["quantity"] = quantity
    with pytest.raises(fmt.ComparisonOnly):
        fmt.raise_problems(fmt.check_answers(sheet))


def test_a_flow_or_a_composition_away_from_a_feed_is_refused():
    sheet = _sheet(_source())
    sheet["values"][0]["location"] = PRODUCT
    sheet["values"][3]["location"] = {
        "kind": "stream",
        "label": "S-2",
        "role": "internal",
    }
    assert _codes(sheet).count("comparison_only") == 2


def test_bases_are_required_where_the_page_says():
    sheet = _sheet(_source())
    del sheet["values"][2]["pressure_basis"]
    sheet["values"][3]["basis"] = "volume"
    sheet["product"]["purity"]["basis"] = "mass"
    assert _codes(sheet).count("basis") == 3


def test_default_rows_carry_no_value_and_name_their_rule():
    sheet = _sheet(_source())
    sheet["values"][4]["value"] = 10
    assert "default" in _codes(sheet)
    sheet = _sheet(_source())
    del sheet["values"][4]["rule"]
    assert "default" in _codes(sheet)
    sheet = _sheet(_source())
    assert fmt.check_answers(sheet, known_rules={"defaults.csv row HX-DP"}) == []
    assert "default" in [c for c, _ in fmt.check_answers(sheet, known_rules={"other"})]


def test_values_must_fit_their_quantity():
    sheet = _sheet(_source())
    sheet["values"][3]["value"] = {"Comp-A": 0.5, "Comp-B": 0.4}
    sheet["product"]["purity"]["value"] = 1.5
    sheet["values"][2]["value"] = -1
    assert _codes(sheet).count("value") == 3


def test_a_count_or_a_condenser_type_given_as_an_entry():
    sheet = _sheet(_source())
    col = sheet["columns"][0]
    col["stages"] = {
        "id": "a10",
        "quantity": "stage_count",
        "location": {"kind": "column", "label": "COL-1"},
        "value": 20,
        "unit": "",
        "source": "answer",
        "source_ref": "x",
    }
    col["condenser_type"] = {
        "id": "a11",
        "quantity": "condenser_type",
        "location": {"kind": "column", "label": "COL-1", "part": "condenser"},
        "value": "total",
        "unit": "",
        "source": "answer",
        "source_ref": "y",
    }
    assert fmt.check_answers(sheet) == []
    col["stages"]["value"] = 0
    col["condenser_type"]["value"] = "half"
    assert _codes(sheet).count("value") == 2


# -- amendment 23, point 10: the basis of a given stage count or feed stage ---------------


def _count(id_, quantity, value, **extra):
    entry = {
        "id": id_,
        "quantity": quantity,
        "location": {"kind": "column", "label": "COL-1"},
        "value": value,
        "unit": "",
        "source": "answer",
        "source_ref": "x",
    }
    entry.update(extra)
    return entry


@pytest.mark.parametrize("basis", ["trays", "theoretical"])
def test_a_stage_count_or_a_feed_stage_may_carry_its_stage_basis(basis):
    """Amendment 23, point 10 (``ANSWERS_FORMAT.md``, the answer entry and check 6): an
    entry of quantity ``stage_count`` or ``feed_stage`` may carry ``stage_basis``,
    ``"trays"`` or ``"theoretical"``; an entry without the key passes as before (read as
    trays), wherever the sheet holds it."""
    sheet = _sheet(_source())
    col = sheet["columns"][0]
    col["stages"] = _count("a10", "stage_count", 20)
    col["feed_stage"] = _count("a11", "feed_stage", 10)
    assert fmt.check_answers(sheet) == []  # control: without the key, as before
    col["stages"]["stage_basis"] = basis
    col["feed_stage"]["stage_basis"] = basis
    sheet["values"].append(_count("a12", "stage_count", 20, stage_basis=basis))
    sheet["answers_to_questions"] = [
        {"id": "q1", "answer": _count("a13", "feed_stage", 9, stage_basis=basis)}
    ]
    assert fmt.check_answers(sheet) == []


@pytest.mark.parametrize("value", ["stages", "Trays", "", None, 1])
def test_any_other_stage_basis_fails_check_6_with_a_named_error(tmp_path, value):
    sheet = _sheet(_source())
    sheet["columns"][0]["feed_stage"] = _count("a11", "feed_stage", 10)
    sheet["columns"][0]["stages"] = _count("a10", "stage_count", 20, stage_basis=value)
    assert _codes(sheet) == ["basis"]
    path = tmp_path / "answers.json"
    path.write_text(json.dumps(sheet), encoding="utf-8")
    with pytest.raises(fmt.BadBasis, match="stage_basis"):
        fmt.load_answers(path)


def test_a_stage_basis_on_an_entry_of_another_quantity_is_refused_as_a_basis():
    """B-S1's reading, as for ``basis`` and ``pressure_basis``: the page's table gives the
    key to an entry of quantity ``stage_count`` or ``feed_stage`` only, and its checks
    add none for another quantity (amendment 23, 23.7, item 5), so such an entry is
    refused as before, now with the basis's named error."""
    sheet = _sheet(_source())
    sheet["values"][0]["stage_basis"] = "trays"
    assert _codes(sheet) == ["basis"]


def test_repeated_ids_and_unknown_keys_are_refused():
    sheet = _sheet(_source())
    sheet["values"][1]["id"] = "a05"
    sheet["values"][0]["note"] = "free text"
    sheet["extra"] = 1
    codes = _codes(sheet)
    assert codes.count("format") >= 3


def test_against_source_names_each_failed_check():
    source = _source()
    sheet = _sheet(source)
    sheet["values"][0]["value"] = 999  # differs from the printed line
    sheet["values"][1]["source_ref"] = "p05"  # a comparison-only line
    sheet["values"][2]["source_ref"] = "p99"  # no such line
    sheet["components"][0]["source"] = "drawing"  # a user reading is not printed
    problems = fmt.check_against_source(sheet, source, "0" * 64)
    text = "\n".join(problems)
    assert "check 1" in text
    assert "check 3: values[1]" in text
    assert "values[2]: source_ref 'p99' names no line" in text
    assert "values[0]: value 999" in text
    assert "check 2: components[0]" in text


def test_the_source_sheet_allows_one_production_target_only():
    source = _source()
    source["values"].append(dict(source["values"][5], id="p11"))
    assert any("production target" in text for _, text in fmt.check_source(source))


# --- the committed sheets of Oracle 2 (the cs4 crop) -----------------------------


def test_the_crops_sheet_passes_the_format_check():
    sheet = fmt.load_answers(ORACLE2 / "answers.json")
    assert sheet.case == "oracle2"
    assert sheet.data["status"] == "draft"
    assert sheet.package == "SRK"
    assert set(sheet.components) == {"Hydrogen", "Methane", "Benzene", "Toluene"}
    assert sheet.product["stream"] == "15" and sheet.product["component"] == "Benzene"
    assert sheet.column("T-101")["condenser_type"]["value"] == "partial"


def test_the_crops_sheet_passes_checks_1_to_6_against_its_source_sheet():
    source, sha = fmt.load_source(ORACLE2 / "source.json")
    sheet = fmt.load_answers(ORACLE2 / "answers.json")
    assert fmt.check_against_source(sheet.data, source, sha) == []


def test_every_value_of_the_crops_sheet_has_value_unit_and_source():
    sheet = fmt.load_answers(ORACLE2 / "answers.json")
    for where, entry in sheet.entries():
        assert {"value", "unit", "source"} <= set(entry), where
        assert entry["source"] in ("drawing", "answer", "DEFAULT"), where


def test_the_crops_source_sheet_keeps_results_out_of_the_answers():
    source, _ = fmt.load_source(ORACLE2 / "source.json")
    classes = {line["id"]: line["class"] for line in source["values"]}
    sheet = fmt.load_answers(ORACLE2 / "answers.json")
    for where, entry in sheet.entries():
        assert classes[entry["source_ref"]] == "specification", where
    by_quantity = {}
    for line in source["values"]:
        by_quantity.setdefault(line["quantity"], set()).add(line["class"])
    for quantity in ("duty", "power", "reflux", "other"):
        assert by_quantity.get(quantity, {"comparison only"}) == {"comparison only"}, (
            quantity
        )
    assert sum(line["class"] == "production target" for line in source["values"]) == 1


def test_a_copy_of_the_crops_sheet_with_a_bad_unit_is_refused(tmp_path):
    data = json.loads((ORACLE2 / "answers.json").read_text(encoding="utf-8"))
    bad = copy.deepcopy(data)
    bad["values"][2]["unit"] = "F"
    path = tmp_path / "answers.json"
    path.write_text(json.dumps(bad), encoding="utf-8")
    with pytest.raises(fmt.UnitNotAllowed):
        fmt.load_answers(path)


# -- task 5 (f): the package may be "not given" (USER_SHEET.md, section 3, F1) ---------------


def test_the_package_may_be_not_given(tmp_path):
    data = json.loads((ORACLE2 / "answers.json").read_text(encoding="utf-8"))
    data["property_package"] = fmt.NOT_GIVEN
    path = tmp_path / "answers.json"
    path.write_text(json.dumps(data), encoding="utf-8")
    sheet = fmt.load_answers(path)
    assert sheet.package is None
    assert all(where != "property_package" for where, _ in sheet.entries())


def test_a_package_that_is_neither_an_entry_nor_not_given_is_refused(tmp_path):
    data = json.loads((ORACLE2 / "answers.json").read_text(encoding="utf-8"))
    data["property_package"] = "a package by name only"
    path = tmp_path / "answers.json"
    path.write_text(json.dumps(data), encoding="utf-8")
    with pytest.raises(fmt.AnswerFormatError, match="property_package"):
        fmt.load_answers(path)
