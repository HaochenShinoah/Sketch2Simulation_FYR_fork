"""Catalogue of the settings workbook: sheets, Tables, keys and columns.

One catalogue describes ``optim_settings.xlsx`` (MANIFEST_SCHEMAS.md section
10): every long-form key with its kind, the units its unit cell may hold,
whether it is required and where it lands in ``settings_resolved.json``, and
every column of the wide Tables. The reader (:mod:`.workbook`) refuses cells
against it, the pydantic model (:mod:`.model`) is generated from it, and the
template's ``readme`` sheet is rendered from it (:func:`readme_rows`).

Nothing here is a default value: the shipped defaults live only in the
template workbook (rule 7 of the plan). A key's ``lower`` / ``upper`` limits
are the relations the plan fixes (0 <= interest rate < 1, operating hours <=
8760) and the signs a quantity cannot change; the ranges a user may edit are
the ``min`` / ``max`` cells of each long-form row.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Literal

HISTORICAL_LOADER_VERSION = "0.2"
LOADER_VERSION = "0.3"

CAPEX_TABLES: dict[str, str] = {
    "tbl_capex_items": "items",
    "tbl_capex_pressure": "pressure_branches",
    "tbl_capex_sizing": "sizing",
}
CAPEX_FORMS = ("equation_a4", "direct_module", "fired_heater", "sieve_trays")
CAPEX_U_UNIT = "W/(m²·K)"
TEMPLATE_CAPEX_QUANTITIES = (
    "overall_heat_transfer_coefficient",
    "working_fill_fraction",
)
TEMPLATE_CAPEX_UNITS = (CAPEX_U_UNIT, "fraction")
STUDY_SIZING_UNITS = {
    "liquid_holdup_time": "min",
    "reference_shell_diameter": "m",
    "overall_to_bed_length_ratio": "-",
}
CAPEX_QUANTITIES = (*TEMPLATE_CAPEX_QUANTITIES, *STUDY_SIZING_UNITS)
CAPEX_SIZING_BASES = (
    "worked",
    "conditional",
    "generic_preliminary",
    "project_assumption",
    "unresolved",
)


Kind = Literal["number", "integer", "text", "run_name", "date", "flag"]

SHEETS: tuple[str, ...] = (
    "readme",
    "run",
    "economics",
    "utilities",
    "prices",
    "emissions",
    "sizing",
    "correlations",
    "optimizer",
)
DATA_SHEETS: tuple[str, ...] = SHEETS[1:]

# Columns of every long-form Table (one row per parameter).
LONG_COLUMNS: tuple[str, ...] = (
    "key",
    "value",
    "unit",
    "category",
    "required",
    "min",
    "max",
    "source",
    "source_year",
    "note",
)

# Sheets whose long-form rows need no source (run inputs set by the user).
SHEETS_WITHOUT_SOURCES: frozenset[str] = frozenset({"run"})

RUN_NAME_PATTERN = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._-]{0,63}$")
WINDOWS_RESERVED_NAMES = frozenset(
    {"con", "prn", "aux", "nul"}
    | {f"com{i}" for i in range(1, 10)}
    | {f"lpt{i}" for i in range(1, 10)}
)
MATERIAL_PATTERN = re.compile(r"^[a-z][a-z0-9_]*$")
EMISSION_STREAM_PATTERN = re.compile(
    r"^(?:[a-z][a-z0-9_]*_combustion|grid_electricity|process_vent)$"
)
DATE_TEXT_PATTERN = re.compile(r"^\d{4}(?:-\d{2}(?:-\d{2})?)?$")


def norm(text: str) -> str:
    """Normalize a key for matching and duplicate detection (case, whitespace)."""
    return " ".join(text.split()).casefold()


def norm_unit(text: str) -> str:
    """Normalize a unit cell: whitespace runs collapse; case is kept."""
    return " ".join(text.split())


@dataclass(frozen=True)
class Limits:
    """Hard limits a value must satisfy whatever the workbook's min / max say."""

    lower: float | None = None
    lower_strict: bool = False
    upper: float | None = None
    upper_strict: bool = False

    def violated_by(self, value: float) -> str | None:
        if self.lower is not None:
            if value < self.lower or (self.lower_strict and value == self.lower):
                return f"must be {'>' if self.lower_strict else '>='} {self.lower:g}"
        if self.upper is not None:
            if value > self.upper or (self.upper_strict and value == self.upper):
                return f"must be {'<' if self.upper_strict else '<='} {self.upper:g}"
        return None

    def text(self) -> str:
        parts = []
        if self.lower is not None:
            parts.append(f"{'>' if self.lower_strict else '>='} {self.lower:g}")
        if self.upper is not None:
            parts.append(f"{'<' if self.upper_strict else '<='} {self.upper:g}")
        return " and ".join(parts)


NO_LIMITS = Limits()
POSITIVE = Limits(lower=0, lower_strict=True)
NON_NEGATIVE = Limits(lower=0)
FRACTION = Limits(lower=0, upper=1)
OPEN_FRACTION = Limits(lower=0, lower_strict=True, upper=1)
AT_LEAST_ONE = Limits(lower=1)


@dataclass(frozen=True)
class KeySpec:
    """One row of a long-form Table."""

    sheet: str
    key: str
    kind: Kind
    units: tuple[str, ...]
    required: bool
    path: tuple[str, ...]
    meaning: str
    limits: Limits = NO_LIMITS

    @property
    def row_id(self) -> str:
        """The workbook row as questions and ``blank_required`` name it."""
        return f"{self.sheet}.{self.key}"

    @property
    def is_numeric(self) -> bool:
        return self.kind in ("number", "integer")


