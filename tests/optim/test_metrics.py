"""E2's settled arithmetic (plan section 7.3; schemas sections 7, 8 and 10).

Every number comes from the plan, the schemas, the shipped workbook, the facts
file, an existing test or the orchestrator's answer
(``orch_decisions_g_metrics.md``); an arithmetic identity is labelled as such,
and a size taken from a row's own range is read from the row. The book numbers
are session G's reading of Turton et al., 4th ed. (2012), on 2026-11-28, checked
by its reviewer against the extracted text, with the physical page of
``docs/optimization/Turton's Fourth Edition.pdf``; the orchestrator adopted
them as test data (points 5 and 6) without opening the book.
"""

from __future__ import annotations

import ast
import copy
import math
import shutil
import sys
from pathlib import Path

import pytest

from sketch2sim.optim import economics, metrics
from sketch2sim.optim.economics import crf
from sketch2sim.optim.metrics import CostItem, MetricsError
from sketch2sim.optim.settings import load_settings, settings_sha256
from sketch2sim.optim.settings.catalogue import KEYS

from .conftest import FIXED_NOW, WorkbookEditor

# The shipped row "Pressure vessels: Vertical" (Turton's Table A.1, 4th ed.;
# facts file section 17.2: "All 94 rows ... equal the 4th edition's Table A.1");
# Example 7.13 uses the same constants (PDF p. 232).
VERTICAL_VESSEL_K = (3.4974, 0.4485, 0.1074)

FLOATING_HEAD = "Heat exchangers: Floating head"
VERTICAL = "Pressure vessels: Vertical"
HORIZONTAL = "Pressure vessels: Horizontal"
TOWER = "Towers: Tray and packed"
PUMP = "Pumps: Centrifugal"
SIEVE_TRAYS = "Trays: Sieve"

# Table A.4 for a floating-head exchanger, B1 1.63 and B2 1.66, with F_M = 1 for
# carbon steel shell and tubes (Table A.3, identification number 1): Example
# 7.10, PDF p. 220, whose exchanger has 100 m2.
FLOATING_HEAD_A4 = {"B1": 1.63, "B2": 1.66, "F_M": 1.0}
EXAMPLE_7_10_AREA_M2 = 100.0
# Table A.4 for a vertical vessel, B1 2.25 and B2 1.82, with F_M = 3.11 for
# stainless steel (Figure A.18): Example 7.13, PDF p. 232, whose tower holds
# 212.1 m3 and has F_P = 6.47 by Eq. 7.10 (Appendix A's Eq. A.2).
VERTICAL_A4_STAINLESS = {"B1": 2.25, "B2": 1.82, "F_M": 3.11}
EXAMPLE_7_13_VOLUME_M3 = 212.1
EXAMPLE_7_13_F_P = 6.47
# Identity constants (not the book's): B1 = 1, B2 = 0 make C_BM = C°BM = Cp0.
IDENTITY_A4 = {"B1": 1.0, "B2": 0.0, "F_M": 1.0}
# Table A.2 for a shell-and-tube exchanger, both sides at pressure (5 < P < 140
# barg): Example 7.11, PDF p. 224.
EXAMPLE_7_11_C = (0.03881, -0.11272, 0.08183)
# P-101's power in kW (facts file section 13, row "the oracle").
P101_KW = 14.1

# The keys of the ledger row's `derived` block (schemas section 7's example).
LEDGER_DERIVED_KEYS = [
    "capex_grassroots_MUSD",
    "capex_annualized_MUSD_y",
    "capex_straight_line_MUSD_y",
    "tac_MUSD_y",
    "tac_USD_t",
    "annualization",
]
LEDGER_ANNUALIZATION_KEYS = [
    "interest_rate",
    "n_life",
    "crf",
    "n_dep",
    "salvage_MUSD",
    "cost_year",
    "price_years",
    "mixed_basis",
    "settings_sha256",
]


def _load(path: Path) -> dict:
    return load_settings(path, now=FIXED_NOW).data


def _edit(path: Path, rows: dict | None = None, long: dict | None = None) -> dict:
    """Edit a copy of the template in tmp_path (correlation cells, long rows); load it."""
    with WorkbookEditor(path) as wb:
        for equipment_class, cells in (rows or {}).items():
            for column, value in cells.items():
                wb.set_wide(
                    "tbl_correlations",
                    {"equipment_class": equipment_class},
                    column,
                    value,
                )
        for (sheet, key), value in (long or {}).items():
            wb.set(sheet, key, value)
    return _load(path)


def _at_s_min(data: dict, equipment_class: str) -> tuple[float, str]:
    """A size inside the row's range: its own s_min, in its own unit."""
    row = metrics.correlation_row(data, equipment_class)
    return row["s_min"], row["size_unit"]


@pytest.fixture
def cs4(cs4_workbook: Path) -> dict:
    """``load_settings(cs4_workbook).data``: the shipped template filled for cs4."""
    return _load(cs4_workbook)


# ---------------------------------------------------------------------------
# Kernels over plain floats
# ---------------------------------------------------------------------------


class TestPurchasedCostKernel:
    def test_identity_at_unit_size(self):
        # Identity: log10 1 = 0, so Cp0 = 10**K1 whatever K2 and K3 are.
        k1, k2, k3 = VERTICAL_VESSEL_K
        assert metrics._cp0(k1, k2, k3, 1.0) == pytest.approx(10**k1, rel=1e-12)

    def test_identity_at_size_ten(self):
        # Identity: log10 10 = 1, so Cp0 = 10**(K1 + K2 + K3).
        k1, k2, k3 = VERTICAL_VESSEL_K
        assert metrics._cp0(k1, k2, k3, 10.0) == pytest.approx(
            10 ** (k1 + k2 + k3), rel=1e-12
        )

    def test_closed_form(self):
        # Identity: the plan's form, evaluated by hand at S = 100 (log10 S = 2).
        k1, k2, k3 = VERTICAL_VESSEL_K
        assert metrics._cp0(k1, k2, k3, 100.0) == pytest.approx(
            10 ** (k1 + 2 * k2 + 4 * k3), rel=1e-12
        )

    @pytest.mark.parametrize(
        "size", [0.0, -1.0, math.nan, math.inf, True, "10", None], ids=repr
    )
    def test_refuses_a_size_without_a_logarithm(self, size):
        with pytest.raises(MetricsError):
            metrics._cp0(*VERTICAL_VESSEL_K, size)

    def test_refuses_an_overflowing_exponent(self):
        with pytest.raises(MetricsError, match="finite positive"):
            metrics._cp0(sys.float_info.max_10_exp + 1, 0.0, 0.0, 1.0)

    def test_refuses_an_underflowing_exponent(self):
        # Below the subnormal range a power of ten is 0.0: no cost is zero.
        exponent = sys.float_info.min_10_exp - sys.float_info.dig - 5
        with pytest.raises(MetricsError, match="finite positive"):
            metrics._cp0(exponent, 0.0, 0.0, 1.0)

    def test_metrics_error_is_a_value_error(self):
        # Callers that catch ValueError, as economics.py raises it, catch E2 too.
        assert issubclass(MetricsError, ValueError)


class TestPressureFactorKernel:
    """Eq. A.3, built and tested but not wired in (the answer, point 5)."""

    def test_example_7_11(self):
        # Example 7.11, PDF p. 224: at 100 barg, log10 F_P = 0.1407 and F_P = 1.383.
        f_p = metrics._fp_eq_a3(*EXAMPLE_7_11_C, 100.0)
        assert math.log10(f_p) == pytest.approx(0.1407, abs=5e-5)
        assert f_p == pytest.approx(1.383, abs=5e-4)

    def test_identity_at_one_barg(self):
        # Identity: log10 1 = 0, so F_P = 10**C1.
        c1, c2, c3 = EXAMPLE_7_11_C
        assert metrics._fp_eq_a3(c1, c2, c3, 1.0) == pytest.approx(10**c1, rel=1e-12)

    @pytest.mark.parametrize("p_barg", [0.0, -0.5, math.nan, math.inf, True])
    def test_refuses_a_pressure_without_a_logarithm(self, p_barg):
        with pytest.raises(MetricsError):
            metrics._fp_eq_a3(*EXAMPLE_7_11_C, p_barg)


