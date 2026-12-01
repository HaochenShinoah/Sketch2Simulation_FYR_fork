"""E2's sizing and the cs4 unit-to-correlation table (sketch2sim/optim/sizing.py).

Test data: the shipped workbook; the cs4 manifest's unit ids; probe 11's oracle record
(temperatures and duties at the reference feed, old basis, arithmetic data only);
session G's test values for a floating-head exchanger (Turton's Table A.4 as session G
read it for Example 7.10: B1 1.63, B2 1.66, F_M 1, tests/optim/test_metrics.py).
Formulas over these inputs are identities and labelled so.
"""

from __future__ import annotations

import json
import math
from pathlib import Path

import pytest

from sketch2sim.optim import metrics, sizing
from sketch2sim.optim.metrics import MetricsError
from sketch2sim.optim.settings import load_settings

from .conftest import FIXED_NOW, WorkbookEditor

ROOT = Path(__file__).resolve().parents[2]
ORACLE = ROOT / "tools" / "hysys_probes" / "results" / "probe11_cs4_oracle.json"
MANIFEST = ROOT / "tests" / "optim" / "fixtures" / "cs4_inputs" / "spec_manifest.json"


@pytest.fixture(scope="module")
def oracle() -> dict:
    return json.loads(ORACLE.read_text(encoding="utf-8"))["snapshot"]


@pytest.fixture
def cs4(cs4_workbook: Path) -> dict:
    return load_settings(cs4_workbook, now=FIXED_NOW).data


class TestKernels:
    def test_lmtd_of_equal_differences_is_that_difference(self):
        assert sizing.lmtd(20.0, 20.0) == 20.0

    @pytest.mark.parametrize("hi", [40.0000000000401, 40.0000000000008])
    def test_nearly_equal_terminal_differences_give_a_symmetric_mean(self, hi):
        lo = 40.0
        mean = sizing.lmtd(lo, hi)
        # Here the exact log mean differs from the midpoint by less than one ulp.
        midpoint = lo + (hi - lo) / 2
        assert lo < mean < hi
        assert mean == pytest.approx(midpoint, rel=0, abs=math.ulp(midpoint))
        assert sizing.lmtd(hi, lo) == mean

    def test_widely_separated_terminal_differences_still_give_a_finite_mean(self):
        assert sizing.lmtd(1e-300, 1e300) == pytest.approx(1e300 / (600 * math.log(10)))

    def test_lmtd_is_the_log_mean(self):
        assert sizing.lmtd(20.0, 10.0) == pytest.approx(
            10.0 / math.log(2.0), rel=1e-12
        )  # identity

    @pytest.mark.parametrize("dt", [0.0, -1.0, float("nan")])
    def test_lmtd_refuses_a_difference_at_or_below_zero(self, dt):
        with pytest.raises(MetricsError):
            sizing.lmtd(dt, 10.0)

    def test_terminal_differences_of_a_condensing_heater(self):
        # steam at 254 C with no return: both ends against the supply temperature
        assert sizing.terminal_differences(48.0, 225.0, 254.0, None, heating=True) == (
            29.0,
            206.0,
        )

    def test_terminal_differences_of_a_cooler(self):
        # counter-current: process in against the water's return, out against its supply
        assert sizing.terminal_differences(
            653.9, 38.0, 30.0, 40.0, heating=False
        ) == pytest.approx((613.9, 8.0))

    def test_the_area_is_q_over_u_f_dtlm(self):
        assert sizing.exchanger_area_m2(1000.0, 250.0, 1.0, 40.0) == pytest.approx(
            100.0
        )  # identity

    def test_a_cylinder_holds_its_volume(self):
        d, length = sizing.cylinder_from_volume(62.58, 3.0)
        assert math.pi / 4 * d**2 * length == pytest.approx(62.58, rel=1e-12)
        assert length == pytest.approx(3.0 * d)

    def test_compressor_fluid_power_is_power_times_efficiency(self):
        assert sizing.compressor_fluid_power_kW(50.0, 0.75) == pytest.approx(37.5)

    def test_compressor_efficiency_above_one_is_refused(self):
        with pytest.raises(MetricsError):
            sizing.compressor_fluid_power_kW(50.0, 75.0)


