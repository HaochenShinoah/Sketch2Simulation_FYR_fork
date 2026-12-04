"""Stand-in tests of ``spec_loop.d0_driver`` (stream B-S1, step 9; amendment 4, items 3, 4, 6, 7).

The fork's build is the crop-shaped stand-in script of ``b_s1_helpers``; the answer sheet
is the committed draft sheet of the development case Oracle 2 (its labels match the
stand-in's unit and stream keys). ``case_basis`` is the stub of ``b_s1_helpers`` until
merge 1. No HYSYS, no model call.
"""

from __future__ import annotations

import copy
import dataclasses
import json
from pathlib import Path

import pytest

from sketch2sim.optim.completion import ir_graph
from sketch2sim.optim.completion_run import check_arguments, read_block, topology_energy
from sketch2sim.optim.settings import loader
from sketch2sim.optim.spec_loop import answers as fmt
from sketch2sim.optim.spec_loop import d0_driver as drv

from .b_s1_helpers import STUB_CASE_BASIS, crop_basis_block, crop_ir, crop_script

ROOT = Path(__file__).resolve().parents[2]
SHEET_PATH = ROOT / "docs" / "optimization" / "sprint" / "oracle2" / "answers.json"


@pytest.fixture(scope="module")
def utilities():
    return drv.utilities_from_workbook(loader.read_workbook(loader.TEMPLATE_PATH))


@pytest.fixture
def sheet():
    return fmt.load_answers(SHEET_PATH)


def _basis(edit=None) -> drv.BasisBlock:
    """The crop's bench basis block (b_s1_helpers), edited when asked."""
    data = crop_basis_block()
    if edit is not None:
        edit(data)
    return drv.BasisBlock(Path("bench"), "bench", "0" * 64, data)


def _build(tmp_path, **changes) -> drv.ForkBuild:
    path = tmp_path / "hysys_combined_latest.py"
    path.write_text(crop_script(**changes), encoding="utf-8")
    return drv.read_fork_build(path)


def _sheet_with(tmp_path, sheet, edit) -> fmt.AnswerSheet:
    data = copy.deepcopy(sheet.data)
    edit(data)
    path = tmp_path / "answers.json"
    path.write_text(json.dumps(data), encoding="utf-8")
    return fmt.load_answers(path)


def test_the_build_is_read_by_code(tmp_path):
    build = _build(tmp_path)
    assert build.units["T-101"].type == "distillation"
    assert build.units["C-101A/B"].type == "compressor"
    assert build.units["V-102"].type == "flashtank"
    assert build.streams["S10"] == "Column Feed"
    assert build.column_feeds == {"T-101": ["S10"]}
    assert build.column_products["T-101"]["overhead_vapour"] == "S19"
    assert build.writes == []
    assert build.inlets("E-105") == ["S_DIST"] and build.outlets("E-105") == ["S15"]


def test_a_value_the_build_wrote_is_listed(tmp_path):
    build = _build(
        tmp_path,
        extra_lines=(
            'units["T-101"].ColumnFlowsheet.Specifications.Item("Reflux Ratio").GoalValue = 2.0',
            'flowsheet.EnergyStreams.Item("Q-E-103").HeatFlow.SetValue(100.0, "kW")',
        ),
    )
    members = sorted(w["member"] for w in build.writes)
    assert members == ["GoalValue", "SetValue"]
    assert all("line" in w and w["code"] for w in build.writes)


@pytest.mark.parametrize(
    ("name", "expected"),
    [
        ("SRK", "SRK"),
        ("srk", "SRK"),
        ("Soave-Redlich-Kwong", "SRK"),
        ("Peng-Robinson", "Peng-Robinson"),
        ("PR", "Peng-Robinson"),
    ],
)
def test_a_package_alias_resolves(name, expected):
    assert drv.resolve_package(name) == expected


def test_an_unknown_package_is_a_named_stop(tmp_path):
    with pytest.raises(drv.UnknownPackage) as stop:
        drv.resolve_package("Package-X")
    path = drv.write_questions(tmp_path, stop.value, run_id="r1")
    record = json.loads(path.read_text(encoding="utf-8"))
    assert (
        record["stop"] == "unknown_package"
        and record["questions"][0]["about"] == "property_package"
    )


