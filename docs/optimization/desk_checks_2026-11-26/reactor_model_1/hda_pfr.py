"""Independent model of the cs4 (HDA) reactor: steady adiabatic plug flow, one reaction.

    toluene + H2 -> benzene + CH4
    r = A exp(-E/(R T)) p_T p_H2^0.5      [kgmole/(m3 s)], partial pressures in kPa, per unit REACTOR volume

Standard library only. Nothing in this file comes from Aspen HYSYS: the energy balance is built from published
ideal-gas heat capacities and standard heats of formation (alternative data sets in THERMO), and, as an option
used only to size the ideal-gas approximation, a Peng-Robinson enthalpy departure written here from the textbook
equations with critical constants from the NIST WebBook.

Units: flows kmol/s, T in K, P in kPa, V in m3, molar enthalpy J/mol (= kJ/kmol), so F*h is kW.
"""

from __future__ import annotations

import math

R_GAS = 8.314462618  # J/(mol K) = kJ/(kmol K) = kPa m3/(kmol K)
T_REF = 298.15
SPECIES = ("toluene", "hydrogen", "methane", "benzene")
NU = {"toluene": -1.0, "hydrogen": -1.0, "methane": 1.0, "benzene": 1.0}

# Rate constants exactly as the probes write them to HYSYS (hysys_cs4_oracle.py lines 75-77,
# hysys_kinetic_pfr_probe.py lines 93-108): Luyben (2002), converted from lbmol/(ft3 min psia^1.5) and Btu/lbmol.
LBMOL, FT, PSI = 0.45359237, 0.3048, 6.894757293168361
A1 = 3.686e6 * (LBMOL / (FT**3 * 60.0)) / PSI**1.5  # 5.4356e4 kgmole/(m3 s kPa^1.5)
E1 = 90800.0 * 2.326  # 2.1120e5 kJ/kgmole


# ---------------------------------------------------------------------------------------------- thermo data sets
class ThermoSVNA:
    """Smith, Van Ness & Abbott, Table C.1: Cp/R = A + B T + C T^2 + D T^-2 (T in K, 298 K to Tmax);
    Table C.4: standard heats of formation at 298.15 K (gas, J/mol). Constants as given in the task."""

    name = "SVNA (Smith, Van Ness & Abbott, Tables C.1 and C.4)"
    CP = {
        "hydrogen": (3.249, 0.422e-3, 0.0, 0.083e5),
        "methane": (1.702, 9.081e-3, -2.164e-6, 0.0),
        "benzene": (-0.206, 39.064e-3, -13.301e-6, 0.0),
        "toluene": (0.290, 47.052e-3, -15.716e-6, 0.0),
    }
    HF = {"toluene": 50170.0, "benzene": 82930.0, "methane": -74520.0, "hydrogen": 0.0}

    def cp(self, sp, T):
        a, b, c, d = self.CP[sp]
        return R_GAS * (a + b * T + c * T * T + d / (T * T))

    def h(self, sp, T):
        a, b, c, d = self.CP[sp]
        t0 = T_REF
        integral = a * (T - t0) + b / 2.0 * (T * T - t0 * t0) + c / 3.0 * (T**3 - t0**3) - d * (1.0 / T - 1.0 / t0)
        return self.HF[sp] + R_GAS * integral


