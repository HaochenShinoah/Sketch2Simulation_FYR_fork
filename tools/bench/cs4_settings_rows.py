"""The rows of the settings template that were written for cs4 (sprint stream A-S2, part P12b).

A bench file (STRUCTURE.md, section 10): the chain never imports it, and the template that
``python -m sketch2sim.optim.settings new`` copies holds none of these rows. The template
builder ``tools/optim/build_settings_template.py`` reads them only for its two bench builds:
``--cs4-bench`` (the bench workbook ``tools/bench/cs4_settings/optim_settings.xlsx``,
the template as it stood before the split: the committed file holds its bytes, and a
fresh build equals it member for member but for the times in ``docProps/core.xml``) and
``--cs4-full-study``. Moved verbatim from the builder on 2 December 2026; nothing here
is a general table row.

What is here: the scoped purchases of the cs4 study (``tbl_capex_items``), its scoped sizing
inputs (``tbl_capex_sizing``, scope ``cs4``), the price rows of its two raw materials, the
heating values of its four species, and the original texts of the general rows whose text
named the case (the general template words them without the case; their values are equal).
"""

from __future__ import annotations

from typing import Any

from sketch2sim.optim.settings.capex_inputs import (
    _KEY_COLUMNS,
    HEAT_TRANSFER,
    WORKING_FILL,
    _key,
    capex_row_path,
)
from sketch2sim.optim.settings.catalogue import CAPEX_U_UNIT, STUDY_SIZING_UNITS
from sketch2sim.optim.settings.errors import Problem, SettingsError


def capex_items(TURTON_4E: str, CAPEX_BASE: str) -> list[dict[str, Any]]:  # noqa: N803
    """The scoped purchases of the cs4 study, one per costing key (``tbl_capex_items``)."""
    return _cs4_capex_items(TURTON_4E, CAPEX_BASE)


def _cs4_capex_items(TURTON_4E, CAPEX_BASE):  # noqa: N803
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


SIZING_BEFORE_GENERIC: tuple[tuple, ...] = (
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
)
"""The scoped sizing inputs of ``tbl_capex_sizing`` that stand before its generic row
(scope, item or service, quantity, unit, value, required F, basis, source after the book)."""

