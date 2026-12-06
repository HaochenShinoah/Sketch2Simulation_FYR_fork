"""Stage basis, the basis agent (brief B-S2, task 1; STRUCTURE.md 4.3), on a made-up
drawing and a scripted model: a fired heater, a conversion reactor with a cold shot, one
column and two cycles. Every name and number here is made up and belongs to no case."""

from __future__ import annotations

import dataclasses
import json
import sys
from pathlib import Path
from types import SimpleNamespace

import pytest

from sketch2sim.optim import completion
from sketch2sim.optim.agents import basis_agent as ba
from sketch2sim.optim.agents._harness import (
    AgentContext,
    read_records,
    strict_schema_problems,
)
from sketch2sim.optim.completion_run import read_block
from sketch2sim.utils.normalization_utils import build_unit_view_from_structure
from tests.optim.agents_guard import (
    ScriptedModel,
    no_live_llm,  # noqa: F401
)

pytestmark = pytest.mark.usefixtures("no_live_llm")

UNITS = [
    ("MX1", "Blender", "mixerop"),
    ("FH1", "Furnace One", "dynamicfiredheaterop"),
    ("RX1", "Converter", "conversionreactorop"),
    ("CL1", "Chiller", "coolerop"),
    ("SP1", "Knockout", "flashtank"),
    ("TE1", "Splitter", "teeop"),
    ("CO1", "Still", "distillation"),
    ("PM1", "Lift Pump", "pumpop"),
]
STREAMS = [  # id, label, from unit, to unit
    ("F1", "Fresh A", None, "MX1"),
    ("S2", "Blend", "MX1", "FH1"),
    ("FUEL", "Burner Supply", None, "FH1"),
    ("STACK", "Stack", "FH1", None),
    ("S3", "Hot Blend", "FH1", "RX1"),
    ("Q1", "Quench A", None, "RX1"),
    ("S4", "Converted", "RX1", "CL1"),
    ("S5", "Chilled", "CL1", "SP1"),
    ("S6", "Overhead Gas", "SP1", "TE1"),
    ("G9", "Gas Return", "TE1", "MX1"),
    ("BLEED", "Bleed", "TE1", None),
    ("S7", "Knockout Liquid", "SP1", "CO1"),
    ("TOP", "Top Cut", "CO1", None),
    ("BOT", "Bottom Cut", "CO1", "PM1"),
    ("L8", "Liquid Return", "PM1", "MX1"),
]
FIRED_ROLES = {"S2": "fired_in", "S3": "fired_out", "FUEL": "fuel_in", "STACK": "flue_gas_out"}
"""The roles of the build's connect calls at the fired heater FH1, which give its two sides
(the process side S2 to S3, the fuel side FUEL to STACK), as a real build's calls do."""
BUILD_MARKER = "MARKER_VALUE_WRITTEN_BY_BUILD = 4321.5"
OVERRIDE_MARKER = 8765.25


def entry(id_, quantity, value, location=None, **more):
    return {
        "id": id_,
        "quantity": quantity,
        "location": location or {"kind": "case", "label": "standin"},
        "value": value,
        "unit": "",
        "source": "answer",
        "source_ref": "p" + id_[1:],
        **more,
    }


def answers(**changes):
    sheet = {
        "format": "s2s-answers-1",
        "case": "standin",
        "version": 1,
        "status": "confirmed",
        "source_sheet_sha256": "0" * 64,
        "property_package": "not given",
        "components": [entry(f"a0{i}", "component_name", f"Comp-{c}") for i, c in enumerate("ABCD", 1)],
        "product": {
            "stream": "Top Cut",
            "component": "Comp-C",
            "purity": entry("a05", "purity", 0.9, {"kind": "stream", "label": "Top Cut", "role": "product"}, basis="mole"),
        },
        "values": [
            entry("a06", "flow", 100, {"kind": "stream", "label": "Fresh A", "role": "feed"}),
            entry(
                "a07",
                "composition",
                {"Comp-A": 0.5, "Comp-B": 0.5},
                {"kind": "stream", "label": "Fresh A", "role": "feed"},
                basis="mole",
            ),
        ],
        "columns": [{"label": "Still", "stages": "not given", "feed_stage": "not given", "condenser_type": "not given"}],
    }
    sheet.update(changes)
    return sheet


CITED = "lit:Made-up Book, PDF p. 10"
REACTIONS = {
    "format": "s2s-reactions-1",
    "case": "standin",
    "version": 1,
    "reactions": [
        {
            "name": "R-A",
            "type": "kinetic",
            "stoichiometry": {"Comp-A": -1.0, "Comp-B": -1.0, "Comp-C": 1.0, "Comp-E": 1.0},
            "base_component": "Comp-A",
            "kinetics": {
                "form": "r = k0 * exp(-Ea / (R T)) * C_A * C_B",
                "orders": {"Comp-A": 1.0, "Comp-B": 1.0},
                "regime": "homogeneous_gas",
                "rate_basis": "reactor_volume",
                "reactor": {"unit_id": "Converter", "catalyst": False, "provenance": CITED},
                "nominal": "set-1",
                "parameter_sets": [
                    {
                        "id": "set-1",
                        "role": "measured",
                        "constants": {"k0": {"value": 1000.0, "unit": "1/s"}, "Ea": {"value": 100.0, "unit": "kJ/mol"}},
                        "fitted_range": "unknown",
                        "provenance": CITED,
                    }
                ],
                "provenance": CITED,
                "note": "as Made-up Book (2000) gives it",
            },
        }
    ],
    "limits": [
        {
            "id": "lim-1",
            "quantity": "temperature",
            "location": {"kind": "unit", "label": "Converter"},
            "bound": "max",
            "value": 600,
            "unit": "C",
            "provenance": CITED,
        }
    ],
}

GOOD = {
    "package": {"name": "Package-X", "reason": "hydrocarbons and light gases"},
    "substitutions": [
        {
            "unit_id": "FH1",
            "from": "dynamicfiredheaterop",
            "cold_shots": [],
            "to": ["heaterop"],
            "streams": None,
            "reason": "a fired heater is modelled by its process side",
        },
        {
            "unit_id": "RX1",
            "from": "conversionreactorop",
            "cold_shots": ["Q1"],
            "to": ["pfreactorop", "mixerop", "pfreactorop"],
            "streams": {"feed": "S3", "cold_shot": "Q1", "product": "S4"},
            "reason": "a cold shot enters the reactor",
        },
    ],
    "tears": [
        {"stream_id": "G9", "reason": "closes the gas loop at the blender"},
        {"stream_id": "L8", "reason": "closes the liquid loop at the blender"},
    ],
    "column": {"unit_id": "CO1", "stages": 20, "stages_basis": "theoretical", "feed_stage": 10, "reason": "about twice the minimum"},
    "add_species": [],
}


def with_(base, **changes):
    out = json.loads(json.dumps(base))
    out.update(changes)
    return out


def unit_view(units=UNITS, streams=STREAMS, overrides=None):
    records = []
    for unit_id, label, _ in units:
        record = {
            "unit_id": unit_id,
            "unit_name": label,
            "tags": [],
            "streams_in": [{"id": s, "name": n, "from_unit": f} for s, n, f, t in streams if t == unit_id],
            "streams_out": [{"id": s, "name": n, "to_unit": t} for s, n, f, t in streams if f == unit_id],
        }
        if overrides and unit_id in overrides:
            record["hysys_overrides"] = overrides[unit_id]
        records.append(record)
    return {"units_unit_view": records}


def topology(units=UNITS, streams=STREAMS):
    return {
        "units": {
            unit_id: {
                "name": label,
                "feeds": [n for s, n, f, t in streams if t == unit_id],
                "products": [n for s, n, f, t in streams if f == unit_id],
            }
            for unit_id, label, _ in units
        },
        "failed": [],
        "notes": [],
        "energy": [],
    }


def make_folder(tmp_path, units=UNITS, streams=STREAMS, *, fork_input=True, overrides=None):
    folder = tmp_path / "run"
    (folder / "fork" / "logs").mkdir(parents=True)
    (folder / "fork" / "outputs").mkdir(parents=True)
    (folder / ba.UNIT_VIEW).write_text(json.dumps(unit_view(units, streams, overrides)), encoding="utf-8")
    (folder / ba.TOPOLOGY).write_text(json.dumps(topology(units, streams)), encoding="utf-8")
    (folder / ba.BUILD_SCRIPT).write_text(f"# a made-up build script\n{BUILD_MARKER}\n", encoding="utf-8")
    if fork_input:
        (folder / ba.FORK_INPUT).write_text(json.dumps({"format": "s2s-fork-input-1", "written_by": "stage"}), encoding="utf-8")
    return folder


def write_sheet(tmp_path, sheet=None, reactions=REACTIONS):
    a = tmp_path / "answers.json"
    a.write_text(json.dumps(sheet if sheet is not None else answers()), encoding="utf-8")
    r = None
    if reactions is not None:
        r = tmp_path / "reactions.json"
        r.write_text(json.dumps(reactions), encoding="utf-8")
    return a, r


PACKAGES = ("Package-X", "Package-Y")
UNIT_TYPES = frozenset(
    {"heaterop", "coolerop", "pumpop", "compressor", "valveop", "flashtank", "mixerop", "teeop", "distillation"}
)


def standin_seam(units=UNITS, *, partial=False, stage_range=(5, 60), default_stages=None, unit_types=UNIT_TYPES):
    """Made-up functions in place of B-S1's and C-CB's code."""
    built = {u: SimpleNamespace(key=u, name=label, type=type_) for u, label, type_ in units}
    roles = [(u, s, r) for u, _, type_ in units if type_ == "dynamicfiredheaterop" for s, r in FIRED_ROLES.items()]
    seen = {}

    def resolve(name):
        for package in PACKAGES:
            if package.casefold() == str(name).strip().casefold():
                return package
        raise ValueError(f"the package {name!r} is not in the made-up list")

    def read_build(path):
        seen["script"] = Path(path).name
        return SimpleNamespace(units=built, column_products={}, connections=roles)

    def condenser(build, column, sheet):
        seen["condenser"] = (column, sheet.get("format"))
        return "partial" if partial else "total"

    def stages(n, feed, is_partial):
        return n - 2 - (1 if is_partial else 0), max(1, feed - 1)

    seam = ba.Seam(
        package_list=PACKAGES,
        resolve_package=resolve,
        read_fork_build=read_build,
        condenser_type=condenser,
        hysys_stages=stages,
        stage_range=stage_range,
        unit_types=unit_types,
        default_stages=default_stages,
    )
    return seam, seen


def run(tmp_path, *script, sheet=None, reactions=REACTIONS, units=UNITS, streams=STREAMS, seam=None, **folder_kw):
    folder = make_folder(tmp_path, units, streams, **folder_kw)
    a, r = write_sheet(tmp_path, sheet, reactions)
    fake = ScriptedModel(*script)
    seam = seam or standin_seam(units)[0]
    result = ba.run_basis(folder, a, r, ctx=AgentContext(log_dir=folder / "agents", call=fake), seam=seam)
    return folder, fake, result


def log_lines(folder):
    path = folder / "agents" / "llm_calls.jsonl"
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines()]


# -- accepted on the first try ------------------------------------------------------------


def test_accepted_on_try_one_writes_the_block_of_structure_4_3(tmp_path):
    folder, fake, result = run(tmp_path, GOOD)
    assert result.exit_code == 0 and result.stop is None
    assert result.path == folder / "basis" / result.run_id / "basis_block.json"
    block = json.loads(result.path.read_text(encoding="utf-8"))
    assert set(block) == {"format", "package", "block", "required", "columns", "choices", "call_id", "inputs", "fold"}
    # the stand-in seam holds no fold function: the record says so (R42)
    assert block["fold"] == {"ran": False, "rule": None, "returned": [], "stops": [], "result": "not run"}
    assert block["format"] == "s2s-basis-block-1"
    assert block["package"] == block["block"]["property_package"]["to"] == "Package-X"
    inner = block["block"]
    assert set(inner) == {"property_package", "substitute_units", "energy_streams", "tears"}
    read_block(inner)  # D0's reader accepts it
    heater, beds = inner["substitute_units"]
    assert heater == {"unit_id": "FH1", "from": "dynamicfiredheaterop", "to": ["heaterop"]}
    assert completion.member_for(heater).id == "fired_heater_as_heater"
    assert completion.member_for(beds).id == "conversion_reactor_as_two_beds"
    assert beds["streams"] == {"feed": "S3", "cold_shot": "Q1", "product": "S4"}
    assert beds["hysys_names"] == ["RX1 bed 1", "RX1 quench mixer", "RX1 bed 2"]
    assert inner["energy_streams"] == [{"unit_id": u} for u in ("FH1", "CL1", "PM1")]
    assert inner["tears"] == [
        {"stream_id": "G9", "recycle_unit": "RCY-1"},
        {"stream_id": "L8", "recycle_unit": "RCY-2"},
    ]
    graph = completion.ir_graph(unit_view())
    verdict = completion.check_tears(graph, [t["stream_id"] for t in inner["tears"]])
    assert verdict.every_cycle_cut and verdict.every_tear_cuts_a_cycle
    assert block["required"] == ["Comp-A", "Comp-B", "Comp-C", "Comp-D", "Comp-E"]
    assert block["columns"] == {
        "CO1": {
            "stages": 20,
            "feed_stage": 10,
            "stages_basis": "theoretical",
            "reason": "about twice the minimum",
            "hysys_stages": 18,
            "hysys_feed_stage": 9,
        }
    }
    call_id = result.outcome.call_id
    assert block["call_id"] == call_id
    whats = [c["what"] for c in block["choices"]]
    assert whats == [
        "package",
        "substitution.FH1",
        "substitution.RX1",
        "reactor_beds.RX1",
        "tear.G9",
        "tear.L8",
        "column.CO1.stages",
        "column.CO1.feed_stage",
        "column.CO1.stages_basis",
    ]
    # the build's roles split the fired heater by side, so the stack lies on its fuel side only and
    # no path from a fresh feed runs through a loop's return to a product: no waiver, no record
    assert all(c["source"] == "llm" and c["call_id"] == call_id for c in block["choices"])
    assert next(c for c in block["choices"] if c["what"] == "reactor_beds.RX1")["value"] == 2
    assert next(c for c in block["choices"] if c["what"] == "substitution.RX1")["value"] == "conversion_reactor_as_two_beds"
    hashes = block["inputs"]
    assert set(hashes) == {
        "answers_sha256",
        "reactions_sha256",
        "unit_view_sha256",
        "topology_sha256",
        "fork_input_sha256",
        "build_script_sha256",
    }
    assert all(isinstance(v, str) and len(v) == 64 for v in hashes.values())
    assert len(fake.calls) == 1


def test_every_call_is_logged_with_its_record(tmp_path):
    folder, fake, result = run(tmp_path, GOOD)
    lines = log_lines(folder)
    assert [(line["agent"], line["try"], line["outcome"]) for line in lines] == [("basis", 1, "accepted")]
    assert lines[0]["n_images"] == 0
    (record,) = [r for r in read_records(folder / "agents") if r["agent"] == "basis"]
    assert record["source"] == "llm" and record["call_id"] == result.outcome.call_id
    assert record["accepted_try"] == 1
    pin = json.loads((folder / "agents" / "model_pin.json").read_text(encoding="utf-8"))
    assert pin["agents"]["basis"]["effort"] == "high"


