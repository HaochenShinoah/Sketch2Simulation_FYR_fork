"""The CSTR PID tuning problem of the M2 harness: the 32 gains of two PID controllers on
a jacketed CSTR, the reactor temperature's tracking error minimized, no constraint.

Source (Haochen's decision, relayed by the orchestrator on 2026-11-28: he is a member of
the lab and the repository may be used). The repository was read on 2026-11-28, read
only; nothing of it is imported or run here, and this module is written on its own:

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

1. **The reactor** (``cstr``): states x = (Ca, Cb, Cc, T, V); A -> B at
   rA = k0_AB exp(-(E/R)_AB / T) Ca and B -> C at rB = k0_BC exp(-(E/R)_BC / T) Cb;
   dCa/dt = (Fin Caf - Fout Ca) / V - rA, dCb/dt = rA - rB - Fout Cb / V,
   dCc/dt = rB - Fout Cc / V, dT/dt = Fin / V (Tf - T) + (-dH_AB) / (rho Cp) rA +
   (-dH_BC) / (rho Cp) rB + UA / V / rho / Cp (Tc - T) and dV/dt = Fin - Fout, with the
   repository's constants and initial state (:data:`INITIAL_STATE`), T in K and t in
   min. The species balances are kept as written: they leave out the dilution term
   C (Fin - Fout) / V of a changing volume, which the energy balance has. Every
   operation is the repository's, in its order, on Python floats, with ``math.exp`` in
   place of ``numpy.exp`` (ours; at nine points checked on 2026-11-28 the objective came
   out the same to the last bit with either).
2. **The time grid** (``__init__``): t = linspace(0, 30, 101) min, 100 control intervals
   of 0.3 min; Tc and Fin are held over each interval.
3. **The integration** (``J_ControlCSTR``): ``scipy.integrate.odeint`` (LSODA) over each
   interval [t_i, t_i+1] from the state at t_i, at its default tolerances
   (rtol = atol = 1.49012e-8) and step limit; the state at t_i+1 is the last row with
   every entry clipped at 0 from below (the repository's ``max(..., 0)``). Its noise
   level is 0, so its normal draws, multiplied by 0, are left out. Where the outputs
   oscillate, the objective depends on these tolerances (ours, 2026-11-28): at the six
   of 300 random points of the box whose outputs left their limits most often, it
   differed from a DOP853 integration at rtol = atol = 1e-12 by 3 to 17 %; at the base
   point and at the tests' point, by about 1e-8.
4. **The setpoints** (``__init__``, ``J_ControlCSTR``): Cb 0.2 throughout; T 330 K over
   the first 50 intervals and 325 K over the last 50 (n_1 = int(101 / 2) = 50). The
   setpoints of Ca, Cc and V are their values at t_i: in ``J_ControlCSTR`` the state
   ``x`` and ``x0`` are one array, so ``[x0[0], Cb_des[i], x0[2], T_des[i], x0[4]]``
   follows the state and those three errors are exactly 0 when the controller acts.
5. **The errors**: at interval i the controller sees e_i = setpoint_i - x(t_i) and a
   history H; after the step the row setpoint_i - x(t_i+1) joins H. For i >= 1, H holds
   the rows of intervals 0 .. i-1; for i = 0 it is the one row (Ca0, 290, Cc0, 97, V0),
   the repository's starting row (its second and fourth entries are the lower limits
   of Tc and Fin, kept as written).
6. **The PID laws** (``PID``): each output sums, over the states in the order Cb, T, Ca,
   Cc, V, Kp e_i[s] + Ki sum(H[:, s]) + Kd (e_i[s] - H[-1, s]), adds its bias and is
   clipped: Tc to [290, 302] K, Fin to [97, 105]. Fin's Cb term is the repository's as
   written, Kp e_i[Ca] + Ki sum(H[:, Ca]) + Kd (e_i[Cb] - H[-1, Ca]). The gains are
   x1..x16 for Tc (Kp, Ki, Kd of Cb, T, Ca, Cc and V, then the bias) and x17..x32 for
   Fin in the same order. By rules 4 and 6 seven gains never act (:data:`INERT_GAINS`:
   the Kp of Ca, Cc and V of both outputs, and Fin's Kp of Cb).
7. **The objective** (``J_ControlCSTR``, minimized): the sum over the 100 intervals of
   |T_des,i - T(t_i+1)|, plus 1/50 of the sum over the 99 changes of the outputs of
   (dTc)^2 / 12^2 + (dFin)^2 / 8^2: the repository's ``error + u_cha``, summed with
   ``numpy.sum`` as there. Its ``u_mag`` is computed there but not returned, and is not
   here.
8. **The bounds**: [-7, 7] for every gain, the box the repository's benchmark runs pass
   to every solver (``utils.py``, ``ML4CE_uncon_eval``, line 143,
   ``bounds_ = np.array([[-7,7] for i in range(N_x_)])``). In notebook 04's stored
   coordinates, 274 COBYLA gain values, 82 CUATRO-pls values and two CUATRO values
   lie outside those bounds. The class's other set, ``boundsK`` (``CSTR_PID.py``,
   ``__init__``; :data:`BOUNDS_K`): for each output, [0, 5] for the six gains of Cb and
   T, [-2, 2] for the nine of Ca, Cc and V, and [0, 290] for Tc's bias or [0, 97] for
   Fin's; of the files read, only the commented example at the end of ``CSTR_PID.py``
   passes it (to ``opt_Powell``). Haochen confirmed the benchmark's [-7, 7] box
   on 2026-11-30.
9. **The base point** (ours): 0 for every gain, the centre of the box. The repository's
   start point (``test_function.py``, the ``cstr_pid_f`` ``x0``;
   :data:`REPOSITORY_START`) lies outside the box (x16 = 183.52, x32 = 38.04; it lies
   inside ``boundsK``), and only a solver called with ``has_x0=True`` uses it, which
   ``utils.py`` never does. The runs start from random designs (a uniform random search
   of max(d + 1, 0.05 x 150) = 33 points, pySOT's symmetric Latin hypercube of
   2 (d + 1) points, TuRBO's Latin hypercube of 10, GPyOpt's random design), so they
   have no common fixed start in the box. Haochen confirmed the centre as the project's
   base point on 2026-11-30. At 0 both outputs sit at their lower limits.
10. **The runs.** Cell 0 of notebook 04 sets d = 32, a budget of 150 evaluations and
    one repetition. Cell 4 loads the saved 2024-07-12 run. Cell 6 shows ten repetitions
    per solver in that run. It predates lab commit ``1308394ef580`` of 2024-09-16.
    The older PID law reused the temperature gains for Ca, Cc and V, leaving x7..x15
    and x23..x31 unused. The project review reproduced the first three stored SnobFit
    objectives with that older law to within 3e-8 relative error at the displayed
    coordinates. Use those values as historical results for the older law. The
    repository gives no optimum for this benchmark (``optimum`` is nan).
11. **A crash** (ours): an integration ``odeint`` reports as failed (its
    ``ODEintWarning``), an arithmetic error in the model, or a state, output or
    objective that is not finite is ``Outcome(crashed=True)``: no objective, no slack.
12. **The outcome** (ours): unconstrained, so ``slacks`` and ``scaled_slacks`` are empty
    and the objective is ``objectives["f"]``; the spec lists no GP slack. ``evaluate``
    checks no bound: the harness's stand-in refuses an x outside them, as E1 does.
13. **Paper comparisons.** Neufang et al., section 5.1, describe a constant reactor
    volume and a stochastic case. The lab code integrates a changing volume (rule 1)
    with noise set to zero (rule 3). Their Figure 10 reports ten repetitions at a
    budget of 150 evaluations. The figure leaves the controller revision unspecified.
    Van de Berg et al., section 3.6.1, tune four PI gains for a two-state linear system.

numpy and the standard library at module level; SciPy inside :func:`simulate`.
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

# -- the states (rule 1) ---------------------------------------------------------------------

N_STATES = 5
CA, CB, CC, TEMP, VOL = range(N_STATES)
"""The state indices: Ca, Cb, Cc, T and V."""

INITIAL_STATE: tuple[float, ...] = (0.87725294608097, 0.0, 0.0, 324.475443431599, 100.0)
"""x(0): Ca0, Cb0, Cc0, T0 (K) and V0 (``CSTR_PID.py``, ``__init__``)."""

# -- the reactor's constants (rule 1; ``cstr``) ----------------------------------------------

FEED_T = 350.0
"""Tf, the feed temperature (K)."""
FEED_CA = 1.0
"""Caf, the feed's concentration of A."""
F_OUT = 100.0
"""Fout, the outlet flow."""
RHO = 1000.0
CP = 0.239
UA = 5e4
MINUS_DH_AB = 5e4
"""The repository's ``mdelH_AB``: minus the heat of reaction of A -> B."""
E_OVER_R_AB = 8750.0
K0_AB = 7.2e10
MINUS_DH_BC = 5e4
"""The repository's ``mdelH_BC``: minus the heat of reaction of B -> C."""
E_OVER_R_BC = 10750.0
K0_BC = 8.2e10

