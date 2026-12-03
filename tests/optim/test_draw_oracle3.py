"""Oracle 3's inputs (stream C-R, brief step 1) and its drawing (step 2).

Step 1: ``source.json`` and ``answers.json`` in ``docs/optimization/sprint/dev_cases/oracle3``
carry the fields of ``ANSWERS_FORMAT.md``; every line of the source sheet has a class; every
answer that is not DEFAULT points to a specification line of the source sheet and matches it;
the production-target line is not in the answer sheet; no printed label names a component;
the workbook loads.

No HYSYS and no model call: the checks read files only.
"""

from __future__ import annotations

import hashlib
import importlib.util
import json
import re
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
ORACLE3 = ROOT / "docs" / "optimization" / "sprint" / "dev_cases" / "oracle3"

SPEC, COMPARISON, TARGET = "specification", "comparison only", "production target"
CLASSES = (SPEC, COMPARISON, TARGET)
SPEC_QUANTITIES = (
    "temperature",
    "pressure",
    "pressure_drop",
    "flow",
    "composition",
    "purity",
    "stage_count",
    "feed_stage",
    "condenser_type",
    "property_package",
    "component_name",
)
COMPARISON_QUANTITIES = ("duty", "power", "reflux", "boil_up", "other")
UNITS = {
    "flow": ("kmol/h", "kg/h", "t/h"),
    "temperature": ("C",),
    "pressure": ("kPa", "bar", "MPa"),
    "pressure_drop": ("kPa", "bar", "MPa"),
    "composition": ("fraction",),
    "purity": ("fraction",),
    "stage_count": ("",),
    "feed_stage": ("",),
    "condenser_type": ("",),
    "property_package": ("",),
    "component_name": ("",),
}
NOT_GIVEN = "not given"


def _load(name: str) -> dict:
    return json.loads((ORACLE3 / name).read_text(encoding="utf-8"))


@pytest.fixture(scope="module")
def source() -> dict:
    return _load("source.json")


@pytest.fixture(scope="module")
def answers() -> dict:
    return _load("answers.json")


def _entries(sheet: dict):
    """Every answer entry of a sheet, with where it is (the package only when it is given)."""
    if sheet["property_package"] != NOT_GIVEN:
        yield "property_package", sheet["property_package"]
    for i, entry in enumerate(sheet["components"]):
        yield f"components[{i}]", entry
    yield "product.purity", sheet["product"]["purity"]
    for i, entry in enumerate(sheet["values"]):
        yield f"values[{i}]", entry
    for i, col in enumerate(sheet["columns"]):
        for key in ("stages", "feed_stage", "condenser_type"):
            if col[key] != NOT_GIVEN:
                yield f"columns[{i}].{key}", col[key]
    for i, item in enumerate(sheet.get("answers_to_questions") or ()):
        if item.get("answer") != NOT_GIVEN:
            yield f"answers_to_questions[{i}]", item["answer"]


# ---------------------------------------------------------------- step 1: the two sheets


def test_both_sheets_carry_the_fields_of_answers_format(source, answers):
    assert source["format"] == "s2s-source-1"
    for key in ("case", "citation", "values", "not_given"):
        assert source[key], key
    assert answers["format"] == "s2s-answers-1"
    for key in (
        "case",
        "version",
        "status",
        "source_sheet_sha256",
        "property_package",
        "components",
        "product",
        "values",
        "columns",
    ):
        assert key in answers, key
    assert answers["case"] == source["case"] == "oracle3"
    assert answers["version"] >= 1 and answers["status"] in ("draft", "confirmed")
    assert set(answers["product"]) == {"stream", "component", "purity"}
    for col in answers["columns"]:
        assert set(col) == {"label", "stages", "feed_stage", "condenser_type"}


def test_the_answer_sheet_names_the_hash_of_the_source_sheet(answers):
    digest = hashlib.sha256((ORACLE3 / "source.json").read_bytes()).hexdigest()
    assert answers["source_sheet_sha256"] == digest


