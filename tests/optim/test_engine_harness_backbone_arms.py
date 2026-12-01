"""Guarded analytical checks of the two X15 harness entries. All outputs are temporary."""

from __future__ import annotations

import json
import os
import subprocess
import sys
from dataclasses import replace
from pathlib import Path

import numpy as np
import pytest

from sketch2sim.optim.engine.harness import __main__ as cli
from sketch2sim.optim.engine.harness import backbone_arms as arms
from sketch2sim.optim.engine.harness.multiobjective import (
    BRANIN_CURRIN,
    PROBLEMS,
    VEHICLE_SAFETY,
)
from sketch2sim.optim.engine.harness.provenance import validate_provenance
from sketch2sim.optim.engine.harness.runner import single_objective_problems


@pytest.mark.parametrize(
    ("dim", "counts"),
    [(2, (5, 10, 20)), (5, (11, 25, 50)), (6, (13, 30, 60)), (32, (65, 160, 320))],
)
def test_standalone_allocations(dim, counts):
    assert (
        tuple(arms.scalar_allowance(level, dim) for level in arms.SCALAR_LEVELS)
        == counts
    )


@pytest.mark.parametrize(
    ("level", "dimension"), [("30", 5), ("5d", True), ("5d", 0), ("5d", 2.0)]
)
def test_invalid_allocation(level, dimension):
    with pytest.raises(ValueError):
        arms.scalar_allowance(level, dimension)


def test_native_cli_round_trip_and_seed_replicates(tmp_path):
    def command(seed, path):
        return [
            sys.executable,
            "-B",
            "-m",
            "sketch2sim.optim.engine.harness",
            "cobyqa",
            "branin_c20",
            "--level",
            "2d+1",
            "--seed",
            str(seed),
            "--out",
            str(path),
        ]

    dest = tmp_path / "seed0"
    env = {
        **os.environ,
        "PYTHONDONTWRITEBYTECODE": "1",
        "TORCH_EXTENSIONS_DIR": str(tmp_path / "ext"),
        "MPLCONFIGDIR": str(tmp_path / "matplotlib"),
        "TEMP": str(tmp_path),
        "TMP": str(tmp_path),
    }
    result = subprocess.run(
        command(0, dest),
        cwd=Path(__file__).resolve().parents[2],
        env=env,
        timeout=100,
        capture_output=True,
        text=True,
        check=False,
    )
    assert result.returncode == 0, result.stderr + result.stdout
    printed = json.loads(result.stdout)
    assert (
        printed["native_calls"] == printed["allowance"] == printed["search_rows"] == 5
    )
    assert (
        printed["failed_rows"] == printed["served_calls"] == printed["check_rows"] == 0
    )
    assert printed["declared_start"] == printed["first_x"]
    assert 0 < printed["observation_s"] <= printed["wall_s"]
    saved = {file.name: file.read_bytes() for file in dest.iterdir()}
    first = arms.run_scalar_cobyqa("branin_c20", seed=0, level="2d+1", out=dest)
    assert saved == {file.name: file.read_bytes() for file in dest.iterdir()}
    other = arms.run_scalar_cobyqa(
        "branin_c20", seed=4, level="2d+1", out=tmp_path / "seed4"
    )
    for rows, summary, record in (first, other):
        ev = validate_provenance(record, rows=rows)
        assert ev["arm"] == "cobyqa_scalar"
        assert ev["settings"]["optimizer_seed_used"] is False
        assert ev["code_sha256"] and ev["problem_sha256"]
        assert len(summary["best_so_far"]) == len(rows)
        assert [r["origin"] for r in rows] == ["backbone"] * 5
        assert all(r["run_id"] == ev["source_run_id"] for r in rows)
        assert all(r["eval_id"] > 0 for r in record["requests"])
    assert (
        first[2]["provenance"]["source_run_id"]
        != other[2]["provenance"]["source_run_id"]
    )
    assert first[1]["input_sha256"] != other[1]["input_sha256"]
    assert first[1]["trajectory_sha256"] == other[1]["trajectory_sha256"]
    assert [r["metrics"] for r in first[0]] == [r["metrics"] for r in other[0]]
    assert arms.distinct_scalar_trajectories([first, other]) == 1
    print(
        "scalar native",
        [
            (
                r[1]["seed"],
                r[1]["native_calls"],
                r[1]["wall_s"],
                r[1]["observation_s"],
                r[1]["trajectory_sha256"],
                r[2]["provenance"]["code_sha256"],
            )
            for r in (first, other)
        ],
    )
    corrupt = [dict(row) for row in first[0]]
    corrupt[0]["metrics"] = {"f": -199.0}
    with pytest.raises(ValueError, match="provenance"):
        arms.distinct_scalar_trajectories([(corrupt, first[1], first[2])])
    assert arms.distinct_scalar_trajectories([]) == 0


