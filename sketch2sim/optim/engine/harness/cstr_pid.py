"""Source. The repository was read on 2026-11-28, read only; nothing of it is imported or
run here, and this module is written on its own:

* OptiMaL-PSE-Lab, ``DDO-4-ChemEng`` (https://github.com/OptiMaL-PSE-Lab/DDO-4-ChemEng),
  commit ``23331e55584070387e5e50fe2ba9440459ed6cab``, folder
  ``Benchmarking/01_unconstrained``: ``CSTR_PID.py`` (``CSTRSimulation``: ``__init__``,
  ``cstr``, ``PID``, ``J_ControlCSTR``), ``test_function.py`` (``Test_function``, its
  ``cstr_pid_f`` branch), ``utils.py`` (``ML4CE_uncon_eval``, line 143), the notebook
  ``04_CSTR_PID_uncon_quantitative_benchmarking.ipynb`` (zero-based cell 0 and the
  stored run displayed in cell 6) and, for their start points, the solver wrappers that notebook runs
  (``Scipy_opt_algs.py``, ``COBYQA.py``, ``CUATRO.py``, ``pySOT_opt_algs.py``,
  ``opt_GPyOpt.py``, ``TuRBO.py``, ``ScikitQuant_opt_algs.py``).
* van de Berg, D., Savage, T., Petsagkourakis, P., Zhang, D., Shah, N. & del
  Rio-Chanona, E. A., "Data-driven optimization for process systems engineering
  applications", *Chem. Eng. Sci.* 248 (2022) 117135.
* Neufang, M., Pajak, E., van de Berg, D., Lee, Y. S. & del Rio Chanona, E. A.,
  "Surrogate-based optimization techniques for process systems engineering",
  arXiv:2412.13948 (2024), the paper the repository's README links.

The rules; each is the repository's unless it says "ours":

Every
operation is the repository's, in its order, on Python floats, with ``math.exp`` in
place of ``numpy.exp`` (ours; at nine points checked on 2026-11-28 the objective came
out the same to the last bit with either).
Where the outputs
oscillate, the objective depends on these tolerances (ours, 2026-11-28): at the six
of 300 random points of the box whose outputs left their limits most often, it
differed from a DOP853 integration at rtol = atol = 1e-12 by 3 to 17 %; at the base
point and at the tests' point, by about 1e-8.
9. **The base point** (ours): 0 for every gain, the centre of the box.
11. **A crash** (ours): an integration ``odeint`` reports as failed (its
    ``ODEintWarning``), an arithmetic error in the model, or a state, output or
    objective that is not finite is ``Outcome(crashed=True)``: no objective, no slack.
12. **The outcome** (ours): unconstrained, so ``slacks`` and ``scaled_slacks`` are empty
    and the objective is ``objectives["f"]``; the spec lists no GP slack.
"""

from __future__ import annotations

import math
import warnings
from collections.abc import Sequence
from dataclasses import dataclass, field

import numpy as np

from sketch2sim.optim.engine.harness.problems import OBJECTIVE_ID, Outcome
from sketch2sim.optim.engine.problems import ProblemError
from sketch2sim.optim.engine.space import Candidate, ObjectiveSpec, SearchSpec

__all__ = [
    "BASE_POINT",
    "BOUNDS_K",
    "CSTR_PID",
    "FIN_MAX",
    "FIN_MIN",
    "INERT_GAINS",
    "INITIAL_STATE",
    "LOWER",
    "N_GAINS",
    "N_INTERVALS",
    "PROBLEMS",
    "REPOSITORY_START",
    "TC_MAX",
    "TC_MIN",
    "UPPER",
    "CstrPidProblem",
    "SimulationFailure",
    "Trajectory",
    "pid_outputs",
    "reactor_rhs",
    "simulate",
    "time_grid",
    "t_setpoint",
]

N_STATES = 5
CA, CB, CC, TEMP, VOL = range(N_STATES)

INITIAL_STATE: tuple[float, ...] = (0.87725294608097, 0.0, 0.0, 324.475443431599, 100.0)

FEED_T = 350.0
FEED_CA = 1.0
F_OUT = 100.0
RHO = 1000.0
CP = 0.239
UA = 5e4
MINUS_DH_AB = 5e4
E_OVER_R_AB = 8750.0
K0_AB = 7.2e10
MINUS_DH_BC = 5e4
E_OVER_R_BC = 10750.0
K0_BC = 8.2e10

_RISE_AB = MINUS_DH_AB / (RHO * CP)
_RISE_BC = MINUS_DH_BC / (RHO * CP)

T_START = 0.0
T_FINAL = 30.0
N_TIMES = 101
N_INTERVALS = N_TIMES - 1
CB_SETPOINT = 0.2
T_SETPOINT_FIRST = 330.0
T_SETPOINT_SECOND = 325.0
SETPOINT_SWITCH = N_TIMES // 2

TC_MIN = 290.0
TC_MAX = 302.0
FIN_MIN = 97.0
FIN_MAX = 105.0

