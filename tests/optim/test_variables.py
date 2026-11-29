"""Tests of the variables of a search (``sketch2sim.optim.variables``).

The cs4 file is the first version of the hand-written ``variables.json`` of M1
(``tests/optim/fixtures/cs4_inputs/variables.json``). It is written from the example of
MANIFEST_SCHEMAS.md section 3 with the orchestrator's answers of 2026-11-28
(``orch_decisions_e_variables.md``, points 1 to 7), decided in auto mode for Haochen's
confirmation. The fakes and the frozen data are this file's own. Nothing here starts
HYSYS, and the tests write only under ``tmp_path``.
"""

from __future__ import annotations

import copy
import hashlib
import json
import math
import pickle
from pathlib import Path
from typing import Any, get_args

import pytest

from sketch2sim.optim.constraints import Constraint, parse_constraint
from sketch2sim.optim.design_basis import load_json
from sketch2sim.optim.variables import (
    OUTLET_PREFIX,
    PLAIN_MAX_DEPTH,
    WAITING_BOUND,
    Outcome,
    VariablesError,
    check_against_manifest,
    check_bounds,
    check_outlets,
    check_ready_for_search,
    extensive_tunable_problem,
    load_variables,
    outlet_entries,
    outlet_entry,
    outlet_id,
    outlet_tolerance,
    parse_variables,
    read_initial,
    waiting,
    with_initial,
)

INPUTS = Path(__file__).parent / "fixtures" / "cs4_inputs"
CS4 = INPUTS / "variables.json"
MODULE = Path(__file__).parents[2] / "sketch2sim" / "optim" / "variables.py"
CANDIDATES = (
    "H101_Tout",
    "purge",
    "H2_to_tol_fresh",
    "T101_rec",
    "T101_P",
    "E102_Tout",
    "R101_V1",
    "R101_V2",
)

# The two V-101 terms of session B's note (b_invariant_term_form.md, section 5), and
# the add_outlets item of d0_record.json that holds them (its section 1).
V101_TERMS: list[dict[str, Any]] = [
    {
        "id": "V-101:VapourProduct:attached",
        "kind": "structure",
        "form": "port",
        "object": "operation",
        "name": "V-101 Toluene Storage Drum",
        "port": "VapourProduct",
        "streams": ["V-101 Vent"],
        "when": ["base_case"],
    },
    {
        "id": "V-101:VapourProduct:no_flow",
        "kind": "read",
        "form": "zero",
        "read": {
            "object": "stream",
            "name": "V-101 Vent",
            "member": "MolarFlow",
            "unit": "kgmole/h",
        },
        "tolerance": {
            "rule": "relative",
            "factor": 1e-06,
            "of": {
                "object": "stream",
                "name": "Drum Liquid",
                "member": "MolarFlow",
                "unit": "kgmole/h",
            },
        },
        "when": ["base_case", "every_point"],
    },
]
V101_ITEM: dict[str, Any] = {
    "unit_id": "V-101",
    "port": "VapourProduct",
    "outlet": "vapour",
    "hysys_name": "V-101 Vent",
    "invariant": V101_TERMS,
}
DRUM_LIQUID_KGMOLE_H = 144.09946579485106  # probe 11's oracle, the old basis
V101_TAU = 1e-06 * DRUM_LIQUID_KGMOLE_H  # the term's factor x the drawn outlet's flow

# The outcome entries of schemas section 3, with the approved "side" of
# condenser_utility, and cs5's purity_min entry; long notes shortened.
SECTION_3_OUTCOMES: list[dict[str, Any]] = [
    {
        "id": "reactor_bed1_T_max",
        "kind": "outcome",
        "type": "upper_limit",
        "class": "measurable",
        "read": {
            "object": "stream",
            "name": "…",
            "member": "Temperature",
            "unit": "C",
            "note": "the product of R-101 Bed 1 (shortened)",
        },
        "limit": {"value": 655, "unit": "C", "note": "decision 15 (1) (shortened)"},
        "source": "operating_windows (hard; lit:Turton et al., 4th edition, Problem 13.11)",
        "slack_scale": {
            "value": 10,
            "unit": "K",
            "from": "design_basis.utilities.dT_min (workbook:sizing.dT_min_C)",
        },
    },
    {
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
        "slack_scale": {
            "value": 10,
            "unit": "K",
            "from": "design_basis.utilities.dT_min (workbook:sizing.dT_min_C)",
        },
    },
    {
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
            "note": "H2 / aromatics at the reactor inlet (shortened)",
        },
        "limit": {"min": 5, "unit": "mol/mol"},
        "source": "operating_windows (hard)",
        "slack_scale": {"value": 5, "unit": "mol/mol", "from": "the limit itself"},
    },
    {
        "id": "condenser_utility",
        "kind": "outcome",
        "type": "temperature_approach",
        "class": "measurable",
        "read": {
            "object": "stream",
            "name": "Benzene Product",
            "member": "Temperature",
            "unit": "C",
            "note": "the liquid distillate (shortened)",
        },
        "limit": {
            "supply_T": {
                "value": 30,
                "unit": "C",
                "from": "design_basis.utilities.cooling_water.supply_T "
                "(workbook:utilities.Cooling Water)",
            },
            "dT_min": {
                "value": 10,
                "unit": "K",
                "from": "design_basis.utilities.dT_min (workbook:sizing.dT_min_C)",
            },
            "side": "above",
        },
        "source": "plausibility rule",
        "slack_scale": {
            "value": 10,
            "unit": "K",
            "from": "design_basis.utilities.dT_min (workbook:sizing.dT_min_C)",
        },
    },
    {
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
        "slack_scale": {
            "value": 0.7394,
            "unit": "mol fraction",
            "from": "1 - purity_min",
        },
    },
]

# Session F's mark records for cs4, in the shape of orch_decisions_e_variables.md,
# point 6 (values illustrative or null while they wait).
CS4_MARKS: list[dict[str, Any]] = [
    {
        "variable_id": "H101_Tout",
        "mark": "tunable",
        "path": ["units", "H-101", "specs", "product_temperature"],
        "value": 620,
        "unit": "C",
        "extensive": False,
        "list_entry": None,
    },
    {
        "variable_id": "E102_Tout",
        "mark": "tunable",
        "path": ["units", "E-102", "specs", "product_temperature"],
        "value": 45,
        "unit": "C",
        "extensive": False,
        "list_entry": None,
    },
    {
        "variable_id": "H2_to_tol_fresh",
        "mark": "tunable",
        "path": ["streams", "S3", "molar_flow"],
        "value": 301.0,
        "unit": "kgmole/h",
        "extensive": True,
        "list_entry": "feed_molar_flow",
    },
    {
        "variable_id": "R101_V1",
        "mark": "tunable",
        "path": ["units", "R-101", "beds", 0, "volume"],
        "value": None,
        "unit": "m3",
        "extensive": True,
        "list_entry": "bed_volume",
    },
    {
        "variable_id": "R101_V2",
        "mark": "tunable",
        "path": ["units", "R-101", "beds", 1, "volume"],
        "value": None,
        "unit": "m3",
        "extensive": True,
        "list_entry": "bed_volume",
    },
    {
        "variable_id": "T101_P",
        "mark": "tunable",
        "path": ["units", "T-101", "pressures", "top"],
        "value": 230,
        "unit": "kPa",
        "extensive": False,
        "list_entry": None,
    },
    {
        "variable_id": "T101_rec",
        "mark": "tunable",
        "path": ["units", "T-101", "specs", 1, "goal"],
        "value": 0.98,
        "unit": None,
        "extensive": False,
        "list_entry": None,
    },
    {
        "variable_id": "purge",
        "mark": "tunable",
        "path": ["units", "TEE_FROM_V-102_OVERHEAD", "splits", 1, "fraction"],
        "value": 0.272,
        "unit": None,
        "extensive": False,
        "list_entry": None,
    },
    {
        "variable_id": "T101_N",
        "mark": "structural",
        "path": ["units", "T-101", "stages"],
        "value": 25,
        "unit": None,
        "extensive": False,
        "list_entry": None,
    },
]


