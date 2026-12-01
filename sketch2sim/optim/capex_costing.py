"""Purchase-specific capital inputs and Turton 4e Appendix A cost factors.

Factors use observed operating gauge pressure in bar. Unconverted measurements
can be retained in their original units as partial evidence. The caller binds
the side, representative reading and source for this point.
The historical class-only settings path does not call this module.
"""

from __future__ import annotations

import math
from collections.abc import Mapping, Sequence
from dataclasses import dataclass, field
from decimal import Decimal
from typing import Any

from sketch2sim.optim import metrics


@dataclass(frozen=True)
class Observation:
    """A physical value in the owning field's unit and its verified source."""

    value: float | None
    source: str
    raw_value: float | None = None
    raw_unit: str | None = None


@dataclass(frozen=True)
class OperatingPressure:
    """Per-side readings and sources for branch selection and any local gauge datum."""

    readings: Mapping[str, Observation] = field(default_factory=dict)
    governing_side: str | None = None
    governing_source: str | None = None
    side_regime: str | None = None
    regime_source: str | None = None
    gauge_reference_kPa_abs: Observation | None = None


@dataclass(frozen=True)
class SeparatorFlow:
    """Scaled liquid throughput, its assigned workbook holdup, and capacity evidence."""

    liquid_m3_h: Observation
    holdup_setting: str
    holdup_source: str
    capacity_source: str


@dataclass(frozen=True)
class PhysicalInputs:
    """Already bound evidence for one evaluation. Extensive quantities are scaled once."""

    pressures: Mapping[str, OperatingPressure] = field(default_factory=dict)
    diameters_m: Mapping[str, Observation] = field(default_factory=dict)
    separators: Mapping[str, SeparatorFlow] = field(default_factory=dict)
    exchanger_ends_C: Mapping[str, tuple[Observation, Observation]] = field(
        default_factory=dict
    )


def observed(read: Observation | None) -> float | None:
    if read is None or not isinstance(read.source, str) or not read.source.strip():
        return None
    value = read.value
    if not isinstance(value, (float, int)) or isinstance(value, bool):
        return None
    if not math.isfinite(value) or value == -32767:
        return None
    return float(value)


def _rows(settings: Mapping, name: str) -> Sequence[Mapping]:
    group = settings.get("capex_inputs")
    if not isinstance(group, Mapping) or any(
        not isinstance(group.get(key), list)
        for key in ("items", "pressure_branches", "sizing")
    ):
        raise metrics.MetricsError(
            "scoped costing needs the complete capex_inputs group"
        )
    return group[name]


def _unique(rows: Sequence[Mapping], **key: str) -> Mapping | None:
    selected = [row for row in rows if all(row.get(k) == v for k, v in key.items())]
    if len(selected) > 1:
        raise metrics.MetricsError(f"duplicate scoped CapEx row {key}")
    return selected[0] if selected else None


def purchase(settings: Mapping, scope: str, item: str) -> Mapping | None:
    return _unique(_rows(settings, "items"), scope=scope, item=item)


def sizing_value(
    settings: Mapping,
    scope: str,
    item: str,
    quantity: str,
    *,
    correction: float | None = None,
) -> tuple[float | None, str]:
    """Return the applicable worked/assumed value or the unresolved settings path."""

    path = f"capex_inputs.sizing.{scope}.{item}.{quantity}"
    row = _unique(
        _rows(settings, "sizing"), scope=scope, item_or_service=item, quantity=quantity
    )
    if row is None or row.get("value") is None:
        return None, path
    expected_f = row.get("required_F")
    if expected_f is not None and correction != expected_f:
        return None, f"{path} requires F={expected_f}"
    value = metrics.positive(path, row["value"])
    if quantity == "working_fill_fraction" and value > 1:
        raise metrics.MetricsError(f"{path} exceeds one")
    return value, path


_ABSOLUTE_UNITS_PER_BAR = {
    "Pa absolute": 100000,
    "kPa absolute": 100,
    "bar absolute": 1,
    "MPa absolute": 0.1,
}


