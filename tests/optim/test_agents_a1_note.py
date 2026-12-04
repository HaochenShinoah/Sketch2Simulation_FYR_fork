"""A1 from the base folder's hand-over note (brief B-S2, task 2; STRUCTURE.md 4.8), on a
made-up base folder: a pump, a heater, two plug-flow beds with a cold-shot mixer, two
coolers, a flash drum, a tee, a Recycle, a compressor and a column; with and without
``handover.json``. Every name and number here is made up and belongs to no case."""

from __future__ import annotations

import ast
import hashlib
import json
from pathlib import Path

import pytest

from sketch2sim.optim.agents import a1_slots
from sketch2sim.optim.agents import a1_variables as a1
from sketch2sim.optim.agents._harness import AgentContext
from sketch2sim.optim.evaluator import write_kind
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

OPERATIONS = {
    "MX-0": {"type": "mixerop", "feeds": ["F1", "S13"], "products": ["S0"]},
    "P-1": {"type": "pumpop", "feeds": ["S0"], "products": ["S1"]},
    "HX-1": {"type": "heaterop", "feeds": ["S1"], "products": ["S2"]},
    "B-1": {"type": "pfreactorop", "feeds": ["S2"], "products": ["S3"]},
    "MX-1": {"type": "mixerop", "feeds": ["S3", "Q1"], "products": ["S4"]},
    "B-2": {"type": "pfreactorop", "feeds": ["S4"], "products": ["S5"]},
    "CX-1": {"type": "coolerop", "feeds": ["S5"], "products": ["S6"]},
    "FL-1": {"type": "flashtank", "feeds": ["S6"], "products": ["S7", "S8"]},
    "TEE-1": {"type": "teeop", "feeds": ["S7"], "products": ["S9", "S10"]},
    "CX-2": {"type": "coolerop", "feeds": ["S9"], "products": ["S12"]},
    "RCY-1": {"type": "recycle", "feeds": ["S12"], "products": ["S12e"]},
    "K-1": {"type": "compressor", "feeds": ["S12e"], "products": ["S13"]},
    "COL-1": {"type": "distillation", "feeds": ["S8"], "products": ["S14", "S15"]},
}
D0 = {
    "structure_operations": OPERATIONS,
    # what a bench base reads; the note path must not use it (other section, other count)
    "columns": {"COL-1": {"hysys_name": "COL-1", "tray_section": "Other Section", "trays": 99}},
    "handle_table": {"units": {"COL-1": {"specs": [{"name": "Reflux Ratio", "type": "clmrefluxratiospec"}]}}},
}
PHYSICAL = {
    "beds": [
        {"hysys_name": "B-1", "outlet": "S3", "area_m2": 2.0, "void_fraction": 0.4, "volume_m3": 8.0},
        {"hysys_name": "B-2", "outlet": "S5", "area_m2": 2.0, "void_fraction": 0.4},
    ]
}
LOOKUP = {"names": {"recycle": ["RCY-1"], "stream": [], "operation": []}, "column": "COL-1"}
READS = {"tray_section|COL-1/Main Tower|NumberOfTrays|stages": 18.0}


def value(kind, name, member, number, unit, source="llm"):
    return {
        "object_kind": kind,
        "object_name": name,
        "member": member,
        "value": number,
        "unit": unit,
        "source": source,
        "ref": "call-0" if source == "llm" else "row-0",
    }


