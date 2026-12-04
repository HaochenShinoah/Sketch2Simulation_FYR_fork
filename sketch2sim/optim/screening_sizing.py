"""Screening CapEx by equipment class: a study estimate for any flowsheet (sprint A-S2).

CapEx, study estimate: Turton's study estimate (4th ed., Table 7.1, PDF p. 203:
the major equipment, each roughly sized and priced from generalized charts),
which his section 7.1 (PDF p. 206) puts at +40 % to -25 % for estimates based on
a PFD (AACE class 4 in his Table 7.2, PDF p. 204). Every unit
is priced by its HYSYS operation type, as D0's record gives it (TypeName and
ports), never by a case tag, so a new simple flowsheet is priced the same way:

- a heater on steam or a cooler on cooling water: a fixed-tube exchanger by its
  area, A = |Q| / (U F dT_lm), U by service, F = 1;
- a heater on fired heat: a non-reactive fired heater by its duty;
- a pump: a centrifugal pump by the power read (its shaft power);
- a compressor: a centrifugal compressor by its fluid power = power read x
  efficiency, and an explosion-proof drive by the power read;
- a flash drum: a vertical vessel; a liquid drum or a three-phase separator: a
  horizontal vessel; each sized from a liquid hold-up and a gas-velocity check;
- a column: a tower by volume (diameter from Fair's flooding velocity, height
  from the stage count), sieve trays by tray area, a fixed-tube condenser and a
  kettle reboiler by area;
- a plug-flow reactor: a vertical vessel by its bed volume (catalyst not
  costed); a bed that no search variable moves keeps the base folder's volume,
  scaled with the point (:func:`base_bed_volumes`);
- a mixer, tee, valve or logical operation: no cost item.

Every size comes from readings E1 already takes (duties, powers, stream
temperatures, pressures and component flows) and from the constants of
:data:`SCREENING_DEFAULTS`, each marked DEFAULT with its source. A value the
settings workbook already holds (Table A.1 curves, CEPCI, the contingency
factor, four U services, the minimum approach, hold-ups, L/D, tray spacing and
allowances, flooding fraction, tray efficiency) is read from the frozen
settings and never repeated here. A size below its purchased-cost curve is
priced at the curve's smallest size and flagged; a size above it is priced as
n = ceil(S / s_max) equal units of S / n (Haochen's decision of 1 Dec 2026),
flagged; the true size is kept in both cases. CapEx is the total
module cost: the contingency factor times the sum of the bare-module costs; an
item still without a size makes it None with the reasons, never a partial sum.

The Turton e-book carries no printed page numbers (HYSYS facts section 17), so
its pages are cited as PDF pages; Towler and Sinnott's are printed pages.
"""

from __future__ import annotations

import hashlib
import json
import math
import sys
from collections.abc import Mapping, Sequence
from dataclasses import dataclass, field, replace
from typing import Any

from sketch2sim.optim import cost_engine, metrics
from sketch2sim.optim.cost_engine import NO_COST_ITEM, CostSpec
from sketch2sim.optim.metrics import MetricsError

__all__ = [
    "BED_VOLUME_FIELD",
    "CAPEX_BASIS",
    "CAPEX_LABEL",
    "CARBON_STEEL",
    "CLASS_ROWS",
    "CLASS_ROWS_SS",
    "COMPRESSOR",
    "DEFAULT",
    "DRIVE",
    "EXCHANGER",
    "FIRED_HEATER",
    "FLAG_BED_HELD",
    "FLAG_CATALYST",
    "FLAG_EDGE_BELOW",
    "FLAG_PARALLEL",
    "HORIZONTAL_VESSEL",
    "PUMP",
    "REBOILER",
    "SCREENING_DEFAULTS",
    "SETTINGS_READ",
    "SIEVE_TRAYS",
    "STAINLESS_STEEL",
    "TOWER",
    "TYPE_KIND",
    "VERTICAL_VESSEL",
    "RefrigerationRefused",
    "ScreenItem",
    "ScreenOperation",
    "ScreenUnit",
    "ScreeningCapex",
    "ScreeningCostTable",
    "ScreeningError",
    "ScreeningInputError",
    "ScreeningSpec",
    "ScreeningTypeError",
    "build_cost_table",
    "column_diameter",
    "column_vapour_rate_kmol_h",
    "default",
    "drum_size",
    "exchanger_area",
    "fp_equation_a2",
    "fp_equation_a3",
    "a3_branches",
    "base_bed_volumes",
    "governing_pressure_barg",
    "material_classes",
    "ideal_gas_density",
    "price_screening",
    "read_requests",
    "screening_basis",
    "screening_defaults_sha256",
    "size_screening",
    "unit_kind",
    "units_from_d0",
    "utilities_from_manifest",
    "utility_for_duty",
    "write_screening_basis",
]

CAPEX_BASIS = "screening_estimate"
"""``e2_breakdown.capex_basis`` of every row the screening scope prices."""

CAPEX_LABEL = "study estimate (screening, by equipment class)"
"""The flag on ``capex_MUSD`` (Turton's Table 7.1 class; brief A-S2 step 6)."""

DEFAULT = "DEFAULT"
FLAG_EDGE_BELOW = "priced_at_curve_edge_below"
FLAG_PARALLEL = "priced_as_parallel_units"
FLAG_CATALYST = "catalyst not costed (first charge and replacement)"
FLAG_ISOTHERMAL = "process side taken as isothermal at the product temperature"
FLAG_NO_PRESSURE = "no port pressure read: F_P = 1 (ambient) taken"
FLAG_BED_HELD = "bed volume held at the base folder's value"
"""The flag of a bed that no search variable moves: its size is the base folder's
volume times the point's scale factor (brief A-S2, cost general, task 2)."""

BED_VOLUME_FIELD = "volume_m3"
"""The field of each entry of ``beds`` in a base folder's ``physical.json`` that holds
the bed volume in m3, as the reaction step wrote and read it back (STRUCTURE.md, 4.6
and 4.8, change 4). :func:`base_bed_volumes` is its one reader."""


class ScreeningError(MetricsError):
    """A screening input the code cannot price: refused by name, never a silent zero."""


class ScreeningTypeError(ScreeningError):
    """A HYSYS operation type with no screening rule."""


class ScreeningInputError(ScreeningError):
    """A D0 record or a table that does not have the shape the screening reads."""


class RefrigerationRefused(ScreeningError):
    """A duty no workbook utility above ambient can serve (refrigeration is not priced)."""


# ---------------------------------------------------------------------------
# The constants: one table, each entry (value, unit, "DEFAULT", source)
# ---------------------------------------------------------------------------

_T4 = "Turton et al. (2012), Analysis, Synthesis, and Design of Chemical Processes, 4th ed."
_TS = "Towler and Sinnott (2008), Chemical Engineering Design"

EXCHANGER = "Heat exchangers: Fixed tube"
REBOILER = "Heat exchangers: Kettle reboiler"
PUMP = "Pumps: Centrifugal"
COMPRESSOR = (
    "Compressors, fans, & blowers: Compressor, centrifugal / axial / reciprocating"
)
DRIVE = "Motors & generators: Explosion-proof"
FIRED_HEATER = "Boilers, heaters, & furnaces: Nonreactive fired heater"
VERTICAL_VESSEL = "Pressure vessels: Vertical"
HORIZONTAL_VESSEL = "Pressure vessels: Horizontal"
TOWER = "Towers: Tray and packed"
SIEVE_TRAYS = "Trays: Sieve"

# Eq. A.3 (Table A.2, PDF p. 1007): the workbook already holds these branches
# (capex_inputs.pressure_branches); a class names its profile and sides and the
# pricing reads them from the frozen settings (a3_branches below).
_A3_SHELL_AND_TUBE = ("floating_head", ("both_or_tubes", "shell_and_tubes"))
_A3_PUMP = ("centrifugal_pump", ("governing",))
_A3_FIRED = ("fired_heater", ("process_tubes",))
_A2_SOURCE = f"{_T4}, Eq. A.2 (PDF p. 1006): F_P of process vessels from P and D"


def _a4(b1, b2, f_m, pressure, branches=(None, ())):
    return {
        "form": "equation_a4",
        "B1": b1,
        "B2": b2,
        "F_M": f_m,
        "pressure": pressure,
        "pressure_profile": branches[0],
        "pressure_sides": branches[1],
    }


def _fbm(form, f_bm, pressure=None, branches=(None, ())):
    return {
        "form": form,
        "F_BM": f_bm,
        "F_BM0": f_bm,
        "pressure": pressure,
        "pressure_profile": branches[0],
        "pressure_sides": branches[1],
    }