@dataclass(frozen=True)
class ColumnSpec:
    """One column of a wide Table."""

    name: str
    kind: Kind
    meaning: str
    required: bool = False
    choices: tuple[str, ...] = ()
    limits: Limits = NO_LIMITS


@dataclass(frozen=True)
class TableSpec:
    """One Excel Table of the workbook."""

    sheet: str
    name: str
    form: Literal["long", "wide"]
    meaning: str
    columns: tuple[ColumnSpec, ...] = ()
    key_columns: tuple[str, ...] = ("key",)
    caption: str = ""

    @property
    def column_names(self) -> tuple[str, ...]:
        if self.form == "long":
            return LONG_COLUMNS
        return tuple(c.name for c in self.columns)

    def column(self, name: str) -> ColumnSpec:
        for c in self.columns:
            if c.name == name:
                return c
        raise KeyError(name)


def _key(sheet, key, kind, units, required, path, meaning, limits=NO_LIMITS):
    return KeySpec(
        sheet, key, kind, tuple(units), required, tuple(path), meaning, limits
    )


# --------------------------------------------------------------------------
# Long-form keys
# --------------------------------------------------------------------------

KEYS: tuple[KeySpec, ...] = (
    # run sheet: the run inputs (plan section 6)
    _key(
        "run",
        "run_name",
        "run_name",
        (),
        True,
        ("run", "run_name"),
        "Name of the run and of its folder runs/<run_name>/ (A11d). Letters, "
        "digits, '.', '_' and '-', starting with a letter or digit, at most 64 "
        "characters. C0 refuses a blank run name (decided 2026-11-12).",
    ),
    _key(
        "run",
        "production_target",
        "number",
        ("t/y", "kg/h"),
        True,
        ("run", "production_target"),
        "Production rate of the target product, in the unit of the unit cell.",
        POSITIVE,
    ),
    _key(
        "run",
        "product_name",
        "text",
        (),
        True,
        ("run", "product_name"),
        "The target product as named on the drawing or in its description.",
    ),
    _key(
        "run",
        "purity_min",
        "number",
        ("mol fraction",),
        True,
        ("run", "purity_min"),
        "Minimum mole fraction of the product in the product stream. A blank "
        "cell goes to the Knowledge Agent C1.1, which supplies the standard "
        "grade with a source or stops the run.",
        OPEN_FRACTION,
    ),
    _key(
        "run",
        "operating_hours",
        "number",
        ("h/y",),
        True,
        ("run", "operating_hours"),
        "Operating hours per year.",
        Limits(lower=0, lower_strict=True, upper=8760),
    ),
    _key(
        "run",
        "notes",
        "text",
        (),
        False,
        ("run", "notes"),
        "Optional free-text design notes (feed conditions, known reaction "
        "data, limits) for the design-basis agents.",
    ),
    _key(
        "run",
        "weight_capex",
        "number",
        ("-",),
        True,
        ("run", "weights", "capex_MUSD"),
        "Weight of CapEx in the recommendation of F1 and F2; never an input "
        "of the search.",
        NON_NEGATIVE,
    ),
    _key(
        "run",
        "weight_opex",
        "number",
        ("-",),
        True,
        ("run", "weights", "opex_MUSD_y"),
        "Weight of OpEx in the recommendation of F1 and F2; never an input "
        "of the search.",
        NON_NEGATIVE,
    ),
    _key(
        "run",
        "weight_co2e",
        "number",
        ("-",),
        True,
        ("run", "weights", "co2e_kg_t"),
        "Weight of CO2e per tonne in the recommendation of F1 and F2; never "
        "an input of the search.",
        NON_NEGATIVE,
    ),
    _key(
        "run",
        "region",
        "text",
        (),
        True,
        ("run", "region"),
        "Selects the rows of the prices sheet and the grid-electricity row of "
        "the emissions sheet (one region across both).",
    ),
    _key(
        "run",
        "answers_file",
        "text",
        (),
        False,
        ("run", "answers_file"),
        "Optional: the filled answers.json of a stopped run, named on the "
        "re-run; blank on a first run (MANIFEST_SCHEMAS.md section 11).",
    ),
    # economics sheet: cost basis and the set values of decision 12
    _key(
        "economics",
        "cost_year",
        "integer",
        ("year",),
        True,
        ("economics", "cost_year"),
        "Cost year: CapEx is indexed to it by CEPCI, and a price dated in "
        "another year is recorded in basis_flags.",
    ),
    _key(
        "economics",
        "cepci_target",
        "number",
        ("-",),
        True,
        ("economics", "cepci_target"),
        "CEPCI of the cost year; each correlation row is indexed from its own "
        "CEPCI to this value.",
        POSITIVE,
    ),
    _key(
        "economics",
        "contingency_fee_factor",
        "number",
        ("-",),
        True,
        ("economics", "contingency_fee_factor"),
        "Total module cost = factor x sum of the bare-module costs.",
        Limits(lower=1),
    ),
    _key(
        "economics",
        "grassroots_factor",
        "number",
        ("-",),
        True,
        ("economics", "grassroots_factor"),
        "Grass-roots cost = total module cost + factor x sum of the base "
        "bare-module costs; reported, never optimized.",
        NON_NEGATIVE,
    ),
    _key(
        "economics",
        "interest_rate",
        "number",
        ("1/y",),
        True,
        ("economics", "interest_rate"),
        "Real interest rate i of the derived annualized columns (CRF); never "
        "an input of the search.",
        Limits(lower=0, upper=1, upper_strict=True),
    ),
    _key(
        "economics",
        "n_life",
        "integer",
        ("y",),
        True,
        ("economics", "n_life"),
        "Plant life n of the capital recovery factor.",
        AT_LEAST_ONE,
    ),
    _key(
        "economics",
        "n_dep",
        "integer",
        ("y",),
        True,
        ("economics", "n_dep"),
        "Straight-line depreciation period; at most n_life.",
        AT_LEAST_ONE,
    ),
    _key(
        "economics",
        "salvage_MUSD",
        "number",
        ("MUSD",),
        True,
        ("economics", "salvage_MUSD"),
        "Salvage value at the end of the depreciation period.",
        NON_NEGATIVE,
    ),
    _key(
        "economics",
        "n_payback",
        "number",
        ("y",),
        True,
        ("economics", "n_payback"),
        "Payback period of the report's payback cell (F2 only).",
        POSITIVE,
    ),
    _key(
        "economics",
        "tax_rate",
        "number",
        ("-",),
        False,
        ("economics", "tax_rate"),
        "Optional; unused this round.",
        Limits(lower=0, upper=1, upper_strict=True),
    ),
    # sizing sheet: scalar sizing constants (plan section 7.3)
    _key(
        "sizing",
        "tray_spacing_m",
        "number",
        ("m",),
        True,
        ("sizing", "tray_spacing_m"),
        "Tray spacing: column height = spacing x real trays + the two allowances, "
        "with real trays = ceil(stages / tray efficiency).",
        POSITIVE,
    ),
    _key(
        "sizing",
        "column_top_allowance_m",
        "number",
        ("m",),
        True,
        ("sizing", "column_top_allowance_m"),
        "Column height above the top tray.",
        NON_NEGATIVE,
    ),
    _key(
        "sizing",
        "column_bottom_allowance_m",
        "number",
        ("m",),
        True,
        ("sizing", "column_bottom_allowance_m"),
        "Column height below the bottom tray.",
        NON_NEGATIVE,
    ),
    _key(
        "sizing",
        "flooding_fraction",
        "number",
        ("-",),
        True,
        ("sizing", "flooding_fraction"),
        "Design vapour velocity as a fraction of the flooding velocity.",
        OPEN_FRACTION,
    ),
    _key(
        "sizing",
        "tray_efficiency_distillation",
        "number",
        ("-",),
        True,
        ("sizing", "tray_efficiency_distillation"),
        "Overall tray efficiency of distillation columns: real trays = ceil(stages "
        "/ efficiency), counting the stages of the tray section (condenser and "
        "reboiler excluded). A set value, never a search variable (W13).",
        OPEN_FRACTION,
    ),
    _key(
        "sizing",
        "tray_efficiency_absorption",
        "number",
        ("-",),
        True,
        ("sizing", "tray_efficiency_absorption"),
        "Overall tray efficiency of gas absorbers and strippers: real trays = "
        "ceil(stages / efficiency). A set value, never a search variable (W13).",
        OPEN_FRACTION,
    ),
    _key(
        "sizing",
        "vessel_L_over_D",
        "number",
        ("-",),
        True,
        ("sizing", "vessel_L_over_D"),
        "Length-to-diameter ratio of vessels.",
        POSITIVE,
    ),
    _key(
        "sizing",
        "holdup_min_reflux",
        "number",
        ("min",),
        True,
        ("sizing", "holdup_min_reflux"),
        "Liquid hold-up time of reflux drums.",
        POSITIVE,
    ),
    _key(
        "sizing",
        "holdup_min_feed",
        "number",
        ("min",),
        True,
        ("sizing", "holdup_min_feed"),
        "Hold-up time of feed and flash drums.",
        POSITIVE,
    ),
    _key(
        "sizing",
        "design_pressure_margin_fraction",
        "number",
        ("-",),
        True,
        ("sizing", "design_pressure_margin_fraction"),
        "Design pressure margin as a fraction of the operating pressure; the "
        "larger of the two margins applies.",
        NON_NEGATIVE,
    ),
    _key(
        "sizing",
        "design_pressure_margin_kPa",
        "number",
        ("kPa",),
        True,
        ("sizing", "design_pressure_margin_kPa"),
        "Design pressure margin in kPa; the larger of the two margins applies.",
        NON_NEGATIVE,
    ),
    _key(
        "sizing",
        "dT_min_C",
        "number",
        ("K",),
        True,
        ("sizing", "dT_min_C"),
        "Minimum approach temperature difference of C2's utility rule (a heuristic); "
        "a difference, so K and °C are the same number.",
        POSITIVE,
    ),
    _key(
        "sizing",
        "refrigeration_cop_fraction",
        "number",
        ("-",),
        True,
        ("sizing", "refrigeration_cop_fraction"),
        "COP of refrigeration as a fraction of the Carnot COP.",
        OPEN_FRACTION,
    ),
    _key(
        "sizing",
        "primary_energy_factor_electricity",
        "number",
        ("-",),
        True,
        ("sizing", "primary_energy_factor_electricity"),
        "Primary energy per unit of electricity (reporting only).",
        POSITIVE,
    ),
    _key(
        "sizing",
        "electric_drive_efficiency_compressor",
        "number",
        ("-",),
        True,
        ("sizing", "electric_drive_efficiency_compressor"),
        "Electric-drive efficiency used to convert compressor shaft power to electricity drawn.",
        OPEN_FRACTION,
    ),
    _key(
        "sizing",
        "electric_drive_efficiency_pump",
        "number",
        ("-",),
        True,
        ("sizing", "electric_drive_efficiency_pump"),
        "Electric-drive efficiency used to convert pump shaft power to electricity drawn.",
        OPEN_FRACTION,
    ),
    # optimizer sheet (plan section 7.1)
    _key(
        "optimizer",
        "solve_budget",
        "integer",
        ("-",),
        True,
        ("optimizer", "solve_budget"),
        "Search rows a search may store (origins base, screening, init, "
        "backbone, densify); check rows are not counted (B2).",
        AT_LEAST_ONE,
    ),
    _key(
        "optimizer",
        "morris_r",
        "integer",
        ("-",),
        True,
        ("optimizer", "morris_r"),
        "Morris trajectories of the screening phase.",
        Limits(lower=2),
    ),
    _key(
        "optimizer",
        "sobol_factor",
        "integer",
        ("-",),
        True,
        ("optimizer", "sobol_factor"),
        "The initial design has sobol_factor x (d + 1) points for the d "
        "variables kept after screening.",
        AT_LEAST_ONE,
    ),
    _key(
        "optimizer",
        "backbone_evals_per_run",
        "integer",
        ("-",),
        True,
        ("optimizer", "backbone_evals_per_run"),
        "COBYQA calls per backbone run, a start served from the ledger included (B2).",
        AT_LEAST_ONE,
    ),
    _key(
        "optimizer",
        "augmentation_delta",
        "number",
        ("-",),
        True,
        ("optimizer", "augmentation_delta"),
        "Augmentation weight of the augmented single-objective minima.",
        POSITIVE,
    ),
    _key(
        "optimizer",
        "cap_fraction_capex",
        "number",
        ("-",),
        True,
        ("optimizer", "cap_fraction_capex"),
        "CapEx cap of the capped backbone runs, as a fraction of the way from "
        "the ideal to the nadir.",
        Limits(lower=0, lower_strict=True, upper=1, upper_strict=True),
    ),
    _key(
        "optimizer",
        "cobyqa_radius_init",
        "number",
        ("-",),
        True,
        ("optimizer", "cobyqa_radius_init"),
        "Initial trust-region radius of COBYQA, in scaled variables.",
        OPEN_FRACTION,
    ),
    _key(
        "optimizer",
        "cobyqa_radius_final",
        "number",
        ("-",),
        True,
        ("optimizer", "cobyqa_radius_final"),
        "Final trust-region radius of COBYQA, in scaled variables; below "
        "cobyqa_radius_init.",
        POSITIVE,
    ),
    _key(
        "optimizer",
        "hv_plateau_pct",
        "number",
        ("%",),
        True,
        ("optimizer", "stopping", "hv_plateau_pct"),
        "Plateau rule: the search stops when the hypervolume rises by less "
        "than this percentage across hv_window feasible densify rows (A14a).",
        POSITIVE,
    ),
    _key(
        "optimizer",
        "hv_window",
        "integer",
        ("-",),
        True,
        ("optimizer", "stopping", "hv_window"),
        "Window of the plateau rule, in feasible densify rows.",
        AT_LEAST_ONE,
    ),
    _key(
        "optimizer",
        "eval_timeout_s",
        "number",
        ("s",),
        True,
        ("optimizer", "eval_timeout_s"),
        "Per-point timeout of HysysSession (B7); fixed at M1 as a multiple of "
        "the slowest failed solve measured.",
        POSITIVE,
    ),
    _key(
        "optimizer",
        "seed",
        "integer",
        ("-",),
        True,
        ("optimizer", "seed"),
        "Random seed of the search.",
        NON_NEGATIVE,
    ),
)

