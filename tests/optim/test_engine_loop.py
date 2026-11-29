"""Tests of E3's loop driver (sketch2sim.optim.engine.loop) on the harness's stand-in
evaluator and the seeded random proposer, so phase 2 needs no torch (points 3, 8, 10,
12 and 13 of orch_decisions_m_optimizer.md, and the brief's "Done looks like")."""

# ruff: noqa: E402
from __future__ import annotations

import pytest

pytest.importorskip("SALib")  # the Morris design of phase 0
pytest.importorskip("scipy")  # the Sobol design of phase 1

import copy
import dataclasses
import itertools
import json
import math

import numpy as np

from sketch2sim.optim.engine import loop
from sketch2sim.optim.engine.config import E4Fields, OptimizerSettings, build_config
from sketch2sim.optim.engine.harness.problems import HARNESS_PROBLEMS, HarnessProblem
from sketch2sim.optim.engine.harness.standin import StandInEvaluator
from sketch2sim.optim.engine.loop import Search, random_proposer, run_search
from sketch2sim.optim.engine.problems import AnalyticProblem
from sketch2sim.optim.engine.record import SearchRecord
from sketch2sim.optim.engine.reference import search_reference
from sketch2sim.optim.engine.rows import converged
from sketch2sim.optim.engine.space import ObjectiveSpec
from sketch2sim.optim.engine.trust_region import choose_centre, eligible_rows
from sketch2sim.optim.evaluator import BudgetSpent, EvaluatorError, is_feasible

BRANIN = HARNESS_PROBLEMS["branin_c20"]
F = ObjectiveSpec("f")
PHASES = ("base", "screening", "init", "bayes")
HELD = BRANIN.spec().held  # u = 0.25 in both coordinates
SHA = "0" * 64
SKIPPED = {"drift_check": "skipped: the centre is not a converged row"}


def _settings(**changes) -> OptimizerSettings:
    values = {"solve_budget": 60, "morris_r": 4, "sobol_factor": 2, "hv_window": 30}
    return OptimizerSettings(**{**values, "hv_plateau_pct": 1.0, "seed": 0, **changes})


class _Log:
    """E1's ``evaluate`` through the stand-in: each request (logged before it is
    answered), whether it was served (None: the stand-in raised), the solves after it,
    a copy of each new row; ``alter(request, row)`` may change a new row first."""

    def __init__(self, standin, alter=None):
        self.standin, self.alter, self.calls, self.made = standin, alter, [], []

    def __call__(self, request):
        call = {"request": request, "served": None}
        self.calls.append(call)
        evaluation = self.standin.evaluate(request)
        if not evaluation.served:
            if self.alter is not None:
                self.alter(request, self.standin.rows[-1])
            row = copy.deepcopy(self.standin.rows[-1])
            evaluation = dataclasses.replace(evaluation, row=row)
            self.made.append(copy.deepcopy(row))
        call.update(served=evaluation.served, solves=self.standin.solves)
        call["eval_id"] = evaluation.row["eval_id"]
        return evaluation

    def of(self, *origins):  # the calls of these origins (default: all)
        return [c for c in self.calls if not origins or c["request"].origin in origins]

    def keys(self, *origins):  # (origin, x, verifies) of each request
        requests = [c["request"] for c in self.of(*origins)]
        return [(r.origin, r.x, r.verifies) for r in requests]


def _run(folder=None, problem=BRANIN, standin=None, alter=None, settings=None, **kw):
    """One ``run_search`` on the stand-in, its record in ``folder`` (None: memory)."""
    settings = settings or _settings()
    standin = standin or StandInEvaluator(problem, solve_budget=settings.solve_budget)
    log = _Log(standin, alter)
    kw.setdefault("proposer", random_proposer)
    kw.update(base_case_id=standin.base_case_id, spec=standin.spec, settings=settings)
    kw.update(objective=F, record=SearchRecord(folder), screening_metric_ids=("f",))
    return run_search(log, lambda: standin.rows, **kw), standin, log


def _read(folder, name="search.json"):
    return json.loads((folder / name).read_text(encoding="utf-8"))


_TARGETS = ((0.9, 0.1), (0.1, 0.9))


class _Masked(HarnessProblem):
    """Branin with its disc, converging on the Morris grid only ("grid": every base,
    init and bayes row fails) or within 0.01 of ``_TARGETS`` only ("islands")."""

    def crashes(self, u):
        if self.name == "grid":
            return not np.allclose(3 * np.asarray(u), np.round(3 * np.asarray(u)))
        return all(math.dist(u, t) > 0.01 for t in _TARGETS)


