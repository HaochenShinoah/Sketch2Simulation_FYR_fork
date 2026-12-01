"""Tests of the NSGA-II arm of the M2 harness (sketch2sim.optim.engine.harness.nsga2).

pymoo and moocore are optional packages: every test that needs one skips without it. The
test problem is ZDT1 (Zitzler, Deb and Thiele 2000) in d = 3 on [0, 1]^3 with a crash
ball on the middle of its Pareto set, with or without one slack. No HYSYS and no E1: the
NSGA-II rows never go through E1 or the stand-in."""

from __future__ import annotations

import json
import math
import time
from dataclasses import dataclass
from importlib import metadata

import numpy as np
import pytest

from sketch2sim.optim.engine.harness import nsga2
from sketch2sim.optim.engine.harness.problems import BASE_U, Outcome
from sketch2sim.optim.engine.harness.results import (
    load_rows,
    multi_objective_hypervolume,
)
from sketch2sim.optim.engine.harness.standin import CRASH_LABEL
from sketch2sim.optim.engine.space import Candidate, ObjectiveSpec, SearchSpec
from sketch2sim.optim.evaluator import ORIGINS

CRASH_CENTRE = np.array([0.5, 0.0, 0.0])
CRASH_RADIUS = 0.35
"""The crash ball: about 4.5 % of the cube, on the middle of ZDT1's Pareto set."""

X1_MIN = 0.1
S1_SCALE = 0.5
"""The slack of the constrained variant: s1 = x1 - X1_MIN, scaled by S1_SCALE."""

ZDT1_REFERENCE = (11.0, 11.0)
"""The test problem's "published" point: every ZDT1 value in d = 3 lies below it."""

PASSED_REFERENCE = (1.1, 1.1)
"""A reference passed in, as point 13's pooled point would be."""

TIMED_EVALUATIONS = 200
TIME_LIMIT_S = 30.0
"""The task's limit: a run of 200 evaluations in under about 30 s."""

FRONT_SEED = 3
FRONT_EVALUATIONS = 300
MIN_CRASHED = 5
"""The front test's run, and the crashed rows it must contain to mean anything."""

HV_REL_TOL = 1e-12
"""The incremental hypervolume against moocore over every feasible point at once."""

BRANIN_CURRIN_EVALUATIONS = 150
"""The short run on the multi-objective module's BraninCurrin."""

TIMING_KEYS = ("generation_s", "generation_acq_s", "acq_s_mean", "wall_s")
"""The summary's times: the only entries a repeated seed may change."""


@dataclass(frozen=True)
class Zdt1Ball:
    """ZDT1 in d = 3 (minimized) with a crash ball of radius CRASH_RADIUS around
    CRASH_CENTRE; ``constrained`` adds the slack s1 = x1 - ``x1_min``."""

    constrained: bool = False
    x1_min: float = X1_MIN
    literature_ref_point: tuple[float, ...] | None = ZDT1_REFERENCE
    dim: int = 3
    optimum: float = math.nan

    @property
    def name(self) -> str:
        return "zdt1_ball_c" if self.constrained else "zdt1_ball"

    def spec(self) -> SearchSpec:
        candidates = tuple(
            Candidate(f"x{i + 1}", 0.0, 1.0, BASE_U, True) for i in range(self.dim)
        )
        return SearchSpec(
            candidates,
            (ObjectiveSpec("f1"), ObjectiveSpec("f2")),
            ("s1",) if self.constrained else (),
        )

    def evaluate(self, x: np.ndarray) -> Outcome:
        x = np.asarray(x, dtype=float)
        if float(np.linalg.norm(x - CRASH_CENTRE)) < CRASH_RADIUS:
            return Outcome(True)
        f1 = float(x[0])
        g = 1.0 + 9.0 * float(np.sum(x[1:])) / (self.dim - 1)
        f2 = g * (1.0 - math.sqrt(f1 / g))
        slacks = {"s1": f1 - self.x1_min} if self.constrained else {}
        scaled = {k: v / S1_SCALE for k, v in slacks.items()}
        return Outcome(
            False, slacks=slacks, scaled_slacks=scaled, objectives={"f1": f1, "f2": f2}
        )


def _needs_pymoo() -> None:
    pytest.importorskip("pymoo")
    pytest.importorskip("moocore")


