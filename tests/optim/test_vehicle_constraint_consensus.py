"""Guarded replay of the VehicleSafety cap-25 constraint callback and its opt-in.

Inputs are the fifth subproblem of the preserved cap-25/seed-0 request journal
(SHA-256 848e2fdd06eafd23e7afe80f371a523e84c57ccf354eb999c80418c652e02fe4).
The raw history here is reconstructed by normalizing the recorded physical
coordinates. No scientific objective or native optimizer is called.
"""

import hashlib
import json
from copy import deepcopy
from dataclasses import replace
from fractions import Fraction
from types import SimpleNamespace

import numpy as np
import pytest
from scipy import optimize

from sketch2sim.optim.engine import backbone, loop
from sketch2sim.optim.engine.harness import provenance
from sketch2sim.optim.engine.harness import vehicle_sequence as sequence
from sketch2sim.optim.engine.harness.multiobjective import BRANIN_CURRIN, VEHICLE_SAFETY
from sketch2sim.optim.evaluator import Evaluation
from sketch2sim.optim.settings.loader import canonical_json

POLICY = "vehicle-constraint-vector-v1"
DIMS = ("x1", "x2", "x3", "x4", "x5")
ROLES = ("capex_MUSD", "opex_MUSD_y", "co2e_kg_t")
CAPS = {ROLES[0]: 1688.7019860333332, ROLES[2]: 0.05042222222222219}
QUERY = np.array(
    [
        1.2844038766701587e-35,
        1.468219141756058e-19,
        2.1256208754311157e-36,
        0.29383781201890313,
        1.0,
    ]
)
VECTOR = ["0x1.06d2acf964180p-7", "-0x1.49e033478f8a0p-5"]
REASON = "several possible measured origins in the all-shift enclosure"

# eval_id, stored origin, x1..x5 in the physical box, published f1..f3.
OBSERVATIONS = """\
212 backbone 1.0 1.0 1.0 1.4745385390479593 3.0 1674.2838077598403 9.07766477836158 0.05231933558685654
232 backbone 1.2000000000000002 1.0 1.0 1.474538539047959 3.0 1674.7552734598403 9.201692380325936 0.054479335586856525
233 backbone 1.0 1.2000000000000002 1.0 1.474538539047959 3.0 1674.7482084598405 8.976117294754902 0.062055424634703364
234 backbone 1.0 1.0 1.2000000000000002 1.474538539047959 3.0 1675.1975831198404 9.12119677836158 0.054723218347540833
235 backbone 1.0 1.0 1.0 1.6745385390479592 3.0 1675.8280804198405 9.354704217676804 0.05274432361710563
236 backbone 1.0 1.0 1.0 1.474538539047959 2.8000000000000003 1673.3926176798404 9.06044477836158 0.05391933558685652
237 backbone 1.4000000000000001 1.0 1.0 1.474538539047959 3.0 1675.2267391598402 9.316871982290294 0.056639335586856514
238 backbone 1.0 1.4000000000000001 1.0 1.474538539047959 3.0 1675.2126091598404 8.874569811148218 0.06986351368255012
239 backbone 1.0 1.0 1.4000000000000001 1.474538539047959 3.0 1676.1113584798404 9.13723277836158 0.057127101108225185
240 backbone 1.0 1.0 1.0 1.274538539047959 3.0 1672.7395350998404 8.814737339046358 0.052766347556607425
241 backbone 1.0 1.0 1.0 1.474538539047959 2.6000000000000005 1672.5014275998403 9.04322477836158 0.05551933558685652
242 backbone 1.0 1.0 1.0 1.6345385390479368 3.0 1675.5192258878403 9.298167369813727 0.05258956601105573
243 backbone 1.0 1.0 1.0 1.7945385390479143 3.0 1676.75464401584 9.527701641265873 0.05341787643525481
245 backbone 1.0 1.0 1.0 1.3545385390479594 3.0 1673.3572441638405 8.918214874772447 0.05248290276870708
246 backbone 1.0 1.0 1.0 1.5876756240378016 3.0 1675.15738029575 9.232648394959861 0.05245262627606846
247 backbone 1.0 1.0 1.0 1.7008127090276444 3.0 1676.0309528316595 9.392147851558144 0.05286495696528036
248 backbone 1.0707106781186546 1.0 1.0 1.474538539047959 3.0 1674.4504960566237 9.122526277763216 0.05308301091053799
249 backbone 1.0 1.0 1.0 1.5311070815428829 3.0 1674.7205940277952 9.154592106660726 0.052351100931462495
250 backbone 1.0 1.0 1.0 1.5876756240378063 3.0 1675.15738029575 9.232648394959869 0.05245262627606846
"""


