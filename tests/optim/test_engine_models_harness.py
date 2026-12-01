"""Tests of E3's models and acquisition and of the M2 harness by points 1 (imports), 14
(problems, stand-in, runner), 13 (pooled point, curves) and 11 (models, acquisition) of
orch_decisions_m_optimizer.md. Torch tests skip in their fixture; files go in tmp_path.
"""

from __future__ import annotations

import ast
import copy
import importlib.util
import json
import math
import re
import subprocess
import sys
from pathlib import Path
from types import SimpleNamespace

import numpy as np
import pytest
from pydantic import ValidationError

import sketch2sim.optim.engine as engine_package
from sketch2sim.optim.engine.config import OptimizerConfig
from sketch2sim.optim.engine.feasibility import is_feasible, total_violation
from sketch2sim.optim.engine.harness import problems as hp
from sketch2sim.optim.engine.harness import results, runner
from sketch2sim.optim.engine.harness.__main__ import main
from sketch2sim.optim.engine.harness.standin import CRASH_LABEL, StandInEvaluator
from sketch2sim.optim.engine.problems import BRANIN, HARTMANN6
from sketch2sim.optim.engine.space import ObjectiveSpec
from sketch2sim.optim.evaluator import BudgetSpent, EvaluatorError, Request

PROBLEMS = hp.HARNESS_PROBLEMS
SHARE = {"c20": 0.2, "c50": 0.5, "2pct": 0.2, "0pct": 0.2}
Z = {"branin": (math.pi, 2.275), "hartmann6": HARTMANN6.minimizers[0]}
HEAVY = ("torch", "botorch", "gpytorch", "linear_operator", "scipy", "SALib", "moocore")
FILES = {"rows.jsonl", "summary.json", "run.json", "search.json", "screening.json"}


def _x(problem, u) -> dict[str, float]:
    """A request's x at unit coordinates u."""
    values = problem.base.from_unit(np.asarray(u, dtype=float))
    return {f"x{i + 1}": float(v) for i, v in enumerate(values)}


def _base(s: StandInEvaluator) -> dict:
    return s.evaluate(Request(x=s.spec.held, origin="base")).row


def _row(eval_id, origin, f=None, slack=None, ok=True, **extra) -> dict:
    """A row in E1's shape: converged with objective f and slack g, or failed."""
    maps = {"slacks": {"g": slack}, "scaled_slacks": {"g": slack}} if ok else {}
    gate = {"status": "ok" if ok else "failed", **maps}
    row = {"eval_id": eval_id, "base_case_id": "harness", "origin": origin, "x": {}}
    return {**row, "gate": gate, "metrics": {"f": f} if ok else None, **extra}


def _read(folder: Path, name: str):
    return json.loads((folder / name).read_text(encoding="utf-8"))


def _toolchain() -> None:  # a run's run.json names these packages' versions
    names = ("scipy", "torch", "botorch", "gpytorch", "SALib")
    if missing := [n for n in names if importlib.util.find_spec(n) is None]:
        pytest.skip(f"run.json names the versions of {missing}")


def _module_level_imports(path: Path) -> set[str]:
    names = set()
    for node in ast.parse(path.read_text(encoding="utf-8")).body:
        if isinstance(node, ast.Import):
            names |= {alias.name.split(".")[0] for alias in node.names}
        elif isinstance(node, ast.ImportFrom) and node.level == 0 and node.module:
            names.add(node.module.split(".")[0])
    return names & set(HEAVY)


def test_only_models_and_acquisition_import_torch_and_the_harness_needs_none() -> None:
    root = Path(engine_package.__file__).parent
    found = {p.relative_to(root).as_posix(): p for p in root.rglob("*.py")}
    found = {k: _module_level_imports(p) for k, p in found.items()}
    assert {k for k, v in found.items() if v} == {"models.py", "acquisition.py"}
    torch_like = {"torch", "botorch", "gpytorch"}
    assert found["models.py"] | found["acquisition.py"] <= torch_like
    code = (
        "import sys\nimport sketch2sim.optim.engine.harness.__main__\n"
        "import sketch2sim.optim.engine.harness.results\n"
        f"print(sorted(m for m in {HEAVY!r} if m in sys.modules))"
    )
    done = subprocess.run([sys.executable, "-c", code], capture_output=True, text=True)
    assert done.returncode == 0 and done.stdout.strip() == "[]", done.stderr


