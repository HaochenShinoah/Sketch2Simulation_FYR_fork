"""Tests of the basis check C3.1 at M1 (``sketch2sim.optim.basis_check``).

Every base-case read is fake: a dict stands for the case. The cs4 files are the
hand-written inputs of M1 (``tests/optim/fixtures/cs4_inputs/``). The invariant terms
are a frozen copy of the 14 cs4 terms in session B's approved note on their form
(``b_invariant_term_form.md``, 2026-11-27), generated there by ``completion.py``. The
only import of ``completion.py`` is the contract test at the end, which is skipped
when that module cannot be imported.

Values marked illustrative are test data, not reads of any case. Drum Liquid's flow,
144.09946579485106 kgmole/h, is probe 11's oracle (``snapshot.streams``), and 0.0
kgmole/h on V-101 Vent and 0.0 kW on a PFR with no energy stream are what probes 11,
10 and 14 read.
"""

from __future__ import annotations

import copy
import hashlib
import json
import pickle
from pathlib import Path
from typing import Any

import pytest

from sketch2sim.optim.basis_check import (
    SENTINEL,
    BasisCheckError,
    Report,
    check_term,
    input_record,
    parse_terms,
    range_exceeded,
    rate_basis_matches,
    rate_basis_mismatches,
    regime_mismatch,
    resolve_terms,
    unknown_fields,
    validate,
)
from sketch2sim.optim.constraints import Read
from sketch2sim.optim.design_basis import load_json, parse_design_basis
from sketch2sim.optim.register import parse_register, question_id

INPUTS = Path(__file__).parent / "fixtures" / "cs4_inputs"
BASIS = INPUTS / "design_basis.json"
REGISTER = INPUTS / "modelling_register.json"
KINETICS_ID = "uncertain_physics:HDA:kinetics"
KINETICS = ("reactions", 0, "kinetics")
BEDS = {"R-101": {"R-101 Bed 1": 1, "R-101 Bed 2": 1}}

# The 14 cs4 terms of session B's note, section 5, one per line, in its order.
CS4_TERMS_JSONL = r"""
{"id": "H-101:heater:connections", "kind": "structure", "form": "connections", "object": "operation", "name": "H-101 Feed Heater", "feeds": ["Preheated Feed"], "products": ["Heated Feed"], "when": ["base_case"]}
{"id": "H-101:heater:energy_stream", "kind": "structure", "form": "energy_stream", "object": "operation", "name": "H-101 Feed Heater", "attached": true, "when": ["base_case"]}
{"id": "H-101:heater:duty_positive", "kind": "read", "form": "positive", "read": {"object": "operation", "name": "H-101 Feed Heater", "member": "DutyValue", "unit": "kW"}, "when": ["base_case"]}
{"id": "H-101:heater:fuel_accounting", "kind": "accounting", "form": "fired_heat_fuel", "owner": "E2", "object": "operation", "name": "H-101 Feed Heater", "settings": ["utilities.Fired Heat", "prices.natural_gas"], "when": ["base_case"]}
{"id": "R-101:bed_1:connections", "kind": "structure", "form": "connections", "object": "operation", "name": "R-101 Bed 1", "feeds": ["Heated Feed"], "products": ["R-101 Bed 1 Outlet"], "when": ["base_case"]}
{"id": "R-101:quench_mixer:connections", "kind": "structure", "form": "connections", "object": "operation", "name": "R-101 Quench Mixer", "feeds": ["R-101 Bed 1 Outlet", "Quench Gas"], "products": ["R-101 Bed 2 Inlet"], "when": ["base_case"]}
{"id": "R-101:bed_2:connections", "kind": "structure", "form": "connections", "object": "operation", "name": "R-101 Bed 2", "feeds": ["R-101 Bed 2 Inlet"], "products": ["Reactor Effluent"], "when": ["base_case"]}
{"id": "R-101:bed_1:energy_stream", "kind": "structure", "form": "energy_stream", "object": "operation", "name": "R-101 Bed 1", "attached": false, "when": ["base_case"]}
{"id": "R-101:bed_1:adiabatic", "kind": "read", "form": "zero", "read": {"object": "operation", "name": "R-101 Bed 1", "member": "HeatFlow", "unit": "kW"}, "tolerance": {"rule": "absolute", "value": 0.0}, "when": ["base_case"]}
{"id": "R-101:bed_2:energy_stream", "kind": "structure", "form": "energy_stream", "object": "operation", "name": "R-101 Bed 2", "attached": false, "when": ["base_case"]}
{"id": "R-101:bed_2:adiabatic", "kind": "read", "form": "zero", "read": {"object": "operation", "name": "R-101 Bed 2", "member": "HeatFlow", "unit": "kW"}, "tolerance": {"rule": "absolute", "value": 0.0}, "when": ["base_case"]}
{"id": "R-101:quench_mixer:balance", "kind": "read", "form": "balance", "total": {"object": "stream", "name": "R-101 Bed 2 Inlet", "member": "MolarFlow", "unit": "kgmole/h"}, "parts": [{"object": "stream", "name": "R-101 Bed 1 Outlet", "member": "MolarFlow", "unit": "kgmole/h"}, {"object": "stream", "name": "Quench Gas", "member": "MolarFlow", "unit": "kgmole/h"}], "tolerance": {"rule": "relative", "factor": 1e-06, "of": {"object": "stream", "name": "R-101 Bed 2 Inlet", "member": "MolarFlow", "unit": "kgmole/h"}}, "when": ["base_case"]}
{"id": "V-101:VapourProduct:attached", "kind": "structure", "form": "port", "object": "operation", "name": "V-101 Toluene Storage Drum", "port": "VapourProduct", "streams": ["V-101 Vent"], "when": ["base_case"]}
{"id": "V-101:VapourProduct:no_flow", "kind": "read", "form": "zero", "read": {"object": "stream", "name": "V-101 Vent", "member": "MolarFlow", "unit": "kgmole/h"}, "tolerance": {"rule": "relative", "factor": 1e-06, "of": {"object": "stream", "name": "Drum Liquid", "member": "MolarFlow", "unit": "kgmole/h"}}, "when": ["base_case", "every_point"]}
"""
CS4_TERMS = [json.loads(line) for line in CS4_TERMS_JSONL.strip().splitlines()]

DRUM_LIQUID_KGMOLE_H = 144.09946579485106  # probe 11's oracle
QUENCH_GAS_KGMOLE_H = 180.0  # illustrative
BED_1_OUTLET_KGMOLE_H = 1205.47  # illustrative (probe 14 fed 1205.47 to its PFR)

