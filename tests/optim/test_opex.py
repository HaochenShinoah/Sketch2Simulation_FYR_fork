"""E2's OpEx (sketch2sim/optim/opex.py).

Test data: the shipped workbook; probe 11's oracle record (duties and the purge S16 at
the reference feed, old basis, arithmetic data only); schemas 10's illustrative prices
(toluene 950, hydrogen 2000 USD/t); Turton et al., 4th ed. (2012), read in the text
extracted under orch_rules.md rule 6, physical PDF pages: Example 8.9 (a) to (f),
pp. 268-269, and Example 8.8, p. 266 (toluene 1.033 USD/kg in its arithmetic). The
historical conversion fixture preserves K's original by-hand steam and cooling-water
values. Tests of missing settings remove the relevant entries from their resolved copy.
"""

from __future__ import annotations

import copy
import json
import math
from pathlib import Path

import pytest

from sketch2sim.optim import metrics, opex
from sketch2sim.optim.metrics import Load, MetricsError
from sketch2sim.optim.settings import load_settings

from .conftest import FIXED_NOW, WorkbookEditor

ROOT = Path(__file__).resolve().parents[2]
ORACLE = ROOT / "tools" / "hysys_probes" / "results" / "probe11_cs4_oracle.json"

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
USED = sorted({u for _, u in CS4_STREAMS.values()})
# specification.FORMULAS x ATOMIC_WEIGHTS (C 12.011, H 1.008), as E1 uses them
MW = {
    "Toluene": 7 * 12.011 + 8 * 1.008,
    "Hydrogen": 2 * 1.008,
    "Methane": 12.011 + 4 * 1.008,
    "Benzene": 6 * 12.011 + 6 * 1.008,
}
COMPONENTS = ("Toluene", "Hydrogen", "Methane", "Benzene")
# Turton's stream factor 0.95: 24 x 365 x 0.95 hours a year (Example 8.9)
TURTON_HOURS = 24 * 365 * 0.95
GJ_H_TO_KW = 1e6 / 3600


@pytest.fixture(scope="module")
def oracle() -> dict:
    return json.loads(ORACLE.read_text(encoding="utf-8"))["snapshot"]


@pytest.fixture
def cs4(cs4_workbook: Path) -> dict:
    return load_settings(cs4_workbook, now=FIXED_NOW).data


def _set_test_price(wb: WorkbookEditor, row: dict) -> None:
    """Set an illustrative price in a test copy of either workbook generation."""
    match = {"material": row["material"], "region": row["region"]}
    try:
        wb.wide_cell("tbl_prices", match, "value")
    except KeyError:
        wb.add_row("tbl_prices", row)
    else:
        for column, value in row.items():
            wb.set_wide("tbl_prices", match, column, value)


def _with_prices(path: Path) -> dict:
    """The workbook copy with schemas 10's illustrative toluene and hydrogen rows."""
    with WorkbookEditor(path) as wb:
        for material, value, year in (("toluene", 950, 2026), ("hydrogen", 2000, 2025)):
            _set_test_price(
                wb,
                {
                    "material": material,
                    "role": "raw_material",
                    "value": value,
                    "unit": "USD/t",
                    "basis": "annual average",
                    "source_year": year,
                    "region": "US",
                    "source": "MANIFEST_SCHEMAS.md section 10 example (illustrative)",
                },
            )
    return load_settings(path, now=FIXED_NOW).data


def _with_h1_h2(data: dict) -> dict:
    """K's historic arithmetic fixture, including its original MP/LP steam and water inputs."""
    out = copy.deepcopy(data)
    for name, value in (
        ("HP Steam", 1699.3),
        ("MP Steam", 2000.3),
        ("LP Steam", 2085.4),
    ):
        out["utilities"][name][opex.STEAM_LATENT_HEAT] = value
    out["utilities"]["Cooling Water"][opex.CW_HEAT_CAPACITY] = 4.18
    out["utilities"]["Cooling Water"][opex.CW_DENSITY] = 994.03
    out[opex.HEATING_VALUE_SECTION] = {
        c: {"value": v, "unit": "kJ/mol", "basis": "HHV"}
        for c, v in (
            ("Hydrogen", 285.830),
            ("Methane", 890.7),
            ("Benzene", 3300.9),
            ("Toluene", 3957.0),
        )
    }
    return out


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