def test_the_arguments_of_the_crop_pass_d0s_own_checks(tmp_path, sheet, utilities):
    build = _build(tmp_path)
    rows, dT_min = utilities
    args = drv.d0_arguments(build, sheet, basis=_basis(), utilities=rows, dT_min=dT_min)
    assert args.package == "SRK"
    assert args.required == ["Hydrogen", "Methane", "Benzene", "Toluene"]
    column = args.columns["T-101"]
    assert (column["stages"], column["feed_stage"]) == (25, 12)
    assert [s["type"] for s in column["specs"]] == [
        "clmcompfracspec",
        "clmcomprecoveryspec",
    ]
    assert {s["component"] for s in column["specs"]} == {"Benzene"}
    assert {s["draw"] for s in column["specs"]} == {
        "Top Product"
    }  # traced back from S15
    assert set(args.energy_streams) == {"E-102", "C-101A/B", "E-103", "E-105"}
    assert args.energy_streams["C-101A/B"]["utility"] == "Electricity"
    assert args.energy_streams["E-103"]["utility"] == "LP Steam"
    assert args.energy_streams["C-101A/B"]["hysys_name"] == "Q-C-101AB"
    unit_view, topology = crop_ir()
    topology_energy(topology)
    check_arguments(
        read_block(args.block),
        ir_graph(unit_view),
        required=args.required,
        package=args.package,
        columns=args.columns,
        energy_streams=args.energy_streams,
    )
    assert [d["rule"] for d in args.defaults].count("utility_by_temperature") == 4


def test_the_sheets_components_replace_the_forks_list_in_full(
    tmp_path, sheet, utilities
):
    rows, dT_min = utilities
    args = drv.d0_arguments(
        _build(tmp_path), sheet, basis=_basis(), utilities=rows, dT_min=dT_min
    )
    # the stand-in build's package holds other species (b_s1_helpers.crop_inventory)
    assert args.required == list(sheet.components)


def test_two_column_feeds_are_a_named_stop_with_questions(tmp_path, sheet, utilities):
    build = _build(tmp_path, extra_feeds=(("T-101", "S17"),))
    rows, dT_min = utilities
    with pytest.raises(drv.TwoColumnFeeds) as stop:
        drv.d0_arguments(build, sheet, basis=_basis(), utilities=rows, dT_min=dT_min)
    path = drv.write_questions(tmp_path, stop.value, run_id="r2")
    record = json.loads(path.read_text(encoding="utf-8"))
    assert record["stop"] == "two_column_feeds"
    assert record["questions"][0]["feeds"] == ["Column Feed", "Flash Gas"]


# A drawn reflux return (REHEARSALS.md, C-R's request 4: Oracle 3's T-101 -> S7 ->
# "Reflux split" -> S8 -> T-101 at stage 1, S9 onward); here the crop's top product
# S_DIST runs through E-105 into the tee.
REFLUX_RETURN = (
    "add_unit('RS', 'Reflux split', TYPES['tee'])",
    "add_stream('S_RET', 'Reflux to upper column')",
    "add_stream('S_ON', 'Product to storage')",
    "connect('RS', 'S15', 'tee_in')",
    "connect('RS', 'S_RET', 'tee_out')",
    "connect('RS', 'S_ON', 'tee_out')",
)


def test_a_drawn_reflux_return_is_found_by_code(tmp_path):
    build = _build(
        tmp_path,
        extra_lines=(*REFLUX_RETURN, "connect_column_feed('T-101', 'S_RET', stage=1)"),
    )
    assert drv.reflux_returns(build) == [
        drv.RefluxReturn(
            column="T-101",
            product="S_DIST",
            role="distillate",
            via=("E-105",),
            tee="RS",
            returned="S_RET",
            onward=("S_ON",),
            place={"stage": 1, "position": None},
        )
    ]


def test_a_drawn_reflux_return_is_a_named_stop_before_any_other_check(
    tmp_path, sheet, utilities
):
    build = _build(
        tmp_path,
        extra_lines=(
            *REFLUX_RETURN,
            "connect_column_feed('T-101', 'S_RET', position='top')",
        ),
    )
    rows, dT_min = utilities

    def without_energy(data):  # a block that would stop on its energy units otherwise
        data["block"]["energy_streams"] = []

    with pytest.raises(drv.DrawnRefluxReturn) as stop:
        drv.d0_arguments(
            build, sheet, basis=_basis(without_energy), utilities=rows, dT_min=dT_min
        )
    path = drv.write_questions(tmp_path, stop.value, run_id="r3")
    record = json.loads(path.read_text(encoding="utf-8"))
    assert record["stop"] == "drawn_reflux_return"
    (question,) = record["questions"]
    assert (question["about"], question["returned"], question["tee"]) == (
        "T-101",
        "S_RET",
        "RS",
    )
    assert question["onward"] == ["S_ON"] and question["via"] == ["E-105"]
    assert question["place"] == {"stage": None, "position": "top"}
    assert question["names"]["S_RET"] == "Reflux to upper column"
    assert question["names"]["RS"] == "Reflux split"


@pytest.mark.parametrize(
    "feed",
    [
        "connect_column_feed('T-101', 'S_RET')",  # no place: the template's middle stage
        "connect_column_feed('T-101', 'S_RET', stage=2)",
        "connect_column_feed('T-101', 'S_RET', position='bottom')",
    ],
)
def test_a_return_that_is_not_at_the_top_stays_two_column_feeds(
    tmp_path, sheet, utilities, feed
):
    build = _build(tmp_path, extra_lines=(*REFLUX_RETURN, feed))
    assert drv.reflux_returns(build) == []
    rows, dT_min = utilities
    with pytest.raises(drv.TwoColumnFeeds):
        drv.d0_arguments(build, sheet, basis=_basis(), utilities=rows, dT_min=dT_min)