_FIELDS = (BRANIN.base, BRANIN.slack, 50.0, 0.5, math.nan)
GRID, ISLANDS = _Masked("grid", *_FIELDS), _Masked("islands", *_FIELDS)


def _hit(search, index):
    """The random proposer, but the two islands at proposals 2 and 5."""
    if index in (2, 5):
        u = _TARGETS[index == 5]
        return search.space.x_from_unit({"x1": u[0], "x2": u[1]}), {"hit": index}
    return random_proposer(search, index)


class _Tail(HarnessProblem):
    """Eight candidates on [0, 1]: x1..x6 matter, x7 barely, x8 is not searched."""

    def spec(self):
        spec = super().spec()
        last = dataclasses.replace(spec.candidates[-1], searched=False)
        return dataclasses.replace(spec, candidates=(*spec.candidates[:-1], last))


def _tail(x):
    return np.sum((x[:, :6] - 0.3) ** 2 * np.arange(1.0, 7.0), axis=1) + 1e-6 * x[:, 6]


_EIGHT = AnalyticProblem("tail8", (0.0,) * 8, (1.0,) * 8, math.nan, (), "test", _tail)
TAIL = _Tail("tail8", _EIGHT, lambda x, u: 1.0, 1.0, 10.0, math.nan)


@pytest.fixture(scope="module")
def main(tmp_path_factory):
    """The branin_c20 search at the brief's settings; its clock ticks 1.5 s a call."""
    folder, clock = tmp_path_factory.mktemp("main"), itertools.count(0, 1.5).__next__
    return (*_run(folder, search_id="s-1", settings_sha256=SHA, clock=clock), folder)


def test_the_phases_in_order_until_solve_budget_then_the_eps_pairs(main) -> None:
    result, standin, log, _ = main
    origins = [c["request"].origin for c in log.calls]
    head = ["base"] + ["screening"] * 4 * (2 + 1) + ["init"] * 2 * (2 + 1)
    pairs = log.of("eps_pair")
    assert origins[: len(head) + len(pairs)] == head + ["eps_pair"] * len(pairs)
    assert set(origins[len(head) + len(pairs) :]) == {"bayes", "drift_check"}
    assert (result.stop_rule, result.entered) == (loop.STOP_BUDGET, True)
    last = log.calls[-1]
    assert (last["request"].origin, last["served"]) == ("bayes", None)  # BudgetSpent
    search = [r["origin"] for r in standin.rows if r["origin"] in PHASES]
    assert search == sorted(search, key=PHASES.index) and len(search) == 60
    distinct = {tuple(c["request"].x.values()) for c in log.of("screening")}
    assert search.count("screening") == len(distinct) < 12  # repeated Morris points
    assert [c["served"] for c in log.of("screening")].count(True) == 12 - len(distinct)
    assert (search.count("base"), search.count("init")) == (1, 6)
    # one eps pair per converged row of phases 0 and 1 and the base row (point 12)
    rows = {r["eval_id"]: r for r in standin.rows}
    phase = [r for r in standin.rows if r["origin"] in PHASES[:3]]
    done = [r["eval_id"] for r in phase if converged(r)]
    assert 0 < len(done) < len(phase)  # failed rows are not paired
    assert [c["request"].verifies for c in pairs] == done == sorted(done)
    assert all(c["request"].x == rows[c["request"].verifies]["x"] for c in pairs)
    checks = len(pairs) + len(log.of("drift_check"))
    assert len(standin.rows) == 60 + checks > 60 + len(pairs)  # never counted


