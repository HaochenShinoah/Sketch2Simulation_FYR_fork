"""A1, the variables agent, on its skeleton path (brief B-S2 section 4, step 3;
amendment 6, B-S2 item 5). A made-up flowsheet (HX-1, FL-1, TEE-1, COL-1) with made-up
names and round numbers, a made-up plain base folder and handbook table, a fake model."""

from __future__ import annotations

import copy
import hashlib
import json
import re
from pathlib import Path

import pytest

from sketch2sim import llm
from sketch2sim.optim.agents import a1_variables as a1
from sketch2sim.optim.agents._harness import AgentContext, read_records
from sketch2sim.optim.variables import (
    check_bounds,
    check_ready_for_search,
    load_variables,
)
from tests.optim.agents_guard import (
    ScriptedModel,
    no_live_llm,  # noqa: F401
)

pytestmark = pytest.mark.usefixtures("no_live_llm")

HAND_BOUND = 111.111  # a "hand-written bound" of the skeleton: it must reach no prompt
PROSE_NUMBER = "123.456"  # a number inside a handle's written_as prose
NOTE_NUMBER = "987.65"  # a number inside a note

OPERATIONS = {
    "HX-1": {"type": "heaterop", "feeds": ["S1"], "products": ["S2"]},
    "FL-1": {"type": "flashtank", "feeds": ["S2"], "products": ["S3", "S4"]},
    "TEE-1": {"type": "teeop", "feeds": ["S3"], "products": ["S5", "S6"]},
    "COL-1": {"type": "distillation", "feeds": ["S4"], "products": ["S7", "S8"]},
}
BASE_READS = {
    "stream|S2|Temperature|C": 150.0,
    "stream|S2|Pressure|kPa": 500.0,
    "operation|TEE-1|SplitsValue|-": 0.2,
    "column_spec|COL-1|GoalValue|-": 2.0,
    "tray_section|COL-1/Main Tower|TopStagePressure|kPa": 200.0,
    "stream|S1|MolarFlow|mol/mol": 2.0,
    "tray_section|COL-1/Main Tower|NumberOfTrays|stages": 20.0,
}
OBJECTIVES = [
    {"id": "capex_MUSD", "direction": "min", "unit": "MUSD"},
    {"id": "opex_MUSD_y", "direction": "min", "unit": "MUSD/y"},
    {"id": "co2e_kg_t", "direction": "min", "unit": "kg/t"},
]


def skeleton() -> dict:
    return {
        "variables": [
            {"id": "HX1_T", "equipment": "HX-1", "kind": "continuous", "unit": "C",
             "hysys_handle": {"object": "stream", "name": "S2", "member": "Temperature", "setter": "SetValue"},
             "lower": HAND_BOUND, "upper": 222.222, "class": "hard", "justification": "hand bounds",
             "note": f"made-up note {NOTE_NUMBER}"},
            {"id": "FL1_P", "equipment": "FL-1", "kind": "continuous", "unit": "kPa",
             "hysys_handle": {"object": "stream", "name": "S2", "member": "Pressure", "setter": "SetValue"}},
            {"id": "TEE1_split", "equipment": "TEE-1", "kind": "continuous", "unit": "-",
             "hysys_handle": {"object": "operation", "name": "TEE-1", "member": "SplitsValue", "index": 0}},
            {"id": "COL1_reflux", "equipment": "COL-1", "kind": "continuous", "unit": "-",
             "hysys_handle": {"object": "column_spec", "name": "COL-1", "spec": "Reflux Ratio", "member": "GoalValue"}},
            {"id": "COL1_P", "equipment": "COL-1", "kind": "continuous", "unit": "kPa", "opposed_by": [],
             "hysys_handle": {"object": "tray_section", "name": "COL-1/Main Tower", "member": "TopStagePressure",
                              "setter": "SetValue"}},
            {"id": "FEED_ratio", "equipment": "S1", "kind": "continuous", "unit": "mol/mol",
             "hysys_handle": {"object": "stream", "name": "S1", "member": "MolarFlow", "setter": "SetValue",
                              "written_as": f"ratio x a reference flow of {PROSE_NUMBER} kgmole/h"}},
        ],
        "structural_tier": [
            {"id": "COL1_N", "equipment": "COL-1", "kind": "integer", "unit": "stages",
             "hysys_handle": {"object": "tray_section", "name": "COL-1/Main Tower", "member": "NumberOfTrays"},
             "status": "held in this search"},
        ],
        "constraints": [
            {"id": "s2_T_max", "kind": "outcome", "type": "upper_limit", "class": "measurable",
             "read": {"object": "stream", "name": "S2", "member": "Temperature", "unit": "C", "note": "made-up"},
             "limit": {"value": 300.0, "unit": "C"}, "source": "made-up limit",
             "slack_scale": {"value": 10.0, "unit": "K", "from": "made-up"}},
            {"id": "convergence", "kind": "hidden", "class": "hidden", "handled_by": "the gate"},
        ],
        "objectives": OBJECTIVES,
    }


