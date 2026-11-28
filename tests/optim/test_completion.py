"""Tests of D0's planning core (sketch2sim.optim.completion), without HYSYS.

The cs4 fixtures in ``fixtures/cs4`` are copies of the fork's IR in
``runs/m1_cs4_oracle/fork/logs`` (``step7_unit_view.json``,
``step4B_coupled_structure.json``, ``step9_topology.json``), with LF line ends in place
of the fork's CRLF (2026-11-28, so that their sha256 in ``d0_record_sample.json`` is the
same on every checkout; the content is unchanged), a structural copy of
the cs4 completion block of ``MANIFEST_SCHEMAS.md`` section 2
(``completion_block.json``), whose lists serve only as expected values, and the
fork's build as the executor will read it (``cs4_fork_build.json``, from the
fork's build script). The renderings tested are those of the brief Haochen
approved on 2026-11-27.
"""

from __future__ import annotations

import ast
import copy
import json
import sys
from pathlib import Path

import pytest

from sketch2sim.optim import completion
from sketch2sim.optim.completion import (
    CLOSED_LIST,
    RELATIVE_TOLERANCE,
    CompletionError,
    NameResolutionError,
    absolute_tolerance,
    built_case,
    check_column_units,
    check_invariant,
    check_species,
    check_tears,
    classify_added,
    code_page_equal,
    component_order,
    component_sets,
    d0_record,
    handle_table,
    ir_graph,
    ir_graph_from_structure,
    name_map,
    outlet_name,
    plan_completion,
    plan_ports,
    plan_substitutions,
    questions_file,
    relative_tolerance,
    resolve_name,
    simple_cycles,
)

FIXTURES = Path(__file__).parent / "fixtures" / "cs4"

# The eight component names probe 11 read back from the fork's cs4 package, and
# the four after its one basis change (tools/hysys_probes/results/
# probe11_20261113_011736.jsonl, step A.basis: components_before and
# components_after); the design basis's components.required (MANIFEST_SCHEMAS.md
# section 1).
CS4_PACKAGE_NAMES = [
    "Toluene",
    "Hydrogen",
    "Methane",
    "Ethane",
    "Propane",
    "n-Butane",
    "Nitrogen",
    "Air",
]
CS4_PACKAGE_AFTER = ["Toluene", "Hydrogen", "Methane", "Benzene"]
CS4_REQUIRED = ["Hydrogen", "Methane", "Benzene", "Toluene"]

# The energy streams probe 11 created for the seven units of the completion
# block's energy_streams (step A.substituted, the read-backs), and the products
# of its two recycles (step A.tears).
CS4_ENERGY = {
    "P-101A/B": "Q-P-101AB",
    "E-101": "Q-E-101",
    "H-101": "Q-H-101",
    "C-101A/B": "Q-C-101AB",
    "E-102": "Q-E-102",
    "E-103": "Q-E-103",
    "E-105": "Q-E-105",
}
CS4_TEAR_PRODUCTS = ["Separator Gas RCY", "Column Bottoms RCY"]

# The stream roles of R-101's two-bed entry: the typed field the approved brief
# adds to the schemas' entry, whose layout names them in prose (Heated Feed,
# S6; Quench Gas, S7; Reactor Effluent, S9).
R101_STREAMS = {"feed": "S6", "cold_shot": "S7", "product": "S9"}


def load(name: str):
    return json.loads((FIXTURES / name).read_text(encoding="utf-8"))


def with_roles(block):
    """The schemas' completion block with the approved typed roles of R-101."""
    block = copy.deepcopy(block)
    for entry in block["substitute_units"]:
        if entry["unit_id"] == "R-101":
            entry["streams"] = dict(R101_STREAMS)
    return block


def unit_view(units, streams):
    """A unit view in the shape of step 7 from units and (id, name, from, to)."""
    records = []
    for unit_id in units:
        ins = [
            {"id": s, "name": n, "from_unit": f}
            for s, n, f, t in streams
            if t == unit_id
        ]
        outs = [
            {"id": s, "name": n, "to_unit": t} for s, n, f, t in streams if f == unit_id
        ]
        records.append({"unit_id": unit_id, "streams_in": ins, "streams_out": outs})
    return {"units_unit_view": records}


@pytest.fixture(scope="module")
def view():
    return load("step7_unit_view.json")


@pytest.fixture(scope="module")
def cs4_graph(view):
    return ir_graph(view)


@pytest.fixture(scope="module")
def topology():
    return load("step9_topology.json")


@pytest.fixture(scope="module")
def build_data():
    return load("cs4_fork_build.json")


@pytest.fixture(scope="module")
def built(build_data):
    return built_case(build_data)


@pytest.fixture(scope="module")
def names(cs4_graph, topology, built):
    return name_map(cs4_graph, topology["units"], built.energy_streams)


@pytest.fixture(scope="module")
def cs4_completion():
    return load("completion_block.json")


@pytest.fixture(scope="module")
def plan(cs4_graph, names, built, cs4_completion):
    return plan_completion(
        cs4_graph,
        names,
        built,
        with_roles(cs4_completion),
        CS4_REQUIRED,
        CS4_PACKAGE_NAMES,
    )


def test_module_imports_only_the_standard_library():
    tree = ast.parse(Path(completion.__file__).read_text(encoding="utf-8"))
    roots = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            roots |= {alias.name.split(".")[0] for alias in node.names}
        elif isinstance(node, ast.ImportFrom) and node.level == 0:
            roots.add(node.module.split(".")[0])
    assert roots <= set(sys.stdlib_module_names) | {"__future__"}, roots


# -- the IR graph ---------------------------------------------------------------


def test_cs4_graph_has_the_units_and_streams_of_the_unit_view(cs4_graph):
    assert len(cs4_graph.units) == 16
    assert list(cs4_graph.units)[:2] == ["V-101", "P-101A/B"]
    assert len(cs4_graph.streams) == 27
    s8 = cs4_graph.streams["S8"]
    assert (s8.name, s8.from_unit, s8.to_unit) == (
        "Separator Gas",
        "TEE_FROM_V-102_OVERHEAD",
        "C-101A/B",
    )
    feeds = {s.id for s in cs4_graph.streams.values() if s.from_unit is None}
    products = {s.id for s in cs4_graph.streams.values() if s.to_unit is None}
    assert feeds == {"S1", "S3", "Fuel gas", "Air"}
    assert products == {"Flue gas", "S16", "S17", "S19", "S15"}


def test_cs4_has_three_elementary_cycles(cs4_graph):
    cycles = simple_cycles(cs4_graph)
    assert len(cycles) == 3
    toluene, gas, quench = cycles
    assert toluene[0] == "Storage drum outlet" and toluene[-1] == "S11"
    assert "S5" in gas and "S8" in gas and "S7" not in gas
    assert "S7" in quench and "S8" in quench and "S5" not in quench
    assert "S8" not in toluene


