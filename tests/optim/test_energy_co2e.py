"""E2's energy and CO2e per tonne (sketch2sim/optim/energy_co2e.py).

Test data: the shipped workbook (``load_settings(cs4_workbook).data``), probe 11's
oracle record (``tools/hysys_probes/results/probe11_cs4_oracle.json``: duties in kW
and the product's benzene flow at the reference feed, on the old basis, used as
arithmetic data only), the cs4 manifest's utilities, and the EPA purchased-steam
fixture of plan 7.3 (66.33 kg CO2/MMBtu = 53.06 / 0.80, HHV). Values written as a
formula over these inputs are identities and labelled so.
"""

from __future__ import annotations

import json
import math
from pathlib import Path

import pytest

from sketch2sim.optim import energy_co2e as ec
from sketch2sim.optim import metrics
from sketch2sim.optim.metrics import Load, MetricsError
from sketch2sim.optim.settings import load_settings

from .conftest import FIXED_NOW, WorkbookEditor

ROOT = Path(__file__).resolve().parents[2]
ORACLE = ROOT / "tools" / "hysys_probes" / "results" / "probe11_cs4_oracle.json"

# The cs4 manifest's utility per energy stream (tests/optim/fixtures/cs4_inputs/
# spec_manifest.json), keyed as raw keys them, with probe 11's stream names.
CS4_STREAMS = {
    "P-101A/B": ("Q-P-101AB", "Electricity"),
    "E-101": ("Q-E-101", "HP Steam"),
    "H-101": ("Q-H-101", "Fired Heat"),
    "C-101A/B": ("Q-C-101AB", "Electricity"),
    "E-102": ("Q-E-102", "Cooling Water"),
    "E-103": ("Q-E-103", "LP Steam"),
    "E-105": ("Q-E-105", "Cooling Water"),
    "T-101/cond": ("Q-Condenser", "Cooling Water"),
    "T-101/reb": ("Q-Reboiler", "MP Steam"),
}
# C6H6 by specification.FORMULAS and ATOMIC_WEIGHTS (C 12.011, H 1.008), as E1 uses it.
BENZENE_MW = 6 * 12.011 + 6 * 1.008
# 1 MMBtu = 1.055056 GJ: the conversion the shipped natural-gas price row cites.
GJ_PER_MMBTU = 1.055056


@pytest.fixture(scope="module")
def oracle() -> dict:
    return json.loads(ORACLE.read_text(encoding="utf-8"))["snapshot"]


@pytest.fixture
def cs4(cs4_workbook: Path) -> dict:
    return load_settings(cs4_workbook, now=FIXED_NOW).data


def _loads(oracle: dict, scale: float = 1.0) -> list[Load]:
    return [
        Load(
            key,
            utility,
            oracle["duties_kW"][name] * scale,
            drive_efficiency=1.0 if utility == "Electricity" else None,
        )
        for key, (name, utility) in CS4_STREAMS.items()
    ]


def _product_kg_h(oracle: dict, scale: float = 1.0) -> float:
    return (
        oracle["streams"]["Benzene"]["flows_kgmole_h"]["Benzene"] * BENZENE_MW * scale
    )


def _rows(settings: dict) -> ec.EnergyRows:
    return ec.read_rows(settings, [u for _, u in CS4_STREAMS.values()])


