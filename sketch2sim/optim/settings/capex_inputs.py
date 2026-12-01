"""Validate the scoped equipment, pressure and sizing inputs frozen by C0.

The stored coefficients and their provenance travel with the study. The
downstream metrics code applies a factor only to an identified physical case.
"""

from __future__ import annotations

from collections import defaultdict

from sketch2sim.optim.settings.catalogue import (
    CAPEX_TABLES,
    CAPEX_U_UNIT,
    LOADER_VERSION,
    STUDY_SIZING_UNITS,
    TABLES_BY_NAME,
    norm,
)
from sketch2sim.optim.settings.errors import Problem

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

HEAT_TRANSFER = "overall_heat_transfer_coefficient"
WORKING_FILL = "working_fill_fraction"
# A populated assignment must keep its supported kind of evidence and any
# required F. An explicitly unresolved row may withhold a value in any study.
SIZING_BASIS = {
    ("cs4", "e-103", HEAT_TRANSFER): ("conditional", 1),
    ("cs4", "e-105", HEAT_TRANSFER): ("worked", None),
    ("cs4", "compressed_gas_gas", HEAT_TRANSFER): ("unresolved", None),
    ("generic", "gas_gas", HEAT_TRANSFER): ("generic_preliminary", None),
    ("cs4", "v-101", WORKING_FILL): ("project_assumption", None),
    ("cs4", "v-102", WORKING_FILL): ("worked", None),
    ("cs4", "v-103", WORKING_FILL): ("project_assumption", None),
    ("cs4", "v-101", "liquid_holdup_time"): ("project_assumption", None),
    ("cs4", "v-103", "liquid_holdup_time"): ("project_assumption", None),
    ("cs4", "r-101", "reference_shell_diameter"): ("project_assumption", None),
    ("cs4", "r-101", "overall_to_bed_length_ratio"): ("project_assumption", None),
}
SIZING_SERVICES = {key[:2] for key in SIZING_BASIS}

PROFILE_SIDES = {
    "floating_head": {"both_or_tubes", "shell_and_tubes", "tubes_only"},
    "centrifugal_pump": {"governing"},
    "multiple_pipe": {"governing"},
    "fired_heater": {"process_tubes"},
}


def _key(row, names):
    return tuple(norm(str(row[name])) for name in names)


_KEY_COLUMNS = {
    section: TABLES_BY_NAME[table].key_columns
    for table, section in CAPEX_TABLES.items()
}


def capex_row_path(section, row):
    """Identify a row from its original components, escaping the dotted-path separator."""
    parts = [
        str(row.get(column)).replace("\\", "\\\\").replace(".", "\\.")
        for column in _KEY_COLUMNS[section]
    ]
    return ".".join(("capex_inputs", section, *parts))


def _check_pressure(rows, where):
    problems = []
    intervals = defaultdict(list)
    for row in rows:
        label = capex_row_path("pressure_branches", row)
        low, high = row["lower_barg"], row["upper_barg"]
        coefficients = tuple(row[key] for key in ("C1", "C2", "C3"))
        profile = row["pressure_profile"]
        if profile in PROFILE_SIDES and row["side"] not in PROFILE_SIDES[profile]:
            problems.append(
                Problem(
                    where(label + ".side"),
                    "side is inconsistent with the pressure profile",
                )
            )
        if profile == "vessel_a2":
            problems.append(
                Problem(
                    where(label), "Eq. A.2 is fixed and takes no tabulated branches"
                )
            )
        if row["mode"] == "equation_a3":
            if low is None or any(value is None for value in coefficients):
                problems.append(
                    Problem(
                        where(label),
                        "Eq. A.3 requires a lower limit and all three coefficients",
                    )
                )
        elif row["mode"] == "unity" and coefficients not in (
            (None, None, None),
            (0, 0, 0),
        ):
            problems.append(
                Problem(
                    where(label),
                    "a unity branch takes three zero coefficients or three blanks",
                )
            )
        lower = 0 if low is None else low
        if high is None or lower < 0 or lower >= high:
            problems.append(
                Problem(where(label), "expected increasing nonnegative limits in barg")
            )
            continue
        # A common low floating-head branch applies to either supported side assignment.
        sides = (
            ("shell_and_tubes", "tubes_only")
            if row["side"] == "both_or_tubes"
            else (row["side"],)
        )
        for side in sides:
            intervals[(profile, side)].append((lower, high, label))
    for entries in intervals.values():
        entries.sort()
        end = None
        for low, high, label in entries:
            if end is not None and low < end:
                problems.append(
                    Problem(
                        where(label),
                        "overlapping branches for the same pressure profile and side",
                    )
                )
            end = high if end is None else max(end, high)
    return problems