def test_cs4_tears_each_cut_a_cycle_and_cut_every_cycle(cs4_graph, cs4_completion):
    tears = [t["stream_id"] for t in cs4_completion["tears"]]
    assert tears == ["S8", "S11"]
    verdict = check_tears(cs4_graph, tears)
    assert verdict.every_tear_cuts_a_cycle and verdict.every_cycle_cut
    assert verdict.cuts == {"S8": (1, 2), "S11": (0,)}
    check = verdict.check()
    assert check.passed and check.questions == ()


def test_the_coupled_structure_gives_the_same_tear_verdict(cs4_graph):
    # step 4B has no tees: S8 runs from V-102 to C-101A/B, and S5 and S7 leave
    # C-101A/B; the cycles are the same three.
    graph = ir_graph_from_structure(load("step4B_coupled_structure.json"))
    assert len(graph.units) == 14 and len(simple_cycles(graph)) == 3
    verdict = check_tears(graph, ["S8", "S11"])
    assert verdict.every_tear_cuts_a_cycle and verdict.every_cycle_cut
    assert {t: len(i) for t, i in verdict.cuts.items()} == {"S8": 2, "S11": 1}


def test_a_tear_off_its_cycle_is_rejected(cs4_graph):
    # Benzene product runs from T-101 to E-105 and lies on no cycle.
    verdict = check_tears(cs4_graph, ["S8", "S11", "Benzene product"])
    assert not verdict.every_tear_cuts_a_cycle
    assert verdict.off_cycle == ("Benzene product",)
    assert verdict.every_cycle_cut
    check = verdict.check()
    assert check.passed is False and check.objects == ("Benzene product",)
    (question,) = check.questions
    assert question["id"] == "D0:spec_manifest:completion.tears"
    assert question["targets"][0]["current"] == ["S8", "S11", "Benzene product"]


def test_a_feed_or_an_unknown_stream_is_no_tear(cs4_graph):
    verdict = check_tears(cs4_graph, ["S1", "S99"])
    assert verdict.off_cycle == ("S1",)
    assert verdict.unknown == ("S99",)
    assert verdict.uncut == (0, 1, 2)


def test_a_cycle_left_without_a_tear_gives_its_streams_as_candidates(cs4_graph):
    verdict = check_tears(cs4_graph, ["S8"])
    assert verdict.every_tear_cuts_a_cycle
    assert not verdict.every_cycle_cut and verdict.uncut == (0,)
    (question,) = verdict.check().questions
    (candidate,) = question["candidates"]
    assert candidate["value"] == list(verdict.cycles[0]) and "S11" in candidate["value"]
    assert question["targets"][0]["type"] == "list: stream_id"


def test_parallel_streams_and_a_two_unit_loop_give_separate_cycles():
    view = unit_view(
        ["T-1", "C-1"],
        [
            ("O1", "Ovhd", "T-1", "C-1"),
            ("O2", "Ovhd 2", "T-1", "C-1"),
            ("R1", "Reflux", "C-1", "T-1"),
        ],
    )
    assert simple_cycles(ir_graph(view)) == [("O1", "R1"), ("O2", "R1")]


def test_disagreeing_stream_records_are_refused(view):
    broken = copy.deepcopy(view)
    broken["units_unit_view"][1]["streams_in"][0]["name"] = "Drum Liquid 2"
    with pytest.raises(CompletionError, match="Storage drum outlet"):
        ir_graph(broken)
    with pytest.raises(CompletionError):
        ir_graph({"units": []})


# -- the built case and the name map ----------------------------------------------


def test_the_build_fixture_agrees_with_the_forks_read_back(built, topology):
    energy = {e for _, e in topology["energy"]}
    assert energy == set(built.energy_streams) == {"E-R-101 Reactor"}
    readback = built.readback_units()
    assert readback.keys() == topology["units"].keys()
    for unit_id, record in topology["units"].items():
        assert readback[unit_id]["name"] == record["name"]
        assert sorted(readback[unit_id]["feeds"]) == sorted(
            n for n in record["feeds"] if n not in energy
        )
        assert sorted(readback[unit_id]["products"]) == sorted(
            n for n in record["products"] if n not in energy
        )


def test_the_build_fixture_is_checked(build_data):
    bad = copy.deepcopy(build_data)
    bad["units"]["V-101"]["ports"]["Product"] = ["Drum Liquid"]
    with pytest.raises(CompletionError, match="no port 'Product'"):
        built_case(bad)
    bad = copy.deepcopy(build_data)
    bad["units"]["V-101"]["type"] = "storagetank"
    with pytest.raises(CompletionError, match="unknown type"):
        built_case(bad)
    bad = copy.deepcopy(build_data)
    bad["units"]["E-105"]["ports"]["ProductStream"] = ["Drum Liquid"]
    with pytest.raises(CompletionError, match="Drum Liquid"):
        built_case(bad)


def test_cs4_names_resolve_by_the_rules(names):
    assert len(names.streams) == 27 and names.unclaimed == ()
    assert names.units["P-101A/B"] == "P-101AB Toluene Feed Pumps"
    assert names.units["TEE_FROM_C-101A/B"] == "Tee from C-101AB"
    rules = {s: m.rule for s, m in names.streams.items()}
    # the fork stored the burner's fuel and the purge, both "Fuel Gas" in the
    # IR, as "Fuel gas" and "S16": each is its IR id
    assert names.streams["Fuel gas"].hysys_name == "Fuel gas"
    assert names.streams["S16"].hysys_name == "S16"
    assert {s for s, r in rules.items() if r != "exact"} == {"Fuel gas", "S16"}
    assert {rules["Fuel gas"], rules["S16"]} == {"ir_id"}
    assert names.stream("S8") == "Separator Gas"
    assert names.stream_id("C-101A/B outlet to tee") == "S_TEE_FROM_C-101A/B"


def test_a_mangled_name_resolves_by_the_code_page_rule():
    # cs8 (logs/cs8_1/step9_topology.json) reads "Fresh Feed CO₂" back as
    # "Fresh Feed CO?", and keeps both ends of "CO₂ Gas" the same way.
    graph = ir_graph(
        unit_view(
            ["K-1", "M-1"],
            [
                ("S3", "Fresh Feed CO₂", None, "K-1"),
                ("S8", "Compressed CO₂", "K-1", "M-1"),
                ("S9", "Mixed", "M-1", None),
            ],
        )
    )
    readback = {
        "K-1": {
            "name": "K-1",
            "feeds": ["Fresh Feed CO?"],
            "products": ["Compressed CO?"],
        },
        "M-1": {"name": "M-1", "feeds": ["Compressed CO?"], "products": ["Mixed"]},
    }
    names = name_map(graph, readback)
    assert names.streams["S3"].hysys_name == "Fresh Feed CO?"
    assert names.streams["S3"].rule == names.streams["S8"].rule == "code_page"
    assert code_page_equal("CO₂ Gas", "CO2 Gas") and not code_page_equal(
        "CO Gas", "CO Gas"
    )


