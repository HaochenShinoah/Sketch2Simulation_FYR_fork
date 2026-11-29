"""Tests of E3's configuration (sketch2sim.optim.engine.config): the optimizer settings,
E4's deterministic default and ``optimizer_config.json`` (points 4 and 5 of
``orch_decisions_m_optimizer.md``), on constructed settings, specs and screening results."""

from __future__ import annotations

import copy
import dataclasses
import json
import math
import re

import numpy as np
import pytest
from pydantic import ValidationError

from sketch2sim.optim.engine.config import (
    E4_OFFER,
    ENGINE_M2,
    FROM_WORKBOOK,
    KEEP_DEFAULT,
    LOG_RATIO,
    NO_METRIC_RULE,
    NO_MU_RULE,
    QLOGNEHVI_REFUSAL,
    ConfigError,
    E4Fields,
    OptimizerConfig,
    OptimizerSettings,
    build_config,
    check_runnable,
    default_e4,
    log_flags,
    optimizer_settings,
)
from sketch2sim.optim.engine.designs import MORRIS_DELTA, Trajectory
from sketch2sim.optim.engine.screening import Metric, ScreeningResult, screen
from sketch2sim.optim.engine.space import Candidate, ObjectiveSpec, SearchSpec

# schemas section 5's example, verbatim (M4's form; "…" is the document's placeholder)
EXAMPLE_TEXT = """{"engine": "screening -> sobol -> trust_region_qlognehvi (the one fixed sequence; decided)", "sequential": true,
 "active_variables": ["H101_Tout", "purge", "H2_to_tol_fresh", "T101_rec", "T101_P", "E102_Tout"], "scaling": {"purge": "log"},
 "objectives": ["capex_MUSD", "opex_MUSD_y", "co2e_kg_t"], "outcome_constraints": ["reactor_bed1_T_max", "reactor_bed2_T_max", "h2_ratio", "condenser_utility"],
 "phases": [{"name": "screening", "design": "morris", "morris_r": 10, "failed_endpoints": "effects dropped; mu* over the surviving effects, normalized by each metric's range"}, {"name": "init", "design": "sobol", "points": 14, "rule": "sobol_factor x (d + 1), d = 6 kept variables"},
            {"name": "bayes", "acquisition": "qLogNEHVI", "classifier": "always on: one variational GP classifier; log P(feasible | x) added to the log acquisition", "trust_region": "SCBO", "q": 1, "budget_solves": "remainder", "normalization": "ideal-nadir frame of the archive over the base row and the rows of phases 0 and 1 (from the converged rows when fewer than two of them are feasible; B5), frozen when this phase starts; objectives and the reference point of search.json (objective units) mapped into it and negated for BoTorch; slacks divided by their slack_scale; TAC never in the loop"}],
 "solve_budget": 400, "from_workbook": ["solve_budget", "morris_r", "sobol_factor", "hv_plateau_pct", "hv_window", "seed"], "settings_sha256": "…",
 "benchmark_baselines": ["nsga2", "random"],
 "stopping": {"hv_plateau_pct": 1.0, "hv_window": 30}, "reference_point": "from search.json"}"""
EXAMPLE = json.loads(EXAMPLE_TEXT)

TOP_SIX = "the 6 highest normalized mu*"
UNDERSAMPLED = "fewer than half of its r effects: kept"
D_AT_MOST_SIX = "d <= 6: every searched candidate kept"
EMPTY_PHASE_0 = "phase 0 empty (harness): every searched candidate kept"


def _suspected(why: str) -> pytest.MarkDecorator:
    """A case this file's author found as a suspected bug, fixed in the module since:
    the mark expects no failure any more (it never skips)."""
    return pytest.mark.skipif(False, reason=f"fixed: {why}")


# -- settings ----------------------------------------------------------------------

