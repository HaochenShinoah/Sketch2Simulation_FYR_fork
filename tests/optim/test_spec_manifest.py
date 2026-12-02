"""The model of ``spec_manifest.json`` (``sketch2sim/optim/spec_manifest.py``; M1, part 1).

The renderings are the orchestrator's answers of 2026-11-28 (``orch_decisions_f_manifest.md``
in the round's notes folder). The tests use their own data and the hand-written cs4 file
(``tests/optim/fixtures/cs4_inputs/spec_manifest.json``). A test that imports another
session's module is a contract test, skipped only on ``ImportError``. No test starts or
needs HYSYS, and a test writes only under ``tmp_path``.
"""

from __future__ import annotations

import ast
import copy
import json
import math
import pickle
from pathlib import Path

import pytest

from sketch2sim.optim import spec_manifest as sm
from sketch2sim.optim import specification_exec as sx
from sketch2sim.optim.spec_manifest import SpecManifestError

ROOT = Path(__file__).resolve().parents[2]
FIXTURES = Path(__file__).resolve().parent / "fixtures"
CS4_FILE = FIXTURES / "cs4_inputs" / "spec_manifest.json"
CS4_IR = FIXTURES / "cs4"
FEEDS = ("S1", "S3")
ENERGY_UNITS = ("P-101A/B", "E-101", "H-101", "C-101A/B", "E-102", "E-103", "E-105")
NINE_IDS = {
    "H101_Tout": "tunable",
    "E102_Tout": "tunable",
    "H2_to_tol_fresh": "tunable",
    "R101_V1": "tunable",
    "R101_V2": "tunable",
    "T101_P": "tunable",
    "T101_rec": "tunable",
    "purge": "tunable",
    "T101_N": "structural",
}


def cs4_raw() -> dict:
    return sm.load_json(CS4_FILE)


def cs4() -> sm.Specification:
    return sm.read_specification(CS4_FILE)


def problems_of(call, *args, **kwargs) -> tuple[str, ...]:
    with pytest.raises(SpecManifestError) as caught:
        call(*args, **kwargs)
    return caught.value.problems


def small() -> dict:
    """A small manifest of this test's own: a feed, a heater, a two-bed reactor, a tee,
    a column and a recycle (any numbers: no source is claimed)."""
    value = {"value": 1.0, "unit": "kPa", "role": "fixed"}
    return {
        "name_map_source": "fork/logs/step9_topology.json",
        "streams": {
            "F": {
                "hysys_name": "Feed",
                "T": {"value": 20, "unit": "C", "role": "fixed"},
                "P": {"value": 100, "unit": "kPa", "role": "fixed"},
                "molar_flow": {"value": 10, "unit": "kgmole/h", "role": "fixed"},
                "composition": {"A": 0.5, "B": 0.5},
            },
            "X": {"hysys_name": "Middle"},
        },
        "units": {
            "H": {
                "hysys_name": "Heater",
                "type": "heaterop",
                "specs": {
                    "PressureDrop": dict(value),
                    "product_temperature": {
                        "value": 300,
                        "unit": "C",
                        "role": "tunable",
                        "variable_id": "H_T",
                    },
                },
                "energy_stream": {"hysys_name": "Q-H", "utility": "HP Steam"},
            },
            "R": {
                "reaction_set": "Set",
                "mode": "adiabatic",
                "beds": [
                    {
                        "hysys_name": f"Bed {i}",
                        "specs": {
                            "PressureDrop": dict(value),
                            "segments": {"value": 20, "role": "fixed"},
                            "diameter": {"value": 2, "unit": "m", "role": "fixed"},
                            "void_fraction": {"value": 1, "role": "fixed"},
                            "volume": {
                                "value": 5,
                                "unit": "m3",
                                "role": "tunable",
                                "variable_id": f"V{i}",
                            },
                        },
                    }
                    for i in (1, 2)
                ],
                "quench_mixer": {"hysys_name": "Mixer"},
            },
            "TEE": {
                "hysys_name": "Tee",
                "splits": [
                    {"to": "X", "fraction": 0.25},
                    {"to": "Y", "fraction": 0.75, "role": "fixed"},
                ],
            },
            "COL": {
                "hysys_name": "Column",
                "condenser_type": "partial",
                "pressures": {
                    "top": {"value": 200, "unit": "kPa", "role": "fixed"},
                    "bottom": {"value": 230, "unit": "kPa", "role": "derived:top+30"},
                },
                "stages": {"value": 10, "role": "structural", "variable_id": "N"},
                "feed_stage": {"value": 5, "role": "fixed"},
                "specs": [
                    {
                        "name": "Purity",
                        "type": "clmcompfracspec",
                        "component": "A",
                        "draw": "Top",
                        "goal": 0.9,
                        "active": True,
                        "role": "fixed",
                    },
                    {
                        "name": "Recovery",
                        "type": "clmcomprecoveryspec",
                        "component": "A",
                        "draw": "Top",
                        "goal": 0.95,
                        "active": True,
                        "role": "fixed",
                    },
                    {
                        "name": "Cond T",
                        "type": "clmtempspec",
                        "stage": "Condenser",
                        "goal": {"value": 40, "unit": "C"},
                        "active": True,
                        "role": "fixed",
                    },
                    {
                        "name": "Distillate Rate",
                        "type": "template",
                        "goal": {"value": 5, "unit": "kgmole/h"},
                        "active": False,
                        "role": "startup only: for the first convergence",
                    },
                ],
                "energy_streams": {
                    "condenser": {"hysys_name": "Q-C", "utility": "Cooling Water"},
                    "reboiler": {"hysys_name": "Q-R", "utility": "MP Steam"},
                },
            },
            "RC": {"type": "recycle", "tear_stream": "X", "max_iterations": 10},
        },
        "reaction_sets": {"Set": {"reactions": ["R1"], "fluid_package": "Basis-1"}},
        "dof_ledger": [{"unit_id": "COL", "needs": ["3 specs"], "status": "PROVIDED"}],
        "solve_order": ["feeds", "H", "R", "COL", "close:RC"],
    }


# -- the shape loads, and what the model refuses ---------------------------------------------


def test_the_cs4_file_loads_complete():
    spec = cs4()
    assert len(spec.streams) == 23
    assert len(spec.units) == 17
    assert isinstance(spec.units["R-101"], sm.Reactor)
    assert isinstance(spec.units["T-101"], sm.Column)
    assert isinstance(spec.units["TEE_FROM_C-101A/B"], sm.Tee)
    assert isinstance(spec.units["RCY-1"], sm.Recycle)
    assert isinstance(spec.units["E-101"], sm.PlainUnit)


def test_a_small_manifest_in_the_approved_shape_loads():
    spec = sm.parse_specification(small())
    assert sm.extensive_problems(spec, feeds=["F"]) == []
    sm.check_ready(spec)


@pytest.mark.parametrize(
    "place, extra",
    [
        (("streams", "F"), {"flow": 1}),
        (("streams", "F", "T"), {"sigma": 1}),
        (("units", "H"), {"duty": 1}),
        (("units", "R", "beds", 0), {"energy_stream": {"hysys_name": "Q"}}),
        (("units", "R"), {"energy_stream": {"hysys_name": "Q"}}),
        (("units", "COL", "specs", 0), {"tolerance": 1e-4}),
        (("units", "TEE", "splits", 0), {"basis": "molar"}),
        (("units", "RC"), {"sensitivity": 1}),
        (("dof_ledger", 0), {"owner": "C2"}),
        (("streams", "F"), {"note": "a stream holds no note"}),
        (("units", "H", "energy_stream"), {"note": "nor does an energy stream"}),
    ],
)
def test_an_unknown_slot_in_a_typed_part_is_refused(place, extra):
    data = small()
    target = data
    for key in place:
        target = target[key]
    target.update(extra)
    problems = problems_of(sm.parse_specification, data)
    assert any("Extra inputs are not permitted" in p for p in problems), problems


def test_an_unknown_top_level_key_is_refused():
    data = small()
    data["solve_plan"] = []
    assert (
        "not keys of MANIFEST_SCHEMAS.md section 2"
        in problems_of(sm.parse_specification, data)[0]
    )


def test_an_unknown_spec_key_is_refused_with_its_place():
    data = small()
    data["units"]["H"]["specs"]["duty"] = {"value": 1, "unit": "kW", "role": "fixed"}
    problems = problems_of(sm.parse_specification, data)
    assert any(p.startswith("units.H.specs.duty: is not a spec key") for p in problems)


