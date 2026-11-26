"""Verifier's own adiabatic ideal-gas HDA reactor model (stdlib only), written independently of
r-agents/scripts/k1_hda.py. Thermo data: cubic ideal-gas Cp polynomials and heats of formation as
tabulated by Reid, Prausnitz and Poling (4th ed., app. A) - RECALLED from memory, not re-read; they are a
different data set from the NIST tables the first investigator used.
Species order: H2, CH4, Bz, Tol, BP.
"""
import math

R = 8.314462618
LB, FT, PSI = 0.45359237, 0.3048, 6.894757293
CP = {  # J/mol/K = kJ/kmol/K ; Cp = a + bT + cT^2 + dT^3
    "H2": (27.14, 9.274e-3, -1.381e-5, 7.645e-9),
    "CH4": (19.25, 5.213e-2, 1.197e-5, -1.132e-8),
    "Bz": (-33.92, 4.739e-1, -3.017e-4, 7.130e-8),
    "Tol": (-24.35, 5.125e-1, -2.765e-4, 4.911e-8),
    "BP": (-97.07, 1.106, -8.855e-4, 2.790e-7),
}
HF = {"H2": 0.0, "CH4": -74.90, "Bz": 82.98, "Tol": 50.03, "BP": 182.21}  # kJ/mol, 298.15 K
SP = ["H2", "CH4", "Bz", "Tol", "BP"]
T0 = 298.15

A1 = 3.686e6 * LB / (FT ** 3 * 60.0) / PSI ** 1.5
E1 = 90800.0 * 2.326
A2F = 5.987e4 * LB / (FT ** 3 * 60.0) / PSI ** 2
A2R = 2.553e5 * LB / (FT ** 3 * 60.0) / PSI ** 2


def cp(s, T):
    a, b, c, d = CP[s]
    return a + b * T + c * T * T + d * T ** 3


def hs(s, T):  # kJ/kmol
    a, b, c, d = CP[s]
    f = lambda t: a * t + b * t * t / 2 + c * t ** 3 / 3 + d * t ** 4 / 4
    return 1000.0 * HF[s] + f(T) - f(T0)


def Htot(F, T):
    return sum(F[i] * hs(SP[i], T) for i in range(5))


def Cptot(F, T):
    return sum(F[i] * cp(SP[i], T) for i in range(5))


def T_from_H(F, H, guess):
    T = guess
    for _ in range(60):
        d = (Htot(F, T) - H) / Cptot(F, T)
        T -= d
        if abs(d) < 1e-10:
            break
    return T


def mix(a, b):
    F = [a[0][i] + b[0][i] for i in range(5)]
    H = Htot(a[0], a[1]) + Htot(b[0], b[1])
    return F, T_from_H(F, H, 800.0)


def rates(F, T, P, side=False, a2=1.0, a1=1.0, e1=None):
    ft = sum(F)
    y = [max(v, 0.0) / ft for v in F]
    k = math.exp(-(e1 if e1 else E1) / (R * T))
    r1 = a1 * A1 * k * (y[3] * P) * math.sqrt(y[0] * P)
    r2 = 0.0
    if side:
        r2 = a2 * (A2F * k * (y[2] * P) ** 2 - A2R * k * (y[4] * P) * (y[0] * P))
    return r1, r2


def apply(F, x1, x2):
    return [F[0] - x1 + x2, F[1] + x1, F[2] + x1 - 2 * x2, F[3] - x1, F[4] + x2]


def ode(F0, T0_, P0, V, dP, side=False, a2=1.0, a1=1.0, e1=None, n=4000, track=None):
    """Plug flow: integrate extents (x1, x2) with RK4; T from the enthalpy balance at every stage."""
    H0 = Htot(F0, T0_)
    x = [0.0, 0.0]
    Tg = T0_
    tmax = T0_
    h = V / n

    def f(xx, v, tg):
        F = apply(F0, xx[0], xx[1])
        T = T_from_H(F, H0, tg)
        r1, r2 = rates(F, T, P0 - dP * v / V, side, a2, a1, e1)
        return (r1, r2), T

    for i in range(n):
        v = i * h
        k1, Tg = f(x, v, Tg)
        k2, _ = f([x[j] + h / 2 * k1[j] for j in (0, 1)], v + h / 2, Tg)
        k3, _ = f([x[j] + h / 2 * k2[j] for j in (0, 1)], v + h / 2, Tg)
        k4, _ = f([x[j] + h * k3[j] for j in (0, 1)], v + h, Tg)
        x = [x[j] + h / 6 * (k1[j] + 2 * k2[j] + 2 * k3[j] + k4[j]) for j in (0, 1)]
        F = apply(F0, x[0], x[1])
        Tg = T_from_H(F, H0, Tg)
        tmax = max(tmax, Tg)
        if track is not None:
            track.append((v + h, Tg))
    return apply(F0, x[0], x[1]), Tg, tmax


