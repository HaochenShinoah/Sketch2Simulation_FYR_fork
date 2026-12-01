"""X76 full-study controller stand-ins. All pressures, flows and readings here are synthetic."""

import json
import math
from dataclasses import replace
from pathlib import Path
from types import SimpleNamespace

import pytest

from sketch2sim.optim import cs4_study_controls as c
from sketch2sim.optim.evaluator import Evaluator
from sketch2sim.optim.variables import parse_variables

from .fake_hysys import no_real_hysys  # noqa: F401  (autouse guard)


def catalogue_data():
    # The checked-in cs4 catalogue supplies the physical handle shape. Give this
    # synthetic full-study copy the approved ranges and distinct S7 branch.
    raw = json.loads(
        (Path(__file__).parent / "fixtures/cs4_inputs/variables.json").read_bytes()
    )
    purge = next(v for v in raw["variables"] if v["id"] == "purge")
    raw["variables"].append(
        {
            **purge,
            "id": "quench",
            "equipment": "TEE_FROM_C-101AB",
            "hysys_handle": {**purge["hysys_handle"], "name": c.TEE},
        }
    )
    for v in raw["variables"]:
        bounds = c.DOMAIN[v["id"]]
        v["lower"], v["upper"] = bounds[:2]
        if v["id"] in ("R101_V1", "R101_V2"):
            v["hysys_handle"]["member"] = "TubeLengthValue"
    raw["structural_tier"][0].update(lower=24, upper=40)
    return raw


@pytest.fixture
def catalogue():
    return parse_variables(catalogue_data())


def point(catalogue, *, p=250.0, q=c.QUENCH_BASE, n=25):
    x = {vid: (lo + hi) / 2 for vid, (lo, hi, _) in c.DOMAIN.items()}
    x.update(T101_P=p, quench=q, T101_rec=0.99)
    return c.StudyAttempt(catalogue, x, n)


class Port:
    """Freshly read physical values are separate from any calls to setters."""

    def __init__(self, attempt):
        self.attempt = attempt
        self.events = []
        self.overrides = {}
        p, q = attempt.x["T101_P"], attempt.x["quench"]
        self.values = {
            c.PRODUCTS: c.BRANCHES,
            c.ACTIVE: tuple(reversed(c.SPECS)),
            c.COUNT: attempt.stages,
            c.FEED_STAGES: (attempt.feed_stage,),
            c.ATTACHED: (c.FEED,),
            c.HEATER_PRODUCT: c.FEED,
            c.PURITY: 0.995,
            c.PURITY_DRAW: "Benzene Product",
            c.RECOVERY_DRAW: "Benzene Product",
            c.PURITY_COMPONENTS: ("Benzene",),
            c.RECOVERY_COMPONENTS: ("Benzene",),
            c.COND_STAGE: "Condenser",
            c.SEPARATOR_FEEDS: ("Separator Liquid",),
            c.SEPARATOR_PRODUCTS: ("Flash Gas", "Liquid Feed"),
            c.INLET: 2390.0,
            c.SOLVING: False,
            c.COLUMN_SOLVING: False,
            c.CONVERGED: True,
            c.TOP: p,
            c.BOTTOM: p + 30,
            c.BOTTOM_DRAW: p + 29.8,
            c.DROP: 2390 - (p + 30),
            c.OUTLETS[0]: p + 30,
            c.OUTLETS[1]: p + 30,
            c.FEED_P: p + 28.0,
            c.COND_P: p,
            c.COND_T: c.condenser_target(p),
            c.COND_GOAL: c.condenser_target(p),
            c.RECOVERY: 0.99,
            c.FLOWS[0]: (1 - q) * 800,
            c.FLOWS[1]: q * 800,
            c.SPLITS: (1 - q, q),
        }
        self.tee = SimpleNamespace(SplitsValue=(0.5, 0.5))

    def read(self, attempt, phase, handle):
        self.events.append(("read", phase, handle))
        if (phase, handle) in self.overrides:
            return self.overrides[phase, handle]
        value = (phase == "settled") if handle == c.HOLD else self.values[handle]
        return c.Reading(attempt, phase, handle, value, "stand-in measurement")

    def write_primary(self, attempt, variable, value):
        self.events.append(("primary", variable.id, value))
        if variable.id == "quench":
            # Exercise the normal E1 two-port writer on an inert stand-in tee.
            stub = SimpleNamespace(
                _kinds={"quench": "tee_split"}, _resolve=lambda h: self.tee
            )
            Evaluator._write(stub, variable, value)

    def write_derived(self, attempt, handle, value):
        self.events.append(("derived", handle, value))