@pytest.mark.parametrize("role", ["tunablee", "Fixed", "derived:", "startup only:", ""])
def test_an_unknown_role_is_refused(role):
    data = small()
    data["units"]["H"]["specs"]["PressureDrop"]["role"] = role
    assert problems_of(sm.parse_specification, data)


@pytest.mark.parametrize("role", ["tunable", "structural"])
def test_a_marked_value_without_a_variable_id_is_refused(role):
    data = small()
    data["units"]["H"]["specs"]["PressureDrop"]["role"] = role
    problems = problems_of(sm.parse_specification, data)
    assert any("names its variable_id" in p for p in problems), problems


def test_a_structural_stage_count_without_a_variable_id_is_refused():
    data = small()
    del data["units"]["COL"]["stages"]["variable_id"]
    assert any(
        "names its variable_id" in p for p in problems_of(sm.parse_specification, data)
    )


def test_a_fixed_value_names_no_variable_id():
    data = small()
    data["units"]["H"]["specs"]["PressureDrop"]["variable_id"] = "dP"
    assert any(
        "names no variable_id" in p for p in problems_of(sm.parse_specification, data)
    )


def test_the_startup_role_stands_only_on_an_inactive_column_specification():
    data = small()
    data["units"]["COL"]["specs"][3]["active"] = True
    data["units"]["COL"]["specs"][2]["active"] = False
    assert any(
        "refused on an active one" in p
        for p in problems_of(sm.parse_specification, data)
    )
    data = small()
    data["units"]["H"]["specs"]["PressureDrop"]["role"] = "startup only: no"
    assert any(
        "inactive column specification" in p
        for p in problems_of(sm.parse_specification, data)
    )


def test_the_examples_annotated_draw_and_startup_roles_are_accepted():
    # point 2a, parked for Haochen: the model does not refuse what section 2 shows
    data = small()
    data["units"]["COL"]["specs"][0]["draw"] = (
        "Top (bound through the column-internal copy, cf.MaterialStreams.Item)"
    )
    spec = sm.parse_specification(data)
    assert sm.purity_pin(spec).stream.startswith("Top (bound")


def test_a_null_is_refused_and_a_left_out_value_waits():
    data = small()
    data["units"]["H"]["specs"]["PressureDrop"]["value"] = None
    assert any(
        "never written as null" in p for p in problems_of(sm.parse_specification, data)
    )
    data = small()
    del data["units"]["H"]["specs"]["PressureDrop"]["value"]
    spec = sm.parse_specification(data)
    assert sm.waiting(spec) == [
        {"path": ["units", "H", "specs", "PressureDrop"], "what": "value"}
    ]


@pytest.mark.parametrize(
    "change, needle",
    [
        (
            lambda d: d["units"]["H"]["specs"]["PressureDrop"].update(unit="psi"),
            "table of units",
        ),
        (
            lambda d: d["units"]["H"]["specs"]["PressureDrop"].update(unit="C"),
            "unit of pressure",
        ),
        (
            lambda d: d["units"]["R"]["beds"][0]["specs"].pop("diameter"),
            "a bed holds diameter",
        ),
        (
            lambda d: d["units"]["R"]["beds"][0]["specs"]["segments"].update(value=2.5),
            "integer",
        ),
        (
            lambda d: d["units"]["R"]["beds"][0]["specs"]["void_fraction"].update(
                value=0
            ),
            "(0, 1]",
        ),
        (lambda d: d["units"]["R"].update(mode="isothermal"), "not built at M1"),
        (
            lambda d: d["units"]["R"].update(reaction_set="Other"),
            "not a key of reaction_sets",
        ),
        (lambda d: d["units"]["TEE"]["splits"][1].update(fraction=0.5), "sum to"),
        (lambda d: d["units"]["TEE"]["splits"][1].pop("role"), "at most one split"),
        (lambda d: d["streams"]["F"]["composition"].update(A=0.6), "sum to"),
        (lambda d: d["units"]["COL"].update(condenser_type="full"), "condenser_type"),
        (
            lambda d: d["units"]["COL"]["feed_stage"].update(value=11),
            "beyond the 10 stages",
        ),
        (lambda d: d["units"]["COL"]["specs"][2].update(active=False), "3 active"),
        (lambda d: d["units"]["COL"]["specs"][0].pop("draw"), "names its draw"),
        (
            lambda d: d["units"]["COL"]["specs"][0].update(type="clmfoo"),
            "is not one of",
        ),
        (lambda d: d["dof_ledger"][0].update(status="LATER"), "PROVIDED, MISSING"),
        (lambda d: d["dof_ledger"].append(dict(d["dof_ledger"][0])), "appears twice"),
        (lambda d: d["solve_order"].append("close:RC"), "closed 2 times"),
        (lambda d: d["solve_order"].append("close:H"), "names no recycle"),
        (
            lambda d: d["units"]["TEE"]["splits"][1].update(
                role="tunable", variable_id="V1"
            ),
            "marked twice",
        ),
    ],
)
def test_a_broken_slot_is_refused_with_a_message(change, needle):
    data = small()
    change(data)
    problems = problems_of(sm.parse_specification, data)
    assert any(needle in p for p in problems), problems


def test_the_schemas_section_2_example_is_accepted():
    # the log's section 2, row 9: the model refuses nothing the section's example shows
    # (its two placeholders of the fields code fills aside, which point 3 refuses)
    text = (ROOT / "docs" / "optimization" / "MANIFEST_SCHEMAS.md").read_text(
        encoding="utf-8"
    )
    section = text.split("\n## 2. ", 1)[1].split("\n## 3. ", 1)[0]
    example = json.loads(section.split("```json", 1)[1].split("```", 1)[0])
    assert example.pop("manifest_sha256").startswith("<")
    assert example.pop("component_order").startswith("<")
    block = example.pop("completion")
    manifest = sm.parse_manifest(sm.assemble(example, block))
    pin = sm.purity_pin(manifest)
    assert pin.stream.startswith("Benzene Product (bound") and pin.value == 0.995
    assert sm.closure_order(manifest) == ("RCY-1", "RCY-2")


def test_a_ledger_entry_off_the_irs_units_is_found_by_the_cross_checks():
    data = small()
    data["dof_ledger"][0]["unit_id"] = "NOPE"
    spec = sm.parse_specification(data)
    problems = sm.ir_problems(spec, streams={}, units={}, feeds=())
    assert "dof_ledger[0]: 'NOPE' is no IR unit" in problems


def test_the_error_lists_every_problem_and_pickles():
    data = small()
    data["units"]["H"]["specs"]["PressureDrop"]["unit"] = "psi"
    data["streams"]["F"]["T"]["role"] = "nope"
    error = pytest.raises(SpecManifestError, sm.parse_specification, data).value
    assert len(error.problems) >= 2
    assert pickle.loads(pickle.dumps(error)).problems == error.problems


# -- the list of extensive values and A2 ----------------------------------------------------


def test_the_list_of_extensive_values_holds_its_four_entries():
    assert sm.EXTENSIVE_LIST == (
        "feed_molar_flow",
        "bed_volume",
        "bed_diameter",
        "startup_goal",
    )


def test_the_cs4_beds_and_feeds_pass_the_list():
    assert sm.extensive_problems(cs4(), feeds=FEEDS) == []


def test_a_molar_flow_off_a_feed_is_refused():
    data = small()
    data["streams"]["X"]["molar_flow"] = {
        "value": 3,
        "unit": "kgmole/h",
        "role": "fixed",
    }
    problems = sm.extensive_problems(sm.parse_specification(data), feeds=["F"])
    assert problems == [
        "streams.X.molar_flow: kgmole/h is an extensive value off the list "
        "(feed_molar_flow, bed_volume, bed_diameter, startup_goal)"
    ]
    assert sm.extensive_problems(sm.parse_specification(data), feeds=["F", "X"]) == []


def test_an_active_rate_and_a_fixed_startup_rate_are_refused():
    data = small()
    rate = data["units"]["COL"]["specs"][3]
    rate.update(active=True, role="fixed")
    data["units"]["COL"]["specs"][2]["active"] = False  # keep 3 active
    problems = sm.extensive_problems(sm.parse_specification(data), feeds=["F"])
    assert any("units.COL.specs[3].goal: kgmole/h" in p for p in problems)
    data = small()
    data["units"]["COL"]["specs"][3]["role"] = "fixed"
    problems = sm.extensive_problems(sm.parse_specification(data), feeds=["F"])
    assert any("units.COL.specs[3].goal" in p for p in problems)


