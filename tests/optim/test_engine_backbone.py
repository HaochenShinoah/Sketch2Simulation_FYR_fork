"""Decision 17 backbone tests with analytical objectives and guarded, in-process E1."""

from __future__ import annotations

import json
from dataclasses import replace
from fractions import Fraction
from types import SimpleNamespace

import numpy as np
import pytest

from sketch2sim.optim.engine import backbone
from sketch2sim.optim.engine.config import ConfigError, OptimizerSettings
from sketch2sim.optim.engine.harness.problems import Outcome
from sketch2sim.optim.engine.harness.standin import StandInEvaluator
from sketch2sim.optim.engine.space import Candidate, ObjectiveSpec, SearchSpec, Space
from sketch2sim.optim.evaluator import SEARCH_ORIGINS, BudgetSpent, Request

from .fake_hysys import no_real_hysys  # noqa: F401 (autouse guard for the fake E1 test)

IDS = ("capex_MUSD", "opex_MUSD_y", "co2e_kg_t")
OBJECTIVES = tuple(ObjectiveSpec(name) for name in IDS)
OUTLET = "outlet__Benzene"
SETTINGS = OptimizerSettings(300, 2, 1, 1.0, 30, 0)


def _values(x):
    return (2 + x[0], (x[0] - 0.55) ** 2 + 1, 3 - x[0])


class _Problem:
    def __init__(
        self,
        *,
        values=_values,
        slacks=lambda x: {},
        crash=lambda x: False,
        candidates=(Candidate("x", 0.0, 1.0, 0.5),),
        gp=(),
    ):
        self.values, self.slacks, self.crash = values, slacks, crash
        self.candidates, self.gp = candidates, gp

    def spec(self):
        return SearchSpec(self.candidates, OBJECTIVES, gp_slacks=self.gp)

    def evaluate(self, x):
        if self.crash(x):
            return Outcome(True)
        slacks = self.slacks(x)
        return Outcome(
            False,
            slacks=slacks,
            scaled_slacks=slacks,
            objectives=dict(zip(IDS, self.values(x), strict=True)),
        )


def _fixture(problem=None, *, initial=(), screening=(), budget=300, kept=(), log=()):
    port = StandInEvaluator(problem or _Problem(), solve_budget=budget)

    def at(origin, x):
        return port.evaluate(Request(x=x, origin=origin)).row

    prefix = [at("base", port.spec.held)]
    for origin, points in (("screening", screening), ("init", initial)):
        for x in points:
            prefix.append(at(origin, {**port.spec.held, **x}))
    return port, Space(port.spec, kept=kept, log=frozenset(log)), prefix


def _run(port, space, prefix, *, settings=SETTINGS, evaluate=None):
    return backbone.run_backbone(
        evaluate or port.evaluate,
        lambda: port.rows,
        base_case_id=port.base_case_id,
        space=space,
        settings=settings,
        returned_rows=prefix,
    )


def test_five_native_subproblems_frames_starts_caps_and_physical_front():
    port, space, prefix = _fixture(initial=[{"x": 0.15}, {"x": 0.8}])
    requests = []

    def evaluate(request):
        requests.append(request)
        return port.evaluate(request)

    result = _run(port, space, prefix, evaluate=evaluate)
    assert result.completed
    assert [run.name for run in result.runs[:3]] == [
        f"min {name} (augmented)" for name in IDS
    ]
    initial = result.initial_frame
    for index, run in enumerate(result.runs[:3]):

        def score(row):
            vals = [
                initial.normalize(row["metrics"][obj.id], obj) for obj in OBJECTIVES
            ]
            return vals[index] + SETTINGS.augmentation_delta * sum(
                v for i, v in enumerate(vals) if i != index
            )

        # Subsequent anchors may warm-start from a preceding anchor's returned rows.
        available = [
            r
            for r in result.archive
            if r["eval_id"] <= max(x["eval_id"] for x in prefix)
        ]
        assert score(run.selected_start) <= min(map(score, available))
        assert run.solver_solution.physical_feasible
    assert result.refreshed_frame.ideal[IDS[0]] == pytest.approx(2.0)
    assert result.refreshed_frame.nadir[IDS[0]] == pytest.approx(3.0)
    assert result.runs[3].caps == {IDS[0]: pytest.approx(2.5)}
    assert set(result.runs[4].caps) == {IDS[0], IDS[2]}
    for run in result.runs:
        assert 1 <= run.objective_calls <= 30
        assert run.objective_calls == run.served_calls + run.new_rows
        assert run.remaining_calls == 30 - run.objective_calls
        assert run.solver_solution.subproblem_feasible
        assert run.best.row in result.archive
    assert sum(r.new_rows for r in result.runs) == len(result.archive) - len(prefix)
    assert all(req.acq_s is None for req in requests)
    assert set(req.origin for req in requests) <= {"backbone", "drift_check"}
    assert [r["eval_id"] for r in result.front] == [
        r["eval_id"] for r in result.archive
    ]


def test_gap_uses_full_three_objective_front_then_normalized_mst_midpoint_and_ties():
    def row(i, cost, opex, carbon):
        return {
            "eval_id": i,
            "gate": {"status": "ok", "slacks": {}, "scaled_slacks": {}},
            "metrics": dict(zip(IDS, (cost, opex, carbon), strict=True)),
        }

    # All four corners survive in three dimensions. In the cap projection alone
    # the lower-left point would dominate the remainder. Unequal physical units
    # become a unit square after normalization.
    rows = [
        row(1, 10, 5, 100),
        row(2, 10, 4, 300),
        row(3, 30, 4, 100),
        row(4, 30, 3, 300),
        row(5, 10, 8, 100),
        row(6, 10, 5, 100),
    ]
    frame = backbone._frame(rows, OBJECTIVES)
    expected = {IDS[0]: 10.0, IDS[2]: 200.0}
    assert backbone._gap_caps(rows, OBJECTIVES, frame) == expected
    assert backbone._gap_caps(list(reversed(rows)), OBJECTIVES, frame) == expected
    assert {r["eval_id"] for r in backbone._nondominated(rows, OBJECTIVES)} == {
        1,
        2,
        3,
        4,
        6,
    }
    assert backbone._gap_caps([rows[0], rows[-1]], OBJECTIVES, frame) == {
        IDS[0]: 10.0,
        IDS[2]: 100.0,
    }


def test_capped_warm_start_when_none_is_feasible_prefers_measured_violation_first():
    problem = _Problem(
        values=lambda x: (20 - 20 * x[0], x[0], 1),
        slacks=lambda x: {"measured": 0.4 - x[0]},
    )
    port, space, prefix = _fixture(problem, initial=[{"x": 0.6}])
    result = _run(
        port, space, prefix, settings=replace(SETTINGS, backbone_evals_per_run=1)
    )
    assert result.initial_frame.rule == "converged"
    assert result.front == ()
    assert result.runs[3].caps[IDS[0]] == 9.0
    assert result.runs[3].selected_start["eval_id"] == prefix[0]["eval_id"]
    assert result.runs[3].solver_solution.physical_feasible is False
    assert result.runs[3].solver_solution.subproblem_feasible is False


@pytest.mark.parametrize("missing", [None, -5e-9])
def test_null_or_tiny_negative_slack_is_never_a_feasible_archive_point(missing):
    problem = _Problem(slacks=lambda x: {OUTLET: missing})
    port, space, prefix = _fixture(problem)
    result = _run(
        port, space, prefix, settings=replace(SETTINGS, backbone_evals_per_run=14)
    )
    assert result.front == ()
    assert all(
        r["gate"]["slacks"][OUTLET] is missing or r["gate"]["slacks"][OUTLET] == missing
        for r in result.archive
    )
    assert all(run.failure_row is None for run in result.runs)
    assert all(not run.best.physical_feasible for run in result.runs)
    assert all(not run.solver_solution.subproblem_feasible for run in result.runs)


def test_real_solver_enforces_completion_outlet_even_though_it_is_absent_from_gp():
    # The unconstrained anchor is at 0. The native completion outlet requires x >= 0.35.
    problem = _Problem(
        values=lambda x: (1 + x[0], 1 + x[0], 1 + x[0]),
        slacks=lambda x: {OUTLET: x[0] - 0.35},
    )
    port, space, prefix = _fixture(problem)
    assert space.spec.gp_slacks == ()
    run = _run(port, space, prefix).runs[0]
    assert run.solver_solution.subproblem_feasible and run.failure_row is None
    assert run.solver_solution.row["x"]["x"] == pytest.approx(0.35, abs=0.006)


def test_real_solver_can_recover_from_null_without_inventing_a_measurement():
    # The first interpolation points reach a measurable interval. Nulls are data
    # about those individual rows, with no promise that a solver always recovers.
    problem = _Problem(
        values=lambda x: (1 + (x[0] - 0.4) ** 2,) * 3,
        slacks=lambda x: {OUTLET: None if x[0] < 0.25 else x[0] - 0.30},
        candidates=(Candidate("x", 0, 1, 0.2),),
    )
    port, space, prefix = _fixture(problem)
    run = _run(port, space, prefix).runs[0]
    assert run.solver_solution.subproblem_feasible and run.failure_row is None
    assert run.solver_solution.row["x"]["x"] == pytest.approx(0.4, abs=0.006)
    assert any(r["gate"]["slacks"][OUTLET] is None for r in port.rows)