def test_every_line_of_the_source_sheet_has_an_id_and_a_class(source):
    ids = [line["id"] for line in source["values"]]
    assert len(ids) == len(set(ids))
    for line in source["values"]:
        assert line["class"] in CLASSES, line["id"]
        assert line["quantity"] in SPEC_QUANTITIES + COMPARISON_QUANTITIES, line["id"]
        assert "value" in line and "unit" in line, line["id"]
        if line["class"] == SPEC:
            assert line["quantity"] in SPEC_QUANTITIES, line["id"]
        if "converted_from" in line:
            assert line["converted_from"] in ids and line["arithmetic"], line["id"]
    targets = [line for line in source["values"] if line["class"] == TARGET]
    assert len(targets) == 1 and targets[0]["quantity"] == "flow"
    comparison = {line["quantity"] for line in source["values"] if line["class"] == COMPARISON}
    assert len([1 for line in source["values"] if line["class"] == COMPARISON]) >= 2
    assert comparison & {"duty", "power", "reflux", "boil_up", "flow"}


def test_every_answer_not_default_points_to_a_matching_specification_line(source, answers):
    lines = {line["id"]: line for line in source["values"]}
    seen = set()
    for where, entry in _entries(answers):
        assert entry["id"] not in seen, where
        seen.add(entry["id"])
        assert entry["quantity"] in SPEC_QUANTITIES, where
        assert entry["unit"] in UNITS[entry["quantity"]], where
        if entry["source"] == "DEFAULT":
            assert entry["value"] is None and entry["rule"], where
            continue
        assert entry["source"] in ("drawing", "answer"), where
        line = lines[entry["source_ref"]]
        assert line["class"] == SPEC, where
        if entry["source"] == "drawing":
            assert line.get("reading") != "user", where
        for key in ("quantity", "value", "unit", "basis", "pressure_basis"):
            assert entry.get(key) == line.get(key), (where, key)
        assert entry["location"] == line["place"], where
        if entry["quantity"] in ("flow", "composition"):
            assert entry["location"]["kind"] == "stream" and entry["location"]["role"] == "feed"


def test_no_comparison_or_target_line_is_in_the_answer_sheet(source, answers):
    refs = {entry.get("source_ref") for _, entry in _entries(answers)}
    for line in source["values"]:
        if line["class"] in (COMPARISON, TARGET):
            assert line["id"] not in refs, line["id"]
    target = next(line for line in source["values"] if line["class"] == TARGET)
    for where, entry in _entries(answers):
        assert not (
            entry["location"] == target["place"] and entry["quantity"] == target["quantity"]
        ), where


def test_the_product_matches_its_purity_and_the_components(answers):
    product = answers["product"]
    names = [entry["value"] for entry in answers["components"]]
    assert product["component"] in names
    assert len(names) == len(set(names))
    purity = product["purity"]
    assert purity["basis"] == "mole" and 0 < purity["value"] <= 1
    assert purity["location"] == {"kind": "stream", "label": product["stream"], "role": "product"}


def test_the_case_rehearses_the_options_of_the_brief(source, answers):
    """Section 4 of the brief: a flow unit other than kmol/h, a pressure unit other than
    kPa, a gauge pressure, the composition basis stated, no stage count or feed stage."""
    printed = [line for line in source["values"] if line.get("reading") != "user"]
    assert any(line["quantity"] == "flow" and line["unit"] != "kmol/h" for line in printed)
    assert any(line["quantity"] == "pressure" and line["unit"] != "kPa" for line in printed)
    assert any(line.get("pressure_basis") == "gauge" for line in printed)
    assert any(line["quantity"] == "pressure_drop" for line in printed)
    composition = next(e for e in answers["values"] if e["quantity"] == "composition")
    assert composition["basis"] in ("mole", "mass")
    assert abs(sum(composition["value"].values()) - 1.0) < 1e-9
    (column,) = answers["columns"]
    assert column["stages"] == NOT_GIVEN and column["feed_stage"] == NOT_GIVEN
    quantities = {line["quantity"] for line in source["values"]}
    assert "stage_count" not in quantities and "feed_stage" not in quantities