def test_native_point_move_charges_first_actual_point():
    rows, summary, record = arms.run_scalar_cobyqa(
        "williams_otto_noisy", seed=3, level="2d+1"
    )
    assert (
        summary["start_moved"]
        and summary["declared_start"] != summary["first_x"] == rows[0]["x"]
    )
    assert record["requests"][0]["eval_id"] == rows[0]["eval_id"]
    assert summary["native_calls"] <= summary["allowance"] == 5
    assert (
        summary["optimum"] == single_objective_problems()["williams_otto_noisy"].optimum
    )
    if summary["best_feasible"] is None:
        assert summary["gap"] is None
    else:
        assert summary["gap"] == summary["best_feasible"] - summary["optimum"]
    assert "noiseless" in summary["gap_reference"]
    assert summary["within_tolerance"] is None and "pass mark" in summary["owner_input"]
    assert sum(not request["served"] for request in record["requests"]) == len(rows)


@pytest.mark.parametrize("problem_name", ["cstr_pid", "williams_otto_noisy"])
def test_confirmed_scalar_report_round_trip(tmp_path, monkeypatch, problem_name):
    from types import SimpleNamespace

    import scipy.optimize

    from sketch2sim.optim.engine.space import Space

    problem = single_objective_problems()[problem_name]
    space = Space(problem.spec())

    def scripted_points(fun, start, *, callback, **kwargs):
        fun(start)
        callback(start)
        last = start
        if problem_name == "williams_otto_noisy":
            last = space.unit_inputs({"x1": 4.387, "x2": 80.5})
            fun(last)
            callback(last)
        return SimpleNamespace(
            x=last, status=0, success=True, message="scripted final radius", maxcv=0.0
        )

    monkeypatch.setattr(scipy.optimize, "minimize", scripted_points)
    monkeypatch.setattr(
        arms.backbone,
        "_authenticated_native",
        lambda solver, _: solver is scripted_points,
    )
    out = tmp_path / "run"
    rows, summary, record = arms.run_scalar_cobyqa(
        problem_name, seed=0, level="2d+1", out=out
    )
    assert summary["completed_subproblem"] is True
    assert rows[0]["x"] == problem.spec().held
    assert record["requests"][0]["served"] is False
    assert summary["within_tolerance"] is None
    assert "pass mark" in summary["owner_input"]
    if problem_name == "cstr_pid":
        assert len(rows) == 1 and summary["best_feasible"] is not None
        assert "outside" in summary["bounds_note"]
        assert summary["optimum"] is summary["gap"] is None
    else:
        assert len(rows) == 2 and summary["gap"] == pytest.approx(-0.08662151)
        assert "constraint noise" in summary["gap_note"]
    replay_rows, replay_summary, replay_record = arms.run_scalar_cobyqa(
        problem_name, seed=0, level="2d+1", out=out
    )
    assert (
        replay_rows == rows
        and replay_record["record_sha256"] == record["record_sha256"]
    )
    assert replay_summary["gap"] == summary["gap"]
    assert replay_summary["owner_input"] == summary["owner_input"]


