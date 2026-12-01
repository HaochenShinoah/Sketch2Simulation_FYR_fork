"""Pressure and quench controls for the full cs4 study, exercised through a supplied port.

E1's future full-study caller creates one StudyAttempt per _solve_phase, including
G2 rungs and cold retries. apply_held replaces its ordinary primary-write loop.
inspect_settled consumes fresh reads after E1 releases, waits, checks the column and
obtains a stage-1 pass. The caller owns deadlines, COM qualification, D15 admission
and the ledger. This component has no native binding, solver or recovery operation.
"""

from __future__ import annotations

import math
from collections.abc import Callable, Mapping
from dataclasses import dataclass
from numbers import Real
from types import MappingProxyType
from typing import Protocol

from .variables import Variable, VariablesFile


class StudyControlError(ValueError):
    """The full-study input or held evidence cannot authorize these writes."""


COLUMN = "T-101 Benzene Column"
SECTION = COLUMN + "/Main Tower"
TEE = "Tee from C-101AB"
BRANCHES = ("Recycle Gas", "Quench Gas")  # S5, S7
FEED = "Column Feed"
SPECS = ("Benzene Purity", "Benzene Recovery", "Condenser Temperature")
QUENCH_BASE = 0.05315697529323684
# X72's full-study domain; each operating point still comes from the bound VariablesFile.
DOMAIN = MappingProxyType(
    {
        "H101_Tout": (575.0, 650.0, "C"),
        "purge": (0.02, 0.30, "-"),
        "H2_to_tol_fresh": (1.4, 5.5, "mol/mol"),
        "T101_rec": (0.95, 0.995, "-"),
        "T101_P": (175.0, 325.0, "kPa"),
        "E102_Tout": (35.0, 60.0, "C"),
        "R101_V1": (30.417311924661742, 31.658834860362223, "m3"),
        "R101_V2": (12.179859279639343, 12.67699639309401, "m3"),
        "quench": (QUENCH_BASE - 0.01, QUENCH_BASE + 0.01, "-"),
    }
)


def _number(value: object) -> bool:
    if not isinstance(value, Real) or isinstance(value, bool) or value == -32767:
        return False
    try:
        return math.isfinite(value)
    except OverflowError:
        return False


def condenser_target(top_kpa: float) -> float:
    """Constant benzene Psat(T)/P, anchored to 80 C and 250 kPa absolute.

    Crowl and Louvar, Chemical Process Safety, 4th ed., Appendix C (Himmelblau,
    7th ed., p. 1057). The original ln(mmHg) fit uses kelvin from 280 to 377.
    Taking a pressure ratio cancels its prefactor and pressure-unit conversion.
    """
    if not _number(top_kpa) or not 175 <= top_kpa <= 325:
        raise StudyControlError("T-101 top pressure is outside 175–325 kPa absolute")
    kelvin = 52.36 + 2788.51 / (2788.51 / (353.15 - 52.36) - math.log(top_kpa / 250))
    if not 280 <= kelvin <= 377:
        raise StudyControlError("condenser target lies outside the benzene fit")
    return kelvin - 273.15


@dataclass(frozen=True)
class Handle:
    """Named study object, quantity and unit; the port maps it to a verified call."""

    subject: str
    member: str
    unit: str


