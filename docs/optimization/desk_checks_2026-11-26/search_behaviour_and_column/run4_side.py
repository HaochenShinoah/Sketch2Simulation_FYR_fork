"""Run 4: what a diphenyl side reaction would do (scenario only; cs4 has no diphenyl component).

(i) Luyben's reversible 2 benzene <-> diphenyl + H2 with the constants printed in the secondary sources the earlier
reviewers opened (5.987e4 / 2.553e5 lbmol/(ft3 min psia^2), same exponent as the main reaction); plug flow.
(ii) Douglas's selectivity correlation S = 1 - 0.0036/(1-x)^1.544 (RECALLED; fitted for the thermal process at
1150-1300 F and 500 psia).
"""
from fast import *

def case(lab, tol_heated, Th_C, V):
    Fh = list(HEATED); Fh[3] = tol_heated / 3600.0
    F0, Tm = mix(Fh, Th_C + 273.15, QUENCH, T_QUENCH)
    Fo, To, tmax = pfr(F0, Tm, P_IN, V, DP, side=True, n=800)
    conv = (F0[3] - Fo[3]) * 3600
    X = conv / (F0[3] * 3600)
    dip = Fo[4] * 3600
    S = 1 - 2 * dip / conv
    # equilibrium diphenyl at the outlet composition (K = A2F/A2R)
    K = A2F / A2R
    print("  %-34s X %.3f, effluent %.1f C, diphenyl %.2f kmol/h, benzene selectivity %.4f (loss %.2f %% of toluene converted)" % (
        lab, X, To - 273.15, dip, S, 100 * (1 - S)))
    return X

print("== (i) Luyben-type reversible side reaction, plug flow, fixed feeds as stated")
case("oracle: 600 C, 198.85 m3", HEATED_H[3], 600.0, V_OR)
case("hot/small: 642.2 C, 105.6 m3", 111.5, 642.2, 105.6)
case("hot/small: 642.0 C, 114.6 m3", 110.3, 642.0, 114.6)
case("at the limit, X~0.75: 648.1 C, 48.2", 144.2, 648.1, 48.2)
print("== (ii) Douglas's selectivity correlation (recalled)")
for x in (0.60, 0.70, 0.75, 0.80, 0.90, 0.95, 0.97):
    S = 1 - 0.0036 / (1 - x) ** 1.544
    print("  x %.2f: S = %.4f -> toluene lost to diphenyl %.1f %% of that converted" % (x, S, 100 * (1 - S)))