def test_numerical_solver_failure_is_distinct_from_final_radius_and_global_budget(
    monkeypatch,
):
    port, space, prefix = _fixture()

    def failed(fun, x0, *, callback, **kwargs):
        fun(x0)
        callback(x0)
        return SimpleNamespace(
            status=-2, success=False, message="linear algebra error", x=x0, maxcv=0
        )

    _install_scripted_solver(monkeypatch, failed)
    result = _run(
        port, space, prefix, settings=replace(SETTINGS, backbone_evals_per_run=1)
    )
    assert not result.completed
    assert all(
        run.reason == "solver_unsuccessful" and run.solver_status == -2
        for run in result.runs
    )


def test_zero_tolerance_also_governs_the_native_solver_success_flag():
    problem = _Problem(
        values=lambda x: (1 + (x[0] - 0.5) ** 2,) * 3, slacks=lambda x: {OUTLET: -5e-9}
    )
    port, space, prefix = _fixture(problem)
    run = _run(port, space, prefix).runs[0]
    assert run.solver_status == 0 and run.solver_success is False
    assert run.solver_maxcv == pytest.approx(5e-9, abs=1e-18)


def test_one_feasible_row_uses_all_converged_for_frame_then_flat_coordinate():
    port, space, prefix = _fixture(
        _Problem(
            slacks=lambda x: {"c": 0.52 - x[0]},
            values=lambda x: (2 + x[0], 1, 3 - x[0]),
        ),
        initial=[{"x": 0.65}],
    )
    result = _run(
        port, space, prefix, settings=replace(SETTINGS, backbone_evals_per_run=1)
    )
    assert result.initial_frame.rule == "converged" and result.initial_frame.n_rows == 2
    assert result.initial_frame.flat == (IDS[1],)
    assert result.initial_frame.normalize(2, OBJECTIVES[1]) == 1
    assert result.front == (prefix[0],)


@pytest.mark.parametrize("only_screening", [False, True])
def test_no_eligible_converged_start_has_five_diagnostics_and_costs_no_call(
    only_screening,
):
    port, space, prefix = _fixture(
        _Problem(crash=lambda x: x[0] == 0.5),
        screening=[{"x": 0.7}] if only_screening else (),
    )
    before = port.solves
    result = _run(port, space, prefix)
    assert not result.completed and len(result.runs) == 5
    assert {run.reason for run in result.runs} == {"no_eligible_converged_start"}
    assert all(run.objective_calls == 0 for run in result.runs)
    assert port.solves == before


def test_nonpositive_cap_refuses_only_unsupported_subproblem_and_reports_incomplete():
    for carbon in (0.0, -0.5):
        port, space, prefix = _fixture(
            _Problem(values=lambda x: (2 + x[0], x[0], carbon))
        )
        result = _run(
            port, space, prefix, settings=replace(SETTINGS, backbone_evals_per_run=2)
        )
        run = result.runs[-1]
        assert run.caps[IDS[2]] == carbon
        assert run.reason == "unsupported_nonpositive_cap" and not result.completed
        assert run.objective_calls == 0 and run.first_evaluation is None


def test_missing_capex_on_converged_row_names_metric_before_any_backbone_request():
    port, space, prefix = _fixture(_Problem(values=lambda x: (None, 1, 1)))
    with pytest.raises(ValueError, match=r"row 1 .*capex_MUSD.*settings gap"):
        _run(port, space, prefix)
    assert port.solves == 1


def test_refuse_reordered_objectives_even_if_the_data_storage_has_all_three():
    port, space, prefix = _fixture()
    invalid = Space(replace(space.spec, objectives=tuple(reversed(OBJECTIVES))))
    with pytest.raises(ConfigError, match="in order"):
        _run(port, invalid, prefix)
    assert port.solves == 1


def test_unchanged_log_start_uses_stored_physical_x_and_changed_bound_start_is_counted():
    # This binary64 value loses a bit in the log round trip on [0.125,9].
    variable = Candidate("x", 0.125, 9.0, 1.234567891234)
    port, space, prefix = _fixture(_Problem(candidates=(variable,)), log=("x",))
    unit = space.unit_inputs(prefix[0]["x"])
    assert space.x_from_unit(unit) != prefix[0]["x"]
    result = _run(
        port, space, prefix, settings=replace(SETTINGS, backbone_evals_per_run=1)
    )
    run = result.runs[0]
    assert run.start_moved is False and run.first_evaluation.served
    assert run.new_rows == 0 and run.first_evaluation.row["x"] == prefix[0]["x"]

    port, space, prefix = _fixture(_Problem(candidates=(Candidate("x", 0, 1, 0.04),)))
    run = _run(
        port, space, prefix, settings=replace(SETTINGS, backbone_evals_per_run=1)
    ).runs[0]
    assert run.start_moved and run.start_unit == (0.04,) and run.first_unit == (0.0,)
    assert run.new_rows == 1 and not run.first_evaluation.served


def test_five_moved_starts_can_spend_150_rows_and_leave_155_from_400(monkeypatch):
    # Use the plan's counting example with 95 distinct design rows. The scripted
    # solver moves every first request. The stand-in uses E1's lookup and budget
    # rules for all 400 rows.
    port, space, prefix = _fixture(
        initial=[{"x": i / 1024} for i in range(1, 15)],
        screening=[{"x": i / 1024} for i in range(800, 880)],
        budget=400,
    )
    invocation = 0

    def moved(fun, x0, *, options, callback, **kwargs):
        nonlocal invocation
        assert options["maxfev"] == 30
        assert (options["initial_tr_radius"], options["final_tr_radius"]) == (
            0.1,
            0.001,
        )
        for i in range(30):
            point = np.array([(256 + 30 * invocation + i) / 1024])
            fun(point)
            callback(point)
        invocation += 1
        return SimpleNamespace(
            status=5, success=False, message="call limit", x=point, maxcv=0
        )

    _install_scripted_solver(monkeypatch, moved)
    result = _run(port, space, prefix, settings=replace(SETTINGS, solve_budget=400))
    assert result.completed and invocation == 5 and len(prefix) == 95
    for i, run in enumerate(result.runs, 1):
        event = run.report(i)
        assert event["objective_calls"] == event["new_rows"] == 30
        assert event["remaining_calls"] == event["served_calls"] == 0
        assert event["start_moved"] and event["first_served"] is False
        assert (
            event["selected_start_x"]
            == port.rows[event["selected_start_eval_id"] - 1]["x"]
        )
        assert event["first_x"] == port.rows[event["first_eval_id"] - 1]["x"]
        assert event["first_x"] != event["selected_start_x"]
    assert sum(r["origin"] in SEARCH_ORIGINS for r in port.rows) == 245
    for i in range(155):
        assert not port.evaluate(
            Request(x={"x": (551 + i) / 1024}, origin="densify")
        ).served
    assert sum(r["origin"] in SEARCH_ORIGINS for r in port.rows) == 400
    with pytest.raises(BudgetSpent):
        port.evaluate(Request(x={"x": 0.91}, origin="densify"))


def test_requested_and_effective_radii_use_the_unit_box_width():
    port, space, prefix = _fixture(_Problem(candidates=(Candidate("x", 0, 1, 0.3),)))
    settings = replace(
        SETTINGS,
        backbone_evals_per_run=1,
        cobyqa_radius_init=0.9,
        cobyqa_radius_final=0.6,
    )
    run = _run(port, space, prefix, settings=settings).runs[0]
    assert run.requested_radii == (0.9, 0.6)
    assert run.effective_radii == (0.5, 0.5)
    assert run.start_unit == (0.3,) and run.first_unit == (0.5,)


def test_budget_from_e1_after_lookup_preserves_interrupted_counts_and_replay_recovers():
    port, space, prefix = _fixture(budget=2)
    settings = replace(SETTINGS, backbone_evals_per_run=3)
    with pytest.raises(BudgetSpent) as exc:
        _run(port, space, prefix, settings=settings)
    partial = exc.value.partial
    assert not partial.completed and partial.runs[-1].reason == "solve_budget"
    assert partial.runs[0].first_evaluation.served and partial.runs[0].new_rows == 1
    assert len(partial.archive) == 2 and len(port.rows) == 2
    port.solve_budget = 200
    resumed = _run(port, space, prefix, settings=settings)
    assert resumed.completed
    original = [(r["eval_id"], r["x"]) for r in resumed.archive]
    count = port.solves
    replay = _run(port, space, prefix, settings=settings)
    assert replay.completed and port.solves == count
    assert original == [(r["eval_id"], r["x"]) for r in replay.archive]
    assert [r.caps for r in resumed.runs] == [r.caps for r in replay.runs]
    assert all(
        run.new_rows == 0 and run.objective_calls == run.served_calls
        for run in replay.runs
    )


def test_unrequested_future_rows_do_not_change_any_warm_start_frame_cap_or_front():
    port, space, prefix = _fixture(initial=[{"x": 0.2}])
    settings = replace(SETTINGS, backbone_evals_per_run=4)
    outcome = _run(port, space, prefix, settings=settings)
    future = port.evaluate(Request(x={"x": 0.87654321}, origin="densify")).row
    assert future["eval_id"] not in {r["eval_id"] for r in outcome.archive}
    final = _run(port, space, prefix, settings=settings)
    assert (
        final.initial_frame == outcome.initial_frame
        and final.refreshed_frame == outcome.refreshed_frame
    )
    assert [r.selected_start["eval_id"] for r in outcome.runs] == [
        r.selected_start["eval_id"] for r in final.runs
    ]
    assert [r.caps for r in outcome.runs] == [r.caps for r in final.runs]
    assert result_ids(final.front) == result_ids(outcome.front)
    assert future["eval_id"] not in result_ids(final.archive)