class FakeCase:
    """The fake backend: values by (name, member); a read it lacks raises KeyError."""

    def __init__(self, values: dict[tuple[str, str], Any]):
        self.values = values

    def __call__(self, handle: Any) -> Any:
        return self.values[(handle.name, handle.member)]


def cs4() -> dict[str, Any]:
    return load_json(CS4)


def refused(data: Any) -> tuple[str, ...]:
    with pytest.raises(VariablesError) as caught:
        parse_variables(data)
    return caught.value.problems


def with_constraints(*entries: dict[str, Any]) -> dict[str, Any]:
    data = cs4()
    data["constraints"] += [copy.deepcopy(e) for e in entries]
    return data


def edited_variable(variable_id: str, **slots: Any) -> dict[str, Any]:
    """The cs4 data with slots of one variable set (None removes a slot)."""
    data = cs4()
    for key in ("variables", "structural_tier"):
        for entry in data[key]:
            if entry["id"] == variable_id:
                for slot, value in slots.items():
                    if value is None:
                        entry.pop(slot, None)
                    else:
                        entry[slot] = value
    return data


def drum(flow: Any = DRUM_LIQUID_KGMOLE_H) -> FakeCase:
    return FakeCase({("Drum Liquid", "MolarFlow"): flow})


# -- the cs4 file ------------------------------------------------------------------------


def test_the_cs4_file_holds_the_nine_candidates_and_the_example_s_constraints():
    file = load_variables(CS4)
    assert tuple(v.id for v in file.variables) == CANDIDATES
    assert {v.kind for v in file.variables} == {"continuous"}
    (stages,) = file.structural_tier
    assert (stages.id, stages.kind, stages.unit) == ("T101_N", "integer", "stages")
    assert [e.id for e in file.constraints] == [
        "purity_spec_met",
        "reactor_bed1_T_max",
        "reactor_bed2_T_max",
        "h2_ratio",
        "condenser_utility",
        "production",
        "convergence",
    ]
    assert [o.id for o in file.objectives] == ["capex_MUSD", "opex_MUSD_y", "co2e_kg_t"]
    assert file.variable("T101_rec").hysys_handle.spec == "Benzene Recovery"
    mapping = file.outcome_constraints()
    assert mapping["reactor_bed1_T_max"].read.name == "R-101 Bed 1 Outlet"
    assert mapping["condenser_utility"].limit.side == "above"
    assert not any(i.startswith(OUTLET_PREFIX) for i in mapping)
    assert {type(c).__name__ for c in mapping.values()} >= {"UpperLimitConstraint"}
    assert "DutySignConstraint" not in {type(c).__name__ for c in mapping.values()}


def test_the_cs4_file_writes_no_value_that_waits():
    for entry in cs4()["variables"] + cs4()["structural_tier"]:
        held = {"initial", "lower", "upper", "opposed_by", "provenance", "class"}
        assert not held & set(entry), entry["id"]


def _numbers(value: Any) -> list[Any]:
    if isinstance(value, dict):
        return [n for v in value.values() for n in _numbers(v)]
    if isinstance(value, list):
        return [n for v in value for n in _numbers(v)]
    if isinstance(value, bool) or not isinstance(value, int | float):
        return []
    return [value]


def _numbers_at(value: Any, path: str = "") -> list[tuple[str, Any]]:
    if isinstance(value, dict):
        items = value.items()
    elif isinstance(value, list):
        items = enumerate(value)
    else:
        number = not isinstance(value, bool) and isinstance(value, int | float)
        return [(path, value)] if number else []
    return [
        pair
        for key, item in items
        for pair in _numbers_at(item, f"{path}.{key}" if path else str(key))
    ]


def test_every_number_of_the_cs4_file_comes_from_approved_text():
    # 655 C (decision 15 (1)), 10 K (dT_min), 5 mol/mol (the example's hard minimum),
    # 30 C (the cooling-water supply) and the purge split's index 1 (the example)
    assert set(_numbers(cs4())) == {1, 5, 10, 30, 655}
    assert _numbers_at(cs4()) == [
        ("variables.1.hysys_handle.index", 1),
        ("constraints.1.limit.value", 655),
        ("constraints.1.slack_scale.value", 10),
        ("constraints.2.limit.value", 655),
        ("constraints.2.slack_scale.value", 10),
        ("constraints.3.limit.min", 5),
        ("constraints.3.slack_scale.value", 5),
        ("constraints.4.limit.supply_T.value", 30),
        ("constraints.4.limit.dT_min.value", 10),
        ("constraints.4.slack_scale.value", 10),
    ]


def test_the_cs4_file_waits_for_the_base_case_and_for_m2():
    file = load_variables(CS4)
    search = (
        "lower",
        "upper",
        "initial",
        "provenance",
        "confidence",
        "class",
        "opposed_by",
    )
    assert waiting(file) == {
        **{variable_id: search for variable_id in CANDIDATES},
        "T101_N": ("lower", "upper", "initial"),
    }
    with pytest.raises(VariablesError) as caught:
        check_ready_for_search(file)
    assert caught.value.problems[0] == (
        "H101_Tout: lower, upper, initial, provenance, confidence, class, opposed_by wait"
    )
    assert len(caught.value.problems) == 9
    assert check_bounds(file) == ()


def test_the_cs4_file_round_trips(tmp_path):
    file = load_variables(CS4)
    assert file.as_json() == cs4()
    assert parse_variables(file.as_json()) == file
    path = tmp_path / "variables.json"
    path.write_text(json.dumps(file.as_json()), encoding="utf-8")
    assert load_variables(path) == file
    assert copy.deepcopy(file) == file
    assert pickle.loads(pickle.dumps(file)) == file


# -- the mapping stage 2 takes ----------------------------------------------------------------


def test_the_outcome_entries_of_section_3_and_cs5_give_stage_2_s_mapping():
    data = {
        "variables": [],
        "structural_tier": [],
        "constraints": copy.deepcopy(SECTION_3_OUTCOMES),
    }
    file = parse_variables(data)
    mapping = file.outcome_constraints()
    assert list(mapping) == [e["id"] for e in SECTION_3_OUTCOMES]
    for entry in SECTION_3_OUTCOMES:
        five = {k: v for k, v in entry.items() if k not in ("id", "kind", "class")}
        assert mapping[entry["id"]] == parse_constraint(five)
        assert isinstance(mapping[entry["id"]], get_args(Constraint))
    assert [e.as_entry() for e in file.constraints] == SECTION_3_OUTCOMES


# -- refusals -----------------------------------------------------------------------------


@pytest.mark.parametrize(
    ("data", "problem"),
    [
        ([], "a variables file must be an object, not list"),
        ({1: []}, "the keys of a variables file must be strings"),
    ],
)
def test_a_file_that_is_not_an_object_with_string_keys_is_refused(data, problem):
    assert refused(data) == (problem,)