HOLD = Handle("Solver", "CanSolve", "bool")
SOLVING = Handle("Solver", "IsSolving", "bool")
COLUMN_SOLVING = Handle(COLUMN, "SolvingStatus", "bool")
CONVERGED = Handle(COLUMN, "CfsConverged", "bool")
PRODUCTS = Handle(TEE, "AttachedProducts.Names", "names")
SPLITS = Handle(TEE, "SplitsValue", "-")
ACTIVE = Handle(COLUMN, "ActiveSpecifications", "names")
COUNT = Handle(SECTION, "NumberOfTrays", "stages")
FEED_STAGES = Handle(SECTION, "FeedStages", "names")
ATTACHED = Handle(COLUMN, "AttachedFeeds", "names")
HEATER_PRODUCT = Handle("E-103 Tower Feed Heater", "ProductStream.Name", "name")
TOP = Handle(SECTION, "TopStagePressure", "kPa")
BOTTOM = Handle(SECTION, "BottomStagePressure", "kPa")
INLET = Handle("Separator Liquid", "Pressure", "kPa")
DROP = Handle("V-103 Low-Pressure Phase Separator", "VesselPressureDrop", "kPa")
OUTLETS = (
    Handle("Liquid Feed", "Pressure", "kPa"),
    Handle("Flash Gas", "Pressure", "kPa"),
)
SEPARATOR_FEEDS = Handle(DROP.subject, "AttachedFeeds.Names", "names")
SEPARATOR_PRODUCTS = Handle(DROP.subject, "AttachedProducts.Names", "names")
FEED_P = Handle(FEED, "Pressure", "kPa")
COND_P = Handle("Benzene Product", "Pressure", "kPa")
COND_T = Handle("Benzene Product", "Temperature", "C")
BOTTOM_DRAW = Handle("Column Bottoms", "Pressure", "kPa")
FLOWS = tuple(Handle(name, "MolarFlow", "kgmole/h") for name in BRANCHES)
PURITY = Handle(COLUMN + "/" + SPECS[0], "GoalValue", "-")
RECOVERY = Handle(COLUMN + "/" + SPECS[1], "GoalValue", "-")
COND_GOAL = Handle(COLUMN + "/" + SPECS[2], "Goal", "C")
PURITY_DRAW = Handle(PURITY.subject, "SpecifiedDraw.Name", "name")
PURITY_COMPONENTS = Handle(PURITY.subject, "IncludedComponents.Names", "names")
RECOVERY_DRAW = Handle(RECOVERY.subject, "SpecifiedDraw.Name", "name")
RECOVERY_COMPONENTS = Handle(RECOVERY.subject, "IncludedComponents.Names", "names")
COND_STAGE = Handle(COND_GOAL.subject, "SpecifiedStage.Name", "name")


@dataclass(frozen=True, eq=False)
class StudyAttempt:
    """One case opening and solve attempt. Even equal coordinates get a fresh identity."""

    catalogue: VariablesFile
    x: Mapping[str, float]
    stages: int

    def __post_init__(self) -> None:
        variables = self.catalogue.variables
        if (
            set(self.x) != DOMAIN.keys()
            or {v.id for v in variables} != DOMAIN.keys()
            or len(variables) != len(DOMAIN)
        ):
            raise StudyControlError(
                "the full study needs exactly its nine continuous controls"
            )
        x = dict(self.x)
        for variable in variables:
            low, high, unit = DOMAIN[variable.id]
            value = x[variable.id]
            if (
                variable.numeric_bounds() != (low, high)
                or variable.unit != unit
                or not _number(value)
                or not low <= value <= high
            ):
                raise StudyControlError(
                    f"{variable.id}: unapproved domain, unit or coordinate"
                )
        tier = self.catalogue.structural_tier
        if (
            len(tier) != 1
            or tier[0].id != "T101_N"
            or tier[0].numeric_bounds() != (24, 40)
            or type(self.stages) is not int
            or not 24 <= self.stages <= 40
        ):
            raise StudyControlError(
                "the structural case needs 24–40 theoretical T-101 stages"
            )
        # Reject even a plausible member on the wrong stream, operation or branch.
        primary = {
            "H101_Tout": (
                "stream",
                "Heated Feed",
                "Temperature",
                "SetValue",
                None,
                None,
            ),
            "purge": (
                "operation",
                "Tee from V-102 (overhead)",
                "SplitsValue",
                None,
                1,
                None,
            ),
            "H2_to_tol_fresh": (
                "stream",
                "Hydrogen",
                "MolarFlow",
                "SetValue",
                None,
                None,
            ),
            "T101_rec": ("column_spec", COLUMN, "GoalValue", None, None, SPECS[1]),
            "T101_P": (
                "tray_section",
                SECTION,
                "TopStagePressure",
                "SetValue",
                None,
                None,
            ),
            "E102_Tout": (
                "stream",
                "Cooled Reactor Effluent",
                "Temperature",
                "SetValue",
                None,
                None,
            ),
            "R101_V1": (
                "operation",
                "R-101 Bed 1",
                "TubeLengthValue",
                None,
                None,
                None,
            ),
            "R101_V2": (
                "operation",
                "R-101 Bed 2",
                "TubeLengthValue",
                None,
                None,
                None,
            ),
            "quench": ("operation", TEE, "SplitsValue", None, 1, None),
            "T101_N": ("tray_section", SECTION, "NumberOfTrays", None, None, None),
        }
        for variable in (*variables, *tier):
            h = variable.hysys_handle
            if (h.object, h.name, h.member, h.setter, h.index, h.spec) != primary[
                variable.id
            ]:
                raise StudyControlError(f"{variable.id}: wrong study handle")
        if tier[0].unit != "stages":
            raise StudyControlError(
                "the structural control must use theoretical stages"
            )
        object.__setattr__(self, "x", MappingProxyType(x))

    @property
    def feed_stage(self) -> str:
        return f"{self.stages // 2}__Main Tower"


