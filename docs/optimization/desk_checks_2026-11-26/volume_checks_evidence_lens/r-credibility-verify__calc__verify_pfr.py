"""Verifier's independent check of the cs4 reactor numbers (standard library only).
Different thermo data from the first investigator: Reid, Prausnitz & Poling (4th ed.) cubic Cp polynomials
(J/mol/K, recalled from memory) and its heats of formation; integration in the conversion coordinate
(dV = dxi / r) with Simpson's rule instead of RK4 in V. Rate law and feeds: P11 (hysys_cs4_oracle.py lines 75-77,
results/probe11_cs4_oracle.json)."""
import math
R = 8.314462
LBMOL, FT, PSI = 0.45359237, 0.3048, 6.894757293168361
A1 = 3.686e6 * (LBMOL / (FT**3 * 60.0)) / PSI**1.5   # kmol/(m3 s kPa^1.5)
E1 = 90800.0 * 2.326                                  # kJ/kmol
CP = {"H2": (27.14, 9.274e-3, -1.381e-5, 7.645e-9),
      "CH4": (19.25, 5.213e-2, 1.197e-5, -1.132e-8),
      "C6H6": (-33.92, 4.739e-1, -3.017e-4, 7.130e-8),
      "C7H8": (-24.35, 5.125e-1, -2.765e-4, 4.911e-8)}
HF = {"H2": 0.0, "CH4": -74900.0, "C6H6": 82980.0, "C7H8": 50030.0}
T0 = 298.15
def h(sp, T):
    a = CP[sp]
    return HF[sp] + sum(a[i] * (T**(i + 1) - T0**(i + 1)) / (i + 1) for i in range(4))
def cp(sp, T):
    a = CP[sp]; return sum(a[i] * T**i for i in range(4))
def H(F, T): return sum(F[s] * h(s, T) for s in F)
def solve_T(F, Ht, T=900.0):
    for _ in range(60):
        d = (H(F, T) - Ht) / sum(F[s] * cp(s, T) for s in F)
        T -= d
        if abs(d) < 1e-10: break
    return T
heated = {"C7H8": 144.19084781982937, "H2": 735.063641451957, "CH4": 318.5292108902805, "C6H6": 7.682795976800263}
quench = {"C7H8": 0.04499969243781018, "H2": 25.211005700913773, "CH4": 17.04051711113067, "C6H6": 0.3914525780890304}
heated = {k: v / 3600.0 for k, v in heated.items()}
quench = {k: v / 3600.0 for k, v in quench.items()}
T_HEATED, T_QUENCH = 873.15, 44.99698546493357 + 273.15
TOL_IN = heated["C7H8"] + quench["C7H8"]
def react(F, xi):
    G = dict(F); G["C7H8"] -= xi; G["H2"] -= xi; G["C6H6"] += xi; G["CH4"] += xi; return G
def rate(F, T, P):
    n = sum(F.values())
    return A1 * math.exp(-E1 / (R * T)) * (P * F["C7H8"] / n) * math.sqrt(P * F["H2"] / n)
def section(F, Hc, xi_end, P_of_V, V_start, e_scale=1.0, n=400):
    """Integrate dV/dxi = 1/r from xi=0 to xi_end (composite Simpson in xi); pressure taken at the running volume
    by a fixed-point pass. Returns volume added, outlet T, max T."""
    global E1
    def inv_r(xi, V):
        G = react(F, xi); T = solve_T(G, Hc)
        return 1.0 / rate(G, T, P_of_V(V)), T
    V = V_start; Tmax = 0.0
    hstep = xi_end / n
    for i in range(n):
        x0 = i * hstep
        f0, T0_ = inv_r(x0, V)
        # predictor for pressure dependence
        Vm = V + 0.5 * hstep * f0
        fm, Tm = inv_r(x0 + 0.5 * hstep, Vm)
        Ve = V + hstep * fm
        f1, T1 = inv_r(x0 + hstep, Ve)
        V += hstep * (f0 + 4 * fm + f1) / 6.0
        Tmax = max(Tmax, T0_, Tm, T1)
    return V - V_start, T1, Tmax
