"""Tests of D0's entry point and records (sketch2sim.optim.completion_run), stage 2.

On the stand-in (``standin_fork_build.py``) and the cs4 fixtures; no HYSYS and no
Windows process is touched (the guard ``no_real_hysys`` is autouse here). Tests write
only under ``tmp_path``. The renderings tested are the orchestrator's answers to session
B's brief of stage 2 (``orch_decisions_b_stage2.md``, 2026-11-28), decided in auto mode
for Haochen's confirmation; the points cited are that note's.
"""

from __future__ import annotations

import copy
import dataclasses
import importlib.util
import inspect
import json
import re
import threading
import types
from pathlib import Path

import pytest

from sketch2sim.optim import completion_exec, completion_run
from sketch2sim.optim.completion import (
    CompletionError,
    NameResolutionError,
    built_case,
    ir_graph,
    name_map,
    plan_completion,
)
from sketch2sim.optim.completion_exec import (
    MEMBERS,
    NAME_FROM_MANIFEST,
    NAME_RENDERED,
    RECHECK_MEMBERS,
    STAGE_2_MEMBERS,
    TAG_SKIPPED,
    TAG_WRITTEN,
    VERIFIED,
    built_case_data,
    completed_handle_table,
    create_column_specs,
    d0_estimate_writes,
    d0_resized_columns,
    d0_tags,
    inventory_diff,
    plan_build,
    planned_inventory,
    read_case,
    read_column_specs,
    recheck_handle_table,
    resize_column,
)
from sketch2sim.optim.completion_run import (
    ANSWER_KEYS,
    D0_DIR,
    IR_FILES,
    QUESTIONS_FILE,
    RECORD_FILE,
    REPORT_FILE,
    D0Timeouts,
    ForkIR,
    canonical_sha256,
    check_arguments,
    completion_copy_in,
    given_lists_problems,
    input_hashes,
    load_block,
    load_ir,
    load_json,
    read_block,
    run_d0,
    topology_energy,
    write_record,
)
from sketch2sim.optim.hysys import SessionTimeout
from sketch2sim.optim.run_folder import RunFolder, sha256_file
from tests.optim import standin_fork_build as standin
from tests.optim.standin_fork_build import (
    CASE_PATH,
    PID,
    StandinComError,
    load_inventory,
    no_real_hysys,  # noqa: F401 - the autouse guard
    standin_session,
)

FIXTURES = Path(__file__).parent / "fixtures" / "cs4"
TRACKED = FIXTURES / "cs4_completion.json"
SAMPLE = FIXTURES / "d0_record_sample.json"
REGISTRY = Path(completion_run.__file__).parent / "hysys" / "hysys_com_facts.json"

CS4_REQUIRED = ["Hydrogen", "Methane", "Benzene", "Toluene"]
E103_TEST_UTILITY = "MP Steam"
"""A test value only: the manifest's utility for E-103 waits for Haochen (session F's cs4
file, ``units.E-103.energy_stream``)."""
UTILITY_TAGS = {
    "Electricity": (None, False),
    "LP Steam": ("LP Steam", True),
    "MP Steam": ("MP Steam", True),
    "HP Steam": ("HP Steam", True),
    "Cooling Water": ("Cooling Water", True),
    "Fired Heat": ("Fired Heat (1000)", True),
}
"""Each utility's ``(hysys_utility_tag, needs_tag)`` as session F's ``d0_arguments`` hands
it: the template workbook's ``hysys_utility_tag`` column and the settings catalogue's
``needs_tag`` (``test_the_contract_with_session_fs_manifest_model`` checks them against
both). A utility not listed here takes its own name as its tag, a test value."""


def energy_argument(utility, hysys_name, **changed):
    """One unit's energy argument in point 3's shape of 2026-11-28: ``{utility,
    hysys_utility_tag, needs_tag, hysys_name}``."""
    tag, needs = UTILITY_TAGS.get(utility, (utility, True))
    argument = {
        "utility": utility,
        "hysys_utility_tag": tag,
        "needs_tag": needs,
        "hysys_name": hysys_name,
    }
    argument.update(changed)
    return argument


CS4_ENERGY_ARGS = {
    "P-101A/B": energy_argument("Electricity", "Q-P-101AB"),
    "E-101": energy_argument("HP Steam", "Q-E-101"),
    "H-101": energy_argument("Fired Heat", "Q-H-101"),
    "C-101A/B": energy_argument("Electricity", "Q-C-101AB"),
    "E-102": energy_argument("Cooling Water", "Q-E-102"),
    "E-103": energy_argument(E103_TEST_UTILITY, "Q-E-103"),
    "E-105": energy_argument("Cooling Water", "Q-E-105"),
}
"""Point 13, item 4, as session F's ``d0_arguments`` hands it for cs4 (its file's names
and utilities: probe 11's names, the workbook's utility names and HYSYS tags)."""
CS4_SPECS = [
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
]
CS4_COLUMNS = {"T-101": {"specs": CS4_SPECS, "stages": 25, "feed_stage": 12}}
"""Point 13, items 3 and 6 (session F's cs4 file: the two specs, 25 stages, the feed at
stage 12)."""
TEMPLATE_SPECS = {"T-101": list(standin.TEMPLATE_SPECS)}
"""T-101's specifications on the fork's build, as the read before planning gives them."""
RUN_ID = "20261128T060000Z-abc123"
BUILD_BYTES = b"the fork's build"
TASK_2_KEYS = ("recycles", "tags", "columns", "completed_case")
"""The keys of d0_record.json whose values the write side reads (stage 2b)."""


def load(name: str):
    return json.loads((FIXTURES / name).read_text(encoding="utf-8"))


def timeouts(**changed) -> D0Timeouts:
    values = {f.name: 60.0 for f in dataclasses.fields(D0Timeouts)}
    values.update(changed)
    return D0Timeouts(**values)


def fixture_ir() -> ForkIR:
    files = {name: sha256_file(FIXTURES / name) for name in IR_FILES}
    return ForkIR(load("step7_unit_view.json"), load("step9_topology.json"), files)


@pytest.fixture(scope="module")
def graph():
    return ir_graph(load("step7_unit_view.json"))


@pytest.fixture(scope="module")
def topology():
    return load("step9_topology.json")


@pytest.fixture()
def block():
    return load_block(TRACKED)


@pytest.fixture()
def reading():
    session, _ = standin_session()
    return read_case(session)


@pytest.fixture()
def names(graph, topology, reading):
    energy = [e for _, e in topology["energy"]]
    return name_map(
        graph, topology["units"], energy, material_streams=reading.material_streams
    )


@pytest.fixture()
def built(reading, names):
    return built_case(built_case_data(reading, names.units))


@pytest.fixture()
def plan(graph, names, built, block, reading):
    return plan_completion(
        graph, names, built, block.data, CS4_REQUIRED, reading.components
    )


def make_build(
    reading, names, built, plan, block, energy=None, columns=None, column_specs=None
):
    return plan_build(
        reading,
        names,
        built,
        plan,
        energy_units=block.energy_units,
        tears=block.tears,
        energy_streams=CS4_ENERGY_ARGS if energy is None else energy,
        columns=CS4_COLUMNS if columns is None else columns,
        column_specs=TEMPLATE_SPECS if column_specs is None else column_specs,
    )


@pytest.fixture()
def build(reading, names, built, plan, block):
    return make_build(reading, names, built, plan, block)


def completed_inventory(plan, build):
    """The stand-in's inventory edited to the completed case the plan and the build
    describe: what the write side of stage 2 makes, as names, TypeNames and ports."""
    data = load_inventory()
    removed_ops = {o for p in plan.substitutions for o in p.remove_operations}
    removed = {s for p in plan.substitutions for s in p.remove_streams}
    removed_energy = {e for p in plan.substitutions for e in p.remove_energy_streams}
    operations = [op for op in data["operations"] if op["name"] not in removed_ops]
    for sub in plan.substitutions:
        for obj in sub.objects:
            if obj.type == "heaterop":
                ports = {"FeedStream": obj.feeds[0], "ProductStream": obj.products[0]}
            else:
                ports = {"Feeds": list(obj.feeds), "Product": obj.products[0]}
            operations.append(
                {
                    "name": obj.hysys_name,
                    "type": obj.type,
                    "attached_feeds": list(obj.feeds),
                    "attached_products": list(obj.products),
                    "ports": ports,
                }
            )
    by_name = {op["name"]: op for op in operations}
    for outlet in plan.outlets:
        op = by_name[outlet.unit_name]
        op["attached_products"].append(outlet.hysys_name)
        op["ports"][outlet.port] = outlet.hysys_name
    for energy in build.energy:
        by_name[energy.operation]["attached_feeds"].append(energy.hysys_name)
    for rcy in build.recycles:
        op = by_name[rcy.destination]
        swap = {rcy.tear: rcy.estimate}
        op["attached_feeds"] = [swap.get(s, s) for s in op["attached_feeds"]]
        held = op["ports"][rcy.port]
        op["ports"][rcy.port] = (
            [swap.get(s, s) for s in held] if isinstance(held, list) else rcy.estimate
        )
        operations.append(
            {
                "name": rcy.recycle_unit,
                "type": "recycle",
                "attached_feeds": [rcy.tear],
                "attached_products": [rcy.estimate],
                "ports": {"FeedStream": rcy.tear, "ProductStream": rcy.estimate},
            }
        )
    data["operations"] = operations
    data["material_streams"] = [
        *(s for s in data["material_streams"] if s not in removed),
        *(s for p in plan.substitutions for _, s in p.internal_streams),
        *(o.hysys_name for o in plan.outlets),
        *(r.estimate for r in build.recycles),
    ]
    data["energy_streams"] = [
        *(e for e in data["energy_streams"] if e not in removed_energy),
        *(e.hysys_name for e in build.energy),
    ]
    return data


SPEC_HANDLES = {
    "T-101": [
        {"name": "Benzene Purity", "type": "clmcompfracspec", "rule": "exact"},
        {"name": "Benzene Recovery", "type": "clmcomprecoveryspec", "rule": "exact"},
    ]
}


def run_folder_with_build(tmp_path):
    """A run folder with the build's copy under fork/outputs and the fork's IR under
    fork/logs, as run 2's driver leaves it (point 17)."""
    folder = RunFolder(tmp_path, "m1_cs4")
    case = folder.path / CASE_PATH
    case.parent.mkdir(parents=True)
    case.write_bytes(BUILD_BYTES)
    folder.fork_log_dir.mkdir(parents=True)
    for name in IR_FILES:
        (folder.fork_log_dir / name).write_bytes((FIXTURES / name).read_bytes())
    return folder, case


# -- the tracked cs4 block (point 9) ------------------------------------------------------


def test_the_tracked_block_is_the_completion_value_without_d0s_lists(block):
    raw = load_json(TRACKED)
    assert list(raw) == [
        "property_package",
        "substitute_units",
        "energy_streams",
        "tears",
        "preflight",
    ]  # no wrapper, no _fixture, no $ref, and none of the three D0 lists
    assert block.given_lists == {}
    r101 = next(e for e in raw["substitute_units"] if e["unit_id"] == "R-101")
    assert r101["streams"] == {"feed": "S6", "cold_shot": "S7", "product": "S9"}
    assert r101["internal_streams"] == {
        "bed_1_outlet": "R-101 Bed 1 Outlet",
        "bed_2_inlet": "R-101 Bed 2 Inlet",
    }
    assert block.energy_units == (
        "P-101A/B",
        "E-101",
        "H-101",
        "C-101A/B",
        "E-102",
        "E-103",
        "E-105",
    )
    assert block.tears == (("S8", "RCY-1"), ("S11", "RCY-2"))
    assert block.package == "SRK"


def agree(given, copy_, where="completion"):
    """Every value both hold is equal; a mapping is compared on its common keys."""
    if isinstance(given, dict) and isinstance(copy_, dict):
        for key in set(given) & set(copy_):
            yield from agree(given[key], copy_[key], f"{where}.{key}")
    elif isinstance(given, list) and isinstance(copy_, list):
        if len(given) != len(copy_):
            yield f"{where}: {len(given)} items, and the copy {len(copy_)}"
        for i, (a, b) in enumerate(zip(given, copy_)):
            yield from agree(a, b, f"{where}[{i}]")
    elif given != copy_:
        yield f"{where}: {given!r} != {copy_!r}"


def test_the_tracked_block_agrees_with_the_schemas_structural_copy():
    # point 9: wherever both hold a value (completion_block.json drops the prose)
    copy_ = load("completion_block.json")
    copy_.pop("_fixture")
    assert list(agree(load_json(TRACKED), copy_)) == []


def test_the_tracked_block_plans_the_cs4_completion(plan):
    assert plan.preflight().stopped is False
    assert [o.hysys_name for o in plan.outlets] == ["V-101 Vent"]
    two_beds = next(p for p in plan.substitutions if p.unit_id == "R-101")
    assert [o.hysys_name for o in two_beds.objects] == [
        "R-101 Bed 1",
        "R-101 Quench Mixer",
        "R-101 Bed 2",
    ]
    assert list(plan.components.add) == ["Benzene"]


def test_the_block_offers_session_f_its_plain_values(block):
    assert block.beds == {"R-101": ["R-101 Bed 1", "R-101 Quench Mixer", "R-101 Bed 2"]}
    assert block.recycles == {"RCY-1": "S8", "RCY-2": "S11"}
    mapping = block.mapping()
    mapping["tears"].clear()  # a copy: the block is unchanged
    assert len(block.data["tears"]) == 2


