"""vmodel.py - the verifier's own model of the cs4 (HDA) reactor. Standard library only.

    toluene + H2 -> benzene + CH4,   r = A exp(-E/(R T)) p_T p_H2^0.5   [kmol/(m3 s)], p in kPa, per m3 of reactor

Written without reusing any code of the first investigator's hda_pfr.py, and with different numerics:

  PLUG FLOW, method Q ("quadrature"): the total molar flow is constant (1 + 1 -> 1 + 1) and the pressure is linear in
  V/V_tot, so the adiabatic plug-flow balance separates.  With xi = F_T0 (1 - exp(-u)):

        V_tot * Int_{ta}^{tb} P(t)^1.5 dt  =  F_tot^1.5 * Int_0^u du / ( k(T(u)) * sqrt(F_H2(u)) )

  (t = V/V_tot).  The left side is closed form; the right side is a smooth integral done by Gauss-Legendre quadrature
  with T(u) from the algebraic adiabatic enthalpy balance.  Inverted for u by a bracketed Newton iteration.

  PLUG FLOW, method B: the five ODEs dF_i/dV = nu_i r, dT/dV = (-dH_rxn(T)) r / sum(F_i Cp_i), integrated by a
  Gragg-Bulirsch-Stoer extrapolation scheme with step-size control (no algebraic enthalpy solve at all).

  SEGMENTS: n equal sub-volumes, each a small adiabatic stirred tank (rate at the outlet state of the sub-volume),
  solved by Brent's method; the pressure used in a sub-volume can be taken at its outlet, its inlet or its middle.

Units: flows kmol/h, T K, P kPa, V m3, enthalpy J/mol; the rate is converted to kmol/(m3 h).
"""
import math

R = 8.314462618            # J/(mol K)
T0 = 298.15
SP = ("tol", "h2", "ch4", "bz")
NU = {"tol": -1.0, "h2": -1.0, "ch4": 1.0, "bz": 1.0}

# rate constants as the probes write them (hysys_cs4_oracle.py lines 75-77): Luyben, lbmol/(ft3 min psia^1.5), Btu/lbmol
A_SI = 3.686e6 * 0.45359237 / (0.3048 ** 3 * 60.0) / 6.894757293168361 ** 1.5     # kmol/(m3 s kPa^1.5)
E_SI = 90800.0 * 2.326                                                            # kJ/kmol = J/mol


# ------------------------------------------------------------------------------------------------ thermo sets
class Poly4:
    """Cp/R = A + B T + C T^2 + D T^-2 (Smith, Van Ness & Abbott, Table C.1) and Hf(298.15 K)."""
    def __init__(self, cpc, hf, name):
        self.c, self.hf, self.name = cpc, dict(hf), name

    def cp(self, s, T):
        a, b, c, d = self.c[s]
        return R * (a + b * T + c * T * T + d / (T * T))

    def h(self, s, T):
        a, b, c, d = self.c[s]
        return self.hf[s] + R * (a * (T - T0) + 0.5 * b * (T * T - T0 * T0) + c / 3.0 * (T ** 3 - T0 ** 3) + d * (1.0 / T0 - 1.0 / T))


SVNA_CP = {"h2": (3.249, 0.422e-3, 0.0, 0.083e5), "ch4": (1.702, 9.081e-3, -2.164e-6, 0.0),
           "bz": (-0.206, 39.064e-3, -13.301e-6, 0.0), "tol": (0.290, 47.052e-3, -15.716e-6, 0.0)}
SVNA_HF = {"tol": 50170.0, "bz": 82930.0, "ch4": -74520.0, "h2": 0.0}


def svna(hf=None):
    return Poly4(SVNA_CP, hf or SVNA_HF, "SVNA")


class Mixed:
    """Per-species callables: cpfun[s](T) J/mol/K and hfun[s](T) J/mol (absolute, incl. Hf)."""
    def __init__(self, cpfun, hfun, name):
        self.cpfun, self.hfun, self.name = cpfun, hfun, name

    def cp(self, s, T):
        return self.cpfun[s](T)

    def h(self, s, T):
        return self.hfun[s](T)


def shomate(coef, hf):
    """NIST Shomate form: Cp = A + B t + C t^2 + D t^3 + E/t^2, t = T/1000;
    H - H298 = A t + B t^2/2 + C t^3/3 + D t^4/4 - E/t + F - H (kJ/mol)."""
    A, B, C, D, E, F, G, H = coef

    def cp(T):
        t = T / 1000.0
        return A + B * t + C * t * t + D * t ** 3 + E / (t * t)

    def h(T):
        t = T / 1000.0
        return hf + 1000.0 * (A * t + B * t * t / 2.0 + C * t ** 3 / 3.0 + D * t ** 4 / 4.0 - E / t + F - H)
    return cp, h


