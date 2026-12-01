"""The Williams-Otto reactor of the M2 harness: the feed of B and the temperature of a
CSTR, the negative profit minimized under two limits on the outlet's mass fractions,
every evaluation a steady state solved with SciPy.

Source (Haochen's decision, relayed by the orchestrator on 2026-11-28: he is a member of
the lab and the repository may be used). The repository was read on 2026-11-28, raw
files, read only; nothing of it is imported or run here, and this module is written on
its own:

* OptiMaL-PSE-Lab, ``DDO-4-ChemEng`` (https://github.com/OptiMaL-PSE-Lab/DDO-4-ChemEng),
  commit ``23331e55584070387e5e50fe2ba9440459ed6cab``, folder
  ``Benchmarking/02_constrained``: ``WO.py`` (``WO_system``: ``DAE_system``,
  ``integrator_system``, ``WO_obj_sys_ca``, ``WO_obj_sys_ca_noise_less``,
  ``WO_con1_sys_ca``, ``WO_con2_sys_ca`` and their ``_noise_less`` twins),
  ``test_function_constr.py`` (``vio`` and ``Test_function``, its ``WO_f`` branches:
  ``x0``, ``fun_test``, ``con_test``, ``WO_con1_test``, ``WO_con2_test``), the notebook
  ``03_WO_con_quantitative_benchmarking.ipynb`` (zero-based cell 1) and, for the start point, the
  solver wrappers that notebook runs (``COBYLA.py``, ``COBYQA.py``) and ``utils.py``
  (``ML4CE_con_eval``).
* van de Berg, D., Savage, T., Petsagkourakis, P., Zhang, D., Shah, N. & del
  Rio-Chanona, E. A., "Data-driven optimization for process systems engineering
  applications", *Chem. Eng. Sci.* 248 (2022) 117135.
* Neufang, M., Pajak, E., van de Berg, D., Lee, Y. S. & del Rio Chanona, E. A.,
  "Surrogate-based optimization techniques for process systems engineering",
  arXiv:2412.13948 (2024), section 5.2, the paper the repository's README links.
* The open papers compared in rule 13: del Rio-Chanona, E. A., Petsagkourakis, P.,
  Bradford, E., Alves Graciano, J. E. & Chachuat, B., "Real-time optimization meets
  Bayesian optimization and derivative-free optimization: a tale of modifier
  adaptation", arXiv:2009.08819 (2020), eq. (16); Woelk, M., Morris, J. & Tang, W.,
  "Neural Luenberger state observer for nonautonomous nonlinear systems",
  arXiv:2602.24252 (2026), eqs. (26a-f).

The rules; each is the repository's unless it says "ours":

1. **The reactor** (``WO.py``, ``DAE_system``): A + B -> C (1), B + C -> P + E (2) and
   C + P -> G (3) in a CSTR of mass holdup M_t = 2105.2 kg at T_R, fed with A at
   F_A = 1.8275 kg/s and with B at F_B; the states are the outlet's mass fractions
   X = (X_A, X_B, X_C, X_E, X_P, X_G), in the repository's order. k_i = A_i
   exp(-B_i / (T_R + 273.15)) with A = (1.6599e6, 7.2117e8, 2.6745e12) 1/s and
   B = (6666.7, 8333.3, 11111) K, T_R in deg C; F_R = F_A + F_B; r1 = k1 X_A X_B M_t,
   r2 = k2 X_B X_C M_t and r3 = k3 X_C X_P M_t (kg/s). The six balances, each divided by
   M_t (1/s, zero at the steady state): F_A - r1 - F_R X_A, F_B - r1 - r2 - F_R X_B,
   2 r1 - 2 r2 - r3 - F_R X_C, 2 r2 - F_R X_E, r2 - r3 / 2 - F_R X_P and
   3 r3 / 2 - F_R X_G. They are built here from one table of the mass-based
   coefficients (:data:`STOICHIOMETRY`, ours), each of whose columns sums to 0, so the
   fractions of a steady state sum to 1. The repository states these numbers without
   units; the units above are Woelk et al.'s.
2. **The steady state** (ours; the repository's is CasADi's ``rootfinder('solver',
   'newton', ...)`` from one fixed guess): ``scipy.optimize.root`` with method ``hybr``
   (MINPACK's ``hybrj``, Powell's hybrid method: dogleg steps between the Newton and the
   steepest-descent step in a trust region, the Jacobian updated by Broyden's rank-one
   formula), given the analytic Jacobian, from the repository's initial guess
   (:data:`INITIAL_GUESS`, the ``w0`` of every ``WO_system`` method), at
   ``xtol`` = 1e-12 and at most 700 evaluations (SciPy's default with a Jacobian,
   100 (n + 1) for n = 6). A plain Newton iteration from the same guess reaches the same
   root, to 3e-14, at every point of a 121 x 121 grid on the box (checked on
   2026-11-28; the tests check ten points).
3. **Convergence** (ours): MINPACK's own flag judges its steps, not the balances, and is
   not used. A solve has converged when every fraction is finite and every balance
   closes to 1e-10 of the throughput: max_i |R_i| M_t / F_R <= 1e-10 (kg/s of imbalance
   per kg/s fed, :attr:`SteadyState.closure`).
4. **A crash** (ours): a fraction that is not finite, a solve that has not converged
   (rule 3) or a negative fraction is ``Outcome(crashed=True)``: no objective, no slack;
   :attr:`SteadyState.failure` names the first of the three that holds, in that order.
   None lies in the box: on rule 12's 301 x 301 grid every solve converged, the largest
   imbalance was 1.1e-13 and the least fraction 0.0074 (X_C at F_B = 7 kg/s and
   T_R = 100 deg C).
5. **The variables** (notebook 03, cell 1, ``bounds = np.array([[4., 7.], [70.,
   100.]])``; del Rio-Chanona et al.'s eq. (16) has the same): x1 = F_B in [4, 7] kg/s
   and x2 = T_R in [70, 100] deg C.
6. **The base point** (6.9, 83): ``Test_function.x0`` of ``WO_f`` is (6.9, 83) at its
   indices 0 to 29, and the notebook's 10 repetitions start each solver at
   ``f.x0[i_rep]`` (``COBYLA.py`` and ``COBYQA.py``: ``x_start =
   f.x0[i_rep].flatten()``). Both slacks are met there.
7. **The objective** (``WO_obj_sys_ca_noise_less``, minimized, the id ``f``):
   f = -(1043.38 X_P F_R + 20.92 X_E F_R - 79.23 F_A - 118.34 F_B), the negative of the
   profit, noiseless in both problems: the wrapper's ``fun_test`` calls
   ``WO_obj_sys_ca_noise_less`` (its call of ``WO_obj_sys_ca``, which adds
   0.5 N(0, 1), is commented out).
8. **The constraints** (``WO_con1_sys_ca``, ``WO_con2_sys_ca``: g1 = X_A - 0.12 <= 0 and
   g2 = X_G - 0.08 <= 0): two slacks, ``xa_max`` = 0.12 - X_A and ``xg_max`` =
   0.08 - X_G, met at 0 or above (E1's one feasibility rule), each scaled by its limit
   (ours). The repository's ``vio = 0.001`` (``test_function_constr.py``) is a
   threshold of its statistics only (a g above it counts as a violation in
   ``ML4CE_con_table``) and is not applied (ours).
9. **The noise** (``williams_otto_noisy``): the wrapper's ``con_test``,
   ``WO_con1_test`` and ``WO_con2_test`` call ``WO_con1_sys_ca`` and ``WO_con2_sys_ca``,
   which add 5e-4 N(0, 1) to each g, so here each slack is its noiseless value less
   5e-4 z_i (and its scaled slack that value over its limit). z is drawn from x (ours;
   the repository's ``np.random.normal`` draws anew on every call, unseeded): the
   SHA-256 digest of :data:`NOISE_KEY` and x's two values as little-endian float64
   gives two 53-bit uniforms u_i in (0, 1), and z_i = Phi^-1(u_i)
   (``statistics.NormalDist``). The same x always gives the same noise, whatever the
   run's seed, so E1's lookup stays exact and a check row of the stand-in, which solves
   the same x again, gets the same values. ``williams_otto`` is noiseless.
10. **The problems**: ``williams_otto`` and ``williams_otto_noisy`` (rule 9), one spec:
    x1 and x2 on rule 5's bounds, initial at rule 6's base point, both searched; ``f``
    minimized; the GP slacks ``xa_max`` and ``xg_max``. ``evaluate`` refuses an x that
    is not two finite values but checks no bound: the harness's stand-in refuses an x
    outside them, as E1 does.
11. **The runs** (notebook 03, cell 1): d = 2, 20 evaluations per run
    (``f_eval_l = [20]``), 10 repetitions (``reps = 10``), COBYLA and COBYQA. The
    harness's budget is its runner's ``--budget-per-variable``.
12. **The optimum** (ours, :func:`compute_optimum`), of the noiseless problem:
    f = -75.8199532 at F_B = 4.3893580 kg/s and T_R = 80.494819 deg C
    (:data:`OPTIMUM_VALUE`, :data:`OPTIMUM_POINT`), where both limits hold with equality
    (X_A = 0.12, X_G = 0.08; del Rio-Chanona et al. report both constraints active at
    the optimum). Method: every point of a 301 x 301 grid on the bounds (the best
    feasible, -75.643 at (4.41, 80.6)), then SLSQP from that point under the two scaled
    slacks and the bounds, kept when its scaled slacks are met to 1e-9 and its value is
    lower. Haochen confirmed this noiseless reference for ``williams_otto_noisy`` on
    2026-11-30. Its signed gap is the best observed feasible objective less this value.
    A point admitted by the noisy constraints can fall below the reference. The report
    retains that negative gap and labels it as constraint noise.
13. **The open papers**, where they differ (the repository's values are used): Woelk et
    al. (eqs. (26a-f), the rate constants under them and their table 4) take
    W = 2500 kg and F_A = 3.5 kg/s (here M_t = 2105.2 kg and F_A = 1.8275 kg/s) and the
    activation temperatures 6666.67 K and 8333.33 K (here 6666.7 K and 8333.3 K), with
    the same balances, the same pre-exponential factors and 11111 K. Del Rio-Chanona et
    al.'s eq. (16) writes "min G0" of the profit G0 while its text maximizes the profit
    (here the repository's f = -profit), gives neither F_A nor the holdup (its model is
    Mendoza et al.'s, 2016), and has the repository's constraints, bounds and noise
    (sigma_G0 = 0.5, sigma_G1 = sigma_G2 = 5e-4). Van de Berg et al., section 3.3,
    use the bounds in rule 5 and the start in rule 6. Their standard deviations are
    0.05 for the objective and 5e-4 for the constraints. The lab's optional objective
    noise has standard deviation 0.5, and the wrapper here uses a noiseless objective
    (rule 7). Their Table 3 reports a mean best value of -75.820 for local CUATRO on
    the deterministic RTO case, matching the computed value in rule 12 to three
    decimal places. Neufang et al. (figure 12) run 10
    repetitions "from 10 different starting points"; at this commit all 10 start at
    (6.9, 83).

numpy and the standard library at module level; SciPy inside :func:`steady_state` and
:func:`compute_optimum`.
"""

