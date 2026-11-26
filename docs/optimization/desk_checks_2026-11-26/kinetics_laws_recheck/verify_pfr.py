"""Independent check of the r-kinetics lens numbers (standard library only).

Differences from the first script (deliberate, so that agreement means something):
  * the energy balance is an ideal-gas enthalpy balance with Cp(T) polynomials and heats of formation
    (Reid, Prausnitz and Poling 4th ed. coefficients, recalled), not a slope calibrated to the 654 C outlet;
  * the mixed inlet temperature is solved from the same enthalpy functions;
  * the temperature at each conversion is solved from the enthalpy balance (not linear in conversion).
"""
import math

R = 8.314462618  # kJ/(kmol K) = kPa m3/(kmol K)
RCAL = 1.987
LBMOL, FT, PSI, ATM = 0.45359237, 0.3048, 6.894757293168361, 101.325

# Cp = a + bT + cT^2 + dT^3  [J/(mol K)], T in K
CP = {
    "H2": (27.14, 9.274e-3, -1.381e-5, 7.645e-9),
    "CH4": (19.25, 5.213e-2, 1.197e-5, -1.132e-8),
    "B": (-33.92, 4.739e-1, -3.017e-4, 7.130e-8),
    "T": (-24.35, 5.125e-1, -2.765e-4, 4.911e-8),
}
HF = {"H2": 0.0, "CH4": -74.87e3, "B": 82.93e3, "T": 50.17e3}  # J/mol, ideal gas 298.15 K


def cp(c, T):
    a, b, cc, d = CP[c]
    return a + b * T + cc * T * T + d * T ** 3


def h(c, T):
    a, b, cc, d = CP[c]
    T0 = 298.15
    return HF[c] + a * (T - T0) + b / 2 * (T * T - T0 * T0) + cc / 3 * (T ** 3 - T0 ** 3) + d / 4 * (T ** 4 - T0 ** 4)


def H_stream(flows, T):
    return sum(flows[c] * h(c, T) for c in flows)  # kmol/h * J/mol = kJ/h


def solve_T(flows, Htarget, Tguess=900.0):
    T = Tguess
    for _ in range(60):
        f = H_stream(flows, T) - Htarget
        df = sum(flows[c] * cp(c, T) for c in flows)
        dT = -f / df
        T += dT
        if abs(dT) < 1e-9:
            break
    return T


A_L = 3.686e6 * (LBMOL / (FT ** 3 * 60.0)) / PSI ** 1.5
E2002 = 90800.0 * 2.326
print(f"A = {A_L:.5e} kmol/(m3 s kPa^1.5); E2002 = {E2002:.1f} kJ/kmol; E/R = {E2002/R:.1f} K = {E2002/4.184:.0f} cal/mol")
print(f"25616 K * 1.987 = {25616*RCAL:.0f} cal/mol; 25616 K * R = {25616*R:.0f} kJ/kmol = {25616*R/2.326:.0f} Btu/lbmol; ratio 25616/25402 = {25616/(E2002/R):.4f}")


def kp_from_kc(kc0, E_cal, T):
    return kc0 * math.exp(-E_cal / (RCAL * T)) / (R * T) ** 1.5


LAWS = {
    "Luyben 2002 (project)": lambda T: A_L * math.exp(-E2002 / (R * T)),
    "LTL 1999 (E/R 25616 K)": lambda T: A_L * math.exp(-25616.0 / T),
    "Zimmerman & York (3.5e10; 50.9)": lambda T: kp_from_kc(3.5e10, 50900.0, T),
    "Silsby & Sawyer (10^10.5; 50)": lambda T: kp_from_kc(10 ** 10.5, 50000.0, T),
    "Tsuchiya 1959 (3.55e5; 54.5)": lambda T: 3.55e5 * 1e3 / ATM ** 1.5 * math.exp(-54500.0 / (RCAL * T)),
    "Shull & Hixson via COMSOL": lambda T: 5.67e9 * math.sqrt(1000.0) * math.exp(-228.2e3 / (R * T)) / (R * T) ** 1.5,
    "Douglas lineage (6.3e10; 52)": lambda T: kp_from_kc(6.3e10, 52000.0, T),
}
base = LAWS["Luyben 2002 (project)"]

