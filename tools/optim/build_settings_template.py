"""Build the settings workbook template sketch2sim/optim/settings/optim_settings.xlsx.

This script wrote version 1 of the template on 2026-11-12 (milestone M1, first action):
every sheet of docs/optimization/MANIFEST_SCHEMAS.md section 10, with the shipped defaults
of the plan (sections 6, 7.1 to 7.4, 9.3 and 9.4), the dated values read at M1 (EIA prices,
exchange rates, carbon prices) and the Turton Table A.1 coefficients seeded from OpenPyTEA.
Each row says where its value comes from; "restated" marks a value not yet read at its
source, which is checked against the book (plan section 10.2).

The script rebuilt the template on 2026-11-26 with the two tray-efficiency rows of the
sizing sheet (W13 of the change list of that day), the source of tray_spacing_m reworded
from "spacing x stages" to "spacing x real trays" (W13), and the source of
flooding_fraction no longer naming Duss and Taylor, whose paper is on tray efficiency
(Part C of that list). Until then the shipped template
equalled a fresh build of the script as it stood, cell by cell, so the rebuild dropped
no edit made in Excel. Later that day, after the check of Turton's 4th edition in the
full text (facts file section 17), it rebuilt the template once more, again from a
template equal to a fresh build: the two tray-efficiency rows now cite rule 4 of
Turton's Table 11.14, and only the distillation row stays flagged. On 2026-11-27 it
rebuilt the template again, from a template checked to equal a fresh build cell by
cell, for decision 15 (2) of the plan (approved by Haochen on 2026-11-26): the
distillation row ships 0.6, the efficiency Turton assumes for T-101 of cs4 and reports
for an operating benzene-toluene column, and is no longer flagged.

Once shipped, the template is the master: edit it in Excel (LibreOffice round trips of
Excel Tables are untested). Running this script regenerates the template from scratch
and overwrites it; ``--readme-only`` rewrites only the readme sheet from the loader's
schema and keeps every data sheet as it is.

    python tools/optim/build_settings_template.py [--readme-only] [--out PATH]
    python tools/optim/build_settings_template.py --cs4-full-study --out STUDY.xlsx
"""

from __future__ import annotations

import argparse
import sys
import textwrap
from pathlib import Path

import openpyxl
from openpyxl.styles import Alignment, Font
from openpyxl.utils import get_column_letter
from openpyxl.worksheet.datavalidation import DataValidation
from openpyxl.worksheet.table import Table, TableStyleInfo

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[1]
sys.path.insert(0, str(REPO))
sys.path.insert(0, str(HERE))

from turton_a1_openpytea import OPENPYTEA_COMMIT, TURTON_A1  # noqa: E402

from sketch2sim.optim.settings.catalogue import (  # noqa: E402
    CAPEX_TABLES,
    CAPEX_U_UNIT,
    KEYS_BY_ROW_ID,
    README_REFUSALS,
    README_RULES,
    SHEETS,
    TABLES,
    keys_of,
    readme_rows,
)
from sketch2sim.optim.settings.loader import TEMPLATE_PATH  # noqa: E402

PLAN = "plan"  # docs/optimization/AGENT_STRUCTURE_PLAN.md
SCHEMAS = "MANIFEST_SCHEMAS.md"
USER = "set per run by the user"

# ---------------------------------------------------------------------------
# Long-form rows: key -> (value, unit, category, min, max, source, source_year, note)
# ---------------------------------------------------------------------------

RUN = {
    "run_name": (
        None,
        None,
        "identity",
        None,
        None,
        USER,
        None,
        "Required. Names the run folder runs/<run_name>/ (A11d). C0 refuses a "
        "blank run name (decided 2026-11-12).",
    ),
    "production_target": (
        None,
        "t/y",
        "target",
        None,
        None,
        USER,
        None,
        "Rate of the target product; the unit cell takes t/y or kg/h.",
    ),
    "product_name": (
        None,
        None,
        "target",
        None,
        None,
        USER,
        None,
        "As named on the drawing or in its description.",
    ),
    "purity_min": (
        None,
        "mol fraction",
        "target",
        None,
        None,
        f"{USER}; when blank, the Knowledge Agent C1.1 (the standard grade with a source)",
        None,
        "Optional input: leave blank for C1.1, which supplies the standard "
        "grade with a source or stops the run.",
    ),
    "operating_hours": (
        8000,
        "h/y",
        "target",
        1000,
        8760,
        f"{PLAN} section 6: default 8000 h/y",
        2026,
        "",
    ),
    "notes": (
        None,
        None,
        "notes",
        None,
        None,
        USER,
        None,
        "Free text for the design-basis agents (feed conditions, known reaction "
        "data, limits).",
    ),
    "weight_capex": (
        1,
        "-",
        "weights",
        0,
        None,
        f"{SCHEMAS} section 10: default 1, 1, 1",
        2026,
        "Recommendation only (F1, F2); never an input of the search.",
    ),
    "weight_opex": (
        1,
        "-",
        "weights",
        0,
        None,
        f"{SCHEMAS} section 10: default 1, 1, 1",
        2026,
        "Recommendation only (F1, F2); never an input of the search.",
    ),
    "weight_co2e": (
        1,
        "-",
        "weights",
        0,
        None,
        f"{SCHEMAS} section 10: default 1, 1, 1",
        2026,
        "Recommendation only (F1, F2); never an input of the search.",
    ),
    "region": (
        "US",
        None,
        "region",
        None,
        None,
        "default: the shipped prices and grid-factor rows are US rows",
        2026,
        "Selects the prices rows and the grid_electricity row of this region.",
    ),
    "answers_file": (
        None,
        None,
        "re-run",
        None,
        None,
        "set by the user on a re-run",
        None,
        "The filled answers.json of a stopped run (MANIFEST_SCHEMAS.md section "
        "11); blank on a first run.",
    ),
}

DECISION_12 = f"decision 12 ({PLAN} section 9.3, 2026-11-09): project set value"
ECONOMICS = {
    "cost_year": (
        2024,
        "year",
        "cost basis",
        2001,
        2100,
        DECISION_12,
        2026,
        "CapEx is indexed to this year by CEPCI; a price dated in another year "
        "joins basis_flags.",
    ),
    "cepci_target": (
        800.2,
        "-",
        "cost basis",
        300,
        2000,
        "Chemical Engineering, Sep 2024, p. 45 (Economic Indicators): CEPCI "
        "May 2024 (final) = 800.2",
        2024,
        "The 2024 annual average is behind the magazine's member login; it is "
        "below the 2023 annual average of 797.9 (Chemical Engineering, 2 Apr "
        "2026), about 795-798, and is entered here when read. Each correlation "
        "row carries its own basis index.",
    ),
    "contingency_fee_factor": (
        1.18,
        "-",
        "capital",
        1,
        2,
        "Turton et al. 2018, 5th ed., section 7.3.7: total module "
        "cost = 1.18 x sum of bare-module costs (restated)",
        2018,
        "",
    ),
    "grassroots_factor": (
        0.5,
        "-",
        "capital",
        0,
        1,
        "Turton et al. 2018, 5th ed., section 7.3.7: grass-roots cost = "
        "total module cost + 0.50 x sum of base bare-module costs "
        "(restated)",
        2018,
        "Reported, never optimized.",
    ),
    "interest_rate": (
        0.1,
        "1/y",
        "annualization",
        0,
        0.5,
        f"{DECISION_12}; a real rate",
        2026,
        "CRF(0.10, 10 y) = 0.16275, computed by C0. Derived columns "
        "only; never an input of the search.",
    ),
    "n_life": (10, "y", "annualization", 1, 50, DECISION_12, 2026, ""),
    "n_dep": (
        10,
        "y",
        "annualization",
        1,
        50,
        DECISION_12,
        2026,
        "Straight-line charge = (CapEx - salvage) / n_dep; at most n_life.",
    ),
    "salvage_MUSD": (0, "MUSD", "annualization", 0, None, DECISION_12, 2026, ""),
    "n_payback": (
        3,
        "y",
        "report",
        0.5,
        30,
        f"{DECISION_12} (Luyben's TAC uses a 3-year payback; restated)",
        2026,
        "The report's payback cell only (F2).",
    ),
    "tax_rate": (
        None,
        "-",
        "report",
        0,
        None,
        None,
        None,
        "Optional; unused this round.",
    ),
}