KEYS_BY_ROW_ID: dict[str, KeySpec] = {k.row_id: k for k in KEYS}


def keys_of(sheet: str) -> tuple[KeySpec, ...]:
    return tuple(k for k in KEYS if k.sheet == sheet)


# --------------------------------------------------------------------------
# Utilities: one row per utility, price method fixed per row (schemas sec. 10)
# --------------------------------------------------------------------------


@dataclass(frozen=True)
class UtilityRule:
    """What the pydantic model fixes for one row of the utilities sheet."""

    price_method: str | None
    price_units: tuple[str, ...]
    family: Literal[
        "steam", "cooling_water", "refrigeration", "electricity", "fired_heat"
    ]
    needs_tag: bool = True


UV = "ulrich_vasudevan"
MARKET = "market"
UTILITY_RULES: dict[str, UtilityRule] = {
    "LP Steam": UtilityRule(UV, ("USD/kg",), "steam"),
    "MP Steam": UtilityRule(UV, ("USD/kg",), "steam"),
    "HP Steam": UtilityRule(UV, ("USD/kg",), "steam"),
    "Cooling Water": UtilityRule(UV, ("USD/m3",), "cooling_water"),
    "Refrigeration": UtilityRule(UV, ("USD/kJ",), "refrigeration"),
    "Electricity": UtilityRule(MARKET, ("USD/kWh",), "electricity", needs_tag=False),
    "Fired Heat": UtilityRule(None, (), "fired_heat"),
}
UV_CONSTANTS: tuple[str, ...] = ("a0", "a1", "ax", "at", "b0", "b1", "by", "bt")