def table_cp(ts, cps, hf):
    """Cp table -> piecewise CUBIC HERMITE interpolant with finite-difference slopes (not a natural spline) and its
    integral by 4-point Gauss-Legendre per piece (exact for cubics)."""
    n = len(ts)
    m = [0.0] * n
    for i in range(n):
        if i == 0:
            m[i] = (cps[1] - cps[0]) / (ts[1] - ts[0])
        elif i == n - 1:
            m[i] = (cps[-1] - cps[-2]) / (ts[-1] - ts[-2])
        else:
            h0, h1 = ts[i] - ts[i - 1], ts[i + 1] - ts[i]
            d0, d1 = (cps[i] - cps[i - 1]) / h0, (cps[i + 1] - cps[i]) / h1
            m[i] = (h1 * d0 + h0 * d1) / (h0 + h1)

    def cp(T):
        i = 0
        while i < n - 2 and T > ts[i + 1]:
            i += 1
        h = ts[i + 1] - ts[i]
        s = (T - ts[i]) / h
        return ((2 * s ** 3 - 3 * s * s + 1) * cps[i] + (s ** 3 - 2 * s * s + s) * h * m[i]
                + (-2 * s ** 3 + 3 * s * s) * cps[i + 1] + (s ** 3 - s * s) * h * m[i + 1])

    gx = (-0.8611363115940526, -0.3399810435848563, 0.3399810435848563, 0.8611363115940526)
    gw = (0.3478548451374538, 0.6521451548625461, 0.6521451548625461, 0.3478548451374538)

    def integ(a, b):
        tot = 0.0
        knots = [a] + [t for t in ts if a < t < b] + [b]
        for lo, hi in zip(knots[:-1], knots[1:]):
            mid, half = 0.5 * (lo + hi), 0.5 * (hi - lo)
            tot += half * sum(w * cp(mid + half * x) for x, w in zip(gx, gw))
        return tot

    def h(T):
        return hf + (integ(T0, T) if T >= T0 else -integ(T, T0))
    return cp, h


# ------------------------------------------------------------------------------------------------ basic balances
def total(F):
    return F["tol"] + F["h2"] + F["ch4"] + F["bz"]


def Hflow(th, F, T):
    return sum(F[s] * th.h(s, T) for s in SP)


def Cpflow(th, F, T):
    return sum(F[s] * th.cp(s, T) for s in SP)


def T_of_H(th, F, H, Tg):
    """Temperature at which the stream F carries the enthalpy flow H (Newton on the heat capacity)."""
    T = Tg
    for _ in range(60):
        f = Hflow(th, F, T) - H
        dT = f / Cpflow(th, F, T)
        T -= dT
        if abs(dT) < 1e-10:
            return T
    raise RuntimeError("T_of_H: no convergence")


def mix(th, streams):
    """Adiabatic mixing of [(F, T), ...] (ideal gas: pressure does not matter) -> (F, T)."""
    F = {s: sum(st[0][s] for st in streams) for s in SP}
    H = sum(Hflow(th, st[0], st[1]) for st in streams)
    Tg = sum(total(st[0]) * st[1] for st in streams) / total(F)
    return F, T_of_H(th, F, H, Tg)


def dHr(th, T):
    return sum(NU[s] * th.h(s, T) for s in SP)


def react(F, xi):
    return {s: F[s] + NU[s] * xi for s in SP}


def kT(T, A=A_SI, E=E_SI):
    return A * math.exp(-E / (R * T))


def rate(F, T, P, A=A_SI, E=E_SI):
    """kmol/(m3 h)"""
    ft = total(F)
    yt, yh = max(F["tol"], 0.0) / ft, max(F["h2"], 0.0) / ft
    return 3600.0 * kT(T, A, E) * (yt * P) * math.sqrt(yh * P)