def result_ids(rows):
    return tuple(row["eval_id"] for row in rows)


def _install_scripted_solver(monkeypatch, solver, *, documented_protocol=True):
    # These fixtures explicitly supply the native callback or returned-filter events
    # whose consumer they test. Negative source cases exercise the real check.
    monkeypatch.setattr("scipy.optimize.minimize", solver)
    if documented_protocol:
        monkeypatch.setattr(backbone, "_authenticated_native", lambda *_: True)


def test_old_constraint_probes_and_repeated_objective_use_only_e1_objective_requests(
    monkeypatch,
):
    port, space, prefix = _fixture(
        _Problem(slacks=lambda x: {"one": x[0], OUTLET: 1 - x[0]})
    )

    def scripted(fun, x0, *, constraints, callback, **kw):
        x1 = np.array([0.7])
        for x in (x0, x1, x0):
            fun(x)
            assert len(constraints[0].fun(x)) >= 2
            callback(x0)
            for probe in (x, x0, x):
                assert len(constraints[0].fun(probe)) >= 2
        return SimpleNamespace(
            status=5, success=False, message="call limit", x=x0, maxcv=0
        )

    _install_scripted_solver(monkeypatch, scripted)
    result = _run(
        port, space, prefix, settings=replace(SETTINGS, backbone_evals_per_run=3)
    )
    assert result.runs[0].objective_calls == 3 and result.runs[0].new_rows == 1
    assert result.runs[0].served_calls == 2 and result.runs[0].first_evaluation.served
    assert port.solves == 2


def test_latches_hidden_failure_even_if_callback_reports_previous_incumbent(
    monkeypatch,
):
    port, space, prefix = _fixture(_Problem(crash=lambda x: x[0] >= 0.7))

    def scripted(fun, x0, *, callback, constraints, **kw):
        fun(x0)
        assert np.isnan(fun(np.array([0.7])))
        # A native wrapper could probe again before handing the previous best to callback.
        assert np.isnan(fun(np.array([0.9])))
        for con in constraints:
            assert np.isnan(con.fun(np.array([0.9]))).all()
        with pytest.raises(StopIteration):
            callback(x0)
        return SimpleNamespace(
            status=3, success=True, message="callback", x=x0, maxcv=0
        )

    _install_scripted_solver(monkeypatch, scripted)
    result = _run(
        port, space, prefix, settings=replace(SETTINGS, backbone_evals_per_run=6)
    )
    assert all(
        run.reason == "hidden_failure" and run.failure_label == "column_unconverged"
        for run in result.runs
    )
    assert all(
        run.solver_success and run.best.row["eval_id"] == prefix[0]["eval_id"]
        for run in result.runs
    )
    assert all(
        run.solver_solution.row["eval_id"] == prefix[0]["eval_id"]
        for run in result.runs
    )
    assert not any(row["x"]["x"] == 0.9 for row in port.rows)
    assert result.completed and port.solves == 2


def test_real_solver_stops_after_terminal_first_moved_point_and_retains_no_fabricated_best():
    port, space, prefix = _fixture(
        _Problem(candidates=(Candidate("x", 0, 1, 0.04),), crash=lambda x: x[0] == 0)
    )
    result = _run(port, space, prefix)
    for run in result.runs:
        assert run.reason == "hidden_failure" and run.objective_calls == 1
        assert (
            run.start_moved and run.failure_row["x"] == {"x": 0.0} and run.best is None
        )
    assert len(port.rows) == 2


# -- a start set aside after a hidden failure inside the initial set (amendment 175) -------
#
# A later run passes over a start from which an earlier run ended on ``hidden_failure``
# inside COBYQA's initial interpolation set (its first 2n + 1 calls) while another
# eligible start remains: from that start SciPy builds the same set in the same order, and
# E1 would serve the later run the same failed row at the same call. With no other
# eligible start a run takes the start as before. A run's report names the starts that it
# passed over, under ``skipped_start_eval_ids``, only where it passed over one.

SKIPPED = "skipped_start_eval_ids"


def _rising(x):
    # Every objective rises with x: the row nearest the lower bound ranks first in every
    # subproblem.
    return (2 + x[0], 1 + x[0], 3 + x[0])


def _shared_failed_start(allowance=4):
    """The base row at 0.04 ranks first in every subproblem. COBYQA moves it to the bound,
    where the stand-in fails: the first point of the initial set. One converged init row
    at 0.7 is the second eligible start."""
    port, space, prefix = _fixture(
        _Problem(
            values=_rising,
            candidates=(Candidate("x", 0, 1, 0.04),),
            crash=lambda x: x[0] == 0,
        ),
        initial=[{"x": 0.7}],
    )
    return port, space, prefix, replace(SETTINGS, backbone_evals_per_run=allowance)


def _reports(result):
    return [run.report(index) for index, run in enumerate(result.runs, 1)]


def test_a_start_whose_initial_set_failed_is_passed_over_while_another_remains():
    """(a) Before the rule all five runs took the base row and were served its failed first
    point: five ``hidden_failure`` runs and one new backbone row. Now run 1 ends so, and
    runs 2 to 5 pass over the base row; run 2 starts from the init row, and each later run
    makes rows of its own. Run 5 starts 0.1 above the bound, so its own initial set meets
    the failed point, and it is served that row: the rule sets starts aside, not points."""
    port, space, prefix, settings = _shared_failed_start()
    base, second = (row["eval_id"] for row in prefix)
    result = _run(port, space, prefix, settings=settings)
    first, *later = result.runs
    assert (first.reason, first.objective_calls, first.new_rows) == (
        "hidden_failure",
        1,
        1,
    )
    assert first.selected_start["eval_id"] == base and first.start_moved
    assert first.failure_row["x"] == {"x": 0.0}
    reports = _reports(result)
    assert SKIPPED not in reports[0]
    assert later[0].selected_start["eval_id"] == second
    for run, report in zip(later, reports[1:], strict=True):
        assert run.selected_start["eval_id"] != base and report[SKIPPED] == [base]
        assert run.new_rows > 0
    assert [run.reason for run in later] == ["call_limit"] * 3 + ["hidden_failure"]
    assert later[-1].failure_row["eval_id"] == first.failure_row["eval_id"]
    failed = [row for row in port.rows if row["gate"]["status"] == "failed"]
    assert [row["x"] for row in failed] == [{"x": 0.0}]
    assert result.completed


def test_one_run_passes_over_two_starts_and_names_both_in_the_order_passed_over():
    """(a2) 177.2, item 3 (a): two eligible starts each lead into the failed point at the
    bound inside their initial set: the base row at 0.04 is moved onto the bound (call 1),
    and an init row at 0.08 is moved to 0.1, whose set (0.1, 0.2 and 0.0) meets the bound
    at call 3. Run 3 passes over both, and its report names both in the order the run
    passes over them (STRUCTURE.md, 4.9; 178.1, item 5 (b)). It starts from run 2's row
    at 0.1, whose initial set meets the failed point too, so runs 4 and 5 pass over
    three starts. Run 4 fails after its initial set (call 4), so run 5 takes run 4's
    start again: the rule sets aside only a start whose initial set failed."""
    port, space, prefix = _fixture(
        _Problem(
            values=_rising,
            candidates=(Candidate("x", 0, 1, 0.04),),
            crash=lambda x: x[0] == 0,
        ),
        initial=[{"x": 0.08}, {"x": 0.7}],
    )
    base, second, _ = (row["eval_id"] for row in prefix)
    result = _run(
        port, space, prefix, settings=replace(SETTINGS, backbone_evals_per_run=4)
    )
    runs = result.runs
    third = runs[2].selected_start["eval_id"]
    at = {row["eval_id"]: row["x"]["x"] for row in port.rows}
    assert [run.selected_start["eval_id"] for run in runs[:2]] == [base, second]
    assert at[third] == pytest.approx(0.1)
    assert [run.reason for run in runs] == ["hidden_failure"] * 5
    assert [run.objective_calls for run in runs] == [1, 3, 3, 4, 4]
    assert [report.get(SKIPPED) for report in _reports(result)] == [
        None,
        [base],
        [base, second],
        [base, second, third],
        [base, second, third],
    ]
    assert runs[3].selected_start["eval_id"] == runs[4].selected_start["eval_id"]
    assert [backbone._initial_set_failure(run) for run in runs] == [True] * 3 + [
        False
    ] * 2
    failed = [row for row in port.rows if row["gate"]["status"] == "failed"]
    assert [row["x"] for row in failed] == [{"x": 0.0}]
    assert result.completed


def test_with_one_eligible_start_each_run_takes_it_as_before_and_names_no_skip(
    monkeypatch,
):
    """(b) The base row is the only eligible start (the case of the test above at 534):
    each run takes it as before, and no report holds the key. 177.2, item 3 (b): after
    each run the rule sets the start aside (its decision, read as the backbone makes it),
    and the next run takes it all the same, since no other eligible start remains."""
    decided = []
    rule = backbone._initial_set_failure

    def watched(run):
        decided.append((run.selected_start["eval_id"], rule(run)))
        return decided[-1][1]

    monkeypatch.setattr(backbone, "_initial_set_failure", watched)
    port, space, prefix = _fixture(
        _Problem(candidates=(Candidate("x", 0, 1, 0.04),), crash=lambda x: x[0] == 0)
    )
    result = _run(port, space, prefix)
    assert [run.reason for run in result.runs] == ["hidden_failure"] * 5
    assert {run.selected_start["eval_id"] for run in result.runs} == {
        prefix[0]["eval_id"]
    }
    assert decided == [(prefix[0]["eval_id"], True)] * 5
    assert not any(SKIPPED in report for report in _reports(result))
    assert len(port.rows) == 2 and result.completed


