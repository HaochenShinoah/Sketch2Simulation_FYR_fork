"""Run 10: the same box with the effluent limited to 660 C (the temperature Turton's Table 1.7 lists for R-101)
instead of the schema example's 700 C. Loop emulation, 20 segments."""
from fast import *
src = open("run2_search.py").read()
exec(src.split("def P(")[0].split("import sys\nfrom fast import *")[1])
def h2_ratio(tol_heated):
    return (HEATED_H[0] + QUENCH_H[0]) / (tol_heated + QUENCH_H[3] + HEATED_H[2] + QUENCH_H[2])
for lim in (660.0, 700.0):
    print("== effluent limit %.0f C: heater outlet at which the limit is reached, and the state there" % lim)
    for V in (100.0, 150.0, V_OR, 250.0, 300.0, 400.0):
        f = lambda t: loop(t, V)[1] - lim
        if f(590.0) > 0:
            print("  V %7.2f: limit already exceeded at 590 C" % V); continue
        th = root(f, 590.0, 665.0, 1e-7)
        X, To, tol, Tm = loop(th, V)
        note = "" if th >= 600 else "  (below the 600 C lower bound of the heater variable: no feasible point at this volume)"
        print("  V %7.2f: heater %.1f C, X %.1f %%, toluene to heater %.1f kmol/h, H2/aromatics (gas flows held) %.2f%s" % (V, th, 100 * X, tol, h2_ratio(tol), note))