def test_a_top_feed_split_from_the_bottoms_is_no_reflux_return(tmp_path):
    build = _build(
        tmp_path,
        extra_lines=(
            "add_unit('RS', 'Bottoms split', TYPES['tee'])",
            "add_stream('S_RET', 'Bottoms to top')",
            "add_stream('S_ON', 'Bottoms onward')",
            "connect('RS', 'S11', 'tee_in')",
            "connect('RS', 'S_RET', 'tee_out')",
            "connect('RS', 'S_ON', 'tee_out')",
            "connect_column_feed('T-101', 'S_RET', stage=1)",
        ),
    )
    assert drv.reflux_returns(build) == []


def test_the_basis_block_gives_package_components_and_stages_not_the_sheet(
    tmp_path, sheet, utilities
):
    def other(data):
        data["package"] = data["block"]["property_package"]["to"] = "Peng-Robinson"
        data["required"] = ["Hydrogen", "Methane", "Benzene", "Toluene", "Biphenyl"]
        data["columns"]["T-101"].update(
            stages=30,
            feed_stage=14,
            stages_basis="theoretical",
            hysys_stages=28,
            hysys_feed_stage=13,
        )

    rows, dT_min = utilities
    args = drv.d0_arguments(
        _build(tmp_path), sheet, basis=_basis(other), utilities=rows, dT_min=dT_min
    )
    assert args.package == "Peng-Robinson" and "Biphenyl" in args.required
    assert (args.columns["T-101"]["stages"], args.columns["T-101"]["feed_stage"]) == (
        28,
        13,
    )
    assert args.block["property_package"]["to"] == "Peng-Robinson"


def test_a_column_the_basis_block_does_not_give_is_a_named_stop(
    tmp_path, sheet, utilities
):
    rows, dT_min = utilities
    with pytest.raises(drv.StageInputsMissing):
        drv.d0_arguments(
            _build(tmp_path),
            sheet,
            basis=_basis(lambda d: d["columns"].clear()),
            utilities=rows,
            dT_min=dT_min,
        )


def test_the_loader_takes_the_greatest_run_id_and_refuses_a_bad_block(tmp_path):
    with pytest.raises(drv.NoBasisBlock):
        drv.load_basis_block(tmp_path)
    for run_id, stages in (
        ("20261202T080000Z-aaaaaa", 20),
        ("20261202T090000Z-bbbbbb", 21),
    ):
        data = crop_basis_block()
        data["columns"]["T-101"]["hysys_stages"] = stages
        path = tmp_path / "basis" / run_id / "basis_block.json"
        path.parent.mkdir(parents=True)
        path.write_text(json.dumps(data), encoding="utf-8")
    block = drv.load_basis_block(tmp_path)
    assert (
        block.run_id == "20261202T090000Z-bbbbbb"
        and block.columns["T-101"]["hysys_stages"] == 21
    )
    assert len(block.sha256) == 64 and block.record()["run_id"] == block.run_id
    bad = crop_basis_block()
    bad["block"]["property_package"]["to"] = "another package"
    bad["columns"]["T-101"]["stages_basis"] = "guessed"
    path = tmp_path / "basis" / "20261202T100000Z-cccccc" / "basis_block.json"
    path.parent.mkdir(parents=True)
    path.write_text(json.dumps(bad), encoding="utf-8")
    with pytest.raises(drv.BadBasisBlock) as stop:
        drv.load_basis_block(tmp_path)
    problems = stop.value.questions[0]["problems"]
    assert any("property_package" in x for x in problems) and any(
        "stages_basis" in x for x in problems
    )


def test_hysys_stages_from_fenske_stages():
    assert drv.hysys_stages(20, 10, partial=True) == (18, 9)
    assert drv.hysys_stages(20, 10, partial=False) == (19, 10)
    assert drv.hysys_stages(3, 3, partial=True) == (1, 1)


def test_a_mass_feed_goes_through_case_basis(tmp_path):
    made_up_mw = {"A": 10.0, "B": 40.0}
    flow = {"value": 1000.0, "unit": "kg/h"}
    composition = {"value": {"A": 0.5, "B": 0.5}, "basis": "mass"}
    kmol, fractions = drv.molar_feed(
        flow, composition, molecular_weights=made_up_mw, case_basis=STUB_CASE_BASIS
    )
    # by hand: 500/10 + 500/40 = 50 + 12.5 = 62.5 kmol/h; A 50/62.5 = 0.8
    assert kmol == pytest.approx(62.5)
    assert fractions["A"] == pytest.approx(0.8)
    assert STUB_CASE_BASIS.calls[-1][0] == "mass_to_molar_feed"
    kmol, fractions = drv.molar_feed(
        {"value": 100.0, "unit": "kmol/h"},
        {"value": {"A": 1.0}, "basis": "mole"},
        molecular_weights={},
    )
    assert (kmol, fractions) == (100.0, {"A": 1.0})