# ``mdelH / (rho * Cp)`` of the energy balance, computed once: the same doubles as there
_RISE_AB = MINUS_DH_AB / (RHO * CP)
_RISE_BC = MINUS_DH_BC / (RHO * CP)

# -- the time grid and the setpoints (rules 2 and 4) -----------------------------------------

T_START = 0.0
T_FINAL = 30.0
"""The control horizon (min): ``Tf_c``."""
N_TIMES = 101
"""The grid's points: ``n_c``."""
N_INTERVALS = N_TIMES - 1
CB_SETPOINT = 0.2
T_SETPOINT_FIRST = 330.0
T_SETPOINT_SECOND = 325.0
SETPOINT_SWITCH = N_TIMES // 2
"""The first interval at 325 K: ``n_1 = int(n_c / 2)`` = 50."""

# -- the outputs and the PID laws (rules 5 and 6) --------------------------------------------

TC_MIN = 290.0
TC_MAX = 302.0
"""Tc's limits (K): ``Tc_lb``, ``Tc_ub``."""
FIN_MIN = 97.0
FIN_MAX = 105.0
"""Fin's limits: ``Fin_lb``, ``Fin_ub``."""

PID_STATE_ORDER: tuple[int, ...] = (CB, TEMP, CA, CC, VOL)
"""The states in the order of each output's gains (``PID``)."""
TERMS_PER_STATE = 3
"""Kp, Ki and Kd."""
GAINS_PER_OUTPUT = TERMS_PER_STATE * len(PID_STATE_ORDER) + 1
"""Fifteen gains and the bias: 16."""
N_OUTPUTS = 2
"""Tc and Fin."""
N_GAINS = N_OUTPUTS * GAINS_PER_OUTPUT
"""32: x1..x16 act on Tc, x17..x32 on Fin."""

