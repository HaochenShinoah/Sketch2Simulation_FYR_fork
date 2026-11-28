"""Tests of the design basis reader (``sketch2sim.optim.design_basis``).

The cs4 file is the hand-written design basis of M1
(``tests/optim/fixtures/cs4_inputs/design_basis.json``), whose values come from
Turton's 4th edition and decision 15 (plan section 9.7). The renderings it tests were
approved by Haochen on 2026-11-27 (the brief of the basis check, points 2 and 11).
"""

from __future__ import annotations

import copy
import json
import math
import pickle
from pathlib import Path
from types import MappingProxyType
from typing import Any

import pytest
from pydantic import ValidationError

from sketch2sim.optim.design_basis import (
    SECTION_1_KEYS,
    TYPED_KEYS,
    UNTYPED_KEYS,
    DesignBasis,
    DesignBasisError,
    FittedRange,
    FrozenMap,
    load_design_basis,
    load_json,
    parse_design_basis,
)

CS4 = Path(__file__).parent / "fixtures" / "cs4_inputs" / "design_basis.json"
KINETICS = ("reactions", 0, "kinetics")
SET_0 = (*KINETICS, "parameter_sets", 0)

# A recorded range, in the form of the question example of MANIFEST_SCHEMAS.md
# section 11 (the values of the old basis's luyben_2002 lineage: 700 to 950 C, 1 atm).
A_RANGE: dict[str, Any] = {
    "temperature": {"min": 700, "max": 950, "unit": "C"},
    "pressure": {"min": 1, "max": 1, "unit": "atm"},
    "note": "lit:Zimmerman and York 1964, restated (illustrative, test only)",
}


def cs4() -> dict[str, Any]:
    return load_json(CS4)


def edited(path: tuple[Any, ...], value: Any, data: dict | None = None) -> dict:
    """A deep copy of the cs4 data (or of ``data``) with one slot set."""
    out = copy.deepcopy(cs4() if data is None else data)
    node = out
    for key in path[:-1]:
        node = node[key]
    node[path[-1]] = value
    return out


def without(path: tuple[Any, ...]) -> dict:
    out = cs4()
    node = out
    for key in path[:-1]:
        node = node[key]
    del node[path[-1]]
    return out


def refused(data: Any) -> tuple[str, ...]:
    with pytest.raises(DesignBasisError) as caught:
        parse_design_basis(data)
    return caught.value.problems


def where(path: tuple[Any, ...]) -> str:
    return ".".join(str(p) for p in path)


# -- the cs4 file ----------------------------------------------------------------------


def test_the_cs4_design_basis_holds_the_kinetics_record_of_decision_15():
    basis = load_design_basis(CS4)
    reaction = basis.reaction("HDA")
    assert reaction.type == "kinetic"
    assert reaction.stoichiometry == {
        "Toluene": -1,
        "Hydrogen": -1,
        "Benzene": 1,
        "Methane": 1,
    }
    assert reaction.base_component == "Toluene"
    kinetics = reaction.kinetics
    assert kinetics.regime == "heterogeneous_catalytic"
    assert kinetics.rate_basis == "bed_volume"
    assert kinetics.reactor.unit_id == "R-101"
    assert kinetics.reactor.catalyst is True
    assert kinetics.reactor.provenance == "user"
    assert kinetics.orders == {"Toluene": 1.0, "Hydrogen": 0.5}
    assert [s.id for s in kinetics.parameter_sets] == ["turton_problem_13_11"]
    nominal = kinetics.nominal_set
    assert nominal.id == kinetics.nominal == "turton_problem_13_11"
    assert nominal.role == "unknown"
    assert nominal.fitted_range == "unknown"
    assert nominal.constants["k0"].value == 2.833e7
    assert nominal.constants["k0"].unit == "m^1.5 kmol^-0.5 s^-1"
    assert nominal.constants["E_over_R"].value == 17814
    assert nominal.constants["E_over_R"].unit == "K"
    assert nominal.provenance.startswith(
        "lit:Turton et al., 4th edition, Problem 13.11"
    )
    assert reaction.conversion.value == 75
    assert reaction.conversion.unit == "%"


