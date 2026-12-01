"""Tests of the constraint catalogue (A8a; ``sketch2sim.optim.constraints``).

Every read is fake: a dict stands for the HYSYS case (the fake backend), and the
module never calls HYSYS. Where a value is a HYSYS read, it comes from the snapshot of
probe 11's oracle (``tools/hysys_probes/results/probe11_cs4_oracle.json``,
``snapshot.streams``), the converged cs4 case at the old basis.

The entries are those of MANIFEST_SCHEMAS.md section 3, with shortened notes. They
carry the renderings Haochen approved on 2026-11-27, so ``condenser_utility`` gains
``"side": "above"``. The entries marked illustrative are test fixtures, not entries
of any case.
"""

from __future__ import annotations

import copy
import json
import math
import pickle
from typing import Any, get_args

import pytest
from pydantic import ValidationError

from sketch2sim.optim.constraints import (
    CONSTRAINT_FIELDS,
    CONSTRAINT_TYPES,
    SCALE_RULE_REL_TOL,
    Constraint,
    ConstraintError,
    DutySignConstraint,
    LowerLimitConstraint,
    PurityMinConstraint,
    RatioLimitConstraint,
    RatioTerm,
    Read,
    TemperatureApproachConstraint,
    UpperLimitConstraint,
    difference_unit,
    is_met,
    parse_constraint,
    read_value,
)

# -- reads of probe 11's oracle (snapshot.streams; kgmole/h and C) ------------------

HEATED_FEED_FLOWS = {
    "Toluene": 144.19084781982937,
    "Hydrogen": 735.063641451957,
    "Methane": 318.5292108902805,
    "Benzene": 7.682795976800263,
}
HEATED_FEED_T_C = 600.0
BENZENE_PRODUCT_T_C = 79.99994580298085

DT_MIN_FROM = "design_basis.utilities.dT_min (workbook:sizing.dT_min_C)"

# -- the entries of MANIFEST_SCHEMAS.md section 3 -----------------------------------

REACTOR_BED1_T_MAX: dict[str, Any] = {
    "id": "reactor_bed1_T_max",
    "kind": "outcome",
    "type": "upper_limit",
    "class": "measurable",
    "read": {
        "object": "stream",
        "name": "…",
        "member": "Temperature",
        "unit": "C",
        "note": "the product of R-101 Bed 1; its name is fixed when probe 14 "
        "builds the beds",
    },
    "limit": {
        "value": 655,
        "unit": "C",
        "note": "decision 15 (1): 655 C at the exit of each bed",
    },
    "source": "operating_windows (hard; lit:Turton et al., 4th edition, Problem 13.11)",
    "slack_scale": {"value": 10, "unit": "K", "from": DT_MIN_FROM},
}

REACTOR_BED2_T_MAX: dict[str, Any] = {
    "id": "reactor_bed2_T_max",
    "kind": "outcome",
    "type": "upper_limit",
    "class": "measurable",
    "read": {
        "object": "stream",
        "name": "Reactor Effluent",
        "member": "Temperature",
        "unit": "C",
        "note": "the product of R-101 Bed 2",
    },
    "limit": {"value": 655, "unit": "C", "note": "as at bed 1 (decision 15 (1))"},
    "source": "operating_windows (hard; lit:Turton et al., 4th edition, Problem 13.11)",
    "slack_scale": {"value": 10, "unit": "K", "from": DT_MIN_FROM},
}

H2_RATIO: dict[str, Any] = {
    "id": "h2_ratio",
    "kind": "outcome",
    "type": "ratio_limit",
    "class": "measurable",
    "read": {
        "numerator": {
            "object": "stream",
            "name": "Heated Feed",
            "member": "ComponentMolarFlowValue",
            "components": ["Hydrogen"],
        },
        "denominator": {
            "object": "stream",
            "name": "Heated Feed",
            "member": "ComponentMolarFlowValue",
            "components": ["Toluene", "Benzene"],
        },
        "unit": "mol/mol",
        "note": "H2 / aromatics at the reactor inlet",
    },
    "limit": {"min": 5, "unit": "mol/mol"},
    "source": "operating_windows (hard)",
    "slack_scale": {"value": 5, "unit": "mol/mol", "from": "the limit itself"},
}

CONDENSER_UTILITY: dict[str, Any] = {
    "id": "condenser_utility",
    "kind": "outcome",
    "type": "temperature_approach",
    "class": "measurable",
    "read": {
        "object": "stream",
        "name": "Benzene Product",
        "member": "Temperature",
        "unit": "C",
        "note": "the column-internal copy of the liquid distillate",
    },
    "limit": {
        "supply_T": {
            "value": 30,
            "unit": "C",
            "from": "design_basis.utilities.cooling_water.supply_T "
            "(workbook:utilities.Cooling Water)",
        },
        "dT_min": {"value": 10, "unit": "K", "from": DT_MIN_FROM},
        "side": "above",
    },
    "source": "plausibility rule",
    "slack_scale": {"value": 10, "unit": "K", "from": DT_MIN_FROM},
}

PURITY_MIN_CS5: dict[str, Any] = {
    "id": "purity_min",
    "kind": "outcome",
    "type": "purity_min",
    "class": "measurable",
    "read": {
        "object": "stream",
        "name": "Absorbed product from absorber",
        "member": "ComponentMolarFractionValue",
        "components": ["Formaldehyde"],
        "unit": "mol fraction",
    },
    "limit": {
        "value": 0.2606,
        "unit": "mol fraction",
        "note": "cs5: the 37 wt% formalin grade, methanol-free, as a mole fraction",
    },
    "source": "design_basis.product.purity_min (workbook:run.purity_min)",
    "slack_scale": {"value": 0.7394, "unit": "mol fraction", "from": "1 - purity_min"},
}

# -- illustrative entries (no example in the schemas) -------------------------------

# A lower limit at the probe-11 reactor inlet temperature (600 C). The scale follows
# the schemas' rule for a temperature limit, dT_min.
HEATED_FEED_T_MIN: dict[str, Any] = {
    "type": "lower_limit",
    "read": {
        "object": "stream",
        "name": "Heated Feed",
        "member": "Temperature",
        "unit": "C",
    },
    "limit": {"value": 600, "unit": "C"},
    "source": "illustrative (test only)",
    "slack_scale": {"value": 10, "unit": "K", "from": DT_MIN_FROM},
}

# The max side of a ratio limit: H2 / aromatics at most 6 (illustrative).
H2_RATIO_MAX: dict[str, Any] = {
    "type": "ratio_limit",
    "read": copy.deepcopy(H2_RATIO["read"]),
    "limit": {"max": 6, "unit": "mol/mol"},
    "source": "illustrative (test only)",
    "slack_scale": {"value": 6, "unit": "mol/mol", "from": "the limit itself"},
}

# The steam side of an approach: a reboiler below LP steam, 160 C (the template's LP
# Steam row, supply_T_C; Turton Table 8.3, restated). The stream name is illustrative.
REBOILER_UTILITY: dict[str, Any] = {
    "type": "temperature_approach",
    "read": {
        "object": "stream",
        "name": "Toluene Bottoms",
        "member": "Temperature",
        "unit": "C",
    },
    "limit": {
        "supply_T": {
            "value": 160,
            "unit": "C",
            "from": "workbook:utilities.LP Steam (supply_T_C)",
        },
        "dT_min": {"value": 10, "unit": "K", "from": DT_MIN_FROM},
        "side": "below",
    },
    "source": "illustrative (test only)",
    "slack_scale": {"value": 10, "unit": "K", "from": DT_MIN_FROM},
}

