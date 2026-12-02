"""Tests of D1's pure part, ``sketch2sim/optim/specification.py`` (orch_decisions_f2_d1.md).

No HysysSession is made here, and nothing reads the real HYSYS: the guard of the
stand-in module runs in every test. The data are the tracked cs4 files, the tracked d0
record sample (B2's, with its stage-2b keys), and labelled test values.
"""

from __future__ import annotations

import ast
import copy
import dataclasses
import inspect
import json
import math
from pathlib import Path

import pytest

from sketch2sim.optim import spec_manifest as sm
from sketch2sim.optim import specification as sp
from sketch2sim.optim import specification_exec as sx
from sketch2sim.optim.design_basis import load_design_basis
from sketch2sim.optim.hysys.com_facts import Registry, load_registry
from sketch2sim.optim.specification import SpecificationError
from tests.optim import standin_completed_case as st
from tests.optim.standin_completed_case import no_real_hysys  # noqa: F401 - the guard

ROOT = Path(__file__).resolve().parents[2]
REGISTRY = load_registry()
BASIS = load_design_basis(st.BASIS_FILE)
HDA = BASIS.reaction("HDA")
PRODUCT = ("S15", "Benzene")


def problems_of(call, *args, **kwargs) -> tuple[str, ...]:
    with pytest.raises(SpecificationError) as caught:
        call(*args, **kwargs)
    return caught.value.problems


def make_plan(
    tmp_path,
    basis="concentration",
    *,
    rest=None,
    record=None,
    utilities=None,
    monkeypatch=None,
    design_basis=BASIS,
    run3_acceptance=False,
    partial_held_stoichiometry=False,
    conditioned_cs4=False,
):
    case = st.write_case(tmp_path)
    data = record if record is not None else st.d0_record(case)
    manifest = st.whole(rest if rest is not None else st.filled_rest())
    if monkeypatch is not None:
        monkeypatch.setattr(sp, "HYSYS_RATE_BASIS", basis)
    return sp.plan_d1(
        manifest,
        data,
        design_basis,
        product=PRODUCT,
        registry=REGISTRY,
        utilities=utilities if utilities is not None else st.UTILITIES,
        case_file=case,
        run3_acceptance=run3_acceptance,
        partial_held_stoichiometry=partial_held_stoichiometry,
        conditioned_cs4=conditioned_cs4,
    )


@pytest.fixture
def plan(tmp_path, monkeypatch):
    return make_plan(tmp_path, "concentration", monkeypatch=monkeypatch)


# -- the kinetics record as HYSYS's values (point 3) --------------------------------------


def test_the_law_on_the_concentration_basis_is_the_record_as_printed():
    law = sp.hysys_law(HDA, "concentration")
    assert law.reactants == ("Toluene", "Hydrogen", "Benzene", "Methane")
    assert law.stoichiometry == (-1.0, -1.0, 1.0, 1.0)
    assert law.forward_orders == (1.0, 0.5, 0.0, 0.0)
    assert law.reverse_orders == (0.0, 0.0, 0.0, 0.0)
    assert (law.basis_code, law.basis_units, law.rate_units) == (
        3,
        "kgmole/m3",
        "kgmole/m3-s",
    )
    assert law.A == 2.833e7 and law.beta == 0.0
    assert law.E == pytest.approx(148113.8, abs=0.05)
    assert (law.A_reverse, law.E_reverse, law.beta_reverse) == (0.0, law.E, 0.0)
    assert law.phase == sp.VAPOUR_PHASE == 0


def test_the_law_on_the_partial_pressure_basis_divides_a_by_r_to_the_order_sum():
    law = sp.hysys_law(HDA, "partial_pressure")
    assert (law.basis_code, law.basis_units) == (2, "kPa")
    assert law.A == pytest.approx(1181667.5, abs=0.05)  # facts file section 18
    assert law.A == 2.833e7 / sp.reactor.R_GAS**1.5
    assert law.beta == -1.5 and law.order_sum == 1.5
    assert law.E == sp.hysys_law(HDA, "concentration").E


def test_the_six_arrhenius_parameters_are_in_probe_10s_order():
    law = sp.hysys_law(HDA, "partial_pressure")
    assert [m for m, _v in law.arrhenius()] == [
        "ForwardFrequencyFactor",
        "ForwardActivationEnergy",
        "ForwardTemperatureExponent",
        "ReverseFrequencyFactor",
        "ReverseActivationEnergy",
        "ReverseTemperatureExponent",
    ]
    assert law.as_json()["reactants"] == list(law.reactants)


def _reaction(**kinetics_changes):
    data = st.load_json(st.BASIS_FILE)
    kinetics = data["reactions"][0]["kinetics"]
    for key, value in kinetics_changes.items():
        if key == "constants":
            kinetics["parameter_sets"][0]["constants"] = value
        else:
            kinetics[key] = value
    from sketch2sim.optim.design_basis import parse_design_basis

    return parse_design_basis(data).reaction("HDA")


@pytest.mark.parametrize(
    ("changes", "message"),
    [
        (
            {
                "constants": {
                    "k0": {"value": 2.833e7, "unit": "m3/kmol/s"},
                    "E_over_R": {"value": 17814, "unit": "K"},
                }
            },
            "k0 is in",
        ),
        (
            {
                "constants": {
                    "k0": {"value": 2.833e7, "unit": "m^1.5 kmol^-0.5 s^-1"},
                    "E_over_R": {"value": 148.1, "unit": "kJ/mol"},
                }
            },
            "E_over_R is in",
        ),
        ({"orders": {"Toluene": 1, "Hydrogen": 1}}, "orders sum to 1.5, not 2.0"),
    ],
)
def test_the_conversion_refuses_a_unit_it_does_not_know(changes, message):
    reaction = _reaction(**changes)
    (problem,) = problems_of(sp.hysys_law, reaction, "concentration")
    assert message in problem


def test_the_conversion_refuses_an_unknown_basis_and_a_conversion_reaction():
    assert (
        "is not one of concentration, partial_pressure"
        in problems_of(sp.hysys_law, HDA, "molar")[0]
    )
    data = st.load_json(st.BASIS_FILE)
    data["reactions"][0]["type"] = "conversion"
    from sketch2sim.optim.design_basis import parse_design_basis

    reaction = parse_design_basis(data).reaction("HDA")
    assert (
        "only a kinetic reaction"
        in problems_of(sp.hysys_law, reaction, "concentration")[0]
    )


def test_the_rate_basis_is_one_constant_copied_from_the_oracle():
    assert (
        sp.HYSYS_RATE_BASIS == "concentration" and sp.HYSYS_RATE_BASIS in sp.RATE_BASES
    )
    source = inspect.getsource(sp)
    assert source.count('HYSYS_RATE_BASIS: str | None = "concentration"') == 1
    start = source.index('HYSYS_RATE_BASIS: str | None = "concentration"')
    rule = source[start:][:900]
    assert "run plan section 2.1" in rule
    assert "The oracle takes the concentration basis" in rule
    assert "hysys_rate_basis.value" in rule


def test_the_rate_basis_against_the_oracle_record():
    path = ROOT / sx.ORACLE_RECORD_PATH
    if not path.exists():
        pytest.skip("probe16_cs4_oracle.json does not exist (run 1e)")
    record = json.loads(path.read_text(encoding="utf-8"))
    assert sp.HYSYS_RATE_BASIS == record["hysys_rate_basis"]["value"]


# -- the table of COM members (point 2) ----------------------------------------------------


# D1's pre-run declaration order. Each starting handle was verified in Run 3.
_R3_STARTING_HANDLES = (
    "simulation_case.Flowsheet.get",
    "simulation_case.BasisManager.get",
    "basis_manager.FluidPackages.Item.get",
    "column.ColumnFlowsheet.get",
)


# Additional unqualified declarations supported by the current Run 4 publication.
_R4_ADDITIONAL_USES = {
    "flowsheet.MaterialStreams.Names.get",
    "flowsheet.EnergyStreams.Names.get",
    "column_flowsheet.Specifications.Item.get",
    "reaction_set.name.get",
    "separation_stage.name.get",
    "unit_operation.AttachedProducts.Names.get",
    "material_stream.Temperature.GetValue.call",
    "material_stream.Pressure.SetValue.call",
    "material_stream.Pressure.GetValue.call",
    "pump.AdiabaticEfficiencyValue.put",
    "pump.AdiabaticEfficiencyValue.get",
    "compressor.CompAdiabaticEffValue.get",
    "heater.PressureDrop.GetValue.call",
    "cooler.PressureDrop.GetValue.call",
    "pfr.HeatFlow.IsKnown.get",
}


def test_the_table_holds_against_the_registry():
    found = sp.check_members(REGISTRY)
    assert found.problems == ()
    expected = set(_R3_STARTING_HANDLES) | _R4_ADDITIONAL_USES
    assert found.since_verified == tuple(
        row.use for row in sp.MEMBERS if row.use in expected
    )
    for use in _R4_ADDITIONAL_USES:
        assert any(
            entry.status == "verified" and "R4" in entry.probes and 26 in entry.sections
            for entry in REGISTRY.find(*sp.use_parts(use))
        ), use
    for use in _R3_STARTING_HANDLES:
        assert any(
            entry.status == "verified" and "R3" in entry.probes and 25 in entry.sections
            for entry in REGISTRY.find(*sp.use_parts(use))
        ), use