PLAN_73 = f"{PLAN} section 7.3: shipped default"
# Tray efficiencies (W13 of the change list of 2026-11-26). The ranges were checked in the
# full text of Turton's 4th edition on 2026-11-26 (rule 4 of Table 11.14; facts file
# section 17). The distillation row ships 0.6 and is no longer flagged (decision 15 (2)
# of the plan, approved by Haochen on 2026-11-26, plan section 9.7): 0.6 is the efficiency
# Turton assumes for T-101 of cs4 and the one he reports for an operating benzene-toluene
# column (finding 1 of facts file section 17.5), where the former 0.7 had no source beyond
# lying inside the range. The min / max cells only exclude impossible values, so a sourced
# value outside the heuristic's range needs no edit of them; the loader's own limit is
# 0 < efficiency <= 1.
TRAY_HEURISTICS = (
    "rule 4 of Table 11.14 of Turton et al., 4th ed. (2012; adapted from Walas, 1988; "
    "checked in the full text on 2026-11-26), gives a tray efficiency of 60 to 90 % for "
    "distillation of light hydrocarbons and aqueous solutions and of 10 to 20 % for gas "
    "absorption and stripping"
)
TRAY_T101 = (
    "the shipped 0.6 is the efficiency Turton assumes for T-101 of cs4 (Problem 13.7, "
    "and Example 11.2(e) with a margin of 10 %) and the average plate efficiency he "
    "reports for an operating benzene-toluene column, a value he places within the range "
    "found for such columns (section 21.3.2, Figures 21.16 and 21.18); Turton et al., 4th "
    "ed. (2012), checked in the full text on 2026-11-26; decision 15 (2) of the plan"
)
TRAY_SET_VALUE = "an efficiency is a set value, never a search variable"
TRAY_NOTE = (
    "Real trays = ceil(stages / efficiency), the stages of the tray section (condenser "
    "and reboiler excluded); column height and tray cost use them. C0 refuses 0 and "
    "any value above 1."
)
SIZING = {
    "tray_spacing_m": (
        0.6,
        "m",
        "columns",
        0.15,
        1.5,
        f"{PLAN_73} (column height = spacing x real trays + allowances)",
        2026,
        "",
    ),
    "column_top_allowance_m": (1.27, "m", "columns", 0, 10, PLAN_73, 2026, ""),
    "column_bottom_allowance_m": (3, "m", "columns", 0, 10, PLAN_73, 2026, ""),
    "flooding_fraction": (
        0.8,
        "-",
        "columns",
        0.5,
        0.95,
        f"{PLAN_73} (BioSTEAM flooding equations; their source is pinned when E2 is built)",
        2026,
        "",
    ),
    "tray_efficiency_distillation": (
        0.6,
        "-",
        "columns",
        0,
        1,
        f"W13 (change list of 2026-11-26): {TRAY_T101}; it lies inside the range for "
        f"distillation: {TRAY_HEURISTICS}; {TRAY_SET_VALUE}",
        2026,
        TRAY_NOTE,
    ),
    "tray_efficiency_absorption": (
        0.15,
        "-",
        "columns",
        0,
        1,
        "W13 (change list of 2026-11-26): the shipped 0.15 is a project choice inside "
        "the range for gas absorption and stripping; "
        f"{TRAY_HEURISTICS}; {TRAY_SET_VALUE}",
        2026,
        TRAY_NOTE,
    ),
    "vessel_L_over_D": (3, "-", "vessels", 1, 10, f"{PLAN_73} (drum sizing)", 2026, ""),
    "holdup_min_reflux": (
        5,
        "min",
        "vessels",
        1,
        60,
        f"{PLAN_73} (hold-up 5-10 min)",
        2026,
        "",
    ),
    "holdup_min_feed": (
        10,
        "min",
        "vessels",
        1,
        60,
        f"{PLAN_73} (hold-up 5-10 min)",
        2026,
        "",
    ),
    "design_pressure_margin_fraction": (
        0.1,
        "-",
        "vessels",
        0,
        0.5,
        "Turton et al. 2018, chapter 7 (restated): the "
        "larger of the two margins applies",
        2018,
        "",
    ),
    "design_pressure_margin_kPa": (
        170,
        "kPa",
        "vessels",
        0,
        1000,
        "Turton et al. 2018, chapter 7 (restated): the larger "
        "of the two margins applies",
        2018,
        "",
    ),
    "dT_min_C": (
        10,
        "K",
        "utilities",
        1,
        50,
        f"{PLAN} section 7.4: heuristic minimum approach temperature",
        2026,
        "A heuristic: it chooses utilities and bounds, never a metric value (rule 2).",
    ),
    "refrigeration_cop_fraction": (
        0.6,
        "-",
        "energy",
        0.1,
        1,
        f"{PLAN_73}, flagged unsourced (the one reference "
        "found, Rossiter 2020, gives at most 0.5 of Carnot)",
        2026,
        "Flagged unsourced.",
    ),
    "primary_energy_factor_electricity": (
        1.9,
        "-",
        "energy",
        1,
        4,
        "Energy Efficiency Directive (EU) 2023/1791, "
        "Annex IV; Delegated Regulation (EU) 2023/807",
        2023,
        "Reporting only.",
    ),
    "electric_drive_efficiency_compressor": (
        0.90,
        "-",
        "energy",
        0,
        1,
        "Turton et al., 4th ed. (2012), Example 8.9(d) and Figure 8.7. C-101 shaft power is 49.1 kW.",
        2012,
        "Electricity drawn is shaft power divided by drive efficiency.",
    ),
    "electric_drive_efficiency_pump": (
        0.86,
        "-",
        "energy",
        0,
        1,
        "Turton et al., 4th ed. (2012), Example 8.9(f) and Figure 8.7. P-101 shaft power is 14.2 kW.",
        2012,
        "Electricity drawn is shaft power divided by drive efficiency.",
    ),
}

