"""E2, the Metrics Engine: the settled arithmetic (plan section 5, row E2; 7.3).

E2 is a pure function: every physical number comes from HYSYS and every other
number from ``settings_resolved.json`` (plan section 5, row E2), and no
heuristic value enters a metric (plan section 7.3). This module holds the part
of E2 that is arithmetic over plain numbers and over data shaped like
``settings_resolved.json`` (the dict C0 writes: ``LoadedSettings.data`` or the
frozen file's JSON):

- :func:`purchased_cost`: the purchased cost Cp0 of one correlation row,
  log10 Cp0 = K1 + K2 log10 S + K3 (log10 S)^2 (plan section 7.3), indexed from
  the row's own ``cepci`` to ``economics.cepci_target`` (schemas section 10).
  Plan 7.3 has the validity range "flagged per unit"; a size outside it is
  costed and flagged, never refused (``orch_decisions_g_metrics.md``, point 4).
- :func:`item_cost` and :func:`capex`: the pressure factor and the bare-module
  and base bare-module costs of the classes that take B1 + B2 F_M F_P (plan
  section 7.3: exchangers, vessels and pumps), and the total module cost, the
  objective CapEx (decision 12).
- :func:`column_size`: the real trays and the height of a column (W13).
- :func:`derived_columns` and :func:`ledger_derived`: the derived reporting
  columns of decision 12 (schemas sections 7 and 8); never objectives.
  :func:`ledger_derived` returns None when CapEx or OpEx is None (session K,
  ``orch_decisions_k_e2_part2.md``, point 3): a metric the settings cannot
  give yet is null, never an error exit of E1.

Session K's part of E2 (OpEx, energy, CO2e, sizing and the engine E1 calls)
lives in ``opex.py``, ``energy_co2e.py``, ``sizing.py`` and
``metrics_engine.py``; this module holds what they share: the family of each
utility row (:data:`UTILITY_FAMILIES`), the heating-value conversion
(:func:`convert_heating_value`) and public accessors of the settings
(:func:`setting_value`, :func:`setting_number`, :func:`wide_row`,
:func:`row_value`).

The cost dataclasses hold USD; the derived columns work in the ledger's MUSD,
because E1 and F1 give them ledger values. Every default the orchestrator
decided in auto mode (``orch_decisions_g_metrics.md``, for Haochen's
confirmation) stands in one named constant below; the guards session G added
after its review stand apart. Not built here: the read layer, the sizing from a
solved case, the mapping from a flowsheet unit to a correlation row, the
pressure factor of vessels and towers (Turton's Eq. A.2), the forms of Table
A.5 (F_BM) and the tray cost, OpEx, energy and CO2e.

The book facts behind the pressure factor, the base bare-module cost and the
tests' worked numbers are session G's reading of Turton et al., 4th ed. (2012),
on 2026-11-28, checked by its reviewer against the extracted text; pages are
physical pages of ``docs/optimization/Turton's Fourth Edition.pdf``. The
orchestrator could not open the book.
"""

from __future__ import annotations

import math
import numbers
from collections.abc import Iterable, Mapping, Sequence
from dataclasses import dataclass
from typing import Any

from sketch2sim.optim import economics

__all__ = [
    "ABSORPTION_EFFICIENCY",
    "CAPEX_SUM_REL_TOL",
    "COOLING_FAMILIES",
    "CRF_REL_TOL",
    "DISTILLATION_EFFICIENCY",
    "EQ_A2_GAP_CLASSES",
    "EQ_A4_CLASS_PREFIXES",
    "FLAG_DUTY_SIGN",
    "FLAG_PRESSURE_FACTOR_GAP_EQ_A2",
    "FLAG_SIZE_ABOVE_S_MAX",
    "FLAG_SIZE_BELOW_S_MIN",
    "HEATING_FAMILIES",
    "HEATING_VALUE_BASES",
    "KW_TO_GJ_PER_H",
    "POWER_FAMILIES",
    "PRESSURE_FACTOR_FROM_BLANK_CELLS",
    "UTILITY_FAMILIES",
    "CapexResult",
    "ColumnSize",
    "CostItem",
    "DerivedColumns",
    "ItemCost",
    "Load",
    "MetricsError",
    "PurchasedCost",
    "capex",
    "column_size",
    "convert_heating_value",
    "correlation_row",
    "derived_columns",
    "finite",
    "item_cost",
    "ledger_derived",
    "positive",
    "purchased_electricity_kW",
    "production_t_y",
    "purchased_cost",
    "row_value",
    "setting_number",
    "setting_value",
    "utility_family",
    "wide_row",
    "register_costing",
    "registered_costing",
    "search_label_rule",
]


class MetricsError(ValueError):
    """An input E2 cannot cost: refused, never guessed (a ValueError, as economics.py)."""


# ---------------------------------------------------------------------------
# Defaults decided in auto mode (orch_decisions_g_metrics.md), one place each
# ---------------------------------------------------------------------------

# Point 6: the classes that take Turton's Eq. A.4, B1 + B2 F_M F_P (plan section
# 7.3: "for exchangers, vessels and pumps"; towers as vertical vessels, session
# G's reading of Example 7.13, PDF p. 232). Any other class takes a form of
# Table A.5 (or Table A.7's F_BM), which is not built: its bare-module cost is
# refused, while its purchased cost is computed.
EQ_A4_CLASS_PREFIXES: tuple[str, ...] = (
    "Heat exchangers: ",
    "Pressure vessels: ",
    "Pumps: ",
    "Towers: ",
)

# Point 5: the classes whose pressure factor is Turton's Eq. A.2 (diameter and
# pressure), which the correlation table cannot hold (facts file section 17.5,
# finding 9): F_P = 1 from their blank cells is a costing gap, flagged.
EQ_A2_GAP_CLASSES: tuple[str, ...] = (
    "Pressure vessels: Horizontal",
    "Pressure vessels: Vertical",
    "Towers: Tray and packed",
)

# Point 2: how far the stored economics.crf may lie from economics.crf(i, n).
CRF_REL_TOL = 1e-12

# Point 9: the efficiency rows; a column with a condenser or a reboiler takes
# the first (schemas section 10, "Tray efficiency").
DISTILLATION_EFFICIENCY: tuple[str, str] = ("sizing", "tray_efficiency_distillation")
ABSORPTION_EFFICIENCY: tuple[str, str] = ("sizing", "tray_efficiency_absorption")