def _converged(f1: float, f2: float, s1: float) -> Outcome:
    return Outcome(
        False,
        slacks={"s1": s1},
        scaled_slacks={"s1": s1 / S1_SCALE},
        objectives={"f1": f1, "f2": f2},
    )


def _crashed_ids(rows: list[dict]) -> set[int]:
    return {r["eval_id"] for r in rows if r["gate"]["status"] != "ok"}


def _feasible_ids(rows: list[dict]) -> set[int]:
    return {
        r["eval_id"]
        for r in rows
        if r["gate"]["status"] == "ok"
        and all(v >= 0 for v in r["gate"]["slacks"].values())
    }


def _untimed(summary: dict) -> dict:
    return {k: v for k, v in summary.items() if k not in TIMING_KEYS}


def _without_acq(rows: list[dict]) -> list[dict]:
    return [{k: v for k, v in r.items() if k != "acq_s"} for r in rows]


# -- the named constants ---------------------------------------------------------------------


def test_constants() -> None:
    assert nsga2.POP_SIZE == 50
    assert 40 <= nsga2.POP_SIZE <= 60
    assert nsga2.FAILED_VIOLATION == 1.0e6
    assert nsga2.FAILED_OBJECTIVE == 1.0e6
    assert (nsga2.SBX_ETA, nsga2.SBX_PROB, nsga2.PM_ETA) == (15.0, 0.9, 20.0)
    assert nsga2.ORIGIN == nsga2.ARM == "nsga2"
    assert nsga2.ORIGIN not in ORIGINS
    assert nsga2.BASE_FIRST is True
    assert nsga2.PUBLISHED_REFERENCE_ATTRIBUTE == "literature_ref_point"
    assert nsga2.PUBLISHED_MAX_HV_ATTRIBUTE == "literature_max_hv"


# -- one outcome in pymoo's terms ------------------------------------------------------------


def test_a_converged_point_gives_minus_its_scaled_slack() -> None:
    spec = Zdt1Ball(constrained=True).spec()
    f, g = nsga2.objectives_and_constraints(_converged(0.4, 0.7, 0.15), spec)
    assert f.tolist() == [0.4, 0.7]
    assert g.tolist() == [-0.15 / S1_SCALE, 0.0]
    f, g = nsga2.objectives_and_constraints(_converged(0.4, 0.7, -0.05), spec)
    assert g.tolist() == [0.05 / S1_SCALE, 0.0]


def test_a_converged_point_is_capped_at_the_failed_violation() -> None:
    spec = Zdt1Ball(constrained=True).spec()
    _, g = nsga2.objectives_and_constraints(_converged(0.4, 0.7, -1.0e12), spec)
    assert g.tolist() == [nsga2.FAILED_VIOLATION, 0.0]


def test_a_crashed_point_gets_every_g_and_every_objective_filled() -> None:
    f, g = nsga2.objectives_and_constraints(
        Outcome(True), Zdt1Ball(constrained=True).spec()
    )
    assert f.tolist() == [nsga2.FAILED_OBJECTIVE] * 2
    assert g.tolist() == [nsga2.FAILED_VIOLATION] * 2
    f, g = nsga2.objectives_and_constraints(Outcome(True), Zdt1Ball().spec())
    assert f.tolist() == [nsga2.FAILED_OBJECTIVE] * 2
    assert g.tolist() == [nsga2.FAILED_VIOLATION]


def test_an_unconstrained_point_has_only_the_crash_column() -> None:
    outcome = Outcome(
        False, slacks={}, scaled_slacks={}, objectives={"f1": 0.2, "f2": 0.3}
    )
    f, g = nsga2.objectives_and_constraints(outcome, Zdt1Ball().spec())
    assert f.tolist() == [0.2, 0.3]
    assert g.tolist() == [0.0]