FIRST_HISTORY_ROW: tuple[float, ...] = (
    INITIAL_STATE[CA],
    TC_MIN,
    INITIAL_STATE[CC],
    FIN_MIN,
    INITIAL_STATE[VOL],
)
"""H at i = 0 (rule 5): ``[[x0[0], Tc_lb, x0[2], Fin_lb, x0[4]]]``."""

INERT_GAINS: tuple[str, ...] = ("x7", "x10", "x13", "x17", "x23", "x26", "x29")
"""The gains that never act (rule 6): KpCaT, KpCcT, KpVT, KpCbF, KpCaF, KpCcF, KpVF."""

# -- the objective (rule 7) ------------------------------------------------------------------

MOVE_SCALE_TC = 12.0
MOVE_SCALE_FIN = 8.0
"""The literals 12 and 8 of ``u_cha`` (Tc's and Fin's ranges)."""
MOVE_DIVISOR = 50.0
"""``u_cha / 50``."""

# -- the bounds and the base point (rules 8 and 9) -------------------------------------------

SOLVER_BOUND = 7.0
"""utils.py's box [-7, 7] for every gain."""
LOWER: tuple[float, ...] = (-SOLVER_BOUND,) * N_GAINS
UPPER: tuple[float, ...] = (SOLVER_BOUND,) * N_GAINS
BASE_POINT: tuple[float, ...] = (0.0,) * N_GAINS
"""The centre of the box (rule 9)."""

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
"""The class's ``boundsK`` (rule 8), (lower, upper) per gain: recorded, not used."""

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
"""``test_function.py``'s ``x0`` of ``cstr_pid_f`` (rule 9): outside [-7, 7], unused."""

ODEINT_MXSTEP = 0
"""odeint's step limit per interval: 0 is its own default (500), as the repository's."""


class SimulationFailure(RuntimeError):
    """A failed integration, an arithmetic error in the model, or a value that is not
    finite (rule 11)."""


# -- the model -------------------------------------------------------------------------------


def time_grid() -> np.ndarray:
    """The 101 points of rule 2 (min)."""
    return np.linspace(T_START, T_FINAL, N_TIMES)


