"""Tests of the CSTR PID tuning problem of the M2 harness
(sketch2sim.optim.engine.harness.cstr_pid).

The independent check integrates the same equations, written again here from the
repository's ``CSTR_PID.py`` (OptiMaL-PSE-Lab/DDO-4-ChemEng at commit
23331e55584070387e5e50fe2ba9440459ed6cab) with the PID laws in matrix form, by SciPy's
DOP853 at rtol = atol = 1e-12 in place of odeint at its default tolerances.
"""

from __future__ import annotations

import math

import numpy as np
import pytest

from sketch2sim.optim.engine.harness import cstr_pid
from sketch2sim.optim.engine.harness.cstr_pid import (
    BASE_POINT,
    BOUNDS_K,
    CSTR_PID,
    FIN_MAX,
    FIN_MIN,
    INERT_GAINS,
    INITIAL_STATE,
    LOWER,
    PROBLEMS,
    REPOSITORY_START,
    TC_MAX,
    TC_MIN,
    UPPER,
    CstrPidProblem,
    SimulationFailure,
    pid_outputs,
    simulate,
    t_setpoint,
    time_grid,
)
from sketch2sim.optim.engine.harness.problems import OBJECTIVE_ID, Outcome, all_problems
from sketch2sim.optim.engine.problems import ProblemError
from sketch2sim.optim.engine.space import ObjectiveSpec

TEST_GAINS = (
    -0.17, 0.2, 0.09, 1.53, 0.34, -1.71, 0.2, -0.05, 0.2, 0.05, 0.18, 0.15, -0.02, -0.15,
    -0.07, 0.77, 0.3, -0.13, 0.14, 0.44, 0.08, 0.14, -0.3, 0.14, 0.22, 0.24, 0.22, -0.07,
    -0.21, 6.23, 0.23, -1.95,
)  # fmt: skip
"""A gain vector of the box with every gain nonzero; Tc is inside its limits over 55 of
the 100 intervals and Fin over 83, and the run is well conditioned."""

# -- the repository's model, written again (CSTR_PID.py: __init__, cstr, PID) --------------

_X0 = (0.87725294608097, 0.0, 0.0, 324.475443431599, 100.0)
_T_FEED, _CA_FEED, _F_OUT, _RHO, _CP, _UA = 350.0, 1.0, 100.0, 1000.0, 0.239, 5e4
_DH_AB, _ER_AB, _K0_AB = 5e4, 8750.0, 7.2e10
_DH_BC, _ER_BC, _K0_BC = 5e4, 10750.0, 8.2e10
_PID_ORDER = (1, 3, 0, 2, 4)  # Cb, T, Ca, Cc, V
_FINE_TOL = 1e-12
_REL_TOL = 1e-6


def _rhs(t, y, tc, fin):
    ca, cb, cc, temp, vol = y
    ra = _K0_AB * np.exp(-_ER_AB / temp) * ca
    rb = _K0_BC * np.exp(-_ER_BC / temp) * cb
    heat = _RHO * _CP
    return [
        (fin * _CA_FEED - _F_OUT * ca) / vol - ra,
        ra - rb - _F_OUT * cb / vol,
        rb - _F_OUT * cc / vol,
        fin / vol * (_T_FEED - temp)
        + (_DH_AB * ra + _DH_BC * rb) / heat
        + _UA * (tc - temp) / (vol * heat),
        fin - _F_OUT,
    ]


def _fine_objective(gains) -> float:
    from scipy.integrate import solve_ivp

    k = np.asarray(gains, dtype=float).reshape(2, 16)
    t = np.linspace(0.0, 30.0, 101)
    x = np.array(_X0)
    history = np.array([[_X0[0], 290.0, _X0[2], 97.0, _X0[4]]])
    rows, tcs, fins = [], [], []
    for i in range(100):
        setpoint = np.array([x[0], 0.2, x[2], 330.0 if i < 50 else 325.0, x[4]])
        e, total, last = setpoint - x, history.sum(axis=0), history[-1]
        terms = np.array([(e[s], total[s], e[s] - last[s]) for s in _PID_ORDER]).ravel()
        fin_terms = terms.copy()
        fin_terms[:3] = (e[0], total[0], e[1] - last[0])  # Fin's Cb term, as there
        tc = float(np.clip(k[0, :15] @ terms + k[0, 15], 290.0, 302.0))
        fin = float(np.clip(k[1, :15] @ fin_terms + k[1, 15], 97.0, 105.0))
        solution = solve_ivp(
            _rhs,
            (t[i], t[i + 1]),
            x,
            method="DOP853",
            rtol=_FINE_TOL,
            atol=_FINE_TOL,
            args=(tc, fin),
        )
        assert solution.success, solution.message
        x = np.maximum(solution.y[:, -1], 0.0)
        rows.append(setpoint - x)
        history = np.array(rows)
        tcs.append(tc)
        fins.append(fin)
    tracking = np.abs(history[:, 3]).sum()
    moves = (np.diff(tcs) ** 2 / 12.0**2 + np.diff(fins) ** 2 / 8.0**2).sum() / 50.0
    return float(tracking + moves)