def test_actual_hidden_failure_and_zero_feasibility():
    rows, summary, _ = arms.run_scalar_cobyqa("branin_c50", seed=1, level="10d")
    assert summary["stop_reason"] == "hidden_failure" and summary["failed_rows"] == 1
    (failed,) = [row for row in rows if row["gate"]["status"] == "failed"]
    assert failed["eval_id"] == summary["failed_eval_id"]
    assert failed["metrics"] is None and failed["gate"]["slacks"] is None
    assert (
        summary["native_calls"]
        == summary["distinct_observations"]
        + summary["served_calls"]
        + summary["calls_after_failure"]
    )
    assert summary["native_calls"] + summary["unspent_calls"] == 20
    assert summary["best_eval_id"] != summary["failed_eval_id"]
    rows, summary, _ = arms.run_scalar_cobyqa("branin_0pct", seed=1, level="2d+1")
    assert (
        len(rows) == 5
        and summary["best_feasible"] is None
        and summary["feasible_rows"] == 0
    )
    assert summary["least_violation"] > 0 and summary["best_so_far"] == [None] * 5


@pytest.mark.parametrize("invalid", [True, -1, 0.5, "2"])
def test_invalid_seed_cannot_reserve_or_start(tmp_path, invalid):
    with pytest.raises(ValueError):
        arms.run_scalar_cobyqa(
            "branin_c20", seed=invalid, level="2d+1", out=tmp_path / "bad"
        )
    with pytest.raises(ValueError):
        arms.run_vehicle_backbone(
            seed=invalid, calls_per_subproblem=11, out=tmp_path / "bad"
        )
    assert not list(tmp_path.iterdir())


@pytest.mark.parametrize("case", ["vehicle_safety", "unknown"])
def test_scalar_rejects_non_scalar(case, tmp_path):
    with pytest.raises(ValueError, match="registered scalar"):
        arms.run_scalar_cobyqa(case, seed=0, level="2d+1", out=tmp_path / "bad")
    assert not list(tmp_path.iterdir())


def test_error_keeps_paid_prefix_and_refuses_partial_retry(monkeypatch, tmp_path):
    original = arms._StandaloneEvaluator.evaluate

    def interrupt(self, request):
        if len(self.rows) == 2:
            raise RuntimeError("induced observation error")
        return original(self, request)

    monkeypatch.setattr(arms._StandaloneEvaluator, "evaluate", interrupt)
    path = tmp_path / "partial"
    with pytest.raises(RuntimeError, match="induced"):
        arms.run_scalar_cobyqa("branin_c20", seed=3, level="5d", out=path)
    record = json.loads((path / "run.json").read_text())
    assert record["provenance"]["status"] == "incomplete"
    assert len((path / "rows.jsonl").read_text().splitlines()) == 2
    before = {p.name: p.read_bytes() for p in path.iterdir()}
    with pytest.raises((FileExistsError, ValueError)):
        arms.run_scalar_cobyqa("branin_c20", seed=3, level="5d", out=path)
    assert before == {p.name: p.read_bytes() for p in path.iterdir()}


def test_scalar_rejects_missing_or_inconsistent_measured_members():
    obj = arms._ScalarObjective("f", ("g",))
    row = {
        "eval_id": 7,
        "metrics": {"f": 1.0},
        "gate": {"status": "ok", "slacks": {"g": 1.0}, "scaled_slacks": {"g": 1.0}},
    }
    assert obj.score(row) == 1
    assert obj.point(row).subproblem_feasible
    with pytest.raises(ValueError, match="missing observed"):
        obj.score({**row, "metrics": {"f": None}})
    for scaled in ({"g": -1}, {}, {"g": None}):
        with pytest.raises(ValueError, match="constraints"):
            obj.score({**row, "gate": {**row["gate"], "scaled_slacks": scaled}})


def test_registered_scalar_shapes_are_available_without_selecting_a_baseline():
    shapes = {key: problem.dim for key, problem in single_objective_problems().items()}
    assert shapes["cstr_pid"] == 32 and shapes["hartmann6_0pct"] == 6
    assert (
        shapes["williams_otto_noisy"]
        == shapes["williams_otto"]
        == shapes["branin_c50"]
        == 2
    )


@pytest.mark.parametrize(
    "invalid",
    [
        BRANIN_CURRIN,
        PROBLEMS["vehicle_safety_nofail"],
        replace(VEHICLE_SAFETY, objective_ids=("f2", "f1", "f3")),
    ],
)
def test_vehicle_mapping_rejects_other_problems_and_axis_orders(invalid):
    with pytest.raises(ValueError):
        arms.VehicleSafetyRoles(invalid)