def test_the_cs4_design_basis_names_the_package_and_the_required_species():
    basis = load_design_basis(CS4)
    assert basis.property_package.name == "SRK"
    assert basis.property_package.provenance.startswith(
        "lit:Turton et al., 4th edition, section 13.5"
    )
    assert basis.components.required == ("Hydrogen", "Methane", "Benzene", "Toluene")
    assert basis.case == "Toluene Hydrodealkylation"


def test_the_cs4_file_holds_only_the_typed_keys():
    assert set(cs4()) <= set(TYPED_KEYS)
    basis = load_design_basis(CS4)
    assert all(getattr(basis, key) is None for key in UNTYPED_KEYS)


def test_the_activation_energy_of_the_cs4_law_is_turton_s():
    # Turton gives 148.1 kJ/mol for E (Problem 13.11, the value of Example 6.5).
    e_over_r = load_design_basis(CS4).reaction("HDA").kinetics.nominal_set
    e_kj_per_mol = e_over_r.constants["E_over_R"].value * 8.314462618e-3
    assert round(e_kj_per_mol, 1) == 148.1


# -- the keys of section 1 ---------------------------------------------------------------


def test_the_keys_of_section_1():
    assert SECTION_1_KEYS == (
        "case",
        "components",
        "property_package",
        "reactions",
        "source_run",
        "product",
        "feeds",
        "operating_windows",
        "utilities",
        "prices",
        "notes",
        "missing",
        "stop_rule",
        "drawing_facts",
    )


def test_an_untyped_key_of_section_1_is_kept_as_given():
    windows = [{"unit_id": "R-101", "variable": "pressure", "min": 2500, "max": 3500}]
    basis = parse_design_basis(edited(("operating_windows",), windows))
    assert basis.operating_windows == windows
    assert basis.model_dump(exclude_none=True)["operating_windows"] == windows


def test_a_key_that_section_1_does_not_name_is_refused():
    problems = refused(edited(("kinetics",), {}))
    assert problems == (
        "the keys 'kinetics' are not keys of MANIFEST_SCHEMAS.md section 1 "
        f"({', '.join(SECTION_1_KEYS)})",
    )


@pytest.mark.parametrize(
    "path",
    [
        ("components", "species"),
        ("property_package", "version"),
        ("reactions", 0, "rate"),
        (*KINETICS, "law"),
        (*KINETICS, "reactor", "bed"),
        (*SET_0, "range"),
        (*SET_0, "constants", "k0", "provenance"),
        (*SET_0, "constants", "k0", "note"),
        ("reactions", 0, "conversion", "note"),
    ],
)
def test_an_unknown_slot_inside_a_typed_part_is_refused(path):
    assert refused(edited(path, "x")) == (
        f"{where(path)}: Extra inputs are not permitted",
    )


@pytest.mark.parametrize(
    "path",
    [
        ("components",),
        ("property_package",),
        ("reactions",),
        ("components", "required"),
        ("property_package", "provenance"),
        ("reactions", 0, "stoichiometry"),
        (*KINETICS, "orders"),
        (*KINETICS, "regime"),
        (*KINETICS, "rate_basis"),
        (*KINETICS, "reactor"),
        (*KINETICS, "nominal"),
        (*KINETICS, "reactor", "catalyst"),
        (*SET_0, "role"),
        (*SET_0, "fitted_range"),
        (*SET_0, "provenance"),
    ],
)
def test_a_missing_slot_is_refused(path):
    assert refused(without(path)) == (f"{where(path)}: Field required",)


def test_case_is_optional():
    assert parse_design_basis(without(("case",))).case is None


# -- the enumerations and the word unknown ---------------------------------------------


@pytest.mark.parametrize(
    ("path", "value"),
    [
        ((*KINETICS, "regime"), "catalytic"),
        ((*KINETICS, "rate_basis"), "volume"),
        ((*SET_0, "role"), "fitted"),
        (("reactions", 0, "type"), "equilibrium"),
    ],
)
def test_a_value_outside_its_enumeration_is_refused(path, value):
    (problem,) = refused(edited(path, value))
    assert problem.startswith(f"{where(path)}: Input should be ")