def workbook_utilities():
    """The utilities table as run 2's driver hands it to session F's ``d0_arguments``:
    the template workbook's ``hysys_utility_tag`` and the catalogue's ``needs_tag``."""
    from sketch2sim.optim.settings import loader
    from sketch2sim.optim.settings.catalogue import UTILITY_RULES

    content = loader.read_workbook(loader.TEMPLATE_PATH)
    return {
        row.get("utility"): {
            "hysys_utility_tag": row.get("hysys_utility_tag"),
            "needs_tag": UTILITY_RULES[row.get("utility")].needs_tag,
        }
        for row in content.wide["tbl_utilities"]
    }


def test_the_contract_with_session_fs_manifest_model(block):
    # point 9: F's assembler takes B's block as a mapping; the driver or a test calls
    # both, and neither module imports the other (skipped only on an ImportError).
    # Point 3's argument of 2026-11-28: F hands each unit's HYSYS tag and needs_tag.
    try:
        from sketch2sim.optim import spec_manifest

        utilities = workbook_utilities()
    except ImportError as error:
        pytest.skip(f"session F's model or the settings package is absent: {error}")
    for utility, (
        tag,
        needs,
    ) in UTILITY_TAGS.items():  # the test table is the workbook's
        assert utilities[utility]["needs_tag"] is needs, utility
        if needs:
            assert utilities[utility]["hysys_utility_tag"] == tag, utility
    rest = load_json(FIXTURES.parent / "cs4_inputs" / "spec_manifest.json")
    manifest = spec_manifest.assemble(rest, block.mapping())
    assert manifest["completion"] == block.mapping()
    spec = spec_manifest.parse_specification(rest)
    spec_manifest.check_completion(
        spec, beds=block.beds, tears=block.recycles, energy_units=block.energy_units
    )
    # F's hand-over is point 13's list; with E-103's utility filled (it waits for
    # Haochen in F's file) it passes D0's own checks
    filled = copy.deepcopy(rest)
    filled["units"]["E-103"]["energy_stream"]["utility"] = E103_TEST_UTILITY
    handed = spec_manifest.d0_arguments(
        spec_manifest.parse_specification(filled),
        energy_units=block.energy_units,
        utilities=utilities,
    )
    check_arguments(
        block,
        ir_graph(load("step7_unit_view.json")),
        required=CS4_REQUIRED,
        package="SRK",
        columns=handed["columns"],
        energy_streams=handed["energy_streams"],
    )
    assert handed["energy_streams"] == CS4_ENERGY_ARGS
    assert handed["columns"] == CS4_COLUMNS


def test_the_contract_with_session_es_design_basis_reader(block, graph):
    if importlib.util.find_spec("sketch2sim.optim.design_basis") is None:
        pytest.skip("sketch2sim.optim.design_basis is not in place")
    from sketch2sim.optim.design_basis import load_design_basis

    basis = load_design_basis(FIXTURES.parent / "cs4_inputs" / "design_basis.json")
    required = list(basis.components.required)
    package = basis.property_package.name
    assert (required, package) == (CS4_REQUIRED, "SRK")
    check_arguments(
        block,
        graph,
        required=required,
        package=package,
        columns=CS4_COLUMNS,
        energy_streams=CS4_ENERGY_ARGS,
    )


def test_the_record_file_is_the_one_the_register_reads():
    if importlib.util.find_spec("sketch2sim.optim.register") is None:
        pytest.skip("sketch2sim.optim.register is not in place")
    from sketch2sim.optim.register import TERMS_FILE

    assert RECORD_FILE == TERMS_FILE


# -- the block reader ---------------------------------------------------------------------


@pytest.mark.parametrize(
    "change, message",
    [
        (lambda b: b.update(component_order=[]), "unknown keys"),
        (lambda b: b.update(column_units={"V-102": "condenser"}), "answer keys"),
        (lambda b: b.update(component_names={"Benzene": "C6H6"}), "answer keys"),
        (lambda b: b["energy_streams"].append({"unit_id": "E-101"}), "twice"),
        (lambda b: b["energy_streams"][0].update(utility="x"), "unknown keys"),
        (lambda b: b["tears"][1].update(recycle_unit="RCY-1"), "twice"),
        (lambda b: b["tears"][1].update(recycle_unit="rcy-1"), "twice"),
        (lambda b: b["tears"][1].update(stream_id="S8"), "twice"),
        (lambda b: b["tears"][0].pop("recycle_unit"), "recycle_unit"),
        (lambda b: b["property_package"].pop("to"), "property_package.to"),
        (lambda b: b.pop("property_package"), "property_package"),
        (lambda b: b["property_package"].update(note="x"), "unknown keys"),
        (lambda b: b["substitute_units"][0].update(note="x"), "unknown keys"),
        (lambda b: b["substitute_units"][1].pop("unit_id"), "unit_id"),
        (lambda b: b.update(preflight="P1"), "preflight"),
        (lambda b: b.update(tears={}), "must be a list"),
        (lambda b: b.update(add_components="Benzene"), "a list of names"),
        (lambda b: b.update(add_outlets="V-101 Vent"), "add_outlets"),
        (
            lambda b: b.update(add_outlets=[{"unit_id": ["V-101"], "outlet": "x"}]),
            "unit_id",
        ),
    ],
)
def test_the_reader_refuses_what_d0_cannot_read(change, message):
    data = load_json(TRACKED)
    change(data)
    with pytest.raises(CompletionError, match=message):
        read_block(data)


def test_the_answer_keys_are_p1s_and_p3s_targets():
    assert ANSWER_KEYS == ("column_units", "component_names")


def test_the_reader_keeps_the_d0_lists_a_block_holds():
    data = load_json(TRACKED)
    data["add_components"] = ["Benzene"]
    assert read_block(data).given_lists == {"add_components": ["Benzene"]}


@pytest.mark.parametrize(
    "content, message",
    [
        (b'{"tears": [], "tears": []}', "twice"),
        (b'{"tears": [{"estimate": {"T": NaN}}]}', "NaN"),
        (b'{"tears": [{"estimate": {"T": Infinity}}]}', "Infinity"),
        (b'{"tears": [{"estimate": {"T": 1e999}}]}', "not a finite number"),
        (b"{", "not JSON"),
        (b'{"tears": "\xff"}', "not UTF-8"),
    ],
)
def test_the_file_is_read_strictly(tmp_path, content, message):
    path = tmp_path / "block.json"
    path.write_bytes(content)
    with pytest.raises(CompletionError, match=message):
        load_block(path)


def test_the_ir_files_are_read_from_the_fork_copy_with_their_hashes(tmp_path):
    folder, _ = run_folder_with_build(tmp_path)
    ir = load_ir(folder)
    assert ir.unit_view == load("step7_unit_view.json")
    assert ir.topology == load("step9_topology.json")
    for name in IR_FILES:
        assert ir.files[name] == sha256_file(folder.fork_log_dir / name)
    assert ir == fixture_ir()


def test_a_null_list_of_step_9_reads_as_empty():
    topology = load("step9_topology.json")
    topology["units"]["V-101"]["products"] = None  # as name_map reads it
    assert topology_energy(topology) == ["E-R-101 Reactor"]


@pytest.mark.parametrize(
    "change, message",
    [
        (lambda t: t.pop("units"), "no 'units'"),
        (lambda t: t["units"]["V-101"].pop("name"), "has no name"),
        (lambda t: t["units"]["V-101"].update(feeds="Toluene"), "no list"),
        (lambda t: t.update(energy=[["R-101"]]), "pairs"),
    ],
)
def test_a_malformed_topology_is_refused(change, message):
    topology = load("step9_topology.json")
    change(topology)
    with pytest.raises(CompletionError, match=message):
        topology_energy(topology)


# -- the checks before the case opens --------------------------------------------------


def checked(block, graph, **changed):
    arguments = {
        "required": CS4_REQUIRED,
        "package": "SRK",
        "columns": CS4_COLUMNS,
        "energy_streams": CS4_ENERGY_ARGS,
    }
    arguments.update(changed)
    check_arguments(block, graph, **arguments)


def test_the_cs4_arguments_pass_the_checks(block, graph):
    checked(block, graph)


def without(mapping, key):
    out = copy.deepcopy(mapping)
    out.pop(key)
    return out


def with_spec(**changed):
    specs = copy.deepcopy(CS4_SPECS)
    specs[0].update(changed)
    return {"T-101": {**CS4_COLUMNS["T-101"], "specs": specs}}


def energy(**changed):
    return {**CS4_ENERGY_ARGS, **changed}


@pytest.mark.parametrize(
    "changed, message",
    [
        ({"package": "Peng-Robinson"}, "check \\(i\\)"),
        ({"package": ""}, "must be a name"),
        ({"energy_streams": without(CS4_ENERGY_ARGS, "E-103")}, "all are required"),
        (
            {"energy_streams": energy(**{"E-104": energy_argument("x", None)})},
            "lacks",
        ),
        (
            {"energy_streams": energy(**{"E-103": energy_argument("", None)})},
            "no utility",
        ),
        ({"energy_streams": energy(**{"E-103": None})}, "utility, hysys_utility_tag"),
        (
            {"energy_streams": energy(**{"E-103": energy_argument("x", "")})},
            "a name or null",
        ),
        (
            {
                "energy_streams": energy(
                    **{"E-103": {"utility": "x", "hysys_name": None}}
                )
            },
            "utility, hysys_utility_tag, needs_tag, hysys_name",
        ),
        (
            {
                "energy_streams": energy(
                    **{"E-103": energy_argument("x", None, tag="y")}
                )
            },
            "utility, hysys_utility_tag",
        ),
        (
            {
                "energy_streams": energy(
                    **{"E-103": energy_argument("x", None, needs_tag=1)}
                )
            },
            "needs_tag must be true or false",
        ),
        (
            {
                "energy_streams": energy(
                    **{"E-103": energy_argument("x", None, hysys_utility_tag=None)}
                )
            },
            "needs a HYSYS tag",
        ),
        (
            {
                "energy_streams": energy(
                    **{"E-103": energy_argument("x", None, hysys_utility_tag=" ")}
                )
            },
            "never an untagged stream",
        ),
        (
            {
                "energy_streams": energy(
                    **{
                        "P-101A/B": energy_argument(
                            "Electricity", None, hysys_utility_tag="Power"
                        )
                    }
                )
            },
            "given for a utility that needs no tag",
        ),
        (
            {"energy_streams": energy(**{"E-103": energy_argument("x", "q-e-101")})},
            "given for 'E-101' and 'E-103'",
        ),
        ({"columns": {"T-101": {**CS4_COLUMNS["T-101"], "stages": 0}}}, "whole"),
        ({"columns": {"T-101": {**CS4_COLUMNS["T-101"], "feed_stage": 26}}}, "whole"),
        ({"columns": {"T-101": {**CS4_COLUMNS["T-101"], "stages": 25.0}}}, "whole"),
        ({"columns": {"T-101": {**CS4_COLUMNS["T-101"], "stages": True}}}, "whole"),
        (
            {"columns": {"T-101": without(CS4_COLUMNS["T-101"], "specs")}},
            "specs, stages",
        ),
        (
            {"columns": {"T-101": {**CS4_COLUMNS["T-101"], "pressures": [230, 260]}}},
            "specs, stages",
        ),
        ({"columns": {"T-102": CS4_COLUMNS["T-101"]}}, "no IR unit"),
        ({"columns": with_spec(type="clmtempspec")}, "binds only"),
        ({"columns": with_spec(type="clmcomprecoveryspec")}, "one of each"),
        (
            {"columns": {"T-101": {**CS4_COLUMNS["T-101"], "specs": []}}},
            "one of each",
        ),
        ({"columns": with_spec(component="Biphenyl")}, "not a required species"),
        ({"columns": with_spec(name="benzene recovery")}, "named twice"),
        ({"columns": with_spec(draw="")}, "empty or non-text"),
        ({"required": "Benzene"}, "a list of names"),
        ({"required": None}, "a list of names"),
        ({"required": ["Benzene", "benzene", "Toluene"]}, "components.required"),
    ],
)
def test_the_checks_refuse_before_the_case_opens(block, graph, changed, message):
    with pytest.raises(CompletionError, match=message):
        checked(block, graph, **changed)


def test_a_recycle_with_an_ir_units_id_is_refused(graph):
    data = load_json(TRACKED)
    data["tears"][0]["recycle_unit"] = "V-102"
    with pytest.raises(CompletionError, match="the id of an IR unit"):
        checked(read_block(data), graph)


def test_an_energy_unit_the_block_replaces_by_several_objects_is_refused(graph):
    data = load_json(TRACKED)
    data["energy_streams"].append({"unit_id": "R-101"})
    data["energy_streams"].append({"unit_id": "E-999"})
    block = read_block(data)
    arguments = {
        **CS4_ENERGY_ARGS,
        "R-101": energy_argument("x", None),
        "E-999": energy_argument("x", None),
    }
    with pytest.raises(CompletionError) as error:
        checked(block, graph, energy_streams=arguments)
    assert "'R-101', which the block replaces by several objects" in str(error.value)
    assert "'E-999', which is no IR unit" in str(error.value)


def test_a_tear_that_is_no_ir_stream_is_left_to_p4(block, graph):
    # stage 1's approved check_tears: an unknown tear fails P4, which is stop (b)
    data = load_json(TRACKED)
    data["tears"][1]["stream_id"] = "S99"
    checked(read_block(data), graph)


