"""Tests of E3's configuration (sketch2sim.optim.engine.config): the optimizer settings,
E4's deterministic default and ``optimizer_config.json`` (points 4 and 5 of
``orch_decisions_m_optimizer.md``), on constructed settings, specs and screening results."""

from __future__ import annotations

import copy
import dataclasses
import json
import math
import re
from pathlib import Path

import numpy as np
import pytest
from pydantic import ValidationError

from sketch2sim.optim.engine.config import (
    E4_OFFER,
    ENGINE,
    FOUR_PHASE_UNAVAILABLE,
    FROM_WORKBOOK,
    KEEP_DEFAULT,
    LOG_RATIO,
    NO_METRIC_RULE,
    NO_MU_RULE,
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

# Use the approved example itself so the production serializer cannot track a stale copy.
_SCHEMA_PATH = (
    Path(__file__).resolve().parents[2] / "docs/optimization/MANIFEST_SCHEMAS.md"
)
_SECTION_5 = (
    _SCHEMA_PATH.read_text(encoding="utf-8")
    .split("\n## 5. ", 1)[1]
    .split("\n## 6. ", 1)[0]
)
EXAMPLE_TEXT = _SECTION_5.split("```json\n", 1)[1].split("\n```", 1)[0]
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
ADDED = {
    "backbone_evals_per_run": 30,
    "augmentation_delta": 0.001,
    "cap_fraction_capex": 0.5,
    "cobyqa_radius_init": 0.1,
    "cobyqa_radius_final": 0.001,
}
SHIPPED |= ADDED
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
    assert dataclasses.astuple(s) == (
        400,
        10,
        2,
        2.0,
        30,
        3,
        30,
        0.001,
        0.5,
        0.1,
        0.001,
    )
    assert [type(v) for v in dataclasses.astuple(s)] == [
        int,
        int,
        int,
        float,
        int,
        int,
        int,
        float,
        float,
        float,
        float,
    ]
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


def test_the_shipped_workbook_supplies_the_five_backbone_settings(tmp_path) -> None:
    from openpyxl import load_workbook

    from sketch2sim.optim.settings import (
        TEMPLATE_PATH,
        load_settings,
        settings_identity_sha256,
        settings_sha256,
    )

    workbook = load_workbook(TEMPLATE_PATH)
    sheet = workbook["run"]
    run_name = next(row for row in sheet.iter_rows() if row[0].value == "run_name")
    run_name[1].value = "four_phase_fixture"
    named_copy = tmp_path / "settings.xlsx"
    workbook.save(named_copy)
    workbook.close()
    resolved = load_settings(named_copy).data
    settings = optimizer_settings(resolved)
    assert {name: getattr(settings, name) for name in ADDED} == ADDED
    identity = settings_identity_sha256(resolved)

    def config(data):
        return build_config(
            optimizer_settings(data),
            E4Fields(("x",), {}),
            EXAMPLE["objectives"],
            EXAMPLE["outcome_constraints"],
            settings_sha256(data),
        ).model_dump(mode="json")

    baseline = config(resolved)
    changed = {
        "seed": 73,
        "backbone_evals_per_run": 12,
        "augmentation_delta": 0.03,
        "cap_fraction_capex": 0.25,
        "cobyqa_radius_init": 0.2,
        "cobyqa_radius_final": 0.0005,
    }
    for name, value in changed.items():
        edited = copy.deepcopy(resolved)
        edited["optimizer"][name]["value"] = value
        assert getattr(optimizer_settings(edited), name) == value
        assert settings_identity_sha256(edited) != identity
        new = config(edited)
        assert new["settings_sha256"] != baseline["settings_sha256"]
        if name in ("seed", "cobyqa_radius_init", "cobyqa_radius_final"):
            assert new == baseline | {"settings_sha256": new["settings_sha256"]}


@pytest.mark.parametrize(
    "key,value",
    [
        ("backbone_evals_per_run", 0),
        ("backbone_evals_per_run", 1.5),
        ("backbone_evals_per_run", True),
        ("augmentation_delta", 0),
        ("augmentation_delta", math.inf),
        ("augmentation_delta", True),
        ("cap_fraction_capex", 0),
        ("cap_fraction_capex", 1),
        ("cap_fraction_capex", math.nan),
        ("cobyqa_radius_init", 0),
        ("cobyqa_radius_init", 1.01),
        ("cobyqa_radius_final", 0),
        ("cobyqa_radius_final", 0.1),
        ("cobyqa_radius_final", 0.2),
    ],
)
def test_invalid_backbone_inputs_name_the_setting(key, value) -> None:
    with pytest.raises(ConfigError, match=key):
        optimizer_settings(_settings(**{key: value}))
    with pytest.raises(ConfigError, match=key):
        dataclasses.replace(OptimizerSettings(400, 10, 2, 1.0, 30, 0), **{key: value})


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


@pytest.mark.parametrize(
    ("lower_text", "upper_text"),
    [
        ("0.07", "0.7"),  # binary multiplication rounds the threshold up
        ("0.09", "0.9"),  # binary multiplication rounds it down
        ("0.03", "0.3"),
        ("7e-5", "7e-4"),
        ("7.3e-300", "7.3e-299"),
        ("7.3e299", "7.3e300"),
        ("1.7e307", "1.7e308"),
        ("5e-324", "5e-323"),  # smallest positive binary64 lower bound
    ],
)
def test_the_decimal_decade_and_its_adjacent_parsed_floats(
    lower_text, upper_text
) -> None:
    lower, upper = json.loads(f"[{lower_text}, {upper_text}]")
    bounds = {
        "below": (lower, math.nextafter(upper, -math.inf)),
        "threshold": (lower, upper),
        "above": (lower, math.nextafter(upper, math.inf)),
    }
    spec = _spec(tuple(bounds), bounds)
    flags = {"threshold": "log", "above": "log"}
    assert log_flags(spec, tuple(bounds)) == flags
    assert default_e4(_result(dict.fromkeys(bounds, 1.0)), spec).scaling == flags


def test_exact_decade_uses_the_available_parsed_bounds() -> None:
    alias, threshold = json.loads("[0.69999999999999999, 0.7]")
    assert alias == threshold  # the JSON parser has already lost the difference
    lower = json.loads("0.07")
    bounds = {
        "alias": (lower, alias),
        "closest_below": (lower, math.nextafter(threshold, -math.inf)),
    }
    spec = _spec(tuple(bounds), bounds)
    assert log_flags(spec, spec.searched) == {"alias": "log"}


def test_an_existing_linear_e4_record_is_reused_at_a_decimal_decade() -> None:
    spec = _spec(("purge",), {"purge": (0.07, 0.7)})
    assert default_e4(_result({"purge": 1.0}), spec).scaling == {"purge": "log"}
    stored = {
        "active_variables": ["purge"],
        "scaling": {},
        "source": "default",
        "rules": {},
    }
    e4 = E4Fields.from_json(stored)
    config = build_config(
        optimizer_settings(_settings()), e4, EXAMPLE["objectives"], (), "c" * 64
    )
    assert e4.as_json() == stored and config.scaling == {}
    assert OptimizerConfig.model_validate_json(config.model_dump_json()) == config


def test_decade_extremes_preserve_the_positive_and_finite_bound_rules() -> None:
    maximum = float.fromhex("0x1.fffffffffffffp+1023")
    bounds = {
        "overflowing_product": (2e307, maximum),
        "extreme_span": (math.ulp(0.0), maximum),
        "zero": (0.0, maximum),
        "negative": (-maximum, maximum),
    }
    spec = _spec(tuple(bounds), bounds)
    assert log_flags(spec, spec.searched) == {"extreme_span": "log"}
    for invalid in (
        (1, 1),
        (4, 2),
        (0.07, math.inf),
        (math.nan, 0.7),
        (-math.inf, 1.0),
    ):
        with pytest.raises(
            ValueError, match="bounds must be finite with lower < upper"
        ):
            _spec(("invalid",), {"invalid": invalid})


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


def _four_phase(e4=None, settings=None, objectives=None):
    scaling = {"purge": "log", "T101_P": "linear"}
    e4 = e4 or E4Fields(tuple(EXAMPLE["active_variables"]), scaling)
    settings = settings or optimizer_settings(_settings())
    ids = EXAMPLE["objectives"] if objectives is None else objectives
    return build_config(settings, e4, ids, EXAMPLE["outcome_constraints"], "…")


def test_the_builder_and_model_match_the_live_section_5_example() -> None:
    config = _four_phase()
    assert config.model_dump(mode="json") == EXAMPLE
    assert (config.engine, config.from_workbook) == (ENGINE, FROM_WORKBOOK)
    assert OptimizerConfig.model_validate_json(EXAMPLE_TEXT) == config
    assert OptimizerConfig.model_validate_json(config.model_dump_json()) == config


REFUSED = {
    "unknown-field": lambda d: d.update(acquisition="qLogNEI"),
    "unknown-phase-field": lambda d: d["phases"][2].update(batch_size=1),
    "scaling-inactive": lambda d: d["scaling"].update(R101_L="log"),
    "scaling-not-log": lambda d: d["scaling"].update(purge="linear"),
    "extra-phase": lambda d: d["phases"].append(copy.deepcopy(d["phases"][2])),
    "phases-out-of-order": lambda d: d["phases"].reverse(),
    "q-2": lambda d: d["phases"][3].update(q=2),
    "acquisition-qEI": lambda d: d["phases"][3].update(acquisition="qEI"),
    "not-sequential": lambda d: d.update(sequential=False),
    "no-active-variable": lambda d: d.update(active_variables=[], scaling={}),
    "active-variables-repeat": lambda d: d["active_variables"].append("purge"),
    "no-objective": lambda d: d.update(objectives=[]),
    "old-engine": lambda d: d.update(
        engine="screening -> sobol -> trust_region_qlognei"
    ),
    "missing-backbone": lambda d: d["phases"].pop(2),
    "reordered-subproblems": lambda d: d["phases"][2]["runs"].reverse(),
    "invalid-cap": lambda d: d["phases"][2]["runs"].__setitem__(
        3, "min opex_MUSD_y | capex_MUSD <= ideal + 1 range"
    ),
    "four-runs": lambda d: d["phases"][2]["runs"].pop(),
    "wrong-solver": lambda d: d["phases"][2].update(solver="cobyla"),
    "delta-zero": lambda d: d["phases"][2].update(augmentation_delta=0),
    "delta-infinite": lambda d: d["phases"][2].update(augmentation_delta=math.inf),
    "zero-calls": lambda d: d["phases"][2].update(backbone_evals_per_run=0),
    "changed-failure-action": lambda d: d["phases"][2].update(
        on_hidden_failure="retry"
    ),
    "invalid-settings-digest": lambda d: d.update(settings_sha256="broken"),
    "infinite-plateau": lambda d: d["stopping"].update(hv_plateau_pct=math.inf),
    "changed-normalization": lambda d: d["phases"][2].update(normalization="raw"),
    "no-classifier": lambda d: d["phases"][3].update(classifier="off"),
    "blank-variable": lambda d: d["active_variables"].append(" "),
    "one-objective-acquisition": lambda d: d["phases"][3].update(acquisition="qLogNEI"),
    "missing-workbook-key": lambda d: d["from_workbook"].remove("seed"),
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


def test_backbone_settings_and_case_constraints_are_taken_from_the_inputs() -> None:
    settings = optimizer_settings(
        _settings(
            backbone_evals_per_run=18,
            augmentation_delta=0.02,
            cap_fraction_capex=0.375,
            cobyqa_radius_init=0.2,
            cobyqa_radius_final=0.01,
            seed=73,
        )
    )
    e4 = E4Fields(("x",), {})
    config = build_config(
        settings, e4, EXAMPLE["objectives"], ("purity_min",), "c" * 64
    )
    backbone = config.phases[2]
    assert (backbone.backbone_evals_per_run, backbone.augmentation_delta) == (18, 0.02)
    assert backbone.runs[3] == "min opex_MUSD_y | capex_MUSD <= ideal + 0.375 range"
    assert (config.outcome_constraints, config.settings_sha256) == (
        ("purity_min",),
        "c" * 64,
    )
    assert (
        settings.cobyqa_radius_init,
        settings.cobyqa_radius_final,
        settings.seed,
    ) == (0.2, 0.01, 73)
    assert set(config.model_dump(mode="json")["phases"][2]) == set(EXAMPLE["phases"][2])


@pytest.mark.parametrize(
    ("sobol_factor", "d", "points"), [(2, 6, 14), (2, 9, 20), (3, 1, 6), (5, 8, 45)]
)
def test_init_points_are_sobol_factor_times_d_plus_one(sobol_factor, d, points) -> None:
    values = dict(sobol_factor=sobol_factor, morris_r=4, solve_budget=77, hv_window=12)
    config = _four_phase(
        E4Fields(FILE_ORDER[:d], {}), optimizer_settings(_settings(**values))
    )
    assert config.phases[1].points == points  # never rounded to a power of two
    assert config.phases[1].rule == f"sobol_factor x (d + 1), d = {d} kept variables"
    assert (config.phases[0].morris_r, config.solve_budget) == (4, 77)
    assert config.stopping.model_dump() == {"hv_plateau_pct": 1.0, "hv_window": 12}
    # nothing kept, a repeat, a flag on a variable that is not kept
    for kept, scaling in (((), {}), (("a", "a"), {})):
        with pytest.raises(ValidationError):
            _four_phase(E4Fields(kept, scaling))


@pytest.mark.parametrize("with_config", [False, True])
def test_standalone_helper_directs_dispatch_to_the_correct_entry_points(
    with_config,
) -> None:
    with pytest.raises(ConfigError) as caught:
        if with_config:
            check_runnable(_four_phase())
        else:
            check_runnable()
    message = str(caught.value)
    assert message == FOUR_PHASE_UNAVAILABLE
    assert "run_search" in message and "analytical harness" in message
    assert "unresolved decisions" in message and "not implemented" not in message


@pytest.mark.parametrize(
    "ids",
    [
        ["opex_MUSD_y"],
        ["capex_MUSD", "opex_MUSD_y", "opex_MUSD_y"],
        ["opex_MUSD_y", "capex_MUSD", "co2e_kg_t"],
        ["f1", "f2", "f3"],
    ],
)
def test_the_physical_objective_ids_fix_the_subproblem_roles(ids) -> None:
    with pytest.raises(ValidationError, match="requires these objectives in order"):
        _four_phase(objectives=ids)
    with pytest.raises(ValidationError, match="requires these objectives in order"):
        OptimizerConfig.model_validate(EXAMPLE | {"objectives": ids})


@pytest.mark.parametrize("scaling", [{"b": "log"}, {"b": "linear"}, {"a": "other"}])
def test_e4_cannot_override_an_unkept_variable_or_scaling_method(scaling) -> None:
    with pytest.raises(ConfigError, match="E4 scaling"):
        _four_phase(E4Fields(("a",), scaling))


def test_a_bare_string_cannot_become_a_list_of_active_variable_ids() -> None:
    with pytest.raises(ConfigError, match="active_variables"):
        _four_phase(E4Fields("purge", {}))


def test_a_bare_constraint_id_is_not_split_into_letters() -> None:
    with pytest.raises(ConfigError, match="outcome_constraints"):
        build_config(
            optimizer_settings(_settings()),
            E4Fields(("x",), {}),
            EXAMPLE["objectives"],
            "purity_min",
            "c" * 64,
        )


@pytest.mark.parametrize(
    ("count", "rule"),
    [
        (14, "other"),
        (14, "sobol_factor x (d + 1), d = 7 kept variables"),
        (1, EXAMPLE["phases"][1]["rule"]),
        (6, EXAMPLE["phases"][1]["rule"]),
        (13, EXAMPLE["phases"][1]["rule"]),
        (15, EXAMPLE["phases"][1]["rule"]),
    ],
)
def test_sobol_reader_cross_checks_the_kept_dimension_and_positive_factor(count, rule):
    document = _mutated(lambda data: data["phases"][1].update(points=count, rule=rule))
    with pytest.raises(ValidationError, match="Sobol"):
        OptimizerConfig.model_validate_json(json.dumps(document))


@pytest.mark.parametrize("factor", [1, 3, 8, 2**53 + 1])
def test_sobol_reader_accepts_any_positive_integer_factor(factor) -> None:
    d = len(EXAMPLE["active_variables"])
    count = factor * (d + 1)
    document = _mutated(lambda data: data["phases"][1].update(points=count))
    assert (
        OptimizerConfig.model_validate_json(json.dumps(document)).phases[1].points
        == count
    )


def test_current_analytical_predecessor_preserves_the_parked_sobol_record(
    tmp_path,
) -> None:
    from sketch2sim.optim.engine.harness.runner import run_single_objective

    run_single_objective("branin_c20", seed=0, budget_per_variable=2, out=tmp_path)
    project_root = _SCHEMA_PATH.parents[2]
    historical = (
        project_root
        / "tests/optim/fixtures/benchmarks_m2/branin_c20/qlognei_b25/seed_0/optimizer_config.json"
    )
    archived = json.loads(historical.read_text(encoding="utf-8"))
    actual = json.loads(
        (tmp_path / "optimizer_config.json").read_text(encoding="utf-8")
    )
    assert [phase["name"] for phase in actual["phases"]] == [
        "screening",
        "init",
        "bayes",
    ]
    assert (
        actual["phases"][1]
        == archived["phases"][1]
        == {
            "name": "init",
            "design": "sobol",
            "points": 6,
            "rule": "sobol_factor x (d + 1), d = 2 kept variables",
        }
    )
    assert (
        actual["phases"][2]["acquisition"]
        == archived["phases"][2]["acquisition"]
        == "qLogNEI"
    )
    with pytest.raises(ValidationError):
        OptimizerConfig.model_validate(actual)