SHIPPED = {"solve_budget": 400, "morris_r": 10, "sobol_factor": 2}
SHIPPED |= {"hv_plateau_pct": 1.0, "hv_window": 30, "seed": 0}
META = {"provenance": "workbook:optimizer", "source": None, "source_year": None}
NAN_INF = _suspected("int(nan) / int(inf) escape as ValueError / OverflowError")
PCT_INF = _suspected("hv_plateau_pct = inf is read; search.json cannot hold it")
SPLIT = _suspected("a bare string is split into letters, or dict() raises ValueError")


def _path(key):
    group = ("stopping",) if key.startswith("hv_") else ()
    return ("optimizer", *group, key)


def _parent(settings, path):
    for part in path[:-1]:
        settings = settings[part]
    return settings, path[-1]


def _settings(**values):
    """The optimizer block as ``settings_resolved.json`` holds it: C0's leaves."""
    settings = {"run": {"run_name": {"value": "cs4", "unit": None, **META}}}
    timeout = {"value": 60.0, "unit": "s", **META}
    settings["optimizer"] = {"stopping": {}, "eval_timeout_s": timeout}
    for key, value in {**SHIPPED, **values}.items():
        node, last = _parent(settings, _path(key))
        unit = "%" if key == "hv_plateau_pct" else "-"
        node[last] = {"value": value, "unit": unit, **META}
    return settings


def test_the_optimizer_block_is_read_as_settings_resolved_json_holds_it() -> None:
    s = optimizer_settings(json.loads(json.dumps(_settings())))
    assert s == OptimizerSettings(400, 10, 2, 1.0, 30, 0)
    least = dict(solve_budget=1, morris_r=2, sobol_factor=1, hv_window=1, seed=0)
    s = optimizer_settings(_settings(**least, hv_plateau_pct=1e-6))
    assert s == OptimizerSettings(1, 2, 1, 1e-6, 1, 0)
    s = optimizer_settings(_settings(solve_budget=400.0, hv_plateau_pct=2, seed=3.0))
    assert dataclasses.astuple(s) == (400, 10, 2, 2.0, 30, 3)
    assert [type(v) for v in dataclasses.astuple(s)] == [int, int, int, float, int, int]
    for block in ({}, {"optimizer": None}, {"optimizer": {"stopping": 1.0}}):
        with pytest.raises(ConfigError, match="the settings have no optimizer"):
            optimizer_settings(block)


@pytest.mark.parametrize("key", list(SHIPPED))
def test_a_missing_or_bare_setting_or_one_without_value_is_refused(key) -> None:
    path = ".".join(_path(key))
    for change, message in [
        (lambda n, k: n.pop(k), f"the settings have no {path}"),
        (lambda n, k: n.update({k: n[k]["value"]}), f"{path} is not a setting"),
        (lambda n, k: n[k].pop("value"), f"{path} is not a setting"),
    ]:
        settings = _settings()
        change(*_parent(settings, _path(key)))
        with pytest.raises(ConfigError, match=re.escape(message)):
            optimizer_settings(settings)


@pytest.mark.parametrize(
    ("values", "message"),
    [
        ({"solve_budget": 400.5}, "solve_budget must be a whole number"),
        ({"sobol_factor": "2"}, "sobol_factor must be a whole number"),
        ({"seed": True}, "seed must be a whole number"),
        ({"hv_window": None}, "hv_window must be a whole number"),
        ({"solve_budget": 0}, "solve_budget must be a whole number of at least 1"),
        ({"morris_r": 1}, "morris_r must be a whole number of at least 2"),
        ({"sobol_factor": 0}, "sobol_factor must be a whole number of at least 1"),
        ({"hv_window": 0}, "hv_window must be a whole number of at least 1"),
        ({"seed": -1}, "seed must be a whole number of at least 0"),
        pytest.param({"solve_budget": math.nan}, "solve_budget must", marks=NAN_INF),
        pytest.param({"hv_window": math.inf}, "hv_window must", marks=NAN_INF),
        pytest.param({"seed": -math.inf}, "seed must", marks=NAN_INF),
        pytest.param({"hv_plateau_pct": math.inf}, "hv_plateau_pct", marks=PCT_INF),
    ]
    + [
        ({"hv_plateau_pct": v}, "hv_plateau_pct must be above 0")
        for v in (0, -1.0, -math.inf, math.nan, True, "1.0", None)
    ],
)
def test_a_non_integer_or_too_small_a_value_is_refused(values, message) -> None:
    with pytest.raises(ConfigError, match=re.escape(message)):
        optimizer_settings(_settings(**values))