PLAN_71 = f"{PLAN} section 7.1"
OPTIMIZER = {
    "solve_budget": (
        400,
        "-",
        "budget",
        10,
        100000,
        f"{PLAN_71}; {PLAN} section 9.4 (a healthy cs4 run at budget 400)",
        2026,
        "Counts search rows (origins base, screening, init, backbone, densify); "
        "check rows are not counted (B2). A stop limit: outside the search "
        "identity (A11b).",
    ),
    "morris_r": (
        10,
        "-",
        "screening",
        2,
        100,
        PLAN_71,
        2026,
        "M2 recomputes the kept set from 4 and 6 of the 10 trajectories on the "
        "first cs4 Morris run, which fixes morris_r.",
    ),
    "sobol_factor": (
        2,
        "-",
        "initial design",
        1,
        20,
        f"{PLAN_71}: Sobol at 2(d + 1)",
        2026,
        "",
    ),
    "backbone_evals_per_run": (
        30,
        "-",
        "backbone",
        5,
        1000,
        f"{PLAN_71}: 30 evaluations per backbone run",
        2026,
        "",
    ),
    "augmentation_delta": (0.001, "-", "backbone", 1e-6, 0.1, PLAN_71, 2026, ""),
    "cap_fraction_capex": (0.5, "-", "backbone", 0.05, 0.95, PLAN_71, 2026, ""),
    "cobyqa_radius_init": (
        0.1,
        "-",
        "backbone",
        0.001,
        1,
        f"{PLAN_71}: in scaled variables",
        2026,
        "",
    ),
    "cobyqa_radius_final": (
        0.001,
        "-",
        "backbone",
        1e-8,
        0.1,
        f"{PLAN_71}: in scaled variables",
        2026,
        "M2 sets it from the measured HYSYS repeatability.",
    ),
    "hv_plateau_pct": (
        1.0,
        "%",
        "stopping",
        0.01,
        100,
        f"{PLAN_71} (A14a)",
        2026,
        "A stop limit: outside the search identity (A11b).",
    ),
    "hv_window": (
        30,
        "-",
        "stopping",
        1,
        1000,
        f"{PLAN_71} (A14a)",
        2026,
        "A stop limit: outside the search identity (A11b).",
    ),
    "eval_timeout_s": (
        60,
        "s",
        "HYSYS",
        1,
        3600,
        f"B7 ({PLAN} section 9.4): placeholder until M1 measures the solve "
        "and failure times",
        2026,
        "Placeholder: M1 replaces it by a multiple of the slowest failed "
        "solve measured (probe 9: 8.7 s for an infeasible column "
        "specification).",
    ),
    "seed": (0, "-", "search", 0, None, PLAN_71, 2026, ""),
}

LONG = {"run": RUN, "economics": ECONOMICS, "sizing": SIZING, "optimizer": OPTIMIZER}

# ---------------------------------------------------------------------------
# Wide tables
# ---------------------------------------------------------------------------

SENSITIVITY = [
    {
        "label": "project set value: 15 % / 10 y (cf. Towler, restated)",
        "interest_rate": 0.15,
        "n_life": 10,
        "source": f"{DECISION_12}; cf. Towler & Sinnott 2013, chapter 9 "
        "illustration (restated)",
        "source_year": 2026,
    },
    {
        "label": "project set value: 3 % / 20 y (Green Book social rate)",
        "interest_rate": 0.03,
        "n_life": 20,
        "source": f"{DECISION_12}; HM Treasury Green Book 2026, social time "
        f"preference rate 3 % (as cited in {PLAN} section 10.2)",
        "source_year": 2026,
    },
]

CARBON_PRICES = [
    {
        "label": "EU ETS allowance, 2025 average",
        "value": 74,
        "unit": "EUR/t CO2e",
        "fx_to_USD": 1.13,
        "fx_date": "2025",
        "year": 2025,
        "basis": "allowance price",
        "source": "ESMA, EU carbon markets 2026 (ESMA50-481369926-34622, 9 Jul 2026): 2025 "
        "average EUA spot price EUR 74/t; fx: ECB euro reference rate, 2025 annual average "
        "1.1300 USD/EUR",
    },
    {
        "label": "UK ETS official carbon price, 2026",
        "value": 49.41,
        "unit": "GBP/t CO2e",
        "fx_to_USD": 1.3292,
        "fx_date": "2026-10",
        "year": 2026,
        "basis": "allowance price",
        "source": "UK ETS Authority determination for 2026 (GOV.UK, 28 Nov 2025): GBP 49.41/t, "
        "set for civil penalties from the 2026 UKA December futures; fx: Bank of England "
        "XUMAUSS, October 2026 monthly average 1.3292 USD/GBP (no 2026 annual yet)",
    },
    {
        "label": "UK appraisal central value, 2025",
        "value": 312.19,
        "unit": "GBP/t CO2e",
        "fx_to_USD": 1.3185,
        "fx_date": "2025",
        "year": 2025,
        "basis": "appraisal value used with a 3 % social discount rate",
        "source": "DESNZ, valuation of energy use and greenhouse gas emissions for appraisal, "
        "data tables 1 to 18 (Oct 2026), Table 3: central 2025, 2025 prices, GBP 312.19/t; fx: "
        "Bank of England XUAAUSS, 2025 annual average 1.3185 USD/GBP",
    },
]

# Ulrich & Vasudevan, "How to estimate utility costs", Chem. Eng., April 2006,
# pp. 66-69, Table 1 (read on 2026-11-12 on the page image and text layer). Each
# utility has a process-module row and a grass-roots row; the template ships the
# process-module row (decided by Haochen on 2026-11-12): the CapEx objective is the
# total module cost, which leaves the utility plants out, and the process-module
# price recovers their capital. The grass-roots row is given in each source text.
UV_SOURCE = (
    "Ulrich & Vasudevan, Chem. Eng., April 2006, pp. 66-69, Table 1, process-module "
    "row (decided 2026-11-12)"
)
STEAM_A1 = 2.7e-5  # grass-roots row 2.3e-5
STEAM_X = (0.06, 40.0)  # 0.06 < m_s < 40 kg/s; 1 < p < 46 barg
CW_A0, CW_A1 = 1.0e-4, 3.0e-5  # grass-roots row 7e-5 and 2.5e-5
CW_X = (0.01, 10.0)  # 0.01 < q < 10 m3/s
REFRIGERATION_A1 = 0.6  # grass-roots row 0.5
REFRIGERATION_X = (1.0, 1000.0)  # 1 < Q_c < 1000 kJ/s; 0 < T < 300 K
REFRIGERATION_T_C = -20
# Turton et al. 2018, 5th ed., Table 8.3 utility levels, read on secondary sources
# that cite the 5th edition (ChemEngDPpy opex.py; Luyben, Comput. Chem. Eng. 103,
# 2017, for the 4th edition's -20 C level); the book itself was not read.
TURTON_83 = (
    "Turton et al. 2018 Table 8.3 (restated from secondary sources; check the book)"
)
EPA_STEAM = (
    "boiler efficiency 0.80 (HHV): EPA GHG Emission Factors Hub 2025, Table 7 'Steam "
    "and Heat' (66.33 kg CO2/mmBtu) assumes natural gas at 80 % thermal efficiency "
    "(53.06 / 0.80)"
)


def _steam(
    name: str,
    tag: str,
    t_c: float,
    p_barg: float,
    latent_heat: float,
    latent_source: str,
) -> dict:
    return {
        "utility": name,
        "hysys_utility_tag": tag,
        "price_method": "ulrich_vasudevan",
        "supply_T_C": t_c,
        "pressure_barg": p_barg,
        "a0": 0,
        "a1": STEAM_A1,
        "ax": -0.9,
        "at": 0,
        "b0": 0,
        "b1": 0.0034,
        "by": 0.05,
        "bt": 0,
        "x_quantity": "m_s: the plant's steam capacity, kg/s",
        "x_min": STEAM_X[0],
        "x_max": STEAM_X[1],
        "unit": "USD/kg",
        "efficiency": 0.8,
        "heating_value": "HHV",
        "latent_heat_kJ_kg": latent_heat,
        "source": f"{UV_SOURCE}: a = {STEAM_A1:g} m_s^-0.9 (grass-roots row 2.3e-05), "
        "b = 0.0034 p^0.05, USD/kg, valid for 0.06 < m_s < 40 kg/s and 1 < p < 46 barg; "
        f"level {p_barg:g} barg / {t_c:g} C from {TURTON_83}; {EPA_STEAM}; HYSYS utility "
        f"name read by probe 2. Steam latent heat in kJ/kg from {latent_source}.",
        "source_year": 2006,
    }