class TestRows:
    def test_the_shipped_workbook_gives_every_row(self, cs4):
        rows = _rows(cs4)
        assert rows.missing == ()
        assert rows.fuel == "natural_gas"
        assert (rows.factor_kg_GJ, rows.factor_basis, rows.ncv_over_gcv) == (
            56.15,
            "NCV",
            0.9025,
        )
        assert rows.grid_kg_kWh == 0.3497
        assert rows.primary_energy_factor == 1.9
        assert rows.efficiencies["Fired Heat"] == (0.85, "NCV")
        for steam in ("LP Steam", "MP Steam", "HP Steam"):
            assert rows.efficiencies[steam] == (0.8, "HHV")
        assert (rows.target_t_y, rows.operating_hours) == (100000.0, 8000.0)

    def test_a_refrigeration_row_is_refused(self, cs4):
        with pytest.raises(MetricsError, match="hot-side temperature"):
            ec.read_rows(cs4, ["Refrigeration"])

    def test_a_missing_row_is_named_not_raised(self, cs4):
        data = {
            **cs4,
            "emissions": {
                k: v for k, v in cs4["emissions"].items() if k != "grid_electricity"
            },
        }
        rows = _rows(data)
        assert "emissions.grid_electricity" in rows.missing
        assert rows.grid_kg_kWh is None

    def test_a_wrong_factor_unit_is_refused(self, cs4):
        bad = json.loads(json.dumps(cs4))
        bad["emissions"]["natural_gas_combustion"]["unit"] = "kg CO2e/kWh"
        with pytest.raises(MetricsError, match="kg CO2e/GJ"):
            _rows(bad)

    def test_two_fuel_rows_are_refused(self, cs4):
        bad = json.loads(json.dumps(cs4))
        bad["prices"]["methane"] = {**bad["prices"]["natural_gas"]}
        with pytest.raises(MetricsError, match="2 fuel rows"):
            ec.fuel_material(bad)


class TestKernels:
    def test_fuel_energy_on_its_own_basis_is_duty_over_efficiency(self):
        # identity: 1000 kW / 0.85 = 1.17647 MW (NCV to NCV)
        assert ec.fuel_energy_MW(1000.0, 0.85, "NCV", "NCV", 0.9025) == pytest.approx(
            1000 / 0.85 / 1000
        )

    def test_fuel_energy_moves_hhv_to_ncv_by_the_ratio(self):
        # identity: steam 1000 kW / 0.80 (HHV) x 0.9025 on NCV
        assert ec.fuel_energy_MW(1000.0, 0.80, "HHV", "NCV", 0.9025) == pytest.approx(
            1.25 * 0.9025
        )

    def test_a_negative_duty_counts_its_magnitude(self):
        assert ec.fuel_energy_MW(
            -1000.0, 0.85, "NCV", "NCV", 0.9025
        ) == ec.fuel_energy_MW(1000.0, 0.85, "NCV", "NCV", 0.9025)

    @pytest.mark.parametrize("efficiency", [0.0, -0.5, 1.5, float("nan")])
    def test_an_efficiency_outside_0_1_is_refused(self, efficiency):
        with pytest.raises(MetricsError):
            ec.fuel_energy_MW(1000.0, efficiency, "NCV", "NCV", 0.9025)