def evidence(attempt, value, **fields):
    receiving = c.Handle(
        c.SECTION + "/" + attempt.feed_stage, "receiving-tray pressure", "kPa"
    )
    return replace(
        c.Reading(attempt, "settled", receiving, value, "synthetic calibrated tray"),
        **fields,
    )


def tray(attempt, read):
    return c.TrayPressureSource(
        c.SECTION,
        c.FEED,
        attempt.stages,
        attempt.feed_stage,
        "kPa",
        "stand-in only",
        read,
    )


@pytest.mark.parametrize("p, temp", [(175, 68.8562416), (250, 80), (325, 88.7604685)])
def test_schedule_matches_independent_vapour_pressure_relation(catalogue, p, temp):
    a = point(catalogue, p=p)
    port = Port(a)
    cmd = c.apply_held(a, port)
    assert cmd.condenser_c == pytest.approx(temp, abs=0.000001)

    def psat(t):
        return math.exp(15.9008 - 2788.51 / (t + 273.15 - 52.36))

    assert psat(cmd.condenser_c) / p == pytest.approx(psat(80) / 250, rel=1e-12)
    assert (cmd.bottom_kpa, cmd.separator_target_kpa, cmd.separator_drop_kpa) == (
        p + 30,
        p + 30,
        2390 - (p + 30),
    )
    assert [e for e in port.events if e[0] == "primary"] == [
        ("primary", v.id, a.x[v.id]) for v in catalogue.variables
    ]
    assert port.tee.SplitsValue == (1 - a.x["quench"], a.x["quench"])
    assert [e for e in port.events if e[0] == "derived"] == [
        ("derived", c.BOTTOM, p + 30),
        ("derived", c.COND_GOAL, cmd.condenser_c),
        ("derived", c.DROP, cmd.separator_drop_kpa),
    ]
    boundary = next(i for i, event in enumerate(port.events) if event[0] == "primary")
    assert all(event[:2] == ("read", "held") for event in port.events[:boundary])


@pytest.mark.parametrize(
    "p", [174.999999, 325.00001, None, False, math.nan, math.inf, -32767]
)
def test_pressure_schedule_rejects_outside_domain(p):
    with pytest.raises(c.StudyControlError):
        c.condenser_target(p)


@pytest.mark.parametrize("n", [24, 25, 39, 40])
@pytest.mark.parametrize("q", [0.04315697529323684, 0.06315697529323684])
def test_both_quench_limits_and_dynamic_feed_attachment(catalogue, q, n):
    a = point(catalogue, q=q, n=n)
    port = Port(a)
    assert a.feed_stage == f"{n // 2}__Main Tower"
    cmd = c.apply_held(a, port)
    before = len(port.events)
    result = c.inspect_settled(
        cmd, port, tray=tray(a, lambda attempt: evidence(attempt, 265.0))
    )
    assert port.events[before:] and all(
        e[:2] == ("read", "settled") for e in port.events[before:]
    )
    assert result.observed_quench_fraction == pytest.approx(q)
    assert result.quench_fraction_residual == pytest.approx(0.0, abs=1e-14)
    assert result.inlet_minus_drop_minus_target_kpa == 0
    assert result.feed_minus_receiving_kpa == 13
    assert set(result.residuals.values()) == {0} and not result.problems
    assert result.observations[c.BOTTOM_DRAW].value == 279.8