SCREENING_DEFAULTS: dict[str, tuple[Any, str, str, str]] = {
    "u_liquid_cooling_water": (
        500.0,
        "W/m2 K",
        DEFAULT,
        f"{_TS}, Table 12.1, p. 797: coolers, organic solvents / water, 250-750 "
        "W/m2 C; the middle of the range",
    ),
    "u_steam_liquid_heating": (
        750.0,
        "W/m2 K",
        DEFAULT,
        f"{_TS}, Table 12.1, p. 797: heaters, steam / organic solvents, 500-1000 "
        "W/m2 C; the middle of the range",
    ),
    "exchanger_F": (
        cost_engine.F_UTILITY_EXCHANGER,
        "-",
        DEFAULT,
        "a counter-current utility exchanger, F = 1, the strict path's value "
        "(sizing.F_UTILITY_EXCHANGER)",
    ),
    "liquid_density": (
        800.0,
        "kg/m3",
        DEFAULT,
        f"{_TS}, section 8.6.1, p. 434: most organic liquids lie between 800 and "
        "1000 kg/m3; the low end (no liquid density read is qualified)",
    ),
    "drum_fill_fraction": (
        0.5,
        "-",
        DEFAULT,
        f"{_T4}, Table 11.6 rule 5 (PDF p. 382): the hold-up times of half-full drums",
    ),
    "drum_k": (
        0.11,
        "m/s",
        DEFAULT,
        f"{_T4}, Table 11.6 rule 9 (PDF p. 382): u = k sqrt(rho_L / rho_V - 1), "
        "k = 0.11 m/s with a mesh deentrainer",
    ),
    "drum_velocity_fraction": (
        0.75,
        "-",
        DEFAULT,
        f"{_T4}, Table 11.6 rule 12 (PDF p. 382): 30-100 % of the velocity with "
        "the given k; 75 % is popular",
    ),
    "column_k1": (
        0.075,
        "m/s",
        DEFAULT,
        f"{_TS}, Figure 11.29, p. 720 (Fair's flooding velocity, sieve plates, "
        "Eq. 11.81): K1 read at 0.6 m plate spacing, about 0.08 for F_LV 0.02-0.05 "
        "and 0.075 at 0.1; the lower read is taken",
    ),
    "trouton_constant": (
        100.0,
        "kJ/kmol K",
        DEFAULT,
        f"{_TS}, section 8.10, Eq. 8.15, p. 449: Trouton's rule, L_v = 100 T_b "
        "for organic liquids (a very rough estimate)",
    ),
    "compressor_efficiency": (
        0.75,
        "-",
        DEFAULT,
        f"{_T4}, the worked shaft-power check of a recycle compressor in chapter 11 "
        "(PDF p. 375), which uses a compressor efficiency of 75 %; used when the "
        "plan writes no efficiency (brief A-S2 step 4)",
    ),
    "atmosphere_kPa": (
        101.325,
        "kPa",
        DEFAULT,
        "the standard atmosphere, the gauge reference of a port pressure (as the "
        "strict full-study path)",
    ),
    "gas_constant": (
        8.314462618,
        "kJ/kmol K",
        DEFAULT,
        "the molar gas constant (SI 2019, exact); ideal-gas vapour density, "
        f"{_TS}, section 8.6.2, p. 435",
    ),
    f"class:{EXCHANGER}": (
        _a4(1.63, 1.66, 1.0, "equation_a3", _A3_SHELL_AND_TUBE),
        "-",
        DEFAULT,
        f"{_T4}: Table A.4 (B1, B2, PDF p. 1010); Table A.3 ID 1 with Figure A.18 "
        "(F_M of carbon-steel shell and tubes, PDF p. 1009-1010); Table A.2, both "
        "shell and tube (PDF p. 1007)",
    ),
    f"class:{REBOILER}": (
        _a4(1.63, 1.66, 1.0, "equation_a3", _A3_SHELL_AND_TUBE),
        "-",
        DEFAULT,
        f"{_T4}: Table A.4 (B1, B2, kettle reboiler, PDF p. 1010); Table A.3 ID 1 "
        "with Figure A.18 (F_M); Table A.2, both shell and tube (PDF p. 1007)",
    ),
    f"class:{PUMP}": (
        _a4(1.89, 1.35, 1.55, "equation_a3", _A3_PUMP),
        "-",
        DEFAULT,
        f"{_T4}: Table A.4 (B1, B2, PDF p. 1010); Table A.3 ID 38 with Figure "
        "A.18 (F_M of a carbon-steel centrifugal pump, chart read 1.55, the "
        "workbook's scoped pump row); Table A.2 (PDF p. 1007)",
    ),
    f"class:{VERTICAL_VESSEL}": (
        _a4(2.25, 1.82, 1.0, "equation_a2"),
        "-",
        DEFAULT,
        f"{_T4}: Table A.4 (vertical, including towers, PDF p. 1010); Table A.3 "
        f"ID 18 with Figure A.18 (carbon steel); {_A2_SOURCE}",
    ),
    f"class:{HORIZONTAL_VESSEL}": (
        _a4(1.49, 1.52, 1.0, "equation_a2"),
        "-",
        DEFAULT,
        f"{_T4}: Table A.4 (horizontal, PDF p. 1010); Table A.3 ID 18 with Figure "
        f"A.18 (carbon steel); {_A2_SOURCE}",
    ),
    f"class:{TOWER}": (
        _a4(2.25, 1.82, 1.0, "equation_a2"),
        "-",
        DEFAULT,
        f"{_T4}: Table A.4 (vertical, including towers, PDF p. 1010); Table A.3 "
        f"ID 18 with Figure A.18 (carbon steel); {_A2_SOURCE}",
    ),
    f"class:{SIEVE_TRAYS}": (
        _fbm("sieve_trays", 1.0),
        "-",
        DEFAULT,
        f"{_T4}: Table A.5 (trays: C_BM = C_p0 N F_BM F_q); Table A.6 ID 60 with "
        "Figure A.19 (carbon steel, 1.00, the workbook's scoped reference trays)",
    ),
    f"class:{COMPRESSOR}": (
        _fbm("direct_module", 2.75),
        "-",
        DEFAULT,
        f"{_T4}: Table A.5 (C_BM = C_p0 F_BM); Table A.6 ID 1 with Figure A.19 "
        "(carbon-steel centrifugal compressor, 2.75, the workbook's scoped row); "
        "Table A.2 gives no pressure factor",
    ),
    f"class:{DRIVE}": (
        _fbm("direct_module", 1.5),
        "-",
        DEFAULT,
        f"{_T4}: Table A.5; Table A.6 ID 13 with Figure A.19 (explosion-proof "
        "electric drive, 1.50, the workbook's scoped row)",
    ),
    f"class:{FIRED_HEATER}": (
        _fbm("fired_heater", 2.15, "equation_a3", _A3_FIRED),
        "-",
        DEFAULT,
        f"{_T4}: Table A.5 (fired heater, F_T = 1, C_BM = C_p0 F_BM F_P); Table "
        "A.6 ID 53 with Figure A.19 (carbon-steel tubes, 2.15, the workbook's "
        "scoped reference); Table A.2 (PDF p. 1007)",
    ),
}
"""Every constant the screening uses that the workbook does not hold (brief A-S2
step 2). ``class:<equipment class>`` entries hold the class's bare-module form
and factors and its pressure rule; the purchased curve itself (Table A.1) is the
workbook's ``correlations`` row of the same class."""

CARBON_STEEL = "carbon_steel"
STAINLESS_STEEL = "stainless_steel"

SCREENING_DEFAULTS.update(
    {
        "material_threshold_C": (
            400.0,
            "C",
            DEFAULT,
            "Haochen's rule 1 of 1 Dec 2026 (AMENDMENTS.md): a unit whose hottest "
            "port is above 400 C at the run's base point is priced as stainless steel",
        ),
        f"class_ss:{EXCHANGER}": (
            _a4(1.63, 1.66, 2.70, "equation_a3", _A3_SHELL_AND_TUBE),
            "-",
            DEFAULT,
            f"{_T4}: Table A.3 ID 5 (SS shell / SS tube) with Figure A.18, F_M 2.70 "
            "(the workbook's scoped row reads the same ID), PDF p. 1009-1010",
        ),
        f"class_ss:{REBOILER}": (
            _a4(1.63, 1.66, 2.70, "equation_a3", _A3_SHELL_AND_TUBE),
            "-",
            DEFAULT,
            f"{_T4}: Table A.3 ID 5 (SS shell / SS tube) with Figure A.18, F_M 2.70",
        ),
        f"class_ss:{PUMP}": (
            _a4(1.89, 1.35, 2.30, "equation_a3", _A3_PUMP),
            "-",
            DEFAULT,
            f"{_T4}: Table A.3 ID 39 (stainless centrifugal pump) with Figure A.18, "
            "F_M 2.30 (chart read, PDF p. 1010)",
        ),
        f"class_ss:{VERTICAL_VESSEL}": (
            _a4(2.25, 1.82, 3.10, "equation_a2"),
            "-",
            DEFAULT,
            f"{_T4}: Table A.3 ID 20 (SS) with Figure A.18, F_M 3.10 (the workbook's "
            f"scoped reactor row reads the same ID); {_A2_SOURCE}",
        ),
        f"class_ss:{HORIZONTAL_VESSEL}": (
            _a4(1.49, 1.52, 3.10, "equation_a2"),
            "-",
            DEFAULT,
            f"{_T4}: Table A.3 ID 20 (SS) with Figure A.18, F_M 3.10; {_A2_SOURCE}",
        ),
        f"class_ss:{TOWER}": (
            _a4(2.25, 1.82, 3.10, "equation_a2"),
            "-",
            DEFAULT,
            f"{_T4}: Table A.3 ID 20 (SS) with Figure A.18, F_M 3.10; {_A2_SOURCE}",
        ),
        f"class_ss:{SIEVE_TRAYS}": (
            {**_fbm("sieve_trays", 1.85), "F_BM0": 1.0},
            "-",
            DEFAULT,
            f"{_T4}: Table A.6 ID 61 (SS trays) with Figure A.19, F_BM 1.85; base "
            "ID 60 (CS) 1.00 (the workbook's scoped trays row), PDF p. 1012-1014",
        ),
        f"class_ss:{COMPRESSOR}": (
            {**_fbm("direct_module", 5.75), "F_BM0": 2.75},
            "-",
            DEFAULT,
            f"{_T4}: Table A.6 ID 2 (SS centrifugal compressor) with Figure A.19, "
            "F_BM 5.75 (chart read); base ID 1 (CS) 2.75, PDF p. 1012-1014",
        ),
        f"class_ss:{FIRED_HEATER}": (
            {**_fbm("fired_heater", 2.80, "equation_a3", _A3_FIRED), "F_BM0": 2.15},
            "-",
            DEFAULT,
            f"{_T4}: Table A.6 ID 55 (SS tubes) with Figure A.19, F_BM 2.80; base ID "
            "53 (CS tubes) 2.15 (the workbook's scoped fired-heater row)",
        ),
    }
)

CLASS_ROWS: dict[str, Mapping[str, Any]] = {
    name.removeprefix("class:"): entry[0]
    for name, entry in SCREENING_DEFAULTS.items()
    if name.startswith("class:")
}
CLASS_ROWS_SS: dict[str, Mapping[str, Any]] = {
    name.removeprefix("class_ss:"): entry[0]
    for name, entry in SCREENING_DEFAULTS.items()
    if name.startswith("class_ss:")
}
"""Stainless-steel rows; a class without one (the electric drive) keeps its row."""

SETTINGS_READ: tuple[str, ...] = (
    "correlations.<class> (Table A.1: K1-K3, s_min, s_max, size_unit, cepci)",
    "economics.cepci_target",
    "economics.contingency_fee_factor",
    "sizing.u_by_service_W_m2K.condensing organic-cooling water",
    "sizing.u_by_service_W_m2K.steam-light organics",
    "sizing.dT_min_C",
    "sizing.holdup_min_reflux",
    "sizing.holdup_min_feed",
    "sizing.vessel_L_over_D",
    "sizing.flooding_fraction",
    "sizing.tray_spacing_m, column_top_allowance_m, column_bottom_allowance_m",
    "sizing.tray_efficiency_distillation, tray_efficiency_absorption",
    "utilities.<row>.supply_T_C, return_T_C",
)
"""The workbook values the screening reads instead of repeating them."""