def test_the_utility_rule(utilities):
    rows, dT_min = utilities
    assert drv.utility_for(drv.POWER, None, rows, dT_min)[0] == "Electricity"
    assert drv.utility_for(drv.HEATING, 100.0, rows, dT_min)[0] == "LP Steam"
    assert drv.utility_for(drv.HEATING, 160.0, rows, dT_min)[0] == "MP Steam"
    assert drv.utility_for(drv.HEATING, 300.0, rows, dT_min)[0] == "Fired Heat"
    assert drv.utility_for(drv.COOLING, 60.0, rows, dT_min)[0] == "Cooling Water"
    assert drv.utility_for(drv.COOLING, 35.0, rows, dT_min)[0] == "Refrigeration"
    with pytest.raises(drv.NoUtility):
        drv.utility_for(drv.COOLING, None, rows, dT_min)


def test_the_condenser_follows_the_overhead_vapour_or_the_answer(tmp_path, sheet):
    assert drv.condenser_type(_build(tmp_path), "T-101", sheet) == "partial"

    def no_answer(data):
        data["columns"][0]["condenser_type"] = fmt.NOT_GIVEN

    edited = _sheet_with(tmp_path, sheet, no_answer)
    assert (
        drv.condenser_type(_build(tmp_path, overhead_vapour=False), "T-101", edited)
        == "total"
    )
    assert (
        drv.condenser_type(_build(tmp_path, overhead_vapour=True), "T-101", edited)
        == "partial"
    )


def _column_relabelled(label: str, more: int = 0):
    """An edit of the sheet: its column entry (and the entries in it) placed at
    ``label``, and ``more`` column entries of made-up labels after it."""

    def edit(data):
        (column,) = data["columns"]
        column["label"] = label
        for key in ("stages", "feed_stage", "condenser_type"):
            if isinstance(column[key], dict):
                column[key]["location"]["label"] = label
        for i in range(more):
            data["columns"].append(
                {
                    "label": f"QZ-{i} tower",
                    "stages": fmt.NOT_GIVEN,
                    "feed_stage": fmt.NOT_GIVEN,
                    "condenser_type": fmt.NOT_GIVEN,
                }
            )

    return edit


def test_an_answered_condenser_type_holds_when_the_label_fails_match_unit(
    tmp_path, sheet
):
    """Amendment 70, 70.7, item 1 (d) (FIRST_ATTEMPT_RISKS.md, F3-8): a column entry
    whose label ``match_unit`` does not meet is the column's when the fork's build holds
    one column and the sheet one entry, as stage basis takes the stage count
    (``basis_agent.sheet_column``); the answered type then wins over the drawing's."""
    build = _build(tmp_path, overhead_vapour=False)
    (column,) = build.column_products  # the stand-in's one column
    answered = sheet.column(sheet.data["columns"][0]["label"])["condenser_type"]
    assert answered["value"] == "partial"
    edited = _sheet_with(tmp_path, sheet, _column_relabelled("QZ-9 tower"))
    assert drv.match_unit(build, "QZ-9 tower") is None

    assert drv.condenser_type(build, column, edited) == "partial"
    assert drv._column_answer(edited, column, build) == edited.data["columns"][0]


def test_no_fallback_with_two_column_entries_or_two_columns(tmp_path, sheet):
    build = _build(tmp_path, overhead_vapour=False)
    (column,) = build.column_products
    two_entries = _sheet_with(tmp_path, sheet, _column_relabelled("QZ-9 tower", 1))
    assert drv.condenser_type(build, column, two_entries) == "total"
    one_entry = _sheet_with(tmp_path, sheet, _column_relabelled("QZ-9 tower"))
    two_columns = dataclasses.replace(
        build, column_products={**build.column_products, "QZ-8": {}}
    )
    assert drv.condenser_type(two_columns, column, one_entry) == "total"
    assert drv._column_answer(one_entry, "QZ-8", two_columns) == {}


def test_a_fired_heater_needs_its_substitution_in_the_basis_block(
    tmp_path, sheet, utilities
):
    build = _build(tmp_path, extra_units=(("H-1", "H-1 Furnace", "fired_heater"),))
    rows, dT_min = utilities
    with pytest.raises(drv.UnsupportedUnit) as stop:
        drv.d0_arguments(build, sheet, basis=_basis(), utilities=rows, dT_min=dT_min)
    assert stop.value.questions[0]["type"] == "dynamicfiredheaterop"

    def substitute(data):
        data["block"]["substitute_units"] = [
            {"unit_id": "H-1", "from": "dynamicfiredheaterop", "to": "heaterop"}
        ]
        # the substituted heater takes an energy stream (code's part of the block)
        data["block"]["energy_streams"].append({"unit_id": "H-1"})
        data["block"]["tears"] = [{"stream_id": "S99", "recycle_unit": "RCY-1"}]

    args = drv.d0_arguments(
        build, sheet, basis=_basis(substitute), utilities=rows, dT_min=dT_min
    )
    assert args.block["substitute_units"][0]["unit_id"] == "H-1"
    assert args.block["tears"] == [{"stream_id": "S99", "recycle_unit": "RCY-1"}]