def test_every_unverified_use_is_on_the_tuple_for_run_3():
    unverified = {row.use for row in sp.MEMBERS if row.status != sp.VERIFIED}
    assert set(sp.FIRST_EXECUTIONS_RUN3) == unverified
    assert len(sp.FIRST_EXECUTIONS_RUN3) == len(set(sp.FIRST_EXECUTIONS_RUN3))


def test_each_verified_row_names_its_entry_and_copies_its_condition():
    by_id = {m.id: m for m in REGISTRY.members}
    for row in sp.MEMBERS:
        assert row.status in sp.STATUSES
        if row.status == sp.VERIFIED:
            assert by_id[row.id].status == "verified", row
            assert by_id[row.id].condition == row.condition, row
        else:
            assert row.id == row.use.split("@")[0], row
            assert row.source, row
    assert sp._row("simulation_case.SaveAs.call").id == "simulation_case.SaveAs.call.2"


def _registry_with(entry_id: str, **changes) -> Registry:
    members = []
    for m in REGISTRY.members:
        if m.id == entry_id:
            m = dataclasses.replace(m, **changes)
        members.append(m)
    return Registry(REGISTRY.hysys, tuple(members))


def test_a_changed_condition_or_status_refuses_the_table():
    changed = _registry_with(
        "pfr.TubeLengthValue.put", condition="with the solver running"
    )
    (problem,) = sp.check_members(changed).problems
    assert "pfr.TubeLengthValue.put" in problem and "condition" in problem
    negative = _registry_with("tee.SplitsValue.put", status="negative")
    assert "is negative, not verified" in sp.check_members(negative).problems[0]
    gone = Registry(
        REGISTRY.hysys,
        tuple(m for m in REGISTRY.members if m.id != "solver.IsSolving.get"),
    )
    assert "has no entry 'solver.IsSolving.get'" in sp.check_members(gone).problems[0]


def test_a_use_outside_the_table_is_refused_and_a_newly_verified_row_reported():
    assert sp.check_members(REGISTRY, ["pfr.TotalVolume.GetValue.call"]).problems == (
        "the use 'pfr.TotalVolume.GetValue.call' is not in D1's table of COM members",
    )
    # Omit one measured row in this test fixture, then restore the actual public record.
    use = "column_flowsheet.Specifications.Item.get"
    without = Registry(
        REGISTRY.hysys, tuple(m for m in REGISTRY.members if m.id != use)
    )
    assert not without.is_verified(*sp.use_parts(use))
    before = sp.check_members(without)
    after = sp.check_members(REGISTRY)
    assert before.problems == after.problems == ()
    assert use in after.since_verified
    assert tuple(u for u in after.since_verified if u != use) == before.since_verified
    twice = (*sp.MEMBERS, sp.MEMBERS[0])
    assert "twice" in sp.check_members(REGISTRY, table=twice).problems[0]


def test_use_parts_drops_the_qualifier():
    assert sp.use_parts("energy_stream.SetUtilityTagName.call@column") == (
        "energy_stream",
        "SetUtilityTagName",
        "call",
    )
    assert sp.use_parts("material_stream.Temperature.SetValue.call") == (
        "material_stream",
        "Temperature.SetValue",
        "call",
    )
    with pytest.raises(SpecificationError):
        sp.use_parts("solver.get")


# -- the reader of d0_record.json (point 4) -------------------------------------------------


def test_the_reader_reads_the_tracked_sample():
    d0 = sp.read_d0_record(st.d0_record())
    assert d0.component_order == ("Toluene", "Hydrogen", "Methane", "Benzene")
    assert d0.operation_of("H-101") == ("H-101 Feed Heater", "heaterop")
    assert [r for r, _h in d0.substituted["R-101"]] == [
        "bed_1",
        "quench_mixer",
        "bed_2",
    ]
    assert dict(d0.internal_streams["R-101"]) == {
        "bed_1_outlet": "R-101 Bed 1 Outlet",
        "bed_2_inlet": "R-101 Bed 2 Inlet",
    }
    assert d0.recycles["RCY-1"] == sp.RecycleHandle(
        "RCY-1", "S8", "Separator Gas", "Separator Gas RCY"
    )
    assert d0.column_specs["T-101"] == (
        ("Benzene Purity", "clmcompfracspec"),
        ("Benzene Recovery", "clmcomprecoveryspec"),
    )
    assert d0.added_outlets["V-101"] == (("VapourProduct", "V-101 Vent"),)
    assert d0.streams["S15"] == "Benzene" and d0.energy_streams["H-101"] == "Q-H-101"
    assert [t.stream_id for t in d0.tears] == ["S8", "S11"]
    assert d0.tears[0].molar_flow == 801.4 and d0.tears[0].unit_T == "C"
    assert len(d0.terms) == 14
    assert d0.d0_columns["T-101"] == sp.ColumnReadBack(
        25, ("12__Main Tower",), None, None
    )
    assert d0.operations["R-101 Bed 2"].feeds == ("R-101 Bed 2 Inlet",)
    assert d0.case_sha256 and set(d0.ir_hashes) == {"unit_view", "topology"}
    with pytest.raises(TypeError):
        d0.units["X"] = None  # frozen


def test_the_reader_is_pinned_by_the_tracked_sample_alone():
    sample = st.load_json(st.SAMPLE_FILE)
    assert [k for k in sp.D0_STAGE2B_KEYS if k not in sample] == []
    d0 = sp.read_d0_record(sample)
    assert set(d0.d0_recycles) == {"RCY-1", "RCY-2"}
    assert all(r["is_ignored"] is True for r in d0.d0_recycles.values())
    assert d0.completed_case["path"].endswith("completed.hsc")
    assert d0.tags["E-103"]["needs_tag"] is True  # E-103's utility: B2's test value


@pytest.mark.parametrize(
    ("path", "message"),
    [
        (
            ("handle_table", "units", "RCY-1", "estimate"),
            "handle_table.units.RCY-1.estimate.hysys_name: is missing",
        ),
        (
            ("handle_table", "units", "R-101", "objects"),
            "handle_table.units.R-101.objects: is missing",
        ),
        (("completion", "tears"), "completion.tears: is missing"),
        (("structure_operations",), "structure_operations: is missing"),
        (("columns", "T-101", "top_kPa"), "columns.T-101.top_kPa: is missing"),
        (("completed_case", "sha256"), "completed_case.sha256: is missing"),
        (("inputs", "hashes", "case"), "inputs.hashes.case: is missing"),
        (("component_order",), "component_order: is missing"),
    ],
)
def test_the_reader_refuses_a_missing_path(path, message):
    data = st.d0_record()
    node = data
    for key in path[:-1]:
        node = node[key]
    del node[path[-1]]
    assert message in problems_of(sp.read_d0_record, data)


def test_the_reader_refuses_malformed_values():
    data = st.d0_record()
    data["recycles"]["RCY-1"]["is_ignored"] = "yes"
    data["columns"]["T-101"]["trays"] = 25.0
    data["completion"]["tears"][0]["estimate"]["T"] = "38"
    data["handle_table"]["units"]["P-101A/B"]["hysys_name"] = ""
    problems = problems_of(sp.read_d0_record, data)
    assert "recycles.RCY-1.is_ignored: must be true or false" in problems
    assert "columns.T-101.trays: must be a whole number" in problems
    assert "completion.tears[0].estimate.T: must be a number" in problems
    assert "handle_table.units.P-101A/B.hysys_name: must be a text" in problems
    assert problems_of(sp.read_d0_record, [])[0] == "d0_record: must be an object"


# -- the gate's inputs (point 5) ----------------------------------------------------------


def test_cs4s_gate_inputs_come_from_the_handle_table_and_the_operations():
    spec = sm.parse_manifest(st.whole(st.filled_rest()))
    d0 = sp.read_d0_record(st.d0_record())
    inputs = sp.gate_inputs(spec, d0, product=PRODUCT)
    assert [c.name for c in inputs.columns] == ["T-101 Benzene Column"]
    assert inputs.columns[0].feeds == ("Column Feed",)
    assert inputs.columns[0].products == (
        "Column Bottoms",
        "Drum Gas",
        "Benzene Product",
    )
    assert {(r.name, r.inlet, r.outlet) for r in inputs.recycles} == {
        ("RCY-1", "Separator Gas", "Separator Gas RCY"),
        ("RCY-2", "Column Bottoms", "Column Bottoms RCY"),
    }
    assert set(inputs.feeds) == {"Toluene", "Hydrogen"}
    assert set(inputs.products) == {
        "Benzene",
        "S16",
        "Flash Gas",
        "Drum Gas",
        "V-101 Vent",
    }
    assert set(inputs.energy_streams) == {
        "Q-P-101AB",
        "Q-E-101",
        "Q-H-101",
        "Q-C-101AB",
        "Q-E-102",
        "Q-E-103",
        "Q-E-105",
        "Q-Condenser",
        "Q-Reboiler",
    }
    assert (inputs.product.stream, inputs.product.component) == ("Benzene", "Benzene")
    assert (inputs.pin.stream, inputs.pin.component, inputs.pin.value) == (
        "Benzene Product",
        "Benzene",
        0.995,
    )
    assert inputs.component_order == ("Toluene", "Hydrogen", "Methane", "Benzene")
    assert len(inputs.extra_reads) == 8