print("\nk ratios to the project value")
for name, f in LAWS.items():
    print(f"  {name:34s}" + "  ".join(f"{tc:5.1f}C {f(tc+273.15)/base(tc+273.15):5.2f}" for tc in (589.0, 600.0, 621.1, 654.0, 700.0)))
print("k2002/k1999:", [round(base(t + 273.15) / LAWS["LTL 1999 (E/R 25616 K)"](t + 273.15), 3) for t in (589, 621.1, 654)])

Rp = 0.082057366 * 14.695949  # L psia/(mol K)
conv = 60.0 / (LBMOL * 1000.0 / (FT ** 3 * 1000.0))  # mol/(L s) -> lbmol/(ft3 min)
for tf in (1150.0, 1155.0, 1200.0, 1250.0):
    T = (tf - 32) / 1.8 + 273.15
    print(f"kc0 from A=3.6858e6 at {tf:.0f} F: {3.6858e6*(Rp*T)**1.5/conv:.4e} (L/mol)^0.5/s")
T0 = (1150.0 - 32) / 1.8 + 273.15
print("pressure-form vs concentration-form deviation (T/894.26)^1.5 - 1 at 589, 654, 700 C:", [round(((t + 273.15) / T0) ** 1.5 - 1, 3) for t in (589, 654, 700)])

S6 = {"H2": 735.4, "CH4": 317.3, "B": 7.6, "T": 144.0}
S7 = {"H2": 25.2, "CH4": 16.95, "B": 0.37, "T": 0.04}
MIX = {c: S6[c] + S7[c] for c in S6}
Hmix = H_stream(S6, 873.15) + H_stream(S7, 41 + 273.15)
Tmix = solve_T(MIX, Hmix)
print(f"\nmixed inlet T (enthalpy balance) = {Tmix-273.15:.1f} C; Cp flow S6 at 873 K = {sum(S6[c]*cp(c,873.15) for c in S6):.0f} kJ/h/K")


def dHr(T):
    return h("B", T) + h("CH4", T) - h("T", T) - h("H2", T)


print(f"dH_rxn at 298 K = {dHr(298.15)/1000:.2f} kJ/mol; at 900 K = {dHr(900.0)/1000:.2f} kJ/mol")


def pfr(law, feed, Tin_K, Pin, dP, V, n=4000, x_stop=None, mult=1.0):
    FT0 = feed["T"] / 3600.0
    Ftot = sum(feed.values()) / 3600.0
    H0 = H_stream(feed, Tin_K)

    def state(x):
        return {"H2": feed["H2"] - feed["T"] * x, "CH4": feed["CH4"] + feed["T"] * x, "B": feed["B"] + feed["T"] * x, "T": feed["T"] * (1 - x)}

    Tlast = [Tin_K]

    def rhs(v, x):
        fl = state(x)
        T = solve_T(fl, H0, Tlast[0])
        P = Pin - dP * v / V
        pT = P * fl["T"] / 3600.0 / Ftot
        pH = P * max(fl["H2"], 0.0) / 3600.0 / Ftot
        return mult * law(T) * pT * math.sqrt(pH) / FT0, T, P

    hstep = V / n
    x = v = tau = 0.0
    for _ in range(n):
        k1, T, P = rhs(v, x)
        Tlast[0] = T
        k2, _, _ = rhs(v + hstep / 2, x + hstep * k1 / 2)
        k3, _, _ = rhs(v + hstep / 2, x + hstep * k2 / 2)
        k4, _, _ = rhs(v + hstep, x + hstep * k3)
        xn = x + hstep * (k1 + 2 * k2 + 2 * k3 + k4) / 6
        tau_step = hstep / (Ftot * R * T / P)
        if x_stop is not None and xn >= x_stop:
            frac = (x_stop - x) / (xn - x)
            return x_stop, v + frac * hstep, tau + frac * tau_step, solve_T(state(x_stop), H0, T)
        x, v, tau = xn, v + hstep, tau + tau_step
    return x, v, tau, solve_T(state(x), H0, Tlast[0])