def test_the_prompt_holds_the_structure_and_nothing_else(tmp_path):
    overrides = {"CL1": {"outlet_temperature": OVERRIDE_MARKER}}
    folder, fake, result = run(tmp_path, GOOD, overrides=overrides)
    call = fake.calls[0]
    prompt = call["user_prompt"]
    assert call["system_prompt"] == ba.INSTRUCTIONS.read_text(encoding="utf-8")
    assert call.get("images_b64") in ((), None)
    for unit_id, label, type_ in UNITS:
        assert f"- {unit_id} | {label} | {type_}" in prompt
    assert "S2 (MX1 -> FH1)" in prompt and "L8 (PM1 -> MX1)" in prompt
    # code's ranking before the call (the advising session's message of about 08:00, point 1)
    assert "\n   ranks first: G9\n" in prompt and "\n   ranks first: L8\n" in prompt
    assert "each tear must be one of the streams that rank first on one of its cycles." in prompt
    assert "conversion_reactor_as_two_beds" in prompt and "Package-Y" in prompt
    assert "from 5 to 60" in prompt
    assert "Comp-E" in prompt  # a species of the reactions is required already
    assert "lit:" not in prompt and "PDF p." not in prompt and "Made-up Book" not in prompt
    assert "standin" not in prompt and "source_sheet_sha256" not in prompt  # no case label
    assert "as Made-up Book" not in prompt  # free-text notes are dropped
    assert "4321.5" not in prompt and "MARKER_VALUE" not in prompt  # nothing of the build script
    assert str(OVERRIDE_MARKER) not in prompt  # no value that the fork's build wrote
    assert "total" not in prompt.split("What you answer")[1]  # the condenser type stays in code


def test_the_seam_reads_the_build_script_and_gives_the_condenser_type(tmp_path):
    seam, seen = standin_seam(partial=True)
    folder, fake, result = run(tmp_path, GOOD, seam=seam)
    assert seen["script"] == "hysys_combined_latest.py"
    assert seen["condenser"] == ("CO1", "s2s-answers-1")
    block = json.loads(result.path.read_text(encoding="utf-8"))
    assert (block["columns"]["CO1"]["hysys_stages"], block["columns"]["CO1"]["hysys_feed_stage"]) == (17, 9)


def test_a_tray_count_is_not_converted(tmp_path):
    answer = with_(GOOD, column={"unit_id": "CO1", "stages": 30, "stages_basis": "trays", "feed_stage": 12, "reason": "trays"})
    folder, fake, result = run(tmp_path, answer)
    block = json.loads(result.path.read_text(encoding="utf-8"))
    assert (block["columns"]["CO1"]["hysys_stages"], block["columns"]["CO1"]["hysys_feed_stage"]) == (30, 12)


def test_one_plug_flow_bed_needs_no_streams(tmp_path):
    streams = [s for s in STREAMS if s[0] != "Q1"]
    answer = with_(GOOD)
    answer["substitutions"][1] = {
        "unit_id": "RX1",
        "from": "conversionreactorop",
        "cold_shots": [],
        "to": ["pfreactorop"],
        "streams": None,
        "reason": "one feed",
    }
    folder, fake, result = run(tmp_path, answer, streams=streams)
    block = json.loads(result.path.read_text(encoding="utf-8"))
    pfr = block["block"]["substitute_units"][1]
    assert pfr == {"unit_id": "RX1", "from": "conversionreactorop", "to": ["pfreactorop"]}
    assert completion.member_for(pfr).id == "conversion_reactor_as_pfr"
    assert next(c for c in block["choices"] if c["what"] == "reactor_beds.RX1")["value"] == 1


def test_the_instructions_give_one_bed_to_a_reactor_with_no_cold_shot_whatever_its_feeds():
    # the outside review's finding R4: a reactor with several feeds and no cold shot had no line
    text = ba.INSTRUCTIONS.read_text(encoding="utf-8")
    assert "Choose one bed when no inlet of the reactor is a cold shot, whatever the number of its feeds" in text
    assert "every feed of the reactor then enters that one bed" in text
    assert "Choose one bed when the reactor has one feed." not in text  # the narrower line is replaced


def test_a_reactor_with_two_feeds_and_no_cold_shot_takes_one_bed(tmp_path):
    streams = [s for s in STREAMS if s[0] != "Q1"] + [("F2", "Fresh B", None, "RX1")]
    answer = with_(GOOD)
    answer["substitutions"][1] = {
        "unit_id": "RX1",
        "from": "conversionreactorop",
        "cold_shots": [],
        "to": ["pfreactorop"],
        "streams": None,
        "reason": "two feeds and no cold shot: one bed that both feeds enter",
    }
    folder, fake, result = run(tmp_path, answer, streams=streams)
    assert result.exit_code == 0, result
    block = json.loads(result.path.read_text(encoding="utf-8"))
    pfr = block["block"]["substitute_units"][1]
    assert pfr == {"unit_id": "RX1", "from": "conversionreactorop", "to": ["pfreactorop"]}
    assert completion.member_for(pfr).id == "conversion_reactor_as_pfr"
    assert next(c for c in block["choices"] if c["what"] == "reactor_beds.RX1")["value"] == 1


# -- the cold shots that the agent reads (amendment 22, 22.9, item 2) ---------------------------


def reactor_answer(cold_shots, to=("pfreactorop",), streams=None):
    """GOOD with the reactor's entry replaced: its cold shots as the agent reads them."""
    answer = with_(GOOD)
    answer["substitutions"][1] = {
        "unit_id": "RX1",
        "from": "conversionreactorop",
        "cold_shots": list(cold_shots),
        "to": list(to),
        "streams": streams,
        "reason": "as the agent reads the reactor's inlets",
    }
    return answer


TWO_BEDS = ("pfreactorop", "mixerop", "pfreactorop")
BED_STREAMS = {"feed": "S3", "cold_shot": "Q1", "product": "S4"}


@pytest.mark.parametrize(
    "extra, cold, expected",
    [
        (("Q2", "Quench B", None, "RX1"), ["Q1", "Q2"], "reads 2 cold shots ['Q1', 'Q2'] at the reactor 'RX1'"),
        (("F2", "Fresh B", None, "RX1"), ["Q1"], "reads the cold shot 'Q1' at the reactor 'RX1', whose inlets are"),
    ],
    ids=["two cold shots", "one cold shot beside two other inlets"],
)
def test_cold_shots_that_fit_no_member_are_the_named_stop_reactor_form_after_the_call(tmp_path, extra, cold, expected):
    folder, fake, result = run(tmp_path, reactor_answer(cold), streams=[*STREAMS, extra])
    assert result.exit_code == 6 and result.stop == "reactor_form"
    assert len(fake.calls) == 1 and result.outcome.tries == 1 and result.outcome.source == "llm"
    record = json.loads(result.path.read_text(encoding="utf-8"))
    assert record["stop"] == "reactor_form" and record["call_id"] == result.outcome.call_id
    assert expected in record["message"] and ba.FORM_LIMIT in record["message"]
    (question,) = record["questions"]
    assert question["id"] == "basis.reactor_form.RX1" and question["about"] == "RX1"
    assert set(question["candidates"]) == {"conversion_reactor_as_two_beds", "conversion_reactor_as_pfr"}
    assert record["problems"] == []
    assert not (folder / "basis" / result.run_id / "basis_block.json").exists()


@pytest.mark.parametrize(
    "bad, expected",
    [
        (
            reactor_answer([], to=TWO_BEDS, streams=BED_STREAMS),
            "with no cold shot the reactor becomes one bed, not 'conversion_reactor_as_two_beds'",
        ),
        (reactor_answer(["Q1"]), "with the cold shot 'Q1' the reactor becomes two beds, not 'conversion_reactor_as_pfr'"),
        (
            reactor_answer(["S3"], to=TWO_BEDS, streams=BED_STREAMS),
            "'streams' must name as 'cold_shot' the stream 'S3' of 'cold_shots'",
        ),
        (reactor_answer(["S4"]), "'cold_shots' ['S4'] must name distinct inlets of the unit"),
        (reactor_answer(["Q1", "Q1"]), "'cold_shots' ['Q1', 'Q1'] must name distinct inlets of the unit"),
    ],
    ids=["two beds with no cold shot", "one bed with a cold shot", "another cold shot", "an outlet", "twice"],
)
def test_the_cold_shots_must_agree_with_the_member_and_the_inlets(tmp_path, bad, expected):
    refused_then_accepted(tmp_path, bad, expected)


def test_cold_shots_of_a_unit_that_does_not_become_beds_are_refused(tmp_path):
    bad = with_(GOOD)
    bad["substitutions"][0]["cold_shots"] = ["S2"]
    refused_then_accepted(tmp_path, bad, "'cold_shots' must be empty for a unit that does not become beds")


def test_the_schema_and_the_prompt_ask_the_cold_shots_of_each_substitution(tmp_path):
    folder, fake, result = run(tmp_path, GOOD)
    items = fake.calls[0]["json_schema"]["properties"]["substitutions"]["items"]
    assert "cold_shots" in items["required"]
    assert set(items["properties"]["cold_shots"]["items"]["enum"]) == {s[0] for s in STREAMS}
    assert "'cold_shots' lists the ids of a conversion reactor's inlets that are cold shots" in fake.calls[0]["user_prompt"]
    assert result.exit_code == 0


def test_the_instructions_ask_the_cold_shots_and_stop_a_reactor_with_no_form():
    text = ba.INSTRUCTIONS.read_text(encoding="utf-8")
    assert "First list in `cold_shots` the ids of the reactor's inlets that are cold shots" in text
    assert (
        "A reactor with two or more cold shots, or with one cold shot beside two or more other inlets,"
        " has no form in the closed list" in text
    )
    assert "Choose two beds with a cold-shot mixer between them only when" not in text  # the old line


# -- a drawn reflux return, folded into its column (amendment 20, 20.2.2, point 11) ------------

RETURN_UNITS = UNITS + [("TS1", "Divider", "teeop")]
RETURN_STREAMS = [s for s in STREAMS if s[0] != "TOP"] + [
    ("TOP", "Top Cut", "CO1", "TS1"),
    ("S55", "Stream S55", "TS1", "CO1"),  # the returned stream, back to the column
    ("S66", "Stream S66", "TS1", None),  # the onward stream
]


def fold_away(returned):
    """A made-up fold in place of B-S1's one fold function: it removes one returned stream
    from the unit view, the topology and nothing else, and says that it did."""

    def fold(unit_view, topology, build, answers=None):
        view = json.loads(json.dumps(unit_view))
        for unit in view["units_unit_view"]:
            unit["streams_in"] = [s for s in unit["streams_in"] if s["id"] != returned]
            unit["streams_out"] = [s for s in unit["streams_out"] if s["id"] != returned]
        name = next(n for s, n, f, t in RETURN_STREAMS if s == returned)
        topo = json.loads(json.dumps(topology))
        for record in topo["units"].values():
            record["feeds"] = [n for n in record["feeds"] if n != name]
            record["products"] = [n for n in record["products"] if n != name]
        return ba.Folded(unit_view=view, topology=topo, build=build, folded=(returned,))

    return fold


def return_seam(fold):
    return dataclasses.replace(standin_seam(RETURN_UNITS)[0], fold=fold)


def test_a_folded_return_asks_no_tear_and_its_loop_is_no_cycle(tmp_path):
    seam = return_seam(fold_away("S55"))
    folder, fake, result = run(tmp_path / "folded", GOOD, units=RETURN_UNITS, streams=RETURN_STREAMS, seam=seam)
    assert result.exit_code == 0, result
    assert "S55" not in fake.calls[0]["user_prompt"]  # no stream of the fold in the prompt
    block = json.loads(result.path.read_text(encoding="utf-8"))
    assert [t["stream_id"] for t in block["block"]["tears"]] == ["G9", "L8"]  # no tear on the return
    # the same record without the fold: its return closes a loop that no tear of the answer cuts
    folder, fake, result = run(tmp_path / "unfolded", GOOD, GOOD, GOOD, units=RETURN_UNITS, streams=RETURN_STREAMS)
    assert result.exit_code == 6 and result.stop == "agent_fallback"
    record = json.loads(result.path.read_text(encoding="utf-8"))
    assert any("hold no tear" in p for p in record["problems"])


def test_a_tear_names_only_a_stream_of_the_folded_record(tmp_path):
    bad = with_(GOOD, tears=[*GOOD["tears"], {"stream_id": "S55", "reason": "the return"}])
    seam = return_seam(fold_away("S55"))
    folder, fake, result = run(tmp_path, bad, GOOD, units=RETURN_UNITS, streams=RETURN_STREAMS, seam=seam)
    assert result.exit_code == 0 and result.outcome.tries == 2
    assert "S55" in fake.calls[1]["user_prompt"]  # the refused tear is named in the next try


def test_a_return_that_the_fold_does_not_fold_is_a_named_stop_before_any_call(tmp_path):
    question = {"id": "q-made-up", "about": ["CO1", "S55"], "asked": "made up"}

    def reports(unit_view, topology, build, answers=None):
        stop = ba.FoldStop("drawn_boilup_return", "a made-up return the fold does not fold", (question,))
        return ba.Folded(unit_view=unit_view, topology=topology, build=build, stops=(stop,))

    folder, fake, result = run(tmp_path, GOOD, units=RETURN_UNITS, streams=RETURN_STREAMS, seam=return_seam(reports))
    assert result.exit_code == 6 and result.stop == "drawn_boilup_return" and fake.calls == []
    record = json.loads(result.path.read_text(encoding="utf-8"))
    assert (record["stop"], record["questions"]) == ("drawn_boilup_return", [question])
    assert record["call_id"] is None and record["inputs"]["unit_view_sha256"]
    assert not (folder / "basis" / result.run_id / "basis_block.json").exists()


def test_until_the_fold_is_built_each_return_found_stops_by_d0s_name(monkeypatch):
    # the fallback is forced (R36): in a build that holds B-S1's fold its module imports
    monkeypatch.setitem(sys.modules, ba.FOLD_MODULE, None)
    found = [SimpleNamespace(column="CO1", returned="S55", tee="TS1")]
    view, topo, build = {"units_unit_view": []}, {"units": {}}, object()
    d0 = SimpleNamespace(reflux_returns=lambda b: found if b is build else [])
    fold = ba.fold_from_spec_loop(d0)  # the module of the fold cannot be imported
    folded = fold(view, topo, build)
    assert folded.unit_view is view and folded.topology is topo and folded.build is build and folded.folded == ()
    (stop,) = folded.stops
    assert stop.name == ba.STOP_DRAWN_RETURN == "drawn_reflux_return"
    assert stop.questions[0]["id"] == "basis.drawn_reflux_return.CO1.S55" and "S55" in stop.message
    assert ba.fold_from_spec_loop(SimpleNamespace()) is None  # neither the fold nor the detection


def test_the_fold_functions_result_is_read_by_its_fields():
    # B-S1's FoldResult (its note, section H5): folds with `returned`; not_folded with `code`,
    # `reason`, `column`, `returned` and one `question`
    view, topo, build = {"units_unit_view": []}, {"units": {}}, object()
    as_dict = ba.folded_from(
        {"unit_view": view, "topology": topo, "build": build, "folds": [{"returned": "S55"}], "not_folded": []}
    )
    assert (as_dict.unit_view, as_dict.topology, as_dict.build) == (view, topo, build)
    assert as_dict.folded == ("S55",) and as_dict.stops == ()
    entry = SimpleNamespace(code="drawn_reflux_return", reason="unit_on_the_way", column="CO1", returned="S55",
                            question={"id": "q-made-up"})
    as_object = ba.folded_from(SimpleNamespace(unit_view=view, topology=topo, build=build, folds=(), not_folded=(entry,)))
    (stop,) = as_object.stops
    assert stop.name == "drawn_reflux_return" and stop.questions == ({"id": "q-made-up"},)
    assert "unit_on_the_way" in stop.message and "S55" in stop.message and "CO1" in stop.message