UTILITIES = [
    _steam(
        "LP Steam",
        "LP Steam",
        160,
        5,
        2085.5,
        "NIST Chemistry WebBook, saturation enthalpy difference at 6.01325 bar absolute (K, 2026-11-28)",
    ),
    _steam(
        "MP Steam",
        "MP Steam",
        184,
        10,
        1999.4,
        "NIST Chemistry WebBook, saturation enthalpy difference at 11.01325 bar absolute (K, 2026-11-28)",
    ),
    _steam(
        "HP Steam",
        "HP Steam",
        254,
        41,
        1699.3,
        "Turton et al., 4th ed. (2012), Example 8.9(a), E-101",
    ),
    {
        "utility": "Cooling Water",
        "hysys_utility_tag": "Cooling Water",
        "price_method": "ulrich_vasudevan",
        "supply_T_C": 30,
        "return_T_C": 40,
        "a0": CW_A0,
        "a1": CW_A1,
        "ax": -1,
        "at": 0,
        "b0": 0.003,
        "b1": 0,
        "by": 0,
        "bt": 0,
        "x_quantity": "q: the plant's cooling-water capacity, m3/s",
        "x_min": CW_X[0],
        "x_max": CW_X[1],
        "unit": "USD/m3",
        "heat_capacity_kJ_kgK": 4.18,
        "density_kg_m3": 1000,
        "source": f"{UV_SOURCE}: a = 1.0e-4 + 3.0e-5 q^-1 (grass-roots row 7e-5 + "
        "2.5e-5 q^-1), b = 0.003, USD/m3, valid for 0.01 < q < 10 m3/s; levels 30 -> 40 C "
        f"(the cost basis; return below 45 C) from {TURTON_83}; HYSYS utility name read "
        "by probe 2. Cooling-water heat capacity in kJ/(kg K) follows Turton et al., "
        "4th ed. (2012), Example 8.9(b). Water density in kg/m3 follows Example 20.5.",
        "source_year": 2006,
    },
    {
        "utility": "Refrigeration",
        "hysys_utility_tag": "Refrigerant 1",
        "price_method": "ulrich_vasudevan",
        "supply_T_C": REFRIGERATION_T_C,
        "a0": 0,
        "a1": REFRIGERATION_A1,
        "ax": -0.9,
        "at": -3,
        "b0": 0,
        "b1": 1.1e6,
        "by": 0,
        "bt": -5,
        "x_quantity": "Q_c: the plant's refrigeration capacity, kJ/s",
        "x_min": REFRIGERATION_X[0],
        "x_max": REFRIGERATION_X[1],
        "unit": "USD/kJ",
        "source": f"{UV_SOURCE}: a = 0.6 Q_c^-0.9 T^-3 (grass-roots row 0.5), b = 1.1e6 "
        "T^-5, T in K, USD/kJ of cooling, valid for 1 < Q_c < 1000 kJ/s and 0 < T < 300 K; "
        f"level {REFRIGERATION_T_C} C (low-temperature refrigerant) from {TURTON_83}; HYSYS "
        "utility name read by probe 2 (its temperature not read)",
        "source_year": 2006,
    },
    {
        "utility": "Electricity",
        "hysys_utility_tag": "Power",
        "price_method": "market",
        "price": 0.0813,
        "unit": "USD/kWh",
        "source": "EIA Electric Power Annual 2025 (21 Oct 2026), Table 2.4: US industrial "
        "sector, 2024 annual average 8.13 cents/kWh (final); EIA Electric Power Monthly "
        "Table 5.3 agrees; a US price: the utilities sheet has no region column, so a run "
        "in another region edits this row; HYSYS utility name 'Power' read by probe 2",
        "source_year": 2024,
    },
    {
        "utility": "Fired Heat",
        "hysys_utility_tag": "Fired Heat (1000)",
        "efficiency": 0.85,
        "heating_value": "NCV",
        "source": f"furnace efficiency 0.85 (NCV): {PLAN} sections 7.3 and 10.2, flagged "
        "unsourced; the duty is priced as duty / efficiency at the prices sheet's fuel "
        "price; HYSYS utility name read by probe 2",
        "source_year": 2026,
    },
]

PRICES = [
    {
        "material": "natural_gas",
        "role": "fuel",
        "value": 3.72,
        "unit": "USD/GJ",
        "heating_value": "HHV",
        "basis": "annual average",
        "source_year": 2024,
        "region": "US",
        "source": "EIA, US natural gas industrial price (series N3035US3), 2024 annual "
        "average 4.07 USD/Mcf (release 30 Oct 2026), divided by 1.037 MMBtu/Mcf (2024 heat "
        "content of gas delivered to consumers, EIA) and 1.055056 GJ/MMBtu: 3.72 USD/GJ "
        "(HHV); the published price covers 13.6 % of industrial deliveries",
    },
    {
        "material": "toluene",
        "role": "raw_material",
        "value": 1033,
        "unit": "USD/t",
        "basis": "spot",
        "source_year": 2008,
        "region": "US",
        "source": "Turton et al., 4th ed. (2012), Example 8.8(a). The arithmetic uses "
        "1.033 USD/kg for toluene and Example 8.10 carries the resulting cost. "
        "Table 8.4 dates the prices to August 2008. Its toluene entry was not yet "
        "verified in K's 2026-11-28 record. The spot basis is assumed for this "
        "project and is not yet verified.",
    },
    {
        "material": "hydrogen",
        "role": "raw_material",
        "value": 973.5,
        "unit": "USD/t",
        "basis": "spot",
        "source_year": 2008,
        "region": "US",
        "source": "Turton et al., 4th ed. (2012), Example 8.10 gives the price with no "
        "source, date or basis. The price covers the whole hydrogen feed including "
        "its methane. K converted 0.118 USD/std m3 "
        "using 22.4 std m3/kmol and a feed molecular weight of 2.71502 kg/kmol. "
        "The year 2008 is inferred from Table 8.4. The spot basis is assumed for "
        "this project and is not yet verified.",
    },
]

EMISSIONS = [
    {
        "stream": "natural_gas_combustion",
        "region": "global",
        "value": 56.15,
        "unit": "kg CO2e/GJ",
        "basis": "NCV",
        "ncv_over_gcv": 0.9025,
        "year": 2006,
        "revision": "2006 IPCC Guidelines, Vol. 2, Ch. 2, Table 2.2",
        "gwp_basis": "AR5 GWP100",
        "source": "IPCC 2006 Vol. 2 Ch. 2 Table 2.2 (natural gas): 56.1 kg CO2/GJ + CH4 1 "
        "g/GJ x 28 + N2O 0.1 g/GJ x 265 (AR5 GWP100) = 56.15 kg CO2e/GJ (NCV); ncv_over_gcv "
        "from DESNZ fuel properties (44.695 / 49.521 GJ/t)",
    },
    {
        "stream": "grid_electricity",
        "region": "US",
        "value": 0.3497,
        "unit": "kg CO2e/kWh",
        "basis": "location-based",
        "year": 2023,
        "revision": "eGRID2023 Rev. 2 (12 Jun 2025)",
        "gwp_basis": "AR5 GWP100",
        "source": "US EPA eGRID2023 Rev. 2 summary tables: US output emission rate, CO2e "
        "column (0.348 kg CO2/kWh in the CO2 column)",
    },
]

