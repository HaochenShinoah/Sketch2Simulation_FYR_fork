"""Run 7: (i) the peak-temperature statement of B9(b) away from the 75 % design; (ii) Luyben-window check of the
background figure 61 m3 / 40.5 m3; (iii) closed-loop effect of the quench position at the oracle's volume."""
from fast import *

def staged(tol_heated, Th_C, V, frac, n=500, P0=P_IN, dP=DP):
    Fh = list(HEATED); Fh[3] = tol_heated / 3600.0
    tol_all = Fh[3] + QUENCH[3]
    if frac <= 0:
        F, T = mix(Fh, Th_C + 273.15, QUENCH, T_QUENCH)
        Fo, To, _ = pfr(F, T, P0, V, dP, n=n)
        return 1 - Fo[3] / tol_all, To - 273.15, To - 273.15
    F1, T1, _ = pfr(Fh, Th_C + 273.15, P0, V * frac, dP * frac, n=n)
    F2, T2 = mix(F1, T1, QUENCH, T_QUENCH)
    if frac >= 1:
        return 1 - F2[3] / tol_all, T2 - 273.15, T1 - 273.15
    Fo, To, _ = pfr(F2, T2, P0 - dP * frac, V * (1 - frac), dP * (1 - frac), n=n)
    return 1 - Fo[3] / tol_all, To - 273.15, max(T1, To) - 273.15

print("== (i) peak against effluent when the quench is moved, same heater outlet and volume (plug flow, fixed feed)")
for lab, tol, th, V in (("oracle 600 C, 198.85 m3", HEATED_H[3], 600.0, V_OR),
                        ("hot/small 642.2 C, 105.6 m3 (X 0.97 on the 700 C limit)", 111.5, 642.2, 105.6),
                        ("630 C, 134 m3 (X 0.95)", 113.8, 630.0, 134.0)):
    print("  " + lab)
    for frac in (0.0, 0.25, 0.5, 0.75):
        X, To, Tpk = staged(tol, th, V, frac)
        print("     quench at %3.0f %% of the volume: X %.3f, effluent %.1f C, peak %.1f C%s" % (
            100 * frac, X, To, Tpk, "   <-- peak above the effluent by %.1f K" % (Tpk - To) if Tpk > To + 0.05 else ""))

print("== (ii) the law at Luyben's window with the oracle's feeds: heater 621.1 C, inlet 3592 kPa, dP 100 kPa")
tol_all = HEATED[3] + QUENCH[3]
def X_in(V):
    return staged(HEATED_H[3], 621.1, V, 0.0, P0=3592.0)[0]
def X_noq(V):
    return staged(HEATED_H[3], 621.1, V, 1.0, P0=3592.0)[0]
print("   inlet quench: V for 75 %% = %.1f m3 ; quench after the zone: %.1f m3" % (root(lambda V: X_in(V) - 0.75, 5, 400, 1e-8), root(lambda V: X_noq(V) - 0.75, 5, 400, 1e-8)))