def test_an_unknown_or_a_missing_top_level_key_is_refused():
    data = cs4()
    data["notes"] = "x"
    del data["structural_tier"]
    assert refused(data) == (
        "the keys 'notes' are not keys of MANIFEST_SCHEMAS.md section 3 (variables, "
        "structural_tier, constraints, objectives, reported, identifier_rule, "
        "reference_point)",
        "structural_tier: missing; a file holds variables, structural_tier, constraints",
    )


@pytest.mark.parametrize(
    ("path", "problem"),
    [
        (
            ("variables", 0, "owner"),
            "variables.0.owner: Extra inputs are not permitted",
        ),
        (
            ("variables", 0, "hysys_handle", "unit"),
            "variables.0.hysys_handle.unit: Extra inputs are not permitted",
        ),
        (
            ("constraints", 0, "note"),
            "constraints.0.note: Extra inputs are not permitted",
        ),
        (
            ("constraints", 1, "owner"),
            "constraints.1.owner: Extra inputs are not permitted",
        ),
        (
            ("objectives", 0, "weight"),
            "objectives.0.weight: Extra inputs are not permitted",
        ),
    ],
)
def test_an_unknown_slot_in_a_typed_part_is_refused(path, problem):
    data = cs4()
    node = data
    for key in path[:-1]:
        node = node[key]
    node[path[-1]] = "x"
    assert refused(data) == (problem,)


@pytest.mark.parametrize(
    ("kind", "problem"),
    [
        (
            "limit",
            "constraints.7.kind: 'limit' is not a kind of section 3 (outcome, check, "
            "equality, hidden)",
        ),
        (
            None,
            "constraints.7.kind: missing; the kinds are outcome, check, equality, hidden",
        ),
    ],
)
def test_an_unknown_or_missing_kind_is_refused(kind, problem):
    entry = {"id": "x", "class": "hidden", "handled_by": "y"}
    if kind is not None:
        entry["kind"] = kind
    assert refused(with_constraints(entry)) == (problem,)


def test_an_unknown_type_is_refused_with_the_catalogue_s_words():
    entry = {**copy.deepcopy(SECTION_3_OUTCOMES[1]), "id": "x", "type": "no_flow"}
    assert refused(with_constraints(entry)) == (
        "constraints.7: type: 'no_flow' is not a type of the catalogue (upper_limit, "
        "lower_limit, ratio_limit, temperature_approach, duty_sign, purity_min)",
    )


@pytest.mark.parametrize(
    ("entry", "problem"),
    [
        (
            {"id": "x", "kind": "check", "class": "measurable", "handled_by": "y"},
            "constraints.7: class 'measurable': an entry of kind check holds the class "
            "hidden (point 3)",
        ),
        (
            {"id": "x", "kind": "hidden", "class": "measurable", "handled_by": "y"},
            "constraints.7: class 'measurable': an entry of kind hidden holds the class "
            "hidden (point 3)",
        ),
        (
            {"id": "x", "kind": "equality", "class": "hidden", "enforced_by": "y"},
            "constraints.7.class: Extra inputs are not permitted",
        ),
        (
            {**SECTION_3_OUTCOMES[1], "id": "x", "class": "hidden"},
            "constraints.7: class 'hidden': an entry of kind outcome holds the class "
            "measurable (point 3)",
        ),
        (
            {k: v for k, v in SECTION_3_OUTCOMES[1].items() if k != "class"},
            "constraints.7.class: Field required",
        ),
    ],
)
def test_each_kind_holds_its_own_class(entry, problem):
    assert refused(with_constraints(entry)) == (problem,)


def test_an_id_used_twice_anywhere_in_the_file_is_refused():
    data = with_constraints({**SECTION_3_OUTCOMES[1], "id": "purge"})
    data["reported"].append("capex_MUSD")
    assert refused(data) == (
        "the id 'purge' is used more than once (variables.1, constraints.7): one name "
        "per quantity everywhere",
        "the id 'capex_MUSD' is used more than once (objectives.0, reported.4): one "
        "name per quantity everywhere",
    )


@pytest.mark.parametrize("bad", ["T101.N", "design_alternative:T-101:T101_N", " "])
def test_an_id_holds_no_dot_and_no_colon(bad):
    (problem,) = refused(edited_variable("T101_N", id=bad))
    assert problem.startswith("structural_tier.0.id: ")


def test_the_outlet_prefix_is_reserved_for_the_outlets_entries():
    data = with_constraints(
        {
            "id": "outlet_V-101_vapour",
            "kind": "check",
            "class": "hidden",
            "handled_by": "y",
        }
    )
    assert refused(data) == (
        "the prefix 'outlet_' is reserved for the entries of the outlets D0 added, which "
        "are outcome entries: constraints.7 (outlet_V-101_vapour)",
    )


def test_each_list_of_variables_holds_its_kind():
    data = edited_variable("purge", kind="integer")
    data["structural_tier"][0]["kind"] = "continuous"
    assert refused(data) == (
        "variables.1: kind 'integer': an entry of variables is continuous (variables: "
        "continuous, structural_tier: integer)",
        "structural_tier.0: kind 'continuous': an entry of structural_tier is integer "
        "(variables: continuous, structural_tier: integer)",
    )


@pytest.mark.parametrize(
    ("slots", "problem"),
    [
        (
            {"lower": "low", "upper": 5},
            "variables.0.lower: must be a finite number, or '…' while the bound waits, "
            "not 'low'",
        ),
        (
            {"lower": True, "upper": 5},
            "variables.0.lower: must be a finite number, or '…' while the bound waits, "
            "not True",
        ),
        (
            {"lower": "...", "upper": "…"},
            "variables.0.lower: must be a finite number, or '…' while the bound waits, "
            "not '...'",
        ),
        (
            {"lower": 600},
            "variables.0: lower and upper stand together, or neither stands",
        ),
        (
            {"lower": 650, "upper": 600},
            "variables.0: lower 650.0 is not below upper 600.0",
        ),
        (
            {"lower": 600, "upper": 600},
            "variables.0: lower 600.0 is not below upper 600.0",
        ),
    ],
)
def test_a_bad_bound_is_refused(slots, problem):
    assert refused(edited_variable("H101_Tout", **slots)) == (problem,)


def test_a_bound_that_is_not_finite_is_refused():
    for value in (math.inf, math.nan):
        (problem,) = refused(edited_variable("H101_Tout", lower=value, upper=650))
        assert problem.startswith("variables.0.lower: must be a finite number")


def test_a_bound_that_waits_is_accepted_listed_and_never_compared():
    data = edited_variable(
        "R101_V1", lower=WAITING_BOUND, upper=WAITING_BOUND, initial=29.82
    )
    file = parse_variables(data)
    assert file.variable("R101_V1").lower == WAITING_BOUND
    assert waiting(file)["R101_V1"][:2] == ("lower", "upper")
    assert check_bounds(file) == ()
    data = edited_variable("R101_V1", lower=20.0, upper=WAITING_BOUND, initial=99.0)
    assert check_bounds(parse_variables(data)) == ()


def test_a_null_bound_stands_for_an_absent_one():
    data = edited_variable("H101_Tout")
    data["variables"][0]["lower"] = None
    data["variables"][0]["upper"] = None
    assert parse_variables(data) == load_variables(CS4)