def test_version_2_leaves_the_package_and_the_stage_counts_not_given(source, answers):
    """Version 2 (briefs/AMENDMENTS.md, amendment 12, 12.2, item 5; USER_SHEET.md, section 7,
    point 5): the package and each column's stage count and feed stage are "not given"; the
    source sheet holds no line for any of them and lists each under not_given."""
    assert answers["version"] == 2
    assert answers["property_package"] == NOT_GIVEN
    for col in answers["columns"]:
        assert col["stages"] == NOT_GIVEN and col["feed_stage"] == NOT_GIVEN, col["label"]
    quantities = {line["quantity"] for line in source["values"]}
    assert not quantities & {"property_package", "stage_count", "feed_stage"}
    assert all(item["answer"] == NOT_GIVEN for item in source["not_given"])
    missing = {
        (item["quantity"], item["place"]["kind"], item["place"]["label"])
        for item in source["not_given"]
    }
    assert ("property_package", "case", answers["case"]) in missing
    for col in answers["columns"]:
        assert ("stage_count", "column", col["label"]) in missing
        assert ("feed_stage", "column", col["label"]) in missing


# ---------------------------------------------------------------- step 1: what is printed


def _printed_texts(source: dict) -> list[str]:
    """Every text the renderings draw: tags, generic tags, names, stream labels, the texts
    at the battery limits and the printed values."""
    drawing = source["drawing"]
    texts = []
    for unit in drawing["units"]:
        texts += [unit["tag"], unit["generic_tag"], unit["name"]]
    for stream in drawing["streams"]:
        texts.append(stream["label"])
        if "end_text" in stream:
            texts.append(stream["end_text"]["text"])
    texts += [item["text"] for item in drawing["printed"].values()]
    return texts


def test_no_component_name_appears_among_the_printed_labels(source, answers):
    names = [entry["value"].lower() for entry in answers["components"]]
    stems = ("pentan", "hexan", "heptan", "butan", "methyl", "paraffin", "naphtha")
    for text in _printed_texts(source):
        low = text.lower()
        assert not any(name in low for name in names), text
        assert not any(stem in low for stem in stems), text
        assert not re.search(r"\bc[5-7]\b", low), text


def test_every_printed_line_is_drawn_and_no_reading_of_the_user_is(source):
    printed = source["drawing"]["printed"]
    for line in source["values"]:
        drawn = line["id"] in printed
        if line.get("reading") == "user" or "converted_from" in line:
            assert not drawn, line["id"]
        else:
            assert drawn, line["id"]
    ids = {line["id"] for line in source["values"]}
    assert set(printed) <= ids


_UNIT_TEXT = {
    ("temperature", "C"): "°C",
    ("flow", "t/h"): "t/h",
    ("flow", "kg/h"): "kg/h",
    ("pressure_drop", "kPa"): "kPa",
    ("pressure_drop", "bar"): "bar",
    ("purity", "mol%"): "mol%",
    ("duty", "MW"): "MW",
    ("power", "kW"): "kW",
    ("reflux", "t/h"): "t/h",
}


def test_each_printed_text_shows_the_value_and_unit_of_its_line(source):
    lines = {line["id"]: line for line in source["values"]}
    for line_id, item in source["drawing"]["printed"].items():
        line = lines[line_id]
        text = item["text"]
        numbers = [float(x) for x in re.findall(r"-?\d+(?:\.\d+)?", text)]
        assert numbers == [float(line["value"])], (line_id, text)
        if line["quantity"] == "pressure":
            suffix = {"gauge": "bar g", "absolute": "bar a"}[line["pressure_basis"]]
            assert line["unit"] == "bar" and text.endswith(suffix), (line_id, text)
        else:
            assert text.endswith(_UNIT_TEXT[(line["quantity"], line["unit"])]), (line_id, text)
        if line["quantity"] == "pressure_drop":
            assert text.startswith("dP "), (line_id, text)


def test_the_drawing_block_is_consistent(source):
    drawing = source["drawing"]
    tags = [unit["tag"] for unit in drawing["units"]]
    generic = [unit["generic_tag"] for unit in drawing["units"]]
    assert len(set(tags)) == len(tags) and len(set(generic)) == len(generic)
    assert not set(tags) & set(generic)
    nodes = set(tags) | {j["id"] for j in drawing["junctions"]} | {None}
    labels = [stream["label"] for stream in drawing["streams"]]
    assert len(set(labels)) == len(labels)
    for stream in drawing["streams"]:
        assert stream["from"] in nodes and stream["to"] in nodes, stream["label"]
        assert len(stream["points"]) >= 2
    places = [line["place"] for line in source["values"]]
    for place in places:
        if place["kind"] == "unit":
            assert place["label"] in tags
        if place["kind"] == "stream":
            assert place["label"] in labels
        if place["kind"] == "column":
            assert place["label"] in tags