@pytest.mark.parametrize(
    ("path", "value"),
    [
        ((*KINETICS, "regime"), "unknown"),
        ((*KINETICS, "rate_basis"), "unknown"),
        ((*KINETICS, "reactor", "catalyst"), "unknown"),
        ((*KINETICS, "reactor", "catalyst"), False),
        ((*SET_0, "role"), "measured"),
    ],
)
def test_unknown_is_a_value_where_no_source_states_a_field(path, value):
    parse_design_basis(edited(path, value))


@pytest.mark.parametrize(
    ("value", "problem"),
    [
        ("true", "must be true, false or 'unknown'"),
        ("Unknown", "must be true, false or 'unknown'"),
        (1, "Input should be a valid boolean"),
        (None, "Input should be a valid boolean"),
    ],
)
def test_the_catalyst_flag_is_true_false_or_unknown(value, problem):
    path = (*KINETICS, "reactor", "catalyst")
    assert refused(edited(path, value)) == (f"{where(path)}: {problem}",)


# -- fitted ranges ------------------------------------------------------------------------


def test_a_recorded_range_is_read_with_its_slots():
    basis = parse_design_basis(edited((*SET_0, "fitted_range"), A_RANGE))
    fitted = basis.reaction("HDA").kinetics.nominal_set.fitted_range
    assert isinstance(fitted, FittedRange)
    assert (fitted.temperature.min, fitted.temperature.max) == (700, 950)
    assert fitted.temperature.unit == "C"
    assert (fitted.pressure.min, fitted.pressure.max, fitted.pressure.unit) == (
        1,
        1,
        "atm",
    )
    assert fitted.other == ()


def test_a_range_may_hold_other_quantities_and_one_sided_bounds():
    fitted_range = {
        "temperature": {"max": 950, "unit": "C"},
        "other": [{"quantity": "H2 to toluene ratio", "min": 2, "unit": "mol/mol"}],
        "note": "illustrative",
    }
    basis = parse_design_basis(edited((*SET_0, "fitted_range"), fitted_range))
    fitted = basis.reaction("HDA").kinetics.nominal_set.fitted_range
    assert fitted.temperature.min is None
    assert fitted.other[0].quantity == "H2 to toluene ratio"


@pytest.mark.parametrize(
    ("fitted_range", "problem"),
    [
        ("Unknown", "fitted_range: must be 'unknown' or a range"),
        ({**A_RANGE, "note": " "}, "fitted_range.note: must not be blank"),
        (
            {"temperature": A_RANGE["temperature"]},
            "fitted_range.note: Field required",
        ),
        (
            {"note": "a source"},
            "fitted_range: must hold a temperature, a pressure or another range",
        ),
        (
            {"temperature": {"unit": "C"}, "note": "a source"},
            "fitted_range.temperature: must hold min, max or both",
        ),
        (
            {"temperature": {"min": 950, "max": 700, "unit": "C"}, "note": "a source"},
            "fitted_range.temperature: min 950.0 lies above max 700.0",
        ),
        (
            {
                "other": [{"quantity": "temperature", "min": 1, "unit": "C"}],
                "note": "a source",
            },
            "fitted_range: other names temperature, which has its own slot "
            "(temperature, pressure)",
        ),
        (
            3,
            "fitted_range: Input should be a valid dictionary or instance of "
            "FittedRange",
        ),
    ],
)
def test_a_bad_fitted_range_is_refused(fitted_range, problem):
    problems = refused(edited((*SET_0, "fitted_range"), fitted_range))
    assert problems == (f"{where(SET_0)}.{problem}",)


# -- the record's cross-checks ----------------------------------------------------------


def test_nominal_names_a_set_of_its_record():
    problems = refused(edited((*KINETICS, "nominal"), "luyben_2002"))
    assert problems == (
        f"{where(KINETICS)}: nominal 'luyben_2002' names no set of the record "
        "(turton_problem_13_11)",
    )


def test_the_ids_of_a_record_s_sets_are_distinct():
    data = cs4()
    sets = data["reactions"][0]["kinetics"]["parameter_sets"]
    sets.append(copy.deepcopy(sets[0]))
    assert refused(data) == (
        f"{where(KINETICS)}: parameter_sets repeat the ids turton_problem_13_11",
    )