# Points 4 and 5: the flags of an item and where its pressure factor came from.
FLAG_SIZE_BELOW_S_MIN = "size_below_s_min"
FLAG_SIZE_ABOVE_S_MAX = "size_above_s_max"
FLAG_PRESSURE_FACTOR_GAP_EQ_A2 = "pressure_factor_gap_eq_a2"
PRESSURE_FACTOR_FROM_BLANK_CELLS = "blank_cells"

# Point 10 (ii): the dated prices a row may name in ``prices_used``: a row of
# the prices sheet, or a utility row of this price method (C0's basis_flags
# covers exactly these two kinds).
_DATED_UTILITY_METHOD = "market"

# ---------------------------------------------------------------------------
# Guards session G added after its review, for confirmation (not decided)
# ---------------------------------------------------------------------------

# The derived block takes the item breakdown with CapEx and refuses a CapEx
# that is not contingency_fee_factor x the breakdown's bare-module sum, so that
# the grass-roots cost cannot be summed over part of the items (point 8: "no
# partial sum is possible").
CAPEX_SUM_REL_TOL = 1e-12

# The unit each long-form scalar E2 reads must carry. For a catalogue key these
# are the catalogue's allow-lists, which C0 enforces (a test compares them);
# the derived crf's "1/y" is written by loader._derive_economics. A different
# unit can only come from a hand-built dict.
_EXPECTED_UNITS: dict[tuple[str, ...], tuple[str, ...]] = {
    ("economics", "cepci_target"): ("-",),
    ("economics", "contingency_fee_factor"): ("-",),
    ("economics", "grassroots_factor"): ("-",),
    ("economics", "cost_year"): ("year",),
    ("economics", "interest_rate"): ("1/y",),
    ("economics", "n_life"): ("y",),
    ("economics", "n_dep"): ("y",),
    ("economics", "salvage_MUSD"): ("MUSD",),
    ("economics", "crf"): ("1/y",),
    ("sizing", "tray_spacing_m"): ("m",),
    ("sizing", "column_top_allowance_m"): ("m",),
    ("sizing", "column_bottom_allowance_m"): ("m",),
    DISTILLATION_EFFICIENCY: ("-",),
    ABSORPTION_EFFICIENCY: ("-",),
    ("run", "production_target"): ("t/y", "kg/h"),
    ("run", "operating_hours"): ("h/y",),
    # Session K's reads (energy, CO2e, sizing): the catalogue's units of these rows.
    ("sizing", "primary_energy_factor_electricity"): ("-",),
    ("sizing", "refrigeration_cop_fraction"): ("-",),
    ("sizing", "flooding_fraction"): ("-",),
    ("sizing", "vessel_L_over_D"): ("-",),
    ("sizing", "holdup_min_feed"): ("min",),
    ("sizing", "holdup_min_reflux"): ("min",),
}

_USD_PER_MUSD = 1e6

# ---------------------------------------------------------------------------
# Shared by session K's modules (orch_decisions_k_e2_part2.md, points 2, 5, 9)
# ---------------------------------------------------------------------------

# Point 2: the family of each utility row, by its row name. One named table,
# which a test compares with the settings catalogue's UTILITY_RULES (E2 does
# not import the settings package).
UTILITY_FAMILIES: dict[str, str] = {
    "LP Steam": "steam",
    "MP Steam": "steam",
    "HP Steam": "steam",
    "Cooling Water": "cooling_water",
    "Refrigeration": "refrigeration",
    "Electricity": "electricity",
    "Fired Heat": "fired_heat",
}

# Point 5: a duty is classified by its utility's family, never by its sign.
HEATING_FAMILIES: tuple[str, ...] = ("steam", "fired_heat")
COOLING_FAMILIES: tuple[str, ...] = ("cooling_water", "refrigeration")
POWER_FAMILIES: tuple[str, ...] = ("electricity",)

# 1 kW sustained for one hour is 3600 kJ = 0.0036 GJ (a unit identity).
KW_TO_GJ_PER_H = 0.0036

# The heating-value bases the workbook declares; GCV and HHV name the same
# basis (plan 10.2 puts HHV quantities on the NCV basis "by the fuel's NCV/GCV
# ratio").
HEATING_VALUE_BASES: tuple[str, ...] = ("NCV", "HHV")

# Point 5: a negative duty or power read is counted as its magnitude and flagged.
FLAG_DUTY_SIGN = "duty_sign: negative read, |Q| counted"


@dataclass(frozen=True)
class Load:
    """One energy stream's scaled read for OpEx, energy and CO2e.

    ``key`` is the raw key (the manifest's unit id, ``T-101/cond`` and
    ``T-101/reb`` for a column's two duties), ``utility`` the workbook row name
    the engine resolved, ``kW`` the value as read times s, or None when the raw
    row lacks it. For Electricity, kW is shaft power. The engine supplies the
    pump or compressor's resolved drive efficiency.
    """

    key: str
    utility: str
    kW: float | None
    drive_efficiency: float | None = None

    def electrical_draw_kW(self, missing: list[str]) -> float | None:
        """Purchased electricity for this shaft-power read, with any drive gap named."""
        if self.drive_efficiency is None:
            missing.append(f"drive efficiency of {self.key}")
            return None
        if self.kW is None:
            _checked_drive_efficiency(self.drive_efficiency)
            return None
        return purchased_electricity_kW(self.kW, self.drive_efficiency)


# ---------------------------------------------------------------------------
# Checks of plain numbers
# ---------------------------------------------------------------------------


def _finite(name: str, value: Any) -> float:
    """A finite real number (numpy's included, a bool refused) as a float."""
    if isinstance(value, bool) or not isinstance(value, numbers.Real):
        raise MetricsError(f"{name} must be a real number, got {value!r}")
    try:
        number = float(value)
    except (OverflowError, TypeError, ValueError) as exc:
        raise MetricsError(f"{name} is not a finite number: {value!r}") from exc
    if not math.isfinite(number):
        raise MetricsError(f"{name} must be finite, got {value!r}")
    return number


def _positive(name: str, value: Any) -> float:
    number = _finite(name, value)
    if number <= 0:
        raise MetricsError(f"{name} must be positive, got {value!r}")
    return number


def _whole(name: str, value: Any) -> int:
    if isinstance(value, bool) or not isinstance(value, numbers.Integral):
        raise MetricsError(f"{name} must be a whole number, got {value!r}")
    return int(value)