def test_the_problems_their_radii_optima_and_spec() -> None:
    assert set(PROBLEMS) == {f"{f}_{c}" for f in ("branin", "hartmann6") for c in SHARE}
    assert set(PROBLEMS) <= set(hp.all_problems())
    for name, p in PROBLEMS.items():
        family, case = name.split("_")
        assert p.name == name and p.dim == {"branin": 2, "hartmann6": 6}[family]
        assert p.crash_radius == hp.CRASH_RADIUS[(family, SHARE[case])]
        optimum = 5 / (4 * math.pi) if family == "branin" else -3.32237
        optimum = math.nan if case == "0pct" else optimum  # a 0 % case has none
        assert p.optimum == pytest.approx(optimum, abs=1e-12, nan_ok=True)
    spec = PROBLEMS["branin_c20"].spec()
    assert spec.held == {"x1": -1.25, "x2": 3.75} and spec.not_searched == ()
    assert [(c.lower, c.upper) for c in spec.candidates] == [(-5, 10), (0, 15)]
    assert spec.objectives == (ObjectiveSpec("f", "min"),) and spec.gp_slacks == ("g",)
    assert set(PROBLEMS["hartmann6_2pct"].spec().held.values()) == {0.25}
    for minimizer in BRANIN.minimizers:  # the disc removes two of the three minima
        o = PROBLEMS["branin_c20"].evaluate(np.asarray(minimizer))
        assert (not o.crashed and o.slack >= 0) == (minimizer == Z["branin"])
    assert np.linalg.norm(Z["hartmann6"]) == pytest.approx(0.9463, abs=1e-4)


@pytest.mark.parametrize("name", sorted(PROBLEMS))
def test_shares_by_monte_carlo_the_minimizer_u0_and_the_base_point(name: str) -> None:
    p, (family, case) = PROBLEMS[name], name.split("_")
    u = np.random.default_rng(20261128).random((20_000, p.dim))
    crashed = np.array([p.crashes(point) for point in u])
    ball = np.linalg.norm(u - 0.5, axis=1) <= p.crash_radius
    assert np.array_equal(crashed, ~ball) and abs(crashed.mean() - SHARE[case]) <= 0.02
    x = p.base.from_unit(u[: 20_000 if case == "2pct" else 4_000])
    outcomes = [p.evaluate(point) for point in x]
    assert [o.crashed for o in outcomes] == list(crashed[: len(x)])
    feasible = np.array([not o.crashed and o.slack >= 0 for o in outcomes])
    if case == "2pct":
        assert abs(feasible.mean() - 0.02) <= 0.01
    if case == "0pct":  # never feasible: the least violation is 0.1 (at u0)
        assert not feasible.any()
        assert max(o.slack for o in outcomes if not o.crashed) <= -0.1
    if name == "branin_c20":  # the 20 % region lies wholly outside the disc
        disc = (x[:, 0] - 2.5) ** 2 + (x[:, 1] - 7.5) ** 2
        assert np.all(disc[crashed[: len(x)]] > 50)
    for o in outcomes[:500]:  # a crash carries no objective and no slack
        if o.crashed:
            assert (o.objective, o.slack, o.scaled_slack) == (None, None, None)
        else:
            assert o.scaled_slack == pytest.approx(o.slack / p.slack_scale)
    at_z = p.evaluate(np.asarray(Z[family]))  # the constrained minimizer
    assert not at_z.crashed and (at_z.slack >= 0) == (case != "0pct")
    if case != "0pct":
        assert at_z.objective == pytest.approx(p.optimum, abs=1e-5)
    else:  # u0 = 0.6 does not crash and holds the least violation, 0.1
        at_u0 = p.evaluate(p.base.from_unit(np.full(p.dim, 0.6)))
        assert not at_u0.crashed and at_u0.scaled_slack == pytest.approx(-0.1)
    base = p.evaluate(p.base.from_unit(np.full(p.dim, hp.BASE_U)))
    assert not base.crashed and (base.slack >= 0) == (case in ("c20", "c50"))


def test_all_problems_adds_modules_that_exist_and_skips_absent(monkeypatch) -> None:
    extra = SimpleNamespace(PROBLEMS={"extra": object()})

    def find(name, missing=None):
        if name.endswith(".multiobjective") and missing is None:
            return extra
        raise ModuleNotFoundError(name, name=missing or name)

    monkeypatch.setattr(importlib, "import_module", find)
    assert hp.all_problems() == {**PROBLEMS, **extra.PROBLEMS}
    monkeypatch.setattr(importlib, "import_module", lambda n: find(n, "not_installed"))
    with pytest.raises(ModuleNotFoundError):  # a module that misses a dependency
        hp.all_problems()