def test_a_tunable_diameter_is_refused():
    data = small()
    data["units"]["R"]["beds"][0]["specs"]["diameter"].update(
        role="tunable", variable_id="D"
    )
    problems = sm.extensive_problems(sm.parse_specification(data), feeds=["F"])
    assert problems == ["units.R.beds[0].specs.diameter: a bed's diameter is fixed"]


def test_a2_holds_on_the_cs4_beds_and_fails_on_a_tunable_pressure_drop():
    for bed in cs4().units["R-101"].beds:
        assert sm.role_word(bed.specs["PressureDrop"].role) == "fixed"
    data = small()
    data["units"]["R"]["beds"][1]["specs"]["PressureDrop"].update(
        role="tunable", variable_id="dP"
    )
    problems = sm.extensive_problems(sm.parse_specification(data), feeds=["F"])
    assert problems == [
        "units.R.beds[1].specs.PressureDrop: A2 wants a fixed pressure drop"
    ]


def test_a2_refuses_a_reactor_that_is_not_adiabatic_or_has_an_energy_stream():
    data = small()
    data["units"]["R"]["mode"] = "outlet temperature"
    assert any(
        "not built at M1" in p for p in problems_of(sm.parse_specification, data)
    )
    data = small()
    data["units"]["R"]["beds"][0]["specs"]["duty"] = {
        "value": 0,
        "unit": "kW",
        "role": "fixed",
    }
    assert any(
        "not a spec key of a bed" in p
        for p in problems_of(sm.parse_specification, data)
    )


def test_validate_raises_every_problem_and_needs_the_feeds():
    data = small()
    data["streams"]["X"]["molar_flow"] = {
        "value": 3,
        "unit": "kgmole/h",
        "role": "fixed",
    }
    spec = sm.parse_specification(data)
    assert len(problems_of(sm.validate, spec, feeds=["F"])) == 1
    with pytest.raises(TypeError):
        sm.extensive_problems(spec)  # feeds is a required argument
    assert problems_of(sm.extensive_problems, spec, feeds="F")


# -- the hash, assemble() and the opaque block ----------------------------------------------


def test_the_canonical_form_agrees_with_the_settings_hash():
    from sketch2sim.optim.settings import loader

    sample = {"b": [1, 2.5, "x"], "a": {"é": None, "z": True}}
    assert sm.canonical_json(sample) == loader.canonical_json(sample)


def test_the_hash_leaves_out_its_two_keys_and_hashes_prose():
    block = {"tears": [{"stream_id": "X", "recycle_unit": "RC"}]}
    manifest = sm.assemble(small(), block)
    digest = manifest["manifest_sha256"]
    assert digest == sm.manifest_sha256(manifest)
    payload = {k: v for k, v in manifest.items() if k not in sm.HASH_LEFT_OUT}
    import hashlib

    assert digest == hashlib.sha256(sm.canonical_json(payload)).hexdigest()
    with_order = dict(manifest, component_order=["A", "B"])
    assert sm.manifest_sha256(with_order) == digest
    noted = copy.deepcopy(manifest)
    noted["units"]["H"]["note"] = "a note"
    assert sm.manifest_sha256(noted) != digest


def test_assemble_keeps_the_block_opaque_and_its_inputs_unchanged():
    rest, block = small(), {"anything": [1, {"x": "y"}], "substitute_units": "not read"}
    rest_before, block_before = copy.deepcopy(rest), copy.deepcopy(block)
    manifest = sm.assemble(rest, block)
    assert rest == rest_before and block == block_before
    model = sm.parse_manifest(manifest)
    assert model.completion == block
    assert model.completion is not block
    manifest["completion"]["anything"].append("changed")
    assert block == block_before, "the result shares nothing with its inputs"


def test_a_stored_hash_that_differs_is_refused():
    manifest = sm.assemble(small(), {})
    manifest["units"]["H"]["note"] = "changed after the hash"
    assert any(
        "the stored hash is not the hash" in p
        for p in problems_of(sm.parse_manifest, manifest)
    )


def test_a_hand_written_part_holds_no_block_and_no_field_code_fills():
    for key, value in (
        ("completion", {}),
        ("manifest_sha256", "0" * 64),
        ("component_order", ["A"]),
    ):
        data = small()
        data[key] = value
        assert any(
            p.startswith(f"{key}:") for p in problems_of(sm.parse_specification, data)
        )


def test_the_whole_manifest_reader_refuses_the_cs4_file_naming_the_block():
    problems = problems_of(sm.read_manifest, CS4_FILE)
    assert problems[-1].startswith("completion: the manifest has no completion block")


def test_assemble_refuses_a_block_that_is_not_a_json_object():
    assert problems_of(sm.assemble, small(), ["not", "an", "object"])


def test_the_module_imports_no_other_sessions_module_and_not_hysys():
    tree = ast.parse(Path(sm.__file__).read_text(encoding="utf-8"))
    imported = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            imported |= {alias.name for alias in node.names}
        elif isinstance(node, ast.ImportFrom):
            imported.add(("." * node.level) + (node.module or ""))
    allowed = {
        "__future__",
        "copy",
        "hashlib",
        "json",
        "math",
        "re",
        "collections.abc",
        "dataclasses",
        "pathlib",
        "typing",
        "pydantic",
    }
    assert imported <= allowed, imported - allowed


@pytest.mark.parametrize(
    "text, needle",
    [
        ('{"a": NaN}', "NaN is not a JSON number"),
        ('{"a": 1, "a": 2}', "appears twice"),
        ('{"a": 1e400}', "too large for a float"),
        ('{"a": 1' + "0" * 400 + "}", "too large for a float"),
    ],
)
def test_the_strict_json_reader(tmp_path, text, needle):
    path = tmp_path / "file.json"
    path.write_text(text, encoding="utf-8")
    with pytest.raises(ValueError, match=needle):
        sm.load_json(path)
    assert any(needle in p for p in problems_of(sm.read_specification, path))


def test_the_reader_takes_a_byte_order_mark(tmp_path):
    path = tmp_path / "bom.json"
    path.write_text(json.dumps(small()), encoding="utf-8-sig")
    assert sm.read_specification(path) == sm.parse_specification(small())


def test_a_huge_integer_from_python_is_a_listed_problem():
    data = small()
    data["units"]["H"]["specs"]["PressureDrop"]["value"] = 10**400
    data["streams"]["F"]["composition"]["A"] = 10**400
    problems = problems_of(sm.parse_specification, data)
    assert problems == (
        "a specification is not plain JSON: streams.F.composition.A: must be a finite "
        "number that fits a float",
    )


# -- the cs4 file: the basis of decision 15 and its values -----------------------------------


def _at(raw, path):
    node = raw
    for key in path:
        node = node[key]
    return node


CS4_VALUES = {
    ("streams", "S1", "T"): (25.0, "C"),
    ("streams", "S1", "P"): (190.0, "kPa"),
    ("streams", "S1", "molar_flow"): (108.7, "kgmole/h"),
    ("streams", "S3", "T"): (25.0, "C"),
    ("streams", "S3", "P"): (2550.0, "kPa"),
    ("streams", "S3", "molar_flow"): (301.0, "kgmole/h"),
    ("units", "V-101", "specs", "VesselPressureDrop"): (0.0, "kPa"),
    ("units", "P-101A/B", "specs", "product_pressure"): (2580.0, "kPa"),
    ("units", "P-101A/B", "specs", "efficiency"): (75.0, "%"),
    ("units", "E-101", "specs", "PressureDrop"): (30.0, "kPa"),
    ("units", "E-101", "specs", "product_temperature"): (225.0, "C"),
    ("units", "H-101", "specs", "PressureDrop"): (20.0, "kPa"),
    ("units", "H-101", "specs", "product_temperature"): (600.0, "C"),
    ("units", "C-101A/B", "specs", "product_pressure"): (2550.0, "kPa"),
    ("units", "C-101A/B", "specs", "efficiency"): (75.0, "%"),
    ("units", "E-102", "specs", "PressureDrop"): (10.0, "kPa"),
    ("units", "E-102", "specs", "product_temperature"): (38.0, "C"),
    ("units", "V-102", "specs", "VesselPressureDrop"): (0.0, "kPa"),
    ("units", "V-103", "specs", "VesselPressureDrop"): (2110.0, "kPa"),
    ("units", "E-103", "specs", "PressureDrop"): (30.0, "kPa"),
    ("units", "E-103", "specs", "product_temperature"): (90.0, "C"),
    ("units", "E-105", "specs", "PressureDrop"): (20.0, "kPa"),
    ("units", "E-105", "specs", "product_temperature"): (38.0, "C"),
    ("units", "T-101", "pressures", "top"): (250.0, "kPa"),
    ("units", "T-101", "pressures", "bottom"): (280.0, "kPa"),
    ("units", "T-101", "stages"): (25, None),
    ("units", "T-101", "feed_stage"): (12, None),
}