@dataclass(frozen=True)
class Reading:
    """A port records the actual handle, unit, phase and attempt at acquisition."""

    attempt: StudyAttempt
    phase: str
    handle: Handle
    value: object
    source: str
    missing: str | None = None

    def __post_init__(self) -> None:
        if isinstance(self.value, list):
            object.__setattr__(self, "value", tuple(self.value))


class ControlPort(Protocol):
    """Return missing measurement evidence; propagate actual session, crash and timeout errors."""

    @property
    def attempt(self) -> StudyAttempt:
        """The attempt bound to the current opening of the case, including a G2 rung."""
        ...

    def read(self, attempt: StudyAttempt, phase: str, handle: Handle) -> Reading: ...
    def write_primary(
        self, attempt: StudyAttempt, variable: Variable, value: float
    ) -> None: ...
    def write_derived(
        self, attempt: StudyAttempt, handle: Handle, value: float
    ) -> None: ...


def _issue(
    read: Reading, attempt: StudyAttempt, phase: str, handle: Handle
) -> str | None:
    if not isinstance(read, Reading):
        return "the port did not return a measurement"
    if read.attempt is not attempt or read.phase != phase:
        return "stale attempt or solve phase"
    if (
        read.handle != handle
        or not isinstance(read.source, str)
        or not read.source.strip()
    ):
        return "unconfirmed object, quantity, unit or source"
    if read.missing is not None:
        return read.missing or "no measurement"
    if read.value is None:
        return "missing measurement"
    return None


def _names(value, expected, *, ordered=True):
    if not isinstance(value, (tuple, list)) or not all(
        isinstance(v, str) for v in value
    ):
        return False
    return (
        tuple(value) == tuple(expected)
        if ordered
        else sorted(value) == sorted(expected)
    )


def _connections(attempt: StudyAttempt):
    return {
        PRODUCTS: lambda v: _names(v, BRANCHES),
        ACTIVE: lambda v: _names(v, SPECS, ordered=False),
        COUNT: lambda v: type(v) is int and v == attempt.stages,
        FEED_STAGES: lambda v: _names(v, (attempt.feed_stage,)),
        ATTACHED: lambda v: _names(v, (FEED,)),
        HEATER_PRODUCT: lambda v: v == FEED,
        SEPARATOR_FEEDS: lambda v: _names(v, (INLET.subject,)),
        SEPARATOR_PRODUCTS: lambda v: _names(
            v, tuple(h.subject for h in OUTLETS), ordered=False
        ),
        # The full-study T-101 specification targets from the staged manifest.
        PURITY_DRAW: lambda v: v == "Benzene Product",
        RECOVERY_DRAW: lambda v: v == "Benzene Product",
        PURITY_COMPONENTS: lambda v: _names(v, ("Benzene",)),
        RECOVERY_COMPONENTS: lambda v: _names(v, ("Benzene",)),
        COND_STAGE: lambda v: v == "Condenser",
    }


@dataclass(frozen=True)
class Command:
    attempt: StudyAttempt
    inlet: Reading

    def __post_init__(self) -> None:
        if _issue(self.inlet, self.attempt, "held", INLET) or not _number(
            self.inlet.value
        ):
            raise StudyControlError(
                "the V-103 inlet measurement is missing, stale or unconfirmed"
            )
        if not _number(self.separator_drop_kpa) or self.separator_drop_kpa <= 0:
            raise StudyControlError(
                "the identified inlet cannot supply a positive V-103 pressure drop"
            )

    @property
    def separator_target_kpa(self) -> float:
        return 280.0 + (self.attempt.x["T101_P"] - 250.0)

    @property
    def separator_drop_kpa(self) -> float:
        return self.inlet.value - self.separator_target_kpa

    @property
    def bottom_kpa(self) -> float:
        return self.attempt.x["T101_P"] + 30.0

    @property
    def condenser_c(self) -> float:
        return condenser_target(self.attempt.x["T101_P"])


