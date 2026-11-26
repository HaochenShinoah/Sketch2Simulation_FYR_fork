"""Run 2: the schema example's search window under the thermal law (B9 h, Q1). See the printed headers.

'fixed feed': the oracle's two reactor feeds; only the heater outlet and the volume change.
'loop': toluene recycle emulated - the toluene in Heated Feed is set so that the toluene converted equals the
oracle's 108.18 kmol/h (what the plant converts at steady state at the fixed fresh feed); gas flows held. Indicative.
20 segments (HYSYS's scheme), main reaction only, quench at the inlet, 2500 -> 2400 kPa.
"""
import sys
from fast import *

TOL_CONV = (HEATED_H[3] + QUENCH_H[3]) - 36.05895950821691  # kmol/h converted at the oracle


def run(Th_C, V, tol_heated=None, nseg=20, a1=1.0, eR=None):
    Fh = list(HEATED)
    if tol_heated is not None:
        Fh[3] = tol_heated / 3600.0
    F0, Tm = mix(Fh, Th_C + 273.15, QUENCH, T_QUENCH)
    Fo, To = seg_fast(F0, Tm, P_IN, V, DP, nseg, a1, eR)
    return 1 - Fo[3] / F0[3], To - 273.15, (F0[3] - Fo[3]) * 3600.0, Tm - 273.15


def loop(Th_C, V, a1=1.0, eR=None):
    f = lambda tol: run(Th_C, V, tol, a1=a1, eR=eR)[2] - TOL_CONV
    lo, hi = TOL_CONV - QUENCH_H[3] + 1e-9, 4000.0
    if f(hi) < 0:
        return None
    tol = root(f, lo, hi, 1e-9)
    X, To, conv, Tm = run(Th_C, V, tol, a1=a1, eR=eR)
    return X, To, tol, Tm


def P(*a):
    print(*a)
    sys.stdout.flush()


# quick agreement test of the fast segment solver with the slow one
F0, Tm = mix(HEATED, 873.15, QUENCH, T_QUENCH)
a = segments(F0, Tm, P_IN, V_OR, DP, 20)
b = seg_fast(F0, Tm, P_IN, V_OR, DP, 20)
P("solver check: toluene out %.9e (bisection) %.9e (fast); T %.6f %.6f" % (a[0][3], b[0][3], a[1], b[1]))

P("== check of the loop emulation against HYSYS closed-loop points (probe 11)")
for V, Th, hys in ((180.0, 600.0, 69.61), (220.0, 600.0, 80.16), (V_OR, 605.0, 82.69), (V_OR, 595.0, 66.41), (V_OR, 600.0, 75.00)):
    r = loop(Th, V)
    P("  V %.2f, heater %.0f C: loop model X = %.2f %% (HYSYS %.2f), effluent %.1f C" % (V, Th, 100 * r[0], hys, r[1]))

Ts = [600, 610, 620, 625, 630, 640, 650]
Vs = [100.0, 150.0, V_OR, 250.0, 300.0, 400.0]
P("== fixed feed: conversion % / effluent C over the example window (* = effluent above 700 C)")
P("   V m3    " + "  ".join("%12d" % t for t in Ts))
for V in Vs:
    row = []
    for t in Ts:
        X, To, *_ = run(t, V)
        row.append("%5.1f/%5.1f%s" % (100 * X, To, "*" if To > 700 else " "))
    P("  %7.2f  " % V + "  ".join(row))

P("== loop emulation: conversion % / effluent C (* = effluent above 700 C)")
for V in Vs:
    row = []
    for t in Ts:
        r = loop(t, V)
        row.append("%5.1f/%5.1f%s" % (100 * r[0], r[1], "*" if r[1] > 700 else " "))
    P("  %7.2f  " % V + "  ".join(row))

P("== heater outlet at which the effluent reaches 700 C, and the conversion there")
for V in Vs:
    th_f = root(lambda t: run(t, V)[1] - 700.0, 590.0, 665.0, 1e-6)
    Xf = run(th_f, V)[0]
    th_l = root(lambda t: loop(t, V)[1] - 700.0, 590.0, 665.0, 1e-6)
    Xl = loop(th_l, V)[0]
    P("  V %7.2f: fixed feed %.1f C (X %.1f %%) ; loop %.1f C (X %.1f %%)" % (V, th_f, 100 * Xf, th_l, 100 * Xl))


def at_X(Xt, Th_C, a1=1.0, eR=None):
    """Loop emulation with the conversion given: the feed follows, then the volume from the kinetics."""
    tol_heated = TOL_CONV / Xt - QUENCH_H[3]
    V = root(lambda V: run(Th_C, V, tol_heated, a1=a1, eR=eR)[0] - Xt, 1.0, 6000.0, 1e-9)
    X, To, conv, Tm = run(Th_C, V, tol_heated, a1=a1, eR=eR)
    return V, To, tol_heated, Tm


P("== loop emulation along the 700 C limit: the volume needed for a given conversion")
store = {}
for Xt in (0.60, 0.75, 0.85, 0.90, 0.95, 0.97, 0.98, 0.99):
    th = root(lambda t: at_X(Xt, t)[1] - 700.0, 590.0, 690.0, 1e-7)
    V, To, tolh, Tm = at_X(Xt, th)
    store[Xt] = (th, V)
    P("  X %.2f: heater %.1f C (mixed inlet %.1f C), V %.1f m3, effluent %.1f C, toluene in Heated Feed %.1f kmol/h" % (Xt, th, Tm, V, To, tolh))

P("== loop emulation at fixed heater outlets: volume for a given conversion, and the effluent")
for th in (600.0, 620.0, 630.0):
    for Xt in (0.75, 0.90, 0.95, 0.98):
        V, To, tolh, Tm = at_X(Xt, th)
        P("  heater %.0f C, X %.2f: V %.1f m3, effluent %.1f C%s" % (th, Xt, V, To, "  (above 700 C)" if To > 700 else ""))

P("== a design on the 700 C limit (X 0.97) re-evaluated as a FIXED design under other rate constants (loop emulation)")
th, Vd = store[0.97]
for lab, a1, eR in (("project", 1.0, None), ("E/R 25,616 K", 1.0, 25616.0), ("k x0.5", 0.5, None), ("k x0.8", 0.8, None), ("k x1.25", 1.25, None)):
    r = loop(th, Vd, a1=a1, eR=eR)
    P("  heater %.1f C, V %.1f m3 under %-13s: X = %.1f %%, effluent %.1f C" % (th, Vd, lab, 100 * r[0], r[1]))
P("== the oracle (600 C, 198.85 m3) as a fixed design under other rate constants (loop emulation)")
for lab, a1, eR in (("project", 1.0, None), ("E/R 25,616 K", 1.0, 25616.0), ("k x0.5", 0.5, None), ("k x1.25", 1.25, None)):
    r = loop(600.0, V_OR, a1=a1, eR=eR)
    P("  %-13s X = %.1f %%, effluent %.1f C, toluene in Heated Feed %.1f kmol/h" % (lab, 100 * r[0], r[1], r[2]))