from __future__ import annotations

import hashlib
import math
from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from statistics import NormalDist

import numpy as np

from sketch2sim.optim.engine.harness.problems import OBJECTIVE_ID, Outcome
from sketch2sim.optim.engine.problems import ProblemError
from sketch2sim.optim.engine.space import Candidate, ObjectiveSpec, SearchSpec

__all__ = [
    "ACTIVATION_TEMPERATURE",
    "BALANCE_TOLERANCE",
    "BASE_POINT",
    "CANDIDATE_IDS",
    "DIM",
    "FEED_A",
    "HOLDUP",
    "INITIAL_GUESS",
    "LOWER",
    "NEGATIVE_FRACTION",
    "NOISE_KEY",
    "NOISE_SIGMA",
    "NOT_CONVERGED",
    "NOT_FINITE",
    "OPTIMUM_POINT",
    "OPTIMUM_VALUE",
    "PRE_EXPONENTIAL",
    "PROBLEMS",
    "SLACK_IDS",
    "SLACK_SCALES",
    "SOLVER_MAX_EVALUATIONS",
    "SOLVER_XTOL",
    "SPECIES",
    "STOICHIOMETRY",
    "UPPER",
    "WILLIAMS_OTTO",
    "WILLIAMS_OTTO_NOISY",
    "XA_MAX",
    "XA_SLACK",
    "XG_MAX",
    "XG_SLACK",
    "SteadyState",
    "WilliamsOttoProblem",
    "balance_jacobian",
    "balances",
    "compute_optimum",
    "constraint_slacks",
    "objective",
    "rate_constants",
    "reaction_rates",
    "standard_normal_draws",
    "steady_state",
]