@_suspected("a leaf with no unit is read, though E1 refuses it ({value, unit, ...})")
def test_a_leaf_without_its_unit_is_refused() -> None:
    settings = _settings()
    del settings["optimizer"]["morris_r"]["unit"]
    with pytest.raises(ConfigError, match="is not a setting"):
        optimizer_settings(settings)


@_suspected("float(value) != int(value) refuses a whole int above 2**53 as not whole")
def test_a_whole_seed_above_two_to_the_53_is_accepted() -> None:
    assert optimizer_settings(_settings(seed=2**53 + 1)).seed == 2**53 + 1


def test_stop_limits_are_the_three_limits_that_end_a_search() -> None:
    s = optimizer_settings(_settings())
    limits = s.stop_limits()
    assert limits == {"solve_budget": 400, "hv_plateau_pct": 1.0, "hv_window": 30}
    assert json.loads(json.dumps(limits)) == limits  # as search.json stores them
    new = {"solve_budget": 600, "hv_plateau_pct": 0.5, "hv_window": 40}
    new |= {"morris_r": 12, "sobol_factor": 3, "seed": 7}
    after = {k: optimizer_settings(_settings(**{k: v})) for k, v in new.items()}
    changed = {k for k in new if after[k].stop_limits() != limits}
    assert changed == {"solve_budget", "hv_plateau_pct", "hv_window"}  # A12c


# -- E4's deterministic default (point 5) ------------------------------------------

FILE_ORDER = tuple(f"x{i}" for i in range(8, -1, -1))  # x8 ... x0: not alphabetical
SCORES = (0.1, 0.9, 0.3, 0.8, 0.2, 0.7, 0.6, 0.05, 0.5)  # the six: x7 x5 x3 x2 x0 x6
SIX = ("x7", "x6", "x5", "x3", "x2", "x0")
TIED = (None, 0.5, 0.9, 0.5, 0.8, 0.5, 0.7, 0.5, 0.6)  # x7, x5, x3, x1 tie at the cut


def _spec(ids=FILE_ORDER, bounds=None, held=()):
    bounds = dict.fromkeys(ids, (0.0, 1.0)) | dict(bounds or {})
    candidates = (Candidate(i, *bounds[i], bounds[i][0], i not in held) for i in ids)
    return SearchSpec(tuple(candidates), (ObjectiveSpec("opex_MUSD_y"),))


def _result(scores, survived=None, r=10, usable=True):
    """A ScreeningResult over ``scores`` (in the file's order) on one metric."""
    ids, m = tuple(scores), "opex_MUSD_y"
    used = (m,) if usable else ()
    skipped = {} if usable else {m: "null on every converged screening row"}
    survived = dict.fromkeys(ids, r) | dict(survived or {})
    mu = {v: {m: scores[v]} for v in ids}
    norm = mu if usable else dict.fromkeys(ids, {})
    score = {v: scores[v] for v in reversed(ids)}  # reversed: ties need file order
    head = (r, ids, (Metric(m),), used, skipped, dict.fromkeys(used, 1.0), {}, survived)
    return ScreeningResult(*head, mu, norm, score, ())


