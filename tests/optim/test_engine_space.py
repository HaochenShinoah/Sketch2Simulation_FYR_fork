"""Tests of the search space of E3 (sketch2sim.optim.engine.space): the seed streams,
the one map between the unit cube and a variable's unit (orch_decisions_m_optimizer.md,
point 6 (a)) and the searched, dropped and held candidates (point 8)."""

from __future__ import annotations

import copy
import math
from dataclasses import replace

import numpy as np
import pytest

from sketch2sim.optim.engine.feasibility import scaled_slack
from sketch2sim.optim.engine.space import (
    SEED_STREAMS,
    Candidate,
    ObjectiveSpec,
    SearchSpec,
    Space,
    SpaceError,
    purity_min_entry,
    stream_seed,
    to_u,
    to_x,
)
from sketch2sim.optim.variables import WAITING_BOUND, parse_variables

BELOW_1 = math.nextafter(1.0, 0.0)
ABOVE_0 = math.nextafter(0.0, 1.0)
OBJECTIVES = ("capex_MUSD", "opex_MUSD_y", "co2e_kg_t")

# a: lower 0, linear only; b and e: may be log-scaled; c: not searched (empty opposed_by)
SPEC = SearchSpec(
    (
        Candidate("a", 0.0, 10.0, 2.0),
        Candidate("b", 1.0, 1000.0, 10.0),
        Candidate("c", -5.0, 5.0, 1.0, searched=False),
        Candidate("d", 0.5, 2.0, 1.5),
        Candidate("e", 1e-3, 1e1, 0.1),
    ),
    (ObjectiveSpec("opex_MUSD_y"),),
)
HELD = {"a": 2.0, "b": 10.0, "c": 1.0, "d": 1.5, "e": 0.1}


# -- seeds (point 6) ---------------------------------------------------------------------


def test_stream_seed_is_the_seed_spawned_into_the_stream_then_the_index() -> None:
    assert SEED_STREAMS == {"morris": 0, "sobol": 1, "densify": 2}
    seeds = {}
    for seed in (0, 1, 2, 2**70 + 1):
        for stream, number in SEED_STREAMS.items():
            for index in range(30):
                draw = np.random.SeedSequence(seed).spawn(number + 1)[number]
                draw = draw.spawn(index + 1)[index]
                expected = int(draw.generate_state(1, dtype=np.uint32)[0])
                seeds[seed, stream, index] = stream_seed(seed, stream, index)
                assert seeds[seed, stream, index] == expected
    assert len(set(seeds.values())) == len(seeds) == 360  # differs by all three
    assert all(type(s) is int and 0 <= s < 2**32 for s in seeds.values())
    assert stream_seed(7, "morris") == stream_seed(7, "morris", 0)
    assert stream_seed(np.uint64(7), "densify", np.int8(2)) == stream_seed(
        7, "densify", 2
    )


def test_stream_seed_refuses_a_bad_seed_stream_or_index() -> None:
    for seed in (-1, np.int64(-1), True, np.bool_(True), 1.0, "1", None):
        with pytest.raises(SpaceError, match="the seed must be"):
            stream_seed(seed, "morris")
    for stream in ("screening", "Morris", "", None):
        with pytest.raises(SpaceError, match="is none of morris, sobol, densify"):
            stream_seed(1, stream)
    for index in (-1, np.int64(-1), False, 1.0, "0", None):
        with pytest.raises(SpaceError, match="the index must be"):
            stream_seed(1, "sobol", index)


# -- the map between the unit cube and a variable's unit (point 6 (a)) --------------------