def test_an_unreadable_script_is_a_named_stop(tmp_path):
    path = tmp_path / "hysys_combined_latest.py"
    path.write_text("def broken(:\n", encoding="utf-8")
    with pytest.raises(drv.ForkBuildUnreadable):
        drv.read_fork_build(path)


# -- review 2 of the driver (2 December): named stops in place of silent fallbacks ----------


def _arguments(build, sheet, utilities):
    rows, dT_min = utilities
    return drv.d0_arguments(build, sheet, basis=_basis(), utilities=rows, dT_min=dT_min)


def test_the_product_traced_through_a_cooler_gives_the_draw(tmp_path, sheet, utilities):
    arguments = _arguments(_build(tmp_path), sheet, utilities)
    assert {s["draw"] for s in arguments.columns["T-101"]["specs"]} == {"Top Product"}


def test_a_product_stream_not_in_the_build_is_a_named_stop(tmp_path, sheet, utilities):
    def edit(data):
        data["product"]["stream"] = "99"
        data["product"]["purity"]["location"]["label"] = "99"
        for entry in data["values"]:
            if str((entry.get("location") or {}).get("label")) == "15":
                entry["location"]["label"] = "99"

    changed = _sheet_with(tmp_path, sheet, edit)
    with pytest.raises(drv.UntracedProduct) as stop:
        _arguments(_build(tmp_path), changed, utilities)
    assert stop.value.questions[0]["about"] == "T-101"


def test_a_trace_through_a_unit_with_two_inlets_is_a_named_stop(
    tmp_path, sheet, utilities
):
    build = _build(
        tmp_path,
        extra_units=(("M-1", "M-1 Mixer", "mixer"),),
        extra_lines=(
            "add_stream('S_MIX', 'Mixed')",
            "connect('M-1', 'S_DIST', 'multi_in')",
            "connect('M-1', 'S19', 'multi_in')",
            "connect('M-1', 'S_MIX', 'single_out')",
        ),
    )
    build.connections = [
        (u, s, r)
        for u, s, r in build.connections
        if not (u == "E-105" and s == "S_DIST")
    ] + [("E-105", "S_MIX", "single_in")]
    with pytest.raises(drv.UntracedProduct, match="2 inlets"):
        _arguments(build, sheet, utilities)


def test_a_second_column_is_a_named_stop(tmp_path, sheet, utilities):
    build = _build(
        tmp_path,
        extra_units=(("T-102", "T-102 Second Column", "column_distillation"),),
        extra_feeds=(("T-102", "S11"),),
    )
    with pytest.raises(drv.TooManyColumns) as stop:
        _arguments(build, sheet, utilities)
    assert stop.value.questions[0]["columns"] == ["T-101", "T-102"]


def test_an_energy_stream_the_build_attached_is_a_named_stop(
    tmp_path, sheet, utilities
):
    build = _build(tmp_path, extra_lines=("connect_energy('E-103')",))
    with pytest.raises(drv.EnergyStreamPresent) as stop:
        _arguments(build, sheet, utilities)
    assert stop.value.questions[0]["about"] == "E-103"


def test_the_committed_bench_block_is_the_helpers_and_passes_d0(
    tmp_path, sheet, utilities
):
    """The review of R-S1's request 13, item 3: ``oracle2/basis_block_bench.json``
    (copied by hand into task 6's basis folder) had ``energy_streams`` empty and now
    stopped D0 with ``energy_units_differ``. It is the helper's block again."""
    path = SHEET_PATH.parent / "basis_block_bench.json"
    data = json.loads(path.read_text(encoding="utf-8"))
    assert data == crop_basis_block()
    assert [e["unit_id"] for e in data["block"]["energy_streams"]] == [
        "E-102",
        "C-101A/B",
        "E-103",
        "E-105",
    ]
    rows, dT_min = utilities
    basis = drv.BasisBlock(path, "bench", "0" * 64, data)
    args = drv.d0_arguments(
        _build(tmp_path), sheet, basis=basis, utilities=rows, dT_min=dT_min
    )
    assert args.block == data["block"]


def test_a_unit_the_build_powered_and_the_block_leaves_out_is_a_named_stop(
    tmp_path, sheet, utilities
):
    """Before the review of R-S1's request 13 (item 4) this passed: E-103 kept the
    fork's stream, untagged, and its duty was never costed."""
    rows, dT_min = utilities
    build = _build(tmp_path, extra_lines=("connect_energy('E-103')",))

    def leave_out(d):
        kept = [e for e in d["block"]["energy_streams"] if e["unit_id"] != "E-103"]
        d["block"]["energy_streams"] = kept

    with pytest.raises(drv.EnergyUnitsDiffer) as stop:
        drv.d0_arguments(
            build, sheet, basis=_basis(leave_out), utilities=rows, dT_min=dT_min
        )
    (question,) = stop.value.questions
    assert question["about"] == "E-103" and "untagged" in question["why"]