ROWS = (
    a1.HandbookRow("T-HX", "heater", "outlet_temperature", "temperature", "C", 50.0, 400.0, None,
                   "made-up handbook", "table 0", "DEFAULT"),
    a1.HandbookRow("SPLIT", "tee", "split_fraction", "split_fraction", "-", 0.05, 0.95, None,
                   "made-up handbook", "table 1", "DEFAULT"),
    a1.HandbookRow("RR", "column", "reflux_ratio", "reflux_ratio", "-", 1.0, 5.0, 2.0,
                   "made-up handbook", "table 2", "DEFAULT"),
    a1.HandbookRow("T-SPAN", "any", "temperature_span", "temperature_difference", "K", None, None, 20.0,
                   "made-up handbook", "table 3", "DEFAULT"),
)


def write_base(folder: Path, *, base_reads=BASE_READS, operations=OPERATIONS, gate_status="ok") -> Path:
    folder.mkdir(parents=True)
    files = {"gate_inputs": "gate_inputs.json", "lookup": "lookup.json", "physical": "physical.json",
             "manifest": "spec_manifest.json", "d0_record": "d0_record.json", "gate_record": "gate_record.json"}
    payloads = {
        "gate_inputs.json": {}, "lookup.json": {"names": {}, "column": "COL-1"}, "physical.json": {},
        "spec_manifest.json": {}, "d0_record.json": {"structure_operations": operations},
        "gate_record.json": {"status": gate_status},
        "base_reads.json": base_reads,
    }
    hashes = {}
    for name, payload in payloads.items():
        (folder / name).write_text(json.dumps(payload), encoding="utf-8")
        hashes[name] = hashlib.sha256((folder / name).read_bytes()).hexdigest()
    index = {"format": "s2s-plain-base-1", "case_name": "madeup", "kind": "development", "gate_status": "ok",
             "files": files, "sha256": hashes, "optional": {"base_reads": "base_reads.json"},
             "product": {"stream_id": "P", "stream": "S7", "component": "Comp-A"}, "notes": []}
    (folder / "plain_base.json").write_text(json.dumps(index), encoding="utf-8")
    return folder


@pytest.fixture
def inputs(tmp_path):
    base = write_base(tmp_path / "base")
    path = tmp_path / "skeleton.json"
    path.write_text(json.dumps(skeleton()), encoding="utf-8")
    return a1.load_base_inputs(base, path)


def good_answer() -> dict:
    opp = ["capex_MUSD", "opex_MUSD_y"]
    return {
        "variables": [
            {"id": "HX1_T", "keep": True, "lower": 100.0, "upper": 250.0, "class": "heuristic",
             "handbook_row": "T-HX", "justification": "Inside the heater's usual outlet range.",
             "confidence": 0.7, "opposed_by": opp},
            {"id": "FL1_P", "keep": True, "lower": 300.0, "upper": 800.0, "class": "guess",
             "handbook_row": None, "justification": "Around the base pressure.", "confidence": 0.5,
             "opposed_by": opp},
            {"id": "TEE1_split", "keep": True, "lower": 0.1, "upper": 0.5, "class": "heuristic",
             "handbook_row": "SPLIT", "justification": "A purge-like split.", "confidence": 0.6,
             "opposed_by": ["opex_MUSD_y", "s2_T_max"]},
            {"id": "COL1_reflux", "keep": False, "lower": 1.5, "upper": 3.0, "class": "guess",
             "handbook_row": None, "justification": "Held: the column spec stays.", "confidence": 0.5,
             "opposed_by": []},
            {"id": "COL1_P", "keep": False, "lower": 150.0, "upper": 300.0, "class": "guess",
             "handbook_row": None, "justification": "Held in the skeleton.", "confidence": 0.5,
             "opposed_by": []},
            {"id": "FEED_ratio", "keep": True, "lower": 1.5, "upper": 3.0, "class": "guess",
             "handbook_row": None, "justification": "Around the base ratio.", "confidence": 0.5,
             "opposed_by": opp},
        ],
        "structural": [{"id": "COL1_N", "lower": 15, "upper": 30}],
    }