@pytest.mark.parametrize(
    ("threshold", "calls", "set_aside"),
    [(0.45, 3, True), (0.35, 4, False)],
    ids=["last_point_of_the_initial_set", "first_point_after_it"],
)
def test_only_a_failure_inside_the_initial_set_sets_the_start_aside(
    threshold, calls, set_aside
):
    """(c) From the base row at 0.5 (n = 1: an initial set of three points, 0.5, 0.6 and
    0.4) run 1 moves down until the stand-in fails below the threshold. A failure at the
    set's last point, call 3, sets the base row aside. A failure at the first point after
    the set, call 4, does not: run 2 takes the base row again, as before, since a run's
    own steps after its initial set differ."""
    port, space, prefix = _fixture(
        _Problem(
            values=lambda x: (2 + x[0], 1 + (x[0] - 0.5) ** 2, 3 - x[0]),
            crash=lambda x: x[0] < threshold,
        ),
        initial=[{"x": 0.9}],
    )
    base = prefix[0]["eval_id"]
    result = _run(port, space, prefix)
    first, second = result.runs[:2]
    assert first.selected_start["eval_id"] == base
    assert (first.reason, first.objective_calls) == ("hidden_failure", calls)
    if set_aside:
        assert second.selected_start["eval_id"] != base
        assert second.report(2)[SKIPPED] == [base]
    else:
        assert second.selected_start["eval_id"] == base
        assert not any(SKIPPED in report for report in _reports(result))
    assert backbone._initial_set_failure(first) is set_aside


def test_a_healthy_backbone_writes_the_same_bytes_with_and_without_the_rule(
    monkeypatch,
):
    """(d) With no hidden failure inside an initial set the rule never acts: the reports
    and the rows are byte-equal with the rule switched off. 177.2, item 3 (c): the healthy
    half can fail, since the same healthy case writes other bytes where the rule is forced
    to set aside each run's start (a later run then passes over an earlier run's start);
    so the equality says that the rule did not act there. The control of the switch: on
    the case of (a) it does change the reports."""

    def healthy():
        port, space, prefix = _fixture(initial=[{"x": 0.15}, {"x": 0.8}])
        return port, space, prefix, SETTINGS

    def written(case):
        port, space, prefix, settings = case()
        result = _run(port, space, prefix, settings=settings)
        reports, rows = json.dumps(_reports(result)), json.dumps(port.rows)
        return result, reports.encode(), rows.encode()

    result, *with_rule = written(healthy)
    assert all(run.reason != "hidden_failure" for run in result.runs)
    _, *control = written(_shared_failed_start)
    monkeypatch.setattr(backbone, "_initial_set_failure", lambda run: True)
    forced, *acted = written(healthy)
    assert acted != with_rule
    assert any(SKIPPED in report for report in _reports(forced))
    monkeypatch.setattr(backbone, "_initial_set_failure", lambda run: False)
    assert list(written(healthy)[1:]) == with_rule
    assert list(written(_shared_failed_start)[1:]) != control


def test_a_replay_over_the_same_ledger_serves_every_call_and_repeats_each_decision():
    """(e) Run again over the same ledger, the backbone is served every call and passes
    over the same start: each report repeats, apart from its counts of new and served
    calls."""
    port, space, prefix, settings = _shared_failed_start()
    first = _reports(_run(port, space, prefix, settings=settings))
    solves = port.solves
    replay = _run(port, space, prefix, settings=settings)
    assert port.solves == solves
    assert all(
        run.new_rows == 0 and run.served_calls == run.objective_calls
        for run in replay.runs
    )
    counts = {"new_rows", "served_calls", "first_served"}

    def decisions(reports):
        return [{k: v for k, v in r.items() if k not in counts} for r in reports]

    assert decisions(_reports(replay)) == decisions(first)
    assert [r.get(SKIPPED) for r in first] == [None] + [[prefix[0]["eval_id"]]] * 4


def _held_screening_case():
    # Phase 0 can measure a lower CapEx by moving a subsequently dropped variable.
    # After screening, run 4 must hold y at its base value.
    problem = _Problem(
        values=lambda p: (2 + p[0] ** 2 - 2 * p[1], (p[0] - 0.5) ** 2, 4),
        candidates=(Candidate("x", 0, 1, 0.5), Candidate("y", 0, 1, 0.0)),
    )
    return _fixture(problem, kept=("x",), screening=[{"x": 0.0, "y": 1.0}])


def test_native_radius_shortfall_reports_observed_rows_and_allows_the_next_run():
    port, space, prefix = _held_screening_case()
    result = _run(
        port, space, prefix, settings=replace(SETTINGS, cobyqa_radius_final=0.01)
    )
    assert len(result.runs) == 5
    run = result.runs[3]
    assert run.completed and result.runs[4].objective_calls > 0
    assert (
        run.reason == "native_radius_exit_without_feasible_point"
        and run.caps[IDS[0]] > 0
    )
    assert (
        run.objective_calls < run.allowance
        and run.remaining_calls == 30 - run.objective_calls
    )
    assert run.solver_status == 0 and not run.solver_success and run.solver_maxcv > 0
    assert (
        not run.solver_solution.subproblem_feasible
        and run.solver_solution.physical_feasible
    )
    assert run.best.physical_feasible and not run.best.subproblem_feasible
    assert all(
        row["x"]["y"] == 0.0 for row in result.archive if row["origin"] == "backbone"
    )


def test_drift_counts_persisted_failures_and_repairs_interrupted_checkpoint_on_replay():
    port, space, prefix = _fixture(_Problem(crash=lambda x: x[0] > 0.55))
    # These are past optimization rows for the same base. None is in this entry's
    # returned phase-0/1 prefix. Their IDs matter only to the drift count.
    for value in np.linspace(0.01, 0.3, 24):
        port.evaluate(Request(x={"x": float(value)}, origin="backbone"))

    def interrupt(request):
        if request.origin == "drift_check":
            raise InterruptedError("lost power before the check's E1 append")
        return port.evaluate(request)

    with pytest.raises(InterruptedError):
        _run(port, space, prefix, evaluate=interrupt)
    assert port.rows[-1]["gate"]["status"] == "failed"
    interrupted_id = port.rows[-1]["eval_id"]
    result = _run(port, space, prefix)
    check = result.runs[0].drift[0]
    assert check.ordinal == 25 and check.checkpoint_eval_id == interrupted_id
    assert (
        check.subject_eval_id == prefix[0]["eval_id"]
        and check.evidence == "new cold check"
    )
    again = _run(port, space, prefix)
    restored = again.runs[0].drift[0]
    assert (
        restored.check_eval_id == check.check_eval_id
        and restored.evidence == "reused E1 evidence"
    )
    assert sum(r["origin"] == "drift_check" for r in port.rows) == 1


def test_successive_checkpoints_reusing_same_subject_report_one_cold_observation(
    monkeypatch,
):
    problem = _Problem(
        candidates=(Candidate("x", 0, 1, 0.0),),
        values=lambda x: (1 + x[0], 1 + x[0], 1 + x[0]),
    )
    port, space, prefix = _fixture(problem)

    def scripted(fun, x0, *, callback, **kw):
        for point in np.linspace(0, 1, 51):
            fun(np.asarray([point]))
            callback(x0)
        return SimpleNamespace(
            status=5, success=False, message="call limit", x=x0, maxcv=0
        )

    _install_scripted_solver(monkeypatch, scripted)
    result = _run(
        port, space, prefix, settings=replace(SETTINGS, backbone_evals_per_run=51)
    )
    checks = result.runs[0].drift
    assert [c.ordinal for c in checks] == [25, 50]
    assert [c.evidence for c in checks] == ["new cold check", "reused E1 evidence"]
    assert (
        checks[0].subject_eval_id == checks[1].subject_eval_id == prefix[0]["eval_id"]
    )
    assert checks[0].check_eval_id == checks[1].check_eval_id
    assert sum(len(r.drift) for r in result.runs) == 2


def test_guarded_e1_uses_fake_lookup_and_ledger_across_all_five_runs(tmp_path):
    from sketch2sim.optim.variables import parse_variables

    from .test_evaluator import StubEngine, build, cs4_json

    class FixtureMetrics(StubEngine):
        def __call__(self, **kwargs):
            out = super().__call__(**kwargs)
            # The fake test's price/CapEx and carbon numbers are fixtures only.
            out["metrics"]["co2e_kg_t"] = 3.0
            return out

    data = cs4_json()
    fake, evaluator = build(tmp_path, data=data, metrics_engine=FixtureMetrics())
    try:
        spec = SearchSpec.from_variables(parse_variables(data))
        space = Space(spec, kept=("H101_Tout",))
        base = evaluator.evaluate(evaluator.base_request()).row
        settings = replace(SETTINGS, backbone_evals_per_run=2)

        def phase():
            return backbone.run_backbone(
                evaluator.evaluate,
                lambda: evaluator.ledger.rows,
                base_case_id=evaluator.base_case_id,
                returned_rows=[base],
                space=space,
                settings=settings,
            )

        first = phase()
        assert first.completed, [
            (
                r.reason,
                r.solver_status,
                r.solver_success,
                r.objective_calls,
                r.solver_message,
            )
            for r in first.runs
        ]
        assert any(r.new_rows for r in first.runs)
        count = len(evaluator.ledger.rows)
        again = phase()
        assert len(evaluator.ledger.rows) == count and all(
            r.new_rows == 0 for r in again.runs
        )
        assert fake.calls and result_ids(first.front) == result_ids(again.front)
    finally:
        evaluator.close()