PID_STATE_ORDER: tuple[int, ...] = (CB, TEMP, CA, CC, VOL)
TERMS_PER_STATE = 3
GAINS_PER_OUTPUT = TERMS_PER_STATE * len(PID_STATE_ORDER) + 1
N_OUTPUTS = 2
N_GAINS = N_OUTPUTS * GAINS_PER_OUTPUT

FIRST_HISTORY_ROW: tuple[float, ...] = (
    INITIAL_STATE[CA],
    TC_MIN,
    INITIAL_STATE[CC],
    FIN_MIN,
    INITIAL_STATE[VOL],
)

INERT_GAINS: tuple[str, ...] = ("x7", "x10", "x13", "x17", "x23", "x26", "x29")

MOVE_SCALE_TC = 12.0
MOVE_SCALE_FIN = 8.0
MOVE_DIVISOR = 50.0

SOLVER_BOUND = 7.0
LOWER: tuple[float, ...] = (-SOLVER_BOUND,) * N_GAINS
UPPER: tuple[float, ...] = (SOLVER_BOUND,) * N_GAINS
BASE_POINT: tuple[float, ...] = (0.0,) * N_GAINS

_BOUNDS_K_CB_T = (0.0, 5.0)
_BOUNDS_K_CA_CC_V = (-2.0, 2.0)
_N_CB_T_GAINS = 6
_N_CA_CC_V_GAINS = 9
BOUNDS_K: tuple[tuple[float, float], ...] = (
    (_BOUNDS_K_CB_T,) * _N_CB_T_GAINS
    + (_BOUNDS_K_CA_CC_V,) * _N_CA_CC_V_GAINS
    + ((0.0, TC_MIN),)
    + (_BOUNDS_K_CB_T,) * _N_CB_T_GAINS
    + (_BOUNDS_K_CA_CC_V,) * _N_CA_CC_V_GAINS
    + ((0.0, FIN_MIN),)
)

REPOSITORY_START: tuple[float, ...] = (
    4.46715341e-05,
    4.99993980e00,
    4.99995537e00,
    2.03103290e00,
    3.00941720e00,
    1.18583680e00,
    1.99993758e00,
    1.99993758e00,
    1.99993758e00,
    1.99993758e00,
    1.99993758e00,
    1.99993758e00,
    1.99993758e00,
    1.99993758e00,
    1.99993758e00,
    1.83520459e02,
    4.99995535e00,
    1.46760347e00,
    2.39717774e00,
    3.14432454e00,
    1.79223282e00,
    8.76534798e-01,
    1.52490607e-01,
    4.08452593e-01,
    -9.30694191e-01,
    -1.39481735e00,
    -6.57091280e-01,
    -1.85731238e00,
    1.85499957e00,
    1.57295435e00,
    -1.54164575e00,
    3.80361850e01,
)

ODEINT_MXSTEP = 0


class SimulationFailure(RuntimeError):
    pass


def time_grid() -> np.ndarray:
    return np.linspace(T_START, T_FINAL, N_TIMES)


def t_setpoint(interval: int) -> float:
    return T_SETPOINT_FIRST if interval < SETPOINT_SWITCH else T_SETPOINT_SECOND


def reactor_rhs(state: np.ndarray, t: float, tc: float, fin: float) -> list[float]:
    ca, cb, cc, temp, vol = state.tolist()
    ra = K0_AB * math.exp(-E_OVER_R_AB / temp) * ca
    rb = K0_BC * math.exp(-E_OVER_R_BC / temp) * cb
    return [
        (fin * FEED_CA - F_OUT * ca) / vol - ra,
        ra - rb - F_OUT * cb / vol,
        rb - F_OUT * cc / vol,
        fin / vol * (FEED_T - temp)
        + _RISE_AB * ra
        + _RISE_BC * rb
        + UA / vol / RHO / CP * (tc - temp),
        fin - F_OUT,
    ]


def _law(
    gains: Sequence[float],
    error: Sequence[float],
    history_sum: Sequence[float],
    history_last: Sequence[float],
    fin_law: bool,
) -> float:
    u = 0.0
    for group, s in enumerate(PID_STATE_ORDER):
        kp, ki, kd = gains[TERMS_PER_STATE * group : TERMS_PER_STATE * (group + 1)]
        k = CA if fin_law and s == CB else s
        u += kp * error[k] + ki * history_sum[k] + kd * (error[s] - history_last[k])
    return u + gains[GAINS_PER_OUTPUT - 1]


def pid_outputs(
    gains: Sequence[float],
    error: Sequence[float],
    history_sum: Sequence[float],
    history_last: Sequence[float],
) -> tuple[float, float]:
    if len(gains) != N_GAINS:
        raise ProblemError(f"the PID laws take {N_GAINS} gains, not {len(gains)}")
    tc = _law(gains[:GAINS_PER_OUTPUT], error, history_sum, history_last, False)
    fin = _law(gains[GAINS_PER_OUTPUT:], error, history_sum, history_last, True)
    return min(max(tc, TC_MIN), TC_MAX), min(max(fin, FIN_MIN), FIN_MAX)