def test_the_last_name_left_at_a_unit_resolves_by_elimination():
    graph = ir_graph(
        unit_view(
            ["E-1"],
            [("A", "Cold", None, "E-1"), ("B", "Warm", "E-1", None)],
        )
    )
    readback = {
        "E-1": {"name": "E-1 Heater", "feeds": ["Feed 7"], "products": ["Warm"]}
    }
    names = name_map(graph, readback)
    assert names.streams["A"] == completion.NameMatch("Feed 7", "by_elimination")
    assert names.streams["B"].rule == "exact"


def test_names_that_cannot_be_told_apart_are_refused():
    graph = ir_graph(
        unit_view(
            ["M-1"],
            [
                ("A", "Gas 1", None, "M-1"),
                ("B", "Gas 2", None, "M-1"),
                ("C", "Out", "M-1", None),
            ],
        )
    )
    readback = {"M-1": {"name": "M-1", "feeds": ["X", "Y"], "products": ["Out"]}}
    with pytest.raises(NameResolutionError, match="no read-back name"):
        name_map(graph, readback)
    with pytest.raises(NameResolutionError, match="matches"):
        resolve_name("CO₂ Gas", ["CO? Gas", "CO2 Gas"])


def test_an_exported_column_stream_resolves_with_its_suffix():
    # HYSYS names an exported column stream name_2 when the name is taken
    # (docs/HYSYS_COM_FACTS.md section 3.3: AddFeedStream('Feed A', ...) gave
    # 'Feed A_2').
    assert resolve_name("Column Feed", ["Column Feed_2", "Liquid Feed"]) == (
        completion.NameMatch("Column Feed_2", "suffix_2")
    )
    assert resolve_name("Column Feed", ["Column Feed", "Column Feed_2"]).rule == "exact"
    assert resolve_name("Column Feed", ["Liquid Feed"]) is None


# -- P1: the units of a column's overhead or bottoms ------------------------------


def test_cs4_has_no_unit_of_a_column_left_outside_it(cs4_graph, built):
    check = check_column_units(cs4_graph, {u: b.type for u, b in built.units.items()})
    assert check.passed and check.questions == ()


def cs8_like():
    """cs8's T-100 as the fork built it (logs/cs8_1: step7_unit_view.json and the
    build script): the column in two-unit loops with Condenser 1 (sep3op) and
    Reboiler 1 (flashtank), which the fork did not fold, since its normalizer
    finds a column only by the words column, tower or distillation."""
    units = ["Flash Drum", "T-100", "Condenser 1", "Reboiler 1"]
    streams = [
        ("S14", "Flash Feed", None, "Flash Drum"),
        ("S16", "CO₂ Gas", "Flash Drum", None),
        ("S17", "Column 1 Feed", "Flash Drum", "T-100"),
        ("S21", "T-100 Overhead", "T-100", "Condenser 1"),
        ("S22", "T-100 Reflux", "Condenser 1", "T-100"),
        ("S23", "DMC, MeOH", "Condenser 1", None),
        ("S24", "Column 1 Vent", "Condenser 1", None),
        ("S25", "T-100 Bottoms", "T-100", "Reboiler 1"),
        ("S26", "T-100 Reboil", "Reboiler 1", "T-100"),
        ("S27", "ME, EG, EC", "Reboiler 1", None),
    ]
    types = {
        "Flash Drum": "flashtank",
        "T-100": "distillation",
        "Condenser 1": "sep3op",
        "Reboiler 1": "flashtank",
    }
    return ir_graph(unit_view(units, streams)), types


def test_a_standalone_condenser_and_reboiler_stop_the_run():
    graph, types = cs8_like()
    check = check_column_units(graph, types)
    assert check.passed is False
    assert check.detail == {"Condenser 1": ["T-100"], "Reboiler 1": ["T-100"]}
    first, second = check.questions
    assert first["id"] == "D0:spec_manifest:completion.column_units.Condenser 1"
    assert first["preflight"] == "P1" and first["objects"] == ["Condenser 1", "T-100"]
    assert first["targets"] == [
        {
            "artifact": "spec_manifest",
            "key": "completion.column_units.Condenser 1",
            "type": "enum: condenser | reboiler | neither",
            "unit": None,
            "current": None,
            "answer": None,
        }
    ]
    assert second["objects"] == ["Reboiler 1", "T-100"]


def test_a_long_loop_or_one_through_a_reactor_is_no_condenser():
    chain = [
        ("F", "Feed", None, "T-1"),
        ("A", "a", "T-1", "E-1"),
        ("B", "b", "E-1", "V-1"),
        ("C", "c", "V-1", "P-1"),
        ("D", "d", "P-1", "X-1"),
        ("R", "back", "X-1", "T-1"),
        ("Q", "Bottoms", "T-1", None),
    ]
    graph = ir_graph(unit_view(["T-1", "E-1", "V-1", "P-1", "X-1"], chain))
    types = {
        "T-1": "distillation",
        "E-1": "coolerop",
        "V-1": "flashtank",
        "P-1": "pumpop",
    }
    # four units besides the column: beyond the chain the fork folds
    assert check_column_units(graph, {**types, "X-1": "teeop"}).passed
    # three units, one a reactor: no condenser system
    short = [s for s in chain if s[0] not in ("D", "R")] + [("R", "back", "P-1", "T-1")]
    graph = ir_graph(unit_view(["T-1", "E-1", "V-1", "P-1"], short))
    assert not check_column_units(graph, types).passed
    assert check_column_units(graph, {**types, "V-1": "conversionreactorop"}).passed


# -- step 3 and P3: the component sets of W16.3 ----------------------------------


def test_cs4_component_sets_come_from_the_read_back(cs4_completion):
    sets = component_sets(CS4_REQUIRED, CS4_PACKAGE_NAMES)
    assert sets.add == tuple(cs4_completion["add_components"]) == ("Benzene",)
    assert sets.remove == tuple(cs4_completion["remove_components"])
    assert sets.present == {
        "Hydrogen": "Hydrogen",
        "Methane": "Methane",
        "Toluene": "Toluene",
    }


def test_component_sets_after_the_basis_change_are_empty():
    sets = component_sets(CS4_REQUIRED, CS4_PACKAGE_AFTER)
    assert sets.add == () and sets.remove == ()


def test_component_names_match_on_the_key_after_the_exact_match():
    # HYSYS read Components.Add("Biphenyl") back as "BiPhenyl" (probe 10)
    sets = component_sets(["Benzene", "Biphenyl", "n-Butane"], ["BiPhenyl", "nButane"])
    assert sets.present == {"Biphenyl": "BiPhenyl", "n-Butane": "nButane"}
    assert sets.add == ("Benzene",) and sets.remove == ()