@pytest.mark.parametrize(
    "key,value",
    [
        ("T101_P", 325.01),
        ("quench", 0.07),
        ("R101_V1", 29),
        ("H101_Tout", 651),
        ("T101_rec", 0.996),
        ("E102_Tout", True),
        ("H2_to_tol_fresh", math.nan),
        ("T101_N", 26),
    ],
)
def test_wrong_study_coordinates(catalogue, key, value):
    a = point(catalogue)
    with pytest.raises(c.StudyControlError):
        c.StudyAttempt(catalogue, {**a.x, key: value}, 25)


@pytest.mark.parametrize("n", [23, 41, True, 25.0])
def test_unapproved_structural_count(catalogue, n):
    with pytest.raises(c.StudyControlError):
        point(catalogue, n=n)


@pytest.mark.parametrize(
    "vid,field,value",
    [
        ("quench", "index", 0),
        ("purge", "object", "stream"),
        ("T101_P", "setter", "SetValues"),
        ("T101_rec", "spec", "Benzene Purity"),
        ("H101_Tout", "name", "Benzene"),
        ("T101_N", "name", "Other Column/Main Tower"),
    ],
)
def test_rejects_unbound_or_incorrect_control_handles(vid, field, value):
    raw = catalogue_data()
    v = next(v for v in raw["variables"] + raw["structural_tier"] if v["id"] == vid)
    v["hysys_handle"][field] = value
    with pytest.raises(c.StudyControlError, match="wrong study handle"):
        point(parse_variables(raw))


def test_old_base_does_not_admit_the_nine_variable_study():
    raw = catalogue_data()
    raw["variables"].pop()
    with pytest.raises(c.StudyControlError, match="nine"):
        point(parse_variables(raw))


@pytest.mark.parametrize(
    "handle,value",
    [
        (c.HOLD, True),
        (c.PRODUCTS, tuple(reversed(c.BRANCHES))),
        (c.ACTIVE, c.SPECS[:2]),
        (c.INLET, 280),
        (c.INLET, 200),
        (c.INLET, -32767),
        (c.PURITY, 0.99),
        (c.HEATER_PRODUCT, "Wrong"),
        (c.FEED_STAGES, ("13__Main Tower",)),
        (c.ATTACHED, ("Other",)),
        (c.COUNT, 28),
        (c.SEPARATOR_FEEDS, ("Other liquid",)),
        (c.SEPARATOR_PRODUCTS, ("Liquid Feed", "Wrong")),
    ],
)
def test_held_preflight_refuses_before_first_write(catalogue, handle, value):
    a = point(catalogue)
    port = Port(a)
    port.overrides["held", handle] = c.Reading(a, "held", handle, value, "stand-in")
    with pytest.raises(c.StudyControlError):
        c.apply_held(a, port)
    assert all(e[0] == "read" for e in port.events)


def test_moved_inlet_observed_independently_of_successful_drop_set(catalogue):
    a = point(catalogue)
    port = Port(a)
    port.values[c.INLET] = 2400
    cmd = c.apply_held(a, port)
    assert cmd.separator_drop_kpa == 2120
    port.values.update(
        {c.INLET: 2415, c.DROP: 2120, c.OUTLETS[0]: 295, c.OUTLETS[1]: 294.75}
    )
    result = c.inspect_settled(cmd, port)
    assert result.inlet_minus_drop_minus_target_kpa == 15
    assert result.residuals[c.DROP] == 0
    assert [result.residuals[h] for h in c.OUTLETS] == [15, 14.75]
    assert "settled inlet differs" in result.problems[c.INLET]
    assert result.observations[c.INLET].value == 2415 and cmd.inlet.value == 2400
    assert result.feed_minus_receiving_kpa is None
    assert "no qualified" in result.receiving_reason
    assert not any(
        "receiving-tray" in e[-1].member for e in port.events if e[0] == "read"
    )