def receipts():
    rows = []
    for line in OBSERVATIONS.splitlines():
        eval_id, origin, *numbers = line.split()
        coords, values = numbers[:5], numbers[5:]
        rows.append(
            {
                "eval_id": int(eval_id),
                "origin": origin,
                "base_case_id": "vehicle_safety",
                "x": dict(zip(DIMS, map(float, coords), strict=True)),
                "metrics": dict(zip(ROLES, map(float, values), strict=True)),
                "gate": {"status": "ok", "slacks": {}, "scaled_slacks": {}},
            }
        )
    return rows


def unit(row):
    return (np.asarray([row["x"][k] for k in DIMS]) - 1) / 2


def forbidden(*args, **kwargs):
    pytest.fail("This stand-in must never run a scientific objective or an optimizer")


@pytest.fixture(autouse=True)
def refuse_science(monkeypatch):
    # Keep the actual function objects available for the source authentication.
    # A Python profile stops even a direct accidental call before its body executes.
    import sys

    from scipy.optimize import _minimize

    from sketch2sim.optim.engine.harness import multiobjective

    codes = {
        _minimize.minimize.__code__,
        multiobjective.vehicle_safety.__code__,
        multiobjective.MultiObjectiveProblem.objective_values.__code__,
        sequence.StandInEvaluator.evaluate.__code__,
    }
    previous = sys.getprofile()

    def guard(frame, event, arg):
        if event == "call" and frame.f_code in codes:
            forbidden()
        if previous is not None:
            previous(frame, event, arg)

    sys.setprofile(guard)
    try:
        yield
    finally:
        sys.setprofile(previous)


def make_replay(witness, *, required=(), caps=CAPS):
    rows = receipts()
    objectives = sequence.VehicleSafetyRoles().spec.objectives
    if required:
        for row in rows:
            for key in ("slacks", "scaled_slacks"):
                row["gate"][key] = {name: 0.0 for name in required}
    sub = backbone._Subproblem(
        objectives,
        1,
        0.001,
        backbone.archive_frame(rows, objectives, required),
        dict(caps),
        required,
    )
    run = backbone.BackboneRun(
        "recorded fifth subproblem", dict(caps), 25, (0.1, 1e-6), (0.1, 1e-6)
    )
    run.selected_start = rows[0]
    run.start_unit = tuple(unit(rows[0]))
    lookup = {tuple(row["x"].values()): row for row in rows}
    requests = []

    def replay_receipt(request):
        coords = tuple(request.x[k] for k in DIMS)
        row = lookup[coords]
        requests.append(row["eval_id"])
        return Evaluation(row, row["eval_id"] == 212)

    space = SimpleNamespace(
        kept=DIMS,
        x_from_unit=lambda point: dict(
            zip(DIMS, 1.0 + 2.0 * np.asarray(point), strict=True)
        ),
    )
    assert backbone._authenticated_native(
        optimize.minimize, optimize.NonlinearConstraint
    )
    driver = backbone._SolverCalls(
        replay_receipt,
        space,
        sub,
        run,
        {},
        SimpleNamespace(after_row=lambda *args: None),
        True,
        vehicle_constraint_witness=witness,
    )
    for row in rows:
        point = unit(row)
        driver.objective(point)
        if required or caps:
            driver.constraints(point)
        driver.callback(point)
    assert requests == [r["eval_id"] for r in rows]
    driver.evaluate = forbidden
    assert (run.objective_calls, run.new_rows, run.served_calls) == (19, 18, 1)
    return driver


def candidate_rows(driver):
    candidates = driver._bounded_candidates(QUERY)
    assert [driver.evaluations[k]["eval_id"] for k in candidates] == [246, 250]
    return [driver.evaluations[k] for k in candidates]