def test_search_json_optimizer_config_and_screening_json(main) -> None:
    result, standin, log, folder = main
    data, limits = _read(folder), _settings().stop_limits()
    assert (data["search_id"], data["seed"]) == ("s-1", 0)
    assert (data["stop_rule"], data["stop_limits"]) == ("solve_budget", limits)
    e4 = {"active_variables": ["x1", "x2"], "scaling": {}, "source": "default"}
    kept = "d <= 6: every searched candidate kept"
    assert data["e4"] == {**e4, "rules": {"kept": kept}}
    # A15 over the base row and phases 0 and 1, frozen when phase 1 ends (point 13)
    pool = [r for r in standin.rows if r["origin"] in PHASES[:3] and converged(r)]
    values = [r["metrics"]["f"] for r in pool]
    feasible = [r["metrics"]["f"] for r in pool if is_feasible(r)]
    assert 2 <= len(feasible) < 10  # the point from the converged rows
    worst, best = max(values), min(values)
    point = {"values": {"f": worst + 0.1 * (worst - best)}, "rule": "converged"}
    point["n_rows"] = len(pool)
    frame = {"ideal": {"f": min(feasible)}, "nadir": {"f": max(feasible)}}
    frame.update(rule="feasible", n_rows=len(feasible), flat=[])
    assert (data["reference_point"], data["frame"]) == (point, frame)
    assert (result.reference.as_json(), result.frame.as_json()) == (point, frame)
    later = [r for r in standin.rows if r["origin"] == "bayes" and is_feasible(r)]
    assert min(r["metrics"]["f"] for r in later) < min(feasible)  # and stayed frozen
    config, stored = _read(folder, "optimizer_config.json"), data["e4"]
    built = build_config(_settings(), E4Fields.from_json(stored), ["f"], ("g",), SHA)
    assert config == built.model_dump(mode="json")
    assert config["phases"][1]["points"] == 6  # sobol_factor x (d + 1)
    screening = _read(folder, "screening.json")
    assert (screening["not_searched"], screening["kept"]) == ([], ["x1", "x2"])
    assert (screening["r"], screening["metrics_used"]) == (4, ["f"])
    assert list(screening["variables"]) == ["x1", "x2"]
    for entry in screening["variables"].values():
        assert entry["kept"] and entry["one_signed"] is None
        assert entry["reason"].startswith("not evaluated")  # one objective, not three
    ids = [c["eval_id"] for c in log.of("screening")]
    assert screening["trajectories"] == [ids[k : k + 3] for k in range(0, 12, 3)]


def test_each_request_names_the_candidates_inside_their_bounds(main) -> None:
    _, standin, log, _ = main
    assert log.calls[0]["request"].x == HELD  # the base row: each candidate at initial
    for q in (c["request"] for c in log.calls):
        assert set(q.x) == {"x1", "x2"}
        assert all(c.lower <= q.x[c.id] <= c.upper for c in standin.spec.candidates)
        assert q.acq_s == (1.5 if q.origin == "bayes" else None)  # bayes rows only
    assert {r["acq_s"] for r in standin.rows} == {None, 1.5}
    assert log.made == standin.rows  # E3 never changes a row
    _, _, log = _run(clock=itertools.count(10**6, -1).__next__)  # a clock run back
    assert {c["request"].acq_s for c in log.of("bayes")} == {0.0}


def test_the_centre_is_an_eligible_row_and_the_random_point_lies_in_its_box() -> None:
    seen = []

    def best(request, row):  # every converged Morris row beats every other row
        if request.origin == "screening" and converged(row):
            row["metrics"]["f"] = -1000.0 - row["eval_id"]

    def spy(search, index):
        centre, lo, up = search.region_box()
        x, info = random_proposer(search, index)
        assert random_proposer(search, index) == (x, info)  # seeded by the index
        u = search.space.unit_inputs(x)
        assert np.all(lo - 1e-12 <= u) and np.all(u <= up + 1e-12)
        assert np.all(up - lo <= search._region.length + 1e-12)
        chosen = choose_centre(eligible_rows(search.rows(), "harness"), F)
        assert centre["eval_id"] == chosen["eval_id"] == info["centre"]
        seen.append((centre["origin"], info["length"], search._region.d))
        return x, info

    result, standin, _ = _run(alter=best, proposer=spy)
    assert any(is_feasible(r) for r in standin.rows if r["origin"] == "screening")
    assert {s[0] for s in seen} <= {"base", "init", "bayes"}  # never a Morris row
    assert {s[2] for s in seen} == {2} and seen[0][1] == 0.8 > min(s[1] for s in seen)
    assert any(e.get("success") for e in result.events)  # B4 reads the eligible rows