def _observation_record(read: Observation, field: str) -> dict:
    record = {field: observed(read), "source": read.source}
    if read.raw_value is not None or read.raw_unit is not None:
        raw = read.raw_value
        record["raw_value"] = (
            raw
            if isinstance(raw, (float, int))
            and not isinstance(raw, bool)
            and math.isfinite(raw)
            else None
        )
        record["raw_unit"] = read.raw_unit
    return record


def _raw_absolute_bar(
    read: Mapping, subject: str
) -> tuple[float | None, tuple[str, str] | None]:
    """Check a reported raw absolute pressure and retain its original representation."""
    if "raw_unit" not in read:
        return None, None
    raw, unit = read["raw_value"], read["raw_unit"]
    if raw is None or raw == -32767:
        return None, ("missing_input", f"valid {subject} raw absolute pressure")
    if isinstance(unit, str) and unit.endswith(" absolute") and raw < 0:
        return None, (
            "outside_range",
            f"{subject} pressure outside [0, infinity) {unit}",
        )
    if unit not in _ABSOLUTE_UNITS_PER_BAR:
        return None, (
            "missing_input",
            f"unsupported {subject} absolute pressure unit {unit!r}",
        )
    absolute_bar = raw / _ABSOLUTE_UNITS_PER_BAR[unit]
    if not math.isfinite(absolute_bar):
        return None, (
            "outside_range",
            f"{subject} pressure outside the finite range in bar",
        )
    return absolute_bar, None


def _pressure_domain_gap(
    readings: Mapping[str, Mapping],
    sides: Sequence[str],
    reference: Mapping | None,
) -> tuple[str, str] | None:
    """Check the absolute domain of each required reading without assuming atmosphere."""
    reference_bar = None
    if reference is not None:
        raw_bar, gap = _raw_absolute_bar(reference, "gauge reference")
        if gap:
            return gap
        if raw_bar == 0:
            return (
                "outside_range",
                "raw gauge reference must be positive absolute pressure",
            )
        reference_kPa = reference["kPa_abs"]
        if reference_kPa is None or reference_kPa <= 0:
            return "missing_input", "a sourced positive absolute gauge reference in kPa"
        # Preserve the written decimal boundary: 90.08 kPa gives exactly 0.9008 bar.
        reference_bar = float(Decimal(str(reference_kPa)).scaleb(-2))
        if raw_bar is not None and not math.isclose(
            reference_bar,
            raw_bar,
            rel_tol=0,
            abs_tol=math.ulp(reference_bar) + math.ulp(raw_bar),
        ):
            return (
                "missing_input",
                "gauge reference conflicts with its raw absolute reading",
            )
    for side in sides:
        read = readings.get(side)
        if read is None or read["operating_barg"] is None:
            return "missing_input", f"operating gauge pressure for {side}"
        gauge = read["operating_barg"]
        if reference_bar is not None and gauge < -reference_bar:
            return (
                "outside_range",
                f"{side} pressure below 0 kPa absolute at the sourced gauge reference",
            )
        absolute_bar, gap = _raw_absolute_bar(read, side)
        if gap:
            return gap
        if absolute_bar is not None:
            if absolute_bar <= gauge:
                return (
                    "outside_range",
                    f"{side} absolute and gauge readings imply a nonpositive gauge reference",
                )
            if reference_bar is not None:
                # The two representations of this same reading may differ by floating-point roundoff.
                roundoff = (
                    math.ulp(absolute_bar) + math.ulp(reference_bar) + math.ulp(gauge)
                )
                if not math.isclose(
                    gauge, absolute_bar - reference_bar, rel_tol=0, abs_tol=roundoff
                ):
                    return (
                        "missing_input",
                        f"{side} gauge pressure conflicts with its raw absolute reading and sourced gauge reference",
                    )
        if gauge < 0 and reference_bar is None:
            return (
                "missing_input",
                f"{side} negative gauge pressure needs a sourced local gauge reference",
            )
    return None


