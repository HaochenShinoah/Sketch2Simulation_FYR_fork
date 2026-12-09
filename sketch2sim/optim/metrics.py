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
]


class MetricsError(ValueError):
    pass


EQ_A4_CLASS_PREFIXES: tuple[str, ...] = (
    "Heat exchangers: ",
    "Pressure vessels: ",
    "Pumps: ",
    "Towers: ",
)

EQ_A2_GAP_CLASSES: tuple[str, ...] = (
    "Pressure vessels: Horizontal",
    "Pressure vessels: Vertical",
    "Towers: Tray and packed",
)

CRF_REL_TOL = 1e-12

DISTILLATION_EFFICIENCY: tuple[str, str] = ("sizing", "tray_efficiency_distillation")
ABSORPTION_EFFICIENCY: tuple[str, str] = ("sizing", "tray_efficiency_absorption")

FLAG_SIZE_BELOW_S_MIN = "size_below_s_min"
FLAG_SIZE_ABOVE_S_MAX = "size_above_s_max"
FLAG_PRESSURE_FACTOR_GAP_EQ_A2 = "pressure_factor_gap_eq_a2"
PRESSURE_FACTOR_FROM_BLANK_CELLS = "blank_cells"

_DATED_UTILITY_METHOD = "market"

CAPEX_SUM_REL_TOL = 1e-12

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
    ("sizing", "primary_energy_factor_electricity"): ("-",),
    ("sizing", "refrigeration_cop_fraction"): ("-",),
    ("sizing", "flooding_fraction"): ("-",),
    ("sizing", "vessel_L_over_D"): ("-",),
    ("sizing", "holdup_min_feed"): ("min",),
    ("sizing", "holdup_min_reflux"): ("min",),
}

_USD_PER_MUSD = 1e6

UTILITY_FAMILIES: dict[str, str] = {
    "LP Steam": "steam",
    "MP Steam": "steam",
    "HP Steam": "steam",
    "Cooling Water": "cooling_water",
    "Refrigeration": "refrigeration",
    "Electricity": "electricity",
    "Fired Heat": "fired_heat",
}

HEATING_FAMILIES: tuple[str, ...] = ("steam", "fired_heat")
COOLING_FAMILIES: tuple[str, ...] = ("cooling_water", "refrigeration")
POWER_FAMILIES: tuple[str, ...] = ("electricity",)

KW_TO_GJ_PER_H = 0.0036

HEATING_VALUE_BASES: tuple[str, ...] = ("NCV", "HHV")

FLAG_DUTY_SIGN = "duty_sign: negative read, |Q| counted"


@dataclass(frozen=True)
class Load:
    key: str
    utility: str
    kW: float | None
    drive_efficiency: float | None = None

    def electrical_draw_kW(self, missing: list[str]) -> float | None:
        if self.drive_efficiency is None:
            missing.append(f"drive efficiency of {self.key}")
            return None
        if self.kW is None:
            _checked_drive_efficiency(self.drive_efficiency)
            return None
        return purchased_electricity_kW(self.kW, self.drive_efficiency)


def _finite(name: str, value: Any) -> float:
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


def _cp0(k1: float, k2: float, k3: float, size: float) -> float:
    lg = math.log10(_positive("size", size))
    exponent = _finite("K1", k1) + _finite("K2", k2) * lg + _finite("K3", k3) * lg * lg
    return _power_of_ten("the purchased cost", exponent)


def _fp_eq_a3(c1: float, c2: float, c3: float, p_barg: float) -> float:
    lg = math.log10(_positive("P (barg)", p_barg))
    exponent = _finite("C1", c1) + _finite("C2", c2) * lg + _finite("C3", c3) * lg * lg
    return _power_of_ten("the pressure factor", exponent)


def _index_ratio(index_target: float, index_basis: float) -> float:
    return _positive("index_target", index_target) / _positive(
        "index_basis", index_basis
    )


def _bare_module_factor(b1: float, b2: float, f_m: float, f_p: float) -> float:
    return _finite("B1", b1) + _finite("B2", b2) * _positive("F_M", f_m) * _positive(
        "F_P", f_p
    )


def _total_module(factor: float, bare_module_costs: Iterable[float]) -> float:
    costs = [_finite("bare-module cost", c) for c in bare_module_costs]
    total = _finite("contingency_fee_factor", factor) * _fsum("bare-module cost", costs)
    return _finite("the total module cost", total)


def _grassroots(
    total_module: float, factor: float, base_bare_module_costs: Iterable[float]
) -> float:
    costs = [_finite("base bare-module cost", c) for c in base_bare_module_costs]
    total = _finite("total module cost", total_module) + _finite(
        "grassroots_factor", factor
    ) * _fsum("base bare-module cost", costs)
    return _finite("the grass-roots cost", total)


def _column_height(spacing: float, trays: int, top: float, bottom: float) -> float:
    if isinstance(trays, bool) or not isinstance(trays, int) or trays < 1:
        raise MetricsError(f"trays must be a whole number >= 1, got {trays!r}")
    return (
        _positive("tray_spacing_m", spacing) * trays
        + _finite("column_top_allowance_m", top)
        + _finite("column_bottom_allowance_m", bottom)
    )


def _annualized(crf: float, capex: float) -> float:
    return _finite("crf", crf) * _finite("capex", capex)