# The base case, by (name, member): illustrative where not marked above.
BASE_READS: dict[tuple[str, str], Any] = {
    ("H-101 Feed Heater", "DutyValue"): 8400.0,
    ("R-101 Bed 1", "HeatFlow"): 0.0,
    ("R-101 Bed 2", "HeatFlow"): 0.0,
    ("R-101 Bed 1 Outlet", "MolarFlow"): BED_1_OUTLET_KGMOLE_H,
    ("Quench Gas", "MolarFlow"): QUENCH_GAS_KGMOLE_H,
    ("R-101 Bed 2 Inlet", "MolarFlow"): BED_1_OUTLET_KGMOLE_H + QUENCH_GAS_KGMOLE_H,
    ("V-101 Vent", "MolarFlow"): 0.0,
    ("Drum Liquid", "MolarFlow"): DRUM_LIQUID_KGMOLE_H,
}

# The completed case read back, keyed by HYSYS name (session B's note, section 4).
OPERATIONS: dict[str, Any] = {
    "H-101 Feed Heater": {
        "type": "heaterop",
        "feeds": ["Preheated Feed"],
        "products": ["Heated Feed"],
        "energy": ["Q-H-101"],
        "ports": {"FeedStream": ["Preheated Feed"], "ProductStream": ["Heated Feed"]},
    },
    "R-101 Bed 1": {
        "type": "pfreactorop",
        "feeds": ["Heated Feed"],
        "products": ["R-101 Bed 1 Outlet"],
        "energy": [],
        "ports": {},
    },
    "R-101 Quench Mixer": {
        "type": "mixerop",
        "feeds": ["Quench Gas", "R-101 Bed 1 Outlet"],
        "products": ["R-101 Bed 2 Inlet"],
        "energy": [],
        "ports": {},
    },
    "R-101 Bed 2": {
        "type": "pfreactorop",
        "feeds": ["R-101 Bed 2 Inlet"],
        "products": ["Reactor Effluent"],
        "energy": [],
        "ports": {},
    },
    "V-101 Toluene Storage Drum": {
        "type": "flashtank",
        "feeds": ["Toluene Feed", "Column Bottoms"],
        "products": ["Drum Liquid", "V-101 Vent"],
        "energy": [],
        "ports": {"VapourProduct": ["V-101 Vent"], "LiquidProduct": ["Drum Liquid"]},
    },
}


class FakeCase:
    """The fake backend: values by (name, member)."""

    def __init__(self, values: dict[tuple[str, str], Any]):
        self.values = values

    def __call__(self, handle: Any) -> Any:
        return self.values[(handle.name, handle.member)]


def d0_record(terms: list[dict[str, Any]] | None = None) -> dict[str, Any]:
    """A d0_record.json holding the cs4 terms, at session B's addresses."""
    terms = copy.deepcopy(CS4_TERMS if terms is None else terms)
    return {
        "completion": {
            "substitute_units": [
                {
                    "unit_id": "H-101",
                    "invariant": [t for t in terms if t["id"].startswith("H-101")],
                },
                {
                    "unit_id": "R-101",
                    "invariant": [t for t in terms if t["id"].startswith("R-101")],
                },
            ],
            "add_outlets": [
                {
                    "unit_id": "V-101",
                    "port": "VapourProduct",
                    "outlet": "vapour",
                    "hysys_name": "V-101 Vent",
                    "invariant": [t for t in terms if t["id"].startswith("V-101")],
                }
            ],
        }
    }


def basis(**edits: Any):
    data = load_json(BASIS)
    for path, value in edits.items():
        node = data
        keys = [*KINETICS, *path.split("__")]
        for key in keys[:-1]:
            node = node[key]
        node[keys[-1]] = value
    return parse_design_basis(data)


def register(decision: Any = "keep", entries: list[dict] | None = None):
    data = load_json(REGISTER)
    if decision != "keep":
        kinetics = next(e for e in data["entries"] if e["id"] == KINETICS_ID)
        if decision is None:
            kinetics.pop("decision")
        else:
            kinetics["decision"] = decision
    if entries is not None:
        data["entries"].extend(entries)
    return parse_register(data)


def accept(
    trigger: str, fields: list[str], parameter_set: str | None = "turton_problem_13_11"
):
    decision = {
        "kind": "accept",
        "trigger": trigger,
        "fields": fields,
        "reason": "illustrative (test only)",
        "provenance": "user",
    }
    if parameter_set is not None:
        decision["parameter_set"] = parameter_set
    return decision


def full_check(
    reads: dict | None = None, operations: dict | None = None, **kw: Any
) -> Report:
    """The cs4 files with a base case: every check that M1 can run."""
    return validate(
        kw.pop("basis", None) or basis(),
        kw.pop("register", None) or register(),
        void_fractions=kw.pop("void_fractions", BEDS),
        reader=FakeCase(BASE_READS if reads is None else reads),
        d0_record=kw.pop("record", None) or d0_record(),
        operations=OPERATIONS if operations is None else operations,
        **kw,
    )


def items(report: Report, entry_id: str) -> list[tuple[Any, str]]:
    return [(i.trigger, i.status) for i in report.checks[entry_id]]


# -- the cs4 files (the done criteria of the task) ----------------------------------------


def test_basis_unknown_is_found_on_the_cs4_set_and_accepted():
    report = validate(basis(), register(), void_fractions=BEDS)
    (item,) = report.checks[KINETICS_ID]
    assert (item.trigger, item.status) == ("basis_unknown", "accepted")
    assert item.found == (
        "unknown on the law of HDA, which sizes costed equipment (R-101; a kinetic "
        "reaction): the fitted_range of the nominal set turton_problem_13_11"
    )
    assert item.question is None
    assert report.verdict == "pass"


def test_without_the_acceptance_basis_unknown_would_stop():
    report = validate(basis(), register(decision=None), void_fractions=BEDS)
    (item,) = report.checks[KINETICS_ID]
    assert (item.trigger, item.status) == ("basis_unknown", "stop")
    assert (
        item.question
        == question_id(KINETICS_ID)
        == ("C3.1:modelling_register:entries.uncertain_physics:HDA:kinetics")
    )
    assert report.verdict == "stop"


@pytest.mark.parametrize(
    "decision",
    [
        accept("basis_unknown", ["fitted_range"], parameter_set="luyben_2002"),
        accept("basis_unknown", ["catalyst"]),
        accept("range_exceeded_at_base", ["temperature.min"]),
    ],
)
def test_an_acceptance_of_another_set_field_or_trigger_does_not_carry_over(decision):
    report = validate(basis(), register(decision=decision), void_fractions=BEDS)
    assert items(report, KINETICS_ID) == [("basis_unknown", "stop")]


def test_the_full_cs4_check_on_a_fake_base_case_passes():
    report = full_check()
    assert report.verdict == "pass"
    assert items(report, "representation:R-101:two_beds") == [(None, "passed")]
    assert items(report, "representation:V-101:add_outlets") == [(None, "passed")]
    assert items(report, "representation:H-101:substitute_units") == [
        (None, "not_checked")
    ]
    heater = report.checks["representation:H-101:substitute_units"][0].found
    assert heater == (
        "H-101:heater:fuel_accounting: not checked by C3.1; its owner is E2; passed: "
        "H-101:heater:connections, H-101:heater:energy_stream, "
        "H-101:heater:duty_positive"
    )
    assert items(report, "representation:V-103:letdown") == [(None, "not_checked")]
    assert report.checks["representation:V-103:letdown"][0].found == (
        "no typed terms: adiabatic, no work"
    )
    assert [(n.entry, n.what) for n in report.not_checked] == [
        ("representation:H-101:substitute_units", "invariant_failed"),
        ("representation:V-103:letdown", "invariant_failed"),
    ]