def test_component_sets_refuse_two_names_with_one_key():
    with pytest.raises(CompletionError, match="same key"):
        component_sets(["Benzene"], ["Benzene", "BENZENE"])
    with pytest.raises(CompletionError, match="twice"):
        component_sets(["Benzene", "Benzene"], [])


def test_an_added_species_is_known_by_the_name_hysys_stored():
    assert classify_added("Benzene", CS4_PACKAGE_NAMES, CS4_PACKAGE_AFTER) == "Benzene"
    after = [*CS4_PACKAGE_AFTER, "BiPhenyl"]
    assert classify_added("Biphenyl", CS4_PACKAGE_AFTER, after) == "BiPhenyl"
    assert classify_added("Toluene", CS4_PACKAGE_NAMES, CS4_PACKAGE_AFTER) == "Toluene"
    assert classify_added("Unobtainium", CS4_PACKAGE_AFTER, CS4_PACKAGE_AFTER) is None


def test_cs4_species_are_all_added(plan):
    check, added = check_species(plan.components, CS4_PACKAGE_NAMES, CS4_PACKAGE_AFTER)
    assert check.passed and added == {"Benzene": "Benzene"}


def test_a_species_hysys_cannot_add_stops_the_run():
    sets = component_sets([*CS4_REQUIRED, "Unobtainium"], CS4_PACKAGE_NAMES)
    assert sets.add == ("Benzene", "Unobtainium")
    check, added = check_species(sets, CS4_PACKAGE_NAMES, CS4_PACKAGE_AFTER)
    assert check.passed is False and added == {"Benzene": "Benzene"}
    (question,) = check.questions
    assert question["id"] == "D0:spec_manifest:completion.component_names.Unobtainium"
    assert question["preflight"] == "P3" and question["candidates"] == []
    assert question["targets"][0]["type"] == "string"


def test_component_order_follows_the_names_read_back():
    assert component_order(CS4_PACKAGE_AFTER, CS4_REQUIRED) == CS4_PACKAGE_AFTER
    other = ["Hydrogen", "Methane", "Benzene", "Toluene"]
    assert component_order(other, CS4_REQUIRED) == other
    with pytest.raises(CompletionError, match="lacks"):
        component_order(["Toluene", "Hydrogen", "Methane"], CS4_REQUIRED)
    with pytest.raises(CompletionError, match="still holds"):
        component_order([*CS4_PACKAGE_AFTER, "Air"], CS4_REQUIRED)


# -- step 4: D0's closed list of substitutions ------------------------------------


def test_the_closed_list_has_four_members():
    assert list(CLOSED_LIST) == [
        "fired_heater_as_heater",
        "conversion_reactor_as_two_beds",
        "conversion_reactor_as_pfr",
        "added_outlet",
    ]


def test_h101_is_planned_as_a_heater_with_its_burner_removed(plan):
    heater = plan.substitutions[0]
    assert (heater.unit_id, heater.member) == ("H-101", "fired_heater_as_heater")
    (obj,) = heater.objects
    assert obj.record() == {
        "role": "heater",
        "hysys_name": "H-101 Feed Heater",
        "type": "heaterop",
        "feeds": ["Preheated Feed"],
        "products": ["Heated Feed"],
    }
    # what probe 11 removed for the heater (step A.removed)
    assert heater.remove_units == ("H-101", "MIXER_TO_H-101_BURNER")
    assert heater.remove_operations == ("H-101 Feed Heater", "Burner mixer to H-101")
    assert heater.remove_streams == (
        "Fuel gas",
        "Air",
        "Burner feed to H-101",
        "Combustion Products",
    )
    assert heater.remove_energy_streams == ()
    terms = {t["id"]: t for t in heater.invariant}
    assert list(terms) == [
        "H-101:heater:connections",
        "H-101:heater:energy_stream",
        "H-101:heater:duty_positive",
        "H-101:heater:fuel_accounting",
    ]
    assert terms["H-101:heater:duty_positive"]["read"] == {
        "object": "operation",
        "name": "H-101 Feed Heater",
        "member": "DutyValue",
        "unit": "kW",
    }
    assert terms["H-101:heater:fuel_accounting"]["owner"] == "E2"
    check_invariant(heater.invariant)


def test_r101_is_planned_as_two_beds_and_a_mixer(plan):
    beds = plan.substitutions[1]
    assert (beds.unit_id, beds.member) == ("R-101", "conversion_reactor_as_two_beds")
    assert [(o.role, o.hysys_name, o.type) for o in beds.objects] == [
        ("bed_1", "R-101 Bed 1", "pfreactorop"),
        ("quench_mixer", "R-101 Quench Mixer", "mixerop"),
        ("bed_2", "R-101 Bed 2", "pfreactorop"),
    ]
    # probe 14's renderings (tools/hysys_probes/hysys_cs4_acceptance_oracle.py,
    # BED1_OUT and BED2_IN)
    assert beds.internal_streams == (
        ("bed_1_outlet", "R-101 Bed 1 Outlet"),
        ("bed_2_inlet", "R-101 Bed 2 Inlet"),
    )
    bed1, mixer, bed2 = beds.objects
    assert (bed1.feeds, bed1.products) == (("Heated Feed",), ("R-101 Bed 1 Outlet",))
    assert mixer.feeds == ("R-101 Bed 1 Outlet", "Quench Gas")
    assert (bed2.feeds, bed2.products) == (
        ("R-101 Bed 2 Inlet",),
        ("Reactor Effluent",),
    )
    assert beds.remove_operations == ("R-101 Reactor",)
    assert beds.remove_streams == () and beds.remove_energy_streams == (
        "E-R-101 Reactor",
    )
    terms = {t["id"]: t for t in beds.invariant}
    assert len(terms) == 8
    for bed in ("bed_1", "bed_2"):
        assert terms[f"R-101:{bed}:energy_stream"]["attached"] is False
        adiabatic = terms[f"R-101:{bed}:adiabatic"]
        assert adiabatic["form"] == "zero" and adiabatic["read"]["member"] == "HeatFlow"
        # point 1 of the stage-1 brief: absolute 0.0 kW (probe 10 and probe 14's
        # part 0 read exactly 0.0 kW on a PFR with no energy stream)
        assert adiabatic["tolerance"] == {"rule": "absolute", "value": 0.0}
    balance = terms["R-101:quench_mixer:balance"]
    assert balance["total"]["name"] == "R-101 Bed 2 Inlet"
    assert [p["name"] for p in balance["parts"]] == ["R-101 Bed 1 Outlet", "Quench Gas"]
    # relative to the mixer's outlet flow, probe 14's part 5 test
    assert balance["tolerance"] == {
        "rule": "relative",
        "factor": 1e-6,
        "of": balance["total"],
    }
    assert balance["tolerance"]["of"] is not balance["total"]
    check_invariant(beds.invariant)