@pytest.mark.parametrize(
    "outcome",
    [
        Outcome(False, slacks={}, scaled_slacks={}, objectives={"f1": 0.1, "f2": 0.2}),
        Outcome(
            False,
            slacks={"s2": 0.1},
            scaled_slacks={"s2": 0.2},
            objectives={"f1": 0.1, "f2": 0.2},
        ),
        Outcome(
            False,
            slacks={"s1": 0.1},
            scaled_slacks={"s1": 0.2},
            objectives={"f1": 0.1},
        ),
        Outcome(
            False,
            slacks={"s1": 0.1},
            scaled_slacks={"s1": 0.2},
            objectives={"f1": math.nan, "f2": 0.2},
        ),
        Outcome(
            False,
            slacks={"s1": math.inf},
            scaled_slacks={"s1": 0.2},
            objectives={"f1": 0.1, "f2": 0.2},
        ),
        Outcome(
            False,
            slacks={"s1": None},
            scaled_slacks={"s1": 0.2},
            objectives={"f1": 0.1, "f2": 0.2},
        ),
    ],
    ids=[
        "no-slack",
        "other-slack",
        "missing-objective",
        "nan-objective",
        "inf-slack",
        "null-slack",
    ],
)
def test_a_converged_outcome_outside_the_protocol_is_refused(outcome: Outcome) -> None:
    with pytest.raises(ValueError):
        nsga2.objectives_and_constraints(outcome, Zdt1Ball(constrained=True).spec())


def test_a_max_objective_is_refused() -> None:
    spec = SearchSpec(
        (Candidate("x1", 0.0, 1.0, BASE_U, True),),
        (ObjectiveSpec("f1"), ObjectiveSpec("f2", "max")),
    )
    with pytest.raises(ValueError, match="minimizes every objective"):
        nsga2.objectives_and_constraints(Outcome(True), spec)


@pytest.mark.parametrize(
    ("seed", "n_evals", "pop_size"),
    [(-1, 10, 50), (True, 10, 50), (1.5, 10, 50), (0, 0, 50), (0, 10, 1)],
)
def test_run_arguments_are_refused(seed: object, n_evals: int, pop_size: int) -> None:
    with pytest.raises(ValueError):
        nsga2.run_nsga2(Zdt1Ball(), seed, n_evals, pop_size=pop_size)


@pytest.mark.parametrize("reference", [(1.1,), (1.1, 1.1, 1.1), (1.1, math.inf), "11"])
def test_a_reference_of_the_wrong_shape_is_refused(reference: object) -> None:
    with pytest.raises(ValueError):
        nsga2.run_nsga2(Zdt1Ball(), 0, 10, reference=reference)