def float_hex(vector):
    return [float(v).hex() for v in vector]


def test_exact_archived_vector_retains_every_row_and_replay_step():
    events = []
    driver = make_replay(events.append)
    original = deepcopy(driver.archive)
    old_counts = (
        driver.run.objective_calls,
        driver.run.new_rows,
        driver.run.served_calls,
    )
    first, second = candidate_rows(driver)
    assert first["x"]["x4"] != second["x"]["x4"]
    assert first["metrics"][ROLES[1]] != second["metrics"][ROLES[1]]
    assert driver._unshifted_base() is None
    for ordinal in (20, 21):
        result = driver.constraints(QUERY)
        assert float_hex(result) == VECTOR
        event = events[-1]
        assert event["constraint_ordinal"] == ordinal
        assert event["objective_calls"] == 19
        assert event["query_hex"] == float_hex(QUERY)
        assert event["vector_hex"] == VECTOR and event["slack_ids"] == []
        assert event["caps"] == [[k, v.hex()] for k, v in CAPS.items()]
        assert [r["eval_id"] for r in event["candidates"]] == [246, 250]
        assert event["candidates"] == [
            {"eval_id": row["eval_id"], "projected_key": unit(row).tobytes().hex()}
            for row in (first, second)
        ]
        assert event["raw_history"] == [
            {
                "eval_id": row["eval_id"],
                "projected_key": unit(row).tobytes().hex(),
                "raw_key": unit(row).tobytes().hex(),
            }
            for row in original.values()
        ]
        assert event["raw_max_hex"] == float(1).hex() and event["maxiter"] == 5000
        assert (
            Fraction(*event["magnitude"]),
            Fraction(*event["enclosure_radius"]),
        ) == backbone._all_shift_enclosure(1.0, 5000)
        assert event["kept"] == list(DIMS)
        assert (
            event["scipy_version"] == "1.18.1"
            and event["scipy_sources"] == backbone._AUDITED_SOURCES
        )
        assert driver.last_read == QUERY.tobytes()
        assert driver.archive == original
        assert (
            driver.run.objective_calls,
            driver.run.new_rows,
            driver.run.served_calls,
        ) == old_counts
        assert driver.run.solver_solution is None and driver.pending is None
        assert len(driver.evaluations) == 19 and len(driver.raw_history) == 19
    assert len(events) == 2


def test_default_remains_unresolved_and_returned_solution_still_requires_exact_row():
    legacy = make_replay(None)
    with pytest.raises(backbone._UnknownPoint, match=REASON) as error:
        legacy.constraints(QUERY)
    assert error.value.diagnostic.candidate_eval_ids == (246, 250)
    assert not legacy.raw_history
    events = []
    driver = make_replay(events.append)
    with pytest.raises(
        backbone._UnknownPoint, match="absent from the objective filter"
    ):
        driver.reread(QUERY, context="returned solution")
    for row in candidate_rows(driver):
        assert driver.reread(unit(row), context="returned solution") is row
    assert not events


@pytest.mark.parametrize(
    "value", [None, float("nan"), float("inf"), float("-inf"), True, "missing", 1.0]
)
@pytest.mark.parametrize("metric", [ROLES[0], ROLES[2]])
def test_any_unusable_or_different_cap_component_refuses_original_query(metric, value):
    events = []
    driver = make_replay(events.append)
    row = candidate_rows(driver)[1]
    if value == "missing":
        del row["metrics"][metric]
    else:
        row["metrics"][metric] = value
    with pytest.raises(backbone._UnknownPoint, match=REASON):
        driver.constraints(QUERY)
    assert not events


@pytest.mark.parametrize(
    "failure",
    ["raw-missing", "scaled-missing", "nonfinite", "signed-zero", "failed-row"],
)
def test_slack_comparison_requires_full_finite_values_and_signed_zero(failure):
    events = []
    driver = make_replay(events.append, required=("z", "a"))
    row = candidate_rows(driver)[1]
    if failure == "failed-row":
        row["gate"]["status"] = "failed"
    elif failure.endswith("-missing"):
        del row["gate"]["slacks" if failure == "raw-missing" else "scaled_slacks"]["z"]
    elif failure == "nonfinite":
        row["gate"]["scaled_slacks"]["z"] = np.nan
    else:
        row["gate"]["scaled_slacks"]["z"] = -0.0
    with pytest.raises(backbone._UnknownPoint, match=REASON):
        driver.constraints(QUERY)
    assert not events