@pytest.mark.parametrize(
    ("line", "why"),
    [
        (
            "connect('E-103', 'S18', side='single_in')",
            "unknown keyword argument 'side'",
        ),
        (
            "connect('E-103', 'S18', 'single_in', role='single_in')",
            "'role' given twice",
        ),
        ("connect('E-103', *ARGS)", "unpacked"),
        ("connect('E-103', 'S18', **ARGS)", "unpacked"),
        ("add_stream('S99', 'S99 Name', 'extra')", "more than 2 arguments"),
        ("connect('E-103', stream_key='S18')", "fewer than 3 arguments (no role)"),
        ("add_unit('P-9', 'P-9 Pump', TYPES['pumpx'])", "TYPES"),
        ("connect(UNIT, 'S18', 'single_in')", "literal"),
        ("add_stream('S99')", "fewer"),
        (
            "connect_column_feed('T-101', 'S10', stage=N)",
            "'stage' that is not a literal",
        ),
        ("connect_column_feed('T-101', 'S10', stage='1')", "whole number"),
        ("connect_column_feed('T-101', 'S10', stage=0)", "whole number"),
        ("connect_column_feed('T-101', 'S10', position='middle')", "'top' or 'bottom'"),
        ("connect_column_product('T-101', 'S11', 'bottoms', phase='oil')", "phase"),
        ("connect_energy('E-103', name=Q_NAME)", "'name' that is not a literal"),
    ],
)
def test_a_helper_call_not_fully_read_is_a_named_stop(tmp_path, line, why):
    with pytest.raises(drv.ForkBuildUnreadable) as stop:
        _build(tmp_path, extra_lines=(line,))
    assert why in stop.value.questions[0]["why"]
    assert stop.value.questions[0]["line"] > 0


def test_keyword_arguments_are_bound_to_the_helpers_parameter_names(tmp_path):
    """C-R's request 3 (REHEARSALS.md): Oracle 3's script calls
    ``connect_column_feed("T-101", "S8", stage=1)``; the reader binds each argument, by
    position or by keyword, to the template's parameter names and keeps the options."""
    build = _build(
        tmp_path,
        extra_lines=(
            "add_stream(key='S_RET', name='Reflux return')",
            "connect_column_feed('T-101', 'S_RET', stage=1)",
            "connect_column_feed('T-101', 'S_TOP', None, 'top')",
            "add_unit('P-9', name='P-9 Pump', type_names=TYPES['pump'])",
            "connect(unit_key='P-9', stream_key='S11', role='single_in')",
            "connect_column_product('T-101', 'S_SIDE', role='side_draw', stage=5, phase='Liquid')",
            "connect_energy('P-9', name='Q-P-9')",
            "skip('E-102', 'S9', reason='drawn twice')",
        ),
    )
    assert build.unread == []
    assert build.streams["S_RET"] == "Reflux return"
    assert build.column_feeds["T-101"] == ["S10", "S_RET", "S_TOP"]
    assert build.feed_places["T-101"] == {
        "S10": {"stage": None, "position": None},
        "S_RET": {"stage": 1, "position": None},
        "S_TOP": {"stage": None, "position": "top"},
    }
    assert build.units["P-9"] == drv.ForkUnit("P-9", "P-9 Pump", "pumpop")
    assert ("P-9", "S11", "single_in") in build.connections
    assert build.column_products["T-101"]["side_draw"] == "S_SIDE"
    assert build.product_places["T-101"]["S_SIDE"] == {
        "role": "side_draw",
        "stage": 5,
        "phase": "Liquid",
    }
    assert build.product_places["T-101"]["S11"] == {
        "role": "bottoms",
        "stage": None,
        "phase": None,
    }
    assert build.energy["P-9"] == "Q-P-9"
    assert ("E-102", "S9", "drawn twice") in build.skips


def test_a_helper_the_script_defines_with_other_parameters_is_not_read(tmp_path):
    with pytest.raises(drv.ForkBuildUnreadable) as stop:
        _build(
            tmp_path,
            extra_lines=(
                "def connect_column_feed(unit_key, stream_key, position=None, stage=None):",
                "    raise SystemExit('never run')",
            ),
        )
    (question,) = stop.value.questions  # the crop's one call of it
    assert (
        "connect_column_feed(unit_key, stream_key, stage, position)" in question["why"]
    )
    assert question["code"].startswith("connect_column_feed('T-101', 'S10')")