COMPONENT_HEATING_VALUES = [
    {
        "component": "Hydrogen",
        "value": 285.830,
        "unit": "kJ/mol",
        "basis": "HHV",
        "source": "NIST Chemistry WebBook, liquid water formation enthalpy at 25 C. "
        "Hydrogen gas to liquid water. CODATA, Cox, Wagman et al. (1984).",
        "source_year": 1984,
    },
    {
        "component": "Methane",
        "value": 890.7,
        "unit": "kJ/mol",
        "basis": "HHV",
        "source": "NIST Chemistry WebBook, gas-phase methane combustion enthalpy. "
        "Pittam and Pilcher (1972).",
        "source_year": 1972,
    },
    {
        "component": "Benzene",
        "value": 3300.9,
        "unit": "kJ/mol",
        "basis": "HHV",
        "source": "K's calculation of 2026-11-28 (k_proposed_rows.md). Gas-phase "
        "benzene HHV adds the NIST Chemistry WebBook liquid combustion magnitude "
        "3267 and vaporization enthalpy 33.9 kJ/mol. The NIST average date is unknown.",
        "source_year": 2026,
    },
    {
        "component": "Toluene",
        "value": 3957,
        "unit": "kJ/mol",
        "basis": "HHV",
        "source": "K's calculation of 2026-11-28 (k_proposed_rows.md). Gas-phase "
        "toluene HHV adds the NIST Chemistry WebBook liquid combustion magnitude "
        "3920 and vaporization enthalpy 37 kJ/mol. The NIST average date is unknown.",
        "source_year": 2026,
    },
]

SINNOTT_121 = (
    "Sinnott & Towler, Chemical Engineering Design, SI ed. 2009 (Coulson & Richardson "
    "Vol. 6, 5th ed.), Table 12.1 'Typical overall coefficients', p. 819"
)
U_BY_SERVICE = [
    {
        "service": "gas-gas",
        "U_W_m2K": 200,
        "source": f"placeholder of {SCHEMAS} section 10, above the range of {SINNOTT_121} "
        "for gases / gases, 10-50 W/m2K (no pressure stated); compressed process gas "
        "exchanges at a higher U: source a value before E2 (M2) sizes an exchanger",
        "source_year": 2026,
    },
    {
        "service": "gas-cooling water",
        "U_W_m2K": 250,
        "source": f"{SINNOTT_121}: coolers, gases / water 20-300 W/m2K (Perry's Table "
        "11-3, 9th ed., gives 227-454 W/m2K for compressed gas / water)",
        "source_year": 2009,
    },
    {
        "service": "condensing organic-cooling water",
        "U_W_m2K": 800,
        "source": f"{SINNOTT_121}: condensers, organic vapours / water 700-1000 W/m2K",
        "source_year": 2009,
    },
    {
        "service": "steam-light organics",
        "U_W_m2K": 1000,
        "source": f"{SINNOTT_121}: vaporizers, steam / light organics 900-1200 W/m2K",
        "source_year": 2009,
    },
]

# Where the second open transcription (ChemEngDPpy capex.py, GPL-3.0; compared on
# 2026-11-12 for its 20 Turton rows: all 60 K values agree) differs from OpenPyTEA.
SECOND_TRANSCRIPTION_DIFFERS = {
    ("Heat exchangers", "Kettle reboiler"): "s_max is 1000 m2 in ChemEngDPpy",
    ("Trays", "Sieve"): "s_min is 0.7 m2 in ChemEngDPpy",
}

CORRELATIONS = [
    {
        "equipment_class": f"{category}: {kind}",
        "size_basis": basis,
        "size_unit": unit,
        "s_min": s_min,
        "s_max": s_max,
        "K1": k1,
        "K2": k2,
        "K3": k3,
        "cost_year": 2001,
        "cepci": 397,
        "source": "Turton et al. 2018, 5th ed., Table A.1, seeded from OpenPyTEA "
        f"cost_correlations.csv (MIT, commit {OPENPYTEA_COMMIT[:7]}); not yet re-checked "
        "against the book",
        "note": "Purchased cost, carbon steel, ambient pressure. C1-C3, B1, B2 and F_M are "
        "transcribed by hand from Turton Tables A.2 to A.6 (plan section 7.3). CEPCI 397 is "
        "Turton's May-September 2001 survey average."
        + (
            f" Check the size range: {SECOND_TRANSCRIPTION_DIFFERS[(category, kind)]}."
            if (category, kind) in SECOND_TRANSCRIPTION_DIFFERS
            else ""
        ),
    }
    for (category, kind, basis, unit, s_min, s_max, k1, k2, k3) in TURTON_A1
]


TURTON_4E = "Turton et al. (2012), Analysis, Synthesis, and Design of Chemical Processes, 4th ed."
CAPEX_BASE = f"{TURTON_4E} §7.3.7 Eq. 7.16; Appendix A, Eq. A.4 (base conditions)."


def _cs4_capex_items():
    """One purchased item per costing key, with actual and reference materials distinguished."""
    rows = []
    for keys, equipment, material, b1, b2, fm, chart_id, profile, basis in (
        (
            ("V-101",),
            "Pressure vessels: Horizontal",
            "Carbon steel",
            1.49,
            1.52,
            1,
            18,
            "vessel_a2",
            "Horizontal storage vessel; its working inventory is unresolved.",
        ),
        (
            ("V-102", "V-103"),
            "Pressure vessels: Vertical",
            "Carbon steel",
            2.25,
            1.82,
            1,
            18,
            "vessel_a2",
            "Vertical flash drums.",
        ),
        (
            ("R-101",),
            "Pressure vessels: Vertical",
            "316 stainless steel",
            2.25,
            1.82,
            3.10,
            20,
            "vessel_a2",
            "One reactor shell for both beds. Eq. A.2 has no hot-wall correction.",
        ),
        (
            ("T-101",),
            "Towers: Tray and packed",
            "Carbon steel",
            2.25,
            1.82,
            1,
            18,
            "vessel_a2",
            "Column shell; the sieve trays are costed separately.",
        ),
        (
            ("P-101A/B",),
            "Pumps: Centrifugal",
            "Carbon steel",
            1.89,
            1.35,
            1.55,
            38,
            "centrifugal_pump",
            "Project-selected centrifugal operating pump.",
        ),
        (
            ("E-101", "E-102"),
            "Heat exchangers: Floating head",
            "316SS shell and tubes",
            1.63,
            1.66,
            2.70,
            5,
            "floating_head",
            "Table 1.7 floating-head exchanger.",
        ),
        (
            ("E-103", "E-105"),
            "Heat exchangers: Multiple pipe",
            "Carbon steel",
            1.74,
            1.55,
            1,
            1,
            "multiple_pipe",
            "Table 1.7 multiple-double-pipe exchanger, costed on the multiple-pipe curve.",
        ),
        (
            ("T-101/cond", "T-101/reb"),
            "Heat exchangers: Floating head",
            "CS shell and tubes",
            1.63,
            1.66,
            1,
            1,
            "floating_head",
            "Table 1.7. T-101 Q-Condenser is E-104; Q-Reboiler is E-106. Cost each duty separately.",
        ),
    ):
        source = (
            f"{TURTON_4E} Table A.1 (purchased curve); Table A.4 (B1/B2); "
            f"Table A.3 ID {chart_id}, Fig. A.18 (F_M, chart read rounded to 0.05). Eq. A.4."
        )
        for key in keys:
            rows.append(
                dict(
                    scope="cs4",
                    item=key,
                    equipment_class=equipment,
                    material=material,
                    form="equation_a4",
                    B1=b1,
                    B2=b2,
                    F_M=fm,
                    pressure_profile=profile,
                    basis=basis,
                    source=source,
                    base_source=CAPEX_BASE,
                )
            )
    for (
        key,
        equipment,
        material,
        form,
        fm,
        ref,
        chart_id,
        reference_id,
        profile,
        basis,
    ) in (
        (
            "C-101A/B",
            "Compressors, fans, & blowers: Compressor, centrifugal / axial / reciprocating",
            "Carbon steel",
            "direct_module",
            2.75,
            2.75,
            1,
            1,
            None,
            "Operating centrifugal compressor. Its carbon-steel reference has the same subtype.",
        ),
        (
            "C-101A/B drive",
            "Motors & generators: Explosion-proof",
            "Electric, explosion-proof",
            "direct_module",
            1.50,
            1.50,
            13,
            13,
            None,
            "Explosion-proof subtype is a project assumption. Table A.6 has no separate material split for this drive.",
        ),
        (
            "H-101",
            "Boilers, heaters, & furnaces: Nonreactive fired heater",
            "316SS process tubes",
            "fired_heater",
            2.80,
            2.15,
            55,
            53,
            "fired_heater",
            "Non-boiler heater with F_T = 1. Reference tubes are carbon steel at normal pressure.",
        ),
        (
            "T-101 trays",
            "Trays: Sieve",
            "316 stainless steel",
            "sieve_trays",
            1.85,
            1.00,
            61,
            60,
            None,
            "Carbon-steel reference trays keep the same size, count and Table A.5 quantity factor.",
        ),
    ):
        rows.append(
            dict(
                scope="cs4",
                item=key,
                equipment_class=equipment,
                material=material,
                form=form,
                F_BM=fm,
                F_BM0=ref,
                pressure_profile=profile,
                basis=basis,
                source=f"{TURTON_4E} Tables A.1 and A.5; Table A.6 ID {chart_id}, Fig. A.19 (chart read rounded to 0.05).",
                base_source=f"{TURTON_4E} §7.3.7 Eq. 7.16, Table A.5; Table A.6 ID {reference_id}, Fig. A.19 (chart read rounded to 0.05).",
            )
        )
    return rows