def test_first_native_request_is_reported_even_if_e1_refuses_it_after_lookup():
    port, space, prefix = _fixture(
        _Problem(candidates=(Candidate("x", 0, 1, 0.04),)), budget=1
    )
    with pytest.raises(backbone.BackboneBudgetSpent) as err:
        _run(port, space, prefix)
    run = err.value.partial.runs[0]
    assert run.first_x == {"x": 0.0} and run.first_unit == (0.0,) and run.start_moved
    assert run.first_evaluation is None and run.new_rows == run.served_calls == 0
    assert run.objective_calls == 1 and port.solves == 1


def test_rank_preserves_physical_sign_when_scaled_violation_underflows_to_zero():
    port, space, prefix = _fixture(initial=[{"x": 0.3}])
    good, bad = prefix
    bad["gate"].update(slacks={"c": -5e-324}, scaled_slacks={"c": -0.0})
    frame = backbone._frame(prefix, space.spec.objectives)
    subproblem = backbone._Subproblem(OBJECTIVES, 0, 0.001, frame, {})
    assert subproblem.score(bad) < subproblem.score(good)
    assert not subproblem.point(bad).subproblem_feasible
    assert subproblem.rank(good) < subproblem.rank(bad)


def test_capped_and_augmented_scores_use_distinct_normalized_objective_roles():
    port, space, prefix = _fixture(initial=[{"x": 0.25}, {"x": 0.9}])
    frame = backbone._frame(prefix, OBJECTIVES)
    row = prefix[1]
    normalized = [frame.normalize(row["metrics"][o.id], o) for o in OBJECTIVES]
    for i in range(3):
        sub = backbone._Subproblem(OBJECTIVES, i, 0.03, frame, {})
        assert sub.score(row) == pytest.approx(
            normalized[i] + 0.03 * sum(v for j, v in enumerate(normalized) if i != j)
        )
    capped = backbone._Subproblem(
        OBJECTIVES, 1, 0.03, frame, {IDS[0]: 1.5, IDS[2]: 2.5}
    )
    assert capped.score(row) == pytest.approx(normalized[1])
    assert capped.cap_slacks(row) == pytest.approx(
        [1 - row["metrics"][IDS[0]] / 1.5, 1 - row["metrics"][IDS[2]] / 2.5]
    )


def test_phase_two_serving_an_old_densify_row_does_not_check_a_phase_three_centre():
    port, space, prefix = _fixture()
    for value in np.linspace(0.01, 0.3, 24):
        port.evaluate(Request(x={"x": float(value)}, origin="densify"))
    old = port.evaluate(Request(x={"x": 0.6}, origin="densify")).row
    result = _run(
        port, space, prefix, settings=replace(SETTINGS, backbone_evals_per_run=2)
    )
    assert old["eval_id"] in result_ids(result.archive)
    assert all(
        c.checkpoint_eval_id != old["eval_id"] for run in result.runs for c in run.drift
    )


def test_fourth_runs_returned_point_changes_the_fifth_gap_caps(monkeypatch):
    problem = _Problem(
        candidates=(Candidate("x", 0, 1, 0.0),),
        values=lambda x: (10 + 20 * x[0], 10 - x[0], 50 + 100 * x[0]),
    )
    port, space, prefix = _fixture(problem, initial=[{"x": 1.0}])
    calls = 0

    def scripted(fun, x0, *, callback, **kw):
        nonlocal calls
        calls += 1
        points = [x0, np.array([0.3]) if calls == 4 else x0]
        for point in points:
            fun(point)
            callback(x0)
        return SimpleNamespace(
            status=5, success=False, message="call limit", x=points[-1], maxcv=0
        )

    _install_scripted_solver(monkeypatch, scripted)
    result = _run(
        port, space, prefix, settings=replace(SETTINGS, backbone_evals_per_run=2)
    )
    assert result.runs[3].caps == {IDS[0]: 20.0}
    # In the normalized diagonal, (0.3,0.3) to (1,1) is now the longest MST edge.
    assert result.runs[4].caps == {
        IDS[0]: pytest.approx(23.0),
        IDS[2]: pytest.approx(115.0),
    }


def test_replayed_drift_subject_cannot_postdate_the_checkpoint(monkeypatch):
    problem = _Problem(values=lambda x: (2 - x[0],) * 3)
    port, space, prefix = _fixture(problem)
    for x in np.linspace(0.01, 0.2, 24):
        port.evaluate(Request(x={"x": float(x)}, origin="backbone"))
    checkpoint = port.evaluate(Request(x={"x": 0.65}, origin="backbone")).row
    newer = port.evaluate(Request(x={"x": 0.9}, origin="backbone")).row

    # Re-entry served the later row earlier. It was unavailable at row 25 and
    # cannot repair that checkpoint even though it has a better objective.
    def scripted(fun, x0, *, callback, **kw):
        for point in (x0, np.array([0.9]), np.array([0.65])):
            fun(point)
            callback(x0)
        return SimpleNamespace(
            status=5, success=False, message="call limit", x=x0, maxcv=0
        )

    _install_scripted_solver(monkeypatch, scripted)
    result = _run(
        port, space, prefix, settings=replace(SETTINGS, backbone_evals_per_run=3)
    )
    check = result.runs[0].drift[0]
    assert check.checkpoint_eval_id == check.subject_eval_id == checkpoint["eval_id"]
    assert check.subject_eval_id != newer["eval_id"]


def test_fourth_run_new_converged_row_requires_all_three_objectives(monkeypatch):
    # The fourth run asks for OpEx under a CapEx cap, but carbon must still exist.
    p = _Problem(
        values=lambda v: (10 + v[0], 3 - v[0], None if v[0] == 0.3 else 4),
        slacks=lambda v: {"s": v[0] - 0.4},
    )
    port, space, prefix = _fixture(p)
    turn = 0

    def scripted(fun, x0, *, callback, **kwargs):
        nonlocal turn
        turn += 1
        for x in (x0, np.array([0.3]) if turn == 4 else x0):
            fun(x)
            callback(x0)
        return SimpleNamespace(
            status=5, success=False, message="call limit", x=x0, maxcv=0
        )

    _install_scripted_solver(monkeypatch, scripted)
    with pytest.raises(ValueError, match=r"row 2 .*co2e_kg_t.*settings gap"):
        _run(port, space, prefix, settings=replace(SETTINGS, backbone_evals_per_run=2))
    assert turn == 4 and port.rows[-1]["x"] == {"x": 0.3}


def test_base_binding_and_mixed_prefix_are_rejected_without_evaluation():
    a, space, prefix = _fixture()
    b = StandInEvaluator(_Problem(), solve_budget=30, base_case_id="other")
    other = b.evaluate(Request(x=b.spec.held, origin="base")).row
    with pytest.raises(backbone.BackboneIdentityError, match="port belongs to base"):
        backbone.run_backbone(
            b.evaluate,
            lambda: b.rows,
            base_case_id=a.base_case_id,
            space=space,
            returned_rows=prefix,
            settings=SETTINGS,
        )
    with pytest.raises(
        backbone.BackboneIdentityError, match="does not match the ledger"
    ):
        backbone.run_backbone(
            lambda req: b.evaluate(req),
            lambda: b.rows,
            base_case_id=a.base_case_id,
            space=space,
            returned_rows=prefix,
            settings=SETTINGS,
        )
    with pytest.raises(backbone.BackboneIdentityError, match="prefix row"):
        backbone.run_backbone(
            a.evaluate,
            lambda: a.rows + b.rows,
            base_case_id=a.base_case_id,
            space=space,
            returned_rows=[*prefix, other],
            settings=SETTINGS,
        )
    assert a.solves == b.solves == 1
    result = backbone.run_backbone(
        a.evaluate,
        lambda: b.rows + a.rows,
        base_case_id=a.base_case_id,
        space=space,
        returned_rows=prefix,
        settings=replace(SETTINGS, backbone_evals_per_run=2),
    )
    assert result.completed and b.solves == 1
    assert all(row["base_case_id"] == a.base_case_id for row in result.archive)


def test_same_base_eval_id_with_changed_x_cannot_overwrite_a_prefix_row():
    port, space, prefix = _fixture()
    forged = {**prefix[0], "x": {"x": 0.75}}
    with pytest.raises(
        backbone.BackboneIdentityError, match="does not match the ledger"
    ):
        _run(port, space, [forged])
    assert port.solves == 1


def test_opaque_port_returning_other_base_is_caught_at_first_answer():
    port, space, prefix = _fixture()
    calls = []

    def wrong(req):
        calls.append(req)
        result = port.evaluate(req)
        return replace(result, row={**result.row, "base_case_id": "different"})

    with pytest.raises(
        backbone.BackboneIdentityError, match="returned row 1 belongs to base"
    ):
        _run(port, space, prefix, evaluate=wrong)
    assert len(calls) == 1 and port.solves == 1


@pytest.mark.parametrize(
    "field,value",
    [("base_case_id", "foreign"), ("verifies", 99999), ("origin", "eps_pair")],
)
def test_drift_response_requires_current_base_origin_and_subject(field, value):
    port, space, prefix = _fixture()
    for x in np.linspace(0.01, 0.2, 24):
        port.evaluate(Request(x={"x": float(x)}, origin="backbone"))

    def wrong(req):
        result = port.evaluate(req)
        if req.origin == "drift_check":
            return replace(result, row={**result.row, field: value})
        return result

    with pytest.raises(backbone.BackboneIdentityError, match="returned (check )?row"):
        _run(port, space, prefix, evaluate=wrong)
    assert port.rows[-1]["origin"] == "drift_check"