SERVICE_CONDENSER = "condensing organic-cooling water"
SERVICE_REBOILER = "steam-light organics"


def default(name: str) -> Any:
    """The value of one :data:`SCREENING_DEFAULTS` entry."""
    return SCREENING_DEFAULTS[name][0]


def _plain(value: Any) -> Any:
    if isinstance(value, Mapping):
        return {str(k): _plain(v) for k, v in value.items()}
    if isinstance(value, (list, tuple)):
        return [_plain(v) for v in value]
    return value


def screening_defaults_sha256() -> str:
    """SHA-256 of the canonical JSON of :data:`SCREENING_DEFAULTS`."""
    text = json.dumps(
        _plain(SCREENING_DEFAULTS),
        sort_keys=True,
        separators=(",", ":"),
        ensure_ascii=False,
        allow_nan=False,
    )
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


# ---------------------------------------------------------------------------
# Units from D0's record, and the cost table by class
# ---------------------------------------------------------------------------

TYPE_KIND: dict[str, str] = {
    "heaterop": "heater",
    "coolerop": "cooler",
    "pumpop": "pump",
    "compressor": "compressor",
    "flashtank": "flash_drum",
    "tankop": "liquid_drum",
    "sep3op": "three_phase_separator",
    "distillation": "column",
    "refluxedabsorber": "column",
    "reboiledabsorber": "column",
    "absorber": "column",
    "pfreactorop": "pfr",
    "conversionreactorop": "reactor_vessel",
    "equilibriumreactorop": "reactor_vessel",
    "gibbsreactorop": "reactor_vessel",
    "kineticreactorop": "reactor_vessel",
    "mixerop": "junction",
    "teeop": "junction",
    "valveop": "valve",
    "recycle": "logical",
    "adjust": "logical",
    "setop": "logical",
    "spreadsheetop": "logical",
}
"""Each HYSYS TypeName the screening prices (or names as no cost item)."""

# A column type's condenser and reboiler (the fork's column types).
_COLUMN_DUTIES = {
    "distillation": (True, True),
    "refluxedabsorber": (True, False),
    "reboiledabsorber": (False, True),
    "absorber": (False, False),
}

_JUNCTION = f"{NO_COST_ITEM}: a pipe junction"
_LOGICAL = f"{NO_COST_ITEM}: a logical operation"
_VALVE = f"{NO_COST_ITEM}: a valve (a study estimate prices the major equipment)"


@dataclass(frozen=True)
class ScreenOperation:
    """One HYSYS operation: its name, TypeName, ports (port -> streams) and energy."""

    name: str
    type_name: str
    ports: tuple[tuple[str, tuple[str, ...]], ...]
    energy: tuple[str, ...] = ()


@dataclass(frozen=True)
class ScreenUnit:
    """One unit of the flowsheet (a D0 handle-table unit) and its operations."""

    unit: str
    operations: tuple[ScreenOperation, ...]
    substituted_by: str | None = None
    utility: str | None = None


@dataclass(frozen=True)
class ScreeningSpec(CostSpec):
    """A cost item of the screening table, with the unit's type and ports."""

    kind: str = ""
    role: str = "main"
    unit_type: str = ""
    operations: tuple[str, ...] = ()
    ports: tuple[tuple[str, tuple[str, ...]], ...] = ()

    def streams(self, *port_names: str) -> tuple[str, ...]:
        """The streams on the named ports (all ports when none is named), in order."""
        found: list[str] = []
        for port, streams in self.ports:
            if port_names and port not in port_names:
                continue
            for stream in streams:
                if stream not in found:
                    found.append(stream)
        return tuple(found)


def _ports(raw: Any, where: str) -> tuple[tuple[str, tuple[str, ...]], ...]:
    if not isinstance(raw, Mapping):
        raise ScreeningInputError(f"{where}: ports must be a mapping")
    out = []
    for port, streams in raw.items():
        if isinstance(streams, str) or not isinstance(streams, Sequence):
            raise ScreeningInputError(f"{where}.{port}: a list of stream names")
        out.append((str(port), tuple(str(s) for s in streams)))
    return tuple(sorted(out))


def units_from_d0(d0_record: Mapping[str, Any]) -> dict[str, ScreenUnit]:
    """Every unit of D0's handle table, with its operations' types and ports.

    Reads ``handle_table.units`` (unit id -> its HYSYS operation, or the
    objects of a substituted unit), ``structure_operations`` (each operation's
    ``type``, ``ports`` and ``energy``) and, when present, ``tags`` (each
    unit's utility). An operation missing from ``structure_operations`` or of
    another type is refused by name.
    """
    if not isinstance(d0_record, Mapping):
        raise ScreeningInputError("the D0 record must be a mapping")
    table = d0_record.get("handle_table")
    handles = table.get("units") if isinstance(table, Mapping) else None
    operations = d0_record.get("structure_operations")
    if not isinstance(handles, Mapping) or not isinstance(operations, Mapping):
        raise ScreeningInputError(
            "the D0 record needs handle_table.units and structure_operations"
        )
    tags = d0_record.get("tags")
    tags = tags if isinstance(tags, Mapping) else {}
    units: dict[str, ScreenUnit] = {}
    for unit_id, entry in sorted(handles.items()):
        if not isinstance(entry, Mapping):
            raise ScreeningInputError(f"handle_table.units.{unit_id} is not a mapping")
        objects = entry.get("objects")
        if isinstance(objects, Sequence) and not isinstance(objects, str):
            if not all(isinstance(o, Mapping) for o in objects):
                raise ScreeningInputError(f"handle_table.units.{unit_id}.objects: mappings")
            members = [(o.get("hysys_name"), o.get("type")) for o in objects]
        else:
            members = [(entry.get("hysys_name"), entry.get("type"))]
        ops = []
        for name, type_name in members:
            op = operations.get(name)
            if not isinstance(op, Mapping):
                raise ScreeningInputError(
                    f"{unit_id}: operation {name!r} is not in structure_operations"
                )
            if op.get("type") != type_name:
                raise ScreeningInputError(
                    f"{unit_id}: operation {name!r} is {op.get('type')!r}, "
                    f"the handle table says {type_name!r}"
                )
            energy = op.get("energy") or ()
            ops.append(
                ScreenOperation(
                    str(name),
                    str(type_name),
                    _ports(op.get("ports", {}), f"structure_operations.{name}.ports"),
                    tuple(str(e) for e in energy),
                )
            )
        tag = tags.get(unit_id)
        utility = tag.get("utility") if isinstance(tag, Mapping) else None
        substituted = entry.get("substituted_by")
        units[str(unit_id)] = ScreenUnit(
            str(unit_id),
            tuple(ops),
            substituted if isinstance(substituted, str) else None,
            utility if isinstance(utility, str) else None,
        )
    return units


def unit_kind(unit: ScreenUnit) -> str:
    """The screening kind of a unit; a type with no rule raises ScreeningTypeError."""
    types = [op.type_name for op in unit.operations]
    unknown = sorted({t for t in types if t not in TYPE_KIND})
    if unknown:
        raise ScreeningTypeError(
            f"{unit.unit}: no screening rule for the HYSYS type(s) {unknown}"
        )
    if len(types) == 1:
        kind = TYPE_KIND[types[0]]
    else:
        costed = [t for t in types if TYPE_KIND[t] not in ("junction", "logical")]
        if costed and all(t == "pfreactorop" for t in costed):
            return "pfr"
        if len(costed) != 1:
            raise ScreeningTypeError(
                f"{unit.unit}: a unit of several operations {types} has no screening rule"
            )
        kind = TYPE_KIND[costed[0]]
    fired = (unit.substituted_by or "").find("fired_heater") >= 0 or (
        unit.utility is not None
        and metrics.UTILITY_FAMILIES.get(unit.utility) == "fired_heat"
    )
    if kind == "heater" and fired:
        return "fired_heater"
    return kind


def _merged_ports(ops: Sequence[ScreenOperation]) -> tuple[tuple[str, tuple[str, ...]], ...]:
    merged: dict[str, list[str]] = {}
    for op in ops:
        for port, streams in op.ports:
            target = merged.setdefault(port, [])
            target.extend(s for s in streams if s not in target)
    return tuple(sorted((port, tuple(s)) for port, s in merged.items()))


def _spec(unit, key, cls, size, kind, role, reason, ops, flags=()):
    return ScreeningSpec(
        key,
        cls,
        size,
        f"screening: {reason}",
        tuple(flags),
        kind=kind,
        role=role,
        unit_type="+".join(op.type_name for op in ops),
        operations=tuple(op.name for op in ops),
        ports=_merged_ports(ops),
    )


class ScreeningCostTable(dict):
    """The screening cost table (unit id -> items or a no-cost reason).

    It carries its sizing and pricing rule as ``pricing`` (this module), which
    the engine's screening scope calls, so ``metrics_engine`` imports nothing
    beyond K's modules, metrics and economics.
    """

    pricing: Any = None


def utilities_from_manifest(
    manifest: Mapping[str, Any],
) -> tuple[dict[str, str], dict[str, str]]:
    """Each energy unit's utility as the export chose it, and D0's provisional tags.

    Reads ``spec_manifest.json`` as plain JSON. ``utilities`` maps a unit id to
    ``units[id].energy_stream.utility``, the utility that the OpEx reads too
    (``plan_from_manifest``). ``provisional`` maps a unit id to
    ``energy_stream.d0_tag.utility`` where the export marks D0's tag provisional
    (``d0_tag.provisional`` true): the tag that D0 wrote before the outlet was
    solved, which :func:`build_cost_table` lets the manifest's utility replace.
    A column's ``energy_streams`` (its condenser and reboiler) carry no tag of the
    unit and are not read here. A unit, an ``energy_stream`` or a ``d0_tag`` of
    another shape is refused by name.
    """
    units = manifest.get("units") if isinstance(manifest, Mapping) else None
    if not isinstance(units, Mapping):
        raise ScreeningInputError("the manifest must hold a units mapping")
    utilities: dict[str, str] = {}
    provisional: dict[str, str] = {}
    for uid, unit in sorted(units.items()):
        if not isinstance(unit, Mapping):
            raise ScreeningInputError(f"units.{uid} is not a mapping")
        entry = unit.get("energy_stream")
        if entry is None:
            continue
        where = f"units.{uid}.energy_stream"
        if not isinstance(entry, Mapping):
            raise ScreeningInputError(f"{where} is not a mapping")
        utility = entry.get("utility")
        if not isinstance(utility, str) or not utility.strip():
            raise ScreeningInputError(
                f"{where}.utility: a utility name, got {utility!r}"
            )
        utilities[str(uid)] = utility
        tag = entry.get("d0_tag")
        if tag is None:
            continue
        if not isinstance(tag, Mapping):
            raise ScreeningInputError(f"{where}.d0_tag is not a mapping")
        if tag.get("provisional") is True:
            held = tag.get("utility")
            if not isinstance(held, str) or not held.strip():
                raise ScreeningInputError(
                    f"{where}.d0_tag.utility: a utility name, got {held!r}"
                )
            provisional[str(uid)] = held
    return utilities, provisional


