"""Verifier run 5: how much does the 20-segment agreement with HYSYS depend on the heat-of-formation set?
NIST lists two sets for the main reaction: 'classic' (Prosen 1945 / Chase 1998: Bz 82.93, Tol 50.00, CH4 -74.87 -> -41.94)
and 'review' (Roux 2008 / Manion 2002: Bz 82.9, Tol 50.1, CH4 -74.6 -> -41.8). Also a +/-1 % change of the reaction heat."""
import sys
sys.path.insert(0, sys.argv[1])
import vmodel as vm
import vdata_nist
from vmodel import *

sets = {
    "classic (-41.94)": {"H2": 0.0, "CH4": -74.87, "Bz": 82.93, "Tol": 50.00, "BP": 180.0},
    "review  (-41.80)": {"H2": 0.0, "CH4": -74.6, "Bz": 82.9, "Tol": 50.1, "BP": 180.0},
    "classic -1 % heat": {"H2": 0.0, "CH4": -74.87 + 0.4194, "Bz": 82.93, "Tol": 50.00, "BP": 180.0},
    "classic +1 % heat": {"H2": 0.0, "CH4": -74.87 - 0.4194, "Bz": 82.93, "Tol": 50.00, "BP": 180.0},
}
for name, hf in sets.items():
    vdata_nist.install(hf)
    mdx = mdt = 0.0
    for f, (xh, th) in HYS10.items():
        Fc, Tc, _ = cascade(P10_F, P10_T, P10_P, f * P10_V, P10_DP, 20)
        Xc = 100 * (1 - Fc[3] / P10_F[3])
        mdx = max(mdx, abs(Xc - xh)); mdt = max(mdt, abs(Tc - 273.15 - th))
    Fm, Tm = mix((HEATED, T_HEATED), (QUENCH, T_QUENCH))
    Fc, Tc, _ = cascade(Fm, Tm, CS4_P, CS4_V, CS4_DP, 20)
    v20 = bisect(lambda v: 1 - cascade(Fm, Tm, CS4_P, v, CS4_DP, 20)[0][3] / TOL_IN, 0.75, 50, 500, it=40)
    print("%-18s probe-10 sweep, 20 segments vs HYSYS: max |dX| %.3f points, max |dT| %.3f C | cs4 at oracle V: X %.5f, T_out %.3f C; V75 %.2f m3 (HYSYS 198.85)" % (name, mdx, mdt, 1 - Fc[3] / TOL_IN, Tc - 273.15, v20))