def test_complete_vector_keeps_slack_and_cap_component_order():
    events = []
    driver = make_replay(
        events.append, required=("z", "a"), caps=dict(reversed(tuple(CAPS.items())))
    )
    for row in candidate_rows(driver):
        row["gate"]["slacks"] = {"a": -2, "z": 4}
        row["gate"]["scaled_slacks"] = {"a": -1, "z": 2}
    assert float_hex(driver.constraints(QUERY)) == [
        (-1.0).hex(),
        (2.0).hex(),
        *reversed(VECTOR),
    ]
    assert events[0]["slack_ids"] == ["a", "z"]
    assert [k for k, _ in events[0]["caps"]] == list(reversed(CAPS))


@pytest.mark.parametrize(
    "damage,reason",
    [
        ("source", "unauthenticated"),
        ("raw", "history is incomplete"),
        ("count", "history is incomplete"),
        ("bounds", "no certified finite"),
        ("maxiter", "no certified finite"),
        ("witness", REASON),
        ("pending", "did not share the active"),
    ],
)
def test_uncertified_history_or_unpaired_objective_always_refuses(damage, reason):
    events = []
    driver = make_replay(events.append)
    if damage == "source":
        driver.native = False
    elif damage == "raw":
        driver.raw_complete = False
    elif damage == "count":
        driver.confirmed_calls -= 1
    elif damage == "bounds":
        driver.raw_max = float("inf")
    elif damage == "maxiter":
        driver.iteration_limit = 10**18
    elif damage == "witness":
        driver.raw_history.pop()
    else:
        driver.pending = next(iter(driver.evaluations))
    with pytest.raises(backbone._UnknownPoint, match=reason):
        driver.constraints(QUERY)
    assert not events


def test_third_candidate_also_has_to_agree():
    events = []
    driver = make_replay(events.append)
    first, _ = candidate_rows(driver)
    third = deepcopy(first)
    third["eval_id"] = 999
    coords = unit(third)
    coords[3] = np.nextafter(coords[3], np.inf)
    key = coords.tobytes()
    assert key not in driver.evaluations
    driver.evaluations[key] = third
    driver.pending = key
    driver.run.objective_calls += 1
    driver.run.new_rows += 1
    driver.constraints(coords)
    driver.callback(coords)
    assert float_hex(driver.constraints(QUERY)) == VECTOR
    assert [c["eval_id"] for c in events[0]["candidates"]] == [246, 250, 999]
    third["metrics"][ROLES[2]] = 0.1
    with pytest.raises(backbone._UnknownPoint, match=REASON):
        driver.constraints(QUERY)
    assert len(events) == 1


def test_a_failed_observation_takes_priority_and_other_normal_reads_add_no_witness():
    events = []
    driver = make_replay(events.append)
    unique = next(iter(driver.evaluations))
    point = np.frombuffer(unique, dtype=np.float64)
    row = driver.evaluations[unique]
    assert float_hex(driver.constraints(point)) == float_hex(
        driver._constraint_values(row)
    )
    driver.pending = unique
    assert float_hex(driver.constraints(point)) == float_hex(
        driver._constraint_values(row)
    )
    driver.run.failure_row = {"eval_id": 6000}
    assert np.isnan(driver.constraints(QUERY)).all()
    with pytest.raises(StopIteration):
        driver.callback(QUERY)
    assert not events


@pytest.mark.parametrize(
    "point,reason",
    [
        (np.array([0.5] * 5), "no possible measured origin"),
        (np.array([0.5] * 4), "wrong-dimensional"),
        (np.array([np.nan] * 5), "nonfinite"),
    ],
)
def test_empty_or_invalid_query_never_writes_a_vector(point, reason):
    events = []
    driver = make_replay(events.append)
    with pytest.raises(backbone._UnknownPoint, match=reason):
        driver.constraints(point)
    assert not events