def test_the_outlet_s_tolerance_is_its_term_s_rule():
    # tau = 1e-6 x 144.099... = 1.441e-4 kgmole/h; a flow just above it fails.
    reads = {**BASE_READS, ("V-101 Vent", "MolarFlow"): 1.45e-4}
    report = full_check(reads)
    (item,) = report.checks["representation:V-101:add_outlets"]
    assert (item.trigger, item.status) == ("invariant_failed", "stop")
    assert item.found.startswith(
        "V-101:VapourProduct:no_flow: stream 'V-101 Vent', member MolarFlow reads "
        "0.000145 kgmole/h, beyond the tolerance 0.00014409946579485106"
    )
    reads = {**BASE_READS, ("V-101 Vent", "MolarFlow"): 1.44e-4}
    assert items(full_check(reads), "representation:V-101:add_outlets") == [
        (None, "passed")
    ]


def test_regime_mismatch_fires_on_the_plan_s_test_case():
    # Plan section 8, M3: a law of regime homogeneous_gas bound to catalyst true.
    report = validate(basis(regime="homogeneous_gas"), register(), void_fractions=BEDS)
    assert items(report, KINETICS_ID) == [
        ("regime_mismatch", "stop"),
        ("basis_unknown", "accepted"),
    ]
    assert report.checks[KINETICS_ID][0].found == (
        "a law of regime homogeneous_gas is bound to R-101, whose catalyst flag is true"
    )
    assert report.verdict == "stop"


def test_rate_basis_passes_for_bed_volume_with_a_void_fraction_of_1():
    report = validate(basis(), register(decision=None), void_fractions=BEDS)
    assert [i.trigger for i in report.checks[KINETICS_ID]] == ["basis_unknown"]


def test_rate_basis_mismatch_fires_on_a_void_fraction_below_1():
    beds = {"R-101": {"R-101 Bed 1": 1, "R-101 Bed 2": 0.4}}
    report = validate(basis(), register(), void_fractions=beds)
    assert items(report, KINETICS_ID) == [
        ("rate_basis_mismatch", "stop"),
        ("basis_unknown", "accepted"),
    ]
    assert report.checks[KINETICS_ID][0].found == (
        "rate_basis bed_volume does not match the void fraction 0.4 of 'R-101 Bed 2'"
    )


# -- the rules, one by one ----------------------------------------------------------------


@pytest.mark.parametrize(
    ("regime", "catalyst", "fires"),
    [
        ("homogeneous_gas", True, True),
        ("heterogeneous_catalytic", False, True),
        ("homogeneous_gas", False, False),
        ("heterogeneous_catalytic", True, False),
        ("unknown", True, False),
        ("homogeneous_gas", "unknown", False),
    ],
)
def test_regime_mismatch_compares_the_regime_with_the_catalyst_flag(
    regime, catalyst, fires
):
    kinetics = basis(regime=regime, reactor__catalyst=catalyst).reaction("HDA").kinetics
    assert (regime_mismatch(kinetics) is not None) is fires


@pytest.mark.parametrize(
    ("rate_basis", "fraction", "matches"),
    [
        ("bed_volume", 1, True),
        ("bed_volume", 0.999, False),
        ("reactor_volume", 1, True),
        ("reactor_volume", 0.4, False),
        ("void_volume", 0.4, True),
        ("void_volume", 1, True),
        ("catalyst_mass", 1, False),
        ("catalyst_mass", 0.4, False),
    ],
)
def test_the_rate_basis_rule_of_point_4(rate_basis, fraction, matches):
    assert rate_basis_matches(rate_basis, fraction) is matches


def test_the_rate_basis_rule_has_no_case_for_unknown():
    with pytest.raises(BasisCheckError):
        rate_basis_matches("unknown", 1)


@pytest.mark.parametrize(
    ("void_fractions", "problem"),
    [
        (
            None,
            "no void fraction is given for the beds of R-101, whose law has the rate "
            "basis bed_volume",
        ),
        (
            {"R-102": {"Bed": 1}},
            "no void fraction is given for the beds of R-101, whose "
            "law has the rate basis bed_volume",
        ),
        (
            {"R-101": {}},
            "no void fraction is given for the beds of R-101, whose law has "
            "the rate basis bed_volume",
        ),
        (
            {"R-101": {"R-101 Bed 1": 0}},
            "the void fraction of 'R-101 Bed 1' must be a number in (0, 1], not 0",
        ),
        (
            {"R-101": {"R-101 Bed 1": 1.2}},
            "the void fraction of 'R-101 Bed 1' must be a number in (0, 1], not 1.2",
        ),
        (
            {"R-101": {"R-101 Bed 1": True}},
            "the void fraction of 'R-101 Bed 1' must be a number in (0, 1], not True",
        ),
    ],
)
def test_a_missing_or_bad_void_fraction_is_refused(void_fractions, problem):
    kinetics = basis().reaction("HDA").kinetics
    with pytest.raises(BasisCheckError) as caught:
        rate_basis_mismatches(kinetics, void_fractions)
    assert caught.value.problems == (problem,)
    with pytest.raises(BasisCheckError):
        validate(basis(), register(), void_fractions=void_fractions)


def test_an_unknown_rate_basis_needs_no_void_fraction_and_is_basis_unknown():
    report = validate(basis(rate_basis="unknown"), register())
    (item,) = report.checks[KINETICS_ID]
    assert (item.trigger, item.status) == ("basis_unknown", "stop")
    assert item.found.endswith(
        "rate_basis, the fitted_range of the nominal set turton_problem_13_11"
    )


def test_basis_unknown_lists_each_unknown_field_in_order():
    kinetics = (
        basis(regime="unknown", rate_basis="unknown", reactor__catalyst="unknown")
        .reaction("HDA")
        .kinetics
    )
    assert unknown_fields(kinetics) == (
        "regime",
        "rate_basis",
        "catalyst",
        "fitted_range",
    )
    assert unknown_fields(basis().reaction("HDA").kinetics) == ("fitted_range",)


def test_an_acceptance_covers_every_unknown_field_it_lists():
    decision = accept("basis_unknown", ["regime", "fitted_range"])
    report = validate(
        basis(regime="unknown"), register(decision=decision), void_fractions=BEDS
    )
    assert items(report, KINETICS_ID) == [("basis_unknown", "accepted")]