class TestTable:
    def test_the_table_covers_every_cs4_manifest_unit(self):
        units = json.loads(MANIFEST.read_text(encoding="utf-8"))["units"]
        assert set(sizing.CS4_COST_TABLE) == set(units)

    def test_every_class_of_the_table_is_a_shipped_row_in_the_kinds_unit(self, cs4):
        for specs in sizing.CS4_COST_TABLE.values():
            if isinstance(specs, str):
                assert specs.startswith(sizing.NO_COST_ITEM)
                continue
            for spec in specs:
                row = metrics.correlation_row(cs4, spec.equipment_class)
                assert row["size_unit"] == sizing.SIZE_KINDS[spec.size][0], spec

    def test_r101_is_one_vertical_vessel(self):
        (spec,) = sizing.CS4_COST_TABLE["R-101"]
        assert (spec.key, spec.equipment_class, spec.size) == (
            "R-101",
            "Pressure vessels: Vertical",
            "bed_volume",
        )
        assert sizing.FLAG_CATALYST_NOT_COSTED in spec.flags

    def test_spares_are_not_costed(self):
        for unit in ("P-101A/B", "C-101A/B"):
            assert sizing.FLAG_SPARE_NOT_COSTED in sizing.CS4_COST_TABLE[unit][0].flags

    def test_on_the_shipped_workbook_every_class_lacks_its_factors(self, cs4):
        classes = [
            s.equipment_class
            for v in sizing.CS4_COST_TABLE.values()
            if not isinstance(v, str)
            for s in v
        ]
        gaps = sizing.class_gaps(cs4, classes)
        assert len(gaps) == len(set(classes)) == 10
        assert any("Trays: Sieve: an F_BM column" in g for g in gaps)
        assert any("Pumps: Centrifugal.B1, B2, F_M" in g for g in gaps)

    def test_an_unknown_class_is_refused(self, cs4):
        with pytest.raises(MetricsError, match="no correlation row"):
            sizing.class_gaps(cs4, ["Reactors: Packed bed"])


def _size(cs4, oracle, *, stream_T_C=None, beds=(29.82, 11.19)):
    d = oracle["duties_kW"]
    duties = {
        "E-101": d["Q-E-101"],
        "H-101": d["Q-H-101"],
        "E-102": d["Q-E-102"],
        "E-103": d["Q-E-103"],
        "E-105": d["Q-E-105"],
        "T-101/cond": d["Q-Condenser"],
        "T-101/reb": d["Q-Reboiler"],
    }
    utilities = {
        "E-101": "HP Steam",
        "H-101": "Fired Heat",
        "E-102": "Cooling Water",
        "E-103": "LP Steam",
        "E-105": "Cooling Water",
        "T-101/cond": "Cooling Water",
        "T-101/reb": "MP Steam",
    }
    return sizing.size_items(
        cs4,
        sizing.CS4_COST_TABLE,
        duties_kW=duties,
        powers_kW={"P-101A/B": d["Q-P-101AB"], "C-101A/B": d["Q-C-101AB"]},
        utilities=utilities,
        stream_T_C=stream_T_C,
        bed_volumes_m3={"R-101 Bed 1": beds[0], "R-101 Bed 2": beds[1]}
        if beds is not None
        else None,
        beds={"R-101": ("R-101 Bed 1", "R-101 Bed 2")},
        compressor_efficiency={"C-101A/B": 0.75},
        columns={"T-101": (25, True)},
    )