# ------------------------------------------------------------------------------------------------ Gauss-Legendre
def gauss_legendre(n):
    xs, ws = [], []
    for i in range(1, n + 1):
        x = math.cos(math.pi * (i - 0.25) / (n + 0.5))
        for _ in range(100):
            p0, p1 = 1.0, x
            for k in range(2, n + 1):
                p0, p1 = p1, ((2 * k - 1) * x * p1 - (k - 1) * p0) / k
            dp = n * (x * p1 - p0) / (x * x - 1.0)
            dx = p1 / dp
            x -= dx
            if abs(dx) < 1e-15:
                break
        p0, p1 = 1.0, x
        for k in range(2, n + 1):
            p0, p1 = p1, ((2 * k - 1) * x * p1 - (k - 1) * p0) / k
        dp = n * (x * p1 - p0) / (x * x - 1.0)
        xs.append(x)
        ws.append(2.0 / ((1.0 - x * x) * dp * dp))
    return xs, ws


_GL = {}


def gl(n):
    if n not in _GL:
        _GL[n] = gauss_legendre(n)
    return _GL[n]


def p15_integral(Pin, dP, ta, tb):
    """Int_{ta}^{tb} (Pin - dP t)^1.5 dt"""
    if abs(dP) < 1e-12:
        return Pin ** 1.5 * (tb - ta)
    return ((Pin - dP * ta) ** 2.5 - (Pin - dP * tb) ** 2.5) / (2.5 * dP)


# ------------------------------------------------------------------------------------------------ plug flow, method Q
class SectionQ:
    """One adiabatic plug-flow section fed with F0 at Tin; kinetic load W = V_tot * Int P^1.5 dt [m3 kPa^1.5]."""
    def __init__(self, th, F0, Tin, A=A_SI, E=E_SI, kfun=None, nq=40):
        self.th, self.F0, self.Tin, self.A, self.E, self.nq = th, F0, Tin, A, E, nq
        self.H0 = Hflow(th, F0, Tin)
        self.ft = total(F0)
        self.kfun = kfun     # optional alternative: kfun(T, F, P-free) -> see integrand

    def state(self, u, Tg=None):
        xi = self.F0["tol"] * (1.0 - math.exp(-u))
        F = react(self.F0, xi)
        T = T_of_H(self.th, F, self.H0, Tg or self.Tin)
        return xi, F, T

    def integrand(self, u):
        xi, F, T = self.state(u)
        k = self.kfun(T) if self.kfun else kT(T, self.A, self.E)
        return self.ft ** 1.5 / (3600.0 * k * math.sqrt(F["h2"]))

    def G(self, u):
        """Int_0^u integrand du, composite Gauss-Legendre on panels of width <= 1 in u."""
        if u <= 0.0:
            return 0.0
        xs, ws = gl(self.nq)
        npan = max(1, int(math.ceil(u / 1.0)))
        tot = 0.0
        for j in range(npan):
            a, b = u * j / npan, u * (j + 1) / npan
            mid, half = 0.5 * (a + b), 0.5 * (b - a)
            tot += half * sum(w * self.integrand(mid + half * x) for x, w in zip(xs, ws))
        return tot

    def u_for_W(self, W):
        """u with G(u) = W: Newton with a bracket (G is increasing)."""
        if W <= 0.0:
            return 0.0
        lo, hi = 0.0, 1.0
        while self.G(hi) < W:
            lo, hi = hi, hi * 2.0
            if hi > 60.0:
                return hi
        u = 0.5 * (lo + hi)
        for _ in range(100):
            g = self.G(u) - W
            if g > 0.0:
                hi = u
            else:
                lo = u
            un = u - g / self.integrand(u)
            if not (lo < un < hi):
                un = 0.5 * (lo + hi)
            if abs(un - u) < 1e-13 * max(1.0, u):
                u = un
                break
            u = un
        return u

    def run(self, W):
        u = self.u_for_W(W)
        xi, F, T = self.state(u)
        return xi, F, T

    def W_for_xi(self, xi):
        u = -math.log(1.0 - xi / self.F0["tol"])
        return self.G(u)