VALUES = [
    value("material_stream", "F1", "Temperature.SetValue", 30.0, "C", "answer"),  # a feed: no slot rule
    value("material_stream", "S1", "Pressure.SetValue", 900.0, "kPa", "DEFAULT"),
    value("material_stream", "S2", "Temperature.SetValue", 400.0, "C", "llm"),
    value("pfr", "B-1", "TubeLengthValue", 4.0, "m", "rule"),
    value("pfr", "B-2", "TubeLengthValue", 2.0, "m", "rule"),
    value("material_stream", "S6", "Temperature.SetValue", 40.0, "C", "drawing"),
    value("tee", "TEE-1", "SplitsValue", [0.9, 0.1], "", "llm"),
    value("material_stream", "S12", "Temperature.SetValue", 35.0, "C", "llm"),  # a tear stream
    value("material_stream", "S12e", "Temperature.SetValue", 35.0, "C", "llm"),  # an estimate
    value("tray_section", "COL-1/Main Tower", "TopStagePressure.SetValue", 200.0, "kPa", "DEFAULT"),
    value("column_specification", "COL-1/Comp-A Purity", "GoalValue", 0.99, "", "answer"),
    value("column_specification", "COL-1/Comp-A Recovery", "GoalValue", 0.95, "", "llm"),
    value("column_specification", "COL-1/Comp-A Recovery", "IsActive", True, "", "repair"),
    value("column_specification", "COL-1/Reflux Ratio", "GoalValue", 2.0, "", "llm"),
    value("column_specification", "COL-1/Reflux Ratio", "IsActive", False, "", "repair"),
]


def note(values=VALUES):
    return {
        "format": "s2s-handover-1",
        "book": "closed",
        "label": "case study developed with access",
        "remark": None,
        "chain": {},
        "attempts": {},
        "choices": [],
        "values": values,
        "origin_counts": {},
        "fallbacks": [],
    }


def write_base(folder: Path, *, handover=True, values=VALUES, reads=READS, d0=D0, physical=PHYSICAL) -> Path:
    folder.mkdir(parents=True)
    files = {
        "gate_inputs": "gate_inputs.json",
        "lookup": "lookup.json",
        "physical": "physical.json",
        "manifest": "spec_manifest.json",
        "d0_record": "d0_record.json",
        "gate_record": "gate_record.json",
    }
    payloads = {
        "gate_inputs.json": {},
        "lookup.json": LOOKUP,
        "physical.json": physical,
        "spec_manifest.json": {},
        "d0_record.json": d0,
        "gate_record.json": {"status": "ok"},
        "base_reads.json": reads,
    }
    optional = {"base_reads": "base_reads.json"}
    if handover:
        payloads["handover.json"] = note(values)
        optional["handover"] = "handover.json"
    hashes = {}
    for name, payload in payloads.items():
        (folder / name).write_text(json.dumps(payload), encoding="utf-8")
        hashes[name] = hashlib.sha256((folder / name).read_bytes()).hexdigest()
    index = {
        "format": "s2s-plain-base-1",
        "case_name": "madeup-note",
        "gate_status": "ok",
        "files": files,
        "sha256": hashes,
        "optional": optional,
        "product": {},
    }
    (folder / "plain_base.json").write_text(json.dumps(index), encoding="utf-8")
    return folder


def slots_of(folder):
    inputs = a1.load_base_inputs(folder)
    slots, no_slot = a1_slots.slots_for(inputs, None, load_registry())
    return inputs, {s.id: s for s in slots}, " | ".join(no_slot)


# -- with the hand-over note -------------------------------------------------------------------


def test_slots_rest_on_the_values_that_the_note_specifies(tmp_path):
    inputs, by_id, no_slot = slots_of(write_base(tmp_path / "base"))
    assert inputs.handover is not None and inputs.recycles == ("RCY-1",)
    assert set(by_id) == {
        "P-1_P_out",
        "HX-1_T_out",
        "B-1_V",
        "B-2_V",
        "CX-1_T_out",
        "TEE-1_split",
        "COL-1_P_top",
        "COL-1_Comp-A_Recovery",
        "COL-1_N",
    }
    assert (by_id["P-1_P_out"].base_value, by_id["P-1_P_out"].base_source) == (900.0, "handover.json")
    assert by_id["P-1_P_out"].origin == "DEFAULT" and by_id["HX-1_T_out"].origin == "llm"
    assert by_id["TEE-1_split"].base_value == 0.9
    # the column's parts are the note's, not the D0 record's (bench) columns
    assert by_id["COL-1_P_top"].handle["name"] == "COL-1/Main Tower"
    assert by_id["COL-1_N"].structural and by_id["COL-1_N"].base_value == 18.0
    assert by_id["COL-1_Comp-A_Recovery"].quantity == "recovery"
    assert "COL-1_Reflux_Ratio: the specification is switched off in the base" in no_slot
    assert "Purity" not in " ".join(by_id)  # the purity spec is pinned: no slot
    # no slot on a Recycle's tear or estimate stream
    assert "CX-2: its product S12 is a tear or estimate stream of RCY-1" in no_slot
    # a value the base does not specify gets no slot
    assert "K-1_P_out: the hand-over note shows no specified value here" in no_slot
    for name in ("MX-0", "MX-1", "FL-1", "RCY-1"):
        assert f"{name}: no slot rule for the TypeName" in no_slot