def _feeds(oracle: dict, scale: float = 1.0) -> list[opex.Feed]:
    s = oracle["streams"]
    return [
        opex.Feed(
            "S1",
            "toluene",
            {c: f * scale for c, f in s["Toluene"]["flows_kgmole_h"].items()},
        ),
        opex.Feed(
            "S3",
            "hydrogen",
            {c: f * scale for c, f in s["Hydrogen"]["flows_kgmole_h"].items()},
        ),
    ]


def _credited(oracle: dict, scale: float = 1.0) -> list[opex.Credited]:
    flows = oracle["streams"]["S16"]["flows_kgmole_h"]
    return [opex.Credited("S16", {c: f * scale for c, f in flows.items()})]


class TestKernels:
    def test_steam_for_e101_is_turtons_example_8_9a(self):
        # Turton, Example 8.9(a), p. 268: 15.19 GJ/h at 1699.3 kJ/kg is 8939 kg/h
        assert opex.steam_kg_h(15.19 * GJ_H_TO_KW, 1699.3) == pytest.approx(
            8939, abs=0.5
        )

    def test_cooling_water_for_e102_is_turtons_example_8_9b(self):
        # Example 8.9(b), p. 269: 46.66 GJ/h at 4.18 kJ/kg K and 10 K is 1,116,270
        # kg/h; with a density of 1 kg/m3 (an identity) the m3/h equal the kg/h.
        kg = opex.cooling_water_m3_h(46.66 * GJ_H_TO_KW, 4.18, 10.0, 1.0)
        assert kg == pytest.approx(1_116_270, abs=5)

    def test_fired_heat_for_h101_is_turtons_example_8_9c(self):
        # Example 8.9(c), p. 269: 27 GJ/h at 90 % and 11.10 USD/GJ is $2,771,000/y over
        # 24 x 365 x 0.95 h; Turton converts no heating value (both on one basis).
        gj_h = opex.fired_fuel_GJ_h(27 * GJ_H_TO_KW, 0.90, "NCV", "NCV", 0.9025)
        assert gj_h == pytest.approx(30.0)
        assert gj_h * 11.10 * TURTON_HOURS == pytest.approx(2_771_000, abs=500)

    def test_fired_fuel_moves_to_the_price_basis(self):
        # identity: NCV fuel energy / 0.9025 on HHV
        ncv = opex.fired_fuel_GJ_h(1000.0, 0.85, "NCV", "NCV", 0.9025)
        assert opex.fired_fuel_GJ_h(
            1000.0, 0.85, "NCV", "HHV", 0.9025
        ) == pytest.approx(ncv / 0.9025)

    @pytest.mark.parametrize(
        ("shaft_kW", "efficiency", "turton_usd_y"),
        [(49.1, 0.90, 27_200), (14.2, 0.86, 8_240)],
    )
    def test_electric_drives_are_turtons_example_8_9d_and_f(
        self, shaft_kW, efficiency, turton_usd_y
    ):
        # Example 8.9(d) and (f), p. 269: C-101 49.1 kW at 90 %, P-101 14.2 kW at 86 %,
        # 0.06 USD/kWh; Turton prints the cost to three figures.
        usd_y = opex.electricity_kWh_h(shaft_kW, efficiency) * 0.06 * TURTON_HOURS
        assert usd_y == pytest.approx(turton_usd_y, rel=3e-3)

    def test_an_exponent_of_zero_reads_no_input(self):
        assert opex.uv_coefficient(1.0, 2.0, None, 0.0, None, 0.0) == 3.0

    def test_an_inactive_uv_term_reads_neither_axis(self):
        assert opex.uv_coefficient(2, 0, None, 1, None, -3) == 2
        with pytest.raises(MetricsError, match="finite"):
            opex.uv_coefficient(2, 0, None, float("nan"), None, -3)

    def test_a_blank_input_with_a_nonzero_exponent_is_refused(self):
        with pytest.raises(MetricsError, match="blank"):
            opex.uv_coefficient(0.0, 2.7e-5, None, -0.9, None, 0.0)

    def test_a_capacity_at_or_below_zero_is_refused_by_the_kernel(self):
        with pytest.raises(MetricsError):
            opex.uv_coefficient(0.0, 2.7e-5, 0.0, -0.9, None, 0.0)

    def test_the_uv_steam_price_is_its_formula(self, cs4):
        # identity on the shipped MP Steam row at X = 1 kg/s, CEPCI 800.2, fuel 3.72
        row = cs4["utilities"]["MP Steam"]
        constants = {
            k: row[k] for k in ("a0", "a1", "ax", "at", "b0", "b1", "by", "bt")
        }
        price = opex.uv_price(
            constants, x=1.0, y=10.0, t_k=None, cepci=800.2, fuel_price=3.72
        )
        assert price == pytest.approx(
            2.7e-5 * 800.2 + 0.0034 * 10**0.05 * 3.72, rel=1e-12
        )

    def test_the_uv_cooling_water_price_is_its_formula(self, cs4):
        row = cs4["utilities"]["Cooling Water"]
        constants = {
            k: row[k] for k in ("a0", "a1", "ax", "at", "b0", "b1", "by", "bt")
        }
        price = opex.uv_price(
            constants, x=0.5, y=None, t_k=None, cepci=800.2, fuel_price=3.72
        )
        assert price == pytest.approx(
            (1e-4 + 3e-5 / 0.5) * 800.2 + 0.003 * 3.72, rel=1e-12
        )

    def test_the_uv_refrigeration_price_takes_t_in_kelvin(self, cs4):
        row = cs4["utilities"]["Refrigeration"]
        constants = {
            k: row[k] for k in ("a0", "a1", "ax", "at", "b0", "b1", "by", "bt")
        }
        t = -20.0 + opex.KELVIN_OFFSET
        price = opex.uv_price(
            constants, x=100.0, y=None, t_k=t, cepci=800.2, fuel_price=3.72
        )
        expected = 0.6 * 100.0**-0.9 * t**-3 * 800.2 + 1.1e6 * t**-5 * 3.72  # identity
        assert price == pytest.approx(expected, rel=1e-12)

    @pytest.mark.parametrize("kernel", [opex.stream_mass_kg_h, opex.credit_GJ_h])
    def test_physically_signed_component_flows_are_refused_by_the_kernels(self, kernel):
        with pytest.raises(MetricsError, match="component flow Methane is negative"):
            kernel(
                {"Hydrogen": 10, "Methane": -1}, {"Hydrogen": 2.016, "Methane": 16.043}
            )

    def test_a_stream_mass_needs_every_molecular_weight(self):
        with pytest.raises(MetricsError, match="molecular weight"):
            opex.stream_mass_kg_h({"Water": 1.0}, MW)