class TestProbe11:
    """Probe 11's record at the reference feed with the shipped rows (old basis)."""

    def test_co2e_per_tonne(self, cs4, oracle):
        r = ec.compute(_rows(cs4), _loads(oracle), product_kg_h=_product_kg_h(oracle))
        # Identities over the cited rows: fired Q / 0.85 x 56.15; steam Q / 0.80 x
        # 0.9025 x 56.15; electricity P x 0.3497.
        fired = oracle["duties_kW"]["Q-H-101"] / 0.85 * 0.0036 * 56.15
        steam_kw = sum(
            oracle["duties_kW"][n] for n in ("Q-E-101", "Q-E-103", "Q-Reboiler")
        )
        steam = steam_kw / 0.80 * 0.9025 * 0.0036 * 56.15
        power = (
            oracle["duties_kW"]["Q-P-101AB"] + oracle["duties_kW"]["Q-C-101AB"]
        ) * 0.3497
        assert r.scope1_fired_kg_h == pytest.approx(fired, rel=1e-12)
        assert r.scope1_steam_kg_h == pytest.approx(steam, rel=1e-12)
        assert r.scope2_kg_h == pytest.approx(power, rel=1e-12)
        assert r.co2e_kg_t == pytest.approx(
            (fired + steam + power) / (_product_kg_h(oracle) / 1000), rel=1e-12
        )
        # the research pass's independent arithmetic on the same inputs: 405.194526 kg/t
        assert r.co2e_kg_t == pytest.approx(405.194526, abs=1e-6)

    def test_primary_energy_per_tonne_on_ncv(self, cs4, oracle):
        r = ec.compute(_rows(cs4), _loads(oracle), product_kg_h=_product_kg_h(oracle))
        d = oracle["duties_kW"]
        fired = d["Q-H-101"] / 0.85
        steam = (d["Q-E-101"] + d["Q-E-103"] + d["Q-Reboiler"]) / 0.80 * 0.9025
        power = (d["Q-P-101AB"] + d["Q-C-101AB"]) * 1.9
        primary_MW = (fired + steam + power) / 1000  # identity of point 11's definition
        assert r.primary_MW == pytest.approx(primary_MW, rel=1e-12)
        assert r.energy_GJ_t == pytest.approx(
            primary_MW * 3.6 / (_product_kg_h(oracle) / 1000), rel=1e-12
        )
        assert r.final_thermal_MW == pytest.approx(
            (d["Q-H-101"] + d["Q-E-101"] + d["Q-E-103"] + d["Q-Reboiler"]) / 1000
        )
        assert r.final_electrical_MW == pytest.approx(
            (d["Q-P-101AB"] + d["Q-C-101AB"]) / 1000
        )

    def test_net_furnace_energy_survives_a_missing_fuel_row(self, cs4):
        rows = ec.read_rows({**cs4, "prices": {}}, ["Fired Heat"])
        result = ec.compute(
            rows, [Load("H-101", "Fired Heat", 1000)], product_kg_h=1000
        )
        assert result.energy_GJ_t == pytest.approx(3.6 / 0.85)
        assert result.final_thermal_MW == 1
        assert result.co2e_kg_t is None
        assert "prices.<fuel> (a row of role fuel)" in result.missing

    @pytest.mark.parametrize(
        ("utility", "factor_basis", "energy_per_t", "emissions_per_t"),
        [
            ("Fired Heat", "NCV", 3.6 / 0.85, 3.6 / 0.85 * 56.15),
            ("Fired Heat", "HHV", 3.6 / 0.85, None),
            ("HP Steam", "HHV", None, 3.6 / 0.80 * 56.15),
            ("HP Steam", "NCV", None, None),
        ],
    )
    def test_missing_ratio_affects_only_the_terms_requiring_conversion(
        self, cs4, utility, factor_basis, energy_per_t, emissions_per_t
    ):
        factor = cs4["emissions"]["natural_gas_combustion"]
        factor.update(basis=factor_basis, ncv_over_gcv=None)
        rows = ec.read_rows(cs4, [utility])
        result = ec.compute(rows, [Load("Q", utility, 1000)], product_kg_h=1000)
        assert result.final_thermal_MW == 1
        if energy_per_t is None:
            assert result.energy_GJ_t is None
        else:
            assert result.energy_GJ_t == pytest.approx(energy_per_t)
        if emissions_per_t is None:
            assert result.co2e_kg_t is None
        else:
            assert result.co2e_kg_t == pytest.approx(emissions_per_t)
        assert "emissions.natural_gas_combustion.ncv_over_gcv" in rows.missing

    def test_cooling_water_enters_no_number(self, cs4, oracle):
        loads = _loads(oracle)
        r = ec.compute(_rows(cs4), loads, product_kg_h=_product_kg_h(oracle))
        dry = [x for x in loads if x.utility != "Cooling Water"]
        r2 = ec.compute(_rows(cs4), dry, product_kg_h=_product_kg_h(oracle))
        assert (r.co2e_kg_t, r.energy_GJ_t) == (r2.co2e_kg_t, r2.energy_GJ_t)
        assert r.duty_by_utility_kW["Cooling Water"] == pytest.approx(
            sum(oracle["duties_kW"][n] for n in ("Q-E-102", "Q-E-105", "Q-Condenser"))
        )

    def test_per_tonne_values_are_invariant_under_exact_scaling(self, cs4, oracle):
        rows = _rows(cs4)
        a = ec.compute(rows, _loads(oracle), product_kg_h=_product_kg_h(oracle))
        s = 12500.0 / _product_kg_h(oracle)  # the exact feed scaling to the target
        b = ec.compute(rows, _loads(oracle, s), product_kg_h=_product_kg_h(oracle, s))
        assert b.co2e_kg_t == pytest.approx(a.co2e_kg_t, rel=1e-12)
        assert b.energy_GJ_t == pytest.approx(a.energy_GJ_t, rel=1e-12)
        assert b.scope1_fired_kg_h == pytest.approx(a.scope1_fired_kg_h * s, rel=1e-12)

    def test_annual_co2e_is_per_tonne_times_the_target(self, cs4, oracle):
        r = ec.compute(_rows(cs4), _loads(oracle), product_kg_h=_product_kg_h(oracle))
        assert r.co2e_annual_t_y == pytest.approx(
            r.co2e_kg_t * 100000.0 / 1000, rel=1e-12
        )

    def test_the_product_flow_is_flagged_off_target_and_not_at_target(
        self, cs4, oracle
    ):
        rows = _rows(cs4)
        a = ec.compute(rows, _loads(oracle), product_kg_h=_product_kg_h(oracle))
        assert any(
            t.startswith(ec.FLAG_PRODUCT_FLOW_DIFFERS) for t in a.flags["co2e_kg_t"]
        )
        s = 12500.0 / _product_kg_h(oracle)
        b = ec.compute(rows, _loads(oracle, s), product_kg_h=12500.0)
        assert "co2e_kg_t" not in b.flags

    def test_electricity_drawn_drives_primary_energy_and_scope2(self, cs4):
        rows = ec.read_rows(cs4, ["Electricity"])
        loads = [
            Load("pump", "Electricity", -86, 0.86),
            Load("compressor", "Electricity", 90, 0.90),
        ]
        result = ec.compute(rows, loads, product_kg_h=1000)
        assert result.duty_by_utility_kW == {"Electricity": 176}
        assert result.final_electrical_MW == pytest.approx(0.2)
        assert result.primary_MW == pytest.approx(0.2 * rows.primary_energy_factor)
        assert result.energy_GJ_t == pytest.approx(
            0.2 * rows.primary_energy_factor * 3.6
        )
        assert result.co2e_kg_t == pytest.approx(200 * rows.grid_kg_kWh)
        assert result.flags["pump"] == (metrics.FLAG_DUTY_SIGN,)

    @pytest.mark.parametrize("shaft_kW", [0, 86])
    def test_missing_efficiency_keeps_shaft_power_and_thermal_terms(
        self, cs4, shaft_kW
    ):
        rows = ec.read_rows(cs4, ["Electricity", "Fired Heat"])
        result = ec.compute(
            rows,
            [Load("missing", "Electricity", shaft_kW), Load("H", "Fired Heat", 1000)],
            product_kg_h=1000,
        )
        assert result.missing == ("drive efficiency of missing",)
        assert result.duty_by_utility_kW == {
            "Electricity": shaft_kW,
            "Fired Heat": 1000,
        }
        assert result.final_thermal_MW == 1
        assert result.scope1_fired_kg_h == pytest.approx(3.6 / 0.85 * 56.15)
        assert result.final_electrical_MW is None and result.scope2_kg_h is None
        assert result.primary_MW is None and result.energy_GJ_t is None
        assert result.co2e_kg_t is None and result.co2e_annual_t_y is None