def test_survival_puts_every_crashed_point_after_every_converged_point(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    _needs_pymoo()
    from pymoo.core.population import Population
    from pymoo.core.problem import Problem
    from pymoo.operators.survival.rank_and_crowding import RankAndCrowding

    # a crashed point's objectives would dominate every other point
    monkeypatch.setattr(nsga2, "FAILED_OBJECTIVE", -1.0e6)
    spec = Zdt1Ball(constrained=True).spec()
    outcomes = [
        Outcome(True),
        _converged(0.5, 0.4, 0.2),
        _converged(0.3, 0.2, -0.05),
        Outcome(True),
        _converged(0.2, 0.9, 0.05),
        _converged(0.1, 0.1, -1.0e12),
    ]
    values = [nsga2.objectives_and_constraints(o, spec) for o in outcomes]
    population = Population.new(
        X=np.zeros((len(outcomes), 3)),
        F=np.array([f for f, _ in values]),
        G=np.array([g for _, g in values]),
    )
    problem = Problem(n_var=3, n_obj=2, n_ieq_constr=2, xl=0.0, xu=1.0)
    order = RankAndCrowding().do(
        problem, population, n_survive=len(outcomes), return_indices=True
    )
    assert set(order[:2]) == {1, 4}  # the feasible points
    assert order[2:4] == [2, 5]  # the converged infeasible ones by their violation
    assert set(order[4:]) == {0, 3}  # the crashed points last
    survivors = RankAndCrowding().do(
        problem, population, n_survive=4, return_indices=True
    )
    assert sorted(survivors) == [1, 2, 4, 5]


# -- runs -----------------------------------------------------------------------------------


@pytest.mark.parametrize(
    ("n_evals", "sizes"),
    [(1, [1]), (30, [30]), (50, [50]), (123, [50, 50, 23])],
)
def test_exactly_n_evals_rows(n_evals: int, sizes: list[int]) -> None:
    _needs_pymoo()
    result = nsga2.run_nsga2(Zdt1Ball(constrained=True), 0, n_evals)
    assert len(result.rows) == n_evals
    assert [r["eval_id"] for r in result.rows] == list(range(1, n_evals + 1))
    assert {r["origin"] for r in result.rows} == {nsga2.ORIGIN}
    assert result.summary["generation_sizes"] == sizes
    assert result.summary["rows"] == n_evals
    assert result.summary["stop_rule"] == nsga2.STOP_BUDGET
    assert len(result.summary["generation_s"]) == len(sizes)


def test_rows_have_e1s_shape() -> None:
    _needs_pymoo()
    result = nsga2.run_nsga2(Zdt1Ball(constrained=True), 3, 150)
    keys = [
        "eval_id",
        "run_id",
        "base_case_id",
        "origin",
        "x",
        "gate",
        "n_solves",
        "acq_s",
        "metrics",
        "generation",
        "design_role",
    ]
    for row in result.rows:
        assert list(row) == keys
        assert (row["run_id"], row["base_case_id"]) == (
            nsga2.RUN_ID,
            nsga2.BASE_CASE_ID,
        )
        assert row["n_solves"] == nsga2.N_SOLVES
        assert set(row["x"]) == {"x1", "x2", "x3"}
        assert all(0.0 <= v <= 1.0 for v in row["x"].values())
        assert row["acq_s"] >= 0.0
        if row["gate"]["status"] == "ok":
            assert row["gate"]["failure_label"] is None
            assert row["gate"]["slack_errors"] == {}
            assert set(row["gate"]["slacks"]) == {"s1"}
            assert row["gate"]["scaled_slacks"]["s1"] == (
                row["gate"]["slacks"]["s1"] / S1_SCALE
            )
            assert set(row["metrics"]) == {"f1", "f2"}
        else:
            assert row["gate"] == {
                "status": "failed",
                "failure_label": CRASH_LABEL,
                "slacks": None,
                "scaled_slacks": None,
                "slack_errors": None,
            }
            assert row["metrics"] is None
    assert _crashed_ids(result.rows)


def test_the_base_point_comes_first() -> None:
    _needs_pymoo()
    problem = Zdt1Ball()
    held = problem.spec().held
    assert nsga2.run_nsga2(problem, 5, 60).rows[0]["x"] == held
    assert nsga2.run_nsga2(problem, 5, 60, base_first=False).rows[0]["x"] != held


def test_seeded_runs_repeat_exactly() -> None:
    _needs_pymoo()
    problem = Zdt1Ball(constrained=True)
    first = nsga2.run_nsga2(problem, 7, 120, reference=PASSED_REFERENCE)
    again = nsga2.run_nsga2(problem, 7, 120, reference=PASSED_REFERENCE)
    other = nsga2.run_nsga2(problem, 8, 120, reference=PASSED_REFERENCE)
    assert _without_acq(first.rows) == _without_acq(again.rows)
    assert _untimed(first.summary) == _untimed(again.summary)
    assert (
        first.run["provenance"]["input_sha256"]
        == again.run["provenance"]["input_sha256"]
    )
    assert (
        first.run["provenance"]["source_run_id"]
        != again.run["provenance"]["source_run_id"]
    )
    # the base row is the same in every seed; the random members differ
    assert first.rows[0]["x"] == other.rows[0]["x"]
    assert [r["x"] for r in first.rows[1:]] != [r["x"] for r in other.rows[1:]]


@pytest.mark.parametrize("constrained", [False, True])
def test_crashed_points_never_enter_the_final_front(
    constrained: bool, monkeypatch: pytest.MonkeyPatch
) -> None:
    _needs_pymoo()
    # a crashed point's objectives would dominate every converged point
    monkeypatch.setattr(nsga2, "FAILED_OBJECTIVE", -1.0e6)
    result = nsga2.run_nsga2(
        Zdt1Ball(constrained=constrained), FRONT_SEED, FRONT_EVALUATIONS
    )
    crashed = _crashed_ids(result.rows)
    feasible = _feasible_ids(result.rows)
    final_front = set(result.summary["final_front_eval_ids"])
    front = set(result.summary["front_eval_ids"])
    assert len(crashed) >= MIN_CRASHED
    assert result.summary["crashed_rows"] == len(crashed)
    assert feasible
    assert final_front and final_front <= feasible
    assert front and front <= feasible
    assert not crashed & (final_front | front)


def test_no_feasible_point_gives_empty_fronts_and_a_zero_curve() -> None:
    _needs_pymoo()
    result = nsga2.run_nsga2(
        Zdt1Ball(constrained=True, x1_min=2.0), 0, 80, reference=PASSED_REFERENCE
    )
    summary = result.summary
    assert summary["feasible_rows"] == 0
    assert summary["front_eval_ids"] == []
    assert summary["final_front_eval_ids"] == []
    assert summary["best_feasible"] == {"f1": None, "f2": None}
    assert summary["hv_published"] == [0.0] * 80
    assert summary["hv_passed"] == [0.0] * 80


def test_the_hypervolume_curves_and_the_front() -> None:
    _needs_pymoo()
    import moocore

    problem = Zdt1Ball(constrained=True)
    result = nsga2.run_nsga2(problem, 1, 200, reference=PASSED_REFERENCE)
    summary = result.summary
    assert summary["reference_published"] == list(ZDT1_REFERENCE)
    assert summary["reference_passed"] == list(PASSED_REFERENCE)
    assert summary["max_hv_published"] is None
    feasible = _feasible_ids(result.rows)
    points = np.array(
        [
            [r["metrics"]["f1"], r["metrics"]["f2"]]
            for r in result.rows
            if r["eval_id"] in feasible
        ]
    )
    for key, reference in (
        ("hv_published", ZDT1_REFERENCE),
        ("hv_passed", PASSED_REFERENCE),
    ):
        curve = summary[key]
        assert len(curve) == 200
        assert all(b >= a for a, b in zip(curve, curve[1:]))
        assert curve[-1] > 0.0
        assert curve[-1] == pytest.approx(
            multi_objective_hypervolume(points, reference), rel=HV_REL_TOL
        )
    # the base row (0.25, 0.25, 0.25) is feasible and lies inside the published box only
    base = result.rows[0]["metrics"]
    assert summary["hv_published"][0] == pytest.approx(
        (ZDT1_REFERENCE[0] - base["f1"]) * (ZDT1_REFERENCE[1] - base["f2"]),
        rel=HV_REL_TOL,
    )
    assert summary["hv_passed"][0] == 0.0
    # the run's front is moocore's non-dominated set of the feasible rows
    ids = sorted(feasible)
    kept = moocore.is_nondominated(points)
    assert summary["front_eval_ids"] == [i for i, k in zip(ids, kept) if k]


@pytest.mark.parametrize("published", [None, ()])
def test_a_problem_without_a_published_point_has_no_published_curve(
    published: tuple | None,
) -> None:
    _needs_pymoo()
    summary = nsga2.run_nsga2(Zdt1Ball(literature_ref_point=published), 0, 60).summary
    assert summary["reference_published"] is None
    assert summary["hv_published"] is None
    assert summary["max_hv_published"] is None
    assert summary["reference_passed"] is None
    assert summary["hv_passed"] is None


def test_a_published_point_of_the_wrong_length_is_refused() -> None:
    with pytest.raises(ValueError, match="literature_ref_point"):
        nsga2.run_nsga2(Zdt1Ball(literature_ref_point=(11.0,)), 0, 10)


def test_the_summary_counts_and_best_values() -> None:
    _needs_pymoo()
    result = nsga2.run_nsga2(Zdt1Ball(constrained=True), 2, 160)
    summary, rows = result.summary, result.rows
    feasible = [r for r in rows if r["eval_id"] in _feasible_ids(rows)]
    assert summary["crashed_rows"] == len(_crashed_ids(rows))
    assert summary["converged_rows"] == len(rows) - summary["crashed_rows"]
    assert summary["feasible_rows"] == len(feasible)
    assert summary["best_feasible"] == {
        "f1": min(r["metrics"]["f1"] for r in feasible),
        "f2": min(r["metrics"]["f2"] for r in feasible),
    }
    assert summary["optimum"] is None
    assert summary["objectives"] == ["f1", "f2"]
    assert summary["generations"] == len(summary["generation_sizes"]) == 4
    assert sum(summary["generation_sizes"]) == len(rows)
    acq = [r["acq_s"] for r in rows]
    assert summary["acq_s_mean"] == sum(acq) / len(acq)
    sizes, times = summary["generation_sizes"], summary["generation_acq_s"]
    start = 0
    for size, acq_s in zip(sizes, times, strict=True):
        for row in rows[start : start + size]:
            assert row["acq_s"] == acq_s / size
        start += size


def test_files_written_under_tmp_path(tmp_path) -> None:
    _needs_pymoo()
    folder = tmp_path / "zdt1_ball" / "nsga2" / "seed_4"
    result = nsga2.run_nsga2(Zdt1Ball(), 4, 75, folder, reference=PASSED_REFERENCE)
    assert sorted(p.name for p in folder.iterdir()) == [
        "rows.jsonl",
        "run.json",
        "summary.json",
    ]
    lines = (folder / "rows.jsonl").read_text(encoding="utf-8").splitlines()
    assert len(lines) == 75
    assert load_rows(folder) == result.rows
    assert json.loads((folder / "summary.json").read_text("utf-8")) == result.summary
    run = json.loads((folder / "run.json").read_text("utf-8"))
    assert run == result.run
    assert (run["seed"], run["pop_size"], run["n_evals"]) == (4, nsga2.POP_SIZE, 75)
    assert run["arm"] == nsga2.ARM and run["problem"] == "zdt1_ball"
    assert set(run["packages"]) == set(nsga2.PACKAGES)
    assert run["packages"]["pymoo"] == metadata.version("pymoo")
    assert run["packages"]["moocore"] == metadata.version("moocore")
    assert run["reference_passed"] == list(PASSED_REFERENCE)
    assert run["operators"]["crossover"] == {
        "name": "SBX",
        "eta": nsga2.SBX_ETA,
        "prob": nsga2.SBX_PROB,
    }
    # the curves recomputed from the stored rows, as point 13's reports do
    stored = load_rows(folder)
    for key, reference in (
        ("hv_passed", PASSED_REFERENCE),
        ("hv_published", ZDT1_REFERENCE),
    ):
        curve = nsga2.hypervolume_after_each(stored, ["f1", "f2"], reference)
        assert curve == result.summary[key]


def test_a_curve_from_rows_of_another_origin_is_refused() -> None:
    row = {"origin": "densify", "gate": {"status": "failed"}, "metrics": None}
    with pytest.raises(ValueError, match="only 'nsga2' rows"):
        nsga2.hypervolume_after_each([row], ["f1", "f2"], PASSED_REFERENCE)
    with pytest.raises(ValueError):
        nsga2.hypervolume_after_each([], ["f1", "f2"], (1.0,))
    with pytest.raises(ValueError, match="needs a reference"):
        nsga2.hypervolume_after_each([], ["f1", "f2"], None)


def test_a_run_of_200_evaluations_is_quick() -> None:
    _needs_pymoo()
    started = time.perf_counter()
    result = nsga2.run_nsga2(
        Zdt1Ball(constrained=True), 11, TIMED_EVALUATIONS, reference=PASSED_REFERENCE
    )
    assert time.perf_counter() - started < TIME_LIMIT_S
    assert len(result.rows) == TIMED_EVALUATIONS


def test_branin_currin_of_the_multi_objective_problems() -> None:
    _needs_pymoo()
    from sketch2sim.optim.engine.harness.problems import all_problems

    problem = all_problems()["branin_currin"]
    result = nsga2.run_nsga2(problem, 0, BRANIN_CURRIN_EVALUATIONS)
    summary = result.summary
    crashed = _crashed_ids(result.rows)
    assert len(result.rows) == BRANIN_CURRIN_EVALUATIONS
    assert result.rows[0]["x"] == problem.spec().held
    assert crashed and summary["crashed_rows"] == len(crashed)
    assert summary["reference_published"] == list(problem.literature_ref_point)
    assert summary["max_hv_published"] == problem.literature_max_hv
    curve = summary["hv_published"]
    assert all(b >= a for a, b in zip(curve, curve[1:]))
    assert 0.0 < curve[-1] < problem.literature_max_hv
    assert summary["final_front_eval_ids"]
    assert not crashed & set(summary["final_front_eval_ids"])
    assert not crashed & set(summary["front_eval_ids"])


def test_the_command_line(tmp_path, monkeypatch: pytest.MonkeyPatch, capsys) -> None:
    _needs_pymoo()
    from sketch2sim.optim.engine.harness import problems

    monkeypatch.setattr(problems, "all_problems", lambda: {"zdt1_ball": Zdt1Ball()})
    folder = tmp_path / "cli"
    argv = ["zdt1_ball", "--seed", "2", "--n-evals", "60", "--out", str(folder)]
    assert nsga2.main([*argv, "--reference", "1.1", "1.1"]) == 0
    shown = json.loads(capsys.readouterr().out)
    assert shown["rows"] == 60 and shown["problem"] == "zdt1_ball"
    assert "hv_passed" not in shown
    assert len(load_rows(folder)) == 60
    summary = json.loads((folder / "summary.json").read_text("utf-8"))
    assert summary["reference_passed"] == list(PASSED_REFERENCE)