def pressure_factors(
    settings: Mapping,
    assignment: Mapping | None,
    pressure: OperatingPressure | None,
    diameter: Observation | None,
) -> dict[str, Any]:
    """Record the available side observations before determining factor eligibility."""

    pressure = pressure or OperatingPressure()
    readings = {
        side: _observation_record(read, "operating_barg")
        for side, read in sorted(pressure.readings.items())
    }
    side = pressure.governing_side
    p = observed(pressure.readings.get(side)) if side else None
    form = assignment.get("form") if assignment else None
    profile = assignment.get("pressure_profile") if assignment else None
    evidence = {
        "form": form,
        "pressure_profile": profile,
        "branch": None,
        "side_regime": pressure.side_regime,
        "side_assignment_source": pressure.regime_source,
        "side_readings": readings,
        "governing_side": side,
        "governing_pressure_barg": p
        if _identified(pressure.governing_source)
        else None,
        "governing_pressure_source": pressure.governing_source,
        "raw_factor": None,
        "usable_factor": None,
        "disposition": "missing_input",
        "reason": None,
    }

    reference = None
    if pressure.gauge_reference_kPa_abs is not None:
        reference = _observation_record(pressure.gauge_reference_kPa_abs, "kPa_abs")
        evidence.update(
            {f"gauge_reference_{key}": value for key, value in reference.items()}
        )

    def result(
        disposition: str, *, raw=None, usable=None, reason=None, **details
    ) -> dict:
        return {
            **evidence,
            "disposition": disposition,
            "raw_factor": raw,
            "usable_factor": usable,
            "reason": reason,
            **details,
        }

    if assignment is None:
        return result("missing_input", reason="no scoped purchase assignment")
    if form in ("direct_module", "sieve_trays") and profile is None:
        return result(
            "not_applicable",
            governing_pressure_barg=None,
            governing_side=None,
            governing_pressure_source=None,
        )
    if p is None or not _identified(pressure.governing_source):
        return result(
            "missing_input",
            reason="governing operating pressure and its selection source",
        )
    if profile == "vessel_a2":
        if side != "vessel":
            return result(
                "missing_input", reason="identified vessel operating pressure"
            )
        d = observed(diameter)
        if d is None or d <= 0:
            return result("missing_input", reason="supported vessel diameter in m")
        evidence.update(diameter_m=d, diameter_source=diameter.source)
        gap = _pressure_domain_gap(readings, (side,), reference)
        if gap:
            return result(gap[0], reason=gap[1])
        if p < -0.5:
            return result("vessel_vacuum", raw=1.25, usable=1.25, branch="vacuum")
        # Turton 4e Eq. A.2 (P in barg, D and wall thickness in m).
        absolute = p + 1.0
        denominator = 2 * (850 - 0.6 * absolute)
        if denominator <= 0:
            return result("outside_range", reason="Eq. A.2 wall-thickness domain")
        wall = absolute * d / denominator + 0.00315
        if wall >= 0.25 * d:
            return result(
                "outside_range", reason="Eq. A.2 requires wall thickness < D/4"
            )
        raw = wall / 0.0063
        return result("vessel_a2", raw=raw, usable=max(raw, 1.0), branch="equation_a2")

    profile_rows = [
        row
        for row in _rows(settings, "pressure_branches")
        if row["pressure_profile"] == profile
    ]
    if not profile_rows:
        return result("missing_input", reason="scoped operating-pressure profile")
    if profile == "floating_head":
        if any(observed(pressure.readings.get(k)) is None for k in ("shell", "tubes")):
            return result(
                "missing_input",
                reason="floating-head shell and tubes operating pressures",
            )
        regime = pressure.side_regime
        if regime not in ("shell_and_tubes", "tubes_only") or not _identified(
            pressure.regime_source
        ):
            return result(
                "missing_input",
                reason="identified floating-head side regime and its source",
            )
        if side not in ("shell", "tubes") or (
            regime == "tubes_only" and side != "tubes"
        ):
            return result(
                "missing_input",
                reason="governing side inconsistent with exchanger regime",
            )
        profile_rows = [
            row for row in profile_rows if row["side"] in ("both_or_tubes", regime)
        ]
    else:
        valid_sides = {
            "multiple_pipe": ("tubes", "annulus"),
            "centrifugal_pump": ("inlet", "outlet", "suction", "discharge"),
            "fired_heater": ("process_tubes",),
        }.get(profile, ())
        if side not in valid_sides:
            return result(
                "missing_input", reason=f"identified operating side for {profile}"
            )

    def admits(row: Mapping) -> bool:
        lower, upper = row["lower_barg"], row["upper_barg"]
        return (p >= 0 if lower is None else p > lower) and (upper is None or p < upper)

    options = [row for row in profile_rows if admits(row)]
    if len(options) > 1:
        raise metrics.MetricsError(
            f"overlapping eligible pressure branches for {profile}"
        )
    if not options:
        return result(
            "outside_range",
            reason="operating pressure outside approved strict intervals",
            intervals=[
                {
                    key: row[key]
                    for key in ("side", "branch", "lower_barg", "upper_barg")
                }
                for row in profile_rows
            ],
        )
    required_sides = ("shell", "tubes") if profile == "floating_head" else (side,)
    gap = _pressure_domain_gap(readings, required_sides, reference)
    if gap:
        return result(gap[0], reason=gap[1])
    branch = options[0]
    evidence.update(
        branch=branch["branch"],
        branch_side=branch["side"],
        lower_barg=branch["lower_barg"],
        upper_barg=branch["upper_barg"],
        branch_source=branch["source"],
    )
    if branch["mode"] == "unity":
        return result("unity", raw=1.0, usable=1.0)
    if branch["mode"] != "equation_a3" or p <= 0:
        raise metrics.MetricsError(f"invalid Eq. A.3 branch for {profile}")
    log_p = math.log10(p)
    raw = 10 ** (branch["C1"] + branch["C2"] * log_p + branch["C3"] * log_p**2)
    if raw < 1:
        return result(
            "fit_below_one", raw=raw, reason="raw fitted pressure factor below one"
        )
    return result("fitted", raw=raw, usable=raw)