def test_the_bed_mixer_and_stream_names_are_data(built, names, cs4_completion):
    block = with_roles(cs4_completion)
    entry = block["substitute_units"][1]
    entry["hysys_names"] = ["Bed A", "Shot Mixer", "Bed B"]
    entry["internal_streams"] = {"bed_2_inlet": "Bed B Feed"}
    (beds,) = plan_substitutions([entry], built, names)
    assert [o.hysys_name for o in beds.objects] == ["Bed A", "Shot Mixer", "Bed B"]
    assert dict(beds.internal_streams) == {
        "bed_1_outlet": "Bed A Outlet",
        "bed_2_inlet": "Bed B Feed",
    }


def test_the_one_bed_member_takes_every_feed_of_the_reactor(built, names):
    entry = {"unit_id": "R-101", "from": "conversionreactorop", "to": "pfreactorop"}
    (pfr,) = plan_substitutions([entry], built, names)
    assert pfr.member == "conversion_reactor_as_pfr"
    (obj,) = pfr.objects
    assert (obj.hysys_name, obj.feeds, obj.products) == (
        "R-101 Reactor",
        ("Heated Feed", "Quench Gas"),
        ("Reactor Effluent",),
    )
    assert pfr.remove_energy_streams == ("E-R-101 Reactor",)
    check_invariant(pfr.invariant)


def test_a_substitution_off_the_closed_list_or_off_the_case_is_refused(
    built, names, cs4_completion
):
    block = with_roles(cs4_completion)
    heater, beds = block["substitute_units"]
    off_list = {
        "unit_id": "R-101",
        "from": "conversionreactorop",
        "to": "kineticreactorop",
    }
    with pytest.raises(CompletionError, match="closed list"):
        plan_substitutions([off_list], built, names)
    with pytest.raises(CompletionError, match="is a tankop"):
        plan_substitutions([{**heater, "unit_id": "V-101"}], built, names)
    with pytest.raises(CompletionError, match="'streams'"):
        plan_substitutions(
            [{k: v for k, v in beds.items() if k != "streams"}], built, names
        )
    swapped = {**beds, "streams": {"feed": "S6", "cold_shot": "S5", "product": "S9"}}
    with pytest.raises(CompletionError, match="not the entry's"):
        plan_substitutions([swapped], built, names)
    taken = {
        **beds,
        "hysys_names": ["R-101 Bed 1", "E-102 Reactor Effluent Cooler", "B2"],
    }
    with pytest.raises(CompletionError, match="is taken"):
        plan_substitutions([taken], built, names)
    with pytest.raises(CompletionError, match="twice"):
        plan_substitutions([heater, heater], built, names)


# -- step 5: the outlets D0 adds, then P2 ------------------------------------------


def test_v101_vent_is_the_only_outlet_added_on_cs4(plan, cs4_completion):
    (vent,) = plan.outlets
    (expected,) = cs4_completion["add_outlets"]
    assert vent.entry() == {**expected, "port": "VapourProduct"}
    attached, no_flow = vent.invariant()
    assert attached["form"] == "port" and attached["streams"] == ["V-101 Vent"]
    assert no_flow["read"] == {
        "object": "stream",
        "name": "V-101 Vent",
        "member": "MolarFlow",
        "unit": "kgmole/h",
    }
    assert no_flow["when"] == ["base_case", "every_point"]
    # the outlet slack's brief, points 2 and 6: tau = 1e-6 x the base-case flow of
    # the drawn outlet, the one the fork attached (Drum Liquid)
    assert vent.drawn == "Drum Liquid"
    assert no_flow["tolerance"] == {
        "rule": "relative",
        "factor": 1e-6,
        "of": {
            "object": "stream",
            "name": "Drum Liquid",
            "member": "MolarFlow",
            "unit": "kgmole/h",
        },
    }
    check_invariant(vent.invariant())
    # the manifest's entry names the rule; the record holds the terms
    assert vent.entry()["invariant"] == "no_flow"
    assert vent.record() == {**vent.entry(), "invariant": list(vent.invariant())}
    assert plan.port_check.passed and plan.port_check.questions == ()


def test_the_substitution_plan_comes_before_the_outlets(built, names):
    # R-101 was built with its effluent on VapourProduct and an empty
    # LiquidProduct (the build script, line 959); only its substitution keeps it
    # from being a candidate.
    outlets, check = plan_ports(built, (), names)
    assert [(o.unit_id, o.port, o.hysys_name) for o in outlets] == [
        ("V-101", "VapourProduct", "V-101 Vent"),
        ("R-101", "LiquidProduct", "R-101 Liquid"),
    ]
    assert check.passed


def test_a_taken_outlet_name_gets_a_number():
    assert outlet_name("V-101", "VapourProduct", ["v-101 vent"]) == "V-101 Vent 2"
    assert outlet_name("V-101", "LiquidProduct", []) == "V-101 Liquid"


def test_ports_d0_does_not_repair_stop_the_run(build_data, names, plan):
    data = copy.deepcopy(build_data)
    data["units"]["E-105"]["ports"]["ProductStream"] = []
    data["units"]["V-103"]["type"] = "sep3op"
    data["units"]["V-103"]["ports"]["HeavyLiquidProduct"] = []
    data["units"]["V-102"]["ports"]["VapourProduct"] = []
    data["units"]["V-102"]["ports"]["LiquidProduct"] = []
    built = built_case(data)
    outlets, check = plan_ports(built, plan.substitutions, names)
    assert [o.unit_id for o in outlets] == ["V-101"]
    assert check.passed is False
    by_id = {q["id"]: q for q in check.questions}
    # V-102's two streams stay attached at the units they feed, so only
    # Benzene (S15), whose one unit lost its product port, is attached to none.
    # Each phase outlet that point 5 does not cover gets the boolean target
    # (d0_brief.md section 7, P2), V-102's two as well (review finding D2).
    assert list(by_id) == [
        "D0:spec_manifest:completion.add_outlets.V-102.VapourProduct",
        "D0:spec_manifest:completion.add_outlets.V-102.LiquidProduct",
        "D0:spec_manifest:completion.add_outlets.V-103.HeavyLiquidProduct",
        "D0:spec_manifest:units.E-105.ports.ProductStream",
        "D0:spec_manifest:streams.S15",
    ]
    for key in (
        "V-102.VapourProduct",
        "V-102.LiquidProduct",
        "V-103.HeavyLiquidProduct",
    ):
        (target,) = by_id[f"D0:spec_manifest:completion.add_outlets.{key}"]["targets"]
        assert (target["type"], target["current"]) == ("boolean", False)
    assert by_id["D0:spec_manifest:units.E-105.ports.ProductStream"]["targets"] == []
    assert by_id["D0:spec_manifest:streams.S15"]["objects"] == ["S15"]