def t_setpoint(interval: int) -> float:
    """T's setpoint over one interval (rule 4): 330 K before interval 50, 325 K after."""
    return T_SETPOINT_FIRST if interval < SETPOINT_SWITCH else T_SETPOINT_SECOND


def reactor_rhs(state: np.ndarray, t: float, tc: float, fin: float) -> list[float]:
    """dx/dt of rule 1 at the state (Ca, Cb, Cc, T, V), an array, with the outputs held
    at ``tc`` and ``fin``; ``t`` is not used (the model is autonomous, as ``cstr``)."""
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
    """One output before its clipping (rule 6): the five state terms in the order of
    :data:`PID_STATE_ORDER`, each added to the sum as one group, then the bias."""
    u = 0.0
    for group, s in enumerate(PID_STATE_ORDER):
        kp, ki, kd = gains[TERMS_PER_STATE * group : TERMS_PER_STATE * (group + 1)]
        k = CA if fin_law and s == CB else s  # Fin's Cb term as the repository has it
        u += kp * error[k] + ki * history_sum[k] + kd * (error[s] - history_last[k])
    return u + gains[GAINS_PER_OUTPUT - 1]


def pid_outputs(
    gains: Sequence[float],
    error: Sequence[float],
    history_sum: Sequence[float],
    history_last: Sequence[float],
) -> tuple[float, float]:
    """Tc and Fin of rule 6 from the 32 gains, the error e_i, the column sums of the
    history H and its last row, each clipped to its limits (``min(max(u, lb), ub)``)."""
    if len(gains) != N_GAINS:
        raise ProblemError(f"the PID laws take {N_GAINS} gains, not {len(gains)}")
    tc = _law(gains[:GAINS_PER_OUTPUT], error, history_sum, history_last, False)
    fin = _law(gains[GAINS_PER_OUTPUT:], error, history_sum, history_last, True)
    return min(max(tc, TC_MIN), TC_MAX), min(max(fin, FIN_MIN), FIN_MAX)


@dataclass(frozen=True, eq=False)
class Trajectory:
    """One closed-loop run (rules 2 to 7): the grid, the states at its points, the two
    outputs and the T errors over its intervals, and the objective's two parts."""

    t: np.ndarray = field(repr=False)
    states: np.ndarray = field(repr=False)
    tc: np.ndarray = field(repr=False)
    fin: np.ndarray = field(repr=False)
    t_error: np.ndarray = field(repr=False)
    tracking: float
    moves: float

    @property
    def objective(self) -> float:
        """The repository's ``error + u_cha`` (rule 7)."""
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
    """The closed-loop run of the 32 gains ``x`` (rules 1 to 7); raises
    :class:`SimulationFailure` on a crash (rule 11)."""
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


# -- the harness problem ---------------------------------------------------------------------


@dataclass(frozen=True)
class CstrPidProblem:
    """The CSTR PID tuning problem of the harness: 32 gains, one minimized objective
    ``f``, no slack (rules 8 to 12). ``mxstep`` is odeint's step limit per interval: 0,
    its default, in the problem the harness runs (the tests set 1 to force a crash)."""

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
        """The number of gains: 32."""
        return N_GAINS

    def spec(self) -> SearchSpec:
        """The search spec: x1..x32 on the bounds, initial at the base point, all searched;
        the objective ``f`` minimized; no GP slack."""
        candidates = tuple(
            Candidate(f"x{i + 1}", lo, up, b, True)
            for i, (lo, up, b) in enumerate(
                zip(self.lower, self.upper, self.base_point, strict=True)
            )
        )
        return SearchSpec(candidates, (ObjectiveSpec(OBJECTIVE_ID, "min"),), ())

    def evaluate(self, x: np.ndarray) -> Outcome:
        """The outcome at the gains x: crashed (rule 11) or the objective (rule 12)."""
        try:
            run = simulate(x, mxstep=self.mxstep)
        except SimulationFailure:
            return Outcome(True)
        return Outcome(
            False, slacks={}, scaled_slacks={}, objectives={OBJECTIVE_ID: run.objective}
        )


CSTR_PID = CstrPidProblem()
"""The problem on the box [-7, 7] with the base point at its centre."""

PROBLEMS: dict[str, CstrPidProblem] = {CSTR_PID.name: CSTR_PID}
"""The harness problems of this module by name (``all_problems`` reads it)."""