def test_goals_actual_streams_and_branch_flows_remain_separate(catalogue):
    a = point(catalogue)
    port = Port(a)
    cmd = c.apply_held(a, port)
    port.values.update(
        {
            c.PURITY: 0.992,
            c.RECOVERY: 0.989,
            c.COND_GOAL: 80.1,
            c.COND_T: 80.01,
            c.COND_P: 249.9,
            c.TOP: 250.3,
            c.BOTTOM: 279.6,
            c.FLOWS[0]: 600,
            c.FLOWS[1]: 200,
        }
    )
    result = c.inspect_settled(cmd, port)
    for h in (c.PURITY, c.RECOVERY, c.COND_GOAL, c.COND_T, c.COND_P, c.TOP, c.BOTTOM):
        assert h in result.problems and result.residuals[h] != 0
    assert result.observations[c.SPLITS].value == (1 - a.x["quench"], a.x["quench"])
    assert result.observed_quench_fraction == 0.25
    assert result.quench_fraction_residual == 0.25 - a.x["quench"]


@pytest.mark.parametrize("rec_pressure,expected", [(265, 13), (278, 0), (280, -2)])
def test_signed_gap_no_interpolation_or_new_feasibility_rule(
    catalogue, rec_pressure, expected
):
    a = point(catalogue)
    port = Port(a)
    cmd = c.apply_held(a, port)
    port.values[c.TOP] = (
        251  # An independent target discrepancy does not erase physical measurements.
    )
    report = c.inspect_settled(
        cmd, port, tray=tray(a, lambda attempt: evidence(attempt, rec_pressure))
    )
    assert report.feed_minus_receiving_kpa == expected
    assert report.receiving_reason is None and c.TOP in report.problems


@pytest.mark.parametrize(
    "fields",
    [
        {"stages": 26},
        {"stage_name": "13__Main Tower"},
        {"unit": "bar"},
        {"section": "Other"},
        {"feed": "Other"},
        {"evidence": ""},
    ],
)
def test_unqualified_tray_scope_never_reads_even_equal_value(catalogue, fields):
    a = point(catalogue)
    port = Port(a)
    getter = replace(
        tray(a, lambda _: pytest.fail("unqualified getter called")), **fields
    )
    report = c.inspect_settled(c.apply_held(a, port), port, tray=getter)
    assert (
        report.feed_minus_receiving_kpa is None
        and "qualification" in report.receiving_reason
    )
    assert report.observations[c.FEED_P].value == 278


@pytest.mark.parametrize(
    "handle,value",
    [
        (c.COUNT, 28),
        (c.ATTACHED, ("Other",)),
        (c.FEED_STAGES, ("13__Main Tower",)),
        (c.HEATER_PRODUCT, "Other"),
        (c.HOLD, False),
        (c.SOLVING, True),
        (c.COLUMN_SOLVING, True),
        (c.CONVERGED, False),
    ],
)
def test_lost_actual_attachment_or_unsettled_case_retains_raw_fields(
    catalogue, handle, value
):
    a = point(catalogue)
    port = Port(a)
    cmd = c.apply_held(a, port)
    port.overrides["settled", handle] = c.Reading(
        a, "settled", handle, value, "stand-in"
    )
    report = c.inspect_settled(
        cmd, port, tray=tray(a, lambda _: pytest.fail("uncorroborated getter called"))
    )
    assert report.feed_minus_receiving_kpa is None
    assert report.observations[c.FEED_P].value == 278
    if handle in (c.HOLD, c.SOLVING, c.COLUMN_SOLVING, c.CONVERGED):
        assert set(report.residuals.values()) == {None}
        assert report.observed_quench_fraction is None


@pytest.mark.parametrize(
    "bad",
    [
        "sentinel",
        "no record",
        "unknown",
        "wrong unit",
        "held",
        "same x, old opening",
        "no source",
        "other tray",
    ],
)
def test_receiving_measurement_needs_current_known_named_pressure(catalogue, bad):
    a, prior = point(catalogue), point(catalogue)
    port = Port(a)

    def read(_):
        if bad == "no record":
            return None
        r = evidence(a, 265)
        if bad == "sentinel":
            return replace(r, value=-32767)
        if bad == "unknown":
            return replace(r, missing="IsKnown was false")
        if bad == "held":
            return replace(r, phase="held")
        if bad == "same x, old opening":
            return replace(r, attempt=prior)
        if bad == "no source":
            return replace(r, source=" ")
        if bad == "other tray":
            return replace(
                r, handle=replace(r.handle, subject=c.SECTION + "/11__Main Tower")
            )
        return replace(r, handle=replace(r.handle, unit="bar"))

    report = c.inspect_settled(c.apply_held(a, port), port, tray=tray(a, read))
    assert report.feed_minus_receiving_kpa is None and report.receiving_reason
    assert report.observations[c.FEED_P].value == 278