@pytest.mark.parametrize(
    ("scores", "kept", "rules"),
    [
        (SCORES, SIX, {}),
        # file order keeps x7, x5 (not x1, x3); x8 has no mu*, takes no place, is kept
        (TIED, ("x8", "x7", "x6", "x5", "x4", "x2", "x0"), {"x8": NO_MU_RULE}),
    ],
)
def test_the_six_highest_are_kept_ties_by_the_files_order(scores, kept, rules) -> None:
    assert (KEEP_DEFAULT, E4_OFFER) == (6, 8)
    e4 = default_e4(_result(dict(zip(FILE_ORDER, scores))), _spec())
    assert e4 == E4Fields(kept, {}, "default", {"kept": TOP_SIX} | rules)


@pytest.mark.parametrize(
    ("d", "dropped", "rule"),
    [(1, (), D_AT_MOST_SIX), (6, (), D_AT_MOST_SIX), (7, ("x7",), TOP_SIX)],
)
def test_d_at_most_six_keeps_all_and_seven_keep_six(d, dropped, rule) -> None:
    # plan 9.6: "7 candidates and 6 kept"; x7's mu* of 0 is a mu*, ranked, not missing
    ids = FILE_ORDER[:d]
    scores = dict(zip(ids, (0.4, 0.0, 0.6, 0.1, 0.5, 0.3, 0.2)))
    e4 = default_e4(_result(scores, survived={ids[0]: 4}), _spec(ids))
    assert e4.active_variables == tuple(i for i in ids if i not in dropped)
    assert e4.rules == {"kept": rule}


def test_d_counts_the_searched_candidates_only() -> None:
    # three held (empty opposed_by, point 8): d = 6; a held one gets no log flag
    held = ("x8", "x4", "x0")
    spec = _spec(bounds=dict.fromkeys(FILE_ORDER, (0.1, 10.0)), held=held)
    searched = tuple(i for i in FILE_ORDER if i not in held)
    e4 = default_e4(_result(dict(zip(searched, SCORES))), spec)
    assert e4.active_variables == searched and e4.rules == {"kept": D_AT_MOST_SIX}
    assert e4.scaling == dict.fromkeys(searched, "log")


@pytest.mark.parametrize(
    ("r", "survived", "kept"),
    [(10, 4, 1), (10, 5, 0), (9, 4, 1), (9, 5, 0), (2, 0, 1), (2, 1, 0)],
)
def test_fewer_than_half_of_r_effects_keeps_a_variable(r, survived, kept) -> None:
    result = _result(dict(zip(FILE_ORDER, SCORES)), survived={"x1": survived}, r=r)
    e4 = default_e4(result, _spec())  # x1 has the lowest mu*; exactly half is enough
    one = ("x1",) if kept else ()
    assert e4.active_variables == tuple(i for i in FILE_ORDER if i in SIX + one)
    assert e4.rules == {"kept": TOP_SIX} | dict.fromkeys(one, UNDERSAMPLED)


def test_every_undersampled_variable_is_kept_one_among_the_six_by_rank() -> None:
    # r = 10: x7 (among the six), x8, x4 and x1 (no mu*, no effect) are under-sampled
    scores = dict(zip(FILE_ORDER, (0.1, 0.9, 0.3, 0.8, 0.2, 0.7, 0.6, None, 0.5)))
    survived = {"x7": 4, "x8": 4, "x4": 1, "x1": 0}
    e4 = default_e4(_result(scores, survived=survived), _spec())
    assert e4.active_variables == FILE_ORDER  # 6 + 3: the count exceeds 6
    under = dict.fromkeys(("x8", "x4", "x1"), UNDERSAMPLED)  # x1: not NO_MU_RULE
    assert e4.rules == {"kept": TOP_SIX} | under