class TestSizes:
    def test_the_shipped_sizes_and_their_flags(self, cs4, oracle):
        items, sizes, flags = _size(cs4, oracle)
        d = oracle["duties_kW"]
        assert sizes["R-101"]["volume_m3"] == pytest.approx(29.82 + 11.19)
        assert sizes["T-101"]["height_m"] == pytest.approx(29.47)
        assert sizes["T-101"]["diameter_m"] is None
        assert sizes["P-101A/B"]["shaft_power_kW"] == d["Q-P-101AB"]
        assert sizes["C-101A/B"]["fluid_power_kW"] == pytest.approx(
            d["Q-C-101AB"] * 0.75
        )
        assert sizes["C-101A/B"]["drive_shaft_power_kW"] == d["Q-C-101AB"]
        assert sizes["H-101"]["duty_kW"] == d["Q-H-101"]
        for unit in ("E-101", "E-102", "E-103", "E-105"):
            assert sizes[unit]["area_m2"] is None
        for unit in ("V-101", "V-102", "V-103"):
            assert sizes[unit]["volume_m3"] is None
            assert sizing.FLAG_VESSEL_WAITS in flags[unit]
        assert sizing.FLAG_DIAMETER_NOT_PINNED in flags["T-101"]
        assert "size_below_s_min" in flags["C-101A/B"]  # 37.6 kW against 450 kW
        assert sizing.FLAG_COMPRESSOR_EFFICIENCY in flags["C-101A/B"]
        assert len(items) == sum(
            len(v) for v in sizing.CS4_COST_TABLE.values() if not isinstance(v, str)
        )

    def test_provisional_correlation_mappings_are_flagged_on_each_item(
        self, cs4, oracle
    ):
        items, _, flags = _size(cs4, oracle)
        pump = next(item for item in items if item.spec.key == "P-101A/B")
        assert pump.spec.reason in pump.flags
        assert "unconfirmed against Turton's Table 1.7" in pump.spec.reason
        assert pump.spec.reason in flags["P-101A/B"]
        assert any(
            "C-101A/B drive: correlation class unconfirmed" in flag
            for flag in flags["C-101A/B"]
        )

    @pytest.mark.parametrize("temperatures_available", [True, False])
    def test_missing_exchanger_coefficient_names_the_resolved_row(
        self, cs4, oracle, temperatures_available
    ):
        streams = {name: s["T_C"] for name, s in oracle["streams"].items()}
        del cs4["sizing"]["u_by_service_W_m2K"]["gas-cooling water"]
        _, sizes, flags = _size(
            cs4, oracle, stream_T_C=streams if temperatures_available else None
        )
        assert sizes["E-102"]["area_m2"] is None
        assert any(
            "sizing.u_by_service_W_m2K.gas-cooling water missing" in flag
            for flag in flags["E-102"]
        )
        assert (sizes["E-101"]["area_m2"] is not None) == temperatures_available
        assert sizes["E-103"]["area_m2"] is None
        assert any("no shipped U service fits" in flag for flag in flags["E-103"])

    def test_areas_come_with_the_stream_temperatures(self, cs4, oracle):
        streams = oracle["streams"]
        temperatures = {name: s["T_C"] for name, s in streams.items()}
        _, sizes, flags = _size(cs4, oracle, stream_T_C=temperatures)
        # E-102: Reactor Effluent -> Cooled Reactor Effluent against water 30 -> 40 C,
        # U 250 (gas-cooling water), F = 1; an identity of the formula.
        t_in = streams["Reactor Effluent"]["T_C"]
        t_out = streams["Cooled Reactor Effluent"]["T_C"]
        dtlm = sizing.lmtd(t_in - 40.0, t_out - 30.0)
        area = oracle["duties_kW"]["Q-E-102"] * 1000 / (250.0 * 1.0 * dtlm)
        assert sizes["E-102"]["area_m2"] == pytest.approx(area, rel=1e-12)
        assert any(sizing.FLAG_F_ASSUMED in t for t in flags["E-102"])
        # E-103 and E-105: no shipped service fits (H5)
        assert sizes["E-103"]["area_m2"] is None and sizes["E-105"]["area_m2"] is None
        # the reboiler: Column Bottoms isothermal against condensing MP steam
        bottoms = streams["Column Bottoms"]["T_C"]
        reb = oracle["duties_kW"]["Q-Reboiler"] * 1000 / (1000.0 * (184.0 - bottoms))
        assert sizes["T-101"]["reb_area_m2"] == pytest.approx(reb, rel=1e-12)
        assert sizes["T-101"]["cond_area_m2"] is None  # no reachable read of its inlet

    def test_a_temperature_cross_gives_no_area(self, cs4, oracle):
        streams = {name: s["T_C"] for name, s in oracle["streams"].items()}
        streams["Preheated Feed"] = 260.0  # above the HP steam's 254 C
        _, sizes, flags = _size(cs4, oracle, stream_T_C=streams)
        assert sizes["E-101"]["area_m2"] is None
        assert any("at or below 0" in t for t in flags["E-101"])

    @pytest.mark.parametrize(
        ("beds", "name", "value"),
        [((-1, 10), "R-101 Bed 1", "-1.0"), ((10, 0), "R-101 Bed 2", "0.0")],
    )
    def test_a_nonpositive_bed_invalidates_only_its_vessel(
        self, cs4, oracle, beds, name, value
    ):
        items, sizes, flags = _size(cs4, oracle, beds=beds)
        assert sizes["R-101"]["volume_m3"] is None
        assert sizes["P-101A/B"]["shaft_power_kW"] > 0
        assert any(f"{name} is nonpositive ({value} m3)" in f for f in flags["R-101"])
        assert any(
            "size of R-101" in gap for gap in sizing.capex_or_missing(cs4, items)[2]
        )

    def test_a_nonfinite_bed_after_a_nonpositive_bed_is_still_refused(
        self, cs4, oracle
    ):
        with pytest.raises(MetricsError, match="R-101 Bed 2.*finite"):
            _size(cs4, oracle, beds=(-1, float("nan")))

    def test_missing_bed_volumes_leave_r101_unsized(self, cs4, oracle):
        _, sizes, flags = _size(cs4, oracle, beds=None)
        assert sizes["R-101"]["volume_m3"] is None
        assert any("bed volumes are missing" in t for t in flags["R-101"])