def test_the_seam_calls_b_s1s_fold_returns_with_the_user_sheet(monkeypatch):
    seen = {}
    view, topo, build = {"units_unit_view": []}, {"units": {}}, object()

    def fold_returns(unit_view, topology, b, *, sheet=None):
        seen["args"] = (unit_view, topology, b, sheet)
        return SimpleNamespace(unit_view=unit_view, topology=topology, build=b, folds=(), not_folded=())

    monkeypatch.setitem(sys.modules, ba.FOLD_MODULE, SimpleNamespace(fold_returns=fold_returns))
    fold = ba.fold_from_spec_loop(SimpleNamespace(), lambda answers: ("sheet of", answers["format"]))
    folded = fold(view, topo, build, {"format": "s2s-answers-1"})
    assert seen["args"] == (view, topo, build, ("sheet of", "s2s-answers-1"))
    assert folded.stops == () and folded.unit_view is view
    assert ba.FOLD_FUNCTION == "fold_returns"


def test_a_fold_that_finds_no_return_changes_nothing(tmp_path):
    def nothing(unit_view, topology, build, answers=None):
        return ba.Folded(unit_view=unit_view, topology=topology, build=build)

    seam = dataclasses.replace(standin_seam()[0], fold=nothing)
    _, _, with_fold = run(tmp_path / "with", GOOD, seam=seam)
    _, _, without = run(tmp_path / "without", GOOD)
    a, b = (json.loads(r.path.read_text(encoding="utf-8")) for r in (with_fold, without))
    assert (a["block"], a["required"], a["columns"], a["inputs"]) == (b["block"], b["required"], b["columns"], b["inputs"])


# -- every record of the stage says whether the fold ran (R42 (a); the advising session, 2 Dec, about 23:58)


def test_every_record_of_the_stage_says_whether_the_fold_ran_and_what_it_did(tmp_path):
    def nothing(unit_view, topology, build, answers=None):
        return ba.Folded(unit_view=unit_view, topology=topology, build=build, rule={"id": "made_up", "version": 3})

    def reports(unit_view, topology, build, answers=None):
        stop = ba.FoldStop("drawn_boilup_return", "a made-up return the fold does not fold", ({"id": "q"},))
        return ba.Folded(unit_view=unit_view, topology=topology, build=build, stops=(stop,))

    no_return = dataclasses.replace(standin_seam()[0], fold=nothing)
    _, _, found_none = run(tmp_path / "none", GOOD, seam=no_return)
    _, _, folded = run(tmp_path / "folded", GOOD, units=RETURN_UNITS, streams=RETURN_STREAMS, seam=return_seam(fold_away("S55")))
    _, _, stopped = run(tmp_path / "stopped", GOOD, units=RETURN_UNITS, streams=RETURN_STREAMS, seam=return_seam(reports))
    entries = [json.loads(r.path.read_text(encoding="utf-8"))["fold"] for r in (found_none, folded, stopped)]
    assert [r.exit_code for r in (found_none, folded, stopped)] == [0, 0, 6]
    assert entries[0] == {
        "ran": True, "rule": {"id": "made_up", "version": 3}, "returned": [], "stops": [], "result": "no return found"
    }
    assert entries[1] == {"ran": True, "rule": None, "returned": ["S55"], "stops": [], "result": "folded"}
    assert entries[2] == {"ran": True, "rule": None, "returned": [], "stops": ["drawn_boilup_return"], "result": "stopped"}
    # a stop before the call that is not the fold's carries the entry too
    units = [*UNITS, ("CO2", "Second Still", "distillation")]
    _, _, two_columns = run(tmp_path / "two", units=units, seam=standin_seam(units)[0])
    assert json.loads(two_columns.path.read_text(encoding="utf-8"))["fold"]["result"] == "not run"


def test_the_seam_passes_the_rule_of_b_s1s_fold_and_the_detection_names_its_own(monkeypatch):
    view, topo, build = {"units_unit_view": []}, {"units": {}}, object()

    def fold_returns(unit_view, topology, b, *, sheet=None):
        return SimpleNamespace(unit_view=unit_view, topology=topology, build=b, folds=(), not_folded=())

    module = SimpleNamespace(fold_returns=fold_returns, RULE={"id": "made_up_fold", "version": 7})
    monkeypatch.setitem(sys.modules, ba.FOLD_MODULE, module)
    assert ba.fold_from_spec_loop(SimpleNamespace())(view, topo, build).rule == {"id": "made_up_fold", "version": 7}
    monkeypatch.setitem(sys.modules, ba.FOLD_MODULE, None)
    detect = ba.fold_from_spec_loop(SimpleNamespace(reflux_returns=lambda b: []))
    assert detect(view, topo, build).rule == ba.DETECTION_RULE


# -- stage basis through load_seam() and B-S1's fold, on a neutral record (R36) ---------------
#
# The tests above give the stage a made-up fold. These two give it the chain's own seam,
# load_seam(), with B-S1's fold function, on a neutral record: a column Q1 whose distillate
# W2 runs into a tee Q2 that returns W4 to tray stage 1 beside an onward outlet W5. They run
# where B-S1's spec_loop and C-CB's case_basis are in the checkout (sprint/int-gen-1) and are
# skipped on this stream's own branch. The module is named here, not through ba.FOLD_MODULE,
# so that a misspelled FOLD_MODULE fails the first test instead of skipping it.

REAL_FOLD_MODULE = "sketch2sim.optim.spec_loop.reflux_fold"
NEUTRAL_SCRIPT = '''"""A neutral record of the fork's generated script (its helpers left out)."""
TYPES = {"distillation": ["distillation"], "teeop": ["teeop"]}
add_unit("Q1", "U1", TYPES["distillation"])
add_unit("Q2", "U2", TYPES["teeop"])
add_stream("W1", "N1")
add_stream("W2", "N2")
add_stream("W3", "N3")
add_stream("W4", "N4")
add_stream("W5", "N5")
connect("Q2", "W2", "tee_in")
connect("Q2", "W4", "tee_out")
connect("Q2", "W5", "tee_out")
connect_column_feed("Q1", "W1", stage=5)
connect_column_feed("Q1", "W4", stage=1)
connect_column_product("Q1", "W2", "distillate")
connect_column_product("Q1", "W3", "bottoms")
'''
NEUTRAL_UNITS = [("Q1", "U1"), ("Q2", "U2")]
NEUTRAL_STREAMS = [  # id, name, from unit, to unit, role in step 7
    ("W1", "N1", None, "Q1", "feed"),
    ("W2", "N2", "Q1", "Q2", "intermediate"),
    ("W3", "N3", "Q1", None, "product"),
    ("W4", "N4", "Q2", "Q1", "intermediate"),  # the drawn return to tray stage 1
    ("W5", "N5", "Q2", None, "product"),  # the tee's onward outlet
]
NEUTRAL_GOOD = {
    "package": {"name": "Peng-Robinson", "reason": "two light components"},
    "column": {"unit_id": "Q1", "stages": 20, "stages_basis": "theoretical", "feed_stage": 10, "reason": "about twice the minimum"},
    "add_species": [],
}
BOTTOMS_SCRIPT = '''"""A neutral record with a return from the column's bottoms (its helpers left out)."""
TYPES = {"distillation": ["distillation"], "teeop": ["teeop"]}
add_unit("Q1", "U1", TYPES["distillation"])
add_unit("Q2", "U2", TYPES["teeop"])
add_stream("W1", "N1")
add_stream("W2", "N2")
add_stream("W3", "N3")
add_stream("W4", "N4")
add_stream("W5", "N5")
connect("Q2", "W3", "tee_in")
connect("Q2", "W4", "tee_out")
connect("Q2", "W5", "tee_out")
connect_column_feed("Q1", "W1", stage=5)
connect_column_feed("Q1", "W4", stage=10)
connect_column_product("Q1", "W2", "distillate")
connect_column_product("Q1", "W3", "bottoms")
'''
BOTTOMS_STREAMS = [  # the bottoms W3 runs into the tee Q2, which returns W4 to the column
    ("W1", "N1", None, "Q1", "feed"),
    ("W2", "N2", "Q1", None, "product"),
    ("W3", "N3", "Q1", "Q2", "intermediate"),
    ("W4", "N4", "Q2", "Q1", "intermediate"),
    ("W5", "N5", "Q2", None, "product"),
]
ADDED_ON_THE_RETURN = {
    "id": "a1",
    "quantity": "temperature",
    "location": {"kind": "stream", "label": "N4", "role": "internal"},
    "value": 40.0,
}


def real_seam() -> ba.Seam:
    """The chain's seam, with B-S1's fold; skipped where the fold's module is absent."""
    pytest.importorskip(REAL_FOLD_MODULE, reason="B-S1's fold meets stage basis on sprint/int-gen-1")
    return ba.load_seam()


def neutral_run(tmp_path, added=(), *, script=NEUTRAL_SCRIPT, streams=NEUTRAL_STREAMS):
    """A neutral record in a run folder (the fork's script, step 7 and step 9 that agree
    with it, fork_input.json) and its answer sheet, with ``added`` under
    ``answers_to_questions``."""
    folder = tmp_path / "run"
    (folder / "fork" / "logs").mkdir(parents=True)
    (folder / "fork" / "outputs").mkdir(parents=True)
    (folder / ba.BUILD_SCRIPT).write_text(script, encoding="utf-8")
    view = {
        "units_unit_view": [
            {
                "unit_id": unit,
                "unit_name": name,
                "tags": [unit],
                "streams_in": [
                    {"id": s, "name": n, "role": r, "from_unit": f, "connect_point": "unknown"}
                    for s, n, f, t, r in streams
                    if t == unit
                ],
                "streams_out": [
                    {"id": s, "name": n, "role": r, "to_unit": t, "connect_point": "unknown"}
                    for s, n, f, t, r in streams
                    if f == unit
                ],
            }
            for unit, name in NEUTRAL_UNITS
        ]
    }
    topo = {
        "units": {
            unit: {
                "name": name,
                "feeds": [n for s, n, f, t, r in streams if t == unit],
                "products": [n for s, n, f, t, r in streams if f == unit],
            }
            for unit, name in NEUTRAL_UNITS
        },
        "failed": [],
        "notes": [],
        "energy": [],
    }
    (folder / ba.UNIT_VIEW).write_text(json.dumps(view), encoding="utf-8")
    (folder / ba.TOPOLOGY).write_text(json.dumps(topo), encoding="utf-8")
    (folder / ba.FORK_INPUT).write_text(json.dumps({"format": "s2s-fork-input-1", "written_by": "stage"}), encoding="utf-8")
    feed = {"kind": "stream", "label": "N1", "role": "feed"}
    sheet = answers(
        case="neutral",
        components=[entry("a01", "component_name", "Comp-A"), entry("a02", "component_name", "Comp-B")],
        product={
            "stream": "N5",
            "component": "Comp-A",
            "purity": entry("a03", "purity", 0.9, {"kind": "stream", "label": "N5", "role": "product"}, basis="mole"),
        },
        values=[
            entry("a04", "flow", 100, feed),
            entry("a05", "composition", {"Comp-A": 0.5, "Comp-B": 0.5}, feed, basis="mole"),
        ],
        columns=[{"label": "U1", "stages": "not given", "feed_stage": "not given", "condenser_type": "not given"}],
        answers_to_questions=[{"question": f"q{i}", "answer": a} for i, a in enumerate(added)],
    )
    path = tmp_path / "answers.json"
    path.write_text(json.dumps(sheet), encoding="utf-8")
    return folder, path


def test_stage_basis_through_load_seam_folds_a_neutral_return_and_asks_no_tear(tmp_path):
    seam = real_seam()
    assert seam.fold is not None
    folder, sheet = neutral_run(tmp_path)
    assert ba.load_fork_record(folder, seam).folded == ("W4",)  # B-S1's fold took the return
    fake = ScriptedModel(NEUTRAL_GOOD)
    result = ba.run_basis(folder, sheet, ctx=AgentContext(log_dir=folder / "agents", call=fake), seam=seam)
    assert result.exit_code == 0, result
    (sent,) = fake.calls
    assert "tears" not in sent["json_schema"]["properties"]  # no tear is asked
    assert "tears: not asked; the graph has no cycle" in sent["user_prompt"]
    assert "W4" not in sent["user_prompt"] and "N4" not in sent["user_prompt"]
    written = json.loads(result.path.read_text(encoding="utf-8"))
    block = written["block"]
    assert block["tears"] == [] and block["substitute_units"] == []
    rule = pytest.importorskip(REAL_FOLD_MODULE).RULE
    assert written["fold"] == {"ran": True, "rule": dict(rule), "returned": ["W4"], "stops": [], "result": "folded"}


def test_stage_basis_through_load_seam_stops_on_an_added_answer_that_names_the_return(tmp_path):
    seam = real_seam()
    folder, sheet = neutral_run(tmp_path, added=[ADDED_ON_THE_RETURN])
    fake = ScriptedModel(NEUTRAL_GOOD)
    result = ba.run_basis(folder, sheet, ctx=AgentContext(log_dir=folder / "agents", call=fake), seam=seam)
    assert result.exit_code == 6 and result.stop == ba.STOP_DRAWN_RETURN and fake.calls == []
    record = json.loads(result.path.read_text(encoding="utf-8"))
    assert record["stop"] == ba.STOP_DRAWN_RETURN and "user_added_answer" in record["message"]
    (question,) = record["questions"]
    assert "W4" in json.dumps(question)  # the fold's own question, passed on
    assert not (folder / "basis" / result.run_id / "basis_block.json").exists()


def test_stage_basis_and_stage_d0_give_one_stop_name_for_a_neutral_bottoms_return(tmp_path):
    # R42 (b): one fold function in both stages is the rule, so one record stops both by one name
    seam = real_seam()
    from sketch2sim.optim.spec_loop import d0_driver
    from sketch2sim.optim.spec_loop.answers import AnswerSheet

    folder, sheet = neutral_run(tmp_path, script=BOTTOMS_SCRIPT, streams=BOTTOMS_STREAMS)
    fake = ScriptedModel(NEUTRAL_GOOD)
    result = ba.run_basis(folder, sheet, ctx=AgentContext(log_dir=folder / "agents", call=fake), seam=seam)
    assert result.exit_code == 6 and fake.calls == []
    build = d0_driver.read_fork_build(folder / ba.BUILD_SCRIPT)
    view = json.loads((folder / ba.UNIT_VIEW).read_text(encoding="utf-8"))
    topo = json.loads((folder / ba.TOPOLOGY).read_text(encoding="utf-8"))
    answers = AnswerSheet(path=sheet, sha256="", data=json.loads(sheet.read_text(encoding="utf-8")))
    with pytest.raises(d0_driver.D0DriverStop) as stopped:
        d0_driver.fork_fold(build, answers, view, topo)
    assert result.stop == stopped.value.code
    assert result.stop == pytest.importorskip(REAL_FOLD_MODULE).BOILUP_CODE  # the bottoms' own name


# -- D0's test of a column's feeds, before the paid call (amendment 28, 28.3, item 4) ----------
#
# Stage d0 stops on a column with other than one feed (`two_column_feeds`), and stage basis
# made its paid call before that stop. Now stage basis calls D0's own test on the folded build
# through the seam (B-S1's d0_driver function) and stops by D0's name and question before its
# call, as it stops on column_count. The first three tests give the stage a made-up test of the
# feeds; the last two give it the chain's seam and run where B-S1's function is in the checkout.