# The duty of H-101's energy stream, as in schemas section 6, where the gate record
# shows 8400 kW. The name and the object word are illustrative: they are D0's. The
# scale is the base-case magnitude, an input.
H101_DUTY_SIGN: dict[str, Any] = {
    "type": "duty_sign",
    "read": {
        "object": "stream",
        "name": "H-101 Duty",
        "member": "HeatFlow",
        "unit": "kW",
    },
    "limit": {"value": 0, "unit": "kW", "sign": "positive"},
    "source": "illustrative (test only)",
    "slack_scale": {"value": 8400, "unit": "kW", "from": "base case (illustrative)"},
}

SCHEMA_EXAMPLES = {
    "reactor_bed1_T_max": (REACTOR_BED1_T_MAX, UpperLimitConstraint),
    "reactor_bed2_T_max": (REACTOR_BED2_T_MAX, UpperLimitConstraint),
    "h2_ratio": (H2_RATIO, RatioLimitConstraint),
    "condenser_utility": (CONDENSER_UTILITY, TemperatureApproachConstraint),
    "purity_min": (PURITY_MIN_CS5, PurityMinConstraint),
}

ALL_ENTRIES = {
    **{key: entry for key, (entry, _) in SCHEMA_EXAMPLES.items()},
    "heated_feed_T_min": HEATED_FEED_T_MIN,
    "h2_ratio_max": H2_RATIO_MAX,
    "reboiler_utility": REBOILER_UTILITY,
    "h101_duty_sign": H101_DUTY_SIGN,
}


# -- helpers --------------------------------------------------------------------------


class FakeCase:
    """The fake backend: values by (name, member), with a log of what was read."""

    def __init__(self, values: dict[tuple[str, str], Any]):
        self.values = values
        self.asked: list[Read | RatioTerm] = []

    def __call__(self, handle: Read | RatioTerm) -> Any:
        self.asked.append(handle)
        return self.values[(handle.name, handle.member)]


def catalogue_fields(entry: dict[str, Any]) -> dict[str, Any]:
    """The five fields the catalogue owns; the variables part keeps the others."""
    return {key: entry[key] for key in CONSTRAINT_FIELDS if key in entry}


def parse(entry: dict[str, Any]) -> Constraint:
    return parse_constraint(catalogue_fields(entry))


def edited(entry: dict[str, Any], path: tuple[str, ...], value: Any) -> dict:
    """A deep copy of the entry's catalogue fields, with one slot set."""
    out = copy.deepcopy(catalogue_fields(entry))
    node = out
    for key in path[:-1]:
        node = node[key]
    node[path[-1]] = value
    return out


def without(entry: dict[str, Any], path: tuple[str, ...]) -> dict:
    """A deep copy of the entry's catalogue fields, with one slot removed."""
    out = copy.deepcopy(catalogue_fields(entry))
    node = out
    for key in path[:-1]:
        node = node[key]
    del node[path[-1]]
    return out


def refused(data: Any) -> tuple[str, ...]:
    with pytest.raises(ConstraintError) as caught:
        parse_constraint(data)
    return caught.value.problems


def ratio_case(entry: dict[str, Any], flows: Any) -> FakeCase:
    stream = entry["read"]["numerator"]["name"]
    return FakeCase({(stream, "ComponentMolarFlowValue"): flows})


def temperature_case(entry: dict[str, Any], value: Any) -> FakeCase:
    return FakeCase({(entry["read"]["name"], entry["read"]["member"]): value})


# -- the catalogue ---------------------------------------------------------------------


def test_the_catalogue_is_closed_with_the_six_types_of_a8a():
    assert CONSTRAINT_TYPES == (
        "upper_limit",
        "lower_limit",
        "ratio_limit",
        "temperature_approach",
        "duty_sign",
        "purity_min",
    )
    tags = tuple(
        get_args(model.model_fields["type"].annotation)[0]
        for model in get_args(Constraint)
    )
    assert tags == CONSTRAINT_TYPES
    assert CONSTRAINT_FIELDS == ("type", "read", "limit", "source", "slack_scale")


@pytest.mark.parametrize("entry_id", SCHEMA_EXAMPLES)
def test_the_schema_examples_validate_and_round_trip(entry_id):
    entry, model = SCHEMA_EXAMPLES[entry_id]
    constraint = parse(entry)
    assert type(constraint) is model
    assert constraint.as_entry() == catalogue_fields(entry)


def test_an_entry_s_own_fields_belong_to_the_variables_part():
    problems = refused(REACTOR_BED1_T_MAX)
    assert sorted(problems) == [
        "upper_limit: class: Extra inputs are not permitted",
        "upper_limit: id: Extra inputs are not permitted",
        "upper_limit: kind: Extra inputs are not permitted",
    ]


def test_entries_are_immutable():
    constraint = parse(H2_RATIO)
    with pytest.raises(ValidationError):
        constraint.source = "another source"
    with pytest.raises(ValidationError):
        constraint.read.numerator.name = "Quench Gas"
    with pytest.raises(ValidationError):
        constraint.limit.min = 4.0
    with pytest.raises(ValidationError):
        constraint.slack_scale.value = 4.0
    approach = parse(CONDENSER_UTILITY)
    with pytest.raises(ValidationError):
        approach.limit.dT_min.value = 5.0


@pytest.mark.parametrize("entry_id", ALL_ENTRIES)
def test_every_entry_round_trips_through_json(entry_id):
    constraint = parse(ALL_ENTRIES[entry_id])
    text = json.dumps(constraint.as_entry())
    assert parse_constraint(json.loads(text)) == constraint
    assert '"from"' in text


def test_difference_unit_and_the_boundary_of_a_met_constraint():
    assert difference_unit("C") == "K"
    assert difference_unit("K") == "K"
    assert difference_unit("kW") == "kW"
    assert difference_unit("mol/mol") == "mol/mol"
    assert is_met(0.0)
    assert is_met(1e-12)
    assert not is_met(-1e-12)


# -- upper_limit and lower_limit ------------------------------------------------------


@pytest.mark.parametrize("entry", [REACTOR_BED1_T_MAX, REACTOR_BED2_T_MAX])
@pytest.mark.parametrize(
    ("exit_T_C", "signed"),
    [(645.0, 10.0), (650.0, 5.0), (660.0, -5.0), (700.0, -45.0)],
)
def test_upper_limit_on_the_exit_of_each_bed(entry, exit_T_C, signed):
    constraint = parse(entry)
    case = temperature_case(entry, exit_T_C)
    assert constraint.signed_slack(case) == pytest.approx(signed)
    assert constraint.scaled_slack(case) == pytest.approx(signed / 10)
    assert is_met(constraint.signed_slack(case)) is (signed >= 0)
    assert constraint.slack_unit == "K"