def test_vehicle_mapping_preserves_authentic_corner_values_and_identity():
    adapter = arms.VehicleSafetyRoles()
    names = tuple(o.id for o in adapter.spec.objectives)
    assert names == ("capex_MUSD", "opex_MUSD_y", "co2e_kg_t")
    for idx, (corners, minimum) in enumerate(
        zip(VEHICLE_SAFETY.box_minimizers, VEHICLE_SAFETY.box_minima, strict=True)
    ):
        for point in corners:
            native = VEHICLE_SAFETY.evaluate(np.asarray(point)).metrics()
            row = {"eval_id": idx + 1, "gate": {"status": "ok"}, "metrics": native}
            bound = adapter.role_row(row)
            assert set(row["metrics"]) == set(arms.NATIVE_AXES)
            assert bound["metrics"][names[idx]] == pytest.approx(minimum, abs=1e-5)
            assert adapter.native_values(bound["metrics"]) == native
    for metrics in (
        {"f1": 1.0},
        {"f1": 1.0, "f2": 1.0, "f3": None},
        {"f2": 1.0, "f1": 2.0, "f3": 3.0},
    ):
        with pytest.raises(ValueError):
            adapter.role_row(
                {"eval_id": 1, "gate": {"status": "ok"}, "metrics": metrics}
            )
    failed = {"eval_id": 1, "gate": {"status": "failed"}, "metrics": None}
    assert adapter.role_row(failed) == failed
    with pytest.raises(ValueError):
        adapter.role_row({**failed, "metrics": {}})
    with pytest.raises(KeyError):
        adapter.native_values({"bad": 0.0})