TWO_FEEDS = "two_column_feeds"
TWO_FEEDS_QUESTION = {  # made up, of the form of D0's question (d0_driver.d0_arguments)
    "id": "q_column_feeds_CO1",
    "about": "CO1",
    "asked": "which single stream feeds the column",
    "feeds": ["Feed", "Stream S55"],
}


def fold_to_a_new_build(returned):
    """``fold_away``, giving a new build object, so that a test can tell the folded build
    from the build as read."""
    fold = fold_away(returned)

    def new_build(unit_view, topology, build, answers=None):
        folded = fold(unit_view, topology, build, answers)
        return dataclasses.replace(folded, build=SimpleNamespace(**vars(build), folded=True))

    return new_build


def made_up_feeds_test(stop):
    """A made-up test of the feeds in place of D0's: it keeps each build that it is given and
    returns ``stop``."""
    seen = []

    def column_feeds(build):
        seen.append(build)
        return stop

    return column_feeds, seen


def test_a_column_with_two_feeds_stops_by_d0s_name_before_the_call(tmp_path):
    stop = ba.D0Stop(TWO_FEEDS, "the column 'CO1' has 2 feeds in the fork's build; D0 takes one", (TWO_FEEDS_QUESTION,))
    column_feeds, seen = made_up_feeds_test(stop)
    seam = dataclasses.replace(return_seam(fold_to_a_new_build("S55")), column_feeds=column_feeds)
    folder, fake, result = run(tmp_path, GOOD, units=RETURN_UNITS, streams=RETURN_STREAMS, seam=seam)
    assert result.exit_code == 6 and result.stop == TWO_FEEDS and result.outcome is None
    assert fake.calls == [] and not (folder / "agents" / "llm_calls.jsonl").exists()
    (build,) = seen
    assert build.folded  # D0's test is given the folded build
    record = json.loads(result.path.read_text(encoding="utf-8"))
    assert (record["stop"], record["questions"]) == (TWO_FEEDS, [TWO_FEEDS_QUESTION])
    assert "2 feeds" in record["message"] and record["fold"]["returned"] == ["S55"]
    assert not (folder / "basis" / result.run_id / "basis_block.json").exists()


def test_a_build_that_passes_d0s_test_of_the_feeds_goes_on_to_the_call(tmp_path):
    column_feeds, seen = made_up_feeds_test(None)
    seam = dataclasses.replace(return_seam(fold_to_a_new_build("S55")), column_feeds=column_feeds)
    folder, fake, result = run(tmp_path, GOOD, units=RETURN_UNITS, streams=RETURN_STREAMS, seam=seam)
    assert result.exit_code == 0, result
    assert len(fake.calls) == 1 and len(seen) == 1 and seen[0].folded


def test_the_seam_takes_d0s_own_test_of_the_feeds_and_gives_its_named_stop():
    class Stop(RuntimeError):  # as D0's D0DriverStop: a code, a text and the questions
        code = "stop"

        def __init__(self, message, questions=()):
            super().__init__(message)
            self.questions = [dict(q) for q in questions]

    class TwoFeeds(Stop):
        code = TWO_FEEDS

    given = []

    def check(build):
        given.append(build)
        if build == "two feeds":
            raise TwoFeeds("the column 'Q1' has 2 feeds in the fork's build; D0 takes one", [{"id": "q_column_feeds_Q1"}])

    d0 = SimpleNamespace(D0DriverStop=Stop, **{ba.COLUMN_FEEDS_FUNCTION: check})
    column_feeds = ba.column_feeds_from_d0(d0)
    assert column_feeds("one feed") is None
    stop = column_feeds("two feeds")
    assert (stop.name, stop.questions) == (TWO_FEEDS, ({"id": "q_column_feeds_Q1"},)) and "2 feeds" in stop.message
    assert given == ["one feed", "two feeds"]
    # a d0_driver without the function (a build before B-S1's change): no such test before the call
    assert ba.column_feeds_from_d0(SimpleNamespace(D0DriverStop=Stop)) is None

    def broken(build):
        raise KeyError("units")

    # any other error of D0's code is no named stop: it goes up (the stage's exit 8)
    with pytest.raises(KeyError):
        ba.column_feeds_from_d0(SimpleNamespace(D0DriverStop=Stop, **{ba.COLUMN_FEEDS_FUNCTION: broken}))("a build")


def real_seam_with_d0s_feeds_test() -> ba.Seam:
    """The chain's seam with D0's own test of the feeds; skipped where B-S1's d0_driver has no
    such function yet (B-S1's function meets stage basis on sprint/int-gen-1)."""
    seam = real_seam()
    if seam.column_feeds is None:
        pytest.skip(f"B-S1's d0_driver.{ba.COLUMN_FEEDS_FUNCTION} is not in this checkout")
    return seam


FORK_RECORDS = Path(__file__).with_name("fixtures") / "fork_records"
FORK_RECORD_FILES = {  # a file of the fixture: its place in a run folder
    "step7_unit_view.json": ba.UNIT_VIEW,
    "step9_topology.json": ba.TOPOLOGY,
    "hysys_combined_latest.py": ba.BUILD_SCRIPT,
}


@pytest.mark.parametrize("case", ["cs4_p1", "cs4_section"])
def test_the_fork_records_of_the_fixtures_pass_d0s_test_of_the_feeds(tmp_path, case):
    seam = real_seam_with_d0s_feeds_test()
    source = FORK_RECORDS / case
    if not source.is_dir():
        pytest.skip(f"no fixture {source} in this checkout")
    folder = tmp_path / "run"
    for name, place in FORK_RECORD_FILES.items():
        (folder / place).parent.mkdir(parents=True, exist_ok=True)
        (folder / place).write_bytes((source / name).read_bytes())
    record = ba.load_fork_record(folder, seam)
    assert seam.column_feeds(record.build) is None, (case, record.fold_stops)


def test_the_folded_return_passes_d0s_test_of_the_feeds_and_the_record_as_read_does_not(tmp_path):
    seam = real_seam_with_d0s_feeds_test()
    folder, sheet = neutral_run(tmp_path)
    record = ba.load_fork_record(folder, seam)
    assert record.folded == ("W4",) and seam.column_feeds(record.build) is None
    as_read = ba.load_fork_record(folder, dataclasses.replace(seam, fold=None))  # nothing folded
    stop = seam.column_feeds(as_read.build)
    assert stop is not None and stop.name == TWO_FEEDS  # D0's own name, from D0's own test


# -- refused once for each check of STRUCTURE.md 4.3, then accepted --------------------------


def refused_then_accepted(tmp_path, bad, expected):
    folder, fake, result = run(tmp_path, bad, GOOD)
    assert result.exit_code == 0
    assert result.outcome.tries == 2 and result.outcome.source == "llm"
    first = result.outcome.errors[0]
    assert any(expected in problem for problem in first), first
    assert expected in fake.calls[1]["user_prompt"]  # the problems go into the next try
    assert [line["outcome"] for line in log_lines(folder)] == ["rejected", "accepted"]
    return first


def test_refused_by_read_block(tmp_path):
    bad = with_(GOOD, tears=[GOOD["tears"][0], GOOD["tears"][0], GOOD["tears"][1]])
    refused_then_accepted(tmp_path, bad, "names a stream twice")


def test_refused_by_member_for(tmp_path):
    bad = with_(GOOD)
    bad["substitutions"][1]["to"] = ["pfreactorop", "pfreactorop"]
    refused_then_accepted(tmp_path, bad, "is not on D0's closed list")


def test_refused_by_check_tears(tmp_path):
    bad = with_(GOOD, tears=[GOOD["tears"][0]])
    refused_then_accepted(tmp_path, bad, "hold no tear; every cycle needs one")


def test_refused_by_resolve_package(tmp_path):
    bad = with_(GOOD, package={"name": "Package-Z", "reason": "a guess"})
    refused_then_accepted(tmp_path, bad, "'Package-Z' is not accepted")


def test_refused_when_required_would_change(tmp_path):
    bad = with_(GOOD, add_species=[{"name": "comp-a", "reason": "again"}])
    refused_then_accepted(tmp_path, bad, "'comp-a' is required already")


def test_refused_by_the_feed_stage_rule(tmp_path):
    bad = with_(GOOD, column={**GOOD["column"], "feed_stage": 25})
    refused_then_accepted(tmp_path, bad, "the feed stage 25 must lie between 1 and the 20 stages")


def test_refused_by_the_stage_range(tmp_path):
    bad = with_(GOOD, column={**GOOD["column"], "stages": 100, "feed_stage": 50})
    refused_then_accepted(tmp_path, bad, "100 stages lie outside the range 5 to 60")


def test_refused_for_a_wrong_from_type_and_a_missing_unit(tmp_path):
    bad = with_(GOOD)
    bad["substitutions"] = [dict(GOOD["substitutions"][0], **{"from": "heaterop"})]
    first = refused_then_accepted(tmp_path, bad, "'from' must be the unit's HYSYS type")
    assert any("no entry for ['RX1']" in p for p in first)


def test_refused_for_streams_that_are_not_the_reactors(tmp_path):
    bad = with_(GOOD)
    bad["substitutions"][1]["streams"] = {"feed": "S3", "cold_shot": "Q1", "product": "S3"}
    refused_then_accepted(tmp_path, bad, "must be the unit's one outlet")


def test_refused_for_a_tear_that_d0_would_refuse(tmp_path):
    into_reactor = with_(GOOD, tears=[{"stream_id": "S3", "reason": "cuts both"}])
    refused_then_accepted(tmp_path, into_reactor, "which the member 'conversion_reactor_as_two_beds' replaces")


def test_a_tear_into_the_column_is_refused_and_one_into_a_drum_is_not():
    record = SimpleNamespace(graph=completion.ir_graph(unit_view()), types={u: t for u, _, t in UNITS})
    assert ba.tear_problems(record, "S7", {}) and "onto the feeds" in ba.tear_problems(record, "S7", {})[0]
    assert ba.tear_problems(record, "S5", {}) == []  # a flash drum's feeds take a Recycle
    assert ba.tear_problems(record, "S4", {}) == []  # a cooler's single inlet


# -- a tear is a recycle stream: the ranking (amendment 75, 75.2; the message of about 06:46) ----


def record_and_cycles(units, streams, roles=()):
    """A record of the graph, with a build whose connect calls give the roles ``roles``
    (unit, stream, role); none by default, so a unit with two sides has no side given."""
    graph = completion.ir_graph(unit_view(units, streams))
    build = SimpleNamespace(connections=list(roles))
    record = SimpleNamespace(graph=graph, types={u: t for u, _, t in units}, build=build)
    return record, tuple(completion.simple_cycles(graph))


TANK_UNITS = [("TK", "Storage", "tankop"), ("PU", "Feed Pump", "pumpop"), ("TS", "Splitter", "teeop")]
TANK_STREAMS = [  # a fresh feed fills the tank; the pump's tee returns part to the tank, the rest goes on
    ("F", "Fresh Liquid", None, "TK"),
    ("A", "Tank Out", "TK", "PU"),
    ("B", "Pumped", "PU", "TS"),
    ("RET", "Pump Return", "TS", "TK"),
    ("FWD", "Forward", "TS", None),
]


def test_a_tear_between_the_tank_and_its_pump_is_refused_and_the_pumps_return_accepted():
    record, cycles = record_and_cycles(TANK_UNITS, TANK_STREAMS)
    assert [set(c) for c in cycles] == [{"A", "B", "RET"}]
    problems, choices = ba.feed_check(record, ["A"], {}, cycles)
    assert choices == [] and len(problems) == 1
    assert (
        "the tear 'A' lies on the path from the fresh feed 'F' to the product 'FWD' through the units"
        " ['TK', 'PU', 'TS'], which passes no unit twice, and it cuts the fresh feed off from the units"
        " ['PU', 'TS']" in problems[0]
    )
    assert "a tear must be a recycle stream: on each cycle" in problems[0]
    assert f"Of the cycle 1 {list(cycles[0])} tear one of ['RET']" in problems[0]
    assert ba.feed_check(record, ["B"], {}, cycles)[0]  # B carries the fresh feed on as well
    assert ba.feed_check(record, ["RET"], {}, cycles) == ([], [])


def test_a_stream_into_a_replaced_unit_drops_out_of_the_ranking():
    record, cycles = record_and_cycles(TANK_UNITS, TANK_STREAMS)
    replaced = {"TK": SimpleNamespace(id="a_member")}  # RET now enters a unit that a member replaces
    problems = ba.feed_check(record, ["A"], replaced, cycles)[0]
    # A cuts the pump and the tee off; B cuts only the tee that it alone feeds, which counts in neither
    assert len(problems) == 1 and "tear one of ['B']" in problems[0]
    problems, choices = ba.feed_check(record, ["B"], replaced, cycles)
    assert problems == []
    assert [(c["what"], c["value"], c["source"]) for c in choices] == [("tear_waiver.B", ["F", "A", "B", "FWD"], "code")]
    # before the call the members are not chosen: the unit is still one that a member will replace
    assert ba.tear_problems(record, "RET", {"TK": None}) == [
        "the tear 'RET' enters 'TK', which a member of the closed list replaces; a tear must enter a unit that stays"
    ]


PLANNED_UNITS = [
    ("FH", "Furnace", "dynamicfiredheaterop"),
    ("PU", "Feed Pump", "pumpop"),
    ("TS", "Splitter", "teeop"),
    ("CO", "Still", "distillation"),
]
PLANNED_STREAMS = [  # the tank's layout with a fired heater for the tank and a column after the tee
    ("F", "Fresh A", None, "FH"),
    ("A", "Heated", "FH", "PU"),
    ("B", "Pumped", "PU", "TS"),
    ("RET", "Pump Return", "TS", "FH"),
    ("FWD", "Forward", "TS", "CO"),
    ("TOP", "Top Cut", "CO", None),
    ("BOT", "Bottom Cut", "CO", None),
]
PLANNED_ROLES = [("FH", "F", "fired_in"), ("FH", "RET", "fired_in"), ("FH", "A", "fired_out")]
HEATER = dict(GOOD["substitutions"][0], unit_id="FH")


def test_the_tear_check_counts_a_unit_replaced_though_its_substitution_is_refused(tmp_path):
    # the review of the five points, finding 3: after the answer the tears are ranked with every unit
    # that the prompt asks a member for, as the prompt's ranking is, even where that unit's entry is
    # refused; so the hint names B, which the prompt ranks first, and not the return into the fired
    # heater, RET, which no answer may tear (a fired heater that stays would take it)
    seam, _ = standin_seam(PLANNED_UNITS)
    read = seam.read_fork_build
    seam = dataclasses.replace(
        seam, read_fork_build=lambda path: SimpleNamespace(**{**vars(read(path)), "connections": PLANNED_ROLES})
    )
    good = with_(
        GOOD,
        substitutions=[HEATER],
        tears=[{"stream_id": "B", "reason": "the pump's outlet before the tee"}],
        column={**GOOD["column"], "unit_id": "CO"},
    )
    bad = with_(
        good,
        substitutions=[dict(HEATER, **{"from": "heaterop"})],
        tears=[{"stream_id": "A", "reason": "the heater's outlet"}],
    )
    folder, fake, result = run(
        tmp_path, bad, good, reactions=None, units=PLANNED_UNITS, streams=PLANNED_STREAMS, seam=seam
    )
    assert result.exit_code == 0 and result.outcome.tries == 2
    assert "\n   ranks first: B\n" in fake.calls[0]["user_prompt"]
    first = result.outcome.errors[0]
    assert any("'from' must be the unit's HYSYS type" in p for p in first)
    (line,) = [p for p in first if p.startswith("tears: the tear 'A'")]
    assert line.endswith("tear one of ['B']")