@pytest.mark.parametrize("entry", [REACTOR_BED1_T_MAX, REACTOR_BED2_T_MAX])
def test_upper_limit_at_its_boundary_is_met(entry):
    # By the design rule of decision 15 (1), each bed is sized so that its exit
    # reaches 655 C, so the base case lies on this boundary.
    constraint = parse(entry)
    case = temperature_case(entry, 655.0)
    assert constraint.signed_slack(case) == 0.0
    assert is_met(constraint.signed_slack(case))


@pytest.mark.parametrize(
    ("inlet_T_C", "signed"),
    [(HEATED_FEED_T_C, 0.0), (610.0, 10.0), (590.0, -10.0)],
)
def test_lower_limit(inlet_T_C, signed):
    constraint = parse(HEATED_FEED_T_MIN)
    assert type(constraint) is LowerLimitConstraint
    case = temperature_case(HEATED_FEED_T_MIN, inlet_T_C)
    assert constraint.signed_slack(case) == signed
    assert constraint.scaled_slack(case) == signed / 10
    assert is_met(constraint.signed_slack(case)) is (signed >= 0)


# -- ratio_limit -----------------------------------------------------------------------


def test_ratio_min_on_the_probe_11_oracle_is_violated():
    # Schemas section 3: the M1 oracle (probe 11) gives 4.840 on Heated Feed,
    # against the hard minimum of 5.
    constraint = parse(H2_RATIO)
    case = ratio_case(H2_RATIO, HEATED_FEED_FLOWS)
    ratio = constraint.ratio(case)
    assert round(ratio, 3) == 4.840
    expected = HEATED_FEED_FLOWS["Hydrogen"] / (
        HEATED_FEED_FLOWS["Toluene"] + HEATED_FEED_FLOWS["Benzene"]
    )
    assert ratio == pytest.approx(expected, rel=1e-15)
    signed = constraint.signed_slack(case)
    assert signed == pytest.approx(expected - 5)
    assert round(signed, 3) == -0.160
    assert constraint.scaled_slack(case) == pytest.approx((expected - 5) / 5)
    assert not is_met(signed)


def test_ratio_reads_the_numerator_then_the_denominator_and_sums_their_components():
    constraint = parse(H2_RATIO)
    case = ratio_case(H2_RATIO, HEATED_FEED_FLOWS)
    constraint.signed_slack(case)
    assert case.asked == list(constraint.reads())
    numerator, denominator = constraint.reads()
    assert numerator.components == ("Hydrogen",)
    assert denominator.components == ("Toluene", "Benzene")


@pytest.mark.parametrize(
    ("flows", "signed"),
    [
        # 5.6 against 5 gives the 0.6 of the gate record's example (schemas section 6)
        ({"Hydrogen": 56.0, "Toluene": 9.0, "Benzene": 1.0}, 0.6),
        ({"Hydrogen": 50.0, "Toluene": 9.0, "Benzene": 1.0}, 0.0),
        ({"Hydrogen": 40.0, "Toluene": 9.0, "Benzene": 1.0}, -1.0),
    ],
)
def test_ratio_min(flows, signed):
    constraint = parse(H2_RATIO)
    case = ratio_case(H2_RATIO, flows)
    assert constraint.signed_slack(case) == pytest.approx(signed)
    assert constraint.scaled_slack(case) == pytest.approx(signed / 5)
    assert is_met(constraint.signed_slack(case)) is (signed >= 0)


def test_ratio_min_at_its_boundary_is_met():
    constraint = parse(H2_RATIO)
    case = ratio_case(H2_RATIO, {"Hydrogen": 50.0, "Toluene": 9.0, "Benzene": 1.0})
    assert constraint.signed_slack(case) == 0.0
    assert is_met(constraint.signed_slack(case))


@pytest.mark.parametrize(
    ("flows", "signed"),
    [
        ({"Hydrogen": 60.0, "Toluene": 9.0, "Benzene": 1.0}, 0.0),
        ({"Hydrogen": 70.0, "Toluene": 9.0, "Benzene": 1.0}, -1.0),
        ({"Hydrogen": 45.0, "Toluene": 9.0, "Benzene": 1.0}, 1.5),
    ],
)
def test_ratio_max(flows, signed):
    constraint = parse(H2_RATIO_MAX)
    case = ratio_case(H2_RATIO_MAX, flows)
    assert constraint.signed_slack(case) == signed
    assert constraint.scaled_slack(case) == signed / 6
    assert is_met(constraint.signed_slack(case)) is (signed >= 0)


def test_ratio_max_on_the_probe_11_oracle_is_met():
    constraint = parse(H2_RATIO_MAX)
    case = ratio_case(H2_RATIO_MAX, HEATED_FEED_FLOWS)
    assert constraint.signed_slack(case) == pytest.approx(6 - constraint.ratio(case))
    assert round(constraint.signed_slack(case), 3) == 1.160


# -- temperature_approach --------------------------------------------------------------


def test_condenser_utility_on_the_probe_11_oracle():
    # Schemas section 3: at the 80 C condenser specification the slack is
    # 80 - 30 - 10 = 40 K; the oracle's distillate reads 79.99995 C.
    constraint = parse(CONDENSER_UTILITY)
    case = temperature_case(CONDENSER_UTILITY, BENZENE_PRODUCT_T_C)
    signed = constraint.signed_slack(case)
    assert signed == pytest.approx(BENZENE_PRODUCT_T_C - 30 - 10)
    assert signed == pytest.approx(40.0, abs=1e-4)
    assert constraint.scaled_slack(case) == pytest.approx(4.0, abs=1e-5)
    assert constraint.slack_unit == "K"


@pytest.mark.parametrize(
    ("condenser_T_C", "signed"),
    [(80.0, 40.0), (40.0, 0.0), (35.0, -5.0)],
)
def test_condenser_utility(condenser_T_C, signed):
    constraint = parse(CONDENSER_UTILITY)
    case = temperature_case(CONDENSER_UTILITY, condenser_T_C)
    assert constraint.signed_slack(case) == signed
    assert constraint.scaled_slack(case) == signed / 10
    assert is_met(constraint.signed_slack(case)) is (signed >= 0)


@pytest.mark.parametrize(
    ("reboiler_T_C", "signed"),
    [(140.0, 10.0), (150.0, 0.0), (155.0, -5.0)],
)
def test_temperature_approach_below_a_hot_utility(reboiler_T_C, signed):
    constraint = parse(REBOILER_UTILITY)
    case = temperature_case(REBOILER_UTILITY, reboiler_T_C)
    assert constraint.signed_slack(case) == signed
    assert constraint.scaled_slack(case) == signed / 10
    assert is_met(constraint.signed_slack(case)) is (signed >= 0)


# -- duty_sign ---------------------------------------------------------------------------


@pytest.mark.parametrize(
    ("duty_kW", "signed"),
    [(8400.0, 8400.0), (0.0, 0.0), (-840.0, -840.0)],
)
def test_duty_sign_positive(duty_kW, signed):
    constraint = parse(H101_DUTY_SIGN)
    assert type(constraint) is DutySignConstraint
    case = temperature_case(H101_DUTY_SIGN, duty_kW)
    assert constraint.signed_slack(case) == signed
    assert constraint.scaled_slack(case) == signed / 8400
    assert is_met(constraint.signed_slack(case)) is (signed >= 0)