class TestCapex:
    def test_no_capex_on_the_shipped_workbook(self, cs4, oracle):
        items, _, _ = _size(cs4, oracle)
        capex, by_unit, missing = sizing.capex_or_missing(cs4, items)
        assert capex is None and by_unit is None
        assert any("size of V-101" in m for m in missing)
        assert any("B1, B2, F_M (H4)" in m for m in missing)

    def test_capex_is_the_total_module_cost_grouped_by_unit(self, cs4_workbook):
        # Session G's Table A.4 test values for a floating-head exchanger (B1 1.63,
        # B2 1.66, F_M 1); two items of one unit are summed into its entry.
        with WorkbookEditor(cs4_workbook) as wb:
            for column, value in (("B1", 1.63), ("B2", 1.66), ("F_M", 1.0)):
                wb.set_wide(
                    "tbl_correlations",
                    {"equipment_class": "Heat exchangers: Floating head"},
                    column,
                    value,
                )
        data = load_settings(cs4_workbook, now=FIXED_NOW).data
        spec_a = sizing.CostSpec(
            "X-1", "Heat exchangers: Floating head", "area", "test"
        )
        spec_b = sizing.CostSpec(
            "X-1/b", "Heat exchangers: Floating head", "area", "test"
        )
        items = [
            sizing.SizedItem("X-1", spec_a, 100.0, "m2"),
            sizing.SizedItem("X-1", spec_b, 50.0, "m2"),
        ]
        capex, by_unit, missing = sizing.capex_or_missing(data, items)
        assert missing == ()
        a = metrics.purchased_cost(
            data, "Heat exchangers: Floating head", 100.0, "m2"
        ).cp0_USD
        b = metrics.purchased_cost(
            data, "Heat exchangers: Floating head", 50.0, "m2"
        ).cp0_USD
        assert capex == pytest.approx(
            1.18 * (a + b) * (1.63 + 1.66) / 1e6, rel=1e-12
        )  # identity
        assert set(by_unit) == {"X-1"}
        assert by_unit["X-1"]["bare_module"] == pytest.approx(
            (a + b) * 3.29 / 1e6, rel=1e-12
        )
        # the grouped breakdown passes the ledger's sum check (G's R1)
        frozen = {**data, "sha256": "0" * 64}
        block = metrics.ledger_derived(
            frozen,
            capex_MUSD=capex,
            opex_MUSD_y=1.0,
            capex_by_unit_MUSD=by_unit,
            prices_used=[],
        )
        assert block["capex_grassroots_MUSD"] > capex

    def test_costing_flags_retain_the_item_key_inside_a_group(self, cs4):
        equipment = "Pressure vessels: Vertical"
        # Synthetic Eq. A.4 factors exercise the reporting path on this test's copy.
        row = metrics.correlation_row(cs4, equipment)
        row.update(B1=1.0, B2=2.0, F_M=1.0)
        vessel = sizing.CostSpec("R-101/shell", equipment, "bed_volume", "test")
        item = sizing.SizedItem("R-101", vessel, row["s_min"], "m3")
        flags = {"R-101": ["existing size qualification"]}
        capex, by_unit, missing = sizing.capex_or_missing(
            cs4, [item], flags_by_unit=flags
        )
        assert capex > 0 and by_unit["R-101"]["bare_module"] > 0 and missing == ()
        assert flags == {
            "R-101": [
                "existing size qualification",
                f"R-101/shell: {metrics.FLAG_PRESSURE_FACTOR_GAP_EQ_A2}",
            ]
        }

    def test_no_items_give_no_capex(self, cs4):
        assert sizing.capex_or_missing(cs4, []) == (None, None, ("no cost item",))