def run(inputs, tmp_path, *script, rows=ROWS, reader=None):
    fake = ScriptedModel(*script)
    ctx = AgentContext(log_dir=tmp_path / "run" / "agents", call=fake)
    result = a1.propose(inputs, ctx, reader=reader, handbook=rows)
    return result, fake, ctx


# -- the base folder -------------------------------------------------------------------------


def test_load_base_inputs_reads_the_folder_and_the_skeleton(inputs):
    assert inputs.case_name == "madeup" and inputs.operations["TEE-1"].type == "teeop"
    assert inputs.base_reads["stream|S2|Temperature|C"] == 150.0
    assert inputs.skeleton["variables"][0]["id"] == "HX1_T"


def test_a_changed_file_or_a_failed_gate_is_refused(tmp_path):
    base = write_base(tmp_path / "a")
    (base / "d0_record.json").write_text(json.dumps({"structure_operations": {}}), encoding="utf-8")
    with pytest.raises(a1.A1InputError, match="SHA-256 of d0_record.json differs"):
        a1.load_base_inputs(base)
    base = write_base(tmp_path / "b", gate_status="failed")
    with pytest.raises(a1.A1InputError, match="gate record"):
        a1.load_base_inputs(base)
    base = write_base(tmp_path / "c", operations=None)
    with pytest.raises(a1.A1InputError, match="structure_operations"):
        a1.load_base_inputs(base)


# -- accepted on try 1 ---------------------------------------------------------------------------


def test_accepted_on_try_1_writes_a_complete_file(inputs, tmp_path):
    result, fake, ctx = run(inputs, tmp_path, good_answer())
    assert result.outcome.source == "llm" and result.outcome.tries == 1
    data = result.variables_json
    path = tmp_path / "variables.json"
    path.write_text(json.dumps(data), encoding="utf-8")
    file = load_variables(path)
    check_ready_for_search(file)
    assert check_bounds(file) == ()
    by_id = {v.id: v for v in file.variables}
    assert by_id["HX1_T"].initial == 150.0 and by_id["HX1_T"].provenance == "default:T-HX"
    assert by_id["FL1_P"].provenance == "derived:a1 FL1_P" and by_id["FL1_P"].class_ == "guess"
    assert by_id["COL1_P"].opposed_by == () and by_id["COL1_reflux"].opposed_by == ()
    assert by_id["TEE1_split"].opposed_by == ("opex_MUSD_y", "s2_T_max")
    assert by_id["FEED_ratio"].hysys_handle.written_as.endswith("kgmole/h")  # the handle is unchanged
    (n,) = file.structural_tier
    assert (n.lower, n.initial, n.upper) == (15.0, 20.0, 30.0)
    assert data["constraints"] == skeleton()["constraints"] and data["objectives"] == OBJECTIVES
    assert HAND_BOUND not in [v.lower for v in file.variables]
    (record,) = read_records(ctx.log_dir)
    assert record["agent"] == "A1" and record["source"] == "llm"