def test_a_column_needs_one_top_product(build_data, names):
    data = copy.deepcopy(build_data)
    data["units"]["T-101"]["ports"]["TopVapourProduct"] = []
    _, check = plan_ports(built_case(data), (), names)
    ids = [q["id"] for q in check.questions]
    assert "D0:spec_manifest:streams.S19" in ids
    data["units"]["T-101"]["ports"]["TopLiquidProduct"] = []
    _, check = plan_ports(built_case(data), (), names)
    ids = [q["id"] for q in check.questions]
    assert "D0:spec_manifest:units.T-101.ports.TopVapourProduct/TopLiquidProduct" in ids


# -- step 7: the verdict, or stop (b) ----------------------------------------------


def test_the_cs4_preflight_passes(plan):
    waiting = plan.preflight()
    assert [c.id for c in waiting.checks] == ["P1", "P2", "P3", "P4"]
    assert not waiting.passed and not waiting.stopped
    species, _ = check_species(plan.components, CS4_PACKAGE_NAMES, CS4_PACKAGE_AFTER)
    preflight = plan.preflight(species)
    assert preflight.passed and preflight.questions() == []
    record = preflight.record()
    assert [c["passed"] for c in record["checks"]] == [True] * 4
    assert (
        record["checks"][3]["item"]["schemas"]
        == "every tear cuts a cycle of the IR graph"
    )
    with pytest.raises(CompletionError, match="no stop"):
        questions_file("m1_cs4", "r-1", preflight)


def test_a_failed_preflight_writes_the_questions_of_stop_b(plan):
    graph, types = cs8_like()
    p1 = check_column_units(graph, types)
    species, _ = check_species(
        component_sets([*CS4_REQUIRED, "Unobtainium"], CS4_PACKAGE_NAMES),
        CS4_PACKAGE_NAMES,
        CS4_PACKAGE_AFTER,
    )
    preflight = completion.Preflight((p1, plan.port_check, species, plan.tears.check()))
    assert preflight.stopped and not preflight.passed
    document = questions_file("m1_cs8", "r-2026-11-27-a", preflight)
    assert {k: document[k] for k in ("run_name", "stop", "stage")} == {
        "run_name": "m1_cs8",
        "stop": "b",
        "stage": "D0",
    }
    keys = {"id", "stage", "state", "preflight", "objects", "why", "searched"}
    keys |= {"candidates", "targets"}
    for question in document["questions"]:
        assert set(question) == keys and question["state"] == "open"
        assert question["id"].startswith("D0:spec_manifest:")
        for target in question["targets"]:
            assert target["artifact"] == "spec_manifest" and target["answer"] is None
    assert [q["preflight"] for q in document["questions"]] == ["P1", "P1", "P3"]
    json.dumps(document, ensure_ascii=False)


# -- step 8: the handle table and d0_record.json -----------------------------------


def completed_case(built, plan):
    """The names and TypeNames read back once the executor has done the plan."""
    removed_ops = {o for p in plan.substitutions for o in p.remove_operations}
    removed_streams = {s for p in plan.substitutions for s in p.remove_streams}
    operations = {
        u.name: u.type for u in built.units.values() if u.name not in removed_ops
    }
    for sub in plan.substitutions:
        operations.update({o.hysys_name: o.type for o in sub.objects})
    operations.update({"RCY-1": "recycle", "RCY-2": "recycle"})
    streams = [s for s in built.material_streams if s not in removed_streams]
    streams += [s for p in plan.substitutions for _, s in p.internal_streams]
    streams += [o.hysys_name for o in plan.outlets] + CS4_TEAR_PRODUCTS
    return operations, streams


def test_the_cs4_handle_table(built, names, plan):
    operations, streams = completed_case(built, plan)
    table = handle_table(
        names,
        plan,
        built,
        operations=list(operations),
        material_streams=streams,
        energy_streams=list(CS4_ENERGY.values()),
        created_energy=CS4_ENERGY,
        types=operations,
    )
    units = table["units"]
    assert len(units) == 15 and "MIXER_TO_H-101_BURNER" not in units
    assert units["V-101"] == {
        "hysys_name": "V-101 Toluene Storage Drum",
        "type": "tankop",
        "rule": "exact",
        "added_outlets": [
            {"port": "VapourProduct", "hysys_name": "V-101 Vent", "rule": "exact"}
        ],
    }
    assert units["H-101"]["objects"] == [
        {
            "role": "heater",
            "hysys_name": "H-101 Feed Heater",
            "type": "heaterop",
            "rule": "exact",
        }
    ]
    r101 = units["R-101"]
    assert r101["substituted_by"] == "conversion_reactor_as_two_beds"
    assert [o["hysys_name"] for o in r101["objects"]] == [
        "R-101 Bed 1",
        "R-101 Quench Mixer",
        "R-101 Bed 2",
    ]
    assert [s["role"] for s in r101["internal_streams"]] == [
        "bed_1_outlet",
        "bed_2_inlet",
    ]
    streams_table = table["streams"]
    assert len(streams_table) == 23
    assert not {"Fuel gas", "Air", "S_MIXER_TO_H-101_BURNER", "Flue gas"} & set(
        streams_table
    )
    assert streams_table["S16"] == {
        "hysys_name": "S16",
        "type": "material_stream",
        "rule": "ir_id",
    }
    assert streams_table["S8"]["hysys_name"] == "Separator Gas"
    assert table["energy_streams"]["H-101"]["hysys_name"] == "Q-H-101"
    json.dumps(table)


def test_the_handle_table_resolves_a_suffix_and_refuses_a_wrong_type(
    built, names, plan
):
    operations, streams = completed_case(built, plan)
    streams = ["Column Feed_2" if s == "Column Feed" else s for s in streams]
    table = handle_table(
        names, plan, built, operations=list(operations), material_streams=streams
    )
    assert table["streams"]["S10"] == {
        "hysys_name": "Column Feed_2",
        "type": "material_stream",
        "rule": "suffix_2",
    }
    wrong = {**operations, "R-101 Bed 2": "kineticreactorop"}
    with pytest.raises(NameResolutionError, match="TypeName"):
        handle_table(
            names,
            plan,
            built,
            operations=list(operations),
            material_streams=streams,
            types=wrong,
        )
    with pytest.raises(NameResolutionError, match="V-101 Vent"):
        handle_table(
            names,
            plan,
            built,
            operations=list(operations),
            material_streams=[s for s in streams if s != "V-101 Vent"],
        )