@pytest.mark.parametrize(
    ("duty_kW", "signed"),
    [(-50.0, 50.0), (0.0, 0.0), (50.0, -50.0)],
)
def test_duty_sign_negative(duty_kW, signed):
    entry = edited(H101_DUTY_SIGN, ("limit", "sign"), "negative")
    constraint = parse_constraint(entry)
    case = temperature_case(entry, duty_kW)
    assert constraint.signed_slack(case) == signed
    assert constraint.scaled_slack(case) == signed / 8400
    assert is_met(constraint.signed_slack(case)) is (signed >= 0)


def test_duty_sign_takes_its_scale_as_an_input():
    # The base-case magnitude is put in by whoever writes the entry; the module
    # reads no base case. 9100 kW is E-102's duty in the gate record's example.
    at_8400 = parse(H101_DUTY_SIGN)
    at_9100 = parse_constraint(edited(H101_DUTY_SIGN, ("slack_scale", "value"), 9100))
    case = temperature_case(H101_DUTY_SIGN, 4550.0)
    assert at_8400.signed_slack(case) == at_9100.signed_slack(case) == 4550.0
    assert at_8400.scaled_slack(case) == 4550.0 / 8400
    assert at_9100.scaled_slack(case) == 0.5


# -- purity_min --------------------------------------------------------------------------


def purity_min_entry(
    settings: dict[str, Any], stream: str, component: str
) -> dict[str, Any]:
    """A purity_min entry filled from settings_resolved, as C3 would fill it."""
    purity_min = settings["run"]["purity_min"]
    unit = purity_min["unit"]
    return {
        "type": "purity_min",
        "read": {
            "object": "stream",
            "name": stream,
            "member": "ComponentMolarFractionValue",
            "components": [component],
            "unit": unit,
        },
        "limit": {"value": purity_min["value"], "unit": unit},
        "source": f"design_basis.product.purity_min ({purity_min['provenance']})",
        "slack_scale": {
            "value": 1 - purity_min["value"],
            "unit": unit,
            "from": "1 - purity_min",
        },
    }


def condenser_entry_from_settings(settings: dict[str, Any]) -> dict[str, Any]:
    """condenser_utility filled from settings_resolved, as C3 would fill it."""
    cooling_water = settings["utilities"]["Cooling Water"]
    dt_min = settings["sizing"]["dT_min_C"]
    dt_min_from = f"design_basis.utilities.dT_min ({dt_min['provenance']})"
    entry = copy.deepcopy(catalogue_fields(CONDENSER_UTILITY))
    entry["limit"]["supply_T"] = {
        "value": cooling_water["supply_T_C"],
        "unit": "C",
        "from": "design_basis.utilities.cooling_water.supply_T "
        f"({cooling_water['provenance']})",
    }
    entry["limit"]["dT_min"] = {
        "value": dt_min["value"],
        "unit": dt_min["unit"],
        "from": dt_min_from,
    }
    entry["slack_scale"] = {
        "value": dt_min["value"],
        "unit": dt_min["unit"],
        "from": dt_min_from,
    }
    return entry


# The shape of settings_resolved.json (MANIFEST_SCHEMAS.md section 10): C0 stores
# every long-form scalar as value, unit, provenance, source and source_year. The
# value is cs5's limit (schemas section 3).
CS5_SETTINGS: dict[str, Any] = {
    "run": {
        "purity_min": {
            "value": 0.2606,
            "unit": "mol fraction",
            "provenance": "workbook:run.purity_min",
            "source": None,
            "source_year": None,
        }
    }
}


@pytest.mark.parametrize(
    ("fraction", "signed"),
    [(0.27, 0.27 - 0.2606), (0.2606, 0.0), (0.25, 0.25 - 0.2606)],
)
def test_purity_min_on_cs5(fraction, signed):
    constraint = parse(PURITY_MIN_CS5)
    case = FakeCase(
        {
            ("Absorbed product from absorber", "ComponentMolarFractionValue"): {
                "Formaldehyde": fraction,
                "Water": 0.7,
                "Methanol": 0.0,
            }
        }
    )
    assert constraint.signed_slack(case) == pytest.approx(signed)
    assert constraint.scaled_slack(case) == pytest.approx(signed / 0.7394)
    assert is_met(constraint.signed_slack(case)) is (signed >= 0)


@pytest.mark.parametrize("fraction", [0.0, 1.0])
def test_purity_min_accepts_both_mole_fraction_endpoints(fraction):
    constraint = parse(PURITY_MIN_CS5)
    signed = constraint.signed_slack(lambda _: {"Formaldehyde": fraction})
    assert signed == pytest.approx(fraction - 0.2606)


@pytest.mark.parametrize("fraction", [-0.01, 1.2])
def test_purity_min_reports_an_out_of_range_product_fraction(fraction):
    constraint = parse(PURITY_MIN_CS5)
    with pytest.raises(ConstraintError) as exc:
        constraint.signed_slack(lambda _: {"Formaldehyde": fraction})
    diagnostic = str(exc.value)
    assert "Absorbed product from absorber" in diagnostic
    assert "Formaldehyde" in diagnostic
    assert repr(fraction) in diagnostic


def test_purity_min_from_a_settings_shaped_dict():
    entry = purity_min_entry(
        CS5_SETTINGS, "Absorbed product from absorber", "Formaldehyde"
    )
    constraint = parse_constraint(entry)
    assert constraint.slack_scale.value == pytest.approx(1 - 0.2606)
    assert (
        constraint.source == "design_basis.product.purity_min (workbook:run.purity_min)"
    )
    assert constraint.as_entry() == entry


def test_purity_min_and_the_condenser_from_the_c0_output_of_the_cs4_workbook(
    cs4_workbook,
):
    # cs4 pins its purity, so it has no purity_min entry (schemas section 3); the
    # entry here only tests the arithmetic on C0's real output. The workbook is
    # the fixture's copy of the template, read only.
    from sketch2sim.optim.settings import load_settings

    settings = load_settings(cs4_workbook).data
    assert settings["run"]["purity_min"]["value"] == 0.995
    assert settings["sizing"]["dT_min_C"]["value"] == 10
    assert settings["sizing"]["dT_min_C"]["unit"] == "K"

    purity = parse_constraint(purity_min_entry(settings, "Benzene Product", "Benzene"))
    assert purity.slack_scale.value == pytest.approx(0.005)
    case = FakeCase(
        {("Benzene Product", "ComponentMolarFractionValue"): {"Benzene": 0.9965}}
    )
    assert purity.signed_slack(case) == pytest.approx(0.0015)
    assert purity.scaled_slack(case) == pytest.approx(0.3)
    at_limit = FakeCase(
        {("Benzene Product", "ComponentMolarFractionValue"): {"Benzene": 0.995}}
    )
    assert purity.signed_slack(at_limit) == 0.0
    assert is_met(purity.signed_slack(at_limit))

    condenser = parse_constraint(condenser_entry_from_settings(settings))
    case = temperature_case(CONDENSER_UTILITY, BENZENE_PRODUCT_T_C)
    assert condenser.signed_slack(case) == pytest.approx(40.0, abs=1e-4)


# -- the flow of a completion outlet (W16.1) ---------------------------------------------

# The rule Haochen approved on 2026-11-27: an upper_limit on the outlet's MolarFlow in
# kgmole/h. Its limit and its scale are both tau = r x the base-case flow of the
# vessel's drawn outlet, r = 1e-6. The variables part writes the entry; here it is
# written as that code will write it. The source wording is illustrative.
OUTLET_REL_TOL = 1e-6