class TestIndexRatio:
    def test_shipped_basis_to_cost_year(self):
        # The workbook: cepci_target 800.2; every correlation row's cepci 397.
        assert metrics._index_ratio(800.2, 397) == pytest.approx(800.2 / 397)

    @pytest.mark.parametrize(("target", "basis"), [(0, 397), (800.2, 0), (-1, 397)])
    def test_refuses_a_non_positive_index(self, target, basis):
        with pytest.raises(MetricsError):
            metrics._index_ratio(target, basis)


class TestBareModuleFactor:
    def test_identity_b1_one_b2_zero_gives_the_purchased_cost(self):
        # Identity: B1 = 1, B2 = 0 make the bare-module cost Cp0 itself.
        assert metrics._bare_module_factor(1.0, 0.0, 3.11, EXAMPLE_7_13_F_P) == 1.0

    def test_base_conditions(self):
        # Identity: B1 + B2 F_M F_P at F_M = F_P = 1 is B1 + B2 (Example 7.10's
        # constants, PDF p. 220: 1.63 + 1.66 = 3.29).
        assert metrics._bare_module_factor(1.63, 1.66, 1.0, 1.0) == pytest.approx(3.29)

    def test_example_7_13(self):
        # Example 7.13, PDF p. 232: 2.25 + 1.82 x 3.11 x 6.47 = 38.87 (F_P = 6.47
        # is the book's Eq. 7.10, Appendix A's Eq. A.2, which E2 does not build).
        assert metrics._bare_module_factor(
            2.25, 1.82, 3.11, EXAMPLE_7_13_F_P
        ) == pytest.approx(38.87, abs=5e-3)

    @pytest.mark.parametrize(("f_m", "f_p"), [(0.0, 1.0), (1.0, 0.0), (math.nan, 1.0)])
    def test_refuses_meaningless_factors(self, f_m, f_p):
        with pytest.raises(MetricsError):
            metrics._bare_module_factor(1.63, 1.66, f_m, f_p)


class TestCapitalSums:
    # The schemas' example (section 7): T-101 1.9 / 1.6 and H-101 2.4 / 2.0 MUSD
    # (bare-module / base bare-module); the workbook's factors 1.18 and 0.50.
    BARE = (1.9, 2.4)
    BASE = (1.6, 2.0)

    def test_total_module_identity(self):
        # Identity over the example's two units, not the example's CapEx (9.8).
        assert metrics._total_module(1.18, self.BARE) == pytest.approx(1.18 * 4.3)

    def test_grassroots_identity(self):
        # Identity: 9.8 + 0.50 x (1.6 + 2.0) = 11.6 (the example's 13.3 implies a
        # base sum of 7.0 that its two-unit breakdown does not show).
        assert metrics._grassroots(9.8, 0.5, self.BASE) == pytest.approx(11.6)

    def test_empty_sums(self):
        assert metrics._total_module(1.18, ()) == 0.0
        assert metrics._grassroots(9.8, 0.5, ()) == 9.8

    def test_refuses_a_non_finite_or_overflowing_sum(self):
        with pytest.raises(MetricsError):
            metrics._total_module(1.18, (1.9, math.nan))
        with pytest.raises(MetricsError):
            metrics._grassroots(9.8, 0.5, (math.inf,))
        with pytest.raises(MetricsError, match="overflows"):
            metrics._total_module(1.18, (sys.float_info.max, sys.float_info.max))


class TestColumnHeightKernel:
    @pytest.mark.parametrize(
        ("trays", "height"),
        [
            (42, 29.47),  # 25 stages at 0.6 (schemas section 7: "29.5 m")
            (60, 40.27),  # identity 0.6 x 60 + 4.27: plan row E2's "about 40 m"
            (70, 46.27),  # identity 0.6 x 70 + 4.27: schemas section 7's 70 trays
        ],
    )
    def test_shipped_sizing_rows(self, trays, height):
        # The workbook's sizing rows: spacing 0.6 m, top 1.27 m, bottom 3 m.
        assert metrics._column_height(0.6, trays, 1.27, 3.0) == pytest.approx(height)

    @pytest.mark.parametrize("trays", [0, -1, 42.0, True])
    def test_refuses_a_tray_count_that_is_not_a_whole_number(self, trays):
        with pytest.raises(MetricsError):
            metrics._column_height(0.6, trays, 1.27, 3.0)

    def test_refuses_a_non_positive_spacing(self):
        with pytest.raises(MetricsError):
            metrics._column_height(0.0, 42, 1.27, 3.0)


class TestAnnualizationKernels:
    # The schemas' example (section 7): CapEx 9.8 MUSD, OpEx 123.1 MUSD/y,
    # i = 0.10, n = 10, salvage 0, 100000 t/y; its derived block, to its rounding.
    CAPEX, OPEX = 9.8, 123.1

    def test_annualized(self):
        assert metrics._annualized(crf(0.10, 10), self.CAPEX) == pytest.approx(
            1.59, abs=5e-3
        )

    def test_straight_line(self):
        assert metrics._straight_line(self.CAPEX, 0.0, 10) == pytest.approx(0.98)

    def test_tac_and_per_tonne(self):
        tac = metrics._tac(crf(0.10, 10), self.CAPEX, self.OPEX)
        assert tac == pytest.approx(124.69, abs=5e-3)
        assert metrics._per_tonne_USD(tac, 100000) == pytest.approx(1247, abs=0.5)

    def test_zero_rate_gives_capex_over_n(self):
        # crf(0, n) = 1 / n (economics.crf's i = 0 branch).
        assert metrics._annualized(crf(0.0, 10), self.CAPEX) == pytest.approx(0.98)

    def test_straight_line_is_crf_at_zero_rate_without_salvage(self):
        # Plan section 9.3: (CapEx - salvage) / n_dep = CRF(0, n_dep) x CapEx at 0.
        assert metrics._straight_line(self.CAPEX, 0.0, 10) == pytest.approx(
            metrics._annualized(crf(0.0, 10), self.CAPEX)
        )

    @pytest.mark.parametrize("n_dep", [0, -10, math.nan])
    def test_refuses_a_meaningless_depreciation_period(self, n_dep):
        with pytest.raises(MetricsError):
            metrics._straight_line(self.CAPEX, 0.0, n_dep)

    def test_refuses_a_non_positive_production(self):
        with pytest.raises(MetricsError):
            metrics._per_tonne_USD(124.69, 0.0)


# ---------------------------------------------------------------------------
# The settings accessor (point 2)
# ---------------------------------------------------------------------------