def test_the_standin_refuses_what_e1_refuses_and_writes_nothing() -> None:
    s = StandInEvaluator(PROBLEMS["branin_c20"], solve_budget=10)
    p, held = s.problem, s.spec.held
    with pytest.raises(EvaluatorError, match="base row"):
        s.evaluate(Request(x=_x(p, (0.5, 0.5)), origin="init"))
    with pytest.raises(EvaluatorError, match="initial"):
        s.evaluate(Request(x=_x(p, (0.5, 0.5)), origin="base"))
    assert s.rows == [] and s.solves == 0
    _base(s)
    made = [((0, 0), "init"), ((0.5, 0.5), "densify"), ((0.4, 0.4), "screening")]
    for u, origin in made:
        s.evaluate(Request(x=_x(p, u), origin=origin))  # rows 2 (crashed), 3 and 4
    s.evaluate(Request(x=held, origin="eps_pair", verifies=1))  # row 5
    before, solves, x = copy.deepcopy(s.rows), s.solves, [r["x"] for r in s.rows]
    refused = [
        ({"x1": held["x1"]}, "init", None, "exactly"),
        ({**held, "x3": 0.0}, "init", None, "exactly"),
        ({**held, "x1": 10.000001}, "densify", None, "bounds"),
        ({**held, "x2": -1e-9}, "init", None, "bounds"),
        (x[1], "eps_pair", 2, "failed"),
        (x[1], "verify", 2, "failed"),
        (x[2], "eps_pair", 3, "origin"),  # a densify row is no eps_pair subject,
        (x[3], "drift_check", 4, "origin"),  # nor a screening row a drift check's
        (held, "verify", 5, "stored search"),  # a check row is never checked
        (held, "verify", 99, "stored search"),
        (x[2], "verify", 1, "x of the row"),
    ]
    for x, origin, verifies, words in refused:
        with pytest.raises(EvaluatorError, match=words):
            s.evaluate(Request(x=x, origin=origin, verifies=verifies))
    assert s.rows == before and s.solves == solves


def test_the_lookup_serves_a_solved_x_and_a_solved_check() -> None:
    s = StandInEvaluator(PROBLEMS["branin_c20"], solve_budget=10)
    assert _base(s)["eval_id"] == 1
    x = _x(s.problem, (0.4, 0.6))
    first = s.evaluate(Request(x=x, origin="init"))
    again = s.evaluate(Request(x=dict(x), origin="densify", acq_s=0.5))
    assert not first.served and again.served and again.row == first.row
    assert (s.solves, len(s.rows)) == (2, 2)
    assert s.evaluate(Request(x=s.spec.held, origin="densify")).row["eval_id"] == 1
    assert s.evaluate(Request(x=s.spec.held, origin="base")).served
    again.row["gate"]["status"] = "failed"  # a served row is a copy
    assert s.rows[1]["gate"]["status"] == "ok"
    for origin, subject in [("eps_pair", 1), ("drift_check", 1), ("verify", 2)]:
        checked = s.rows[subject - 1]
        request = Request(x=checked["x"], origin=origin, verifies=subject)
        made = s.evaluate(request).row  # it solves to the values of its subject
        assert (made["origin"], made["verifies"]) == (origin, subject)
        assert (made["gate"], made["metrics"]) == (checked["gate"], checked["metrics"])
        assert s.evaluate(request).served
    assert [r["eval_id"] for r in s.rows] == [1, 2, 3, 4, 5] and s.solves == 5
    assert s.rows[3]["warm_start_noise"] is False
    assert "warm_start_noise" not in s.rows[2]


def test_budget_spent_at_solve_budget_search_rows_check_rows_not_counted() -> None:
    s = StandInEvaluator(PROBLEMS["branin_c20"], solve_budget=3)
    a, new = _x(s.problem, (0.4, 0.4)), _x(s.problem, (0.6, 0.6))
    _base(s)
    s.evaluate(Request(x=a, origin="init"))
    s.evaluate(Request(x=_x(s.problem, (0.6, 0.4)), origin="init"))
    with pytest.raises(BudgetSpent) as caught:
        s.evaluate(Request(x=new, origin="densify"))
    assert not isinstance(caught.value, EvaluatorError)  # a stop, not an error exit
    assert s.evaluate(Request(x=a, origin="densify")).served
    assert not s.evaluate(Request(x=a, origin="eps_pair", verifies=2)).served
    with pytest.raises(BudgetSpent):
        s.evaluate(Request(x=new, origin="densify"))
    assert [r["origin"] for r in s.rows] == ["base", "init", "init", "eps_pair"]
    with pytest.raises(BudgetSpent):
        _base(StandInEvaluator(PROBLEMS["branin_c20"], solve_budget=0))