def test_every_set_of_a_record_has_the_same_constants():
    data = cs4()
    sets = data["reactions"][0]["kinetics"]["parameter_sets"]
    other = copy.deepcopy(sets[0])
    other["id"] = "another_set"
    del other["constants"]["E_over_R"]
    sets.append(other)
    assert refused(data) == (
        f"{where(KINETICS)}: the set 'another_set' lacks the constants E_over_R, which "
        "another set of the record holds: every set of a record holds the same "
        "constants",
    )


def test_the_constants_are_those_that_form_names():
    data = edited((*KINETICS, "form"), "r = A exp(-E_over_R / T) c_Toluene")
    assert refused(data) == (
        f"{where(KINETICS)}: the constants k0 are not named in form, the law in prose",
    )


def test_a_record_lists_every_problem_apart():
    data = edited((*KINETICS, "nominal"), "luyben_2002")
    data["reactions"][0]["kinetics"]["form"] = "r = A exp(-E_over_R / T)"
    data["reactions"][0]["kinetics"]["orders"] = {}
    assert refused(data) == (
        f"{where(KINETICS)}: orders must give the order of at least one component",
        f"{where(KINETICS)}: nominal 'luyben_2002' names no set of the record "
        "(turton_problem_13_11)",
        f"{where(KINETICS)}: the constants k0 are not named in form, the law in prose",
    )


def test_a_set_needs_a_constant():
    assert refused(edited((*SET_0, "constants"), {})) == (
        f"{where(SET_0)}: constants must hold at least one constant",
    )


# -- the reaction's cross-checks -------------------------------------------------------


def test_the_orders_name_species_of_the_reaction():
    data = edited((*KINETICS, "orders"), {"Toluene": 1, "Water": 0.5})
    assert refused(data) == (
        "reactions.0: kinetics.orders names Water, which are not species of the "
        "reaction",
    )


def test_the_base_component_is_a_reactant():
    assert refused(edited(("reactions", 0, "base_component"), "Benzene")) == (
        "reactions.0: base_component 'Benzene' is not a reactant of the stoichiometry",
    )


@pytest.mark.parametrize(
    ("stoichiometry", "problems"),
    [
        (
            {"Toluene": -1, "Hydrogen": 0, "Benzene": 1},
            ("stoichiometry gives Hydrogen a coefficient of 0",),
        ),
        (
            {"Toluene": -1, "Hydrogen": -1},
            ("stoichiometry must hold a reactant and a product",),
        ),
    ],
)
def test_a_stoichiometry_needs_a_reactant_and_a_product(stoichiometry, problems):
    data = edited(("reactions", 0, "stoichiometry"), stoichiometry)
    data["reactions"][0]["kinetics"]["orders"] = {"Toluene": 1}
    assert refused(data) == tuple(f"reactions.0: {p}" for p in problems)


def test_a_kinetic_reaction_needs_its_kinetics_record():
    assert refused(without(KINETICS)) == (
        "reactions.0: a kinetic reaction needs its kinetics record",
    )


def test_a_conversion_reaction_needs_its_conversion_and_may_keep_a_record():
    data = edited(("reactions", 0, "type"), "conversion")
    basis = parse_design_basis(data)
    assert basis.reaction("HDA").kinetics is not None
    del data["reactions"][0]["conversion"]
    assert refused(data) == ("reactions.0: a conversion reaction needs its conversion",)


def test_the_reactions_name_only_required_species():
    data = edited(("components", "required"), ["Hydrogen", "Methane", "Toluene"])
    assert refused(data) == (
        "the reaction 'HDA' names Benzene, which components.required does not hold",
    )


def test_reaction_names_are_distinct():
    data = cs4()
    data["reactions"].append(copy.deepcopy(data["reactions"][0]))
    assert refused(data) == ("reactions repeat the names HDA",)


@pytest.mark.parametrize(
    ("required", "problem"),
    [
        ([], "components: required must name at least one species"),
        (
            ["Hydrogen", "Methane", "Benzene", "Toluene", "benzene"],
            "components: required names Benzene, benzene more than once (compared "
            "without case)",
        ),
        ("Benzene", "components.required: must be a list, not str"),
    ],
)
def test_the_required_species_are_a_list_of_distinct_names(required, problem):
    assert refused(edited(("components", "required"), required)) == (problem,)