def vol_for(law, feed, Tin_K, Pin, dP, xt=0.75, mult=1.0):
    lo, hi = 0.5, 6000.0
    for _ in range(45):
        mid = 0.5 * (lo + hi)
        x = pfr(law, feed, Tin_K, Pin, dP, mid, n=800, mult=mult)[0]
        lo, hi = (mid, hi) if x < xt else (lo, mid)
    return 0.5 * (lo + hi)


print("\nA. project law, inlet quench (MIX at Tmix), 2500->2400 kPa")
for V in (16.6, 41.5, 59.0, 115.13, 150.0, 198.18, 198.85, 240.0):
    x, _, tau, Tout = pfr(base, MIX, Tmix, 2500.0, 100.0, V)
    print(f"  V = {V:7.2f} m3: X = {100*x:5.2f} %, outlet {Tout-273.15:6.1f} C, tau = {tau:6.1f} s")
print("   (HYSYS open loop, facts file: 150 -> 52.3 %, 198.18 -> 75.00 %, 240 -> 89.1 %; oracle outlet 653.9 C at 75 %)")
V75 = vol_for(base, MIX, Tmix, 2500.0, 100.0)
x, _, tau, Tout = pfr(base, MIX, Tmix, 2500.0, 100.0, V75)
print(f"  V(75 %) = {V75:.1f} m3, tau = {tau:.0f} s, outlet {Tout-273.15:.1f} C")

print("\nB. V(75 %) and X in 41.5 / 59.0 m3 across the laws (inlet quench)")
for name, f in LAWS.items():
    V = vol_for(f, MIX, Tmix, 2500.0, 100.0)
    tau = pfr(f, MIX, Tmix, 2500.0, 100.0, V)[2]
    xs = [pfr(f, MIX, Tmix, 2500.0, 100.0, vv)[0] for vv in (41.5, 59.0)]
    print(f"  {name:34s} V75 = {V:6.1f} m3, tau = {tau:5.0f} s; X(41.5) = {100*xs[0]:4.1f} %, X(59.0) = {100*xs[1]:4.1f} %")

print("\nC. rate multipliers for 75 %")
for feed, Tin, label in ((MIX, Tmix, "inlet quench"), (S6, 873.15, "S6 alone 600 C")):
    for V in (41.5, 59.0):
        lo, hi = 1.0, 100.0
        for _ in range(45):
            mid = 0.5 * (lo + hi)
            x = pfr(base, feed, Tin, 2500.0, 100.0, V, n=800, mult=mid)[0]
            lo, hi = (mid, hi) if x < 0.75 else (lo, mid)
        x0 = pfr(base, feed, Tin, 2500.0, 100.0, V)[0]
        print(f"  {label:16s} V = {V:4.1f} m3: X = {100*x0:4.1f} %, multiplier for 75 % = {0.5*(lo+hi):.2f}")

print("\nD. decomposition of the volume gap (project law, 75 %)")
cases = [("as modelled: inlet quench, 600 C heater outlet, 25 bar", MIX, Tmix, 2500.0),
         ("no quench in the reactor: S6 alone, 600 C, 25 bar", S6, 873.15, 2500.0),
         ("S6 alone, 621.1 C, 25 bar", S6, 621.1 + 273.15, 2500.0),
         ("S6 alone, 621.1 C, 34.5 bar", S6, 621.1 + 273.15, 3450.0),
         ("S6 alone, 600 C, 34.5 bar (pressure before temperature)", S6, 873.15, 3450.0),
         ("inlet quench kept, 34.5 bar", MIX, Tmix, 3450.0)]
