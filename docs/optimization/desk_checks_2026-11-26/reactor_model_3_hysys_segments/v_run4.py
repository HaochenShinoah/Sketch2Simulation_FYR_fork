"""Verifier run 4: is the adiabatic temperature maximum always at the reactor outlet?
(a) main reaction only (cs4 as built): yes by construction; (b) with the endothermic, reversible diphenyl reaction."""
import sys, math
sys.path.insert(0, sys.argv[1])
import vmodel as vm
import vdata_nist
vdata_nist.install()
from vmodel import *

print("[K] probe-10 feed, ODE, side reaction on: T_max - T_out (K) for several volumes and two diphenyl formation enthalpies")
for hf in (180.0, 300.0):
    vm.HF["BP"] = hf
    for f in (1.0, 1.5, 2.0, 3.0, 5.0):
        tr = []
        Fo, To, tmx = ode(P10_F, P10_T, P10_P, f * P10_V, P10_DP, side=True, n=3000, track=tr)
        vmax = max(tr, key=lambda p: p[1])[0]
        print("  HF_BP %.0f, V x%.1f: X1 %.4f, T_out %.3f C, T_max %.3f C at %.0f %% of the length, T_max - T_out = %.3f K" % (hf, f, 1 - Fo[3] / P10_F[3], To - 273.15, tmx - 273.15, 100 * vmax / (f * P10_V), tmx - To))
vm.HF["BP"] = 180.0

print("[K2] cs4 feed (inlet quench), main reaction only: profile monotone? heated feed 600/620/640 C at 198.85 m3")
for th in (600.0, 620.0, 640.0):
    Fm, Tm = mix((HEATED, th + 273.15), (QUENCH, T_QUENCH))
    tr = []
    Fo, To, tmx = ode(Fm, Tm, CS4_P, CS4_V, CS4_DP, n=2000, track=tr)
    mono = all(tr[i + 1][1] >= tr[i][1] - 1e-9 for i in range(len(tr) - 1))
    print("  heated %.0f C: T_in %.2f, T_out %.2f, T_max - T_out %.4f K, monotone %s" % (th, Tm - 273.15, To - 273.15, tmx - To, mono))
