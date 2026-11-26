"""Extra checks by the verifier (standard library only)."""
import math
R = 8.314462618
LBMOL, FT, PSI, ATM = 0.45359237, 0.3048, 6.894757293168361, 101.325
A_L = 3.686e6 * (LBMOL / (FT ** 3 * 60.0)) / PSI ** 1.5
E2002 = 90800.0 * 2.326
def k2002(T): return A_L * math.exp(-E2002 / (R * T))
def k1999(T): return A_L * math.exp(-25616.0 / T)

print("1. unit conversions")
print("   A =", A_L, "kmol/(m3 s kPa^1.5);  E2002 =", E2002, "kJ/kmol; E/R =", E2002 / R, "K")
print("   25616 K -> kJ/kmol", 25616 * R, "-> Btu/lbmol (2.326)", 25616 * R / 2.326, "; with 1.987 cal and 1.8:", 25616 * 1.987 * 1.8)
print("   9.53 ft x 57 ft:", math.pi / 4 * (9.53 * FT) ** 2 * 57 * FT, "m3; 9.53 in x 57 ft:", math.pi / 4 * (9.53 * 0.0254) ** 2 * 57 * FT, "m3")
print("   Turton bed", math.pi / 4 * 2.3 ** 2 * 10.0, "vessel", math.pi / 4 * 2.3 ** 2 * 14.2, "ratio oracle/bed", 198.85 / (math.pi / 4 * 2.3 ** 2 * 10.0), "oracle/vessel", 198.85 / (math.pi / 4 * 2.3 ** 2 * 14.2))

print("2. Douglas-lineage vs LTL 1999 at 1150 F (concentration form)")
T = (1150 - 32) / 1.8 + 273.15
Rp = 0.082057366 * 14.695949
conv = 60.0 / (LBMOL * 1000.0 / (FT ** 3 * 1000.0))
kc_ltl = 3.6858e6 * (Rp * T) ** 1.5 / conv * math.exp(-25616 / T)
kc_dg = 6.3e10 * math.exp(-52000 / (1.987 * T))
kc_ss = 10 ** 10.5 * math.exp(-50000 / (1.987 * T))
print("   kc LTL1999 =", kc_ltl, " Douglas(6.3e10,52000) =", kc_dg, " ratio", kc_dg / kc_ltl, " S&S central =", kc_ss, "ratio", kc_ss / kc_ltl)
print("   T_ref that maps 3.5e10 onto A = 3.6858e6:", ((3.5e10 * conv / 3.6858e6) ** (1 / 1.5)) / Rp, "K =", (((3.5e10 * conv / 3.6858e6) ** (1 / 1.5)) / Rp - 273.15) * 1.8 + 32, "F")

print("3. chromia-alumina activity test of US 4,451,687 (1100 F, 800 psig, H2/HC 5, LHSV 0.76 1/h; ~64-66 % toluene conversion reported)")
T = (1100 - 32) / 1.8 + 273.15
P = (800 + 14.696) * PSI  # kPa
lhsv = 0.76  # m3 liquid toluene / m3 bed / h
Ftol = lhsv * 867.0 / 92.14 / 3600.0  # kmol toluene / s per m3 of bed
def conv_isothermal(tau_factor, kfun, mult=1.0, n=20000):
    # isothermal PFR per m3 of bed; reacting volume = tau_factor * bed volume
    x = 0.0
    V = tau_factor * 1.0
    h = V / n
    def rhs(x):
        ft, fh, ftot = Ftol * (1 - x), Ftol * (5 - x), Ftol * 6
        pT, pH = P * ft / ftot, P * fh / ftot
        return mult * kfun(T) * pT * math.sqrt(pH) / Ftol
    for _ in range(n):
        k1 = rhs(x); k2 = rhs(x + h * k1 / 2); k3 = rhs(x + h * k2 / 2); k4 = rhs(x + h * k3)
        x += h * (k1 + 2 * k2 + 2 * k3 + k4) / 6
    return x
qgas = Ftol * 6 * R * T / P  # m3/s per m3 bed
print("   T = %.1f C, P = %.1f kPa, superficial gas residence time = %.1f s" % (T - 273.15, P, 1 / qgas))
for name, kf in (("2002", k2002), ("1999", k1999)):
    print("   thermal law %s: X in the whole bed volume = %.1f %%, in a 40 %% void volume = %.1f %%" % (name, 100 * conv_isothermal(1.0, kf), 100 * conv_isothermal(0.4, kf)))
# multiplier on the homogeneous law that gives 65 % in the whole bed volume
for tf in (1.0, 0.4):
    lo, hi = 1.0, 200.0
    for _ in range(60):
        mid = 0.5 * (lo + hi)
        lo, hi = (mid, hi) if conv_isothermal(tf, k2002, mid, n=4000) < 0.65 else (lo, mid)
    print("   multiplier on the 2002 law for 65 %% (reacting volume = %.1f x bed): %.1f" % (tf, lo))

print("4. Gulf US 3,340,318 comparative single thermal reactor: 2600 ft3, 1110 F in, 1330 F out, 500 psig, 65 s, ~90 % (mixed alkylbenzene feed)")
print("   2600 ft3 =", 2600 * FT ** 3, "m3; 1110 F =", (1110 - 32) / 1.8, "C; 1330 F =", (1330 - 32) / 1.8, "C; 500 psig =", (500 + 14.696) * PSI / 100, "bar abs")
print("5. Emets Table 4.8 productivity: toluene out 90.64 lbmol/h at 75 %% -> converted", 90.64 / 0.25 * 0.75 * LBMOL, "kmol/h over", 4743.48 * FT ** 3, "m3 =", 90.64 / 0.25 * 0.75 * LBMOL / (4743.48 * FT ** 3))
print("6. doubling interval at 900 K:", math.log(2) * 900 ** 2 / (E2002 / R), "K; k ratio 600->650 C:", k2002(923.15) / k2002(873.15))