class TestSettingsAccessor:
    def test_reads_the_shipped_scalars(self, cs4):
        # The workbook's values (brief, "The shipped workbook").
        assert metrics._number(cs4, "economics", "cepci_target") == 800.2
        assert metrics._number(cs4, "economics", "contingency_fee_factor") == 1.18
        assert metrics._number(cs4, "economics", "grassroots_factor") == 0.5
        assert metrics._integer(cs4, "economics", "n_life") == 10
        assert metrics._scalar(cs4, "run", "production_target") == (100000.0, "t/y")

    def test_refuses_a_bare_number(self, cs4):
        data = copy.deepcopy(cs4)
        data["economics"]["cepci_target"] = 800.2  # the example's abbreviation
        with pytest.raises(MetricsError, match="not a setting"):
            metrics.purchased_cost(data, VERTICAL, EXAMPLE_7_13_VOLUME_M3, "m3")

    def test_refuses_a_setting_without_its_unit(self, cs4):
        data = copy.deepcopy(cs4)
        del data["economics"]["cepci_target"]["unit"]
        with pytest.raises(MetricsError, match="not a setting"):
            metrics.purchased_cost(data, VERTICAL, EXAMPLE_7_13_VOLUME_M3, "m3")

    def test_refuses_a_missing_key(self, cs4):
        data = copy.deepcopy(cs4)
        del data["economics"]["cepci_target"]
        with pytest.raises(MetricsError, match="no economics.cepci_target"):
            metrics.purchased_cost(data, VERTICAL, EXAMPLE_7_13_VOLUME_M3, "m3")

    def test_a_blank_required_row_names_c11(self, cs4_workbook):
        data = _edit(cs4_workbook, long={("economics", "cepci_target"): None})
        assert "economics.cepci_target" in data["blank_required"]
        with pytest.raises(MetricsError, match="C1.1"):
            metrics.purchased_cost(data, VERTICAL, EXAMPLE_7_13_VOLUME_M3, "m3")

    def test_another_none_is_missing_or_invalid(self, cs4):
        # A derived crf of None is not a blank row (loader._safe): no C1.1.
        data = copy.deepcopy(cs4)
        data["economics"]["crf"]["value"] = None
        with pytest.raises(MetricsError, match="missing or invalid") as caught:
            metrics.derived_columns(data, **EXAMPLE, prices_used=[])
        assert "C1.1" not in str(caught.value)

    def test_allows_extra_keys_and_null_sources(self, cs4):
        # confidence 0.5: a C1.1 fill's extra key (schemas section 10's toluene).
        data = copy.deepcopy(cs4)
        setting = data["economics"]["cepci_target"]
        setting.update(confidence=0.5, source=None, source_year=None)
        cost = metrics.purchased_cost(data, VERTICAL, EXAMPLE_7_13_VOLUME_M3, "m3")
        assert cost.cepci_target == 800.2

    def test_refuses_a_unit_c0_never_writes(self, cs4):
        data = copy.deepcopy(cs4)
        data["economics"]["salvage_MUSD"]["unit"] = "USD"
        with pytest.raises(MetricsError, match="salvage_MUSD"):
            metrics.derived_columns(data, **EXAMPLE, prices_used=[])

    @pytest.mark.parametrize("settings", [None, [], "settings"], ids=repr)
    def test_refuses_settings_that_are_not_a_dict(self, settings):
        with pytest.raises(MetricsError, match="settings must be the dict"):
            metrics.purchased_cost(settings, VERTICAL, EXAMPLE_7_13_VOLUME_M3, "m3")
        with pytest.raises(MetricsError, match="settings must be the dict"):
            metrics.column_size(settings, n_stages=25, has_condenser_or_reboiler=True)

    def test_e2s_units_are_the_catalogues_and_its_paths_its_row_ids(self, cs4):
        # The units E2 refuses others than are C0's allow-lists, and for every
        # key E2 reads the row id of blank_required is the dotted path.
        by_path = {spec.path: spec for spec in KEYS}
        for path, units in metrics._EXPECTED_UNITS.items():
            if path == ("economics", "crf"):  # derived by loader._derive_economics
                assert cs4["economics"]["crf"]["unit"] in units
                continue
            spec = by_path[path]
            assert spec.units == units, path
            assert spec.row_id == ".".join(path), path


# ---------------------------------------------------------------------------
# Purchased cost: lookup, size, index and the validity flag (points 3, 4, 7)
# ---------------------------------------------------------------------------


class TestPurchasedCost:
    def test_example_7_13_vessel_indexed_to_582(self, cs4_workbook):
        # Example 7.13, PDF p. 232: 212.1 m3 cost 194,240 USD at CEPCI 582, to the
        # example's rounding (the orchestrator's answer, point 6).
        data = _edit(cs4_workbook, long={("economics", "cepci_target"): 582})
        cost = metrics.purchased_cost(data, VERTICAL, EXAMPLE_7_13_VOLUME_M3, "m3")
        assert cost.index_ratio == pytest.approx(582 / 397, rel=1e-12)
        assert cost.cp0_USD == pytest.approx(194240, rel=1e-3)
        assert cost.size_in_range and cost.flags == ()

    def test_shipped_rows_are_indexed_from_397_to_800_2(self, cs4):
        # Identity: Cp0 by the row's own K1 to K3, times 800.2 / 397 (schemas 10).
        row = metrics.correlation_row(cs4, VERTICAL)
        assert (row["cepci"], row["cost_year"]) == (397, 2001)
        lg = math.log10(EXAMPLE_7_13_VOLUME_M3)
        basis = 10 ** (row["K1"] + row["K2"] * lg + row["K3"] * lg**2)
        cost = metrics.purchased_cost(cs4, VERTICAL, EXAMPLE_7_13_VOLUME_M3, "m3")
        assert cost.cp0_basis_USD == pytest.approx(basis, rel=1e-12)
        assert cost.cp0_USD == pytest.approx(basis * 800.2 / 397, rel=1e-12)
        assert (cost.cepci_basis, cost.cepci_target) == (397, 800.2)

    def test_each_row_is_indexed_by_its_own_cepci(self, cs4_workbook):
        # Identity: a row whose own cepci is the target's 800.2 has a ratio of 1,
        # while the other rows keep 800.2 / 397 (schemas section 10: "by its own
        # cepci").
        data = _edit(cs4_workbook, rows={VERTICAL: {"cepci": 800.2}})
        own = metrics.purchased_cost(data, VERTICAL, EXAMPLE_7_13_VOLUME_M3, "m3")
        assert own.index_ratio == 1.0
        assert own.cp0_USD == own.cp0_basis_USD
        other = metrics.purchased_cost(data, TOWER, EXAMPLE_7_13_VOLUME_M3, "m3")
        assert other.index_ratio == pytest.approx(800.2 / 397, rel=1e-12)

    @pytest.mark.parametrize(
        "name",
        [
            "pressure vessels: vertical",
            "Pressure vessels: Vertical ",
            "Pressure vessels:Vertical",
            "Pressure vessels",
        ],
    )
    def test_a_row_is_found_by_an_exact_match_only(self, cs4, name):
        with pytest.raises(MetricsError, match="no correlation row"):
            metrics.purchased_cost(cs4, name, EXAMPLE_7_13_VOLUME_M3, "m3")

    def test_refuses_two_rows_of_one_class(self, cs4):
        data = copy.deepcopy(cs4)
        data["correlations"].append(dict(metrics.correlation_row(cs4, VERTICAL)))
        with pytest.raises(MetricsError, match="2 correlation rows"):
            metrics.purchased_cost(data, VERTICAL, EXAMPLE_7_13_VOLUME_M3, "m3")

    @pytest.mark.parametrize("unit", ["m^3", "M3", " m3", "l", None])
    def test_the_size_unit_must_be_the_rows_own(self, cs4, unit):
        with pytest.raises(MetricsError, match="converts no unit"):
            metrics.purchased_cost(cs4, VERTICAL, EXAMPLE_7_13_VOLUME_M3, unit)

    @pytest.mark.parametrize(
        "size",
        [0.0, -EXAMPLE_7_13_VOLUME_M3, math.nan, math.inf, True, "212.1"],
        ids=repr,
    )
    def test_refuses_a_size_that_is_not_a_positive_number(self, cs4, size):
        with pytest.raises(MetricsError):
            metrics.purchased_cost(cs4, VERTICAL, size, "m3")

    @pytest.mark.parametrize(
        ("where", "flags"),
        [
            ("s_min", ()),  # the bounds are inside (inclusive)
            ("s_max", ()),
            ("just below", (metrics.FLAG_SIZE_BELOW_S_MIN,)),
            ("just above", (metrics.FLAG_SIZE_ABOVE_S_MAX,)),
            ("far below", (metrics.FLAG_SIZE_BELOW_S_MIN,)),
            ("far above", (metrics.FLAG_SIZE_ABOVE_S_MAX,)),
        ],
    )
    def test_out_of_range_is_costed_as_it_is_and_flagged(self, cs4, where, flags):
        # Sizes from the row's own bounds: one ulp outside them, and a tenth of
        # s_min and ten times s_max (identities), where a clamped size would show.
        row = metrics.correlation_row(cs4, VERTICAL)
        size = {
            "s_min": row["s_min"],
            "s_max": row["s_max"],
            "just below": math.nextafter(row["s_min"], 0.0),
            "just above": math.nextafter(row["s_max"], math.inf),
            "far below": row["s_min"] / 10,
            "far above": row["s_max"] * 10,
        }[where]
        cost = metrics.purchased_cost(cs4, VERTICAL, size, "m3")
        assert (cost.s_min, cost.s_max) == (0.3, 520.0)
        assert cost.flags == flags
        assert cost.size_in_range is (not flags)
        # Identity: the correlation at S itself, never at S clamped to the range.
        lg = math.log10(size)
        assert cost.cp0_basis_USD == pytest.approx(
            10 ** (row["K1"] + row["K2"] * lg + row["K3"] * lg**2), rel=1e-12
        )

    def test_every_shipped_row_has_a_purchased_cost_at_both_bounds(self, cs4):
        for row in cs4["correlations"]:
            for size in (row["s_min"], row["s_max"]):
                cost = metrics.purchased_cost(
                    cs4, row["equipment_class"], size, row["size_unit"]
                )
                assert math.isfinite(cost.cp0_USD) and cost.cp0_USD > 0, row
                assert cost.size_in_range