class ThermoYaws:
    """Yaws, Chemical Properties Handbook (1999), as reprinted in an Elsevier appendix ("Appendix C, Physical
    properties of liquids and gases", Tables C-4 and C-11), read on 2026-11-25 from
    https://mathscinotes.com/wp-content/uploads/2016/01/Appendix_C.pdf :
    Cp = A + B T + C T^2 + D T^3 + E T^4 [J/(mol K)], T in K; heats of formation at 298 K in kJ/mol."""

    name = "Yaws (1999) polynomials, Tables C-4 and C-11 of the Elsevier appendix"
    CP = {
        "hydrogen": (25.399, 2.0178e-02, -3.8549e-05, 3.1880e-08, -8.7585e-12),  # 250-1500 K
        "methane": (34.942, -3.9957e-02, 1.9184e-04, -1.5303e-07, 3.9321e-11),  # 50-1500 K
        "benzene": (-31.368, 4.7460e-01, -3.1137e-04, 8.5237e-08, -5.0524e-12),  # 200-1500 K
        "toluene": (-24.097, 5.2187e-01, -2.9827e-04, 6.1220e-08, 1.2576e-12),  # 200-1500 K
    }
    HF = {"toluene": 50000.0, "benzene": 82930.0, "methane": -74850.0, "hydrogen": 0.0}

    def cp(self, sp, T):
        a, b, c, d, e = self.CP[sp]
        return a + T * (b + T * (c + T * (d + T * e)))

    def h(self, sp, T):
        a, b, c, d, e = self.CP[sp]

        def prim(t):
            return t * (a + t * (b / 2.0 + t * (c / 3.0 + t * (d / 4.0 + t * e / 5.0))))

        return self.HF[sp] + prim(T) - prim(T_REF)


class _Spline:
    """Natural cubic spline through tabulated Cp(T), with its exact integral."""

    def __init__(self, xs, ys):
        n = len(xs)
        self.x, self.y = list(xs), list(ys)
        h = [xs[i + 1] - xs[i] for i in range(n - 1)]
        a = [0.0] * n
        b = [1.0] * n
        c = [0.0] * n
        d = [0.0] * n
        for i in range(1, n - 1):
            a[i] = h[i - 1]
            b[i] = 2.0 * (h[i - 1] + h[i])
            c[i] = h[i]
            d[i] = 6.0 * ((ys[i + 1] - ys[i]) / h[i] - (ys[i] - ys[i - 1]) / h[i - 1])
        for i in range(1, n):
            w = a[i] / b[i - 1]
            b[i] -= w * c[i - 1]
            d[i] -= w * d[i - 1]
        m = [0.0] * n
        m[-1] = d[-1] / b[-1]
        for i in range(n - 2, -1, -1):
            m[i] = (d[i] - c[i] * m[i + 1]) / b[i]
        self.m, self.h = m, h
        self.cum = [0.0]
        for i in range(n - 1):
            self.cum.append(self.cum[-1] + self._piece_integral(i, xs[i + 1]))

    def _index(self, t):
        x = self.x
        if t <= x[0]:
            return 0
        if t >= x[-1]:
            return len(x) - 2
        lo, hi = 0, len(x) - 1
        while hi - lo > 1:
            mid = (lo + hi) // 2
            if x[mid] <= t:
                lo = mid
            else:
                hi = mid
        return lo

    def value(self, t):
        i = self._index(t)
        x0, x1, h = self.x[i], self.x[i + 1], self.h[i]
        a_, b_ = (x1 - t) / h, (t - x0) / h
        return a_ * self.y[i] + b_ * self.y[i + 1] + ((a_**3 - a_) * self.m[i] + (b_**3 - b_) * self.m[i + 1]) * h * h / 6.0

    def _piece_integral(self, i, t):
        """Integral of piece i from x[i] to t."""
        x0, x1, h = self.x[i], self.x[i + 1], self.h[i]
        y0, y1, m0, m1 = self.y[i], self.y[i + 1], self.m[i], self.m[i + 1]

        def prim(u):  # primitive in a_ = (x1-u)/h and b_ = (u-x0)/h
            a_, b_ = (x1 - u) / h, (u - x0) / h
            return h * (-y0 * a_ * a_ / 2.0 + y1 * b_ * b_ / 2.0) + h**3 / 6.0 * (-m0 * (a_**4 / 4.0 - a_ * a_ / 2.0) + m1 * (b_**4 / 4.0 - b_ * b_ / 2.0))

        return prim(t) - prim(x0)

    def integral_from_start(self, t):
        i = self._index(t)
        return self.cum[i] + self._piece_integral(i, t)