def test_two_variables_that_write_the_same_handle_are_refused():
    data = cs4()
    twin = copy.deepcopy(data["variables"][0])  # H101_Tout: Heated Feed, Temperature
    twin["id"] = "H101_Tout_again"
    twin["hysys_handle"] = {
        "object": "STREAM",
        "name": "heated feed",
        "member": "Temperature (the outlet of H-101)",
    }
    data["variables"].append(twin)
    assert refused(data) == (
        "the variables H101_Tout, H101_Tout_again write the same handle: no two "
        "variables write the same handle",
    )
    twin["hysys_handle"] = {**data["variables"][1]["hysys_handle"], "index": 0}
    assert parse_variables(data)  # purge's tee, another index: another handle


def test_the_reader_refuses_nan_a_key_twice_and_deep_nesting(tmp_path):
    path = tmp_path / "variables.json"
    for text, problem in (
        ('{"variables": NaN}', "NaN is not a JSON number"),
        (
            '{"variables": [], "variables": []}',
            "the key 'variables' appears twice in one object",
        ),
        ("[" * 5000 + "]" * 5000, "the JSON nests too deeply to be read"),
    ):
        path.write_text(text, encoding="utf-8")
        with pytest.raises(VariablesError) as caught:
            load_variables(path)
        assert caught.value.problems == (f"{path}: {problem}",)


def test_a_variables_error_survives_pickling_and_copying():
    error = VariablesError(["one", "two"])
    for copied in (pickle.loads(pickle.dumps(error)), copy.deepcopy(error)):
        assert type(copied) is VariablesError
        assert copied.problems == ("one", "two")
    assert VariablesError("one").problems == ("one",)


# -- bounds against initial ------------------------------------------------------------------

# The bounds of the schemas' example (illustrative) with the probe-11 oracle's values on
# the three variables it puts on or outside a bound (section 3), the example's initial
# values elsewhere.
EXAMPLE_BOUNDS = {
    "H101_Tout": (600, 650, 600),
    "purge": (0.02, 0.3, 0.272),
    "H2_to_tol_fresh": (1.4, 5.5, 2.77),
    "T101_rec": (0.95, 0.99, 0.99),
    "T101_P": (150, 400, 230),
    "E102_Tout": (40, 60, 38),
    "T101_N": (15, 45, 25),
}


def test_the_probe_11_base_case_fails_the_bounds_on_three_variables():
    data = cs4()
    for entry in data["variables"] + data["structural_tier"]:
        if entry["id"] in EXAMPLE_BOUNDS:
            lower, upper, initial = EXAMPLE_BOUNDS[entry["id"]]
            entry.update(lower=lower, upper=upper, initial=initial)
    assert check_bounds(parse_variables(data)) == (
        "H101_Tout: initial 600.0 lies outside (600.0, 650.0): lower < initial < upper",
        "T101_rec: initial 0.99 lies outside (0.95, 0.99): lower < initial < upper",
        "E102_Tout: initial 38.0 lies outside (40.0, 60.0): lower < initial < upper",
    )


# -- the outlet entry's writer --------------------------------------------------------------


def test_the_writer_gives_the_approved_entry_on_probe_11_s_drum_liquid():
    entry = outlet_entry(V101_ITEM, drum())
    assert V101_TAU == 1.4409946579485106e-4
    assert entry == {
        "id": "outlet_V-101_vapour",
        "kind": "outcome",
        "type": "upper_limit",
        "class": "measurable",
        "read": {
            "object": "stream",
            "name": "V-101 Vent",
            "member": "MolarFlow",
            "unit": "kgmole/h",
        },
        "limit": {
            "value": V101_TAU,
            "unit": "kgmole/h",
            "note": "tau = 1e-06 x |144.09946579485106| kgmole/h: the factor and the "
            "base-case MolarFlow of Drum Liquid are those of the term "
            "V-101:VapourProduct:no_flow of d0_record.json",
        },
        "source": "W16.1: an outlet that D0 adds carries no flow "
        "(constraints_outlet_brief.md, approved on 2026-11-27); written by code from "
        "d0_record.json, completion.add_outlets.V-101:VapourProduct",
        "slack_scale": {
            "value": V101_TAU,
            "unit": "kgmole/h",
            "from": "the limit itself, tau (constraints_outlet_brief.md, point 3)",
        },
    }


@pytest.mark.parametrize(("flow", "scaled"), [(0.0, 1.0), (V101_TAU, 0.0)])
def test_the_scaled_slack_is_1_at_no_flow_and_0_at_tau(flow, scaled):
    file = parse_variables(with_constraints(outlet_entry(V101_ITEM, drum())))
    constraint = file.outcome_constraints()["outlet_V-101_vapour"]
    assert constraint.scaled_slack(FakeCase({("V-101 Vent", "MolarFlow"): flow})) == (
        scaled
    )


def test_a_negative_base_case_flow_gives_tau_by_its_absolute_value():
    assert outlet_entry(V101_ITEM, drum(-DRUM_LIQUID_KGMOLE_H))["limit"]["value"] == (
        V101_TAU
    )
    assert outlet_tolerance(1e-06, -2.0) == outlet_tolerance(1e-06, 2.0)


@pytest.mark.parametrize(
    ("flow", "problem"),
    [
        (
            None,
            "add_outlets (V-101:VapourProduct): stream 'Drum Liquid', member "
            "MolarFlow, in 'kgmole/h' reads nothing at the base case: unknown, so no "
            "tau is written",
        ),
        (
            -32767.0,
            "add_outlets (V-101:VapourProduct): stream 'Drum Liquid', member "
            "MolarFlow, in 'kgmole/h' reads -32767 at the base case: unknown, so no "
            "tau is written",
        ),
        (
            0.0,
            "add_outlets (V-101:VapourProduct): stream 'Drum Liquid', member "
            "MolarFlow, in 'kgmole/h' reads 0.0: tau = 1e-06 x |0.0| = 0.0: a slack "
            "scale is a finite number above 0",
        ),
        (
            math.inf,
            "add_outlets (V-101:VapourProduct): stream 'Drum Liquid', member "
            "MolarFlow: the read is not finite (inf)",
        ),
        (
            "144",
            "add_outlets (V-101:VapourProduct): stream 'Drum Liquid', member "
            "MolarFlow: the read is not a number ('144')",
        ),
    ],
)
def test_no_tau_is_invented(flow, problem):
    with pytest.raises(VariablesError) as caught:
        outlet_entry(V101_ITEM, drum(flow))
    assert caught.value.problems == (problem,)


def test_nan_and_bool_give_no_tau():
    for flow in (math.nan, True):
        with pytest.raises(VariablesError):
            outlet_entry(V101_ITEM, drum(flow))


def _item_with(term: dict[str, Any] | None = None, *more: dict[str, Any]):
    terms = [copy.deepcopy(V101_TERMS[0])]
    if term is not None:
        terms.append(term)
    terms += [copy.deepcopy(t) for t in more]
    return {**V101_ITEM, "invariant": terms}


def _flow_term(**edits: Any) -> dict[str, Any]:
    term = copy.deepcopy(V101_TERMS[1])
    for key, value in edits.items():
        term[key] = value
    return term