@pytest.mark.parametrize(
    ("u", "lower", "upper", "log"),
    [
        (1.0, -0.1, 0.2, False),  # plain: 0.20000000000000004
        (1.0, 1.0, 3.0, True),  # plain: 3.0000000000000004
        (0.0, 7.0, 49.0, True),  # plain: 6.999999999999999
        (BELOW_1, 31.782, 427.582, True),  # plain: 427.58200000000016
        (ABOVE_0, 0.074, 3.716, True),  # plain: 0.07399999999999998
    ],
)
def test_exact_ends_where_the_plain_formula_leaves_the_bounds(u, lower, upper, log):
    plain = lower + u * (upper - lower)
    if log:
        plain = math.exp(math.log(lower) + u * (math.log(upper) - math.log(lower)))
    assert not lower <= plain <= upper  # E1 would refuse it: the error exit
    assert to_x(u, lower, upper, log) == (upper if u > 0.5 else lower)
    assert [to_x(end, lower, upper, log) for end in (0.0, 1.0)] == [lower, upper]
    assert [to_u(end, lower, upper, log) for end in (lower, upper)] == [0.0, 1.0]


def test_a_sweep_of_random_bounds_never_leaves_them() -> None:
    rng = np.random.default_rng(20261128)
    cases = []
    for _ in range(1000):
        lower = float(rng.choice((-1.0, 1.0)) * 10.0 ** rng.uniform(-9, 9))
        upper = lower + float(10.0 ** rng.uniform(-9, 9))
        positive = float(10.0 ** rng.uniform(-9, 9))
        cases += [
            (lower, max(upper, math.nextafter(lower, math.inf)), False),
            (lower, math.nextafter(lower, math.inf), False),  # adjacent floats
            (positive, positive * float(10.0 ** rng.uniform(1e-6, 9)), True),
            (positive, math.nextafter(positive, math.inf), True),
        ]
    for lower, upper, log in cases:
        xs = [to_x(u, lower, upper, log) for u in (0.0, 1.0, BELOW_1, ABOVE_0)]
        assert xs[:2] == [lower, upper], (lower, upper, log)
        assert all(lower <= x <= upper for x in xs), (lower, upper, log)
        assert [to_u(x, lower, upper, log) for x in xs[:2]] == [0.0, 1.0]
        assert all(0.0 <= to_u(x, lower, upper, log) <= 1.0 for x in xs)


@pytest.mark.parametrize("log", [False, True])
def test_the_map_is_linear_or_log_clips_and_to_u_inverts_it(log) -> None:
    want_x, want_u = (10.0, 0.5) if log else (50.5, 1 / 11)
    assert to_x(0.5, 1.0, 100.0, log) == pytest.approx(want_x, rel=1e-14)
    assert to_u(10.0, 1.0, 100.0, log) == pytest.approx(want_u, rel=1e-14)
    assert to_x(0.25, 2.0, 6.0) == 3.0 and to_u(5.0, 0.0, 10.0) == 0.5
    grid, values = np.linspace(0.0, 1.0, 41), np.linspace(0.02, 75.0, 41)
    xs = [to_x(u, 0.02, 75.0, log) for u in grid]
    assert [to_u(x, 0.02, 75.0, log) for x in xs] == pytest.approx(grid, abs=1e-12)
    us = [to_u(x, 0.02, 75.0, log) for x in values]
    assert [to_x(u, 0.02, 75.0, log) for u in us] == pytest.approx(values, rel=1e-12)
    assert {to_x(u, 2.0, 50.0, log) for u in (-0.5, -1e300, -0.0, -ABOVE_0)} == {2.0}
    assert {to_x(u, 2.0, 50.0, log) for u in (1.5, 1e300, 1.0 + 2**-52)} == {50.0}
    # below the lower bound, no log of 0 or of a negative value is taken
    assert {to_u(x, 2.0, 50.0, log) for x in (1.999, -1e300, 0.0, -3.0)} == {0.0}
    assert {to_u(x, 2.0, 50.0, log) for x in (50.001, 1e300)} == {1.0}