def test_the_d0_record(built, names, plan, cs4_completion):
    species, added = check_species(
        plan.components, CS4_PACKAGE_NAMES, CS4_PACKAGE_AFTER
    )
    operations, streams = completed_case(built, plan)
    table = handle_table(
        names, plan, built, operations=list(operations), material_streams=streams
    )
    block = plan.completion_record(added)
    assert block["add_components"] == ["Benzene"]
    assert block["remove_components"] == cs4_completion["remove_components"]
    assert block["property_package"] == cs4_completion["property_package"]
    assert block["tears"] == cs4_completion["tears"]
    assert [s["unit_id"] for s in block["substitute_units"]] == ["H-101", "R-101"]
    record = d0_record(
        run_name="m1_cs4",
        run_id="r-2026-11-27-a",
        inputs={"hsc_sha256": "…", "ir": {"step7_unit_view.json": "57a57501…"}},
        preflight=plan.preflight(species),
        completion=block,
        handle_table=table,
        component_order=component_order(CS4_PACKAGE_AFTER, CS4_REQUIRED),
    )
    assert list(record) == [
        "run_name",
        "run_id",
        "inputs",
        "preflight",
        "completion",
        "handle_table",
        "component_order",
        "base_case_id",
    ]
    assert record["preflight"]["passed"] and record["base_case_id"] is None
    # the typed terms lie under completion.substitute_units[i].invariant and
    # completion.add_outlets[i].invariant, each id unique in the record
    terms = [
        t
        for key in ("substitute_units", "add_outlets")
        for entry in record["completion"][key]
        for t in entry["invariant"]
    ]
    ids = [t["id"] for t in terms]
    assert len(ids) == len(set(ids)) == 4 + 8 + 2
    assert "V-101:VapourProduct:no_flow" in ids and "R-101:quench_mixer:balance" in ids
    check_invariant(terms)
    json.dumps(record, ensure_ascii=False)


# -- the invariants as data ----------------------------------------------------------


def test_a_malformed_invariant_term_is_refused():
    good = {
        "id": "X:zero",
        "kind": "read",
        "form": "zero",
        "read": {
            "object": "stream",
            "name": "S",
            "member": "MolarFlow",
            "unit": "kgmole/h",
        },
        "tolerance": {"rule": "absolute", "value": 0.0},
        "when": ["base_case"],
    }
    check_invariant([good])
    with pytest.raises(CompletionError, match="repeated"):
        check_invariant([good, good])
    with pytest.raises(CompletionError, match="kind/form"):
        check_invariant([{**good, "form": "small"}])
    with pytest.raises(CompletionError, match="read slots"):
        check_invariant([{**good, "read": {**good["read"], "setter": "SetValue"}}])
    with pytest.raises(CompletionError, match="read slots"):
        check_invariant([{k: v for k, v in good.items() if k != "read"}])
    with pytest.raises(CompletionError, match="when"):
        check_invariant([{**good, "when": ["sometimes"]}])


def test_a_tolerance_is_a_rule_of_the_approved_form():
    read = {"object": "stream", "name": "S", "member": "MolarFlow", "unit": "kgmole/h"}
    drawn = {**read, "name": "D"}
    zero = {
        "id": "X:zero",
        "kind": "read",
        "form": "zero",
        "read": read,
        "tolerance": relative_tolerance(drawn),
        "when": ["base_case", "every_point"],
    }
    balance = {
        "id": "X:balance",
        "kind": "read",
        "form": "balance",
        "total": read,
        "parts": [drawn],
        "tolerance": relative_tolerance(read),
        "when": ["base_case"],
    }
    positive = {
        "id": "X:positive",
        "kind": "read",
        "form": "positive",
        "read": read,
        "when": ["base_case"],
    }
    check_invariant([zero, balance, positive])
    assert relative_tolerance(drawn) == {
        "rule": "relative",
        "factor": 1e-6,
        "of": drawn,
    }
    assert absolute_tolerance(0) == {"rule": "absolute", "value": 0.0}
    bad_tolerances = [
        {"rule": "relative", "factor": 1e-5, "of": drawn},  # another factor
        {"rule": "relative", "factor": True, "of": drawn},
        {"rule": "absolute", "value": -1.0},
        {"rule": "absolute", "value": float("nan")},
        {"rule": "absolute", "value": True},
        {"rule": "scaled", "value": 0.0},
        {**relative_tolerance(drawn), "unit": "kgmole/h"},  # an unknown slot
    ]
    refused = [
        ("needs a tolerance rule", {**zero, "tolerance": None}),
        *(("bad tolerance", {**zero, "tolerance": t}) for t in bad_tolerances),
        ("read slots", {**zero, "tolerance": relative_tolerance({**drawn, "x": 1})}),
        ("needs parts", {**balance, "parts": []}),
        ("holds no tolerance", {**positive, "tolerance": absolute_tolerance(0.0)}),
    ]
    for message, term in refused:
        with pytest.raises(CompletionError, match=message):
            check_invariant([term])


# -- the findings of the review of 2026-11-27 ----------------------------------------


def test_a_name_two_ir_streams_share_at_one_side_goes_to_the_one_not_stored_by_id():
    # B1: the fork stores the later of two same-named streams under its id; the
    # recycle compressor is listed first, as the fork's builder may list it
    streams = [
        ("S4", "Hydrogen", "C-1", "M-1"),
        ("S1", "Hydrogen", None, "M-1"),
        ("S2", "Mix", "M-1", "C-1"),
    ]
    graph = ir_graph(unit_view(["C-1", "M-1"], streams))
    readback = {
        "C-1": {"name": "C-1", "feeds": ["Mix"], "products": ["S4"]},
        "M-1": {"name": "M-1", "feeds": ["Hydrogen", "S4"], "products": ["Mix"]},
    }
    names = name_map(graph, readback)
    assert (names.streams["S1"].hysys_name, names.streams["S1"].rule) == (
        "Hydrogen",
        "exact",
    )
    assert (names.streams["S4"].hysys_name, names.streams["S4"].rule) == ("S4", "ir_id")


def test_an_ir_stream_the_fork_left_unattached_is_stop_b(
    cs4_graph, topology, build_data, cs4_completion
):
    # D1: Flash Gas (S17) built but attached at no unit
    readback = copy.deepcopy(topology["units"])
    readback["V-103"]["products"].remove("Flash Gas")
    data = copy.deepcopy(build_data)
    data["units"]["V-103"]["ports"]["VapourProduct"] = []
    built = built_case(data)
    with pytest.raises(NameResolutionError, match="no read-back name"):
        name_map(cs4_graph, readback, built.energy_streams)
    names = name_map(cs4_graph, readback, built.energy_streams, built.material_streams)
    assert names.unattached == ("S17",) and names.stream("S17") == "Flash Gas"
    plan = plan_completion(
        cs4_graph,
        names,
        built,
        with_roles(cs4_completion),
        CS4_REQUIRED,
        CS4_PACKAGE_NAMES,
    )
    # no vent where the IR has a stream; P2 stops on the port and on the stream
    assert [o.unit_id for o in plan.outlets] == ["V-101"]
    by_id = {q["id"]: q for q in plan.port_check.questions}
    assert list(by_id) == [
        "D0:spec_manifest:units.V-103.ports.VapourProduct",
        "D0:spec_manifest:streams.S17",
    ]
    assert by_id["D0:spec_manifest:units.V-103.ports.VapourProduct"]["targets"] == []


