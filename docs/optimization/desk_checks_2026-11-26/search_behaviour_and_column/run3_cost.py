"""Run 3: order-of-magnitude consequences for the objectives (B9 h, Q1), and the vessel correlation (plan 7.3).

Turton Appendix A constants for a vertical vessel are read from the shipped workbook (K1-K3, range); the pressure-factor
formula, B1 = 2.25, B2 = 1.82 and F_M (stainless) = 3.1 are RECALLED (the workbook cells are still blank).
"""
import math, sys
from fast import *
sys.path.insert(0, ".")
from read_xlsx import read

rows = read(r"C:\work\Sketch2Simulation_FYR_fork\sketch2sim\optim\settings\optim_settings.xlsx", 8)
corr = {}
for rn, c in rows:
    if rn >= 3 and 1 in c:
        corr[c[1]] = c
v = corr["Pressure vessels: Vertical"]
smin, smax, K1, K2, K3 = [float(v[i]) for i in (4, 5, 6, 7, 8)]
print("workbook row 'Pressure vessels: Vertical': S %g-%g %s ; K = %g, %g, %g ; C1..F_M cells: %r" % (
    smin, smax, v[3], K1, K2, K3, [v.get(i) for i in range(9, 15)]))
t = corr["Towers: Tray and packed"]
print("workbook row 'Towers: Tray and packed': S %s-%s %s" % (t[4], t[5], t[3]))
sv = corr["Trays: Sieve"]
print("workbook row 'Trays: Sieve': S %s-%s %s ; K = %s, %s, %s" % (sv[4], sv[5], sv[3], sv[6], sv[7], sv[8]))


def cp0(V, K=(K1, K2, K3)):
    l = math.log10(V)
    return 10 ** (K[0] + K[1] * l + K[2] * l * l)


def fp_vessel(P_barg, D, S_bar=944.0, E=0.9, CA=0.00315, tmin=0.0063):
    t = P_barg * D / (2 * S_bar * E - 1.2 * P_barg) + CA
    return max(t, tmin) / tmin, t


def cbm_vessel(V, D, P_barg, FM, S_bar=944.0):
    fp, t = fp_vessel(P_barg + 1.0 - 1.0, D, S_bar)
    return cp0(V) * (2.25 + 1.82 * FM * fp), fp, t


print("== reactor as a vertical vessel, 316 SS (F_M 3.1 recalled), 24 barg, 2001 USD (CEPCI 397)")
for lab, V, D in (("Turton vessel 2.3 x 14.2 m", 59.0, 2.3), ("oracle 3.7 x 18.49 m", V_OR, 3.7), ("100 m3 at D 3.7", 100.0, 3.7),
                  ("105.6 m3 at D 3.7", 105.6, 3.7), ("400 m3 at D 3.7", 400.0, 3.7), ("x1.27 = 252.5 m3 at D 3.7", 252.5, 3.7),
                  ("x1.9 = 377.8 m3 at D 3.7", 377.8, 3.7), ("x0.8 = 159.1 m3 at D 3.7", 159.1, 3.7)):
    c, fp, t = cbm_vessel(V, D, 24.0, 3.1)
    print("  %-28s Cp0 %8.0f, wall %.0f mm, F_P %.2f, C_BM %.2f MUSD (x2.015 to CEPCI 800: %.1f MUSD)" % (lab, cp0(V), 1000 * t, fp, c / 1e6, c * 800 / 397 / 1e6))
print("== the same wall with an allowable stress for 316 at temperature (ASME II-D values RECALLED: 51 MPa at 649 C, 28 MPa at 704 C)")
for lab, S in (("944 bar (the formula's carbon-steel basis)", 944.0), ("510 bar (316 at about 650 C)", 510.0), ("280 bar (316 at about 700 C)", 280.0)):
    fp, t = fp_vessel(24.0, 3.7, S)
    print("  S = %-42s wall %.0f mm, F_P %.1f" % (lab, 1000 * t, fp))

print("== heater H-101 duty (225 C -> heater outlet), my enthalpy data, kW")
def heater_kW(tol_heated, Th_C):
    F = list(HEATED)
    F[3] = tol_heated / 3600.0
    return (H(F, Th_C + 273.15) - H(F, 225.0 + 273.15))
q0 = heater_kW(HEATED_H[3], 600.0)
print("  oracle: %.0f kW (HYSYS 7497 kW)" % q0)
for lab, tol, th in (("X 0.97 on the 700 C limit", 111.5, 642.2), ("X 0.95 on the limit", 113.8, 642.7), ("X 0.75 on the limit", 144.2, 648.1),
                     ("X 0.90 at 620 C", 120.2, 620.0)):
    q = heater_kW(tol, th)
    print("  %-28s %.0f kW (%+.1f %%)" % (lab, q, 100 * (q / q0 - 1)))