def test_a_crash_is_a_stage_1_failure_with_null_maps() -> None:
    s = StandInEvaluator(PROBLEMS["hartmann6_c50"], solve_budget=5)
    base = _base(s)
    crash = s.evaluate(Request(x=_x(s.problem, [0] * 6), origin="init", acq_s=0.1)).row
    nulls = dict.fromkeys(("slacks", "scaled_slacks", "slack_errors"))
    assert crash["gate"] == {"status": "failed", "failure_label": CRASH_LABEL, **nulls}
    assert CRASH_LABEL == "column_unconverged" and crash["metrics"] is None
    assert total_violation(crash) is None and not is_feasible(crash)
    assert (crash["acq_s"], crash["n_solves"]) == (0.1, 1)
    o = s.problem.evaluate(np.full(6, 0.25))
    maps = {"slacks": {"g": o.slack}, "scaled_slacks": {"g": o.scaled_slack}}
    ok = {"status": "ok", "failure_label": None, "slack_errors": {}}
    assert base["gate"] == {**ok, **maps} and base["metrics"] == {"f": o.objective}
    keys = {"eval_id", "run_id", "base_case_id", "origin", "x", "gate", "n_solves"}
    assert set(base) == keys | {"acq_s", "metrics"} and is_feasible(base)


def test_pooled_reference_over_the_base_and_init_rows_of_every_run() -> None:
    a = [_row(1, "base", 5.0, 1.0), _row(2, "init", 3.0, 0.5), _row(3, "init", 9, -1)]
    a += [_row(4, "init", ok=False), _row(5, "eps_pair", 50.0, 1.0, verifies=1)]
    a += [_row(6, "densify", 100.0, 1.0), _row(7, "screening", 70.0, 1.0)]
    b = [_row(1, "base", 5.0, 1.0), _row(2, "init", 1.0, 0.2)]
    b += [_row(3, "drift_check", 80.0, 1.0, verifies=1)]
    pooled = results.pooled_reference
    # fewer than 10 feasible: the converged rows, 9 + 0.1 x (9 - 1)
    assert pooled([a, b], "f") == pytest.approx(9.8) == pooled(iter([a, b]), "f")
    assert pooled([a], "f") == pytest.approx(9.6) and pooled([a], "opex") is None
    negative = [_row(1, "base", -5.0, 1.0), _row(2, "init", -2.0, 1.0)]
    assert pooled([negative], "f") == pytest.approx(-1.7)  # an additive margin
    for nothing in ([], [[]], [[_row(1, "base", ok=False), _row(2, "densify", 1, 1)]]):
        assert pooled(nothing, "f") is None
    # 10 feasible in the runs together (in neither alone): the feasible rows, 1 to 10
    c = [_row(1, "base", 1.0, 1.0)] + [_row(i, "init", i, 0.0) for i in range(2, 7)]
    d = [_row(1, "base", 7.0, 1.0)] + [_row(i, "init", i + 6, 1.0) for i in range(2, 5)]
    d += [_row(5, "init", 40.0, -0.5)]
    assert pooled([c, d], "f") == pytest.approx(10.9)
    assert pooled([d], "f") == pytest.approx(43.3)  # 4 feasible: the converged rows


def test_hypervolume_curve_one_value_per_search_row(tmp_path) -> None:
    rows = [_row(1, "base", 5.0, 1.0), _row(2, "init", 2.0, -0.1)]
    rows += [_row(3, "eps_pair", 0.0, 1.0, verifies=1), _row(4, "init", ok=False)]
    rows += [_row(5, "screening", 4.5, 0.0), _row(6, "densify", 4.0, 0.3)]
    rows += [
        _row(7, "drift_check", -9.0, 1.0, verifies=6),
        _row(8, "densify", 6.0, 1.0),
    ]
    curve = results.hypervolume_curve
    assert curve(rows, "f", 10.0) == [5.0, 5.0, 5.0, 5.5, 6.0, 6.0]
    assert curve(rows, "f", 3.0) == [0.0] * 6 and curve(rows[1:2], "f", 10.0) == [0.0]
    assert curve([], "f", 1.0) == []
    text = "".join(json.dumps(r) + "\n" for r in rows) + "\n"
    (tmp_path / "rows.jsonl").write_text(text, encoding="utf-8")
    assert results.load_rows(tmp_path) == rows  # the curves are computed from the file


def test_archived_bayes_rows_still_count_in_a_harness_report() -> None:
    rows = [_row(1, "base", 5.0, 1.0), _row(2, "bayes", 3.0, 1.0)]
    rows[1]["acq_s"] = 0.25
    assert results.hypervolume_curve(rows, "f", 10.0) == [5.0, 7.0]
    report = runner.summarize(PROBLEMS["branin_c20"], rows, "solve_budget", 0, 0.0)
    assert report["search_rows"] == 2 and report["acq_s"] == [0.25]
    assert rows[1]["origin"] == "bayes"