# -- the objective --------------------------------------------------------------------------


@pytest.mark.parametrize("gains", [BASE_POINT, TEST_GAINS], ids=["base", "test"])
def test_the_objective_matches_an_independent_fine_integration(gains):
    pytest.importorskip("scipy.integrate")
    outcome = CSTR_PID.evaluate(np.asarray(gains))
    assert outcome.crashed is False
    assert outcome.objectives[OBJECTIVE_ID] == pytest.approx(
        _fine_objective(gains), rel=_REL_TOL
    )


def test_a_trajectory_holds_the_grid_the_setpoints_and_the_objective_parts():
    pytest.importorskip("scipy.integrate")
    run = simulate(TEST_GAINS)
    assert np.array_equal(run.t, np.linspace(0.0, 30.0, 101))
    assert run.states.shape == (101, 5) and run.tc.shape == run.fin.shape == (100,)
    assert tuple(run.states[0]) == INITIAL_STATE
    assert np.all(run.states >= 0.0)
    assert np.array_equal(
        run.t_error, np.array([t_setpoint(i) for i in range(100)]) - run.states[1:, 3]
    )
    assert run.tracking == float(np.sum(np.abs(run.t_error)))
    moves = (np.diff(run.tc) ** 2 / 144.0 + np.diff(run.fin) ** 2 / 64.0) / 50.0
    assert run.moves == float(np.sum(moves))
    assert run.objective == run.tracking + run.moves
    assert CSTR_PID.evaluate(np.asarray(TEST_GAINS)).objectives == {
        OBJECTIVE_ID: run.objective
    }


def test_the_time_grid_and_the_setpoint_schedule():
    assert np.array_equal(time_grid(), np.linspace(0.0, 30.0, 101))
    assert [t_setpoint(i) for i in range(100)] == [330.0] * 50 + [325.0] * 50


# -- the PID laws and the clipping ------------------------------------------------------------

_ERROR = (0.5, 0.25, 0.75, 2.0, 1.5)  # Ca, Cb, Cc, T, V
_SUM = (1.0, 0.5, 0.25, 3.0, 2.0)
_LAST = (0.125, 0.0625, 0.375, 1.0, 0.5)
_TC_TERMS = (0.25, 0.5, 0.1875, 2.0, 3.0, 1.0, 0.5, 1.0, 0.375, 0.75, 0.25, 0.375)
_TC_TERMS += (1.5, 2.0, 1.0)
_FIN_TERMS = (0.5, 1.0, 0.125) + _TC_TERMS[3:]  # Fin's Cb term reads Ca's columns
_TC_BIAS, _FIN_BIAS = 296.0, 101.0


@pytest.mark.parametrize("j", range(15))
def test_each_gain_multiplies_its_term(j):
    gains = [0.0] * 32
    gains[15], gains[31] = _TC_BIAS, _FIN_BIAS
    tc_gains, fin_gains = list(gains), list(gains)
    tc_gains[j] = 1.0
    fin_gains[16 + j] = 1.0
    assert pid_outputs(tc_gains, _ERROR, _SUM, _LAST) == (
        _TC_BIAS + _TC_TERMS[j],
        _FIN_BIAS,
    )
    assert pid_outputs(fin_gains, _ERROR, _SUM, _LAST) == (
        _TC_BIAS,
        _FIN_BIAS + _FIN_TERMS[j],
    )


def test_the_two_outputs_are_clipped_to_their_limits():
    gains = [0.0] * 32
    gains[15], gains[31] = 1000.0, 1000.0
    assert pid_outputs(gains, _ERROR, _SUM, _LAST) == (TC_MAX, FIN_MAX)
    gains[15], gains[31] = -1000.0, -1000.0
    assert pid_outputs(gains, _ERROR, _SUM, _LAST) == (TC_MIN, FIN_MIN)
    assert (TC_MIN, TC_MAX, FIN_MIN, FIN_MAX) == (290.0, 302.0, 97.0, 105.0)


