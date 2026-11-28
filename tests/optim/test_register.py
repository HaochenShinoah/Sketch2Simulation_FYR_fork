"""Tests of the register of modelling choices (``sketch2sim.optim.register``).

The cs4 file is the first version of the hand-written register of M1
(``tests/optim/fixtures/cs4_inputs/modelling_register.json``), which renders the cs4
example of MANIFEST_SCHEMAS.md section 13 with the renderings Haochen approved on
2026-11-27 (the brief of the basis check, points 1, 3, 6 and 7).
"""

from __future__ import annotations

import copy
import pickle
from pathlib import Path
from typing import Any

import pytest
from pydantic import ValidationError

from sketch2sim.optim.design_basis import load_json
from sketch2sim.optim.register import (
    BASIS_UNKNOWN_FIELDS,
    CLASSES,
    KINETICS_TRIGGERS,
    STATUSES,
    TRIGGERS,
    Decision,
    InvariantRef,
    RegisterError,
    kinetics_entry_id,
    load_register,
    parse_register,
    question_id,
)

CS4 = Path(__file__).parent / "fixtures" / "cs4_inputs" / "modelling_register.json"
KINETICS_ID = "uncertain_physics:HDA:kinetics"

CS4_IDS = (
    "uncertain_physics:HDA:kinetics",
    "representation:H-101:substitute_units",
    "representation:R-101:two_beds",
    "representation:V-103:letdown",
    "representation:V-101:add_outlets",
    "design_alternative:T-101:condenser_temperature",
    "uncertain_physics:T-101:tray_efficiency",
    "uncertain_physics:Basis-1:property_package",
    "numerical_method:R-101:segments",
    "numerical_method:RCY-1:closure_order",
    "design_alternative:R-101:reactor_type",
    "design_alternative:R-101:bed_volumes",
    "design_alternative:T-101:T101_N",
)


def cs4() -> dict[str, Any]:
    return load_json(CS4)


def entry_of(data: dict[str, Any], entry_id: str) -> dict[str, Any]:
    return next(e for e in data["entries"] if e["id"] == entry_id)


def refused(data: Any) -> tuple[str, ...]:
    with pytest.raises(RegisterError) as caught:
        parse_register(data)
    return caught.value.problems


def one_entry(**fields: Any) -> dict[str, Any]:
    """A register of one entry: the cs4 entry of the given id, with fields set."""
    entry_id = fields.pop("base", KINETICS_ID)
    entry = copy.deepcopy(entry_of(cs4(), entry_id))
    for key, value in fields.items():
        if value is None:
            entry.pop(key, None)
        else:
            entry[key] = value
    return {"entries": [entry]}


def accept(**fields: Any) -> dict[str, Any]:
    decision = {
        "kind": "accept",
        "trigger": "basis_unknown",
        "parameter_set": "turton_problem_13_11",
        "fields": ["fitted_range"],
        "reason": "a reason",
        "provenance": "user",
    }
    for key, value in fields.items():
        if value is None:
            decision.pop(key, None)
        else:
            decision[key] = value
    return decision


# -- the cs4 file ----------------------------------------------------------------------


def test_the_cs4_register_holds_the_entries_of_the_example():
    register = load_register(CS4)
    assert tuple(e.id for e in register.entries) == CS4_IDS
    assert {e.class_ for e in register.entries} == set(CLASSES)


def test_the_cs4_register_records_the_acceptance_of_basis_unknown():
    decision = load_register(CS4).entry(KINETICS_ID).decision
    assert decision.kind == "accept"
    assert decision.trigger == "basis_unknown"
    assert decision.parameter_set == "turton_problem_13_11"
    assert decision.fields == ("fitted_range",)
    assert decision.provenance == "user"
    assert "Yes, accept it" in decision.reason


def test_no_other_cs4_entry_holds_a_decision():
    register = load_register(CS4)
    assert [e.id for e in register.entries if e.decision] == [KINETICS_ID]


def test_the_tracked_cs4_register_holds_no_check():
    # C3.1 writes checks only into its report at M1 (point 7).
    assert all("check" not in e for e in cs4()["entries"])
    assert all(e.check is None for e in load_register(CS4).entries)