def test_the_prompt_holds_no_bound_class_or_prose_of_the_skeleton(inputs, tmp_path):
    result, fake, ctx = run(inputs, tmp_path, good_answer())
    text = (ctx.log_dir / a1.INPUT_FILE).read_text(encoding="utf-8")
    data = json.loads(text)
    for key in a1.DROPPED_FROM_SKELETON:
        assert not a1._has_key(data, key)
    prompt = fake.calls[0]["user_prompt"] + fake.calls[0]["system_prompt"]
    for leak in (str(HAND_BOUND), "222.222", PROSE_NUMBER, NOTE_NUMBER, "hand bounds", "made-up limit"):
        assert leak not in text and leak not in prompt
    variables = {v["id"]: v for v in data["variables"]}
    assert variables["COL1_P"]["held"] is True and variables["HX1_T"]["held"] is False
    assert variables["HX1_T"]["base_value"] == 150.0 and variables["HX1_T"]["handbook_rows"] == ["T-HX"]
    assert variables["FEED_ratio"]["handle"] == {
        "object": "stream", "name": "S1", "member": "MolarFlow", "setter": "SetValue", "written_as_rule": True}
    assert variables["TEE1_split"]["write_kind"] == "tee_split" and variables["TEE1_split"]["unit_kind"] == "tee"
    assert data["constraints"][0]["limit"] == {"value": 300.0, "unit": "C"}
    assert "note" not in data["constraints"][0]["read"]
    assert [r["row_id"] for r in data["handbook_rows"]] == ["T-HX", "SPLIT", "RR"]
    assert fake.calls[0]["images_b64"] == ()


# -- each check once -------------------------------------------------------------------------


def _with(change):
    answer = good_answer()
    change(answer)
    return answer


def _var(answer, vid):
    return next(v for v in answer["variables"] if v["id"] == vid)


@pytest.mark.parametrize(
    "change, expected",
    [
        (lambda a: _var(a, "HX1_T").update(lower=160.0), "must contain the base value 150 strictly"),
        (lambda a: _var(a, "HX1_T").update(handbook_row="NOPE"), "handbook row 'NOPE' does not exist"),
        (lambda a: _var(a, "HX1_T").update(upper=450.0), "upper 450 is above row T-HX's high 400"),
        (lambda a: _var(a, "FL1_P").update(handbook_row="SPLIT"), "handbook row SPLIT is for tee split_fraction"),
        (lambda a: _var(a, "HX1_T").update({"class": "hard"}), "is not one of"),
        (lambda a: _var(a, "FL1_P").update({"class": "heuristic"}), "class heuristic needs a handbook_row"),
        (lambda a: _var(a, "COL1_P").update(keep=True, opposed_by=["capex_MUSD"]), "held in the skeleton"),
        (lambda a: _var(a, "FL1_P").update(opposed_by=[]), "a kept variable needs opposed_by"),
        (lambda a: _var(a, "FL1_P").update(opposed_by=["profit"]), "names no objective or outcome constraint: profit"),
        (lambda a: _var(a, "TEE1_split").update(upper=1.0), "stays strictly between 0 and 1"),
        (lambda a: _var(a, "FL1_P").update(lower=-5.0), "a pressure stays above 0"),
        (lambda a: _var(a, "FL1_P").update(confidence=1.5), "confidence must lie in [0, 1]"),
        (lambda a: a["variables"].pop(), "no answer for FEED_ratio"),
        (lambda a: a["structural"][0].update(lower=25), "whole-number bounds with 1 <= lower < 20 < upper"),
        (lambda a: a.update(structural=[]), "structural must answer exactly COL1_N"),
        (lambda a: [v.update(keep=False, opposed_by=[]) for v in a["variables"]], "no variable is kept"),
    ],
)
def test_each_check_is_fed_back_and_corrected(inputs, tmp_path, change, expected):
    result, fake, _ = run(inputs, tmp_path, _with(change), good_answer())
    assert result.outcome.source == "llm" and result.outcome.tries == 2
    assert expected in fake.calls[1]["user_prompt"]


def test_an_unwritable_handle_is_refused_before_any_call(tmp_path):
    base = write_base(tmp_path / "base")
    data = skeleton()
    data["variables"][1]["hysys_handle"] = {"object": "stream", "name": "S2", "member": "Pressure"}  # no setter
    path = tmp_path / "skeleton.json"
    path.write_text(json.dumps(data), encoding="utf-8")
    inputs = a1.load_base_inputs(base, path)
    fake = ScriptedModel(good_answer())
    with pytest.raises(a1.A1InputError, match="no write rule"):
        a1.propose(inputs, AgentContext(log_dir=tmp_path / "agents", call=fake), reader=None, handbook=ROWS)
    assert fake.calls == []