@pytest.mark.parametrize(
    ("item", "problem"),
    [
        (
            _item_with(None),
            "add_outlets (V-101:VapourProduct): 0 terms of kind read and form zero hold every_point; the "
            "outlet's flow is exactly one (b_invariant_term_form.md, section 3)",
        ),
        (
            _item_with(_flow_term(), _flow_term(id="V-101:VapourProduct:no_flow_2")),
            "add_outlets (V-101:VapourProduct): 2 terms of kind read and form zero hold every_point; the "
            "outlet's flow is exactly one (b_invariant_term_form.md, section 3)",
        ),
        (
            _item_with(_flow_term(when=["base_case"])),
            "add_outlets (V-101:VapourProduct): 0 terms of kind read and form zero hold every_point; the "
            "outlet's flow is exactly one (b_invariant_term_form.md, section 3)",
        ),
        (
            _item_with(
                _flow_term(
                    read={
                        "object": "stream",
                        "name": "Drum Liquid",
                        "member": "MolarFlow",
                        "unit": "kgmole/h",
                    }
                )
            ),
            "add_outlets (V-101:VapourProduct): the term V-101:VapourProduct:no_flow "
            "reads stream 'Drum "
            "Liquid', member MolarFlow, in 'kgmole/h', not the outlet's MolarFlow in "
            "kgmole/h ('V-101 Vent')",
        ),
        (
            _item_with(_flow_term(tolerance={"rule": "absolute", "value": 0.0})),
            "add_outlets (V-101:VapourProduct): the term V-101:VapourProduct:no_flow "
            "holds no relative "
            "tolerance; tau is the factor x |the base-case flow of the drawn outlet|",
        ),
        (
            {**V101_ITEM, "unit_id": "V.101"},
            "add_outlets.unit_id: 'V.101' holds '.': an id holds no '.' and no ':' "
            "(the dotted key of schemas section 11; the register's ids)",
        ),
        (
            {**V101_ITEM, "hysys_name": None},
            "add_outlets.hysys_name: Input should be a valid string",
        ),
        ([V101_ITEM], "add_outlets: must be an object, not list"),
    ],
)
def test_an_item_without_its_one_flow_term_is_refused(item, problem):
    with pytest.raises(VariablesError) as caught:
        outlet_entry(item, drum())
    assert caught.value.problems == (problem,)


def test_a_malformed_term_is_refused_with_the_module_s_error():
    item = _item_with(_flow_term(tolerance="relative"))
    with pytest.raises(VariablesError) as caught:
        outlet_entry(item, drum())
    assert caught.value.problems == (
        "add_outlets.invariant.1.tolerance: must be an object, not str",
    )


def test_the_writer_writes_one_entry_per_item_and_its_id():
    items = [V101_ITEM, {**V101_ITEM, "unit_id": "V-104"}]
    entries = outlet_entries(items, drum())
    assert [e["id"] for e in entries] == ["outlet_V-101_vapour", "outlet_V-104_vapour"]
    assert outlet_id("V-101", "liquid") == "outlet_V-101_liquid"
    with pytest.raises(VariablesError) as caught:
        outlet_entries(V101_ITEM, drum())  # a mapping is not a list of items
    assert caught.value.problems == ("the add_outlets items are a list",)


def test_the_module_holds_no_factor_of_its_own():
    text = MODULE.read_text(encoding="utf-8")
    for literal in ("1e-6", "1e-06", "0.000001"):
        assert literal not in text


# -- the check of a file against the record's items -------------------------------------------


def test_a_file_with_the_writer_s_entry_passes_the_check():
    file = parse_variables(with_constraints(outlet_entry(V101_ITEM, drum())))
    assert check_outlets(file, [V101_ITEM]) == ()
    assert check_outlets(file, [V101_ITEM], drum()) == ()


def test_the_check_names_a_missing_entry_and_an_entry_with_no_item():
    file = load_variables(CS4)
    assert check_outlets(file, [V101_ITEM]) == (
        "the add_outlets item V-101:VapourProduct has no entry 'outlet_V-101_vapour'",
    )
    file = parse_variables(with_constraints(outlet_entry(V101_ITEM, drum())))
    assert check_outlets(file, []) == (
        "the entry 'outlet_V-101_vapour' stands for no add_outlets item",
    )


def test_the_check_compares_the_read_the_scale_and_tau():
    entry = outlet_entry(V101_ITEM, drum())
    other = copy.deepcopy(entry)
    other["slack_scale"]["value"] = 2 * V101_TAU
    file = parse_variables(with_constraints(other))
    assert check_outlets(file, [V101_ITEM]) == (
        f"outlet_V-101_vapour: the limit {V101_TAU!r} differs from the scale "
        f"{2 * V101_TAU!r}; both are tau",
    )
    elsewhere = outlet_entry(V101_ITEM, drum(2 * DRUM_LIQUID_KGMOLE_H))
    file = parse_variables(with_constraints(elsewhere))
    assert check_outlets(file, [V101_ITEM], drum()) == (
        f"outlet_V-101_vapour: tau {2 * V101_TAU!r} is not the writer's {V101_TAU!r} "
        "at this base case",
    )
    assert check_outlets(file, [V101_ITEM], drum(None))[0].startswith(
        "outlet_V-101_vapour: tau cannot be checked: add_outlets.0 "
        "(V-101:VapourProduct): "
    )
    moved = copy.deepcopy(entry)
    moved["read"]["name"] = "Drum Liquid"
    file = parse_variables(with_constraints(moved))
    assert check_outlets(file, [V101_ITEM]) == (
        "outlet_V-101_vapour: reads stream 'Drum Liquid', member MolarFlow, in "
        "'kgmole/h', not the MolarFlow of 'V-101 Vent' in kgmole/h",
    )


# -- initial read back --------------------------------------------------------------------------

BASE_CASE = FakeCase(
    {
        ("Heated Feed", "Temperature"): 600.0,
        ("Cooled Reactor Effluent", "Temperature"): 38.0,
        ("T-101 Benzene Column/Main Tower", "TopStagePressure"): 230.0,
    }
)


def test_initial_is_read_back_for_the_three_plain_reads():
    reads = read_initial(load_variables(CS4), BASE_CASE)
    assert dict(reads.values) == {
        "H101_Tout": 600.0,
        "E102_Tout": 38.0,
        "T101_P": 230.0,
    }
    assert dict(reads.not_read) == {
        "purge": "the handle holds index: no read rule at M1; it waits for E1 (M2)",
        "H2_to_tol_fresh": "the handle holds written_as: no read rule at M1; it waits "
        "for E1 (M2)",
        "T101_rec": "the handle holds spec: no read rule at M1; it waits for E1 (M2)",
        "R101_V1": "the handle holds written_as: no read rule at M1; it waits for E1 "
        "(M2)",
        "R101_V2": "the handle holds written_as: no read rule at M1; it waits for E1 "
        "(M2)",
        "T101_N": "an integer (the stage count): its read rule waits for E1 (M2)",
    }


@pytest.mark.parametrize(
    "raw", [-32767.0, -32767, None, math.inf, math.nan, "600", True, 10**400]
)
def test_an_unknown_base_case_value_is_never_an_initial_value(raw):
    case = FakeCase({**BASE_CASE.values, ("Heated Feed", "Temperature"): raw})
    reads = read_initial(load_variables(CS4), case)
    assert "H101_Tout" not in reads.values
    assert reads.not_read["H101_Tout"].startswith(
        "unknown: stream 'Heated Feed', member Temperature, in 'C' reads "
    )