def test_vehicle_native_prefix_and_phase_two_stay_diagnostic(tmp_path, monkeypatch):
    rows, summary, record = arms.run_vehicle_backbone(
        seed=0, calls_per_subproblem=11, out=tmp_path / "vehicle"
    )
    evidence = record["provenance"]
    assert evidence["arm"] == "vehicle_backbone_diagnostic"
    from sketch2sim.optim.engine.harness.results import (
        BenchmarkRun,
        compare_multiobjective,
    )

    # Pass the native result and ledger to the consumer without repairing any fields.
    roster = {(evidence["arm"], evidence["seed"]): evidence["input_sha256"]}
    report = compare_multiobjective(
        [BenchmarkRun(record, rows, True)], expected=roster, budget=400
    )
    assert (
        evidence["settings"]["solve_budget"]
        == evidence["settings"]["optimizer"]["solve_budget"]
        == 400
    )
    paid = [
        row["eval_id"]
        for row in rows
        if row["origin"] in {"base", "screening", "init", "backbone"}
    ]
    assert (
        report["budget"] == 400 and report["common_paid_evaluations"] == len(paid) < 400
    )
    assert report["all_designs_complete"] and not report["budget_reached_by_all"]
    (measured,) = report["runs"]
    assert measured["paid_eval_ids"] == paid
    assert len(measured["pooled_hv"]) == len(measured["published_hv"]) == len(paid)
    assert set(report["reference"]["values"]) == set(arms.NATIVE_AXES)
    assert all(
        source["eval_id"] <= record["design_prefix_end_eval_id"]
        for source in report["reference_sources"]
    )
    # The observed stopping count does not replace the pre-run limit of the experiment.
    with pytest.raises(ValueError, match="budget|limit"):
        compare_multiobjective(
            [BenchmarkRun(record, rows, True)], expected=roster, budget=len(paid)
        )
    output = tmp_path / "vehicle"
    prior = {p.name: p.read_bytes() for p in output.iterdir()}

    def paid_again(*args, **kwargs):
        raise AssertionError(
            "completed diagnostic replay dispatched a new analytical evaluation"
        )

    monkeypatch.setattr(arms.StandInEvaluator, "evaluate", paid_again)
    replay_rows, replay_summary, replay_record = arms.run_vehicle_backbone(
        seed=0, calls_per_subproblem=11, out=output
    )
    assert replay_record["record_sha256"] == record["record_sha256"]
    assert replay_summary["complete_four_phase_sequence"] is False
    assert prior == {p.name: p.read_bytes() for p in output.iterdir()}
    assert (
        compare_multiobjective(
            [BenchmarkRun(replay_record, replay_rows, True)],
            expected=roster,
            budget=400,
        )
        == report
    )
    print(
        "VehicleSafety comparison",
        len(paid),
        report["budget"],
        record["design_prefix_end_eval_id"],
        len(report["reference_sources"]),
    )
    assert [pair[0] for pair in evidence["settings"]["binding"]["roles"]] == list(
        arms.NATIVE_AXES
    )
    assert (
        summary["complete_four_phase_sequence"] is False
        and not summary["full_sequence_holds"]
    )
    assert {"screening", "init", "backbone", "eps_pair"} <= {r["origin"] for r in rows}
    assert "densify" not in {r["origin"] for r in rows}
    assert summary["reference_point"] and set(summary["reference_point"]) == set(
        arms.NATIVE_AXES
    )
    assert "after the fifth backbone subproblem" in summary["cs4_m2_owner_question"]
    assert len(summary["runs"]) == 5
    assert [r["objective"] for r in summary["runs"]] == ["f1", "f2", "f3", "f2", "f2"]
    by_id = {row["eval_id"]: row for row in rows}
    for index, sub in enumerate(summary["runs"], 1):
        assert sub["backbone_run"] == index
        assert sub["selected_start_x"] == by_id[sub["selected_start_eval_id"]]["x"]
        assert sub["first_x"] == by_id[sub["first_eval_id"]]["x"]
        assert sub["objective_calls"] + sub["remaining_calls"] == sub["allowance"]
        assert sub["least_violating_eval_id"] in by_id
        assert sub["least_violating_maxcv"] >= 0
    drift = [check for sub in summary["runs"] for check in sub["drift"]]
    assert summary["drift_check_counts"] == {
        "fresh": sum(check["evidence"] == "new cold check" for check in drift),
        "served": sum(check["evidence"] == "reused E1 evidence" for check in drift),
    }
    assert summary["drift_check_counts"]["fresh"] == sum(
        row["origin"] == "drift_check" for row in rows
    )
    print(
        "VehicleSafety phase 2",
        summary["seed"],
        len(summary["prefix_eval_ids"]),
        len(rows),
        summary["phase_2_completed"],
        summary["wall_s"],
        [
            (r["native_calls"], r["served_calls"], r["stop_reason"])
            for r in summary["runs"]
        ],
    )
    assert record["design_prefix_end_eval_id"] == max(
        r["eval_id"] for r in rows if r["origin"] in {"base", "screening", "init"}
    )
    assert set(summary["runs"][3]["caps"]) == {"f1"}
    assert set(summary["runs"][4]["caps"]) == {"f1", "f3"}
    assert max(r["native_calls"] for r in summary["runs"]) <= 11
    assert all(
        set(row["metrics"]) == set(arms.NATIVE_AXES)
        for row in rows
        if row["gate"]["status"] == "ok"
    )
    assert all(
        row["metrics"] is None for row in rows if row["gate"]["status"] == "failed"
    )
    assert summary["front_eval_ids"] and all(
        i in {r["eval_id"] for r in rows} for i in summary["front_eval_ids"]
    )