def test_an_unverified_member_is_refused_before_any_call(tmp_path):
    base = write_base(tmp_path / "base", base_reads={**BASE_READS, "stream|S2|VapourFraction|-": 0.5})
    data = skeleton()
    data["variables"].append(
        {"id": "S2_vf", "equipment": "S2", "kind": "continuous", "unit": "-",
         "hysys_handle": {"object": "stream", "name": "S2", "member": "VapourFraction", "setter": "SetValue"}})
    path = tmp_path / "skeleton.json"
    path.write_text(json.dumps(data), encoding="utf-8")
    inputs = a1.load_base_inputs(base, path)
    with pytest.raises(a1.A1InputError, match="VapourFraction.SetValue"):
        a1.propose(inputs, AgentContext(log_dir=tmp_path / "agents", call=ScriptedModel()), reader=None,
                   handbook=ROWS)


def test_a_slot_without_a_base_value_is_refused_and_the_reader_or_initial_serve(tmp_path):
    reads = {k: v for k, v in BASE_READS.items() if not k.startswith("stream|S2|Pressure")}
    base = write_base(tmp_path / "base", base_reads=reads)
    path = tmp_path / "skeleton.json"
    path.write_text(json.dumps(skeleton()), encoding="utf-8")
    inputs = a1.load_base_inputs(base, path)
    with pytest.raises(a1.A1InputError, match="FL1_P: no base value"):
        a1.propose(inputs, AgentContext(log_dir=tmp_path / "a", call=ScriptedModel()), reader=None, handbook=ROWS)
    seen = []

    def reader(read):
        seen.append((read.object, read.name, read.member, read.unit))
        return 500.0 if read.member == "Pressure" else None

    result, _, _ = run(inputs, tmp_path, good_answer(), reader=reader)
    assert result.outcome.source == "llm" and ("stream", "S2", "Pressure", "kPa") in seen
    data = skeleton()
    data["variables"][1]["initial"] = 500.0
    path.write_text(json.dumps(data), encoding="utf-8")
    inputs = a1.load_base_inputs(base, path)
    result = a1.propose(inputs, AgentContext(log_dir=tmp_path / "c", call=ScriptedModel(good_answer())),
                        reader=None, handbook=ROWS)
    assert result.outcome.source == "llm"
    assert json.loads((tmp_path / "c" / a1.INPUT_FILE).read_text())["variables"][1]["base_source"] == "skeleton initial"


# -- fallback, once per folder, no image -----------------------------------------------------


def test_three_rejections_give_the_labelled_fallback(inputs, tmp_path):
    bad = _with(lambda a: _var(a, "HX1_T").update(lower=160.0))
    result, _, ctx = run(inputs, tmp_path, bad, bad, bad)
    assert result.outcome.source == "fallback" and result.outcome.fallback_reason == "rejected_3"
    assert result.fallback_problems == ()
    data = result.variables_json
    by_id = {v["id"]: v for v in data["variables"]}
    assert {v["provenance"] for v in data["variables"]} == {"default:a1_fallback"}
    assert {v["class"] for v in data["variables"]} == {"guess"}
    assert {v["confidence"] for v in data["variables"]} == {a1.FALLBACK_CONFIDENCE}
    assert (by_id["HX1_T"]["lower"], by_id["HX1_T"]["upper"]) == (50.0, 400.0)  # the row's range
    assert (by_id["TEE1_split"]["lower"], by_id["TEE1_split"]["upper"]) == (0.05, 0.95)
    assert (by_id["COL1_reflux"]["lower"], by_id["COL1_reflux"]["upper"]) == (1.0, 5.0)
    # no handbook range: held at its base value, with no span invented (amendment 18, K8)
    for vid, base in (("FL1_P", 500.0), ("FEED_ratio", 2.0)):
        assert by_id[vid]["opposed_by"] == [] and vid in result.held_by_fallback, vid
        assert (by_id[vid]["lower"], by_id[vid]["initial"], by_id[vid]["upper"]) == (
            a1.held_bounds(base)[0], base, a1.held_bounds(base)[1]), vid
        assert by_id[vid]["upper"] - by_id[vid]["lower"] <= 2e-6 * base, vid
    (stages,) = data["structural_tier"]  # held: the neighbouring whole numbers
    assert (stages["lower"], stages["initial"], stages["upper"]) == (19.0, 20.0, 21.0)
    assert by_id["COL1_P"]["opposed_by"] == []  # held in the skeleton: still held
    assert by_id["HX1_T"]["opposed_by"] == [o["id"] for o in OBJECTIVES]
    (record,) = read_records(ctx.log_dir)
    assert record["source"] == "fallback" and record["fallback_reason"] == "rejected_3"


