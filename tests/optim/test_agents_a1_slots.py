"""A1's slot path (a new case without a skeleton; ``a1_slots.py``), on a made-up
flowsheet: a pump, a heater, a mixer, a flash drum, a tee, a valve and a column."""

from __future__ import annotations

import hashlib
import json
from pathlib import Path

import pytest

from sketch2sim.optim.agents import a1_slots
from sketch2sim.optim.agents import a1_variables as a1
from sketch2sim.optim.agents._harness import AgentContext
from sketch2sim.optim.hysys.com_facts import load_registry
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

SLOT_OPERATIONS = {
    "P-1": {"type": "pumpop", "feeds": ["S0"], "products": ["S1"]},
    "HX-1": {"type": "heaterop", "feeds": ["S1"], "products": ["S2"]},
    "MIX-1": {"type": "mixerop", "feeds": ["S2", "S9"], "products": ["S2b"]},
    "FL-1": {"type": "flashtank", "feeds": ["S2b"], "products": ["S3", "S4"]},
    "TEE-1": {"type": "teeop", "feeds": ["S3"], "products": ["S5", "S6"]},
    "VLV-1": {"type": "valveop", "feeds": ["S4"], "products": ["S4b"]},
    "COL-1": {"type": "distillation", "feeds": ["S4b"], "products": ["S7", "S8"]},
}
SLOT_D0 = {
    "structure_operations": SLOT_OPERATIONS,
    "columns": {"COL-1": {"hysys_name": "COL-1", "tray_section": "Main Tower", "trays": 20}},
    "handle_table": {"units": {"COL-1": {"hysys_name": "COL-1", "type": "distillation", "specs": [
        {"name": "Comp Fraction", "type": "clmcompfracspec"},
        {"name": "Reflux Ratio", "type": "clmrefluxratiospec"}]}}},
}
SLOT_READS = {
    "stream|S1|Pressure|kPa": 800.0,
    "stream|S2|Temperature|C": 150.0,
    "operation|TEE-1|SplitsValue[0]|-": 0.3,
    "tray_section|COL-1/Main Tower|TopStagePressure|kPa": 150.0,
    "column_spec|COL-1/Reflux Ratio|GoalValue|-": 2.5,
}


def write_slot_base(folder: Path, *, d0=SLOT_D0, reads=SLOT_READS, manifest=None) -> Path:
    folder.mkdir(parents=True)
    files = {"gate_inputs": "gate_inputs.json", "lookup": "lookup.json", "physical": "physical.json",
             "manifest": "spec_manifest.json", "d0_record": "d0_record.json",
             "gate_record": "gate_record.json"}
    payloads = {"gate_inputs.json": {}, "lookup.json": {}, "physical.json": {},
                "spec_manifest.json": manifest or {}, "d0_record.json": d0,
                "gate_record.json": {"status": "ok"}, "base_reads.json": reads}
    hashes = {}
    for name, payload in payloads.items():
        (folder / name).write_text(json.dumps(payload), encoding="utf-8")
        hashes[name] = hashlib.sha256((folder / name).read_bytes()).hexdigest()
    index = {"format": "s2s-plain-base-1", "case_name": "madeup-new", "gate_status": "ok",
             "files": files, "sha256": hashes, "optional": {"base_reads": "base_reads.json"},
             "product": {}}
    (folder / "plain_base.json").write_text(json.dumps(index), encoding="utf-8")
    return folder


def test_the_slot_rules_follow_the_templates_and_list_what_gets_no_slot(tmp_path):
    inputs = a1.load_base_inputs(write_slot_base(tmp_path / "base"))
    slots, no_slot = a1_slots.slots_for(inputs, None, load_registry())
    by_id = {s.id: s for s in slots}
    assert set(by_id) == {"P-1_P_out", "HX-1_T_out", "TEE-1_split", "COL-1_P_top",
                          "COL-1_Reflux_Ratio", "COL-1_N"}
    assert by_id["HX-1_T_out"].handle == {"object": "stream", "name": "S2", "member": "Temperature",
                                          "setter": "SetValue"}
    assert by_id["HX-1_T_out"].slot == "outlet_temperature" and by_id["HX-1_T_out"].unit_kind == "heater"
    assert by_id["P-1_P_out"].slot == "outlet_pressure" and by_id["P-1_P_out"].base_value == 800.0
    assert by_id["TEE-1_split"].write_kind == "tee_split" and by_id["TEE-1_split"].base_value == 0.3
    assert by_id["COL-1_Reflux_Ratio"].handle["spec"] == "Reflux Ratio"
    assert by_id["COL-1_Reflux_Ratio"].quantity == "reflux_ratio"
    assert by_id["COL-1_P_top"].handle["name"] == "COL-1/Main Tower"
    assert by_id["COL-1_N"].structural and by_id["COL-1_N"].base_value == 20.0
    reasons = " | ".join(no_slot)
    for name in ("MIX-1", "FL-1", "VLV-1"):
        assert f"{name}: no slot rule for the TypeName" in reasons
    assert not any("Comp_Fraction" in s.id for s in slots)  # the purity spec is pinned: no slot