def test_unshifted_bitwise_ambiguity_is_not_an_all_shift_certificate():
    events = []
    driver = make_replay(events.append)
    first, second = candidate_rows(driver)
    first_key, second_key = unit(first).tobytes(), unit(second).tobytes()
    # Stand-in for two stored origins with one exact reconstruction.
    driver.run.effective_radii = (0.1, 1)
    driver.raw_by_point[first_key].add(second_key)
    with pytest.raises(backbone._UnknownPoint, match="same bitwise reconstruction"):
        driver.constraints(unit(second))
    assert not events


def test_cannot_return_vector_without_durably_recording_it():
    def refuse(_):
        raise OSError("unavailable evidence stream")

    driver = make_replay(refuse)
    before = driver.last_read
    with pytest.raises(OSError, match="unavailable evidence stream"):
        driver.constraints(QUERY)
    assert driver.last_read == before


def test_repeated_projected_row_preserves_its_distinct_unclipped_raw_callback():
    events = []
    driver = make_replay(events.append)
    row = candidate_rows(driver)[0]
    projected = unit(row)
    raw = projected.copy()
    raw[0], raw[4] = -1e-12, 1.125
    driver.pending = projected.tobytes()
    driver.run.objective_calls += 1
    driver.run.served_calls += 1
    driver.constraints(raw)
    driver.callback(raw)
    assert float_hex(driver.constraints(QUERY)) == VECTOR
    event = events[0]
    assert event["raw_history"][-1] == {
        "eval_id": 246,
        "projected_key": projected.tobytes().hex(),
        "raw_key": raw.tobytes().hex(),
    }
    assert len(event["raw_history"]) == event["objective_calls"] == 20
    assert event["raw_max_hex"] == (1.125).hex()
    assert Fraction(*event["magnitude"]) == 2 and driver.run.new_rows == 18


def slot_settings():
    return {
        "constraint_policy": POLICY,
        "solve_budget": 400,
        "phase_range": [0, 3],
        "optimizer": {"backbone_evals_per_run": 50, "solve_budget": 400, "seed": 0},
    }


@pytest.mark.parametrize(
    "change",
    [
        "other-problem",
        "lookalike",
        "default",
        "unregistered-version",
        "other-arm",
        "occupied",
        "other-seed",
        "other-allowance",
        "diagnostic",
        "other-budget",
        "other-optimizer-budget",
        "other-optimizer-seed",
        "missing-optimizer",
        "extra-name",
    ],
)
def test_low_level_registration_admits_single_scoped_jsonl_name_only(tmp_path, change):
    problem, policy, slot, arm = (
        VEHICLE_SAFETY,
        slot_settings(),
        0,
        "vehicle_sequence_50",
    )
    filename = "constraint_vectors.jsonl"
    if change == "other-problem":
        problem = BRANIN_CURRIN
    elif change == "lookalike":
        problem = replace(VEHICLE_SAFETY)
    elif change == "default":
        del policy["constraint_policy"]
    elif change == "unregistered-version":
        policy["constraint_policy"] += "-other"
    elif change == "other-arm":
        arm = "diagnostic"
    elif change == "occupied":
        policy["optimizer"]["backbone_evals_per_run"] = 25
        arm = "vehicle_sequence_25"
    elif change == "other-seed":
        slot = 5
    elif change == "other-allowance":
        policy["optimizer"]["backbone_evals_per_run"] = 30
        arm = "vehicle_sequence_30"
    elif change == "diagnostic":
        policy["phase_range"] = [0, 2]
    elif change == "other-budget":
        policy["solve_budget"] = 399
    elif change == "other-optimizer-budget":
        policy["optimizer"]["solve_budget"] = 399
    elif change == "other-optimizer-seed":
        policy["optimizer"]["seed"] = 2
    elif change == "missing-optimizer":
        policy["optimizer"] = None
    elif change == "extra-name":
        filename = "Constraint_Vectors.jsonl"
    out = tmp_path / "never-claimed"
    with pytest.raises(ValueError, match="invalid extra harness artifact names"):
        provenance.begin_harness_run(
            problem,
            arm=arm,
            seed=slot,
            settings=policy,
            out=out,
            extra_files=(filename,),
        )
    assert not out.exists()