@dataclass(frozen=True, eq=False)
class Trajectory:
    t: np.ndarray = field(repr=False)
    states: np.ndarray = field(repr=False)
    tc: np.ndarray = field(repr=False)
    fin: np.ndarray = field(repr=False)
    t_error: np.ndarray = field(repr=False)
    tracking: float
    moves: float

    @property
    def objective(self) -> float:
        return self.tracking + self.moves


def _gains(x: object) -> list[float]:
    array = np.asarray(x, dtype=float)
    if array.shape != (N_GAINS,):
        raise ProblemError(f"x must have shape ({N_GAINS},), not {array.shape}")
    if not np.all(np.isfinite(array)):
        raise ProblemError("every gain must be finite")
    return array.tolist()


def _finite(values: Sequence[float], what: str) -> None:
    if not all(math.isfinite(v) for v in values):
        raise SimulationFailure(f"{what} is not finite")


def simulate(x: object, *, mxstep: int = ODEINT_MXSTEP) -> Trajectory:
    from scipy.integrate import ODEintWarning, odeint

    gains = _gains(x)
    grid = time_grid()
    state = list(INITIAL_STATE)
    states, tcs, fins, rows = [state], [], [], []
    history_sum = [0.0] * N_STATES
    with warnings.catch_warnings():
        warnings.simplefilter("error", ODEintWarning)
        for i in range(N_INTERVALS):
            setpoint = (state[CA], CB_SETPOINT, state[CC], t_setpoint(i), state[VOL])
            error = [setpoint[s] - state[s] for s in range(N_STATES)]
            if i == 0:
                tc, fin = pid_outputs(
                    gains, error, FIRST_HISTORY_ROW, FIRST_HISTORY_ROW
                )
            else:
                tc, fin = pid_outputs(gains, error, history_sum, rows[-1])
            _finite((tc, fin), f"an output of interval {i}")
            try:
                solution = odeint(
                    reactor_rhs,
                    state,
                    [grid[i], grid[i + 1]],
                    args=(tc, fin),
                    mxstep=mxstep,
                )
            except (ODEintWarning, ArithmeticError) as failure:
                raise SimulationFailure(
                    f"interval {i}: {type(failure).__name__}: {failure}"
                ) from failure
            end = solution[-1].tolist()
            _finite(end, f"the state at the end of interval {i}")
            state = [max(v, 0.0) for v in end]
            row = [setpoint[s] - state[s] for s in range(N_STATES)]
            history_sum = [history_sum[s] + row[s] for s in range(N_STATES)]
            states.append(state)
            tcs.append(tc)
            fins.append(fin)
            rows.append(row)
    t_error = np.asarray([r[TEMP] for r in rows])
    tc_array, fin_array = np.asarray(tcs), np.asarray(fins)
    moves = (
        np.diff(tc_array) ** 2 / MOVE_SCALE_TC**2
        + np.diff(fin_array) ** 2 / MOVE_SCALE_FIN**2
    ) / MOVE_DIVISOR
    tracking, move_sum = float(np.sum(np.abs(t_error))), float(np.sum(moves))
    _finite((tracking, move_sum, tracking + move_sum), "the objective")
    return Trajectory(
        grid, np.asarray(states), tc_array, fin_array, t_error, tracking, move_sum
    )


@dataclass(frozen=True)
class CstrPidProblem:
    name: str = "cstr_pid"
    lower: tuple[float, ...] = LOWER
    upper: tuple[float, ...] = UPPER
    base_point: tuple[float, ...] = BASE_POINT
    optimum: float = math.nan
    mxstep: int = ODEINT_MXSTEP

    def __post_init__(self) -> None:
        if not len(self.lower) == len(self.upper) == len(self.base_point) == N_GAINS:
            raise ProblemError(f"{self.name}: the bounds and base point need 32 gains")
        for lo, up, b in zip(self.lower, self.upper, self.base_point, strict=True):
            if not lo <= b <= up:
                raise ProblemError(f"{self.name}: the base point is outside the bounds")

    @property
    def dim(self) -> int:
        return N_GAINS

    def spec(self) -> SearchSpec:
        candidates = tuple(
            Candidate(f"x{i + 1}", lo, up, b, True)
            for i, (lo, up, b) in enumerate(
                zip(self.lower, self.upper, self.base_point, strict=True)
            )
        )
        return SearchSpec(candidates, (ObjectiveSpec(OBJECTIVE_ID, "min"),), ())

    def evaluate(self, x: np.ndarray) -> Outcome:
        try:
            run = simulate(x, mxstep=self.mxstep)
        except SimulationFailure:
            return Outcome(True)
        return Outcome(
            False, slacks={}, scaled_slacks={}, objectives={OBJECTIVE_ID: run.objective}
        )


CSTR_PID = CstrPidProblem()

PROBLEMS: dict[str, CstrPidProblem] = {CSTR_PID.name: CSTR_PID}