def test_the_cs4_representations_point_to_d0_s_terms():
    register = load_register(CS4)
    pointers = {
        e.id: e.invariant
        for e in register.entries
        if isinstance(e.invariant, InvariantRef)
    }
    assert {i: (p.file, p.key) for i, p in pointers.items()} == {
        "representation:H-101:substitute_units": (
            "d0_record.json",
            "completion.substitute_units.H-101.invariant",
        ),
        "representation:R-101:two_beds": (
            "d0_record.json",
            "completion.substitute_units.R-101.invariant",
        ),
        "representation:V-101:add_outlets": (
            "d0_record.json",
            "completion.add_outlets.V-101:VapourProduct.invariant",
        ),
    }
    assert register.entry("representation:V-103:letdown").invariant == (
        "adiabatic, no work"
    )


def test_entries_that_wait_for_the_oracle_leave_their_gap_out():
    # Point 3: left out, not written with nulls; the statement says what waits.
    register = load_register(CS4)
    for entry_id in (
        "design_alternative:R-101:bed_volumes",
        "design_alternative:T-101:T101_N",
    ):
        entry = register.entry(entry_id)
        assert entry.reference_gap is None
        assert "is not written in this first version" in entry.statement
    assert all(e.reference_gap is None for e in register.entries)


def test_the_cs4_alternatives_name_what_they_need():
    register = load_register(CS4)
    needs = {
        e.id: [a.needs for a in e.alternatives]
        for e in register.entries
        if e.alternatives
    }
    assert needs["uncertain_physics:T-101:tray_efficiency"] == ["E2"]
    assert needs["uncertain_physics:Basis-1:property_package"] == ["HYSYS"]
    assert needs["design_alternative:T-101:T101_N"] == ["HYSYS", "HYSYS"]


# -- names and constants -----------------------------------------------------------------


def test_the_closed_lists():
    assert TRIGGERS == (
        "regime_mismatch",
        "rate_basis_mismatch",
        "basis_unknown",
        "range_exceeded_at_base",
        "invariant_failed",
    )
    assert KINETICS_TRIGGERS == TRIGGERS[:4]
    assert STATUSES == ("passed", "accepted", "stop", "unknown", "not_checked")
    assert BASIS_UNKNOWN_FIELDS == ("regime", "rate_basis", "catalyst", "fitted_range")


def test_the_ids_of_a_question_and_of_a_law_s_entry():
    assert question_id(KINETICS_ID) == (
        "C3.1:modelling_register:entries.uncertain_physics:HDA:kinetics"
    )
    assert kinetics_entry_id("HDA") == KINETICS_ID


def test_the_register_looks_entries_up_by_id():
    register = load_register(CS4)
    assert register.get("representation:R-101:two_beds").object == "R-101"
    assert register.get("representation:R-101:quench_at_inlet") is None
    with pytest.raises(KeyError):
        register.entry("representation:R-101:quench_at_inlet")


# -- acceptance matching (point 1) ---------------------------------------------------------


@pytest.mark.parametrize(
    ("trigger", "parameter_set", "parts", "covered"),
    [
        ("basis_unknown", "turton_problem_13_11", ["fitted_range"], True),
        ("basis_unknown", "turton_problem_13_11", [], True),
        ("basis_unknown", "turton_problem_13_11", ["fitted_range", "catalyst"], False),
        ("basis_unknown", "turton_problem_13_11", ["catalyst"], False),
        ("basis_unknown", "luyben_2002", ["fitted_range"], False),
        ("basis_unknown", None, ["fitted_range"], False),
        ("range_exceeded_at_base", "turton_problem_13_11", ["fitted_range"], False),
        ("basis_unknown", "Turton_Problem_13_11", ["fitted_range"], False),
    ],
)
def test_an_acceptance_covers_its_trigger_on_its_set_and_its_fields_only(
    trigger, parameter_set, parts, covered
):
    decision = load_register(CS4).entry(KINETICS_ID).decision
    assert decision.covers(trigger, parameter_set, parts) is covered


def test_an_acceptance_of_an_invariant_covers_its_terms():
    decision = Decision.model_validate(
        accept(
            trigger="invariant_failed",
            parameter_set=None,
            fields=["V-101:VapourProduct:no_flow"],
        )
    )
    assert decision.covers("invariant_failed", None, ["V-101:VapourProduct:no_flow"])
    assert not decision.covers("invariant_failed", None, ["R-101:bed_1:adiabatic"])


def test_an_acceptance_of_a_mismatch_lists_no_fields():
    decision = Decision.model_validate(accept(trigger="regime_mismatch", fields=None))
    assert decision.fields == ()
    assert decision.covers("regime_mismatch", "turton_problem_13_11", [])