def _fsum(name: str, values: Iterable[float]) -> float:
    try:
        total = math.fsum(values)
    except OverflowError as exc:
        raise MetricsError(f"the sum of the {name}s overflows") from exc
    return _finite(f"the sum of the {name}s", total)


def _power_of_ten(name: str, exponent: float) -> float:
    try:
        result = 10.0**exponent
    except OverflowError:
        result = math.inf
    if not math.isfinite(result) or result <= 0:
        raise MetricsError(f"{name} is not a finite positive number: 10**{exponent!r}")
    return result


# ---------------------------------------------------------------------------
# Kernels over plain floats (plan section 7.3; decision 12)
# ---------------------------------------------------------------------------


def _cp0(k1: float, k2: float, k3: float, size: float) -> float:
    """Purchased cost at the correlation's basis: log10 Cp0 = K1 + K2 lg S + K3 lg² S."""
    lg = math.log10(_positive("size", size))
    exponent = _finite("K1", k1) + _finite("K2", k2) * lg + _finite("K3", k3) * lg * lg
    return _power_of_ten("the purchased cost", exponent)


def _fp_eq_a3(c1: float, c2: float, c3: float, p_barg: float) -> float:
    """Pressure factor by Turton's Eq. A.3: log10 F_P = C1 + C2 lg P + C3 lg² P.

    P in barg (session G's reading of the 4th ed., section A.2.2, PDF p. 1006,
    and Example 7.11, p. 224). Built and tested, not wired in: non-blank C1 to
    C3 are refused until the workbook gives each row's pressure range
    (``orch_decisions_g_metrics.md``, point 5).
    """
    lg = math.log10(_positive("P (barg)", p_barg))
    exponent = _finite("C1", c1) + _finite("C2", c2) * lg + _finite("C3", c3) * lg * lg
    return _power_of_ten("the pressure factor", exponent)


def _index_ratio(index_target: float, index_basis: float) -> float:
    """Ratio of two cost indices: a cost at the basis times it is a cost at the target."""
    return _positive("index_target", index_target) / _positive(
        "index_basis", index_basis
    )


def _bare_module_factor(b1: float, b2: float, f_m: float, f_p: float) -> float:
    """F_BM = B1 + B2 F_M F_P (plan section 7.3: exchangers, vessels and pumps)."""
    return _finite("B1", b1) + _finite("B2", b2) * _positive("F_M", f_m) * _positive(
        "F_P", f_p
    )


def _total_module(factor: float, bare_module_costs: Iterable[float]) -> float:
    """Total module cost = factor x the sum of the bare-module costs."""
    costs = [_finite("bare-module cost", c) for c in bare_module_costs]
    total = _finite("contingency_fee_factor", factor) * _fsum("bare-module cost", costs)
    return _finite("the total module cost", total)


def _grassroots(
    total_module: float, factor: float, base_bare_module_costs: Iterable[float]
) -> float:
    """Grass-roots cost = total module cost + factor x the sum of the base costs."""
    costs = [_finite("base bare-module cost", c) for c in base_bare_module_costs]
    total = _finite("total module cost", total_module) + _finite(
        "grassroots_factor", factor
    ) * _fsum("base bare-module cost", costs)
    return _finite("the grass-roots cost", total)


def _column_height(spacing: float, trays: int, top: float, bottom: float) -> float:
    """Height = tray spacing x real trays + top and bottom allowances (plan 7.3)."""
    if isinstance(trays, bool) or not isinstance(trays, int) or trays < 1:
        raise MetricsError(f"trays must be a whole number >= 1, got {trays!r}")
    return (
        _positive("tray_spacing_m", spacing) * trays
        + _finite("column_top_allowance_m", top)
        + _finite("column_bottom_allowance_m", bottom)
    )


def _annualized(crf: float, capex: float) -> float:
    """Annualized CapEx: CRF(i, n) x CapEx (decision 12)."""
    return _finite("crf", crf) * _finite("capex", capex)


def _straight_line(capex: float, salvage: float, n_dep: float) -> float:
    """Straight-line charge: (CapEx - salvage) / n_dep (decision 12)."""
    return (_finite("capex", capex) - _finite("salvage", salvage)) / _positive(
        "n_dep", n_dep
    )


def _tac(crf: float, capex: float, opex: float) -> float:
    """Total annualized cost: CRF x CapEx + OpEx (decision 12)."""
    return _annualized(crf, capex) + _finite("opex", opex)


def _per_tonne_USD(cost_MUSD_y: float, tonnes_per_year: float) -> float:
    """A cost in MUSD/y per tonne of product, in USD/t (divided first)."""
    per_tonne = _finite("cost", cost_MUSD_y) / _positive(
        "tonnes_per_year", tonnes_per_year
    )
    return _finite("the cost per tonne", per_tonne * _USD_PER_MUSD)


# ---------------------------------------------------------------------------
# Reading the settings (point 2)
# ---------------------------------------------------------------------------


def _check_settings(settings: Any) -> None:
    if not isinstance(settings, Mapping):
        raise MetricsError(
            "settings must be the dict of settings_resolved.json "
            f"(LoadedSettings.data), got {type(settings).__name__}"
        )


def _scalar(settings: Mapping[str, Any], *path: str) -> tuple[Any, Any]:
    """The value and unit of one long-form scalar of ``settings_resolved.json``.

    The one accessor of the long-form scalars: it requires a dict holding at
    least ``value`` and ``unit`` (extra keys, such as C1.1's ``confidence``, are
    allowed, and ``source`` or ``source_year`` may be null) and refuses a bare
    number, a missing key and ``value: None``. A None names C1.1 only when the
    row is listed in ``blank_required``, which lists row ids ``sheet.key``: for
    every key E2 reads the row id is the dotted path (a test checks it). A unit
    other than C0 allows is refused.
    """
    _check_settings(settings)
    dotted = ".".join(path)
    node: Any = settings
    for depth, part in enumerate(path):
        if not isinstance(node, Mapping) or part not in node:
            raise MetricsError(f"settings have no {'.'.join(path[: depth + 1])}")
        node = node[part]
    if not isinstance(node, Mapping) or "value" not in node or "unit" not in node:
        raise MetricsError(
            f"{dotted} is not a setting {{value, unit, ...}}: got {node!r}"
        )
    value, unit = node["value"], node["unit"]
    if value is None:
        blank = settings.get("blank_required")
        if isinstance(blank, (list, tuple)) and dotted in blank:
            raise MetricsError(
                f"{dotted} is a blank required row that waits for C1.1 (blank_required)"
            )
        raise MetricsError(f"{dotted} is missing or invalid (value is None)")
    expected = _EXPECTED_UNITS.get(path)
    if expected is not None and unit not in expected:
        raise MetricsError(
            f"{dotted} is in {unit!r}; E2 reads it in {' or '.join(expected)}"
        )
    return value, unit