def test_multi_objective_hypervolume_hand_computed() -> None:
    pytest.importorskip("moocore")
    hv, points = results.multi_objective_hypervolume, np.array([[1, 3], [2, 2], [3, 1]])
    assert hv(points, (4, 4)) == pytest.approx(6.0)
    extra = np.array([[3, 3], [2, 2], [5, 0], [4, 1]])  # dominated, repeated, outside
    assert hv(np.vstack([points, extra]), (4, 4)) == pytest.approx(6.0)
    assert hv(points, (1, 1)) == 0.0 and hv(np.empty((0, 2)), (4, 4)) == 0.0
    assert hv(np.ones((1, 3)), [2, 3, 4]) == pytest.approx(6.0)
    for bad, ref in [(points[0], (4, 4)), (points, (4, 4, 4)), (points, [[4, 4]])]:
        with pytest.raises(ValueError):
            hv(bad, ref)


def test_summarize_stand_in_rows_with_the_workbook_settings() -> None:
    settings = runner.harness_settings(6, 25, 3).__dict__  # no setting for phase 0
    assert settings == {
        "solve_budget": 150,
        "morris_r": 10,
        "sobol_factor": 2,
        "hv_plateau_pct": 1.0,
        "hv_window": 30,
        "seed": 3,
        "backbone_evals_per_run": 30,
        "augmentation_delta": 0.001,
        "cap_fraction_capex": 0.5,
        "cobyqa_radius_init": 0.1,
        "cobyqa_radius_final": 0.001,
    }
    p = PROBLEMS["branin_c20"]
    s = StandInEvaluator(p, solve_budget=10)
    f0 = _base(s)["metrics"]["f"]
    s.evaluate(Request(x=_x(p, (0, 0)), origin="init", acq_s=9.0))  # crashed
    s.evaluate(Request(x=_x(p, (0.99, 0.5)), origin="init"))  # converged, infeasible
    s.evaluate(Request(x={"x1": math.pi, "x2": 2.275}, origin="densify", acq_s=0.25))
    s.evaluate(Request(x=s.spec.held, origin="eps_pair", verifies=1))
    s.evaluate(Request(x=_x(p, (0.5, 0.5)), origin="densify", acq_s=0.75))
    best = float(p.base((math.pi, 2.275)))
    expected = {"problem": p.name, "search_rows": 5, "check_rows": 1, "crashed_rows": 1}
    expected |= {"feasible_rows": 3, "best_feasible": best, "optimum": p.optimum}
    expected |= {"gap": best - p.optimum, "least_violation": 0.0, "collapses": 2}
    expected |= {"within_tolerance": best - p.optimum <= runner.BRANIN_TOLERANCE}
    expected |= {"best_so_far": [f0, f0, f0, best, best], "stop_rule": "plateau"}
    expected |= {"acq_s_mean": 0.5, "acq_s_max": 0.75, "acq_s": [0.25, 0.75]}
    assert runner.summarize(p, s.rows, "plateau", 2, 1.5) == {**expected, "wall_s": 1.5}
    z = PROBLEMS["branin_0pct"]
    s = StandInEvaluator(z, solve_budget=4)
    _base(s)
    s.evaluate(Request(x=_x(z, (0.6, 0.6)), origin="init"))
    zero = runner.summarize(z, s.rows, "solve_budget", 0, 0.0)
    nones = ("best_feasible", "optimum", "gap", "acq_s_mean", "acq_s_max")
    assert [zero[k] for k in nones] == [None] * 5 and zero["best_so_far"] == [None] * 2
    assert zero["least_violation"] == pytest.approx(0.1)
    json.dumps(zero, allow_nan=False)  # the run writes it with allow_nan=False


def test_noisy_williams_otto_reports_observed_signed_gaps() -> None:
    from sketch2sim.optim.engine.harness.williams_otto import (
        WILLIAMS_OTTO,
        WILLIAMS_OTTO_NOISY,
    )

    problem = WILLIAMS_OTTO_NOISY
    port = StandInEvaluator(problem, solve_budget=3)
    _base(port)

    def report():
        summary = runner.summarize(problem, port.rows, None, 0, 0.0)
        assert summary["gap_reference"] == "noiseless constrained Williams-Otto optimum"
        assert summary["within_tolerance"] is None
        assert "pass mark" in summary["owner_input"]
        return summary

    empty = runner.summarize(problem, [], None, 0, 0.0)
    assert empty["gap"] is None and empty["gap_note"] is None
    positive = port.evaluate(Request(x={"x1": 4.5, "x2": 81.0}, origin="init")).row
    result = report()
    assert result["best_feasible"] == positive["metrics"]["f"]
    assert result["gap"] == pytest.approx(1.28488553)
    assert result["gap_note"] is None

    point = (4.387, 80.5)
    row = port.evaluate(Request(x={"x1": point[0], "x2": point[1]}, origin="init")).row
    noiseless = WILLIAMS_OTTO.evaluate(np.asarray(point))
    assert min(noiseless.slacks.values()) < 0 <= min(row["gate"]["slacks"].values())
    assert noiseless.objectives["f"] == row["metrics"]["f"]
    result = report()
    assert result["best_feasible"] == row["metrics"]["f"]
    assert result["gap"] == pytest.approx(-0.08662151)
    assert "constraint noise" in result["gap_note"]