@pytest.mark.parametrize(
    ("fields", "problem"),
    [
        (
            {"parameter_set": None},
            "an acceptance of basis_unknown names its parameter_set, the set it covers",
        ),
        (
            {"trigger": "invariant_failed"},
            "an acceptance of invariant_failed names no parameter_set",
        ),
        ({"fields": []}, "an acceptance of basis_unknown lists the fields it covers"),
        ({"fields": None}, "an acceptance of basis_unknown lists the fields it covers"),
        (
            {"fields": ["fitted_range", "orders"]},
            "fields orders are not fields basis_unknown reads (regime, rate_basis, "
            "catalyst, fitted_range)",
        ),
        (
            {"trigger": "rate_basis_mismatch"},
            "an acceptance of rate_basis_mismatch lists no fields",
        ),
        (
            {"trigger": "range_exceeded_at_base", "fields": ["temperature", "T.max"]},
            "fields temperature, T.max are not range slots such as temperature.max",
        ),
    ],
)
def test_a_decision_that_does_not_name_what_it_covers_is_refused(fields, problem):
    problems = refused(one_entry(decision=accept(**fields)))
    assert problems == (f"entries.0.decision: {problem}",)


def test_an_acceptance_of_a_range_names_its_slots():
    decision = Decision.model_validate(
        accept(
            trigger="range_exceeded_at_base",
            fields=["temperature.min", "pressure.max", "other.H2 ratio.min"],
        )
    )
    assert decision.covers(
        "range_exceeded_at_base", "turton_problem_13_11", ["temperature.min"]
    )


@pytest.mark.parametrize(
    ("slot", "value"),
    [("kind", "reject"), ("provenance", "lit:x"), ("trigger", "no_flow")],
)
def test_a_decision_is_an_acceptance_by_the_user(slot, value):
    (problem,) = refused(one_entry(decision=accept(**{slot: value})))
    assert problem.startswith(f"entries.0.decision.{slot}: Input should be ")


def test_a_kinetics_trigger_is_accepted_only_on_the_entry_of_a_rate_law():
    data = one_entry(base="uncertain_physics:T-101:tray_efficiency", decision=accept())
    assert refused(data) == (
        "entries.0: basis_unknown is found on the entry of a rate law "
        "(uncertain_physics:<reaction>:kinetics), not on this entry",
    )


def test_an_invariant_is_accepted_only_on_a_representation_entry():
    decision = accept(trigger="invariant_failed", parameter_set=None, fields=["x:y:z"])
    assert refused(one_entry(decision=decision)) == (
        "entries.0: invariant_failed is found on a representation entry, not on this "
        "entry",
    )
    on_outlet = one_entry(base="representation:V-101:add_outlets", decision=decision)
    parse_register(on_outlet)


# -- ids, classes and invariants ---------------------------------------------------------


@pytest.mark.parametrize(
    ("entry_id", "problem"),
    [
        (
            "uncertain_physics:HDA",
            "id 'uncertain_physics:HDA' is not <class>:<object>:<key>, with no colon "
            "in the object or the key",
        ),
        (
            "uncertain_physics:HDA:kinetics:nominal",
            "id 'uncertain_physics:HDA:kinetics:nominal' is not "
            "<class>:<object>:<key>, with no colon in the object or the key",
        ),
        (
            "uncertain_physics:HDA: ",
            "id 'uncertain_physics:HDA: ' is not <class>:<object>:<key>, with no colon "
            "in the object or the key",
        ),
        (
            "representation:HDA:kinetics",
            "id 'representation:HDA:kinetics' must begin with its class and object, "
            "uncertain_physics:HDA:",
        ),
        (
            "uncertain_physics:R-101:kinetics",
            "id 'uncertain_physics:R-101:kinetics' must begin with its class and "
            "object, uncertain_physics:HDA:",
        ),
    ],
)
def test_an_id_is_class_object_and_key(entry_id, problem):
    assert refused(one_entry(id=entry_id, decision=None)) == (f"entries.0: {problem}",)


def test_an_unknown_class_is_refused():
    (problem,) = refused(one_entry(**{"class": "physics"}, decision=None))
    assert problem.startswith("entries.0.class: Input should be ")


def test_ids_are_unique():
    data = cs4()
    data["entries"].append(copy.deepcopy(data["entries"][1]))
    assert refused(data) == (
        "entries repeat the ids representation:H-101:substitute_units",
    )


def test_a_representation_holds_its_invariant_and_only_a_representation_does():
    data = one_entry(base="representation:R-101:two_beds", invariant=None)
    assert refused(data) == ("entries.0: a representation entry holds its invariant",)
    data = one_entry(invariant="the beds stay adiabatic")
    assert refused(data) == (
        "entries.0: only a representation entry holds an invariant",
    )