def _number(settings: Mapping[str, Any], *path: str) -> float:
    value, _ = _scalar(settings, *path)
    return _finite(".".join(path), value)


def _integer(settings: Mapping[str, Any], *path: str) -> int:
    value, _ = _scalar(settings, *path)
    return _whole(".".join(path), value)


# ---------------------------------------------------------------------------
# Public accessors and checks for session K's modules (point 2: they import
# this module, never the settings package)
# ---------------------------------------------------------------------------


def finite(name: str, value: Any) -> float:
    """A finite real number as a float (a bool refused), else MetricsError."""
    return _finite(name, value)


def positive(name: str, value: Any) -> float:
    """A finite real number above 0 as a float, else MetricsError."""
    return _positive(name, value)


def _checked_drive_efficiency(value: float) -> float:
    eff = _positive("drive efficiency", value)
    if eff > 1.0:
        raise MetricsError(f"drive efficiency must be in (0, 1], got {value!r}")
    return eff


def purchased_electricity_kW(power_kW: float, drive_efficiency: float) -> float:
    """Electricity drawn in kW from shaft power and a resolved efficiency in (0, 1]."""
    eff = _checked_drive_efficiency(drive_efficiency)
    return _finite(
        "purchased electricity (kW)", abs(_finite("power_kW", power_kW)) / eff
    )


def setting_value(settings: Mapping[str, Any], *path: str) -> tuple[Any, Any]:
    """The value and unit of one long-form scalar: the accessor of point 2.

    The same checks as the arithmetic's own reads: a dict with ``value`` and
    ``unit``, a None value refused (naming C1.1 when the row is listed in
    ``blank_required``), and the unit C0 allows for the keys E2 reads.
    """
    return _scalar(settings, *path)


def setting_number(settings: Mapping[str, Any], *path: str) -> float:
    """A long-form scalar's value as a finite float (see :func:`setting_value`)."""
    return _number(settings, *path)


def wide_row(settings: Mapping[str, Any], section: str, name: str) -> Mapping | None:
    """One row of a wide section (``utilities``, ``prices``, ``emissions``) by its key.

    None when the section holds no such row; a section that is not a mapping, or
    a row that is not one, is refused.
    """
    _check_settings(settings)
    table = settings.get(section)
    if not isinstance(table, Mapping):
        raise MetricsError(f"settings have no section {section!r}")
    row = table.get(name)
    if row is None:
        return None
    if not isinstance(row, Mapping):
        raise MetricsError(f"{section}.{name} is not a row: {row!r}")
    return row


def row_value(row: Mapping, column: str, *, path: str) -> float | None:
    """A wide row's numeric cell: None when absent or blank, else a finite float.

    A present cell that is not a finite real number is refused, so a blank and
    a bad value stay apart: a blank is a missing row of the settings, a bad
    value a broken settings file.
    """
    value = row.get(column)
    if value is None:
        return None
    return _finite(f"{path}.{column}", value)


def utility_family(name: str) -> str:
    """The family of a utility row (:data:`UTILITY_FAMILIES`); an unknown row is refused."""
    family = UTILITY_FAMILIES.get(name)
    if family is None:
        raise MetricsError(
            f"{name!r} is not a utility row; the rows are {', '.join(UTILITY_FAMILIES)}"
        )
    return family


def convert_heating_value(
    energy: float, from_basis: str, to_basis: str, ncv_over_gcv: float | None
) -> float:
    """A fuel energy (or a per-energy quantity's denominator) moved between bases.

    E_NCV = E_HHV x (NCV/GCV), and E_HHV = E_NCV / (NCV/GCV): the one-basis rule
    of plan 7.3 (row CO2e) and 10.2, with the fuel's ``ncv_over_gcv`` from its
    ``<fuel>_combustion`` row (schemas 10, sheet ``emissions``).
    """
    for label, basis in (("from_basis", from_basis), ("to_basis", to_basis)):
        if basis not in HEATING_VALUE_BASES:
            raise MetricsError(
                f"{label} must be one of {', '.join(HEATING_VALUE_BASES)}, got {basis!r}"
            )
    energy = _finite("energy", energy)
    if from_basis == to_basis and ncv_over_gcv is None:
        return energy
    ratio = _finite("ncv_over_gcv", ncv_over_gcv)
    if not 0.0 < ratio <= 1.0:
        raise MetricsError(f"ncv_over_gcv must be in (0, 1], got {ncv_over_gcv!r}")
    if from_basis == to_basis:
        return energy
    if from_basis == "HHV":
        return energy * ratio
    return energy / ratio


def correlation_row(settings: Mapping[str, Any], equipment_class: str) -> Mapping:
    """The correlation row of ``equipment_class``, by an exact match (point 3)."""
    _check_settings(settings)
    if not isinstance(equipment_class, str):
        raise MetricsError(f"equipment_class must be a string, got {equipment_class!r}")
    rows = settings.get("correlations")
    if not isinstance(rows, list):
        raise MetricsError("settings have no list of correlations")
    found = [
        row
        for row in rows
        if isinstance(row, Mapping) and row.get("equipment_class") == equipment_class
    ]
    if not found:
        raise MetricsError(f"no correlation row {equipment_class!r}")
    if len(found) > 1:
        raise MetricsError(f"{len(found)} correlation rows {equipment_class!r}")
    return found[0]


def _require_columns(row: Mapping, columns: Iterable[str]) -> None:
    missing = [c for c in columns if c not in row]
    if missing:
        raise MetricsError(
            f"correlation row {row.get('equipment_class')!r} has no column "
            f"{', '.join(missing)}"
        )


def _row_number(row: Mapping, column: str) -> float:
    _require_columns(row, (column,))
    return _finite(
        f"correlations.{row.get('equipment_class')}.{column}", row.get(column)
    )


# ---------------------------------------------------------------------------
# Purchased cost (points 3, 4 and 7)
# ---------------------------------------------------------------------------


@dataclass(frozen=True)
class PurchasedCost:
    """Cp0 of one correlation row at a size, in USD at the row's basis and indexed."""

    equipment_class: str
    size: float
    size_unit: str
    s_min: float
    s_max: float
    size_in_range: bool
    flags: tuple[str, ...]
    cepci_basis: float
    cepci_target: float
    index_ratio: float
    cp0_basis_USD: float
    cp0_USD: float