def _identified(source: str | None) -> bool:
    return isinstance(source, str) and bool(source.strip())


def module_factors(
    assignment: Mapping, evidence: Mapping, trays: int | None
) -> tuple[tuple[float, float] | None, str | None]:
    """Return (actual, base) multipliers of the same indexed purchased cost."""

    form = assignment["form"]
    pressure = evidence["usable_factor"]
    if pressure is None and evidence["disposition"] != "not_applicable":
        return None, evidence["reason"] or "unresolved operating pressure"
    if form == "equation_a4":
        fields = ("B1", "B2", "F_M")
        if any(assignment.get(key) is None for key in fields):
            return None, "missing Eq. A.4 material or module coefficient"
        b1, b2, fm = (assignment[k] for k in fields)
        return (b1 + b2 * fm * pressure, b1 + b2), None
    if assignment.get("F_BM") is None or assignment.get("F_BM0") is None:
        return None, "missing installed or reference bare-module factor"
    actual, base = assignment["F_BM"], assignment["F_BM0"]
    if form == "fired_heater":
        # Table A.5, non-boiler heater: F_T = 1, F_P0 = 1.
        actual *= pressure
    elif form == "sieve_trays":
        if not isinstance(trays, int) or isinstance(trays, bool) or trays < 1:
            return None, "missing physical tray count"
        # Table A.5, fourth edition. Same count/quantity correction at reference conditions.
        log_n = math.log10(trays)
        fq = (
            1.0 if trays >= 20 else 10 ** (0.4771 + 0.08516 * log_n - 0.3473 * log_n**2)
        )
        actual, base = actual * trays * fq, base * trays * fq
    elif form != "direct_module":
        raise metrics.MetricsError(f"unknown scoped cost form {form!r}")
    return (actual, base), None