def test_a_value_or_a_bound_that_is_not_finite_and_bad_bounds_are_refused() -> None:
    for function in (to_x, to_u):
        for bad in (math.nan, math.inf, -math.inf):
            for args in ((bad, 1.0, 2.0), (0.5, bad, 2.0), (1.5, 1.0, bad)):
                for log in (False, True):
                    with pytest.raises(SpaceError, match="finite"):
                        function(*args, log)
        for bounds in ((1.0, 1.0, False), (2.0, 1.0, False), (2.0, 1.0, True)):
            with pytest.raises(SpaceError, match="lower < upper"):
                function(0.5, *bounds)
        for lower in (0.0, -0.0, -1.0):  # a log-scaled variable needs lower > 0
            for value in (0.0, 0.5):  # refused at u = 0 and at x = 0 too
                with pytest.raises(SpaceError, match="lower > 0"):
                    function(value, lower, 10.0, True)
    assert (to_x(0.5, -1.0, 10.0), to_u(4.5, -1.0, 10.0)) == (4.5, 0.5)  # linear


def test_the_linear_map_holds_where_the_width_overflows() -> None:
    lower, upper = -1e308, 1e308  # upper - lower overflows to inf
    got = [to_x(0.5, lower, upper), to_u(0.0, lower, upper), to_u(9e307, lower, upper)]
    assert got == [0.0, 0.5, pytest.approx(0.95)]  # actual: [1e308, 0.0, nan]


def test_to_u_on_log_bounds_whose_logs_round_together() -> None:
    middle = math.nextafter(1e300, math.inf)  # lower 1e300, upper two floats above
    assert 0.0 <= to_u(middle, 1e300, math.nextafter(middle, math.inf), True) <= 1.0


# -- candidates, objectives and the search spec (point 8) ----------------------------------


def test_a_candidate_and_an_objective_and_their_refusals() -> None:
    assert Candidate("v", 0.0, 1.0, 0.0).searched is True  # may start on a bound
    assert Candidate("v", 0.0, 1.0, 1.0, searched=False).initial == 1.0
    nan, inf = math.nan, math.inf
    bad = [(1.0, 1.0, 1.0), (2.0, 1.0, 1.5), (nan, 1.0, 0.5), (0.0, inf, 0.5)]
    bad += [(0.0, 1.0, 1.5), (0.0, 1.0, -0.5), (0.0, 1.0, nan), (0.0, 1.0, inf)]
    for lower, upper, initial in bad:  # bad bounds, then a bad initial
        with pytest.raises(SpaceError):
            Candidate("v", lower, upper, initial)
    assert ObjectiveSpec("opex_MUSD_y").direction == "min"
    assert ObjectiveSpec("purity", "max").direction == "max"
    for direction in ("minimize", "MIN", "", None):
        with pytest.raises(SpaceError, match="direction must be"):
            ObjectiveSpec("opex_MUSD_y", direction)
    assert issubclass(SpaceError, ValueError)


def test_searched_not_searched_and_held_in_the_file_s_order() -> None:
    assert (SPEC.searched, SPEC.not_searched) == (("a", "b", "d", "e"), ("c",))
    assert SPEC.held == HELD and list(SPEC.held) == list(HELD)
    assert SPEC.candidate("c") is SPEC.candidates[2]
    assert (SPEC.gp_slacks, SPEC.purity_min) == ((), None)
    SPEC.held["a"] = 9.0  # a new dict each time
    assert SPEC.held["a"] == 2.0
    spec = SearchSpec((Candidate("n", 0, 10, 3),), SPEC.objectives)
    assert spec.held == {"n": 3.0} and type(spec.held["n"]) is float
    with pytest.raises(SpaceError, match="'z' is not a candidate"):
        SPEC.candidate("z")
    one = Candidate("a", 0.0, 1.0, 0.5)
    for candidates, objectives, message in (
        ((), SPEC.objectives, "at least one candidate"),
        ((one, one), SPEC.objectives, "candidate ids repeat"),
        ((Candidate("a", 0.0, 1.0, 0.5, False),), SPEC.objectives, "no candidate is"),
        (SPEC.candidates, (), "at least one objective"),
    ):
        with pytest.raises(SpaceError, match=message):
            SearchSpec(candidates, objectives)


def _read(name: str, member: str, unit: str, **more: object) -> dict:
    return {"object": "stream", "name": name, "member": member, "unit": unit, **more}