def _purchased(
    settings: Mapping[str, Any], row: Mapping, size: float, size_unit: str
) -> PurchasedCost:
    equipment_class = row["equipment_class"]
    if not isinstance(size_unit, str) or size_unit != row.get("size_unit"):
        raise MetricsError(
            f"{equipment_class!r} takes its size in {row.get('size_unit')!r}, "
            f"got {size_unit!r} (E2 converts no unit)"
        )
    size = _positive(f"size of {equipment_class!r}", size)
    s_min = _row_number(row, "s_min")
    s_max = _row_number(row, "s_max")
    if size < s_min:
        flags: tuple[str, ...] = (FLAG_SIZE_BELOW_S_MIN,)
    elif size > s_max:
        flags = (FLAG_SIZE_ABOVE_S_MAX,)
    else:
        flags = ()
    cp0_basis = _cp0(
        _row_number(row, "K1"), _row_number(row, "K2"), _row_number(row, "K3"), size
    )
    cepci_basis = _row_number(row, "cepci")
    cepci_target = _number(settings, "economics", "cepci_target")
    ratio = _index_ratio(cepci_target, cepci_basis)
    return PurchasedCost(
        equipment_class=equipment_class,
        size=size,
        size_unit=size_unit,
        s_min=s_min,
        s_max=s_max,
        size_in_range=not flags,
        flags=flags,
        cepci_basis=cepci_basis,
        cepci_target=cepci_target,
        index_ratio=ratio,
        cp0_basis_USD=cp0_basis,
        cp0_USD=_positive(
            f"the purchased cost of {equipment_class!r}", cp0_basis * ratio
        ),
    )


def purchased_cost(
    settings: Mapping[str, Any], equipment_class: str, size: float, size_unit: str
) -> PurchasedCost:
    """Purchased cost of any class at size S, indexed to the cost year.

    S must be given in the row's own ``size_unit`` (no unit is converted) and be
    a finite number above 0. A size outside [s_min, s_max] is costed as it is
    and flagged (point 4: computed and flagged, never refused; bounds inclusive).
    """
    row = correlation_row(settings, equipment_class)
    return _purchased(settings, row, size, size_unit)


# ---------------------------------------------------------------------------
# Bare-module costs and the total module cost (points 5 to 8)
# ---------------------------------------------------------------------------


@dataclass(frozen=True)
class CostItem:
    """One item to cost: the caller's key (for example "T-101"), its class and size."""

    key: str
    equipment_class: str
    size: float
    size_unit: str


@dataclass(frozen=True)
class ItemCost:
    """The bare-module and base bare-module costs of one item, in USD of the cost year."""

    key: str
    purchased: PurchasedCost
    pressure_factor: float
    pressure_factor_from: str
    material_factor: float
    b1: float
    b2: float
    bare_module_factor: float
    base_bare_module_factor: float
    bare_module_USD: float
    base_bare_module_USD: float
    flags: tuple[str, ...]

    @property
    def size(self) -> float:
        return self.purchased.size

    @property
    def s_min(self) -> float:
        return self.purchased.s_min

    @property
    def s_max(self) -> float:
        return self.purchased.s_max

    @property
    def size_in_range(self) -> bool:
        return self.purchased.size_in_range

    def as_json(self) -> dict[str, float]:
        """The item's entry of ``e2_breakdown.capex_by_unit_MUSD`` (schemas section 7)."""
        return {
            "bare_module": self.bare_module_USD / _USD_PER_MUSD,
            "base_bare_module": self.base_bare_module_USD / _USD_PER_MUSD,
        }


def _check_item(item: Any) -> None:
    if not isinstance(item, CostItem):
        raise MetricsError(f"an item must be a CostItem, got {item!r}")
    if not isinstance(item.key, str) or not item.key:
        raise MetricsError(
            f"an item's key must be a non-empty string, got {item.key!r}"
        )


def _item(settings: Mapping[str, Any], item: CostItem) -> ItemCost:
    _check_item(item)
    row = correlation_row(settings, item.equipment_class)
    purchased = _purchased(settings, row, item.size, item.size_unit)
    equipment_class = item.equipment_class
    if not equipment_class.startswith(EQ_A4_CLASS_PREFIXES):
        raise MetricsError(
            f"{equipment_class!r} takes a Table A.5 form (or Table A.7's F_BM); "
            "not built"
        )
    _require_columns(row, ("C1", "C2", "C3", "B1", "B2", "F_M"))
    problems = []
    if any(row[c] is not None for c in ("C1", "C2", "C3")):
        problems.append(
            "non-blank C1 to C3 are refused until the workbook gives each row's "
            "pressure range for Eq. A.3"
        )
    blank = [c for c in ("B1", "B2", "F_M") if row[c] is None]
    if blank:
        problems.append(
            f"{', '.join(blank)} blank: not transcribed (B1 and B2 from Turton's "
            "Table A.4; F_M from Figure A.18 by the identification numbers of "
            "Table A.3)"
        )
    if problems:
        raise MetricsError(f"{equipment_class!r}: " + "; ".join(problems))
    # Blank C1 to C3 give F_P = 1 (catalogue: "C1 (blank: F_P = 1)").
    f_p = 1.0
    b1, b2 = _row_number(row, "B1"), _row_number(row, "B2")
    f_m = _row_number(row, "F_M")
    f_bm = _positive(
        f"the bare-module factor B1 + B2 F_M F_P of {equipment_class!r}",
        _bare_module_factor(b1, b2, f_m, f_p),
    )
    # The base bare-module cost: F_M = F_P = 1 (point 7).
    f_bm0 = _positive(
        f"the base bare-module factor B1 + B2 of {equipment_class!r}",
        _bare_module_factor(b1, b2, 1.0, 1.0),
    )
    flags = purchased.flags
    if equipment_class in EQ_A2_GAP_CLASSES:
        flags = (*flags, FLAG_PRESSURE_FACTOR_GAP_EQ_A2)
    return ItemCost(
        key=item.key,
        purchased=purchased,
        pressure_factor=f_p,
        pressure_factor_from=PRESSURE_FACTOR_FROM_BLANK_CELLS,
        material_factor=f_m,
        b1=b1,
        b2=b2,
        bare_module_factor=f_bm,
        base_bare_module_factor=f_bm0,
        bare_module_USD=_finite("the bare-module cost", purchased.cp0_USD * f_bm),
        base_bare_module_USD=_finite(
            "the base bare-module cost", purchased.cp0_USD * f_bm0
        ),
        flags=flags,
    )