def test_the_molecular_weights_cover_exactly_the_order_from_formulas():
    weights = sp.molecular_weights(("Toluene", "Hydrogen", "Methane", "Benzene"))
    assert list(weights) == ["Toluene", "Hydrogen", "Methane", "Benzene"]
    assert weights["Benzene"] == pytest.approx(6 * 12.011 + 6 * 1.008)
    assert (
        abs(
            weights["Toluene"]
            + weights["Hydrogen"]
            - weights["Benzene"]
            - weights["Methane"]
        )
        < 1e-12
    )
    assert (
        "no formula for Xylene"
        in problems_of(sp.molecular_weights, ("Toluene", "Xylene"))[0]
    )


def test_the_invariant_reads_take_every_read_once_in_the_records_order():
    reads = sp.invariant_reads(sp.read_d0_record(st.d0_record()))
    assert [(r["object"], r["name"], r["member"]) for r in reads] == [
        ("operation", "H-101 Feed Heater", "DutyValue"),
        ("operation", "R-101 Bed 1", "HeatFlow"),
        ("operation", "R-101 Bed 2", "HeatFlow"),
        ("stream", "R-101 Bed 2 Inlet", "MolarFlow"),
        ("stream", "R-101 Bed 1 Outlet", "MolarFlow"),
        ("stream", "Quench Gas", "MolarFlow"),
        ("stream", "V-101 Vent", "MolarFlow"),
        ("stream", "Drum Liquid", "MolarFlow"),
    ]


def test_the_gate_inputs_refuse_a_feed_or_a_product_they_cannot_place():
    spec = sm.parse_manifest(st.whole(st.filled_rest()))
    record = st.d0_record()
    del record["handle_table"]["streams"]["S15"]
    d0 = sp.read_d0_record(record)
    assert "the product stream 'S15' is not in the handle table" in problems_of(
        sp.gate_inputs, spec, d0, product=PRODUCT
    )
    record = st.d0_record()
    record["structure_operations"]["Mixer to E-101"]["feeds"].append("Spare Feed")
    d0 = sp.read_d0_record(record)
    (problem,) = problems_of(sp.gate_inputs, spec, d0, product=PRODUCT)
    assert "are not the manifest's feed streams" in problem


# -- the planner (points 1, 4, 5 and 12) -----------------------------------------------------


def test_the_tracked_cs4_file_plans_with_nothing_waiting(tmp_path):
    session, world = st.standin_session()
    case = st.write_case(tmp_path)
    plan = sp.plan_d1(
        st.whole(st.load_json(st.SPEC_FILE)),
        st.d0_record(case),
        BASIS,
        product=PRODUCT,
        registry=REGISTRY,
        utilities=st.UTILITIES,
        case_file=case,
    )
    assert plan.law.basis == sp.HYSYS_RATE_BASIS == "concentration"
    assert [b.volume for b in plan.beds] == [31.038073392511983, 12.428427836366676]
    assert world.accesses == []  # the plan is pure


def test_a_filled_manifest_with_no_rate_basis_is_refused(tmp_path, monkeypatch):
    monkeypatch.setattr(sp, "HYSYS_RATE_BASIS", None)
    assert problems_of(make_plan, tmp_path) == (
        "HYSYS_RATE_BASIS waits for the oracle probe P16 (run 1d), part 0: the rate basis is not set",
    )


@pytest.mark.parametrize("basis", sp.RATE_BASES)
def test_the_plan_holds_the_protocols_blocks_in_order(tmp_path, monkeypatch, basis):
    plan = make_plan(tmp_path, basis, monkeypatch=monkeypatch)
    assert [b.name for b in plan.blocks] == [
        "read_start",
        "tags",
        "segments",
        "reaction_set",
        "writes",
        "release",
        "column_startup",
        "final_specs",
        "recycle_settings",
        "close:RCY-1",
        "column:RCY-1",
        "close:RCY-2",
        "column:RCY-2",
    ]
    assert {b.timeout for b in plan.blocks} <= {
        f.name for f in dataclasses.fields(sp.D1Timeouts)
    }
    assert plan.law.basis == basis
    assert plan.closure_order == ("RCY-1", "RCY-2") and plan.recycles == (
        "RCY-1",
        "RCY-2",
    )
    assert sp.check_members(REGISTRY, plan.uses()).problems == ()
    assert plan.reactor_feeds == ("Heated Feed", "Quench Gas")
    assert plan.reactor_outlets == ("Reactor Effluent",)
    keys = plan.inputs["base_key_inputs"]
    assert set(keys) == {
        "fork_case_sha256",
        "manifest_sha256",
        "ir_hashes",
        "d0_version",
        "d1_version",
    }
    assert (
        keys["d1_version"] == sp.D1_VERSION
        and keys["manifest_sha256"] == plan.manifest_sha256
    )


def _block(plan, name):
    return next(b for b in plan.blocks if b.name == name)


def test_run3_maps_only_the_simulator_name_and_changes_the_base_key(tmp_path):
    rest = st.load_json(st.SPEC_FILE)
    ordinary = make_plan(tmp_path, rest=rest)
    run3 = make_plan(tmp_path, rest=rest, run3_acceptance=True)
    assert tuple(run3.spec.reaction_sets[run3.set_name].reactions) == ("HDA",)
    assert ordinary.law == sp.hysys_law(HDA, "concentration")
    assert ordinary.law.reaction == "HDA"
    assert run3.law == dataclasses.replace(ordinary.law, reaction="HDA Catalytic")
    for plan, version in ((ordinary, "m1-d1-2"), (run3, "m1-d1-2-run3")):
        assert plan.inputs["base_key_inputs"]["d1_version"] == version
        steps = [step for block in plan.blocks for step in block.steps]
        assert [
            step.law.reaction for step in steps if isinstance(step, sp.BuildReactionSet)
        ] == [plan.law.reaction]
        assert [
            step.label
            for step in steps
            if isinstance(step, sp.Release) and step.observe_law
        ] == (["open loop"] if plan is run3 else [])
        assert [
            (step.bed, step.handle) for step in steps if isinstance(step, sp.BedSet)
        ] == [
            (bed.hysys_name, "add_handle" if plan is run3 else sp.BED_SET_HANDLE)
            for bed in plan.beds
        ]
    keys = [sp._thaw(plan.inputs["base_key_inputs"]) for plan in (ordinary, run3)]
    assert sm.canonical_json(keys[0]) != sm.canonical_json(keys[1])
    assert {**keys[0], "d1_version": keys[1]["d1_version"]} == keys[1]


@pytest.mark.parametrize(
    "change", ["case", "d0_case", "set", "reaction", "beds", "basis", "opt_in_type"]
)
def test_run3_refuses_ineligible_cases_and_ordinary_identity_is_generic(
    tmp_path, monkeypatch, change
):
    rest = st.filled_rest()
    record = st.d0_record(st.write_case(tmp_path))
    design = BASIS
    basis = "concentration"
    switch = True
    logical = "HDA"
    if change == "case":
        design = BASIS.model_copy(update={"case": "Another HDA case"})
    elif change == "d0_case":
        record["run_name"] = "another_case_with_the_same_reaction_and_beds"
    elif change == "set":
        rest["reaction_sets"]["Different set"] = rest["reaction_sets"].pop(
            "HDA Catalytic Set"
        )
        rest["units"]["R-101"]["reaction_set"] = "Different set"
    elif change == "reaction":
        logical = "Other kinetics"
        design = BASIS.model_copy(
            update={"reactions": (HDA.model_copy(update={"name": logical}),)}
        )
        rest["reaction_sets"]["HDA Catalytic Set"]["reactions"] = [logical]
    elif change == "beds":
        rest["units"]["R-101"]["beds"].reverse()
    elif change == "basis":
        basis = "partial_pressure"
    else:
        switch = 1
    args = dict(rest=rest, record=record, design_basis=design, monkeypatch=monkeypatch)
    assert make_plan(tmp_path, basis, **args).law.reaction == logical
    assert problems_of(make_plan, tmp_path, basis, run3_acceptance=switch, **args)


def test_partial_held_stoichiometry_is_a_distinct_cs4_acceptance_profile(tmp_path):
    historical = make_plan(tmp_path, run3_acceptance=True)
    updated = make_plan(tmp_path, run3_acceptance=True, partial_held_stoichiometry=True)
    old_key = dict(historical.inputs["base_key_inputs"])
    new_key = dict(updated.inputs["base_key_inputs"])
    assert old_key["d1_version"] == "m1-d1-2-run3"
    assert new_key["d1_version"] == "m1-d1-2-cs4-partial-held-stoich"
    assert {**old_key, "d1_version": new_key["d1_version"]} == new_key
    assert updated.law == historical.law and updated.blocks == historical.blocks
    assert problems_of(make_plan, tmp_path, partial_held_stoichiometry=True)
    assert problems_of(
        make_plan, tmp_path, run3_acceptance=True, partial_held_stoichiometry=1
    )
    other = BASIS.model_copy(update={"case": "a different case"})
    assert problems_of(
        make_plan,
        tmp_path,
        run3_acceptance=True,
        partial_held_stoichiometry=True,
        design_basis=other,
    )