class TestEdges:
    def test_a_negative_duty_is_counted_as_its_magnitude_and_flagged(self, cs4, oracle):
        rows = _rows(cs4)
        loads = _loads(oracle)
        flipped = [
            Load(x.key, x.utility, -x.kW) if x.key == "H-101" else x for x in loads
        ]
        a = ec.compute(rows, loads, product_kg_h=_product_kg_h(oracle))
        b = ec.compute(rows, flipped, product_kg_h=_product_kg_h(oracle))
        assert b.co2e_kg_t == a.co2e_kg_t
        assert b.flags["H-101"] == (metrics.FLAG_DUTY_SIGN,)

    def test_a_missing_read_makes_the_metrics_none(self, cs4, oracle):
        loads = [
            Load(x.key, x.utility, None) if x.key == "E-101" else x
            for x in _loads(oracle)
        ]
        r = ec.compute(_rows(cs4), loads, product_kg_h=_product_kg_h(oracle))
        assert r.co2e_kg_t is None and r.energy_GJ_t is None
        assert "raw:E-101" in r.missing
        assert r.scope2_kg_h is not None  # the electricity part does not need E-101

    def test_a_missing_product_flow_makes_the_per_tonne_values_none(self, cs4, oracle):
        r = ec.compute(_rows(cs4), _loads(oracle), product_kg_h=None)
        assert (
            r.co2e_kg_t is None and r.energy_GJ_t is None and r.co2e_annual_t_y is None
        )
        assert r.scope1_fired_kg_h is not None

    def test_a_refrigeration_load_is_refused(self, cs4):
        with pytest.raises(MetricsError, match="Refrigeration"):
            ec.compute(
                _rows(cs4), [Load("X-1", "Refrigeration", 10.0)], product_kg_h=1000.0
            )

    def test_a_non_finite_read_is_refused(self, cs4):
        with pytest.raises(MetricsError):
            ec.compute(
                _rows(cs4),
                [Load("H-101", "Fired Heat", float("inf"))],
                product_kg_h=1000.0,
            )

    def test_each_steam_level_takes_its_own_efficiency(self, cs4_workbook):
        with WorkbookEditor(cs4_workbook) as wb:
            wb.set_wide("tbl_utilities", {"utility": "LP Steam"}, "efficiency", 0.5)
        data = load_settings(cs4_workbook, now=FIXED_NOW).data
        rows = _rows(data)
        lp = ec.compute(rows, [Load("E-103", "LP Steam", 1000.0)], product_kg_h=1000.0)
        hp = ec.compute(rows, [Load("E-101", "HP Steam", 1000.0)], product_kg_h=1000.0)
        assert lp.scope1_steam_kg_h == pytest.approx(
            hp.scope1_steam_kg_h * 0.8 / 0.5, rel=1e-12
        )