def test_a_conversion_reaction_has_no_law_to_check():
    data = load_json(BASIS)
    data["reactions"][0]["type"] = "conversion"
    report = validate(parse_design_basis(data), register())
    (item,) = report.checks[KINETICS_ID]
    assert (item.trigger, item.status) == (None, "not_checked")
    assert item.found == (
        "HDA is no kinetic reaction of the design basis: it has no law, so it is not "
        "checked (point 8)"
    )


def test_a_kinetic_reaction_without_its_entry_is_refused():
    data = load_json(REGISTER)
    data["entries"] = [e for e in data["entries"] if e["id"] != KINETICS_ID]
    with pytest.raises(BasisCheckError) as caught:
        validate(basis(), parse_register(data), void_fractions=BEDS)
    assert caught.value.problems == (
        "the register has no entry 'uncertain_physics:HDA:kinetics' for the rate law "
        "of HDA",
    )


def test_when_nothing_is_found_the_kinetics_entry_says_what_was_compared():
    fitted = {
        "temperature": {"min": 550, "max": 700, "unit": "C"},
        "note": "illustrative (test only)",
    }
    data = load_json(BASIS)
    data["reactions"][0]["kinetics"]["parameter_sets"][0]["fitted_range"] = fitted
    reads = {("Heated Feed", "Temperature"): 600.0}
    range_reads = {"R-101": {"temperature": [_read("Heated Feed", "Temperature", "C")]}}
    report = validate(
        parse_design_basis(data),
        register(),
        void_fractions=BEDS,
        reader=FakeCase(reads),
        range_reads=range_reads,
    )
    (item,) = report.checks[KINETICS_ID]
    assert (item.trigger, item.status) == (None, "passed")
    assert item.found == (
        "compared: regime heterogeneous_catalytic with the catalyst flag true of "
        "R-101; rate_basis bed_volume with the void fractions 'R-101 Bed 1' 1.0, "
        "'R-101 Bed 2' 1.0; no field of the record is unknown; the base case lies "
        "inside the temperature range of turton_problem_13_11"
    )


# -- range_exceeded_at_base on fake reads ---------------------------------------------------


def _read(name: str, member: str, unit: str) -> dict[str, str]:
    return {"object": "stream", "name": name, "member": member, "unit": unit}


LUYBEN_LIKE = {
    "temperature": {"min": 700, "max": 950, "unit": "C"},
    "pressure": {"min": 1, "max": 1, "unit": "atm"},
    "note": "illustrative (test only): the lineage range of the old basis",
}
STATE_READS = {
    "temperature": [
        _read("Heated Feed", "Temperature", "C"),
        _read("Reactor Effluent", "Temperature", "C"),
    ],
    "pressure": [_read("Heated Feed", "Pressure", "atm")],
}


def ranged_basis(fitted: dict[str, Any] = LUYBEN_LIKE):
    data = load_json(BASIS)
    data["reactions"][0]["kinetics"]["parameter_sets"][0]["fitted_range"] = fitted
    return parse_design_basis(data)


def state_case(heated: float, effluent: float, atm: float) -> FakeCase:
    return FakeCase(
        {
            ("Heated Feed", "Temperature"): heated,
            ("Reactor Effluent", "Temperature"): effluent,
            ("Heated Feed", "Pressure"): atm,
        }
    )


def test_range_exceeded_names_each_slot_and_read_outside():
    fitted = ranged_basis().reaction("HDA").kinetics.nominal_set.fitted_range
    result = range_exceeded(fitted, STATE_READS, state_case(600.0, 653.9, 24.67))
    assert result.exceeded == ("temperature.min", "pressure.max")
    assert result.found == (
        "temperature.min: stream 'Heated Feed', member Temperature reads 600.0 C, "
        "below the range's min of 700.0",
        "temperature.min: stream 'Reactor Effluent', member Temperature reads 653.9 "
        "C, below the range's min of 700.0",
        "pressure.max: stream 'Heated Feed', member Pressure reads 24.67 atm, above "
        "the range's max of 1.0",
    )
    assert result.unknown == ()


def test_a_value_on_a_bound_lies_inside_the_range():
    fitted = ranged_basis().reaction("HDA").kinetics.nominal_set.fitted_range
    result = range_exceeded(fitted, STATE_READS, state_case(700.0, 950.0, 1.0))
    assert result.exceeded == ()


def test_an_unknown_read_is_unknown_never_inside():
    fitted = ranged_basis().reaction("HDA").kinetics.nominal_set.fitted_range
    result = range_exceeded(fitted, STATE_READS, state_case(SENTINEL, 800.0, 1.0))
    assert result.exceeded == ()
    assert result.unknown == (
        "stream 'Heated Feed', member Temperature is unknown (-32767 or not read)",
    )
    report = validate(
        ranged_basis(),
        register(),
        void_fractions=BEDS,
        reader=state_case(SENTINEL, 800.0, 1.0),
        range_reads={"R-101": STATE_READS},
    )
    assert items(report, KINETICS_ID) == [("range_exceeded_at_base", "unknown")]
    assert report.verdict == "unknown"


def test_a_range_exceeded_stops_unless_its_slots_are_accepted():
    kwargs = {
        "void_fractions": BEDS,
        "reader": state_case(600.0, 800.0, 1.0),
        "range_reads": {"R-101": STATE_READS},
    }
    report = validate(ranged_basis(), register(decision=None), **kwargs)
    assert items(report, KINETICS_ID) == [("range_exceeded_at_base", "stop")]
    accepted = register(decision=accept("range_exceeded_at_base", ["temperature.min"]))
    report = validate(ranged_basis(), accepted, **kwargs)
    assert items(report, KINETICS_ID) == [("range_exceeded_at_base", "accepted")]
    other_slot = register(
        decision=accept("range_exceeded_at_base", ["temperature.max"])
    )
    report = validate(ranged_basis(), other_slot, **kwargs)
    assert items(report, KINETICS_ID) == [("range_exceeded_at_base", "stop")]


def test_without_a_base_case_the_range_is_not_checked():
    report = validate(ranged_basis(), register(decision=None), void_fractions=BEDS)
    assert items(report, KINETICS_ID) == [(None, "not_checked")]
    assert report.checks[KINETICS_ID][0].found.startswith(
        "range_exceeded_at_base: no base case is given; compared: regime "
    )
    assert report.verdict == "pass"


def test_a_read_in_another_unit_than_its_range_is_refused():
    fitted = ranged_basis().reaction("HDA").kinetics.nominal_set.fitted_range
    reads = {**STATE_READS, "temperature": [_read("Heated Feed", "Temperature", "K")]}
    with pytest.raises(BasisCheckError) as caught:
        range_exceeded(fitted, reads, state_case(873.15, 0, 1.0))
    assert caught.value.problems == (
        "stream 'Heated Feed', member Temperature is read in 'K', not in the range's "
        "unit 'C'",
    )