@pytest.mark.parametrize(
    "cap,seed,policy",
    [
        (11, 0, POLICY),
        (25, 0, POLICY),
        (50, 0, "unknown"),
        (30, 0, POLICY),
        (50, 5, POLICY),
    ],
)
def test_public_entry_refuses_old_slots_and_bad_inputs_before_opening_output(
    tmp_path, cap, seed, policy
):
    folder = tmp_path / "unclaimed"
    with pytest.raises(ValueError):
        sequence.run_vehicle_sequence(
            seed=seed, calls_per_subproblem=cap, out=folder, constraint_policy=policy
        )
    assert not folder.exists()


def test_exact_thirteen_slots_reach_real_provenance_registration(monkeypatch, tmp_path):
    class Registered(Exception):
        pass

    reached = []

    def record(problem, *, arm, seed, settings, out, extra_files):
        assert problem is VEHICLE_SAFETY
        assert settings["constraint_policy"] == POLICY
        assert settings["solve_budget"] == 400 and settings["phase_range"] == [0, 3]
        assert extra_files == ("execution.json", "constraint_vectors.jsonl")
        reached.append((arm, seed))
        raise Registered

    monkeypatch.setattr(sequence, "begin_harness_run", record)
    for seed in range(5):
        for cap in (11, 25, 50):
            try:
                sequence.run_vehicle_sequence(
                    seed=seed,
                    calls_per_subproblem=cap,
                    out=tmp_path / "unclaimed",
                    constraint_policy=POLICY,
                )
            except Registered:
                continue
            except ValueError:
                assert (seed, cap) in ((0, 11), (0, 25))
            else:
                pytest.fail("unexpected scientific execution")
    assert reached == [
        ("vehicle_sequence_50", 0),
        *[
            (f"vehicle_sequence_{cap}", seed)
            for seed in range(1, 5)
            for cap in (11, 25, 50)
        ],
    ]
    assert not (tmp_path / "unclaimed").exists()


def install_registered_replay(monkeypatch):
    """Replace just science and the pre/post search phases with recorded-data ports."""
    assert backbone._authenticated_native(
        optimize.minimize, optimize.NonlinearConstraint
    )
    source_rows = receipts()
    source_rows[0]["origin"] = "base"
    by_x = {tuple(row["x"].values()): row for row in source_rows}

    class ReceiptPort:
        def __init__(self, problem, *, base_case_id, run_id, solve_budget):
            assert problem is VEHICLE_SAFETY and solve_budget == 400
            self.base_case_id = base_case_id
            self.run_id = run_id
            self.rows = []

        def evaluate(self, request):
            row = by_x[tuple(request.x[k] for k in DIMS)]
            stored = next(
                (r for r in self.rows if r["eval_id"] == row["eval_id"]), None
            )
            if stored is not None:
                return Evaluation(stored, True)
            native = {
                **row,
                "run_id": self.run_id,
                "metrics": {
                    f"f{i}": row["metrics"][name] for i, name in enumerate(ROLES, 1)
                },
            }
            self.rows.append(native)
            return Evaluation(native, False)

    def base(search):
        return search.evaluate(backbone.Request(x=source_rows[0]["x"], origin="base"))

    def exact_preimage(row):
        # Forward interpolation can map adjacent unit coordinates to different
        # physical doubles. Select an explicit feasible preimage of each stored
        # physical coordinate for this fixture; original raw keys were not saved.
        from sketch2sim.optim.engine.space import to_x

        result = unit(row)
        for index, physical in enumerate(row["x"].values()):
            middle = result[index]
            lo = hi = middle
            for _ in range(8):
                if to_x(lo, 1.0, 3.0) == physical:
                    result[index] = lo
                    break
                if to_x(hi, 1.0, 3.0) == physical:
                    result[index] = hi
                    break
                lo, hi = np.nextafter(lo, -np.inf), np.nextafter(hi, np.inf)
            else:
                pytest.fail(f"no fixture preimage of physical {physical}")
        return result

    monkeypatch.setattr(loop._FourPhaseSearch, "base_row", base)
    monkeypatch.setattr(sequence, "StandInEvaluator", ReceiptPort)
    monkeypatch.setattr(sequence, "hypervolume", lambda *args: 0.0)
    for name in ("screening", "choose_kept", "initial_design"):
        monkeypatch.setattr(loop._FourPhaseSearch, name, lambda *args: None)
    monkeypatch.setattr(
        loop._FourPhaseSearch,
        "_freeze_boundary",
        lambda search: search.record.set("reference_point", {"stand_in": True}),
    )
    monkeypatch.setattr(loop._FourPhaseSearch, "_densify", forbidden)
    monkeypatch.setattr(backbone, "_gap_caps", lambda *args: dict(CAPS))
    monkeypatch.setattr(backbone._Checkpoints, "after_row", lambda *args: None)
    starts = []

    def scripted_callbacks(fun, start, *, constraints, callback, **opts):
        starts.append(start.copy())
        assert opts["options"]["maxiter"] == 5000
        points = (
            [start]
            if len(starts) < 5
            else [start, *map(exact_preimage, source_rows[1:])]
        )
        for point in points:
            fun(point)
            if constraints:
                constraints[0].fun(point)
            callback(point)
        if len(starts) == 5:
            for _ in range(2):
                assert float_hex(constraints[0].fun(QUERY)) == VECTOR
        return SimpleNamespace(
            status=2 if len(starts) == 5 else 0,
            success=False,
            maxcv=0.0,
            message="fixture terminal",
            x=points[-1],
        )

    # Only this scripted port stands in for the audited callback order in this unit test.
    monkeypatch.setattr(optimize, "minimize", scripted_callbacks)
    monkeypatch.setattr(
        backbone,
        "_authenticated_native",
        lambda solver, constraint: (
            solver is scripted_callbacks and constraint is optimize.NonlinearConstraint
        ),
    )
    return starts


