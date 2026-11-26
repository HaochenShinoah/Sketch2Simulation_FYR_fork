"""Red-team reactor model for cs4 (standard library only), written for this review.

Adiabatic ideal-gas reactor for toluene + H2 -> benzene + CH4 (and, optionally, 2 benzene <-> diphenyl + H2).
Heat capacities: Smith, Van Ness & Abbott form Cp/R = A + B T + C T^2 + D T^-2 for H2, CH4, benzene, toluene
(constants RECALLED; they reproduce Cp(298)/R = 12.922 and 10.259 that an earlier reviewer verified);
diphenyl: cubic polynomial of Reid, Prausnitz & Poling (RECALLED; used only in the side-reaction scenario).
Rate law: the project's (hysys_cs4_oracle.py): A = 3.686e6 lbmol/(ft3 min psia^1.5), E = 90,800 Btu/lbmol.
Species order: H2, CH4, Bz, Tol, BP.
"""
import math

R = 8.314462618
LB, FT, PSI = 0.45359237, 0.3048, 6.894757293
T0 = 298.15
SV = {  # A, B, C, D of Cp/R
    0: (3.249, 0.422e-3, 0.0, 0.083e5),
    1: (1.702, 9.081e-3, -2.164e-6, 0.0),
    2: (-0.206, 39.064e-3, -13.301e-6, 0.0),
    3: (0.290, 47.052e-3, -15.716e-6, 0.0),
}
BP_CP = (-97.07, 1.106, -8.855e-4, 2.790e-7)  # J/mol/K cubic
HF = [0.0, -74520.0, 82930.0, 50170.0, 182210.0]  # J/mol = kJ/kmol

A1 = 3.686e6 * LB / (FT ** 3 * 60.0) / PSI ** 1.5      # kmol/(m3 s kPa^1.5)
E1 = 90800.0 * 2.326                                   # kJ/kmol
A2F = 5.987e4 * LB / (FT ** 3 * 60.0) / PSI ** 2
A2R = 2.553e5 * LB / (FT ** 3 * 60.0) / PSI ** 2


def cp(i, T):
    if i == 4:
        a, b, c, d = BP_CP
        return a + b * T + c * T * T + d * T ** 3
    a, b, c, d = SV[i]
    return R * (a + b * T + c * T * T + d / (T * T))


def h(i, T):
    """kJ/kmol relative to the elements at 298.15 K."""
    if i == 4:
        a, b, c, d = BP_CP
        f = lambda t: a * t + b * t * t / 2 + c * t ** 3 / 3 + d * t ** 4 / 4
        return HF[i] + f(T) - f(T0)
    a, b, c, d = SV[i]
    f = lambda t: a * t + b * t * t / 2 + c * t ** 3 / 3 - d / t
    return HF[i] + R * (f(T) - f(T0))


def H(F, T):
    return sum(F[i] * h(i, T) for i in range(5) if F[i])


def CP(F, T):
    return sum(F[i] * cp(i, T) for i in range(5) if F[i])


def T_of_H(F, Htot, guess=900.0):
    T = guess
    for _ in range(80):
        d = (H(F, T) - Htot) / CP(F, T)
        T -= d
        if abs(d) < 1e-11:
            break
    return T


def mix(Fa, Ta, Fb, Tb):
    F = [Fa[i] + Fb[i] for i in range(5)]
    return F, T_of_H(F, H(Fa, Ta) + H(Fb, Tb), 850.0)


def rates(F, T, P, side=False, a1=1.0, eR=None):
    ft = sum(F)
    y = [max(v, 0.0) / ft for v in F]
    k = math.exp(-(eR * R if eR else E1) / (R * T))
    r1 = a1 * A1 * k * (y[3] * P) * math.sqrt(y[0] * P)
    r2 = 0.0
    if side:
        k2 = math.exp(-E1 / (R * T))
        r2 = A2F * k2 * (y[2] * P) ** 2 - A2R * k2 * (y[4] * P) * (y[0] * P)
    return r1, r2


def apply(F, x1, x2=0.0):
    return [F[0] - x1 + x2, F[1] + x1, F[2] + x1 - 2 * x2, F[3] - x1, F[4] + x2]


def pfr(F0, Tin, P0, V, dP, side=False, a1=1.0, eR=None, n=1500, p_at=None):
    """Plug flow, RK4 on the extents; T from the enthalpy balance. p_at(v) overrides the pressure profile."""
    H0 = H(F0, Tin)
    x = [0.0, 0.0]
    Tg = Tin
    hstep = V / n
    pf = p_at if p_at else (lambda v: P0 - dP * v / V)

    def f(xx, v, tg):
        F = apply(F0, xx[0], xx[1])
        T = T_of_H(F, H0, tg)
        return rates(F, T, pf(v), side, a1, eR), T

    tmax = Tin
    for i in range(n):
        v = i * hstep
        k1, Tg = f(x, v, Tg)
        k2, _ = f([x[j] + hstep / 2 * k1[j] for j in (0, 1)], v + hstep / 2, Tg)
        k3, _ = f([x[j] + hstep / 2 * k2[j] for j in (0, 1)], v + hstep / 2, Tg)
        k4, _ = f([x[j] + hstep * k3[j] for j in (0, 1)], v + hstep, Tg)
        x = [x[j] + hstep / 6 * (k1[j] + 2 * k2[j] + 2 * k3[j] + k4[j]) for j in (0, 1)]
        Fn = apply(F0, x[0], x[1])
        Tg = T_of_H(Fn, H0, Tg)
        tmax = max(tmax, Tg)
    return apply(F0, x[0], x[1]), Tg, tmax


def segments(F0, Tin, P0, V, dP, nseg=20, a1=1.0, eR=None, p_frac=None):
    """nseg equal well-mixed segments in series, rate and pressure at each segment's outlet (main reaction only)."""
    F, T = list(F0), Tin
    vs = V / nseg
    for s in range(nseg):
        frac = (s + 1.0) / nseg
        P = P0 - dP * (p_frac(frac) if p_frac else frac)
        Hin = H(F, T)
        Fin = F
        lo, hi = 0.0, Fin[3] * (1 - 1e-13)
        Tg = T
        for _ in range(90):
            m = 0.5 * (lo + hi)
            Fo = apply(Fin, m)
            To = T_of_H(Fo, Hin, Tg)
            if m - rates(Fo, To, P, False, a1, eR)[0] * vs < 0:
                lo = m
            else:
                hi = m
        m = 0.5 * (lo + hi)
        F = apply(Fin, m)
        T = T_of_H(F, Hin, Tg)
    return F, T


def bisect(fun, target, lo, hi, it=70):
    """fun increasing in its argument."""
    for _ in range(it):
        m = 0.5 * (lo + hi)
        if fun(m) < target:
            lo = m
        else:
            hi = m
    return 0.5 * (lo + hi)


def kmolh(v):
    return [a / 3600.0 for a in v]


# cs4 oracle (probe11_cs4_oracle.json, snapshot.streams); order H2, CH4, Bz, Tol, BP; kmol/h
HEATED_H = [735.063641451957, 318.5292108902805, 7.682795976800263, 144.19084781982937, 0.0]
QUENCH_H = [25.211005700913773, 17.04051711113067, 0.3914525780890304, 0.04499969243781018, 0.0]
HEATED, QUENCH = kmolh(HEATED_H), kmolh(QUENCH_H)
T_QUENCH = 44.99698546493357 + 273.15
P_IN, DP, V_OR = 2500.0, 100.0, 198.85227732851965