def test_the_clipping_over_whole_runs():
    pytest.importorskip("scipy.integrate")
    base = simulate(BASE_POINT)
    assert set(base.tc.tolist()) == {290.0} and set(base.fin.tolist()) == {97.0}
    assert base.moves == 0.0
    for bias, tc, fin in ((1000.0, 302.0, 105.0), (-1000.0, 290.0, 97.0)):
        gains = [0.0] * 32
        gains[15], gains[31] = bias, bias
        run = simulate(gains)
        assert set(run.tc.tolist()) == {tc} and set(run.fin.tolist()) == {fin}
    gains = [0.0] * 32
    gains[15], gains[31] = _TC_BIAS, _FIN_BIAS
    run = simulate(gains)
    assert set(run.tc.tolist()) == {_TC_BIAS} and set(run.fin.tolist()) == {_FIN_BIAS}
    run = simulate(TEST_GAINS)
    assert run.tc.min() == TC_MIN and run.tc.max() < TC_MAX
    assert np.any((run.tc > TC_MIN) & (run.tc < TC_MAX))
    assert run.fin.min() == FIN_MIN and run.fin.max() == FIN_MAX
    assert np.any((run.fin > FIN_MIN) & (run.fin < FIN_MAX))


def test_the_first_interval_reads_the_repository_starting_row():
    pytest.importorskip("scipy.integrate")
    gains = [0.0] * 32
    gains[1], gains[15] = 1.0, 6.0  # KiCbT: sum(H[:, Cb]) is Tc's lower limit, 290
    gains[20], gains[31] = 1.0, 3.0  # KiTF: sum(H[:, T]) is Fin's lower limit, 97
    run = simulate(gains)
    assert run.tc[:3].tolist() == [296.0, 290.0, 290.0]
    assert run.fin[:3].tolist() == [100.0, 97.0, 97.0]


def test_the_inert_gains_never_act():
    pytest.importorskip("scipy.integrate")
    assert INERT_GAINS == ("x7", "x10", "x13", "x17", "x23", "x26", "x29")
    reference = simulate(TEST_GAINS)
    for gain in INERT_GAINS:
        gains = list(TEST_GAINS)
        gains[int(gain[1:]) - 1] = 7.0
        run = simulate(gains)
        assert run.objective == reference.objective
        assert np.array_equal(run.tc, reference.tc)
        assert np.array_equal(run.fin, reference.fin)
    gains = list(TEST_GAINS)
    gains[17] += 0.5  # x18, KiCbF, acts
    assert simulate(gains).objective != reference.objective


# -- the bounds and the base point -------------------------------------------------------------


def test_the_bounds_are_the_box_of_the_benchmark_runs_and_the_base_is_its_centre():
    assert LOWER == (-7.0,) * 32 and UPPER == (7.0,) * 32
    assert (CSTR_PID.lower, CSTR_PID.upper) == (LOWER, UPPER)
    assert BASE_POINT == (0.0,) * 32 == CSTR_PID.base_point
    assert BASE_POINT == tuple((lo + up) / 2 for lo, up in zip(LOWER, UPPER))
    assert all(lo <= b <= up for lo, b, up in zip(LOWER, BASE_POINT, UPPER))


def test_bounds_k_and_the_repository_start_are_recorded():
    pid, signed = (0.0, 5.0), (-2.0, 2.0)
    assert BOUNDS_K == (
        (pid,) * 6 + (signed,) * 9 + ((0.0, 290.0),)
        + (pid,) * 6 + (signed,) * 9 + ((0.0, 97.0),)
    )  # fmt: skip
    assert len(REPOSITORY_START) == 32
    outside = [i + 1 for i, v in enumerate(REPOSITORY_START) if not -7.0 <= v <= 7.0]
    assert outside == [16, 32]
    assert all(lo <= v <= up for v, (lo, up) in zip(REPOSITORY_START, BOUNDS_K))
    with pytest.raises(ProblemError, match="outside the bounds"):
        CstrPidProblem(base_point=REPOSITORY_START)
    other = CstrPidProblem(
        lower=tuple(lo for lo, _ in BOUNDS_K),
        upper=tuple(up for _, up in BOUNDS_K),
        base_point=REPOSITORY_START,
    )
    assert other.spec().held["x16"] == 183.520459


# -- determinism and the crash path --------------------------------------------------------


def test_an_evaluation_is_deterministic_and_draws_no_random_number():
    pytest.importorskip("scipy.integrate")
    first = CSTR_PID.evaluate(np.asarray(TEST_GAINS))
    before = np.random.get_state()
    second = CstrPidProblem().evaluate(np.asarray(TEST_GAINS))
    after = np.random.get_state()
    assert first == second
    assert np.array_equal(before[1], after[1]) and before[2:] == after[2:]