def test_retry_rung_cannot_reuse_matching_reads_or_commands(catalogue):
    first, cold = point(catalogue), point(catalogue)
    assert first is not cold and first.x == cold.x
    port = Port(cold)
    with pytest.raises(c.StudyControlError, match="another case"):
        c.apply_held(first, port)
    old_command = c.apply_held(first, Port(first))
    with pytest.raises(c.StudyControlError, match="current case"):
        c.inspect_settled(old_command, port)
    assert not port.events
    old_inlet = port.read(first, "held", c.INLET)
    port.overrides["held", c.INLET] = old_inlet
    with pytest.raises(c.StudyControlError, match="stale"):
        c.apply_held(cold, port)
    with pytest.raises(c.StudyControlError, match="stale"):
        c.Command(cold, old_inlet)
    del port.overrides["held", c.INLET]
    cmd = c.apply_held(cold, port)
    port.overrides["settled", c.FEED_P] = port.read(first, "settled", c.FEED_P)
    result = c.inspect_settled(cmd, port, tray=tray(cold, lambda a: evidence(a, 265)))
    assert (
        result.feed_minus_receiving_kpa is None and "stale" in result.problems[c.FEED_P]
    )


def test_missing_goals_and_swapped_branches_preserve_the_other_independent_reads(
    catalogue,
):
    a = point(catalogue)
    port = Port(a)
    cmd = c.apply_held(a, port)
    port.values[c.PRODUCTS] = tuple(reversed(c.BRANCHES))
    port.values[c.ACTIVE] = c.SPECS[:2]
    port.overrides["settled", c.COND_GOAL] = c.Reading(
        a, "settled", c.COND_GOAL, None, "stand-in", "goal unavailable"
    )
    report = c.inspect_settled(cmd, port)
    assert c.SPLITS in report.problems and report.observed_quench_fraction is None
    assert report.observations[c.FLOWS[1]].value > 0
    assert report.problems[c.COND_GOAL] == "goal unavailable"
    assert report.residuals[c.COND_GOAL] is None and report.residuals[c.PURITY] is None
    assert (
        report.residuals[c.COND_T] is None and report.observations[c.COND_T].value == 80
    )
    assert report.observations[c.COND_P].value == 250


def test_zero_or_missing_branch_flow_does_not_supply_a_fraction(catalogue):
    a = point(catalogue)
    port = Port(a)
    cmd = c.apply_held(a, port)
    port.values[c.FLOWS[0]] = port.values[c.FLOWS[1]] = 0
    assert c.inspect_settled(cmd, port).observed_quench_fraction is None
    port.values[c.FLOWS[1]] = math.nan
    report = c.inspect_settled(cmd, port)
    assert c.FLOWS[1] in report.problems and report.quench_fraction_residual is None


def test_correct_tee_names_alone_cannot_verify_the_split(catalogue):
    a = point(catalogue, q=c.DOMAIN["quench"][0])
    port = Port(a)
    cmd = c.apply_held(a, port)
    port.values[c.SPLITS] = tuple(reversed(port.tee.SplitsValue))
    report = c.inspect_settled(cmd, port)
    assert report.attempt is a and c.SPLITS in report.problems
    assert report.observations[c.SPLITS].value == (a.x["quench"], 1 - a.x["quench"])
    assert report.observed_quench_fraction == pytest.approx(a.x["quench"])


