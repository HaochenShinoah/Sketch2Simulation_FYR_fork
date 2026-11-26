"""Run 5: how the example's box (heater outlet 600-650 C x volume 100-400 m3) divides, loop emulation, 20 segments."""
import sys, time
from fast import *
exec(open("run2_search.py").read().split("def P(")[0].split("import sys\nfrom fast import *")[1])  # run(), loop(), TOL_CONV

t0 = time.time()
Ts = [600 + 2.5 * i for i in range(21)]
Vs = [100 + 20 * i for i in range(16)]
n = inf = hi95 = hi90 = mid = low = 0
for t in Ts:
    for V in Vs:
        X, To, tol, Tm = loop(t, V)
        n += 1
        if To > 700.0:
            inf += 1
            continue
        if X > 0.95: hi95 += 1
        if X > 0.90: hi90 += 1
        if 0.70 <= X <= 0.80: mid += 1
        if X < 0.70: low += 1
print("grid %d x %d = %d points (uniform in heater outlet and volume), %.0f s" % (len(Ts), len(Vs), n, time.time() - t0))
print("  effluent above 700 C (infeasible): %d (%.0f %%)" % (inf, 100 * inf / n))
print("  feasible with X > 0.95: %d (%.0f %%) ; X > 0.90: %d (%.0f %%)" % (hi95, 100 * hi95 / n, hi90, 100 * hi90 / n))
print("  feasible with 0.70 <= X <= 0.80: %d (%.0f %%) ; X < 0.70: %d (%.0f %%)" % (mid, 100 * mid / n, low, 100 * low / n))