def build_cost_table(
    units: Mapping[str, ScreenUnit],
    *,
    utilities: Mapping[str, str] | None = None,
    provisional: Mapping[str, str] | None = None,
) -> ScreeningCostTable:
    """The screening cost table: unit id -> its cost items, or no cost item and why.

    ``utilities`` (unit id -> workbook utility row, as the manifest writes it)
    gives each named unit its utility, and so its class: it fills a unit whose
    D0 record has no tag. ``provisional`` (unit id -> the D0 tag that the
    manifest marks provisional; both from :func:`utilities_from_manifest`) names
    the D0 tags that yield: a D0 tag that differs from the given utility is
    taken over only when ``provisional`` names that very tag for the unit, and
    every other difference is refused. A provisional tag that is not D0's tag,
    or that has no given utility to yield to, is refused by name.
    """
    table: dict[str, tuple[ScreeningSpec, ...] | str] = {}
    for uid, unit in sorted(units.items()):
        if not isinstance(unit, ScreenUnit):
            raise ScreeningInputError(f"{uid}: a ScreenUnit, got {unit!r}")
        given = (utilities or {}).get(uid)
        held = (provisional or {}).get(uid)
        if held is not None:
            if held != unit.utility:
                raise ScreeningInputError(
                    f"{uid}: the manifest names D0's provisional tag {held!r}, "
                    f"D0 tags {unit.utility!r}"
                )
            if given is None:
                raise ScreeningInputError(
                    f"{uid}: D0's tag {held!r} is named provisional, but no utility "
                    "is given for it"
                )
        if given is not None:
            if unit.utility is not None and unit.utility != given and held is None:
                raise ScreeningInputError(
                    f"{uid}: D0 tags {unit.utility!r}, the given utility is {given!r}"
                )
            unit = replace(unit, utility=given)
        kind = unit_kind(unit)
        ops = unit.operations
        if kind == "junction":
            table[uid] = _JUNCTION
        elif kind == "logical":
            table[uid] = _LOGICAL
        elif kind == "valve":
            table[uid] = _VALVE
        elif kind in ("heater", "cooler"):
            table[uid] = (
                _spec(uid, uid, EXCHANGER, "area", kind, "main",
                      f"a {kind} priced as a fixed-tube exchanger by area", ops),
            )
        elif kind == "fired_heater":
            table[uid] = (
                _spec(uid, uid, FIRED_HEATER, "fired_duty", kind, "main",
                      "a fired heater by its duty", ops),
            )
        elif kind == "pump":
            table[uid] = (
                _spec(uid, uid, PUMP, "shaft_power", kind, "main",
                      "a centrifugal pump by the power read", ops),
            )
        elif kind == "compressor":
            table[uid] = (
                _spec(uid, uid, COMPRESSOR, "fluid_power", kind, "main",
                      "a centrifugal compressor by fluid power", ops),
                _spec(uid, f"{uid} drive", DRIVE, "shaft_power", kind, "drive",
                      "its explosion-proof electric drive by the power read", ops),
            )
        elif kind == "flash_drum":
            table[uid] = (
                _spec(uid, uid, VERTICAL_VESSEL, "vessel_volume", kind, "main",
                      "a gas-liquid separator, vertical (Table 11.6 rule 3)", ops),
            )
        elif kind in ("liquid_drum", "three_phase_separator"):
            table[uid] = (
                _spec(uid, uid, HORIZONTAL_VESSEL, "vessel_volume", kind, "main",
                      "a liquid drum, horizontal (Table 11.6 rule 2)", ops),
            )
        elif kind == "column":
            condenser, reboiler = _COLUMN_DUTIES[ops[0].type_name]
            specs = [
                _spec(uid, uid, TOWER, "tower_volume", kind, "shell",
                      "the column shell by volume", ops),
                _spec(uid, f"{uid} trays", SIEVE_TRAYS, "tray_area", kind, "trays",
                      "sieve trays by tray area", ops),
            ]
            if condenser:
                specs.append(
                    _spec(uid, f"{uid}/cond", EXCHANGER, "area", kind, "condenser",
                          "the condenser, a fixed-tube exchanger by area", ops)
                )
            if reboiler:
                specs.append(
                    _spec(uid, f"{uid}/reb", REBOILER, "area", kind, "reboiler",
                          "the reboiler, a kettle reboiler by area", ops)
                )
            table[uid] = tuple(specs)
        elif kind == "pfr":
            beds = tuple(op for op in ops if op.type_name == "pfreactorop")
            table[uid] = (
                _spec(uid, uid, VERTICAL_VESSEL, "bed_volume", kind, "main",
                      "a plug-flow reactor, one vertical vessel by its bed volume",
                      beds, (FLAG_CATALYST,)),
            )
        elif kind == "reactor_vessel":
            table[uid] = (
                _spec(uid, uid, VERTICAL_VESSEL, "vessel_volume", kind, "main",
                      "a reactor vessel by volume (no volume read is qualified)",
                      ops, (FLAG_CATALYST,)),
            )
        else:  # a TYPE_KIND value without a pricing rule
            raise ScreeningTypeError(f"{uid}: kind {kind!r} has no pricing rule")
    return ScreeningCostTable(table)


def base_bed_volumes(physical: Mapping[str, Any]) -> dict[str, float]:
    """The base folder's bed volumes in m3, by bed (its HYSYS operation name), from the
    folder's ``physical.json``: the one reader of :data:`BED_VOLUME_FIELD`.

    A bed without the field is left out (its volume comes from a search variable, or
    the estimate names it as not sized). A bed without a name, a bed named twice, or a
    volume that is not a finite number above 0 is refused.
    """
    if not isinstance(physical, Mapping):
        raise ScreeningInputError("physical.json must be a mapping")
    beds = physical.get("beds")
    if not isinstance(beds, Sequence) or isinstance(beds, (str, bytes)):
        raise ScreeningInputError("physical.json beds must be a list")
    seen: set[str] = set()
    volumes: dict[str, float] = {}
    for index, bed in enumerate(beds):
        where = f"physical.json beds[{index}]"
        if not isinstance(bed, Mapping):
            raise ScreeningInputError(f"{where} is not a mapping")
        name = bed.get("hysys_name")
        if not isinstance(name, str) or not name.strip():
            raise ScreeningInputError(f"{where}: hysys_name must be a non-blank text")
        if name in seen:
            raise ScreeningInputError(f"{where}: the bed {name!r} is named twice")
        seen.add(name)
        if BED_VOLUME_FIELD not in bed:
            continue
        volume = bed[BED_VOLUME_FIELD]
        if (
            isinstance(volume, bool)
            or not isinstance(volume, (int, float))
            or not math.isfinite(volume)
            or volume <= 0
        ):
            raise ScreeningInputError(
                f"{where}: {BED_VOLUME_FIELD} must be a finite number above 0, "
                f"got {volume!r}"
            )
        volumes[name] = float(volume)
    return volumes


# ---------------------------------------------------------------------------
# Kernels over plain floats
# ---------------------------------------------------------------------------


def exchanger_area(
    duty_kW: float,
    u_W_m2K: float,
    process_in_C: float,
    process_out_C: float,
    supply_C: float,
    return_C: float | None,
    *,
    heating: bool,
    dt_min_K: float | None = None,
) -> tuple[float | None, list[str]]:
    """Area (m2) from |Q|, U, F = 1 and the counter-current LMTD; None and a flag
    when a terminal difference is at or below 0."""
    dt1, dt2 = cost_engine.terminal_differences(
        process_in_C, process_out_C, supply_C, return_C, heating=heating
    )
    if dt1 <= 0 or dt2 <= 0:
        return None, [
            f"area: a terminal difference at or below 0 ({dt1:g} K, {dt2:g} K), "
            "no area (the utility cannot serve this duty)"
        ]
    flags = []
    if dt_min_K is not None and min(dt1, dt2) < dt_min_K:
        flags.append(
            f"approach {min(dt1, dt2):g} K is below the minimum {dt_min_K:g} K "
            "(sizing.dT_min_C)"
        )
    area = cost_engine.exchanger_area_m2(
        duty_kW, u_W_m2K, default("exchanger_F"), cost_engine.lmtd(dt1, dt2)
    )
    return area, flags


def ideal_gas_density(p_kPa_abs: float, t_C: float, mw_kg_kmol: float) -> float:
    """rho_V = P MW / (R T), kg/m3 (Towler and Sinnott, section 8.6.2)."""
    p = metrics.positive("pressure (kPa abs)", p_kPa_abs)
    t = metrics.finite("temperature (C)", t_C) + 273.15
    if t <= 0:
        raise ScreeningError(f"temperature below absolute zero: {t_C!r} C")
    mw = metrics.positive("molecular weight", mw_kg_kmol)
    return p * mw / (default("gas_constant") * t)