# -- the reactor (rule 1) --------------------------------------------------------------

SPECIES: tuple[str, ...] = ("A", "B", "C", "E", "P", "G")
"""The species of the six mass fractions, in the repository's order (``algebraics``)."""
N_SPECIES = len(SPECIES)
N_REACTIONS = 3
XA, XB, XC, XE, XP, XG = range(N_SPECIES)
"""The indices of X_A, X_B, X_C, X_E, X_P and X_G."""

FEED_A = 1.8275
"""F_A, the feed of A (kg/s; ``WO.py``: ``Fa``)."""
HOLDUP = 2105.2
"""M_t, the reactor's mass holdup (kg; ``WO.py``: ``Mt``)."""
CELSIUS_TO_KELVIN = 273.15
"""T_R is in deg C; the Arrhenius terms take T_R + 273.15."""

PRE_EXPONENTIAL: tuple[float, ...] = (1.6599e6, 7.2117e8, 2.6745e12)
"""A_1, A_2, A_3 of k1, k2, k3 (1/s; ``DAE_system``)."""
ACTIVATION_TEMPERATURE: tuple[float, ...] = (6666.7, 8333.3, 11111.0)
"""B_1, B_2, B_3 of k1, k2, k3 (K; ``DAE_system``)."""

STOICHIOMETRY = np.array(
    [
        [-1.0, 0.0, 0.0],  # A
        [-1.0, -1.0, 0.0],  # B
        [2.0, -2.0, -1.0],  # C
        [0.0, 2.0, 0.0],  # E
        [0.0, 1.0, -0.5],  # P
        [0.0, 0.0, 1.5],  # G
    ]
)
"""The mass-based coefficient of each species (row) in r1, r2 and r3 (column): the
balances of ``DAE_system``; every column sums to 0."""
STOICHIOMETRY.flags.writeable = False