def test_short_noisy_williams_otto_run_seals_its_reference(tmp_path) -> None:
    out = tmp_path / "noisy"
    summary = runner.run_single_objective("williams_otto_noisy", 0, 1, out)
    saved = _read(out, "summary.json")
    assert (
        summary
        == saved
        == runner.run_single_objective("williams_otto_noisy", 0, 1, out)
    )
    assert saved["search_rows"] == 2
    assert saved["gap_reference"] == "noiseless constrained Williams-Otto optimum"
    assert saved["within_tolerance"] is None
    if saved["best_feasible"] is None:
        assert saved["gap"] is None
    else:
        assert saved["gap"] == saved["best_feasible"] - saved["optimum"]


def test_pid_report_records_the_benchmark_box_and_its_declared_start() -> None:
    from sketch2sim.optim.engine.harness.cstr_pid import CSTR_PID, REPOSITORY_START

    spec = CSTR_PID.spec()
    assert len(spec.candidates) == 32
    assert {(c.lower, c.upper, c.initial) for c in spec.candidates} == {(-7, 7, 0)}
    assert any(abs(value) > 7 for value in REPOSITORY_START)
    summary = runner.summarize(CSTR_PID, [], None, 0, 0.0)
    assert "outside" in summary["bounds_note"] and "centre" in summary["bounds_note"]
    assert summary["optimum"] is summary["gap"] is summary["within_tolerance"] is None
    assert "pass mark" in summary["owner_input"]


def test_one_run_writes_its_files(tmp_path) -> None:
    _toolchain()
    out = tmp_path / "branin_c20" / runner.ARM / "seed_0"
    summary = runner.run_single_objective("branin_c20", 0, 3, out)
    assert {f.name for f in out.iterdir()} == FILES | {"optimizer_config.json"}
    p, rows = PROBLEMS["branin_c20"], results.load_rows(out)
    assert _read(out, "summary.json") == summary
    assert {
        k: v for k, v in summary.items() if k not in {"input_sha256", "source_run_id"}
    } == (runner.summarize(p, rows, "solve_budget", 0, summary["wall_s"]))
    # 3 x d = 6 search rows: the base row and 5 of the 2 (d + 1) Sobol points
    assert [r["origin"] for r in rows] == ["base"] + ["init"] * 5
    assert rows[0]["x"] == p.spec().held and rows[-1]["eval_id"] == 6
    run = _read(out, "run.json")
    names = [run[k] for k in ("problem", "arm", "seed", "budget_per_variable")]
    assert names == ["branin_c20", "qlognei", 0, 3] and run["events"] == []
    assert run["settings"] == {
        "solve_budget": 6,
        "morris_r": 10,
        "sobol_factor": 2,
        "hv_plateau_pct": 1.0,
        "hv_window": 30,
        "seed": 0,
    }
    assert set(run["packages"]) == {"numpy", *HEAVY} - {"moocore"}
    digests = run["engine_sha256"]  # every module of the engine, by its sha256
    assert re.fullmatch(r"[0-9a-f]{64}", digests["harness/runner.py"])
    search = _read(out, "search.json")
    assert (search["seed"], search["stop_rule"]) == (0, "solve_budget")
    assert search["e4"]["active_variables"] == ["x1", "x2"]
    assert "reference_point" not in search  # the budget ended phase 1
    config = _read(out, "optimizer_config.json")  # the empty phase 0 is no field of it
    assert set(config) == set(OptimizerConfig.model_fields)
    assert config["phases"][2]["acquisition"] == "qLogNEI"
    assert config["objectives"] == ["f"]
    assert config["from_workbook"] == list(run["settings"])
    with pytest.raises(ValidationError):
        OptimizerConfig.model_validate(config)
    assert [ph["name"] for ph in config["phases"]] == ["screening", "init", "bayes"]
    assert (config["phases"][0]["morris_r"], config["phases"][1]["points"]) == (10, 6)
    sc = _read(out, "screening.json")
    assert (sc["phase_0"], sc["kept"]) == ("empty (harness)", ["x1", "x2"])


def test_a_run_into_a_used_folder_is_refused(tmp_path) -> None:
    # an earlier run of this seed left its frozen point: the new run refuses the folder
    # instead of inheriting it (session M's fix; the arm's folder names its budget)
    old = {"values": {"f": 99.0}, "rule": "converged", "n_rows": 7}
    (tmp_path / "search.json").write_text(json.dumps({"reference_point": old}), "utf-8")
    before = sorted(p.name for p in tmp_path.iterdir())
    with pytest.raises(FileExistsError, match="already holds a run"):
        runner.run_single_objective("branin_c20", 0, 3, tmp_path)
    assert sorted(p.name for p in tmp_path.iterdir()) == before
    assert _read(tmp_path, "search.json") == {"reference_point": old}
    assert (
        runner.arm_folder(25) == "qlognei_b25"
        and runner.arm_folder(10) == "qlognei_b10"
    )