def test_the_timeouts_have_no_default_and_must_be_positive():
    for item in dataclasses.fields(D0Timeouts):
        assert item.default is dataclasses.MISSING
        assert item.default_factory is dataclasses.MISSING
    with pytest.raises(TypeError):
        D0Timeouts()  # every deadline is a required argument
    for bad in (0, -1.0, float("nan"), float("inf"), None, True, "60"):
        with pytest.raises(ValueError, match="positive"):
            timeouts(tags_s=bad)
    t = timeouts()
    assert t.total() == 60.0 * (len(dataclasses.fields(D0Timeouts)) + 1)
    assert set(t.record()) == {f.name for f in dataclasses.fields(D0Timeouts)}


def test_the_entry_point_has_no_defaults():
    parameters = inspect.signature(run_d0).parameters
    assert all(p.default is inspect.Parameter.empty for p in parameters.values())


def hashed(case, given_block, **changed):
    values = {
        "case_path": case,
        "case_name": CASE_PATH,
        "ir": fixture_ir(),
        "block": given_block,
        "required": CS4_REQUIRED,
        "package": "SRK",
        "columns": CS4_COLUMNS,
        "energy_streams": CS4_ENERGY_ARGS,
        "timeouts": timeouts(),
    }
    values.update(changed)
    return input_hashes(**values)


def test_the_inputs_are_hashed_with_the_version(tmp_path, block):
    case = tmp_path / "build.hsc"
    case.write_bytes(BUILD_BYTES)
    first = hashed(case, block)
    assert first == hashed(case, block)  # deterministic
    assert first["d0_version"] == completion_run.D0_VERSION
    assert set(first["hashes"]) == {
        "case",
        "unit_view",
        "topology",
        "completion_block",
        "design_basis",
        "arguments",
    }
    # the build's copy and the IR files by their bytes (the approved record shape)
    assert first["hashes"]["case"] == sha256_file(case)
    assert first["hashes"]["unit_view"] == sha256_file(
        FIXTURES / "step7_unit_view.json"
    )
    assert first["hashes"]["topology"] == sha256_file(FIXTURES / "step9_topology.json")
    assert first["timeouts"] == timeouts().record()
    assert canonical_sha256({"a": 1, "b": [2]}) == canonical_sha256({"b": [2], "a": 1})
    with pytest.raises(CompletionError, match="plain JSON"):
        canonical_sha256({"x": float("nan")})


def other_block(block):
    data = block.mapping()
    data["tears"][0]["estimate"]["T"] = 40
    return read_block(data)


def other_ir():
    ir = fixture_ir()
    return dataclasses.replace(ir, files={**ir.files, "step7_unit_view.json": "0" * 64})


@pytest.mark.parametrize(
    "changed",
    [
        lambda block: {"block": other_block(block)},
        lambda block: {"ir": other_ir()},
        lambda block: {"required": CS4_REQUIRED[::-1]},
        lambda block: {"package": "Peng-Robinson"},
        lambda block: {"columns": {"T-101": {**CS4_COLUMNS["T-101"], "stages": 26}}},
        lambda block: {
            "energy_streams": energy(**{"E-103": energy_argument("LP Steam", None)})
        },
    ],
)
def test_each_input_changes_the_key(tmp_path, block, changed):
    case = tmp_path / "build.hsc"
    case.write_bytes(BUILD_BYTES)
    assert (
        hashed(case, block, **changed(block))["sha256"] != hashed(case, block)["sha256"]
    )


def test_the_version_changes_the_key_and_the_identity_and_timeouts_do_not(
    tmp_path, block, monkeypatch
):
    case = tmp_path / "build.hsc"
    case.write_bytes(BUILD_BYTES)
    first = hashed(case, block)["sha256"]
    assert hashed(case, block, timeouts=timeouts(open_s=1.0))["sha256"] == first
    assert hashed(case, block, case_name="elsewhere.hsc")["sha256"] == first
    case.write_bytes(b"another build")
    assert hashed(case, block)["sha256"] != first
    case.write_bytes(BUILD_BYTES)
    monkeypatch.setattr(completion_run, "D0_VERSION", "m1-d0-stage2-x")
    assert hashed(case, block)["sha256"] != first


# -- the checks at planning, before any write ---------------------------------------------


def test_the_given_lists_equal_to_the_plan_pass(plan):
    # completion_block.json holds the schemas' three lists (its add_outlets entry has
    # no port, so only the slots it holds are compared)
    schemas = load("completion_block.json")
    given = {
        k: schemas[k] for k in ("add_components", "remove_components", "add_outlets")
    }
    assert given_lists_problems(given, plan) == []
    with_prose = copy.deepcopy(given)
    with_prose["add_outlets"][0].update(
        reason="prose", status="prose", port="VapourProduct"
    )
    with_prose["add_components"] = ["benzene"]  # compared on the component key
    with_prose["remove_components"] = with_prose["remove_components"][::-1]
    assert given_lists_problems(with_prose, plan) == []


@pytest.mark.parametrize(
    "given, message",
    [
        ({"add_components": ["Benzene", "Biphenyl"]}, "D0 computes"),
        ({"add_components": ["Toluene"]}, "D0 computes"),
        ({"add_components": ["Benzene", "benzene"]}, "twice"),
        ({"remove_components": ["Ethane"]}, "D0 computes"),
        (
            {
                "remove_components": [
                    "Ethane",
                    "Propane",
                    "n-Butane",
                    "Nitrogen",
                    "Methane",
                ]
            },
            "D0 computes",
        ),
        (
            {"remove_components": ["ethane", "Propane", "n-Butane", "Nitrogen", "Air"]},
            "D0 computes",
        ),
        ({"add_outlets": []}, "lacks"),
        (
            {
                "add_outlets": [
                    {"unit_id": "V-101", "outlet": "vapour", "hysys_name": "Vent"}
                ]
            },
            "hysys_name",
        ),
        ({"add_outlets": [{"unit_id": "V-102", "outlet": "vapour"}]}, "does not add"),
        (
            {
                "add_outlets": [
                    {"unit_id": "V-101", "outlet": "vapour", "port": "LiquidProduct"}
                ]
            },
            "port",
        ),
        ({"add_outlets": [{"unit_id": "V-101", "outlet": "vapour", "x": 1}]}, "x is 1"),
        (
            {
                "add_outlets": [
                    {"unit_id": "V-101", "outlet": "vapour"},
                    {"unit_id": "V-101", "outlet": "vapour"},
                ]
            },
            "twice",
        ),
    ],
)
def test_a_stale_given_list_is_refused(plan, given, message):
    problems = given_lists_problems(given, plan)
    assert problems and any(re.search(message, p) for p in problems), problems


def test_the_build_on_cs4_takes_the_manifests_names(build):
    energy = {e.unit_id: (e.operation, e.hysys_name, e.source) for e in build.energy}
    assert energy["H-101"] == ("H-101 Feed Heater", "Q-H-101", NAME_FROM_MANIFEST)
    assert energy["P-101A/B"] == ("P-101AB Toluene Feed Pumps", "Q-P-101AB", "manifest")
    assert [e.utility for e in build.energy] == [
        CS4_ENERGY_ARGS[u]["utility"] for u in energy
    ]
    assert {e.unit_id: (e.tag, e.needs_tag) for e in build.energy} == {
        u: (a["hysys_utility_tag"], a["needs_tag"]) for u, a in CS4_ENERGY_ARGS.items()
    }
    assert build.energy[0].tag is None  # P-101A/B: Electricity needs no tag
    rcy1, rcy2 = build.recycles
    assert (rcy1.recycle_unit, rcy1.tear, rcy1.estimate) == (
        "RCY-1",
        "Separator Gas",
        "Separator Gas RCY",
    )
    assert (rcy1.destination, rcy1.port, rcy1.collection) == (
        "C-101AB Recycle Gas Compressor",
        "FeedStream",
        False,
    )
    assert (rcy2.tear, rcy2.estimate, rcy2.destination, rcy2.port, rcy2.collection) == (
        "Column Bottoms",
        "Column Bottoms RCY",
        "V-101 Toluene Storage Drum",
        "Feeds",
        True,
    )
    (column,) = build.columns
    assert (column.hysys_name, column.feed, column.feeder, column.feeder_port) == (
        "T-101 Benzene Column",
        "Column Feed",
        "E-103 Tower Feed Heater",
        "ProductStream",
    )
    assert (column.tray_section, column.stages, column.feed_stage) == (
        "Main Tower",
        25,
        12,
    )
    assert [s.name for s in column.specs] == ["Benzene Purity", "Benzene Recovery"]


def test_without_given_names_the_energy_streams_take_probe_11s_rendering(
    reading, names, built, plan, block
):
    bare = {u: {**a, "hysys_name": None} for u, a in CS4_ENERGY_ARGS.items()}
    build = make_build(reading, names, built, plan, block, energy=bare)
    assert [e.hysys_name for e in build.energy] == [
        "Q-P-101AB",
        "Q-E-101",
        "Q-H-101",
        "Q-C-101AB",
        "Q-E-102",
        "Q-E-103",
        "Q-E-105",
    ]
    assert {e.source for e in build.energy} == {NAME_RENDERED}


def test_the_given_names_are_reserved_before_any_rendering(
    reading, names, built, plan, block
):
    # point 5: the manifest's names are data; a rendering takes ' 2' when a given name
    # holds it, whichever unit comes first in the block
    arguments = copy.deepcopy(CS4_ENERGY_ARGS)
    arguments["P-101A/B"]["hysys_name"] = None  # renders Q-P-101AB, first in the block
    arguments["E-101"]["hysys_name"] = "Q-P-101AB"  # given to a later unit
    build = make_build(reading, names, built, plan, block, energy=arguments)
    planned = {e.unit_id: (e.hysys_name, e.source) for e in build.energy}
    assert planned["E-101"] == ("Q-P-101AB", NAME_FROM_MANIFEST)
    assert planned["P-101A/B"] == ("Q-P-101AB 2", NAME_RENDERED)
    arguments["E-102"]["hysys_name"] = "Toluene"  # a material stream of the case
    with pytest.raises(CompletionError, match="'Toluene' given for 'E-102' is taken"):
        make_build(reading, names, built, plan, block, energy=arguments)


def planned_on(data, graph, topology, block, tears=None, columns=None, specs=None):
    """plan_build on a stand-in inventory, with the block's tears replaced if given."""
    session, _ = standin_session(data, check=False)
    reading = read_case(session)
    energy = [e for _, e in topology["energy"]]
    names = name_map(
        graph, topology["units"], energy, material_streams=reading.material_streams
    )
    built = built_case(built_case_data(reading, names.units))
    entries = block.mapping()
    if tears is not None:
        entries["tears"] = tears
    current = read_block(entries)
    plan = plan_completion(
        graph, names, built, current.data, CS4_REQUIRED, reading.components
    )
    return make_build(
        reading, names, built, plan, current, columns=columns, column_specs=specs
    )


def test_the_build_refuses_what_d0_cannot_place(graph, topology, block):
    data = load_inventory()
    pump = next(op for op in data["operations"] if op["name"].startswith("P-101"))
    data["energy_streams"].append("Q-Pump")
    pump["attached_feeds"].append("Q-Pump")
    with pytest.raises(CompletionError, match="holds the energy stream 'Q-Pump'"):
        planned_on(data, graph, topology, block)
    tears = copy.deepcopy(block.data["tears"])
    tears[1]["stream_id"] = "S10"  # Column Feed enters T-101's Feeds
    with pytest.raises(CompletionError, match="through 'Feeds'") as error:
        planned_on(load_inventory(), graph, topology, block, tears=tears)
    assert "or is a tear" in str(error.value)  # and T-101's feed is then a tear
    tears = copy.deepcopy(block.data["tears"])
    tears[1]["recycle_unit"] = "e-101 feed preheater"  # an operation's name
    with pytest.raises(CompletionError, match="Recycle name"):
        planned_on(load_inventory(), graph, topology, block, tears=tears)
    with pytest.raises(CompletionError, match="the arguments give"):
        planned_on(load_inventory(), graph, topology, block, columns={})


def test_a_tear_on_a_reactors_feeds_is_refused(graph, topology):
    # point 1: Feeds.Remove and Feeds.Add are verified on vessels and mixers only
    data = load_json(TRACKED)
    data["substitute_units"] = [data["substitute_units"][0]]  # R-101 stays
    data["tears"][0]["stream_id"] = "S6"  # Heated Feed enters R-101's Feeds
    block = read_block(data)
    with pytest.raises(CompletionError, match="conversionreactorop.*'Feeds'"):
        planned_on(load_inventory(), graph, topology, block)


def test_the_build_refuses_an_energy_stream_d0_cannot_attach(
    reading, names, built, plan, graph, topology
):
    data = load_json(TRACKED)
    data["energy_streams"] += [{"unit_id": "R-101"}, {"unit_id": "V-103"}]
    block = read_block(data)
    arguments = {
        **CS4_ENERGY_ARGS,
        "R-101": energy_argument("x", None),
        "V-103": energy_argument("x", None),
    }
    with pytest.raises(CompletionError) as error:
        make_build(reading, names, built, plan, block, energy=arguments)
    assert "'R-101' of energy_streams is no single operation" in str(error.value)
    assert "'V-103' is a flashtank" in str(error.value)


def test_a_taken_estimate_name_gets_a_number(graph, topology, block):
    data = load_inventory()
    data["material_streams"].append("Separator Gas RCY")
    build = planned_on(data, graph, topology, block)
    assert build.recycles[0].estimate == "Separator Gas RCY 2"