_PRE_EXPONENTIAL = np.asarray(PRE_EXPONENTIAL)
_ACTIVATION_TEMPERATURE = np.asarray(ACTIVATION_TEMPERATURE)

# -- the steady state (rules 2 to 4) ---------------------------------------------------

INITIAL_GUESS: tuple[float, ...] = (
    0.114805,
    0.525604,
    0.0260265,
    0.207296,
    0.0923376,
    0.0339309,
)
"""The ``w0`` of every ``WO_system`` method: X_A .. X_G."""
SOLVER_XTOL = 1e-12
"""``hybr``'s ``xtol`` (rule 2)."""
SOLVER_MAX_EVALUATIONS = 700
"""``hybr``'s ``maxfev``: SciPy's default with a Jacobian, 100 (n + 1) for n = 6."""
BALANCE_TOLERANCE = 1e-10
"""The largest imbalance of a converged solve, per kg/s fed (rule 3)."""

NOT_FINITE = "not_finite"
NOT_CONVERGED = "not_converged"
NEGATIVE_FRACTION = "negative_fraction"
"""The three failures of a steady state (rule 4)."""

# -- the problem (rules 5 to 10) -------------------------------------------------------

DIM = 2
CANDIDATE_IDS: tuple[str, ...] = ("x1", "x2")
"""x1 = F_B (kg/s), x2 = T_R (deg C)."""
LOWER: tuple[float, ...] = (4.0, 70.0)
UPPER: tuple[float, ...] = (7.0, 100.0)
"""The bounds of F_B and T_R (notebook 03, cell 2)."""
BASE_POINT: tuple[float, ...] = (6.9, 83.0)
"""``Test_function.x0[0]`` of ``WO_f`` (rule 6)."""

