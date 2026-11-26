"""Verifier's independent desk model of the cs4 reactor: Luyben-2002 rate law + an ideal-gas energy balance of its own.
Heat capacities: Cp/R = A + B T + C T^2 + D T^-2 (Smith, Van Ness & Abbott, Table C.1; RECALLED, not re-opened).
Heats of formation at 298 K (same book, recalled): toluene(g) 50.17, benzene(g) 82.93, CH4 -74.52 kJ/mol.
Pressure: linear along the VOLUME (as a HYSYS PFR with a user-specified pressure drop does), not along conversion.
"""
import json, math, sys
R = 8.314462618
LB, FT, PSI = 0.45359237, 0.3048, 6.894757293168361
A1 = 3.686e6 * (LB / (FT**3 * 60.0)) / PSI**1.5
E1 = 90800.0 * 2.326
CP = {"Hydrogen": (3.249, 0.422e-3, 0.0, 0.083e5), "Methane": (1.702, 9.081e-3, -2.164e-6, 0.0),
      "Benzene": (-0.206, 39.064e-3, -13.301e-6, 0.0), "Toluene": (0.290, 47.052e-3, -15.716e-6, 0.0)}
HF = {"Hydrogen": 0.0, "Methane": -74520.0, "Benzene": 82930.0, "Toluene": 50170.0}  # kJ/kmol
NU = {"Toluene": -1, "Hydrogen": -1, "Benzene": 1, "Methane": 1}
T0 = 298.15

def cp(c, T):
    a, b, cc, d = CP[c]
    return R * (a + b * T + cc * T * T + d / (T * T))

def h(c, T):
    a, b, cc, d = CP[c]
    return HF[c] + R * (a * (T - T0) + b / 2 * (T**2 - T0**2) + cc / 3 * (T**3 - T0**3) - d * (1 / T - 1 / T0))

def dHr(T):
    return sum(NU[c] * h(c, T) for c in CP)

def H(fl, T):
    return sum(f * h(c, T) for c, f in fl.items())

def T_from_H(fl, Ht):
    lo, hi = 300.0, 1500.0
    for _ in range(60):
        mid = 0.5 * (lo + hi)
        if H(fl, mid) < Ht: lo = mid
        else: hi = mid
    return 0.5 * (lo + hi)

d = json.load(open(r"C:/work/Sketch2Simulation_FYR_fork/tools/hysys_probes/results/probe11_cs4_oracle.json", encoding="utf-8"))
S = d["snapshot"]["streams"]
HFEED = dict(S["Heated Feed"]["flows_kgmole_h"]); QG = dict(S["Quench Gas"]["flows_kgmole_h"])
T_HF = S["Heated Feed"]["T_C"] + 273.15; T_QG = S["Quench Gas"]["T_C"] + 273.15
TOL_IN = HFEED["Toluene"] + QG["Toluene"]

def mix(f1, T1, f2, T2):
    f = {c: f1.get(c, 0) + f2.get(c, 0) for c in CP}
    return f, T_from_H(f, H(f1, T1) + H(f2, T2))

def section(fl, T, V, P_of_v, v0, iso=False, n=600):
    """state y = (xi kmol/h, T K); dxi/dv = r ; dT/dv = -dHr r / sum(F cp)"""
    f0 = dict(fl); tot = sum(f0.values())
    def deriv(v, xi, t):
        ft = f0["Toluene"] - xi; fh = f0["Hydrogen"] - xi
        P = P_of_v(v)
        r = A1 * math.exp(-E1 / (R * t)) * max(ft, 0) / tot * P * math.sqrt(max(fh, 0) / tot * P) * 3600.0
        if iso: return r, 0.0
        fcp = sum((f0[c] + NU[c] * xi) * cp(c, t) for c in CP)
        return r, -dHr(t) * r / fcp
    hh = V / n; v = v0; xi = 0.0; t = T; tmax = T
    for _ in range(n):
        a1, b1 = deriv(v, xi, t)
        a2, b2 = deriv(v + hh / 2, xi + hh / 2 * a1, t + hh / 2 * b1)
        a3, b3 = deriv(v + hh / 2, xi + hh / 2 * a2, t + hh / 2 * b2)
        a4, b4 = deriv(v + hh, xi + hh * a3, t + hh * b3)
        xi += hh / 6 * (a1 + 2 * a2 + 2 * a3 + a4); t += hh / 6 * (b1 + 2 * b2 + 2 * b3 + b4); v += hh
        tmax = max(tmax, t)
    return {c: f0[c] + NU[c] * xi for c in CP}, t, tmax