def test_a_reentered_search_repeats_phases_0_and_1_all_served(tmp_path) -> None:
    _, standin, first = _run(tmp_path)
    solved, e4 = standin.solves, _read(tmp_path)["e4"]
    phases, raised = (*PHASES[:3], "eps_pair"), _settings(solve_budget=70)
    standin.solve_budget = 70
    result, _, second = _run(tmp_path, standin=standin, settings=raised)
    assert (result.entered, result.stop_rule) == (True, loop.STOP_BUDGET)
    assert second.keys(*phases) == first.keys(*phases)
    assert all(c["served"] and c["solves"] == solved for c in second.of(*phases))
    assert standin.solves == solved + 10 and _read(tmp_path)["e4"] == e4
    SearchRecord(tmp_path).set("stop_rule", None)  # the same limits, the rule cleared
    result, _, third = _run(tmp_path, standin=standin, settings=raised)
    assert (result.entered, standin.solves) == (True, solved + 10)  # all served
    assert third.keys(*phases) == first.keys(*phases)
    other = _run(settings=_settings(seed=1))[2]
    assert other.keys("screening") != first.keys("screening")  # the seed decides


def test_a_finished_search_with_unchanged_stop_limits_is_not_entered(tmp_path) -> None:
    _, standin, _ = _run(tmp_path)
    stored = (tmp_path / "search.json").read_bytes()
    for settings in (_settings(), _settings(seed=7, morris_r=6, sobol_factor=3)):
        result, _, log = _run(tmp_path, standin=standin, settings=settings)
        assert (result.stop_rule, result.entered) == (loop.STOP_BUDGET, False)
        assert (log.calls, result.e4, result.events) == ([], None, [])
    assert (tmp_path / "search.json").read_bytes() == stored
    for change in ({"hv_window": 31}, {"hv_plateau_pct": 2.0}, {"solve_budget": 61}):
        result, _, log = _run(tmp_path, standin=standin, settings=_settings(**change))
        assert result.entered and log.calls[0]["served"]  # a changed limit enters it
        assert _read(tmp_path)["stop_limits"] == _settings(**change).stop_limits()


@pytest.mark.parametrize("new", [0, 1])
def test_a_repeated_proposal_is_a_served_failure_and_ends_it(tmp_path, new) -> None:
    x = {"x1": 1.0, "x2": 5.0} if new else HELD  # a new point once, or the base row's

    def same(search, index):
        assert index < 100, "the loop did not stop"  # a guard against a hang
        return dict(x), {}

    result, standin, log = _run(tmp_path, proposer=same)
    served = [c["served"] for c in log.of("bayes")]
    assert served[:new] == [False] * new and set(served[new:]) == {True}
    assert new or len(served) == 7 * 4  # seven halvings of max(4, d) failures each
    events = [e["event"] for e in result.events if e["event"]]
    assert events == ["shrink"] * 6 + ["collapse", *["shrink"] * 6] * new + ["stop"]
    assert not any(e["success"] for e in result.events if e["served"])
    assert result.stop_rule == loop.STOP_COLLAPSE == "collapse with no new row"
    assert _read(tmp_path)["stop_rule"] == loop.STOP_COLLAPSE
    assert sum(r["origin"] == "bayes" for r in standin.rows) == new


@pytest.mark.parametrize("crash", [False, True])
def test_the_plateau_rule_counts_feasible_bayes_rows_only(crash) -> None:
    def near(search, index):  # distinct feasible points by the base row, no better
        if crash and index % 2 == 0:  # a crashed row has no hypervolume
            return search.space.x_from_unit({"x1": 1e-3 * (index + 1), "x2": 0.0}), {}
        return search.space.x_from_unit({"x1": 0.25 + 1e-4 * (index + 1)}), {}

    result, standin, log = _run(settings=_settings(hv_window=3), proposer=near)
    bayes = [r for r in standin.rows if r["origin"] == "bayes"]
    assert result.stop_rule == loop.STOP_PLATEAU == "plateau"
    assert sum(map(is_feasible, bayes)) == 3
    assert len(bayes) == len(log.of("bayes")) == (6 if crash else 3)


def test_budget_spent_in_phase_0_or_right_after_phase_1(tmp_path, main) -> None:
    result, standin, log = _run(tmp_path, settings=_settings(solve_budget=5))
    assert (result.stop_rule, result.entered, result.e4) == ("solve_budget", True, None)
    assert {c["request"].origin for c in log.calls} == {"base", "screening"}
    assert len(standin.rows) == 5 and log.calls[-1]["served"] is None
    assert set(_read(tmp_path)) == {"seed", "stop_limits", "stop_rule"}
    assert not (tmp_path / "screening.json").exists()
    phase = sum(r["origin"] in PHASES[:3] for r in main[1].rows)
    result, _, log = _run(settings=_settings(solve_budget=phase))
    assert result.stop_rule == loop.STOP_BUDGET and result.reference is not None
    assert log.of("eps_pair") and [c["served"] for c in log.of("bayes")] == [None]