def test_the_build_refuses_a_taken_specification_name_and_a_wrong_draw(
    reading, names, built, plan, block
):
    specs = {"T-101": [*TEMPLATE_SPECS["T-101"], "benzene purity"]}
    with pytest.raises(CompletionError, match="named 'Benzene Purity' already"):
        make_build(reading, names, built, plan, block, column_specs=specs)
    columns = with_spec(draw="Column Feed")
    with pytest.raises(
        CompletionError, match="draws 'Column Feed', which is no product"
    ):
        make_build(reading, names, built, plan, block, columns=columns)


# -- the handle table of the completed case (point 11) ------------------------------------


@pytest.fixture()
def completed(names, built, plan, build):
    session, _ = standin_session(completed_inventory(plan, build))
    return read_case(session)


def test_the_handle_table_holds_the_recycles_and_the_specs(
    names, built, plan, build, completed
):
    table = completed_handle_table(
        names, plan, built, completed, build, specs=SPEC_HANDLES
    )
    units = table["units"]
    assert units["RCY-1"] == {
        "hysys_name": "RCY-1",
        "type": "recycle",
        "rule": "exact",
        "tear_stream": "S8",
        "inlet": "Separator Gas",
        "estimate": {"hysys_name": "Separator Gas RCY", "rule": "exact"},
    }
    assert units["RCY-2"]["inlet"] == "Column Bottoms"
    assert units["RCY-2"]["estimate"]["hysys_name"] == "Column Bottoms RCY"
    assert table["streams"]["S8"]["hysys_name"] == "Separator Gas"  # keeps its entry
    assert units["T-101"]["specs"] == SPEC_HANDLES["T-101"]
    assert table["energy_streams"]["E-101"] == {
        "hysys_name": "Q-E-101",
        "type": "energy_stream",
        "rule": "exact",
        "name_source": NAME_FROM_MANIFEST,
    }
    assert len(units) == 17  # the 15 IR units that stay and the two Recycles
    assert recheck_handle_table(table, completed) == []


def test_the_handle_table_refuses_a_recycle_wired_otherwise(names, built, plan, build):
    data = completed_inventory(plan, build)
    rcy = next(op for op in data["operations"] if op["name"] == "RCY-1")
    rcy["attached_products"] = ["Separator Gas"]
    rcy["attached_feeds"] = ["Separator Gas RCY"]
    rcy["ports"] = {"FeedStream": "Separator Gas RCY", "ProductStream": "Separator Gas"}
    reading = read_case(standin_session(data, check=False)[0])
    with pytest.raises(NameResolutionError, match="not the tear 'S8'"):
        completed_handle_table(names, plan, built, reading, build, specs=SPEC_HANDLES)
    rcy["type"] = "teeop"  # the TypeName re-check
    rcy["ports"] = {"FeedStream": "Separator Gas RCY", "Products": ["Separator Gas"]}
    reading = read_case(standin_session(data, check=False)[0])
    with pytest.raises(NameResolutionError, match="not 'recycle'"):
        completed_handle_table(names, plan, built, reading, build, specs=SPEC_HANDLES)


def test_the_handle_table_refuses_the_wrong_estimate_energy_name_or_key(
    names, built, plan, build, completed
):
    data = completed_inventory(plan, build)
    rcy = next(op for op in data["operations"] if op["name"] == "RCY-1")
    rcy["attached_products"] = ["Column Bottoms RCY"]  # RCY-2's estimate
    rcy["ports"]["ProductStream"] = "Column Bottoms RCY"
    reading = read_case(standin_session(data, check=False)[0])
    with pytest.raises(NameResolutionError, match="not the estimate stream"):
        completed_handle_table(names, plan, built, reading, build, specs=SPEC_HANDLES)
    renamed = dataclasses.replace(
        build,
        energy=tuple(
            dataclasses.replace(e, hysys_name="Q-E-101 x")
            if e.unit_id == "E-101"
            else e
            for e in build.energy
        ),
    )
    with pytest.raises(NameResolutionError, match="not the planned 'Q-E-101 x'"):
        completed_handle_table(
            names, plan, built, completed, renamed, specs=SPEC_HANDLES
        )
    keyed = dataclasses.replace(
        build,
        recycles=(
            dataclasses.replace(build.recycles[0], recycle_unit="V-102"),
            build.recycles[1],
        ),
    )
    with pytest.raises(NameResolutionError, match="has the key of an IR unit"):
        completed_handle_table(names, plan, built, completed, keyed, specs=SPEC_HANDLES)


@pytest.mark.parametrize(
    "specs, message",
    [
        ({}, "specifications are given for"),
        ({**SPEC_HANDLES, "T-102": []}, "specifications are given for"),
        ({"T-101": []}, "not the planned"),
        ({"T-101": SPEC_HANDLES["T-101"][::-1]}, "not the planned"),
        (
            {"T-101": [{**s, "type": "clmrefluxspec"} for s in SPEC_HANDLES["T-101"]]},
            "not the planned",
        ),
        ({"T-101": [{"anything": 1}, {"else": 2}]}, "not the planned"),
    ],
)
def test_the_handle_table_checks_the_specifications_against_the_plan(
    names, built, plan, build, completed, specs, message
):
    with pytest.raises(NameResolutionError, match=message):
        completed_handle_table(names, plan, built, completed, build, specs=specs)


def test_the_recheck_names_every_handle_that_no_longer_reads_back(
    names, built, plan, build, completed
):
    table = completed_handle_table(
        names, plan, built, completed, build, specs=SPEC_HANDLES
    )
    data = completed_inventory(plan, build)
    lost = {"Separator Gas RCY", "R-101 Bed 1 Outlet", "Benzene", "V-101 Vent"}
    for op in data["operations"]:
        for key in ("attached_feeds", "attached_products"):
            op[key] = [s for s in op[key] if s not in lost | {"Q-E-101"}]
        for port, held in op["ports"].items():
            if isinstance(held, list):
                op["ports"][port] = [s for s in held if s not in lost]
            elif held in lost:
                op["ports"][port] = None
        if op["name"] == "RCY-2":
            op["name"] = "RCY-2b"
        if op["name"] == "R-101 Quench Mixer":
            op["type"] = "pfreactorop"  # the same ports, another TypeName
        if op["name"] == "E-101 Feed Preheater":
            op["type"] = "coolerop"
    data["material_streams"] = [s for s in data["material_streams"] if s not in lost]
    data["energy_streams"].remove("Q-E-101")
    reopened = read_case(standin_session(data, check=False)[0])
    problems = recheck_handle_table(table, reopened)
    for expected in (
        "units.RCY-2: the operation 'RCY-2' is not read back",
        "units.R-101: 'R-101 Quench Mixer' reads back as TypeName 'pfreactorop', not 'mixerop'",
        "units.R-101: the stream 'R-101 Bed 1 Outlet' is not read back",
        "units.E-101: 'E-101 Feed Preheater' reads back as TypeName 'coolerop', not 'heaterop'",
        "units.RCY-1: the stream 'Separator Gas RCY' is not read back",
        "units.V-101: the stream 'V-101 Vent' is not read back",
        "streams.S15: the stream 'Benzene' is not read back",
        "energy_streams.E-101: the energy stream 'Q-E-101' is not read back",
    ):
        assert expected in problems, (expected, problems)
    specs = {"T-101": {"Benzene Purity": "clmcompfracspec"}}
    assert recheck_handle_table(table, completed, specs=specs) == [
        "units.T-101: the specification 'Benzene Recovery' reads back as None, not"
        " 'clmcomprecoveryspec'"
    ]


def test_the_recheck_reads_an_ir_units_recycle_as_a_plain_unit(completed):
    # an IR unit of TypeName 'recycle' has a plain entry, with no inlet or estimate
    table = {
        "units": {
            "RCY-100": {"hysys_name": "RCY-1", "type": "recycle", "rule": "exact"}
        }
    }
    assert recheck_handle_table(table, completed) == []


def test_the_column_specs_are_read_for_the_recheck():
    session, world = standin_session()
    specs = read_column_specs(session, "T-101 Benzene Column")
    assert specs == dict(standin.TEMPLATE_SPECS)
    assert set(world.accesses) == {
        "simulation_case.Flowsheet.get",
        "flowsheet.Operations.Item.get",
        "column.ColumnFlowsheet.get",
        "column_flowsheet.Specifications.get",
        "column_flowsheet.Specifications.Names.get",
        "column_flowsheet.Specifications.Item.get",
        "column_specification.TypeName.get",
    }


# -- d0_record.json (point 15), its writer and the copy-in of point 4 ----------------------


def written_record(tmp_path):
    """The d0_record.json a completed run_d0 writes on the cs4 stand-in (stage 2b): the
    basis change, the write side's reads, the handle table and structure_operations of
    the case read back after completion."""
    folder, session, world, events, arguments = run(tmp_path)
    result = run_d0(session, **arguments)
    assert result.outcome == "completed", result
    return folder, load_json(result.record)


def test_the_record_holds_the_approved_shape_then_point_15s_fields(tmp_path):
    _, record = written_record(tmp_path)
    assert list(record) == [
        "run_name",
        "run_id",
        "inputs",
        "preflight",
        "completion",
        "handle_table",
        "component_order",
        "base_case_id",
        "basis_change",
        "structure_operations",
        *TASK_2_KEYS,
    ]
    assert record["base_case_id"] is None
    assert record["completion"]["add_components"] == ["Benzene"]
    assert record["completion"]["add_outlets"][0]["port"] == "VapourProduct"
    assert record["component_order"] == ["Toluene", "Hydrogen", "Methane", "Benzene"]
    assert record["basis_change"]["package_after"] == "SRK"
    assert record["structure_operations"]["RCY-1"]["products"] == ["Separator Gas RCY"]
    assert record["preflight"]["passed"] is True
    assert record["inputs"]["case_path"] == CASE_PATH
    assert record["inputs"]["d0_version"] == completion_run.D0_VERSION
    assert record["completion"]["tears"] == load_json(TRACKED)["tears"]
    json.dumps(record, allow_nan=False)  # plain JSON


def test_the_record_sample_is_what_the_writer_gives(tmp_path):
    # tracked for session F2's reader of d0_record.json: a change of the record's shape,
    # all fourteen keys, turns this test red. The sample is the record a completed
    # run_d0 writes on the cs4 stand-in.
    _, record = written_record(tmp_path)
    assert record == load_json(SAMPLE)


def test_the_record_is_written_once_below_d0(tmp_path):
    folder, record = written_record(tmp_path)
    path = folder.path / D0_DIR / RUN_ID / RECORD_FILE
    assert load_json(path) == record
    assert '"factor": 1e-06' in path.read_text(encoding="utf-8")
    with pytest.raises(CompletionError, match="overwrites nothing"):
        write_record(folder, RUN_ID, record)
    with pytest.raises(CompletionError, match="cannot name a folder"):
        write_record(folder, "../x", record)
    assert sorted(p.name for p in path.parent.iterdir()) == [
        "completed.hsc",
        RECORD_FILE,
    ]


def test_the_terms_of_the_record_resolve_for_the_basis_check_and_the_variables(
    tmp_path,
):
    # the contract with sessions C and E (Appendix B): the register's keys resolve on
    # the record, and the outlet's entry is written from it
    _, record = written_record(tmp_path)
    if importlib.util.find_spec("sketch2sim.optim.basis_check") is None:
        pytest.skip("sketch2sim.optim.basis_check is not in place")
    from sketch2sim.optim.basis_check import parse_terms, resolve_terms

    register = load_json(FIXTURES.parent / "cs4_inputs" / "modelling_register.json")
    keys = [
        entry["invariant"]["key"]
        for entry in register["entries"]
        if isinstance(entry.get("invariant"), dict) and "key" in entry["invariant"]
    ]
    assert keys
    for key in keys:
        assert parse_terms(resolve_terms(record, key), key)
    if importlib.util.find_spec("sketch2sim.optim.variables") is None:
        pytest.skip("sketch2sim.optim.variables is not in place")
    from sketch2sim.optim.variables import outlet_entries

    def reader(read):  # the gated base case, as E's writer reads it (a Read)
        return 144.10 if read.name == "Drum Liquid" else 0.0

    entries = outlet_entries(record["completion"]["add_outlets"], reader)
    assert [e["id"] for e in entries] == ["outlet_V-101_vapour"]


def test_the_copy_in_takes_the_blocks_own_form_back(tmp_path, block, plan):
    _, record = written_record(tmp_path)
    copied = completion_copy_in(record)
    assert set(copied) == {"completion", "component_order", "handle_table"}
    assert set(copied["completion"]) == {
        "add_components",
        "remove_components",
        "add_outlets",
        "property_package",
    }
    package = copied["completion"]["property_package"]
    assert (package["from"], package["to"]) == ("Peng-Robinson", "SRK")
    assert copied["completion"]["add_outlets"][0]["invariant"] == "no_flow"
    # the round trip: a block holding the copy passes the reader and point 9's check
    data = {**block.mapping(), **copied["completion"]}
    again = read_block(data)
    assert given_lists_problems(again.given_lists, plan) == []


# -- stop (b) (points 8 and 14) and the entry point's first steps ---------------------------


def run(
    tmp_path, *, block=None, world_options=None, columns=None, energy=None, **changed
):
    folder, case = run_folder_with_build(tmp_path)
    session, world = standin_session(opened=False, **(world_options or {}))
    events = []
    arguments = {
        "folder": folder,
        "run_id": RUN_ID,
        "case_path": case,
        "ir": load_ir(folder),
        "block": load_json(TRACKED) if block is None else block,
        "required": CS4_REQUIRED,
        "package": "SRK",
        "columns": CS4_COLUMNS if columns is None else columns,
        "energy_streams": CS4_ENERGY_ARGS if energy is None else energy,
        "timeouts": timeouts(),
        "log": lambda event, record: events.append((event, record)),
    }
    arguments.update(changed)
    return folder, session, world, events, arguments