def test_value_writes_include_value_puts_and_setattr_but_not_reads(tmp_path):
    build = _build(
        tmp_path,
        extra_lines=(
            'flowsheet.MaterialStreams.Item("S9").Temperature.Value = 600.0',
            'units["E-103"].PressureDropValue = 10.0',
            'setattr(units["E-103"], "DutyValue", 5.0)',
            'x = flowsheet.MaterialStreams.Item("S9").Temperature.GetValue("C")',
        ),
    )
    assert sorted(w["member"] for w in build.writes) == [
        "PressureDropValue",
        "Value",
        "setattr",
    ]


def test_a_label_matches_one_unit_or_none():
    build = drv.ForkBuild(
        units={
            "E-101": drv.ForkUnit("E-101", "E-101 Feed Heater", "heaterop"),
            "E-1011": drv.ForkUnit("E-1011", "E-1011 Trim", "coolerop"),
            "C-101A/B": drv.ForkUnit(
                "C-101A/B", "C-101AB Gas Compressor", "compressor"
            ),
        }
    )
    assert drv.match_unit(build, "E-101") == "E-101"
    assert drv.match_unit(build, "E-10") is None
    assert drv.match_unit(build, "C-101AB") == "C-101A/B"
    assert drv.match_unit(build, "") is None


def test_the_drivers_questions_never_overwrite_d0s(tmp_path):
    (tmp_path / "questions.json").write_text('{"stage": "d0"}', encoding="utf-8")
    stop = drv.UnknownPackage("x", [{"id": "q", "about": "a", "asked": "b"}])
    path = drv.write_questions(tmp_path, stop, run_id="r2")
    assert path.name == "questions_d0_driver_r2.json"
    assert json.loads((tmp_path / "questions.json").read_text(encoding="utf-8")) == {
        "stage": "d0"
    }
    assert not list(tmp_path.glob("*.tmp"))


# -- R-S1's request 13 (2 December): the block as written; a utility before round 0 -------


def _no_outlet_answered(data):
    """The sheet with no temperature at a heater's or cooler's outlet (a11 at E-102's
    outlet, a15 on stream 10 from E-103, a21 on stream 15 from E-105): in the long order
    these are slot values of round 0, set after D0."""
    data["values"] = [
        e for e in data["values"] if e.get("id") not in ("a11", "a15", "a21")
    ]


def test_the_block_d0_executes_is_the_basis_blocks_own(tmp_path, sheet, utilities):
    """P3's pass rule: the D0 record's ``inputs.hashes.completion_block`` equals
    ``read_block(<the basis block's block>).sha256``, so stage ``d0`` adds no key and
    replaces none (request 13 (b))."""

    def as_the_basis_agent_writes_it(data):
        data["block"].pop("preflight")
        data["block"].pop("tears")
        data["block"]["property_package"] = {"to": data["package"]}

    rows, dT_min = utilities
    basis = _basis(as_the_basis_agent_writes_it)
    args = drv.d0_arguments(
        _build(tmp_path), sheet, basis=basis, utilities=rows, dT_min=dT_min
    )
    assert args.block == basis.block
    assert "preflight" not in args.block and "tears" not in args.block
    assert read_block(args.block).sha256 == read_block(basis.block).sha256


def test_a_substituted_fired_heater_gets_its_energy_stream_and_a_utility(
    tmp_path, sheet, utilities
):
    """H-101 of whole cs4: the fork's fired heater, substituted to a heater by the basis
    block, which lists it among its energy units (request 13 (b))."""
    build = _build(tmp_path, extra_units=(("H-1", "H-1 Furnace", "fired_heater"),))

    def substitute(data):
        data["block"]["substitute_units"] = [
            {"unit_id": "H-1", "from": "dynamicfiredheaterop", "to": ["heaterop"]}
        ]
        data["block"]["energy_streams"].append({"unit_id": "H-1"})

    rows, dT_min = utilities
    basis = _basis(substitute)
    args = drv.d0_arguments(build, sheet, basis=basis, utilities=rows, dT_min=dT_min)
    assert [e["unit_id"] for e in args.block["energy_streams"]] == [
        "E-102",
        "C-101A/B",
        "E-103",
        "E-105",
        "H-1",
    ]
    assert list(args.energy_streams) == ["E-102", "C-101A/B", "E-103", "E-105", "H-1"]
    assert args.energy_streams["H-1"] == {
        "utility": "Fired Heat",
        "hysys_utility_tag": "Fired Heat (1000)",
        "needs_tag": True,
        "hysys_name": "Q-H-1",
    }
    provisional = [d for d in args.defaults if d.get("provisional")]
    assert [(d["unit"], d["rule"], d["kind"]) for d in provisional] == [
        ("H-1", "utility_without_outlet", "heating")
    ]
    assert read_block(args.block).sha256 == read_block(basis.block).sha256