# ---------------------------------------------------------------------------
# Bare-module and base bare-module costs (points 5, 6 and 7)
# ---------------------------------------------------------------------------


class TestItemCost:
    def test_the_eq_a4_classes(self, cs4):
        # The answer's tuple (point 6); it selects 19 of the 94 shipped rows
        # (identity: 13 exchangers, 2 vessels, 3 pumps and 1 tower in the workbook).
        assert metrics.EQ_A4_CLASS_PREFIXES == (
            "Heat exchangers: ",
            "Pressure vessels: ",
            "Pumps: ",
            "Towers: ",
        )
        selected = [
            row["equipment_class"]
            for row in cs4["correlations"]
            if row["equipment_class"].startswith(metrics.EQ_A4_CLASS_PREFIXES)
        ]
        assert len(selected) == 19
        assert metrics.EQ_A2_GAP_CLASSES == (HORIZONTAL, VERTICAL, TOWER)

    def test_floating_head_at_base_conditions(self, cs4_workbook):
        # Example 7.10's constants (PDF p. 220) with blank C1 to C3: F_P = 1, so
        # C_BM = C°BM = (1.63 + 1.66) Cp0 = 3.29 Cp0 (the answer, point 6).
        data = _edit(cs4_workbook, rows={FLOATING_HEAD: FLOATING_HEAD_A4})
        item = metrics.item_cost(
            data, CostItem("E-101", FLOATING_HEAD, EXAMPLE_7_10_AREA_M2, "m2")
        )
        cp0 = item.purchased.cp0_USD
        assert item.bare_module_USD == pytest.approx(3.29 * cp0, rel=1e-12)
        assert item.base_bare_module_USD == pytest.approx(3.29 * cp0, rel=1e-12)
        assert (item.pressure_factor, item.pressure_factor_from) == (1.0, "blank_cells")
        assert (item.b1, item.b2, item.material_factor) == (1.63, 1.66, 1.0)
        assert item.flags == ()
        assert item.as_json() == {
            "bare_module": pytest.approx(3.29 * cp0 / 1e6, rel=1e-12),
            "base_bare_module": pytest.approx(3.29 * cp0 / 1e6, rel=1e-12),
        }

    def test_example_7_13_vessel_in_stainless_steel(self, cs4_workbook):
        # Example 7.13's constants (PDF p. 232) at CEPCI 582: Cp0 = 194,240 USD to
        # the example's rounding; F_P = 1 from the blank cells, not the book's 6.47
        # (Eq. A.2 is not built), so the item carries the gap flag.
        data = _edit(
            cs4_workbook,
            rows={VERTICAL: VERTICAL_A4_STAINLESS},
            long={("economics", "cepci_target"): 582},
        )
        item = metrics.item_cost(
            data, CostItem("R-101", VERTICAL, EXAMPLE_7_13_VOLUME_M3, "m3")
        )
        cp0 = item.purchased.cp0_USD
        assert cp0 == pytest.approx(194240, rel=1e-3)
        # Identities: (2.25 + 1.82 x 3.11 x 1) Cp0 and (2.25 + 1.82) Cp0.
        assert item.bare_module_factor == pytest.approx(2.25 + 1.82 * 3.11)
        assert item.bare_module_USD == pytest.approx((2.25 + 1.82 * 3.11) * cp0)
        assert item.base_bare_module_USD == pytest.approx((2.25 + 1.82) * cp0)
        assert item.pressure_factor == 1.0
        assert item.flags == (metrics.FLAG_PRESSURE_FACTOR_GAP_EQ_A2,)
        assert (item.size, item.s_min, item.s_max) == (212.1, 0.3, 520.0)
        assert item.size_in_range

    @pytest.mark.parametrize("equipment_class", [HORIZONTAL, VERTICAL, TOWER])
    def test_vessels_and_towers_carry_the_eq_a2_gap(
        self, cs4_workbook, equipment_class
    ):
        data = _edit(cs4_workbook, rows={equipment_class: IDENTITY_A4})
        size, unit = _at_s_min(data, equipment_class)
        item = metrics.item_cost(data, CostItem("V", equipment_class, size, unit))
        assert item.flags == (metrics.FLAG_PRESSURE_FACTOR_GAP_EQ_A2,)
        # Identity: B1 = 1, B2 = 0 give Cp0 for both costs.
        assert item.bare_module_USD == pytest.approx(item.purchased.cp0_USD)
        assert item.base_bare_module_USD == pytest.approx(item.purchased.cp0_USD)

    def test_a_pump_has_no_gap_flag(self, cs4_workbook):
        data = _edit(cs4_workbook, rows={PUMP: IDENTITY_A4})
        item = metrics.item_cost(data, CostItem("P-101", PUMP, P101_KW, "kW"))
        assert item.flags == ()
        assert item.pressure_factor_from == "blank_cells"
        assert item.bare_module_USD == pytest.approx(item.purchased.cp0_USD)

    def test_out_of_range_items_are_costed_and_flagged(self, cs4_workbook):
        data = _edit(cs4_workbook, rows={FLOATING_HEAD: FLOATING_HEAD_A4})
        s_min, unit = _at_s_min(data, FLOATING_HEAD)
        size = math.nextafter(s_min, 0.0)
        item = metrics.item_cost(data, CostItem("E-1", FLOATING_HEAD, size, unit))
        assert item.flags == (metrics.FLAG_SIZE_BELOW_S_MIN,)
        assert not item.size_in_range
        assert item.bare_module_USD == pytest.approx(3.29 * item.purchased.cp0_USD)

    def test_every_other_class_gets_no_bare_module_cost(self, cs4):
        others = [
            row
            for row in cs4["correlations"]
            if not row["equipment_class"].startswith(metrics.EQ_A4_CLASS_PREFIXES)
        ]
        assert len(others) == 94 - 19  # identity with the count above
        for row in others:
            name, size, unit = row["equipment_class"], row["s_min"], row["size_unit"]
            with pytest.raises(MetricsError, match="Table A.5") as caught:
                metrics.item_cost(cs4, CostItem("X-1", name, size, unit))
            assert "'X-1'" in str(caught.value)
            # Its purchased cost is still computed.
            assert metrics.purchased_cost(cs4, name, size, unit).cp0_USD > 0

    def test_blank_constants_are_refused_by_name(self, cs4):
        # Every shipped row: B1, B2 and F_M blank (the brief, "The shipped workbook").
        item = CostItem("E-101", FLOATING_HEAD, EXAMPLE_7_10_AREA_M2, "m2")
        with pytest.raises(MetricsError, match="B1, B2, F_M blank"):
            metrics.item_cost(cs4, item)

    def test_blank_b1_and_b2_with_a_material_factor(self, cs4_workbook):
        data = _edit(cs4_workbook, rows={FLOATING_HEAD: {"F_M": 1.0}})
        item = CostItem("E-101", FLOATING_HEAD, EXAMPLE_7_10_AREA_M2, "m2")
        with pytest.raises(MetricsError, match="B1, B2 blank") as caught:
            metrics.item_cost(data, item)
        assert "F_M blank" not in str(caught.value)

    def test_a_blank_material_factor_has_no_default(self, cs4_workbook):
        data = _edit(cs4_workbook, rows={FLOATING_HEAD: {"B1": 1.63, "B2": 1.66}})
        item = CostItem("E-101", FLOATING_HEAD, EXAMPLE_7_10_AREA_M2, "m2")
        with pytest.raises(MetricsError, match="F_M blank") as caught:
            metrics.item_cost(data, item)
        assert "B1" not in str(caught.value).split("F_M blank")[0]

    def test_non_blank_pressure_constants_are_refused(self, cs4_workbook):
        c1, c2, c3 = EXAMPLE_7_11_C
        cells = {**FLOATING_HEAD_A4, "C1": c1, "C2": c2, "C3": c3}
        data = _edit(cs4_workbook, rows={FLOATING_HEAD: cells})
        item = CostItem("E-101", FLOATING_HEAD, EXAMPLE_7_10_AREA_M2, "m2")
        with pytest.raises(MetricsError, match="pressure range"):
            metrics.item_cost(data, item)

    def test_a_factor_that_is_not_positive_is_refused(self, cs4_workbook):
        # Example 7.10's B2 with a mistyped sign: 1.63 - 1.66 < 0 (C0 sets no
        # limits on B1 and B2).
        data = _edit(
            cs4_workbook, rows={FLOATING_HEAD: {**FLOATING_HEAD_A4, "B2": -1.66}}
        )
        item = CostItem("E-101", FLOATING_HEAD, EXAMPLE_7_10_AREA_M2, "m2")
        with pytest.raises(MetricsError, match="must be positive"):
            metrics.item_cost(data, item)

    def test_a_row_without_the_pressure_columns_is_refused(self, cs4):
        data = copy.deepcopy(cs4)
        row = metrics.correlation_row(data, FLOATING_HEAD)
        row.update(FLOATING_HEAD_A4)
        del row["C1"]
        item = CostItem("E-101", FLOATING_HEAD, EXAMPLE_7_10_AREA_M2, "m2")
        with pytest.raises(MetricsError, match="has no column C1"):
            metrics.item_cost(data, item)