def test_the_basis_looks_reactions_up_by_name():
    basis = load_design_basis(CS4)
    assert basis.reaction("HDA").name == "HDA"
    with pytest.raises(KeyError):
        basis.reaction("hydrodealkylation")


# -- provenance, numbers and strings ---------------------------------------------------


@pytest.mark.parametrize(
    "value", ["user", "drawing", "drawing:hps", "workbook:run.purity_min", "lit:x"]
)
def test_a_provenance_of_the_vocabulary_is_taken(value):
    parse_design_basis(edited(("property_package", "provenance"), value))


@pytest.mark.parametrize("value", ["Turton 4th ed.", "lit:", "lit: ", "USER", "kb"])
def test_a_provenance_outside_the_vocabulary_is_refused(value):
    (problem,) = refused(edited(("property_package", "provenance"), value))
    assert problem.startswith(
        "property_package.provenance: must be a provenance of MANIFEST_SCHEMAS.md "
    )


@pytest.mark.parametrize(
    ("path", "value"),
    [
        ((*SET_0, "constants", "k0", "value"), math.inf),
        ((*SET_0, "constants", "k0", "value"), math.nan),
        ((*SET_0, "constants", "k0", "value"), True),
        ((*SET_0, "constants", "k0", "value"), "2.833e7"),
        ((*KINETICS, "orders", "Hydrogen"), math.nan),
        (("reactions", 0, "stoichiometry", "Toluene"), True),
        (("reactions", 0, "conversion", "value"), math.inf),
        ((*KINETICS, "confidence"), 1.5),
    ],
)
def test_a_number_that_is_not_a_finite_number_is_refused(path, value):
    (problem,) = refused(edited(path, value))
    assert problem.startswith(f"{where(path)}: ")


@pytest.mark.parametrize(
    "path",
    [
        ("property_package", "name"),
        (*KINETICS, "form"),
        (*KINETICS, "nominal"),
        (*SET_0, "id"),
        (*KINETICS, "reactor", "unit_id"),
    ],
)
def test_a_blank_string_is_refused(path):
    assert refused(edited(path, "  ")) == (f"{where(path)}: must not be blank",)


def test_a_design_basis_that_is_not_an_object_is_refused():
    assert refused([]) == ("a design basis must be an object, not list",)


def test_the_model_is_immutable():
    basis = load_design_basis(CS4)
    with pytest.raises(ValidationError):
        basis.property_package.name = "PengRob"
    with pytest.raises(ValidationError):
        basis.reaction("HDA").kinetics.regime = "homogeneous_gas"
    assert isinstance(basis, DesignBasis)


# -- the file ---------------------------------------------------------------------------


def test_the_reader_refuses_nan_and_a_key_twice(tmp_path):
    nan = tmp_path / "nan.json"
    nan.write_text('{"a": NaN}', encoding="utf-8")
    with pytest.raises(DesignBasisError) as caught:
        load_design_basis(nan)
    assert caught.value.problems == (f"{nan}: NaN is not a JSON number",)
    twice = tmp_path / "twice.json"
    twice.write_text('{"case": "a", "case": "b"}', encoding="utf-8")
    with pytest.raises(DesignBasisError) as caught:
        load_design_basis(twice)
    assert caught.value.problems == (
        f"{twice}: the key 'case' appears twice in one object",
    )


def test_the_reader_reads_what_was_written(tmp_path):
    path = tmp_path / "design_basis.json"
    path.write_text(json.dumps(cs4()), encoding="utf-8")
    assert load_design_basis(path) == load_design_basis(CS4)


def test_a_missing_file_raises_os_error(tmp_path):
    with pytest.raises(OSError):
        load_design_basis(tmp_path / "absent.json")


# -- the review of 2026-11-27 -------------------------------------------------------------


def test_the_keys_of_a_design_basis_are_strings():
    assert refused({1: "x"}) == ("the keys of a design basis must be strings",)