# ---------------------------------------------------------------- step 1: the workbook


def test_the_workbook_loads_with_its_run_rows():
    from sketch2sim.optim.settings.loader import load_settings

    loaded = load_settings(ORACLE3 / "setting_oracle3.xlsx")
    assert loaded.run_name == "oracle3"
    assert not loaded.blank_required
    answers = _load("answers.json")
    source = _load("source.json")
    target = next(line for line in source["values"] if line["class"] == TARGET)
    run = loaded.data["run"]
    # the production target is the printed product flow, in the workbook's unit cell
    assert run["production_target"]["value"] == target["value"]
    assert run["production_target"]["unit"] == target["unit"] == "kg/h"
    assert run["purity_min"]["value"] == answers["product"]["purity"]["value"]
    assert run["product_name"]["value"] == answers["product"]["component"]
    # only the sheet run is filled: no price row for the feed's material
    assert not any("pentan" in name.lower() for name in loaded.data["prices"])


def test_the_workbook_is_made_from_the_general_template_and_names_no_case():
    """Amendment 23, point 5 (the outside reviewer's R50): Oracle 3's workbook is made with
    ``settings new`` from the general template, so no row of it is marked for a case; the copy
    of the cs4 bench workbook that it replaced held 22 rows of scope ``cs4``."""
    from openpyxl import load_workbook

    book = load_workbook(ORACLE3 / "setting_oracle3.xlsx", read_only=True)
    named = [
        (sheet.title, number)
        for sheet in book.worksheets
        for number, row in enumerate(sheet.iter_rows(values_only=True), 1)
        if any(isinstance(value, str) and "cs4" in value.lower() for value in row)
    ]
    assert named == []


# ---------------------------------------------------------------- step 2: the drawing


SCRIPT = ROOT / "tools" / "sprint" / "draw_oracle3.py"


@pytest.fixture(scope="module")
def draw():
    spec = importlib.util.spec_from_file_location("c_r_draw_oracle3", SCRIPT)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def _synthetic_source() -> dict:
    """A made-up case of two units and two streams: no label of Oracle 3."""
    return {
        "format": "s2s-source-1",
        "case": "tiny",
        "citation": "made up for the test",
        "values": [
            {"id": "x1", "quantity": "temperature", "place": {"kind": "unit", "label": "H-9", "port": "outlet"},
             "class": "specification", "value": 50, "unit": "C"},
            {"id": "x2", "quantity": "duty", "place": {"kind": "unit", "label": "H-9"},
             "class": "comparison only", "value": 7, "unit": "kW"},
        ],
        "not_given": [],
        "drawing": {
            "canvas": {"width": 320, "height": 200},
            "legend": {"columns_x": [10, 160], "rows_y": [14], "rule_y": 30},
            "units": [
                {"tag": "Q-9", "generic_tag": "Z1", "name": "Mover", "symbol": "pump", "at": [80, 110], "tag_at": [80, 150]},
                {"tag": "H-9", "generic_tag": "Z2", "name": "Warmer", "symbol": "exchanger", "at": [220, 110], "tag_at": [220, 150]},
            ],
            "junctions": [],
            "streams": [
                {"label": "1", "from": None, "to": "Q-9", "points": [[10, 110], [56, 110]], "label_at": [30, 110],
                 "end_text": {"text": "In", "at": [10, 90]}},
                {"label": "2", "from": "Q-9", "to": "H-9", "points": [[104, 110], [194, 110]], "label_at": [150, 110]},
            ],
            "printed": {"x1": {"text": "50 \u00b0C", "at": [250, 80]}, "x2": {"text": "7 kW", "at": [200, 180]}},
        },
    }


def _write_source(folder: Path, source: dict) -> Path:
    folder.mkdir(parents=True, exist_ok=True)
    path = folder / "source.json"
    path.write_text(json.dumps(source, indent=2, ensure_ascii=False) + "\n", encoding="utf-8", newline="\n")
    return path


