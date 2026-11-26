import sys, math
sys.path.insert(0, sys.argv[1])
from vmodel import *

print("constants: A1 %.4f  E1 %.1f  A2F %.4f A2R %.4f ; dHr1(298) %.3f kJ/mol ; dHr2(298) %.2f" % (A1, E1, A2F, A2R, HF['Bz'] + HF['CH4'] - HF['Tol'], HF['BP'] - 2 * HF['Bz']))
dh1_900 = (hs('Bz', 900) + hs('CH4', 900) - hs('Tol', 900) - hs('H2', 900)) / 1000
dh2_900 = (hs('BP', 900) + hs('H2', 900) - 2 * hs('Bz', 900)) / 1000
print("dHr1(900 K) %.3f  dHr2(900 K) %.2f kJ/mol; cp900: %s" % (dh1_900, dh2_900, [round(cp(s, 900), 2) for s in SP]))
print("\n[A] probe 10 sweep: HYSYS vs my ODE vs my 20-segment cascade (rate at outlet state, P at segment outlet / mid)")
mx = {"c_out": [0, 0], "c_mid": [0, 0], "ode": [0, 0]}
for f, (xh, th) in HYS10.items():
    Fo, To, _ = ode(P10_F, P10_T, P10_P, f * P10_V, P10_DP, n=3000)
    Xo = 100 * (1 - Fo[3] / P10_F[3])
    Fc, Tc, _ = cascade(P10_F, P10_T, P10_P, f * P10_V, P10_DP, 20)
    Xc = 100 * (1 - Fc[3] / P10_F[3])
    Fm, Tm, _ = cascade(P10_F, P10_T, P10_P, f * P10_V, P10_DP, 20, pmode="mid")
    Xm = 100 * (1 - Fm[3] / P10_F[3])
    print("  f %.2f  HYSYS %7.3f %8.3f | ODE %7.3f %8.3f (d %+.3f, %+.3f) | c20 %7.3f %8.3f (d %+.3f, %+.3f) | c20 Pmid %7.3f (d %+.3f)" % (f, xh, th, Xo, To - 273.15, Xo - xh, To - 273.15 - th, Xc, Tc - 273.15, Xc - xh, Tc - 273.15 - th, Xm, Xm - xh))
    for key, dx, dt in (("ode", Xo - xh, To - 273.15 - th), ("c_out", Xc - xh, Tc - 273.15 - th), ("c_mid", Xm - xh, 0)):
        mx[key][0] = max(mx[key][0], abs(dx))
        mx[key][1] = max(mx[key][1], abs(dt))
print("  max |dX| points, |dT| C:", {k: (round(v[0], 3), round(v[1], 3)) for k, v in mx.items()})
Fo, To, _ = ode(P10_F, P10_T, P10_P, P10_V, P10_DP, n=3000)
Xo = 100 * (1 - Fo[3] / P10_F[3])
print("  my dT per point of conversion (base V): %.4f K ; HYSYS: %.4f K" % ((To - P10_T) / Xo, (663.8111290932089 - (1150 - 32) / 1.8) / 70.56309951130372))
for n in (500, 3000, 12000):
    Fo, To, _ = ode(P10_F, P10_T, P10_P, 1.5 * P10_V, P10_DP, n=n)
    print("  ODE n=%d at 1.5 V: X %.5f T %.4f" % (n, 100 * (1 - Fo[3] / P10_F[3]), To - 273.15))
for ns in (10, 20, 40, 80, 400):
    Fc, Tc, _ = cascade(P10_F, P10_T, P10_P, 1.5 * P10_V, P10_DP, ns)
    print("  cascade nseg=%d at 1.5 V: X %.4f T %.3f" % (ns, 100 * (1 - Fc[3] / P10_F[3]), Tc - 273.15))

print("\n[B] cs4 oracle")
Fm, Tm = mix((HEATED, T_HEATED), (QUENCH, T_QUENCH))
print("  mixed inlet T %.2f C" % (Tm - 273.15))
Fc, Tc, _ = cascade(Fm, Tm, CS4_P, CS4_V, CS4_DP, 20)
print("  20-seg at oracle V: X %.5f T_out %.3f C (HYSYS 0.75000, 653.890)" % (1 - Fc[3] / TOL_IN, Tc - 273.15))
Fo, To, _ = ode(Fm, Tm, CS4_P, CS4_V, CS4_DP, n=3000)
print("  ODE    at oracle V: X %.5f T_out %.3f C" % (1 - Fo[3] / TOL_IN, To - 273.15))
v20 = bisect(lambda v: 1 - cascade(Fm, Tm, CS4_P, v, CS4_DP, 20)[0][3] / TOL_IN, 0.75, 50, 500)
vode = bisect(lambda v: 1 - ode(Fm, Tm, CS4_P, v, CS4_DP, n=1500)[0][3] / TOL_IN, 0.75, 50, 500, it=40)
print("  V for X=0.75: 20-seg %.2f m3 ; ODE %.2f m3 (HYSYS 198.85) ; ratio ODE/20seg %.4f" % (v20, vode, vode / v20))