@pytest.mark.parametrize(
    ("invariant", "problem"),
    [
        (
            {"file": "spec_manifest.json", "key": "completion.substitute_units.R-101"},
            "entries.0.invariant.file: Input should be 'd0_record.json'",
        ),
        (
            {"file": "d0_record.json", "key": " "},
            "entries.0.invariant.key: must not be blank",
        ),
        (
            {"file": "d0_record.json", "key": "k", "terms": []},
            "entries.0.invariant.terms: Extra inputs are not permitted",
        ),
        (" ", "entries.0.invariant: must not be blank"),
    ],
)
def test_an_invariant_is_a_pointer_to_d0_s_terms_or_prose(invariant, problem):
    data = one_entry(base="representation:R-101:two_beds", invariant=invariant)
    assert refused(data) == (problem,)


# -- alternatives, reference gaps and checks ------------------------------------------------


def test_an_alternative_needs_hysys_or_e2():
    data = one_entry(alternatives=[{"statement": "x", "needs": "the reactor module"}])
    (problem,) = refused(data)
    assert problem.startswith("entries.0.alternatives.0.needs: Input should be ")


def test_alternatives_are_always_written():
    assert refused(one_entry(alternatives=None)) == (
        "entries.0.alternatives: Field required",
    )


GAP = {"quantity": "q", "model": "m", "reference": "r"}


@pytest.mark.parametrize(
    "gap",
    [
        {**GAP, "explanation": "e", "evidence": "a probe"},
        {**GAP, "label": "unexplained"},
        {**GAP, "label": "unexplained", "explanation": "partly", "evidence": "x"},
        {**GAP, "label": "by_construction", "explanation": "e", "evidence": "x"},
    ],
)
def test_a_reference_gap_is_explained_or_labelled(gap):
    data = one_entry(base="design_alternative:R-101:bed_volumes", reference_gap=gap)
    assert parse_register(data).entries[0].reference_gap.quantity == "q"


@pytest.mark.parametrize(
    ("gap", "problem"),
    [
        ({**GAP, "explanation": "e"}, "an explanation needs its evidence"),
        (GAP, "a gap needs an explanation, or the label unexplained"),
        (
            {**GAP, "label": "by_construction"},
            "a gap needs an explanation, or the label unexplained",
        ),
    ],
)
def test_a_reference_gap_without_its_explanation_is_refused(gap, problem):
    data = one_entry(base="design_alternative:R-101:bed_volumes", reference_gap=gap)
    assert refused(data) == (f"entries.0.reference_gap: {problem}",)


def test_a_check_is_a_list_of_items():
    check = [
        {"trigger": "basis_unknown", "status": "accepted", "found": "f"},
        {
            "trigger": "regime_mismatch",
            "status": "stop",
            "found": "f",
            "question": question_id(KINETICS_ID),
        },
    ]
    entry = parse_register(one_entry(check=check)).entries[0]
    assert [i.status for i in entry.check] == ["accepted", "stop"]
    nothing = [{"trigger": None, "status": "not_checked", "found": "no base case"}]
    (item,) = parse_register(one_entry(check=nothing)).entries[0].check
    assert (item.trigger, item.status) == (None, "not_checked")


@pytest.mark.parametrize(
    ("item", "problem"),
    [
        (
            {"trigger": None, "status": "stop", "found": "f"},
            "entries.0.check.0: an item with no trigger is passed or not_checked, "
            "not stop",
        ),
        (
            {"trigger": "basis_unknown", "status": "passed", "found": "f"},
            "entries.0.check.0: an item that names a trigger is accepted, stop or "
            "unknown, not passed",
        ),
        (
            {"trigger": "basis_unknown", "status": "not_checked", "found": "f"},
            "entries.0.check.0: an item that names a trigger is accepted, stop or "
            "unknown, not not_checked",
        ),
        (
            {"trigger": "basis_unknown", "status": "stop", "found": "f"},
            "entries.0.check.0: an item holds its question id when, and only when, it "
            "is stop",
        ),
        (
            {
                "trigger": "basis_unknown",
                "status": "accepted",
                "found": "f",
                "question": "q",
            },
            "entries.0.check.0: an item holds its question id when, and only when, it "
            "is stop",
        ),
        (
            {
                "trigger": "basis_unknown",
                "status": "stop",
                "found": "f",
                "question": question_id("representation:R-101:two_beds"),
            },
            "entries.0: check: the question id of this entry is "
            "'C3.1:modelling_register:entries.uncertain_physics:HDA:kinetics', not "
            "'C3.1:modelling_register:entries.representation:R-101:two_beds'",
        ),
    ],
)
def test_a_bad_check_item_is_refused(item, problem):
    assert refused(one_entry(check=[item])) == (problem,)