def test_an_integration_odeint_reports_as_failed_is_a_crash():
    pytest.importorskip("scipy.integrate")
    with pytest.raises(SimulationFailure, match="interval 0: ODEintWarning"):
        simulate(BASE_POINT, mxstep=1)
    outcome = CstrPidProblem(mxstep=1).evaluate(np.asarray(BASE_POINT))
    assert outcome == Outcome(True)
    assert outcome.objective is None and outcome.objectives is None
    assert outcome.slacks is None and outcome.scaled_slacks is None


def test_a_state_that_is_not_finite_is_a_crash(monkeypatch):
    scipy_integrate = pytest.importorskip("scipy.integrate")

    def nan_odeint(func, y0, t, args=(), **kwargs):
        return np.full((len(t), len(y0)), np.nan)

    monkeypatch.setattr(scipy_integrate, "odeint", nan_odeint)
    with pytest.raises(SimulationFailure, match="interval 0 is not finite"):
        simulate(BASE_POINT)
    assert CSTR_PID.evaluate(np.asarray(BASE_POINT)) == Outcome(True)


def test_an_arithmetic_error_in_the_model_is_a_crash_and_nothing_else_is(monkeypatch):
    pytest.importorskip("scipy.integrate")

    def overflow(state, t, tc, fin):
        raise OverflowError("math range error")

    def wrong(state, t, tc, fin):
        raise TypeError("a bug")

    monkeypatch.setattr(cstr_pid, "reactor_rhs", overflow)
    assert CSTR_PID.evaluate(np.asarray(BASE_POINT)) == Outcome(True)
    monkeypatch.setattr(cstr_pid, "reactor_rhs", wrong)
    with pytest.raises(TypeError, match="a bug"):
        CSTR_PID.evaluate(np.asarray(BASE_POINT))


def test_a_point_of_the_wrong_shape_or_not_finite_is_refused():
    with pytest.raises(ProblemError, match="shape"):
        simulate(np.zeros(31))
    with pytest.raises(ProblemError, match="finite"):
        simulate(np.full(32, np.nan))
    with pytest.raises(ProblemError, match="32 gains"):
        pid_outputs([0.0] * 31, _ERROR, _SUM, _LAST)


# -- the harness protocol --------------------------------------------------------------------


def test_spec_names_x1_to_x32_on_the_box_at_the_base_point():
    spec = CSTR_PID.spec()
    ids = tuple(f"x{i}" for i in range(1, 33))
    assert tuple(c.id for c in spec.candidates) == ids == spec.searched
    assert all(
        (c.lower, c.upper, c.initial, c.searched) == (-7.0, 7.0, 0.0, True)
        for c in spec.candidates
    )
    assert spec.objectives == (ObjectiveSpec(OBJECTIVE_ID, "min"),)
    assert spec.gp_slacks == () and spec.purity_min is None
    assert spec.held == dict.fromkeys(ids, 0.0)


def test_an_outcome_is_unconstrained():
    pytest.importorskip("scipy.integrate")
    outcome = CSTR_PID.evaluate(np.asarray(BASE_POINT))
    assert outcome.crashed is False
    assert outcome.slacks == {} and outcome.scaled_slacks == {}
    assert outcome.slack_maps() == ({}, {})
    assert set(outcome.metrics()) == {OBJECTIVE_ID}
    assert math.isfinite(outcome.metrics()[OBJECTIVE_ID])


def test_problems_registers_cstr_pid_and_all_problems_finds_it():
    assert PROBLEMS == {"cstr_pid": CSTR_PID}
    assert (CSTR_PID.name, CSTR_PID.dim) == ("cstr_pid", 32)
    assert math.isnan(CSTR_PID.optimum)
    assert all_problems()["cstr_pid"] is CSTR_PID


def test_the_stand_in_stores_the_base_row_and_refuses_x_outside_the_box():
    pytest.importorskip("scipy.integrate")
    from sketch2sim.optim.engine.harness.standin import StandInEvaluator
    from sketch2sim.optim.evaluator import EvaluatorError, Request, is_feasible

    standin = StandInEvaluator(CSTR_PID, solve_budget=2)
    row = standin.evaluate(Request(standin.spec.held, "base")).row
    assert row["gate"] == {
        "status": "ok",
        "failure_label": None,
        "slacks": {},
        "scaled_slacks": {},
        "slack_errors": {},
    }
    assert row["metrics"] == CSTR_PID.evaluate(np.asarray(BASE_POINT)).objectives
    assert is_feasible(row)
    outside = dict(standin.spec.held, x16=REPOSITORY_START[15])
    with pytest.raises(EvaluatorError, match="outside its bounds"):
        standin.evaluate(Request(outside, "init"))