def bad_tears():
    block = load_json(TRACKED)
    block["tears"] = [block["tears"][0]]  # the toluene loop is left uncut: P4 fails
    return block


def listed():
    return {m.id for m in (*MEMBERS, *STAGE_2_MEMBERS)}


def test_p4_failing_is_stop_b_at_once_with_p3_not_evaluated(tmp_path):
    folder, session, world, events, arguments = run(tmp_path, block=bad_tears())
    result = run_d0(session, **arguments)
    assert result.outcome == "stop_b" and result.close == "returned"
    # nothing written into the case, nothing saved; closed unsaved
    assert world.calls == [("Close", False)]
    assert arguments["case_path"].read_bytes() == BUILD_BYTES
    assert world.opened == [str(Path(arguments["case_path"]).resolve())]
    p3 = next(c for c in result.preflight.checks if c.id == "P3")
    assert p3.passed is None and p3.detail["note"] == completion_run.P3_NOT_EVALUATED
    questions = json.loads((folder.path / QUESTIONS_FILE).read_text(encoding="utf-8"))
    assert questions["stop"] == "b" and questions["stage"] == "D0"
    assert [q["id"] for q in questions["questions"]] == [
        "D0:spec_manifest:completion.tears"
    ]
    assert not (folder.path / D0_DIR).exists()
    steps = [r["step"] for e, r in events if e == "d0"]
    assert steps == ["inputs", "open", "read", "read_specs", "plan", "close", "stop_b"]
    assert set(world.accesses) <= listed()


def test_the_report_holds_point_8s_three_parts(tmp_path):
    folder, session, world, events, arguments = run(tmp_path, block=bad_tears())
    result = run_d0(session, **arguments)
    report = (folder.path / REPORT_FILE).read_text(encoding="utf-8")
    questions = json.loads((folder.path / QUESTIONS_FILE).read_text(encoding="utf-8"))
    for line in (
        "# D0 stopped: stop (b)",
        "- run_name: `m1_cs4`",
        f"- run_id: `{RUN_ID}`",
        "## Done so far",
        "## Why it stopped",
        "## Questions",
        f"  - the build's copy `{CASE_PATH}`: `{sha256_file(arguments['case_path'])}`",
        "- The basis change was not made.",
        "- Nothing else was written into the case, and nothing was saved.",
        "- The case's `Close(False)`: returned.",
    ):
        assert line in report.splitlines(), line
    assert re.search(r"written \(UTC\): \d{4}-\d\d-\d\dT\d\d:\d\d:\d\dZ", report)
    for check in result.preflight.checks:
        item = completion_run.PREFLIGHT_ITEMS[check.id]
        verdict = {
            None: completion_run.P3_NOT_EVALUATED,
            True: "passed",
            False: "failed",
        }[check.passed]
        row = f"| {check.id} | {item['plan']} | {item['schemas']} | {verdict} |"
        assert row in report, row
    question_lines = [line for line in report.splitlines() if re.match(r"\d+\. ", line)]
    assert len(question_lines) == len(questions["questions"]) == 1
    (q,) = questions["questions"]
    assert question_lines[0].startswith(f"1. `{q['id']}` (P4): {q['why'].rstrip('.')};")
    assert "target `completion.tears` (list: stream_id" in question_lines[0]
    assert "Answers" not in report and "answers" not in report


def test_an_unknown_tear_is_stop_b_on_p4(tmp_path):
    block = load_json(TRACKED)
    block["tears"][1]["stream_id"] = "S99"
    folder, session, world, events, arguments = run(tmp_path, block=block)
    result = run_d0(session, **arguments)
    assert result.outcome == "stop_b"
    p4 = next(c for c in result.preflight.checks if c.id == "P4")
    assert p4.passed is False and "S99" in p4.objects
    questions = json.loads((folder.path / QUESTIONS_FILE).read_text(encoding="utf-8"))
    assert [q["id"] for q in questions["questions"]] == [
        "D0:spec_manifest:completion.tears"
    ]
    assert world.calls == [("Close", False)]


def test_a_free_port_is_stop_b_with_no_target(tmp_path):
    data = load_inventory()
    e105 = next(op for op in data["operations"] if op["name"].startswith("E-105"))
    e105["attached_products"] = []
    e105["ports"]["ProductStream"] = None
    folder, session, world, events, arguments = run(
        tmp_path, world_options={"case_data": data, "check": False}
    )
    # the IR's E-105 product is then attached to no unit: name_map finds Benzene among
    # MaterialStreams.Names, and P2 stops on it (stage 1's renderings)
    result = run_d0(session, **arguments)
    assert result.outcome == "stop_b"
    report = (folder.path / REPORT_FILE).read_text(encoding="utf-8")
    lines = [line for line in report.splitlines() if re.match(r"\d+\. ", line)]
    assert lines and all(
        line.endswith(f"; {completion_run.NO_TARGET}.") for line in lines
    )


def test_p3_failing_is_stop_b_after_the_basis_change(tmp_path):
    folder, session, world, events, arguments = run(
        tmp_path, world_options={"unaddable": ["Benzene"]}
    )
    result = run_d0(session, **arguments)
    assert result.outcome == "stop_b"
    assert ("StartBasisChange",) in world.calls
    assert world.calls[-2:] == [("CanSolve", True), ("Close", False)]
    assert not any(c[0] in ("SaveAs", "Operations.Remove") for c in world.calls)
    assert arguments["case_path"].read_bytes() == BUILD_BYTES
    assert not (folder.path / D0_DIR).exists()
    report = (folder.path / REPORT_FILE).read_text(encoding="utf-8")
    assert "The basis change was made" in report
    questions = json.loads((folder.path / QUESTIONS_FILE).read_text(encoding="utf-8"))
    assert (
        questions["questions"][0]["id"]
        == "D0:spec_manifest:completion.component_names.Benzene"
    )
    # the write side is planned before the basis change; each of its writes and reads
    # is logged as it returns
    order = [
        r.get("step") or f"basis:{r.get('call') or r.get('read')}" for e, r in events
    ]
    assert order.index("build") < order.index("basis:hold")
    calls = [r["call"] for e, r in events if e == "d0.basis_change" and "call" in r]
    assert calls[:4] == ["hold", "StartBasisChange", "add:Benzene", "remove:Ethane"]
    reads = [r["read"] for e, r in events if e == "d0.basis_change" and "read" in r]
    assert reads == [
        "components_before",
        "package_before",
        "reaction_sets",
        "components_after",
        "package_after",
    ]
    assert set(world.accesses) <= listed()


def test_each_block_takes_its_own_deadline(tmp_path):
    # the general rule: every block under HysysSession.deadline, each its own timeout
    seconds = {
        "open_s": 11.0,
        "read_s": 12.0,
        "change_s": 13.0,
        "basis_release_s": 14.0,
        "close_s": 22.0,
    }
    folder, session, world, events, arguments = run(
        tmp_path,
        world_options={"unaddable": ["Benzene"]},
        timeouts=timeouts(**seconds),
    )
    before = len(world.timers.made)
    run_d0(session, **arguments)
    made = [t.seconds for t in world.timers.made[before:]]
    assert made == [11.0, 12.0, 13.0, 14.0, 22.0]


def test_a_read_that_does_not_return_ends_in_the_session_timeout(tmp_path):
    folder, session, world, events, arguments = run(
        tmp_path,
        world_options={"fail_at": {"flowsheet.Operations.Names.get": "stall"}},
        timeouts=timeouts(read_s=12.0),
    )
    with pytest.raises(SessionTimeout, match="12.0"):
        run_d0(session, **arguments)
    assert PID not in world.table.threads
    assert not (folder.path / QUESTIONS_FILE).exists()


def test_a_close_that_does_not_return_is_reported_and_the_stop_stands(tmp_path):
    folder, session, world, events, arguments = run(
        tmp_path,
        block=bad_tears(),
        world_options={"fail_at": {"simulation_case.Close.call": "stall"}},
    )
    result = run_d0(session, **arguments)
    assert result.outcome == "stop_b"
    assert result.close.startswith("did not return: SessionTimeout")
    assert PID not in world.table.threads and session.case is None
    report = (folder.path / REPORT_FILE).read_text(encoding="utf-8")
    assert "`Close(False)`: did not return: SessionTimeout" in report


def test_a_close_that_raises_otherwise_is_raised_after_the_files(tmp_path):
    folder, session, world, events, arguments = run(
        tmp_path,
        block=bad_tears(),
        world_options={"fail_at": {"simulation_case.Close.call": "raise"}},
    )
    with pytest.raises(StandinComError, match="raised"):
        run_d0(session, **arguments)
    questions = json.loads((folder.path / QUESTIONS_FILE).read_text(encoding="utf-8"))
    assert questions["stop"] == "b"
    report = (folder.path / REPORT_FILE).read_text(encoding="utf-8")
    assert "`Close(False)`: raised StandinComError" in report


def test_the_refusals_before_the_case_opens(tmp_path):
    folder, session, world, events, arguments = run(tmp_path)
    outside = tmp_path / "elsewhere.hsc"
    outside.write_bytes(BUILD_BYTES)
    block = load_json(TRACKED)
    for changed, message in (
        ({"run_id": "a/b"}, "cannot name a folder"),
        ({"run_id": "abc."}, "cannot name a folder"),
        ({"run_id": ""}, "run_id"),
        (
            {"case_path": folder.path / "fork" / "outputs" / "missing.hsc"},
            "is not a file",
        ),
        ({"case_path": outside}, "outside the run folder"),
        ({"package": "Peng-Robinson"}, "check \\(i\\)"),
        ({"energy_streams": without(CS4_ENERGY_ARGS, "E-103")}, "all are required"),
        ({"energy_streams": energy(**{"E-103": None})}, "hysys_utility_tag"),
        ({"block": {**block, "column_units": {}}}, "answer keys"),
        ({"block": {**block, "add_outlets": "V-101 Vent"}}, "add_outlets"),
        ({"required": ["Benzene", "benzene", "Toluene"]}, "components.required"),
        (
            {"ir": dataclasses.replace(fixture_ir(), topology={"units": []})},
            "no 'units'",
        ),
    ):
        with pytest.raises(CompletionError, match=message):
            run_d0(session, **{**arguments, **changed})
    for changed, message in (
        ({"timeouts": {"open_s": 60.0}}, "D0Timeouts"),
        ({"log": None}, "log"),
        ({"ir": {"unit_view": {}}}, "ForkIR"),
    ):
        with pytest.raises(TypeError, match=message):
            run_d0(session, **{**arguments, **changed})
    (folder.path / D0_DIR / arguments["run_id"]).mkdir(parents=True)
    with pytest.raises(CompletionError, match="overwrites nothing"):
        run_d0(session, **arguments)
    assert world.opened == [] and world.calls == []
    assert not (folder.path / QUESTIONS_FILE).exists()


def test_a_session_with_a_case_open_is_refused(tmp_path):
    folder, _, _, events, arguments = run(tmp_path)
    session, world = standin_session()  # the copy is open already
    with pytest.raises(CompletionError, match="a case is open"):
        run_d0(session, **arguments)
    assert world.calls == []


def test_a_stale_given_list_is_the_error_exit_before_any_write(tmp_path):
    block = load_json(TRACKED)
    block["remove_components"] = ["Ethane"]
    folder, session, world, events, arguments = run(tmp_path, block=block)
    with pytest.raises(CompletionError, match="remove_components"):
        run_d0(session, **arguments)
    assert world.opened and world.calls == []  # no write, and the error exit no Close
    assert not (folder.path / QUESTIONS_FILE).exists()


def test_a_stale_given_list_waits_while_p1_p2_or_p4_stops_b(tmp_path):
    # point 6 (1): a failed P4 is stop (b) at once; point 9's comparison with the plan
    # comes after it, still before any write (second review pass)
    block = bad_tears()
    block["remove_components"] = ["Ethane"]
    folder, session, world, events, arguments = run(tmp_path, block=block)
    result = run_d0(session, **arguments)
    assert result.outcome == "stop_b"
    questions = json.loads((folder.path / QUESTIONS_FILE).read_text(encoding="utf-8"))
    assert [q["id"] for q in questions["questions"]] == [
        "D0:spec_manifest:completion.tears"
    ]
    assert world.calls == [("Close", False)]


def test_a_write_side_that_cannot_be_planned_is_the_error_exit_before_the_basis_change(
    tmp_path,
):
    arguments_energy = energy(**{"E-102": energy_argument("Cooling Water", "Toluene")})
    folder, session, world, events, arguments = run(tmp_path, energy=arguments_energy)
    with pytest.raises(CompletionError, match="'Toluene' given for 'E-102' is taken"):
        run_d0(session, **arguments)
    assert world.opened and world.calls == []
    assert not (folder.path / QUESTIONS_FILE).exists()


def test_an_open_that_does_not_return_ends_in_the_session_timeout(tmp_path):
    folder, session, world, events, arguments = run(
        tmp_path,
        world_options={"fail_at": {"application.SimulationCases.Open.call": "stall"}},
    )
    with pytest.raises(SessionTimeout):
        run_d0(session, **arguments)
    assert PID not in world.table.threads