def test_a_state_of_the_range_with_no_read_is_refused():
    fitted = ranged_basis().reaction("HDA").kinetics.nominal_set.fitted_range
    with pytest.raises(BasisCheckError) as caught:
        range_exceeded(
            fitted, {"temperature": STATE_READS["temperature"]}, state_case(800, 800, 1)
        )
    assert caught.value.problems == (
        "the range has a pressure, but no read stands for that state",
    )


def test_other_ranges_are_not_checked_at_m1():
    fitted = {
        "temperature": {"min": 550, "unit": "C"},
        "other": [{"quantity": "H2 to toluene ratio", "min": 2, "unit": "mol/mol"}],
        "note": "illustrative (test only)",
    }
    report = validate(
        ranged_basis(fitted),
        register(),
        void_fractions=BEDS,
        reader=state_case(600.0, 650.0, 1.0),
        range_reads={"R-101": {"temperature": STATE_READS["temperature"]}},
    )
    assert items(report, KINETICS_ID) == [(None, "not_checked")]
    assert report.checks[KINETICS_ID][0].found.startswith(
        "range_exceeded_at_base: the range of 'H2 to toluene ratio' is not checked at "
        "M1 (no read stands for it); compared: "
    )


# -- invariant_failed on fake reads ---------------------------------------------------------


def _term(term_id: str) -> Any:
    (term,) = parse_terms([next(t for t in CS4_TERMS if t["id"] == term_id)])
    return term


@pytest.mark.parametrize(
    ("term_id", "reads", "status"),
    [
        ("R-101:bed_1:adiabatic", {("R-101 Bed 1", "HeatFlow"): 0.0}, "passed"),
        ("R-101:bed_1:adiabatic", {("R-101 Bed 1", "HeatFlow"): 1e-9}, "failed"),
        ("R-101:bed_1:adiabatic", {("R-101 Bed 1", "HeatFlow"): -1e-9}, "failed"),
        ("R-101:bed_1:adiabatic", {("R-101 Bed 1", "HeatFlow"): SENTINEL}, "unknown"),
        ("R-101:bed_1:adiabatic", {("R-101 Bed 1", "HeatFlow"): None}, "unknown"),
        (
            "H-101:heater:duty_positive",
            {("H-101 Feed Heater", "DutyValue"): 1.0},
            "passed",
        ),
        (
            "H-101:heater:duty_positive",
            {("H-101 Feed Heater", "DutyValue"): 0.0},
            "failed",
        ),
        (
            "H-101:heater:duty_positive",
            {("H-101 Feed Heater", "DutyValue"): SENTINEL},
            "unknown",
        ),
    ],
)
def test_a_read_term_at_the_base_case(term_id, reads, status):
    assert check_term(_term(term_id), FakeCase(reads), OPERATIONS).status == status


def test_an_unknown_read_of_a_tolerance_leaves_the_term_unknown():
    reads = {**BASE_READS, ("Drum Liquid", "MolarFlow"): SENTINEL}
    result = check_term(
        _term("V-101:VapourProduct:no_flow"), FakeCase(reads), OPERATIONS
    )
    assert result.status == "unknown"
    report = full_check(reads)
    assert items(report, "representation:V-101:add_outlets") == [
        ("invariant_failed", "unknown")
    ]
    assert report.verdict == "unknown"


def test_the_mixer_balance_holds_within_its_relative_tolerance():
    term = _term("R-101:quench_mixer:balance")
    total = BED_1_OUTLET_KGMOLE_H + QUENCH_GAS_KGMOLE_H
    for gap, status in ((0.0, "passed"), (1e-3, "passed"), (2e-3, "failed")):
        reads = {**BASE_READS, ("R-101 Bed 2 Inlet", "MolarFlow"): total + gap}
        assert check_term(term, FakeCase(reads), OPERATIONS).status == status


@pytest.mark.parametrize(
    ("name", "key", "value", "term_id", "status"),
    [
        ("R-101 Bed 1", "energy", ["Q-R-101"], "R-101:bed_1:energy_stream", "failed"),
        ("H-101 Feed Heater", "energy", [], "H-101:heater:energy_stream", "failed"),
        (
            "H-101 Feed Heater",
            "energy",
            ["Q1", "Q2"],
            "H-101:heater:energy_stream",
            "failed",
        ),
        (
            "R-101 Quench Mixer",
            "feeds",
            ["Quench Gas", "Heated Feed"],
            "R-101:quench_mixer:connections",
            "failed",
        ),
        (
            "R-101 Quench Mixer",
            "feeds",
            ["Quench Gas", "R-101 Bed 1 Outlet", "Quench Gas"],
            "R-101:quench_mixer:connections",
            "failed",
        ),
        (
            "V-101 Toluene Storage Drum",
            "ports",
            {"VapourProduct": []},
            "V-101:VapourProduct:attached",
            "failed",
        ),
        (
            "V-101 Toluene Storage Drum",
            "ports",
            {"LiquidProduct": ["Drum Liquid"]},
            "V-101:VapourProduct:attached",
            "unknown",
        ),
        ("R-101 Bed 2", "products", None, "R-101:bed_2:connections", "unknown"),
    ],
)
def test_a_structure_term_against_the_case_read_back(name, key, value, term_id, status):
    operations = copy.deepcopy(OPERATIONS)
    if value is None:
        del operations[name][key]
    else:
        operations[name][key] = value
    assert check_term(_term(term_id), FakeCase(BASE_READS), operations).status == status


def test_a_planned_operation_the_case_does_not_hold_fails_its_term():
    operations = {k: v for k, v in OPERATIONS.items() if k != "R-101 Bed 2"}
    result = check_term(_term("R-101:bed_2:connections"), None, operations)
    assert (result.status, result.found) == (
        "failed",
        "R-101:bed_2:connections: the case read back holds no operation 'R-101 Bed 2'",
    )


def test_an_invariant_failure_stops_unless_its_terms_are_accepted():
    reads = {**BASE_READS, ("R-101 Bed 2", "HeatFlow"): 12.5}
    report = full_check(reads)
    (item,) = report.checks["representation:R-101:two_beds"]
    assert (item.trigger, item.status) == ("invariant_failed", "stop")
    assert item.question == question_id("representation:R-101:two_beds")
    acceptance = {
        "kind": "accept",
        "trigger": "invariant_failed",
        "fields": ["R-101:bed_2:adiabatic"],
        "reason": "illustrative (test only)",
        "provenance": "user",
    }
    data = load_json(REGISTER)
    beds = next(
        e for e in data["entries"] if e["id"] == "representation:R-101:two_beds"
    )
    beds["decision"] = acceptance
    report = full_check(reads, register=parse_register(data))
    assert items(report, "representation:R-101:two_beds") == [
        ("invariant_failed", "accepted")
    ]


def test_a_term_without_its_tolerance_is_not_checked():
    terms = copy.deepcopy(CS4_TERMS)
    for term in terms:
        if term["id"] == "V-101:VapourProduct:no_flow":
            term["tolerance"] = None
    report = full_check(record=d0_record(terms))
    (item,) = report.checks["representation:V-101:add_outlets"]
    assert (item.trigger, item.status) == (None, "not_checked")
    assert item.found == (
        "V-101:VapourProduct:no_flow: the term holds no tolerance; passed: "
        "V-101:VapourProduct:attached"
    )


