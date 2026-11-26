"""Verifier: Turton Table 23.1 law, -r_tol = 3.0e10 exp(-25,164/T) c_tol c_H2^0.5 (T in K, c in mol/L; rate taken as mol/(L s)),
in an adiabatic PFR fed with Turton's streams 6 + 7 (ideal-gas enthalpy balance). Standard library only."""
import math
R = 8.314462618
CP = {"H2": (27.14, 9.274e-3, -1.381e-5, 7.645e-9), "CH4": (19.25, 5.213e-2, 1.197e-5, -1.132e-8),
      "B": (-33.92, 4.739e-1, -3.017e-4, 7.130e-8), "T": (-24.35, 5.125e-1, -2.765e-4, 4.911e-8)}
HF = {"H2": 0.0, "CH4": -74.87e3, "B": 82.93e3, "T": 50.17e3}
def cp(c, T):
    a, b, cc, d = CP[c]; return a + b*T + cc*T*T + d*T**3
def h(c, T):
    a, b, cc, d = CP[c]; T0 = 298.15
    return HF[c] + a*(T-T0) + b/2*(T*T-T0*T0) + cc/3*(T**3-T0**3) + d/4*(T**4-T0**4)
def H(fl, T): return sum(fl[c]*h(c, T) for c in fl)
def solveT(fl, Ht, Tg=900.0):
    T = Tg
    for _ in range(80):
        dT = -(H(fl, T)-Ht)/sum(fl[c]*cp(c, T) for c in fl); T += dT
        if abs(dT) < 1e-10: break
    return T
def k_turton(T): return 3.0e10*math.exp(-25164.0/T)/(R*T)**1.5       # kmol/(m3 s kPa^1.5); c = p/(RT), mol/L = kmol/m3
LB, FT, PSI = 0.45359237, 0.3048, 6.894757293168361
A = 3.686e6*(LB/(FT**3*60.0))/PSI**1.5
def k_2002(T): return A*math.exp(-90800.0*2.326/(R*T))
def k_1999(T): return A*math.exp(-25616.0/T)
def pfr(kf, feed, Tin, Pin, dP, V, n=3000):
    H0 = H(feed, Tin); F0 = feed["T"]/3600.0; Ft = sum(feed.values())/3600.0
    def st(x): return {"H2": feed["H2"]-feed["T"]*x, "CH4": feed["CH4"]+feed["T"]*x, "B": feed["B"]+feed["T"]*x, "T": feed["T"]*(1-x)}
    last = [Tin]
    def rhs(v, x):
        fl = st(x); T = solveT(fl, H0, last[0]); P = Pin - dP*v/V
        return kf(T)*(P*fl["T"]/3600/Ft)*math.sqrt(P*max(fl["H2"], 0)/3600/Ft)/F0, T, P
    hh = V/n; x = v = tau = 0.0
    for _ in range(n):
        k1, T, P = rhs(v, x); last[0] = T
        k2, _, _ = rhs(v+hh/2, x+hh*k1/2); k3, _, _ = rhs(v+hh/2, x+hh*k2/2); k4, _, _ = rhs(v+hh, x+hh*k3)
        x += hh*(k1+2*k2+2*k3+k4)/6; v += hh; tau += hh/(Ft*R*T/P)
    return x, solveT(st(x), H0, last[0]), tau
def v75(kf, feed, Tin, Pin, dP):
    lo, hi = 0.05, 6000.0
    for _ in range(50):
        m = math.sqrt(lo*hi)
        lo, hi = (m, hi) if pfr(kf, feed, Tin, Pin, dP, m, n=600)[0] < 0.75 else (lo, m)
    return lo
S6 = {"H2": 735.4, "CH4": 317.3, "B": 7.6, "T": 144.0}
S7 = {"H2": 25.2, "CH4": 16.95, "B": 0.37, "T": 0.04}
MIX = {c: S6[c]+S7[c] for c in S6}
Tmix = solveT(MIX, H(S6, 873.15)+H(S7, 314.15))
print("mixed inlet (streams 6 + 7): %.1f C" % (Tmix-273.15))
for name, kf in (("Turton Table 23.1 (3.0e10; 25,164 K)", k_turton), ("Luyben 2002 (project)", k_2002), ("LTL 1999", k_1999)):
    print(name, " k/k_project at 588 C: %.2f, at 750 C: %.2f" % (kf(861.15)/k_2002(861.15), kf(1023.15)/k_2002(1023.15)))
    for Tin_C in (Tmix-273.15, 750.0):
        V = v75(kf, MIX, Tin_C+273.15, 2500.0, 100.0)
        x, Tout, tau = pfr(kf, MIX, Tin_C+273.15, 2500.0, 100.0, V)
        print("   inlet %.0f C, 25 -> 24 bar: V(75 %%) = %.1f m3, outlet %.0f C, residence %.1f s" % (Tin_C, V, Tout-273.15, tau))
    for V in (41.5, 59.0):
        x, Tout, tau = pfr(kf, MIX, Tmix, 2500.0, 100.0, V)
        print("   inlet %.0f C: X in %.1f m3 = %.1f %%" % (Tmix-273.15, V, 100*x))