def apply_held(attempt: StudyAttempt, port: ControlPort) -> Command:
    """Check fresh topology and inlet, delegate all nine primary writes, then write the three derived targets.

    The caller already holds the solver under its deadline. write_primary uses the
    ordinary E1 handle setter once. In particular the quench tee receives (1−q, q).
    """
    if port.attempt is not attempt:
        raise StudyControlError(
            "the port is bound to another case opening or solve attempt"
        )
    held = {}
    checks = {
        HOLD: lambda v: v is False,
        **_connections(attempt),
        PURITY: lambda v: _number(v) and v == 0.995,
        INLET: _number,
    }
    for handle, valid in checks.items():
        read = port.read(attempt, "held", handle)
        reason = _issue(read, attempt, "held", handle)
        if reason or not valid(read.value):
            raise StudyControlError(
                f"{handle.subject}.{handle.member}: {reason or 'unexpected held reading'}"
            )
        held[handle] = read
    command = Command(attempt, held[INLET])
    for variable in attempt.catalogue.variables:
        port.write_primary(attempt, variable, attempt.x[variable.id])
    for handle, value in (
        (BOTTOM, command.bottom_kpa),
        (COND_GOAL, command.condenser_c),
        (DROP, command.separator_drop_kpa),
    ):
        port.write_derived(attempt, handle, value)
    return command


@dataclass(frozen=True)
class TrayPressureSource:
    """The integration owner supplies an independently qualified getter for this actual attachment.

    Its evidence must establish both the native unit and stage mapping under a
    settled solve. No native implementation is registered here. P2's held raw
    array does not establish such a mapping.
    """

    section: str
    feed: str
    stages: int
    stage_name: str
    unit: str
    evidence: str
    read: Callable[[StudyAttempt], Reading]


@dataclass(frozen=True)
class Readback:
    """Raw observations and numeric residuals, in their stated engineering units."""

    attempt: StudyAttempt
    observations: Mapping[Handle, Reading]
    problems: Mapping[Handle, str]
    # Observed minus requested. None denotes unavailable comparable evidence.
    residuals: Mapping[Handle, float | None]
    observed_quench_fraction: float | None
    quench_fraction_residual: float | None
    # From the settled inlet and drop, independent of both observed outlet pressures.
    inlet_minus_drop_minus_target_kpa: float | None
    receiving_kpa: float | None
    feed_minus_receiving_kpa: float | None
    receiving_source: str
    receiving_reason: str | None
    gap_reason: str | None