@pytest.mark.parametrize(
    "raw,scaled,physical",
    [
        ({"s": 0.2}, {"s": None}, True),
        ({"s": None}, {"s": 0.2}, False),
        ({"s": 0.2}, {}, True),
        ({}, {"s": 0.2}, True),
        ({}, {}, True),
        ({"s": 0.2}, {"s": float("nan")}, True),
        ({"s": 0.2}, {"s": -0.1}, True),
        ({"s": 0.0}, {"s": 0.1}, True),
    ],
)
def test_incomplete_measurements_are_converged_only_and_keep_e1_physical_flag(
    raw, scaled, physical
):
    class Measurements(_Problem):
        def evaluate(self, x):
            return replace(super().evaluate(x), slacks=raw, scaled_slacks=scaled)

    port, space, prefix = _fixture(Measurements(gp=("s",)), initial=[{"x": 0.7}])
    r = _run(port, space, prefix, settings=replace(SETTINGS, backbone_evals_per_run=2))
    assert (
        r.initial_frame.rule == r.refreshed_frame.rule == "converged" and r.front == ()
    )
    assert len(r.archive) >= 2
    for run in r.runs:
        assert run.selected_start is not None
        assert (
            run.best.physical_feasible is physical
            and not run.best.measurements_complete
        )
        assert not run.best.subproblem_feasible


def test_valid_scaled_and_raw_slacks_set_frame_start_and_front_ahead_of_cheaper_incomplete_row():
    class Measurements(_Problem):
        def evaluate(self, x):
            v = super().evaluate(x)
            return replace(
                v, slacks={"s": 0.1}, scaled_slacks={"s": None if x[0] == 0.5 else 0.01}
            )

    p = Measurements(
        gp=("s",), values=lambda v: (1 + (v[0] - 0.5) ** 2, 2 + v[0], 3 - v[0])
    )
    port, space, prefix = _fixture(p, initial=[{"x": 0.2}, {"x": 0.8}])
    r = _run(port, space, prefix, settings=replace(SETTINGS, backbone_evals_per_run=1))
    assert r.initial_frame.rule == r.refreshed_frame.rule == "feasible"
    assert (
        r.initial_frame.n_rows == 2
        and r.runs[0].selected_start["eval_id"] != prefix[0]["eval_id"]
    )
    assert prefix[0]["eval_id"] not in result_ids(r.front)
    assert all(
        run.best.measurements_complete and run.best.physical_feasible for run in r.runs
    )


def _scripted_points(
    monkeypatch, points, probe=None, returned=None, *, documented_protocol=True
):
    def scripted(fun, x0, *, callback, constraints, **kw):
        for coords in [x0, *points]:
            point = np.array(coords, dtype=float)
            value = fun(point)
            # This is an explicitly paired native-style request for the very point.
            if documented_protocol:
                for c in constraints:
                    c.fun(point)
            callback(point)
        if probe is not None:
            constraints[0].fun(np.array(probe))
        result_x = point if returned is None else np.array(returned)
        return SimpleNamespace(
            status=5,
            success=False,
            message="call limit",
            x=result_x,
            maxcv=0,
            fun=value,
        )

    _install_scripted_solver(
        monkeypatch, scripted, documented_protocol=documented_protocol
    )


def test_one_bitwise_reconstruction_from_known_initial_base_shares_measurement(
    monkeypatch,
):
    port, space, prefix = _fixture(_Problem(slacks=lambda v: {"s": 1.0}))
    _scripted_points(monkeypatch, [(0.01,)], probe=(0.010000000000000009,))
    result = _run(
        port, space, prefix, settings=replace(SETTINGS, backbone_evals_per_run=2)
    )
    assert result.runs[0].numerical_identity is None
    assert result.runs[0].new_rows == 1
    assert not any(row["x"]["x"] == 0.010000000000000009 for row in port.rows)


def test_unpaired_exact_hit_that_collides_with_two_distinct_genuine_keys_fails_closed(
    monkeypatch,
):
    port, space, prefix = _fixture(_Problem(slacks=lambda v: {"s": 1.0}))
    p = 0.01
    neighbor = float(np.nextafter(p, 1))
    q = 0.010000000000000009
    _scripted_points(monkeypatch, [(p,), (neighbor,), (q,)], probe=(q,))
    result = _run(
        port,
        space,
        prefix,
        settings=replace(SETTINGS, backbone_evals_per_run=4, cobyqa_radius_final=0.09),
    )
    assert not result.completed and len(result.runs) == 1
    run = result.runs[0]
    assert (
        run.reason == "numerical_identity_unresolved"
        and run.numerical_identity.coordinates == (q,)
    )
    assert set(run.numerical_identity.candidate_eval_ids) == {2, 3, 4}
    assert run.new_rows == 3 and run.objective_calls == 4
    assert len({r["x"]["x"] for r in result.archive}) == 4


def test_exact_final_objective_filter_return_is_independent_of_constraint_collision(
    monkeypatch,
):
    port, space, prefix = _fixture(_Problem(slacks=lambda v: {"s": 1.0}))
    p = 0.01
    neighbor = float(np.nextafter(p, 1))
    q = 0.010000000000000009
    _scripted_points(monkeypatch, [(p,), (neighbor,), (q,)], returned=(q,))
    result = _run(
        port,
        space,
        prefix,
        settings=replace(SETTINGS, backbone_evals_per_run=4, cobyqa_radius_final=0.09),
    )
    assert result.runs[0].solver_solution.row["x"]["x"] == q
    assert result.runs[0].numerical_identity is None


def test_unproved_shift_and_a_return_absent_from_filter_have_distinct_diagnostics(
    monkeypatch,
):
    port, space, prefix = _fixture(_Problem(slacks=lambda v: {"s": 1.0}))
    _scripted_points(
        monkeypatch,
        [(0.2,), (0.01,)],
        probe=(0.010000000000000009,),
        documented_protocol=False,
    )
    result = _run(
        port, space, prefix, settings=replace(SETTINGS, backbone_evals_per_run=3)
    )
    diag = result.runs[0].numerical_identity
    assert (
        not result.completed and len(result.runs) == 1 and diag.context == "constraint"
    )
    assert not any(row["x"]["x"] == 0.010000000000000009 for row in port.rows)
    port, space, prefix = _fixture(_Problem(slacks=lambda v: {"s": 1.0}))
    _scripted_points(monkeypatch, [(0.2,), (0.01,)], returned=(0.010000000000000009,))
    result = _run(
        port, space, prefix, settings=replace(SETTINGS, backbone_evals_per_run=3)
    )
    assert not result.completed and len(result.runs) == 1
    assert result.runs[0].numerical_identity.context == "returned solution"


@pytest.mark.parametrize("dimension,expected_calls", [(1, 8), (3, 16)])
def test_independently_reproduced_native_constraint_rereads(dimension, expected_calls):
    if dimension == 1:
        problem = _Problem(slacks=lambda x: {"physical": 1.0})
        initial = [{"x": 0.15}, {"x": 0.8}]
        expected_reconstruction = (0.010000000000000009,)
    else:
        problem = _Problem(
            candidates=(
                Candidate("a", 0, 1, 0.04),
                Candidate("b", 0, 1, 0.95),
                Candidate("c", 0, 1, 0.4),
            ),
            values=lambda p: (
                2 + p[0] + p[1] ** 2,
                2 + (p[2] - 0.7) ** 2,
                3 - p[0] + 0.2 * p[1],
            ),
            slacks=lambda p: {"one": p[0] + p[1] - 0.65, "two": 0.93 - p[2]},
        )
        initial = [{"a": 0.5, "b": 0.5, "c": 0.6}]
        expected_reconstruction = (
            0.18420964583864874,
            0.4657903541613511,
            0.6004028989977779,
        )
    port, space, prefix = _fixture(problem, initial=initial)
    found = []

    def evaluate(req):
        if req.origin == "backbone":
            found.append(tuple(req.x.values()))
        return port.evaluate(req)

    settings = replace(SETTINGS, backbone_evals_per_run=30 if dimension == 1 else 16)
    outcome = _run(port, space, prefix, evaluate=evaluate, settings=settings)
    first = outcome.runs[0]
    assert first.numerical_identity is None and first.objective_calls == expected_calls
    assert expected_reconstruction not in found[: first.objective_calls]
    assert first.served_calls + first.new_rows == first.objective_calls
    assert first.solver_solution is not None


def test_authoritative_missing_outlet_is_excluded_even_when_every_row_omits_both_maps():
    port, space, prefix = _fixture(initial=[{"x": 0.7}])
    spec = replace(space.spec, required_slacks=(OUTLET,))
    authoritative = Space(spec)
    assert backbone.required_slack_ids(prefix, authoritative) == (OUTLET,)
    r = _run(
        port,
        authoritative,
        prefix,
        settings=replace(SETTINGS, backbone_evals_per_run=1),
    )
    assert r.initial_frame.rule == "converged" and r.front == ()
    assert all(
        run.best.physical_feasible and not run.best.measurements_complete
        for run in r.runs
    )
    assert all(not run.best.subproblem_feasible for run in r.runs)
    assert all(
        row["gate"]["slacks"] == row["gate"]["scaled_slacks"] == {} for row in r.archive
    )