def test_conditioned_cs4_has_its_own_key_and_keeps_the_regression_inputs(tmp_path):
    profiles = [
        ({}, sp.D1_VERSION),
        ({"run3_acceptance": True}, sp.RUN3_D1_VERSION),
        (
            {"run3_acceptance": True, "partial_held_stoichiometry": True},
            sp.CS4_PARTIAL_STOICH_VERSION,
        ),
        (
            {
                "run3_acceptance": True,
                "partial_held_stoichiometry": True,
                "conditioned_cs4": True,
            },
            sp.CS4_CONDITIONED_VERSION,
        ),
    ]
    keys = []
    for flags, version in profiles:
        plan = make_plan(tmp_path, **flags)
        key = dict(plan.inputs["base_key_inputs"])
        assert key.pop("d1_version") == version
        keys.append(key)
    assert keys.count(keys[0]) == 4
    assert len({version for _, version in profiles}) == 4


@pytest.mark.parametrize(
    "flags",
    [
        {"conditioned_cs4": True},
        {"run3_acceptance": True, "conditioned_cs4": True},
        {"partial_held_stoichiometry": True, "conditioned_cs4": True},
        {
            "run3_acceptance": True,
            "partial_held_stoichiometry": True,
            "conditioned_cs4": 1,
        },
    ],
)
def test_conditioned_cs4_rejects_incompatible_flags(tmp_path, flags):
    assert problems_of(make_plan, tmp_path, **flags)


def test_conditioned_cs4_refuses_another_case_or_reversed_recycles(tmp_path):
    flags = {
        "run3_acceptance": True,
        "partial_held_stoichiometry": True,
        "conditioned_cs4": True,
    }
    other = BASIS.model_copy(update={"case": "another case"})
    assert problems_of(make_plan, tmp_path, design_basis=other, **flags)
    rest = st.filled_rest()
    rest["solve_order"][-2:] = ["close:RCY-2", "close:RCY-1"]
    assert "RCY-1 then RCY-2" in " ".join(
        problems_of(make_plan, tmp_path, rest=rest, **flags)
    )


def test_the_writes_follow_solve_order_and_read_every_value_back(plan):
    writes = _block(plan, "writes").steps
    targets = [getattr(s, "target", None) and s.target.name for s in writes]
    order = [
        targets.index(n)
        for n in ("Toluene", "Hydrogen", "Separator Gas RCY", "Column Bottoms RCY")
    ]
    assert order == sorted(order)
    feed_t = next(
        s
        for s in writes
        if isinstance(s, sp.Write)
        and s.target.name == "Toluene"
        and s.member == "Temperature"
    )
    assert (feed_t.value, feed_t.unit, feed_t.use) == (
        25.0,
        "C",
        "material_stream.Temperature.SetValue.call@feed",
    )
    outlet = next(
        s
        for s in writes
        if isinstance(s, sp.Write) and s.target.name == "Preheated Feed"
    )
    assert (outlet.value, outlet.use) == (
        225.0,
        "material_stream.Temperature.SetValue.call",
    )
    estimate = [
        s
        for s in writes
        if isinstance(s, sp.Write) and s.target.name == "Separator Gas RCY"
    ]
    assert [(s.member, s.value) for s in estimate[:3]] == [
        ("Temperature", 38.0),
        ("Pressure", 2390.0),
        ("MolarFlow", 801.4),
    ]
    assert estimate[3].value == (
        0.00095,
        0.59221,
        0.39816,
        0.00868,
    )  # in component order
    assert all(s.read_back for s in writes if isinstance(s, sp.Write))
    beds = [s for s in writes if isinstance(s, sp.BedGeometry)]
    assert [(b.bed, b.volume, b.diameter) for b in beds] == [
        ("R-101 Bed 1", 31.038073392511983, 2.3),  # the oracle's volumes
        ("R-101 Bed 2", 12.428427836366676, 2.3),
    ]
    assert [s.bed for s in writes if isinstance(s, sp.BedSet)] == [
        "R-101 Bed 1",
        "R-101 Bed 2",
    ]
    tees = [s for s in writes if isinstance(s, sp.TeeSplits)]
    assert [t.tee for t in tees] == ["Tee from V-102 (overhead)", "Tee from C-101AB"]
    assert dict(tees[0].splits) == {
        "Separator Gas": pytest.approx(0.728016, abs=1e-6),
        "S16": pytest.approx(0.271984, abs=1e-6),
    }
    pressures = [
        s for s in writes if isinstance(s, sp.Write) and s.target.kind == "tray_section"
    ]
    assert [(s.member, s.value) for s in pressures] == [
        ("TopStagePressure", 250.0),
        ("BottomStagePressure", 280.0),
    ]
    goals = [(g.spec, g.value, g.unit) for g in writes if isinstance(g, sp.Goal)]
    assert goals == [
        ("Benzene Purity", 0.995, None),
        ("Benzene Recovery", 0.99, None),
        ("Ovhd Vap Rate", 1.0, "kgmole/h"),
        ("Reflux Ratio", 2.0, None),
        ("Distillate Rate", 105.6, "kgmole/h"),
    ]
    actives = [a.active for a in writes if isinstance(a, sp.Activate)]
    assert actives == [(), ("Ovhd Vap Rate", "Reflux Ratio", "Distillate Rate")]
    effs = [
        (s.target.name, s.member, s.use)
        for s in writes
        if isinstance(s, sp.Write) and "Eff" in s.member
    ]
    assert effs == [
        (
            "P-101AB Toluene Feed Pumps",
            "AdiabaticEfficiencyValue",
            "pump.AdiabaticEfficiencyValue.put",
        ),
        (
            "C-101AB Recycle Gas Compressor",
            "CompAdiabaticEffValue",
            "compressor.CompAdiabaticEffValue.put",
        ),
    ]


def test_the_start_reads_hold_the_manifest_and_d0s_columns(plan):
    checks = {(c.target.name, c.member): c for c in _block(plan, "read_start").steps}
    assert checks[("T-101 Benzene Column", "NumberOfTrays")].expect == 25
    assert checks[("T-101 Benzene Column", "FeedStages")].expect == ("12__Main Tower",)
    assert checks[("T-101 Benzene Column", "TopStagePressure")].expect is None
    assert checks[("RCY-1", "IsIgnored")].expect is True
    assert checks[("R-101 Bed 1", "VoidFraction")].expect == 1.0
    assert checks[("R-101 Bed 1", "NumberOfSegments")].record_only
    assert checks[("RCY-1", "RecycleConvergence")].expect == 2  # D0's recorded value
    package = "the fluid package"
    assert checks[(package, "PropertyPackageName")].expect == "SRK"
    assert checks[(package, "ReactionPackage.ReactionSets")].expect == ()
    case = "the reaction package manager"
    assert checks[(case, "ReactionSets")].expect == ()
    reactions = checks[(case, "Reactions")]
    assert reactions.expect == ("HDA",) and reactions.lacks
    energy = [c for c in _block(plan, "read_start").steps if c.member == "HeatFlow"]
    assert [(c.target.item, c.how, c.record_only) for c in energy] == [
        ("Q-Condenser", "is_known", True),
        ("Q-Reboiler", "is_known", True),
    ]


def test_the_tags_take_the_tag_of_the_utilities_table(tmp_path, monkeypatch):
    plan = make_plan(tmp_path, monkeypatch=monkeypatch)
    tags = _block(plan, "tags").steps
    assert [(t.target.item, t.tag, t.needs_tag) for t in tags] == [
        ("Q-Condenser", "Cooling Water", True),
        ("Q-Reboiler", "MP Steam", True),
    ]
    utilities = copy.deepcopy(st.UTILITIES)
    del utilities["Cooling Water"]
    other = tmp_path / "other"
    other.mkdir()
    problems = problems_of(make_plan, other, utilities=utilities)
    assert (
        "units.T-101.energy_streams.condenser: the utility 'Cooling Water' is not a row "
        "of the utilities table" in problems
    )


def test_the_final_specifications_and_the_recycles(plan):
    final = _block(plan, "final_specs").steps
    assert isinstance(final[0], sp.AddTemperatureSpec) and (
        final[0].name,
        final[0].value,
        final[0].unit,
    ) == ("Condenser Temperature", 80.0, "C")
    goals = dict(final[1].goals)
    assert (
        goals["Distillate Rate"] == pytest.approx(105.6 / 3600.0)
        and goals["Condenser Temperature"] == 80.0
    )
    assert final[2].active == (
        "Benzene Purity",
        "Benzene Recovery",
        "Condenser Temperature",
    )
    assert final[3].run_first
    settings = _block(plan, "recycle_settings").steps
    assert isinstance(settings[0], sp.Hold)
    assert {(s.member, s.value) for s in settings[1:]} == {
        *((m, sp.BASE_CASE_SENSITIVITY) for m in sp.SENSITIVITY_MEMBERS),
        ("MaximumIterationsValue", 100.0),
    }
    first, second = _block(plan, "close:RCY-1").steps, _block(plan, "close:RCY-2").steps
    assert [type(s).__name__ for s in first] == ["Write", "Release"]
    assert [type(s).__name__ for s in second] == ["Hold", "Write", "Release"]
    assert (first[0].member, first[0].value) == ("IsIgnored", False)