HEATING_VALUES = ("NCV", "HHV")


def _col(name, kind, meaning, required=False, choices=(), limits=NO_LIMITS):
    return ColumnSpec(name, kind, meaning, required, tuple(choices), limits)


# --------------------------------------------------------------------------
# Tables
# --------------------------------------------------------------------------

TABLES: tuple[TableSpec, ...] = (
    TableSpec(
        "run", "tbl_run", "long", "Run inputs (plan section 6).", caption="Run inputs"
    ),
    TableSpec(
        "economics",
        "tbl_economics",
        "long",
        "Cost basis and the economic set values of decision 12.",
        caption="Cost basis and economic parameters",
    ),
    TableSpec(
        "economics",
        "tbl_annualization_sensitivity",
        "wide",
        "Sensitivity rows of the derived annualized columns (report only).",
        columns=(
            _col("label", "text", "Name of the sensitivity row.", True),
            _col(
                "interest_rate",
                "number",
                "Real interest rate, fraction per year.",
                True,
                limits=Limits(lower=0, upper=1, upper_strict=True),
            ),
            _col("n_life", "integer", "Plant life, years.", True, limits=AT_LEAST_ONE),
            _col("source", "text", "Source of the row.", True),
            _col("source_year", "integer", "Year of the source.", True),
        ),
        key_columns=("label",),
        caption="Annualization sensitivity (report only)",
    ),
    TableSpec(
        "economics",
        "tbl_reference_carbon_prices",
        "wide",
        "Reference carbon prices the report compares the implied carbon price "
        "of every front point with (F2 only).",
        columns=(
            _col("label", "text", "Name of the reference price.", True),
            _col(
                "value",
                "number",
                "Price in the row's currency per t CO2e.",
                True,
                limits=POSITIVE,
            ),
            _col(
                "unit",
                "text",
                "Currency per tonne of CO2e.",
                True,
                choices=("EUR/t CO2e", "GBP/t CO2e", "USD/t CO2e"),
            ),
            _col(
                "fx_to_USD",
                "number",
                "USD per unit of the row's currency (1 for USD rows).",
                True,
                limits=POSITIVE,
            ),
            _col(
                "fx_date",
                "date",
                "Date or period of the exchange rate (YYYY, YYYY-MM or YYYY-MM-DD).",
                True,
            ),
            _col("year", "integer", "Year the price refers to.", True),
            _col(
                "basis",
                "text",
                "Allowance price, or appraisal value (used with a 3 % social "
                "discount rate).",
                True,
            ),
            _col("source", "text", "Publisher of the price and of the rate.", True),
        ),
        key_columns=("label",),
        caption="Reference carbon prices (report only)",
    ),
    TableSpec(
        "utilities",
        "tbl_utilities",
        "wide",
        "One row per utility; the price method is fixed per row.",
        columns=(
            _col(
                "utility",
                "text",
                "Utility name (fixed set of rows).",
                True,
                choices=tuple(UTILITY_RULES),
            ),
            _col(
                "hysys_utility_tag",
                "text",
                "HYSYS utility name E2 joins on (blank only for Electricity).",
            ),
            _col(
                "price_method",
                "text",
                "Fixed per row: ulrich_vasudevan for steam, cooling water and "
                "refrigeration, market for electricity, blank for Fired Heat.",
                choices=(UV, MARKET),
            ),
            _col("supply_T_C", "number", "Supply temperature, °C."),
            _col("return_T_C", "number", "Return temperature, °C."),
            _col(
                "pressure_barg",
                "number",
                "Steam pressure Y of the b term, barg.",
                limits=POSITIVE,
            ),
            _col("a0", "number", "Ulrich-Vasudevan a = a0 + a1 X^ax T^at."),
            _col("a1", "number", "Ulrich-Vasudevan a = a0 + a1 X^ax T^at."),
            _col("ax", "number", "Exponent of the capacity X in a."),
            _col("at", "number", "Exponent of the temperature T (K) in a."),
            _col("b0", "number", "Ulrich-Vasudevan b = b0 + b1 Y^by T^bt."),
            _col("b1", "number", "Ulrich-Vasudevan b = b0 + b1 Y^by T^bt."),
            _col("by", "number", "Exponent of the steam pressure Y in b."),
            _col("bt", "number", "Exponent of the temperature T (K) in b."),
            _col(
                "x_quantity",
                "text",
                "The plant capacity X of the a term, with its unit.",
            ),
            _col(
                "x_min",
                "number",
                "Lower end of the validity range of X.",
                limits=NON_NEGATIVE,
            ),
            _col(
                "x_max",
                "number",
                "Upper end of the validity range of X.",
                limits=POSITIVE,
            ),
            _col(
                "price", "number", "Dated market price (market rows).", limits=POSITIVE
            ),
            _col(
                "unit",
                "text",
                "Unit of the utility's price (USD/kg steam, USD/m3 cooling "
                "water, USD/kJ refrigeration, USD/kWh electricity).",
            ),
            _col(
                "efficiency",
                "number",
                "Boiler efficiency (steam rows) or furnace efficiency (Fired Heat).",
                limits=OPEN_FRACTION,
            ),
            _col(
                "heating_value",
                "text",
                "Heating-value basis of the efficiency (NCV or HHV).",
                choices=HEATING_VALUES,
            ),
            _col(
                "latent_heat_kJ_kg",
                "number",
                "Steam latent heat in kJ/kg.",
                limits=POSITIVE,
            ),
            _col(
                "heat_capacity_kJ_kgK",
                "number",
                "Cooling-water specific heat capacity in kJ/(kg K).",
                limits=POSITIVE,
            ),
            _col(
                "density_kg_m3",
                "number",
                "Cooling-water density in kg/m3.",
                limits=POSITIVE,
            ),
            _col("source", "text", "Sources of the row.", True),
            _col("source_year", "integer", "Year of the source.", True),
        ),
        key_columns=("utility",),
        caption="Utilities",
    ),
    TableSpec(
        "prices",
        "tbl_prices",
        "wide",
        "One row per material and region; a required material with a blank "
        "value or no row is a question for C1.1.",
        columns=(
            _col(
                "material",
                "text",
                "Material id in lower case: letters, digits and '_' (for "
                "example natural_gas).",
                True,
            ),
            _col(
                "role",
                "text",
                "raw_material, by_product or fuel.",
                True,
                choices=("raw_material", "by_product", "fuel"),
            ),
            _col(
                "value", "number", "Price; blank for C1.1 to fill.", limits=NON_NEGATIVE
            ),
            _col("unit", "text", "USD/t or USD/GJ.", True, choices=("USD/t", "USD/GJ")),
            _col(
                "heating_value",
                "text",
                "HHV or NCV; required on a USD/GJ row.",
                choices=HEATING_VALUES,
            ),
            _col(
                "basis",
                "text",
                "annual average, spot or contract.",
                choices=("annual average", "spot", "contract"),
            ),
            _col("source_year", "integer", "Year the price refers to."),
            _col("region", "text", "Region the price applies to.", True),
            _col("source", "text", "Source of the price."),
        ),
        key_columns=("material", "region"),
        caption="Prices",
    ),
    TableSpec(
        "emissions",
        "tbl_emissions",
        "wide",
        "One row per emission factor: fuel combustion (region global), grid "
        "electricity (one row per region), process vent.",
        columns=(
            _col(
                "stream",
                "text",
                "<fuel>_combustion (the fuel's material id + _combustion), "
                "grid_electricity or process_vent.",
                True,
            ),
            _col(
                "region",
                "text",
                "global for fuel factors; a region for the grid.",
                True,
            ),
            _col("value", "number", "Emission factor.", True, limits=NON_NEGATIVE),
            _col(
                "unit",
                "text",
                "kg CO2e/GJ or kg CO2e/kWh.",
                True,
                choices=("kg CO2e/GJ", "kg CO2e/kWh"),
            ),
            _col(
                "basis",
                "text",
                "NCV or HHV (fuel rows); location-based (grid).",
                True,
                choices=("NCV", "HHV", "location-based"),
            ),
            _col(
                "ncv_over_gcv",
                "number",
                "Net over gross calorific value of the fuel (fuel rows).",
                limits=OPEN_FRACTION,
            ),
            _col("year", "integer", "Year of the factor.", True),
            _col("revision", "text", "Revision or edition of the source."),
            _col("gwp_basis", "text", "GWP basis, for example AR5 GWP100.", True),
            _col("source", "text", "Source of the factor.", True),
        ),
        key_columns=("stream", "region"),
        caption="Emission factors",
    ),
    TableSpec(
        "emissions",
        "tbl_heating_values",
        "wide",
        "Heating values of gas-phase components on a common HHV or NCV basis.",
        columns=(
            _col("component", "text", "HYSYS component name.", True),
            _col(
                "value",
                "number",
                "Component molar heating value.",
                True,
                limits=POSITIVE,
            ),
            _col(
                "unit", "text", "Unit of the heating value.", True, choices=("kJ/mol",)
            ),
            _col(
                "basis",
                "text",
                "Common heating-value basis for these components.",
                True,
                choices=HEATING_VALUES,
            ),
            _col(
                "source",
                "text",
                "Source of the heating value, including the component phase.",
                True,
            ),
            _col(
                "source_year",
                "integer",
                "Year of the source measurement or calculation.",
                True,
            ),
        ),
        key_columns=("component",),
        caption="Heating values of components",
    ),
    TableSpec(
        "sizing",
        "tbl_sizing",
        "long",
        "Sizing constants (plan section 7.3).",
        caption="Sizing constants",
    ),
    TableSpec(
        "sizing",
        "tbl_u_by_service",
        "wide",
        "Overall heat-transfer coefficient by service: area A = Q / (U F dT_lm).",
        columns=(
            _col("service", "text", "Exchanger service.", True),
            _col(
                "U_W_m2K",
                "number",
                "Overall heat-transfer coefficient, W/m2K.",
                True,
                limits=POSITIVE,
            ),
            _col("source", "text", "Source of the value.", True),
            _col("source_year", "integer", "Year of the source.", True),
        ),
        key_columns=("service",),
        caption="U by service",
    ),
    TableSpec(
        "correlations",
        "tbl_correlations",
        "wide",
        "Purchased-cost correlations, one row per Turton Appendix A entry: "
        "log10 Cp0 = K1 + K2 log10 S + K3 (log10 S)^2; F_P from C1-C3 (Eq. A.3); "
        "bare module Cp0 (B1 + B2 F_M F_P) for exchangers, vessels and pumps "
        "(Eq. A.4). Not in these columns: the F_P of process vessels and towers "
        "(Eq. A.2, from diameter and pressure; Table A.2 gives them no C1-C3) and "
        "the F_BM of the other equipment (the forms of Table A.5 with Figure A.19, "
        "or Table A.7) (4th ed., checked in the full text on 2026-11-26).",
        columns=(
            _col("equipment_class", "text", "Equipment class and type.", True),
            _col("size_basis", "text", "Size attribute S.", True),
            _col("size_unit", "text", "Unit of S.", True),
            _col(
                "s_min",
                "number",
                "Lower end of the validity range of S.",
                True,
                limits=POSITIVE,
            ),
            _col(
                "s_max",
                "number",
                "Upper end of the validity range of S.",
                True,
                limits=POSITIVE,
            ),
            _col("K1", "number", "Purchased-cost constant K1.", True),
            _col("K2", "number", "Purchased-cost constant K2.", True),
            _col("K3", "number", "Purchased-cost constant K3.", True),
            _col("C1", "number", "Pressure-factor constant C1 (blank: F_P = 1)."),
            _col("C2", "number", "Pressure-factor constant C2."),
            _col("C3", "number", "Pressure-factor constant C3."),
            _col("B1", "number", "Bare-module constant B1."),
            _col("B2", "number", "Bare-module constant B2."),
            _col("F_M", "number", "Material factor.", limits=POSITIVE),
            _col("cost_year", "integer", "Cost year of the correlation.", True),
            _col(
                "cepci",
                "number",
                "CEPCI of the correlation's basis.",
                True,
                limits=POSITIVE,
            ),
            _col("source", "text", "Table and edition.", True),
            _col("note", "text", "Remarks (validity, material, check status)."),
        ),
        key_columns=("equipment_class",),
        caption="Purchased-cost correlations",
    ),
    TableSpec(
        "correlations",
        "tbl_capex_items",
        "wide",
        "Purchased items and cited material and base-condition factors for a named scope.",
        columns=(
            _col("scope", "text", "The equipment scope: the name of a study.", True),
            _col("item", "text", "One purchase in that scope.", True),
            _col(
                "equipment_class",
                "text",
                "Exact purchased-cost class from tbl_correlations.",
                True,
            ),
            _col("material", "text", "Construction or drive subtype.", True),
            _col(
                "form",
                "text",
                "The applicable Turton module form.",
                True,
                choices=CAPEX_FORMS,
            ),
            _col("B1", "number", "Eq. A.4 base installation coefficient."),
            _col("B2", "number", "Eq. A.4 material/pressure coefficient."),
            _col("F_M", "number", "Eq. A.4 material factor.", limits=POSITIVE),
            _col(
                "F_BM",
                "number",
                "Selected Table A.5 installed module factor.",
                limits=POSITIVE,
            ),
            _col(
                "F_BM0",
                "number",
                "Supported base-condition Table A.5 module factor.",
                limits=POSITIVE,
            ),
            _col(
                "pressure_profile",
                "text",
                "Eq. A.2 vessel_a2, a named pressure profile, or blank when the form takes no pressure.",
            ),
            _col(
                "basis",
                "text",
                "Cited equipment choice or expressly labelled project assumption.",
                True,
            ),
            _col(
                "source",
                "text",
                "Source of the class, form and installed factors.",
                True,
            ),
            _col(
                "base_source",
                "text",
                "Source of the base-condition factor or Eq. A.4 base relation.",
            ),
        ),
        key_columns=("scope", "item"),
        caption="Scoped CapEx purchases",
    ),
    TableSpec(
        "correlations",
        "tbl_capex_pressure",
        "wide",
        "Operating gauge pressure branches, with explicit unity and strict fit endpoints.",
        columns=(
            _col(
                "pressure_profile",
                "text",
                "Profile referenced by a purchased item.",
                True,
            ),
            _col(
                "side",
                "text",
                "Pressure-side evidence required by this branch.",
                True,
                choices=(
                    "both_or_tubes",
                    "shell_and_tubes",
                    "tubes_only",
                    "governing",
                    "process_tubes",
                ),
            ),
            _col("branch", "text", "Named pressure range for this side.", True),
            _col(
                "lower_barg",
                "number",
                "Strict lower limit in barg, blank for the low branch beginning at zero.",
            ),
            _col(
                "upper_barg",
                "number",
                "Strict upper limit in barg.",
                True,
                limits=POSITIVE,
            ),
            _col(
                "mode",
                "text",
                "Constant unity or Eq. A.3.",
                True,
                choices=("unity", "equation_a3"),
            ),
            _col("C1", "number", "Eq. A.3 coefficient C1."),
            _col("C2", "number", "Eq. A.3 coefficient C2."),
            _col("C3", "number", "Eq. A.3 coefficient C3."),
            _col("source", "text", "Edition and pressure table.", True),
        ),
        key_columns=("pressure_profile", "side", "branch"),
        caption="CapEx pressure branches (barg)",
    ),
    TableSpec(
        "sizing",
        "tbl_capex_sizing",
        "wide",
        "Scoped heat-transfer and working-volume inputs, including unresolved services.",
        columns=(
            _col("scope", "text", "Equipment or generic service scope.", True),
            _col(
                "item_or_service",
                "text",
                "One identified purchase or named service.",
                True,
            ),
            _col(
                "quantity",
                "text",
                "Physical quantity in this row.",
                True,
                choices=CAPEX_QUANTITIES,
            ),
            _col(
                "value",
                "number",
                "Positive supported value, blank when unresolved.",
                limits=POSITIVE,
            ),
            _col(
                "unit",
                "text",
                "Unit of this quantity.",
                True,
                choices=(*TEMPLATE_CAPEX_UNITS, *STUDY_SIZING_UNITS.values()),
            ),
            _col(
                "required_F",
                "number",
                "Required exchanger correction factor, when the U depends on F.",
                limits=FRACTION,
            ),
            _col(
                "basis",
                "text",
                "How this value was obtained or why it is unresolved.",
                True,
                choices=CAPEX_SIZING_BASES,
            ),
            _col(
                "source",
                "text",
                "Source, applicability and explanation for an unresolved value.",
                True,
            ),
        ),
        key_columns=("scope", "item_or_service", "quantity"),
        caption="Scoped CapEx sizing",
    ),
    TableSpec(
        "optimizer",
        "tbl_optimizer",
        "long",
        "Optimizer settings (plan section 7.1).",
        caption="Optimizer settings",
    ),
)