# The drawn outlets' flows: V-101's Drum Liquid (probe 11's oracle, and part 1 of
# probe 14) and cs5's Product from reactor (probe 12, drawn_streams).
V101_DRUM_LIQUID_KGMOLE_H = 144.09946579485106
CS5_REACTOR_PRODUCT_KGMOLE_H = 229.11620999999997


def outlet_entry(outlet: str, drawn_outlet_flow: float) -> dict[str, Any]:
    tau = OUTLET_REL_TOL * drawn_outlet_flow
    return {
        "type": "upper_limit",
        "read": {
            "object": "stream",
            "name": outlet,
            "member": "MolarFlow",
            "unit": "kgmole/h",
        },
        "limit": {"value": tau, "unit": "kgmole/h"},
        "source": "W16.1 (completion outlet, no flow): 1e-6 x the base-case flow of "
        "the vessel's drawn outlet",
        "slack_scale": {"value": tau, "unit": "kgmole/h", "from": "the limit itself"},
    }


OUTLETS = {
    "V-101 Vent": V101_DRUM_LIQUID_KGMOLE_H,
    "Liquid from reactor": CS5_REACTOR_PRODUCT_KGMOLE_H,
}


def test_the_outlet_slack_is_an_upper_limit_on_the_outlet_flow():
    v101 = parse_constraint(outlet_entry("V-101 Vent", V101_DRUM_LIQUID_KGMOLE_H))
    assert type(v101) is UpperLimitConstraint
    assert v101.limit.value == pytest.approx(1.441e-4, rel=1e-3)
    assert v101.slack_unit == "kgmole/h"
    cs5 = parse_constraint(
        outlet_entry("Liquid from reactor", CS5_REACTOR_PRODUCT_KGMOLE_H)
    )
    assert cs5.limit.value == pytest.approx(2.291e-4, rel=1e-3)


@pytest.mark.parametrize("outlet", OUTLETS)
def test_the_outlet_slack_on_the_measured_zero_flows(outlet):
    # Probe 11 (V-101 Vent) and probe 12 (Liquid from reactor) read 0.0 kgmole/h:
    # the slack is the tolerance itself, and the scaled slack is 1, not 0.
    constraint = parse_constraint(outlet_entry(outlet, OUTLETS[outlet]))
    case = FakeCase({(outlet, "MolarFlow"): 0.0})
    assert constraint.signed_slack(case) == constraint.limit.value
    assert constraint.scaled_slack(case) == 1.0
    assert is_met(constraint.signed_slack(case))


@pytest.mark.parametrize(
    ("flow_in_tolerances", "scaled"),
    [(0.5, 0.5), (1.0, 0.0), (3.0, -2.0), (1000.0, -999.0)],
)
def test_the_outlet_slack_is_one_minus_the_flow_over_its_tolerance(
    flow_in_tolerances, scaled
):
    entry = outlet_entry("V-101 Vent", V101_DRUM_LIQUID_KGMOLE_H)
    constraint = parse_constraint(entry)
    tau = entry["limit"]["value"]
    case = FakeCase({("V-101 Vent", "MolarFlow"): flow_in_tolerances * tau})
    assert constraint.scaled_slack(case) == pytest.approx(scaled)
    assert is_met(constraint.signed_slack(case)) is (scaled >= 0)


def test_an_outlet_tolerance_of_zero_has_no_scale():
    # A zero limit would leave tau, the scale, at zero, which the catalogue refuses:
    # the rule therefore takes a tolerance above zero.
    problems = refused(outlet_entry("V-101 Vent", 0.0))
    assert problems == (
        "upper_limit: slack_scale.value: Input should be greater than 0",
    )


# -- rejections: the type, the slots and the scale ---------------------------------------


@pytest.mark.parametrize(
    "type_id", ["outlet_flow", "no_flow", "Upper_Limit", "", "expr"]
)
def test_an_unknown_type_is_refused(type_id):
    problems = refused(edited(CONDENSER_UTILITY, ("type",), type_id))
    assert problems == (
        f"type: {type_id!r} is not a type of the catalogue "
        f"({', '.join(CONSTRAINT_TYPES)})",
    )


@pytest.mark.parametrize("type_id", [None, "None", True, 3])
def test_a_type_that_is_not_a_type_of_the_catalogue_is_named_as_given(type_id):
    problems = refused(edited(CONDENSER_UTILITY, ("type",), type_id))
    assert problems == (
        f"type: {type_id!r} is not a type of the catalogue "
        f"({', '.join(CONSTRAINT_TYPES)})",
    )


def test_a_missing_type_is_refused():
    problems = refused(without(CONDENSER_UTILITY, ("type",)))
    assert problems == (
        f"type: missing; the catalogue's types are {', '.join(CONSTRAINT_TYPES)}",
    )


@pytest.mark.parametrize("entry_id", ALL_ENTRIES)
@pytest.mark.parametrize("field", ["read", "limit", "source", "slack_scale"])
def test_a_missing_field_is_refused(entry_id, field):
    entry = ALL_ENTRIES[entry_id]
    problems = refused(without(entry, (field,)))
    assert problems == (f"{entry['type']}: {field}: Field required",)


@pytest.mark.parametrize(
    ("entry", "path"),
    [
        (REACTOR_BED1_T_MAX, ("read", "object")),
        (REACTOR_BED1_T_MAX, ("read", "name")),
        (REACTOR_BED1_T_MAX, ("read", "member")),
        (REACTOR_BED1_T_MAX, ("read", "unit")),
        (REACTOR_BED1_T_MAX, ("limit", "value")),
        (REACTOR_BED1_T_MAX, ("limit", "unit")),
        (REACTOR_BED1_T_MAX, ("slack_scale", "value")),
        (REACTOR_BED1_T_MAX, ("slack_scale", "unit")),
        (REACTOR_BED1_T_MAX, ("slack_scale", "from")),
        (HEATED_FEED_T_MIN, ("limit", "value")),
        (H2_RATIO, ("read", "numerator")),
        (H2_RATIO, ("read", "denominator")),
        (H2_RATIO, ("read", "unit")),
        (H2_RATIO, ("read", "numerator", "components")),
        (H2_RATIO, ("read", "denominator", "member")),
        (H2_RATIO, ("limit", "unit")),
        (CONDENSER_UTILITY, ("limit", "supply_T")),
        (CONDENSER_UTILITY, ("limit", "dT_min")),
        (CONDENSER_UTILITY, ("limit", "side")),
        (CONDENSER_UTILITY, ("limit", "supply_T", "from")),
        (CONDENSER_UTILITY, ("limit", "dT_min", "value")),
        (H101_DUTY_SIGN, ("limit", "value")),
        (H101_DUTY_SIGN, ("limit", "sign")),
        (PURITY_MIN_CS5, ("limit", "value")),
    ],
)
def test_a_missing_slot_is_refused(entry, path):
    problems = refused(without(entry, path))
    assert problems == (f"{entry['type']}: {'.'.join(path)}: Field required",)


def test_a_purity_read_without_its_component_is_refused():
    problems = refused(without(PURITY_MIN_CS5, ("read", "components")))
    assert problems == (
        "purity_min: read.components must name exactly one component, the product",
    )