def item_cost(settings: Mapping[str, Any], item: CostItem) -> ItemCost:
    """Bare-module cost Cp0 (B1 + B2 F_M F_P) and base cost Cp0 (B1 + B2) of one item.

    Only the classes of :data:`EQ_A4_CLASS_PREFIXES` are costed. Blank C1 to C3
    give F_P = 1, with ``pressure_factor_from = "blank_cells"``, and the classes
    of :data:`EQ_A2_GAP_CLASSES` carry the gap flag; non-blank C1 to C3 and a
    blank B1, B2 or F_M are refused (points 5 and 6), and so is a factor that is
    not positive. Cp0 is indexed before the factors, so both costs are in the
    cost year (point 7).
    """
    try:
        _check_settings(settings)
        return _item(settings, item)
    except MetricsError as exc:
        key = getattr(item, "key", None)
        raise MetricsError(f"item {key!r}: {exc}") from exc


@dataclass(frozen=True)
class CapexResult:
    """The total module cost of a set of items, with each item's costs."""

    items: tuple[ItemCost, ...]
    contingency_fee_factor: float
    total_module_USD: float
    base_bare_module_sum_USD: float

    @property
    def capex_MUSD(self) -> float:
        """The objective CapEx, ``metrics.capex_MUSD`` (decision 12)."""
        return self.total_module_USD / _USD_PER_MUSD

    def item(self, key: str) -> ItemCost:
        for entry in self.items:
            if entry.key == key:
                return entry
        raise MetricsError(f"no item {key!r}")

    def flags(self) -> dict[str, tuple[str, ...]]:
        """Every item's flags, keyed by the item's key (point 4)."""
        return {entry.key: entry.flags for entry in self.items}

    def as_json(self) -> dict[str, Any]:
        """Two places of the ledger row, in MUSD: ``metrics.capex_MUSD`` and
        ``e2_breakdown.capex_by_unit_MUSD`` (schemas section 7); E1 puts each in
        its place and passes the second to :func:`ledger_derived`."""
        return {
            "capex_MUSD": self.capex_MUSD,
            "capex_by_unit_MUSD": {entry.key: entry.as_json() for entry in self.items},
        }


def capex(settings: Mapping[str, Any], items: Sequence[CostItem]) -> CapexResult:
    """Total module cost: ``contingency_fee_factor`` x the sum of the bare-module costs.

    A duplicate key and an empty set of items are refused, and so is the whole
    sum when any item cannot be costed: no partial sum is possible (point 8).
    """
    _check_settings(settings)
    if isinstance(items, (str, bytes)) or not isinstance(items, Sequence):
        raise MetricsError(f"items must be a sequence of CostItem, got {items!r}")
    if not items:
        raise MetricsError("no items to cost")
    for item in items:
        _check_item(item)
    keys = [item.key for item in items]
    duplicates = sorted({k for k in keys if keys.count(k) > 1})
    if duplicates:
        raise MetricsError(f"duplicate item keys: {duplicates}")
    costed = tuple(item_cost(settings, item) for item in items)
    factor = _number(settings, "economics", "contingency_fee_factor")
    return CapexResult(
        items=costed,
        contingency_fee_factor=factor,
        total_module_USD=_total_module(factor, [i.bare_module_USD for i in costed]),
        base_bare_module_sum_USD=_fsum(
            "base bare-module cost", [i.base_bare_module_USD for i in costed]
        ),
    )


# ---------------------------------------------------------------------------
# The column (point 9)
# ---------------------------------------------------------------------------


@dataclass(frozen=True)
class ColumnSize:
    """Real trays and height of a column's tray section (W13)."""

    n_stages: int
    has_condenser_or_reboiler: bool
    efficiency: float
    efficiency_row: str
    trays: int
    tray_spacing_m: float
    column_top_allowance_m: float
    column_bottom_allowance_m: float
    height_m: float

    def as_json(self) -> dict[str, float]:
        """``height_m`` of the column's entry in ``e2_breakdown.sizes`` (schemas
        section 7); its ``diameter_m`` is not built."""
        return {"height_m": self.height_m}


def column_size(
    settings: Mapping[str, Any], *, n_stages: int, has_condenser_or_reboiler: bool
) -> ColumnSize:
    """Real trays ceil(N / efficiency) and height = spacing x trays + allowances.

    N is the stage count of the tray section, condenser and reboiler excluded.
    The caller reads the unit type: a column with a condenser or a reboiler
    takes ``sizing.tray_efficiency_distillation``, any other
    ``sizing.tray_efficiency_absorption`` (schemas section 10). The height is
    not rounded.
    """
    _check_settings(settings)
    if not isinstance(has_condenser_or_reboiler, bool):
        raise MetricsError(
            "has_condenser_or_reboiler must be True or False, got "
            f"{has_condenser_or_reboiler!r}"
        )
    path = (
        DISTILLATION_EFFICIENCY if has_condenser_or_reboiler else ABSORPTION_EFFICIENCY
    )
    efficiency = _number(settings, *path)
    try:
        trays = economics.real_trays(n_stages, efficiency)
    except (TypeError, ValueError, OverflowError) as exc:
        raise MetricsError(f"real trays of {n_stages!r} stages: {exc}") from exc
    spacing = _number(settings, "sizing", "tray_spacing_m")
    top = _number(settings, "sizing", "column_top_allowance_m")
    bottom = _number(settings, "sizing", "column_bottom_allowance_m")
    return ColumnSize(
        n_stages=int(n_stages),
        has_condenser_or_reboiler=has_condenser_or_reboiler,
        efficiency=efficiency,
        efficiency_row=".".join(path),
        trays=trays,
        tray_spacing_m=spacing,
        column_top_allowance_m=top,
        column_bottom_allowance_m=bottom,
        height_m=_column_height(spacing, trays, top, bottom),
    )


# ---------------------------------------------------------------------------
# The derived columns (point 10)
# ---------------------------------------------------------------------------


def production_t_y(settings: Mapping[str, Any]) -> float:
    """The production target in t/y, the denominator of ``tac_USD_t`` (point 10 (i)).

    A ``kg/h`` target is converted with ``run.operating_hours``; any other unit
    is refused.
    """
    value, unit = _scalar(settings, "run", "production_target")
    value = _positive("run.production_target", value)
    if unit == "t/y":
        return value
    hours = _positive(
        "run.operating_hours", _number(settings, "run", "operating_hours")
    )
    return value * hours / 1000.0  # kg/h x h/y = kg/y