class TestCapex:
    @pytest.fixture
    def costed(self, cs4_workbook):
        return _edit(
            cs4_workbook,
            rows={FLOATING_HEAD: FLOATING_HEAD_A4, VERTICAL: VERTICAL_A4_STAINLESS},
        )

    ITEMS = (
        CostItem("E-101", FLOATING_HEAD, EXAMPLE_7_10_AREA_M2, "m2"),
        CostItem("R-101", VERTICAL, EXAMPLE_7_13_VOLUME_M3, "m3"),
    )

    def test_total_module_cost_and_breakdown(self, costed):
        result = metrics.capex(costed, list(self.ITEMS))
        exchanger, vessel = result.item("E-101"), result.item("R-101")
        bare = exchanger.bare_module_USD + vessel.bare_module_USD
        base = exchanger.base_bare_module_USD + vessel.base_bare_module_USD
        # Identities: 1.18 x the sum of the bare-module costs (the workbook's
        # contingency_fee_factor); the base costs summed for the grass-roots cost.
        assert result.total_module_USD == pytest.approx(1.18 * bare, rel=1e-12)
        assert result.base_bare_module_sum_USD == pytest.approx(base, rel=1e-12)
        assert result.capex_MUSD == pytest.approx(1.18 * bare / 1e6, rel=1e-12)
        block = result.as_json()
        assert set(block) == {"capex_MUSD", "capex_by_unit_MUSD"}
        assert block["capex_MUSD"] == result.capex_MUSD
        assert block["capex_by_unit_MUSD"] == {
            "E-101": exchanger.as_json(),
            "R-101": vessel.as_json(),
        }
        for entry in block["capex_by_unit_MUSD"].values():
            assert list(entry) == ["bare_module", "base_bare_module"]

    def test_flags_through_one_accessor(self, costed):
        result = metrics.capex(costed, self.ITEMS)
        assert result.flags() == {
            "E-101": (),
            "R-101": (metrics.FLAG_PRESSURE_FACTOR_GAP_EQ_A2,),
        }

    def test_an_unknown_item_key(self, costed):
        result = metrics.capex(costed, self.ITEMS)
        with pytest.raises(MetricsError, match="no item"):
            result.item("H-101")

    def test_refuses_an_empty_set_of_items(self, costed):
        with pytest.raises(MetricsError, match="no items"):
            metrics.capex(costed, [])

    def test_refuses_a_duplicate_key(self, costed):
        items = [
            self.ITEMS[0],
            CostItem("E-101", VERTICAL, EXAMPLE_7_13_VOLUME_M3, "m3"),
        ]
        with pytest.raises(MetricsError, match="duplicate item keys"):
            metrics.capex(costed, items)

    def test_refuses_a_partial_sum(self, costed):
        size, unit = _at_s_min(costed, SIEVE_TRAYS)
        items = [*self.ITEMS, CostItem("T-101 trays", SIEVE_TRAYS, size, unit)]
        with pytest.raises(MetricsError, match="T-101 trays"):
            metrics.capex(costed, items)

    @pytest.mark.parametrize(
        "items",
        [
            {"E-101": None},
            "E-101",
            None,
            set(ITEMS),
            (item for item in ITEMS),
        ],
        ids=["dict", "str", "None", "set", "generator"],
    )
    def test_refuses_items_that_are_not_a_sequence(self, costed, items):
        with pytest.raises(MetricsError, match="sequence"):
            metrics.capex(costed, items)

    @pytest.mark.parametrize(
        ("item", "match"),
        [
            (("E-101", FLOATING_HEAD, EXAMPLE_7_10_AREA_M2, "m2"), "CostItem"),
            (CostItem("", FLOATING_HEAD, EXAMPLE_7_10_AREA_M2, "m2"), "key"),
            (CostItem(101, FLOATING_HEAD, EXAMPLE_7_10_AREA_M2, "m2"), "key"),
        ],
        ids=["tuple", "empty key", "int key"],
    )
    def test_refuses_an_item_that_is_not_a_keyed_cost_item(self, costed, item, match):
        # On rows that can be costed, so only the item itself is refused.
        with pytest.raises(MetricsError, match=match):
            metrics.item_cost(costed, item)
        with pytest.raises(MetricsError, match=match):
            metrics.capex(costed, [item])


# ---------------------------------------------------------------------------
# The column (point 9)
# ---------------------------------------------------------------------------