def test_two_runs_give_the_same_bytes_and_hashes(draw, tmp_path):
    path = _write_source(tmp_path / "src", _synthetic_source())
    first = draw.draw_case(path, tmp_path / "run1")
    second = draw.draw_case(path, tmp_path / "run2")
    assert first == second
    for kind in ("clean", "degraded"):
        name = first["images"][kind]["file"]
        assert (tmp_path / "run1" / name).read_bytes() == (tmp_path / "run2" / name).read_bytes()
    assert first["images"]["clean"]["file"] == "tiny_clean.png"
    assert first["images"]["clean"]["sha256"] != first["images"]["degraded"]["sha256"]


def test_drawing_json_matches_the_files(draw, tmp_path):
    path = _write_source(tmp_path / "src", _synthetic_source())
    draw.draw_case(path, tmp_path / "out")
    record = json.loads((tmp_path / "out" / "drawing.json").read_text(encoding="utf-8"))
    assert record["source_sheet"]["sha256"] == hashlib.sha256(path.read_bytes()).hexdigest()
    assert record["script"]["sha256"] == hashlib.sha256(SCRIPT.read_bytes()).hexdigest()
    from PIL import Image

    for kind, expect_scale in (("clean", 1.0), ("degraded", draw.DEGRADE_SCALE)):
        image = record["images"][kind]
        data = (tmp_path / "out" / image["file"]).read_bytes()
        assert image["sha256"] == hashlib.sha256(data).hexdigest()
        with Image.open(tmp_path / "out" / image["file"]) as img:
            assert [img.width, img.height] == image["size"]
    assert record["images"]["clean"]["size"] == [320, 200]
    # the degraded one is smaller, turned (so a little larger than the plain scale) and tagged generically
    width, height = record["images"]["degraded"]["size"]
    assert round(320 * draw.DEGRADE_SCALE) <= width < 320 and round(200 * draw.DEGRADE_SCALE) <= height < 200
    assert record["degradation"]["jpeg_quality"] == draw.DEGRADE_JPEG_QUALITY
    assert record["images"]["degraded"]["tags"] == "generic_tag" and not record["images"]["degraded"]["legend"]


def test_the_generic_rendering_differs_from_the_clean_one(draw):
    source = _synthetic_source()
    clean = draw.render(source, generic=False)
    generic = draw.render(source, generic=True)
    assert clean.size == generic.size
    assert draw.png_bytes(clean) != draw.png_bytes(generic)


def test_a_source_without_its_drawing_block_is_refused(draw, tmp_path):
    source = _synthetic_source()
    del source["drawing"]
    path = _write_source(tmp_path / "bad", source)
    with pytest.raises(draw.SourceRefused):
        draw.draw_case(path, tmp_path / "out")
    assert draw.main(["--source", str(path), "--out-dir", str(tmp_path / "out")]) == 2
    assert not (tmp_path / "out" / "drawing.json").exists()


def test_a_printed_text_for_an_unknown_line_is_refused(draw):
    source = _synthetic_source()
    source["drawing"]["printed"]["nope"] = {"text": "1 kW", "at": [1, 1]}
    with pytest.raises(draw.SourceRefused, match="nope"):
        draw.check_drawing(source)


def test_the_committed_record_matches_the_committed_files(draw):
    record = json.loads((ORACLE3 / "drawing.json").read_text(encoding="utf-8"))
    assert record["format"] == draw.DRAWING_FORMAT and record["case"] == "oracle3"
    assert record["source_sheet"]["sha256"] == hashlib.sha256((ORACLE3 / "source.json").read_bytes()).hexdigest()
    assert record["script"]["sha256"] == hashlib.sha256(SCRIPT.read_bytes()).hexdigest()
    for kind in ("clean", "degraded"):
        image = record["images"][kind]
        assert image["file"] == f"oracle3_{kind}.png"
        assert image["sha256"] == hashlib.sha256((ORACLE3 / image["file"]).read_bytes()).hexdigest()


def test_the_script_holds_no_label_or_value_of_the_case(source):
    text = SCRIPT.read_text(encoding="utf-8")
    drawing = source["drawing"]
    words = [u["tag"] for u in drawing["units"]] + [u["generic_tag"] for u in drawing["units"]]
    words += [u["name"] for u in drawing["units"]]
    words += [s["end_text"]["text"] for s in drawing["streams"] if "end_text" in s]
    words += [item["text"] for item in drawing["printed"].values()]
    for word in words:
        assert word not in text, word