def test_the_fallback_holds_each_variable_that_no_handbook_range_bounds(inputs, tmp_path):
    rows = (ROWS[3],)  # only a "temperature span" row: a range of no slot's own quantity
    result, _, _ = run(inputs, tmp_path, llm.LLMError("x"), llm.LLMError("x"), llm.LLMError("x"), rows=rows)
    assert result.outcome.fallback_reason == "llm_error"
    by_id = {v["id"]: v for v in result.variables_json["variables"]}
    # no span from that row, no +-25 % (amendment 18, K8): each is held at its base value
    for vid, base in (("HX1_T", 150.0), ("FL1_P", 500.0), ("TEE1_split", 0.2), ("COL1_reflux", 2.0), ("FEED_ratio", 2.0)):
        assert by_id[vid]["opposed_by"] == [] and vid in result.held_by_fallback, vid
        assert (by_id[vid]["lower"], by_id[vid]["upper"]) == a1.held_bounds(base), vid
        assert by_id[vid]["initial"] == base, vid
    # nothing is left to search, and the layer's own check of the file says so
    assert result.fallback_problems == ("no variable is kept: keep at least one",)


def test_a1_runs_once_per_folder(inputs, tmp_path):
    run(inputs, tmp_path, good_answer())
    with pytest.raises(a1.A1InputError, match="A1 ran in this folder already"):
        run(inputs, tmp_path, good_answer())


def test_the_schema_is_strict_and_closed(inputs):
    from sketch2sim.optim.agents._harness import strict_schema_problems

    slots = a1.skeleton_slots(inputs, None, __import__(
        "sketch2sim.optim.hysys.com_facts", fromlist=["load_registry"]).load_registry())
    schema = a1.build_schema(slots)
    assert strict_schema_problems(schema) == []
    ids = schema["properties"]["variables"]["items"]["properties"]["id"]["enum"]
    assert ids == ["HX1_T", "FL1_P", "TEE1_split", "COL1_reflux", "COL1_P", "FEED_ratio"]
    no_structural = a1.build_schema([s for s in slots if not s.structural])
    assert "structural" not in no_structural["properties"] and strict_schema_problems(no_structural) == []


# -- the handbook table ----------------------------------------------------------------------


def test_load_handbook_checks_the_marker_and_the_columns(tmp_path):
    good = tmp_path / "h.csv"
    header = ",".join(a1.HANDBOOK_COLUMNS)
    good.write_text(header + "\nR1,heater,outlet_temperature,temperature,C,50,400,,Book,p. 1,DEFAULT\n",
                    encoding="utf-8")
    (row,) = a1.load_handbook(good)
    assert (row.low, row.high, row.typical) == (50.0, 400.0, None)
    bad = tmp_path / "bad.csv"
    bad.write_text(header + "\nR1,heater,outlet_temperature,temperature,C,50,400,,Book,p. 1,\n", encoding="utf-8")
    with pytest.raises(a1.A1InputError, match="DEFAULT"):
        a1.load_handbook(bad)
    bad.write_text("row_id,low\nR1,1\n", encoding="utf-8")
    with pytest.raises(a1.A1InputError, match="columns"):
        a1.load_handbook(bad)
    assert a1.load_handbook(tmp_path / "absent.csv") == ()


def test_the_skeleton_is_not_changed(inputs, tmp_path):
    before = copy.deepcopy(inputs.skeleton)
    run(inputs, tmp_path, good_answer())
    assert inputs.skeleton == before


# -- the shipped handbook table --------------------------------------------------------------