class TestColumnSize:
    def test_cs4_t101(self, cs4):
        # 25 stages at 0.6 are 42 trays: 42 x 0.6 + 1.27 + 3 = 29.47 m, not
        # rounded (schemas section 7 prints 29.5).
        column = metrics.column_size(cs4, n_stages=25, has_condenser_or_reboiler=True)
        assert (column.trays, column.efficiency) == (42, 0.6)
        assert column.efficiency_row == "sizing.tray_efficiency_distillation"
        assert column.height_m == pytest.approx(29.47, abs=1e-12)
        assert column.as_json() == {"height_m": column.height_m}

    def test_probe_11_oracle_stages(self, cs4):
        # 42 stages at 0.6 are 70 trays (schemas section 7); identity 0.6 x 70 + 4.27.
        column = metrics.column_size(cs4, n_stages=42, has_condenser_or_reboiler=True)
        assert column.trays == 70
        assert column.height_m == pytest.approx(46.27)

    def test_former_efficiency_gives_about_40_m(self, cs4_workbook):
        # 42 stages at 0.7 are 60 trays, "about 40 m" (plan section 5, row E2);
        # identity 0.6 x 60 + 4.27.
        data = _edit(
            cs4_workbook, long={("sizing", "tray_efficiency_distillation"): 0.7}
        )
        column = metrics.column_size(data, n_stages=42, has_condenser_or_reboiler=True)
        assert column.trays == 60
        assert column.height_m == pytest.approx(40.27)

    def test_a_column_without_condenser_or_reboiler_takes_0_15(self, cs4):
        column = metrics.column_size(cs4, n_stages=25, has_condenser_or_reboiler=False)
        assert column.efficiency == 0.15
        assert column.efficiency_row == "sizing.tray_efficiency_absorption"
        # Identity: economics.real_trays(25, 0.15) trays at the sizing rows.
        assert column.trays == economics.real_trays(25, 0.15)
        assert column.height_m == pytest.approx(0.6 * column.trays + 1.27 + 3.0)

    def test_a_whole_float_stage_count_is_accepted_as_economics_accepts_it(self, cs4):
        column = metrics.column_size(cs4, n_stages=25.0, has_condenser_or_reboiler=True)
        assert (column.n_stages, column.trays) == (25, 42)
        assert type(column.n_stages) is int

    @pytest.mark.parametrize("flag", [1, 0, None, "yes"])
    def test_the_unit_type_must_be_a_bool(self, cs4, flag):
        with pytest.raises(MetricsError, match="True or False"):
            metrics.column_size(cs4, n_stages=25, has_condenser_or_reboiler=flag)

    def test_the_unit_type_has_no_default(self, cs4):
        with pytest.raises(TypeError):
            metrics.column_size(cs4, n_stages=25)

    @pytest.mark.parametrize(
        ("n_stages", "cause"),
        [
            (0, ValueError),
            (-3, ValueError),
            (2.5, ValueError),
            (True, ValueError),
            (None, TypeError),
            ("25", TypeError),
        ],
        ids=repr,
    )
    def test_refuses_a_stage_count_economics_refuses(self, cs4, n_stages, cause):
        with pytest.raises(MetricsError) as caught:
            metrics.column_size(cs4, n_stages=n_stages, has_condenser_or_reboiler=True)
        assert isinstance(caught.value.__cause__, cause)


# ---------------------------------------------------------------------------
# The derived columns (point 10)
# ---------------------------------------------------------------------------

# The schemas' example (section 7): CapEx 9.8 and OpEx 123.1, with the
# example's two base bare-module costs 1.6 and 2.0 MUSD. Its two bare-module
# costs, 1.9 and 2.4, do not sum to 9.8 / 1.18 (the example shows two of cs4's
# units), so T-101's is set to 9.8 / 1.18 - 2.4 here (identity), for a breakdown
# that sums to the example's CapEx.
EXAMPLE_BREAKDOWN = {
    "T-101": {"bare_module": 9.8 / 1.18 - 2.4, "base_bare_module": 1.6},
    "H-101": {"bare_module": 2.4, "base_bare_module": 2.0},
}
EXAMPLE = {
    "capex_MUSD": 9.8,
    "opex_MUSD_y": 123.1,
    "capex_by_unit_MUSD": EXAMPLE_BREAKDOWN,
}
# Natural gas and electricity are the shipped dated prices (both 2024).
DATED = ["prices.natural_gas", "utilities.Electricity"]