def test_one_reactor_slot_per_bed_with_its_flow_area(tmp_path):
    inputs, by_id, _ = slots_of(write_base(tmp_path / "base"))
    bed1, bed2 = by_id["B-1_V"], by_id["B-2_V"]
    for bed in (bed1, bed2):
        assert bed.unit == "m3" and bed.quantity == "volume" and bed.unit_kind == "pfr"
        assert bed.write_kind == "bed_length"
        assert bed.handle["member"] == "TubeLengthValue" and bed.handle["written_as"]
        assert bed.context == {"flow_area_m2": 2.0, "void_fraction": 0.4}
    # B-1: physical.json's own volume; B-2: the note's tube length times the flow area
    assert (bed1.base_value, bed1.base_source) == (8.0, "physical.json")
    assert (bed2.base_value, bed2.base_source) == (4.0, "handover.json")
    # the launcher maps a bed variable to its bed by the handle's name
    assert {b.hysys_name for b in inputs.beds} == {bed1.handle["name"], bed2.handle["name"]}


def answer_for(slots):
    opposed = ["capex_MUSD", "opex_MUSD_y"]
    variables = []
    for slot in slots:
        if slot.structural:
            continue
        base = slot.base_value
        lower, upper = (base * 0.8, min(base * 1.1, 0.999)) if base < 1 else (base * 0.8, base * 1.2)
        keep = slot.id != "TEE-1_split"
        variables.append(
            {
                "id": slot.id,
                "keep": keep,
                "lower": lower,
                "upper": upper,
                "class": "guess",
                "handbook_row": None,
                "justification": "Around the base value.",
                "confidence": 0.5,
                "opposed_by": opposed if keep else [],
            }
        )
    structural = [
        {"id": s.id, "lower": int(s.base_value) - 5, "upper": int(s.base_value) + 5}
        for s in slots
        if s.structural
    ]
    return {"variables": variables, "structural": structural}


def test_propose_from_the_note_writes_a_complete_file_with_reactor_variables(tmp_path):
    inputs = a1.load_base_inputs(write_base(tmp_path / "base"))
    slots, _ = a1_slots.slots_for(inputs, None, load_registry())
    ctx = AgentContext(log_dir=tmp_path / "run" / "agents", call=ScriptedModel(answer_for(slots)))
    result = a1.propose(inputs, ctx, reader=None)
    assert result.outcome.source == "llm", result.outcome.errors
    path = tmp_path / "variables.json"
    path.write_text(json.dumps(result.variables_json), encoding="utf-8")
    file = load_variables(path)
    check_ready_for_search(file)
    assert check_bounds(file) == ()
    beds = [v for v in file.variables if write_kind(v) == "bed_length"]
    assert {v.id for v in beds} == {"B-1_V", "B-2_V"}
    assert all(v.opposed_by for v in beds)  # at least one reactor variable is kept
    prompt = json.loads((tmp_path / "run" / "agents" / a1.INPUT_FILE).read_text(encoding="utf-8"))
    assert prompt["hand_over_note"] == "handover.json" and prompt["path"] == "slots"
    by_id = {v["id"]: v for v in prompt["variables"]}
    assert by_id["B-2_V"]["context"] == {"flow_area_m2": 2.0, "void_fraction": 0.4}
    assert by_id["HX-1_T_out"]["base_origin"] == "llm"
    assert '"written_as":' not in json.dumps(prompt)  # only the flag written_as_rule
    assert by_id["B-1_V"]["handle"]["written_as_rule"] is True