for label, feed, Tin, P in cases:
    V = vol_for(base, feed, Tin, P, 100.0)
    x, _, tau, Tout = pfr(base, feed, Tin, P, 100.0, V)
    print(f"  {label:58s} V = {V:6.1f} m3, tau = {tau:5.0f} s, outlet {Tout-273.15:5.1f} C")

print("\nE. inlet T needed at 25 bar, S6 alone, thermal law, for 75 %")
for V in (41.5, 59.0):
    lo, hi = 560.0, 760.0
    for _ in range(40):
        mid = 0.5 * (lo + hi)
        x = pfr(base, S6, mid + 273.15, 2500.0, 100.0, V, n=800)[0]
        lo, hi = (mid, hi) if x < 0.75 else (lo, mid)
    Tin = 0.5 * (lo + hi)
    Tout = pfr(base, S6, Tin + 273.15, 2500.0, 100.0, V)[3]
    print(f"  V = {V} m3: inlet {Tin:.0f} C, outlet {Tout-273.15:.0f} C")

print("\nF. Luyben reactor (Kristanto and Hermawan): 5000 lbmol/h, 1150 F, 521 psia, 115.13 m3, dP 17 psi")
F = 5000 * LBMOL
LUY = {"H2": 0.4169 * F, "CH4": 0.4922 * F, "B": 0.0080 * F, "T": 0.0829 * F}
x, _, tau, Tout = pfr(base, LUY, (1150 - 32) / 1.8 + 273.15, 521 * PSI, 17 * PSI, 115.13)
print(f"  X = {100*x:.2f} %, outlet {(Tout-273.15)*1.8+32:.0f} F, tau = {tau:.0f} s (published 69.60 %, 1222 F; main reaction only here)")
x9 = pfr(LAWS["LTL 1999 (E/R 25616 K)"], LUY, (1150 - 32) / 1.8 + 273.15, 521 * PSI, 17 * PSI, 115.13)[0]
print(f"  with E/R = 25616 K: X = {100*x9:.2f} %")

print("\nG. misc")
print("  bed volume", math.pi / 4 * 2.3 ** 2 * 10, "vessel", math.pi / 4 * 2.3 ** 2 * 14.2)
print("  LHSV on toluene, 41.5 m3:", 144.04 * 92.14 / 867.0 / 41.5)
print("  space-time yield kmol/h/m3: bed", 108.03 / 41.5, "vessel", 108.03 / 59.0, "oracle", 108.03 / 198.85, "Luyben", 0.0829 * F * 0.696 / 115.13)
print("  4743 ft3 =", 4743 * FT ** 3, "m3")
print("  doubling interval at 900 K:", math.log(2) / (E2002 / R / 900 ** 2), "K")
print("  H2/toluene S6:", 735.4 / 144.0, " H2/aromatics S6:", 735.4 / 151.6, " mixed H2/tol:", 760.6 / 144.04, " mixed H2/aromatics:", 760.6 / (144.04 + 7.97))
P = 2500.0 / ATM
Ft = sum(MIX.values())
pT, pH, pB = P * MIX["T"] / Ft, P * MIX["H2"] / Ft, P * MIX["B"] / Ft
rc = 1.45e-8 * pH * pT / (1 + 1.39 * pB + 1.038 * pT)
print(f"  Papp-type law at inlet: pT {pT:.2f} atm, pH {pH:.2f} atm, pB {pB:.3f} atm -> {rc:.3e} mol/(g s); at 400..1000 kg/m3 = {rc*400:.2e}..{rc*1000:.2e} kmol/(m3 s)")
r_th = base(Tmix) * (2500 * MIX["T"] / Ft) * math.sqrt(2500 * MIX["H2"] / Ft)
print(f"  thermal rate at the mixed inlet: {r_th:.3e} kmol/(m3 s); bed-average needed: {108.03/3600/41.5:.3e}")
print("  Gulf single reactor 2600 ft3 =", 2600 * FT ** 3, "m3; 500 psig =", (500 + 14.696) * PSI / 100, "bar abs; 1110 F =", (1110 - 32) / 1.8, "C; 1330 F =", (1330 - 32) / 1.8, "C")