def test_without_a_base_case_or_a_case_read_back_the_terms_are_not_checked():
    report = validate(basis(), register(), void_fractions=BEDS, d0_record=d0_record())
    assert items(report, "representation:R-101:two_beds") == [(None, "not_checked")]
    assert report.verdict == "pass"


def test_terms_no_register_entry_points_to_are_listed_as_not_checked():
    data = load_json(REGISTER)
    data["entries"] = [
        e for e in data["entries"] if e["id"] != "representation:V-101:add_outlets"
    ]
    report = full_check(register=parse_register(data))
    assert [(n.entry, n.what) for n in report.not_checked][-1] == (
        None,
        "completion.add_outlets.V-101:VapourProduct.invariant",
    )


# -- the terms and their addresses ----------------------------------------------------------


def test_the_frozen_cs4_terms_parse():
    terms = parse_terms(CS4_TERMS)
    assert [t.id for t in terms] == [t["id"] for t in CS4_TERMS]
    assert len(terms) == 14


@pytest.mark.parametrize(
    ("edit", "problem"),
    [
        (
            {"kind": "check"},
            "terms.0: 'check/connections' is not a kind and form of an invariant term",
        ),
        (
            {"when": []},
            "terms.0.when: Value should have at least 1 item after validation, not 0",
        ),
        (
            {"when": ["always"]},
            "terms.0.when.0: Input should be 'base_case' or 'every_point'",
        ),
        ({"extra": 1}, "terms.0.extra: Extra inputs are not permitted"),
    ],
)
def test_a_malformed_term_is_refused(edit, problem):
    term = {**CS4_TERMS[0], **edit}
    with pytest.raises(BasisCheckError) as caught:
        parse_terms([term])
    assert caught.value.problems == (problem,)


def test_a_bad_tolerance_rule_is_refused():
    term = copy.deepcopy(CS4_TERMS[-1])
    term["tolerance"] = {"rule": "percent", "value": 1}
    with pytest.raises(BasisCheckError) as caught:
        parse_terms([term])
    assert caught.value.problems == (
        "terms.0.tolerance: a tolerance rule is relative or absolute, not 'percent'",
    )
    term["tolerance"] = {"rule": "relative", "factor": 0, "of": term["read"]}
    with pytest.raises(BasisCheckError) as caught:
        parse_terms([term])
    assert caught.value.problems == (
        "terms.0.tolerance.factor: Input should be greater than 0",
    )


def test_term_ids_are_unique():
    with pytest.raises(BasisCheckError) as caught:
        parse_terms([CS4_TERMS[0], CS4_TERMS[0]])
    assert caught.value.problems == (
        "terms: the term ids H-101:heater:connections repeat",
    )


def test_the_keys_of_the_register_resolve_to_b_s_addresses():
    record = d0_record()
    outlet = resolve_terms(
        record, "completion.add_outlets.V-101:VapourProduct.invariant"
    )
    assert [t["id"] for t in outlet] == [
        "V-101:VapourProduct:attached",
        "V-101:VapourProduct:no_flow",
    ]
    beds = resolve_terms(record, "completion.substitute_units.R-101.invariant")
    assert len(beds) == 8


@pytest.mark.parametrize(
    ("key", "problem"),
    [
        (
            "completion.substitute_units.R-102.invariant",
            "0 items of the record are named 'completion.substitute_units.R-102'",
        ),
        (
            "completion.add_outlets.V-101.invariant",
            "0 items of the record are named 'completion.add_outlets.V-101'",
        ),
        ("completion.tears", "the record holds no 'completion.tears'"),
    ],
)
def test_a_key_the_record_does_not_hold_is_refused(key, problem):
    with pytest.raises(BasisCheckError) as caught:
        resolve_terms(d0_record(), key)
    assert caught.value.problems == (problem,)


def test_a_register_key_the_record_does_not_hold_stops_the_validator():
    record = d0_record()
    record["completion"]["add_outlets"] = []
    with pytest.raises(BasisCheckError):
        full_check(record=record)


# -- the report ---------------------------------------------------------------------------


def test_the_report_is_plain_json_with_its_triggers():
    report = full_check({**BASE_READS, ("R-101 Bed 2", "HeatFlow"): 12.5})
    data = json.loads(json.dumps(report.as_json()))
    assert list(data) == ["validator", "inputs", "verdict", "checks", "not_checked"]
    assert data["verdict"] == "stop"
    assert data["checks"]["design_alternative:R-101:bed_volumes"] == [
        {
            "trigger": None,
            "status": "passed",
            "found": "no trigger of C3.1 concerns this entry",
        }
    ]
    beds = data["checks"]["representation:R-101:two_beds"][0]
    assert list(beds) == ["trigger", "status", "found", "question"]
    # each check is a valid check of the register's model
    for entry_id, check in data["checks"].items():
        register_data = load_json(REGISTER)
        entry = next((e for e in register_data["entries"] if e["id"] == entry_id), None)
        entry["check"] = check
        parse_register({"entries": [entry]})


def test_the_verdict_is_stop_before_unknown_before_pass():
    unknown = {**BASE_READS, ("V-101 Vent", "MolarFlow"): SENTINEL}
    assert full_check(unknown).verdict == "unknown"
    both = {**unknown, ("R-101 Bed 2", "HeatFlow"): 12.5}
    assert full_check(both).verdict == "stop"
    assert full_check().verdict == "pass"


def test_the_report_records_its_inputs():
    record = input_record(BASIS)
    assert record.sha256 == hashlib.sha256(BASIS.read_bytes()).hexdigest()
    report = validate(basis(), register(), void_fractions=BEDS, inputs=[record])
    assert report.as_json()["inputs"] == [{"path": str(BASIS), "sha256": record.sha256}]


def test_the_validator_writes_nothing(tmp_path, monkeypatch):
    before = {p: p.read_bytes() for p in INPUTS.iterdir()}
    monkeypatch.chdir(tmp_path)
    full_check()
    assert list(tmp_path.iterdir()) == []
    assert {p: p.read_bytes() for p in INPUTS.iterdir()} == before


def test_a_reader_that_returns_no_number_is_refused():
    reads = {**BASE_READS, ("V-101 Vent", "MolarFlow"): "0.0"}
    with pytest.raises(BasisCheckError) as caught:
        full_check(reads)
    assert caught.value.problems == (
        "stream 'V-101 Vent', member MolarFlow: the read is not a number ('0.0')",
    )