CAPEX_ITEMS = _cs4_capex_items()
CAPEX_PRESSURE = [
    dict(
        pressure_profile=profile,
        side=side,
        branch=branch,
        lower_barg=lower,
        upper_barg=upper,
        mode="unity" if lower is None else "equation_a3",
        C1=c1,
        C2=c2,
        C3=c3,
        source=f"{TURTON_4E} Table A.2 and Eq. A.3. Operating gauge pressure in barg; specified endpoints excluded.",
    )
    for profile, side, branch, lower, upper, c1, c2, c3 in (
        ("floating_head", "both_or_tubes", "low", None, 5, 0, 0, 0),
        (
            "floating_head",
            "shell_and_tubes",
            "high",
            5,
            140,
            0.03881,
            -0.11272,
            0.08183,
        ),
        ("floating_head", "tubes_only", "high", 5, 140, -0.00164, -0.00627, 0.01230),
        ("multiple_pipe", "governing", "low", None, 40, 0, 0, 0),
        ("multiple_pipe", "governing", "middle", 40, 100, 0.6072, -0.9120, 0.3327),
        ("multiple_pipe", "governing", "high", 100, 300, 13.1467, -12.6574, 3.0705),
        ("centrifugal_pump", "governing", "low", None, 10, 0, 0, 0),
        ("centrifugal_pump", "governing", "high", 10, 100, -0.3935, 0.3957, -0.00226),
        ("fired_heater", "process_tubes", "low", None, 10, 0, 0, 0),
        ("fired_heater", "process_tubes", "high", 10, 200, 0.1347, -0.2368, 0.1021),
    )
]
CAPEX_SIZING = [
    dict(
        scope=scope,
        item_or_service=name,
        quantity=quantity,
        value=value,
        unit=unit,
        required_F=factor,
        basis=basis,
        source=f"{TURTON_4E} {source}",
    )
    for scope, name, quantity, unit, value, factor, basis, source in (
        (
            "cs4",
            "E-103",
            "overall_heat_transfer_coefficient",
            CAPEX_U_UNIT,
            285,
            1,
            "conditional",
            "Tables 1.5 and 1.7, Example 5.4. Rounded U×F = 284.615 W/(m²·K); use 285 only for the matched steam-heated liquid with project F = 1.",
        ),
        (
            "cs4",
            "E-105",
            "overall_heat_transfer_coefficient",
            CAPEX_U_UNIT,
            850,
            None,
            "worked",
            "Example 11.2(b), Table 11.11 rule 8. The liquid product cooler example uses F = 0.9. Its U does not prescribe a project F.",
        ),
        (
            "generic",
            "gas_gas",
            "overall_heat_transfer_coefficient",
            CAPEX_U_UNIT,
            30,
            None,
            "generic_preliminary",
            "Table 11.11 rule 8, p. 348. Generic preliminary gas–gas service only; no pressure-specific basis.",
        ),
        (
            "cs4",
            "compressed_gas_gas",
            "overall_heat_transfer_coefficient",
            CAPEX_U_UNIT,
            None,
            None,
            "unresolved",
            "Table 11.11 rule 8 gives no pressure-specific match. The compressed service has no approved U.",
        ),
        (
            "cs4",
            "V-102",
            "working_fill_fraction",
            "fraction",
            0.5,
            None,
            "worked",
            "Example 11.2(a), Table 11.6 rule 5. The worked high-pressure separator has half its vessel volume for liquid.",
        ),
        (
            "cs4",
            "V-103",
            "working_fill_fraction",
            "fraction",
            0.5,
            None,
            "project_assumption",
            "Project analogy to a two-phase separator; Table 11.6 rule 5, Table 1.7, Examples 5.4 and 11.2(a). The latter sizes V-102.",
        ),
        (
            "cs4",
            "V-101",
            "working_fill_fraction",
            "fraction",
            None,
            None,
            "unresolved",
            "Table 1.7 identifies a storage drum; Table 11.6 rules 5–6 do not establish its working inventory or normal fill.",
        ),
    )
]

# Preserve the licensed transcription and identify its confirmed fourth-edition
# basis for exactly the purchased curves selected by the scoped assignments.
_selected_classes = {row["equipment_class"] for row in CAPEX_ITEMS}
for _correlation in CORRELATIONS:
    if _correlation["equipment_class"] in _selected_classes:
        _correlation["source"] = (
            f"{TURTON_4E} Table A.1; OpenPyTEA cost_correlations.csv (MIT, "
            f"commit {OPENPYTEA_COMMIT[:7]}), checked in HYSYS facts §17.2."
        )

WIDE = {
    "tbl_capex_items": CAPEX_ITEMS,
    "tbl_capex_pressure": CAPEX_PRESSURE,
    "tbl_capex_sizing": CAPEX_SIZING,
    "tbl_annualization_sensitivity": SENSITIVITY,
    "tbl_reference_carbon_prices": CARBON_PRICES,
    "tbl_utilities": UTILITIES,
    "tbl_prices": PRICES,
    "tbl_emissions": EMISSIONS,
    "tbl_heating_values": COMPONENT_HEATING_VALUES,
    "tbl_u_by_service": U_BY_SERVICE,
    "tbl_correlations": CORRELATIONS,
}