def test_the_stage_2_members_are_listed_once_with_their_registry_status():
    registry = json.loads(REGISTRY.read_text(encoding="utf-8"))
    status = {m["id"]: m["status"] for m in registry["members"]}
    ids = [m.id for m in (*MEMBERS, *STAGE_2_MEMBERS, *RECHECK_MEMBERS)]
    assert len(ids) == len(set(ids))
    for member in (*STAGE_2_MEMBERS, *RECHECK_MEMBERS):
        if member.status == VERIFIED:
            assert status.get(member.id) == "verified", member.id
        else:
            assert status.get(member.id) != "verified", member.id


# -- the write side, end to end on the stand-in (stage 2b: point 6, steps 4 to 10) --------


def full_run(tmp_path, **options):
    folder, session, world, events, arguments = run(tmp_path, **options)
    result = run_d0(session, **arguments)
    return folder, session, world, events, arguments, result


HELD, FREE = ("CanSolve", False), ("CanSolve", True)
STRUCTURE_KINDS = (
    ["Operations.Remove"] * 3
    + ["MaterialStreams.Remove"] * 4
    + ["EnergyStreams.Remove"]
    + ["Operations.Add", "put", "put"]
    + ["MaterialStreams.Add"] * 2
    + ["Operations.Add", "Feeds.Add", "put"]
    + ["Operations.Add", "Feeds.Add", "Feeds.Add", "put"]
    + ["Operations.Add", "Feeds.Add", "put"]
    + ["EnergyStreams.Add", "put"] * 7
    + ["MaterialStreams.Add", "put"]
    + ["MaterialStreams.Add", "put", "Operations.Add", "put", "put"]
    + [
        "Feeds.Remove",
        "MaterialStreams.Add",
        "Feeds.Add",
        "Operations.Add",
        "put",
        "put",
    ]
    + ["IsIgnored"] * 2
)
"""The structural block's writes in the order of point 6, step 4, as the stand-in logs
them."""
TAGGED = [
    ("SetUtilityTagName", "Q-E-101", "HP Steam"),
    ("SetUtilityTagName", "Q-H-101", "Fired Heat (1000)"),
    ("SetUtilityTagName", "Q-E-102", "Cooling Water"),
    ("SetUtilityTagName", "Q-E-103", E103_TEST_UTILITY),
    ("SetUtilityTagName", "Q-E-105", "Cooling Water"),
]
"""The tags D0 writes on cs4: the workbook's HYSYS tags; P-101A/B and C-101A/B
(Electricity) need none and are skipped."""


def test_d0_completes_the_cs4_build_on_the_stand_in(tmp_path):
    folder, session, world, events, arguments, result = full_run(tmp_path)
    assert result.outcome == "completed" and result.close == "returned"
    out = folder.path / D0_DIR / RUN_ID
    assert result.case == out / "completed.hsc" and result.case.is_file()
    assert result.record == out / RECORD_FILE
    assert not (folder.path / QUESTIONS_FILE).exists()
    assert not (folder.path / REPORT_FILE).exists()
    assert arguments["case_path"].read_bytes() == BUILD_BYTES  # fork/ is never written
    assert session.case is None and PID in world.table.threads  # HYSYS: the driver's
    record = load_json(result.record)
    assert record["completed_case"] == {
        "path": f"d0/{RUN_ID}/completed.hsc",
        "size": result.case.stat().st_size,
        "sha256": sha256_file(result.case),
    }
    assert record["recycles"] == {
        n: {"hysys_name": n, "recycle_convergence": 2, "is_ignored": True}
        for n in ("RCY-1", "RCY-2")
    }
    assert record["tags"]["H-101"] == {
        "hysys_name": "Q-H-101",
        "utility": "Fired Heat",
        "hysys_utility_tag": "Fired Heat (1000)",
        "needs_tag": True,
        "outcome": TAG_WRITTEN,
        "read_back": "Fired Heat (1000)",
    }
    assert record["tags"]["P-101A/B"] == {
        "hysys_name": "Q-P-101AB",
        "utility": "Electricity",
        "hysys_utility_tag": None,
        "needs_tag": False,
        "outcome": TAG_SKIPPED,
        "read_back": None,
    }
    assert world.utility_tags == {name: tag for _, name, tag in TAGGED}
    column = record["columns"]["T-101"]
    assert {k: v for k, v in column.items() if k != "specs"} == {
        "hysys_name": "T-101 Benzene Column",
        "tray_section": "Main Tower",
        "trays_before": 10,
        "feed_stages_before": ["5__Main Tower"],
        "trays_after_resize": 25,
        "feed_stages_after_resize": ["12__Main Tower"],  # run 2, before re-creation
        "feed": "Column Feed",
        "feed_stage": 12,
        "trays": 25,
        "feed_stages": ["12__Main Tower"],
        "attached_feeds": ["Column Feed"],
        "top_kPa": None,  # unknown: D1 writes the stage pressures
        "bottom_kPa": None,
    }
    assert column["specs"] == [
        {
            "name": s["name"],
            "type": s["type"],
            "component": ["Benzene"],
            "draw": "Benzene Product",
            "active": False,
        }
        for s in CS4_SPECS
    ]
    table = record["handle_table"]
    assert table["units"]["RCY-1"]["estimate"]["hysys_name"] == "Separator Gas RCY"
    assert table["units"]["RCY-2"]["inlet"] == "Column Bottoms"
    assert table["units"]["T-101"]["specs"] == SPEC_HANDLES["T-101"]
    ops = record["structure_operations"]
    assert ops["C-101AB Recycle Gas Compressor"]["feeds"] == ["Separator Gas RCY"]
    assert sorted(ops["V-101 Toluene Storage Drum"]["feeds"]) == [
        "Column Bottoms RCY",
        "Toluene",
    ]
    assert ops["V-101 Toluene Storage Drum"]["ports"]["VapourProduct"] == ["V-101 Vent"]
    assert ops["R-101 Quench Mixer"]["feeds"] == ["R-101 Bed 1 Outlet", "Quench Gas"]
    assert ops["H-101 Feed Heater"]["type"] == "heaterop"
    assert world.package == "SRK"


def test_the_writes_follow_point_6s_order_and_holds(tmp_path):
    folder, session, world, events, arguments, result = full_run(tmp_path)
    calls = world.calls
    holds = [i for i, c in enumerate(calls) if c == HELD]
    releases = [i for i, c in enumerate(calls) if c == FREE]
    assert len(holds) == len(releases) == 2  # the basis change's, then the structure's
    assert holds[0] < releases[0] < holds[1] < releases[1]
    structural = calls[holds[1] + 1 : releases[1]]
    assert [c[0] for c in structural] == STRUCTURE_KINDS
    assert [c[1] for c in structural[:3]] == [
        "H-101 Feed Heater",
        "Burner mixer to H-101",
        "R-101 Reactor",
    ]
    assert structural[8] == ("Operations.Add", "H-101 Feed Heater", "heaterop")
    energy = [c[1] for c in structural if c[0] == "EnergyStreams.Add"]
    units = load_block(TRACKED).energy_units  # the block's order, not the arguments'
    assert energy == [CS4_ENERGY_ARGS[u]["hysys_name"] for u in units]
    added = [c[1] for c in structural if c[0] == "Operations.Add"]
    assert added == [
        "H-101 Feed Heater",
        "R-101 Bed 1",
        "R-101 Quench Mixer",
        "R-101 Bed 2",
        "RCY-1",
        "RCY-2",
    ]
    assert structural[-2:] == [
        ("IsIgnored", "RCY-1", True),
        ("IsIgnored", "RCY-2", True),
    ]
    after = calls[releases[1] + 1 :]
    assert [c[0] for c in after] == (
        ["SetUtilityTagName"] * 5
        + ["NumberOfTrays", "DeleteFeedStream", "AddFeedStream", "put"]
        + ["Specifications.Add", "IncludedComponents.Add", "SpecifiedDraw", "IsActive"]
        * 2
        + ["SaveAs", "Close"]
    )
    assert [c for c in after if c[0] == "SetUtilityTagName"] == TAGGED
    assert after[len(TAGGED) : len(TAGGED) + 4] == [
        ("NumberOfTrays", 25, "free"),
        ("DeleteFeedStream", "Column Feed"),
        ("AddFeedStream", "Column Feed", 12, False),
        ("put", "E-103 Tower Feed Heater", "ProductStream", "Column Feed"),
    ]
    # Run 2 read the automatic move before deleting the feed, then read it again
    # after E-103 was reconnected, even though both reads gave the target stage.
    feed_trace = []
    for event, row in events:
        if event != "d0.column":
            continue
        if row.get("read") == "FeedStages":
            feed_trace.append(row["value"])
        elif row.get("call", "").startswith(
            ("NumberOfTrays =", "DeleteFeedStream(", "AddFeedStream(", "E-103 ")
        ):
            feed_trace.append(row["call"])
    assert feed_trace == [
        ["5__Main Tower"],
        "NumberOfTrays = 25",
        ["12__Main Tower"],
        "DeleteFeedStream('Column Feed')",
        "AddFeedStream('Column Feed', 12, False)",
        "E-103 Tower Feed Heater.ProductStream",
        ["12__Main Tower"],
    ]
    assert [c[2] for c in after if c[0] == "IsActive"] == [False, False]
    assert after[-1] == ("Close", False)


def test_no_estimate_value_is_written_by_d0(tmp_path, build):
    # point 1's boundary: D1 writes the estimates; D0 leaves both streams empty
    assert [d0_estimate_writes(r) for r in build.recycles] == [(), ()]
    assert d0_tags(build) == build.energy
    assert d0_resized_columns(build) == build.columns
    folder, session, world, events, arguments, result = full_run(tmp_path)
    estimates = {"Separator Gas RCY", "Column Bottoms RCY"}
    touching = [c for c in world.calls if estimates & set(map(str, c))]
    assert [c[0] for c in touching] == [
        "MaterialStreams.Add",
        "put",
        "put",
        "MaterialStreams.Add",
        "Feeds.Add",
        "put",
    ]


def test_a_full_run_uses_exactly_the_listed_members_in_their_order(tmp_path):
    folder, session, world, events, arguments, result = full_run(tmp_path)
    assert set(world.accesses) == {m.id for m in (*MEMBERS, *STAGE_2_MEMBERS)}
    stage_2 = {m.id for m in STAGE_2_MEMBERS}
    first = list(dict.fromkeys(a for a in world.accesses if a in stage_2))
    assert first == [m.id for m in STAGE_2_MEMBERS]


def test_each_call_of_the_write_side_is_logged_as_it_returns(tmp_path):
    folder, session, world, events, arguments, result = full_run(tmp_path)
    structure = [r for e, r in events if e == "d0.structure"]
    assert structure[0] == {"call": "hold", "result": "ok"}
    assert {"call": "Operations.Remove('R-101 Reactor')", "result": "ok"} in structure
    assert {"read": "RCY-2.IsIgnored", "value": True} in structure
    writes = [
        r
        for r in structure
        if "call" in r and "Item(" not in r["call"] and not r["call"].startswith("Flow")
    ]
    assert len(writes) == 1 + len(STRUCTURE_KINDS)  # the hold, then each write
    steps = [r["step"] for e, r in events if e == "d0"]
    assert steps == [
        "inputs",
        "open",
        "read",
        "read_specs",
        "plan",
        "build",
        "verdict",
        "structure",
        "release",
        "tags",
        "column",
        "specs",
        "read_completed",
        "inventory",
        "save_as",
        "saved",
        "close",
        "record",
    ]
    tags = [r for e, r in events if e == "d0.tags"]
    assert {"skipped": "Q-P-101AB", "utility": "Electricity"} in tags
    assert world.accesses.count("flowsheet.EnergyStreams.Item.get") == len(TAGGED)
    assert not any("Q-P-101AB" in str(r.get("call")) for r in tags)
    assert {"read": "Q-H-101.GetUtilityTagName", "value": "Fired Heat (1000)"} in tags
    for event in ("d0.release", "d0.column", "d0.specs"):
        assert any(e == event for e, _ in events), event


def test_every_block_of_a_full_run_takes_its_own_deadline(tmp_path):
    seconds = {
        f.name: float(11 + i) for i, f in enumerate(dataclasses.fields(D0Timeouts))
    }
    t = D0Timeouts(**seconds)
    folder, session, world, events, arguments = run(tmp_path, timeouts=t)
    before = len(world.timers.made)
    assert run_d0(session, **arguments).outcome == "completed"
    made = [timer.seconds for timer in world.timers.made[before:]]
    assert made == [
        t.open_s,
        t.read_s,
        t.change_s,
        t.basis_release_s,
        t.structure_s,
        t.structure_release_s,
        t.tags_s,
        t.column_s,
        t.specs_s,
        t.read_s,
        t.save_s,
        t.close_s,
    ]
    assert sum(made) + t.save_wait_s == t.total()
    assert t.total(columns=2) == t.total() + t.column_s + t.specs_s
    with pytest.raises(ValueError, match="columns"):
        t.total(columns=0)
    with pytest.raises(ValueError, match="at most"):
        timeouts(close_s=threading.TIMEOUT_MAX * 2)