def test_with_initial_returns_a_copy_and_leaves_the_tracked_file(tmp_path):
    before = hashlib.sha256(CS4.read_bytes()).hexdigest()
    file = load_variables(CS4)
    data = with_initial(file, read_initial(file, BASE_CASE).values)
    assert hashlib.sha256(CS4.read_bytes()).hexdigest() == before
    assert data["variables"][0]["initial"] == 600.0
    path = tmp_path / "variables.json"
    path.write_text(json.dumps(data), encoding="utf-8")
    completed = load_variables(path)
    assert completed.variable("T101_P").initial == 230.0
    assert "initial" not in waiting(completed)["T101_P"]
    assert "initial" in waiting(completed)["purge"]


def test_with_initial_refuses_an_unknown_id_and_a_value_that_is_not_finite():
    file = load_variables(CS4)
    with pytest.raises(VariablesError) as caught:
        with_initial(file, {"R101_V": 40.0, "T101_P": math.nan, "E102_Tout": 10**400})
    assert caught.value.problems == (
        "'R101_V' names no variable of the file",
        "T101_P: the initial value nan is not a finite number",
        "E102_Tout: the initial value 10000000000000000000... (401 digits) is not a "
        "finite number",
    )
    with pytest.raises(VariablesError):
        with_initial(file, [("T101_P", 230.0)])


# -- the checks against the manifest ----------------------------------------------------------


def test_the_cs4_marks_match_the_cs4_file():
    assert check_against_manifest(load_variables(CS4), CS4_MARKS) == ()
    assert check_against_manifest(load_variables(CS4), iter(CS4_MARKS)) == ()


def _marks(**edits: dict[str, Any] | None) -> list[dict[str, Any]]:
    out = []
    for record in copy.deepcopy(CS4_MARKS):
        change = edits.get(record["variable_id"], {})
        if change is None:
            continue
        out.append({**record, **change})
    return out


def test_the_one_to_one_tests_name_each_mismatch():
    marks = _marks(purge=None, T101_N={"mark": "tunable"})
    marks.append({**CS4_MARKS[0], "variable_id": "E101_Tout"})
    marks.append(copy.deepcopy(CS4_MARKS[1]))
    assert check_against_manifest(load_variables(CS4), marks) == (
        "the manifest marks 'E102_Tout' 2 times",
        "the tunable 'E101_Tout' has no entry in variables",
        "the tunable 'T101_N' has no entry in variables",
        "the entry 'purge' of variables is not tunable",
        "the entry 'T101_N' of structural_tier is not structural",
    )


def test_the_file_holds_exactly_one_equality_entry():
    data = with_constraints({"id": "second", "kind": "equality", "enforced_by": "x"})
    assert check_against_manifest(parse_variables(data), CS4_MARKS) == (
        "the file holds 2 equality entries (production, second); the production "
        "target is exactly one",
    )


@pytest.mark.parametrize(
    ("edits", "problem"),
    [
        ({"R101_V1": {"list_entry": "bed_volume"}}, None),
        (
            {"T101_P": {"extensive": True, "list_entry": "feed_molar_flow"}},
            "T101_P: an extensive tunable on the list entry 'feed_molar_flow' (unit "
            "'kPa'); exact scaling allows a bed_volume, or a feed_molar_flow written as "
            "an intensive variable (written_as, in another unit)",
        ),
        (
            {"H2_to_tol_fresh": {"unit": "mol/mol"}},
            "H2_to_tol_fresh: an extensive tunable on the list entry 'feed_molar_flow' "
            "(unit 'mol/mol'); exact scaling allows a bed_volume, or a feed_molar_flow "
            "written as an intensive variable (written_as, in another unit)",
        ),
        (
            {"H101_Tout": {"extensive": True, "list_entry": None}},
            "H101_Tout: an extensive tunable on the list entry None (unit 'C'); exact "
            "scaling allows a bed_volume, or a feed_molar_flow written as an intensive "
            "variable (written_as, in another unit)",
        ),
        (
            {"R101_V1": {"list_entry": "column_startup_rate"}},
            "R101_V1: an extensive tunable on the list entry 'column_startup_rate' "
            "(unit 'm3'); exact scaling allows a bed_volume, or a feed_molar_flow "
            "written as an intensive variable (written_as, in another unit)",
        ),
    ],
)
def test_an_extensive_tunable_passes_only_on_the_two_list_entries(edits, problem):
    problems = check_against_manifest(load_variables(CS4), _marks(**edits))
    assert problems == (() if problem is None else (problem,))


def test_a_feed_flow_without_written_as_fails_the_policy():
    data = cs4()
    handle = data["variables"][2]["hysys_handle"]
    del handle["written_as"]
    problems = check_against_manifest(parse_variables(data), CS4_MARKS)
    assert problems == (
        "H2_to_tol_fresh: an extensive tunable on the list entry 'feed_molar_flow' "
        "(unit 'kgmole/h'); exact scaling allows a bed_volume, or a feed_molar_flow "
        "written as an intensive variable (written_as, in another unit)",
    )


@pytest.mark.parametrize(
    ("record", "problem"),
    [
        (
            {k: v for k, v in CS4_MARKS[0].items() if k != "list_entry"},
            "marks.0: the mark record lacks list_entry",
        ),
        (
            {**CS4_MARKS[0], "mark": "fixed"},
            "marks.0: mark 'fixed' is not one of tunable, structural",
        ),
        (
            {**CS4_MARKS[0], "extensive": "no"},
            "marks.0: extensive must be true or false",
        ),
        (
            {**CS4_MARKS[0], "variable_id": ""},
            "marks.0: variable_id must be a non-blank string",
        ),
        ("H101_Tout", "marks.0: a mark record is an object, not 'H101_Tout'"),
    ],
)
def test_a_malformed_mark_record_is_refused(record, problem):
    with pytest.raises(VariablesError) as caught:
        check_against_manifest(load_variables(CS4), [record])
    assert caught.value.problems == (problem,)
    with pytest.raises(VariablesError) as caught:
        check_against_manifest(load_variables(CS4), CS4_MARKS[0])
    assert caught.value.problems == ("the marks are a list of mark records",)


# -- contract tests ---------------------------------------------------------------------------


def test_the_frozen_item_is_what_completion_py_records():
    try:
        from sketch2sim.optim import completion
    except ImportError:
        pytest.skip("sketch2sim.optim.completion is not importable")
    added = completion.AddedOutlet(
        unit_id="V-101",
        unit_name="V-101 Toluene Storage Drum",
        port="VapourProduct",
        outlet="vapour",
        hysys_name="V-101 Vent",
        drawn="Drum Liquid",
    )
    assert added.record() == V101_ITEM
    completion.check_invariant(V101_ITEM["invariant"])
    assert V101_TERMS[1]["tolerance"]["factor"] == completion.RELATIVE_TOLERANCE


def test_the_cs4_mapping_is_what_gate_measure_takes():
    try:
        from sketch2sim.optim.gate import measure
    except ImportError:
        pytest.skip("sketch2sim.optim.gate is not importable")
    case = FakeCase(
        {
            ("R-101 Bed 1 Outlet", "Temperature"): 650.0,
            ("Reactor Effluent", "Temperature"): 655.0,
            ("Heated Feed", "ComponentMolarFlowValue"): {
                "Hydrogen": 735.064,
                "Toluene": 144.191,
                "Benzene": 7.683,
            },
            ("Benzene Product", "Temperature"): 80.0,
        }
    )
    slacks = measure(load_variables(CS4).outcome_constraints(), case)
    assert list(slacks.signed) == [
        "reactor_bed1_T_max",
        "reactor_bed2_T_max",
        "h2_ratio",
        "condenser_utility",
    ]
    assert slacks.signed["reactor_bed1_T_max"] == 5.0
    assert slacks.scaled["reactor_bed2_T_max"] == 0.0
    assert slacks.signed["h2_ratio"] == pytest.approx(735.064 / 151.874 - 5)
    assert slacks.signed["condenser_utility"] == 40.0
    assert slacks.errors == {}