def test_the_plan_refuses_a_case_that_is_not_d0s(tmp_path, monkeypatch):
    case = st.write_case(tmp_path)
    record = st.d0_record(case)
    case.write_bytes(b"another case")
    monkeypatch.setattr(sp, "HYSYS_RATE_BASIS", "concentration")
    problems = problems_of(
        sp.plan_d1,
        st.whole(st.filled_rest()),
        record,
        BASIS,
        product=PRODUCT,
        registry=REGISTRY,
        utilities=st.UTILITIES,
        case_file=case,
    )
    assert problems == (
        f"the completed case {case} is not the one D0 recorded (completed_case.sha256)",
    )


@pytest.mark.parametrize(
    ("change", "message"),
    [
        (
            lambda r: r["columns"]["T-101"].update(trays=24),
            "columns.T-101.trays: D0 read 24, the manifest has 25",
        ),
        (
            lambda r: r["columns"]["T-101"].update(feed_stages=["13__Main Tower"]),
            "the manifest has the feed at stage 12",
        ),
        (
            lambda r: r["recycles"]["RCY-2"].update(is_ignored=False),
            "recycles: D0's record must list",
        ),
        (
            lambda r: r["handle_table"]["streams"]["S1"].update(hysys_name="Toluene 2"),
            "streams.S1: the manifest names 'Toluene'",
        ),
        (
            lambda r: r["handle_table"]["units"]["E-101"].update(hysys_name="E-101 2"),
            "units.E-101: the manifest names",
        ),
        (
            lambda r: r["completion"]["tears"][0]["estimate"].update(unit_T="K"),
            "D1 writes an estimate in C and kPa",
        ),
        (
            lambda r: r["completion"]["tears"][0]["estimate"]["composition"].update(
                Xylene=0.0
            ),
            "Xylene not in the component order",
        ),
    ],
)
def test_the_plan_refuses_a_d0_record_that_disagrees(
    tmp_path, monkeypatch, change, message
):
    case = st.write_case(tmp_path)
    record = st.d0_record(case)
    change(record)
    monkeypatch.setattr(sp, "HYSYS_RATE_BASIS", "concentration")
    problems = problems_of(
        sp.plan_d1,
        st.whole(st.filled_rest()),
        record,
        BASIS,
        product=PRODUCT,
        registry=REGISTRY,
        utilities=st.UTILITIES,
        case_file=case,
    )
    assert any(message in p for p in problems), problems


@pytest.mark.parametrize(
    ("change", "message"),
    [
        (
            lambda m: m["solve_order"].insert(3, "V-999"),
            "solve_order[3]: 'V-999' is none of",
        ),
        (
            lambda m: m["solve_order"].insert(3, "V-101"),
            "solve_order names V-101 more than once",
        ),
        (
            lambda m: m["streams"]["S1"]["T"].update(unit="K"),
            "streams.S1.T: D1 writes it in C, not 'K'",
        ),
        (
            lambda m: m["units"]["E-101"]["specs"]["PressureDrop"].update(unit="bar"),
            "D1 writes it in kPa, not 'bar'",
        ),
        (
            lambda m: m["units"]["V-103"]["specs"].update(
                PressureDrop={"value": 1.0, "unit": "kPa", "role": "fixed"}
            ),
            "D1 writes no 'PressureDrop' on a 'flashtank'",
        ),
    ],
)
def test_the_plan_refuses_a_manifest_it_cannot_write(
    tmp_path, monkeypatch, change, message
):
    rest = st.filled_rest()
    change(rest)
    monkeypatch.setattr(sp, "HYSYS_RATE_BASIS", "concentration")
    problems = problems_of(make_plan, tmp_path, rest=rest)
    assert any(message in p for p in problems), problems


def test_the_plan_imports_nothing_of_session_bs_modules_nor_basis_check():
    for module in (
        sp,
        __import__("sketch2sim.optim.specification_exec", fromlist=["x"]),
    ):
        tree = ast.parse(inspect.getsource(module))
        names = set()
        for node in ast.walk(tree):
            if isinstance(node, ast.ImportFrom):
                names.add(node.module or "")
                names.update(alias.name for alias in node.names)
            elif isinstance(node, ast.Import):
                names.update(alias.name for alias in node.names)
        for forbidden in (
            "completion",
            "completion_exec",
            "completion_run",
            "basis_check",
            "register",
            "standin_fork_build",
        ):
            assert not any(
                n == forbidden or n.endswith("." + forbidden) for n in names
            ), (module, forbidden)


# -- the timeouts (point 10) -----------------------------------------------------------------


def test_the_timeouts_are_required_and_positive():
    names = [f.name for f in dataclasses.fields(sp.D1Timeouts)]
    assert all(
        f.default is dataclasses.MISSING for f in dataclasses.fields(sp.D1Timeouts)
    )
    timeouts = sp.D1Timeouts(*range(1, len(names) + 1))
    assert timeouts.total(recycles=2) == sum(range(1, len(names) + 1)) + 2 * (
        timeouts.release_s + timeouts.column_s
    )
    for bad in (0, -1.0, math.inf, True, "60"):
        with pytest.raises(ValueError):
            sp.D1Timeouts(*([60.0] * (len(names) - 1)), bad)
    with pytest.raises(ValueError):
        timeouts.total(recycles=-1)


# -- the reactor check (point 6) ---------------------------------------------------------------


def _module_reads(plan, *, dT=0.0):
    values = st.oracle_values()
    st.two_bed_values(values, plan.law, plan.beds)
    reads = {}
    for name in (
        "Heated Feed",
        "R-101 Bed 1 Outlet",
        "R-101 Bed 2 Inlet",
        "Reactor Effluent",
    ):
        state = values["streams"][name]
        reads[name] = {
            "T_C": state["T_C"] + (dT if name == "R-101 Bed 1 Outlet" else 0.0),
            "P_kPa": state["P_kPa"],
            "flows": state["flows"],
            "molar_density": state["P_kPa"]
            / (st.STANDIN_Z * sp.reactor.R_GAS * (state["T_C"] + 273.15)),
        }
    return reads


@pytest.mark.parametrize("basis", sp.RATE_BASES)
def test_the_reactor_check_passes_on_reads_the_module_reproduces(
    tmp_path, monkeypatch, basis
):
    plan = make_plan(tmp_path, basis, monkeypatch=monkeypatch)
    check = sp.reactor_check(plan.law, plan.beds, _module_reads(plan))
    assert check["passed"] and [b["within"] for b in check["beds"]] == [True, True]
    if basis == "concentration":
        assert check["beds"][0]["Zbar"] == pytest.approx(st.STANDIN_Z)


def test_the_reactor_check_records_a_mismatch_outside_its_band(plan):
    check = sp.reactor_check(plan.law, plan.beds, _module_reads(plan, dT=1.5))
    assert not check["passed"] and check["beds"][0]["within"] is False
    # the outlet read 1.5 K hot; Zbar takes that read too, which moves the module a little
    assert -1.6 < check["beds"][0]["dT_K"] < -1.4
    inside = sp.reactor_check(plan.law, plan.beds, _module_reads(plan, dT=0.9))
    assert inside["beds"][0]["within"] is True
    missing = sp.reactor_check(plan.law, plan.beds, {})
    assert not missing["passed"] and "error" in missing["beds"][0]


def test_the_band_is_one_named_constant():
    assert sp.REACTOR_CHECK_BAND == sp.Band(1.0, 0.005)


# -- the match report (point 7) -----------------------------------------------------------------


SNAPSHOT = {
    "conversion": 0.75,
    "beds": {"Bed 1": {"outlet_T_C": 655.0}},
    "streams": {
        "S": {
            "T_C": 38.0,
            "P_kPa": 250.0,
            "F_kgmole_h": 10.0,
            "flows_kgmole_h": {"A": 10.0},
        }
    },
    "duties_kW": {"Q": 100.0},
}
READINGS = (
    "conversion",
    "bed_exit_T_C:Bed 1",
    "stream:S:T_C",
    "stream:S:P_kPa",
    "stream:S:F_kgmole_h",
    "stream:S:flow:A",
    "duty_kW:Q",
)


def test_the_listed_readings_expand_match_readings_over_the_snapshot():
    assert sp.listed_readings(SNAPSHOT) == READINGS
    assert sp.snapshot_readings(SNAPSHOT)["stream:S:flow:A"] == 10.0