class TestShippedWorkbook:
    def test_opex_is_none_and_every_gap_is_named(self, cs4, oracle):
        for material in ("toluene", "hydrogen"):
            cs4["prices"].pop(material, None)
        for level in ("LP Steam", "MP Steam", "HP Steam"):
            cs4["utilities"][level].pop(opex.STEAM_LATENT_HEAT, None)
        for prop in (opex.CW_HEAT_CAPACITY, opex.CW_DENSITY):
            cs4["utilities"]["Cooling Water"].pop(prop, None)
        rows = opex.read_rows(cs4, USED, ["toluene", "hydrogen"])
        assert set(rows.missing) == {
            "prices.toluene (C1.1)",
            "prices.hydrogen (C1.1)",
            f"utilities.Cooling Water.{opex.CW_DENSITY} (H1)",
            f"utilities.Cooling Water.{opex.CW_HEAT_CAPACITY} (H1)",
            f"utilities.HP Steam.{opex.STEAM_LATENT_HEAT} (H1)",
            f"utilities.LP Steam.{opex.STEAM_LATENT_HEAT} (H1)",
            f"utilities.MP Steam.{opex.STEAM_LATENT_HEAT} (H1)",
        }
        r = opex.compute(
            rows,
            _loads(oracle),
            feeds=_feeds(oracle),
            credited=None,
            molecular_weights=MW,
        )
        assert r.opex_MUSD_y is None
        assert opex.MISSING_CREDITED_STREAMS in r.missing
        costs = r.utility_cost_by_unit_MUSD_y
        assert set(costs) == set(CS4_STREAMS)
        for key in ("E-101", "E-102", "E-103", "E-105", "T-101/cond", "T-101/reb"):
            assert costs[key] is None
        assert r.prices_used == ("prices.natural_gas", "utilities.Electricity")

    def test_shipped_rates_price_fired_heat_and_an_explicit_unity_drive(
        self, cs4, oracle
    ):
        rows = opex.read_rows(cs4, USED, [])
        r = opex.compute(
            rows, _loads(oracle), feeds=[], credited=[], molecular_weights=MW
        )
        d = oracle["duties_kW"]
        fired = d["Q-H-101"] * 0.0036 / 0.85 / 0.9025 * 3.72 * 8000 / 1e6  # identity
        assert r.utility_cost_by_unit_MUSD_y["H-101"] == pytest.approx(fired, rel=1e-12)
        power = d["Q-P-101AB"] * 0.0813 * 8000 / 1e6  # identity, drive efficiency 1.0
        assert r.utility_cost_by_unit_MUSD_y["P-101A/B"] == pytest.approx(
            power, rel=1e-12
        )
        assert "drive efficiency of P-101A/B" not in r.missing

    def test_two_electric_drives_use_their_own_efficiencies(self, cs4):
        rows = opex.read_rows(cs4, ["Electricity"], [])
        loads = [
            Load("pump", "Electricity", -86, 0.86),
            Load("compressor", "Electricity", 90, 0.90),
        ]
        result = opex.compute(rows, loads, feeds=[], credited=[], molecular_weights={})
        one_drive = 100 * rows.electricity_price * rows.hours / 1e6
        assert result.utility_cost_by_unit_MUSD_y == pytest.approx(
            {"pump": one_drive, "compressor": one_drive}
        )
        assert result.opex_MUSD_y == pytest.approx(2 * one_drive)
        assert result.flags["pump"] == (metrics.FLAG_DUTY_SIGN,)
        assert result.prices_used == ("utilities.Electricity",)

    @pytest.mark.parametrize("shaft_kW", [0, 86])
    def test_a_missing_drive_leaves_independent_costs_available(self, cs4, shaft_kW):
        rows = opex.read_rows(cs4, ["Electricity", "Fired Heat"], [])
        loads = [
            Load("missing", "Electricity", shaft_kW),
            Load("known", "Electricity", 90, 0.90),
            Load("H", "Fired Heat", 1000),
        ]
        result = opex.compute(rows, loads, feeds=[], credited=[], molecular_weights={})
        assert result.utility_cost_by_unit_MUSD_y["missing"] is None
        assert result.utility_cost_by_unit_MUSD_y["known"] == pytest.approx(
            100 * rows.electricity_price * rows.hours / 1e6
        )
        assert result.utility_cost_by_unit_MUSD_y["H"] > 0
        assert result.opex_MUSD_y is None
        assert result.missing == ("drive efficiency of missing",)