RECYCLE_UNITS = [
    ("MX", "Joiner", "mixerop"),
    ("HT", "Warmer", "heaterop"),
    ("SP", "Knockout", "flashtank"),
    ("TE", "Gas Splitter", "teeop"),
    ("CP", "Recycle Compressor", "compressor"),
]
RECYCLE_STREAMS = [  # the knockout's gas is split: a purge leaves, the rest is compressed back to the mixer
    ("F", "Fresh", None, "MX"),
    ("A", "Joined", "MX", "HT"),
    ("B", "Warm", "HT", "SP"),
    ("LIQ", "Liquid Product", "SP", None),
    ("GAS", "Knockout Gas", "SP", "TE"),
    ("PURGE", "Purge", "TE", None),
    ("REC", "Recycle Gas", "TE", "CP"),
    ("CR", "Compressed Recycle", "CP", "MX"),
]


def test_on_a_recycle_line_the_tear_after_the_compressor_ranks_first():
    record, cycles = record_and_cycles(RECYCLE_UNITS, RECYCLE_STREAMS)
    assert [set(c) for c in cycles] == [{"A", "B", "GAS", "REC", "CR"}]
    assert ba.feed_check(record, ["CR"], {}, cycles) == ([], [])  # the compressor runs on real gas
    problems = ba.feed_check(record, ["REC"], {}, cycles)[0]  # a recycle stream, but the compressor runs on the seed
    assert len(problems) == 1 and "the tear 'REC' cuts the fresh feed off from the units ['CP']" in problems[0]
    assert "tear one of ['CR']" in problems[0]
    problems = ba.feed_check(record, ["GAS"], {}, cycles)[0]
    assert len(problems) == 1 and "the tear 'GAS' lies on the path from the fresh feed 'F' to the product 'PURGE'" in problems[0]


TRAIN_UNITS = [
    ("T1", "Feed Tank", "tankop"),
    ("T2", "Feed Pump", "pumpop"),
    ("T3", "Preheater", "heaterop"),
    ("T4", "Trim Cooler", "coolerop"),
    ("T5", "Second Heater", "heaterop"),
    ("T6", "Let Down", "valveop"),
    ("MX", "Joiner", "mixerop"),
    ("RX", "Converter", "pfreactorop"),
    ("FL", "Flash", "flashtank"),
]
TRAIN_STREAMS = [  # feed one runs a train of six units into the mixer, where feed two joins; the flash returns to the train
    ("F1", "Feed One", None, "T1"),
    ("A1", "Tank Out", "T1", "T2"),
    ("A2", "Pumped", "T2", "T3"),
    ("A3", "Preheated", "T3", "T4"),
    ("A4", "Trimmed", "T4", "T5"),
    ("A5", "Heated", "T5", "T6"),
    ("FWD", "Train Out", "T6", "MX"),
    ("F2", "Feed Two", None, "MX"),
    ("M", "Mixed", "MX", "RX"),
    ("RXO", "Converted", "RX", "FL"),
    ("PROD", "Product", "FL", None),
    ("REC", "Recycle", "FL", "T1"),
]


def test_a_forward_stream_that_loses_fewer_links_than_the_recycle_is_still_refused():
    # by the links alone the stream into the mixer would rank first (feed one loses 3 units, while
    # the recycle takes feed two away from the 6 units of the train); it carries feed one forward
    record, cycles = record_and_cycles(TRAIN_UNITS, TRAIN_STREAMS)
    assert len(cycles) == 1
    assert ba.feed_check(record, ["REC"], {}, cycles) == ([], [])
    problems = ba.feed_check(record, ["FWD"], {}, cycles)[0]
    assert len(problems) == 1
    assert "the tear 'FWD' lies on the path from the fresh feed 'F1' to the product 'PROD'" in problems[0]
    assert "tear one of ['REC']" in problems[0]
    # without the first key (a walk stopped at its cap) the links would put FWD (0, 3) before REC
    # (0, 6) and refuse the true recycle: so a stopped walk ranks nothing and refuses no tear
    # (the advising session's message of about 08:00, point 2)
    for tear in ("REC", "FWD"):
        problems, choices = ba.feed_check(record, [tear], {}, cycles, cap=0)
        assert problems == [] and [c["what"] for c in choices] == ["tear_check.once_through"]


MAKEUP_UNITS = [
    ("MX", "Joiner", "mixerop"),
    ("RX", "Converter", "pfreactorop"),
    ("FL", "Flash", "flashtank"),
    ("TE", "Gas Splitter", "teeop"),
    ("MU", "Make-up Joiner", "mixerop"),
    ("CP", "Recycle Compressor", "compressor"),
]
MAKEUP_STREAMS = [  # the flash gas is split; the recycle part takes a make-up feed, then the compressor
    ("F", "Fresh", None, "MX"),
    ("M", "Mixed", "MX", "RX"),
    ("RXO", "Converted", "RX", "FL"),
    ("LIQ", "Liquid Product", "FL", None),
    ("GAS", "Flash Gas", "FL", "TE"),
    ("PURGE", "Purge", "TE", None),
    ("REC", "Recycle Gas", "TE", "MU"),
    ("MK", "Make-up Gas", None, "MU"),
    ("MUO", "Made-up Gas", "MU", "CP"),
    ("CR", "Compressed Recycle", "CP", "MX"),
]


def test_a_tear_on_a_recycle_line_lies_before_the_make_up_feed_joins():
    record, cycles = record_and_cycles(MAKEUP_UNITS, MAKEUP_STREAMS)
    assert len(cycles) == 1
    assert ba.feed_check(record, ["REC"], {}, cycles) == ([], [])
    for after in ("MUO", "CR"):  # after the make-up joins, the stream carries a fresh feed forward
        problems = ba.feed_check(record, [after], {}, cycles)[0]
        assert len(problems) == 1 and "lies on the path from the fresh feed 'MK'" in problems[0]
        assert "tear one of ['REC']" in problems[0]


SPLIT_UNITS = [
    ("M0", "Feed Joiner", "mixerop"),
    ("H", "Preheater", "heaterop"),
    ("M1", "Loop Joiner", "mixerop"),
    ("RX", "Converter", "heaterop"),
    ("FL", "Knockout", "flashtank"),
    ("CP", "Recycle Compressor", "compressor"),
    ("TE", "Return Splitter", "teeop"),
]
SPLIT_STREAMS = [  # the compressed recycle splits at a tee and returns both before and after the preheater
    ("F", "Fresh", None, "M0"),
    ("A", "Joined", "M0", "H"),
    ("B", "Preheated", "H", "M1"),
    ("C", "Loop Feed", "M1", "RX"),
    ("D", "Converted", "RX", "FL"),
    ("LIQ", "Liquid Product", "FL", None),
    ("GAS", "Knockout Gas", "FL", "CP"),
    ("L", "Compressed Gas", "CP", "TE"),
    ("L1", "Loop Return", "TE", "M1"),
    ("L2", "Feed Return", "TE", "M0"),
]


def test_a_recycle_that_splits_at_a_tee_takes_one_tear_before_the_tee():
    # the advising session's message of about 08:00, point 4 (R1): a tee that the torn stream alone
    # feeds computes nothing, so it counts neither as a unit cut off nor in the links lost; without
    # that, L would cut the tee off and rank after the two returns, and the answer would need both
    record, cycles = record_and_cycles(SPLIT_UNITS, SPLIT_STREAMS)
    assert [set(c) for c in cycles] == [{"A", "B", "C", "D", "GAS", "L", "L2"}, {"C", "D", "GAS", "L", "L1"}]
    assert ba.idle_tee(record, "L") == "TE" and ba.idle_tee(record, "GAS") is None
    ranking = ba.rank_tears(record, {}, cycles)
    assert ranking.allowed == (("L", "L2"), ("L", "L1"))
    assert ranking.ranks["L"].key == ranking.ranks["L1"].key == ranking.ranks["L2"].key == (False, 0, 0)
    assert ba.feed_check(record, ["L"], {}, cycles) == ([], [])  # one tear cuts both cycles
    assert ba.feed_check(record, ["L1", "L2"], {}, cycles) == ([], [])
    problems = ba.feed_check(record, ["GAS"], {}, cycles)[0]  # the tee after the compressor is not GAS's alone
    assert len(problems) == 1 and "the tear 'GAS' cuts the fresh feed off from the units ['CP', 'TE']" in problems[0]
    assert "tear one of ['L', 'L2']" in problems[0] and "tear one of ['L', 'L1']" in problems[0]


KEYS_UNITS = [
    ("M0", "Joiner", "mixerop"),
    ("T", "Splitter", "teeop"),
    ("U", "Warmer", "heaterop"),
    ("V", "Still", "distillation"),
    ("W", "Flash", "flashtank"),
]
KEYS_STREAMS = [  # a tee sends the joined feed to a warmer and around it to a still, which a second feed enters
    ("F1", "Feed One", None, "M0"),
    ("J", "Joined", "M0", "T"),
    ("X", "To Warmer", "T", "U"),
    ("BY", "Bypass", "T", "V"),
    ("DR", "Draw", "T", None),
    ("WU", "Warmed", "U", "V"),
    ("F2", "Feed Two", None, "V"),
    ("TV", "Still Top", "V", "W"),
    ("BT", "Still Bottom", "V", None),
    ("LQ", "Flash Liquid", "W", None),
    ("RT", "Flash Return", "W", "M0"),
]


def test_the_units_cut_off_rank_before_the_links_lost():
    # every stream that can take a Recycle lies on a once-through path; X cuts one unit off and
    # loses two links, RT cuts none off and loses three: the second key must come before the third
    record, cycles = record_and_cycles(KEYS_UNITS, KEYS_STREAMS)
    assert [set(c) for c in cycles] == [{"J", "X", "WU", "TV", "RT"}, {"J", "BY", "TV", "RT"}]
    ranking = ba.rank_tears(record, {}, cycles)
    assert {s: k.key for s, k in ranking.ranks.items()} == {
        "J": (True, 1, 4),
        "X": (True, 1, 2),
        "TV": (True, 1, 5),
        "RT": (True, 0, 3),
    }
    assert ranking.allowed == (("RT",), ("RT",))
    problems = ba.feed_check(record, ["X"], {}, cycles)[0]
    assert len(problems) == 1 and "tear one of ['RT']" in problems[0]
    assert (
        "the tear 'X' lies on the path from the fresh feed 'F1' to the product 'LQ' through the units"
        " ['M0', 'T', 'U', 'V', 'W'], which passes no unit twice, and it cuts the fresh feed off from"
        " the units ['U']; "
    ) in problems[0]
    problems, choices = ba.feed_check(record, ["RT"], {}, cycles)
    assert problems == []
    assert [(c["what"], c["value"]) for c in choices] == [("tear_waiver.RT", ["F2", "TV", "RT", "J", "DR"])]


EXCHANGER_UNITS = [("HX", "Feed Effluent Exchanger", "heatexop"), ("RX", "Converter", "heaterop")]
EXCHANGER_STREAMS = [  # the feed is warmed by the converter's effluent in one exchanger with two sides
    ("F", "Fresh", None, "HX"),
    ("A", "Warmed Feed", "HX", "RX"),
    ("B", "Hot Effluent", "RX", "HX"),
    ("P", "Cooled Product", "HX", None),
]


EXCHANGER_ROLES = [("HX", "F", "tube_in"), ("HX", "A", "tube_out"), ("HX", "B", "shell_in"), ("HX", "P", "shell_out")]
"""The build's roles at the exchanger: the feed runs through the tube side, the effluent through
the shell side."""


def test_layout_c_keeps_the_return_into_the_exchanger_with_its_sides_given_or_not():
    record, cycles = record_and_cycles(EXCHANGER_UNITS, EXCHANGER_STREAMS)
    assert [set(c) for c in cycles] == [{"A", "B"}]
    marks = ba.once_through(record.graph)
    assert "A" not in marks.paths and "B" not in marks.paths  # the IR joins the exchanger's two sides
    # no side given: the exchanger stays one node, as the IR joins it, and code records that
    sides = [("tear_check.sides", ["HX"], "code")]
    problems, choices = ba.feed_check(record, ["B"], {}, cycles)
    assert problems == [] and [(c["what"], c["value"], c["source"]) for c in choices] == sides
    problems = ba.feed_check(record, ["A"], {}, cycles)[0]
    assert len(problems) == 1 and (
        "the tear 'A' cuts the fresh feed off from the units ['RX'] (the build does not give the side of"
        " every stream of ['HX'], so a fresh feed's reach in these counts may cross from one side to the"
        " other there); "
    ) in problems[0]
    assert "tear one of ['B']" in problems[0]
    # the sides given (the advising session's message of about 08:00, point 5): the feed runs through
    # the tube side, the converter and the shell side to the product, a path that the IR hides
    record, cycles = record_and_cycles(EXCHANGER_UNITS, EXCHANGER_STREAMS, EXCHANGER_ROLES)
    assert ba.sides_of(record).order == ("HX (tube side)", "HX (shell side)", "RX")
    problems, choices = ba.feed_check(record, ["B"], {}, cycles)
    assert problems == []
    assert [(c["what"], c["value"]) for c in choices] == [
        ("tear_waiver.B", ["F", "A", "B", "P"]),
        ("tear_cuts_feed.B", ["HX (shell side)"]),
    ]
    problems = ba.feed_check(record, ["A"], {}, cycles)[0]
    assert len(problems) == 1 and "tear one of ['B']" in problems[0]
    assert (
        "the tear 'A' lies on the path from the fresh feed 'F' to the product 'P' through the units"
        " ['HX (tube side)', 'RX', 'HX (shell side)'], which passes no unit twice, and it cuts the fresh"
        " feed off from the units ['HX (shell side)', 'RX']"
    ) in problems[0]


INTERCHANGE_UNITS = [
    ("MX", "Joiner", "mixerop"),
    ("RX", "Converter", "heaterop"),
    ("FL", "Flash", "flashtank"),
    ("EX", "Interchanger", "heatexop"),
]
INTERCHANGE_STREAMS = [  # the recycle gas runs through one side of an exchanger, another feed through the other
    ("F", "Fresh", None, "MX"),
    ("M", "Mixed", "MX", "RX"),
    ("RXO", "Converted", "RX", "FL"),
    ("LIQ", "Liquid Product", "FL", None),
    ("GAS", "Flash Gas", "FL", "EX"),
    ("R", "Warm Return", "EX", "MX"),
    ("G", "Other Feed", None, "EX"),
    ("Q", "Other Product", "EX", None),
]
INTERCHANGE_ROLES = [("EX", "GAS", "tube_in"), ("EX", "R", "tube_out"), ("EX", "G", "shell_in"), ("EX", "Q", "shell_out")]