def test_with_no_outlet_answered_each_heater_and_cooler_takes_the_provisional_utility(
    tmp_path, sheet, utilities
):
    """Request 13 (a): no named stop before HYSYS; D0's own checks pass."""
    unanswered = _sheet_with(tmp_path, sheet, _no_outlet_answered)
    rows, dT_min = utilities
    args = drv.d0_arguments(
        _build(tmp_path), unanswered, basis=_basis(), utilities=rows, dT_min=dT_min
    )
    assert {u: e["utility"] for u, e in args.energy_streams.items()} == {
        "E-102": "Refrigeration",
        "C-101A/B": "Electricity",
        "E-103": "Fired Heat",
        "E-105": "Refrigeration",
    }
    assert {d["unit"]: d["rule"] for d in args.defaults} == {
        "E-102": "utility_without_outlet",
        "C-101A/B": "utility_by_temperature",
        "E-103": "utility_without_outlet",
        "E-105": "utility_without_outlet",
    }
    assert all(
        d["provisional"] is True
        for d in args.defaults
        if d["rule"] == "utility_without_outlet"
    )
    unit_view, _ = crop_ir()
    check_arguments(
        read_block(args.block),
        ir_graph(unit_view),
        required=args.required,
        package=args.package,
        columns=args.columns,
        energy_streams=args.energy_streams,
    )


def test_the_provisional_rule_serves_any_outlet_and_names_the_unit(utilities):
    rows, _ = utilities
    assert drv.utility_without_outlet(drv.HEATING, rows)[0] == "Fired Heat"
    assert drv.utility_without_outlet(drv.COOLING, rows)[0] == "Refrigeration"
    assert drv.utility_without_outlet(drv.POWER, rows)[0] == "Electricity"
    no_fire = {k: v for k, v in rows.items() if k != "Fired Heat"}
    assert drv.utility_without_outlet(drv.HEATING, no_fire)[0] == "HP Steam"
    no_cold = {k: v for k, v in rows.items() if k != "Refrigeration"}
    assert drv.utility_without_outlet(drv.COOLING, no_cold)[0] == "Cooling Water"
    # a row whose utility needs a tag and gives none is passed over (D0 tags each stream)
    untagged = {**rows, "Fired Heat": dataclasses.replace(rows["Fired Heat"], tag=None)}
    assert drv.utility_without_outlet(drv.HEATING, untagged)[0] == "HP Steam"
    cold_only = {
        k: v for k, v in rows.items() if k in ("Cooling Water", "Refrigeration")
    }
    with pytest.raises(drv.NoUtility) as stop:
        drv.utility_without_outlet(drv.HEATING, cold_only, unit="H-101")
    assert stop.value.questions[0]["about"] == "H-101"


def test_the_utility_rules_question_names_the_unit(utilities):
    rows, dT_min = utilities
    with pytest.raises(drv.NoUtility) as stop:
        drv.utility_for(drv.COOLING, None, rows, dT_min, unit="E-105")
    question = stop.value.questions[0]
    assert question["about"] == "E-105" and question["kind"] == drv.COOLING


@pytest.mark.parametrize(
    ("edit", "unit"),
    [
        (lambda d: d["block"]["energy_streams"].append({"unit_id": "X-9"}), "X-9"),
        (lambda d: d["block"]["energy_streams"].append({"unit_id": "V-102"}), "V-102"),
        (
            lambda d: d["block"].update(
                energy_streams=[
                    e for e in d["block"]["energy_streams"] if e["unit_id"] != "E-103"
                ]
            ),
            "E-103",
        ),
    ],
    ids=["not_in_the_build", "no_energy_port", "left_out"],
)
def test_the_block_and_the_build_agree_on_the_energy_units(
    tmp_path, sheet, utilities, edit, unit
):
    rows, dT_min = utilities
    with pytest.raises(drv.EnergyUnitsDiffer) as stop:
        drv.d0_arguments(
            _build(tmp_path), sheet, basis=_basis(edit), utilities=rows, dT_min=dT_min
        )
    assert [q["about"] for q in stop.value.questions] == [unit]


@pytest.mark.parametrize("name", ["cs4_p1", "cs4_section", "cs4_f62"])
def test_the_gates_fork_records_hold_no_drawn_reflux_return(name):
    """Amendment 20, 20.10, point 12 (a): the guard's inputs, copies of the fork records of
    cs4 (part P1) and of its separation section (task 6), each with the SHA-256 of its
    source, and the third, R-S1's run F62-1 on whole cs4 (task 11's fork folder).
    Today's detection finds no return on any; the fold's guard (H5) runs on the same
    files."""
    import hashlib

    folder = ROOT / "tests" / "optim" / "fixtures" / "fork_records" / name
    source = json.loads((folder / "SOURCE.json").read_text(encoding="utf-8"))
    for file, entry in source["files"].items():
        assert (
            hashlib.sha256((folder / file).read_bytes()).hexdigest() == entry["sha256"]
        )
    build = drv.read_fork_build(folder / drv.SCRIPT_NAME)
    assert build.column_feeds and not build.unread
    assert drv.reflux_returns(build) == []
    for file in ("step7_unit_view.json", "step9_topology.json"):
        assert json.loads((folder / file).read_text(encoding="utf-8"))