@pytest.mark.parametrize("opt_in", [True, False])
def test_normal_public_entry_through_loop_backbone_and_native_binding(
    tmp_path, monkeypatch, opt_in
):
    starts = install_registered_replay(monkeypatch)
    folder = tmp_path / "slot"
    options = {"constraint_policy": POLICY} if opt_in else {}
    rows, summary, record = sequence.run_vehicle_sequence(
        seed=0, calls_per_subproblem=50, out=folder, **options
    )
    assert [row["eval_id"] for row in rows] == [row["eval_id"] for row in receipts()]
    assert summary["paid"] == 19 and summary["checks"] == 0
    assert len(starts) == 5
    assert summary["last_phase"] == 2 and summary["runs"][-1]["objective_calls"] == 19
    assert (
        summary["runs"][-1]["new_rows"] == 18
        and summary["runs"][-1]["served_calls"] == 1
    )
    assert record["provenance"]["status"] == "incomplete"
    assert record["provenance"]["arm"] == "vehicle_sequence_50"
    inputs = record["provenance"]["settings"]
    execution = json.loads((folder / "execution.json").read_bytes())
    witness = folder / "constraint_vectors.jsonl"
    if opt_in:
        assert summary["reason"] == "solver_unsuccessful"
        assert (
            inputs["constraint_policy"]
            == execution["constraint_policy"]
            == summary["constraint_policy"]
            == POLICY
        )
        events = summary["constraint_vector_uses"]
        assert len(events) == 2 and summary["first_constraint_vector_use"] == events[0]
        assert [e["constraint_ordinal"] for e in events] == [20, 21]
        for event in events:
            assert (
                event["source_run_id"]
                == execution["source_run_id"]
                == record["provenance"]["source_run_id"]
            )
            assert (
                event["input_sha256"]
                == execution["input_sha256"]
                == record["provenance"]["input_sha256"]
            )
            assert (
                event["subproblem"],
                event["calls_per_subproblem"],
                event["seed"],
            ) == (5, 50, 0)
            assert [c["eval_id"] for c in event["candidates"]] == [246, 250]
            assert event["vector_hex"] == VECTOR and event["objective_calls"] == 19
            assert len(event["raw_history"]) == 19
        assert witness.read_bytes() == b"".join(
            canonical_json(e) + b"\n" for e in events
        )
        assert (
            record["artifact_sha256"][witness.name]
            == hashlib.sha256(witness.read_bytes()).hexdigest()
        )
    else:
        assert summary["reason"] == "numerical_identity_unresolved"
        assert list(summary["runs"][-1]["identity_failure"]["candidate_eval_ids"]) == [
            246,
            250,
        ]
        assert all(
            "constraint_policy" not in part for part in (summary, inputs, execution)
        )
        assert "first_constraint_vector_use" not in summary
        assert not witness.exists() and witness.name not in record["artifact_sha256"]