def _shomate_cp(c, T):
    t = T / 1000.0
    return c[0] + c[1] * t + c[2] * t * t + c[3] * t**3 + c[4] / (t * t)


def _shomate_dh(c, T):
    """H(T) - H(298.15) in J/mol (the NIST form gives kJ/mol)."""
    t = T / 1000.0
    return 1000.0 * (c[0] * t + c[1] * t * t / 2.0 + c[2] * t**3 / 3.0 + c[3] * t**4 / 4.0 - c[4] / t + c[5] - c[7])


class ThermoNIST:
    """NIST Chemistry WebBook (pages read on 2026-11-25, gas phase thermochemistry):
    hydrogen: Shomate equation (Chase 1998), 298-1000 K and 1000-2500 K;
    methane: Cp table of Gurvich, Veyts et al. (1989) (variant "chase": the Shomate equation of Chase 1998, 298-1300 K);
    benzene: Cp table of the Thermodynamics Research Center (1997); toluene: Cp table (cited to Draeger 1985);
    tables at 298.15, 400, 500 ... 1500 K interpolated by a natural cubic spline and integrated exactly.
    Heats of formation: toluene 50.1 and benzene 82.9 kJ/mol (Roux et al. 2008), methane -74.87 kJ/mol (Chase 1998)."""

    H2_LO = (33.066178, -11.363417, 11.432816, -2.772874, -0.158558, -9.980797, 172.707974, 0.0)
    H2_HI = (18.563083, 12.257357, -2.859786, 0.268238, 1.977990, -1.147438, 156.288133, 0.0)
    CH4_SHOMATE = (-0.703029, 108.4773, -42.52157, 5.862788, 0.678565, -76.84376, 158.7163, -74.87310)
    T_TAB = (298.15, 400.0, 500.0, 600.0, 700.0, 800.0, 900.0, 1000.0, 1100.0, 1200.0, 1300.0, 1400.0, 1500.0)
    CP_TAB = {
        "methane": (35.69, 40.63, 46.63, 52.74, 58.60, 64.08, 69.14, 73.75, 77.92, 81.68, 85.07, 88.11, 90.86),
        "benzene": (82.44, 113.52, 139.35, 160.09, 176.78, 190.45, 201.82, 211.41, 219.56, 226.52, 232.49, 237.65, 242.11),
        "toluene": (103.7, 139.9, 170.8, 196.2, 217.0, 234.3, 248.9, 261.2, 271.8, 280.8, 288.5, 295.2, 301.0),
    }
    HF = {"toluene": 50100.0, "benzene": 82900.0, "methane": -74870.0, "hydrogen": 0.0}

    def __init__(self, methane="gurvich"):
        self.methane = methane
        self.name = "NIST WebBook (H2 Shomate; CH4 %s; benzene TRC table; toluene table)" % ("Gurvich table" if methane == "gurvich" else "Chase Shomate")
        self.spl = {sp: _Spline(self.T_TAB, ys) for sp, ys in self.CP_TAB.items()}

    def cp(self, sp, T):
        if sp == "hydrogen":
            return _shomate_cp(self.H2_LO if T <= 1000.0 else self.H2_HI, T)
        if sp == "methane" and self.methane == "chase":
            return _shomate_cp(self.CH4_SHOMATE, T)
        return self.spl[sp].value(T)

    def h(self, sp, T):
        if sp == "hydrogen":
            return _shomate_dh(self.H2_LO if T <= 1000.0 else self.H2_HI, T)
        if sp == "methane" and self.methane == "chase":
            return self.HF[sp] + _shomate_dh(self.CH4_SHOMATE, T)
        return self.HF[sp] + self.spl[sp].integral_from_start(T)


THERMO = {"svna": ThermoSVNA(), "nist": ThermoNIST("gurvich"), "nist_chase_ch4": ThermoNIST("chase"), "yaws": ThermoYaws()}