@pytest.mark.parametrize("entry_id", ALL_ENTRIES)
@pytest.mark.parametrize("value", [0, 0.0, -10, -1e-12])
def test_a_slack_scale_that_is_not_above_zero_is_refused(entry_id, value):
    entry = ALL_ENTRIES[entry_id]
    problems = refused(edited(entry, ("slack_scale", "value"), value))
    assert problems == (
        f"{entry['type']}: slack_scale.value: Input should be greater than 0",
    )


@pytest.mark.parametrize("value", [math.inf, math.nan, "10", True, None])
def test_a_slack_scale_that_is_not_a_finite_number_is_refused(value):
    problems = refused(edited(CONDENSER_UTILITY, ("slack_scale", "value"), value))
    assert len(problems) == 1
    assert problems[0].startswith("temperature_approach: slack_scale.value: ")


@pytest.mark.parametrize(
    ("entry", "path"),
    [
        (CONDENSER_UTILITY, ("id",)),
        (CONDENSER_UTILITY, ("note",)),
        (CONDENSER_UTILITY, ("read", "setter")),
        (CONDENSER_UTILITY, ("limit", "return_T")),
        (CONDENSER_UTILITY, ("slack_scale", "note")),
        (REACTOR_BED1_T_MAX, ("limit", "min")),
        (H2_RATIO, ("read", "numerator", "unit")),
        (H101_DUTY_SIGN, ("limit", "direction")),
    ],
)
def test_an_unknown_slot_is_refused(entry, path):
    problems = refused(edited(entry, path, "x"))
    assert problems == (
        f"{entry['type']}: {'.'.join(path)}: Extra inputs are not permitted",
    )


@pytest.mark.parametrize(
    ("entry", "path", "value"),
    [
        (REACTOR_BED1_T_MAX, ("read", "name"), "  "),
        (REACTOR_BED1_T_MAX, ("read", "member"), ""),
        (REACTOR_BED1_T_MAX, ("source",), ""),
        (REACTOR_BED1_T_MAX, ("slack_scale", "from"), " "),
        (CONDENSER_UTILITY, ("limit", "dT_min", "from"), ""),
    ],
)
def test_a_blank_slot_is_refused(entry, path, value):
    problems = refused(edited(entry, path, value))
    assert problems == (f"{entry['type']}: {'.'.join(path)}: must not be blank",)


@pytest.mark.parametrize("data", [[], "condenser_utility", None, 3])
def test_an_entry_that_is_not_an_object_is_refused(data):
    problems = refused(data)
    assert problems == (
        "a constraint must be an object with the fields type, read, limit, source, "
        f"slack_scale, not {type(data).__name__}",
    )


# -- rejections: units and the scale rules of plan section 7.1 ---------------------------


@pytest.mark.parametrize(
    ("entry", "path", "value", "problem"),
    [
        (
            REACTOR_BED1_T_MAX,
            ("limit", "unit"),
            "K",
            "limit.unit 'K' differs from read.unit 'C'",
        ),
        (
            REACTOR_BED1_T_MAX,
            ("slack_scale", "unit"),
            "C",
            "slack_scale.unit 'C' is not the unit of the slack, 'K'",
        ),
        (
            H2_RATIO,
            ("limit", "unit"),
            "kmol/kmol",
            "limit.unit 'kmol/kmol' differs from read.unit 'mol/mol'",
        ),
        (
            CONDENSER_UTILITY,
            ("limit", "supply_T", "unit"),
            "K",
            "limit.supply_T.unit 'K' differs from read.unit 'C'",
        ),
        (
            CONDENSER_UTILITY,
            ("limit", "dT_min", "unit"),
            "C",
            "limit.dT_min.unit 'C' is not the unit of the slack, 'K'",
        ),
        (
            H101_DUTY_SIGN,
            ("limit", "unit"),
            "MW",
            "limit.unit 'MW' differs from read.unit 'kW'",
        ),
        (
            PURITY_MIN_CS5,
            ("slack_scale", "unit"),
            "-",
            "slack_scale.unit '-' is not the unit of the slack, 'mol fraction'",
        ),
    ],
)
def test_units_that_disagree_are_refused(entry, path, value, problem):
    problems = refused(edited(entry, path, value))
    assert problems == (f"{entry['type']}: {problem}",)


@pytest.mark.parametrize(
    ("entry", "path", "value", "problem"),
    [
        (
            H2_RATIO,
            ("slack_scale", "value"),
            4,
            "slack_scale.value 4.0 must equal the ratio limit itself, 5.0 "
            "(plan section 7.1)",
        ),
        (
            H2_RATIO_MAX,
            ("slack_scale", "value"),
            5,
            "slack_scale.value 5.0 must equal the ratio limit itself, 6.0 "
            "(plan section 7.1)",
        ),
        (
            CONDENSER_UTILITY,
            ("slack_scale", "value"),
            12,
            "slack_scale.value 12.0 must equal limit.dT_min.value, 10.0 "
            "(plan section 7.1)",
        ),
        (
            CONDENSER_UTILITY,
            ("limit", "dT_min", "value"),
            12,
            "slack_scale.value 10.0 must equal limit.dT_min.value, 12.0 "
            "(plan section 7.1)",
        ),
        (
            PURITY_MIN_CS5,
            ("slack_scale", "value"),
            0.74,
            "slack_scale.value 0.74 must equal 1 - purity_min = 0.7394 "
            "(plan section 7.1)",
        ),
    ],
)
def test_a_scale_that_differs_from_its_rule_is_refused(entry, path, value, problem):
    problems = refused(edited(entry, path, value))
    assert problems == (f"{entry['type']}: {problem}",)


def test_a_scale_within_float_rounding_of_its_rule_is_accepted():
    # 1 - 0.995 is 0.0050000000000000044 in binary floating point.
    entry = edited(PURITY_MIN_CS5, ("limit", "value"), 0.995)
    entry["slack_scale"]["value"] = 0.005
    assert parse_constraint(entry).slack_scale.value == 0.005


def test_every_problem_across_slots_is_listed_apart():
    entry = edited(CONDENSER_UTILITY, ("slack_scale", "unit"), "C")
    entry["slack_scale"]["value"] = 12
    entry["limit"]["dT_min"]["unit"] = "C"
    problems = refused(entry)
    assert problems == (
        "temperature_approach: slack_scale.unit 'C' is not the unit of the slack, 'K'",
        "temperature_approach: limit.dT_min.unit 'C' is not the unit of the slack, 'K'",
        "temperature_approach: slack_scale.value 12.0 must equal limit.dT_min.value, "
        "10.0 (plan section 7.1)",
    )


def test_problems_across_slots_show_once_the_slots_are_valid():
    # The unit check needs valid slots: with a blank source only the slot shows.
    entry = edited(REACTOR_BED1_T_MAX, ("limit", "unit"), "K")
    entry["source"] = " "
    assert refused(entry) == ("upper_limit: source: must not be blank",)
    entry["source"] = "a source"
    assert refused(entry) == ("upper_limit: limit.unit 'K' differs from read.unit 'C'",)


# -- rejections: what each type requires ---------------------------------------------------