def test_an_exchanger_between_a_recycle_line_and_another_feed_is_split_by_its_sides():
    # with its sides given, the recycle line keeps to the tube side: the return into the mixer ranks
    # first, and the gas into the exchanger cuts the tube side off
    record, cycles = record_and_cycles(INTERCHANGE_UNITS, INTERCHANGE_STREAMS, INTERCHANGE_ROLES)
    assert [set(c) for c in cycles] == [{"M", "RXO", "GAS", "R"}]
    marks = ba.once_through(record.graph, sides=ba.sides_of(record))
    assert "GAS" not in marks.paths and "R" not in marks.paths and marks.paths["G"] == ("G", "Q")
    assert ba.feed_check(record, ["R"], {}, cycles) == ([], [])
    problems = ba.feed_check(record, ["GAS"], {}, cycles)[0]
    assert len(problems) == 1 and "tear one of ['R']" in problems[0]
    assert "the tear 'GAS' cuts the fresh feed off from the units ['EX (tube side)']" in problems[0]
    # with no side given the exchanger stays one node (the advising session's message received at
    # 08:45, the first of three, point 3): a path through it may cross its sides, so both loop
    # streams seem once-through, the other feed seems to reach the loop, and the gas line ranks
    # first by the links; every line that names such a path says that it may cross
    record, cycles = record_and_cycles(INTERCHANGE_UNITS, INTERCHANGE_STREAMS)
    problems, choices = ba.feed_check(record, ["R"], {}, cycles)
    assert len(problems) == 1 and "tear one of ['GAS']" in problems[0]
    assert (
        "the tear 'R' lies on the path from the fresh feed 'G' to the product 'LIQ' through the units"
        " ['EX', 'MX', 'RX', 'FL'], which passes no unit twice (the build does not give the side of every"
        " stream of ['EX'], so this path may cross from one side to the other there), and it cuts the"
        " fresh feed 'G' off from the units ['MX', 'RX', 'FL'], which then only another fresh feed"
        " reaches (the build does not give the side of every stream of ['EX'], so a fresh feed's reach in"
        " these counts may cross from one side to the other there); "
    ) in problems[0]
    assert [(c["what"], c["value"]) for c in choices] == [("tear_check.sides", ["EX"])]
    assert "does not give the side of every one of their streams" in choices[0]["reason"]
    problems, choices = ba.feed_check(record, ["GAS"], {}, cycles)
    assert problems == []
    assert [(c["what"], c["value"]) for c in choices] == [
        ("tear_check.sides", ["EX"]),
        ("tear_waiver.GAS", ["F", "M", "RXO", "GAS", "Q"]),
    ]
    assert choices[1]["reason"].endswith(
        "to the product 'Q' (the build does not give the side of every stream of ['EX'], so this path"
        " may cross from one side to the other there)"
    )


def test_a_stream_from_one_side_of_an_exchanger_into_its_other_side_has_a_side_at_each_end():
    # the roles are read by direction: a role that ends in _in gives the side of the end that enters
    units = [("HX", "Interchanger", "heatexop")]
    streams = [("F", "Fresh", None, "HX"), ("A", "Tube To Shell", "HX", "HX"), ("P", "Product", "HX", None)]
    roles = [("HX", "F", "tube_in"), ("HX", "A", "tube_out"), ("HX", "A", "shell_in"), ("HX", "P", "shell_out")]
    record, cycles = record_and_cycles(units, streams, roles)
    sides = ba.sides_of(record)
    assert (sides.out_of["A"], sides.into["A"]) == ("HX (tube side)", "HX (shell side)")
    assert ba.once_through(record.graph, sides=sides).paths["A"] == ("F", "A", "P")
    assert ba.fed_units(record.graph, sides=sides) == {"HX (tube side)", "HX (shell side)"}


def test_a_unit_with_two_sides_is_split_only_where_the_build_gives_the_side_of_every_stream():
    # the review of the five points, findings 6 and 7: with three roles of four the exchanger stays
    # one node and is recorded; one with a single inlet, a single outlet and no role is a plain node
    record, cycles = record_and_cycles(EXCHANGER_UNITS, EXCHANGER_STREAMS, EXCHANGER_ROLES[:3])
    sides = ba.sides_of(record)
    assert sides.unsided == {"HX"} and sides.order == ("HX", "RX")
    choices = ba.feed_check(record, ["B"], {}, cycles)[1]
    assert [(c["what"], c["value"]) for c in choices] == [("tear_check.sides", ["HX"])]
    units = [("HX", "Warmer", "heatexop")]
    record, _ = record_and_cycles(units, [("F", "Fresh", None, "HX"), ("P", "Product", "HX", None)])
    sides = ba.sides_of(record)
    assert sides.unsided == frozenset() and sides.order == ("HX",)
    assert ba.once_through(record.graph, sides=sides).paths["F"] == ("F", "P")


NO_STACK_STREAMS = [s for s in STREAMS if s[0] != "STACK"]
"""The stand-in without the fired heater's stack. Before the split by side, the stack gave the walk
a path from the quench Q1 through each loop's return, the blender and the heater out of the stack,
so every stream of both cycles lay on a once-through path. The build's roles (``FIRED_ROLES``,
which the stage's stand-in seam gives) put the stack on the heater's fuel side; with or without
it, S5 then lies on the path from F1 through the heater's process side to the bleed."""


def test_with_no_side_given_the_heater_stays_one_node_and_every_such_path_may_cross():
    # no side given for the heater: it stays one node, so the stack gives every stream of both
    # cycles a path that may cross from the process side to the fuel side; S2 cuts no unit off,
    # since FUEL still feeds the heater as one unit, but it takes F1 away from seven units and Q1
    # from the heater, while the two streams that rank first on cycle 1 take nothing away
    record, cycles = record_and_cycles(UNITS, STREAMS)
    problems, choices = ba.feed_check(record, ["S2"], {}, cycles)
    assert len(problems) == 1
    line = problems[0]
    assert line.startswith(
        "tears: the tear 'S2' lies on the path from the fresh feed 'F1' to the product 'STACK' through"
        " the units ['MX1', 'FH1'], which passes no unit twice (the build does not give the side of every"
        " stream of ['FH1'], so this path may cross from one side to the other there), and it cuts the"
        " fresh feed 'F1' off from the units ['FH1', 'RX1', 'CL1', 'SP1', 'TE1', 'CO1', 'PM1'], and the"
        " fresh feed 'Q1' off from the units ['FH1'], which then only another fresh feed reaches (the"
        " build does not give the side of every stream of ['FH1'], so a fresh feed's reach in these"
        " counts may cross from one side to the other there); " + ba.FEED_RULE
    )
    assert "tear one of ['S6', 'G9']" in line and "tear one of ['L8']" in line
    assert [(c["what"], c["value"]) for c in choices] == [("tear_check.sides", ["FH1"])]
    # the good answer's returns take a waiver, on a path that may cross the heater's sides
    problems, choices = ba.feed_check(record, ["G9", "L8"], {"FH1": None, "RX1": None}, cycles)
    assert problems == []
    assert [(c["what"], c["value"]) for c in choices] == [
        ("tear_check.sides", ["FH1"]),
        ("tear_waiver.G9", ["Q1", "S4", "S5", "S6", "G9", "S2", "STACK"]),
        ("tear_waiver.L8", ["Q1", "S4", "S5", "S7", "BOT", "L8", "S2", "STACK"]),
    ]
    assert all(c["reason"].endswith("so this path may cross from one side to the other there)") for c in choices[1:])


def test_with_the_sides_given_the_blend_into_the_heater_lies_on_a_once_through_path():
    roles = [("FH1", s, r) for s, r in FIRED_ROLES.items()]
    record, cycles = record_and_cycles(UNITS, STREAMS, roles)
    problems, choices = ba.feed_check(record, ["S2"], {}, cycles)
    assert len(problems) == 1 and choices == []
    assert (
        "the tear 'S2' lies on the path from the fresh feed 'F1' to the product 'BLEED' through the units"
        " ['MX1', 'FH1 (process side)', 'RX1', 'CL1', 'SP1', 'TE1'], which passes no unit twice, and it"
        " cuts the fresh feed off from the units ['FH1 (process side)']"
    ) in problems[0]
    assert "tear one of ['G9']" in problems[0] and "tear one of ['L8']" in problems[0]
    # the good answer's returns: no waiver, since no path from a fresh feed runs through them
    assert ba.feed_check(record, ["G9", "L8"], {"FH1": None, "RX1": None}, cycles) == ([], [])


def test_a_once_through_stream_on_two_cycles_is_refused_and_the_two_returns_accepted(tmp_path):
    bad = with_(GOOD, tears=[{"stream_id": "S5", "reason": "one stream on two cycles cuts both"}])
    folder, fake, result = run(tmp_path, bad, GOOD, streams=NO_STACK_STREAMS)
    assert result.exit_code == 0 and result.outcome.tries == 2
    line = next(p for p in result.outcome.errors[0] if "the tear 'S5'" in p)
    assert "the tear 'S5' lies on the path from the fresh feed 'F1' to the product" in line
    assert "tear one of ['G9']" in line and "tear one of ['L8']" in line
    block = json.loads(result.path.read_text(encoding="utf-8"))
    assert [t["stream_id"] for t in block["block"]["tears"]] == ["G9", "L8"]
    assert not [c for c in block["choices"] if c["what"].startswith(("tear_waiver.", "tear_cuts_feed."))]


EXCHANGE_UNITS = [("U1", "First Drum", "flashtank"), ("U2", "Second Drum", "flashtank")]
EXCHANGE_STREAMS = [  # two drums exchange streams; each has its own fresh feed and its own product
    ("F1", "Feed One", None, "U1"),
    ("F2", "Feed Two", None, "U2"),
    ("X12", "One To Two", "U1", "U2"),
    ("X21", "Two To One", "U2", "U1"),
    ("P1", "Product One", "U1", None),
    ("P2", "Product Two", "U2", None),
]


def test_a_cycle_whose_every_stream_is_once_through_ranks_them_and_records_the_tear():
    record, cycles = record_and_cycles(EXCHANGE_UNITS, EXCHANGE_STREAMS)
    assert [set(c) for c in cycles] == [{"X12", "X21"}]
    problems, choices = ba.feed_check(record, ["X21"], {}, cycles)
    assert problems == []
    assert [(c["what"], c["value"], c["source"], c["call_id"]) for c in choices] == [
        ("tear_waiver.X21", ["F2", "X21", "P1"], "code", None)
    ]
    assert "every stream of the cycle(s) [1] that can take a Recycle lies on a path" in choices[0]["reason"]
    assert "this tear ranks first among them" in choices[0]["reason"]


def test_a_walk_that_reaches_its_cap_refuses_no_tear_and_records_what_each_cuts_off():
    # the advising session's message of about 08:00, point 2: when capped the ranking only records
    record, cycles = record_and_cycles(TANK_UNITS, TANK_STREAMS)
    assert ba.once_through(record.graph).complete
    assert not ba.once_through(record.graph, cap=2).complete
    ranking = ba.rank_tears(record, {}, cycles, cap=2)
    assert not ranking.ranked and ranking.allowed == ranking.candidates == (("A", "B", "RET"),)
    problems, choices = ba.feed_check(record, ["A"], {}, cycles, cap=2)
    assert problems == []
    assert [(c["what"], c["value"], c["source"]) for c in choices] == [
        ("tear_check.once_through", "not completed", "code"),
        ("tear_cuts_feed.A", ["PU", "TS"], "code"),
    ]
    assert "stopped at its cap of 2 steps; the cycles are not ranked" in choices[0]["reason"]
    assert choices[1]["reason"].startswith("the cycles are not ranked (the walk stopped at its cap)")


def test_a_stage_whose_walk_reaches_its_cap_writes_the_block_and_records_it(tmp_path, monkeypatch):
    monkeypatch.setattr(ba, "WALK_CAP", 1)
    folder, fake, result = run(tmp_path, GOOD)
    assert result.exit_code == 0 and result.outcome.tries == 1
    prompt = fake.calls[0]["user_prompt"]
    assert "   not ranked (the walk that finds the paths from a fresh feed to a product stopped at its cap);" in prompt
    assert "can take a Recycle: S4, S5, S6, G9" in prompt and "ranks first:" not in prompt
    assert "each tear must be a stream of one of its cycles that can take a Recycle." in prompt
    block = json.loads(result.path.read_text(encoding="utf-8"))
    record = [c for c in block["choices"] if c["what"] == "tear_check.once_through"]
    assert [(c["value"], c["source"], c["call_id"]) for c in record] == [("not completed", "code", None)]
    assert not [c for c in block["choices"] if c["what"].startswith(("tear_waiver.", "tear_cuts_feed."))]


REFLUX_UNITS = [("CO", "Still", "distillation"), ("DR", "Reflux Drum", "flashtank"), ("PU", "Return Pump", "pumpop")]
REFLUX_STREAMS = [  # the drum refluxes into the column and pumps a second return into it, both onto column feeds
    ("F", "Fresh", None, "CO"),
    ("OVH", "Overhead", "CO", "DR"),
    ("DIST", "Distillate", "DR", None),
    ("REF", "Reflux", "DR", "CO"),
    ("BOT", "Bottoms", "CO", None),
    ("R2", "To Pump", "DR", "PU"),
    ("R3", "Pumped Return", "PU", "CO"),
]


def test_a_stream_that_takes_no_recycle_is_left_out_of_the_ranking():
    record, cycles = record_and_cycles(REFLUX_UNITS, REFLUX_STREAMS)
    reflux = next(i for i, c in enumerate(cycles) if set(c) == {"OVH", "REF"})
    assert ba.tear_problems(record, "REF", {})  # a column feed takes no Recycle
    problems, choices = ba.feed_check(record, ["OVH"], {}, cycles)
    assert problems == []  # REF lies on no once-through path, but it cannot be a tear
    assert [(c["what"], c["value"]) for c in choices] == [
        ("tear_waiver.OVH", ["F", "OVH", "DIST"]),
        ("tear_cuts_feed.OVH", ["DR", "PU"]),
    ]
    assert f"every stream of the cycle(s) [{reflux + 1}] that can take a Recycle lies on a path" in choices[0]["reason"]


BARE_UNITS = [("CO", "Still", "distillation"), ("FH", "Reboil Furnace", "dynamicfiredheaterop")]
BARE_STREAMS = [  # the column's bottoms run through a fired heater and back onto the column's feeds
    ("F", "Fresh", None, "CO"),
    ("TOP", "Top Cut", "CO", None),
    ("BOT", "Bottoms", "CO", "FH"),
    ("HOT", "Heated Return", "FH", "CO"),
]


def test_a_cycle_on_which_no_stream_can_take_a_recycle_is_a_named_stop_before_any_call(tmp_path):
    # the advising session's message of about 08:00, point 3 (N1): a member replaces the fired
    # heater, and the return goes onto the column's feeds, so no answer could tear the cycle
    folder, fake, result = run(tmp_path, GOOD, units=BARE_UNITS, streams=BARE_STREAMS)
    assert fake.calls == [] and result.outcome is None
    assert result.exit_code == 6 and result.stop == ba.STOP_NO_TEAR == "cycle_without_tear"
    record = json.loads(result.path.read_text(encoding="utf-8"))
    assert record["stop"] == "cycle_without_tear"
    assert record["message"] == (
        "no stream of the cycle 1 ['BOT', 'HOT'] can take a Recycle: the stream 'BOT' enters 'FH', which a"
        " member of the closed list replaces; a tear must enter a unit that stays; the stream 'HOT' enters"
        " 'CO' (distillation) through ['Feeds']: a Recycle's product goes onto a single inlet, or onto the"
        " feeds of a flashtank or mixerop or tankop"
    )
    (question,) = record["questions"]
    assert question["id"] == "basis.tears.cycle_1" and question["about"] == ["BOT", "HOT"]
    assert question["candidates"] == [] and question["quantity"] is None
    # no stream of the cycle can be a tear, so the question asks for a changed flowsheet
    assert question["asked"].startswith("a flowsheet in which a stream of this cycle can take a Recycle")
    assert question["asked"].endswith("a new reading of the drawing or a changed case")
    assert not (folder / "basis" / result.run_id / "basis_block.json").exists()