def test_the_shipped_table_loads_and_every_row_is_general_and_cited():
    rows = a1.load_handbook()
    assert 20 <= len(rows) <= 40
    for row in rows:
        assert row.marker == "DEFAULT" and row.source and "PDF p." in row.locator
        text = " ".join(str(v) for k, v in row.__dict__.items() if k != "row_id")
        # no row tied to a unit of a drawing (a tag such as "X-201") or to a named case
        assert not re.search(r"\b[A-Z]{1,3}-\d{2,4}[A-Z]?\b", text), text
        assert row.unit_kind in {"valve", "pump", "compressor", "heater", "cooler", "air_cooler", "column", "any"}
    kinds = {row.unit_kind for row in rows}
    assert {"heater", "cooler", "compressor", "column", "any"} <= kinds
    # the fallback's old half-width row (slot "temperature_span") is gone (amendment 18, K8);
    # the minimum approach stays as a row shown with an outlet temperature
    assert not any(row.slot == "temperature_span" for row in rows)
    assert any(row.slot == "outlet_temperature" and row.unit == "K" and row.typical for row in rows)


def test_a_row_beside_the_slot_may_be_cited_without_its_range_and_another_unit_may_not(inputs, tmp_path):
    rows = a1.load_handbook()
    steam = next(r for r in rows if r.unit_kind == "heater" and r.slot == "outlet_temperature" and r.low)
    approach = next(r for r in rows if r.slot == "outlet_temperature" and r.unit == "K")

    def shipped(answer, row_id):
        _var(answer, "HX1_T").update(handbook_row=row_id)  # bounds 100-250, outside steam's range
        _var(answer, "TEE1_split").update({"handbook_row": None, "class": "guess"})  # no made-up rows

    ok = _with(lambda a: shipped(a, steam.row_id))
    result, _, _ = run(inputs, tmp_path, ok, rows=rows)
    assert result.outcome.source == "llm"
    by_id = {v["id"]: v for v in result.variables_json["variables"]}
    assert by_id["HX1_T"]["provenance"] == f"default:{steam.row_id}"
    bad = _with(lambda a: shipped(a, approach.row_id))
    result, fake, _ = run(inputs, tmp_path / "second", bad, ok, rows=rows)
    assert f"handbook row {approach.row_id} is for any outlet_temperature in K" in fake.calls[1]["user_prompt"]


def test_the_fallback_with_the_shipped_table_holds_a_temperature_that_no_range_bounds(inputs, tmp_path):
    rows = a1.load_handbook()
    result, _, _ = run(inputs, tmp_path, llm.LLMError("x"), llm.LLMError("x"), llm.LLMError("x"), rows=rows)
    by_id = {v["id"]: v for v in result.variables_json["variables"]}
    # the shipped rows beside a heater's outlet temperature are utilities and approaches,
    # not a range of the outlet temperature itself: held at its base value (K8)
    assert by_id["HX1_T"]["opposed_by"] == [] and "HX1_T" in result.held_by_fallback
    assert (by_id["HX1_T"]["lower"], by_id["HX1_T"]["upper"]) == a1.held_bounds(150.0)


def test_a_range_that_does_not_hold_the_base_value_bounds_nothing(inputs, tmp_path):
    # the made-up heater row covers 50 to 400 C; a base value of 450 C lies outside it, so
    # the row is not widened to reach it (no span invented): the slot is held (K8)
    data = skeleton()
    base = tmp_path / "base_hot"
    reads = {**BASE_READS, "stream|S2|Temperature|C": 450.0}
    path = tmp_path / "skeleton_hot.json"
    path.write_text(json.dumps(data), encoding="utf-8")
    hot = a1.load_base_inputs(write_base(base, base_reads=reads), path)
    result, _, _ = run(hot, tmp_path, llm.LLMError("x"), llm.LLMError("x"), llm.LLMError("x"))
    by_id = {v["id"]: v for v in result.variables_json["variables"]}
    assert by_id["HX1_T"]["opposed_by"] == [] and "HX1_T" in result.held_by_fallback
    assert (by_id["HX1_T"]["lower"], by_id["HX1_T"]["upper"]) == a1.held_bounds(450.0)


def test_a_valve_is_a_unit_kind_of_its_own():
    handle = type("H", (), {"object": "stream", "name": "V-OUT"})()
    ops = {"VLV-1": a1.OperationInfo("valveop", ("V-IN",), ("V-OUT",))}
    assert a1.unit_kind_of(handle, ops) == "valve"