# ------------------------------------------------------------------------------------------------ plug flow, method B
def bulirsch_stoer(f, x0, y0, x1, rtol=1e-11, atol=1e-13, hfirst=None):
    """Gragg-Bulirsch-Stoer: modified midpoint with sub-step numbers 2,4,...,16 and Aitken-Neville extrapolation in h^2."""
    seq = (2, 4, 6, 8, 10, 12, 14, 16)
    x, y = x0, list(y0)
    H = hfirst or (x1 - x0) / 8.0
    nsteps = 0
    nfev = 0
    ny = len(y)
    while (x1 - x) > 1e-14 * max(1.0, abs(x1)):
        H = min(H, x1 - x)
        ok = False
        tab = []
        jdone = 0
        ynew = y
        for j, n in enumerate(seq):
            h = H / n
            z0 = y[:]
            k = f(x, z0)
            z1 = [z0[i] + h * k[i] for i in range(ny)]
            for mstep in range(1, n):
                k = f(x + mstep * h, z1)
                z2 = [z0[i] + 2.0 * h * k[i] for i in range(ny)]
                z0, z1 = z1, z2
            k = f(x + H, z1)
            nfev += n + 1
            row = [[0.5 * (z0[i] + z1[i] + h * k[i]) for i in range(ny)]]
            for kk in range(1, j + 1):
                fac = (seq[j] / seq[j - kk]) ** 2 - 1.0
                row.append([row[kk - 1][i] + (row[kk - 1][i] - tab[j - 1][kk - 1][i]) / fac for i in range(ny)])
            tab.append(row)
            if j >= 2:
                err = max(abs(row[j][i] - row[j - 1][i]) / (atol + rtol * max(abs(row[j][i]), abs(y[i]))) for i in range(ny))
                if err <= 1.0:
                    ok = True
                    ynew = row[j]
                    jdone = j
                    break
        if ok:
            x += H
            y = ynew
            nsteps += 1
            if jdone <= 4:
                H *= 1.5
            elif jdone >= 6:
                H *= 0.7
        else:
            H *= 0.5
            if H < 1e-12 * max(1.0, abs(x1 - x0)):
                raise RuntimeError("Bulirsch-Stoer: step size underflow")
    return y, nsteps, nfev


def section_B(th, F0, Tin, Va, Vb, Pfun, A=A_SI, E=E_SI):
    """Five ODEs in V from Va to Vb. Returns (F_out, T_out, steps, rate evaluations)."""
    if Vb <= Va:
        return dict(F0), Tin, 0, 0

    def f(V, y):
        F = {"tol": y[0], "h2": y[1], "ch4": y[2], "bz": y[3]}
        T = y[4]
        r = rate(F, T, Pfun(V), A, E)
        return [-r, -r, r, r, -dHr(th, T) * r / Cpflow(th, F, T)]

    y, ns, nf = bulirsch_stoer(f, Va, [F0["tol"], F0["h2"], F0["ch4"], F0["bz"], Tin], Vb)
    return {"tol": y[0], "h2": y[1], "ch4": y[2], "bz": y[3]}, y[4], ns, nf


# ------------------------------------------------------------------------------------------------ segments
def brent(f, a, b, tol=1e-15, maxit=200):
    fa, fb = f(a), f(b)
    if fa == 0.0:
        return a
    if fb == 0.0:
        return b
    if fa * fb > 0.0:
        raise ValueError("brent: root not bracketed (%g, %g)" % (fa, fb))
    c, fc = a, fa
    d = e = b - a
    for _ in range(maxit):
        if fb * fc > 0.0:
            c, fc = a, fa
            d = e = b - a
        if abs(fc) < abs(fb):
            a, b, c = b, c, b
            fa, fb, fc = fb, fc, fb
        tol1 = 2.0 * 2.2e-16 * abs(b) + 0.5 * tol
        xm = 0.5 * (c - b)
        if abs(xm) <= tol1 or fb == 0.0:
            return b
        if abs(e) >= tol1 and abs(fa) > abs(fb):
            s = fb / fa
            if a == c:
                p = 2.0 * xm * s
                q = 1.0 - s
            else:
                q = fa / fc
                r_ = fb / fc
                p = s * (2.0 * xm * q * (q - r_) - (b - a) * (r_ - 1.0))
                q = (q - 1.0) * (r_ - 1.0) * (s - 1.0)
            if p > 0.0:
                q = -q
            p = abs(p)
            if 2.0 * p < min(3.0 * xm * q - abs(tol1 * q), abs(e * q)):
                e, d = d, p / q
            else:
                d = xm
                e = d
        else:
            d = xm
            e = d
        a, fa = b, fb
        b += d if abs(d) > tol1 else (tol1 if xm > 0 else -tol1)
        fb = f(b)
    return b


