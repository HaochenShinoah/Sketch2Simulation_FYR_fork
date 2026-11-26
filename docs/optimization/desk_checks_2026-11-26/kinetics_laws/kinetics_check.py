"""r-kinetics lens: unit checks and PFR estimates for the cs4 HDA rate law (standard library only).

All numbers printed here are computed, not measured. Inputs and their sources are in the comments.
"""
import math

R = 8.314462618          # kJ/(kmol K) = kPa m3/(kmol K)
RCAL = 1.987             # cal/(mol K), the value the 1959-1999 sources use
LBMOL, FT, PSI = 0.45359237, 0.3048, 6.894757293168361
ATM = 101.325            # kPa

# ---------------------------------------------------------------- 1. the project constants
A_L = 3.686e6 * (LBMOL / (FT**3 * 60.0)) / PSI**1.5      # kmol/(m3 s kPa^1.5)
E_L2002 = 90800.0 * 2.326                                 # kJ/kmol  (Luyben 2002 as printed by Kristanto & Hermawan 2020)
ER_L1999 = 25616.0                                        # K        (Luyben, Tyreus & Luyben 1999 as printed by Emets 2003)
print("1. project constants")
print(f"   A = {A_L:.4e} kmol/(m3 s kPa^1.5); E(2002) = {E_L2002:.1f} kJ/kmol -> E/R = {E_L2002/R:.0f} K = {E_L2002/4.184:.0f} cal/mol")
print(f"   E/R(1999) = {ER_L1999:.0f} K -> E = {ER_L1999*RCAL:.0f} cal/mol (R = 1.987) = {ER_L1999*RCAL*1.8:.0f} Btu/lbmol")
for tc in (589.0, 600.0, 621.1, 654.0, 700.0):
    T = tc + 273.15
    print(f"   k2002/k1999 at {tc:5.1f} C = {math.exp(-E_L2002/(R*T)) / math.exp(-ER_L1999/T):.3f}")

# ---------------------------------------------------------------- 2. A back to concentration units
# r = kc C_T C_H^0.5 [mol/(L s)], C = p/(R T). In lbmol/(ft3 min) with p in psia:
#   r2 = kc * conv * p_T p_H^0.5 / (Rp T)^1.5,  Rp = 0.0820574*14.6959 L psia/(mol K)
Rp = 0.082057366 * 14.695949
conv = 60.0 / (LBMOL * 1000.0 / (FT**3 * 1000.0))        # mol/(L s) -> lbmol/(ft3 min)
print("2. the 1999 A as a concentration-based constant kc0 [(L/mol)^0.5 / s], kc0 = A (Rp T)^1.5 / conv")
for tf in (1150.0, 1155.0, 1200.0, 1225.0, 1300.0):
    T = (tf - 32.0) / 1.8 + 273.15
    print(f"   T_ref = {tf:6.1f} F ({T:7.2f} K): kc0 = {3.6858e6 * (Rp*T)**1.5 / conv:.4e}")
T = (1150.0 - 32.0) / 1.8 + 273.15
print(f"   3.5e10 at 1150 F -> A2 = {3.5e10 * conv / (Rp*T)**1.5:.4e} lbmol/(ft3 min psia^1.5)  (the 1999 book prints 3.6858e6)")
print(f"   10^10.5 = {10**10.5:.3e}; 50,900/1.987 = {50900/RCAL:.1f} K; 50,000/1.987 = {50000/RCAL:.1f} K; 52,000 cal = {52000*4.184/1000:.1f} kJ/mol; 54,500 cal = {54500*4.184/1000:.1f} kJ/mol")

# ---------------------------------------------------------------- 3. the published thermal rate laws in one unit
def kp_from_kc(kc0, E_cal, T):
    """kc0 in (L/mol)^0.5/s, E in cal/mol -> k in kmol/(m3 s kPa^1.5) at T (C = p/RT, C in mol/L = kmol/m3)."""
    return kc0 * math.exp(-E_cal / (RCAL * T)) / (R * T) ** 1.5

LAWS = {
    "Luyben 2002 (project)":                 lambda T: A_L * math.exp(-E_L2002 / (R * T)),
    "Luyben, Tyreus & Luyben 1999":          lambda T: A_L * math.exp(-ER_L1999 / T),
    "Zimmerman & York 1964 (3.5e10; 50.9)":  lambda T: kp_from_kc(3.5e10, 50900.0, T),
    "Silsby & Sawyer 1956 (10^10.5; 50.0)":  lambda T: kp_from_kc(10**10.5, 50000.0, T),
    "Tsuchiya et al. 1959 (3.55e5; 54.5)":   lambda T: 3.55e5 * 1e3 / ATM**1.5 * math.exp(-54500.0 / (RCAL * T)),
    "Shull & Hixson 1966 via COMSOL":        lambda T: 5.67e9 * math.sqrt(1000.0) * math.exp(-228.2e3 / (8.314462618 * T)) / (R * T) ** 1.5,
    "Douglas 1988 as recalled (6.3e10; 52)": lambda T: kp_from_kc(6.3e10, 52000.0, T),
}
print("3. k [kmol/(m3 s kPa^1.5)] and ratio to the project value")
temps = (589.0, 600.0, 621.1, 654.0, 700.0)
print("   " + " " * 40 + "".join(f"{t:>20.1f} C" for t in temps))
for name, f in LAWS.items():
    row = ""
    for tc in temps:
        T = tc + 273.15
        row += f"{f(T):12.3e} ({f(T)/LAWS['Luyben 2002 (project)'](T):4.2f})  "
    print(f"   {name:40s}{row}")