TABLES_BY_NAME: dict[str, TableSpec] = {t.name: t for t in TABLES}


def tables_of(sheet: str) -> tuple[TableSpec, ...]:
    return tuple(t for t in TABLES if t.sheet == sheet)


# --------------------------------------------------------------------------
# The readme sheet, rendered from this catalogue
# --------------------------------------------------------------------------

README_RULES: tuple[str, ...] = (
    "No formulas in value cells: openpyxl does not evaluate formulas and strips "
    "cached values on save, so every derived quantity (CRF, CEPCI ratio, steam "
    "price) is computed in Python. C0 refuses any formula cell.",
    "Plain numbers in the stated unit: a number shown through a percent format, "
    "or through a format that divides it by 1000 (#,##0.0,, for millions), is "
    "refused; 10 % is written as 0.10 in a General cell.",
    "No sheet protection: protection blocks Table expansion; C0's validation and "
    "the frozen settings_resolved.json are the guard.",
)

README_REFUSALS: tuple[str, ...] = (
    "C0 refuses: a formula cell; an Excel error value; a number shown through a "
    "percent or thousands-scaling format; a non-numeric cell under a numeric key "
    "or column (a unit typed into a value cell); a number stored as text; a "
    "number in a text cell; a date (in any locale's date format) or TRUE / FALSE "
    "where a number belongs; a merged or hidden row (or a hidden column) inside a "
    "Table; a hidden data sheet; a duplicate key after whitespace and case "
    "normalization; an unknown or missing sheet, Table, column or key; a value "
    "outside a Table; a Table with a totals row; a blank run_name. A cell holding "
    "only spaces counts as blank.",
    "C0 also refuses, row by row: a changed required flag; a min above its max, or "
    "a min / max on a text key; a row with a value but no source or source_year "
    "(the run sheet's user inputs excepted); a run_name that cannot name a folder; "
    "a material id that is not lower-case letters, digits and '_'.",
    "C0 validates: the min / max columns, the unit allow-list of each key, the "
    "relations (n_dep <= n_life, 0 <= interest_rate < 1, operating_hours <= "
    "8760, one region across prices and grid emission factors, the price method "
    "fixed per utility row, a declared heating-value basis on every per-GJ fuel "
    "quantity with the fuel's ncv_over_gcv present; the fuel is priced in USD/GJ).",
    "C0 routes: a blank required row (other than run_name) to the Knowledge "
    "Agent C1.1, which fills it with a source or stops the run; a price dated "
    "outside cost_year is recorded in basis_flags, not refused. Rows of the prices "
    "and emissions sheets whose region is not run.region are left out and listed.",
    "Edit this workbook in Excel; LibreOffice round trips of Excel Tables are "
    "untested. Sorting a Table changes nothing: C0 orders every list itself.",
)