PRICE_P = 1043.38
PRICE_E = 20.92
COST_A = 79.23
COST_B = 118.34
"""The coefficients of the profit (``WO_obj_sys_ca_noise_less``)."""

XA_MAX = 0.12
XG_MAX = 0.08
"""The limits of X_A and X_G (``WO_con1_sys_ca``, ``WO_con2_sys_ca``)."""
XA_SLACK = "xa_max"
XG_SLACK = "xg_max"
SLACK_IDS: tuple[str, ...] = (XA_SLACK, XG_SLACK)
"""The slacks 0.12 - X_A and 0.08 - X_G (rule 8)."""
SLACK_SCALES: dict[str, float] = {XA_SLACK: XA_MAX, XG_SLACK: XG_MAX}
"""Each slack's scale: its limit (rule 8, ours)."""

NOISE_SIGMA = 5e-4
"""The standard deviation of the noise of each constraint (``WO_con1_sys_ca``,
``WO_con2_sys_ca``; del Rio-Chanona et al.: sigma_G1 = sigma_G2 = 5e-4)."""
NOISE_KEY = b"sketch2sim.optim.engine.harness.williams_otto.noise"
"""The prefix of the hashed bytes that seed the noise (rule 9)."""
_WORD_BYTES = 8
_WORD_BITS = 64
_UNIFORM_BITS = 53
_STANDARD_NORMAL = NormalDist()

# -- the optimum (rule 12) -------------------------------------------------------------

OPTIMUM_GRID_POINTS = 301
"""The grid points per variable of :func:`compute_optimum` (0.01 kg/s by 0.1 deg C)."""
REFINE_FTOL = 1e-14
REFINE_MAX_ITERATIONS = 200
"""SLSQP's ``ftol`` and ``maxiter`` in :func:`compute_optimum`."""
REFINE_SLACK_TOLERANCE = 1e-9
"""The least scaled slack SLSQP's point may have and be kept (a met limit, rounded)."""

# compute_optimum() on 2026-11-28 (numpy 2.5.4, SciPy 1.18.1): the 301 x 301 grid's
# best feasible point, -75.643 at (4.41, 80.6), then SLSQP. At the point both scaled
# slacks lie within 1.3e-12 of 0 (-6.7e-13 and -1.2e-12) and the KKT multipliers of the
# two limits are 8.67 (X_A) and 76.5 (X_G); grids of 21 to 101 points reach the same
# point to 4e-12 and its value to 1.1e-10.
OPTIMUM_VALUE = -75.81995320162184
"""The noiseless problem's constrained optimum (rule 12)."""
OPTIMUM_POINT: tuple[float, ...] = (4.389358031320128, 80.49481940850568)
"""Where it lies: F_B (kg/s) and T_R (deg C)."""


# -- the model -------------------------------------------------------------------------


def rate_constants(tr: float) -> np.ndarray:
    """k1, k2, k3 (1/s) at the reactor temperature ``tr`` (deg C):
    A_i exp(-B_i / (tr + 273.15))."""
    kelvin = np.float64(tr) + CELSIUS_TO_KELVIN
    with np.errstate(all="ignore"):
        return _PRE_EXPONENTIAL * np.exp(-_ACTIVATION_TEMPERATURE / kelvin)


def _products(x: np.ndarray) -> np.ndarray:
    return np.array([x[XA] * x[XB], x[XB] * x[XC], x[XC] * x[XP]])


