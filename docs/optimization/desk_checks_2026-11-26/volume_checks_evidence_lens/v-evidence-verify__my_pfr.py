"""Verifier's own re-implementation of the probe-10 cross-check (formulae re-derived from the probe's docstring)."""
import math
LB = 0.45359237; FT = 0.3048; PSI = 6.894757293168361
R = 8.314462618
Tin_C = (1150.0 - 32.0) / 1.8
Pin = 521.0 * PSI
Ftot = 5000.0 * LB / 3600.0           # kmol/s
xH2, xCH4, xBz, xTol = 0.4169, 0.4922, 0.0080, 0.0829
D = 9.53 * FT; L = 57.0 * FT
V = math.pi / 4 * D * D * L
DP = 17.0 * PSI
A = 3.686e6 * (LB / (FT**3 * 60.0)) / PSI**1.5
E = 90800.0 * 2.326                   # kJ/kmol

def conv(volume, slope_K_per_X, E=E, n=8000):
    """dX/dV = r/FT0 ; X-based formulation (differs in form from the probe's FT-based one)."""
    FT0 = xTol * Ftot; FH0 = xH2 * Ftot
    def dXdV(v, X):
        T = Tin_C + 273.15 + slope_K_per_X * X
        P = Pin - DP * v / volume
        pT = xTol * (1 - X) * P                      # total moles constant (1+1 -> 1+1)
        pH = max(FH0 - FT0 * X, 0.0) / Ftot * P
        return A * math.exp(-E / (R * T)) * max(pT, 0.0) * math.sqrt(pH) / FT0
    h = volume / n; X = 0.0; v = 0.0
    for _ in range(n):
        k1 = dXdV(v, X); k2 = dXdV(v + h/2, X + h/2*k1); k3 = dXdV(v + h/2, X + h/2*k2); k4 = dXdV(v + h, X + h*k3)
        X += h/6*(k1 + 2*k2 + 2*k3 + k4); v += h
    return 100 * X

print("V", round(V, 3), "A", A, "E", E, "E/R", E / R)
s_h = (663.81 - Tin_C) / 0.7056
s_p = ((1222 - 32) / 1.8 - Tin_C) / 0.6960
print("HYSYS slope K per unit X", round(s_h, 2), "published slope", round(s_p, 2))
print("X at HYSYS slope:", round(conv(V, s_h), 4))
print("X at published slope:", round(conv(V, s_p), 4))
print("X at published slope, E/R=25616:", round(conv(V, s_p, E=25616 * R), 4))
for f in (0.9, 1.1):
    print("slope x", f, round(conv(V, s_h * f), 3))
print("isothermal at inlet:", round(conv(V, 0.0), 3))
# step-halving check
print("n=2000 vs 8000:", conv(V, s_h, n=2000) - conv(V, s_h, n=8000))