@pytest.mark.parametrize("condition", ["matched", "stale", "missing_lower"])
def test_full_study_sizes_shell_and_trays_from_one_qualified_candidate(cs4, condition):
    from dataclasses import replace

    from sketch2sim.optim import capex_costing as cap
    from sketch2sim.optim import column_hydraulics as hyd

    point = cap.CostPoint("column fixture search", "run", 4, "successful solve")
    names = tuple(f"{i}__Main Tower" for i in range(1, 5))
    trays = []
    for i, name in enumerate(names):
        liquid = hyd.PhaseLoad(
            point,
            "T-101",
            name,
            "liquid",
            hyd.Measurement(2.0, "kg/s", "liquid traffic"),
            hyd.Measurement(800.0, "kg/m3", "liquid density"),
            hyd.Measurement(0.02, "N/m", "liquid sigma"),
        )
        vapour = hyd.PhaseLoad(
            point,
            "T-101",
            name,
            "vapour",
            hyd.Measurement(1.0 + i / 10, "kg/s", "vapour traffic"),
            hyd.Measurement(4.0, "kg/m3", "vapour density"),
        )
        trays.append(
            hyd.TrayHydraulics(
                name,
                liquid,
                vapour,
                hyd.Foaming("nonfoaming", "fixture service qualification"),
            )
        )
    data = hyd.ColumnHydraulics(
        point,
        "T-101",
        ("Condenser", *names, "Reboiler"),
        names[:2],
        names[2:],
        "authenticated geometry and sections",
        hyd.SieveGeometry("sieve", 50.0, 10.0, 0.12, "active", "fixture geometry"),
        tuple(trays if condition != "missing_lower" else trays[:2]),
    )
    if condition == "stale":
        data = replace(data, point=replace(point, attempt_id="earlier"))
    physical = cap.PhysicalInputs(
        diameters_m={"T-101": cap.Observation(1.5, "handbook")},
        full_study=cap.FullStudyInputs(point, 1.25, column_hydraulics=data),
    )
    specs = {"T-101": sizing.CS4_COST_TABLE["T-101"][:2]}
    items, sizes, _ = sizing.size_items(
        cs4,
        specs,
        duties_kW={},
        powers_kW={},
        utilities={},
        stream_T_C={},
        bed_volumes_m3={},
        beds={},
        compressor_efficiency={},
        columns={"T-101": (4, True)},
        scope="cs4_full_study",
        physical=physical,
    )
    assert sizes["T-101"]["hydraulics"]
    assert items[0].diameter == items[1].diameter
    if condition == "matched":
        diameter = cap.observed(items[0].diameter)
        assert diameter and diameter != 1.5
        area = math.pi * diameter**2 / 4
        assert items[1].size == pytest.approx(area)
        assert items[0].size == pytest.approx(sizes["T-101"]["height_m"] * area)
    else:
        assert [item.size for item in items] == [None, None]


def test_the_named_defaults():
    assert sizing.F_UTILITY_EXCHANGER == 1.0
    assert sizing.CS4_SERVICES["E-103"] is None and sizing.CS4_SERVICES["E-105"] is None
    assert sizing.CS4_EXCHANGER_STREAMS["T-101/cond"] is None
