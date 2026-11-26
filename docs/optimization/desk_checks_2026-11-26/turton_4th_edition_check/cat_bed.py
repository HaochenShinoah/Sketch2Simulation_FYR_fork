"""Desk estimate (not a HYSYS run): the catalytic law of Turton's Problem 13.11 (4th ed.) in R-101.

-r_tol = k c_tol c_H2^0.5 [kmol/(m3 reactor s)], k = 2.833e7 exp(-17814/T) [m^1.5/(kmol^0.5 s)], c in kmol/m3.
Thermodynamics and streams as in docs/optimization/desk_checks_2026-11-26/kinetics_laws_recheck/turton_table231.py
(ideal gas; Table 1.5 streams 6 and 7). Cases:
 (a) one adiabatic bed fed with streams 6 + 7 mixed (588.5 C), 25 -> 24 bar, to 75 % conversion;
 (b) Problem 13.11's design: bed 1 fed with stream 6 at 600 C up to 655 C; stream 7 (41 C) mixed in; bed 2 up to 655 C.
Standard library only.
"""
import math

R = 8.314462618
CP = {"H2": (27.14, 9.274e-3, -1.381e-5, 7.645e-9), "CH4": (19.25, 5.213e-2, 1.197e-5, -1.132e-8),
      "B": (-33.92, 4.739e-1, -3.017e-4, 7.130e-8), "T": (-24.35, 5.125e-1, -2.765e-4, 4.911e-8)}
HF = {"H2": 0.0, "CH4": -74.87e3, "B": 82.93e3, "T": 50.17e3}


def cp(c, T):
    a, b, cc, d = CP[c]
    return a + b * T + cc * T * T + d * T ** 3


def h(c, T):
    a, b, cc, d = CP[c]
    T0 = 298.15
    return HF[c] + a * (T - T0) + b / 2 * (T * T - T0 * T0) + cc / 3 * (T ** 3 - T0 ** 3) + d / 4 * (T ** 4 - T0 ** 4)


def H(fl, T):
    return sum(fl[c] * h(c, T) for c in fl)


def solveT(fl, Ht, Tg=900.0):
    T = Tg
    for _ in range(80):
        dT = -(H(fl, T) - Ht) / sum(fl[c] * cp(c, T) for c in fl)
        T += dT
        if abs(dT) < 1e-10:
            break
    return T


def k_cat(T):  # Problem 13.11, converted to kmol/(m3 s kPa^1.5) with c = p/(RT)
    return 2.833e7 * math.exp(-17814.0 / T) / (R * T) ** 1.5


def k_t231(T):  # Table 23.1, for comparison
    return 3.0e10 * math.exp(-25164.0 / T) / (R * T) ** 1.5


def bed(kf, feed, Tin, P, stop, dv=0.005):
    """Integrate an adiabatic plug-flow bed from conversion 0 of this feed until stop(x, T) is true."""
    H0 = H(feed, Tin)
    F0, Ft = feed["T"] / 3600.0, sum(feed.values()) / 3600.0

    def st(x):
        return {"H2": feed["H2"] - feed["T"] * x, "CH4": feed["CH4"] + feed["T"] * x,
                "B": feed["B"] + feed["T"] * x, "T": feed["T"] * (1 - x)}

    def rate(x, Tg):
        fl = st(x)
        T = solveT(fl, H0, Tg)
        return kf(T) * (P * fl["T"] / 3600 / Ft) * math.sqrt(P * max(fl["H2"], 0) / 3600 / Ft) / F0, T

    x, v, T = 0.0, 0.0, Tin
    while True:
        k1, T1 = rate(x, T)
        k2, _ = rate(x + dv * k1 / 2, T1)
        k3, _ = rate(x + dv * k2 / 2, T1)
        k4, _ = rate(x + dv * k3, T1)
        xn = x + dv * (k1 + 2 * k2 + 2 * k3 + k4) / 6
        Tn = solveT(st(xn), H0, T1)
        if stop(xn, Tn):
            # linear interpolation inside the last step
            fx = 1.0 if not hasattr(stop, "frac") else stop.frac(x, T, xn, Tn)
            return x + fx * (xn - x), v + fx * dv, T + fx * (Tn - T), st(x + fx * (xn - x))
        x, v, T = xn, v + dv, Tn


S6 = {"H2": 735.4, "CH4": 317.3, "B": 7.6, "T": 144.0}
S7 = {"H2": 25.2, "CH4": 16.95, "B": 0.37, "T": 0.04}
MIX = {c: S6[c] + S7[c] for c in S6}
T_S6, T_S7, T_MAX = 873.15, 314.15, 928.15
Tmix = solveT(MIX, H(S6, T_S6) + H(S7, T_S7))
toluene_in = S6["T"] + S7["T"]


class UntilX:
    def __init__(self, x):
        self.x = x

    def __call__(self, x, T):
        return x >= self.x

    def frac(self, x0, T0, x1, T1):
        return (self.x - x0) / (x1 - x0)


class UntilT:
    def __init__(self, T):
        self.T = T

    def __call__(self, x, T):
        return T >= self.T

    def frac(self, x0, T0, x1, T1):
        return (self.T - T0) / (T1 - T0)


print("mixed inlet (6 + 7): %.2f C" % (Tmix - 273.15))
for name, kf in (("Problem 13.11 catalytic law", k_cat), ("Table 23.1 thermal law", k_t231)):
    print("==", name, ": k at 588.5 C = %.4g, at 655 C = %.4g (m^1.5/(kmol^0.5 s) form: %.4g)"
          % (kf(Tmix) * (R * Tmix) ** 1.5, kf(T_MAX) * (R * T_MAX) ** 1.5, kf(Tmix) * (R * Tmix) ** 1.5))
    for P in (2500.0, 2400.0):
        x, v, T, _ = bed(kf, MIX, Tmix, P, UntilX(0.75), dv=0.002 if kf is k_cat else 0.2)
        print("  (a) one bed, mixed inlet, %.0f bar: V(75 %%) = %.2f m3, outlet %.1f C" % (P / 100, v, T - 273.15))
    # (b) Problem 13.11's two beds, 25 bar in bed 1 and 24.5 bar in bed 2
    x1, v1, T1, out1 = bed(kf, S6, T_S6, 2500.0, UntilT(T_MAX), dv=0.002 if kf is k_cat else 0.2)
    conv1 = (S6["T"] - out1["T"]) / toluene_in
    feed2 = {c: out1[c] + S7[c] for c in S6}
    T2in = solveT(feed2, H(out1, T1) + H(S7, T_S7))
    x2, v2, T2, out2 = bed(kf, feed2, T2in, 2450.0, UntilT(T_MAX), dv=0.002 if kf is k_cat else 0.2)
    conv = (toluene_in - out2["T"]) / toluene_in
    print("  (b) bed 1: stream 6 at 600 C -> 655 C: %.2f m3, conversion %.3f of all toluene; quench to %.1f C;"
          % (v1, conv1, T2in - 273.15))
    print("      bed 2 -> 655 C: %.2f m3; total %.2f m3, overall conversion %.3f" % (v2, v1 + v2, conv))
print("Turton Table 1.7: catalyst bed 10 m x 2.3 m = %.1f m3 (section 23.5.1 prints 41.5 m3); vessel 14.2 m: %.1f m3"
      % (math.pi / 4 * 2.3 ** 2 * 10, math.pi / 4 * 2.3 ** 2 * 14.2))