def drum_size(
    *,
    liquid_kg_h: float,
    vapour_kg_h: float,
    rho_L: float,
    rho_V: float | None,
    holdup_min: float,
    fill: float,
    l_over_d: float,
    k: float,
    velocity_fraction: float,
    vapour_area_fraction: float,
) -> tuple[dict[str, float] | None, list[str]]:
    """A drum from its liquid hold-up and a gas-velocity check (Turton Table 11.6).

    Liquid volume = (liquid mass rate / rho_L) x hold-up / fill; a cylinder of
    L/D. Gas: u = fraction x k sqrt(rho_L / rho_V - 1), and the vapour flow
    through ``vapour_area_fraction`` of the cross-section sets a minimum
    diameter; the larger diameter is kept at the same L/D.
    """
    liquid = metrics.finite("liquid mass rate (kg/h)", liquid_kg_h)
    vapour = metrics.finite("vapour mass rate (kg/h)", vapour_kg_h)
    if liquid < 0 or vapour < 0:
        return None, ["volume: a negative phase flow"]
    if liquid == 0 and vapour == 0:
        # A drum with no flow at this point keeps a zero size, priced at the
        # curve's smallest size like any other zero size (flagged there).
        return {
            "volume_m3": 0.0,
            "diameter_m": 0.0,
            "length_m": 0.0,
            "liquid_diameter_m": 0.0,
            "vapour_diameter_m": 0.0,
        }, ["volume: no liquid and no vapour flow at this point (zero size)"]
    rho_l = metrics.positive("liquid density", rho_L)
    ratio = metrics.positive("L/D", l_over_d)
    flags = []
    d_liquid = 0.0
    if liquid > 0:
        volume = liquid / rho_l * metrics.positive("hold-up (min)", holdup_min) / 60.0
        volume /= metrics.positive("fill fraction", fill)
        d_liquid, _ = cost_engine.cylinder_from_volume(volume, ratio)
    d_vapour = 0.0
    if vapour > 0:
        if rho_V is None:
            return None, ["volume: no vapour density for the gas-velocity check"]
        rho_v = metrics.positive("vapour density", rho_V)
        if rho_v >= rho_l:
            return None, [
                f"volume: vapour density {rho_v:g} is not below the liquid's {rho_l:g}"
            ]
        u = velocity_fraction * k * math.sqrt(rho_l / rho_v - 1.0)
        flow = vapour / rho_v / 3600.0
        area = flow / u
        d_vapour = math.sqrt(4.0 * area / (math.pi * vapour_area_fraction))
    diameter = max(d_liquid, d_vapour)
    if d_vapour > d_liquid:
        flags.append("diameter set by the gas-velocity check")
    length = ratio * diameter
    volume = math.pi * diameter**2 / 4.0 * length
    return {
        "volume_m3": volume,
        "diameter_m": diameter,
        "length_m": length,
        "liquid_diameter_m": d_liquid,
        "vapour_diameter_m": d_vapour,
    }, flags


def column_vapour_rate_kmol_h(
    condenser_kW: float | None,
    top_T_C: float,
    vapour_distillate_kmol_h: float = 0.0,
) -> float:
    """Top vapour V = |Q_cond| / L_v + vapour distillate, L_v by Trouton at T_top."""
    distillate = metrics.finite("vapour distillate (kmol/h)", vapour_distillate_kmol_h)
    if condenser_kW is None:
        return distillate
    latent = default("trouton_constant") * (
        metrics.finite("top temperature (C)", top_T_C) + 273.15
    )
    return abs(metrics.finite("condenser duty (kW)", condenser_kW)) * 3600.0 / latent + distillate


def column_diameter(
    vapour_kmol_h: float,
    mw_kg_kmol: float,
    rho_V: float,
    rho_L: float,
    k1: float,
    flooding_fraction: float,
) -> float:
    """D from Fair's flooding velocity u_f = K1 sqrt((rho_L - rho_V)/rho_V) at a
    fraction of flooding; the net area is taken as the column area."""
    rho_v = metrics.positive("vapour density", rho_V)
    rho_l = metrics.positive("liquid density", rho_L)
    if rho_v >= rho_l:
        raise ScreeningError(f"vapour density {rho_v:g} is not below the liquid's {rho_l:g}")
    u = metrics.positive("flooding fraction", flooding_fraction) * metrics.positive(
        "K1", k1
    ) * math.sqrt((rho_l - rho_v) / rho_v)
    flow = (
        metrics.positive("vapour rate (kmol/h)", vapour_kmol_h)
        * metrics.positive("molecular weight", mw_kg_kmol)
        / rho_v
        / 3600.0
    )
    return math.sqrt(4.0 * flow / (math.pi * u))


def governing_pressure_barg(
    pressures_kPa_abs: Mapping[str, float | None], streams: Sequence[str]
) -> tuple[float | None, str | None]:
    """The highest port pressure of the unit, kPa absolute to barg, and its stream."""
    best = None
    for stream in streams:
        value = pressures_kPa_abs.get(stream)
        if value is None:
            continue
        value = metrics.finite(f"pressure of {stream} (kPa)", value)
        if best is None or value > best[0]:
            best = (value, stream)
    if best is None:
        return None, None
    return (best[0] - default("atmosphere_kPa")) / 100.0, best[1]


def a3_branches(
    settings: Mapping[str, Any], profile: str, sides: Sequence[str]
) -> tuple[tuple[float | None, float, tuple[float, float, float]], ...]:
    """The class's Eq. A.3 branches from ``capex_inputs.pressure_branches`` of the
    frozen settings (Turton Table A.2 as the workbook holds it): (lower barg,
    upper barg, (C1, C2, C3)), the unity branch first."""
    rows = cost_engine._rows(settings, "pressure_branches")
    chosen = [
        row
        for row in rows
        if row.get("pressure_profile") == profile and row.get("side") in tuple(sides)
    ]
    if not chosen:
        raise ScreeningError(
            f"capex_inputs.pressure_branches holds no {profile} branch on {tuple(sides)}"
        )
    out = []
    for row in sorted(chosen, key=lambda r: (r["lower_barg"] is not None, r["lower_barg"] or 0)):
        upper = math.inf if row["upper_barg"] is None else float(row["upper_barg"])
        if row["mode"] == "unity":
            coefficients = (0.0, 0.0, 0.0)
        else:
            coefficients = (float(row["C1"]), float(row["C2"]), float(row["C3"]))
        lower = None if row["lower_barg"] is None else float(row["lower_barg"])
        out.append((lower, upper, coefficients))
    return tuple(out)


def fp_equation_a3(
    p_barg: float, branches: Sequence[tuple[float | None, float, tuple[float, float, float]]]
) -> tuple[float, list[str]]:
    """F_P by Turton's Eq. A.3 on the class's Table A.2 branches (P in barg).

    Below the first fitted branch F_P = 1; above the last, that branch is
    extrapolated and flagged; a fit below 1 is taken as 1 (Turton: pressure
    factors are always greater than unity) and flagged.
    """
    p = metrics.finite("pressure (barg)", p_barg)
    fitted = [b for b in branches if b[0] is not None]
    if not fitted or p <= fitted[0][0]:
        return 1.0, []
    flags = []
    chosen = next((b for b in fitted if b[0] < p <= b[1]), None)
    if chosen is None:
        chosen = fitted[-1]
        flags.append(
            f"pressure {p:g} barg above the Eq. A.3 range (to {chosen[1]:g} barg): extrapolated"
        )
    c1, c2, c3 = chosen[2]
    raw = metrics._fp_eq_a3(c1, c2, c3, p)
    if raw < 1.0:
        flags.append(f"Eq. A.3 gives {raw:.5f} below 1: F_P = 1 taken")
        return 1.0, flags
    return raw, flags


def fp_equation_a2(p_barg: float, diameter_m: float) -> tuple[float, list[str]]:
    """F_P of a process vessel by Turton's Eq. A.2 (P in barg, D in m)."""
    p = metrics.finite("pressure (barg)", p_barg)
    d = metrics.positive("diameter (m)", diameter_m)
    if p < -0.5:
        return 1.25, ["vacuum vessel: F_P = 1.25 (Eq. A.2 note)"]
    absolute = p + 1.0
    denominator = 2.0 * (850.0 - 0.6 * absolute)
    if denominator <= 0:
        raise ScreeningError(f"Eq. A.2 has no wall thickness at {p:g} barg")
    wall = absolute * d / denominator + 0.00315
    flags = []
    if wall >= 0.25 * d:
        flags.append("Eq. A.2 outside its validity (wall thickness at or above D/4)")
    raw = wall / 0.0063
    return max(raw, 1.0), flags


def utility_for_duty(
    settings: Mapping[str, Any],
    process_in_C: float,
    process_out_C: float,
    *,
    heating: bool,
) -> str:
    """The cheapest workbook utility row whose supply clears the process end.

    Heating: the steam row of the lowest supply temperature at or above the
    process outlet + ``sizing.dT_min_C``, else the fired-heat row. Cooling: the
    cooling-water row when both ends clear its supply and return by the
    minimum approach; otherwise the workbook's refrigeration row, a fallback
    the caller flags (amendment 3 (b), Haochen 1 Dec 2026). A workbook without
    a refrigeration row still refuses by name.
    """
    t_in = metrics.finite("process inlet (C)", process_in_C)
    t_out = metrics.finite("process outlet (C)", process_out_C)
    approach = metrics.setting_number(settings, "sizing", "dT_min_C")
    rows = settings.get("utilities")
    if not isinstance(rows, Mapping):
        raise ScreeningInputError("the settings have no utilities")
    families = {name: metrics.UTILITY_FAMILIES.get(name) for name in rows}
    if heating:
        if t_out < t_in:
            raise ScreeningError("a heating duty whose outlet is below its inlet")
        steams = []
        for name, family in families.items():
            supply = rows[name].get("supply_T_C") if isinstance(rows[name], Mapping) else None
            if family == "steam" and supply is not None:
                steams.append((float(supply), name))
        for supply, name in sorted(steams):
            if supply - t_out >= approach:
                return name
        fired = [name for name, family in families.items() if family == "fired_heat"]
        if fired:
            return sorted(fired)[0]
        raise ScreeningError(
            f"no steam row clears {t_out:g} C by {approach:g} K and no fired-heat row"
        )
    if t_out > t_in:
        raise ScreeningError("a cooling duty whose outlet is above its inlet")
    for name, family in sorted(families.items()):
        if family != "cooling_water" or not isinstance(rows[name], Mapping):
            continue
        supply, back = rows[name].get("supply_T_C"), rows[name].get("return_T_C")
        if supply is None:
            continue
        back = supply if back is None else back
        if t_out - supply >= approach and t_in - back >= approach:
            return name
    refrigeration = sorted(n for n, family in families.items() if family == "refrigeration")
    if refrigeration:
        return refrigeration[0]
    raise RefrigerationRefused(
        f"cooling {t_in:g} -> {t_out:g} C needs refrigeration and the workbook has no "
        "refrigeration row"
    )


# ---------------------------------------------------------------------------
# Sizing from one point's reads
# ---------------------------------------------------------------------------


@dataclass(frozen=True)
class ScreenItem:
    """A screening cost item with its true size (None where it waits) and pricing inputs."""

    unit: str
    spec: ScreeningSpec
    size: float | None
    size_unit: str
    pressure_barg: float | None = None
    pressure_source: str | None = None
    diameter_m: float | None = None
    tray_count: int | None = None
    flags: tuple[str, ...] = ()
    missing: tuple[str, ...] = ()


_LIQUID_PORTS = ("LiquidProduct", "HeavyLiquidProduct")
_TOP_PORTS = ("TopLiquidProduct", "TopVapourProduct")