CS4_STUDY_TITLE = "cs4_full_study settings"
CS4_STUDY_INPUTS = {
    "run_name": ("cs4_full_study", "Dedicated full-study run folder."),
    "production_target": (
        100_000,
        "Annual benzene component production at 8,000 operating hours.",
    ),
    "product_name": ("Benzene", "Target component in product stream S15."),
    "purity_min": (0.995, "Minimum benzene mole fraction at the product stream."),
}


def cs4_study_tables():
    """Apply Haochen's full-study sizing choices to a separate set of rows."""
    study_items = [
        {
            **row,
            "basis": "Horizontal heater-feed drum. Size V-101 on total outgoing liquid.",
        }
        if row["item"] == "V-101"
        else row
        for row in CAPEX_ITEMS
    ]
    sizing = [
        {
            **row,
            "value": 0.5,
            "basis": "project_assumption",
            "source": f"{TURTON_4E} Table 11.6 rule 6. The cs4 study assumes half-full operation for the heater-feed drum.",
        }
        if row["item_or_service"] == "V-101"
        else row
        for row in CAPEX_SIZING
    ]
    for item, quantity, value, unit, source in (
        (
            "V-101",
            "liquid_holdup_time",
            30,
            "min",
            "Table 11.6 rule 6. The study assigns 30 min to total outgoing liquid, including recycle. The shared feed-drum setting is 10 min.",
        ),
        (
            "V-103",
            "liquid_holdup_time",
            5,
            "min",
            "Table 11.6 rule 5. The study assigns 5 min at half fill. Retain L/D = 3 when vapour capacity requires a larger diameter.",
        ),
        (
            "R-101",
            "reference_shell_diameter",
            2.3,
            "m",
            "Table 1.7. The study assumes one shell for both beds. Diameter is 2.3 m times the square root of the point's scale factor.",
        ),
        (
            "R-101",
            "overall_to_bed_length_ratio",
            1.42,
            "-",
            "Table 1.7. The comparison includes 14.2 m overall per 10 m of bed. Nominal cost uses the scaled bed volume.",
        ),
    ):
        sizing.append(
            dict(
                scope="cs4",
                item_or_service=item,
                quantity=quantity,
                value=value,
                unit=unit,
                required_F=None,
                basis="project_assumption",
                source=f"{TURTON_4E} {source}",
            )
        )
    return {**WIDE, "tbl_capex_items": study_items, "tbl_capex_sizing": sizing}


# Lists offered by Excel (inline lists only; the loader checks the values anyway).
# Columns formatted as Text ("@"), so a typed period such as 2025 or 2026-10 stays
# text in Excel rather than becoming a number or a date.
TEXT_COLUMNS = {"tbl_reference_carbon_prices": ("fx_date",)}

TABLE_GAP_ROWS = 2
VALIDATION_EXTENSION_ROWS = 200

CHOICE_COLUMNS = {
    "tbl_utilities": ("price_method", "heating_value"),
    "tbl_prices": ("role", "unit", "heating_value", "basis"),
    "tbl_emissions": ("unit", "basis"),
    "tbl_heating_values": ("unit", "basis"),
    "tbl_reference_carbon_prices": ("unit",),
}

WIDTHS = {
    "key": 34,
    "value": 14,
    "unit": 14,
    "category": 16,
    "required": 10,
    "min": 10,
    "max": 10,
    "source": 70,
    "source_year": 12,
    "note": 60,
    "label": 50,
    "utility": 16,
    "hysys_utility_tag": 20,
    "price_method": 18,
    "x_quantity": 40,
    "material": 16,
    "stream": 26,
    "equipment_class": 60,
    "service": 34,
    "revision": 34,
    "gwp_basis": 14,
    "basis": 24,
    "size_basis": 14,
    "scope": 14,
    "item": 22,
    "item_or_service": 24,
    "form": 19,
    "quantity": 35,
    "pressure_profile": 23,
    "side": 20,
    "base_source": 60,
}
FLAG_MARKERS = ("restated", "unsourced", "placeholder", "not yet")


# ---------------------------------------------------------------------------
# Writing
# ---------------------------------------------------------------------------


def long_rows(sheet: str) -> list[dict]:
    defaults = LONG[sheet]
    specs = keys_of(sheet)
    missing = [s.key for s in specs if s.key not in defaults]
    extra = [k for k in defaults if f"{sheet}.{k}" not in KEYS_BY_ROW_ID]
    if missing or extra:
        raise SystemExit(f"{sheet}: rows missing {missing}, unknown {extra}")
    rows = []
    for spec in specs:
        value, unit, category, low, high, source, year, note = defaults[spec.key]
        rows.append(
            {
                "key": spec.key,
                "value": value,
                "unit": unit,
                "category": category,
                "required": spec.required,
                "min": low,
                "max": high,
                "source": source,
                "source_year": year,
                "note": note or None,
            }
        )
    return rows


def add_table(
    ws,
    spec,
    rows: list[dict],
    top: int,
    *,
    extra_validation_rows: int = VALIDATION_EXTENSION_ROWS,
) -> int:
    """Write a caption at ``top``, the Table below it; return the Table's last row."""
    columns = spec.column_names
    ws.cell(top, 1, spec.caption).font = Font(bold=True, size=12)
    header = top + 1
    for j, name in enumerate(columns, start=1):
        ws.cell(header, j, name)
    for i, row in enumerate(rows, start=header + 1):
        unknown = set(row) - set(columns)
        if unknown:
            raise SystemExit(f"{spec.name}: unknown columns {sorted(unknown)}")
        for j, name in enumerate(columns, start=1):
            ws.cell(i, j, row.get(name))
    last = header + len(rows)
    ref = f"A{header}:{get_column_letter(len(columns))}{last}"
    table = Table(displayName=spec.name, ref=ref)
    table.tableStyleInfo = TableStyleInfo(name="TableStyleMedium2", showRowStripes=True)
    ws.add_table(table)
    for name in TEXT_COLUMNS.get(spec.name, ()):
        col_index = columns.index(name) + 1
        for r in range(header + 1, last + 1):
            ws.cell(r, col_index).number_format = "@"
    for name in CHOICE_COLUMNS.get(spec.name, ()):
        col = spec.column(name)
        letter = get_column_letter(columns.index(name) + 1)
        validation = DataValidation(
            type="list", formula1='"' + ",".join(col.choices) + '"', allow_blank=True
        )
        validation.add(f"{letter}{header + 1}:{letter}{last + extra_validation_rows}")
        ws.add_data_validation(validation)
    for j, name in enumerate(columns, start=1):
        letter = get_column_letter(j)
        width = WIDTHS.get(name, 12)
        if (
            ws.column_dimensions[letter].width is None
            or ws.column_dimensions[letter].width < width
        ):
            ws.column_dimensions[letter].width = width
    if spec.name in CAPEX_TABLES:
        # Shared sheet widths also serve the legacy tables. Wrap the material
        # bases and citations within those columns.
        for idx in range(header + 1, last + 1):
            lines = 1
            for j in range(1, len(columns) + 1):
                cell = ws.cell(idx, j)
                is_text = isinstance(cell.value, str)
                cell.alignment = Alignment(wrap_text=is_text, vertical="top")
                if not is_text:
                    continue
                width = int(ws.column_dimensions[get_column_letter(j)].width * 0.88)
                lines = max(lines, len(textwrap.wrap(cell.value, max(8, width))))
            ws.row_dimensions[idx].height = 16 * lines + 3
    return last