def _candidate(vid: str, lower: float, upper: float, initial: float, opposed: list):
    entry = {"id": vid, "equipment": "E-1", "kind": "continuous", "unit": "-"}
    entry["hysys_handle"] = {"object": "stream", "name": vid, "member": "Temperature"}
    entry |= {"lower": lower, "upper": upper, "initial": initial}
    return entry | {"opposed_by": opposed}


def _outcome(entry_id, kind, read, limit, scale, unit=None) -> dict:
    entry = {"id": entry_id, "kind": "outcome", "type": kind, "class": "measurable"}
    entry |= {"read": read, "source": "-"}
    entry["limit"] = {"value": limit, "unit": read["unit"]}
    entry["slack_scale"] = {"value": scale, "unit": unit or read["unit"], "from": "-"}
    return entry


def _data() -> dict:
    """variables.json: four candidates (T101_P not searched), one structural entry, the
    entry of an outlet D0 added, a purity_min entry and three objectives."""
    bed = _read("R-101 Bed 1 Outlet", "Temperature", "C")
    vent = _read("V-101 Vent", "MolarFlow", "kgmole/h")
    purity = _read("S15", "ComponentMolarFractionValue", "-", components=["Benzene"])
    hidden = {"id": "convergence", "kind": "hidden", "class": "hidden"}
    stages = {"id": "T101_N", "equipment": "T-101", "kind": "integer", "unit": "stages"}
    stages |= {"lower": 20.0, "upper": 30.0, "initial": 25.0}
    stages["hysys_handle"] = {"object": "tray_section", "name": "T-101", "member": "N"}
    return {
        "variables": [
            _candidate("H101_Tout", 600.0, 700.0, 620.0, ["capex_MUSD", "bed1_T_max"]),
            _candidate("purge", 0.01, 0.5, 0.1, ["opex_MUSD_y"]),
            _candidate("T101_P", 150.0, 400.0, 230.0, []),
            _candidate("R101_V1", 1.0, 100.0, 10.0, ["capex_MUSD"]),
        ],
        "structural_tier": [stages],
        "constraints": [
            hidden | {"handled_by": "stage 1"},
            _outcome("bed1_T_max", "upper_limit", bed, 655.0, 10.0, "K"),
            _outcome("outlet_V-101_vapour", "upper_limit", vent, 1e-4, 1e-4),
            _outcome("benzene_purity", "purity_min", purity, 0.75, 0.25),
            {"id": "production", "kind": "equality", "enforced_by": "evaluator"},
        ],
        "objectives": [{"id": i, "direction": "min", "unit": "-"} for i in OBJECTIVES],
    }


def test_from_variables_reads_the_file_and_its_space_holds_the_not_searched() -> None:
    file = parse_variables(_data())
    spec = SearchSpec.from_variables(file)
    assert spec.candidates == (  # the structural tier holds no candidate
        Candidate("H101_Tout", 600.0, 700.0, 620.0, True),
        Candidate("purge", 0.01, 0.5, 0.1, True),
        Candidate("T101_P", 150.0, 400.0, 230.0, False),
        Candidate("R101_V1", 1.0, 100.0, 10.0, True),
    )
    assert spec.not_searched == ("T101_P",)
    assert spec.held == {v.id: v.initial for v in file.variables}  # E1's base row
    assert spec.objectives == tuple(ObjectiveSpec(i, "min") for i in OBJECTIVES)
    # the outcome entries in the file's order, but the completion outlet (point 9)
    assert spec.gp_slacks == ("bed1_T_max", "benzene_purity")
    assert spec.purity_min == purity_min_entry(file) == "benzene_purity"
    space = Space(spec, log={"R101_V1"})  # d = 3: T101_P is held in every request
    assert space.kept == spec.searched and space.unit_inputs(spec.held).shape == (3,)
    for u in ([0.0, 0.0, 0.0], [1.0, 1.0, 1.0], [0.3, 0.9, 0.5]):
        x = space.x_from_unit(u)
        assert list(x) == list(spec.held) and x["T101_P"] == 230.0
    assert space.x_from_unit([0.5] * 3)["R101_V1"] == pytest.approx(10.0, rel=1e-13)
    data = _data()
    data["objectives"][2]["direction"] = "max"
    spec = SearchSpec.from_variables(parse_variables(data))
    assert spec.objectives[2] == ObjectiveSpec("co2e_kg_t", "max")