def test_an_unknown_key_hides_no_problem_of_a_known_one():
    data = edited(("reactions", 0, "base_component"), "Benzene")
    data["reactions.0"] = {}
    data[""] = 1
    data["a:b"] = 1
    assert refused(data) == (
        "the keys '', 'a:b', 'reactions.0' are not keys of MANIFEST_SCHEMAS.md "
        f"section 1 ({', '.join(SECTION_1_KEYS)})",
        "reactions.0: base_component 'Benzene' is not a reactant of the stoichiometry",
    )


def test_a_number_too_large_for_a_float_is_refused(tmp_path):
    path = tmp_path / "large.json"
    path.write_text('{"case": "x", "notes": [1e400]}', encoding="utf-8")
    with pytest.raises(DesignBasisError) as caught:
        load_design_basis(path)
    assert caught.value.problems == (f"{path}: 1e400 is too large for a float",)


def test_the_mapping_slots_are_read_only_and_untyped_values_are_copies():
    windows = [{"unit_id": "R-101", "variable": "pressure", "min": 2500}]
    data = edited(("operating_windows",), windows)
    basis = parse_design_basis(data)
    reaction = basis.reaction("HDA")
    for mapping in (
        reaction.stoichiometry,
        reaction.kinetics.orders,
        reaction.kinetics.nominal_set.constants,
    ):
        with pytest.raises(TypeError):
            mapping["Toluene"] = 0
    windows[0]["min"] = 0
    assert basis.operating_windows[0]["min"] == 2500
    assert basis.model_dump(mode="json")["reactions"][0]["stoichiometry"] == {
        "Toluene": -1.0,
        "Hydrogen": -1.0,
        "Benzene": 1.0,
        "Methane": 1.0,
    }


@pytest.mark.parametrize("name", ["catalyst", "fitted_range"])
def test_a_constant_named_like_a_tagged_slot_keeps_its_place(name):
    data = edited((*SET_0, "constants", name), {"value": "x", "unit": "u"})
    data["reactions"][0]["kinetics"]["form"] += f" {name}"
    (problem,) = refused(data)
    assert problem == (
        f"{where(SET_0)}.constants.{name}.value: Input should be a valid number"
    )


def test_other_ranges_name_each_quantity_once():
    fitted_range = {
        "other": [
            {"quantity": "H2 ratio", "min": 2, "unit": "mol/mol"},
            {"quantity": "H2 ratio", "max": 9, "unit": "mol/mol"},
        ],
        "note": "illustrative",
    }
    assert refused(edited((*SET_0, "fitted_range"), fitted_range)) == (
        f"{where(SET_0)}.fitted_range: other names H2 ratio more than once (compared "
        "without case)",
    )


# -- the review of 2026-11-28 (session E, of session C's round-2 fixes) -------------------


def test_other_ranges_are_compared_without_case_and_each_problem_is_listed_apart():
    fitted_range = {
        "temperature": {"min": 600, "unit": "C"},
        "other": [
            {"quantity": "Temperature", "max": 700, "unit": "C"},
            {"quantity": "H2 ratio", "min": 2, "unit": "mol/mol"},
            {"quantity": "h2 ratio", "max": 9, "unit": "mol/mol"},
        ],
        "note": "illustrative",
    }
    assert refused(edited((*SET_0, "fitted_range"), fitted_range)) == (
        f"{where(SET_0)}.fitted_range: other names H2 ratio, h2 ratio more than once "
        "(compared without case)",
        f"{where(SET_0)}.fitted_range: other names Temperature, which has its own "
        "slot (temperature, pressure)",
    )


def test_each_set_is_told_the_constants_it_lacks():
    data = cs4()
    sets = data["reactions"][0]["kinetics"]["parameter_sets"]
    other = copy.deepcopy(sets[0])
    other["id"] = "another_set"
    del other["constants"]["E_over_R"]
    del sets[0]["constants"]["k0"]
    sets.append(other)
    assert refused(data) == (
        f"{where(KINETICS)}: the set 'turton_problem_13_11' lacks the constants k0, "
        "which another set of the record holds: every set of a record holds the same "
        "constants",
        f"{where(KINETICS)}: the set 'another_set' lacks the constants E_over_R, which "
        "another set of the record holds: every set of a record holds the same "
        "constants",
    )