def run(Vtot, frac=0.0, iso=None, quench=True, n=600):
    P = lambda v: 2500.0 - 100.0 * v / Vtot
    f, T = dict(HFEED), (iso or T_HF)
    tmax = T; V1 = Vtot * frac
    if V1 > 0:
        f, T, tmax = section(f, T, V1, P, 0.0, bool(iso), n)
    if quench:
        f, T = mix(f, T, QG, T_QG)
        if iso: T = iso
    Tmix = T
    if Vtot - V1 > 1e-12:
        f, T, tm2 = section(f, T, Vtot - V1, P, V1, bool(iso), n)
        tmax = max(tmax, tm2)
    tin = TOL_IN if quench else HFEED["Toluene"]
    return (tin - f["Toluene"]) / tin, T, tmax, Tmix

def solve_V(target=0.75, lo=5.0, hi=3000.0, **kw):
    for _ in range(34):
        mid = 0.5 * (lo + hi)
        if run(mid, **kw)[0] < target: lo = mid
        else: hi = mid
    V = 0.5 * (lo + hi)
    return V, run(V, **kw)

if __name__ == "__main__":
    print("dH_rxn 298 K: %.0f kJ/kmol; at 900 K: %.0f (HYSYS reads -41,952 at its reference)" % (dHr(298.15), dHr(900.0)))
    fm, Tm = mix(HFEED, T_HF, QG, T_QG)
    print("mixed inlet T (ideal gas, own Cp): %.1f C" % (Tm - 273.15))
    x, T, tmax, _ = run(198.85, 0.0)
    print("inlet quench at the oracle's 198.85 m3: X = %.4f, outlet %.1f C (HYSYS: 0.7500, 653.9 C)" % (x, T - 273.15))
    x2, _, _, _ = run(198.85, 0.0, n=1200)
    print("  step-halving check on X: %.2e" % (x2 - x))
    V, (x, T, tmax, tmix) = solve_V(frac=0.0)
    print("inlet quench: V(75 %%) = %.1f m3, outlet %.1f C" % (V, T - 273.15))
    V, (x, T, tmax, tmix) = solve_V(frac=0.0, quench=False)
    print("no quench at all (Heated Feed alone, adiabatic): V(75 %%) = %.1f m3, outlet %.1f C" % (V, T - 273.15))
    for fr in (0.25, 0.5, 0.75, 0.9, 0.999):
        V, (x, T, tmax, tmix) = solve_V(frac=fr)
        print("quench after %.1f %% of the volume: V = %.1f m3, peak %.1f C, after-mix %.1f C, outlet %.1f C" % (100 * fr, V, tmax - 273.15, tmix - 273.15, T - 273.15))
    for tiso in (600.0, 654.0, 660.0, 664.0, 676.0, 700.0):
        V, _ = solve_V(frac=0.0, iso=tiso + 273.15)
        print("isothermal %.0f C (mixed feed): V = %.1f m3" % (tiso, V))
    for Vt in (59.0, 41.5):
        lo, hi = 850.0, 1100.0
        for _ in range(40):
            mid = 0.5 * (lo + hi)
            if run(Vt, 0.0, iso=mid)[0] < 0.75: lo = mid
            else: hi = mid
        print("uniform T for 75 %% in %.1f m3: %.1f C" % (Vt, 0.5 * (lo + hi) - 273.15))