class TestEpaFixture:
    def test_the_steam_rule_gives_epa_purchased_steam_factor(self, cs4_workbook):
        # Plan 7.3: EPA's 66.33 kg CO2/MMBtu of purchased steam equals 53.06 / 0.80 on
        # the HHV basis. A tmp_path copy holds EPA's natural-gas factor on HHV.
        with WorkbookEditor(cs4_workbook) as wb:
            wb.set_wide(
                "tbl_emissions",
                {"stream": "natural_gas_combustion"},
                "value",
                53.06 / GJ_PER_MMBTU,
            )
            wb.set_wide(
                "tbl_emissions", {"stream": "natural_gas_combustion"}, "basis", "HHV"
            )
        data = load_settings(cs4_workbook, now=FIXED_NOW).data
        rows = ec.read_rows(data, ["HP Steam"])
        duty_kW = 1000.0  # 3.6 GJ/h of steam duty
        r = ec.compute(rows, [Load("E-101", "HP Steam", duty_kW)], product_kg_h=1000.0)
        per_mmbtu = r.scope1_steam_kg_h / (duty_kW * 0.0036 / GJ_PER_MMBTU)
        assert per_mmbtu == pytest.approx(53.06 / 0.80, rel=1e-12)
        assert per_mmbtu == pytest.approx(66.33, abs=0.005)

    def test_the_shipped_ipcc_row_is_not_epas_factor(self, cs4):
        rows = ec.read_rows(cs4, ["HP Steam"])
        r = ec.compute(rows, [Load("E-101", "HP Steam", 1000.0)], product_kg_h=1000.0)
        per_mmbtu = r.scope1_steam_kg_h / (1000.0 * 0.0036 / GJ_PER_MMBTU)
        # identity: 56.15 x 0.9025 / 0.80 kg per GJ of steam, in kg per MMBtu
        assert per_mmbtu == pytest.approx(
            56.15 * 0.9025 / 0.80 * GJ_PER_MMBTU, rel=1e-12
        )
        assert not math.isclose(per_mmbtu, 66.33, abs_tol=0.005)


def test_the_named_defaults():
    assert ec.ENERGY_METRIC == "primary"
    assert ec.ENERGY_BASIS == "NCV"
    assert ec.PRODUCT_FLOW_REL_TOL == 1e-6