def test_bed_set_comparison_is_opt_in_and_keeps_incomplete_fixture_evidence():
    measured = sp.snapshot_readings(SNAPSHOT)
    arguments = dict(
        oracle=measured,
        tolerances=dict.fromkeys(READINGS, 0.0),
        record_exists=True,
        reactor={
            "passed": False,
            "beds": [{"bed": "Bed 1", "error": "unreadable feed"}],
        },
        law={"A": 2.0},
        oracle_law={"A": 2.0},
    )
    historical = sp.match_report(SNAPSHOT, **arguments)
    assert (
        historical["verdict"] == "failed (reactor check)"
        and "bed_sets" not in historical
    )
    with pytest.raises(ValueError, match="supply both"):
        sp.match_report(SNAPSHOT, **arguments, observed_bed_sets={"Bed 1": "Other"})
    run6 = sp.match_report(
        SNAPSHOT,
        **arguments,
        observed_bed_sets={"Bed 1": "Other"},
        expected_bed_sets={"Bed 1": "Target"},
    )
    assert run6["bed_sets"] == {
        "Bed 1": {"d1": "Other", "oracle": "Target", "same": False}
    }
    assert run6["verdict"] == "incomplete" and "unreadable feed" in run6["reason"]
    assert "Bed 1.ReactionSet" in run6["failed"]


def test_the_match_waits_while_the_record_is_absent_and_fails_once_it_exists():
    report = sp.match_report(
        SNAPSHOT,
        oracle=None,
        tolerances=None,
        record_exists=False,
        reactor={"passed": True},
    )
    assert report["verdict"] == "waits" and len(report["waits"]) == len(READINGS) + 1
    report = sp.match_report(
        SNAPSHOT,
        oracle=None,
        tolerances=None,
        record_exists=True,
        reactor={"passed": True},
    )
    assert report["verdict"] == "failed"


@pytest.mark.parametrize(("field", "expected"), [("phase", 0), ("basis_code", 3)])
@pytest.mark.parametrize(
    "representation",
    ["whole_float", "near", "bool", "nan", "infinity", "sentinel", "text"],
)
def test_match_checks_discrete_law_codes_exactly_and_preserves_continuous_tolerance(
    field, expected, representation
):
    value = {
        "whole_float": float(expected),
        "near": expected + 5e-10,
        "bool": False,
        "nan": math.nan,
        "infinity": math.inf,
        "sentinel": -32767,
        "text": str(expected),
    }[representation]
    mine = sp.snapshot_readings(SNAPSHOT)
    report = sp.match_report(
        SNAPSHOT,
        oracle=mine,
        tolerances=dict.fromkeys(READINGS, 0.0),
        record_exists=True,
        reactor={"passed": True},
        law={field: value, "beta": 5e-10},
        oracle_law={field: expected, "beta": 0.0},
    )
    valid = representation == "whole_float"
    assert report["reaction_set"][field]["same"] is valid
    assert report["reaction_set"]["beta"]["same"] is True
    assert report["verdict"] == ("pass" if valid else "failed")
    if not valid:
        repeated = sp.match_report(
            SNAPSHOT,
            oracle=mine,
            tolerances=dict.fromkeys(READINGS, 0.0),
            record_exists=True,
            reactor={"passed": True},
            law={field: value},
            oracle_law={field: value},
        )
        assert repeated["reaction_set"][field]["same"] is False


def test_the_match_passes_only_when_every_listed_reading_is_within():
    mine = sp.snapshot_readings(SNAPSHOT)
    oracle = {k: v + 0.001 for k, v in mine.items()}
    tolerances = dict.fromkeys(READINGS, 0.01)
    law = {"A": 1.0, "E": 2.0}
    report = sp.match_report(
        SNAPSHOT,
        oracle=oracle,
        tolerances=tolerances,
        record_exists=True,
        reactor={"passed": True},
        law=law,
        oracle_law=dict(law),
    )
    assert report["verdict"] == "pass"
    outside = {**oracle, "duty_kW:Q": 101.0}
    assert sp.match_report(
        SNAPSHOT,
        oracle=outside,
        tolerances=tolerances,
        record_exists=True,
        reactor={"passed": True},
        law=law,
        oracle_law=law,
    )["failed"] == ["duty_kW:Q"]
    absent = {k: v for k, v in oracle.items() if k != "conversion"}
    assert (
        "conversion"
        in sp.match_report(
            SNAPSHOT,
            oracle=absent,
            tolerances=tolerances,
            record_exists=True,
            reactor={"passed": True},
            law=law,
            oracle_law=law,
        )["failed"]
    )
    other_law = sp.match_report(
        SNAPSHOT,
        oracle=oracle,
        tolerances=tolerances,
        record_exists=True,
        reactor={"passed": True},
        law=law,
        oracle_law={"A": 1.1, "E": 2.0},
    )
    assert (
        other_law["verdict"] == "failed" and "the reaction set" in other_law["failed"]
    )
    reactor = sp.match_report(
        SNAPSHOT,
        oracle=oracle,
        tolerances=tolerances,
        record_exists=True,
        reactor={"passed": False},
        law=law,
        oracle_law=law,
    )
    assert reactor["verdict"] == "failed (reactor check)"
    extra = sp.match_report(
        SNAPSHOT,
        oracle={**oracle, "stream:X:T_C": 1.0, "iterations:RCY-1": 3.0},
        tolerances={**tolerances, "stream:X:T_C": 0.01},
        record_exists=True,
        reactor={"passed": True},
        law=law,
        oracle_law=law,
    )
    # a stream the oracle has and D1 lacks is listed and fails; a reading off the list
    # is not compared
    assert extra["verdict"] == "failed"
    assert "stream:X:T_C" in extra["failed"] and "stream:X:flow:A" in extra["failed"]
    assert extra["not_compared"] == ["iterations:RCY-1"]
    assert (
        report["statistic"]
        == sp.MATCH_TOLERANCE_STATISTIC
        == "largest_distance_at_sensitivity_1"
    )


def test_same_value_compares_numbers_relatively_and_the_rest_exactly():
    assert sp.same_value(1.0 + 1e-10, 1.0) and not sp.same_value(1.0 + 1e-8, 1.0)
    assert sp.same_value(1e-12, 0.0)
    assert sp.same_value((1.0, 2.0), [1.0, 2.0]) and not sp.same_value(
        (1.0,), (1.0, 2.0)
    )
    assert sp.same_value(True, True) and not sp.same_value(1, True)
    assert sp.same_value("SRK", "SRK") and not sp.same_value(math.nan, math.nan)


# -- run 3's caller (point 8) -----------------------------------------------------------------


def test_the_validator_arguments_are_plain_keyword_arguments(plan):
    arguments = sp.validator_arguments(
        plan, lookup=lambda word, name: None, operations={"X": {}}
    )
    assert set(arguments) == {
        "void_fractions",
        "range_reads",
        "d0_record",
        "operations",
        "reader",
    }
    assert arguments["void_fractions"] == {
        "R-101": {"R-101 Bed 1": 1, "R-101 Bed 2": 1}
    }
    assert arguments["range_reads"] is None
    assert (
        arguments["d0_record"]["handle_table"]["units"]["RCY-1"]["hysys_name"]
        == "RCY-1"
    )
    assert callable(arguments["reader"])


# -- what the review of 2026-11-28 found untested ---------------------------------------------


def test_the_reactor_check_fails_on_the_conversion_alone(plan):
    reads = copy.deepcopy(_module_reads(plan))
    inlet = reads["Heated Feed"]["flows"]["Toluene"]
    reads["R-101 Bed 1 Outlet"]["flows"]["Toluene"] += 0.01 * inlet
    check = sp.reactor_check(plan.law, plan.beds, reads)
    row = check["beds"][0]
    assert check["passed"] is False and row["within"] is False
    assert abs(row["dT_K"]) <= sp.REACTOR_CHECK_BAND.kelvin
    assert abs(row["d_conversion"]) > sp.REACTOR_CHECK_BAND.conversion


@pytest.mark.parametrize(
    "broken",
    [
        lambda r: r.pop("R-101 Bed 1 Outlet"),
        lambda r: r["Heated Feed"].update(flows=None),
        lambda r: r["Heated Feed"].update(T_C=None),
        lambda r: r["Heated Feed"].update(molar_density=None),
        lambda r: r["R-101 Bed 1 Outlet"]["flows"].update(Toluene=math.nan),
    ],
)
def test_the_reactor_check_records_a_read_that_is_missing_and_never_raises(
    plan, broken
):
    reads = copy.deepcopy(_module_reads(plan))
    broken(reads)
    check = sp.reactor_check(plan.law, plan.beds, reads)
    assert check["passed"] is False and "error" in check["beds"][0]


def test_the_match_fails_a_reading_d1_lacks_even_while_it_waits():
    lacking = copy.deepcopy(SNAPSHOT)
    lacking["streams"]["S"]["T_C"] = None
    report = sp.match_report(
        lacking,
        oracle=None,
        tolerances=None,
        record_exists=False,
        reactor={"passed": True},
    )
    assert report["verdict"] == "failed" and report["failed"] == ["stream:S:T_C"]
    two = {**copy.deepcopy(SNAPSHOT), "components": ["A", "B"]}
    report = sp.match_report(
        two, oracle=None, tolerances=None, record_exists=False, reactor={"passed": True}
    )
    assert report["failed"] == ["stream:S:flow:B"]
    unchecked = sp.match_report(
        SNAPSHOT, oracle=None, tolerances=None, record_exists=False, reactor=None
    )
    assert unchecked["verdict"] == "failed (reactor check)"