# ---------------------------------------------------------------------------------------------- Peng-Robinson departure
class PengRobinson:
    """Peng-Robinson (1976) enthalpy departure of the gas mixture, van der Waals one-fluid mixing rules.
    Critical constants and acentric factors: NIST WebBook fluid pages, read on 2026-11-25 (Tc K, Pc kPa, omega).
    k_ij = 0 unless given. This is NOT HYSYS's implementation (its k_ij and hydrogen treatment are not known here);
    it is used only to size the difference between an ideal-gas and a cubic-EOS energy balance."""

    CRIT = {
        "toluene": (591.75, 4126.3, 0.2657),
        "benzene": (562.02, 4907.277, 0.211),
        "methane": (190.564, 4599.2, 0.01142),
        "hydrogen": (33.145, 1296.4, -0.219),
    }

    def __init__(self, kij=None):
        self.kij = kij or {}
        self.par = {}
        for sp, (tc, pc, w) in self.CRIT.items():
            a = 0.45724 * (R_GAS * tc) ** 2 / (pc * 1e3)  # Pa m6/mol2
            b = 0.07780 * R_GAS * tc / (pc * 1e3)  # m3/mol
            m = 0.37464 + 1.54226 * w - 0.26992 * w * w
            self.par[sp] = (a, b, m, tc)

    def _k(self, i, j):
        return self.kij.get((i, j), self.kij.get((j, i), 0.0))

    def z_and_hres(self, flows, T, p_kpa):
        """(Z, H - H_ideal in J/mol) of the vapour root at T, P for the composition of `flows`."""
        f_tot = sum(flows.values())
        y = {sp: max(flows[sp], 0.0) / f_tot for sp in SPECIES}
        aal, dadt = {}, {}
        for sp in SPECIES:
            a, b, m, tc = self.par[sp]
            sq = 1.0 + m * (1.0 - math.sqrt(T / tc))
            aal[sp] = a * sq * sq
            dadt[sp] = -a * m * sq / math.sqrt(T * tc)
        a_mix = 0.0
        da_mix = 0.0
        for i in SPECIES:
            for j in SPECIES:
                if y[i] == 0.0 or y[j] == 0.0:
                    continue
                root = math.sqrt(aal[i] * aal[j])
                kk = 1.0 - self._k(i, j)
                a_mix += y[i] * y[j] * kk * root
                da_mix += y[i] * y[j] * kk * 0.5 * (aal[j] * dadt[i] + aal[i] * dadt[j]) / root
        b_mix = sum(y[sp] * self.par[sp][1] for sp in SPECIES)
        p = p_kpa * 1e3
        A = a_mix * p / (R_GAS * T) ** 2
        B = b_mix * p / (R_GAS * T)
        # vapour root of Z^3 - (1-B) Z^2 + (A - 3B^2 - 2B) Z - (AB - B^2 - B^3) = 0, Newton from the ideal-gas value
        c2, c1, c0 = -(1.0 - B), A - 3.0 * B * B - 2.0 * B, -(A * B - B * B - B**3)
        z = 1.0 + B
        for _ in range(100):
            f = ((z + c2) * z + c1) * z + c0
            df = (3.0 * z + 2.0 * c2) * z + c1
            dz = f / df
            z -= dz
            if abs(dz) < 1e-14:
                break
        s2 = math.sqrt(2.0)
        hres = R_GAS * T * (z - 1.0) + (T * da_mix - a_mix) / (2.0 * s2 * b_mix) * math.log((z + (1.0 + s2) * B) / (z + (1.0 - s2) * B))
        return z, hres