@pytest.mark.parametrize("origin", ["screening", "init", "eps_pair", "bayes"])
def test_every_other_exception_passes_through(tmp_path, origin) -> None:
    error = {"init": KeyError, "eps_pair": RuntimeError}.get(origin, EvaluatorError)

    def refuse(request, row):
        if request.origin == origin:
            raise error(origin)

    with pytest.raises(error, match=origin):
        _run(tmp_path, alter=refuse)
    assert _read(tmp_path)["stop_rule"] is None  # entered, never finished


def test_no_converged_row_when_phase_1_ends(tmp_path) -> None:
    problem = dataclasses.replace(BRANIN, name="all_crash", crash_radius=-1.0)
    result, standin, log = _run(tmp_path, problem=problem)
    data, absent = _read(tmp_path), {"absent": "no converged row"}
    assert data["reference_point"] == absent == data["frame"]
    assert (result.reference, result.frame) == (None, None)
    assert search_reference(standin.rows, "harness", [F]) == (None, None)
    rules = {"kept": "no usable metric: nothing screened out"}
    assert data["e4"]["rules"] == rules and not log.of("eps_pair")
    bayes = [e for e in result.events if "event" in e]
    assert {e["centre"] for e in bayes} == {1}  # around the failed base row
    events = [e["event"] for e in bayes[24:32]]
    assert events == [None] * 3 + ["collapse"] + [None] * 3 + ["shrink"]
    assert bayes[28]["length"] == 0.8  # the length and the counters start again
    assert result.events[loop.DRIFT_EVERY] == SKIPPED and not log.of("drift_check")
    assert result.stop_rule == loop.STOP_BUDGET and not any(map(converged, log.made))


def test_a_failed_centre_is_not_drift_checked_though_morris_rows_converged() -> None:
    result, standin, log = _run(problem=GRID)
    checked = ("screening", "eps_pair")
    assert all(converged(r) == (r["origin"] in checked) for r in standin.rows)
    assert result.reference is not None and log.of("eps_pair")
    assert {e["centre"] for e in result.events if "centre" in e} == {1}
    assert result.events[loop.DRIFT_EVERY] == SKIPPED and not log.of("drift_check")


def test_the_first_converged_row_of_phase_2_sets_point_and_frame(tmp_path) -> None:
    result, standin, _ = _run(tmp_path, problem=ISLANDS, proposer=_hit)
    first, second = [r for r in standin.rows if converged(r)][:2]
    assert (first["origin"], second["origin"]) == ("bayes", "bayes")
    assert second["metrics"]["f"] < first["metrics"]["f"]  # a better row moves nothing
    f, rule, data = first["metrics"]["f"], "first converged row", _read(tmp_path)
    point = {"values": {"f": f}, "rule": rule, "n_rows": 1}
    frame = {"ideal": {"f": f}, "nadir": {"f": f}, "rule": rule, "n_rows": 1}
    frame["flat"] = ["f"]
    assert (data["reference_point"], data["frame"]) == (point, frame)
    assert (result.reference.as_json(), result.frame.as_json()) == (point, frame)
    centres = [e.get("centre") for e in result.events]
    assert centres[:4] == [1, 1, None, first["eval_id"]]  # the base row until then


def test_a_reentered_search_keeps_the_point_its_phase_2_set(tmp_path) -> None:
    _, standin, _ = _run(tmp_path, problem=ISLANDS, proposer=_hit)
    point = _read(tmp_path)["reference_point"]
    standin.solve_budget, raised = 70, _settings(solve_budget=70)
    result, _, _ = _run(tmp_path, standin=standin, settings=raised, proposer=_hit)
    assert result.entered and _read(tmp_path)["reference_point"] == point