def test_a_bed_is_specified_by_physical_json_s_volume_when_the_note_lacks_its_length(tmp_path):
    # the door logs a step's calls without a read-back, so the note may hold no bed length
    values = [v for v in VALUES if v["object_kind"] != "pfr"]
    _, by_id, no_slot = slots_of(write_base(tmp_path / "base", values=values))
    assert (by_id["B-1_V"].base_value, by_id["B-1_V"].base_source) == (8.0, "physical.json")
    assert by_id["B-1_V"].origin is None
    assert "B-2_V" not in by_id  # no volume_m3 and no length in the note
    assert "B-2_V: neither physical.json's volume_m3 nor the hand-over note specifies it" in no_slot


def test_a_bed_length_without_a_unit_is_taken_in_metres(tmp_path):
    values = [{**v, "unit": ""} if v["object_kind"] == "pfr" else v for v in VALUES]
    _, by_id, _ = slots_of(write_base(tmp_path / "base", values=values))
    assert (by_id["B-2_V"].base_value, by_id["B-2_V"].base_source) == (4.0, "handover.json")


def test_the_stage_count_is_d0_s_when_base_reads_holds_none(tmp_path):
    _, by_id, _ = slots_of(write_base(tmp_path / "base", reads={}))
    assert by_id["COL-1_N"].structural
    assert (by_id["COL-1_N"].base_value, by_id["COL-1_N"].base_source) == (99.0, "d0_record.json columns")


def test_no_case_label_and_no_book_enter_a1_s_prompt(tmp_path):
    inputs = a1.load_base_inputs(write_base(tmp_path / "base"))
    slots, _ = a1_slots.slots_for(inputs, None, load_registry())
    fake = ScriptedModel(answer_for(slots))
    a1.propose(inputs, AgentContext(log_dir=tmp_path / "run" / "agents", call=fake), reader=None)
    prompt = fake.calls[0]["user_prompt"]
    assert "madeup-note" not in prompt and "Case:" not in prompt
    stored = json.loads((tmp_path / "run" / "agents" / a1.INPUT_FILE).read_text(encoding="utf-8"))
    assert "case_name" not in stored
    assert all("source" not in row for row in stored["handbook_rows"])
    assert "PDF p." not in prompt and "Turton" not in prompt


def test_a_note_value_in_another_unit_gives_no_slot(tmp_path):
    values = [v if v["object_name"] != "S2" else {**v, "unit": "F"} for v in VALUES]
    _, by_id, no_slot = slots_of(write_base(tmp_path / "base", values=values))
    assert "HX-1_T_out" not in by_id
    assert "HX-1_T_out: the note's value is in 'F', not 'C'" in no_slot


def test_base_reads_come_before_the_note(tmp_path):
    reads = {**READS, "stream|S2|Temperature|C": 401.5}
    _, by_id, _ = slots_of(write_base(tmp_path / "base", reads=reads))
    assert (by_id["HX-1_T_out"].base_value, by_id["HX-1_T_out"].base_source) == (401.5, "base_reads.json")
    assert by_id["HX-1_T_out"].origin == "llm"


@pytest.mark.parametrize(
    "values, match",
    [
        ([{k: v for k, v in VALUES[1].items() if k != "source"}], "needs object_kind"),
        ([VALUES[1], VALUES[1]], "twice"),
    ],
    ids=["a key missing", "a value twice"],
)
def test_a_malformed_note_is_refused(tmp_path, values, match):
    with pytest.raises(a1.A1InputError, match=match):
        a1.load_base_inputs(write_base(tmp_path / "base", values=values))