@pytest.mark.parametrize("path, expected", sorted(CS4_VALUES.items()))
def test_the_cs4_file_holds_the_value_table(path, expected):
    slot = _at(cs4_raw(), path)
    assert (slot["value"], slot.get("unit")) == expected
    assert slot.get("source") or slot.get("provenance"), "every value has its source"


def test_the_cs4_beds_compositions_splits_and_goals():
    raw = cs4_raw()
    for bed in raw["units"]["R-101"]["beds"]:
        specs = bed["specs"]
        assert specs["PressureDrop"]["value"] == 50.0
        assert specs["segments"]["value"] == 20
        assert specs["diameter"] == {**specs["diameter"], "value": 2.3, "unit": "m"}
        assert specs["void_fraction"]["value"] == 1
        assert specs["volume"]["unit"] == "m3" and specs["volume"]["value"] > 0
    assert raw["streams"]["S1"]["composition"] == {"Toluene": 1.0}
    assert raw["streams"]["S3"]["composition"] == {
        "Hydrogen": 286 / 301,
        "Methane": 15 / 301,
    }
    tee = {s["to"]: s["fraction"] for s in raw["units"]["TEE_FROM_C-101A/B"]["splits"]}
    assert tee == {"S5": 0.9468430247067632, "S7": 0.05315697529323684}
    purge = {
        s["to"]: s["fraction"]
        for s in raw["units"]["TEE_FROM_V-102_OVERHEAD"]["splits"]
    }
    assert purge == {"S8": 0.728015988372093, "S16": 0.271984011627907}
    goals = {s["name"]: s["goal"] for s in raw["units"]["T-101"]["specs"]}
    assert goals == {
        "Benzene Purity": 0.995,
        "Benzene Recovery": 0.99,
        "Condenser Temperature": {"value": 80.0, "unit": "C"},
        "Ovhd Vap Rate": {"value": 1.0, "unit": "kgmole/h"},
        "Reflux Ratio": 2.0,
        "Distillate Rate": {"value": 105.6, "unit": "kgmole/h"},
    }
    condenser = raw["units"]["T-101"]["specs"][2]
    assert "cooling-water limit" in condenser["note"] and "W16.9" in condenser["source"]
    assert [
        u["max_iterations"] for k, u in raw["units"].items() if k.startswith("RCY")
    ] == [
        100,
        100,
    ]


def test_nothing_waits_in_the_cs4_file_and_the_volumes_name_the_record():
    spec = cs4()
    # the volumes: probe 16's record; the utilities: Turton's Figure 1.5 (Haochen)
    assert sm.waiting(spec) == []
    for bed in cs4_raw()["units"]["R-101"]["beds"]:
        assert (
            str(sx.ORACLE_RECORD_PATH.as_posix())
            in bed["specs"]["volume"]["provenance"]
        )
    assert "R-101" not in {e.unit_id for e in spec.dof_ledger}


def test_the_cs4_manifest_is_ready_and_refused_once_a_value_waits():
    sm.check_ready(cs4())
    data = cs4_raw()
    del data["units"]["R-101"]["beds"][1]["specs"]["volume"]["value"]
    problems = problems_of(sm.check_ready, sm.parse_specification(data))
    assert problems == ("units.R-101.beds[1].specs.volume: waits (value left out)",)


def test_a_missing_ledger_entry_keeps_a_manifest_from_hysys():
    data = small()
    data["dof_ledger"][0]["status"] = "MISSING"
    assert problems_of(sm.check_ready, sm.parse_specification(data)) == (
        "dof_ledger[0]: COL is MISSING",
    )


@pytest.mark.skipif(
    not (ROOT / sx.ORACLE_RECORD_PATH).exists(),
    reason="probe 16 has not written its oracle record yet",
)
def test_the_cs4_file_against_the_probe16_record():
    # Point 5: the cs4 file takes the two bed volumes from probe 16's record, and the
    # values the oracle was built on agree with the record's keys: max_iterations 100 on
    # RCY-1 and RCY-2; T-101's 25 stages, the feed at stage 12 and its pressures; V-103's
    # drop of 2110 kPa; each bed's 2.3 m, 20 segments, 50 kPa and void fraction 1, read
    # back; and the oracle's basis and package.
    record = json.loads((ROOT / sx.ORACLE_RECORD_PATH).read_text(encoding="utf-8"))
    raw = cs4_raw()
    beds = raw["units"]["R-101"]["beds"]
    assert [b["hysys_name"] for b in beds] == list(record["bed_volumes_m3"])
    for bed in beds:
        specs, read = bed["specs"], record["beds"][bed["hysys_name"]]
        assert specs["volume"]["value"] == record["bed_volumes_m3"][bed["hysys_name"]]
        assert specs["volume"]["value"] == read["V_m3"]
        assert (specs["diameter"]["value"], specs["diameter"]["unit"]) == (
            read["D_m"],
            "m",
        )
        assert specs["segments"]["value"] == read["segments"]
        assert (specs["PressureDrop"]["value"], specs["PressureDrop"]["unit"]) == (
            read["dP_kPa"],
            "kPa",
        )
        assert specs["void_fraction"]["value"] == read["void_fraction"]
    for unit in ("RCY-1", "RCY-2"):
        cap = record["caps_at_save"][f"{unit} MaximumIterationsValue"]
        assert raw["units"][unit]["max_iterations"] == cap == 100
        assert record["snapshot"]["recycles"][unit]["max"] == cap
    column, oracle = raw["units"]["T-101"], record["basis"]["T-101"]
    assert (
        column["stages"]["value"]
        == oracle["stages"]
        == record["snapshot"]["column"]["trays"]
    )
    assert column["feed_stage"]["value"] == oracle["feed_stage"]
    assert column["pressures"]["top"]["value"] == oracle["top_kPa"]
    assert column["pressures"]["bottom"]["value"] == oracle["bottom_kPa"]
    drop = raw["units"]["V-103"]["specs"]["VesselPressureDrop"]["value"]
    assert drop == record["basis"]["V-103"]["drop_kPa"]
    inputs = ROOT / "tests" / "optim" / "fixtures" / "cs4_inputs"
    basis = json.loads((inputs / "design_basis.json").read_text(encoding="utf-8"))
    assert record["basis"]["package"]["reads"] == basis["property_package"]["name"]


# -- the hand-overs on the cs4 file ---------------------------------------------------------


def test_the_pin_is_the_purity_specifications_draw():
    assert sm.purity_pin(cs4()) == ("Benzene Product", "Benzene", 0.995)


def test_no_pin_without_an_active_fixed_composition_specification():
    data = small()
    data["units"]["COL"]["specs"][0]["role"] = "tunable"
    data["units"]["COL"]["specs"][0]["variable_id"] = "purity"
    assert sm.purity_pin(sm.parse_specification(data)) is None


def test_the_marks_carry_the_nine_ids():
    records = sm.marks(cs4(), feeds=FEEDS)
    assert {r["variable_id"]: r["mark"] for r in records} == NINE_IDS
    assert all(tuple(r) == sm.MARK_FIELDS for r in records)
    by_id = {r["variable_id"]: r for r in records}
    assert by_id["H2_to_tol_fresh"]["list_entry"] == "feed_molar_flow"
    assert by_id["R101_V1"]["list_entry"] == "bed_volume"
    assert by_id["R101_V1"]["value"] == 31.038073392511983  # the oracle's
    assert by_id["R101_V1"]["extensive"]
    assert by_id["R101_V1"]["path"] == ["units", "R-101", "beds", 0, "specs", "volume"]
    assert by_id["T101_rec"]["path"] == ["units", "T-101", "specs", 1, "goal"]
    assert by_id["purge"]["path"] == [
        "units",
        "TEE_FROM_V-102_OVERHEAD",
        "splits",
        1,
        "fraction",
    ]
    assert by_id["T101_N"] == {**by_id["T101_N"], "value": 25, "extensive": False}
    assert all(r["list_entry"] is None for r in records if not r["extensive"])