def test_an_outcome_is_frozen():
    (entry,) = load_variables(CS4).outcome_entries()[:1]
    assert isinstance(entry, Outcome)
    with pytest.raises(AttributeError):
        entry.id = "x"  # type: ignore[misc]


# -- the review of the new code (2026-11-28) ---------------------------------------------------


def _nested(depth: int) -> list[Any]:
    value: list[Any] = []
    for _ in range(depth):
        value = [value]
    return value


@pytest.mark.parametrize(
    ("slots", "problem"),
    [
        (
            {"class": "medium"},
            "variables.0.class: 'medium' is not a class of variable (hard, heuristic, "
            "guess)",
        ),
        (
            {"kind": "discrete"},
            "variables.0.kind: 'discrete' is not a kind of variable (continuous, "
            "integer)",
        ),
        (
            {"confidence": 7},
            "variables.0.confidence: Input should be less than or equal to 1",
        ),
        ({"opposed_by": "x"}, "variables.0.opposed_by: must be a list, not str"),
    ],
)
def test_the_slots_of_a_variable_hold_their_values(slots, problem):
    assert refused(edited_variable("H101_Tout", **slots)) == (problem,)


def test_the_slots_of_a_variable_take_the_documents_vocabulary():
    accepted = edited_variable(
        "H101_Tout", **{"class": "heuristic"}, provenance="lit:Douglas 1988"
    )
    assert parse_variables(accepted).variable("H101_Tout").class_ == "heuristic"
    (problem,) = refused(edited_variable("H101_Tout", provenance="Douglas"))
    assert problem.startswith("variables.0.provenance: must be a provenance of ")
    data = cs4()
    data["variables"][1]["hysys_handle"]["index"] = -1
    assert refused(data) == (
        "variables.1.hysys_handle.index: Input should be greater than or equal to 0",
    )
    data = cs4()
    data["objectives"][0]["direction"] = "up"
    assert refused(data) == ("objectives.0.direction: Input should be 'min' or 'max'",)


@pytest.mark.parametrize(
    ("key", "value", "problem"),
    [
        ("variables", {}, "variables: must be a list, not dict"),
        ("reported", "energy_GJ_t", "reported: must be a list, not str"),
        ("reported", [None], "reported.0: must be a name, not None"),
        ("constraints", ["x"], "constraints.0: must be an object, not str"),
    ],
)
def test_a_part_of_the_wrong_shape_is_refused(key, value, problem):
    data = cs4()
    data[key] = value
    assert refused(data) == (problem,)


def test_a_reported_name_follows_the_id_rule():
    data = cs4()
    data["reported"] = ["energy.GJ_t"]
    (problem,) = refused(data)
    assert problem.startswith("reported.0: 'energy.GJ_t' holds '.': an id holds no ")


def test_the_duplicate_handle_key_compares_object_and_spec_without_case():
    data = cs4()
    twin = copy.deepcopy(data["variables"][3])  # T101_rec, on the spec Benzene Recovery
    twin["id"] = "T101_rec_again"
    twin["hysys_handle"] = {**twin["hysys_handle"], "object": "COLUMN_SPEC"}
    twin["hysys_handle"]["spec"] = "benzene RECOVERY"
    data["variables"].append(twin)
    assert refused(data) == (
        "the variables T101_rec, T101_rec_again write the same handle: no two "
        "variables write the same handle",
    )
    twin["hysys_handle"]["spec"] = "Reflux Ratio"
    assert parse_variables(data).variable("T101_rec_again")


def test_the_duplicate_handle_check_spans_both_lists():
    data = cs4()
    twin = copy.deepcopy(data["structural_tier"][0])
    twin["id"] = "T101_N_again"
    twin["hysys_handle"] = copy.deepcopy(data["variables"][4]["hysys_handle"])  # T101_P
    data["structural_tier"].append(twin)
    assert refused(data) == (
        "the variables T101_P, T101_N_again write the same handle: no two variables "
        "write the same handle",
    )


def _of(**edits: Any) -> dict[str, Any]:
    term = copy.deepcopy(V101_TERMS[1])
    term["tolerance"]["of"].update(edits)
    return term


@pytest.mark.parametrize(
    ("term", "shape"),
    [
        (
            _of(member="MassFlow"),
            "stream 'Drum Liquid', member MassFlow, in 'kgmole/h'",
        ),
        (
            _of(object="operation"),
            "operation 'Drum Liquid', member MolarFlow, in 'kgmole/h'",
        ),
        (
            _of(components=["Toluene"]),
            "stream 'Drum Liquid', member MolarFlow of Toluene, in 'kgmole/h'",
        ),
    ],
)
def test_the_writer_refuses_a_tolerance_that_reads_another_flow(term, shape):
    with pytest.raises(VariablesError) as caught:
        outlet_entry(_item_with(term), drum())
    assert caught.value.problems == (
        f"add_outlets (V-101:VapourProduct): the tolerance of "
        f"V-101:VapourProduct:no_flow reads {shape}, not a MolarFlow in kgmole/h",
    )


def test_a_tolerance_in_another_unit_is_refused_with_the_term():
    with pytest.raises(VariablesError) as caught:
        outlet_entry(_item_with(_of(unit="kgmole/s")), drum())
    assert caught.value.problems == (
        "add_outlets.invariant.1: the reads of the term 'V-101:VapourProduct:no_flow' "
        "must share the unit 'kgmole/h', not 'kgmole/s'",
    )


def test_the_writer_refuses_a_flow_term_that_sums_components():
    term = copy.deepcopy(V101_TERMS[1])
    term["read"]["components"] = ["Toluene"]
    with pytest.raises(VariablesError) as caught:
        outlet_entry(_item_with(term), drum())
    assert caught.value.problems == (
        "add_outlets (V-101:VapourProduct): the term V-101:VapourProduct:no_flow reads "
        "stream 'V-101 Vent', member MolarFlow of Toluene, in 'kgmole/h', not the "
        "outlet's MolarFlow in kgmole/h ('V-101 Vent')",
    )


def test_an_outlet_entry_of_another_type_is_named():
    for source in (SECTION_3_OUTCOMES[2], SECTION_3_OUTCOMES[1]):
        entry = {**copy.deepcopy(source), "id": "outlet_V-101_vapour"}
        if entry["type"] == "upper_limit":
            entry["type"] = "lower_limit"
        file = parse_variables(with_constraints(entry))
        assert check_outlets(file, [V101_ITEM]) == (
            "outlet_V-101_vapour: an outlet's entry is an upper_limit",
        )


def test_the_check_refuses_items_that_give_one_id_and_parses_every_item():
    file = parse_variables(with_constraints(outlet_entry(V101_ITEM, drum())))
    terms = copy.deepcopy(V101_TERMS)
    terms[0]["streams"] = ["V-101 Vent 2"]
    terms[1]["read"]["name"] = "V-101 Vent 2"
    second = {**V101_ITEM, "hysys_name": "V-101 Vent 2", "invariant": terms}
    for items in ([second, V101_ITEM], [V101_ITEM, second]):
        assert check_outlets(file, items)[0] == (
            "two add_outlets items give the id 'outlet_V-101_vapour': one entry per item"
        )
    with pytest.raises(VariablesError) as caught:
        check_outlets(file, [{**V101_ITEM, "invariant": "no_flow"}])
    assert caught.value.problems == (
        "add_outlets.0.invariant: must be a list, not str",
    )
    with pytest.raises(VariablesError) as caught:
        check_outlets(file, iter([V101_ITEM]))
    assert caught.value.problems == ("the add_outlets items are a list",)