def test_loss_of_measured_separator_input_preserves_named_outlet_readings(catalogue):
    a = point(catalogue)
    port = Port(a)
    cmd = c.apply_held(a, port)
    port.overrides["settled", c.INLET] = c.Reading(
        a, "settled", replace(c.INLET, unit="bar"), 23.9, "raw pressure"
    )
    port.values[c.SEPARATOR_FEEDS] = ("Other liquid",)
    report = c.inspect_settled(cmd, port)
    assert c.INLET in report.problems and c.SEPARATOR_FEEDS in report.problems
    assert report.inlet_minus_drop_minus_target_kpa is None
    assert (
        report.residuals[c.DROP] is None
        and report.observations[c.OUTLETS[0]].value == 280
    )
    assert report.observations[c.INLET].handle.unit == "bar"


def test_ordinary_write_failure_propagates_without_corrective_solve_or_later_writes(
    catalogue,
):
    class FailedPort(Port):
        def write_derived(self, attempt, handle, value):
            super().write_derived(attempt, handle, value)
            if handle == c.COND_GOAL:
                raise TimeoutError("stand-in deadline")

    a = point(catalogue)
    port = FailedPort(a)
    with pytest.raises(TimeoutError, match="stand-in deadline"):
        c.apply_held(a, port)
    assert port.events[-1][:2] == ("derived", c.COND_GOAL)
    assert not any(e[:2] == ("derived", c.DROP) for e in port.events)


@pytest.mark.parametrize(
    "target,wrong,affected",
    [
        (c.PURITY_DRAW, "Column Bottoms", (c.PURITY,)),
        (c.PURITY_COMPONENTS, ("Toluene", "Benzene"), (c.PURITY,)),
        (c.RECOVERY_DRAW, "Benzene", (c.RECOVERY,)),
        (c.RECOVERY_COMPONENTS, ("Methane",), (c.RECOVERY,)),
        (c.COND_STAGE, "Reboiler", (c.COND_GOAL, c.COND_T)),
    ],
)
def test_named_active_specs_with_right_values_still_need_their_actual_targets(
    catalogue, target, wrong, affected
):
    a = point(catalogue)
    port = Port(a)
    port.overrides["held", target] = c.Reading(a, "held", target, wrong, "bad target")
    with pytest.raises(c.StudyControlError, match="unexpected held reading"):
        c.apply_held(a, port)
    assert all(e[0] == "read" for e in port.events)

    port.overrides.clear()
    command = c.apply_held(a, port)
    port.values[target] = wrong
    report = c.inspect_settled(command, port)
    assert target in report.problems and report.observations[target].value == wrong
    assert all(report.residuals[h] is None for h in affected)
    for h in (c.PURITY, c.RECOVERY, c.COND_GOAL, c.COND_T):
        assert report.observations[h].value == port.values[h]
        if h not in affected:
            assert report.residuals[h] == 0


@pytest.mark.parametrize("mode", ["unknown", "stale", "wrong unit"])
def test_measured_tray_can_survive_an_unusable_feed_pressure(catalogue, mode):
    a = point(catalogue)
    port = Port(a)
    command = c.apply_held(a, port)
    feed = c.Reading(a, "settled", c.FEED_P, 278, "independent raw feed")
    if mode == "stale":
        feed = replace(feed, attempt=point(catalogue))
    elif mode == "wrong unit":
        feed = replace(feed, handle=replace(c.FEED_P, unit="bar"), value=2.78)
    else:
        feed = replace(feed, missing="feed IsKnown was false")
    port.overrides["settled", c.FEED_P] = feed
    tray_read = evidence(a, 265)
    report = c.inspect_settled(command, port, tray=tray(a, lambda _: tray_read))
    assert report.observations[c.FEED_P] == feed and c.FEED_P in report.problems
    assert report.observations[tray_read.handle] == tray_read
    assert report.receiving_kpa == 265 and report.receiving_reason is None
    assert tray_read.handle not in report.problems
    assert report.feed_minus_receiving_kpa is None
    assert (
        report.gap_reason == "feed pressure unavailable: " + report.problems[c.FEED_P]
    )
