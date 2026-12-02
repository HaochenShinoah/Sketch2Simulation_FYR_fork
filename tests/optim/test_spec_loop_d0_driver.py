"""Stand-in tests of ``spec_loop.d0_driver`` (stream B-S1, step 9; amendment 4, items 3, 4, 6, 7).

The fork's build is the crop-shaped stand-in script of ``b_s1_helpers``; the answer sheet
is the committed draft sheet of the development case Oracle 2 (its labels match the
stand-in's unit and stream keys). ``case_basis`` is the stub of ``b_s1_helpers`` until
merge 1. No HYSYS, no model call.
"""

from __future__ import annotations

import copy
import json
from pathlib import Path

import pytest

from sketch2sim.optim.completion import ir_graph
from sketch2sim.optim.completion_run import check_arguments, read_block, topology_energy
from sketch2sim.optim.settings import loader
from sketch2sim.optim.spec_loop import answers as fmt
from sketch2sim.optim.spec_loop import d0_driver as drv

from .b_s1_helpers import STUB_CASE_BASIS, crop_ir, crop_script

ROOT = Path(__file__).resolve().parents[2]
SHEET_PATH = ROOT / "docs" / "optimization" / "sprint" / "oracle2" / "answers.json"


@pytest.fixture(scope="module")
def utilities():
    return drv.utilities_from_workbook(loader.read_workbook(loader.TEMPLATE_PATH))


@pytest.fixture
def sheet():
    return fmt.load_answers(SHEET_PATH)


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
    args = drv.d0_arguments(build, sheet, utilities=rows, dT_min=dT_min)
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
    args = drv.d0_arguments(_build(tmp_path), sheet, utilities=rows, dT_min=dT_min)
    # the stand-in build's package holds other species (b_s1_helpers.crop_inventory)
    assert args.required == list(sheet.components)


def test_two_column_feeds_are_a_named_stop_with_questions(tmp_path, sheet, utilities):
    build = _build(tmp_path, extra_feeds=(("T-101", "S17"),))
    rows, dT_min = utilities
    with pytest.raises(drv.TwoColumnFeeds) as stop:
        drv.d0_arguments(build, sheet, utilities=rows, dT_min=dT_min)
    path = drv.write_questions(tmp_path, stop.value, run_id="r2")
    record = json.loads(path.read_text(encoding="utf-8"))
    assert record["stop"] == "two_column_feeds"
    assert record["questions"][0]["feeds"] == ["Column Feed", "Flash Gas"]


def test_not_given_stages_take_the_default_rule_and_log_it(tmp_path, sheet, utilities):
    def not_given(data):
        data["columns"][0]["stages"] = fmt.NOT_GIVEN
        data["columns"][0]["feed_stage"] = fmt.NOT_GIVEN

    edited = _sheet_with(tmp_path, sheet, not_given)
    rows, dT_min = utilities
    build = _build(tmp_path)
    with pytest.raises(drv.StageInputsMissing):
        drv.d0_arguments(
            build, edited, utilities=rows, dT_min=dT_min, case_basis=STUB_CASE_BASIS
        )
    inputs = {"alpha": 2.0, "x_distillate": 0.9, "x_bottoms": 0.1, "x_feed": 0.5}
    args = drv.d0_arguments(
        build,
        edited,
        utilities=rows,
        dT_min=dT_min,
        case_basis=STUB_CASE_BASIS,
        stage_inputs=lambda column: inputs,
    )
    assert STUB_CASE_BASIS.calls[-1] == ("default_stages", 2.0, 0.9, 0.1, 0.5)
    entry = next(d for d in args.defaults if d["rule"] == "case_basis.default_stages")
    # the stub's 20 equilibrium stages, feed 10: a partial condenser and the reboiler are two of them
    assert (entry["hysys_trays"], entry["hysys_feed_tray"]) == (18, 9)
    assert (args.columns["T-101"]["stages"], args.columns["T-101"]["feed_stage"]) == (
        18,
        9,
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


def test_a_fired_heater_or_a_reactor_is_a_named_stop(tmp_path, sheet, utilities):
    build = _build(tmp_path, extra_units=(("H-1", "H-1 Furnace", "fired_heater"),))
    rows, dT_min = utilities
    with pytest.raises(drv.UnsupportedUnit):
        drv.d0_arguments(build, sheet, utilities=rows, dT_min=dT_min)


def test_an_unreadable_script_is_a_named_stop(tmp_path):
    path = tmp_path / "hysys_combined_latest.py"
    path.write_text("def broken(:\n", encoding="utf-8")
    with pytest.raises(drv.ForkBuildUnreadable):
        drv.read_fork_build(path)


# -- review 2 of the driver (2 December): named stops in place of silent fallbacks ----------


def _arguments(build, sheet, utilities):
    rows, dT_min = utilities
    return drv.d0_arguments(build, sheet, utilities=rows, dT_min=dT_min)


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


@pytest.mark.parametrize(
    ("line", "why"),
    [
        ("connect('E-103', 'S18', role='single_in')", "keyword"),
        ("add_unit('P-9', 'P-9 Pump', TYPES['pumpx'])", "TYPES"),
        ("connect(UNIT, 'S18', 'single_in')", "literal"),
        ("add_stream('S99')", "fewer"),
    ],
)
def test_a_helper_call_not_fully_read_is_a_named_stop(tmp_path, line, why):
    with pytest.raises(drv.ForkBuildUnreadable) as stop:
        _build(tmp_path, extra_lines=(line,))
    assert why in stop.value.questions[0]["why"]
    assert stop.value.questions[0]["line"] > 0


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