def _check_item(row, classes, profile_sides, where):
    label = capex_row_path("items", row)
    problems = []
    equipment, form, profile = (
        row["equipment_class"],
        row["form"],
        row["pressure_profile"],
    )
    if equipment not in classes:
        problems.append(
            Problem(
                where(label + ".equipment_class"), "no matching purchased-cost class"
            )
        )
    if row["scope"] == "cs4":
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
    base = row["base_source"]
    if form == "equation_a4":
        if row["F_BM"] is not None or row["F_BM0"] is not None:
            problems.append(
                Problem(
                    where(label),
                    "Eq. A.4 uses B1, B2 and F_M instead of direct module factors",
                )
            )
        if any(row[field] is not None for field in ("B1", "B2", "F_M")) and not base:
            problems.append(
                Problem(
                    where(label + ".base_source"),
                    "cite the supported Eq. A.4 base relation",
                )
            )
    else:
        if any(row[field] is not None for field in ("B1", "B2", "F_M")):
            problems.append(
                Problem(where(label), "a Table A.5 form takes no B1, B2 or F_M")
            )
        if row["F_BM0"] is not None and not base:
            problems.append(
                Problem(
                    where(label + ".base_source"),
                    "cite the base-condition module factor",
                )
            )
    if form in ("sieve_trays", "direct_module"):
        if profile is not None:
            problems.append(
                Problem(
                    where(label + ".pressure_profile"),
                    "this Table A.5 form has no pressure term",
                )
            )
    elif profile == "vessel_a2":
        if form != "equation_a4" or not str(equipment).startswith(
            ("Pressure vessels:", "Towers:")
        ):
            problems.append(
                Problem(
                    where(label),
                    "Eq. A.2 applies to a vessel or tower with the Eq. A.4 form",
                )
            )
    elif profile not in profile_sides:
        problems.append(
            Problem(
                where(label + ".pressure_profile"),
                "no matching tabulated pressure profile",
            )
        )
    else:
        sides = profile_sides[profile]
        if form == "fired_heater" and sides != {"process_tubes"}:
            problems.append(
                Problem(
                    where(label + ".pressure_profile"),
                    "a fired heater requires the process-tube profile",
                )
            )
        if form == "equation_a4" and "process_tubes" in sides:
            problems.append(
                Problem(
                    where(label + ".pressure_profile"),
                    "the fired-heater pressure side cannot be used for this form",
                )
            )
        if form == "equation_a4" and str(equipment).startswith(
            ("Pressure vessels:", "Towers:")
        ):
            problems.append(
                Problem(
                    where(label + ".pressure_profile"),
                    "these vessels and towers use Eq. A.2",
                )
            )
    return problems