class TestWithTheProposedRows:
    def test_opex_is_utilities_plus_materials_minus_credits(self, cs4_workbook, oracle):
        data = _with_h1_h2(_with_prices(cs4_workbook))
        rows = opex.read_rows(
            data, USED, ["toluene", "hydrogen"], credit_components=COMPONENTS
        )
        assert rows.missing == ()
        r = opex.compute(
            rows,
            _loads(oracle),
            feeds=_feeds(oracle),
            credited=_credited(oracle),
            molecular_weights=MW,
        )
        utilities = math.fsum(r.utility_cost_by_unit_MUSD_y.values())
        materials = math.fsum(r.raw_material_cost_MUSD_y.values())
        credits = math.fsum(r.credit_MUSD_y.values())
        assert r.opex_MUSD_y == pytest.approx(
            utilities + materials - credits, rel=1e-12
        )
        assert r.prices_used == (
            "prices.hydrogen",
            "prices.natural_gas",
            "prices.toluene",
            "utilities.Electricity",
        )
        assert opex.FLAG_UV_FUEL_BASIS in r.flags["opex_MUSD_y"]

    def test_the_hydrogen_feed_is_priced_on_its_whole_mass(self, cs4_workbook, oracle):
        data = _with_h1_h2(_with_prices(cs4_workbook))
        rows = opex.read_rows(
            data, USED, ["toluene", "hydrogen"], credit_components=COMPONENTS
        )
        r = opex.compute(
            rows, [], feeds=_feeds(oracle), credited=[], molecular_weights=MW
        )
        h = oracle["streams"]["Hydrogen"]["flows_kgmole_h"]
        mass = sum(h[c] * MW[c] for c in h)  # H2 and CH4 together (point 10)
        assert r.raw_material_cost_MUSD_y["S3"] == pytest.approx(
            mass / 1000 * 2000 * 8000 / 1e6, rel=1e-12
        )
        assert opex.FEED_PRICE_BASIS == "whole_stream_mass"

    def test_hydrogen_feed_cost_does_not_read_the_transaction_label(self, cs4, oracle):
        class PriceRow(dict):
            def get(self, key, default=None):
                assert key != "basis", "the transaction-basis cell is provenance only"
                return super().get(key, default)

            def __getitem__(self, key):
                assert key != "basis", "the transaction-basis cell is provenance only"
                return super().__getitem__(key)

        cs4["prices"]["hydrogen"] = PriceRow(
            role="raw_material",
            value=973.5,
            unit="USD/t",
            basis="spot",
            source_year=2008,
        )
        rows = opex.read_rows(cs4, [], ["hydrogen"])
        feed = _feeds(oracle)[1]
        result = opex.compute(rows, [], feeds=[feed], credited=[], molecular_weights=MW)
        mass = sum(v * MW[c] for c, v in feed.component_flows_kgmole_h.items())
        assert result.raw_material_cost_MUSD_y["S3"] == pytest.approx(
            973.5 * (mass / 1000) * rows.hours / 1e6
        )

    def test_the_toluene_cost_is_turtons_example_8_8(self, cs4_workbook):
        # Example 8.8, p. 266: 10,000 kg/h at 1.033 USD/kg over 24 x 365 x 0.95 h is
        # $85,967,000/y. A copy holds toluene at 1033 USD/t and Turton's hours.
        with WorkbookEditor(cs4_workbook) as wb:
            _set_test_price(
                wb,
                {
                    "material": "toluene",
                    "role": "raw_material",
                    "value": 1033,
                    "unit": "USD/t",
                    "basis": "annual average",
                    "source_year": 2008,
                    "region": "US",
                    "source": "Turton 4th ed., Table 8.4 as used in Example 8.8 (p. 266)",
                },
            )
            wb.set("run", "operating_hours", TURTON_HOURS)
        data = load_settings(cs4_workbook, now=FIXED_NOW).data
        rows = opex.read_rows(data, [], ["toluene"])
        feed = opex.Feed("S1", "toluene", {"Toluene": 10_000 / MW["Toluene"]})
        r = opex.compute(rows, [], feeds=[feed], credited=[], molecular_weights=MW)
        assert r.raw_material_cost_MUSD_y["S1"] * 1e6 == pytest.approx(
            85_967_000, abs=1_000
        )

    def test_the_credit_is_the_streams_heating_value_at_the_fuel_price(
        self, cs4_workbook, oracle
    ):
        data = _with_h1_h2(_with_prices(cs4_workbook))
        rows = opex.read_rows(data, USED, [], credit_components=COMPONENTS)
        r = opex.compute(
            rows, [], feeds=[], credited=_credited(oracle), molecular_weights=MW
        )
        flows = oracle["streams"]["S16"]["flows_kgmole_h"]
        hhv = {
            "Hydrogen": 285.830,
            "Methane": 890.7,
            "Benzene": 3300.9,
            "Toluene": 3957.0,
        }
        gj_h = sum(flows[c] * hhv[c] for c in flows) / 1000  # identity
        assert r.credit_MUSD_y["S16"] == pytest.approx(
            gj_h * 3.72 * 8000 / 1e6, rel=1e-12
        )

    def test_heating_values_off_the_fuel_price_basis_are_a_gap(
        self, cs4_workbook, oracle
    ):
        data = _with_h1_h2(_with_prices(cs4_workbook))
        for cell in data[opex.HEATING_VALUE_SECTION].values():
            cell["basis"] = "NCV"
        rows = opex.read_rows(
            data, USED, ["toluene", "hydrogen"], credit_components=COMPONENTS
        )
        r = opex.compute(
            rows,
            _loads(oracle),
            feeds=_feeds(oracle),
            credited=_credited(oracle),
            molecular_weights=MW,
        )
        assert r.credit_MUSD_y["S16"] is None and r.opex_MUSD_y is None
        assert any("fuel price's basis" in m for m in r.missing)

    def test_no_named_credited_streams_leave_opex_none(self, cs4_workbook, oracle):
        data = _with_h1_h2(_with_prices(cs4_workbook))
        rows = opex.read_rows(
            data, USED, ["toluene", "hydrogen"], credit_components=COMPONENTS
        )
        r = opex.compute(
            rows,
            _loads(oracle),
            feeds=_feeds(oracle),
            credited=None,
            molecular_weights=MW,
        )
        assert r.opex_MUSD_y is None
        assert r.missing == (opex.MISSING_CREDITED_STREAMS,)

    def test_uv_water_price_with_unused_pressure_reports_its_fuel_basis(self, cs4):
        data = _with_h1_h2(cs4)
        row = data["utilities"]["Cooling Water"]
        row.update(b1=0, by=1, pressure_barg=None)
        data["prices"]["natural_gas"]["heating_value"] = "NCV"
        rows = opex.read_rows(data, ["Cooling Water"], [])
        assert rows.missing == ()
        result = opex.compute(
            rows,
            [Load("E-102", "Cooling Water", 1000)],
            feeds=[],
            credited=[],
            molecular_weights={},
        )
        flow = 1000 * 3600 / (row[opex.CW_HEAT_CAPACITY] * 10 * row[opex.CW_DENSITY])
        price = (row["a0"] + row["a1"] / (flow / 3600)) * rows.cepci + row[
            "b0"
        ] * rows.fuel_price
        assert result.opex_MUSD_y == pytest.approx(flow * price * rows.hours / 1e6)
        assert result.prices_used == ("prices.natural_gas",)
        assert any("as stored (NCV)" in flag for flag in result.flags["opex_MUSD_y"])
        assert opex.FLAG_UV_FUEL_BASIS not in result.flags["opex_MUSD_y"]

    @pytest.mark.parametrize(
        ("axis", "constants"),
        [
            ("pressure_barg", {"b1": 1.0, "by": 1.0}),
            ("supply_T_C", {"a1": 1.0, "at": 1.0}),
            ("supply_T_C", {"b1": 1.0, "bt": 1.0}),
        ],
    )
    def test_only_the_steam_price_using_a_missing_axis_is_unavailable(
        self, cs4, axis, constants
    ):
        data = _with_h1_h2(cs4)
        data["utilities"]["HP Steam"].update({axis: None}, **constants)
        rows = opex.read_rows(data, ["HP Steam", "MP Steam"], [])
        assert rows.missing == (f"utilities.HP Steam.{axis}",)
        loads = [Load("HP", "HP Steam", 1699.3), Load("MP", "MP Steam", 2000.3)]
        result = opex.compute(rows, loads, feeds=[], credited=[], molecular_weights={})
        assert result.opex_MUSD_y is None
        assert result.utility_cost_by_unit_MUSD_y["HP"] is None
        mp_price = opex.uv_price(
            rows.uv["MP Steam"].constants,
            x=2,
            y=10,
            t_k=None,
            cepci=rows.cepci,
            fuel_price=rows.fuel_price,
        )
        assert result.utility_cost_by_unit_MUSD_y["MP"] == pytest.approx(
            3600 * mp_price * rows.hours / 1e6
        )

    def test_fired_price_on_the_efficiency_basis_requires_no_conversion(self, cs4):
        cs4["prices"]["natural_gas"]["heating_value"] = "NCV"
        cs4["emissions"]["natural_gas_combustion"]["ncv_over_gcv"] = None
        rows = opex.read_rows(cs4, ["Fired Heat"], [])
        result = opex.compute(
            rows,
            [Load("H-101", "Fired Heat", 1000)],
            feeds=[],
            credited=[],
            molecular_weights={},
        )
        assert result.opex_MUSD_y == pytest.approx(
            3.6 / 0.85 * rows.fuel_price * rows.hours / 1e6
        )

    @pytest.mark.parametrize("negative", [-1.0, -1e-12])
    def test_a_negative_component_invalidates_only_its_stream_and_total(
        self, cs4_workbook, negative
    ):
        data = _with_h1_h2(_with_prices(cs4_workbook))
        rows = opex.read_rows(
            data, ["Fired Heat"], ["hydrogen"], credit_components=["Methane"]
        )
        result = opex.compute(
            rows,
            [Load("H-101", "Fired Heat", 1000)],
            feeds=[
                opex.Feed("S1", "hydrogen", {"Hydrogen": 10, "Methane": negative}),
                opex.Feed("S2", "hydrogen", {"Hydrogen": 10, "Methane": 0}),
            ],
            credited=[
                opex.Credited("S3", {"Methane": negative}),
                opex.Credited("S4", {"Methane": 0}),
                opex.Credited("S5", {"Methane": 1}),
            ],
            molecular_weights=MW,
        )
        assert result.opex_MUSD_y is None
        assert result.raw_material_cost_MUSD_y["S1"] is None
        assert result.raw_material_cost_MUSD_y["S2"] == pytest.approx(
            10
            * MW["Hydrogen"]
            / 1000
            * rows.material_prices["hydrogen"]
            * rows.hours
            / 1e6
        )
        assert result.credit_MUSD_y["S3"] is None
        assert result.credit_MUSD_y["S4"] == 0
        assert result.credit_MUSD_y["S5"] == pytest.approx(
            0.8907 * rows.fuel_price * rows.hours / 1e6
        )
        assert result.utility_cost_by_unit_MUSD_y["H-101"] > 0
        assert result.missing == ()
        for stream in ("S1", "S3"):
            assert any(
                f"{stream}/Methane" in f and f"{negative!r} kgmole/h" in f
                for f in result.flags["opex_MUSD_y"]
            )

    @pytest.mark.parametrize("kind", ["feed", "credit"])
    def test_nonfinite_reads_are_refused_even_with_a_negative_and_no_price_or_heating_value(
        self, cs4, kind
    ):
        flows = {"Hydrogen": -1, "Methane": float("nan")}
        cs4["prices"].pop("hydrogen", None)
        cs4.pop(opex.HEATING_VALUE_SECTION, None)
        rows = opex.read_rows(
            cs4, [], ["hydrogen"], credit_components=["Hydrogen", "Methane"]
        )
        feeds = [opex.Feed("S", "hydrogen", flows)] if kind == "feed" else []
        credits = [opex.Credited("S", flows)] if kind == "credit" else []
        with pytest.raises(MetricsError, match="component flow S/Methane.*finite"):
            opex.compute(rows, [], feeds=feeds, credited=credits, molecular_weights=MW)

    @pytest.mark.parametrize(("a1_active", "ax"), [(False, 1), (True, 0), (True, 1)])
    @pytest.mark.parametrize("mp_duty", [None, 0.0])
    def test_unknown_steam_capacity_only_blocks_a_price_that_uses_it(
        self, cs4, a1_active, ax, mp_duty
    ):
        data = _with_h1_h2(cs4)
        cepci = data["economics"]["cepci_target"]["value"]
        hp = data["utilities"]["HP Steam"]
        # The HP tariff is 1 USD/kg when constant, or X USD/kg when it uses X.
        hp.update(
            a0=0 if a1_active else 1 / cepci,
            a1=1 / cepci if a1_active else 0,
            ax=ax,
            at=0,
            b0=0,
            b1=0,
            by=0,
            bt=0,
            x_min=2,
            latent_heat_kJ_kg=2000,
        )
        rows = opex.read_rows(data, ["HP Steam", "MP Steam"], [])
        result = opex.compute(
            rows,
            [Load("HP", "HP Steam", 2000), Load("MP", "MP Steam", mp_duty)],
            feeds=[],
            credited=[],
            molecular_weights={},
        )
        hp_cost = result.utility_cost_by_unit_MUSD_y["HP"]
        if mp_duty is None and a1_active and ax != 0:
            assert hp_cost is None
        else:
            # 2000 kW / 2000 kJ/kg = 1 kg/s; 8000 h/y at 1 USD/kg.
            assert hp_cost == pytest.approx(28.8)
        range_flags = [
            f
            for f in result.flags.get("opex_MUSD_y", ())
            if f.startswith(f"{opex.FLAG_X_BELOW}: HP Steam")
        ]
        if mp_duty is None:
            assert result.utility_cost_by_unit_MUSD_y["MP"] is None
            assert result.opex_MUSD_y is None
            assert "raw:MP" in result.missing
            assert range_flags == []
        else:
            assert result.utility_cost_by_unit_MUSD_y["MP"] == 0
            assert result.opex_MUSD_y == pytest.approx(28.8)
            assert len(range_flags) == 1

    def test_one_steam_capacity_serves_the_three_levels(self, cs4_workbook, oracle):
        data = _with_h1_h2(_with_prices(cs4_workbook))
        rows = opex.read_rows(data, USED, [])
        r = opex.compute(
            rows, _loads(oracle), feeds=[], credited=[], molecular_weights=MW
        )
        d = oracle["duties_kW"]
        x = (
            d["Q-E-101"] / 1699.3 + d["Q-Reboiler"] / 2000.3 + d["Q-E-103"] / 2085.4
        )  # kg/s
        hp = data["utilities"]["HP Steam"]
        constants = {k: hp[k] for k in ("a0", "a1", "ax", "at", "b0", "b1", "by", "bt")}
        price = opex.uv_price(
            constants, x=x, y=41.0, t_k=None, cepci=800.2, fuel_price=3.72
        )
        e101 = price * d["Q-E-101"] * 3600 / 1699.3 * 8000 / 1e6  # identity
        assert r.utility_cost_by_unit_MUSD_y["E-101"] == pytest.approx(e101, rel=1e-12)

    def test_a_capacity_above_its_range_is_computed_and_flagged(
        self, cs4_workbook, oracle
    ):
        data = _with_h1_h2(_with_prices(cs4_workbook))
        rows = opex.read_rows(data, USED, [])
        r = opex.compute(
            rows, _loads(oracle, 100.0), feeds=[], credited=[], molecular_weights=MW
        )
        texts = r.flags["opex_MUSD_y"]
        assert any(t.startswith(f"{opex.FLAG_X_ABOVE}: Cooling Water") for t in texts)
        assert any(t.startswith(f"{opex.FLAG_X_ABOVE}: HP Steam") for t in texts)
        assert r.utility_cost_by_unit_MUSD_y["E-102"] is not None

    def test_a_capacity_below_its_range_is_flagged(self, cs4_workbook):
        data = _with_h1_h2(_with_prices(cs4_workbook))
        rows = opex.read_rows(data, ["LP Steam"], [])
        r = opex.compute(
            rows,
            [Load("E-103", "LP Steam", 10.0)],
            feeds=[],
            credited=[],
            molecular_weights=MW,
        )
        assert any(
            t.startswith(f"{opex.FLAG_X_BELOW}: LP Steam")
            for t in r.flags["opex_MUSD_y"]
        )

    def test_a_zero_load_costs_nothing(self, cs4_workbook):
        data = _with_h1_h2(_with_prices(cs4_workbook))
        rows = opex.read_rows(data, ["LP Steam"], [])
        r = opex.compute(
            rows,
            [Load("E-103", "LP Steam", 0.0)],
            feeds=[],
            credited=[],
            molecular_weights=MW,
        )
        assert r.utility_cost_by_unit_MUSD_y["E-103"] == 0.0
        assert r.prices_used == ()

    def test_a_negative_duty_is_costed_at_its_magnitude_and_flagged(
        self, cs4_workbook, oracle
    ):
        data = _with_h1_h2(_with_prices(cs4_workbook))
        rows = opex.read_rows(data, USED, [])
        loads = _loads(oracle)
        flipped = [
            Load(x.key, x.utility, -x.kW) if x.key == "H-101" else x for x in loads
        ]
        a = opex.compute(rows, loads, feeds=[], credited=[], molecular_weights=MW)
        b = opex.compute(rows, flipped, feeds=[], credited=[], molecular_weights=MW)
        assert (
            b.utility_cost_by_unit_MUSD_y["H-101"]
            == a.utility_cost_by_unit_MUSD_y["H-101"]
        )
        assert b.flags["H-101"] == (metrics.FLAG_DUTY_SIGN,)