def test_the_single_command_refuses_a_multi_objective_problem(tmp_path) -> None:
    every = hp.all_problems().items()
    if not (many := [n for n, p in every if len(p.spec().objectives) > 1]):
        pytest.skip("no multi-objective harness problem exists")
    with pytest.raises(SystemExit):  # argparse: single-objective problems only
        main(["single", many[0], "--seed", "0", "--out", str(tmp_path / "run")])


@pytest.fixture(scope="module")
def fitted():
    """fit_models on 12 points in 3-D; a third failed (nan); one output on one row."""
    torch = pytest.importorskip("torch")
    pytest.importorskip("botorch")
    pytest.importorskip("gpytorch")
    from sketch2sim.optim.engine import acquisition, models

    x = np.random.default_rng(20261128).random((12, 3))
    labels = np.array([1, 1, 0] * 4, dtype=float)
    ok = labels == 1
    objective = np.where(ok, -np.sum((x - 0.3) ** 2, axis=1), np.nan)
    slacks = {"g": np.where(ok, 0.6 - x[:, 0], np.nan), "h": np.r_[1.0, [np.nan] * 11]}
    threads = torch.get_num_threads()
    torch.set_num_threads(1)  # faster for models this small, and the CPU is shared
    try:
        m = models.fit_models(x, labels, objective, slacks, seed=7)
        t = SimpleNamespace(torch=torch, models=models, acq=acquisition, m=m)
        t.x, t.ok, t.objective, t.X = x, ok, objective, torch.as_tensor(x)
        yield t
    finally:
        torch.set_num_threads(threads)


def test_fit_models_gives_the_three_models_lengthscales_and_log_p(fitted) -> None:
    from botorch.models import SingleTaskGP
    from botorch.models.transforms.outcome import Standardize
    from gpytorch.kernels import RBFKernel, ScaleKernel

    t, m = fitted, fitted.m
    assert isinstance(m.objective, SingleTaskGP) and list(m.slacks) == ["g"]
    assert m.left_out == {"h": f"fewer than {t.models.MIN_GP_ROWS} rows carry it"}
    for gp in (m.objective, m.slacks["g"]):  # BoTorch's defaults, on the rows with it
        assert isinstance(gp.outcome_transform, Standardize)
        assert isinstance(gp.covar_module, RBFKernel)
        assert gp.train_inputs[0].dtype == t.torch.double
        assert np.array_equal(gp.train_inputs[0].detach().numpy(), t.x[t.ok])
    y = m.objective.outcome_transform.untransform(m.objective.train_targets[:, None])[0]
    assert np.allclose(y.detach().numpy().ravel(), t.objective[t.ok])
    assert isinstance(m.classifier, t.models.FeasibilityClassifier)
    assert isinstance(m.classifier.covar_module, ScaleKernel)
    inducing = m.classifier.variational_strategy.inducing_points  # every row, fixed
    assert np.array_equal(inducing.detach().numpy(), t.x) and not inducing.requires_grad
    assert np.array_equal(m.baseline_x, t.x[t.ok])
    lengthscales, gp = t.models.lengthscales, m.objective
    every = lengthscales(gp, [0, 1, 2])
    assert every.shape == (3,) and np.all(np.isfinite(every)) and np.all(every > 0)
    assert np.array_equal(every, gp.covar_module.lengthscale.detach().numpy().ravel())
    assert np.array_equal(lengthscales(gp, [2, 0]), every[[2, 0]])
    assert lengthscales(m.slacks["g"], [1]).shape == (1,)
    assert lengthscales(gp, []).shape == (0,)
    kernel = ScaleKernel(RBFKernel(ard_num_dims=3))  # walked down to the base kernel
    scaled = SingleTaskGP(t.X, t.X[:, :1], covar_module=kernel)
    assert np.allclose(lengthscales(scaled, [0, 1, 2]), math.log(2.0))
    # log P(feasible | x): finite and below 0, even far from the data
    torch, clf, log_p = t.torch, m.classifier, t.models.log_p_feasible
    near, far = log_p(clf, fitted.X), log_p(clf, torch.full((2, 3), 1e3).double())
    for value in (near, far):
        assert torch.isfinite(value).all() and (value < 0).all()
    assert near.shape == (12,)
    assert log_p(clf, torch.zeros(5, 1, 3).double()).shape == (5, 1)
    tiny = fitted.models.FeasibilityClassifier(fitted.X).double().eval()
    with torch.no_grad():  # a latent mean of -1e3: P underflows to 0, log P does not
        tiny.mean_module.constant = torch.tensor(-1e3).double()
    value = log_p(tiny, fitted.X[:2])
    assert torch.isfinite(value).all() and (value < -1e4).all()