def test_the_purity_is_pinned_without_a_purity_min_entry_and_two_are_refused() -> None:
    data = _data()
    del data["constraints"][3]
    file = parse_variables(data)
    spec = SearchSpec.from_variables(file)
    assert purity_min_entry(file) is None
    assert (spec.gp_slacks, spec.purity_min) == (("bed1_T_max",), None)
    data = _data()
    data["constraints"].append(copy.deepcopy(data["constraints"][3]) | {"id": "p2"})
    file = parse_variables(data)
    with pytest.raises(SpaceError, match="more than one purity_min"):
        purity_min_entry(file)
    with pytest.raises(SpaceError, match="more than one purity_min"):
        SearchSpec.from_variables(file)


def test_from_variables_refuses_a_file_not_ready_for_a_search() -> None:
    waits = "^purge: its bounds, initial and opposed_by must be set"
    for slots, message in (
        ({"opposed_by": None}, waits),  # no opposed_by at all: the file still waits
        ({"initial": None}, waits),
        ({"lower": None, "upper": None}, waits),
        ({"lower": WAITING_BOUND, "upper": WAITING_BOUND}, waits),
        ({"initial": 0.6}, "^purge: initial 0.6 must lie in"),  # outside the bounds
    ):
        data = _data()
        entry = data["variables"][1] | slots
        data["variables"][1] = {k: v for k, v in entry.items() if v is not None}
        with pytest.raises(SpaceError, match=message):
            SearchSpec.from_variables(parse_variables(data))
    data = _data()
    for entry in data["variables"]:
        entry["opposed_by"] = []
    with pytest.raises(SpaceError, match="no candidate is searched"):
        SearchSpec.from_variables(parse_variables(data))
    for objectives in (None, []):
        data = _data() | {"objectives": objectives}
        with pytest.raises(SpaceError, match="lists no objective"):
            SearchSpec.from_variables(parse_variables(data))


# -- the space: kept, dropped and held (points 8 and 11) ------------------------------------


def test_the_kept_ids_stand_in_the_file_s_order_and_bad_ones_are_refused() -> None:
    space = Space(SPEC)  # before screening: every searched candidate, none log-scaled
    assert space.kept == space.searched == ("a", "b", "d", "e") == Space(SPEC, ()).kept
    assert (space.log, space.dropped) == (frozenset(), ())
    assert space.kept_indices() == [0, 1, 2, 3]
    space = Space(SPEC, kept=["e", "b"], log=["b"])
    assert (space.kept, space.dropped) == (("b", "e"), ("a", "d"))
    assert space.kept_indices() == [1, 3]  # among the searched, not the candidates
    assert space.log == frozenset({"b"}) and isinstance(space.log, frozenset)
    for kept, log, message in (
        (("c",), (), "not searched"),
        (("z",), (), "not searched"),
        (("a", "a"), (), "kept ids repeat"),
        (("a", "b"), ("d",), "not kept"),  # a log flag on a dropped variable
        ((), ("c",), "not kept"),
        ((), ("z",), "not kept"),
        ((), ("a",), "lower > 0"),
    ):
        with pytest.raises(SpaceError, match=message):
            Space(SPEC, kept=kept, log=frozenset(log))