def test_a_changed_note_is_refused_by_its_hash(tmp_path):
    folder = write_base(tmp_path / "base")
    data = json.loads((folder / "handover.json").read_text(encoding="utf-8"))
    data["values"][1]["value"] = 950.0
    (folder / "handover.json").write_text(json.dumps(data), encoding="utf-8")
    with pytest.raises(a1.A1InputError, match="SHA-256 of handover.json"):
        a1.load_base_inputs(folder)


# -- without the note: a bench base ---------------------------------------------------------------


BENCH_READS = {
    "stream|S1|Pressure|kPa": 900.0,
    "stream|S2|Temperature|C": 400.0,
    "stream|S6|Temperature|C": 40.0,
    "stream|S13|Pressure|kPa": 1200.0,
    "stream|S12|Temperature|C": 35.0,
    "operation|TEE-1|SplitsValue[0]|-": 0.9,
    "tray_section|COL-1/Other Section|TopStagePressure|kPa": 200.0,
    "column_spec|COL-1/Reflux Ratio|GoalValue|-": 2.0,
    "operation|B-2|TubeLengthValue|m3": 4.0,
}


def test_a_bench_base_takes_its_slots_from_base_reads_and_the_d0_record(tmp_path):
    folder = write_base(tmp_path / "base", handover=False, reads=BENCH_READS)
    inputs, by_id, no_slot = slots_of(folder)
    assert inputs.handover is None
    assert set(by_id) == {
        "P-1_P_out",
        "HX-1_T_out",
        "B-1_V",
        "B-2_V",
        "CX-1_T_out",
        "TEE-1_split",
        "K-1_P_out",
        "COL-1_P_top",
        "COL-1_Reflux_Ratio",
        "COL-1_N",
    }
    assert by_id["COL-1_P_top"].handle["name"] == "COL-1/Other Section"
    assert by_id["COL-1_N"].base_value == 99.0  # the D0 record's count
    assert (by_id["B-1_V"].base_value, by_id["B-1_V"].base_source) == (8.0, "physical.json")
    assert (by_id["B-2_V"].base_value, by_id["B-2_V"].base_source) == (4.0, "base_reads.json")
    assert "CX-2: its product S12 is a tear or estimate stream of RCY-1" in no_slot
    assert all(s.origin is None for s in by_id.values())


def test_a_bench_base_says_so_in_a1_input(tmp_path):
    inputs = a1.load_base_inputs(write_base(tmp_path / "base", handover=False, reads=BENCH_READS))
    slots, _ = a1_slots.slots_for(inputs, None, load_registry())
    ctx = AgentContext(log_dir=tmp_path / "run" / "agents", call=ScriptedModel(answer_for(slots)))
    result = a1.propose(inputs, ctx, reader=None)
    assert result.outcome.source == "llm", result.outcome.errors
    prompt = json.loads((tmp_path / "run" / "agents" / a1.INPUT_FILE).read_text(encoding="utf-8"))
    assert prompt["hand_over_note"] == "no hand-over note (bench base)" == a1.BENCH_NOTE


def test_a_bed_without_a_volume_gets_no_slot_on_a_bench_base(tmp_path):
    reads = {k: v for k, v in BENCH_READS.items() if not k.startswith("operation|B-2")}
    _, by_id, no_slot = slots_of(write_base(tmp_path / "base", handover=False, reads=reads))
    assert "B-2_V" not in by_id and "B-1_V" in by_id
    assert "B-2_V: no bed volume in physical.json, base_reads.json or the note" in no_slot


def test_a_pfr_that_physical_json_does_not_list_gets_no_slot(tmp_path):
    physical = {"beds": PHYSICAL["beds"][:1]}
    _, by_id, no_slot = slots_of(write_base(tmp_path / "base", physical=physical))
    assert "B-2_V" not in by_id
    assert "B-2: physical.json lists no bed of this name, so no flow area" in no_slot


# -- the chain imports no bench module ------------------------------------------------------------