def test_a_component_read_with_an_unknown_component_is_unknown():
    read = Read(
        object="stream",
        name="Heated Feed",
        member="ComponentMolarFlowValue",
        unit="kgmole/h",
        components=("Toluene", "Benzene"),
    )
    term = parse_terms(
        [
            {
                "id": "x:y:aromatics",
                "kind": "read",
                "form": "positive",
                "read": read.model_dump(exclude_none=True),
                "when": ["base_case"],
            }
        ]
    )[0]
    case = FakeCase(
        {
            ("Heated Feed", "ComponentMolarFlowValue"): {
                "Toluene": SENTINEL,
                "Benzene": 7.68,
            }
        }
    )
    assert check_term(term, case, None).status == "unknown"


# -- the contract with session B's completion.py -------------------------------------------


def test_the_frozen_terms_are_terms_of_completion_py():
    completion = pytest.importorskip("sketch2sim.optim.completion")
    for prefix in ("H-101", "R-101", "V-101"):
        completion.check_invariant([t for t in CS4_TERMS if t["id"].startswith(prefix)])
    factors = {
        t["tolerance"]["factor"]
        for t in CS4_TERMS
        if (t.get("tolerance") or {}).get("rule") == "relative"
    }
    assert factors == {completion.RELATIVE_TOLERANCE}


# -- the review of 2026-11-27 ------------------------------------------------------------


def test_an_empty_term_list_is_not_checked():
    record = d0_record()
    record["completion"]["substitute_units"][1]["invariant"] = []
    report = full_check(record=record)
    assert items(report, "representation:R-101:two_beds") == [(None, "not_checked")]
    assert report.checks["representation:R-101:two_beds"][0].found == (
        "the record holds no terms at completion.substitute_units.R-101.invariant"
    )


@pytest.mark.parametrize(
    "void_fractions",
    [
        {"R-101": {"R-101 Bed 1": 7}},
        {"R-102": {"Bed": -3}},
        {"R-101": 1},
        {"R-101": [1, 1]},
    ],
)
def test_every_void_fraction_given_is_checked(void_fractions):
    with pytest.raises(BasisCheckError):
        validate(basis(rate_basis="unknown"), register(), void_fractions=void_fractions)


def test_an_unknown_rate_basis_has_no_mismatch():
    kinetics = basis(rate_basis="unknown").reaction("HDA").kinetics
    assert rate_basis_mismatches(kinetics, None) == ()


@pytest.mark.parametrize("raw", [None, SENTINEL])
def test_a_whole_component_read_that_is_unknown_is_unknown(raw):
    term = {
        "id": "x:y:aromatics",
        "kind": "read",
        "form": "positive",
        "read": {
            "object": "stream",
            "name": "Heated Feed",
            "member": "ComponentMolarFlowValue",
            "unit": "kgmole/h",
            "components": ["Toluene", "Benzene"],
        },
        "when": ["base_case"],
    }
    case = FakeCase({("Heated Feed", "ComponentMolarFlowValue"): raw})
    assert check_term(term, case, None).status == "unknown"
    none_inside = FakeCase(
        {("Heated Feed", "ComponentMolarFlowValue"): {"Toluene": None, "Benzene": 7.68}}
    )
    assert check_term(term, none_inside, None).status == "unknown"


@pytest.mark.parametrize("name", ["R-101 Bed 2 Inlet", "Quench Gas"])
def test_a_balance_with_an_unknown_read_is_unknown(name):
    reads = {**BASE_READS, (name, "MolarFlow"): SENTINEL}
    term = _term("R-101:quench_mixer:balance")
    assert check_term(term, FakeCase(reads), OPERATIONS).status == "unknown"


def test_the_reads_of_a_term_share_one_unit():
    balance = copy.deepcopy(next(t for t in CS4_TERMS if t["form"] == "balance"))
    balance["parts"][1]["unit"] = "kg/h"
    with pytest.raises(BasisCheckError) as caught:
        parse_terms([balance])
    assert caught.value.problems == (
        "terms.0: the reads of the term 'R-101:quench_mixer:balance' must share the "
        "unit 'kgmole/h', not 'kg/h'",
    )
    outlet = copy.deepcopy(CS4_TERMS[-1])
    outlet["tolerance"]["of"]["unit"] = "kg/h"
    with pytest.raises(BasisCheckError):
        parse_terms([outlet])


def test_a_balance_whose_parts_overflow_is_refused():
    reads = {
        **BASE_READS,
        ("R-101 Bed 1 Outlet", "MolarFlow"): 1e308,
        ("Quench Gas", "MolarFlow"): 1e308,
    }
    with pytest.raises(BasisCheckError) as caught:
        check_term(_term("R-101:quench_mixer:balance"), FakeCase(reads), OPERATIONS)
    assert caught.value.problems == (
        "R-101:quench_mixer:balance: the parts of the balance sum to more than a float "
        "holds",
    )


@pytest.mark.parametrize(
    ("key", "value", "problem"),
    [
        (
            "energy",
            "Q-H-101",
            "energy of 'H-101 Feed Heater' must be a list of names, not 'Q-H-101'",
        ),
        (
            "feeds",
            "AB",
            "feeds of 'H-101 Feed Heater' must be a list of names, not 'AB'",
        ),
        (
            "feeds",
            {"A": 1},
            "feeds of 'H-101 Feed Heater' must be a list of names, not {'A': 1}",
        ),
        (
            "feeds",
            [{"name": "A"}],
            "feeds of 'H-101 Feed Heater' must hold names, not [{'name': 'A'}]",
        ),
        (
            "ports",
            {"FeedStream": None},
            "the port FeedStream of 'H-101 Feed Heater' must be a list of names, not None",
        ),
        (
            "ports",
            ["FeedStream"],
            "ports of 'H-101 Feed Heater' must map a port to streams",
        ),
    ],
)
def test_a_bad_reading_of_the_case_is_refused(key, value, problem):
    operations = copy.deepcopy(OPERATIONS)
    operations["H-101 Feed Heater"][key] = value
    with pytest.raises(BasisCheckError) as caught:
        full_check(operations=operations)
    assert caught.value.problems == (problem,)


def test_bad_shapes_of_input_are_refused_with_the_module_s_error():
    with pytest.raises(BasisCheckError):
        validate(basis(), register(), void_fractions=BEDS, range_reads={"R-101": []})
    with pytest.raises(BasisCheckError):
        validate(basis(), register(), void_fractions=BEDS, inputs=["design_basis.json"])
    with pytest.raises(BasisCheckError) as caught:
        validate(basis(), register(), void_fractions=BEDS, d0_record={"completion": []})
    assert caught.value.problems == ("the record's completion block must be an object",)
    with pytest.raises(BasisCheckError) as caught:
        check_term(3, None, None)
    assert caught.value.problems == ("a term must be an object, not int",)


def test_a_term_given_as_data_is_validated_first():
    assert check_term(CS4_TERMS[0], None, OPERATIONS).status == "passed"
    with pytest.raises(BasisCheckError) as caught:
        parse_terms([3])
    assert caught.value.problems == ("terms.0: must be an object, not int",)
    bad = {**CS4_TERMS[-1], "tolerance": "relative"}
    with pytest.raises(BasisCheckError) as caught:
        parse_terms([bad])
    assert caught.value.problems == ("terms.0.tolerance: must be an object, not str",)