def flagged_values(wide=None) -> list[str]:
    out = []
    for sheet, defaults in LONG.items():
        for key, (*_, source, _year, _note) in defaults.items():
            if source and any(m in source for m in FLAG_MARKERS):
                out.append(f"{sheet}.{key}: {source}")
    for table, rows in (WIDE if wide is None else wide).items():
        if table == "tbl_correlations":
            continue
        for row in rows:
            source = row.get("source", "")
            if (
                any(m in source for m in FLAG_MARKERS)
                or row.get("basis") == "unresolved"
            ):
                name = row.get("item_or_service") or next(iter(row.values()))
                out.append(f"{table} '{name}': {source}")
    out.append(
        f"tbl_correlations: all {len(CORRELATIONS)} purchased curves retain the "
        "OpenPyTEA attribution. Selected cs4 curves cite their fourth-edition check. "
        "Their scoped material and pressure factors are in the two CapEx tables."
    )
    for (category, kind), text in SECOND_TRANSCRIPTION_DIFFERS.items():
        out.append(f"tbl_correlations '{category}: {kind}': {text}")
    return out


def write_readme(ws, *, cs4_full_study=False, wide=None) -> None:
    ws.column_dimensions["A"].width = 16
    for letter, width in zip("BCDEFGH", (30, 34, 10, 22, 10, 30, 100)):
        ws.column_dimensions[letter].width = width
    wrap = Alignment(wrap_text=True, vertical="top")
    r = 1
    ws.cell(
        r,
        1,
        CS4_STUDY_TITLE
        if cs4_full_study
        else "optim_settings.xlsx: the settings workbook of the optimization layer",
    ).font = Font(bold=True, size=14)
    r += 1
    intro = (
        "Every number a user may set lives in this workbook (decision 13). The loader C0 "
        "(python -m sketch2sim.optim.settings) reads it once per run, refuses anything that "
        "could be read wrongly, validates it and freezes runs/<run_name>/settings_resolved.json "
        "before HYSYS starts. Copy the template per project (python -m sketch2sim.optim.settings "
        "new my_run.xlsx), name the run in the run sheet, fill the run inputs and edit any "
        "other row; every row carries its source and source year. This sheet is generated "
        "from the loader's schema and is not read by C0."
    )
    notice = (
        "The correlations sheet is seeded from OpenPyTEA's transcription of Turton's "
        "Table A.1 (MIT License, Copyright (c) 2025 Panji Tamarona); the notice ships "
        "beside this template in THIRD_PARTY_NOTICES.md."
    )
    if cs4_full_study:
        intro = (
            "Copy this workbook to retain the cs4 full-study inputs. C0 freezes "
            "the selected settings in runs/<run_name>/settings_resolved.json. "
            "To regenerate a copy, run this command from the project root with "
            "a new output filename.\n"
            r".\.venv\Scripts\python.exe -B tools\optim\build_settings_template.py "
            "--cs4-full-study --out my_study.xlsx"
        )
        notice = (
            "The correlations sheet uses OpenPyTEA's transcription of Turton's "
            "Table A.1. Its MIT license and attribution (Copyright (c) 2025 Panji "
            "Tamarona) are in the project at sketch2sim/optim/settings/THIRD_PARTY_NOTICES.md."
        )
    ws.cell(r, 1, intro).alignment = wrap
    ws.merge_cells(start_row=r, start_column=1, end_row=r, end_column=8)
    ws.row_dimensions[r].height = 60
    r += 2
    for title, lines in (
        ("Three rules", README_RULES),
        ("What C0 does", README_REFUSALS),
        (
            "Values to check at M1 (restated, unsourced or placeholder in this version)",
            flagged_values(wide),
        ),
        ("Third-party data", (notice,)),
    ):
        ws.cell(r, 1, title).font = Font(bold=True, size=12)
        r += 1
        for line in lines:
            cell = ws.cell(r, 2, line)
            cell.alignment = wrap
            ws.merge_cells(start_row=r, start_column=2, end_row=r, end_column=8)
            ws.row_dimensions[r].height = 15 * (1 + len(line) // 180)
            r += 1
        r += 1
    ws.cell(r, 1, "Every key and column").font = Font(bold=True, size=12)
    r += 1
    for j, name in enumerate(
        (
            "sheet",
            "Table",
            "key or column",
            "kind",
            "unit",
            "required",
            "range",
            "meaning",
        ),
        start=1,
    ):
        ws.cell(r, j, name).font = Font(bold=True)
    for row in readme_rows(cs4_full_study=cs4_full_study):
        r += 1
        values = (
            row.sheet,
            row.table,
            row.key,
            row.kind,
            row.units,
            row.required,
            row.limits,
            row.meaning,
        )
        for j, value in enumerate(values, start=1):
            ws.cell(r, j, value).alignment = wrap
    ws.freeze_panes = "A2"


def build(out: Path, *, cs4_full_study: bool = False) -> None:
    if cs4_full_study and out.exists() and out.samefile(TEMPLATE_PATH):
        raise ValueError("a cs4 full-study build requires its own output workbook")
    wide = cs4_study_tables() if cs4_full_study else WIDE
    wb = openpyxl.Workbook()
    wb.remove(wb.active)
    for sheet in SHEETS:
        ws = wb.create_sheet(sheet)
        if sheet == "readme":
            write_readme(ws, cs4_full_study=cs4_full_study, wide=wide)
            continue
        top = 1
        sheet_tables = [table for table in TABLES if table.sheet == sheet]
        for spec in sheet_tables:
            rows = long_rows(sheet) if spec.form == "long" else wide[spec.name]
            if cs4_full_study and sheet == "run":
                for row in rows:
                    if row["key"] in CS4_STUDY_INPUTS:
                        row["value"], row["note"] = CS4_STUDY_INPUTS[row["key"]]
                        row["source"] = (
                            "Full-study C0 folder selected by the Codex orchestrator."
                            if row["key"] == "run_name"
                            else "Approved cs4 full-study production basis."
                        )
            # Dropdowns may cover blank rows up to the next table's caption.
            extra_rows = (
                VALIDATION_EXTENSION_ROWS
                if spec is sheet_tables[-1]
                else TABLE_GAP_ROWS
            )
            last = add_table(ws, spec, rows, top, extra_validation_rows=extra_rows)
            top = last + TABLE_GAP_ROWS + 1
        ws.freeze_panes = "B3"
    wb.properties.title = CS4_STUDY_TITLE if cs4_full_study else "optim_settings"
    wb.properties.creator = "tools/optim/build_settings_template.py"
    out.parent.mkdir(parents=True, exist_ok=True)
    wb.save(out)


def rewrite_readme(path: Path) -> None:
    wb = openpyxl.load_workbook(path)
    index = wb.sheetnames.index("readme")
    wb.remove(wb["readme"])
    full_study = wb.properties.title == CS4_STUDY_TITLE
    write_readme(
        wb.create_sheet("readme", index),
        cs4_full_study=full_study,
        wide=cs4_study_tables() if full_study else WIDE,
    )
    wb.save(path)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    parser.add_argument("--out", type=Path, default=TEMPLATE_PATH)
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--readme-only", action="store_true")
    mode.add_argument(
        "--cs4-full-study",
        action="store_true",
        help="build the approved study settings at a separate --out path",
    )
    args = parser.parse_args(argv)
    if args.readme_only:
        rewrite_readme(args.out)
        print(f"Rewrote the readme sheet of {args.out}")
    else:
        if args.cs4_full_study and args.out.resolve() == TEMPLATE_PATH.resolve():
            parser.error("--cs4-full-study requires a separate --out path")
        build(args.out, cs4_full_study=args.cs4_full_study)
        print(f"Wrote {args.out}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