def test_a_drift_check_after_every_25th_new_bayes_row() -> None:
    def alternate(search, index):  # every other proposal is the base row's x: served
        return (dict(HELD), {}) if index % 2 else random_proposer(search, index)

    def noisy(request, row):
        if request.origin == "drift_check":
            row["warm_start_noise"] = True

    settings = _settings(solve_budget=100, hv_window=1000)  # no plateau
    result, standin, log = _run(settings=settings, proposer=alternate)
    new, due = 0, []
    for i, call in enumerate(log.calls):
        if call["request"].origin == "bayes" and call["served"] is False:
            new += 1
            due += [i + 1] if new % 25 == 0 else []
    origins = [c["request"].origin for c in log.calls]
    drifts = [i for i, origin in enumerate(origins) if origin == "drift_check"]
    assert drifts == due and len(due) == 3  # a served proposal is not counted
    for call in (log.calls[i] for i in drifts):
        before = [r for r in standin.rows if r["eval_id"] < call["eval_id"]]
        centre = choose_centre(eligible_rows(before, "harness"), F)
        assert call["request"].verifies == centre["eval_id"] and converged(centre)
    assert sum(r["origin"] in PHASES for r in standin.rows) == 100
    noise = [e["warm_start_noise"] for e in result.events if "drift_check" in e]
    assert noise == [False] * 3 and loop.DRIFT_EVERY == 25
    again, _, other = _run(settings=settings, proposer=alternate, alter=noisy)
    assert other.keys() == log.keys()  # E3 records a drift and does nothing else
    noise = [e["warm_start_noise"] for e in again.events if "drift_check" in e]
    assert noise == [True] * 3


def test_dropped_and_not_searched_variables_are_held_at_initial(tmp_path) -> None:
    seen = set()

    def spy(search, index):
        seen.add((search._region.d, search.space.kept))
        return random_proposer(search, index)

    settings = _settings(solve_budget=55)
    result, _, log = _run(tmp_path, problem=TAIL, settings=settings, proposer=spy)
    kept = ("x1", "x2", "x3", "x4", "x5", "x6")
    assert result.e4.active_variables == kept and seen == {(6, kept)}  # d = kept count
    assert (len(log.of("screening")), len(log.of("init"))) == (4 * (7 + 1), 2 * (6 + 1))
    assert {c["request"].x["x8"] for c in log.calls} == {0.25}  # held in every request
    assert len({c["request"].x["x7"] for c in log.of("screening")}) > 1
    after = log.of("init", "bayes", "drift_check")
    assert {c["request"].x["x7"] for c in after} == {0.25}  # dropped: held after it
    screening = _read(tmp_path, "screening.json")
    assert (screening["not_searched"], screening["kept"]) == (["x8"], list(kept))
    assert list(screening["variables"]) == [f"x{i}" for i in range(1, 8)]
    assert not screening["variables"]["x7"]["kept"]


def test_stored_e4_fields_are_reused(tmp_path) -> None:
    stored = {"active_variables": ["x1"], "scaling": {}, "source": "e4", "rules": {}}
    SearchRecord(tmp_path).set("e4", stored)
    result, _, log = _run(tmp_path)
    assert result.e4 == E4Fields(("x1",), {}, "e4", {})
    assert _read(tmp_path)["e4"] == stored
    assert (len(log.of("screening")), len(log.of("init"))) == (12, 2 * (1 + 1))
    assert {c["request"].x["x2"] for c in log.of("init", "bayes")} == {HELD["x2"]}
    assert _read(tmp_path, "optimizer_config.json")["active_variables"] == ["x1"]


def test_the_harness_calls_the_phases_and_budget_spent_propagates(tmp_path) -> None:
    standin = StandInEvaluator(BRANIN, solve_budget=20)
    rows, settings = (lambda: standin.rows), _settings(solve_budget=20)
    kw = {"base_case_id": "harness", "spec": standin.spec, "settings": settings}
    kw.update(record=SearchRecord(tmp_path), screening_metric_ids=("f",))
    with pytest.raises(ValueError, match="not an objective"):
        Search(standin.evaluate, rows, objective=ObjectiveSpec("opex_MUSD_y"), **kw)
    search = Search(standin.evaluate, rows, objective=F, proposer=random_proposer, **kw)
    assert search.base_row()["x"] == HELD
    e4 = search.choose_kept(None)  # the harness's empty phase 0 (point 14)
    assert e4.rules["kept"] == "phase 0 empty (harness): every searched candidate kept"
    assert _read(tmp_path, "screening.json")["phase_0"] == "empty (harness)"
    phase_0 = _read(tmp_path, "optimizer_config.json")["phases"][0]  # never a setting
    assert (phase_0["design"], phase_0["morris_r"]) == ("morris", 4)
    assert [r["origin"] for r in search.initial_design()] == ["init"] * 6
    search.eps_pairs()
    search.freeze_reference()
    assert search.reference_value == search.reference.values["f"]
    with pytest.raises(BudgetSpent):
        search.bayes()
    assert sum(r["origin"] in PHASES for r in standin.rows) == 20