@pytest.mark.parametrize(
    "member",
    [
        "flowsheet.Operations.Remove.call",
        "flowsheet.MaterialStreams.Remove.call",
        "flowsheet.EnergyStreams.Remove.call",
        "flowsheet.Operations.Add.call",
        "heater.FeedStream.put",
        "pfr.Feeds.Add.call",
        "mixer.Product.put",
        "flowsheet.EnergyStreams.Add.call",
        "unit_operation.EnergyStream.put",
        "vessel.VapourProduct.put",
        "vessel.Feeds.Remove.call",
        "recycle.IsIgnored.put",
        "recycle.IsIgnored.get",
    ],
)
def test_a_call_that_raises_in_the_structure_is_the_error_exit_with_the_solver_held(
    tmp_path, member
):
    # point 16: logged, raised at once, the solver left held; no release, save or Close
    folder, session, world, events, arguments = run(
        tmp_path, world_options={"fail_at": {member: "raise"}}
    )
    with pytest.raises(StandinComError, match="the test's choice"):
        run_d0(session, **arguments)
    assert world.can_solve is False and session.held
    kinds = [c[0] for c in world.calls]
    assert world.calls.count(HELD) == 2 and world.calls.count(FREE) == 1
    assert "SaveAs" not in kinds and "Close" not in kinds
    failed = [
        r
        for e, r in events
        if e == "d0.structure" and str(r.get("result", "")).startswith("raised")
    ]
    assert len(failed) == 1 and member in failed[0]["result"]
    assert [r["step"] for e, r in events if e == "d0"][-1] == "verdict"
    assert not (folder.path / D0_DIR).exists()


def test_a_recycle_that_is_not_ignored_is_the_error_exit_with_the_solver_held(
    tmp_path, monkeypatch
):
    original = standin._Operation.__setattr__

    def dropping(self, name, value):  # the write returns and is lost
        if name == "IsIgnored":
            self._world.used("recycle.IsIgnored.put")
            return
        original(self, name, value)

    monkeypatch.setattr(standin._Operation, "__setattr__", dropping)
    folder, session, world, events, arguments = run(tmp_path)
    with pytest.raises(CompletionError, match="'RCY-1' reads back IsIgnored False"):
        run_d0(session, **arguments)
    assert world.can_solve is False and world.calls.count(FREE) == 1
    assert not any(c[0] in ("SaveAs", "Close") for c in world.calls)


@pytest.mark.parametrize(
    "member",
    [
        "solver.IsSolving.get",
        "recycle.RecycleConvergence.get.2",
        "flowsheet.EnergyStreams.Item.get",
        "energy_stream.SetUtilityTagName.call",
        "tray_section.DeleteFeedStream.call",
        "heater.ProductStream.put.3",
        "column_specification.IncludedComponents.Add.call",
        "column_flowsheet.ActiveSpecifications.Names.get",
    ],
)
def test_a_call_that_raises_in_a_later_block_is_the_error_exit(tmp_path, member):
    # point 16, every later block: raised at once; no save and no Close
    folder, session, world, events, arguments = run(
        tmp_path, world_options={"fail_at": {member: "raise"}}
    )
    with pytest.raises(StandinComError, match="the test's choice"):
        run_d0(session, **arguments)
    kinds = [c[0] for c in world.calls]
    assert "SaveAs" not in kinds and "Close" not in kinds
    assert session.case is not None  # not closed: the driver ends HYSYS
    assert not (folder.path / D0_DIR).exists()


@pytest.mark.parametrize(
    "member, field",
    [
        ("flowsheet.Operations.Add.call", "structure_s"),
        ("solver.IsSolving.get", "structure_release_s"),
        ("energy_stream.SetUtilityTagName.call", "tags_s"),
        ("tray_section.NumberOfTrays.put.2", "column_s"),
        ("column_flowsheet.Specifications.Add.call", "specs_s"),
        (("flowsheet.Operations.Names.get", 2), "read_s"),
        ("simulation_case.SaveAs.call.2", "save_s"),
        ("simulation_case.Close.call", "close_s"),
    ],
)
def test_a_block_that_does_not_return_ends_in_the_session_timeout(
    tmp_path, member, field
):
    name, n = (member, 1) if isinstance(member, str) else member
    folder, session, world, events, arguments = run(
        tmp_path,
        world_options={"fail_at": {name: ("stall", n)}},
        timeouts=timeouts(**{field: 7.0}),
    )
    with pytest.raises(SessionTimeout, match="7.0"):
        run_d0(session, **arguments)
    assert PID not in world.table.threads and session.case is None
    assert not (folder.path / D0_DIR / RUN_ID / RECORD_FILE).exists()
    assert not (folder.path / QUESTIONS_FILE).exists()
    kinds = [c[0] for c in world.calls]
    assert "Close" not in kinds  # the stalled call is the last one made
    if field != "close_s":
        assert "SaveAs" not in kinds
    raised = [
        str(r.get("result", r.get("outcome", "")))
        for e, r in events
        if str(r.get("result", r.get("outcome", ""))).startswith("raised")
    ]
    assert len(raised) == 1 and "the server was killed" in raised[0]


def test_the_release_waits_until_the_solver_is_idle(tmp_path, monkeypatch):
    pauses = []
    monkeypatch.setattr(completion_exec, "_sleep", pauses.append)
    folder, session, world, events, arguments, result = full_run(
        tmp_path, world_options={"solving_reads": 3}
    )
    assert result.outcome == "completed"
    assert pauses == [completion_exec.IDLE_POLL_S] * 3
    reads = [
        r["value"]
        for e, r in events
        if e == "d0.release" and r.get("read") == "Solver.IsSolving"
    ]
    assert reads == [True, True, True, False]


def test_a_tag_that_reads_back_otherwise_is_the_error_exit(tmp_path):
    folder, session, world, events, arguments = run(
        tmp_path, world_options={"utility_read_back": {"HP Steam": "LP Steam"}}
    )
    with pytest.raises(CompletionError, match="reads back the utility tag 'LP Steam'"):
        run_d0(session, **arguments)
    tagged = [c for c in world.calls if c[0] == "SetUtilityTagName"]
    assert tagged == TAGGED[:1]  # at once: no later unit is tagged
    assert not any(c[0] in ("SaveAs", "Close") for c in world.calls)


def test_a_tag_hysys_refuses_is_the_error_exit(tmp_path):
    folder, session, world, events, arguments = run(
        tmp_path, world_options={"unknown_utilities": ["Fired Heat (1000)"]}
    )
    with pytest.raises(StandinComError, match="no utility 'Fired Heat \\(1000\\)'"):
        run_d0(session, **arguments)
    assert "SaveAs" not in [c[0] for c in world.calls]


def test_the_stage_pressures_are_recorded_as_read(tmp_path):
    columns = copy.deepcopy(standin.COLUMNS)
    columns["T-101 Benzene Column"]["pressures_kPa"] = [230.0, 260.0]
    folder, session, world, events, arguments, result = full_run(
        tmp_path, world_options={"columns": columns}
    )
    column = load_json(result.record)["columns"]["T-101"]
    assert (column["top_kPa"], column["bottom_kPa"]) == (230.0, 260.0)


def test_a_resize_that_reads_back_otherwise_is_the_error_exit(tmp_path, monkeypatch):
    def feed_stages(self):
        self._world.used("tray_section.FeedStages.get")
        return standin._Names(
            self._world, "tray_section.FeedStages", ["13__Main Tower"]
        )

    monkeypatch.setattr(standin._TraySection, "FeedStages", property(feed_stages))
    folder, session, world, events, arguments = run(tmp_path)
    with pytest.raises(CompletionError, match="after the resize"):
        run_d0(session, **arguments)
    assert not any(
        c[0] in ("Specifications.Add", "SaveAs", "Close") for c in world.calls
    )


def test_the_column_and_spec_blocks_refuse_a_held_solver(build):
    session, world = standin_session()
    session.hold()
    (column,) = build.columns
    with pytest.raises(CompletionError, match="with the solver running"):
        resize_column(
            session,
            column=column.hysys_name,
            tray_section=column.tray_section,
            stages=column.stages,
            feed=column.feed,
            feed_stage=column.feed_stage,
            feeder=column.feeder,
            feeder_port=column.feeder_port,
            timeout_s=60.0,
            log=None,
        )
    with pytest.raises(CompletionError, match="with the solver free"):
        create_column_specs(session, column, CS4_REQUIRED, timeout_s=60.0, log=None)
    assert world.calls == [HELD]


def test_a_spec_that_stays_active_is_the_error_exit(tmp_path, monkeypatch):
    original = standin._Spec._put

    def dropping(self, name, value):
        if name == "IsActive":
            self._world.used("column_specification.IsActive.put")
            return
        original(self, name, value)

    monkeypatch.setattr(standin._Spec, "_put", dropping)
    folder, session, world, events, arguments = run(tmp_path)
    with pytest.raises(CompletionError, match="'active': True"):
        run_d0(session, **arguments)
    assert not any(c[0] in ("SaveAs", "Close") for c in world.calls)


def test_a_spec_takes_its_component_as_the_package_stores_it(tmp_path):
    folder, session, world, events, arguments, result = full_run(
        tmp_path, world_options={"stored_names": {"Benzene": "BENZENE"}}
    )
    included = [c[2] for c in world.calls if c[0] == "IncludedComponents.Add"]
    assert included == ["BENZENE", "BENZENE"]
    record = load_json(result.record)
    assert [s["component"] for s in record["columns"]["T-101"]["specs"]] == [
        ["BENZENE"],
        ["BENZENE"],
    ]


def test_a_taken_specification_name_is_the_error_exit_before_any_write(tmp_path):
    columns = copy.deepcopy(standin.COLUMNS)
    columns["T-101 Benzene Column"]["specs"]["benzene purity"] = "clmcompfracspec"
    folder, session, world, events, arguments = run(
        tmp_path, world_options={"columns": columns}
    )
    with pytest.raises(CompletionError, match="named 'Benzene Purity' already"):
        run_d0(session, **arguments)
    assert world.calls == []


def test_the_inventory_diff_names_what_differs(names, built, plan, build):
    data = completed_inventory(plan, build)
    completed = read_case(standin_session(data, check=False)[0])
    planned = planned_inventory(
        read_case(standin_session()[0]),
        plan,
        build,
        package=completed.property_package,
        components=completed.components,
    )
    assert inventory_diff(planned, completed) == []
    vent = next(op for op in data["operations"] if op["name"].startswith("V-101"))
    vent["attached_products"].remove("V-101 Vent")
    vent["ports"]["VapourProduct"] = None
    data["energy_streams"].append("Q-Extra")
    problems = inventory_diff(
        {**planned, "property_package": "SRK"},
        read_case(standin_session(data, check=False)[0]),
    )
    assert any("'V-101 Toluene Storage Drum': products" in p for p in problems)
    assert any("'V-101 Toluene Storage Drum': ports" in p for p in problems)
    assert any(p.startswith("energy_streams reads") for p in problems)
    assert any(p.startswith("property_package reads") for p in problems)


def test_a_completed_case_that_differs_from_the_plan_is_the_error_exit(tmp_path):
    def drop_vent(world):  # on the structural release, the vent comes off V-101
        if world.calls.count(FREE) < 2:
            return
        v101 = world.operations["V-101 Toluene Storage Drum"]._record
        v101["ports"]["VapourProduct"] = None
        v101["attached_products"].remove("V-101 Vent")

    folder, session, world, events, arguments = run(
        tmp_path, world_options={"on_release": drop_vent}
    )
    with pytest.raises(CompletionError, match="not the planned one") as error:
        run_d0(session, **arguments)
    assert "'V-101 Toluene Storage Drum': products" in str(error.value)
    assert not any(c[0] in ("SaveAs", "Close") for c in world.calls)
    assert not (folder.path / D0_DIR).exists()


def test_a_save_that_writes_no_file_is_the_error_exit(tmp_path):
    folder, session, world, events, arguments = run(
        tmp_path,
        world_options={"save_writes": False},
        timeouts=timeouts(save_wait_s=0.05),
    )
    with pytest.raises(CompletionError, match="no file"):
        run_d0(session, **arguments)
    assert "Close" not in [c[0] for c in world.calls]
    assert list((folder.path / D0_DIR / RUN_ID).iterdir()) == []


def test_the_saved_case_reopens_to_the_handle_table(tmp_path):
    # run 3's caller: the completed case reopened, the handle table rechecked (point 11)
    folder, session, world, events, arguments, result = full_run(tmp_path)
    record = load_json(result.record)
    world.accesses.clear()
    session.open(result.case)
    specs = {"T-101": read_column_specs(session, "T-101 Benzene Column")}
    reading = read_case(session)
    assert recheck_handle_table(record["handle_table"], reading, specs=specs) == []
    assert specs["T-101"]["Benzene Purity"] == "clmcompfracspec"
    ignored = [world.operations[n]._record["ignored"] for n in ("RCY-1", "RCY-2")]
    assert ignored == [True, True]
    every = {m.id for m in (*MEMBERS, *STAGE_2_MEMBERS, *RECHECK_MEMBERS)}
    assert set(world.accesses) <= every


# -- what the review of task 2 found unpinned (lens 5's majors, lens 3's F4 and F8) -------


def test_the_hashed_fixtures_and_the_saved_case_have_lf_line_ends(tmp_path):
    # the sample pins these files' sha256: a CRLF copy would differ on every checkout
    # that git (text=auto eol=lf) rewrites, and a text-mode save on every other machine
    for name in (*IR_FILES, "d0_record_sample.json"):
        assert b"\r" not in (FIXTURES / name).read_bytes(), name
    folder, session, world, events, arguments, result = full_run(tmp_path)
    assert b"\r" not in result.case.read_bytes()