def read_requests(
    table: Mapping[str, tuple[CostSpec, ...] | str],
) -> dict[str, tuple[str, ...]]:
    """The stream reads the screening sizing uses, by kind: ``temperature``,
    ``pressure`` and ``flows`` (component molar flows), each a sorted tuple of
    HYSYS stream names."""
    temperature: set[str] = set()
    pressure: set[str] = set()
    flows: set[str] = set()
    for specs in table.values():
        if isinstance(specs, str):
            continue
        for spec in specs:
            if not isinstance(spec, ScreeningSpec):
                raise ScreeningInputError(f"{spec.key}: not a screening item")
            pressure.update(spec.streams())
            temperature.update(spec.streams())  # rule 1: the hottest port, at the base
            if spec.kind in ("heater", "cooler"):
                temperature.update(spec.streams("FeedStream", "ProductStream"))
            elif spec.kind in ("flash_drum", "liquid_drum", "three_phase_separator"):
                flows.update(spec.streams(*_LIQUID_PORTS, "VapourProduct"))
                temperature.update(spec.streams("VapourProduct"))
            elif spec.kind == "column":
                if spec.role in ("shell", "trays", "condenser"):
                    temperature.update(spec.streams(*_TOP_PORTS))
                    flows.update(spec.streams(*_TOP_PORTS))
                if spec.role == "reboiler":
                    temperature.update(spec.streams("BtmLiquidProduct"))
    return {
        "temperature": tuple(sorted(temperature)),
        "pressure": tuple(sorted(pressure)),
        "flows": tuple(sorted(flows)),
    }


def material_classes(
    table: Mapping[str, tuple[CostSpec, ...] | str],
    stream_T_C: Mapping[str, float | None] | None,
) -> dict[str, dict[str, Any]]:
    """Rule 1 (Haochen, 1 Dec 2026): each costed unit's material class from the
    hottest temperature read at its ports, decided once per run at the base point:
    above ``material_threshold_C`` stainless steel, otherwise carbon steel. A unit
    with no port temperature read is carbon steel, and says so (``hottest_C`` None)."""
    threshold = default("material_threshold_C")
    temperatures = stream_T_C or {}
    out: dict[str, dict[str, Any]] = {}
    for unit, specs in sorted(table.items()):
        if isinstance(specs, str) or not specs:
            continue
        hottest = None
        for stream in specs[0].streams():
            value = temperatures.get(stream)
            if value is None:
                continue
            value = metrics.finite(f"temperature of {stream}", value)
            if hottest is None or value > hottest[0]:
                hottest = (value, stream)
        hot = hottest is not None and hottest[0] > threshold
        out[unit] = {
            "material": STAINLESS_STEEL if hot else CARBON_STEEL,
            "hottest_C": None if hottest is None else hottest[0],
            "stream": None if hottest is None else hottest[1],
        }
    return out


def screening_basis(engine: Any) -> dict[str, Any]:
    """The run's fixed sizing basis, for ``screening_basis.json`` in the run folder."""
    return {
        "format": "s2s-screening-basis-1",
        "engine_version": engine.version,
        "screening_defaults_sha256": screening_defaults_sha256(),
        "material_threshold_C": default("material_threshold_C"),
        "material_classes": engine.material_classes,
        "column_vapour_rule": (
            "condenser duty / Trouton latent heat at the top temperature + vapour "
            "distillate; a column without a condenser: its top vapour product"
        ),
        "drum_rule": (
            "flash drum: vertical, sizing.holdup_min_reflux; liquid drum and three-phase "
            "separator: horizontal, sizing.holdup_min_feed; half full, L/D "
            "sizing.vessel_L_over_D, Turton Table 11.6 rule 9 gas check"
        ),
    }


def write_screening_basis(path: Any, engine: Any) -> str:
    """Write ``screening_basis.json`` once (never overwritten); return its SHA-256."""
    from pathlib import Path

    basis = screening_basis(engine)
    if basis["material_classes"] is None:
        raise ScreeningError("the material classes are not decided yet (no priced point)")
    data = (json.dumps(_plain(basis), sort_keys=True, indent=2, ensure_ascii=False) + "\n")
    payload = data.encode("utf-8")
    with Path(path).open("xb") as handle:  # LF on every system: the digest is the file's
        handle.write(payload)
    return hashlib.sha256(payload).hexdigest()


def _mass_and_moles(
    flows: Mapping[str, Mapping[str, float]] | None,
    streams: Sequence[str],
    weights: Mapping[str, float],
) -> tuple[float | None, float | None, list[str]]:
    """Mass (kg/h) and moles (kmol/h) summed over streams from component flows."""
    if flows is None:
        return None, None, ["component flows not read"]
    mass = moles = 0.0
    for stream in streams:
        components = flows.get(stream)
        if components is None:
            return None, None, [f"component flows of {stream} not read"]
        for name, value in components.items():
            if value is None:
                return None, None, [f"component flow {stream}/{name} not read"]
            if name not in weights:
                return None, None, [f"no molecular weight for {name}"]
            value = metrics.finite(f"flow {stream}/{name}", value)
            if value < 0:
                return None, None, [f"negative component flow {stream}/{name}"]
            mass += value * weights[name]
            moles += value
    return mass, moles, []


def _temperature(stream_T_C, stream):
    if stream_T_C is None or stream_T_C.get(stream) is None:
        return None
    return metrics.finite(f"temperature of {stream}", stream_T_C[stream])


def _service_u(settings, kind, role, utility):
    family = metrics.UTILITY_FAMILIES.get(utility) if utility else None
    if role == "condenser":
        if family not in ("cooling_water", "refrigeration"):
            return None, None, f"condenser on {utility!r}: no screening service"
        u, path = cost_engine.service_u(settings, SERVICE_CONDENSER)
        return u, SERVICE_CONDENSER, None if u is not None else f"{path} missing"
    if role == "reboiler":
        if family != "steam":
            return None, None, f"reboiler on {utility!r}: no screening service"
        u, path = cost_engine.service_u(settings, SERVICE_REBOILER)
        return u, SERVICE_REBOILER, None if u is not None else f"{path} missing"
    if family == "steam":
        return default("u_steam_liquid_heating"), "steam-liquid heating", None
    if family == "cooling_water":
        return default("u_liquid_cooling_water"), "liquid-cooling water", None
    if family == "refrigeration":
        # Amendment 3 (b), no new constant: the cooling-water service's U, flagged.
        return (
            default("u_liquid_cooling_water"),
            "liquid-cooling water (taken for a refrigerant cooler; amendment 3 (b))",
            None,
        )
    return None, None, f"{kind} on {utility!r}: no screening service"


def _exchanger(settings, spec, duty, utility, stream_T_C, dt_min):
    """Area of a heater, cooler, condenser or reboiler, with its flags or a gap."""
    if duty is None:
        return None, {}, [], ["the duty read is missing"]
    u, service, gap = _service_u(settings, spec.kind, spec.role, utility)
    if gap:
        return None, {}, [], [gap]
    flags = [f"U by service: {service} ({u:g} W/m2 K); no phase read"]
    row = metrics.wide_row(settings, "utilities", utility)
    supply = None if row is None else metrics.row_value(row, "supply_T_C", path=f"utilities.{utility}")
    if supply is None:
        return None, {}, flags, [f"utilities.{utility}.supply_T_C missing"]
    back = metrics.row_value(row, "return_T_C", path=f"utilities.{utility}")
    heating = metrics.utility_family(utility) in metrics.HEATING_FAMILIES
    if spec.role == "condenser":
        tops = [_temperature(stream_T_C, s) for s in spec.streams(*_TOP_PORTS)]
        tops = [t for t in tops if t is not None]
        if not tops:
            return None, {}, flags, ["no temperature read of the column's top product"]
        t_in = t_out = max(tops)
        flags.append(FLAG_ISOTHERMAL)
    elif spec.role == "reboiler":
        bottoms = spec.streams("BtmLiquidProduct")
        t = _temperature(stream_T_C, bottoms[0]) if bottoms else None
        if t is None:
            return None, {}, flags, ["no temperature read of the column's bottoms"]
        t_in = t_out = t
        flags.append(FLAG_ISOTHERMAL)
    else:
        feeds, products = spec.streams("FeedStream"), spec.streams("ProductStream")
        t_in = _temperature(stream_T_C, feeds[0]) if feeds else None
        t_out = _temperature(stream_T_C, products[0]) if products else None
        if t_in is None or t_out is None:
            return None, {}, flags, ["no temperature read of the process inlet or outlet"]
    area, more = exchanger_area(duty, u, t_in, t_out, supply, back, heating=heating, dt_min_K=dt_min)
    flags.extend(more)
    detail = {
        "duty_kW": abs(duty),
        "U_W_m2K": u,
        "service": service,
        "utility": utility,
        "process_in_C": t_in,
        "process_out_C": t_out,
    }
    if area is None:
        return None, detail, flags, list(more)
    return area, detail, flags, []