ALLOWED_MODULES = {
    "sketch2sim.optim.agents._harness",
    "sketch2sim.optim.agents.a1_variables",  # as the member below; K-S1's self-check reads it
    "sketch2sim.optim.agents.a3_tradeoff",  # the reviewer's number check is A3's
    "sketch2sim.optim.agents.handbook",  # K-S1's tool, as the member below (amendment 123, 123.2, item 4)
    "sketch2sim.optim.completion",
    "sketch2sim.optim.completion_exec",
    "sketch2sim.optim.completion_run",
    "sketch2sim.optim.constraints",
    "sketch2sim.optim.design_basis",
    "sketch2sim.optim.engine.config",
    "sketch2sim.optim.engine.screening",
    "sketch2sim.optim.engine.space",
    "sketch2sim.optim.evaluator",
    "sketch2sim.optim.hysys.com_facts",
    "sketch2sim.optim.run_folder",
    "sketch2sim.optim.spec_loop.answers",
    "sketch2sim.optim.spec_loop.templates",  # as the member below; K-S1's self-check reads it
    "sketch2sim.optim.variables",
}
"""The modules of sketch2sim that B-S2's chain modules may import from (none is a bench
module of STRUCTURE.md section 10); a package import must name an allowed member."""
ALLOWED_MEMBERS = {
    "sketch2sim": {"config", "llm"},
    "sketch2sim.optim": {"completion", "case_basis"},
    # handbook: K-S1's retrieval tool, which the harness and the wired call sites import inside
    # a function and only when the switch names the agent (briefs/HANDBOOK_RAG_2026-12-04.md,
    # section 3, item 11); _harness: what the tool itself takes from the harness
    "sketch2sim.optim.agents": {"_harness", "a1_variables", "a1_slots", "handbook"},
    "sketch2sim.optim.spec_loop": {"d0_driver", "templates"},
}
CHAIN_MODULES = (
    "_harness", "a1_slots", "a1_variables", "a2_strategy", "a3_tradeoff", "basis_agent", "reviewer", "handbook",
)
"""B-S2's chain modules and K-S1's tool, whose own imports are held to the same rule (amendment
123, 123.2, item 4); a module that is not in the tree (the tool on B-S2's branch) is skipped."""


def _chain_source(module: str) -> str:
    path = Path(a1.__file__).with_name(f"{module}.py")
    if not path.is_file():
        pytest.skip(f"{module}.py is not in this tree")
    return path.read_text(encoding="utf-8")


@pytest.mark.parametrize("module", CHAIN_MODULES)
def test_the_chain_modules_import_only_allowed_modules(module):
    """Brief B-S2, section 11, point 2: the chain imports no bench module."""
    source = _chain_source(module)
    found = []
    for node in ast.walk(ast.parse(source)):
        if isinstance(node, ast.Import):
            found += [alias.name for alias in node.names if alias.name.startswith("sketch2sim")]
        elif isinstance(node, ast.ImportFrom):
            name = node.module or ""
            if node.level:  # a relative import inside the agents package
                name = "sketch2sim.optim.agents" + (f".{name}" if name else "")
            if not name.startswith("sketch2sim"):
                continue
            if name in ALLOWED_MEMBERS:
                found += [f"{name}.{a.name}" for a in node.names if a.name not in ALLOWED_MEMBERS[name]]
            elif name not in ALLOWED_MODULES:
                found.append(name)
    assert found == [], found


BENCH_REPORT_MODULES = ("nominal_report", "pareto_run")
"""The two bench modules of the no-cs4 audit (amendment 28, 28.2, items 3 and 4): no module
that the chain reaches imports them anywhere, at the top, inside a function, or by a dynamic
import with a written name."""


@pytest.mark.parametrize("module", CHAIN_MODULES)
def test_the_chain_modules_name_neither_module_of_the_bench_report(module):
    """Amendment 28, 28.2, items 3 and 4: a chain module of B-S2's does not name either
    module, so it imports neither in any form (A3 has its own copy of the diagnostics)."""
    source = _chain_source(module)
    assert [name for name in BENCH_REPORT_MODULES if name in source] == []