def test_a_subscript_matches_its_digit():
    # B6, fixed as Haochen decided on 2026-11-27: CO₂ (cs8's IR) is HYSYS's CO2,
    # so D0 neither removes CO2 nor adds CO₂
    sets = component_sets(["CO₂", "Methanol"], ["CO2", "Methanol"])
    assert (sets.add, sets.remove) == ((), ())
    assert completion.component_key("CO₂") == completion.component_key("co2")
    assert component_order(["Methanol", "CO2"], ["CO₂", "Methanol"]) == [
        "Methanol",
        "CO2",
    ]


def test_a_candidate_name_taken_by_any_species_is_not_offered():
    # B2: Benzene is the stored name of Benzene, whatever the order of the species
    required = ["Unobtainium", *CS4_REQUIRED]
    sets = component_sets(required, CS4_PACKAGE_NAMES)
    check, added = check_species(sets, CS4_PACKAGE_NAMES, CS4_PACKAGE_AFTER)
    assert added == {"Benzene": "Benzene"}
    (question,) = check.questions
    assert question["candidates"] == []


def test_a_unit_removed_by_another_substitution_is_refused_in_either_order():
    # B3: a conversion reactor whose one product feeds the burner mixer of a
    # fired heater: the heater's member removes it with the mixer
    built = built_case(
        {
            "units": {
                "R-2": {
                    "name": "R-2",
                    "type": "conversionreactorop",
                    "ports": {"Feeds": ["A"], "VapourProduct": ["B"]},
                },
                "MIX": {
                    "name": "MIX",
                    "type": "mixerop",
                    "ports": {"Feeds": ["B", "C"], "Product": ["D"]},
                },
                "H-1": {
                    "name": "H-1",
                    "type": "dynamicfiredheaterop",
                    "ports": {
                        "RadInlet": ["P"],
                        "BurnerFeed": ["D"],
                        "RadOutlet": ["Q"],
                        "CombustionProduct": ["F"],
                    },
                },
            },
            "material_streams": ["A", "B", "C", "D", "P", "Q", "F"],
        }
    )
    streams = {s: completion.NameMatch(s, "exact") for s in "ABCDPQF"}
    names = completion.NameMap({u: u for u in built.units}, streams)
    pfr = {"unit_id": "R-2", "from": "conversionreactorop", "to": "pfreactorop"}
    heater = {"unit_id": "H-1", "from": "dynamicfiredheaterop", "to": "heaterop"}
    for entries in ([pfr, heater], [heater, pfr]):
        with pytest.raises(CompletionError, match="substituted twice"):
            plan_substitutions(entries, built, names)


def test_a_none_end_must_agree_with_the_other_record():
    # B4: A says S1 goes to B; B says S1 comes from nowhere
    view = {
        "units_unit_view": [
            {"unit_id": "A", "streams_out": [{"id": "S1", "to_unit": "B"}]},
            {"unit_id": "B", "streams_in": [{"id": "S1", "from_unit": None}]},
        ]
    }
    with pytest.raises(CompletionError, match="two from_unit values"):
        ir_graph(view)


def test_a_malformed_input_is_a_completion_error():
    # B5: no KeyError or TypeError escapes the readers
    with pytest.raises(CompletionError, match="malformed"):
        ir_graph({"units_unit_view": [{"streams_in": []}]})
    with pytest.raises(CompletionError, match="malformed"):
        built_case({"units": {"X": {"name": "x"}}})
    with pytest.raises(CompletionError):
        ir_graph({"units_unit_view": None})


def test_a_filled_answer_changes_no_other_document(built, names, plan):
    # N2: questions are deep copies
    data = copy.deepcopy(load("cs4_fork_build.json"))
    data["units"]["E-105"]["ports"]["ProductStream"] = []
    _, check = plan_ports(built_case(data), plan.substitutions, names)
    preflight = completion.Preflight((check,))
    first = preflight.questions()
    first[0]["state"] = "answered"
    assert preflight.questions()[0]["state"] == "open"


def test_the_stand_in_guard_puts_the_real_names_back_after_a_test():
    # This module does not import the guard as a fixture, so the real names are
    # visible here. The guard is driven as pytest drives the fixture of the
    # executor's tests: patch, the test, then the teardown.
    import importlib

    from sketch2sim.optim.hysys import HysysSession, processes, session
    from tests.optim import standin_fork_build as standin

    # importing the stand-in changed nothing: these are the package's own objects
    assert session._dispatch_ex.__module__ == "sketch2sim.optim.hysys.session"
    assert (
        processes.WindowsProcessTable.__module__ == "sketch2sim.optim.hysys.processes"
    )
    real = {}
    for module, name in standin.GUARDED:
        real[module, name] = getattr(importlib.import_module(module), name)
    assert (
        real[standin.GUARDED[1]] is real[standin.GUARDED[2]] is real[standin.GUARDED[3]]
    )
    guard = standin.guard_real_hysys()
    next(guard)
    try:
        for module, name in standin.GUARDED:
            assert (
                getattr(importlib.import_module(module), name)
                is standin.refuse_real_hysys
            )
        with pytest.raises(standin.RealHysysRefused):
            HysysSession()
    finally:
        next(guard, None)  # the fixture's teardown
    for (module, name), obj in real.items():
        assert getattr(importlib.import_module(module), name) is obj


def test_the_relative_factor_has_one_home():
    # the stage-1 brief, point 1: the constant lives in completion.py only, once
    assert RELATIVE_TOLERANCE == 1e-6
    source = Path(completion.__file__).read_text(encoding="utf-8")
    assert source.count("1e-6") == 1
    assert "1e-06" not in source and "0.000001" not in source


def test_every_read_of_the_cs4_invariants_is_a_catalogue_read(plan):
    # skipped only when the module is absent: an error raised inside it fails here
    # (session E's brief, point h)
    import importlib.util

    if importlib.util.find_spec("sketch2sim.optim.constraints") is None:
        pytest.skip("sketch2sim.optim.constraints is not in place")
    from sketch2sim.optim.constraints import Read

    terms = [t for p in plan.substitutions for t in p.invariant]
    terms += [t for o in plan.outlets for t in o.invariant()]
    reads = []
    for term in terms:
        if term["kind"] == "read":
            reads += (
                [term["total"], *term["parts"]]
                if term["form"] == "balance"
                else [term["read"]]
            )
            tolerance = term.get("tolerance") or {}
            if tolerance.get("rule") == "relative":
                reads.append(tolerance["of"])
    # 7 checked reads, and the two reads a relative tolerance scales by
    assert len(reads) == 9
    for read in reads:
        Read(**read)