def test_the_void_fractions_and_the_closure_order():
    assert sm.void_fractions(cs4()) == {"R-101": {"R-101 Bed 1": 1, "R-101 Bed 2": 1}}
    assert sm.closure_order(cs4()) == ("RCY-1", "RCY-2")


def test_the_void_fractions_pass_rate_basis_mismatch_on_the_cs4_basis():
    # contract test: session E's modules, skipped only when they cannot be imported
    try:
        from sketch2sim.optim import basis_check, design_basis
    except ImportError as error:
        pytest.skip(f"session E's modules cannot be imported: {error}")
    basis = design_basis.load_design_basis(
        FIXTURES / "cs4_inputs" / "design_basis.json"
    )
    kinetics = next(r.kinetics for r in basis.reactions if r.type == "kinetic")
    assert basis_check.rate_basis_mismatches(kinetics, sm.void_fractions(cs4())) == ()
    data = cs4_raw()
    data["units"]["R-101"]["beds"][1]["specs"]["void_fraction"]["value"] = 0.4
    fractions = sm.void_fractions(sm.parse_specification(data))
    assert basis_check.rate_basis_mismatches(kinetics, fractions) == ("R-101 Bed 2",)


UTILITIES = {
    "LP Steam": {"hysys_utility_tag": "LP Steam", "needs_tag": True},
    "MP Steam": {"hysys_utility_tag": "MP Steam", "needs_tag": True},
    "HP Steam": {"hysys_utility_tag": "HP Steam", "needs_tag": True},
    "Cooling Water": {"hysys_utility_tag": "Cooling Water", "needs_tag": True},
    "Refrigeration": {"hysys_utility_tag": "Refrigerant 1", "needs_tag": True},
    "Electricity": {"hysys_utility_tag": "Power", "needs_tag": False},
    "Fired Heat": {"hysys_utility_tag": "Fired Heat (1000)", "needs_tag": True},
}
"""The utilities table as the caller hands it: the template workbook's
``hysys_utility_tag`` column and the settings catalogue's ``needs_tag``
(``test_the_utilities_table_is_the_workbooks`` pins both)."""


def test_the_utilities_table_is_the_workbooks():
    try:
        from sketch2sim.optim.settings import loader
        from sketch2sim.optim.settings.catalogue import UTILITY_RULES
    except ImportError as error:  # pragma: no cover - the settings package is in place
        pytest.skip(f"the settings package is not in place: {error}")
    content = loader.read_workbook(loader.TEMPLATE_PATH)
    rows = {
        r.get("utility"): r.get("hysys_utility_tag")
        for r in content.wide["tbl_utilities"]
    }
    assert {u: row["hysys_utility_tag"] for u, row in UTILITIES.items()} == rows
    assert {u: row["needs_tag"] for u, row in UTILITIES.items()} == {
        name: rule.needs_tag for name, rule in UTILITY_RULES.items()
    }


def test_a_utility_tag_comes_from_the_table():
    assert sm.utility_tag("Fired Heat", UTILITIES) == ("Fired Heat (1000)", True)
    assert (
        sm.utility_tag("Cooling Water", UTILITIES).hysys_utility_tag == "Cooling Water"
    )
    # a utility that needs no tag hands on none, whatever its row holds
    assert sm.utility_tag("Electricity", UTILITIES) == (None, False)


@pytest.mark.parametrize(
    ("utilities", "utility", "message"),
    [
        (None, "HP Steam", "must map each utility to its row, not NoneType"),
        ([], "HP Steam", "must map each utility to its row, not list"),
        (UTILITIES, "Steam", "'Steam' is not a row of the utilities table"),
        ({"HP Steam": "HP Steam"}, "HP Steam", "row 'HP Steam' is no object"),
        ({"HP Steam": {"hysys_utility_tag": "HP Steam"}}, "HP Steam", "whether HYSYS"),
        (
            {"HP Steam": {"hysys_utility_tag": "HP Steam", "needs_tag": 1}},
            "HP Steam",
            "whether HYSYS",
        ),
        ({"HP Steam": {"needs_tag": True}}, "HP Steam", "needs a HYSYS tag"),
        (
            {"HP Steam": {"hysys_utility_tag": " ", "needs_tag": True}},
            "HP Steam",
            "needs a HYSYS tag",
        ),
        (
            {"HP Steam": {"hysys_utility_tag": 7, "needs_tag": True}},
            "HP Steam",
            "needs a HYSYS tag",
        ),
    ],
)
def test_a_utility_tag_is_refused_without_its_row(utilities, utility, message):
    (problem,) = problems_of(sm.utility_tag, utility, utilities)
    assert message in problem


def test_d0_needs_every_utility_and_gets_its_items():
    data = cs4_raw()
    del data["units"]["E-103"]["energy_stream"]["utility"]
    del data["units"]["E-103"]["energy_stream"]["provenance"]
    assert problems_of(
        sm.d0_arguments,
        sm.parse_specification(data),
        energy_units=ENERGY_UNITS,
        utilities=UTILITIES,
    ) == ("units.E-103.energy_stream: D0 needs its utility",)
    out = sm.d0_arguments(cs4(), energy_units=ENERGY_UNITS, utilities=UTILITIES)
    assert out["columns"] == {
        "T-101": {
            "specs": [
                {
                    "name": "Benzene Purity",
                    "type": "clmcompfracspec",
                    "component": "Benzene",
                    "draw": "Benzene Product",
                },
                {
                    "name": "Benzene Recovery",
                    "type": "clmcomprecoveryspec",
                    "component": "Benzene",
                    "draw": "Benzene Product",
                },
            ],
            "stages": 25,
            "feed_stage": 12,
        }
    }
    assert out["energy_streams"]["P-101A/B"] == {
        "utility": "Electricity",
        "hysys_utility_tag": None,
        "needs_tag": False,
        "hysys_name": "Q-P-101AB",
    }
    assert out["energy_streams"]["H-101"] == {
        "utility": "Fired Heat",
        "hysys_utility_tag": "Fired Heat (1000)",
        "needs_tag": True,
        "hysys_name": "Q-H-101",
    }
    assert {u: e["hysys_utility_tag"] for u, e in out["energy_streams"].items()} == {
        "P-101A/B": None,
        "E-101": "HP Steam",
        "H-101": "Fired Heat (1000)",
        "C-101A/B": None,
        "E-102": "Cooling Water",
        "E-103": "LP Steam",
        "E-105": "Cooling Water",
    }
    assert sorted(out["energy_streams"]) == sorted(ENERGY_UNITS)
    with pytest.raises(SpecManifestError):
        sm.d0_arguments(cs4(), energy_units=None, utilities=UTILITIES)


def test_d0_refuses_a_utilities_table_that_cannot_tag_a_unit():
    data = cs4_raw()
    data["units"]["E-103"]["energy_stream"]["utility"] = "MP Steam"  # test data only
    spec = sm.parse_specification(data)
    assert problems_of(
        sm.d0_arguments, spec, energy_units=ENERGY_UNITS, utilities=None
    ) == ("utilities must be the utilities table as a mapping, not NoneType",)
    table = {u: dict(row) for u, row in UTILITIES.items()}
    del table["Fired Heat"]["hysys_utility_tag"]
    del table["MP Steam"]
    assert problems_of(
        sm.d0_arguments, spec, energy_units=ENERGY_UNITS, utilities=table
    ) == (
        "units.E-103.energy_stream: the utility 'MP Steam' is not a row of the "
        "utilities table",
        "units.H-101.energy_stream: the utility 'Fired Heat' needs a HYSYS tag, and "
        "its row holds no 'hysys_utility_tag'",
    )


def test_the_cs4_utilities_are_names_of_the_workbook():
    from sketch2sim.optim.settings.catalogue import UTILITY_RULES

    for unit_id, unit in cs4().units.items():
        for _path, energy in sm._energy_streams(unit_id, unit):
            assert energy.utility is None or energy.utility in UTILITY_RULES


# -- the cross-checks over the IR and over the block ------------------------------------------