def cascade(F0, T0_, P0, V, dP, nseg=20, side=False, a2=1.0, a1=1.0, e1=None, pmode="out"):
    """nseg equal well-mixed segments, rate at the segment's OUTLET state."""
    F, T = list(F0), T0_
    vs = V / nseg
    tmax = T
    for s in range(nseg):
        P = P0 - dP * {"out": s + 1.0, "mid": s + 0.5, "in": float(s)}[pmode] / nseg
        H = Htot(F, T)
        Fin = F
        Tin = T

        def res(x):
            Fo = apply(Fin, x[0], x[1])
            To = T_from_H(Fo, H, Tin)
            r1, r2 = rates(Fo, To, P, side, a2, a1, e1)
            return [x[0] - r1 * vs, x[1] - r2 * vs], Fo, To

        x2 = 0.0
        x1 = 0.0
        for outer in range(60):
            lo, hi = 0.0, Fin[3] * (1 - 1e-12)
            for _ in range(80):
                m = 0.5 * (lo + hi)
                if res([m, x2])[0][0] < 0:
                    lo = m
                else:
                    hi = m
            x1 = 0.5 * (lo + hi)
            if not side:
                break
            a, b = x2, x2 + 1e-9 + 1e-6 * abs(x2)
            fa, fb = res([x1, a])[0][1], res([x1, b])[0][1]
            for _ in range(60):
                if fb == fa:
                    break
                c = b - fb * (b - a) / (fb - fa)
                a, fa = b, fb
                b, fb = c, res([x1, c])[0][1]
                if abs(b - a) < 1e-15:
                    break
            done = abs(b - x2) < 1e-14
            x2 = b
            if done:
                break
        _, F, T = res([x1, x2])
        tmax = max(tmax, T)
    return F, T, tmax


def bisect(fun, target, lo, hi, it=60):
    for _ in range(it):
        m = 0.5 * (lo + hi)
        if fun(m) < target:
            lo = m
        else:
            hi = m
    return 0.5 * (lo + hi)


def kmolh(v):
    return [a / 3600.0 for a in v]


def f2k(f):
    return (f - 32.0) / 1.8 + 273.15


# probe 10 (Luyben reactor)
P10_F = kmolh([5000.0 * LB * z for z in (0.4169, 0.4922, 0.0080, 0.0829, 0.0)])
P10_T = f2k(1150.0)
P10_P = 521.0 * PSI
P10_V = math.pi / 4 * (9.53 * FT) ** 2 * 57.0 * FT
P10_DP = 17.0 * PSI
HYS10 = {0.5: (34.842, 642.214), 0.75: (53.665, 653.601), 1.0: (70.563, 663.811), 1.25: (83.177, 671.427),
         1.5: (91.052, 676.179), 1.75: (95.396, 678.799), 2.0: (97.647, 680.157)}
# cs4 oracle (probe11_cs4_oracle.json, snapshot.streams), order H2, CH4, Bz, Tol, BP
HEATED = kmolh([735.063641451957, 318.5292108902805, 7.682795976800263, 144.19084781982937, 0.0])
QUENCH = kmolh([25.211005700913773, 17.04051711113067, 0.3914525780890304, 0.04499969243781018, 0.0])
T_HEATED, T_QUENCH = 600.0 + 273.15, 44.99698546493357 + 273.15
CS4_P, CS4_DP, CS4_V = 2500.0, 100.0, 198.85227732851965
TOL_IN = HEATED[3] + QUENCH[3]
