"""Run 11: the kinetic band quoted in B9(h) ('six published thermal laws: volume x0.8 to x1.9'), recomputed.
Constants as listed by the earlier kinetics reviewer (r-kinetics items 3, 4, 6, 7); I did not open the sources.
Volume for 75 % at the oracle's feeds, quench at the inlet, plug flow (RK4), my thermodynamic data."""
import math
import rt_model as M
from rt_model import *
from fast import root

Rcal = 1.98720425864083
def k_project(T): return M.A1 * math.exp(-M.E1 / (R * T))
def k_ltl(T): return M.A1 * math.exp(-25616.0 / T)
def conc_law(k0, Ecal):   # r = k C_T C_H^0.5, C in mol/L, k in (L/mol)^0.5/s -> kmol/(m3 s kPa^1.5)
    return lambda T: k0 * math.exp(-Ecal / (Rcal * T)) / (8.314462618 * T) ** 1.5
k_zy = conc_law(3.5e10, 50900.0)
k_ss = conc_law(10 ** 10.5, 50000.0)
k_dg = conc_law(6.3e10, 52000.0)
def k_ts(T): return 3.55e5 * 1e3 * math.exp(-54500.0 / (Rcal * T)) / 101.325 ** 1.5
def k_sh(T):  # r = k c_T sqrt(c_H / c0), c in mol/m3, c0 = 1 mol/m3 -> kmol/(m3 s kPa^1.5)
    f = 1000.0 / (8.314462618 * T)
    return 5.67e9 * math.exp(-228200.0 / (8.314462618 * T)) * f * math.sqrt(f) / 1000.0

laws = (("project (3.686e6, 90,800 Btu/lbmol)", k_project), ("Luyben-Tyreus-Luyben 1999 (E/R 25,616 K)", k_ltl),
        ("Zimmerman & York (3.5e10, 50.9 kcal)", k_zy), ("Silsby & Sawyer central (10^10.5, 50 kcal)", k_ss),
        ("Tsuchiya et al. 1959", k_ts), ("Shull & Hixson via COMSOL", k_sh), ("Douglas lineage (6.3e10, 52 kcal)", k_dg))

F0, Tm = mix(HEATED, 873.15, QUENCH, T_QUENCH)
orig_rates = M.rates
def make_rates(kf):
    def rates(F, T, P, side=False, a1=1.0, eR=None):
        ft = sum(F); y = [max(v, 0.0) / ft for v in F]
        return kf(T) * (y[3] * P) * math.sqrt(y[0] * P), 0.0
    return rates
base = None
for lab, kf in laws:
    M.rates = make_rates(kf)
    def X(V):
        Fo, To, _ = M.pfr(F0, Tm, P_IN, V, DP, n=400)
        return 1 - Fo[3] / F0[3]
    V75 = root(lambda V: X(V) - 0.75, 20.0, 1500.0, 1e-8)
    if base is None: base = V75
    print("  %-44s k/k_project at 600 C %.2f, at 654 C %.2f, at 700 C %.2f ; V75 = %.1f m3 (x%.2f)" % (
        lab, kf(873.15) / k_project(873.15), kf(927.15) / k_project(927.15), kf(973.15) / k_project(973.15), V75, V75 / base))
M.rates = orig_rates
