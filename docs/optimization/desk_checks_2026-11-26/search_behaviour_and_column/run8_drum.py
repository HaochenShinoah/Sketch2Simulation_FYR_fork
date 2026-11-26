"""Run 8: with the condenser fixed at 80 C, where does the column-pressure variable T101_P (150-400 kPa) stay feasible?
Uses the drum flash of run 6 (Raoult for benzene, Henry constant of methane implied by the oracle record)."""
import io, contextlib
buf = io.StringIO()
with contextlib.redirect_stdout(buf):
    import run6_column as r6
drum, BENZ_FEED = r6.drum, r6.BENZ_FEED

def find(f, lo, hi):
    for _ in range(60):
        m = 0.5 * (lo + hi)
        if f(m) > 0: hi = m
        else: lo = m
    return 0.5 * (lo + hi)

print("condenser fixed at 80 C:")
p1 = find(lambda P: 0.01 - drum(80.0, P)[0] / BENZ_FEED, 110.0, 400.0)
print("  vent benzene = 1.0 %% of the feed benzene (all of recovery 0.99's allowance) at P = %.0f kPa; below it the loss is larger" % p1)
p1b = find(lambda P: 0.0033 - drum(80.0, P)[0] / BENZ_FEED, 110.0, 400.0)
print("  vent benzene = 0.33 %% (the oracle's share, leaving 0.67 %% for the bottoms) at P = %.0f kPa" % p1b)
p2 = find(lambda P: drum(80.0, P)[1] - 0.005, 150.0, 600.0)
p3 = find(lambda P: drum(80.0, P)[1] - 0.004, 150.0, 600.0)
print("  methane in the product = 0.50 mol%% (the whole impurity allowance of purity 0.995) at P = %.0f kPa; 0.40 mol%% at %.0f kPa" % (p2, p3))
print("column pressure fixed at 250 kPa:")
t1 = find(lambda T: drum(T, 250.0)[0] / BENZ_FEED - 0.01, 60.0, 111.0)
t2 = find(lambda T: drum(T, 250.0)[0] / BENZ_FEED - 0.005, 60.0, 111.0)
t3 = find(lambda T: 0.004 - drum(T, 250.0)[1], 30.0, 100.0)
print("  vent benzene reaches 1.0 %% of the feed benzene at %.1f C, 0.5 %% at %.1f C; methane in the product falls below 0.40 mol%% above %.1f C" % (t1, t2, t3))
for P in (150.0, 200.0, 250.0, 300.0, 350.0, 400.0):
    b, x = drum(80.0, P)
    print("  80 C, %3.0f kPa: vent benzene %.2f kmol/h (%.2f %%), methane in product %.2f mol%%" % (P, b, 100 * b / BENZ_FEED, 100 * x))