def _cs4_ir():
    """The post-completion ids and names of cs4, from the fork's IR (read as data)."""
    view = json.loads((CS4_IR / "step7_unit_view.json").read_text(encoding="utf-8"))
    step9 = json.loads((CS4_IR / "step9_topology.json").read_text(encoding="utf-8"))
    names9 = {n for u in step9["units"].values() for n in u["feeds"] + u["products"]}
    ir_names = {}
    for unit in view["units_unit_view"]:
        for s in unit["streams_in"] + unit["streams_out"]:
            ir_names[s["id"]] = s["name"]
    stream_names = {}
    for stream_id, name in ir_names.items():
        stream_names[stream_id] = name if name in names9 else stream_id
    removed = {"Fuel gas", "Air", "S_MIXER_TO_H-101_BURNER", "Flue gas"}
    streams = {k: v for k, v in stream_names.items() if k not in removed}
    units = {
        u: (None if u == "R-101" else data["name"])
        for u, data in step9["units"].items()
        if u != "MIXER_TO_H-101_BURNER"
    }
    by_name = {v: k for k, v in streams.items()}
    outlets = {
        u: [by_name[n] for n in step9["units"][u]["products"]]
        for u in ("TEE_FROM_C-101A/B", "TEE_FROM_V-102_OVERHEAD")
    }
    return streams, units, outlets


def test_the_cs4_file_passes_the_cross_checks_over_its_ir():
    streams, units, outlets = _cs4_ir()
    from sketch2sim.optim.settings.catalogue import UTILITY_RULES

    types = {
        "V-101": "tankop",
        "P-101A/B": "pumpop",
        "MIXER_TO_E-101": "mixerop",
        "E-101": "heaterop",
        "H-101": "heaterop",
        "C-101A/B": "compressor",
        "TEE_FROM_C-101A/B": "teeop",
        "E-102": "coolerop",
        "V-102": "flashtank",
        "TEE_FROM_V-102_OVERHEAD": "teeop",
        "V-103": "flashtank",
        "E-103": "heaterop",
        "T-101": "distillation",
        "E-105": "coolerop",
        "RCY-1": "recycle",
        "RCY-2": "recycle",
    }
    problems = sm.ir_problems(
        cs4(),
        streams=streams,
        units=units,
        feeds=FEEDS,
        recycles=("RCY-1", "RCY-2"),
        outlets=outlets,
        types=types,
        components=("Hydrogen", "Methane", "Benzene", "Toluene"),
        stream_names=streams.values(),
        utilities=UTILITY_RULES,
        reactions=("HDA",),
    )
    assert problems == []


def test_the_cross_checks_find_a_missing_entry_a_wrong_name_and_a_wrong_type():
    streams, units, outlets = _cs4_ir()
    data = cs4_raw()
    del data["streams"]["S17"]
    data["streams"]["S2"]["hysys_name"] = "Toluene feed"
    data["units"]["T-101"]["specs"][0]["draw"] = "Benzene Product (annotated)"
    problems = sm.ir_problems(
        sm.parse_specification(data),
        streams=streams,
        units=units,
        feeds=FEEDS,
        recycles=("RCY-1", "RCY-2"),
        outlets=outlets,
        types={"E-101": "pumpop", "V-103": "mixerop"},
        stream_names=streams.values(),
    )
    assert "streams.S17: the IR id has no entry" in problems
    assert any(p.startswith("streams.S2.hysys_name") for p in problems)
    assert any(p.startswith("units.T-101.specs[0].draw") for p in problems)
    assert "units.E-101.specs: a pumpop holds efficiency" in problems
    assert "units.V-103.specs.VesselPressureDrop: is no spec of a mixerop" in problems


def test_the_block_against_the_rest_over_plain_values():
    beds = {"R-101": ["R-101 Bed 1", "R-101 Quench Mixer", "R-101 Bed 2"]}
    tears = {"RCY-1": "S8", "RCY-2": "S11"}
    assert (
        sm.completion_problems(cs4(), beds=beds, tears=tears, energy_units=ENERGY_UNITS)
        == []
    )
    problems = sm.completion_problems(
        cs4(),
        beds={"R-101": ["R-101 Bed 1", "Mixer", "R-101 Bed 2"], "E-101": ["X"]},
        tears={"RCY-1": "S11", "RCY-2": "S8"},
        energy_units=[*ENERGY_UNITS[:-1], "V-101"],
    )
    assert problems == [
        "units.R-101: the objects ['R-101 Bed 1', 'R-101 Bed 2', 'R-101 Quench Mixer'] "
        "are not the block's ['Mixer', 'R-101 Bed 1', 'R-101 Bed 2']",
        "units.E-101: the block substitutes beds for no reactor",
        "units: the recycles {'RCY-1': 'S8', 'RCY-2': 'S11'} are not the block's tears "
        "{'RCY-1': 'S11', 'RCY-2': 'S8'}",
        "units.V-101.energy_stream: the block creates one",
        "units.E-105.energy_stream: the block creates none",
    ]
    assert sm.completion_problems(
        cs4(), beds={}, tears=tears, energy_units=ENERGY_UNITS
    ) == ["units.R-101: the block substitutes no beds for it"]
    with pytest.raises(SpecManifestError):
        sm.check_completion(cs4(), beds={}, tears=tears, energy_units=ENERGY_UNITS)


# session B's reader of the cs4 block (orch_decisions_b_stage2.md, point 10: it lives in
# completion_run.py); its function and file names are set once B's stage 2 hands back
B_READER = ("sketch2sim.optim.completion_run", "load_block")
B_CS4_BLOCK = FIXTURES / "cs4" / "cs4_completion.json"


def test_the_block_against_the_rest_through_session_bs_reader():
    # contract test, skipped only while B's module cannot be imported
    import importlib

    try:
        module = importlib.import_module(B_READER[0])
    except ImportError as error:
        pytest.skip(f"session B's reader is not built yet: {error}")
    # B2's reader returns a CompletionBlock whose properties are the plain values of
    # check_completion, and whose mapping() is the input of assemble()
    block = getattr(module, B_READER[1])(B_CS4_BLOCK)
    sm.check_completion(
        cs4(),
        beds=block.beds,
        tears=block.recycles,
        energy_units=block.energy_units,
    )
    manifest = sm.parse_manifest(sm.assemble(cs4_raw(), block.mapping()))
    assert manifest.completion == block.mapping()


# -- the named defaults ----------------------------------------------------------------------


def test_the_named_defaults_hold_their_decided_values():
    assert sm.ENERGY_STREAM_OPTIONAL == ("utility", "provenance", "confidence")
    assert sm.HYSYS_NAME_OPTIONAL == ("reactor", "recycle")
    assert set(sm.NEW_SPEC_KEYS) == {
        "product_pressure",
        "efficiency",
        "VesselPressureDrop",
    }
    assert set(sm.NEW_SPEC_KEYS) <= set(sm.SPEC_KEYS)
    assert sm.MODES == ("adiabatic",) and sm.SUM_TOLERANCE == 1e-9
    assert sm.HASH_LEFT_OUT == ("manifest_sha256", "component_order")
    assert sm.HASH_LEFT_OUT_EVERYWHERE == ()
    assert sx.ORACLE_RECORD_PATH.name == "probe16_cs4_oracle.json"


def test_overruling_a_default_is_one_change_of_its_constant(monkeypatch):
    data = small()
    spec = sm.parse_specification(data)
    monkeypatch.setattr(
        sm, "EXTENSIVE_LIST", ("feed_molar_flow", "bed_volume", "bed_diameter")
    )
    assert sm.extensive_problems(spec, feeds=["F"]) == [
        "units.COL.specs[3].goal: kgmole/h is an extensive value off the list "
        "(feed_molar_flow, bed_volume, bed_diameter)"
    ]
    monkeypatch.undo()
    monkeypatch.setattr(sm, "HYSYS_NAME_OPTIONAL", ("reactor",))
    assert any(
        "units.RC.hysys_name: a unit of kind recycle" in p
        for p in problems_of(sm.parse_specification, data)
    )
    monkeypatch.undo()
    monkeypatch.setattr(sm, "ENERGY_STREAM_OPTIONAL", ("provenance", "confidence"))
    data = small()
    del data["units"]["H"]["energy_stream"]["utility"]
    assert any(
        "units.H.energy_stream.utility: an energy stream holds it" in p
        for p in problems_of(sm.parse_specification, data)
    )
    monkeypatch.undo()
    block = {}
    one, two = small(), small()
    two["units"]["H"]["note"] = "a note"
    assert (
        sm.assemble(one, block)["manifest_sha256"]
        != sm.assemble(two, block)["manifest_sha256"]
    )
    monkeypatch.setattr(sm, "HASH_LEFT_OUT_EVERYWHERE", ("note",))
    assert (
        sm.assemble(one, block)["manifest_sha256"]
        == sm.assemble(two, block)["manifest_sha256"]
    )