@pytest.mark.parametrize(
    ("limit", "problem"),
    [
        (
            {"min": 5, "max": 6, "unit": "mol/mol"},
            "limit: must hold exactly one of min and max; a window is two entries",
        ),
        (
            {"unit": "mol/mol"},
            "limit: must hold exactly one of min and max; a window is two entries",
        ),
    ],
)
def test_a_ratio_limit_holds_exactly_one_bound(limit, problem):
    problems = refused(edited(H2_RATIO, ("limit",), limit))
    assert problems == (f"ratio_limit: {problem}",)


def test_a_ratio_whose_terms_read_different_members_is_refused():
    entry = edited(
        H2_RATIO, ("read", "denominator", "member"), "ComponentMassFlowValue"
    )
    problems = refused(entry)
    assert problems == (
        "ratio_limit: read: numerator and denominator must read the same member, so "
        "that their units cancel (numerator 'ComponentMolarFlowValue', denominator "
        "'ComponentMassFlowValue')",
    )


@pytest.mark.parametrize(
    ("components", "problem"),
    [
        ([], "must name at least one component"),
        (["Toluene", "Toluene"], "names Toluene more than once"),
        ("Toluene", "must be a list of component names, not str"),
        ({"Toluene", "Benzene"}, "must be a list of component names, not set"),
        ((c for c in ["Toluene"]), "must be a list of component names, not generator"),
        (["Toluene", 3], "Input should be a valid string"),
        # bytes would pass a lax string check: the items are strict
        (["Toluene", b"Benzene"], "Input should be a valid string"),
    ],
)
def test_components_are_a_list_of_distinct_names(components, problem):
    entry = edited(H2_RATIO, ("read", "denominator", "components"), components)
    problems = refused(entry)
    assert len(problems) == 1
    assert problems[0].startswith("ratio_limit: read.denominator.components")
    assert problems[0].endswith(problem)


def test_a_purity_read_names_exactly_one_component():
    entry = edited(PURITY_MIN_CS5, ("read", "components"), ["Formaldehyde", "Water"])
    assert refused(entry) == (
        "purity_min: read.components must name exactly one component, the product",
    )


@pytest.mark.parametrize("value", [0, 1, 1.2, -0.1])
def test_a_purity_min_outside_zero_to_one_is_refused(value):
    entry = edited(PURITY_MIN_CS5, ("limit", "value"), value)
    assert refused(entry) == (
        "purity_min: limit.value must lie strictly between 0 and 1, "
        f"not {float(value)!r}",
    )


def test_a_duty_sign_limit_that_is_not_zero_is_refused():
    problems = refused(edited(H101_DUTY_SIGN, ("limit", "value"), 5))
    assert problems == (
        "duty_sign: limit: value must be 0, the limit of a duty sign, not 5.0",
    )


@pytest.mark.parametrize("sign", ["up", "Positive", "+"])
def test_a_duty_sign_has_a_closed_sign(sign):
    problems = refused(edited(H101_DUTY_SIGN, ("limit", "sign"), sign))
    assert len(problems) == 1
    assert problems[0].startswith("duty_sign: limit.sign: ")


@pytest.mark.parametrize("side", ["left", "Above", ""])
def test_a_temperature_approach_has_a_closed_side(side):
    problems = refused(edited(CONDENSER_UTILITY, ("limit", "side"), side))
    assert len(problems) == 1
    assert problems[0].startswith("temperature_approach: limit.side: ")


@pytest.mark.parametrize("value", [0, -10])
def test_a_minimum_approach_that_is_not_above_zero_is_refused(value):
    problems = refused(edited(CONDENSER_UTILITY, ("limit", "dT_min", "value"), value))
    assert problems == (
        f"temperature_approach: limit: dT_min.value must be above 0, not {float(value)!r}",
    )


# -- the reads a slack refuses ---------------------------------------------------------------


@pytest.mark.parametrize("value", [math.nan, math.inf, -math.inf, "655", True, None])
def test_a_read_that_is_not_a_finite_number_raises(value):
    constraint = parse(REACTOR_BED2_T_MAX)
    with pytest.raises(ConstraintError) as caught:
        constraint.signed_slack(temperature_case(REACTOR_BED2_T_MAX, value))
    assert caught.value.problems[0].startswith(
        "stream 'Reactor Effluent', member Temperature: the read is not"
    )


def test_a_component_read_needs_a_mapping():
    constraint = parse(H2_RATIO)
    with pytest.raises(ConstraintError) as caught:
        constraint.signed_slack(ratio_case(H2_RATIO, 735.06))
    assert caught.value.problems == (
        "stream 'Heated Feed', member ComponentMolarFlowValue: the read names "
        "components, so the reader must return a mapping from component name to "
        "value, not float",
    )


def test_a_component_the_reader_did_not_return_raises():
    constraint = parse(H2_RATIO)
    flows = {"Hydrogen": 735.06, "Toluene": 144.19}
    with pytest.raises(ConstraintError) as caught:
        constraint.signed_slack(ratio_case(H2_RATIO, flows))
    assert caught.value.problems == (
        "stream 'Heated Feed', member ComponentMolarFlowValue: the reader returned "
        "no value for Benzene",
    )


def test_a_component_value_that_is_not_finite_raises():
    constraint = parse(H2_RATIO)
    flows = {**HEATED_FEED_FLOWS, "Benzene": math.nan}
    with pytest.raises(ConstraintError) as caught:
        constraint.signed_slack(ratio_case(H2_RATIO, flows))
    assert caught.value.problems == (
        "stream 'Heated Feed', member ComponentMolarFlowValue, component Benzene: "
        "the read is not finite (nan)",
    )


def test_a_read_without_components_needs_a_number():
    constraint = parse(CONDENSER_UTILITY)
    with pytest.raises(ConstraintError) as caught:
        constraint.signed_slack(temperature_case(CONDENSER_UTILITY, {"Benzene": 80.0}))
    assert caught.value.problems == (
        "stream 'Benzene Product', member Temperature: the read is not a number "
        "({'Benzene': 80.0})",
    )


@pytest.mark.parametrize("aromatics", [0.0, -1.0])
def test_a_ratio_whose_denominator_is_not_above_zero_raises(aromatics):
    constraint = parse(H2_RATIO)
    flows = {"Hydrogen": 735.06, "Toluene": aromatics, "Benzene": 0.0}
    with pytest.raises(ConstraintError) as caught:
        constraint.signed_slack(ratio_case(H2_RATIO, flows))
    assert caught.value.problems == (
        "ratio_limit: the denominator (stream 'Heated Feed', member "
        f"ComponentMolarFlowValue) reads {aromatics!r}; a ratio needs a denominator "
        "above 0",
    )


# -- the review of 2026-11-27: edges of the contract -------------------------------------


@pytest.mark.parametrize(
    ("entry", "rule"),
    [
        (PURITY_MIN_CS5, 1 - 0.2606),
        (H2_RATIO, 5.0),
        (CONDENSER_UTILITY, 10.0),
    ],
)
def test_the_scale_rule_holds_within_a_relative_1e_9(entry, rule):
    assert SCALE_RULE_REL_TOL == 1e-9
    inside = edited(entry, ("slack_scale", "value"), rule * (1 + 0.99e-9))
    assert parse_constraint(inside).slack_scale.value == rule * (1 + 0.99e-9)
    outside = edited(entry, ("slack_scale", "value"), rule * (1 + 1.1e-9))
    (problem,) = refused(outside)
    assert "must equal" in problem


