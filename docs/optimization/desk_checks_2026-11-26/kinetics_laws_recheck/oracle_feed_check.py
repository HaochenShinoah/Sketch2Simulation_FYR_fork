"""Verifier: adiabatic PFR with an ideal-gas enthalpy balance, fed with the oracle's own reactor feeds (probe11 JSON)."""
import math, json, sys
R = 8.314462618
LBMOL, FT, PSI = 0.45359237, 0.3048, 6.894757293168361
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
A = 3.686e6*(LBMOL/(FT**3*60.0))/PSI**1.5
def k(T, ER=90800.0*2.326/R): return A*math.exp(-ER/T)
def pfr(feed, Tin, Pin, dP, V, ER=90800.0*2.326/R, mult=1.0, n=4000):
    H0 = H(feed, Tin); F0 = feed["T"]/3600.0; Ft = sum(feed.values())/3600.0
    def st(x): return {"H2": feed["H2"]-feed["T"]*x, "CH4": feed["CH4"]+feed["T"]*x, "B": feed["B"]+feed["T"]*x, "T": feed["T"]*(1-x)}
    last = [Tin]
    def rhs(v, x):
        fl = st(x); T = solveT(fl, H0, last[0]); P = Pin - dP*v/V
        return mult*k(T, ER)*(P*fl["T"]/3600/Ft)*math.sqrt(P*max(fl["H2"], 0)/3600/Ft)/F0, T
    hh = V/n; x = v = 0.0; Tmax = Tin
    for _ in range(n):
        k1, T = rhs(v, x); last[0] = T; Tmax = max(Tmax, T)
        k2, _ = rhs(v+hh/2, x+hh*k1/2); k3, _ = rhs(v+hh/2, x+hh*k2/2); k4, _ = rhs(v+hh, x+hh*k3)
        x += hh*(k1+2*k2+2*k3+k4)/6; v += hh
    return x, solveT(st(x), H0, last[0])
d = json.load(open(sys.argv[1], encoding="utf-8"))
s = d["snapshot"]["streams"]
def fl(name):
    f = s[name]["flows_kgmole_h"]; return {"H2": f["Hydrogen"], "CH4": f["Methane"], "B": f["Benzene"], "T": f["Toluene"]}
hf, q = fl("Heated Feed"), fl("Quench Gas")
mix = {c: hf[c]+q[c] for c in hf}
Tmix = solveT(mix, H(hf, s["Heated Feed"]["T_C"]+273.15) + H(q, s["Quench Gas"]["T_C"]+273.15))
print("oracle feeds: mixed inlet T = %.2f C (ideal-gas enthalpy balance); toluene in %.2f kmol/h" % (Tmix-273.15, mix["T"]))
V = d["snapshot"]["reactor"]["V_m3"]
x, Tout = pfr(mix, Tmix, 2500.0, 100.0, V)
print("V = %.2f m3: X = %.2f %% (HYSYS 75.00 %%), outlet %.1f C (HYSYS %.1f C)" % (V, 100*x, Tout-273.15, s["Reactor Effluent"]["T_C"]))
xh = 1 - s["Reactor Effluent"]["flows_kgmole_h"]["Toluene"]/mix["T"]
print("HYSYS conversion recomputed from the snapshot streams: %.4f" % xh)
for Vt in (41.5, 59.0):
    x, Tout = pfr(mix, Tmix, 2500.0, 100.0, Vt)
    x99, _ = pfr(mix, Tmix, 2500.0, 100.0, Vt, ER=25616.0)
    print("V = %.1f m3 with the oracle's feeds: X = %.1f %% (2002 E), %.1f %% (1999 E), outlet %.1f C" % (Vt, 100*x, 100*x99, Tout-273.15))
# staged: quench mid-way (two sections of equal volume, heated feed alone in section 1), same total volume, to bound choice (b)
def two_stage(Vtot, frac=0.5):
    x1, T1 = pfr(hf, s["Heated Feed"]["T_C"]+273.15, 2500.0, 100.0*frac, Vtot*frac)
    mid = {"H2": hf["H2"]-hf["T"]*x1+q["H2"], "CH4": hf["CH4"]+hf["T"]*x1+q["CH4"], "B": hf["B"]+hf["T"]*x1+q["B"], "T": hf["T"]*(1-x1)+q["T"]}
    out1 = {"H2": hf["H2"]-hf["T"]*x1, "CH4": hf["CH4"]+hf["T"]*x1, "B": hf["B"]+hf["T"]*x1, "T": hf["T"]*(1-x1)}
    Tm = solveT(mid, H(out1, T1) + H(q, s["Quench Gas"]["T_C"]+273.15), T1)
    x2, T2 = pfr(mid, Tm, 2500.0-100.0*frac, 100.0*(1-frac), Vtot*(1-frac))
    tol_out = mid["T"]*(1-x2)
    return 1 - tol_out/(hf["T"]+q["T"]), T1, Tm, T2
for Vt in (59.0, 198.85):
    X, T1, Tm, T2 = two_stage(Vt)
    print("mid-bed quench, total V = %.2f m3: X = %.1f %%; section-1 outlet %.1f C, after quench %.1f C, outlet %.1f C" % (Vt, 100*X, T1-273.15, Tm-273.15, T2-273.15))
lo, hi = 20.0, 400.0
for _ in range(40):
    m = 0.5*(lo+hi)
    lo, hi = (m, hi) if two_stage(m)[0] < 0.75 else (lo, m)
X, T1, Tm, T2 = two_stage(lo)
print("mid-bed quench: V(75 %%) = %.1f m3 (peak before quench %.1f C, outlet %.1f C) against the inlet-quench %.1f m3" % (lo, T1-273.15, T2-273.15, V))