def test_the_listed_readings_follow_match_readings_and_refuse_an_unknown_rule(
    monkeypatch,
):
    assert sp.listed_readings(SNAPSHOT, ["bed_exit_T_C:Bed 2", "duty_kW:R"]) == (
        "conversion",
        "bed_exit_T_C:Bed 1",
        "bed_exit_T_C:Bed 2",
        "stream:S:T_C",
        "stream:S:P_kPa",
        "stream:S:F_kgmole_h",
        "stream:S:flow:A",
        "duty_kW:Q",
        "duty_kW:R",
    )
    monkeypatch.setattr(sp, "MATCH_READINGS", ("stream", "conversion"))
    listed = sp.listed_readings(SNAPSHOT)
    assert listed[0] == "stream:S:T_C" and listed[-1] == "conversion"
    monkeypatch.setattr(sp, "MATCH_READINGS", ("pressure_drop",))
    with pytest.raises(SpecificationError, match="unknown rule"):
        sp.listed_readings(SNAPSHOT)


def test_the_plan_refuses_a_registry_that_no_longer_verifies_its_table(
    tmp_path, monkeypatch
):
    monkeypatch.setattr(sp, "HYSYS_RATE_BASIS", None)  # a second problem, found early
    case = st.write_case(tmp_path)
    found = problems_of(
        sp.plan_d1,
        st.whole(st.filled_rest()),
        st.d0_record(case),
        BASIS,
        product=PRODUCT,
        registry=_registry_with("tee.SplitsValue.put", status="negative"),
        utilities=st.UTILITIES,
        case_file=case,
    )
    assert any("tee.SplitsValue.put" in p and "negative" in p for p in found), found
    assert any(p.startswith("HYSYS_RATE_BASIS waits") for p in found), found


def test_the_plan_refuses_a_use_its_table_lacks(tmp_path, monkeypatch):
    use = "pfr.PressureDropValue.put"  # a use of the plan's own Write steps
    monkeypatch.setattr(sp, "MEMBERS", tuple(r for r in sp.MEMBERS if r.use != use))
    found = problems_of(make_plan, tmp_path, monkeypatch=monkeypatch)
    assert found == (f"the use {use!r} is not in D1's table of COM members",)


def test_the_recycles_sensitivity_at_the_base_case_is_1(plan):
    assert sp.BASE_CASE_SENSITIVITY == 1.0
    sensitivities = [
        s
        for s in _block(plan, "recycle_settings").steps
        if isinstance(s, sp.Write) and s.member in sp.SENSITIVITY_MEMBERS
    ]
    assert len(sensitivities) == 12 and {s.value for s in sensitivities} == {1.0}


def test_the_interim_readings_sit_in_named_places_and_the_code_reads_them(
    tmp_path, monkeypatch
):
    assert (sp.IS_IGNORED_KINDS, sp.REACTION_SET_FIRST) == (("recycle",), True)
    assert (sp.BED_SET_HANDLE, sp.COLUMN_RETRIES) == ("item_after_end", 0)
    plan = make_plan(tmp_path, monkeypatch=monkeypatch)
    assert sp._thaw(plan.inputs["interim_readings"]) == {
        "IS_IGNORED_KINDS": ["recycle"],
        "REACTION_SET_FIRST": True,
        "BED_SET_HANDLE": "item_after_end",
        "COLUMN_RETRIES": 0,
    }
    steps = [s for b in plan.blocks for s in b.steps]
    assert {s.handle for s in steps if isinstance(s, sp.BedSet)} == {"item_after_end"}
    assert {s.retries for s in steps if isinstance(s, sp.ColumnTest)} == {0}
    assert list(plan.uses()) == sorted(plan.uses())
    # schemas section 2's order of the reaction set
    monkeypatch.setattr(sp, "REACTION_SET_FIRST", False)
    other = tmp_path / "other"
    other.mkdir()
    swapped = make_plan(other, monkeypatch=monkeypatch)
    names = [b.name for b in swapped.blocks]
    assert names.index("writes") < names.index("reaction_set")
    writes = _block(swapped, "writes").steps
    built = _block(swapped, "reaction_set").steps
    assert isinstance(writes[0], sp.Hold) and isinstance(built[0], sp.BuildReactionSet)
    assert not any(
        isinstance(s, sp.BedSet) or getattr(s, "tear", False) for s in writes
    )
    later = built[1:]
    assert [type(s).__name__ for s in later[:2]] == ["BedSet", "BedSet"]
    assert later[2:] and all(getattr(s, "tear", False) for s in later[2:])
    # the retries and the handle read their constants
    monkeypatch.setattr(sp, "REACTION_SET_FIRST", True)
    monkeypatch.setattr(sp, "COLUMN_RETRIES", 2)
    monkeypatch.setattr(sp, "BED_SET_HANDLE", "add_handle")
    third = tmp_path / "third"
    third.mkdir()
    steps = [
        s for b in make_plan(third, monkeypatch=monkeypatch).blocks for s in b.steps
    ]
    tests = [s for s in steps if isinstance(s, sp.ColumnTest)]
    assert [s.retries for s in tests] == [0, 2, 2, 2]  # none at the start-up run
    assert {s.handle for s in steps if isinstance(s, sp.BedSet)} == {"add_handle"}
    # a close of a kind outside IS_IGNORED_KINDS, and a handle D1 does not know
    monkeypatch.setattr(sp, "IS_IGNORED_KINDS", ())
    monkeypatch.setattr(sp, "BED_SET_HANDLE", "fresh")
    fourth = tmp_path / "fourth"
    fourth.mkdir()
    found = problems_of(make_plan, fourth, monkeypatch=monkeypatch)
    assert any("close:RCY-1 names a recycle" in p for p in found), found
    assert any("BED_SET_HANDLE 'fresh'" in p for p in found), found


def test_solve_order_must_name_every_unit_d1_writes_the_feeds_and_the_tears(
    tmp_path, monkeypatch
):
    rest = st.filled_rest()
    rest["solve_order"] = [
        item
        for item in rest["solve_order"]
        if item.split(" (")[0] not in ("feeds", "E-101", "tears as fixed feeds")
    ]
    found = problems_of(make_plan, tmp_path, rest=rest, monkeypatch=monkeypatch)
    assert "solve_order: names no E-101, whose values D1 writes" in found
    assert "solve_order: names no 'feeds'" in found
    assert "solve_order: names no 'tears as fixed feeds'" in found


def test_the_plan_turns_a_record_it_cannot_use_into_problems(tmp_path, monkeypatch):
    case = st.write_case(tmp_path)
    one = st.d0_record(case)
    one["structure_operations"]["R-101 Bed 1"]["feeds"] = []
    found = problems_of(make_plan, tmp_path, record=one, monkeypatch=monkeypatch)
    assert any("a bed takes one feed" in p for p in found), found
    two = st.d0_record(case)
    del two["structure_operations"]["R-101 Bed 2"]
    found = problems_of(make_plan, tmp_path, record=two, monkeypatch=monkeypatch)
    assert any("'R-101 Bed 2' is not read back" in p for p in found), found
    three = st.d0_record(case)
    for block in ("substitute_units", "add_outlets"):
        for item in three["completion"][block]:
            for term in item["invariant"]:
                if isinstance(term.get("read"), dict):
                    term["read"]["components"] = None
    try:  # a plan or a refusal, never a raw error
        make_plan(tmp_path, record=three, monkeypatch=monkeypatch)
    except SpecificationError:
        pass


def test_the_plan_refuses_a_feed_without_its_composition(tmp_path, monkeypatch):
    rest = st.filled_rest()
    del rest["streams"]["S1"]["composition"]
    found = problems_of(make_plan, tmp_path, rest=rest, monkeypatch=monkeypatch)
    assert any("composition" in p for p in found), found


def test_d1s_folder_is_one_plain_path_part(tmp_path):
    assert sp.d1_out_dir(tmp_path, "run-1") == tmp_path / sp.D1_DIR / "run-1"
    for bad in ("", " ", ".", "..", "a/b", "a\\b", 3):
        with pytest.raises(SpecificationError, match="one plain path part"):
            sp.d1_out_dir(tmp_path, bad)


def test_the_timeouts_refuse_a_number_too_large_for_a_float():
    names = [f.name for f in dataclasses.fields(sp.D1Timeouts)]
    values = dict.fromkeys(names, 10.0)
    with pytest.raises(ValueError, match="read_s must be a positive number"):
        sp.D1Timeouts(**{**values, "read_s": 10**400})
    assert sp.D1Timeouts(**values).total(recycles=2) == 10.0 * len(names) + 2 * 20.0


def test_same_value_never_agrees_on_a_number_that_is_not_finite():
    assert not sp.same_value(math.inf, math.inf)
    assert not sp.same_value(1.0, math.inf) and not sp.same_value(math.inf, 1.0)
    assert not sp.same_value(10**400, 1.0)