def reaction_rates(fractions: Sequence[float], tr: float) -> np.ndarray:
    """r1, r2, r3 (kg/s): k1 X_A X_B M_t, k2 X_B X_C M_t and k3 X_C X_P M_t."""
    x = np.asarray(fractions, dtype=float)
    with np.errstate(all="ignore"):
        return rate_constants(tr) * _products(x) * HOLDUP


def balances(fractions: Sequence[float], fb: float, tr: float) -> np.ndarray:
    """The six balances of rule 1 at the fractions X, the feed ``fb`` of B (kg/s) and
    ``tr`` (deg C), each divided by M_t (1/s):
    (feed + STOICHIOMETRY r - F_R X) / M_t."""
    x = np.asarray(fractions, dtype=float)
    feed = np.zeros(N_SPECIES)
    feed[XA], feed[XB] = FEED_A, fb
    with np.errstate(all="ignore"):
        throughput = FEED_A + np.float64(fb)
        return (feed + STOICHIOMETRY @ reaction_rates(x, tr) - throughput * x) / HOLDUP


def balance_jacobian(fractions: Sequence[float], fb: float, tr: float) -> np.ndarray:
    """d balances / d X (6 x 6, 1/s):
    STOICHIOMETRY (k_j d(product_j) / dX) - F_R / M_t I."""
    x = np.asarray(fractions, dtype=float)
    d_products = np.zeros((N_REACTIONS, N_SPECIES))
    d_products[0, XA], d_products[0, XB] = x[XB], x[XA]
    d_products[1, XB], d_products[1, XC] = x[XC], x[XB]
    d_products[2, XC], d_products[2, XP] = x[XP], x[XC]
    with np.errstate(all="ignore"):
        rates = rate_constants(tr)[:, np.newaxis] * d_products
        throughput = FEED_A + np.float64(fb)
        return STOICHIOMETRY @ rates - throughput / HOLDUP * np.eye(N_SPECIES)


@dataclass(frozen=True)
class SteadyState:
    """One solve (rules 2 to 4): the fractions X_A .. X_G as the solver left them, the
    largest imbalance per kg/s fed (``closure``) and the failure, or ``None``."""

    fractions: tuple[float, ...]
    closure: float
    failure: str | None

    @property
    def converged(self) -> bool:
        """Whether the solve is a steady state: finite, closed and not negative."""
        return self.failure is None


def steady_state(
    fb: float, tr: float, *, max_evaluations: int = SOLVER_MAX_EVALUATIONS
) -> SteadyState:
    """The steady state at the feed ``fb`` of B (kg/s) and ``tr`` (deg C), solved from
    :data:`INITIAL_GUESS` (rules 2 to 4)."""
    from scipy.optimize import root

    fb, tr = float(fb), float(tr)
    with np.errstate(all="ignore"):
        solution = root(
            balances,
            np.asarray(INITIAL_GUESS, dtype=float),
            args=(fb, tr),
            jac=balance_jacobian,
            method="hybr",
            options={"xtol": SOLVER_XTOL, "maxfev": int(max_evaluations)},
        )
        x = np.asarray(solution.x, dtype=float)
        imbalance = float(np.max(np.abs(balances(x, fb, tr)))) * HOLDUP
    throughput = FEED_A + fb
    closure = imbalance / throughput if throughput > 0.0 else math.inf
    if not np.all(np.isfinite(x)):
        failure: str | None = NOT_FINITE
    elif not closure <= BALANCE_TOLERANCE:
        failure = NOT_CONVERGED
    elif np.any(x < 0.0):
        failure = NEGATIVE_FRACTION
    else:
        failure = None
    return SteadyState(tuple(float(v) for v in x), closure, failure)


def objective(fractions: Sequence[float], fb: float) -> float:
    """f = -(1043.38 X_P F_R + 20.92 X_E F_R - 79.23 F_A - 118.34 F_B) (rule 7)."""
    x = np.asarray(fractions, dtype=float)
    throughput = FEED_A + float(fb)
    profit = (
        PRICE_P * float(x[XP]) * throughput
        + PRICE_E * float(x[XE]) * throughput
        - COST_A * FEED_A
        - COST_B * float(fb)
    )
    return -profit