@dataclass(frozen=True)
class ReadmeRow:
    sheet: str
    table: str
    key: str
    kind: str
    units: str
    required: str
    limits: str
    meaning: str


def readme_rows(*, full_study: bool = False) -> list[ReadmeRow]:
    """Every key and column of the workbook with its meaning, unit and range."""
    rows: list[ReadmeRow] = []
    for table in TABLES:
        if table.form == "long":
            for spec in keys_of(table.sheet):
                rows.append(
                    ReadmeRow(
                        sheet=table.sheet,
                        table=table.name,
                        key=spec.key,
                        kind=spec.kind,
                        units=", ".join(spec.units) if spec.units else "(blank)",
                        required="yes" if spec.required else "no",
                        limits=_range_text(spec.limits, long_form=True),
                        meaning=spec.meaning,
                    )
                )
        else:
            for col in table.columns:
                allowed = col.choices
                if table.name == "tbl_capex_sizing" and not full_study:
                    if col.name == "quantity":
                        allowed = TEMPLATE_CAPEX_QUANTITIES
                    elif col.name == "unit":
                        allowed = TEMPLATE_CAPEX_UNITS
                choices = f" One of: {', '.join(allowed)}." if allowed else ""
                rows.append(
                    ReadmeRow(
                        sheet=table.sheet,
                        table=table.name,
                        key=col.name,
                        kind=col.kind,
                        units="(in the column name or the row's unit cell)",
                        required="yes" if col.required else "per row",
                        limits=_range_text(col.limits, long_form=False),
                        meaning=col.meaning + choices,
                    )
                )
    return rows


def _range_text(limits: Limits, *, long_form: bool) -> str:
    text = limits.text()
    if long_form:
        return f"{text}; and the row's min / max" if text else "the row's min / max"
    return text