def _price_years(
    settings: Mapping[str, Any], prices_used: Sequence[str]
) -> tuple[tuple[int, ...], bool]:
    """``price_years`` and ``mixed_basis`` of the dated prices a row used (point 10 (ii))."""
    if isinstance(prices_used, (str, bytes)) or not isinstance(
        prices_used, (list, tuple)
    ):
        raise MetricsError(
            f"prices_used must be a list of settings paths, got {prices_used!r}"
        )
    flags = settings.get("basis_flags")
    if not isinstance(flags, (list, tuple)):
        raise MetricsError("settings have no list basis_flags")
    years = set()
    for path in prices_used:
        if not isinstance(path, str):
            raise MetricsError(f"a price path must be a string, got {path!r}")
        section, _, name = path.partition(".")
        table = settings.get(section) if section in ("prices", "utilities") else None
        if not isinstance(table, Mapping):
            raise MetricsError(
                f"{path!r} is not a dated price: prices_used takes "
                "prices.<material> or utilities.<name> of a market row"
            )
        row = table.get(name)
        if not isinstance(row, Mapping):
            raise MetricsError(f"settings have no {path}")
        if section == "utilities" and row.get("price_method") != _DATED_UTILITY_METHOD:
            raise MetricsError(
                f"{path!r} is not a dated price: its price_method is "
                f"{row.get('price_method')!r}, not {_DATED_UTILITY_METHOD!r}"
            )
        year = row.get("source_year")
        if isinstance(year, bool) or not isinstance(year, int):
            raise MetricsError(f"{path}.source_year must be a year, got {year!r}")
        years.add(year)
    return tuple(sorted(years)), any(path in flags for path in prices_used)


def _crf(settings: Mapping[str, Any]) -> tuple[float, int, float]:
    """i, n_life and the stored CRF, checked against economics.crf(i, n) (point 2)."""
    i = _number(settings, "economics", "interest_rate")
    n = _integer(settings, "economics", "n_life")
    stored = _number(settings, "economics", "crf")
    try:
        fresh = economics.crf(i, n)
    except (ValueError, OverflowError) as exc:
        raise MetricsError(f"economics.crf: {exc}") from exc
    if not math.isclose(stored, fresh, rel_tol=CRF_REL_TOL, abs_tol=0.0):
        raise MetricsError(
            f"economics.crf is {stored!r}, but crf({i!r}, {n!r}) is {fresh!r}"
        )
    return i, n, stored


def _breakdown(
    settings: Mapping[str, Any],
    capex_MUSD: float | None,
    capex_by_unit_MUSD: Mapping[str, Mapping[str, float]],
) -> list[float]:
    """Each item's base bare-module cost, from a breakdown that sums to CapEx."""
    if not isinstance(capex_by_unit_MUSD, Mapping) or not capex_by_unit_MUSD:
        raise MetricsError(
            "capex_by_unit_MUSD must be a non-empty mapping of each item's "
            "bare_module and base_bare_module (MUSD), as in e2_breakdown"
        )
    bare, base = [], []
    for key, entry in capex_by_unit_MUSD.items():
        if (
            not isinstance(entry, Mapping)
            or "bare_module" not in entry
            or "base_bare_module" not in entry
        ):
            raise MetricsError(
                f"capex_by_unit_MUSD.{key} must hold bare_module and "
                f"base_bare_module, got {entry!r}"
            )
        bare.append(
            _positive(f"capex_by_unit_MUSD.{key}.bare_module", entry["bare_module"])
        )
        base.append(
            _positive(
                f"capex_by_unit_MUSD.{key}.base_bare_module", entry["base_bare_module"]
            )
        )
    if capex_MUSD is not None:
        factor = _number(settings, "economics", "contingency_fee_factor")
        expected = _total_module(factor, bare)
        if not math.isclose(
            capex_MUSD, expected, rel_tol=CAPEX_SUM_REL_TOL, abs_tol=0.0
        ):
            raise MetricsError(
                f"capex_MUSD {capex_MUSD!r} is not contingency_fee_factor x the "
                f"breakdown's bare-module sum ({expected!r}): a partial breakdown "
                "cannot give the grass-roots cost"
            )
    return base


@dataclass(frozen=True)
class DerivedColumns:
    """The reporting columns of decision 12, in MUSD and USD/t: never objectives."""

    capex_grassroots_MUSD: float
    capex_annualized_MUSD_y: float
    capex_straight_line_MUSD_y: float
    tac_MUSD_y: float
    tac_USD_t: float
    interest_rate: float
    n_life: int
    crf: float
    n_dep: int
    salvage_MUSD: float
    cost_year: int
    price_years: tuple[int, ...]
    mixed_basis: bool
    grassroots_factor: float
    production_t_y: float

    def as_json(self) -> dict[str, Any]:
        """The keys that schemas sections 7 and 8 share (no ``settings_sha256``).

        F1 adds ``implied_carbon_price_USD_tCO2e`` before ``annualization`` to
        keep section 8's order; it is not built here.
        """
        return {
            "capex_grassroots_MUSD": self.capex_grassroots_MUSD,
            "capex_annualized_MUSD_y": self.capex_annualized_MUSD_y,
            "capex_straight_line_MUSD_y": self.capex_straight_line_MUSD_y,
            "tac_MUSD_y": self.tac_MUSD_y,
            "tac_USD_t": self.tac_USD_t,
            "annualization": {
                "interest_rate": self.interest_rate,
                "n_life": self.n_life,
                "crf": self.crf,
                "n_dep": self.n_dep,
                "salvage_MUSD": self.salvage_MUSD,
                "cost_year": self.cost_year,
                "price_years": list(self.price_years),
                "mixed_basis": self.mixed_basis,
            },
        }


