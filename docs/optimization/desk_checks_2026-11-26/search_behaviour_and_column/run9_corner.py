"""Run 9: where the reactor variables end up inside the example's box (loop emulation, 20 segments).

Along V = 100 m3 (the lower bound of R101_V): conversion, effluent, toluene to the heater and the H-101 duty as the
heater outlet rises. Along the 700 C limit: reactor cost against the heater duty. Costs: workbook K1-K3 for a vertical
vessel; F_P from the wall-thickness formula at D = 3.7 m and 24 barg, B1 2.25, B2 1.82, F_M 3.1 (RECALLED);
total module = 1.18 x bare module, CEPCI 800.2 / 397 (workbook).
"""
import math
from fast import *
src = open("run2_search.py").read()
exec(src.split("def P(")[0].split("import sys\nfrom fast import *")[1])   # TOL_CONV, run(), loop()
K = (3.4974, 0.4485, 0.1074)
def cbm(V):
    l = math.log10(V)
    fp = (24.0 * 3.7 / (2 * 944 * 0.9 - 1.2 * 24.0) + 0.00315) / 0.0063
    return 10 ** (K[0] + K[1] * l + K[2] * l * l) * (2.25 + 1.82 * 3.1 * fp)
def tm_2024(V):
    return cbm(V) * 1.18 * 800.2 / 397.0 / 1e6
def heater_kW(tol_heated, Th_C):
    F = list(HEATED); F[3] = tol_heated / 3600.0
    return H(F, Th_C + 273.15) - H(F, 498.15)
def h2_ratio(tol_heated):
    return (HEATED_H[0] + QUENCH_H[0]) / (tol_heated + QUENCH_H[3] + HEATED_H[2] + QUENCH_H[2])

print("== along the lower bound V = 100 m3")
for th in (600.0, 610.0, 620.0, 630.0, 640.0, 642.4):
    X, To, tol, Tm = loop(th, 100.0)
    print("  heater %.1f C: X %.1f %%, effluent %.1f C, toluene to heater %.1f kmol/h, H-101 duty %.0f kW, H2/aromatics (combined, gas flows held) %.2f" % (
        th, 100 * X, To, tol, heater_kW(tol, th), h2_ratio(tol)))
print("== oracle for comparison: 600 C, 198.85 m3: H-101 duty %.0f kW (model), reactor total module %.1f MUSD(2024)" % (heater_kW(HEATED_H[3], 600.0), tm_2024(V_OR)))
print("== along the 700 C limit (from run 2): reactor total-module cost (2024 USD) and H-101 duty")
for Xt, th, V, tol in ((0.75, 648.1, 48.2, 144.2), (0.85, 645.2, 64.5, 127.2), (0.90, 643.9, 76.1, 120.2), (0.95, 642.7, 93.8, 113.8),
                       (0.962, 642.4, 100.0, 112.4), (0.97, 642.2, 105.6, 111.5), (0.99, 641.8, 129.4, 109.2)):
    print("  X %.3f: heater %.1f C, V %.1f m3%s: reactor %.1f MUSD, H-101 %.0f kW" % (
        Xt, th, V, " (below the 100 m3 bound)" if V < 100 else "", tm_2024(V), heater_kW(tol, th)))
print("  for scale: reactor at 100 m3 %.1f MUSD, at 198.85 m3 %.1f MUSD, at 400 m3 %.1f MUSD" % (tm_2024(100), tm_2024(V_OR), tm_2024(400)))