def test_a_constraint_error_takes_a_string_as_one_problem():
    error = ConstraintError("bad read")
    assert error.problems == ("bad read",)
    assert str(error) == "bad read"


def test_a_constraint_error_survives_pickling_and_copying():
    error = ConstraintError(["first problem", "second problem"])
    for again in (pickle.loads(pickle.dumps(error)), copy.copy(error)):
        assert type(again) is ConstraintError
        assert again.problems == error.problems
        assert str(again) == "first problem; second problem"


def test_a_read_too_large_for_a_float_raises():
    constraint = parse(CONDENSER_UTILITY)
    with pytest.raises(ConstraintError) as caught:
        constraint.signed_slack(temperature_case(CONDENSER_UTILITY, 10**400))
    assert caught.value.problems == (
        "stream 'Benzene Product', member Temperature: the read is too large for a "
        "float",
    )


def test_a_sum_of_components_that_overflows_raises():
    constraint = parse(H2_RATIO)
    flows = {**HEATED_FEED_FLOWS, "Toluene": 1e308, "Benzene": 1e308}
    with pytest.raises(ConstraintError) as caught:
        constraint.signed_slack(ratio_case(H2_RATIO, flows))
    assert caught.value.problems == (
        "stream 'Heated Feed', member ComponentMolarFlowValue: the sum of the "
        "components is not finite",
    )


def test_a_ratio_over_a_denominator_near_zero_raises():
    constraint = parse(H2_RATIO)
    flows = {"Hydrogen": 735.06, "Toluene": 5e-324, "Benzene": 0.0}
    with pytest.raises(ConstraintError) as caught:
        constraint.signed_slack(ratio_case(H2_RATIO, flows))
    assert caught.value.problems == ("ratio_limit: the ratio is not finite (inf)",)


def test_a_slack_that_overflows_raises():
    entry = edited(REACTOR_BED2_T_MAX, ("limit", "value"), 1.7e308)
    constraint = parse_constraint(entry)
    with pytest.raises(ConstraintError) as caught:
        constraint.signed_slack(temperature_case(entry, -1.7e308))
    assert caught.value.problems == ("upper_limit: the slack is not finite (inf)",)


def test_a_scaled_slack_that_overflows_raises():
    entry = edited(REACTOR_BED2_T_MAX, ("slack_scale", "value"), 5e-324)
    constraint = parse_constraint(entry)
    case = temperature_case(entry, 645.0)
    assert constraint.signed_slack(case) == 10.0
    with pytest.raises(ConstraintError) as caught:
        constraint.scaled_slack(case)
    assert caught.value.problems == (
        "upper_limit: the scaled slack is not finite (inf)",
    )


@pytest.mark.parametrize(
    ("limit", "problem"),
    [
        ({"min": 0, "unit": "mol/mol"}, "min must be above 0, not 0.0"),
        ({"max": -1, "unit": "mol/mol"}, "max must be above 0, not -1.0"),
    ],
)
def test_a_ratio_bound_must_be_above_zero(limit, problem):
    problems = refused(edited(H2_RATIO, ("limit",), limit))
    assert problems == (
        f"ratio_limit: limit: {problem}: the scale of a ratio limit is the limit "
        "itself, and a scale is above 0 (plan section 7.1)",
    )


@pytest.mark.parametrize(
    ("entry", "path"),
    [
        (H2_RATIO, ("read", "numerator", "note")),
        (H2_RATIO, ("read", "denominator", "note")),
        (H2_RATIO, ("limit", "note")),
        (CONDENSER_UTILITY, ("limit", "note")),
        (CONDENSER_UTILITY, ("limit", "supply_T", "note")),
        (H101_DUTY_SIGN, ("limit", "note")),
    ],
)
def test_a_note_stands_only_where_the_approved_brief_puts_it(entry, path):
    # Notes are taken on a read, a ratio's read and a value limit (the schema
    # examples carry them there), and nowhere else.
    problems = refused(edited(entry, path, "a note"))
    assert problems == (
        f"{entry['type']}: {'.'.join(path)}: Extra inputs are not permitted",
    )


@pytest.mark.parametrize("value", [math.inf, -math.inf, math.nan])
@pytest.mark.parametrize(
    ("entry", "path"),
    [
        (REACTOR_BED1_T_MAX, ("limit", "value")),
        (H2_RATIO, ("limit", "min")),
        (H2_RATIO_MAX, ("limit", "max")),
        (CONDENSER_UTILITY, ("limit", "supply_T", "value")),
        (CONDENSER_UTILITY, ("limit", "dT_min", "value")),
        (H101_DUTY_SIGN, ("limit", "value")),
        (PURITY_MIN_CS5, ("limit", "value")),
    ],
)
def test_a_limit_that_is_not_finite_is_refused(entry, path, value):
    (problem,) = refused(edited(entry, path, value))
    assert problem == (
        f"{entry['type']}: {'.'.join(path)}: Input should be a finite number"
    )


@pytest.mark.parametrize(
    ("entry", "expected"),
    [
        (REACTOR_BED1_T_MAX, ("read",)),
        (HEATED_FEED_T_MIN, ("read",)),
        (H2_RATIO, ("read.numerator", "read.denominator")),
        (CONDENSER_UTILITY, ("read",)),
        (H101_DUTY_SIGN, ("read",)),
        (PURITY_MIN_CS5, ("read",)),
    ],
)
def test_reads_lists_the_handles_each_type_reads(entry, expected):
    constraint = parse(entry)
    handles = []
    for path in expected:
        node = constraint
        for part in path.split("."):
            node = getattr(node, part)
        handles.append(node)
    assert constraint.reads() == tuple(handles)


def test_temperatures_read_in_kelvin():
    lower = edited(HEATED_FEED_T_MIN, ("read", "unit"), "K")
    lower["limit"] = {"value": 873.15, "unit": "K"}
    constraint = parse_constraint(lower)
    assert constraint.slack_unit == "K"
    assert constraint.signed_slack(temperature_case(lower, 883.15)) == pytest.approx(
        10.0, rel=1e-12
    )
    approach = edited(CONDENSER_UTILITY, ("read", "unit"), "K")
    approach["limit"]["supply_T"] = {"value": 303.15, "unit": "K", "from": "x"}
    constraint = parse_constraint(approach)
    case = temperature_case(approach, BENZENE_PRODUCT_T_C + 273.15)
    assert constraint.signed_slack(case) == pytest.approx(
        BENZENE_PRODUCT_T_C - 30 - 10, abs=1e-9
    )


def test_a_reader_s_own_error_reaches_the_caller_unchanged():
    constraint = parse(CONDENSER_UTILITY)
    with pytest.raises(KeyError):
        constraint.signed_slack(FakeCase({}))


def test_a_sum_whose_partial_sum_overflows_is_still_read():
    # fsum overflows on 1e308 + 1e308 before the -1e308 brings the sum back.
    read = Read(
        object="stream",
        name="Heated Feed",
        member="ComponentMolarFlowValue",
        unit="kgmole/h",
        components=("A", "B", "C"),
    )
    values = {"A": 1e308, "B": 1e308, "C": -1e308}
    assert read_value(read, lambda _handle: values) == pytest.approx(1e308)