SIZING_AFTER_GENERIC: tuple[tuple, ...] = (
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
"""The scoped sizing inputs that stand after the generic row."""

PRICES: list[dict[str, Any]] = [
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
"""The price rows of the case's two raw materials (``tbl_prices``, after the fuel)."""

HEATING_VALUES: list[dict[str, Any]] = [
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
"""The heating values of the case's four species (``tbl_heating_values``)."""

TRAY_T101 = (
    "the shipped 0.6 is the efficiency Turton assumes for T-101 of cs4 (Problem 13.7, "
    "and Example 11.2(e) with a margin of 10 %) and the average plate efficiency he "
    "reports for an operating benzene-toluene column, a value he places within the range "
    "found for such columns (section 21.3.2, Figures 21.16 and 21.18); Turton et al., 4th "
    "ed. (2012), checked in the full text on 2026-11-26; decision 15 (2) of the plan"
)
"""The original sentence of the source of ``sizing.tray_efficiency_distillation``."""

TEXTS: dict[tuple[str, str], str] = {
    ("sizing", "electric_drive_efficiency_compressor"): (
        "Turton et al., 4th ed. (2012), Example 8.9(d) and Figure 8.7. C-101 shaft power is 49.1 kW."
    ),
    ("sizing", "electric_drive_efficiency_pump"): (
        "Turton et al., 4th ed. (2012), Example 8.9(f) and Figure 8.7. P-101 shaft power is 14.2 kW."
    ),
}
"""The original sources of two long rows, by (sheet, key)."""

OPTIMIZER_SOLVE_BUDGET_CASE = "(a healthy cs4 run at budget 400)"
MORRIS_R_NOTE = (
    "M2 recomputes the kept set from 4 and 6 of the 10 trajectories on the "
    "first cs4 Morris run, which fixes morris_r."
)
HP_STEAM_LATENT_SOURCE = "Turton et al., 4th ed. (2012), Example 8.9(a), E-101"
HP_STEAM_LATENT_HEAT_KJ_KG = 1699.3
"""The bench's HP steam latent heat (kJ/kg; its source above). The general template takes
the steam table's 1698.0 kJ/kg since Haochen's word of 3 Dec 2026, about 00:01 (point 9;
review R48); the bench workbook keeps this value."""
CW_HEAT_CAPACITY_SOURCE = (
    "Cooling-water heat capacity in kJ/(kg K) follows Turton et al., "
    "4th ed. (2012), Example 8.9(b)."
)
"""The original sentence on the cooling-water heat capacity in the source of its row."""
CW_DENSITY_SOURCE = "Water density in kg/m3 follows Example 20.5."
"""The original sentence on the water density in the same source."""
README_MEANINGS = {("tbl_capex_items", "scope"): "The equipment scope, e.g. cs4."}
"""The readme's original column texts (amendment 19, 19.3, D5: the catalogue words them
without the case; the two bench builds keep these)."""

FIRED_HEAT_SOURCE = (
    "furnace efficiency 0.85 (NCV): plan sections 7.3 and 10.2, flagged "
    "unsourced; the duty is priced as duty / efficiency at the prices sheet's fuel "
    "price; HYSYS utility name read by probe 2"
)
"""The original source of the row Fired Heat (the general template takes amendment 18, K2)."""
CORRELATIONS_README = (
    "OpenPyTEA attribution. Selected cs4 curves cite their fourth-edition check. "
    "Their scoped material and pressure factors are in the two CapEx tables."
)
"""The original tail of the readme's line on ``tbl_correlations``."""


# -- the cs4 approvals of the bench (amendment 19, 19.3, D4) ------------------------------
# Moved from the loader's C0 (settings/capex_inputs.py) on the advising session's ruling (a)
# of 2 December 2026: the bench build (build_settings_template.py --cs4-bench and
# --cs4-full-study, through ``build``), A-S2's bench tools and the bench tests call
# check_cs4_purchases; no chain module calls it. A limit of the bench path: C0 no longer
# refuses a hand-edited cs4 row for an approval; a bench workbook is checked where it is
# built.

# These assignments identify the approved cs4 purchases. Numerical factors
# and separately sourced rows for other studies remain workbook inputs.
CS4_CLASSES = {
    "Pressure vessels: Horizontal": ("equation_a4", "vessel_a2", ("V-101",)),
    "Pressure vessels: Vertical": (
        "equation_a4",
        "vessel_a2",
        ("V-102", "V-103", "R-101"),
    ),
    "Towers: Tray and packed": ("equation_a4", "vessel_a2", ("T-101",)),
    "Pumps: Centrifugal": ("equation_a4", "centrifugal_pump", ("P-101A/B",)),
    "Heat exchangers: Floating head": (
        "equation_a4",
        "floating_head",
        ("E-101", "E-102", "T-101/cond", "T-101/reb"),
    ),
    "Heat exchangers: Multiple pipe": (
        "equation_a4",
        "multiple_pipe",
        ("E-103", "E-105"),
    ),
    "Compressors, fans, & blowers: Compressor, centrifugal / axial / reciprocating": (
        "direct_module",
        None,
        ("C-101A/B",),
    ),
    "Motors & generators: Explosion-proof": (
        "direct_module",
        None,
        ("C-101A/B drive",),
    ),
    "Boilers, heaters, & furnaces: Nonreactive fired heater": (
        "fired_heater",
        "fired_heater",
        ("H-101",),
    ),
    "Trays: Sieve": ("sieve_trays", None, ("T-101 trays",)),
}
CS4_PURCHASE_CLASSES = {
    item: equipment
    for equipment, (_, _, items) in CS4_CLASSES.items()
    for item in items
}

CS4_SIZING_BASIS = {
    ("cs4", "e-103", HEAT_TRANSFER): ("conditional", 1),
    ("cs4", "e-105", HEAT_TRANSFER): ("worked", None),
    ("cs4", "compressed_gas_gas", HEAT_TRANSFER): ("unresolved", None),
    ("cs4", "v-101", WORKING_FILL): ("project_assumption", None),
    ("cs4", "v-102", WORKING_FILL): ("worked", None),
    ("cs4", "v-103", WORKING_FILL): ("project_assumption", None),
    ("cs4", "v-101", "liquid_holdup_time"): ("project_assumption", None),
    ("cs4", "v-103", "liquid_holdup_time"): ("project_assumption", None),
    ("cs4", "r-101", "reference_shell_diameter"): ("project_assumption", None),
    ("cs4", "r-101", "overall_to_bed_length_ratio"): ("project_assumption", None),
}
CS4_SIZING_SERVICES = {key[:2] for key in CS4_SIZING_BASIS}


def cs4_purchase_problems(data, where=str):
    """The cs4 approvals of a loaded workbook's scoped CapEx rows, as C0 checked them
    before D4: a list of problems, empty when every row of scope ``cs4`` keeps its approved
    class, form, profile and sizing basis. ``data`` holds ``capex_inputs``."""
    section = data["capex_inputs"]
    problems = []
    for row in section["items"]:
        if row["scope"] != "cs4":
            continue
        label = capex_row_path("items", row)
        equipment, form, profile = (
            row["equipment_class"],
            row["form"],
            row["pressure_profile"],
        )
        assigned_class = CS4_PURCHASE_CLASSES.get(row["item"])
        if assigned_class is not None and equipment != assigned_class:
            problems.append(
                Problem(
                    where(label + ".equipment_class"),
                    f"the selected cs4 purchase {row['item']} uses {assigned_class}",
                )
            )
        selected = CS4_CLASSES.get(equipment)
        if selected is None or (form, profile) != selected[:2]:
            problems.append(
                Problem(
                    where(label),
                    "module form or pressure profile does not match the selected cs4 class",
                )
            )
    sizing = section["sizing"]
    has_feed_drum_holdup = any(
        _key(row, _KEY_COLUMNS["sizing"]) == ("cs4", "v-101", "liquid_holdup_time")
        for row in sizing
    )
    for row in sizing:
        scope, item = _key(row, ("scope", "item_or_service"))
        if scope != "cs4":
            continue
        label = capex_row_path("sizing", row)
        basis, quantity, required_f = row["basis"], row["quantity"], row["required_F"]
        supported = CS4_SIZING_BASIS.get((scope, item, quantity))
        if (scope, item, quantity) == ("cs4", "v-101", WORKING_FILL) and not (
            has_feed_drum_holdup
        ):
            # The historical storage drum has no working-inventory basis. The
            # study's half-fill assumption belongs to its heater-feed holdup row.
            supported = ("unresolved", None)
        if supported is not None:
            expected_basis, expected_f = supported
            if basis != "unresolved" and (basis, required_f) != supported:
                message = (
                    "the approved sizing basis for this service is "
                    f"{quantity}, {expected_basis}"
                )
                if expected_f is not None:
                    message += f", requiring F={expected_f:g}"
                problems.append(Problem(where(label), message))
        elif (scope, item) in CS4_SIZING_SERVICES or quantity in STUDY_SIZING_UNITS:
            problems.append(
                Problem(
                    where(label + ".quantity"),
                    "no approved sizing basis for this equipment and quantity",
                )
            )
    return problems


class Cs4ApprovalError(SettingsError):
    """A workbook breaks an approval of the cs4 study: the bench check refused it (a
    ``SettingsError``, so that a caller that catches C0's refusals catches it too)."""

    header = "the bench check refused an approval of the cs4 study"


def check_cs4_purchases(data, where=str):
    """Raise :class:`Cs4ApprovalError` with every cs4 approval that a loaded workbook
    breaks (:func:`cs4_purchase_problems`); return None when it breaks none."""
    problems = cs4_purchase_problems(data, where)
    if problems:
        raise Cs4ApprovalError(problems)


def workbook_capex_rows(path):
    """The scoped CapEx rows of a workbook file as C0 reads them, with no run row filled:
    C0's reader ``read_workbook`` (tables found by a case-folded name, cells converted as
    C0 converts them, a cell problem refused) and the loader's ``_wide_dict`` (choice cells
    in their canonical spelling), so that the bench check sees what C0 sees. A workbook
    without the scoped CapEx tables is refused. The shape that
    :func:`cs4_purchase_problems` reads."""
    from sketch2sim.optim.settings.catalogue import CAPEX_TABLES
    from sketch2sim.optim.settings.loader import _wide_dict
    from sketch2sim.optim.settings.workbook import read_workbook

    content = read_workbook(path)
    missing = sorted(name for name in CAPEX_TABLES if name not in content.wide)
    if missing:
        raise Cs4ApprovalError(
            [Problem(str(path), f"the scoped CapEx tables {missing} are missing")]
        )
    section = {}
    for name, key in CAPEX_TABLES.items():
        section[key] = [
            _wide_dict(row, capex_row_path(key, row), {}, provenance="")
            for row in content.wide[name]
        ]
    return {"capex_inputs": section}


def check_built_workbook(path):
    """The bench build's check (amendment 19, 19.3, D4): the cs4 approvals of the rows of
    a workbook file, as the bench build wrote it (no C0 involved); raises
    :class:`Cs4ApprovalError` when one is broken."""
    check_cs4_purchases(workbook_capex_rows(path))