@pytest.mark.parametrize("cap", [0.0, -0.5, 1.0])
def test_vehicle_reports_observed_cap_disposition_in_native_axes(monkeypatch, cap):
    from types import SimpleNamespace

    import scipy.optimize

    # Keep the real analytical observations, native constraint reads, and stored rows.
    # Only the fifth cap and the solver's two-call final-radius exit are prescribed.
    def prescribed_caps(rows, objectives, frame, required):
        return {objectives[0].id: cap}

    def final_radius(fun, start, *, constraints, callback, **kwargs):
        fun(start)
        slacks = constraints[0].fun(start) if constraints else [0.0]
        maxcv = max(0.0, -min(slacks, default=0.0))
        callback(start)
        second = start + 1.0e-5 * (0.5 - start)
        fun(second)
        if constraints:
            constraints[0].fun(second)
        callback(second)
        return SimpleNamespace(
            status=0,
            success=maxcv == 0.0,
            message="scripted final radius",
            maxcv=maxcv,
            x=start,
        )

    monkeypatch.setattr(arms.backbone, "_gap_caps", prescribed_caps)
    monkeypatch.setattr(scipy.optimize, "minimize", final_radius)
    monkeypatch.setattr(
        arms.backbone, "_authenticated_native", lambda solver, _: solver is final_radius
    )
    rows, summary, record = arms.run_vehicle_backbone(seed=0, calls_per_subproblem=11)
    fifth = summary["runs"][4]
    assert fifth["caps"] == {"f1": cap}
    assert not summary["complete_four_phase_sequence"]
    if cap <= 0:
        assert not summary["phase_2_completed"]
        assert record["provenance"]["status"] == "incomplete"
        assert fifth["unsupported_caps"] == {"f1": cap}
        assert fifth["awaiting_review"] == "Haochen"
        assert fifth["native_calls"] == fifth["distinct_observations"] == 0
        assert fifth["least_violating_eval_id"] is None
        assert "cap_outcome" not in fifth
        return
    assert summary["phase_2_completed"] and record["provenance"]["status"] == "complete"
    assert fifth["stop_reason"] == "native_radius_exit_without_feasible_point"
    assert fifth["cap_outcome"] == (
        "no cap-feasible point found, not proof that the caps cannot be met"
    )
    assert fifth["solver_status"] == 0
    assert fifth["native_calls"] == 2 and fifth["unspent_calls"] == 9
    reports = {row["eval_id"]: row for row in rows}
    returned = reports[fifth["solver_eval_id"]]
    least = reports[fifth["least_violating_eval_id"]]
    assert fifth["solver_maxcv"] == returned["metrics"]["f1"] / cap - 1.0
    assert fifth["least_violating_maxcv"] == least["metrics"]["f1"] / cap - 1.0
    assert fifth["least_violating_maxcv"] <= fifth["solver_maxcv"]


def test_cli_requires_explicit_output_for_new_measurements(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    with pytest.raises(SystemExit):
        cli.main(["cobyqa", "branin_c20", "--seed", "3", "--level", "5d"])
    with pytest.raises(SystemExit):
        cli.main(["vehicle-backbone", "--seed", "3", "--calls-per-subproblem", "11"])
    for count in (True, 1, 30):
        with pytest.raises(ValueError):
            arms.run_vehicle_backbone(seed=1, calls_per_subproblem=count)
    assert not list(tmp_path.iterdir())


def test_legacy_scalar_cli_delegates_its_original_algorithm(monkeypatch, tmp_path):
    seen = []

    def legacy(*args):
        seen.append(args)
        return {"search_rows": 0, "best_so_far": [], "acq_s": []}

    monkeypatch.setattr(cli, "run_single_objective", legacy)
    assert (
        cli.main(["single", "branin_c50", "--seed", "2", "--out", str(tmp_path)]) == 0
    )
    assert seen == [("branin_c50", 2, 25, tmp_path)]


def test_reject_unknown_problem_before_its_spec():
    class Unidentified:
        def spec(self):
            raise AssertionError("an unknown provider must never be called")

    with pytest.raises(ValueError, match="registered"):
        arms.VehicleSafetyRoles(Unidentified())


def test_incomplete_native_identity_is_preserved(monkeypatch, tmp_path):
    called = 0
    original = arms._StandaloneEvaluator.evaluate

    def interrupted(self, request):
        nonlocal called
        called += 1
        if called == 3:
            raise arms.backbone._UnknownPoint(
                arms.backbone.NumericalIdentity(
                    "constraint", (0.25, 0.4), (1, 2), "induced ambiguous association"
                )
            )
        return original(self, request)

    monkeypatch.setattr(arms._StandaloneEvaluator, "evaluate", interrupted)
    rows, summary, record = arms.run_scalar_cobyqa(
        "branin_c20", seed=2, level="5d", out=tmp_path / "incomplete"
    )
    assert len(rows) == 2
    assert record["provenance"]["status"] == "incomplete"
    assert summary["completed_subproblem"] is False
    assert summary["identity_failure"]["candidate_eval_ids"] == (1, 2)
    with pytest.raises(ValueError, match="incomplete"):
        validate_provenance(record, rows=rows)