# ---------------------------------------------------------------------------------------------- energy balance
class Energy:
    """Enthalpy model: ideal gas with the data set `th`; with `eos`, plus that equation of state's departure."""

    def __init__(self, th, eos=None):
        self.th, self.eos = th, eos
        self.name = th.name + (" + Peng-Robinson departure" if eos else " (ideal gas)")

    def h_flow(self, flows, T, p):
        h = sum(flows[sp] * self.th.h(sp, T) for sp in SPECIES)
        if self.eos is not None:
            h += sum(flows.values()) * self.eos.z_and_hres(flows, T, p)[1]
        return h

    def cp_flow(self, flows, T):
        return sum(flows[sp] * self.th.cp(sp, T) for sp in SPECIES)

    def solve_t(self, flows, h_total, p, t_guess):
        """Temperature at which `flows` carries the enthalpy flow h_total at pressure p (Newton on the ideal-gas
        heat capacity; with an EOS the departure's small temperature derivative is left out of the slope)."""
        t = t_guess
        for _ in range(80):
            dt = (self.h_flow(flows, t, p) - h_total) / self.cp_flow(flows, t)
            t -= dt
            if abs(dt) < 1e-11 * t:
                return t
        raise RuntimeError("solve_t did not converge")

    def mix(self, streams, p_out):
        """Adiabatic mixing of streams [(flows, T, P), ...] to the pressure p_out -> (flows, T)."""
        flows = {sp: sum(s[0].get(sp, 0.0) for s in streams) for sp in SPECIES}
        h_total = sum(self.h_flow({sp: s[0].get(sp, 0.0) for sp in SPECIES}, s[1], s[2]) for s in streams)
        f_tot = sum(flows.values())
        t_guess = sum(sum(s[0].values()) * s[1] for s in streams) / f_tot
        return flows, self.solve_t(flows, h_total, p_out, t_guess)


def dh_rxn(th, T):
    """Heat of reaction (J/mol of toluene) at T, ideal gas."""
    return sum(NU[sp] * th.h(sp, T) for sp in SPECIES)


def rate(t, p, flows, a=A1, e=E1):
    """kmol/(m3 s); partial pressures are mole fraction times total pressure.
    `a` may instead be a function (t, p, flows) -> rate, for an alternative rate law (then `e` is not used)."""
    if callable(a):
        return a(t, p, flows)
    f_tot = sum(flows.values())
    y_t = max(flows["toluene"], 0.0) / f_tot
    y_h = max(flows["hydrogen"], 0.0) / f_tot
    return a * math.exp(-e / (R_GAS * t)) * (y_t * p) * math.sqrt(y_h * p)


def rate_thermal_alt(t, p, flows):
    """A second published THERMAL hydrodealkylation law, for a scenario only: the constants of COMSOL's documentation
    example "Hydrodealkylation in a Membrane Reactor" (read 2026-11-25, which cites Shull & Hixson, Ind. Eng. Chem.
    Process Des. Dev. 5 (1966) 146): frequency factor 5.67e9 1/s, activation energy 228.2 kJ/mol, first order in the
    toluene concentration and half order in the hydrogen concentration with a reference concentration of 1 mol/m3:
    r = 5.67e9 exp(-228200/(R T)) c_T (c_H2 / 1 mol/m3)^0.5 mol/(m3 s). The equation itself is an image on that page;
    this form is read from its text. Concentrations from the ideal-gas law. Returns kmol/(m3 s)."""
    f_tot = sum(flows.values())
    conc = p * 1.0e3 / (R_GAS * t)  # mol/m3
    c_t = max(flows["toluene"], 0.0) / f_tot * conc
    c_h = max(flows["hydrogen"], 0.0) / f_tot * conc
    return 5.67e9 * math.exp(-228.2e3 / (R_GAS * t)) * c_t * math.sqrt(c_h) * 1.0e-3


def flows_at(flows_in, xi):
    return {sp: flows_in[sp] + NU[sp] * xi for sp in SPECIES}