def test_the_acquisition_is_qlognei_plus_log_p_with_qlognei_defaults(fitted) -> None:
    from botorch.acquisition.logei import qLogNoisyExpectedImprovement
    from botorch.models import ModelListGP

    torch, m, acq_mod = fitted.torch, fitted.m, fitted.acq
    assert (acq_mod.NUM_RESTARTS, acq_mod.RAW_SAMPLES) == (10, 512)
    acq = acq_mod.LogNEIWithFeasibility(m)
    assert isinstance(acq.model, ModelListGP)
    assert list(acq.model.models) == [m.objective, m.slacks["g"]]
    q = acq.qlognei
    assert isinstance(q, qLogNoisyExpectedImprovement) and len(q._constraints) == 1
    assert (q.tau_max, q.tau_relu, q._eta) == (1e-2, 1e-6, 1e-3)
    assert q.prune_baseline is True and q._fat is True
    assert len(q.X_baseline) <= fitted.ok.sum()
    X = torch.as_tensor(np.random.default_rng(1).random((6, 1, 3)))
    expected = q(X) + fitted.models.log_p_feasible(m.classifier, X).sum(dim=-1)
    assert torch.allclose(acq(X), expected)
    samples = torch.tensor([[0.3, 0.2, -0.5]], dtype=torch.double)
    assert acq_mod._objective(samples).item() == 0.3  # output 0 is the objective
    # a constraint is -slack: met (<= 0, BoTorch's convention) where the slack is >= 0
    assert [acq_mod._constraint(j)(samples).item() for j in (1, 2)] == [-0.2, 0.5]


def test_propose_inside_the_box_with_fixed_dims_exactly_at_their_values(fitted) -> None:
    torch, acq_mod = fitted.torch, fitted.acq
    lower, upper = np.array([0.1, 0.1, 0.2]), np.array([0.6, 0.6, 0.9])
    u, value = acq_mod.propose(fitted.m, lower, upper, {1: 0.35}, seed=11)
    assert u.shape == (3,) and np.all(lower <= u) and np.all(u <= upper)
    assert u[1] == 0.35 and math.isfinite(value)
    again = acq_mod.propose(fitted.m, lower, upper, {1: 0.35}, seed=11)
    assert np.array_equal(again[0], u) and again[1] == value  # one seed, one proposal
    torch.manual_seed(11)  # the value is the acquisition at the candidate
    at_u = acq_mod.LogNEIWithFeasibility(fitted.m)(torch.as_tensor(u).reshape(1, 1, 3))
    assert at_u.item() == pytest.approx(value, rel=1e-6)
    boxes = [([0.5, 0, 0], [0.4, 1, 1]), ([0, 0], [1] * 3), ([[0] * 3], [[1] * 3])]
    for lo, up in boxes:  # lower above upper, two lengths, not vectors
        with pytest.raises(ValueError, match="lower and upper"):
            acq_mod.propose(fitted.m, np.array(lo, float), np.array(up, float), {}, 0)


def test_with_no_objective_model_the_classifier_term_alone_proposes(fitted) -> None:
    torch, acq_mod, models, m = fitted.torch, fitted.acq, fitted.models, fitted.m
    nothing = np.full(12, np.nan)  # no converged row yet (point 13)
    alone = models.fit_models(fitted.x, np.zeros(12), nothing, {"g": nothing}, seed=3)
    assert alone.objective is None and dict(alone.slacks) == {}
    assert set(alone.left_out) == {"objective", "g"} and len(alone.baseline_x) == 0
    X = torch.as_tensor(np.random.default_rng(2).random((4, 1, 3)))
    no_baseline = models.Models(m.objective, m.slacks, m.classifier, fitted.x[:0], {})
    for case in (alone, no_baseline):
        acq = acq_mod.LogNEIWithFeasibility(case)
        log_p = models.log_p_feasible(case.classifier, X).sum(dim=-1)
        assert acq.qlognei is None and torch.allclose(acq(X), log_p)
    every_label_0 = models.log_p_feasible(alone.classifier, X)  # still finite, lower
    assert torch.isfinite(every_label_0).all()
    assert (every_label_0 < models.log_p_feasible(m.classifier, X)).all()
    u, value = acq_mod.propose(alone, np.zeros(3), np.ones(3), {2: 0.25}, seed=5)
    assert np.all((0 <= u) & (u <= 1)) and u[2] == 0.25 and math.isfinite(value)