# -- the cases the review of 2026-11-28 found untested -----------------------------------------


def test_a_whole_manifest_holds_its_hash():
    manifest = sm.assemble(small(), {})
    del manifest["manifest_sha256"]
    assert any("manifest_sha256" in p for p in problems_of(sm.parse_manifest, manifest))


def test_validate_takes_a_one_shot_iterable_of_feeds_like_a_list():
    data = small()
    del data["streams"]["F"]["composition"]
    spec = sm.parse_specification(data)
    ir = {"streams": {"F": "Feed", "X": "Middle"}, "units": {}, "recycles": ["RC"]}
    as_list = problems_of(sm.validate, spec, feeds=["F"], **ir)
    as_generator = problems_of(sm.validate, spec, feeds=(f for f in ["F"]), **ir)
    assert as_list == as_generator
    assert "streams.F.composition: a feed holds it" in as_list


def test_the_pin_rules():
    data = small()
    second = copy.deepcopy(data["units"]["COL"]["specs"][0])
    second["name"] = "Purity 2"
    data["units"]["COL"]["specs"][2]["active"] = False
    data["units"]["COL"]["specs"].append(second)
    assert any(
        "more than one active, fixed clmcompfracspec" in p
        for p in problems_of(sm.parse_specification, data)
    )
    data = small()
    data["units"]["COL2"] = copy.deepcopy(data["units"]["COL"])
    data["units"]["COL2"]["stages"]["variable_id"] = "N2"
    assert problems_of(sm.purity_pin, sm.parse_specification(data)) == (
        "more than one column holds a purity pin",
    )
    data = small()
    data["units"]["COL"]["specs"][0]["active"] = False
    data["units"]["COL"]["specs"][3].update(active=True, role="fixed")
    assert sm.purity_pin(sm.parse_specification(data)) is None


def _ir():
    return {
        "streams": {"F": "Feed", "X": "Middle", "Y": "Out"},
        "units": {"H": "Heater", "R": None, "TEE": "Tee", "COL": "Column"},
        "recycles": ["RC"],
        "outlets": {"TEE": ["X", "Y"]},
    }


def _small_with_y():
    data = small()
    data["streams"]["Y"] = {"hysys_name": "Out"}
    return data


@pytest.mark.parametrize(
    "change, extra, problem",
    [
        (lambda d: d["streams"].pop("X"), {}, "streams.X: the IR id has no entry"),
        (
            lambda d: d["streams"].update(Z={"hysys_name": "Z"}),
            {},
            "streams.Z: is no IR id that remains after completion",
        ),
        (
            lambda d: d["units"]["H"].update(hysys_name="Heat"),
            {},
            "units.H.hysys_name: 'Heat' is not step 9's 'Heater'",
        ),
        (
            lambda d: None,
            {"recycles": []},
            "units.RC: a recycle the caller does not name",
        ),
        (
            lambda d: d["units"]["RC"].update(tear_stream="Q"),
            {},
            "units.RC.tear_stream: 'Q' is not an IR stream",
        ),
        (
            lambda d: None,
            {"outlets": {"TEE": ["X", "Z"]}},
            "units.TEE.splits: go to ['X', 'Y'], not to the tee's outlets ['X', 'Z']",
        ),
        (
            lambda d: None,
            {"components": ["A"]},
            "streams.F.composition: 'B' is not a required component",
        ),
        (
            lambda d: None,
            {"components": ["B"]},
            "units.COL.specs[0].component: 'A' is not a required component",
        ),
        (
            lambda d: None,
            {"utilities": ["HP Steam", "MP Steam"]},
            "units.COL.energy_streams.condenser.utility: 'Cooling Water' is not a "
            "utility of the workbook",
        ),
        (
            lambda d: None,
            {"reactions": ["R2"]},
            "reaction_sets.Set.reactions: 'R1' is not a reaction of the design basis",
        ),
        (lambda d: None, {"feeds": ["X"]}, "streams.X.T: a feed holds it"),
        (lambda d: None, {"feeds": ["Q"]}, "streams.Q: the feed has no entry"),
        (
            lambda d: None,
            {"types": {"TEE": "heaterop"}},
            "units.TEE: a heaterop is an entry of kind unit",
        ),
        (
            lambda d: d["dof_ledger"][0].update(unit_id="NOPE"),
            {},
            "dof_ledger[0]: 'NOPE' is no IR unit",
        ),
        (
            lambda d: None,
            {"stream_names": ["Feed"]},
            "units.COL.specs[0].draw: 'Top' is not a stream of the flowsheet",
        ),
    ],
)
def test_each_cross_check_finds_its_problem(change, extra, problem):
    data = _small_with_y()
    change(data)
    arguments = {**_ir(), "feeds": ["F"], **extra}
    spec = sm.parse_specification(data)
    assert problem in sm.ir_problems(spec, **arguments)
    assert problem in problems_of(sm.validate, spec, **arguments)


def test_the_small_manifest_passes_its_cross_checks():
    spec = sm.parse_specification(_small_with_y())
    assert sm.ir_problems(spec, feeds=["F"], **_ir()) == []


@pytest.mark.parametrize(
    "call",
    [
        lambda s: sm.ir_problems(s, streams=[], units={}, feeds=[]),
        lambda s: sm.ir_problems(s, streams={}, units={}, feeds=[], outlets=["TEE"]),
        lambda s: sm.ir_problems(
            s, streams={}, units={}, feeds=[], outlets={"TEE": None}
        ),
        lambda s: sm.ir_problems(s, streams={}, units={}, feeds=[], types=["heaterop"]),
        lambda s: sm.ir_problems(s, streams={}, units={}, feeds=[], types={"H": ["x"]}),
        lambda s: sm.completion_problems(s, beds=["R"], tears={}, energy_units=[]),
        lambda s: sm.completion_problems(
            s, beds={"R": ["Bed 1", None]}, tears={}, energy_units=[]
        ),
        lambda s: sm.completion_problems(s, beds={}, tears=None, energy_units=[]),
        lambda s: sm.completion_problems(s, beds={}, tears=["RC"], energy_units=[]),
        lambda s: sm.completion_problems(s, beds={}, tears={}, energy_units=None),
        lambda s: sm.extensive_problems(s, feeds=[["F"]]),
        lambda s: sm.extensive_problems(s, feeds=b"F"),
        lambda s: sm.marks(s, feeds="F"),
    ],
)
def test_an_odd_plain_argument_is_a_spec_manifest_error(call):
    with pytest.raises(SpecManifestError):
        call(sm.parse_specification(small()))


@pytest.mark.parametrize(
    "change, needle",
    [
        (
            lambda d: d["units"]["R"]["beds"][0]["specs"].update(
                volume={"value": 5, "unit": "m3", "role": "derived"}
            ),
            "volume is tunable or fixed",
        ),
        (
            lambda d: d["units"]["R"]["beds"][0]["specs"]["volume"].update(value=-5),
            "must be above 0",
        ),
        (
            lambda d: d["units"]["R"]["beds"][0]["specs"]["diameter"].update(value=0),
            "must be above 0",
        ),
        (lambda d: d["streams"]["F"]["molar_flow"].update(value=0), "must be above 0"),
    ],
)
def test_the_list_entries_rules(change, needle):
    data = small()
    change(data)
    problems = sm.extensive_problems(sm.parse_specification(data), feeds=["F"])
    assert any(needle in p for p in problems), problems