class TestRefusals:
    def test_a_market_row_in_another_unit_is_refused(self, cs4):
        bad = copy.deepcopy(cs4)
        bad["utilities"]["Electricity"]["unit"] = "USD/MWh"
        with pytest.raises(MetricsError, match="USD/kWh"):
            opex.read_rows(bad, ["Electricity"], [])

    def test_a_uv_row_in_another_unit_is_refused(self, cs4):
        bad = copy.deepcopy(cs4)
        bad["utilities"]["HP Steam"]["unit"] = "USD/t"
        with pytest.raises(MetricsError, match="USD/kg"):
            opex.read_rows(bad, ["HP Steam"], [])

    def test_a_material_priced_per_gj_is_refused(self, cs4):
        with pytest.raises(MetricsError, match="USD/t"):
            opex.read_rows(cs4, [], ["natural_gas"])

    def test_a_non_finite_cell_is_refused(self, cs4):
        bad = copy.deepcopy(cs4)
        bad["utilities"]["Fired Heat"]["efficiency"] = float("nan")
        with pytest.raises(MetricsError):
            opex.read_rows(bad, ["Fired Heat"], [])

    def test_a_missing_raw_read_leaves_its_cost_none(self, cs4):
        rows = opex.read_rows(cs4, ["Fired Heat"], [])
        r = opex.compute(
            rows,
            [Load("H-101", "Fired Heat", None)],
            feeds=[],
            credited=[],
            molecular_weights=MW,
        )
        assert r.utility_cost_by_unit_MUSD_y["H-101"] is None and r.opex_MUSD_y is None
        assert "raw:H-101" in r.missing


def test_the_named_defaults():
    assert opex.KELVIN_OFFSET == 273.15
    assert opex.UV_FUEL_PRICE_AS_STORED is True
    assert (opex.STEAM_LATENT_HEAT, opex.CW_HEAT_CAPACITY, opex.CW_DENSITY) == (
        "latent_heat_kJ_kg",
        "heat_capacity_kJ_kgK",
        "density_kg_m3",
    )
    assert opex.UV_PRICE_UNITS == {
        "steam": "USD/kg",
        "cooling_water": "USD/m3",
        "refrigeration": "USD/kJ",
    }