def _check_sizing(row, where, has_feed_drum_holdup):
    label = capex_row_path("sizing", row)
    problems = []
    value, basis, quantity = row["value"], row["basis"], row["quantity"]
    if (value is None) != (basis == "unresolved"):
        problems.append(
            Problem(
                where(label + ".value"),
                "only an unresolved sizing input has a blank value",
            )
        )
    required_f = row["required_F"]
    scope, item = _key(row, ("scope", "item_or_service"))
    supported = SIZING_BASIS.get((scope, item, quantity))
    if (scope, item, quantity) == (
        "cs4",
        "v-101",
        WORKING_FILL,
    ) and not has_feed_drum_holdup:
        # The historical storage drum has no working-inventory basis. The
        # study's half-fill assumption belongs to its heater-feed holdup row.
        supported = ("unresolved", None)
    if supported is not None:
        expected_basis, expected_f = supported
        if basis != "unresolved" and (basis, required_f) != supported:
            message = f"the approved sizing basis for this service is {quantity}, {expected_basis}"
            if expected_f is not None:
                message += f", requiring F={expected_f:g}"
            problems.append(Problem(where(label), message))
    elif (scope, item) in SIZING_SERVICES or (
        scope == "cs4" and quantity in STUDY_SIZING_UNITS
    ):
        problems.append(
            Problem(
                where(label + ".quantity"),
                "no approved sizing basis for this equipment and quantity",
            )
        )
    if basis == "generic_preliminary" and (
        scope != "generic" or quantity != HEAT_TRANSFER
    ):
        problems.append(
            Problem(
                where(label + ".basis"),
                "use a generic preliminary coefficient only for an explicitly generic service",
            )
        )
    if quantity == HEAT_TRANSFER:
        if row["unit"] != CAPEX_U_UNIT:
            problems.append(
                Problem(where(label + ".unit"), f"use {CAPEX_U_UNIT} for this quantity")
            )
        if (required_f is not None) != (basis == "conditional"):
            problems.append(
                Problem(
                    where(label + ".required_F"),
                    "a conditional coefficient requires its correction factor",
                )
            )
    elif quantity == WORKING_FILL:
        if basis == "conditional":
            problems.append(
                Problem(
                    where(label + ".basis"),
                    "a conditional vessel fill has no supported condition field",
                )
            )
        if row["unit"] != "fraction" or (value is not None and value > 1):
            problems.append(
                Problem(where(label + ".value"), "working fill is a fraction in (0, 1]")
            )
        if required_f is not None:
            problems.append(
                Problem(
                    where(label + ".required_F"),
                    "a vessel fill takes no exchanger correction factor",
                )
            )
    elif quantity in STUDY_SIZING_UNITS:
        if row["unit"] != STUDY_SIZING_UNITS[quantity]:
            problems.append(
                Problem(
                    where(label + ".unit"),
                    f"use {STUDY_SIZING_UNITS[quantity]} for {quantity}",
                )
            )
        if (
            quantity == "overall_to_bed_length_ratio"
            and value is not None
            and value < 1
        ):
            problems.append(
                Problem(
                    where(label + ".value"),
                    "overall length must be at least the bed length",
                )
            )
        if required_f is not None or basis == "conditional":
            problems.append(
                Problem(
                    where(label + ".required_F"),
                    "a vessel sizing input takes no exchanger correction factor",
                )
            )
    if required_f is not None and required_f <= 0:
        problems.append(
            Problem(
                where(label + ".required_F"),
                "the required correction factor must be positive",
            )
        )
    return problems


def check_capex_inputs(data, where):
    """Check table references, field applicability and unambiguous intervals."""
    section = data["capex_inputs"]
    problems = []
    if data["loader_version"] != LOADER_VERSION:
        problems.append(
            Problem(
                "loader_version",
                f"the scoped CapEx layout requires version {LOADER_VERSION}",
            )
        )
    for name, target in CAPEX_TABLES.items():
        keys = TABLES_BY_NAME[name].key_columns
        seen = set()
        for row in section[target]:
            ident = _key(row, keys)
            if ident in seen:
                problems.append(
                    Problem(
                        where(capex_row_path(target, row)), "duplicate scoped input key"
                    )
                )
            seen.add(ident)
    pressures = section["pressure_branches"]
    problems.extend(_check_pressure(pressures, where))
    profiles = defaultdict(set)
    for row in pressures:
        profiles[row["pressure_profile"]].add(row["side"])
    classes = {entry["equipment_class"] for entry in data["correlations"]}
    for row in section["items"]:
        problems.extend(_check_item(row, classes, profiles, where))
    sizing = section["sizing"]
    has_feed_drum_holdup = any(
        _key(row, _KEY_COLUMNS["sizing"]) == ("cs4", "v-101", "liquid_holdup_time")
        for row in sizing
    )
    for row in sizing:
        problems.extend(_check_sizing(row, where, has_feed_drum_holdup))
    return problems