def _straight_line(capex: float, salvage: float, n_dep: float) -> float:
    return (_finite("capex", capex) - _finite("salvage", salvage)) / _positive(
        "n_dep", n_dep
    )


def _tac(crf: float, capex: float, opex: float) -> float:
    return _annualized(crf, capex) + _finite("opex", opex)


def _per_tonne_USD(cost_MUSD_y: float, tonnes_per_year: float) -> float:
    per_tonne = _finite("cost", cost_MUSD_y) / _positive(
        "tonnes_per_year", tonnes_per_year
    )
    return _finite("the cost per tonne", per_tonne * _USD_PER_MUSD)


def _check_settings(settings: Any) -> None:
    if not isinstance(settings, Mapping):
        raise MetricsError(
            "settings must be the dict of settings_resolved.json "
            f"(LoadedSettings.data), got {type(settings).__name__}"
        )


def _scalar(settings: Mapping[str, Any], *path: str) -> tuple[Any, Any]:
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


def finite(name: str, value: Any) -> float:
    return _finite(name, value)


def positive(name: str, value: Any) -> float:
    return _positive(name, value)


def _checked_drive_efficiency(value: float) -> float:
    eff = _positive("drive efficiency", value)
    if eff > 1.0:
        raise MetricsError(f"drive efficiency must be in (0, 1], got {value!r}")
    return eff


def purchased_electricity_kW(power_kW: float, drive_efficiency: float) -> float:
    eff = _checked_drive_efficiency(drive_efficiency)
    return _finite(
        "purchased electricity (kW)", abs(_finite("power_kW", power_kW)) / eff
    )


def setting_value(settings: Mapping[str, Any], *path: str) -> tuple[Any, Any]:
    return _scalar(settings, *path)


def setting_number(settings: Mapping[str, Any], *path: str) -> float:
    return _number(settings, *path)


def wide_row(settings: Mapping[str, Any], section: str, name: str) -> Mapping | None:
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
    value = row.get(column)
    if value is None:
        return None
    return _finite(f"{path}.{column}", value)


def utility_family(name: str) -> str:
    family = UTILITY_FAMILIES.get(name)
    if family is None:
        raise MetricsError(
            f"{name!r} is not a utility row; the rows are {', '.join(UTILITY_FAMILIES)}"
        )
    return family


def convert_heating_value(
    energy: float, from_basis: str, to_basis: str, ncv_over_gcv: float | None
) -> float:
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


@dataclass(frozen=True)
class PurchasedCost:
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
    row = correlation_row(settings, equipment_class)
    return _purchased(settings, row, size, size_unit)


@dataclass(frozen=True)
class CostItem:
    key: str
    equipment_class: str
    size: float
    size_unit: str


@dataclass(frozen=True)
class ItemCost:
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
    f_p = 1.0
    b1, b2 = _row_number(row, "B1"), _row_number(row, "B2")
    f_m = _row_number(row, "F_M")
    f_bm = _positive(
        f"the bare-module factor B1 + B2 F_M F_P of {equipment_class!r}",
        _bare_module_factor(b1, b2, f_m, f_p),
    )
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
    try:
        _check_settings(settings)
        return _item(settings, item)
    except MetricsError as exc:
        key = getattr(item, "key", None)
        raise MetricsError(f"item {key!r}: {exc}") from exc


@dataclass(frozen=True)
class CapexResult:
    items: tuple[ItemCost, ...]
    contingency_fee_factor: float
    total_module_USD: float
    base_bare_module_sum_USD: float

    @property
    def capex_MUSD(self) -> float:
        return self.total_module_USD / _USD_PER_MUSD

    def item(self, key: str) -> ItemCost:
        for entry in self.items:
            if entry.key == key:
                return entry
        raise MetricsError(f"no item {key!r}")

    def flags(self) -> dict[str, tuple[str, ...]]:
        return {entry.key: entry.flags for entry in self.items}

    def as_json(self) -> dict[str, Any]:
        return {
            "capex_MUSD": self.capex_MUSD,
            "capex_by_unit_MUSD": {entry.key: entry.as_json() for entry in self.items},
        }


def capex(settings: Mapping[str, Any], items: Sequence[CostItem]) -> CapexResult:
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


@dataclass(frozen=True)
class ColumnSize:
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
        return {"height_m": self.height_m}


def column_size(
    settings: Mapping[str, Any], *, n_stages: int, has_condenser_or_reboiler: bool
) -> ColumnSize:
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


def production_t_y(settings: Mapping[str, Any]) -> float:
    value, unit = _scalar(settings, "run", "production_target")
    value = _positive("run.production_target", value)
    if unit == "t/y":
        return value
    hours = _positive(
        "run.operating_hours", _number(settings, "run", "operating_hours")
    )
    return value * hours / 1000.0


def _price_years(
    settings: Mapping[str, Any], prices_used: Sequence[str]
) -> tuple[tuple[int, ...], bool]:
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


_REGISTERED_COSTING: Mapping[str, Any] | None = None


def register_costing(costing: Mapping[str, Any]) -> None:
    global _REGISTERED_COSTING
    if not isinstance(costing, Mapping):
        raise MetricsError(f"a registered costing is a mapping, got {costing!r}")
    _REGISTERED_COSTING = costing


def registered_costing() -> Mapping[str, Any] | None:
    return _REGISTERED_COSTING