@pytest.mark.parametrize("d", [4, 9])
@pytest.mark.parametrize("empty", [False, True])
def test_no_usable_metric_or_an_empty_phase_0_keeps_every_candidate(d, empty) -> None:
    ids = FILE_ORDER[:d]
    result = _result(dict(zip(ids, SCORES)), {ids[0]: 0}, usable=False)
    bounds = {"x8": (0.01, 1.0), "x7": (1.0, 9.0)}  # x8 a log flag, x7 none
    e4 = default_e4(None if empty else result, _spec(ids, bounds))
    assert e4.active_variables == ids and e4.scaling == {"x8": "log"}
    assert e4.rules == {"kept": EMPTY_PHASE_0 if empty else NO_METRIC_RULE}
    assert NO_METRIC_RULE == "no usable metric: nothing screened out"  # point 5's words


def test_a_log_flag_needs_lower_above_zero_a_decade_and_a_kept_variable() -> None:
    assert LOG_RATIO == 10.0
    bounds = {"a": (1.0, 10.0), "b": (0.5, 5.0), "c": (1e-3, 0.1), "d": (2.0, 19.99)}
    bounds |= {"e": (0.0, 100.0), "f": (-1.0, 100.0), "g": (300.0, 700.0)}
    spec = _spec(tuple(bounds), bounds)
    assert log_flags(spec, tuple(bounds)) == dict.fromkeys("abc", "log")
    assert log_flags(spec, ["b", "e"]) == {"b": "log"}  # only those kept are flagged
    with pytest.raises(ValueError, match="'nope' is not a candidate"):
        log_flags(spec, ["nope"])
    spec = _spec(bounds=dict.fromkeys(FILE_ORDER, (0.1, 10.0)))
    e4 = default_e4(_result(dict(zip(FILE_ORDER, SCORES))), spec)
    assert e4.scaling == dict.fromkeys(SIX, "log")  # the three dropped get none


V = tuple(f"v{i}" for i in range(8))
WEIGHTS = (8.0, 7.0, 6.0, 5.0, 4.0, 3.0, 2.0, 1.0)


def _screened(r=2, weights=WEIGHTS, capex=None, failed=(), nulls=()):
    """screen() over r one-at-a-time trajectories: v_k's OpEx effect is w_k (OpEx = w.u,
    CapEx = c.u); point (j, k) fails when in ``failed``, has null metrics in ``nulls``."""
    d, n = len(weights), len(weights) + 1
    points = np.tril(np.full((n, d), MORRIS_DELTA), -1)

    def row(j, k, u):
        metrics = {"opex_MUSD_y": float(np.dot(weights, u))}
        if capex is not None:
            metrics["capex_MUSD"] = float(np.dot(capex, u))
        status = "failed" if (j, k) in failed else "ok"
        if status == "failed":
            metrics = None
        elif (j, k) in nulls:
            metrics = dict.fromkeys(metrics)
        gate = dict(status=status, failure_label=None, slacks={}, scaled_slacks={})
        head = dict(eval_id=2 + j * n + k, base_case_id="bc-1", origin="screening")
        return head | {"x": dict(zip(V, u.tolist())), "gate": gate, "metrics": metrics}

    rows = [[row(j, k, u) for k, u in enumerate(points)] for j in range(r)]
    names = ("opex_MUSD_y",) if capex is None else ("opex_MUSD_y", "capex_MUSD")
    metrics = [Metric(m) for m in names]
    return screen([Trajectory(points, tuple(range(d)))] * r, rows, V[:d], metrics)


def test_screen_ranks_by_the_largest_mu_star_over_each_metrics_range() -> None:
    # CapEx moves with v7 alone, by 1: raw mu* puts v7 last, over CapEx's range first
    result = _screened(capex=(0, 0, 0, 0, 0, 0, 0, 1.0))
    assert result.usable == ("opex_MUSD_y", "capex_MUSD")
    e4 = default_e4(result, _spec(V))
    assert e4.active_variables == ("v0", "v1", "v2", "v3", "v4", "v7")
    assert e4.rules == {"kept": TOP_SIX}
    # every metric null on every converged row (cs4 at M2), or a constant metric
    every = set(np.ndindex(2, 9))
    for result in (_screened(nulls=every), _screened(weights=(0.0,) * 8)):
        assert result.usable == () and set(result.skipped) == {"opex_MUSD_y"}
        e4 = default_e4(result, _spec(V))
        assert e4.active_variables == V and e4.rules == {"kept": NO_METRIC_RULE}