def test_empty_journal_is_signed_and_an_incomplete_attempt_is_preserved(
    tmp_path, monkeypatch
):
    folder = tmp_path / "unstarted"

    def no_solves(evaluate, rows, **options):
        assert callable(options["_vehicle_constraint_witness"])
        return loop.SearchResult(None, True)

    monkeypatch.setattr(loop, "run_search", no_solves)
    _, summary, record = sequence.run_vehicle_sequence(
        seed=2, calls_per_subproblem=11, out=folder, constraint_policy=POLICY
    )
    assert (
        summary["first_constraint_vector_use"] is None
        and not summary["constraint_vector_uses"]
    )
    journal = folder / "constraint_vectors.jsonl"
    assert journal.read_bytes() == b""
    assert record["artifact_sha256"][journal.name] == hashlib.sha256(b"").hexdigest()
    originals = {p.name: p.read_bytes() for p in folder.iterdir()}
    with pytest.raises(FileExistsError):
        sequence.run_vehicle_sequence(
            seed=2, calls_per_subproblem=11, out=folder, constraint_policy=POLICY
        )
    assert {p.name: p.read_bytes() for p in folder.iterdir()} == originals


def test_a_changed_journal_cannot_be_used_to_finish_the_run(tmp_path, monkeypatch):
    folder = tmp_path / "unstarted"

    def corrupt(evaluate, rows, **options):
        with (folder / "constraint_vectors.jsonl").open("ab") as stream:
            stream.write(b"{}\n")
        return loop.SearchResult(None, True)

    monkeypatch.setattr(loop, "run_search", corrupt)
    with pytest.raises(ValueError, match="witnesses changed"):
        sequence.run_vehicle_sequence(
            seed=1, calls_per_subproblem=25, out=folder, constraint_policy=POLICY
        )
    assert not (folder / "summary.json").exists()
    assert "record_sha256" not in json.loads((folder / "run.json").read_bytes())


def test_first_use_persists_when_execution_is_interrupted_before_summary(
    tmp_path, monkeypatch
):
    folder = tmp_path / "interrupted"

    def interrupted(evaluate, rows, **options):
        publish = options["_vehicle_constraint_witness"]
        driver = make_replay(lambda event: publish({"subproblem": 5, **event}))
        assert float_hex(driver.constraints(QUERY)) == VECTOR
        event = json.loads((folder / "constraint_vectors.jsonl").read_bytes())
        assert event["constraint_ordinal"] == 20 and event["vector_hex"] == VECTOR
        raise RuntimeError("fixture interruption after the first use")

    monkeypatch.setattr(loop, "run_search", interrupted)
    with pytest.raises(RuntimeError, match="fixture interruption"):
        sequence.run_vehicle_sequence(
            seed=1, calls_per_subproblem=25, out=folder, constraint_policy=POLICY
        )
    event = json.loads((folder / "constraint_vectors.jsonl").read_bytes())
    reservation = json.loads((folder / "run.json").read_bytes())["provenance"]
    assert (
        event["source_run_id"] == reservation["source_run_id"]
        and reservation["status"] == "incomplete"
    )
    assert not (folder / "summary.json").exists()


def test_private_forwarding_refuses_other_base_before_reading_or_spending():
    spec = sequence.VehicleSafetyRoles().spec
    with pytest.raises(loop.ConfigError, match="requires VehicleSafety"):
        loop.run_search(
            forbidden,
            forbidden,
            base_case_id="cs4",
            spec=spec,
            settings=sequence.harness_settings(5, 1, 0),
            record=sequence.SearchRecord(None),
            _vehicle_constraint_witness=forbidden,
        )
    with pytest.raises(ValueError, match="requires VehicleSafety"):
        backbone.run_backbone(
            forbidden,
            forbidden,
            base_case_id="cs4",
            space=loop.Space(spec),
            settings=sequence.harness_settings(5, 1, 0),
            returned_rows=[],
            _vehicle_constraint_witness=forbidden,
        )