# ---------------------------------------------------------------------------------------------- integrators
def pfr_section(en, flows_in, t_in, v0, v1, p_of_v, a=A1, e=E1, steps=2000, profile=None):
    """Integrate d(xi)/dV = r from v0 to v1 (classical RK4, fixed step) with the temperature from the adiabatic
    enthalpy balance at every stage. Returns (flows_out, T_out)."""
    if v1 <= v0:
        return dict(flows_in), t_in
    h_total = en.h_flow(flows_in, t_in, p_of_v(v0))
    xi_max = min(flows_in["toluene"], flows_in["hydrogen"])
    state = {"t": t_in}

    def f(v, xi):
        xi = min(max(xi, 0.0), xi_max)
        fl = flows_at(flows_in, xi)
        p = p_of_v(v)
        state["t"] = en.solve_t(fl, h_total, p, state["t"])
        return rate(state["t"], p, fl, a, e)

    xi = 0.0
    h = (v1 - v0) / steps
    v = v0
    if profile is not None:
        profile.append((v, t_in, 0.0))
    for _ in range(steps):
        k1 = f(v, xi)
        k2 = f(v + h / 2.0, xi + h / 2.0 * k1)
        k3 = f(v + h / 2.0, xi + h / 2.0 * k2)
        k4 = f(v + h, xi + h * k3)
        xi = min(xi + h / 6.0 * (k1 + 2.0 * k2 + 2.0 * k3 + k4), xi_max)
        v += h
        if profile is not None:
            profile.append((v, en.solve_t(flows_at(flows_in, xi), h_total, p_of_v(v), state["t"]), xi))
    fl = flows_at(flows_in, xi)
    return fl, en.solve_t(fl, h_total, p_of_v(v1), state["t"])


def pfr_section_ode45(th, flows_in, t_in, v0, v1, p_of_v, a=A1, e=E1, rtol=1e-10, atol=1e-14):
    """Cross-check formulation (ideal gas): the two ODEs d(xi)/dV = r and dT/dV = (-dH_rxn(T)) r / sum(F_i Cp_i),
    integrated with an adaptive Dormand-Prince 5(4) pair. No algebraic enthalpy solve is used.
    Returns (flows_out, T_out, accepted steps)."""
    c2, c3, c4, c5 = 1 / 5, 3 / 10, 4 / 5, 8 / 9
    a21 = 1 / 5
    a31, a32 = 3 / 40, 9 / 40
    a41, a42, a43 = 44 / 45, -56 / 15, 32 / 9
    a51, a52, a53, a54 = 19372 / 6561, -25360 / 2187, 64448 / 6561, -212 / 729
    a61, a62, a63, a64, a65 = 9017 / 3168, -355 / 33, 46732 / 5247, 49 / 176, -5103 / 18656
    b1, b3, b4, b5, b6 = 35 / 384, 500 / 1113, 125 / 192, -2187 / 6784, 11 / 84
    e1, e3, e4, e5, e6, e7 = 71 / 57600, -71 / 16695, 71 / 1920, -17253 / 339200, 22 / 525, -1 / 40

    def f(v, y):
        xi, t = y
        fl = flows_at(flows_in, xi)
        r = rate(t, p_of_v(v), fl, a, e)
        return (r, -dh_rxn(th, t) * r / sum(fl[sp] * th.cp(sp, t) for sp in SPECIES))

    def add(y, *terms):
        return tuple(y[i] + sum(c * k[i] for c, k in terms) for i in range(2))

    y = (0.0, t_in)
    v = v0
    h = (v1 - v0) / 200.0
    n = 0
    scale_xi = min(flows_in["toluene"], flows_in["hydrogen"])
    while v < v1 - 1e-15 * max(1.0, abs(v1)):
        h = min(h, v1 - v)
        k1 = f(v, y)
        k2 = f(v + c2 * h, add(y, (h * a21, k1)))
        k3 = f(v + c3 * h, add(y, (h * a31, k1), (h * a32, k2)))
        k4 = f(v + c4 * h, add(y, (h * a41, k1), (h * a42, k2), (h * a43, k3)))
        k5 = f(v + c5 * h, add(y, (h * a51, k1), (h * a52, k2), (h * a53, k3), (h * a54, k4)))
        k6 = f(v + h, add(y, (h * a61, k1), (h * a62, k2), (h * a63, k3), (h * a64, k4), (h * a65, k5)))
        y_new = add(y, (h * b1, k1), (h * b3, k3), (h * b4, k4), (h * b5, k5), (h * b6, k6))
        k7 = f(v + h, y_new)
        err = [h * (e1 * k1[i] + e3 * k3[i] + e4 * k4[i] + e5 * k5[i] + e6 * k6[i] + e7 * k7[i]) for i in range(2)]
        sc = (atol + rtol * scale_xi, atol + rtol * abs(y_new[1]))
        en_ = max(abs(err[i]) / sc[i] for i in range(2))
        if en_ <= 1.0:
            v += h
            y = y_new
            n += 1
        h *= min(5.0, max(0.2, 0.9 * (en_ + 1e-300) ** -0.2))
    return flows_at(flows_in, y[0]), y[1], n