def size_screening(
    settings: Mapping[str, Any],
    table: Mapping[str, tuple[CostSpec, ...] | str],
    *,
    duties_kW: Mapping[str, float | None],
    powers_kW: Mapping[str, float | None],
    utilities: Mapping[str, str],
    stream_T_C: Mapping[str, float | None] | None,
    stream_P_kPa: Mapping[str, float | None] | None,
    stream_flows_kmol_h: Mapping[str, Mapping[str, float]] | None,
    molecular_weights: Mapping[str, float],
    bed_volumes_m3: Mapping[str, float] | None,
    columns: Mapping[str, tuple[int, bool]],
    compressor_efficiency: Mapping[str, float],
    base_bed_volumes_m3: Mapping[str, float] | None = None,
    scale_factor: float | None = None,
) -> tuple[list[ScreenItem], dict[str, dict[str, Any]], dict[str, list[str]]]:
    """Every screening item sized from one point's scaled reads.

    ``duties_kW`` and ``utilities`` are keyed by energy key (the unit id, or
    ``<unit>/cond`` and ``<unit>/reb``), ``powers_kW`` by unit id, the stream
    groups by HYSYS stream name. Returns the items, the sizes by unit and the
    flags by unit; a size that cannot be made is None with its reasons.

    A bed's volume is the point's own value in ``bed_volumes_m3`` (a search variable
    moves it; already scaled), else its base folder's volume in
    ``base_bed_volumes_m3`` (:func:`base_bed_volumes`) times the point's
    ``scale_factor``, flagged :data:`FLAG_BED_HELD`.
    """
    pressures = stream_P_kPa or {}
    dt_min = metrics.setting_number(settings, "sizing", "dT_min_C")
    rho_l = default("liquid_density")
    items: list[ScreenItem] = []
    sizes: dict[str, dict[str, Any]] = {}
    flags_by_unit: dict[str, list[str]] = {}
    column_cache: dict[str, Any] = {}
    for unit, specs in sorted(table.items()):
        if isinstance(specs, str):
            continue
        for spec in specs:
            if not isinstance(spec, ScreeningSpec):
                raise ScreeningInputError(f"{spec.key}: not a screening item")
            size_unit, field_name = cost_engine.SIZE_KINDS[spec.size]
            flags = list(spec.flags)
            missing: list[str] = []
            evidence: dict[str, Any] = {}
            size = diameter = tray_count = None
            kind, role = spec.kind, spec.role
            if kind in ("heater", "cooler") or role in ("condenser", "reboiler"):
                size, evidence, more, gaps = _exchanger(
                    settings, spec, duties_kW.get(spec.key), utilities.get(spec.key),
                    stream_T_C, dt_min,
                )
                flags.extend(more)
                missing.extend(gaps)
            elif kind == "fired_heater":
                duty = duties_kW.get(spec.key)
                size = None if duty is None else abs(metrics.finite("duty", duty))
                if size is None:
                    missing.append("the duty read is missing")
            elif kind == "pump" or role == "drive":
                power = powers_kW.get(unit)
                size = None if power is None else abs(metrics.finite("power", power))
                if size is None:
                    missing.append("the power read is missing")
            elif kind == "compressor":
                power = powers_kW.get(unit)
                efficiency = compressor_efficiency.get(unit)
                if efficiency is None:
                    efficiency = default("compressor_efficiency")
                    flags.append(
                        f"compressor efficiency {efficiency:g} (DEFAULT): the plan writes none"
                    )
                if power is None:
                    missing.append("the power read is missing")
                else:
                    size = cost_engine.compressor_fluid_power_kW(power, efficiency)
                    evidence = {"power_kW": abs(power), "efficiency": efficiency}
            elif kind in ("flash_drum", "liquid_drum", "three_phase_separator"):
                size, diameter, evidence, more, gaps = _drum(
                    settings, spec, stream_T_C, pressures, stream_flows_kmol_h,
                    molecular_weights, rho_l,
                )
                flags.extend(more)
                missing.extend(gaps)
            elif kind == "column":
                if unit not in column_cache:
                    column_cache[unit] = _column(
                        settings, unit, spec, duties_kW, stream_T_C, pressures,
                        stream_flows_kmol_h, molecular_weights, columns, rho_l,
                    )
                geometry, more, gaps = column_cache[unit]
                flags.extend(more)
                missing.extend(gaps)
                if geometry is not None:
                    diameter = geometry["diameter_m"]
                    tray_count = geometry["trays"]
                    evidence = dict(geometry) if role == "shell" else {}
                    size = (
                        geometry["volume_m3"] if role == "shell" else geometry["tray_area_m2"]
                    )
            elif kind == "pfr":
                volumes = bed_volumes_m3 or {}
                held = base_bed_volumes_m3 or {}
                found = []
                for name in spec.operations:
                    value = volumes.get(name)
                    if value is None and name in held and scale_factor is not None:
                        value = held[name] * scale_factor
                        flags.append(
                            f"{FLAG_BED_HELD}: {name}, {held[name]:.6g} m3 times the "
                            "point's scale factor (no search variable moves it)"
                        )
                    found.append(value)
                unsized = [n for n, v in zip(spec.operations, found) if v is None]
                if not spec.operations or unsized:
                    if not any(n in held for n in spec.operations):  # as before task 2
                        missing.append(
                            f"the bed volume of {', '.join(spec.operations)} is not in "
                            "the row"
                        )
                    else:  # name each unsized bed by why it is unsized
                        waiting = [n for n in unsized if n in held]  # no scale factor
                        absent = [n for n in unsized if n not in held]
                        if waiting:
                            names = ", ".join(waiting)
                            missing.append(
                                f"the bed volume of {names} is held at the base "
                                "folder's value, but the point's scale factor is not "
                                "given"
                            )
                        if absent:
                            names = ", ".join(absent)
                            missing.append(
                                f"the bed volume of {names} is not in the row"
                            )
                else:
                    size = math.fsum(metrics.finite("bed volume", v) for v in found)
                    if size > 0:
                        ratio = metrics.setting_number(settings, "sizing", "vessel_L_over_D")
                        diameter, length = cost_engine.cylinder_from_volume(size, ratio)
                        evidence = {"length_m": length}
                        flags.append(
                            f"diameter {diameter:.3g} m from the bed volume at L/D "
                            f"{ratio:g} (sizing.vessel_L_over_D), for Eq. A.2"
                        )
            elif kind == "reactor_vessel":
                missing.append("no qualified volume read or residence-time rule for this reactor")
            p_barg, p_stream = governing_pressure_barg(pressures, spec.streams())
            entry = sizes.setdefault(unit, {})
            entry[_field(unit, spec.key, field_name)] = size
            for name, value in evidence.items():
                entry.setdefault(_field(unit, spec.key, name), value)
            if diameter is not None:
                entry.setdefault("diameter_m", diameter)
            unit_flags = flags_by_unit.setdefault(unit, [])
            for text in (*flags, *(f"missing: {m}" for m in missing)):
                message = text if spec.key == unit else f"{spec.key}: {text}"
                if message not in unit_flags:
                    unit_flags.append(message)
            items.append(
                ScreenItem(
                    unit,
                    spec,
                    size,
                    size_unit,
                    pressure_barg=p_barg,
                    pressure_source=p_stream,
                    diameter_m=diameter,
                    tray_count=tray_count,
                    flags=tuple(flags),
                    missing=tuple(missing),
                )
            )
    return items, sizes, {k: sorted(v) for k, v in flags_by_unit.items()}


def _field(unit: str, key: str, name: str) -> str:
    if key == unit:
        return name
    return f"{key[len(unit):].strip(' /')}_{name}" if key.startswith(unit) else name


def _drum(settings, spec, stream_T_C, pressures, flows, weights, rho_l):
    liquid_streams = spec.streams(*_LIQUID_PORTS)
    vapour_streams = spec.streams("VapourProduct")
    liquid_kg, _, gaps = _mass_and_moles(flows, liquid_streams, weights)
    if gaps:
        return None, None, {}, [], gaps
    vapour_kg, vapour_kmol, gaps = _mass_and_moles(flows, vapour_streams, weights)
    if gaps:
        return None, None, {}, [], gaps
    flags = [f"liquid density {rho_l:g} kg/m3 (DEFAULT)"]
    rho_v = None
    if vapour_kg and vapour_kg > 0:
        stream = vapour_streams[0]
        t = _temperature(stream_T_C, stream)
        p = pressures.get(stream)
        if t is None or p is None:
            return None, None, {}, flags, [f"no temperature or pressure read of {stream}"]
        rho_v = ideal_gas_density(p, t, vapour_kg / vapour_kmol)
        flags.append(f"vapour density {rho_v:.4g} kg/m3, ideal gas at {stream}")
    if spec.kind == "flash_drum":
        holdup_key, area_fraction = "holdup_min_reflux", 1.0
    else:
        holdup_key = "holdup_min_feed"
        area_fraction = 1.0 - default("drum_fill_fraction")
    holdup = metrics.setting_number(settings, "sizing", holdup_key)
    flags.append(f"hold-up {holdup:g} min (sizing.{holdup_key}), half full")
    geometry, more = drum_size(
        liquid_kg_h=liquid_kg,
        vapour_kg_h=vapour_kg or 0.0,
        rho_L=rho_l,
        rho_V=rho_v,
        holdup_min=holdup,
        fill=default("drum_fill_fraction"),
        l_over_d=metrics.setting_number(settings, "sizing", "vessel_L_over_D"),
        k=default("drum_k"),
        velocity_fraction=default("drum_velocity_fraction"),
        vapour_area_fraction=area_fraction,
    )
    flags.extend(more)
    if geometry is None:
        return None, None, {}, flags, list(more)
    diameter = geometry["diameter_m"] if geometry["diameter_m"] > 0 else None
    evidence = {
        "liquid_kg_h": liquid_kg,
        "vapour_kg_h": vapour_kg,
        "length_m": geometry["length_m"],
        "liquid_diameter_m": geometry["liquid_diameter_m"],
        "vapour_diameter_m": geometry["vapour_diameter_m"],
    }
    return geometry["volume_m3"], diameter, evidence, flags, []


def _column(settings, unit, spec, duties, stream_T_C, pressures, flows, weights, columns, rho_l):
    """The column's diameter, height, trays, volume and tray area, or the gaps."""
    if unit not in columns:
        return None, [], [f"the stage count of {unit} is not in the plan"]
    n_stages, has_duties = columns[unit]
    size = metrics.column_size(settings, n_stages=n_stages, has_condenser_or_reboiler=has_duties)
    tops = spec.streams(*_TOP_PORTS)
    mass, moles, gaps = _mass_and_moles(flows, tops, weights)
    if gaps:
        return None, [], gaps
    if not moles:
        return None, [], ["no top product flow"]
    temperatures = [_temperature(stream_T_C, s) for s in tops]
    temperatures = [t for t in temperatures if t is not None]
    top_pressures = [pressures.get(s) for s in tops if pressures.get(s) is not None]
    if not temperatures or not top_pressures:
        return None, [], ["no temperature or pressure read of the column's top product"]
    t_top, p_top = max(temperatures), max(top_pressures)
    vapour_tops = spec.streams("TopVapourProduct")
    _, vapour_distillate, gaps = _mass_and_moles(flows, vapour_tops, weights)
    if gaps:
        return None, [], gaps
    condenser = duties.get(f"{unit}/cond")
    flags = []
    if condenser is None:
        flags.append("vapour rate: the top vapour product (no condenser duty)")
    else:
        flags.append(
            "vapour rate: condenser duty / Trouton latent heat at the top temperature "
            "(very rough), plus the vapour distillate"
        )
    vapour = column_vapour_rate_kmol_h(condenser, t_top, vapour_distillate or 0.0)
    if vapour <= 0:
        return None, flags, ["no vapour rate at the column top"]
    mw = mass / moles
    rho_v = ideal_gas_density(p_top, t_top, mw)
    flooding = metrics.setting_number(settings, "sizing", "flooding_fraction")
    try:
        diameter = column_diameter(vapour, mw, rho_v, rho_l, default("column_k1"), flooding)
    except ScreeningError as error:
        return None, flags, [f"diameter: {error}"]
    flags.extend(
        [
            f"diameter by Fair's flooding velocity at {flooding:g} of flooding, K1 "
            f"{default('column_k1'):g} m/s (DEFAULT), liquid density {rho_l:g} kg/m3 "
            "(DEFAULT), ideal-gas vapour; the net area taken as the column area",
            f"{size.trays} real trays from {n_stages} stages ({size.efficiency_row})",
        ]
    )
    area = math.pi * diameter**2 / 4.0
    return (
        {
            "diameter_m": diameter,
            "height_m": size.height_m,
            "trays": size.trays,
            "volume_m3": area * size.height_m,
            "tray_area_m2": area,
            "vapour_kmol_h": vapour,
            "vapour_density_kg_m3": rho_v,
        },
        flags,
        [],
    )