def test_the_law_after_endbasischange_is_every_member_d1_writes(plan):
    written = dict(plan.law.written())
    assert tuple(written) == sp.LAW_MEMBERS
    assert written["Basis"] == plan.law.basis_code and written["ReactionPhase"] == 0
    assert written["ReverseActivationEnergy"] == plan.law.E
    rows = {r.use: r for r in sp.MEMBERS}
    for member in sp.LAW_MEMBERS:
        row = rows[f"kinetic_reaction.{member}.get@after_end"]
        assert row.status == sp.FIRST_EXECUTION and row.use in sp.FIRST_EXECUTIONS_RUN3


# -- the adapter to the oracle's record (point 7) ------------------------------------------


def _record(**changes):
    """A record in the oracle's form (probe 16's ``acceptance_tolerance`` and law), test
    data: a stream whose name holds '/', a bed exit, a duty, the conversion, and keys off
    D1's list."""
    entry = {"n": 9, "values": [], "oracle": 1.0, "max_abs_from_oracle": 0.5}
    readings = {
        "conversion": {**entry, "oracle": 0.78, "max_abs_from_oracle": 1.6e-4},
        "stream/C-101A/B outlet to tee/T_C": {**entry, "oracle": 280.0},
        "stream/C-101A/B outlet to tee/flow/Hydrogen": {**entry, "oracle": 7.0},
        "bed/R-101 Bed 1/T_out_C": {
            **entry,
            "oracle": 655.0,
            "max_abs_from_oracle": 0.008,
        },
        "bed/R-101 Bed 1/V_m3": {**entry, "oracle": 31.0, "max_abs_from_oracle": 0.0},
        "duty/Q-Reboiler": {**entry, "oracle": 2590.0},
        "column/reflux/L_over_D": {**entry, "oracle": 1.5},
    }
    read = {
        "Basis": 3,
        "BasisUnits": "kgmole/m3",
        "RateUnits": "kgmole/m3-s",
        "ReactionPhase": 0,
        "ReactantStoichCoefValue": [-1.0, -1.0, 1.0, 1.0],
        "ComponentForwardOrderValue": [1.0, 0.5, 0.0, 0.0],
        "ComponentReverseOrderValue": [0.0, 0.0, 0.0, 0.0],
        **{m: {"plain": 1.0} for m in sp.ORACLE_LAW_MEMBERS.values()},
    }
    reactants = ["Toluene", "Hydrogen", "Benzene", "Methane"]
    record = {
        "hysys_rate_basis": {"value": "concentration"},
        "snapshot": {"components": ["Toluene", "Hydrogen", "Methane", "Benzene"]},
        "acceptance_tolerance": {"per_reading": {"tightened": readings, "default": {}}},
        "basis": {
            "R-101": {
                "catalytic_reaction_as_read": {
                    "law_written_values": {"reactants": reactants},
                    "before_save": {"lookup": "ok", "reaction": read},
                }
            }
        },
    }
    record.update(changes)
    return record


def test_the_adapter_maps_the_records_keys_to_d1s_readings():
    inputs = sp.oracle_match_inputs(_record())
    assert inputs.readings == {
        "conversion": 0.78,
        "stream:C-101A/B outlet to tee:T_C": 280.0,
        "stream:C-101A/B outlet to tee:flow:Hydrogen": 7.0,
        "bed_exit_T_C:R-101 Bed 1": 655.0,
        "duty_kW:Q-Reboiler": 2590.0,
    }
    assert inputs.tolerances["conversion"] == 1.6e-4  # max_abs_from_oracle at 1
    assert inputs.tolerances["bed_exit_T_C:R-101 Bed 1"] == 0.008
    assert inputs.unmapped == ("bed/R-101 Bed 1/V_m3", "column/reflux/L_over_D")
    assert inputs.bad == ()
    assert inputs.law["basis"] == "concentration" and inputs.law["basis_code"] == 3
    assert inputs.law["reactants"] == ["Toluene", "Hydrogen", "Benzene", "Methane"]
    assert inputs.law["base_component"] == "Toluene"
    assert inputs.law["forward_orders"] == [1.0, 0.5, 0.0, 0.0]
    assert set(inputs.law) == {
        *sp.ORACLE_LAW_MEMBERS,
        *sp.ORACLE_LAW_VECTORS,
        "reactants",
        "base_component",
        "basis_code",
        "basis_units",
        "rate_units",
        "phase",
        "basis",
    }


@pytest.mark.parametrize(
    ("changes", "message"),
    [
        ({"acceptance_tolerance": None}, "part 8 did not complete"),
        ({"snapshot": {}}, "snapshot.components"),
        ({"hysys_rate_basis": {"value": "molar"}}, "hysys_rate_basis.value"),
        ({"basis": {}}, "before_save.reaction: is missing"),
    ],
)
def test_the_adapter_refuses_a_record_it_cannot_read(changes, message):
    problems = problems_of(sp.oracle_match_inputs, _record(**changes))
    assert any(message in p for p in problems), problems


@pytest.mark.parametrize("member", ["Basis", "ReactionPhase"])
@pytest.mark.parametrize("bad", [False, 5e-10, -32767, "3", math.nan, math.inf])
def test_oracle_adapter_refuses_invalid_archived_law_codes(member, bad):
    record = _record()
    saved = record["basis"]["R-101"]["catalytic_reaction_as_read"]["before_save"][
        "reaction"
    ]
    saved[member] = bad
    with pytest.raises(SpecificationError, match=member):
        sp.oracle_match_inputs(record)


def test_a_bad_reading_is_listed_and_fails_the_match_and_a_stream_must_map():
    bad = _record()
    tight = bad["acceptance_tolerance"]["per_reading"]["tightened"]
    tight["conversion"]["max_abs_from_oracle"] = -1.0
    tight["duty/Q-Reboiler"]["oracle"] = None
    inputs = sp.oracle_match_inputs(bad)
    assert "conversion" not in inputs.readings
    assert "duty_kW:Q-Reboiler" not in inputs.tolerances
    assert any("is negative" in b for b in inputs.bad), inputs.bad
    assert any("duty/Q-Reboiler.oracle: is not a number" in b for b in inputs.bad)
    report = sp.match_report(
        {"conversion": 0.78},
        oracle=inputs.readings,
        tolerances=inputs.tolerances,
        record_exists=True,
        reactor={"passed": True},
    )
    assert "conversion" in report["failed"]  # no tolerance once the record exists
    unknown = _record()
    tight = unknown["acceptance_tolerance"]["per_reading"]["tightened"]
    tight["stream/S1/flow/Xylene"] = {"oracle": 0.0, "max_abs_from_oracle": 0.0}
    problems = problems_of(sp.oracle_match_inputs, unknown)
    assert any("stream/S1/flow/Xylene: maps to no reading" in p for p in problems)


def test_an_empty_oracle_law_compares_nothing():
    report = sp.match_report(
        {},
        oracle=None,
        tolerances=None,
        record_exists=True,
        reactor={"passed": True},
        law={"A": 1.0},
        oracle_law={},
    )
    assert "the reaction set: not compared" in report["failed"]


def test_the_adapter_reads_the_oracles_record_and_its_law_is_d1s(plan):
    path = ROOT / sx.ORACLE_RECORD_PATH
    if not path.exists():
        pytest.skip("probe16_cs4_oracle.json does not exist (run 1e)")
    record = json.loads(path.read_text(encoding="utf-8"))
    inputs = sp.oracle_match_inputs(record)
    tight = record["acceptance_tolerance"]["per_reading"]["tightened"]
    assert inputs.readings["conversion"] == tight["conversion"]["oracle"]
    assert inputs.tolerances["conversion"] == tight["conversion"]["max_abs_from_oracle"]
    assert "stream:C-101A/B outlet to tee:T_C" in inputs.readings  # a name with '/'
    assert len(inputs.readings) + len(inputs.unmapped) == len(tight)
    report = sp.match_report(
        {},
        oracle=None,
        tolerances=None,
        record_exists=True,
        reactor={"passed": True},
        law=plan.law.as_json(),
        oracle_law=inputs.law,
    )
    assert all(row["same"] for row in report["reaction_set"].values()), report
    assert {"reactants", "stoichiometry", "forward_orders"} <= set(
        report["reaction_set"]
    )
    swapped = dataclasses.replace(plan.law, forward_orders=(0.5, 1.0, 0.0, 0.0))
    report = sp.match_report(
        {},
        oracle=None,
        tolerances=None,
        record_exists=True,
        reactor={"passed": True},
        law=swapped.as_json(),
        oracle_law=inputs.law,
    )
    assert report["reaction_set"]["forward_orders"]["same"] is False
    assert "the reaction set" in report["failed"]


def test_a_manifest_that_is_not_ready_is_refused_before_hysys_starts(
    tmp_path, monkeypatch
):
    rest = st.filled_rest()
    del rest["units"]["R-101"]["beds"][1]["specs"]["volume"]["value"]
    problems = problems_of(make_plan, tmp_path, rest=rest, monkeypatch=monkeypatch)
    assert problems == (
        "the manifest is not ready: units.R-101.beds[1].specs.volume: waits (value left out)",
    )