# -- the file ----------------------------------------------------------------------------


@pytest.mark.parametrize(
    ("data", "problem"),
    [
        ([], "a register must be an object, not list"),
        ({}, "entries: Field required"),
        ({"entries": [], "version": 1}, "version: Extra inputs are not permitted"),
        ({"entries": {}}, "entries: must be a list, not dict"),
    ],
)
def test_a_register_that_is_not_an_object_of_entries_is_refused(data, problem):
    assert refused(data) == (problem,)


def test_an_unknown_slot_of_an_entry_is_refused():
    assert refused(one_entry(owner="C3")) == (
        "entries.0.owner: Extra inputs are not permitted",
    )


def test_the_reader_refuses_a_key_twice(tmp_path):
    path = tmp_path / "modelling_register.json"
    path.write_text('{"entries": [], "entries": []}', encoding="utf-8")
    with pytest.raises(RegisterError) as caught:
        load_register(path)
    assert caught.value.problems == (
        f"{path}: the key 'entries' appears twice in one object",
    )


def test_the_model_is_immutable_and_round_trips():
    register = load_register(CS4)
    with pytest.raises(ValidationError):
        register.entries[0].statement = "another"
    dumped = register.model_dump(mode="json", by_alias=True, exclude_none=True)
    assert dumped == cs4()
    assert parse_register(dumped) == register


def test_an_acceptance_names_each_field_once():
    problems = refused(
        one_entry(decision=accept(fields=["fitted_range", "fitted_range"]))
    )
    assert problems == ("entries.0.decision.fields: names fitted_range more than once",)


# -- the review of 2026-11-28 (session E, of session C's round-2 fixes) -------------------

_ACCEPTED = {"trigger": "basis_unknown", "status": "accepted", "found": "f"}
_UNKNOWN = {"trigger": "basis_unknown", "status": "unknown", "found": "g"}
_PASSED = {"trigger": None, "status": "passed", "found": "nothing"}
_NOT_CHECKED = {"trigger": None, "status": "not_checked", "found": "no base case"}


@pytest.mark.parametrize(
    ("check", "problem"),
    [
        (
            [],
            "entries.0: check holds one item per trigger found, or one item with no "
            "trigger: it is never empty",
        ),
        (
            [_ACCEPTED, _UNKNOWN],
            "entries.0: check names the trigger basis_unknown more than once: one "
            "item per trigger found",
        ),
        (
            [_PASSED, _ACCEPTED],
            "entries.0: check holds an item with no trigger beside items that name "
            "one: that item stands alone, when nothing was found",
        ),
        (
            [_PASSED, _NOT_CHECKED],
            "entries.0: check holds one item with no trigger, not several",
        ),
    ],
)
def test_a_check_that_point_7_rules_out_is_refused(check, problem):
    assert refused(one_entry(check=check)) == (problem,)


def test_a_decision_and_an_entry_list_every_problem_apart():
    outlet = "representation:V-101:add_outlets"
    decision = accept(trigger="invariant_failed", fields=[])
    assert refused(one_entry(base=outlet, decision=decision)) == (
        "entries.0.decision: an acceptance of invariant_failed names no parameter_set",
        "entries.0.decision: an acceptance of invariant_failed lists the fields it "
        "covers",
    )
    assert refused(one_entry(base=outlet, invariant=None, decision=accept())) == (
        "entries.0: a representation entry holds its invariant",
        "entries.0: basis_unknown is found on the entry of a rate law "
        "(uncertain_physics:<reaction>:kinetics), not on this entry",
    )


def test_a_register_error_survives_pickling_and_copying():
    error = RegisterError(["one", "two"])
    for copied in (pickle.loads(pickle.dumps(error)), copy.deepcopy(error)):
        assert type(copied) is RegisterError
        assert copied.problems == ("one", "two")
    assert RegisterError("one").problems == ("one",)


def test_the_reader_refuses_a_file_that_nests_too_deeply(tmp_path):
    path = tmp_path / "deep.json"
    path.write_text("[" * 5000 + "]" * 5000, encoding="utf-8")
    with pytest.raises(RegisterError) as caught:
        load_register(path)
    assert caught.value.problems == (f"{path}: the JSON nests too deeply to be read",)