def volume_for(X, phi=0.0, Vguess=200.0):
    """Volume for overall conversion X with the quench injected after a fraction phi of the total volume."""
    xi_tot = X * TOL_IN
    Vtot = Vguess
    for _ in range(60):
        P = lambda V, Vt=Vtot: 2500.0 - 100.0 * V / Vt
        if phi <= 0.0:
            F = {s: heated[s] + quench[s] for s in heated}
            Hc = H(heated, T_HEATED) + H(quench, T_QUENCH)
            Tin = solve_T(F, Hc)
            V, Tout, Tmax = section(F, Hc, xi_tot, P, 0.0)
            Vnew = V; Tpk = max(Tmax, Tin)
        else:
            # first section: heated feed only, up to volume phi*Vtot -> find xi1 by bisection
            F1 = dict(heated); H1 = H(heated, T_HEATED)
            lo, hi = 0.0, xi_tot
            for _ in range(50):
                mid = 0.5 * (lo + hi)
                V1, T1, Tm1 = section(F1, H1, mid, P, 0.0, n=200)
                if V1 < phi * Vtot: lo = mid
                else: hi = mid
            xi1 = 0.5 * (lo + hi)
            V1, T1, Tm1 = section(F1, H1, xi1, P, 0.0, n=200)
            F2 = react(F1, xi1); F2 = {s: F2[s] + quench[s] for s in F2}
            H2 = H1 + H(quench, T_QUENCH)
            Tmix = solve_T(F2, H2)
            V2, Tout, Tm2 = section(F2, H2, xi_tot - xi1, P, V1, n=200)
            Vnew = V1 + V2; Tpk = max(Tm1, Tm2, 873.15)
            extra = (xi1 / TOL_IN, T1 - 273.15, Tmix - 273.15)
        if abs(Vnew - Vtot) < 1e-6: break
        if phi <= 0.0: Vtot = Vnew
        else: Vtot = 0.5 * (Vtot + Vnew)
    if phi <= 0.0:
        return Vtot, Tout - 273.15, Tpk - 273.15, Tin - 273.15, None
    return Vtot, Tout - 273.15, Tpk - 273.15, None, extra
print("Cp(900 K) J/mol/K:", {s: round(cp(s, 900.0), 1) for s in CP})
print("dHrxn(298) kJ/mol:", (HF["C6H6"] + HF["CH4"] - HF["C7H8"]) / 1000.0)
V0, Tout, Tpk, Tin, _ = volume_for(0.75)
print(f"inlet quench: mixed inlet {Tin:.2f} C; V(X=0.75) = {V0:.1f} m3; T_out = {Tout:.1f} C  (HYSYS: 198.85 m3, 653.89 C)")
print(f"ratio to Turton bed 41.5 m3: {V0/41.5:.2f}; to vessel 59.0 m3: {V0/59.0:.2f}")
for phi in (0.25, 0.5, 0.75):
    V, Tout, Tpk, _, ex = volume_for(0.75, phi, Vguess=V0 * (1 - 0.4 * phi))
    print(f"quench at {phi:.2f} of volume: V = {V:.1f} m3 ({(V/V0-1)*100:+.1f} %), T_out = {Tout:.1f} C, peak = {Tpk:.1f} C; "
          f"X before quench = {ex[0]:.3f}, T before/after quench = {ex[1]:.1f}/{ex[2]:.1f} C")
E0 = E1
for f in (1.009, 0.991, 1.05, 0.95):
    E1 = E0 * f
    V, *_ = volume_for(0.75, 0.0, Vguess=V0)
    print(f"E x {f}: V = {V:.1f} m3 ({(V/V0-1)*100:+.0f} %)")
E1 = E0