def test_a_bad_range_read_lists_each_problem_plainly():
    fitted = ranged_basis().reaction("HDA").kinetics.nominal_set.fitted_range
    reads = {**STATE_READS, "temperature": [{"object": "stream", "name": "x"}]}
    with pytest.raises(BasisCheckError) as caught:
        range_exceeded(fitted, reads, state_case(800, 800, 1))
    prefix = "a read that stands for the temperature is not a read of the catalogue: "
    assert caught.value.problems == (
        prefix + "member: Field required",
        prefix + "unit: Field required",
    )
    bad = {**_read("x", "Temperature", "C"), "components": []}
    with pytest.raises(BasisCheckError) as caught:
        range_exceeded(
            fitted, {**STATE_READS, "temperature": [bad]}, state_case(1, 1, 1)
        )
    assert caught.value.problems == (
        prefix + "components: must name at least one component",
    )


def test_items_are_named_by_strings_only_and_tuples_are_lists():
    record = {
        "completion": {"substitute_units": ({"unit_id": "R-101", "invariant": []},)}
    }
    assert resolve_terms(record, "completion.substitute_units.R-101.invariant") == []
    record = {"completion": {"substitute_units": [{"unit_id": None, "invariant": []}]}}
    with pytest.raises(BasisCheckError) as caught:
        resolve_terms(record, "completion.substitute_units.None.invariant")
    assert caught.value.problems == (
        "0 items of the record are named 'completion.substitute_units.None'",
    )
    record = {
        "completion": {"substitute_units": [{"unit_id": "R-101"}, {"unit_id": "R-101"}]}
    }
    with pytest.raises(BasisCheckError) as caught:
        resolve_terms(record, "completion.substitute_units.R-101")
    assert caught.value.problems == (
        "2 items of the record are named 'completion.substitute_units.R-101'",
    )


def test_a_reaction_name_with_a_colon_is_named_in_the_error():
    data = load_json(BASIS)
    data["reactions"][0]["name"] = "HDA:1"
    with pytest.raises(BasisCheckError) as caught:
        validate(parse_design_basis(data), register(), void_fractions=BEDS)
    assert caught.value.problems == (
        "the reaction name 'HDA:1' holds a colon, so no register entry can name it "
        "(<class>:<object>:<key>)",
    )


def test_the_ranges_of_the_other_sets_are_reported_only():
    data = load_json(BASIS)
    sets = data["reactions"][0]["kinetics"]["parameter_sets"]
    other = copy.deepcopy(sets[0])
    other["id"] = "luyben_2002"
    other["fitted_range"] = LUYBEN_LIKE
    sets.append(other)
    report = validate(parse_design_basis(data), register(), void_fractions=BEDS)
    assert items(report, KINETICS_ID) == [("basis_unknown", "accepted")]
    assert [n.reason for n in report.not_checked if n.entry == KINETICS_ID] == [
        "range_exceeded_at_base: the fitted range of the set luyben_2002, which is "
        "not the nominal set, is reported only (point 5)"
    ]


def test_the_report_s_checks_are_read_only():
    report = full_check()
    with pytest.raises(TypeError):
        report.checks["x"] = ()


# -- the review of 2026-11-28 (session E, of session C's round-2 fixes) -------------------


def _prose_only_register():
    data = load_json(REGISTER)
    data["entries"] = [
        e for e in data["entries"] if not isinstance(e.get("invariant"), dict)
    ]
    return parse_register(data)


@pytest.mark.parametrize(
    ("record", "problem"),
    [
        ({"completion": []}, "the record's completion block must be an object"),
        ({"completion": ""}, "the record's completion block must be an object"),
        (
            {"completion": {"substitute_units": {}}},
            "the record's completion.substitute_units must be a list",
        ),
        (
            {"completion": {"add_outlets": ""}},
            "the record's completion.add_outlets must be a list",
        ),
    ],
)
def test_a_completion_block_of_the_wrong_type_is_refused_even_when_empty(
    record, problem
):
    with pytest.raises(BasisCheckError) as caught:
        validate(basis(), _prose_only_register(), void_fractions=BEDS, d0_record=record)
    assert caught.value.problems == (problem,)


@pytest.mark.parametrize(
    ("given", "problem"),
    [
        ({"void_fractions": [1]}, "void_fractions must map a reactor to its beds"),
        ({"range_reads": [1]}, "range_reads must map a reactor to its states"),
        (
            {"range_reads": {"R-101": 3}},
            "the range reads of 'R-101' must map each state to its reads",
        ),
        (
            {"range_reads": {"R-101": {"temperature": 3}}},
            "the reads that stand for the temperature must be a list",
        ),
        ({"operations": [1]}, "the case read back must map each operation's name"),
        ({"operations": {"x": 3}}, "the reading of 'x' must be an object"),
    ],
)
def test_an_input_of_the_wrong_shape_is_refused_with_the_module_s_error(given, problem):
    with pytest.raises(BasisCheckError) as caught:
        validate(basis(), register(), **{"void_fractions": BEDS, **given})
    assert caught.value.problems == (problem,)


def test_an_unknown_rate_basis_still_checks_every_void_fraction_given():
    kinetics = basis(rate_basis="unknown").reaction("HDA").kinetics
    with pytest.raises(BasisCheckError) as caught:
        rate_basis_mismatches(kinetics, {"R-101": {"B": 7}})
    assert caught.value.problems == (
        "the void fraction of 'B' must be a number in (0, 1], not 7",
    )


def test_with_only_other_ranges_nothing_is_said_to_lie_inside_a_range():
    fitted = {
        "other": [{"quantity": "H2 to toluene ratio", "min": 2, "unit": "mol/mol"}],
        "note": "illustrative (test only)",
    }
    report = validate(
        ranged_basis(fitted),
        register(),
        void_fractions=BEDS,
        reader=state_case(600.0, 650.0, 1.0),
    )
    (item,) = report.checks[KINETICS_ID]
    assert (item.trigger, item.status) == (None, "not_checked")
    assert "lies inside" not in item.found


def test_a_report_deep_copies_and_pickles():
    report = full_check()
    assert copy.deepcopy(report) == report
    assert pickle.loads(pickle.dumps(report)) == report
    assert report.model_copy(deep=True).as_json() == report.as_json()


def test_a_bad_input_record_lists_each_problem_plainly():
    with pytest.raises(BasisCheckError) as caught:
        validate(
            basis(),
            register(),
            void_fractions=BEDS,
            inputs=[{"path": " ", "sha256": "x"}],
        )
    prefix = (
        "an input is a record of a path and its sha256 (input_record), not "
        "{'path': ' ', 'sha256': 'x'}: "
    )
    assert caught.value.problems == (
        prefix + "path: must not be blank",
        prefix + "sha256: String should match pattern '^[0-9a-f]{64}$'",
    )
