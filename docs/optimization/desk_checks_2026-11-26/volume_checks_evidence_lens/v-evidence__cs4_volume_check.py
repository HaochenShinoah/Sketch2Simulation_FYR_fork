"""Desk check (stdlib): volume the Luyben-2002 rate law needs for 75 % conversion at the cs4 oracle's reactor feed.
Rate law and constants as in tools/hysys_probes/hysys_cs4_oracle.py (A1, E1); feeds from probe11_cs4_oracle.json.
Temperature closures are stated per case; none is an independent validation of HYSYS."""
import json, math
LBMOL, FT, PSI, R = 0.45359237, 0.3048, 6.894757293168361, 8.314462618
A1 = 3.686e6 * (LBMOL / (FT**3 * 60.0)) / PSI**1.5
E1 = 90800.0 * 2.326
d = json.load(open(r"C:/work/Sketch2Simulation_FYR_fork/tools/hysys_probes/results/probe11_cs4_oracle.json", encoding="utf-8"))
S = d["snapshot"]["streams"]
hf, qg, re_ = S["Heated Feed"], S["Quench Gas"], S["Reactor Effluent"]

def volume_for(x_target, ft0_h, fh0_h, ftot_h, t_of_x, p_in=2500.0, p_out=2400.0, n=20000):
    """Integrate dV = F_T0 dX / r(X) with P falling linearly in X (a simplification: HYSYS drops it along the length)."""
    ft0, fh0, ftot = ft0_h / 3600.0, fh0_h / 3600.0, ftot_h / 3600.0
    v = 0.0
    dx = x_target / n
    for i in range(n):
        x = (i + 0.5) * dx
        t = t_of_x(x) + 273.15
        p = p_in + (p_out - p_in) * x / x_target
        pt = ft0 * (1 - x) / ftot * p
        ph = (fh0 - ft0 * x) / ftot * p
        r = A1 * math.exp(-E1 / (R * t)) * pt * math.sqrt(ph)
        v += ft0 * dx / r
    return v

tol = hf["flows_kgmole_h"]["Toluene"] + qg["flows_kgmole_h"]["Toluene"]
h2 = hf["flows_kgmole_h"]["Hydrogen"] + qg["flows_kgmole_h"]["Hydrogen"]
ftot = hf["F_kgmole_h"] + qg["F_kgmole_h"]
t_out = re_["T_C"]
print("mixed feed: toluene %.3f, H2 %.3f, total %.2f kmol/h; HYSYS outlet %.2f C" % (tol, h2, ftot, t_out))
print("case A: both feeds mixed at the inlet (the oracle's representation), T linear in X up to HYSYS's outlet T")
for t_mix in (578.0, 581.0, 584.0, 588.0, 592.0):
    v = volume_for(0.75, tol, h2, ftot, lambda x, t_mix=t_mix: t_mix + (t_out - t_mix) * x / 0.75)
    print("   T_mix %.0f C -> V(75 %%) = %.1f m3" % (t_mix, v))
print("case B: Heated Feed alone at 600 C, no quench at all, adiabatic rise chosen so that the outlet is 654, 660, 667 C")
for t_end in (654.0, 660.0, 667.0):
    v = volume_for(0.75, hf["flows_kgmole_h"]["Toluene"], hf["flows_kgmole_h"]["Hydrogen"], hf["F_kgmole_h"], lambda x, t_end=t_end: 600.0 + (t_end - 600.0) * x / 0.75)
    print("   600 -> %.0f C: V(75 %%) = %.1f m3" % (t_end, v))
print("case C: isothermal bounds (whole reactor at one temperature), mixed feed")
for t_iso in (600.0, 654.0, 660.0, 700.0):
    v = volume_for(0.75, tol, h2, ftot, lambda x, t_iso=t_iso: t_iso)
    print("   %.0f C everywhere: V(75 %%) = %.1f m3" % (t_iso, v))
print("Turton: vessel 59.0 m3, 10 m bed 41.5 m3; oracle 198.85 m3")