def test_the_instructions_put_the_recycle_stream_rule_before_the_fewest_tears():
    text = ba.INSTRUCTIONS.read_text(encoding="utf-8")
    tears = text[text.index("**Tears.**") : text.index("**The column.**")]
    assert tears.startswith(
        "**Tears.** A tear must be a recycle stream: a stream that no path from a fresh feed to a"
        " product uses without passing a unit twice."
    )
    assert "Never tear a stream that carries a fresh feed forward to the rest of the process." in tears
    assert tears.index("A tear must be a recycle stream") < tears.index(
        "Among recycle streams use as few tears as cut all cycles"
    )
    assert "code ranks first the recycle streams (all of them when the cycle has none)" in tears
    assert "takes away the fewest links between a fresh feed and a unit that it reaches" in tears
    assert tears.index("code ranks first") < tears.index(
        "each tear must rank first on one of its cycles, and this comes before the fewest tears"
    )
    assert "Where a cycle has no recycle stream, its tear is still the stream that ranks first" in tears
    assert "a tee that the tear alone feeds counts in neither" in tears
    assert (
        "In these paths and counts each side of an exchanger or of a fired heater is a unit of its own"
        " where code knows the side of each of its streams; where it does not, a path through the unit"
        " may cross from one side to the other."
    ) in tears
    # amendment 79.4, item 2, point (6): the page says what code takes
    assert (
        "through the feeds of a mixer, a two-phase separator or a tank (the types mixerop, flashtank and"
        " tankop); a column feed, a reactor feed, the feed of a three-phase separator"
    ) in tears
    assert {"mixerop", "flashtank", "tankop"} == set(ba.FEED_COLLECTION_TYPES)
    assert "The user prompt lists under each cycle the streams that rank first" in tears
    assert "where it says that a cycle is not ranked, any of its streams that can be a tear" in tears
    assert tears.rstrip().endswith(
        "Code records such a tear, and a tear that ranks first but leaves a unit without fresh feed,"
        " other than a tee that the tear alone feeds."
    )


def test_a_missing_reason_is_refused(tmp_path):
    bad = with_(GOOD, package={"name": "Package-X", "reason": " "})
    refused_then_accepted(tmp_path, bad, "package: give a reason in words")


# -- three refusals: the named stop ----------------------------------------------------------


def test_three_refusals_end_in_a_named_stop_with_questions(tmp_path):
    bad = with_(GOOD, tears=[GOOD["tears"][0]])
    folder, fake, result = run(tmp_path, bad, bad, bad)
    assert result.exit_code == 6 and result.stop == "agent_fallback"
    assert result.path == folder / "basis" / result.run_id / "questions.json"
    assert not (folder / "basis" / result.run_id / "basis_block.json").exists()
    record = json.loads(result.path.read_text(encoding="utf-8"))
    assert record["format"] == "b-s2-basis-questions-1"
    assert record["stage"] == "basis" and record["stop"] == "agent_fallback"
    assert record["fallback_reason"] == "rejected_3"
    assert record["call_id"] == result.outcome.call_id
    assert any("hold no tear" in p for p in record["problems"])
    assert [q["id"] for q in record["questions"]] == [
        "basis.package",
        "basis.substitution.FH1",
        "basis.substitution.RX1",
        "basis.tears",
        "basis.column.CO1.stages",
        "basis.column.CO1.feed_stage",
    ]
    assert record["inputs"]["answers_sha256"]
    (call,) = [r for r in read_records(folder / "agents") if r["agent"] == "basis"]
    assert call["source"] == "fallback" and call["fallback_reason"] == "rejected_3"
    assert call["value"] is None  # no fallback in code
    assert [line["outcome"] for line in log_lines(folder)] == ["rejected"] * 3


def test_the_basis_call_carries_its_wall_budget(tmp_path):
    folder, fake, result = run(tmp_path, GOOD)
    (call,) = [r for r in read_records(folder / "agents") if r["agent"] == "basis"]
    assert call["budget"] == {"budget_s": ba.BASIS_BUDGET_S, "stopped": False}
    # a try starts only when it can end inside the budget: the call ends inside the stage's
    # cap of 30 minutes (C-R's request 6), with time left to write questions.json
    assert 600.0 <= ba.BASIS_BUDGET_S < 30 * 60


def test_a_try_that_the_budget_cannot_hold_ends_in_the_named_stop(tmp_path, monkeypatch):
    from sketch2sim.optim.agents import _harness as h

    clock = iter([0.0, 1000.0, 1000.0, 1000.0])  # the start, then 1000 s when try 2 is weighed
    monkeypatch.setattr(h, "_clock", lambda: next(clock))
    bad = with_(GOOD, tears=[GOOD["tears"][0]])
    folder, fake, result = run(tmp_path, bad, GOOD)
    assert result.exit_code == 6 and result.stop == "agent_fallback" and len(fake.calls) == 1
    record = json.loads(result.path.read_text(encoding="utf-8"))
    assert record["fallback_reason"] == "deadline" and any("hold no tear" in p for p in record["problems"])
    (call,) = [r for r in read_records(folder / "agents") if r["agent"] == "basis"]
    assert call["budget"] == {"budget_s": ba.BASIS_BUDGET_S, "stopped": True}


def test_a_failed_model_call_is_a_named_stop_too(tmp_path):
    folder, fake, result = run(tmp_path, RuntimeError, RuntimeError, RuntimeError)
    assert result.exit_code == 6
    record = json.loads(result.path.read_text(encoding="utf-8"))
    assert record["fallback_reason"] == "llm_error"


# -- choices that the sheet makes are copied, not asked ----------------------------------------


def test_a_package_entry_of_the_sheet_is_copied_and_not_asked(tmp_path):
    sheet = answers(property_package=entry("a20", "property_package", "package-y"))
    answer = {k: v for k, v in GOOD.items() if k != "package"}
    folder, fake, result = run(tmp_path, answer, sheet=sheet)
    assert result.exit_code == 0
    schema = fake.calls[0]["json_schema"]
    assert "package" not in schema["properties"]
    assert "package: not asked; the sheet gives Package-Y." in fake.calls[0]["user_prompt"]
    block = json.loads(result.path.read_text(encoding="utf-8"))
    assert block["package"] == "Package-Y"
    package = block["choices"][0]
    assert package == {
        "what": "package",
        "value": "Package-Y",
        "reason": "given by the sheet (answers.json, entry a20)",
        "source": "answer",
        "call_id": None,
    }


def test_an_assisted_answer_is_copied_as_user_added(tmp_path):
    stages = entry("a30", "stage_count", 24, {"kind": "column", "label": "Still"})
    sheet = answers(answers_to_questions=[{"id": "basis.column.CO1.stages", "answer": stages}])
    answer = with_(GOOD, column={"unit_id": "CO1", "feed_stage": 11, "reason": "near the middle"})
    folder, fake, result = run(tmp_path, answer, sheet=sheet)
    assert result.exit_code == 0, result
    column_schema = fake.calls[0]["json_schema"]["properties"]["column"]
    assert set(column_schema["properties"]) == {"unit_id", "feed_stage", "reason"}
    block = json.loads(result.path.read_text(encoding="utf-8"))
    assert block["columns"]["CO1"]["stages_basis"] == "trays"
    assert (block["columns"]["CO1"]["hysys_stages"], block["columns"]["CO1"]["hysys_feed_stage"]) == (24, 11)
    by_what = {c["what"]: c for c in block["choices"]}
    assert by_what["column.CO1.stages"]["source"] == "user_added"
    assert by_what["column.CO1.stages"]["call_id"] is None
    assert by_what["column.CO1.feed_stage"]["source"] == "llm"


def test_a_column_that_the_sheet_gives_whole_is_not_asked(tmp_path):
    column = {
        "label": "Still",
        "stages": entry("a31", "stage_count", 22, {"kind": "column", "label": "Still"}),
        "feed_stage": entry("a32", "feed_stage", 9, {"kind": "column", "label": "Still"}),
        "condenser_type": "not given",
    }
    answer = {k: v for k, v in GOOD.items() if k != "column"}
    folder, fake, result = run(tmp_path, answer, sheet=answers(columns=[column]))
    assert result.exit_code == 0
    assert "column" not in fake.calls[0]["json_schema"]["properties"]
    block = json.loads(result.path.read_text(encoding="utf-8"))
    assert block["columns"]["CO1"]["stages"] == 22 and block["columns"]["CO1"]["hysys_stages"] == 22
    assert {c["source"] for c in block["choices"] if c["what"].startswith("column.")} == {"answer"}


@pytest.mark.parametrize(
    "stages, feed, match",
    [
        (0, "not given", "not a whole number from 1"),
        (20, 25, "feed stage 25 of the column 'CO1' lies above its 20 stages"),
        ("not given", 70, "feed stage 70 of the column 'CO1' lies above its 60 stages"),
    ],
)
def test_a_sheet_count_outside_the_rules_is_a_refused_input_before_any_call(tmp_path, stages, feed, match):
    def given(value, id_):
        return value if value == "not given" else entry(id_, "stage_count", value, {"kind": "column", "label": "Still"})

    column = {"label": "Still", "stages": given(stages, "a31"), "feed_stage": given(feed, "a32")}
    folder = make_folder(tmp_path)
    a, r = write_sheet(tmp_path, answers(columns=[column]))
    fake = ScriptedModel()
    with pytest.raises(ba.BasisInputError, match=match):
        ba.run_basis(folder, a, r, ctx=AgentContext(log_dir=folder / "agents", call=fake), seam=standin_seam()[0])
    assert fake.calls == []


# -- the basis of a count that the sheet gives (hint 14.7.2; Haochen's word of 3 Dec, about 00:01,
# point 10; amendment 23): an entry may state "stage_basis"; without it the count is trays


def basis_sheet(stage_basis=None, *, feed=None, feed_basis=None):
    """A sheet whose column gives 24 stages, with ``stage_basis`` on that entry when given,
    and the feed stage ``feed`` (with ``feed_basis`` on its entry when given)."""
    more = {} if stage_basis is None else {"stage_basis": stage_basis}
    stages = entry("a31", "stage_count", 24, {"kind": "column", "label": "Still"}, **more)
    feed_entry: object = "not given"
    if feed is not None:
        extra = {} if feed_basis is None else {"stage_basis": feed_basis}
        feed_entry = entry("a32", "feed_stage", feed, {"kind": "column", "label": "Still"}, **extra)
    column = {"label": "Still", "stages": stages, "feed_stage": feed_entry, "condenser_type": "not given"}
    return answers(columns=[column])


FEED_ONLY = {"unit_id": "CO1", "feed_stage": 11, "reason": "near the middle"}


def test_a_sheet_count_with_the_theoretical_basis_gives_the_agent_that_basis(tmp_path):
    folder, fake, result = run(tmp_path, with_(GOOD, column=FEED_ONLY), sheet=basis_sheet("theoretical"))
    assert result.exit_code == 0, result
    prompt = fake.calls[0]["user_prompt"]
    assert "The sheet gives stages = 24 (theoretical stages); your stages_basis is then 'theoretical'." in prompt
    block = json.loads(result.path.read_text(encoding="utf-8"))
    column = block["columns"]["CO1"]
    assert column["stages_basis"] == "theoretical"
    assert (column["hysys_stages"], column["hysys_feed_stage"]) == (22, 10)  # converted by the seam
    choice = {c["what"]: c for c in block["choices"]}["column.CO1.stages_basis"]
    assert (choice["value"], choice["source"]) == ("theoretical", "answer")


def test_a_sheet_count_without_stage_basis_is_read_as_trays_as_before(tmp_path):
    for i, sheet in enumerate((basis_sheet(), basis_sheet("trays"))):
        folder, fake, result = run(tmp_path / str(i), with_(GOOD, column=FEED_ONLY), sheet=sheet)
        assert result.exit_code == 0, result
        prompt = fake.calls[0]["user_prompt"]
        assert "The sheet gives stages = 24 (the tray section's count); your stages_basis is then 'trays'." in prompt
        column = json.loads(result.path.read_text(encoding="utf-8"))["columns"]["CO1"]
        assert (column["stages_basis"], column["hysys_stages"], column["hysys_feed_stage"]) == ("trays", 24, 11)


def test_an_added_answer_states_its_own_basis(tmp_path):
    added = entry("a40", "stage_count", 24, {"kind": "column", "label": "Still"}, stage_basis="theoretical")
    sheet = answers(answers_to_questions=[{"id": "basis.column.CO1.stages", "answer": added}])
    folder, fake, result = run(tmp_path, with_(GOOD, column=FEED_ONLY), sheet=sheet)
    assert result.exit_code == 0, result
    column = json.loads(result.path.read_text(encoding="utf-8"))["columns"]["CO1"]
    assert (column["stages_basis"], column["hysys_stages"]) == ("theoretical", 22)


def test_a_feed_stage_of_the_sheet_fixes_the_basis_of_the_agents_count(tmp_path):
    feed = entry("a32", "feed_stage", 11, {"kind": "column", "label": "Still"}, stage_basis="theoretical")
    column = {"label": "Still", "stages": "not given", "feed_stage": feed, "condenser_type": "not given"}
    answer = with_(GOOD, column={"unit_id": "CO1", "stages": 24, "stages_basis": "theoretical", "reason": "twice the minimum"})
    folder, fake, result = run(tmp_path, answer, sheet=answers(columns=[column]))
    assert result.exit_code == 0, result
    column_schema = fake.calls[0]["json_schema"]["properties"]["column"]
    assert column_schema["properties"]["stages_basis"]["enum"] == ["theoretical"]
    written = json.loads(result.path.read_text(encoding="utf-8"))["columns"]["CO1"]
    assert (written["stages_basis"], written["hysys_stages"], written["hysys_feed_stage"]) == ("theoretical", 22, 10)


@pytest.mark.parametrize(
    "sheet, match",
    [
        (basis_sheet("equilibrium"), "states the stage_basis 'equilibrium'"),
        (basis_sheet("theoretical", feed=11, feed_basis="trays"), "one basis for both"),
    ],
    ids=["another value", "two bases"],
)
def test_a_stage_basis_that_cannot_stand_is_refused_before_the_call(tmp_path, sheet, match):
    folder = make_folder(tmp_path)
    a, r = write_sheet(tmp_path, sheet)
    fake = ScriptedModel()
    with pytest.raises(ba.BasisInputError, match=match):
        ba.run_basis(folder, a, r, ctx=AgentContext(log_dir=folder / "agents", call=fake), seam=standin_seam()[0])
    assert fake.calls == []


# -- R28 (the outside review; amendment 21A, 21A.6, items 18 and 24): a stage count that the
# sheet cannot take is a named stop with a question, not a refused input. Since amendment 199
# (199.1, item 2) a count that the user gives is refused only where its tray section holds
# fewer than 2 trays; test_agents_basis_limit23.py holds the rule's other tests


def stage_count_sheet(stages, added=None):
    """A sheet whose column gives ``stages`` (or "not given"), with the user's answer
    ``added`` to the question of the column's stage count (or none)."""
    given = stages if stages == "not given" else entry("a31", "stage_count", stages, {"kind": "column", "label": "Still"})
    column = {"label": "Still", "stages": given, "feed_stage": "not given", "condenser_type": "not given"}
    changes = {"columns": [column]}
    if added is not None:
        answer = entry("a40", "stage_count", added, {"kind": "column", "label": "Still"})
        changes["answers_to_questions"] = [{"id": "basis.column.CO1.stages", "answer": answer}]
    return answers(**changes)