def inspect_settled(
    command: Command, port: ControlPort, *, tray: TrayPressureSource | None = None
) -> Readback:
    """Read evidence for the same attempt after quiescence; no write, solve or substitution.

    A valid signed pressure gap can be reported independently of a failed control
    target. Each nonzero target residual remains visible with no inferred tolerance.
    """
    attempt = command.attempt
    if port.attempt is not attempt:
        raise StudyControlError(
            "the command and current case opening or solve attempt differ"
        )
    reads = {}
    problems = {}
    valid_values = {}

    use_port = object()

    def observe(handle, check, *, reading=use_port):
        if reading is use_port:
            reading = port.read(attempt, "settled", handle)
        reason = _issue(reading, attempt, "settled", handle)
        if isinstance(reading, Reading):
            reads[handle] = reading
        if reason is None and not check(reading.value):
            reason = "unexpected or unmeasured settled reading"
        if reason is not None:
            problems[handle] = reason
            return None
        valid_values[handle] = reading.value
        return reading.value

    observe(HOLD, lambda v: v is True)
    observe(SOLVING, lambda v: v is False)
    observe(COLUMN_SOLVING, lambda v: v is False)
    observe(CONVERGED, lambda v: v is True)
    settled = all(h in valid_values for h in (HOLD, SOLVING, COLUMN_SOLVING, CONVERGED))
    for handle, check in _connections(attempt).items():
        observe(handle, check)
    for handle in (TOP, BOTTOM, INLET, *OUTLETS, FEED_P, COND_P, BOTTOM_DRAW):
        observe(handle, lambda v: _number(v) and v > 0)
    for handle in (DROP, COND_T, PURITY, RECOVERY, COND_GOAL):
        observe(handle, _number)
    for handle in FLOWS:
        observe(handle, lambda value: _number(value) and value >= 0)
    splits = observe(
        SPLITS,
        lambda v: (
            isinstance(v, (list, tuple))
            and len(v) == 2
            and all(_number(s) and 0 <= s <= 1 for s in v)
        ),
    )
    q = attempt.x["quench"]
    if splits is not None and (
        not settled or PRODUCTS in problems or tuple(splits) != (1 - q, q)
    ):
        problems[SPLITS] = "named S5/S7 splits do not corroborate the requested pair"
    flow_fraction = None
    if settled and PRODUCTS in valid_values and all(h in valid_values for h in FLOWS):
        s5, s7 = (valid_values[h] for h in FLOWS)
        scale = max(s5, s7)
        if scale > 0:
            flow_fraction = (s7 / scale) / (s5 / scale + s7 / scale)

    expected = {
        TOP: attempt.x["T101_P"],
        BOTTOM: command.bottom_kpa,
        PURITY: 0.995,
        RECOVERY: attempt.x["T101_rec"],
        COND_GOAL: command.condenser_c,
        COND_T: command.condenser_c,
        COND_P: attempt.x["T101_P"],
        DROP: command.separator_drop_kpa,
        **dict.fromkeys(OUTLETS, command.separator_target_kpa),
    }
    # An active spec can still be attached to an unintended draw, component or stage.
    targets = {
        PURITY: (ACTIVE, PURITY_DRAW, PURITY_COMPONENTS),
        RECOVERY: (ACTIVE, RECOVERY_DRAW, RECOVERY_COMPONENTS),
        COND_GOAL: (ACTIVE, COND_STAGE),
        COND_T: (ACTIVE, COND_STAGE, COND_GOAL),
    }
    residuals = {}
    for handle, target in expected.items():
        spec_unconfirmed = any(h not in valid_values for h in targets.get(handle, ()))
        separator_unconfirmed = handle in (*OUTLETS, DROP) and (
            SEPARATOR_FEEDS in problems or SEPARATOR_PRODUCTS in problems
        )
        value = (
            valid_values.get(handle)
            if settled and not spec_unconfirmed and not separator_unconfirmed
            else None
        )
        residuals[handle] = None if value is None else value - target
        if value is not None and value != target:
            problems[handle] = f"observed {value!r}, requested or assumed {target!r}"
    if settled and INLET in valid_values and valid_values[INLET] != command.inlet.value:
        problems[INLET] = (
            "settled inlet differs from the inlet used to command the drop"
        )
    outlet_residual = None
    if (
        settled
        and SEPARATOR_FEEDS in valid_values
        and INLET in valid_values
        and DROP in valid_values
    ):
        outlet_residual = (
            valid_values[INLET] - valid_values[DROP] - command.separator_target_kpa
        )

    receiving = Handle(
        SECTION + "/" + attempt.feed_stage, "receiving-tray pressure", "kPa"
    )
    source = "No settled cs4 measurement. P2 probe2_20261029_042612.jsonl, line 9, recorded a held raw PressuresValue array."
    reason = "no qualified settled cs4 receiving-tray pressure source with verified units and stage mapping"
    receiving_value = None
    if tray is not None:
        source = tray.evidence
        attachment = (COUNT, ATTACHED, HEATER_PRODUCT, FEED_STAGES)
        scope = (SECTION, FEED, attempt.stages, attempt.feed_stage, "kPa")
        if (
            (tray.section, tray.feed, tray.stages, tray.stage_name, tray.unit) != scope
            or not isinstance(source, str)
            or not source.strip()
        ):
            reason = "receiving-tray qualification does not cover this feed, section, stage count, stage and unit"
        elif not settled or any(h in problems for h in attachment):
            reason = "fresh receiving-stage attachment or settled solver state is unconfirmed"
        else:
            receiving_value = observe(
                receiving, lambda v: _number(v) and v > 0, reading=tray.read(attempt)
            )
            reason = problems.get(receiving)
    if reason is not None:
        problems[receiving] = reason
    gap = None
    gap_reason = reason
    if receiving_value is not None:
        if FEED_P in valid_values:
            gap = valid_values[FEED_P] - receiving_value
        else:
            gap_reason = "feed pressure unavailable: " + problems[FEED_P]
    return Readback(
        attempt,
        MappingProxyType(reads),
        MappingProxyType(problems),
        MappingProxyType(residuals),
        flow_fraction,
        None if flow_fraction is None else flow_fraction - q,
        outlet_residual,
        receiving_value,
        gap,
        source,
        reason,
        gap_reason,
    )