def test_x_from_unit_maps_the_kept_and_holds_the_dropped_and_not_searched() -> None:
    space = Space(SPEC, kept=("b", "e"), log={"b"})
    x = space.x_from_unit([0.5, 0.5])
    assert list(x) == ["a", "b", "c", "d", "e"]
    assert (x["a"], x["c"], x["d"]) == (2.0, 1.0, 1.5)
    assert x["b"] == to_x(0.5, 1.0, 1000.0, True) == pytest.approx(1000**0.5, rel=1e-13)
    assert x["e"] == to_x(0.5, 1e-3, 1e1) == pytest.approx(5.0005, rel=1e-13)
    ends = {**HELD, "b": 1.0, "e": 10.0}
    assert space.x_from_unit([0.0, 1.0]) == ends
    assert space.x_from_unit([-3.0, 7.0]) == ends  # clipped
    assert space.x_from_unit(np.array([0.0, 1.0])) == ends
    assert space.x_from_unit({"e": 1.0}) == {**HELD, "e": 10.0}  # b held
    x = space.x_from_unit([1.0, 0.0], ids=("a", "d"))  # dropped ones may be named
    assert x == {**HELD, "a": 10.0, "d": 0.5}
    assert space.x_from_unit({"a": 0.5}) == {**HELD, "a": 5.0}
    assert SPEC.held == HELD
    for coords, ids, message in (
        ({"c": 0.5}, None, "'c' is not searched: it is held"),
        ({"z": 0.5}, None, "'z' is not searched"),
        ([0.5, 0.5], ("a", "c"), "'c' is not searched"),
        ([0.5], None, "1 coordinates for 2 variables"),
        ([0.5, 0.5, 0.5], None, "3 coordinates for 2 variables"),
        ([0.5, math.nan], None, "finite"),
        ({"b": math.inf}, None, "finite"),
    ):
        with pytest.raises(SpaceError, match=message):
            space.x_from_unit(coords, ids)


def test_every_x_names_exactly_the_candidates_inside_their_bounds() -> None:
    space = Space(SPEC, log={"b", "e"})
    rng = np.random.default_rng(6)
    edges = [np.full(4, u) for u in (0.0, 1.0, BELOW_1, ABOVE_0)]
    for u in [*rng.uniform(-0.5, 1.5, size=(200, 4)), *edges]:
        x = space.x_from_unit(u)
        assert list(x) == list(HELD) and x["c"] == 1.0
        assert all(c.lower <= x[c.id] <= c.upper for c in SPEC.candidates)


def test_unit_inputs_cover_every_searched_candidate_in_the_file_s_order() -> None:
    space = Space(SPEC, kept=("b", "e"), log={"b"})
    inputs = space.unit_inputs(HELD)
    assert inputs.shape == (4,) and inputs.dtype == np.float64
    assert inputs == pytest.approx([0.2, 1 / 3, 2 / 3, 0.099 / 9.999], rel=1e-12)
    assert Space(SPEC).unit_inputs(HELD)[1] == pytest.approx(9 / 999, rel=1e-12)
    outside = {"a": 20.0, "b": 0.5, "d": -1.0, "e": 1e9, "more": 1.0}  # c is not read
    assert space.unit_inputs(outside).tolist() == [1.0, 0.0, 0.0, 1.0]
    with pytest.raises(SpaceError, match="no value for 'd'"):
        space.unit_inputs({"a": 1.0, "b": 2.0, "e": 0.5})
    with pytest.raises(SpaceError, match="finite"):
        space.unit_inputs({**HELD, "a": math.nan})
    for u in ([0.3, 0.6], [0.0, 1.0], [0.999, 0.001]):  # the inverse of x_from_unit
        inputs = space.unit_inputs(space.x_from_unit(u))
        assert inputs[space.kept_indices()] == pytest.approx(u, abs=1e-12)
        assert inputs[[0, 2]].tolist() == [0.2, 2 / 3]  # the dropped ones at initial


def test_unit_matrix_stacks_the_unit_inputs_one_row_each() -> None:
    space = Space(SPEC, kept=("b", "e"), log={"b", "e"})
    xs = [space.x_from_unit(u) for u in ([0.3, 0.6], [0.0, 1.0], [0.999, 0.001])]
    matrix = space.unit_matrix(xs)
    assert matrix.shape == (3, 4) and matrix.dtype == np.float64
    assert np.array_equal(matrix, np.stack([space.unit_inputs(x) for x in xs]))
    assert np.array_equal(space.unit_matrix(iter(xs)), matrix)
    assert space.unit_matrix([]).shape == (0, 4)