def segments_section(en, flows_in, t_in, v0, v1, p_of_v, n_seg=20, a=A1, e=E1, where="outlet", profile=None):
    """A segmented reactor: n_seg equal sub-volumes with the rate uniform in each one, evaluated at the sub-volume's
    own OUTLET state ("outlet": implicit, each sub-volume is a small adiabatic stirred tank), at its inlet state
    ("inlet": explicit Euler) or as the mean of the two rates ("mean": trapezoid). Pressure at the same place.
    With where="outlet" and n_seg=20 this reproduces the HYSYS PFR results of probe 10 (see the results file)."""
    if v1 <= v0:
        return dict(flows_in), t_in
    h_total = en.h_flow(flows_in, t_in, p_of_v(v0))
    xi_max = min(flows_in["toluene"], flows_in["hydrogen"])
    dv = (v1 - v0) / n_seg
    xi = 0.0
    t = t_in

    def r_at(v, x, t_guess):
        fl = flows_at(flows_in, x)
        p = p_of_v(v)
        return rate(en.solve_t(fl, h_total, p, t_guess), p, fl, a, e)

    if profile is not None:
        profile.append((v0, t_in, 0.0))
    for j in range(n_seg):
        va, vb = v0 + j * dv, v0 + (j + 1) * dv
        r_in = r_at(va, xi, t)
        if where == "inlet":
            xi_new = min(xi + dv * r_in, xi_max)
        else:
            def g(x):
                r_out = r_at(vb, x, t)
                return x - xi - dv * (r_out if where == "outlet" else 0.5 * (r_in + r_out))

            lo, hi = xi, xi_max  # g(lo) <= 0 <= g(hi)
            for _ in range(200):
                mid = 0.5 * (lo + hi)
                if g(mid) > 0.0:
                    hi = mid
                else:
                    lo = mid
                if hi - lo < 1e-15 * max(xi_max, 1e-30):
                    break
            xi_new = 0.5 * (lo + hi)
        xi = xi_new
        t = en.solve_t(flows_at(flows_in, xi), h_total, p_of_v(vb), t)
        if profile is not None:
            profile.append((vb, t, xi))
    return flows_at(flows_in, xi), t


# ---------------------------------------------------------------------------------------------- reactor cases
def linear_p(p_in, dp, v_total):
    return lambda v: p_in - dp * (v / v_total if v_total > 0.0 else 0.0)