def test_a_slot_without_a_base_value_is_listed_not_offered(tmp_path):
    reads = {k: v for k, v in SLOT_READS.items() if k != "stream|S1|Pressure|kPa"}
    inputs = a1.load_base_inputs(write_slot_base(tmp_path / "base", reads=reads))
    slots, no_slot = a1_slots.slots_for(inputs, None, load_registry())
    assert "P-1_P_out" not in {s.id for s in slots}
    assert any(r.startswith("P-1_P_out: no base value") for r in no_slot)


def test_the_manifest_s_active_specs_that_are_not_fixed_are_preferred(tmp_path):
    manifest = {"units": {"COL-1": {"specs": [
        {"name": "Recovery", "type": "clmcomprecoveryspec", "active": True, "role": "tunable"},
        {"name": "Purity", "type": "clmcompfracspec", "active": True, "role": "fixed"}]}}}
    reads = {**SLOT_READS, "column_spec|COL-1/Recovery|GoalValue|-": 0.95}
    inputs = a1.load_base_inputs(write_slot_base(tmp_path / "base", reads=reads, manifest=manifest))
    slots, _ = a1_slots.slots_for(inputs, None, load_registry())
    ids = {s.id for s in slots}
    assert "COL-1_Recovery" in ids and "COL-1_Reflux_Ratio" not in ids
    assert next(s for s in slots if s.id == "COL-1_Recovery").quantity == "recovery"


def test_propose_without_a_skeleton_writes_a_complete_file(tmp_path):
    inputs = a1.load_base_inputs(write_slot_base(tmp_path / "base"))
    opp = ["capex_MUSD", "opex_MUSD_y"]

    def var(vid, keep, lower, upper, **more):
        return {"id": vid, "keep": keep, "lower": lower, "upper": upper, "class": "guess",
                "handbook_row": None, "justification": "Around the base.", "confidence": 0.5,
                "opposed_by": opp if keep else [], **more}

    answer = {
        "variables": [
            var("P-1_P_out", True, 600.0, 1000.0),
            var("HX-1_T_out", True, 120.0, 180.0),
            var("TEE-1_split", False, 0.1, 0.5),
            var("COL-1_P_top", True, 120.0, 200.0),
            var("COL-1_Reflux_Ratio", True, 1.5, 4.0, **{"class": "heuristic", "handbook_row": "TW-02"}),
        ],
        "structural": [{"id": "COL-1_N", "lower": 15, "upper": 30}],
    }
    result = a1.propose(inputs, AgentContext(log_dir=tmp_path / "run" / "agents", call=ScriptedModel(answer)),
                        reader=None)
    assert result.outcome.source == "llm"
    assert "MIX-1: no slot rule for the TypeName mixerop" in result.no_slot
    data = result.variables_json
    assert [o["id"] for o in data["objectives"]] == ["capex_MUSD", "opex_MUSD_y", "co2e_kg_t"]
    assert data["constraints"] == []
    path = tmp_path / "variables.json"
    path.write_text(json.dumps(data), encoding="utf-8")
    file = load_variables(path)
    check_ready_for_search(file)
    assert check_bounds(file) == ()
    assert {v.id for v in file.variables if v.opposed_by} == {
        "P-1_P_out", "HX-1_T_out", "COL-1_P_top", "COL-1_Reflux_Ratio"}
    assert next(v for v in file.variables if v.id == "COL-1_Reflux_Ratio").provenance == "default:TW-02"
    prompt = json.loads((tmp_path / "run" / "agents" / a1.INPUT_FILE).read_text(encoding="utf-8"))
    assert prompt["path"] == "slots" and prompt["constraints"] == []


def test_a_case_with_no_slot_at_all_is_refused(tmp_path):
    d0 = {**SLOT_D0, "structure_operations": {"MIX-1": SLOT_OPERATIONS["MIX-1"]}}
    inputs = a1.load_base_inputs(write_slot_base(tmp_path / "base", d0=d0))
    with pytest.raises(a1.A1InputError, match="no candidate slot"):
        a1_slots.slots_for(inputs, None, load_registry())


def test_slot_ids_hold_no_forbidden_character():
    assert a1_slots.slot_id("T-101 Benzene Column", "Reflux.Ratio:x") == "T-101_Benzene_Column_Reflux_Ratio_x"