def test_parsed_required_slacks_keep_all_measured_outlets_without_row_evidence() -> (
    None
):
    data = _data()
    extra = _outcome(
        "outlet_E-102_liquid",
        "upper_limit",
        _read("E-102 trace", "MolarFlow", "kgmole/h"),
        1e-5,
        1e-5,
    )
    data["constraints"].insert(1, extra)
    file = parse_variables(data)
    before = file.as_json()
    spec = SearchSpec.from_variables(file)
    assert (
        spec.required_slacks
        == tuple(entry.id for entry in file.outcome_entries())
        == (
            "outlet_E-102_liquid",
            "bed1_T_max",
            "outlet_V-101_vapour",
            "benzene_purity",
        )
    )
    assert spec.gp_slacks == ("bed1_T_max", "benzene_purity")
    assert spec.purity_min == "benzene_purity" and file.as_json() == before
    assert "required_slacks" not in before
    observed = dict.fromkeys(spec.gp_slacks, 1.0)
    rows = [
        {
            "gate": {
                "status": "ok",
                "slacks": dict(observed),
                "scaled_slacks": dict(observed),
            }
        }
        for _ in range(2)
    ]
    for row in rows:
        missing = [
            name for name in spec.required_slacks if scaled_slack(row, name) is None
        ]
        assert missing == ["outlet_E-102_liquid", "outlet_V-101_vapour"]


def test_empty_parsed_outcomes_and_legacy_direct_constructors_remain_distinct() -> None:
    data = _data()
    data["constraints"] = [
        entry for entry in data["constraints"] if entry["kind"] != "outcome"
    ]
    parsed = SearchSpec.from_variables(parse_variables(data))
    assert parsed.required_slacks == parsed.gp_slacks == ()
    assert SearchSpec(SPEC.candidates, SPEC.objectives).required_slacks is None
    legacy = SearchSpec(SPEC.candidates, SPEC.objectives, ("purity",), "purity")
    assert legacy.gp_slacks == ("purity",) and legacy.required_slacks is None
    assert replace(legacy, gp_slacks=("changed",)).required_slacks is None
    full = SearchSpec(
        SPEC.candidates,
        SPEC.objectives,
        ("purity",),
        "purity",
        ("outlet_trace", "purity"),
    )
    assert (full.gp_slacks, full.required_slacks) == (
        ("purity",),
        ("outlet_trace", "purity"),
    )
    assert replace(SPEC, required_slacks=()).required_slacks == ()


@pytest.mark.parametrize(
    ("gp", "required", "reason"),
    [
        (("temperature", "temperature"), None, "repeat"),
        ((), ("outlet_trace", "outlet_trace"), "repeat"),
        (("temperature",), (), "subset"),
        (("temperature",), ("purity",), "subset"),
        ((), "outlet_trace", "sequence"),
        ("temperature", ("temperature",), "sequence"),
        ((), {"outlet_trace"}, "sequence"),
        ((), (" ",), "nonblank"),
        ((), (42,), "nonblank"),
    ],
)
def test_slack_identifiers_are_an_ordered_unique_sequence_with_all_gp_targets(
    gp, required, reason
):
    with pytest.raises(SpaceError, match=reason):
        SearchSpec(
            SPEC.candidates, SPEC.objectives, gp_slacks=gp, required_slacks=required
        )


def test_direct_synthetic_slack_inputs_are_frozen_without_sorting():
    gp = ["upper_temperature", "purity"]
    required = ["outlet_vapour", "upper_temperature", "outlet_liquid", "purity"]
    spec = SearchSpec(
        SPEC.candidates, SPEC.objectives, gp_slacks=gp, required_slacks=required
    )
    gp.reverse()
    required.clear()
    assert spec.gp_slacks == ("upper_temperature", "purity")
    assert spec.required_slacks == (
        "outlet_vapour",
        "upper_temperature",
        "outlet_liquid",
        "purity",
    )
