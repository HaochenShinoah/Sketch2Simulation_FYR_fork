"""Verifier run 2: my own code with the NIST-table data set (same data as the first investigator, different code)."""
import sys, math
sys.path.insert(0, sys.argv[1])
import vmodel as vm
import vdata_nist
vdata_nist.install()
from vmodel import *

print("data: NIST tables (as copied), my interpolation. dHr1(298) %.3f kJ/mol" % (vm.HF['Bz'] + vm.HF['CH4'] - vm.HF['Tol']))
dh1_900 = (vm.hs('Bz', 900) + vm.hs('CH4', 900) - vm.hs('Tol', 900) - vm.hs('H2', 900)) / 1000
dh2_900 = (vm.hs('BP', 900) + vm.hs('H2', 900) - 2 * vm.hs('Bz', 900)) / 1000
print("dHr1(900 K) %.3f  dHr2(900 K) %.2f kJ/mol; cp900: %s" % (dh1_900, dh2_900, [round(vm.cp(s, 900), 2) for s in SP]))

print("\n[A] probe 10 sweep")
mx = {"c_out": [0, 0], "c_mid": [0, 0], "c_in": [0, 0], "ode": [0, 0]}
for f, (xh, th) in HYS10.items():
    Fo, To, _ = ode(P10_F, P10_T, P10_P, f * P10_V, P10_DP, n=2000)
    Xo = 100 * (1 - Fo[3] / P10_F[3])
    row = "  f %.2f HYSYS %7.3f %8.3f | ODE %7.3f %8.3f (%+.3f, %+.3f)" % (f, xh, th, Xo, To - 273.15, Xo - xh, To - 273.15 - th)
    mx["ode"][0] = max(mx["ode"][0], abs(Xo - xh)); mx["ode"][1] = max(mx["ode"][1], abs(To - 273.15 - th))
    for key, pm in (("c_out", "out"), ("c_mid", "mid"), ("c_in", "in")):
        Fc, Tc, _ = cascade(P10_F, P10_T, P10_P, f * P10_V, P10_DP, 20, pmode=pm)
        Xc = 100 * (1 - Fc[3] / P10_F[3])
        row += " | %s %7.3f %8.3f (%+.3f, %+.3f)" % (key, Xc, Tc - 273.15, Xc - xh, Tc - 273.15 - th)
        mx[key][0] = max(mx[key][0], abs(Xc - xh)); mx[key][1] = max(mx[key][1], abs(Tc - 273.15 - th))
    print(row)
print("  max |dX| points, |dT| C:", {k: (round(v[0], 3), round(v[1], 3)) for k, v in mx.items()})
Fo, To, _ = ode(P10_F, P10_T, P10_P, P10_V, P10_DP, n=2000)
Xo = 100 * (1 - Fo[3] / P10_F[3])
print("  dT per point of conversion: mine %.4f K ; HYSYS %.4f K" % ((To - P10_T) / Xo, (663.8111290932089 - (1150 - 32) / 1.8) / 70.56309951130372))
print("  which segment count fits HYSYS best at 1.5 V (HYSYS 91.052)?")
for ns in (10, 15, 18, 19, 20, 21, 22, 25, 30, 40):
    Fc, Tc, _ = cascade(P10_F, P10_T, P10_P, 1.5 * P10_V, P10_DP, ns)
    print("    nseg %3d: X %.3f  T %.3f" % (ns, 100 * (1 - Fc[3] / P10_F[3]), Tc - 273.15))

print("\n[B] cs4 oracle")
Fm, Tm = mix((HEATED, T_HEATED), (QUENCH, T_QUENCH))
print("  mixed inlet T %.2f C ; k(600C)/k(mixed) = %.3f" % (Tm - 273.15, math.exp(-E1 / R * (1 / T_HEATED - 1 / Tm))))
Fc, Tc, _ = cascade(Fm, Tm, CS4_P, CS4_V, CS4_DP, 20)
print("  20-seg at oracle V: X %.5f T_out %.3f C (HYSYS 0.75000, 653.890)" % (1 - Fc[3] / TOL_IN, Tc - 273.15))
Fo, To, _ = ode(Fm, Tm, CS4_P, CS4_V, CS4_DP, n=2000)
print("  ODE    at oracle V: X %.5f T_out %.3f C" % (1 - Fo[3] / TOL_IN, To - 273.15))
v20 = bisect(lambda v: 1 - cascade(Fm, Tm, CS4_P, v, CS4_DP, 20)[0][3] / TOL_IN, 0.75, 50, 500, it=45)
vode = bisect(lambda v: 1 - ode(Fm, Tm, CS4_P, v, CS4_DP, n=1000)[0][3] / TOL_IN, 0.75, 50, 500, it=40)
print("  V for X=0.75: 20-seg %.2f m3 ; ODE %.2f m3 (HYSYS 198.85) ; ODE/20seg %.4f" % (v20, vode, vode / v20))
# HYSYS volume tuning points (closed loop, so the feed differs slightly) - only the oracle point is a clean comparison
for th in (595.0, 605.0):
    Fm5, Tm5 = mix((HEATED, th + 273.15), (QUENCH, T_QUENCH))
    Fc, Tc, _ = cascade(Fm5, Tm5, CS4_P, CS4_V, CS4_DP, 20)
    Fo, To, _ = ode(Fm5, Tm5, CS4_P, CS4_V, CS4_DP, n=2000)
    print("  heated %.0f C, feed frozen: 20-seg X %.4f T_out %.2f ; ODE X %.4f" % (th, 1 - Fc[3] / TOL_IN, Tc - 273.15, 1 - Fo[3] / TOL_IN))

print("\n[C] reactor-alone trends at the oracle volume (ODE; 20-seg in brackets)")
for th in (580, 590, 600, 610, 620, 640):
    Fm5, Tm5 = mix((HEATED, th + 273.15), (QUENCH, T_QUENCH))
    Fo, To, _ = ode(Fm5, Tm5, CS4_P, CS4_V, CS4_DP, n=2000)
    Fc, Tc, _ = cascade(Fm5, Tm5, CS4_P, CS4_V, CS4_DP, 20)
    print("  T_heated %d: X %.4f T_out %.1f  [20-seg X %.4f T_out %.1f]" % (th, 1 - Fo[3] / TOL_IN, To - 273.15, 1 - Fc[3] / TOL_IN, Tc - 273.15))
for p in (2000.0, 2500.0, 3000.0, 3450.0):
    Fo, To, _ = ode(Fm, Tm, p, CS4_V, CS4_DP, n=2000)
    print("  P_in %.0f kPa: X %.4f" % (p, 1 - Fo[3] / TOL_IN))