def test_explicit_empty_canonical_ids_and_legacy_synthetic_ids_are_distinct():
    port, space, prefix = _fixture(_Problem(slacks=lambda v: {OUTLET: 0.1}))
    assert space.spec.required_slacks is None
    assert backbone.required_slack_ids(prefix, space) == (OUTLET,)
    empty = Space(replace(space.spec, required_slacks=()))
    assert backbone.required_slack_ids(prefix, empty) == ()


def test_new_drift_return_with_unavailable_required_objective_also_refuses():
    port, space, prefix = _fixture()
    for x in np.linspace(0.01, 0.2, 24):
        port.evaluate(Request(x={"x": float(x)}, origin="backbone"))

    def missing(req):
        found = port.evaluate(req)
        if req.origin == "drift_check":
            return replace(
                found,
                row={**found.row, "metrics": {**found.row["metrics"], IDS[2]: None}},
            )
        return found

    with pytest.raises(ValueError, match="co2e_kg_t.*settings gap"):
        _run(port, space, prefix, evaluate=missing)


def test_public_authoritative_outcome_order_is_distinct_from_native_vector_order(
    monkeypatch,
):
    port, space, prefix = _fixture(
        _Problem(slacks=lambda v: {"z_outlet": 0.25, "a_constraint": 0.5})
    )
    authoritative = Space(
        replace(space.spec, required_slacks=("z_outlet", "a_constraint"))
    )
    assert backbone.required_slack_ids(prefix, authoritative) == (
        "z_outlet",
        "a_constraint",
    )
    vectors = []

    def scripted(fun, x0, *, callback, constraints, **kwargs):
        fun(x0)
        vectors.append(constraints[0].fun(x0))
        callback(x0)
        return SimpleNamespace(
            status=5, success=False, message="call limit", x=x0, maxcv=0
        )

    _install_scripted_solver(monkeypatch, scripted)
    _run(
        port,
        authoritative,
        prefix,
        settings=replace(SETTINGS, backbone_evals_per_run=1),
    )
    assert len(vectors) == 5 and all(x[:2].tolist() == [0.5, 0.25] for x in vectors)


def _analytical_subproblem(problem, *, cap=None, final_radius=0.001, allowance=30):
    port, space, prefix = _fixture(problem)
    required = backbone.required_slack_ids(prefix, space)
    frame = backbone.archive_frame(prefix, OBJECTIVES, required)
    caps = {} if cap is None else {IDS[0]: cap}
    subject = backbone._Subproblem(OBJECTIVES, 1, 0, frame, caps, required)
    radii = (0.1, final_radius)
    run = backbone.BackboneRun(
        "analytical OpEx", caps, allowance, radii, radii, selected_start=prefix[0]
    )
    checkpoints = backbone._Checkpoints(
        lambda: port.rows, port.base_case_id, port.evaluate
    )
    archive = {r["eval_id"]: r for r in prefix}
    return port, space, subject, run, archive, checkpoints


def test_minimum_observed_maxcv_is_independent_of_sum_rank_and_omits_unmeasured_rows(
    monkeypatch,
):
    p = _Problem(
        values=lambda x: (2 + x[0], 1.0, 4.0),
        slacks=lambda x: {
            "a": -0.6 if x[0] > 0.6 else -0.9,
            "b": None if x[0] < 0.1 else -0.6 if x[0] > 0.6 else 0.0,
        },
    )
    port, space, subject, run, archive, checks = _analytical_subproblem(p, cap=10)

    def radius(fun, x0, *, callback, **kwargs):
        for x in (x0, np.array([0.8]), np.array([0.0])):
            fun(x)
            callback(x)
        return SimpleNamespace(
            status=0, success=False, message="final radius", x=x0, maxcv=0.9
        )

    _install_scripted_solver(monkeypatch, radius)
    backbone._solve(port.evaluate, space, subject, run, archive, checks)
    report = run.report(4)
    assert run.completed and report["remaining_calls"] == 27
    assert report["solver_eval_id"] == report["best_eval_id"] == 1
    assert (report["solver_maxcv"], report["least_violating_maxcv"]) == (0.9, 0.6)
    assert port.rows[report["least_violating_eval_id"] - 1]["x"] == {"x": 0.8}


def test_original_eighteen_call_native_radius_case_preserves_the_unused_allowance():
    p = _Problem(values=lambda v: (2 + v[0] ** 2, (v[0] - 0.5) ** 2, 4.0))
    port, space, subject, run, archive, checkpoints = _analytical_subproblem(p, cap=1)
    backbone._solve(port.evaluate, space, subject, run, archive, checkpoints)
    assert run.reason == "native_radius_exit_without_feasible_point"
    assert (run.objective_calls, run.remaining_calls) == (18, 12)
    assert (run.solver_status, run.solver_success) == (0, False)
    assert run.solver_maxcv == 1.000000117749006
    report = run.report(4)
    assert (
        run.completed
        and report["objective_calls"] == 18
        and report["remaining_calls"] == 12
    )
    assert (
        report["cap_outcome"]
        == "no cap-feasible point found, not proof that the caps cannot be met"
    )
    assert report["solver_eval_id"] == run.solver_solution.row["eval_id"]
    measured = min((r["metrics"][IDS[0]] - 1, r["eval_id"]) for r in archive.values())
    assert (
        report["least_violating_maxcv"],
        report["least_violating_eval_id"],
    ) == measured
    assert report["solver_maxcv"] >= measured[0]
    assert run.requested_radii == run.effective_radii == (0.1, 0.001)
    assert (
        run.solver_solution.physical_feasible
        and not run.solver_solution.subproblem_feasible
    )


def test_two_measured_rows_survive_the_native_enclosure_including_its_exact_query():
    port, space, prefix = _held_screening_case()
    result = _run(port, space, prefix)
    assert len(result.runs) == 4 and not result.completed
    run = result.runs[-1]
    assert run.reason == "numerical_identity_unresolved" and run.objective_calls == 7
    diag = run.numerical_identity
    assert diag.coordinates == (0.005,) and "all-shift enclosure" in diag.reason
    archive = {r["eval_id"]: r for r in result.archive}
    assert [archive[i]["x"]["x"] for i in diag.candidate_eval_ids] == [
        0.004999999999963967,
        0.005,
    ]
    assert run.new_rows + run.served_calls == run.objective_calls


def _solver_calls():
    case = _analytical_subproblem(_Problem(slacks=lambda v: {"s": v[0] + 1.0}))
    port, space, subproblem, run, archive, checkpoints = case
    run.start_unit = tuple(space.unit_inputs(run.selected_start["x"]))
    calls = backbone._SolverCalls(
        port.evaluate, space, subproblem, run, archive, checkpoints, native=True
    )
    return port, calls


def test_cached_and_clipped_raw_points_bound_every_call_before_projection():
    port, calls = _solver_calls()
    endpoint = np.array([0.0])
    calls.objective(endpoint)
    assert (
        calls.constraints(endpoint)[0] == calls.constraints(np.array([-1.25]))[0] == 1
    )
    calls.callback(endpoint)
    assert calls.raw_max == 1.25 and calls.confirmed_calls == 1
    assert calls.raw_by_point[backbone._key(endpoint)] == {
        backbone._key(np.array([-1.25]))
    }
    calls.objective(endpoint)
    calls.constraints(endpoint)
    calls.callback(endpoint)
    # Both direct and raw reads now use the PreparedConstraint cache at the endpoint.
    calls.objective(endpoint)
    calls.callback(endpoint)
    assert calls.raw_complete and calls.confirmed_calls == 3
    assert calls.raw_by_point[backbone._key(endpoint)] == {
        backbone._key(np.array([-1.25])),
        backbone._key(endpoint),
    }
    # An off-key probe inside the enclosure projects to the same measured endpoint.
    charges = port.solves
    assert calls.constraints(np.array([-1.25 - 2**-50]))[0] == 1
    # A much larger raw excursion would look identical if projected too early.
    with pytest.raises(backbone._UnknownPoint, match="no certified finite") as caught:
        calls.constraints(np.array([-2.5]))
    assert caught.value.diagnostic.candidate_eval_ids == () and port.solves == charges


def test_missing_raw_history_cannot_use_a_projected_endpoint_or_reach_e1():
    port, calls = _solver_calls()
    zero = np.array([0.0])
    calls.objective(zero)
    # Simulate loss of the raw-cache evidence before the genuine evaluation's callback.
    calls.callback(zero)
    before = port.solves
    assert not calls.raw_complete and calls.confirmed_calls == 0
    with pytest.raises(
        backbone._UnknownPoint, match="raw coordinate history is incomplete"
    ):
        calls.constraints(np.array([-0.01]))
    assert port.solves == before and calls.run.objective_calls == 1


def test_all_shift_certificate_uses_exact_dyadic_rounding_and_finite_premises():
    assert backbone._all_shift_enclosure(1.0, 3000) == (1, Fraction(6002, 2**49))
    assert backbone._all_shift_enclosure(1.25, 1000) == (2, Fraction(2002, 2**48))
    for max_abs, iterations in [
        (float("inf"), 1000),
        (1.7e308, 1000),
        (1.0, 10**18),
        (1.0, 0),
    ]:
        assert backbone._all_shift_enclosure(max_abs, iterations) is None