def section_S(th, F0, Tin, Va, Vb, Pfun, n=20, A=A_SI, E=E_SI, pwhere="outlet", rwhere="outlet", Tfun=None):
    """n equal sub-volumes between Va and Vb; rwhere: 'outlet' (implicit, a small stirred tank each), 'inlet' (explicit),
    'mean' (trapezoid). pwhere: pressure used in a sub-volume: 'outlet', 'inlet' or 'mid'.
    Tfun (optional): T as a function of xi (a diagnostic that replaces the energy balance)."""
    if Vb <= Va:
        return dict(F0), Tin
    H0 = Hflow(th, F0, Tin)
    dV = (Vb - Va) / n
    xi = 0.0
    ximax = min(F0["tol"], F0["h2"])
    T = Tin

    def Tof(x, Tg):
        return Tfun(x) if Tfun else T_of_H(th, react(F0, x), H0, Tg)

    for j in range(n):
        va, vb = Va + j * dV, Va + (j + 1) * dV
        P = Pfun(vb if pwhere == "outlet" else (va if pwhere == "inlet" else 0.5 * (va + vb)))
        r_in = rate(react(F0, xi), T, Pfun(va), A, E)
        if rwhere == "inlet":
            xi = min(xi + dV * r_in, ximax)
        else:
            Tloc, xin = T, xi

            def g(x):
                r_out = rate(react(F0, x), Tof(x, Tloc), P, A, E)
                return x - xin - dV * (r_out if rwhere == "outlet" else 0.5 * (r_in + r_out))
            xi = brent(g, xin, ximax)
        T = Tof(xi, T)
    return react(F0, xi), T


# ------------------------------------------------------------------------------------------------ the vessel
def vessel(th, hot, Thot, quench, Tq, V, Pin, dP, fq=0.0, method="Q", A=A_SI, E=E_SI, n=20, pwhere="outlet", rwhere="outlet", kfun=None, nq=40):
    """One vessel of volume V, pressure linear from Pin to Pin - dP. The quench (may be None) is mixed in after the
    fraction fq of the volume: 0 = at the inlet (the HYSYS case), 0 < fq < 1 = between two sections, 1 = after the outlet.
    Conversion = 1 - toluene out / toluene in BOTH feeds.
    method: 'Q' quadrature, 'B' Bulirsch-Stoer, 'S' segments (n per section)."""
    Pfun = lambda v: Pin - dP * (v / V if V > 0 else 0.0)

    def sect(F, T, ta, tb):
        if tb <= ta or V <= 0.0:
            return dict(F), T
        if method == "Q":
            s = SectionQ(th, F, T, A, E, kfun, nq)
            xi, Fo, To = s.run(V * p15_integral(Pin, dP, ta, tb))
            return Fo, To
        if method == "B":
            Fo, To, _, _ = section_B(th, F, T, ta * V, tb * V, Pfun, A, E)
            return Fo, To
        if method == "S":
            return section_S(th, F, T, ta * V, tb * V, Pfun, n, A, E, pwhere, rwhere)
        raise ValueError(method)

    tol_in = hot["tol"] + (quench["tol"] if quench else 0.0)
    out = {}
    if quench is None:
        Fo, To = sect(hot, Thot, 0.0, 1.0)
        out.update(T_in=Thot, T_exit=To, T_out=To, T_peak=max(Thot, To))
    elif fq <= 0.0:
        Fm, Tm = mix(th, [(hot, Thot), (quench, Tq)])
        Fo, To = sect(Fm, Tm, 0.0, 1.0)
        out.update(T_mix=Tm, T_exit=To, T_out=To, T_peak=max(Tm, To))
    elif fq >= 1.0:
        F1, T1 = sect(hot, Thot, 0.0, 1.0)
        Fo, To = mix(th, [(F1, T1), (quench, Tq)])
        out.update(T_before=T1, T_after=To, T_exit=T1, T_out=To, T_peak=max(Thot, T1, To), X_before=1.0 - F1["tol"] / hot["tol"])
    else:
        F1, T1 = sect(hot, Thot, 0.0, fq)
        F2, T2 = mix(th, [(F1, T1), (quench, Tq)])
        Fo, To = sect(F2, T2, fq, 1.0)
        out.update(T_before=T1, T_after=T2, T_exit=To, T_out=To, T_peak=max(Thot, T1, T2, To), X_before=1.0 - F1["tol"] / hot["tol"])
    out["F_out"] = Fo
    out["X"] = 1.0 - Fo["tol"] / tol_in
    return out


def solve_increasing(f, target, lo, hi, tol=1e-11):
    """x in [lo, hi] with f(x) = target (Brent on f - target)."""
    return brent(lambda x: f(x) - target, lo, hi, tol=tol)


def V_for_X(th, hot, Thot, quench, Tq, Pin, dP, X, fq=0.0, lo=1.0, hi=20000.0, **kw):
    return solve_increasing(lambda v: vessel(th, hot, Thot, quench, Tq, v, Pin, dP, fq, **kw)["X"], X, lo, hi, tol=1e-9)