def derived_columns(
    settings: Mapping[str, Any],
    *,
    capex_MUSD: float,
    opex_MUSD_y: float,
    capex_by_unit_MUSD: Mapping[str, Mapping[str, float]],
    prices_used: Sequence[str],
) -> DerivedColumns:
    """Grass-roots cost, annualized CapEx, straight-line charge, TAC and TAC per tonne.

    One function for E1 and F1 (point 10 (iv)), over ledger values in MUSD:
    ``capex_MUSD`` is the total module cost and ``capex_by_unit_MUSD`` the
    breakdown it sums (``e2_breakdown.capex_by_unit_MUSD``); a CapEx that is not
    ``contingency_fee_factor`` x the breakdown's bare-module sum is refused, so
    the grass-roots cost adds ``grassroots_factor`` x the base costs of every
    item. ``prices_used`` names the dated prices the row used, required with no
    default: ``prices.<material>`` or ``utilities.<name>`` of a market row.
    """
    _check_settings(settings)
    capex_MUSD = _positive("capex_MUSD", capex_MUSD)
    opex_MUSD_y = _finite("opex_MUSD_y", opex_MUSD_y)
    bases = _breakdown(settings, capex_MUSD, capex_by_unit_MUSD)
    price_years, mixed_basis = _price_years(settings, prices_used)
    i, n_life, crf = _crf(settings)
    n_dep = _integer(settings, "economics", "n_dep")
    salvage = _number(settings, "economics", "salvage_MUSD")
    grassroots_factor = _number(settings, "economics", "grassroots_factor")
    cost_year = _integer(settings, "economics", "cost_year")
    tonnes = production_t_y(settings)
    tac = _finite("TAC", _tac(crf, capex_MUSD, opex_MUSD_y))
    return DerivedColumns(
        capex_grassroots_MUSD=_grassroots(capex_MUSD, grassroots_factor, bases),
        capex_annualized_MUSD_y=_annualized(crf, capex_MUSD),
        capex_straight_line_MUSD_y=_straight_line(capex_MUSD, salvage, n_dep),
        tac_MUSD_y=tac,
        tac_USD_t=_per_tonne_USD(tac, tonnes),
        interest_rate=i,
        n_life=n_life,
        crf=crf,
        n_dep=n_dep,
        salvage_MUSD=salvage,
        cost_year=cost_year,
        price_years=price_years,
        mixed_basis=mixed_basis,
        grassroots_factor=grassroots_factor,
        production_t_y=tonnes,
    )


def ledger_derived(
    settings: Mapping[str, Any],
    *,
    capex_MUSD: float | None,
    opex_MUSD_y: float | None,
    capex_by_unit_MUSD: Mapping[str, Mapping[str, float]] | None,
    prices_used: Sequence[str],
) -> dict[str, Any] | None:
    """The ledger row's ``derived`` block (schemas section 7), for E1.

    The block of :func:`derived_columns` with ``annualization.settings_sha256``
    from the frozen settings' ``sha256``; a settings dict that is not frozen
    (``sha256`` None) is refused. E2 does not recompute the hash (it may not
    import the loader): E1, which reads the frozen file, checks it.

    When ``capex_MUSD`` or ``opex_MUSD_y`` is None (a metric the settings cannot
    give yet), the block is None, all-null and never partial
    (``orch_decisions_k_e2_part2.md``, point 3); ``capex_by_unit_MUSD`` may be
    None only when CapEx is. Every other refusal stays: unfrozen settings, a
    number that is not finite, a breakdown that does not sum to CapEx.
    """
    _check_settings(settings)
    digest = settings.get("sha256")
    if not isinstance(digest, str) or not digest:
        raise MetricsError(
            "settings are not frozen (sha256 is None): a ledger row needs the "
            "settings_sha256 of the frozen settings_resolved.json"
        )
    if capex_MUSD is not None and capex_by_unit_MUSD is None:
        raise MetricsError(
            "capex_by_unit_MUSD may be None only when capex_MUSD is None"
        )
    if capex_MUSD is None or opex_MUSD_y is None:
        _price_years(settings, prices_used)
        if capex_MUSD is not None:
            capex_MUSD = _positive("capex_MUSD", capex_MUSD)
        if capex_by_unit_MUSD is not None:
            if not isinstance(capex_by_unit_MUSD, Mapping):
                raise MetricsError(
                    f"capex_by_unit_MUSD must be a mapping or None, got {capex_by_unit_MUSD!r}"
                )
            _breakdown(settings, capex_MUSD, capex_by_unit_MUSD)
        if opex_MUSD_y is not None:
            _finite("opex_MUSD_y", opex_MUSD_y)
        return None
    block = derived_columns(
        settings,
        capex_MUSD=capex_MUSD,
        opex_MUSD_y=opex_MUSD_y,
        capex_by_unit_MUSD=capex_by_unit_MUSD,
        prices_used=prices_used,
    ).as_json()
    block["annualization"]["settings_sha256"] = digest
    return block


# -- a costing registered from outside the chain's cost engine (amendment 19, 19.3, D2) ---

_REGISTERED_COSTING: Mapping[str, Any] | None = None


def register_costing(costing: Mapping[str, Any]) -> None:
    """Register the costing that a module outside the chain's cost engine offers the
    evaluator: its search label of a workbook (``search_label``: settings to a label, or
    None), its rule that selects a study's workbook (``full_study_selected``), its engine
    class (``engine_class``), the versions of its scoped engines (``scoped_versions``,
    ``full_study_version``), its cost point (``cost_point``) and its costing read members
    (``costing_read_members``: a function of no argument). The registry ships empty; a
    later registration replaces an earlier one, except for the search label of a process
    that has already taken one (:func:`search_label_rule`)."""
    global _REGISTERED_COSTING
    if not isinstance(costing, Mapping):
        raise MetricsError(f"a registered costing is a mapping, got {costing!r}")
    _REGISTERED_COSTING = costing


def registered_costing() -> Mapping[str, Any] | None:
    """The registered costing, or None when no module has registered one."""
    return _REGISTERED_COSTING


_UNBOUND: Any = object()
_SEARCH_LABEL_RULE: Any = _UNBOUND


def search_label_rule() -> Any:
    """The rule by which this process labels its searches (E1's code label, amendment 19,
    19.3, D2): the ``search_label`` of the costing registered when the process takes its
    first label, or None when none is registered then. It is bound at that first label,
    for the rest of the process. A costing module that the process loads later (F2's
    bench report imports modules that load the bench engine, which registers at import)
    therefore does not change the label, and with it the search id, of a search that the
    process has begun, finishes or checks (A-S3's finding of 3 Dec 2026). The later
    registration still serves every other reader of :func:`registered_costing`."""
    global _SEARCH_LABEL_RULE
    if _SEARCH_LABEL_RULE is _UNBOUND:
        costing = _REGISTERED_COSTING
        _SEARCH_LABEL_RULE = None if costing is None else costing["search_label"]
    return _SEARCH_LABEL_RULE