def constraint_slacks(fractions: Sequence[float]) -> dict[str, float]:
    """The noiseless slacks 0.12 - X_A and 0.08 - X_G by id (rule 8)."""
    x = np.asarray(fractions, dtype=float)
    return {XA_SLACK: XA_MAX - float(x[XA]), XG_SLACK: XG_MAX - float(x[XG])}


def standard_normal_draws(x: Sequence[float]) -> tuple[float, float]:
    """The two standard normal draws of the point x (rule 9): the SHA-256 digest of
    :data:`NOISE_KEY` and x as little-endian float64, two 53-bit uniforms in (0, 1) from
    its first two 8-byte words, and the inverse normal CDF of each."""
    point = np.asarray(x, dtype=float).reshape(-1) + 0.0  # -0.0 hashes as 0.0
    digest = hashlib.sha256(NOISE_KEY + point.astype("<f8").tobytes()).digest()
    draws = []
    for i in range(len(SLACK_IDS)):
        word = int.from_bytes(digest[i * _WORD_BYTES : (i + 1) * _WORD_BYTES], "little")
        uniform = ((word >> (_WORD_BITS - _UNIFORM_BITS)) + 0.5) / 2.0**_UNIFORM_BITS
        draws.append(_STANDARD_NORMAL.inv_cdf(uniform))
    return draws[0], draws[1]


# -- the harness problems (rules 5 to 10) ----------------------------------------------


@dataclass(frozen=True)
class WilliamsOttoProblem:
    """The Williams-Otto problem of the harness: x1 = F_B and x2 = T_R, the objective
    ``f`` minimized, the slacks ``xa_max`` and ``xg_max``; ``noise_sigma`` is the
    standard deviation of each slack's noise (0: noiseless; rule 9) and
    ``max_evaluations`` the solver's ``maxfev`` (rule 2)."""

    name: str
    noise_sigma: float = 0.0
    optimum: float = OPTIMUM_VALUE
    max_evaluations: int = SOLVER_MAX_EVALUATIONS

    def __post_init__(self) -> None:
        sigma = self.noise_sigma
        if isinstance(sigma, bool) or not (math.isfinite(sigma) and sigma >= 0.0):
            raise ProblemError(f"{self.name}: noise_sigma must be finite and >= 0")
        evaluations = self.max_evaluations
        if isinstance(evaluations, bool) or not isinstance(evaluations, int):
            raise ProblemError(f"{self.name}: max_evaluations must be an integer")
        if evaluations < 1:
            raise ProblemError(f"{self.name}: max_evaluations must be at least 1")

    @property
    def dim(self) -> int:
        """The number of variables: 2."""
        return DIM

    def spec(self) -> SearchSpec:
        """The search spec: x1 and x2 on the bounds, initial at the base point, both
        searched; ``f`` minimized; the GP slacks ``xa_max`` and ``xg_max``."""
        candidates = tuple(
            Candidate(cid, lo, up, b, True)
            for cid, lo, up, b in zip(
                CANDIDATE_IDS, LOWER, UPPER, BASE_POINT, strict=True
            )
        )
        return SearchSpec(candidates, (ObjectiveSpec(OBJECTIVE_ID, "min"),), SLACK_IDS)

    def evaluate(self, x: np.ndarray) -> Outcome:
        """The outcome at x = (F_B, T_R): crashed (rule 4), or the objective with the
        two signed and scaled slacks (rules 7 to 9)."""
        point = np.asarray(x, dtype=float)
        if point.shape != (DIM,) or not np.all(np.isfinite(point)):
            raise ProblemError(
                f"{self.name}: x must be two finite values, not {np.shape(x)}"
            )
        fb, tr = float(point[0]), float(point[1])
        state = steady_state(fb, tr, max_evaluations=self.max_evaluations)
        if not state.converged:
            return Outcome(True)
        slacks = constraint_slacks(state.fractions)
        if self.noise_sigma > 0.0:
            draws = standard_normal_draws(point)
            slacks = {
                k: v - self.noise_sigma * z
                for (k, v), z in zip(slacks.items(), draws, strict=True)
            }
        return Outcome(
            False,
            slacks=slacks,
            scaled_slacks=_scaled(slacks),
            objectives={OBJECTIVE_ID: objective(state.fractions, fb)},
        )