def test_the_release_comes_before_the_wait_and_the_reads(tmp_path, monkeypatch):
    monkeypatch.setattr(completion_exec, "_sleep", lambda seconds: None)
    folder, session, world, events, arguments, result = full_run(
        tmp_path, world_options={"solving_reads": 2}
    )
    release = [r.get("call") or r.get("read") for e, r in events if e == "d0.release"]
    assert release[:2] == ["release", "Solver"]
    assert release[2:5] == ["Solver.IsSolving"] * 3  # True, True, then False
    assert release.index("RCY-1.RecycleConvergence") > 4
    assert "Solver.IsSolving" not in release[5:]


def test_the_release_wait_ends_by_its_own_clock(tmp_path, monkeypatch):
    # should the deadline's kill fail, the wait still ends (review of task 2, F4)
    now = [0.0]

    def clock():
        now[0] += 1.0
        return now[0]

    monkeypatch.setattr(completion_exec, "_clock", clock)
    monkeypatch.setattr(completion_exec, "_sleep", lambda seconds: None)
    folder, session, world, events, arguments = run(
        tmp_path,
        world_options={"solving_reads": 10**6},
        timeouts=timeouts(structure_release_s=3.0),
    )
    with pytest.raises(CompletionError, match="still reads True 3.0 s after"):
        run_d0(session, **arguments)
    assert not any(
        c[0] in ("SaveAs", "Close", "SetUtilityTagName") for c in world.calls
    )


def test_each_earlier_result_is_logged_before_a_failed_call(tmp_path):
    # point 16: "the failed call and every earlier result are logged"
    folder, session, world, events, arguments = run(
        tmp_path, world_options={"fail_at": {"flowsheet.Operations.Add.call": "raise"}}
    )
    with pytest.raises(StandinComError):
        run_d0(session, **arguments)
    structure = [(r["call"], r["result"]) for e, r in events if e == "d0.structure"]
    kinds = ("Operations.Remove", "MaterialStreams.Remove", "EnergyStreams.Remove")
    removals = [c for c in world.calls if c[0] in kinds]
    assert [c for c, _ in structure[5:-1]] == [
        f"{kind}({name!r})" for kind, name in removals
    ]
    assert [c for c, _ in structure[:5]] == [
        "hold",
        "Flowsheet",
        "Flowsheet.Operations",
        "Flowsheet.MaterialStreams",
        "Flowsheet.EnergyStreams",
    ]
    assert all(result == "ok" for _, result in structure[:-1])
    assert structure[-1][0] == "Operations.Add('H-101 Feed Heater', 'heaterop')"
    assert structure[-1][1].startswith("raised StandinComError")


def test_the_reads_are_logged_one_by_one(tmp_path):
    folder, session, world, events, arguments, result = full_run(tmp_path)
    reads = [r for e, r in events if e == "d0.read"]
    operations = [r for r in reads if str(r.get("read", "")).startswith("operation ")]
    first = load_inventory()["operations"]
    final = load_json(result.record)["structure_operations"]
    assert len(operations) == len(first) + len(final)  # the first read and step 9's
    assert reads[1] == {
        "read": "MaterialStreams.Names",
        "value": load_inventory()["material_streams"],
    }
    assert {"read": "PropertyPackageName", "value": "SRK"} in reads
    specs = [
        r for r in reads if str(r.get("read", "")).endswith("Specifications.Names")
    ]
    assert specs == [
        {
            "read": "T-101 Benzene Column.Specifications.Names",
            "value": list(standin.TEMPLATE_SPECS),
        }
    ]


def test_a_read_that_raises_is_logged_before_it_propagates(tmp_path):
    folder, session, world, events, arguments = run(
        tmp_path, world_options={"fail_at": {"unit_operation.TypeName.get": "raise"}}
    )
    with pytest.raises(StandinComError):
        run_d0(session, **arguments)
    last = [r for e, r in events if e == "d0.read"][-1]
    assert last["read"].startswith("operation ") and "raised" in last["result"]


def test_a_recycle_that_reads_not_ignored_after_the_release_is_the_error_exit(
    tmp_path,
):
    def lose_rcy1(world):  # on the structural release
        if world.calls.count(FREE) == 2:
            world.operations["RCY-1"]._record["ignored"] = False

    folder, session, world, events, arguments = run(
        tmp_path, world_options={"on_release": lose_rcy1}
    )
    with pytest.raises(CompletionError, match="after the release the Recycles"):
        run_d0(session, **arguments)
    assert not any(
        c[0] in ("SetUtilityTagName", "SaveAs", "Close") for c in world.calls
    )


def test_a_stage_count_that_is_dropped_stops_before_the_feed_is_deleted(
    tmp_path, monkeypatch
):
    def dropped(self, name, value):  # the write returns and is lost (as .put.4)
        self._world.used("tray_section.NumberOfTrays.put.2")
        self._world.calls.append(("NumberOfTrays", value, "dropped"))

    monkeypatch.setattr(standin._TraySection, "_put", dropped)
    folder, session, world, events, arguments = run(tmp_path)
    with pytest.raises(CompletionError, match="reads back 10 trays after 25"):
        run_d0(session, **arguments)
    kinds = [c[0] for c in world.calls]
    assert "DeleteFeedStream" not in kinds and "Close" not in kinds


def test_a_column_whose_feeds_read_otherwise_is_the_error_exit(tmp_path, monkeypatch):
    original = standin._Operation.AttachedFeeds

    def feeds(self):
        names = original.fget(self)
        if self._record["type"] == "distillation" and any(
            c[0] == "AddFeedStream" for c in self._world.calls
        ):
            return standin._Names(
                self._world, "unit_operation.AttachedFeeds", [*names.Names, "Toluene"]
            )
        return names

    monkeypatch.setattr(standin._Operation, "AttachedFeeds", property(feeds))
    folder, session, world, events, arguments = run(tmp_path)
    with pytest.raises(CompletionError, match="'attached_feeds'"):
        run_d0(session, **arguments)
    assert not any(
        c[0] in ("Specifications.Add", "SaveAs", "Close") for c in world.calls
    )


def _internal(world, name):
    return standin._InternalStream(world, "T-101 Benzene Column", name)


@pytest.mark.parametrize(
    "member, replacement, message",
    [
        (
            "TypeName",
            property(lambda self: "clmrefluxspec"),
            "'type': 'clmrefluxspec'",
        ),
        (
            "IncludedComponents",
            property(lambda self: types.SimpleNamespace(Add=lambda c: None, Names=())),
            "'component': \\[\\]",
        ),
        (
            "SpecifiedDraw",
            property(lambda self: _internal(self._world, "Drum Gas")),
            "'draw': 'Drum Gas'",
        ),
    ],
)
def test_each_spec_read_back_that_differs_is_the_error_exit(
    tmp_path, monkeypatch, member, replacement, message
):
    monkeypatch.setattr(standin._Spec, member, replacement)
    folder, session, world, events, arguments = run(tmp_path)
    with pytest.raises(CompletionError, match=message):
        run_d0(session, **arguments)
    assert not any(c[0] in ("SaveAs", "Close") for c in world.calls)


def test_a_spec_name_that_does_not_read_back_is_the_error_exit(tmp_path, monkeypatch):
    original = standin._Specifications.Names

    def names(self):
        return tuple(n for n in original.fget(self) if not n.startswith("Benzene"))

    monkeypatch.setattr(standin._Specifications, "Names", property(names))
    folder, session, world, events, arguments = run(tmp_path)
    with pytest.raises(CompletionError, match="'name': None"):
        run_d0(session, **arguments)
    assert not any(c[0] in ("SaveAs", "Close") for c in world.calls)


@pytest.mark.parametrize(
    "change, message",
    [
        (lambda d: d["operations"].remove(_op(d, "RCY-2")), "'RCY-2' is missing"),
        (
            lambda d: d["operations"].append(
                {
                    "name": "M-999",
                    "type": "mixerop",
                    "attached_feeds": [],
                    "attached_products": [],
                    "ports": {"Feeds": [], "Product": None},
                }
            ),
            "'M-999' is not planned",
        ),
        (lambda d: _op(d, "RCY-1").update(type="heaterop"), "'RCY-1': type reads"),
        (
            lambda d: (
                _op(d, "R-101 Quench Mixer")["attached_feeds"].remove("Quench Gas"),
                _op(d, "R-101 Quench Mixer")["ports"]["Feeds"].remove("Quench Gas"),
            ),
            "'R-101 Quench Mixer': feeds reads",
        ),
        (
            lambda d: _op(d, "E-101 Feed Preheater")["attached_feeds"].remove(
                "Q-E-101"
            ),
            "'E-101 Feed Preheater': energy reads",
        ),
        (lambda d: d["material_streams"].append("Stray"), "material_streams reads"),
    ],
)
def test_every_part_of_the_inventory_is_compared(
    names, built, plan, build, change, message
):
    data = completed_inventory(plan, build)
    completed = read_case(standin_session(data, check=False)[0])
    planned = planned_inventory(
        read_case(standin_session()[0]),
        plan,
        build,
        package=completed.property_package,
        components=completed.components,
    )
    assert inventory_diff(planned, completed) == []
    change(data)
    problems = inventory_diff(planned, read_case(standin_session(data, check=False)[0]))
    assert any(re.search(message, p) for p in problems), problems
    reordered = {**planned, "components": list(reversed(planned["components"]))}
    assert any(
        p.startswith("components reads") for p in inventory_diff(reordered, completed)
    )


def _op(data, name):
    return next(op for op in data["operations"] if op["name"] == name)


def test_the_case_is_hashed_after_the_close(tmp_path, monkeypatch):
    seen = []
    real = completion_run.sha256_file
    folder, session, world, events, arguments = run(tmp_path)

    def hashing(path):
        seen.append((Path(path).name, session.case is None))
        return real(path)

    monkeypatch.setattr(completion_run, "sha256_file", hashing)
    assert run_d0(session, **arguments).outcome == "completed"
    assert ("completed.hsc", True) in seen
    assert all(closed for name, closed in seen if name == "completed.hsc")


def test_a_close_that_raises_after_the_save_keeps_the_case_and_writes_no_record(
    tmp_path,
):
    folder, session, world, events, arguments = run(
        tmp_path, world_options={"fail_at": {"simulation_case.Close.call": "raise"}}
    )
    with pytest.raises(StandinComError, match="the test's choice"):
        run_d0(session, **arguments)
    out = folder.path / D0_DIR / RUN_ID
    assert (out / "completed.hsc").is_file()  # D0 deletes nothing
    assert not (out / RECORD_FILE).exists()
    closes = [r for e, r in events if e == "d0" and r.get("step") == "close"]
    assert closes and closes[-1]["outcome"].startswith("raised StandinComError")


def test_the_saved_file_is_waited_for(tmp_path, monkeypatch):
    # point 7: a bounded wait for the file; here it appears at the second pause
    folder, session, world, events, arguments = run(
        tmp_path,
        world_options={"save_writes": False},
        timeouts=timeouts(save_wait_s=5.0),
    )
    case = folder.path / D0_DIR / RUN_ID / "completed.hsc"
    pauses, now = [], [0.0]

    def pause(seconds):
        pauses.append(seconds)
        now[0] += seconds
        if len(pauses) == 2:
            assert not case.exists()  # SaveAs returned and wrote nothing yet
            case.write_bytes(b"x")

    monkeypatch.setattr(completion_run, "_pause", pause)
    monkeypatch.setattr(completion_run, "_clock", lambda: now[0])
    result = run_d0(session, **arguments)
    assert result.outcome == "completed"
    assert pauses == [completion_run.FILE_POLL_S] * 2
    saved = next(r for e, r in events if e == "d0" and r.get("step") == "saved")
    assert saved["waited_s"] == 2 * completion_run.FILE_POLL_S


def test_the_wait_for_the_file_is_bounded(tmp_path, monkeypatch):
    now = [0.0]
    monkeypatch.setattr(completion_run, "_clock", lambda: now[0])
    monkeypatch.setattr(
        completion_run, "_pause", lambda s: now.__setitem__(0, now[0] + s)
    )
    assert completion_run._wait_for_file(tmp_path / "none.hsc", 1.0) is None
    assert now[0] == 1.0
    (tmp_path / "there.hsc").write_bytes(b"x")
    assert completion_run._wait_for_file(tmp_path / "there.hsc", 1.0) == 0.0


@pytest.mark.parametrize(
    "member",
    [
        "flowsheet.Operations.Remove.call",
        "energy_stream.SetUtilityTagName.call",
        "tray_section.AddFeedStream.call",
        "column_specification.SpecifiedDraw.put.2",
    ],
)
def test_a_stall_on_a_dead_server_ends_in_the_session_timeout(tmp_path, member):
    # every use after the kill fails, as on a server that is gone (review, F8)
    folder, session, world, events, arguments = run(
        tmp_path,
        world_options={"fail_at": {member: "stall"}, "dead_after_kill": True},
    )
    with pytest.raises(SessionTimeout):
        run_d0(session, **arguments)
    assert PID not in world.table.threads and session.case is None
    assert not any(c[0] in ("SaveAs", "Close") for c in world.calls)
    assert not (folder.path / D0_DIR).exists()


def test_the_arguments_order_does_not_change_the_writes(tmp_path):
    # session F's d0_arguments hands the units sorted; the block's order decides
    shuffled = dict(sorted(CS4_ENERGY_ARGS.items()))
    folder, session, world, events, arguments, result = full_run(
        tmp_path, energy=shuffled
    )
    added = [c[1] for c in world.calls if c[0] == "EnergyStreams.Add"]
    units = load_block(TRACKED).energy_units
    assert added == [CS4_ENERGY_ARGS[u]["hysys_name"] for u in units]