# ---------------------------------------------------------------- 4. adiabatic PFR, the R-101 feed of Turton
# Turton Table 1.5 (as transcribed in tools/hysys_probes/hysys_cs4_oracle.py:96-102), kmol/h
S6 = {"H2": 735.4, "CH4": 317.3, "B": 7.6, "T": 144.0}     # 600 C, 25.0 bar
S7 = {"H2": 25.2, "CH4": 16.95, "B": 0.37, "T": 0.04}      # 41 C, 25.5 bar (quench)
# mean ideal-gas heat capacities, kJ/(kmol K): ESTIMATES (recalled values near 870 K / 41-590 C), used only for the mixing T
CP_HOT = {"H2": 29.8, "CH4": 66.5, "B": 198.0, "T": 246.0}
CP_Q = {"H2": 29.3, "CH4": 50.0, "B": 150.0, "T": 185.0}
cph = sum(S6[c] * CP_HOT[c] for c in S6)
cpq = sum(S7[c] * CP_Q[c] for c in S7)
T_MIX = (cph * 600.0 + cpq * 41.0) / (cph + cpq)
print(f"4. mixing: feed heat capacity flow {cph:.0f} kJ/(h K), quench {cpq:.0f}; mixed inlet T = {T_MIX:.1f} C (estimate)")
T_OUT, X_T = 654.0, 0.75                                    # Turton: stream 9 and Example 1.3


def pfr(law, feed, t_in_c, dT_per_X, p_in_kpa, dp_kpa, volume, n=4000, x_stop=None):
    """Adiabatic PFR by RK4 in volume. T = t_in + dT_per_X * X; P falls linearly. Returns (X, V reached, tau_s)."""
    FT0, FH0 = feed["T"] / 3600.0, feed["H2"] / 3600.0       # kmol/s
    Ftot = sum(feed.values()) / 3600.0

    def rhs(v, x):
        T = t_in_c + 273.15 + dT_per_X * x
        P = p_in_kpa - dp_kpa * v / volume
        pT = P * FT0 * (1.0 - x) / Ftot
        pH = P * (FH0 - FT0 * x) / Ftot
        return law(T) * pT * math.sqrt(max(pH, 0.0)) / FT0

    h = volume / n
    x, v, tau = 0.0, 0.0, 0.0
    for _ in range(n):
        k1 = rhs(v, x); k2 = rhs(v + h / 2, x + h * k1 / 2); k3 = rhs(v + h / 2, x + h * k2 / 2); k4 = rhs(v + h, x + h * k3)
        xn = x + h * (k1 + 2 * k2 + 2 * k3 + k4) / 6.0
        T = t_in_c + 273.15 + dT_per_X * x
        P = p_in_kpa - dp_kpa * v / volume
        tau += h / (Ftot * R * T / P)
        if x_stop is not None and xn >= x_stop:
            frac = (x_stop - x) / (xn - x)
            return x_stop, v + frac * h, tau
        x, v = xn, v + h
    return x, v, tau


def volume_for(law, feed, t_in_c, dT, p_in, dp, x_target=0.75):
    lo, hi = 1.0, 5000.0
    for _ in range(60):
        mid = 0.5 * (lo + hi)
        x, _, _ = pfr(law, feed, t_in_c, dT, p_in, dp, mid, n=1500)
        if x < x_target:
            lo = mid
        else:
            hi = mid
    return 0.5 * (lo + hi)


MIXED = {c: S6[c] + S7[c] for c in S6}
dT = (T_OUT - T_MIX) / X_T                                   # K per unit conversion, calibrated to the 654 C outlet at X = 0.75
print(f"   adiabatic rise calibrated to the 654 C outlet: {dT:.1f} K per unit conversion; toluene in {MIXED['T']:.2f} kmol/h; total {sum(MIXED.values()):.1f} kmol/h")
base = LAWS["Luyben 2002 (project)"]
print("5. volume for 75 % conversion, quench mixed at the inlet (the layout of the cs4 model), 2500 -> 2400 kPa")
for name, f in LAWS.items():
    V = volume_for(f, MIXED, T_MIX, dT, 2500.0, 100.0)
    x, _, tau = pfr(f, MIXED, T_MIX, dT, 2500.0, 100.0, V)
    print(f"   {name:40s} V = {V:7.1f} m3   gas residence time {tau:6.1f} s")