@pytest.mark.parametrize(
    ("failed", "nulls", "survived", "rule"),
    [
        ({(0, 8), (1, 8)}, (), 1, UNDERSAMPLED),  # 1 of r = 3 effects survived
        ((), {(0, 8), (1, 8), (2, 8)}, 3, NO_MU_RULE),  # OpEx null at v7's high point
    ],
)
def test_screen_keeps_what_it_cannot_screen_out(failed, nulls, survived, rule) -> None:
    result = _screened(r=3, failed=failed, nulls=nulls)
    assert result.survived["v7"] == survived
    e4 = default_e4(result, _spec(V))
    assert e4.active_variables == ("v0", "v1", "v2", "v3", "v4", "v5", "v7")
    assert e4.rules == {"kept": TOP_SIX, "v7": rule}


def test_e4_fields_survive_a_json_round_trip() -> None:
    spec, rules = _spec(bounds={"x7": (0.1, 5.0)}), {"kept": TOP_SIX, "x8": NO_MU_RULE}
    e4 = default_e4(_result(dict(zip(FILE_ORDER, TIED))), spec)
    assert e4.scaling == {"x7": "log"} and e4.rules == rules
    data, kept = e4.as_json(), list(e4.active_variables)  # plain JSON: ids as a list
    assert data == dataclasses.asdict(e4) | {"active_variables": kept}
    assert E4Fields.from_json(json.loads(json.dumps(data))) == e4
    stored = E4Fields.from_json({"active_variables": ["a", "b"]})
    assert stored == E4Fields(("a", "b"), {}, "default", {})


@pytest.mark.parametrize(
    "data",
    [{}, {"scaling": {}}, {"active_variables": None}, ["a"], None]
    + [
        pytest.param({"active_variables": "purge"}, marks=SPLIT),
        pytest.param({"active_variables": ["a"], "scaling": "log"}, marks=SPLIT),
        pytest.param({"active_variables": ["a"], "rules": "kept"}, marks=SPLIT),
    ],
)
def test_unreadable_stored_e4_fields_are_refused(data) -> None:
    with pytest.raises(ConfigError, match="stored E4 fields are not readable"):
        E4Fields.from_json(data)


# -- optimizer_config.json (point 4) -----------------------------------------------


def _mutated(change):
    data = copy.deepcopy(EXAMPLE)
    change(data)
    return data


def _m2(e4=None, settings=None, objectives=("opex_MUSD_y",)):
    """M2's file over the example's kept set."""
    scaling = {"purge": "log", "T101_P": "linear"}  # a "linear" entry is no flag
    e4 = e4 or E4Fields(tuple(EXAMPLE["active_variables"]), scaling)
    settings = settings or optimizer_settings(_settings())
    return build_config(settings, e4, objectives, EXAMPLE["outcome_constraints"], "…")


def test_the_schemas_example_is_accepted_verbatim() -> None:
    config = OptimizerConfig.model_validate(EXAMPLE)
    assert config.model_dump(mode="json") == EXAMPLE  # nothing lost, nothing added
    assert config.settings_sha256 == "…" and config.phases[2].acquisition == "qLogNEHVI"
    assert OptimizerConfig.model_validate_json(EXAMPLE_TEXT) == config