@pytest.mark.parametrize(
    "change, needle",
    [
        (
            lambda d: d["units"]["H"]["specs"]["PressureDrop"].update(
                provenance="probe 11"
            ),
            "provenance of MANIFEST_SCHEMAS.md",
        ),
        (
            lambda d: d["streams"]["F"].update(composition={"A": 1.5, "B": -0.5}),
            "lies in [0, 1]",
        ),
        (
            lambda d: d["streams"]["F"].update(composition={"A": 0.5, "B": 0.500001}),
            "sum to",
        ),
        (lambda d: d["units"]["TEE"]["splits"][1].update(fraction=0.750001), "sum to"),
        (lambda d: d["units"]["COL"].update(condenser_type="total"), "takes 2 active"),
        (
            lambda d: d["units"]["COL"]["feed_stage"].update(value=0),
            "integer of 1 or more",
        ),
        (
            lambda d: d["units"]["H"]["specs"]["PressureDrop"].update(value=True),
            "must be a number",
        ),
        (
            lambda d: d["units"]["H"]["specs"]["PressureDrop"].update(value=math.nan),
            "finite",
        ),
        (
            lambda d: d["units"]["H"]["specs"]["PressureDrop"].update(value=math.inf),
            "finite",
        ),
        (
            lambda d: d["streams"]["X"].update(
                molar_flow={"value": 3, "role": "fixed"}
            ),
            "wants a unit of molar_flow",
        ),
        (
            lambda d: d["units"]["H"]["specs"].update(
                efficiency={"value": 120, "unit": "%", "role": "fixed"}
            ),
            "(0, 100]",
        ),
        (
            lambda d: d["units"]["R"]["beds"][0]["specs"]["segments"].update(unit="m"),
            "a count has no unit",
        ),
        (
            lambda d: d["units"]["R"]["beds"][0]["specs"]["void_fraction"].update(
                value=1.5
            ),
            "(0, 1]",
        ),
        (
            lambda d: d["units"]["COL"]["specs"][3].update(variable_id="D"),
            "names no variable_id",
        ),
        (
            lambda d: d["units"]["COL"]["specs"][0].update(goal=1.5),
            "a fraction in (0, 1]",
        ),
        (
            lambda d: d["units"]["COL"]["specs"][2].update(
                goal={"value": 40, "unit": "kPa"}
            ),
            "goal is a temperature",
        ),
        (lambda d: d["units"]["COL"]["specs"][2].pop("stage"), "names its stage"),
        (lambda d: d["units"]["COL"]["specs"][1].update(name="Purity"), "share a name"),
        (
            lambda d: d["units"]["R"]["beds"][1].update(hysys_name="Bed 1"),
            "share a hysys_name",
        ),
        (lambda d: d["units"]["TEE"]["splits"][1].update(to="X"), "go to one stream"),
        (
            lambda d: d["units"]["TEE"]["splits"][0].update(variable_id="S"),
            "no role names no variable_id",
        ),
        (
            lambda d: d["units"]["H"]["energy_stream"].update(confidence=1.5),
            "less than or equal to 1",
        ),
        (
            lambda d: d["units"]["RC"].update(max_iterations=0),
            "greater than or equal to 1",
        ),
        (lambda d: d["units"]["H"].update(note="  "), "must not be blank"),
        (lambda d: d["units"]["H"].pop("hysys_name"), "names its HYSYS object"),
        (
            lambda d: d["units"]["H"]["energy_stream"].pop("hysys_name"),
            "an energy stream holds it",
        ),
        (lambda d: d["units"]["RC"].pop("tear_stream"), "tear_stream: Field required"),
        (lambda d: d["units"]["R"].pop("beds"), "beds: Field required"),
        (
            lambda d: d["units"]["COL"]["stages"].update(unit="m"),
            "units.COL.stages: a count has no unit",
        ),
    ],
)
def test_more_model_rules(change, needle):
    data = small()
    change(data)
    problems = problems_of(sm.parse_specification, data)
    assert any(needle in p for p in problems), problems


def test_a_sum_off_by_less_than_the_tolerance_passes():
    data = small()
    data["streams"]["F"]["composition"] = {"A": 0.5, "B": 0.5 + 1e-12}
    data["units"]["TEE"]["splits"][1]["fraction"] = 0.75 + 1e-12
    sm.parse_specification(data)


def test_the_model_is_strict_and_frozen():
    data = small()
    data["units"]["COL"]["stages"]["value"] = "10"
    assert problems_of(sm.parse_specification, data)
    spec = sm.parse_specification(small())
    with pytest.raises(ValueError):
        spec.units["H"].hysys_name = "other"


def test_plain_json_is_enforced_and_a_tuple_becomes_a_list():
    manifest = sm.assemble(small(), {"t": (1, 2), "n": {"x": [3]}})
    assert manifest["completion"] == {"t": [1, 2], "n": {"x": [3]}}
    for bad in ({"s": {1, 2}}, {"n": math.nan}, {"a": {1: "x"}}, {"u": "\ud800"}):
        assert problems_of(sm.assemble, small(), bad)
    data = small()
    data["units"]["H"]["note"] = "\ud800"
    assert any("UTF-8" in p for p in problems_of(sm.parse_specification, data))


def test_the_kind_of_a_model_instance_is_its_class():
    import warnings

    spec = cs4()
    with warnings.catch_warnings():
        warnings.simplefilter("error")
        dumped = spec.model_dump_json(exclude_none=True)
    assert sm.Specification.model_validate_json(dumped) == spec


def test_check_ready_refuses_a_waiting_value_whatever_the_ledger_says():
    data = small()
    del data["units"]["COL"]["pressures"]["top"]["value"]
    data["dof_ledger"][0]["status"] = "PROVIDED"
    assert problems_of(sm.check_ready, sm.parse_specification(data)) == (
        "units.COL.pressures.top: waits (value left out)",
    )
    data = small()
    data["dof_ledger"][0]["status"] = "DEFAULT:0 kPa"
    sm.check_ready(sm.parse_specification(data))


def test_d0_and_the_void_fractions_refuse_what_waits():
    data = small()
    del data["units"]["COL"]["stages"]["value"]
    del data["units"]["R"]["beds"][0]["specs"]["void_fraction"]["value"]
    spec = sm.parse_specification(data)
    assert problems_of(
        sm.d0_arguments, spec, energy_units=["H"], utilities=UTILITIES
    ) == ("units.COL: its stage count or feed stage waits",)
    assert problems_of(sm.void_fractions, spec) == (
        "units.R.beds[0]: its void fraction waits",
    )


def test_the_cs4_file_holds_point_5s_sources():
    raw = cs4_raw()
    v103 = raw["units"]["V-103"]["specs"]["VesselPressureDrop"]
    assert v103["role"] == "fixed" and "decision 15 (6)" in v103["source"]
    for unit in ("P-101A/B", "C-101A/B"):
        source = raw["units"][unit]["specs"]["efficiency"]["source"]
        assert source.startswith("probe 11's chosen value")
    names = {
        unit: raw["units"][unit]["energy_stream"]["hysys_name"] for unit in ENERGY_UNITS
    }
    assert names == {
        "P-101A/B": "Q-P-101AB",
        "E-101": "Q-E-101",
        "H-101": "Q-H-101",
        "C-101A/B": "Q-C-101AB",
        "E-102": "Q-E-102",
        "E-103": "Q-E-103",
        "E-105": "Q-E-105",
    }
    utilities = {
        unit: raw["units"][unit]["energy_stream"].get("utility")
        for unit in ENERGY_UNITS
    }
    assert utilities == {
        "P-101A/B": "Electricity",
        "E-101": "HP Steam",
        "H-101": "Fired Heat",
        "C-101A/B": "Electricity",
        "E-102": "Cooling Water",
        "E-103": "LP Steam",
        "E-105": "Cooling Water",
    }
    for unit in ENERGY_UNITS:
        energy = raw["units"][unit]["energy_stream"]
        if "utility" in energy:
            assert energy["provenance"].startswith("lit:Turton et al., 4th edition")
    reboiler = raw["units"]["T-101"]["energy_streams"]["reboiler"]
    assert reboiler["utility"] == "MP Steam"
    e103 = raw["units"]["E-103"]["energy_stream"]
    for given, label in ((e103, "lps"), (reboiler, "mps")):
        provenance = given["provenance"]
        assert "Figure 1.5" in provenance and f"is labelled {label}" in provenance
        assert "confirmed by Haochen on 2026-11-28" in provenance
        assert "Table 1.7 agrees" in provenance and "orchestrator" not in provenance
    for bed in raw["units"]["R-101"]["beds"]:
        provenance = bed["specs"]["volume"]["provenance"]
        assert "655 C" in provenance and "Problem 13.11" in provenance
        assert "decision 15 (1)" in provenance