print("6. conversion the project rate law gives in the volumes of Turton (inlet quench, 2500 -> 2400 kPa)")
for label, V in (("bed voids, 0.40 x 41.5", 16.6), ("catalyst bed 41.5", 41.5), ("vessel 59.0", 59.0), ("Luyben reactor 115.13", 115.13), ("oracle 198.85", 198.85)):
    x, _, tau = pfr(base, MIXED, T_MIX, dT, 2500.0, 100.0, V)
    print(f"   {label:26s} V = {V:7.2f} m3 -> X = {100*x:5.1f} %  outlet {T_MIX + dT*x:6.1f} C  residence {tau:6.1f} s")
# rate multiplier that makes 41.5 m3 (and 59.0 m3) give 75 %
for V in (41.5, 59.0):
    lo, hi = 1.0, 100.0
    for _ in range(60):
        mid = 0.5 * (lo + hi)
        x, _, _ = pfr(lambda T, m=mid: m * base(T), MIXED, T_MIX, dT, 2500.0, 100.0, V, n=1500)
        lo, hi = (mid, hi) if x < 0.75 else (lo, mid)
    print(f"   rate multiplier for 75 % in {V} m3: {0.5*(lo+hi):.2f}")
print("7. what moves the volume (project rate law, 75 %)")
V0 = volume_for(base, MIXED, T_MIX, dT, 2500.0, 100.0)
# quench kept out of the reactor (added after it): feed S6 alone at 600 C, same heat release per mole
dT6 = dT * (cph + cpq) / cph                                  # same heat, smaller heat-capacity flow
V_noq = volume_for(base, S6, 600.0, dT6, 2500.0, 100.0)
print(f"   inlet quench (model): {V0:6.1f} m3;  no quench in the reactor (S6 alone, 600 C in): {V_noq:6.1f} m3  -> the quench position can explain at most a factor {V0/V_noq:.2f}")
for (tin, p) in ((600.0, 2500.0), (621.1, 2500.0), (621.1, 3450.0), (650.0, 2500.0), (650.0, 3450.0), (621.1, 3592.0)):
    V = volume_for(base, S6, tin, dT6, p, 100.0)
    x, _, tau = pfr(base, S6, tin, dT6, p, 100.0, V)
    print(f"   S6 alone, inlet {tin:5.1f} C, {p/100:5.2f} bar: V(75 %) = {V:6.1f} m3, outlet {tin + dT6*0.75:5.1f} C, residence {tau:5.1f} s")
# required inlet T at 25 bar for the vessel / bed volume with thermal kinetics, quench at inlet removed
for V in (41.5, 59.0):
    lo, hi = 560.0, 760.0
    for _ in range(50):
        mid = 0.5 * (lo + hi)
        x, _, _ = pfr(base, S6, mid, dT6, 2500.0, 100.0, V, n=1500)
        lo, hi = (mid, hi) if x < 0.75 else (lo, mid)
    print(f"   thermal kinetics, 25 bar, S6 alone: inlet T for 75 % in {V} m3 = {0.5*(lo+hi):.0f} C (outlet {0.5*(lo+hi) + dT6*0.75:.0f} C)")
print("8. check case (the Luyben reactor as printed by Kristanto & Hermawan 2020): 5000 lbmol/h, 1150 F, 521 psia, 115.13 m3, dP 17 psi")
LUY = {"H2": 0.4169 * 2267.96, "CH4": 0.4922 * 2267.96, "B": 0.0080 * 2267.96, "T": 0.0829 * 2267.96}
dT_l = (1222.0 - 1150.0) / 1.8 / 0.696                        # published outlet 1222 F at 69.6 % conversion
x, _, tau = pfr(base, LUY, 621.11, dT_l, 3592.2, 117.21, 115.13)
print(f"   X = {100*x:.2f} % (published 69.60 %, HYSYS in probe 10: 70.56 %), residence {tau:.1f} s")
print("9. catalytic rate law as taught from Papp, Kallo & Schay 1971 (clinoptilolite, 600 C): r = 1.45e-8 pH pT/(1+1.39 pB+1.038 pT) mol/(g s), p in atm")
P = 2500.0 / ATM
Ftot = sum(MIXED.values())
pT, pH, pB = P * MIXED["T"] / Ftot, P * MIXED["H2"] / Ftot, P * MIXED["B"] / Ftot
rc = 1.45e-8 * pH * pT / (1 + 1.39 * pB + 1.038 * pT)          # mol/(g cat s)
for rho_b in (400.0, 800.0, 1000.0):
    print(f"   inlet pT {pT:.2f} atm, pH2 {pH:.2f} atm: r = {rc:.3e} mol/(g s) -> {rc*rho_b:.3e} kmol/(m3 bed s) at bulk density {rho_b:.0f} kg/m3")
Tm = T_MIX + 273.15
r_th = base(Tm) * (2500.0 * MIXED["T"] / Ftot) * math.sqrt(2500.0 * MIXED["H2"] / Ftot)
print(f"   thermal rate at the same inlet ({T_MIX:.1f} C): {r_th:.3e} kmol/(m3 s);  average rate the 41.5 m3 bed needs: {108.03/3600/41.5:.3e} kmol/(m3 bed s)")
print(f"   liquid hourly space velocity of the 41.5 m3 bed on toluene: {144.04*92.14/867.0/41.5:.2f} 1/h; gas flow at inlet {Ftot/3600*R*Tm/2500.0:.3f} m3/s")