REFUSED = {
    "unknown-field": lambda d: d.update(acquisition="qLogNEI"),
    "unknown-phase-field": lambda d: d["phases"][2].update(batch_size=1),
    "scaling-inactive": lambda d: d["scaling"].update(R101_L="log"),
    "scaling-not-log": lambda d: d["scaling"].update(purge="linear"),
    "four-phases": lambda d: d["phases"].append(copy.deepcopy(d["phases"][2])),
    "phases-out-of-order": lambda d: d["phases"].reverse(),
    "q-2": lambda d: d["phases"][2].update(q=2),
    "acquisition-qEI": lambda d: d["phases"][2].update(acquisition="qEI"),
    "not-sequential": lambda d: d.update(sequential=False),
    "no-active-variable": lambda d: d.update(active_variables=[], scaling={}),
    "active-variables-repeat": lambda d: d["active_variables"].append("purge"),
    "no-objective": lambda d: d.update(objectives=[]),
    "morris-r-1": lambda d: d["phases"][0].update(morris_r=1),
    "points-0": lambda d: d["phases"][1].update(points=0),
    "solve-budget-0": lambda d: d.update(solve_budget=0),
    "plateau-0": lambda d: d["stopping"].update(hv_plateau_pct=0),
}
# and every field is required
REFUSED |= {f"no-{key}": (lambda d, key=key: d.pop(key)) for key in EXAMPLE}


@pytest.mark.parametrize("change", list(REFUSED.values()), ids=list(REFUSED))
def test_the_model_refuses_what_section_5_does_not_hold(change) -> None:
    with pytest.raises(ValidationError):
        OptimizerConfig.model_validate(_mutated(change))


def test_m2_writes_the_example_with_its_engine_one_objective_and_qlognei() -> None:
    m2 = {"engine": ENGINE_M2, "objectives": ["opex_MUSD_y"]}
    expected = _mutated(lambda d: d.update(m2))
    expected["phases"][2]["acquisition"] = "qLogNEI"
    config = _m2()
    assert config.model_dump(mode="json") == expected
    assert ENGINE_M2 == EXAMPLE["engine"].replace("qlognehvi", "qlognei")
    assert FROM_WORKBOOK == tuple(EXAMPLE["from_workbook"])
    assert OptimizerConfig.model_validate_json(config.model_dump_json()) == config
    assert check_runnable(config) is None


@pytest.mark.parametrize(
    ("sobol_factor", "d", "points"), [(2, 6, 14), (2, 9, 20), (3, 1, 6), (5, 8, 45)]
)
def test_init_points_are_sobol_factor_times_d_plus_one(sobol_factor, d, points) -> None:
    values = dict(sobol_factor=sobol_factor, morris_r=4, solve_budget=77, hv_window=12)
    config = _m2(E4Fields(FILE_ORDER[:d], {}), optimizer_settings(_settings(**values)))
    assert config.phases[1].points == points  # never rounded to a power of two
    assert config.phases[1].rule == f"sobol_factor x (d + 1), d = {d} kept variables"
    assert (config.phases[0].morris_r, config.solve_budget) == (4, 77)
    assert config.stopping.model_dump() == {"hv_plateau_pct": 1.0, "hv_window": 12}
    check_runnable(config)
    # nothing kept, a repeat, a flag on a variable that is not kept
    for kept, scaling in (((), {}), (("a", "a"), {}), (("a",), {"b": "log"})):
        with pytest.raises(ValidationError):
            _m2(E4Fields(kept, scaling))


@pytest.mark.parametrize("count", [1, 2, 3])
def test_check_runnable_refuses_qlognehvi_and_more_than_one_objective(count) -> None:
    objectives = EXAMPLE["objectives"][:count]
    data = _mutated(lambda d: d.update(objectives=objectives))
    configs = [OptimizerConfig.model_validate(data)]
    configs += [_m2(objectives=objectives)] if count > 1 else []
    for config in configs:  # qLogNEHVI (the example's M4 form), or qLogNEI on several
        with pytest.raises(ConfigError) as caught:
            check_runnable(config)
        assert str(caught.value) == QLOGNEHVI_REFUSAL