# ---------------------------------------------------------------------------
# Pricing
# ---------------------------------------------------------------------------


@dataclass(frozen=True)
class ScreeningCapex:
    """The screening total module cost, its breakdown by unit and by item, and why."""

    capex_MUSD: float | None
    by_unit_MUSD: dict[str, dict[str, float]] | None
    items: dict[str, dict[str, Any]]
    flags_by_unit: dict[str, list[str]]
    missing: tuple[str, ...]
    contingency_fee_factor: float | None = None
    edge_items: tuple[str, ...] = ()
    parallel_items: tuple[str, ...] = ()
    edge_share: float | None = None
    by_item_bare_module_MUSD: dict[str, float] = field(default_factory=dict)


def _pressure_factor(
    item: ScreenItem,
    row: Mapping[str, Any],
    *,
    priced: float,
    l_over_d: float | None,
    settings: Mapping[str, Any],
) -> tuple[dict[str, Any], list[str]]:
    rule = row["pressure"]
    if rule is None:
        return {"usable_factor": None, "disposition": "not_applicable", "reason": None, "rule": None}, []
    p = item.pressure_barg
    if p is None:
        return {"usable_factor": 1.0, "disposition": "unread", "reason": None, "rule": rule}, [FLAG_NO_PRESSURE]
    if rule == "equation_a3":
        fp, flags = fp_equation_a3(
            p, a3_branches(settings, row["pressure_profile"], row["pressure_sides"])
        )
    else:
        diameter = item.diameter_m
        flags = []
        if diameter is None or diameter <= 0:
            if l_over_d is None:
                return {"usable_factor": None, "disposition": "missing_input",
                        "reason": "Eq. A.2 needs the vessel diameter", "rule": rule}, []
            diameter, _ = cost_engine.cylinder_from_volume(priced, l_over_d)
            flags.append(
                f"Eq. A.2 diameter {diameter:.3g} m from the priced volume at L/D "
                f"{l_over_d:g} (sizing.vessel_L_over_D)"
            )
        fp, more = fp_equation_a2(p, diameter)
        flags.extend(more)
    flags = [
        f"F_P {fp:.4g} by {'Eq. A.3' if rule == 'equation_a3' else 'Eq. A.2'} at the "
        f"highest port pressure, {p:.4g} barg ({item.pressure_source})",
        *flags,
    ]
    return {"usable_factor": fp, "disposition": "fitted", "reason": None, "rule": rule}, flags


def price_screening(
    settings: Mapping[str, Any],
    items: Sequence[ScreenItem],
    *,
    materials: Mapping[str, str] | None = None,
) -> ScreeningCapex:
    """Price every item: Cp0 by Turton's Eq. A.1 at the size (or the curve's edge),
    the bare-module factor by the class's form through ``cost_engine.module_factors``,
    and the total module cost; None with reasons when any item has no size."""
    missing: list[str] = []
    details: dict[str, dict[str, Any]] = {}
    flags_by_unit: dict[str, list[str]] = {}
    by_unit: dict[str, dict[str, float]] = {}
    bare_by_item: dict[str, float] = {}
    edge_items: list[str] = []
    parallel_items: list[str] = []
    seen: set[str] = set()
    try:
        l_over_d = metrics.setting_number(settings, "sizing", "vessel_L_over_D")
    except MetricsError:
        l_over_d = None
    for item in items:
        key = item.spec.key
        if key in seen:
            raise ScreeningError(f"duplicate screening item {key!r}")
        seen.add(key)
        cls = item.spec.equipment_class
        if cls not in CLASS_ROWS:
            raise ScreeningError(f"{key}: no screening class row for {cls!r}")
        material = (materials or {}).get(item.unit, CARBON_STEEL)
        if material not in (CARBON_STEEL, STAINLESS_STEEL):
            raise ScreeningError(f"{item.unit}: unknown material class {material!r}")
        row = CLASS_ROWS[cls]
        if material == STAINLESS_STEEL:
            row = CLASS_ROWS_SS.get(cls, row)
        curve = metrics.correlation_row(settings, cls)
        if curve.get("size_unit") != item.size_unit:
            raise ScreeningError(
                f"{key}: {cls!r} takes its size in {curve.get('size_unit')!r}, got {item.size_unit!r}"
            )
        notes = list(item.flags)
        if item.size is None:
            missing.extend(f"{key}: {m}" for m in (item.missing or ("no size",)))
            details[key] = {"unit": item.unit, "equipment_class": cls, "size": None,
                            "size_unit": item.size_unit, "missing": list(item.missing)}
            continue
        size = metrics.finite(f"size of {key}", item.size)
        if size < 0:
            raise ScreeningError(f"{key}: negative size {size!r}")
        s_min = metrics.finite("s_min", curve["s_min"])
        s_max = metrics.finite("s_max", curve["s_max"])
        priced, n_units, edge = max(size, s_min), 1, None
        if size < s_min:
            edge = FLAG_EDGE_BELOW
            notes.append(
                f"{FLAG_EDGE_BELOW}: size {size:.4g} {item.size_unit} priced at s_min "
                f"{s_min:g} (curve {s_min:g}-{s_max:g})"
            )
        elif size > s_max:
            # Haochen, 1 Dec 2026: several equal units, each inside the curve.
            n_units = math.ceil(size / s_max)
            priced = size / n_units
            notes.append(
                f"{FLAG_PARALLEL}: size {size:.4g} {item.size_unit} priced as "
                f"{n_units} equal units of {priced:.4g} (curve {s_min:g}-{s_max:g})"
            )
        purchased = metrics.purchased_cost(settings, cls, priced, item.size_unit)
        if n_units > 1 and item.diameter_m is not None:
            # Each of the equal vessels takes its own diameter from its volume.
            item = replace(item, diameter_m=None)
        pressure, more = _pressure_factor(
            item, row, priced=priced, l_over_d=l_over_d, settings=settings
        )
        notes.extend(more)
        if pressure["disposition"] == "missing_input":
            missing.append(f"{key}: {pressure['reason']}")
            details[key] = {"unit": item.unit, "equipment_class": cls, "size": size,
                            "size_unit": item.size_unit, "missing": [pressure["reason"]]}
            continue
        assignment = {k: row.get(k) for k in ("form", "B1", "B2", "F_M", "F_BM", "F_BM0")}
        evidence = {
            "usable_factor": pressure["usable_factor"],
            "disposition": "not_applicable" if pressure["rule"] is None else "fitted",
            "reason": pressure["reason"],
        }
        factors, cause = cost_engine.module_factors(assignment, evidence, item.tray_count)
        if factors is None:
            missing.append(f"{key}: {cause}")
            details[key] = {"unit": item.unit, "equipment_class": cls, "size": size,
                            "size_unit": item.size_unit, "missing": [cause]}
            continue
        actual, base = factors
        bare = n_units * purchased.cp0_USD * actual / 1e6
        base_bare = n_units * purchased.cp0_USD * base / 1e6
        if edge:
            edge_items.append(key)
        if n_units > 1:
            parallel_items.append(key)
        bare_by_item[key] = bare
        part = by_unit.setdefault(item.unit, {"bare_module": 0.0, "base_bare_module": 0.0})
        part["bare_module"] += bare
        part["base_bare_module"] += base_bare
        details[key] = {
            "unit": item.unit,
            "equipment_class": cls,
            "form": row["form"],
            "material": material,
            "size": size,
            "size_unit": item.size_unit,
            "priced_size": priced,
            "parallel_units": n_units,
            "s_min": s_min,
            "s_max": s_max,
            "edge": edge,
            "cp0_basis_USD": purchased.cp0_basis_USD,
            "cepci_basis": purchased.cepci_basis,
            "cepci_target": purchased.cepci_target,
            "cp0_USD": purchased.cp0_USD,
            "pressure_rule": pressure["rule"],
            "governing_pressure_barg": item.pressure_barg,
            "pressure_source": item.pressure_source,
            "F_P": pressure["usable_factor"],
            "B1": row.get("B1"),
            "B2": row.get("B2"),
            "F_M": row.get("F_M"),
            "F_BM": row.get("F_BM"),
            "tray_count": item.tray_count,
            "bare_module_factor": actual,
            "base_bare_module_factor": base,
            "bare_module_MUSD": bare,
            "base_bare_module_MUSD": base_bare,
        }
        unit_flags = flags_by_unit.setdefault(item.unit, [])
        for text in notes:
            message = text if key == item.unit else f"{key}: {text}"
            if message not in unit_flags:
                unit_flags.append(message)
    flags_by_unit = {k: sorted(v) for k, v in flags_by_unit.items()}
    if missing or not items:
        return ScreeningCapex(
            None, None, details, flags_by_unit,
            tuple(sorted(set(missing or ["no cost item"]))),
            edge_items=tuple(edge_items),
            parallel_items=tuple(parallel_items),
            by_item_bare_module_MUSD=dict(sorted(bare_by_item.items())),
        )
    factor = metrics.positive(
        "contingency_fee_factor",
        metrics.setting_number(settings, "economics", "contingency_fee_factor"),
    )
    total_bare = math.fsum(part["bare_module"] for part in by_unit.values())
    capex = metrics.positive("screening total module cost", factor * total_bare)
    edge_bare = math.fsum(bare_by_item[k] for k in edge_items)
    return ScreeningCapex(
        capex,
        dict(sorted(by_unit.items())),
        details,
        flags_by_unit,
        (),
        contingency_fee_factor=factor,
        edge_items=tuple(edge_items),
        parallel_items=tuple(parallel_items),
        edge_share=edge_bare / total_bare if total_bare > 0 else None,
        by_item_bare_module_MUSD=dict(sorted(bare_by_item.items())),
    )


# The table's pricing rule is this module (a class attribute, so a copy of a
# table never copies the module).
ScreeningCostTable.pricing = sys.modules[__name__]