def _scaled(slacks: Mapping[str, float]) -> dict[str, float]:
    return {k: v / SLACK_SCALES[k] for k, v in slacks.items()}


WILLIAMS_OTTO = WilliamsOttoProblem("williams_otto")
"""The noiseless problem."""
WILLIAMS_OTTO_NOISY = WilliamsOttoProblem("williams_otto_noisy", NOISE_SIGMA)
"""The problem with the repository's noise on each constraint (rule 9)."""

PROBLEMS: dict[str, WilliamsOttoProblem] = {
    p.name: p for p in (WILLIAMS_OTTO, WILLIAMS_OTTO_NOISY)
}
"""The harness problems of this module by name (``all_problems`` reads it)."""


# -- the optimum (rule 12) -------------------------------------------------------------


def compute_optimum(
    points_per_axis: int = OPTIMUM_GRID_POINTS,
) -> tuple[float, tuple[float, float]]:
    """The noiseless problem's constrained optimum and its point (rule 12): the best
    feasible point of a ``points_per_axis`` x ``points_per_axis`` grid on the bounds,
    then SLSQP from it under the two scaled slacks and the bounds, whose point is kept
    when its scaled slacks are at least -:data:`REFINE_SLACK_TOLERANCE` and its value is
    lower."""
    if isinstance(points_per_axis, bool) or not isinstance(points_per_axis, int):
        raise ProblemError("points_per_axis must be an integer")
    if points_per_axis < 2:
        raise ProblemError("points_per_axis must be at least 2")
    from scipy.optimize import minimize

    problem = WILLIAMS_OTTO
    best_value, best_point = math.inf, None
    for fb in np.linspace(LOWER[0], UPPER[0], points_per_axis):
        for tr in np.linspace(LOWER[1], UPPER[1], points_per_axis):
            outcome = problem.evaluate(np.array([fb, tr]))
            if outcome.crashed or min(outcome.slacks.values()) < 0.0:
                continue
            value = outcome.objectives[OBJECTIVE_ID]
            if value < best_value:
                best_value, best_point = value, (float(fb), float(tr))
    if best_point is None:
        raise ProblemError("no point of the grid is feasible")

    cache: dict[tuple[float, float], Outcome] = {}

    def solved(z: np.ndarray) -> Outcome:
        key = (float(z[0]), float(z[1]))
        if key not in cache:
            cache[key] = problem.evaluate(np.asarray(key))
        return cache[key]

    def value_at(z: np.ndarray) -> float:
        outcome = solved(z)
        return math.inf if outcome.crashed else outcome.objectives[OBJECTIVE_ID]

    def slack_at(z: np.ndarray, slack_id: str) -> float:
        outcome = solved(z)
        return -math.inf if outcome.crashed else outcome.scaled_slacks[slack_id]

    result = minimize(
        value_at,
        np.asarray(best_point),
        method="SLSQP",
        bounds=list(zip(LOWER, UPPER, strict=True)),
        constraints=[
            {"type": "ineq", "fun": slack_at, "args": (slack_id,)}
            for slack_id in SLACK_IDS
        ],
        options={"ftol": REFINE_FTOL, "maxiter": REFINE_MAX_ITERATIONS},
    )
    refined = np.clip(np.asarray(result.x, dtype=float), LOWER, UPPER)
    outcome = problem.evaluate(refined)
    if (
        not outcome.crashed
        and min(outcome.scaled_slacks.values()) >= -REFINE_SLACK_TOLERANCE
        and outcome.objectives[OBJECTIVE_ID] < best_value
    ):
        return outcome.objectives[OBJECTIVE_ID], (float(refined[0]), float(refined[1]))
    return best_value, best_point