def run_reactor(en, hot, t_hot, quench, t_quench, v_total, p_in, dp, quench_at=0.0, a=A1, e=E1, steps=2000, method="rk4", n_seg=20, where="outlet",
                p_hot=None, p_quench=None, profile=None):
    """One vessel of volume v_total with a linear pressure profile from p_in to p_in - dp.
    hot / quench: dicts of kmol/s (quench may be None). quench_at: fraction of the total volume after which the
    quench is mixed in (0 = at the inlet, as in the HYSYS case; 0 < f < 1 = between two sections of the one vessel;
    1 = after the outlet, i.e. no quench in the reaction zone).
    method "rk4": converged plug flow; "segments": n_seg sub-volumes PER SECTION (see segments_section).
    Returns the outlet flows, the conversion of ALL toluene fed (both feeds), the temperatures and the peak."""
    p_of_v = linear_p(p_in, dp, v_total)
    p_hot = p_in if p_hot is None else p_hot
    p_quench = p_in if p_quench is None else p_quench

    def section(fl, t, va, vb):
        if method == "rk4":
            return pfr_section(en, fl, t, va, vb, p_of_v, a, e, steps, profile)
        if method == "segments":
            return segments_section(en, fl, t, va, vb, p_of_v, n_seg, a, e, where, profile)
        raise ValueError(method)

    tol_in = hot["toluene"] + (quench["toluene"] if quench else 0.0)
    res = {"quench_at": quench_at, "V_m3": v_total}
    peaks = []
    if quench is None or quench_at <= 0.0:
        streams = [(hot, t_hot, p_hot)] + ([(quench, t_quench, p_quench)] if quench else [])
        fl, t = en.mix(streams, p_in) if (quench or en.eos) else (dict(hot), t_hot)
        res["T_mixed_inlet_K"] = t
        fl_out, t_out = section(fl, t, 0.0, v_total)
        peaks += [t, t_out]
        res["T_reactor_exit_K"] = t_out
    elif quench_at >= 1.0:
        fl1, t1 = section(dict(hot), t_hot, 0.0, v_total)
        peaks += [t_hot, t1]
        res["T_before_quench_K"] = t1
        res["T_reactor_exit_K"] = t1
        res["X_before_quench"] = 1.0 - fl1["toluene"] / hot["toluene"]
        fl_out, t_out = en.mix([(fl1, t1, p_in - dp), (quench, t_quench, p_quench)], p_in - dp)
    else:
        vq = quench_at * v_total
        fl1, t1 = section(dict(hot), t_hot, 0.0, vq)
        res["T_before_quench_K"] = t1
        res["X_before_quench"] = 1.0 - fl1["toluene"] / hot["toluene"]
        fl2, t2 = en.mix([(fl1, t1, p_of_v(vq)), (quench, t_quench, p_quench)], p_of_v(vq))
        res["T_after_quench_K"] = t2
        fl_out, t_out = section(fl2, t2, vq, v_total)
        peaks += [t_hot, t1, t2, t_out]
        res["T_reactor_exit_K"] = t_out
    res["flows_out_kmol_s"] = fl_out
    res["X"] = 1.0 - fl_out["toluene"] / tol_in
    res["T_out_K"] = t_out
    res["T_peak_K"] = max(peaks)
    return res


def solve_for(f, target, lo, hi, tol=1e-10, max_iter=200):
    """Root of f(x) = target on [lo, hi], f increasing (Illinois regula falsi with a bisection safeguard)."""
    flo, fhi = f(lo) - target, f(hi) - target
    if flo > 0.0 or fhi < 0.0:
        raise ValueError(f"target not bracketed: f({lo}) - target = {flo}, f({hi}) - target = {fhi}")
    side = 0
    x = 0.5 * (lo + hi)
    for _ in range(max_iter):
        x = (lo * fhi - hi * flo) / (fhi - flo)
        if not (lo < x < hi):
            x = 0.5 * (lo + hi)
        fx = f(x) - target
        if abs(fx) < tol or (hi - lo) < 1e-12 * max(1.0, abs(hi)):
            return x
        if fx > 0.0:
            hi, fhi = x, fx
            if side == 1:
                flo *= 0.5
            side = 1
        else:
            lo, flo = x, fx
            if side == -1:
                fhi *= 0.5
            side = -1
    return x


def volume_for_conversion(en, hot, t_hot, quench, t_quench, p_in, dp, x_target, quench_at=0.0, a=A1, e=E1, steps=2000, lo=0.5, hi=5000.0, **kw):
    f = lambda v: run_reactor(en, hot, t_hot, quench, t_quench, v, p_in, dp, quench_at, a, e, steps, **kw)["X"]
    return solve_for(f, x_target, lo, hi)