def test_a_design_basis_deep_copies_and_pickles():
    basis = load_design_basis(CS4)
    assert copy.deepcopy(basis) == basis
    assert basis.model_copy(deep=True) == basis
    assert pickle.loads(pickle.dumps(basis)) == basis
    orders = copy.deepcopy(basis.reaction("HDA").kinetics.orders)
    assert isinstance(orders, FrozenMap)
    assert orders == {"Toluene": 1.0, "Hydrogen": 0.5}
    with pytest.raises(TypeError):
        orders["Toluene"] = 2  # type: ignore[index]
    with pytest.raises(AttributeError):
        orders._data = {}  # type: ignore[misc]


def test_an_untyped_value_that_cannot_be_copied_is_refused():
    data = edited(("notes",), MappingProxyType({"a": 1}))
    assert refused(data) == (
        "notes: must be plain JSON, which can be copied (cannot pickle 'mappingproxy' "
        "object)",
    )


def _nested(depth: int) -> list[Any]:
    value: list[Any] = []
    for _ in range(depth):
        value = [value]
    return value


def test_a_value_or_a_file_that_nests_too_deeply_is_refused(tmp_path):
    assert refused(edited(("notes",), _nested(5000))) == (
        "notes: nests too deeply to be read",
    )
    path = tmp_path / "deep.json"
    path.write_text("[" * 5000 + "]" * 5000, encoding="utf-8")
    with pytest.raises(DesignBasisError) as caught:
        load_design_basis(path)
    assert caught.value.problems == (f"{path}: the JSON nests too deeply to be read",)


def test_an_integer_too_large_for_a_float_is_refused_as_1e400_is(tmp_path):
    path = tmp_path / "large.json"
    path.write_text('{"case": "x", "notes": [1' + "0" * 400 + "]}", encoding="utf-8")
    with pytest.raises(DesignBasisError) as caught:
        load_design_basis(path)
    assert caught.value.problems == (
        f"{path}: 100000000000... (401 characters) is too large for a float",
    )
    path.write_text('{"notes": [12, 1e3]}', encoding="utf-8")
    assert load_json(path) == {"notes": [12, 1000.0]}
    assert type(load_json(path)["notes"][0]) is int


def test_a_reaction_and_the_cross_checks_list_every_problem_apart():
    data = edited(("reactions", 0, "stoichiometry", "Hydrogen"), 0)
    data["reactions"][0]["base_component"] = "Benzene"
    assert refused(data) == (
        "reactions.0: stoichiometry gives Hydrogen a coefficient of 0",
        "reactions.0: base_component 'Benzene' is not a reactant of the stoichiometry",
    )
    data = cs4()
    data["reactions"].append(copy.deepcopy(data["reactions"][0]))
    data["components"]["required"] = ["Hydrogen", "Methane", "Benzene"]
    absent = "the reaction 'HDA' names Toluene, which components.required does not hold"
    assert refused(data) == ("reactions repeat the names HDA", absent, absent)


def test_a_design_basis_error_survives_pickling_and_copying():
    error = DesignBasisError(["one", "two"])
    for copied in (pickle.loads(pickle.dumps(error)), copy.deepcopy(error)):
        assert type(copied) is DesignBasisError
        assert copied.problems == ("one", "two")
    assert DesignBasisError("one").problems == ("one",)


def test_an_integer_beyond_python_s_digit_limit_is_too_large_for_a_float(tmp_path):
    path = tmp_path / "huge.json"
    path.write_text('{"notes": [1' + "0" * 5000 + "]}", encoding="utf-8")
    with pytest.raises(DesignBasisError) as caught:
        load_design_basis(path)
    assert caught.value.problems == (
        f"{path}: 100000000000... (5001 characters) is too large for a float",
    )


def test_the_tag_of_a_fitted_range_is_dropped_at_any_set_index():
    data = cs4()
    sets = data["reactions"][0]["kinetics"]["parameter_sets"]
    for i in range(1, 1002):
        extra = copy.deepcopy(sets[0])
        extra["id"] = f"set_{i}"
        sets.append(extra)
    sets[1001]["fitted_range"] = "Unknown"
    assert refused(data) == (
        f"{where(KINETICS)}.parameter_sets.1001.fitted_range: must be 'unknown' or a "
        "range",
    )