class TestDerivedColumns:
    def test_schemas_example(self, cs4):
        derived = metrics.derived_columns(cs4, **EXAMPLE, prices_used=DATED)
        # The example's derived block, to its rounding (schemas section 7).
        assert derived.capex_annualized_MUSD_y == pytest.approx(1.59, abs=5e-3)
        assert derived.capex_straight_line_MUSD_y == pytest.approx(0.98)
        assert derived.tac_MUSD_y == pytest.approx(124.69, abs=5e-3)
        assert derived.tac_USD_t == pytest.approx(1247, abs=0.5)
        assert derived.crf == pytest.approx(0.16275, abs=5e-6)
        # Identity: 9.8 + 0.50 x (1.6 + 2.0) = 11.6; the example's 13.3 implies
        # a base sum of 7.0 that its breakdown does not show.
        assert derived.capex_grassroots_MUSD == pytest.approx(11.6)
        assert derived.production_t_y == 100000
        block = derived.as_json()
        assert list(block) == LEDGER_DERIVED_KEYS
        assert list(block["annualization"]) == LEDGER_ANNUALIZATION_KEYS[:-1]
        assert block["annualization"] == {
            "interest_rate": 0.1,
            "n_life": 10,
            "crf": crf(0.1, 10),
            "n_dep": 10,
            "salvage_MUSD": 0.0,
            "cost_year": 2024,
            "price_years": [2024],
            "mixed_basis": False,
        }

    def test_a_partial_breakdown_is_refused(self, cs4):
        # The example's own two units: 1.18 x (1.9 + 2.4) is not its CapEx of 9.8.
        breakdown = {
            "T-101": {"bare_module": 1.9, "base_bare_module": 1.6},
            "H-101": {"bare_module": 2.4, "base_bare_module": 2.0},
        }
        with pytest.raises(MetricsError, match="partial breakdown"):
            metrics.derived_columns(
                cs4,
                capex_MUSD=9.8,
                opex_MUSD_y=123.1,
                capex_by_unit_MUSD=breakdown,
                prices_used=DATED,
            )
        assert metrics.CAPEX_SUM_REL_TOL == 1e-12

    def test_the_crf_follows_i_and_n_life_and_the_charge_n_dep(self, cs4_workbook):
        # The workbook's sensitivity pair 3 % / 20 y (schemas section 10: CRF
        # 0.06722) with n_dep 10: the straight-line charge stays 9.8 / 10.
        data = _edit(
            cs4_workbook,
            long={("economics", "interest_rate"): 0.03, ("economics", "n_life"): 20},
        )
        derived = metrics.derived_columns(data, **EXAMPLE, prices_used=DATED)
        assert derived.crf == pytest.approx(0.06722, abs=5e-6)
        assert (derived.n_life, derived.n_dep) == (20, 10)
        assert derived.capex_annualized_MUSD_y == pytest.approx(derived.crf * 9.8)
        assert derived.capex_straight_line_MUSD_y == pytest.approx(0.98)

    def test_salvage_enters_the_straight_line_charge(self, cs4_workbook):
        # Identity: a salvage equal to CapEx gives a charge of 0.
        data = _edit(cs4_workbook, long={("economics", "salvage_MUSD"): 9.8})
        derived = metrics.derived_columns(data, **EXAMPLE, prices_used=DATED)
        assert derived.salvage_MUSD == 9.8
        assert derived.capex_straight_line_MUSD_y == pytest.approx(0.0, abs=1e-12)

    @pytest.mark.parametrize(
        ("hours", "tonnes"),
        [
            (8000, 100000),  # 12500 kg/h x 8000 h/y = 100000 t/y (schemas 7 and 10)
            (1000, 12500),  # identity: X kg/h x 1000 h/y = X t/y
        ],
    )
    def test_a_kg_per_h_target_is_converted_with_the_operating_hours(
        self, cs4_workbook, tmp_path, hours, tonnes
    ):
        path = tmp_path / f"kg_per_h_{hours}.xlsx"
        shutil.copyfile(cs4_workbook, path)
        with WorkbookEditor(path) as wb:
            wb.set("run", "production_target", 12500)
            wb.set("run", "production_target", "kg/h", column="unit")
            wb.set("run", "operating_hours", hours)
        data = _load(path)
        assert metrics.production_t_y(data) == pytest.approx(tonnes)
        derived = metrics.derived_columns(data, **EXAMPLE, prices_used=DATED)
        assert derived.tac_USD_t == pytest.approx(derived.tac_MUSD_y * 1e6 / tonnes)

    def test_any_other_target_unit_is_refused(self, cs4):
        data = copy.deepcopy(cs4)
        data["run"]["production_target"]["unit"] = "t/h"
        with pytest.raises(MetricsError, match="production_target"):
            metrics.production_t_y(data)

    def test_zero_rate_gives_capex_over_n(self, cs4):
        data = copy.deepcopy(cs4)
        data["economics"]["interest_rate"]["value"] = 0.0
        data["economics"]["crf"]["value"] = economics.crf(0.0, 10)
        derived = metrics.derived_columns(data, **EXAMPLE, prices_used=DATED)
        assert derived.capex_annualized_MUSD_y == pytest.approx(9.8 / 10)

    def test_the_stored_crf_must_match_economics_crf(self, cs4):
        assert metrics.CRF_REL_TOL == 1e-12  # the answer, point 2
        data = copy.deepcopy(cs4)
        data["economics"]["crf"]["value"] = 0.16275  # the example's rounding
        with pytest.raises(MetricsError, match="economics.crf"):
            metrics.derived_columns(data, **EXAMPLE, prices_used=DATED)

    @pytest.mark.parametrize(
        ("table", "match", "flag"),
        [
            ("tbl_prices", {"material": "natural_gas"}, "prices.natural_gas"),
            ("tbl_utilities", {"utility": "Electricity"}, "utilities.Electricity"),
        ],
    )
    def test_a_price_dated_outside_the_cost_year_marks_mixed_basis(
        self, cs4_workbook, table, match, flag
    ):
        # Other dated rows may already be flagged in the shipped workbook.
        existing_flags = set(_load(cs4_workbook)["basis_flags"])
        with WorkbookEditor(cs4_workbook) as wb:
            wb.set_wide(table, match, "source_year", 2025)
        data = _load(cs4_workbook)
        assert set(data["basis_flags"]) == existing_flags | {flag}
        derived = metrics.derived_columns(data, **EXAMPLE, prices_used=DATED)
        assert (derived.price_years, derived.mixed_basis) == ((2024, 2025), True)
        other = [p for p in DATED if p != flag]
        unflagged = metrics.derived_columns(data, **EXAMPLE, prices_used=other)
        assert (unflagged.price_years, unflagged.mixed_basis) == ((2024,), False)

    def test_an_empty_list_of_prices(self, cs4):
        derived = metrics.derived_columns(cs4, **EXAMPLE, prices_used=[])
        assert (derived.price_years, derived.mixed_basis) == ((), False)

    @pytest.mark.parametrize(
        ("prices_used", "match"),
        [
            (["prices.missing_material"], "no prices.missing_material"),
            (["utilities.LP Steam"], "price_method"),  # a Ulrich-Vasudevan row
            (["utilities.Fired Heat"], "price_method"),  # priced by the fuel price
            (["economics.cost_year"], "not a dated price"),
            (["natural_gas"], "not a dated price"),
            ("prices.natural_gas", "must be a list"),
            ([2024], "must be a string"),
        ],
        ids=repr,
    )
    def test_refuses_a_path_that_is_not_a_dated_price(self, cs4, prices_used, match):
        with pytest.raises(MetricsError, match=match):
            metrics.derived_columns(cs4, **EXAMPLE, prices_used=prices_used)

    def test_refuses_a_price_without_a_year(self, cs4):
        data = copy.deepcopy(cs4)
        data["prices"]["natural_gas"]["source_year"] = None
        with pytest.raises(MetricsError, match="source_year"):
            metrics.derived_columns(data, **EXAMPLE, prices_used=DATED)

    def test_prices_used_has_no_default(self, cs4):
        with pytest.raises(TypeError):
            metrics.derived_columns(cs4, **EXAMPLE)

    @pytest.mark.parametrize(
        ("breakdown", "match"),
        [
            ({}, "non-empty mapping"),
            ("T-101", "non-empty mapping"),
            ([1.6, 2.0], "non-empty mapping"),
            ({"T-101": {"bare_module": 9.8 / 1.18}}, "must hold"),
            ({"T-101": {"bare_module": math.nan, "base_bare_module": 1.6}}, "finite"),
            (
                {"T-101": {"bare_module": 9.8 / 1.18, "base_bare_module": 0.0}},
                "positive",
            ),
        ],
        ids=["empty", "str", "list", "no base", "nan", "zero base"],
    )
    def test_refuses_a_breakdown_that_cannot_give_the_grassroots_cost(
        self, cs4, breakdown, match
    ):
        with pytest.raises(MetricsError, match=match):
            metrics.derived_columns(
                cs4,
                capex_MUSD=9.8,
                opex_MUSD_y=123.1,
                capex_by_unit_MUSD=breakdown,
                prices_used=DATED,
            )

    def test_a_negative_opex_is_reported(self, cs4):
        # By-product credits can make OpEx negative (plan section 7.3). Identity:
        # an OpEx of -CRF x CapEx gives a TAC of 0.
        opex = -crf(0.1, 10) * 9.8
        derived = metrics.derived_columns(
            cs4,
            capex_MUSD=9.8,
            opex_MUSD_y=opex,
            capex_by_unit_MUSD=EXAMPLE_BREAKDOWN,
            prices_used=DATED,
        )
        assert derived.tac_MUSD_y == pytest.approx(0.0, abs=1e-12)
        assert derived.tac_USD_t == pytest.approx(0.0, abs=1e-6)


class TestLedgerDerived:
    def test_refuses_settings_that_are_not_frozen(self, cs4):
        assert cs4["sha256"] is None  # load_settings leaves it to freeze_settings
        with pytest.raises(MetricsError, match="not frozen"):
            metrics.ledger_derived(cs4, **EXAMPLE, prices_used=DATED)

    def test_adds_the_settings_hash_as_the_last_key(self, cs4):
        data = copy.deepcopy(cs4)
        data["sha256"] = settings_sha256(data)  # in memory; nothing is written
        block = metrics.ledger_derived(data, **EXAMPLE, prices_used=DATED)
        assert list(block) == LEDGER_DERIVED_KEYS
        assert list(block["annualization"]) == LEDGER_ANNUALIZATION_KEYS
        assert block["annualization"]["settings_sha256"] == data["sha256"]
        shared = metrics.derived_columns(data, **EXAMPLE, prices_used=DATED).as_json()
        del block["annualization"]["settings_sha256"]
        assert block == shared


# ---------------------------------------------------------------------------
# What metrics.py imports (the brief, "Yours to write")
# ---------------------------------------------------------------------------


def test_metrics_imports_only_what_the_brief_allows():
    # The brief allows the standard library, numpy and sketch2sim.optim.economics;
    # this list is the modules metrics.py uses now, so a new import is a choice.
    allowed = {
        "__future__",
        "math",
        "numbers",
        "collections.abc",
        "dataclasses",
        "typing",
        "sketch2sim.optim.economics",
    }
    tree = ast.parse(Path(metrics.__file__).read_text(encoding="utf-8"))
    imported = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            imported.update(alias.name for alias in node.names)
        elif isinstance(node, ast.ImportFrom):
            names = [f"{node.module}.{a.name}" for a in node.names]
            if node.module == "sketch2sim.optim":
                imported.update(names)
            else:
                imported.add(node.module)
    assert imported <= allowed, imported - allowed


# ---------------------------------------------------------------------------
# Session K's additions (orch_decisions_k_e2_part2.md): the shared table and
# conversion, the public accessors, and ledger_derived on a null metric
# ---------------------------------------------------------------------------