def test_unknown_native_source_and_injected_public_or_private_callbacks_are_refused(
    monkeypatch,
):
    import scipy
    from scipy.optimize import NonlinearConstraint, _minimize, minimize

    assert backbone._authenticated_native(minimize, NonlinearConstraint)

    def injected(*args, **kwargs):
        return minimize(*args, **kwargs)

    injected.__name__ = minimize.__name__
    assert not backbone._authenticated_native(injected, NonlinearConstraint)
    assert not backbone._authenticated_native(minimize, object)
    with monkeypatch.context() as change:
        change.setattr(_minimize, "_minimize_cobyqa", injected)
        assert not backbone._authenticated_native(minimize, NonlinearConstraint)
    with monkeypatch.context() as change:
        change.setattr(scipy, "__version__", "unknown")
        assert not backbone._authenticated_native(minimize, NonlinearConstraint)


def test_native_multi_shift_rosenbrock_uses_only_genuine_objective_requests():
    p = _Problem(
        candidates=(Candidate("x", 0, 1, 0.1), Candidate("y", 0, 1, 0.8)),
        values=lambda v: (
            2 + (v[0] + 0.05) ** 2,
            1 + 100 * (v[1] - v[0] ** 2) ** 2 + (1 - v[0]) ** 2,
            4 - v[1],
        ),
        slacks=lambda v: {"positive": 1.0},
    )
    port, space, subproblem, run, archive, checkpoints = _analytical_subproblem(
        p, allowance=40
    )
    requests = []

    def observed(req):
        requests.append(req)
        return port.evaluate(req)

    backbone._solve(observed, space, subproblem, run, archive, checkpoints)
    assert run.reason == "call_limit" and run.solver_status == 5
    assert run.numerical_identity is None and run.solver_solution.subproblem_feasible
    assert len(requests) == run.objective_calls == run.new_rows + run.served_calls == 40
    assert all(r.origin == "backbone" for r in requests)


def test_unknown_source_cannot_prove_a_pair_or_stored_filter_from_adjacency_alone():
    port, calls = _solver_calls()
    calls.native = False
    x = np.array([0.65])
    calls.objective(x)
    charged = port.solves
    for context in ("constraint", "returned solution"):
        with pytest.raises(backbone._UnknownPoint, match="unauthenticated") as e:
            calls.reread(x, context=context)
        assert e.value.diagnostic.candidate_eval_ids == (2,)
    assert port.solves == charged


def test_zero_survivors_invalid_dimension_and_nonfinite_query_stop_without_charge():
    port, calls = _solver_calls()
    for x in (0.2, 0.5, 0.8):
        point = np.array([x])
        calls.objective(point)
        calls.constraints(point)
        calls.callback(point)
    charged = port.solves
    with pytest.raises(
        backbone._UnknownPoint, match="no possible measured origin"
    ) as e:
        calls.constraints(np.array([0.4]))
    assert e.value.diagnostic.candidate_eval_ids == ()
    for q in (np.array([[0.2]]), np.array([np.nan])):
        for context in ("constraint", "returned solution"):
            with pytest.raises(
                backbone._UnknownPoint, match="nonfinite or wrong-dimensional"
            ):
                calls.reread(q, context=context)
    assert port.solves == charged


@pytest.mark.parametrize(
    "difference", ["run_id", "metric", "raw_slack", "scaled_slack"]
)
def test_other_recorded_observation_at_same_local_id_and_x_stops_before_first_request(
    difference,
):
    class OtherSearch(_Problem):
        def evaluate(self, x):
            v = super().evaluate(x)
            if difference == "metric":
                return replace(v, objectives={**v.objectives, IDS[0]: 101 + x[0]})
            if difference == "raw_slack":
                return replace(v, slacks={"s": 0.125})
            if difference == "scaled_slack":
                return replace(v, scaled_slacks={"s": 0.125})
            return v

    port, space, own = _fixture(
        _Problem(slacks=lambda x: {"s": 0.5}), initial=[{"x": 0.2}]
    )
    other = StandInEvaluator(
        OtherSearch(slacks=lambda x: {"s": 0.5}),
        solve_budget=30,
        base_case_id=port.base_case_id,
        run_id="other search" if difference == "run_id" else port.run_id,
    )
    supplied = [other.evaluate(Request(x=r["x"], origin=r["origin"])).row for r in own]
    assert [
        (r["eval_id"], r["base_case_id"], r["origin"], r["x"]) for r in supplied
    ] == [(r["eval_id"], r["base_case_id"], r["origin"], r["x"]) for r in own]
    if difference == "metric":
        assert (
            own[1]["metrics"][IDS[0]] == 2.2 and supplied[1]["metrics"][IDS[0]] == 101.2
        )

    with pytest.raises(
        backbone.BackboneIdentityError, match="does not match the ledger"
    ):
        _run(
            port, space, supplied, evaluate=lambda req: pytest.fail(f"unexpected {req}")
        )
    assert port.solves == other.solves == len(port.rows) == 2


def test_every_repeated_prefix_occurrence_checks_the_full_recorded_evidence():
    port, space, own = _fixture()
    forged = json.loads(json.dumps(own[0]))
    forged["gate"]["slack_errors"]["unmeasured"] = ["different provenance"]
    with pytest.raises(backbone.BackboneIdentityError, match="prefix row 1"):
        _run(
            port,
            space,
            [own[0], forged, own[0]],
            evaluate=lambda req: pytest.fail(str(req)),
        )
    assert port.solves == 1


def test_serialized_equivalents_keep_prefix_order_stored_payload_and_fresh_lookups():
    port, space, own = _fixture(initial=[{"x": 0.2}, {"x": 0.8}])
    ordered = [own[2], own[0], own[2], own[1]]
    supplied = json.loads(json.dumps(ordered, sort_keys=True))
    for row in supplied:
        row["n_solves"] = float(row["n_solves"])
    archive = backbone._validated_prefix(supplied, port.rows, port.base_case_id)
    assert list(archive) == [3, 1, 2]
    assert type(archive[3]["n_solves"]) is int
    assert archive[3] is not supplied[0] and archive[3] is not port.rows[2]
    archive[3]["metrics"][IDS[0]] = -42.0
    assert port.rows[2]["metrics"][IDS[0]] == supplied[0]["metrics"][IDS[0]] == 2.8

    # Rows record the invocation that wrote them, even when a later invocation
    # reuses them. The current E1 decides which new requests it serves.
    port.run_id = "next invocation"
    responses = []

    def observed(req):
        result = port.evaluate(req)
        responses.append(result)
        return result

    r = _run(
        port,
        space,
        supplied,
        evaluate=observed,
        settings=replace(SETTINGS, backbone_evals_per_run=2),
    )
    assert r.completed and [x["eval_id"] for x in r.archive[:3]] == [3, 1, 2]
    assert any(e.served and e.row["run_id"] == "harness" for e in responses)
    assert any(not e.served and e.row["run_id"] == "next invocation" for e in responses)


@pytest.mark.parametrize("field", ["boolean", "signed_zero"])
def test_numerically_equal_values_with_different_recorded_meanings_are_refused(field):
    port, space, own = _fixture(_Problem(slacks=lambda x: {"s": 0.0}))
    supplied = json.loads(json.dumps(own))
    if field == "boolean":
        supplied[0]["n_solves"] = True
    else:
        supplied[0]["gate"]["scaled_slacks"]["s"] = -0.0
    with pytest.raises(backbone.BackboneIdentityError, match="prefix row 1"):
        _run(port, space, supplied, evaluate=lambda req: pytest.fail(str(req)))
    assert port.solves == 1


def test_equivalent_independent_nonfinite_standin_measurements_stay_available_to_fallback():
    port, _, own = _fixture(_Problem(slacks=lambda x: {"s": float("nan")}))
    supplied = json.loads(json.dumps(own))
    archive = backbone._validated_prefix(supplied, port.rows, port.base_case_id)
    assert list(archive) == [1] and np.isnan(archive[1]["gate"]["slacks"]["s"])
    assert not backbone._complete(archive[1], ("s",))


def test_run_completion_accepts_final_radius_but_requires_five_disposed_runs():
    run = backbone.BackboneRun("analytical", {}, 2, (0.1, 0.001), (0.1, 0.001))
    accepted = [
        "call_limit",
        "allowance_spent",
        "solver_finished",
        "hidden_failure",
        "native_radius_exit_without_feasible_point",
    ]
    incomplete = [
        "",
        "no_eligible_converged_start",
        "unsupported_nonpositive_cap",
        "solve_budget",
        "solver_unsuccessful",
        "numerical_identity_unresolved",
    ]
    good = [replace(run, reason=reason) for reason in accepted]
    assert all(r.completed for r in good)
    assert not backbone.BackboneResult(runs=good[:4]).completed
    for reason in incomplete:
        actual = replace(run, reason=reason)
        assert not actual.completed
        assert not backbone.BackboneResult(runs=[*good[:4], actual]).completed
    assert backbone.BackboneResult(runs=good).completed


def test_fourth_nonpositive_cap_stops_before_the_fifth_and_spends_nothing():
    problem = _Problem(values=lambda x: (-1 + 4 * x[0], 2 - x[0], 4 - x[0]))
    port, space, prefix = _fixture(problem, initial=[{"x": 0.0}, {"x": 1.0}])
    result = _run(
        port,
        space,
        prefix,
        settings=replace(SETTINGS, cap_fraction_capex=0.1, backbone_evals_per_run=2),
    )
    assert [r.completed for r in result.runs] == [True, True, True, False]
    fourth = result.runs[3]
    assert (
        fourth.reason == "unsupported_nonpositive_cap" and fourth.caps[IDS[0]] == -0.6
    )
    assert fourth.report(4)["unsupported_caps"] == {IDS[0]: -0.6}
    assert (fourth.objective_calls, fourth.new_rows, fourth.served_calls) == (0, 0, 0)
    assert not result.completed
