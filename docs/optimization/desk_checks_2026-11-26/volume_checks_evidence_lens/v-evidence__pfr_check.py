"""Independent re-implementation of probe 10's python_pfr (copied formulae, not importing the probe)."""
import math, json
LBMOL_KG = 0.45359237; FT_M = 0.3048; PSI_KPA = 6.894757293168361
RATE = LBMOL_KG / (FT_M**3 * 60.0)
R = 8.314462618
FEED_T_C = (1150.0 - 32.0) / 1.8
FEED_P = 521.0 * PSI_KPA
FEED_F = 5000.0 * LBMOL_KG
X = [0.4169, 0.4922, 0.0080, 0.0829]
D = 9.53 * FT_M; L = 57.0 * FT_M
V = math.pi / 4 * D**2 * L
DP = 17.0 * PSI_KPA
A1 = 3.686e6 * RATE / PSI_KPA**1.5
E1 = 90800.0 * 2.326

def pfr(volume, x_out_pct, t_out_c, steps=4000, e=E1):
    f_tot = FEED_F / 3600.0
    ft0 = X[3] * f_tot; fh0 = X[0] * f_tot
    t_in = FEED_T_C + 273.15
    slope = (t_out_c - FEED_T_C) / (x_out_pct / 100.0)
    def rate(v, ft):
        x = 1.0 - ft / ft0
        t = t_in + slope * x
        p = FEED_P - DP * v / volume
        pt = ft / f_tot * p
        ph = max(fh0 - (ft0 - ft), 0.0) / f_tot * p
        return -A1 * math.exp(-e / (R * t)) * max(pt, 0.0) * math.sqrt(ph)
    h = volume / steps; ft = ft0; v = 0.0
    for _ in range(steps):
        k1 = rate(v, ft); k2 = rate(v + h/2, ft + h/2*k1); k3 = rate(v + h/2, ft + h/2*k2); k4 = rate(v + h, ft + h*k3)
        ft += h/6*(k1 + 2*k2 + 2*k3 + k4); v += h
    return 100.0 * (1.0 - ft / ft0)

print("V m3", V, "A1", A1, "E1", E1, "E/R", E1 / R)
print("at HYSYS slope (X 70.56 %, Tout 663.81 C):", pfr(V, 70.56, 663.81))
print("at published slope (69.60 %, 661.11 C):", pfr(V, 69.60, (1222 - 32) / 1.8))
print("E/R 25616 K at published slope:", pfr(V, 69.60, (1222 - 32) / 1.8, e=25616 * R))
# how much the answer depends on the borrowed slope: perturb the HYSYS slope by +-10 %
base_slope = (663.81 - FEED_T_C) / 0.7056
for f in (0.8, 0.9, 1.0, 1.1, 1.2):
    tout = FEED_T_C + base_slope * f * 0.7056
    print("slope x", f, "->", round(pfr(V, 70.56, tout), 3))
print("isothermal at inlet T:", pfr(V, 70.56, FEED_T_C + 1e-9))