class TestSessionKAdditions:
    def test_the_family_table_equals_the_catalogue(self):
        from sketch2sim.optim.settings.catalogue import UTILITY_RULES

        assert metrics.UTILITY_FAMILIES == {
            n: r.family for n, r in UTILITY_RULES.items()
        }
        assert metrics.utility_family("MP Steam") == "steam"
        with pytest.raises(MetricsError, match="not a utility row"):
            metrics.utility_family("Hot Oil")

    def test_the_heating_value_conversion(self):
        # identities of the one-basis rule: E_NCV = E_HHV x (NCV/GCV), and back
        assert metrics.convert_heating_value(
            10.0, "HHV", "NCV", 0.9025
        ) == pytest.approx(9.025)
        assert metrics.convert_heating_value(
            9.025, "NCV", "HHV", 0.9025
        ) == pytest.approx(10.0)
        assert metrics.convert_heating_value(10.0, "NCV", "NCV", 0.9025) == 10.0
        for bad in (
            {"from_basis": "LHV"},
            {"ncv_over_gcv": 1.2},
            {"ncv_over_gcv": 0.0},
        ):
            args = {
                "energy": 1.0,
                "from_basis": "HHV",
                "to_basis": "NCV",
                "ncv_over_gcv": 0.9,
                **bad,
            }
            with pytest.raises(MetricsError):
                metrics.convert_heating_value(**args)

    def test_the_public_accessors(self, cs4):
        assert metrics.setting_value(cs4, "economics", "cepci_target") == (800.2, "-")
        assert (
            metrics.setting_number(cs4, "sizing", "primary_energy_factor_electricity")
            == 1.9
        )
        assert metrics.wide_row(cs4, "utilities", "Hot Oil") is None
        row = metrics.wide_row(cs4, "utilities", "LP Steam")
        assert metrics.row_value(row, "pressure_barg", path="utilities.LP Steam") == 5.0
        assert metrics.row_value(row, "return_T_C", path="utilities.LP Steam") is None
        with pytest.raises(MetricsError, match="must be finite"):
            metrics.row_value({"x": float("nan")}, "x", path="p")
        with pytest.raises(MetricsError, match="no section"):
            metrics.wide_row({"utilities": None}, "utilities", "LP Steam")

    def test_ledger_derived_is_none_when_capex_or_opex_is_none(self, cs4):
        frozen = {**cs4, "sha256": settings_sha256(cs4)}
        breakdown = {
            "A": {"bare_module": 9.8 / 1.18, "base_bare_module": 7.0}
        }  # identity sums
        assert (
            metrics.ledger_derived(
                frozen,
                capex_MUSD=None,
                opex_MUSD_y=1.0,
                capex_by_unit_MUSD=None,
                prices_used=[],
            )
            is None
        )
        assert (
            metrics.ledger_derived(
                frozen,
                capex_MUSD=9.8,
                opex_MUSD_y=None,
                capex_by_unit_MUSD=breakdown,
                prices_used=[],
            )
            is None
        )
        assert (
            metrics.ledger_derived(
                frozen,
                capex_MUSD=None,
                opex_MUSD_y=None,
                capex_by_unit_MUSD=None,
                prices_used=[],
            )
            is None
        )
        block = metrics.ledger_derived(
            frozen,
            capex_MUSD=9.8,
            opex_MUSD_y=123.1,
            capex_by_unit_MUSD=breakdown,
            prices_used=[],
        )
        assert block["capex_grassroots_MUSD"] == pytest.approx(9.8 + 0.5 * 7.0)

    def test_ledger_derived_keeps_its_other_refusals(self, cs4):
        frozen = {**cs4, "sha256": settings_sha256(cs4)}
        with pytest.raises(MetricsError, match="not frozen"):
            metrics.ledger_derived(
                cs4,
                capex_MUSD=None,
                opex_MUSD_y=None,
                capex_by_unit_MUSD=None,
                prices_used=[],
            )
        with pytest.raises(MetricsError, match="only when capex_MUSD is None"):
            metrics.ledger_derived(
                frozen,
                capex_MUSD=9.8,
                opex_MUSD_y=1.0,
                capex_by_unit_MUSD=None,
                prices_used=[],
            )
        with pytest.raises(MetricsError, match="finite"):
            metrics.ledger_derived(
                frozen,
                capex_MUSD=None,
                opex_MUSD_y=float("nan"),
                capex_by_unit_MUSD=None,
                prices_used=[],
            )
        with pytest.raises(MetricsError, match="positive"):
            metrics.ledger_derived(
                frozen,
                capex_MUSD=-1.0,
                opex_MUSD_y=None,
                capex_by_unit_MUSD={},
                prices_used=[],
            )
        with pytest.raises(MetricsError, match="list of settings paths"):
            metrics.ledger_derived(
                frozen,
                capex_MUSD=None,
                opex_MUSD_y=None,
                capex_by_unit_MUSD=None,
                prices_used="prices.x",
            )
        with pytest.raises(MetricsError, match="mapping or None"):
            metrics.ledger_derived(
                frozen,
                capex_MUSD=None,
                opex_MUSD_y=1.0,
                capex_by_unit_MUSD=[1],
                prices_used=[],
            )

    @pytest.mark.parametrize(
        ("capex", "breakdown", "problem"),
        [
            (9.8, {"A": {"bare_module": 1, "base_bare_module": 1}}, "bare-module sum"),
            (9.8, "invalid", "mapping"),
            (None, {"A": {"bare_module": 1}}, "base_bare_module"),
            (
                None,
                {"A": {"bare_module": 1, "base_bare_module": float("nan")}},
                "finite",
            ),
        ],
    )
    def test_a_partial_ledger_checks_any_supplied_breakdown(
        self, cs4, capex, breakdown, problem
    ):
        with pytest.raises(MetricsError, match=problem):
            metrics.ledger_derived(
                {**cs4, "sha256": settings_sha256(cs4)},
                capex_MUSD=capex,
                opex_MUSD_y=None,
                capex_by_unit_MUSD=breakdown,
                prices_used=["prices.natural_gas"],
            )

    @pytest.mark.parametrize(
        "price", ["prices.absent", "utilities.Cooling Water", None]
    )
    def test_a_partial_ledger_checks_each_price_path(self, cs4, price):
        frozen = {**cs4, "sha256": settings_sha256(cs4)}
        with pytest.raises(
            MetricsError, match="settings have no|not a dated price|must be a string"
        ):
            metrics.ledger_derived(
                frozen,
                capex_MUSD=None,
                opex_MUSD_y=1,
                capex_by_unit_MUSD=None,
                prices_used=[price],
            )
        assert (
            metrics.ledger_derived(
                frozen,
                capex_MUSD=None,
                opex_MUSD_y=1,
                capex_by_unit_MUSD={"A": {"bare_module": 1, "base_bare_module": 1}},
                prices_used=["prices.natural_gas"],
            )
            is None
        )

    def test_drive_efficiency_is_explicit_for_electrical_draw(self):
        assert metrics.Load("H", "Fired Heat", 1000).drive_efficiency is None
        missing = []
        assert metrics.Load("P", "Electricity", 86).electrical_draw_kW(missing) is None
        assert missing == ["drive efficiency of P"]
        assert metrics.Load("P", "Electricity", 86, 1.0).electrical_draw_kW([]) == 86
        assert metrics.Load("P", "Electricity", 0, 0.86).electrical_draw_kW([]) == 0
        assert (
            metrics.Load("P", "Electricity", None, 0.86).electrical_draw_kW([]) is None
        )

    @pytest.mark.parametrize(
        "efficiency", [False, "0.90", 0, -1, 1.01, float("inf"), float("nan")]
    )
    def test_an_invalid_present_efficiency_raises_even_with_no_power(self, efficiency):
        with pytest.raises(MetricsError, match="drive efficiency"):
            metrics.Load("P", "Electricity", None, efficiency).electrical_draw_kW([])

    def test_the_shared_defaults(self):
        assert metrics.KW_TO_GJ_PER_H == 0.0036
        assert metrics.HEATING_FAMILIES == ("steam", "fired_heat")
        assert metrics.COOLING_FAMILIES == ("cooling_water", "refrigeration")
        assert metrics.POWER_FAMILIES == ("electricity",)