@pytest.mark.parametrize(
    ("factor", "value"),
    [
        (1e-06, math.inf),
        (1e-06, True),
        (1e-06, None),
        (1e-06, "144"),
        (1e-06, 10**400),
        (0.0, 144.0),
        (-1e-06, 144.0),
        (True, 144.0),
    ],
)
def test_outlet_tolerance_takes_finite_numbers_only(factor, value):
    with pytest.raises(VariablesError) as caught:
        outlet_tolerance(factor, value)
    assert caught.value.problems[0].endswith(
        ": the factor is a finite number above 0 and the value a finite number"
    )


def test_an_outlet_id_follows_the_id_rule():
    with pytest.raises(VariablesError) as caught:
        outlet_id("V:101", "vapour")
    assert caught.value.problems[0].startswith(
        "the outlet id 'outlet_V:101_vapour' holds ':'"
    )


def test_a_member_that_is_not_one_identifier_is_not_read():
    data = edited_variable("H101_Tout")
    data["variables"][0]["hysys_handle"]["member"] = "Temperature (of Heated Feed)"
    reads = read_initial(parse_variables(data), BASE_CASE)
    assert reads.not_read["H101_Tout"] == (
        "the member is not one identifier: no read rule at M1"
    )


def test_a_file_without_an_equality_entry_fails_the_policy():
    data = cs4()
    data["constraints"] = [e for e in data["constraints"] if e["kind"] != "equality"]
    assert check_against_manifest(parse_variables(data), CS4_MARKS) == (
        "the file holds 0 equality entries (); the production target is exactly one",
    )


@pytest.mark.parametrize(
    ("edit", "problem"),
    [
        ({"unit": 3}, "marks.0: unit must be a string or null"),
        ({"list_entry": 3}, "marks.0: list_entry must be a string or null"),
    ],
)
def test_a_mark_record_s_unit_and_list_entry_are_strings_or_null(edit, problem):
    with pytest.raises(VariablesError) as caught:
        check_against_manifest(load_variables(CS4), [{**CS4_MARKS[0], **edit}])
    assert caught.value.problems == (problem,)


def test_the_extensive_rule_takes_a_plain_mark_record():
    variable = load_variables(CS4).variable("H2_to_tol_fresh")
    assert extensive_tunable_problem(CS4_MARKS[2], variable) is None
    with pytest.raises(VariablesError):
        extensive_tunable_problem({"variable_id": "H2_to_tol_fresh"}, variable)


def test_a_deep_value_given_as_data_is_refused_with_the_module_s_error():
    deep = _nested(3000)
    cases = [edited_variable("H101_Tout", lower=deep, upper=650)]
    data = cs4()
    data["constraints"].append({"id": "x", "kind": deep})
    cases.append(data)
    data = cs4()
    data["reported"] = [deep]
    cases.append(data)
    for data in cases:
        with pytest.raises(VariablesError):
            parse_variables(data)
    file = load_variables(CS4)
    with pytest.raises(VariablesError):
        check_against_manifest(file, [deep])
    with pytest.raises(VariablesError):
        check_against_manifest(file, [{**CS4_MARKS[0], "mark": deep}])
    with pytest.raises(VariablesError):
        with_initial(file, {"T101_P": deep})
    case = FakeCase({**BASE_CASE.values, ("Heated Feed", "Temperature"): deep})
    assert read_initial(file, case).not_read["H101_Tout"].startswith("unknown: ")


@pytest.mark.parametrize(
    ("value", "problem"),
    [
        ({"policy": math.nan}, "reference_point: holds nan, which JSON does not"),
        ({"policy": {1, 2}}, "reference_point: holds a set, which JSON does not"),
        ({1: "x"}, "reference_point: holds the key 1; JSON keys are strings"),
        (
            {"policy": _nested(PLAIN_MAX_DEPTH + 5)},
            "reference_point: nests more than 100 levels",
        ),
    ],
)
def test_the_plain_parts_are_plain_json(value, problem):
    data = cs4()
    data["reference_point"] = value
    data["notes"] = "x"
    assert refused(data) == (
        "the keys 'notes' are not keys of MANIFEST_SCHEMAS.md section 3 (variables, "
        "structural_tier, constraints, objectives, reported, identifier_rule, "
        "reference_point)",
        problem,
    )


def test_the_plain_parts_are_frozen_and_given_back_as_plain_json(tmp_path):
    file = load_variables(CS4)
    with pytest.raises(TypeError):
        file.reference_point["policy"] = "x"  # type: ignore[index]
    data = file.as_json()
    assert type(data["reference_point"]) is dict
    data["reference_point"]["policy"] = "x"
    assert file.as_json()["reference_point"] == cs4()["reference_point"]
    path = tmp_path / "deep.json"
    deep = cs4()
    deep["reference_point"] = {"policy": _nested(150)}
    path.write_text(json.dumps(deep), encoding="utf-8")
    with pytest.raises(VariablesError) as caught:
        load_variables(path)
    assert caught.value.problems == ("reference_point: nests more than 100 levels",)


def test_the_cs4_marks_of_session_fs_manifest_agree_one_to_one():
    """Contract test 7.2 (orch_decisions_e_variables.md, point 7.2), written by session
    F2 on 2026-11-28: session F's cs4 manifest, read only, through its ``marks``; the
    records handed to the check as plain mappings."""
    try:
        from sketch2sim.optim import spec_manifest
    except ImportError:
        pytest.skip("sketch2sim.optim.spec_manifest is not importable")
    from sketch2sim.optim.variables import BED_VOLUME, FEED_MOLAR_FLOW

    path = INPUTS / "spec_manifest.json"
    before = hashlib.sha256(path.read_bytes()).hexdigest()
    spec = spec_manifest.read_specification(path)
    records = json.loads(json.dumps(spec_manifest.marks(spec, feeds=["S1", "S3"])))
    file = load_variables(CS4)
    assert check_against_manifest(file, records) == ()
    marked = {r["variable_id"]: r for r in records}
    assert len(records) == len(marked) == 9
    tunable = {i for i, r in marked.items() if r["mark"] == "tunable"}
    structural = {i for i, r in marked.items() if r["mark"] == "structural"}
    assert tunable == {v.id for v in file.variables}
    assert structural == {v.id for v in file.structural_tier} == {"T101_N"}
    # the two bed volumes: probe 16's record (they waited for it until 2026-11-29)
    volumes = {"R101_V1": 31.038073392511983, "R101_V2": 12.428427836366676}
    for bed, volume in volumes.items():
        assert (marked[bed]["value"], marked[bed]["list_entry"]) == (volume, BED_VOLUME)
    assert marked["H2_to_tol_fresh"]["list_entry"] == FEED_MOLAR_FLOW
    others = set(marked) - {"R101_V1", "R101_V2", "H2_to_tol_fresh"}
    assert all(marked[i]["list_entry"] is None for i in others)
    assert hashlib.sha256(path.read_bytes()).hexdigest() == before