@pytest.mark.parametrize(
    "stages, added, who, value",
    [
        (1, None, "the sheet's", 1),
        (1, 1, "the added answer's", 1),
        ("not given", 1, "the added answer's", 1),
    ],
)
def test_a_users_count_with_fewer_than_2_trays_is_a_named_stop_with_a_question_before_any_call(
    tmp_path, stages, added, who, value
):
    folder = make_folder(tmp_path)
    a, r = write_sheet(tmp_path, stage_count_sheet(stages, added))
    fake = ScriptedModel()
    result = ba.run_basis(folder, a, r, ctx=AgentContext(log_dir=folder / "agents", call=fake), seam=standin_seam()[0])
    assert fake.calls == []
    assert (result.exit_code, result.stop, result.outcome) == (6, "stage_range", None)
    assert result.path.name == "questions.json"
    assert not (result.path.parent / "basis_block.json").exists()
    stop = json.loads(result.path.read_text(encoding="utf-8"))
    assert (stop["stop"], stop["call_id"], stop["fallback_reason"]) == ("stage_range", None, None)
    assert (
        f"{who} {value} stages of the column 'CO1' (the tray section's count) give a tray section of 1 tray;"
        in stop["message"]
    )
    (question,) = stop["questions"]
    assert question["id"] == "basis.column.CO1.stages"
    assert (question["about"], question["quantity"]) == ("CO1", "stage_count")
    assert "at least 2 trays" in question["asked"] and "5 to 60" not in question["asked"]
    assert stop["inputs"]["answers_sha256"]


def test_an_answer_to_the_stop_replaces_the_sheets_count_that_the_stop_refuses(tmp_path):
    answer = with_(GOOD, column={"unit_id": "CO1", "feed_stage": 11, "reason": "near the middle"})
    folder, fake, result = run(tmp_path, answer, sheet=stage_count_sheet(1, added=24))
    assert result.exit_code == 0, result
    block = json.loads(result.path.read_text(encoding="utf-8"))
    assert (block["columns"]["CO1"]["stages"], block["columns"]["CO1"]["hysys_stages"]) == (24, 24)
    choice = {c["what"]: c for c in block["choices"]}["column.CO1.stages"]
    assert (choice["value"], choice["source"], choice["call_id"]) == (24, "user_added", None)
    assert "stage_range" in choice["reason"]


def test_a_sheet_count_inside_the_range_still_wins_over_an_added_answer(tmp_path):
    answer = with_(GOOD, column={"unit_id": "CO1", "feed_stage": 11, "reason": "near the middle"})
    folder, fake, result = run(tmp_path, answer, sheet=stage_count_sheet(30, added=24))
    assert result.exit_code == 0, result
    block = json.loads(result.path.read_text(encoding="utf-8"))
    assert block["columns"]["CO1"]["stages"] == 30
    assert {c["what"]: c for c in block["choices"]}["column.CO1.stages"]["source"] == "answer"


# -- R29 (the outside review; 21A.6, items 18 and 25): a unit typed by its ports


def test_the_forks_step7_holds_no_type_so_no_mark_of_a_unit_typed_by_its_ports():
    """The fork types a unit that its reader does not know by its ports, in step 6's build
    script (``instantiation_instructions_simple_v5.txt``, "Unknown equipment"). Step 7,
    which stage basis reads, keeps no type and no mark of how a type was chosen, even when
    the structure carries one: so stage basis has no mark to stop on. If step 7 ever keeps
    another field, this test fails, and B-S2 checks whether it marks such a unit."""
    extraction = {
        "units": [
            {"id": "U1", "name": "Odd Box", "tags": ["t"], "hysys_overrides": {"k": 1}, "type": "heater", "typed_by": "ports"}
        ],
        "feed_streams": [{"id": "S1", "name": "In", "to_unit": "U1"}],
        "product_streams": [{"id": "S2", "name": "Out", "from_unit": "U1"}],
    }
    view = build_unit_view_from_structure(extraction)
    assert set(view) == {"units_unit_view"}
    (unit,) = view["units_unit_view"]
    assert set(unit) == {"unit_id", "unit_name", "tags", "streams_in", "streams_out", "hysys_overrides"}


@pytest.mark.parametrize(
    "unit, type_",
    [("CO1", "absorber"), ("RX1", "kineticreactorop"), ("SP1", "tankop")],
    ids=["an absorber column", "a kinetic reactor", "a tank"],
)
def test_a_unit_outside_the_closed_lists_is_a_named_stop_before_any_call(tmp_path, unit, type_):
    units = [(u, n, type_ if u == unit else t) for u, n, t in UNITS]
    folder, fake, result = run(tmp_path, units=units, seam=standin_seam(units)[0])
    assert fake.calls == [] and result.outcome is None
    assert result.exit_code == 6 and result.stop == "unit_type"
    record = json.loads(result.path.read_text(encoding="utf-8"))
    assert record["stop"] == "unit_type" and unit in record["message"] and type_ in record["message"]
    (question,) = record["questions"]
    assert question["id"] == "basis.unit_type" and question["about"] == [unit]
    assert "dynamicfiredheaterop" in question["candidates"] and "distillation" in question["candidates"]


# -- column_count -------------------------------------------------------------------------------


@pytest.mark.parametrize(
    "units",
    [
        [(u, n, "flashtank" if u == "CO1" else t) for u, n, t in UNITS],
        [*UNITS, ("CO2", "Second Still", "distillation")],
    ],
    ids=["no column", "two columns"],
)
def test_column_count_is_a_named_stop_before_any_call(tmp_path, units):
    folder, fake, result = run(tmp_path, units=units, seam=standin_seam(units)[0])
    assert fake.calls == []
    assert result.exit_code == 6 and result.stop == "column_count" and result.outcome is None
    record = json.loads(result.path.read_text(encoding="utf-8"))
    assert record["stop"] == "column_count"
    assert record["questions"][0]["id"] == "basis.column_count"
    assert not (folder / "agents" / "llm_calls.jsonl").exists()


# -- reactor_form: a loop through the reactor, as an interstage cooler makes (amendment 22, 22.9, item 2)


# the chilled stream S5 goes back into the reactor RX1, whose second outlet S9 feeds the flash
INTERSTAGE_STREAMS = [s for s in STREAMS if s[0] != "S5"] + [
    ("S5", "Chilled", "CL1", "RX1"),
    ("S9", "Converted Out", "RX1", "SP1"),
]


def graph_record(units, streams):
    """A fork record of the made-up units and streams, for the functions that read only
    its graph and types."""
    graph = completion.ir_graph(unit_view(units, streams))
    return ba.ForkRecord(graph, {u: t for u, _, t in units}, {}, (), None, {})


def test_an_interstage_cooler_loop_is_a_named_stop_before_any_call(tmp_path):
    folder, fake, result = run(tmp_path, GOOD, streams=INTERSTAGE_STREAMS)
    assert fake.calls == [] and result.outcome is None
    assert result.exit_code == 6 and result.stop == "reactor_form"
    record = json.loads(result.path.read_text(encoding="utf-8"))
    assert record["stop"] == "reactor_form" and "RX1" in record["message"] and "['S4', 'S5']" in record["message"]
    (question,) = record["questions"]
    assert question["id"] == "basis.reactor_form.RX1" and question["about"] == "RX1"
    assert set(question["candidates"]) == {"conversion_reactor_as_two_beds", "conversion_reactor_as_pfr"}
    assert not (folder / "basis" / result.run_id / "basis_block.json").exists()


def test_a_loop_is_found_only_through_units_of_one_inlet_and_one_outlet():
    # the made-up case's own loops run through the flash and the tee (two outlets each)
    record = graph_record(UNITS, STREAMS)
    assert ba.reactor_loops(record) == {} and record.graph.streams["S5"].to_unit == "SP1"
    assert ba.reactor_loops(graph_record(UNITS, INTERSTAGE_STREAMS)) == {"RX1": ["S4", "S5"]}
    # a feed-effluent exchanger: the effluent leaves by one side, the feed enters by the other
    exchanger = [("RX1", "Converter", "conversionreactorop"), ("HX1", "Interchanger", "heatexop")]
    sides = [
        ("F1", "Cold Feed", None, "HX1"),
        ("H1", "Warm Feed", "HX1", "RX1"),
        ("E1", "Effluent", "RX1", "HX1"),
        ("E2", "Cooled Effluent", "HX1", None),
    ]
    assert ba.reactor_loops(graph_record(exchanger, sides)) == {}
    # the same loop through a cooler and a pump; and a reactor type that the closed list does not bed
    pumped = [("RX1", "Converter", "conversionreactorop"), ("CL1", "Chiller", "coolerop"), ("PM1", "Pump", "pumpop")]
    loop = [
        ("F1", "Feed", None, "RX1"),
        ("E1", "Effluent", "RX1", "CL1"),
        ("C1", "Cooled", "CL1", "PM1"),
        ("C2", "Pumped", "PM1", "RX1"),
        ("P1", "Product", "RX1", None),
    ]
    assert ba.reactor_loops(graph_record(pumped, loop)) == {"RX1": ["E1", "C1", "C2"]}
    other = [(u, n, "flashtank" if u == "RX1" else t) for u, n, t in pumped]
    assert ba.reactor_loops(graph_record(other, loop)) == {}
    assert ba.BED_FROM_TYPES == {"conversionreactorop"}


# -- inputs -------------------------------------------------------------------------------------


def test_without_fork_input_the_hash_is_null(tmp_path):
    folder, fake, result = run(tmp_path, GOOD, fork_input=False)
    block = json.loads(result.path.read_text(encoding="utf-8"))
    assert block["inputs"]["fork_input_sha256"] is None


def test_without_reactions_only_the_sheet_species_are_required(tmp_path):
    folder, fake, result = run(tmp_path, GOOD, reactions=None)
    block = json.loads(result.path.read_text(encoding="utf-8"))
    assert block["required"] == ["Comp-A", "Comp-B", "Comp-C", "Comp-D"]
    assert block["inputs"]["reactions_sha256"] is None
    assert "reactions.json: none" in fake.calls[0]["user_prompt"]


def test_a_unit_missing_from_the_build_script_is_a_refused_input(tmp_path):
    seam = standin_seam(UNITS[:-1])[0]
    with pytest.raises(ba.BasisInputError, match="holds no unit"):
        run(tmp_path, GOOD, seam=seam)


def test_a_malformed_reaction_is_a_refused_input(tmp_path):
    reactions = json.loads(json.dumps(REACTIONS))
    reactions["reactions"][0]["base_component"] = "Comp-C"
    with pytest.raises(ba.BasisInputError, match="reactions"):
        run(tmp_path, GOOD, reactions=reactions)


def test_sheet_for_prompt_removes_provenance_citations_notes_and_the_case_label():
    copy, removed = ba.sheet_for_prompt(REACTIONS)
    text = json.dumps(copy)
    assert "provenance" not in text and "Made-up Book" not in text and "standin" not in text
    assert "$.reactions[0].kinetics.note" in removed
    assert "$.limits[0].provenance" in removed
    assert {"$.case", "$.version"} <= set(removed)
    assert copy["reactions"][0]["kinetics"]["form"] == REACTIONS["reactions"][0]["kinetics"]["form"]
    assert copy["limits"][0]["location"] == {"kind": "unit", "label": "Converter"}  # a unit's label stays
    sheet, removed = ba.sheet_for_prompt(answers())
    assert "standin" not in json.dumps(sheet)  # nor in the places of kind case
    assert sheet["components"][0]["location"] == {"kind": "case"}
    assert ba.sheet_for_prompt({"label": "Top Cut", "rule": "defaults.csv row X", "value": "Comp-A"})[1] == []


@pytest.mark.parametrize(
    "text",
    ["see page 384", "Ch. 7 gives it", "Fig. 7.3", "Douglas 1988", "Smith and Jones, 2001", "Smith et al. 1999",
     "as Turton (2012)", "lit:Book, PDF p. 3", "Table 11.8", "4th ed. of the book"],
)
def test_a_book_citation_in_a_text_is_replaced(text):
    copy, removed = ba.sheet_for_prompt({"x": text})
    assert copy == {"x": ba.CITATION_TEXT} and removed == ["$.x"]


# -- the schema, the hint, the seam ----------------------------------------------------------


def test_every_schema_is_strict(tmp_path):
    folder = make_folder(tmp_path)
    seam = standin_seam()[0]
    record = ba.load_fork_record(folder, seam)
    copied = ba.Copied(None, None, None)
    for package in (True, False):
        for stages, feed in ((True, True), (True, False), (False, True), (False, False)):
            asks = ba.Asks(package, ("FH1", "RX1"), True, "CO1", stages, feed)
            plan = SimpleNamespace(asks=asks, record=record, copied=copied, cards=None)  # cards off
            assert strict_schema_problems(ba.answer_schema(plan)) == []


def test_the_stage_rule_is_a_hint_only_when_its_inputs_are_known():
    estimate = SimpleNamespace(n_stages=12, feed_stage=6)
    seam = standin_seam(default_stages=lambda **inputs: estimate)[0]
    known = {"alpha": 2.0, "x_distillate": 0.9, "x_bottoms": 0.1, "x_feed": 0.5}
    hint = ba.stage_hint(seam, known)
    assert "12 theoretical stages" in hint and "stage 6" in hint
    assert ba.stage_hint(seam, {k: v for k, v in known.items() if k != "alpha"}) is None
    assert ba.stage_hint(standin_seam()[0], known) is None


def test_load_seam_needs_the_code_of_b_s1_and_c_cb():
    try:
        import sketch2sim.optim.case_basis  # noqa: F401
        import sketch2sim.optim.spec_loop.d0_driver  # noqa: F401
    except ImportError:
        with pytest.raises(ba.SeamMissing, match="sprint/int-gen-1"):
            ba.load_seam()
    else:  # on sprint/int-gen-1
        seam = ba.load_seam()
        assert seam.package_list and seam.stage_range[0] <= seam.stage_range[1]


def test_the_agent_pin_has_the_three_new_agents():
    from sketch2sim.optim.agents._harness import AGENT_PIN

    assert {"basis", "builder", "reviewer"} <= set(AGENT_PIN)


# -- the command ----------------------------------------------------------------------------


def test_the_command_writes_the_block_and_returns_0(tmp_path, capsys):
    folder = make_folder(tmp_path, fork_input=False)
    a, r = write_sheet(tmp_path)
    code = ba.main(
        ["--run-folder", str(folder), "--answers", str(a), "--reactions", str(r)],
        seam=standin_seam()[0],
        call=ScriptedModel(GOOD),
    )
    assert code == 0
    out = capsys.readouterr().out
    assert "block written" in out and "bench only" in out
    assert len(list((folder / "basis").glob("*/basis_block.json"))) == 1


def test_the_command_refuses_a_missing_sheet_with_2(tmp_path):
    folder = make_folder(tmp_path)
    code = ba.main(["--run-folder", str(folder), "--answers", str(tmp_path / "none.json")], seam=standin_seam()[0])
    assert code == 2


def test_the_command_returns_6_on_column_count(tmp_path):
    units = [(u, n, "flashtank" if u == "CO1" else t) for u, n, t in UNITS]
    folder = make_folder(tmp_path, units)
    a, r = write_sheet(tmp_path)
    code = ba.main(["--run-folder", str(folder), "--answers", str(a)], seam=standin_seam(units)[0])
    assert code == 6


def test_the_command_returns_6_on_stage_range(tmp_path, capsys):
    folder = make_folder(tmp_path)
    a, r = write_sheet(tmp_path, stage_count_sheet(1))
    code = ba.main(["--run-folder", str(folder), "--answers", str(a)], seam=standin_seam()[0], call=ScriptedModel())
    assert code == 6
    assert "named stop stage_range" in capsys.readouterr().out


def test_the_command_returns_8_on_an_error_of_its_own(tmp_path):
    folder = make_folder(tmp_path)
    a, r = write_sheet(tmp_path)
    seam = standin_seam()[0]
    broken = ba.Seam(**{**seam.__dict__, "condenser_type": lambda *args: 1 / 0})
    code = ba.main(["--run-folder", str(folder), "--answers", str(a)], seam=broken, call=ScriptedModel())
    assert code == 8
