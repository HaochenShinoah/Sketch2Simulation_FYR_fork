"""Verifier: one-point calibrated laws for Turton's 41.5 m3 bed (75 % at the 588.5 C mixed inlet), two activation energies.
 (i) homogeneous E of the project (211.2 kJ/mol) times a multiplier; (ii) E = 148.1 kJ/mol (Turton ch. 6, citing Tarhan 1983).
Same 1.5-order form on partial pressures; adiabatic; ideal-gas enthalpy balance. Standard library only."""
import math, importlib.util, io, contextlib, os, sys
here = os.path.dirname(os.path.abspath(__file__))
spec = importlib.util.spec_from_file_location("tt", os.path.join(here, "turton_table231.py"))
tt = importlib.util.module_from_spec(spec)
with contextlib.redirect_stdout(io.StringIO()):
    spec.loader.exec_module(tt)
R = tt.R
Tmix = tt.Tmix
def calib(E_kJ_per_mol):
    form = lambda T: math.exp(-E_kJ_per_mol*1000.0/(R*T))
    lo, hi = 1e-6, 1e12
    for _ in range(80):
        m = math.sqrt(lo*hi)
        x = tt.pfr(lambda T: m*form(T), tt.MIX, Tmix, 2500.0, 100.0, 41.5, n=800)[0]
        lo, hi = (m, hi) if x < 0.75 else (lo, m)
    return lambda T: lo*form(T), lo
for E in (211.2008, 148.1):
    kf, k0 = calib(E)
    print("E = %.1f kJ/mol: k0 = %.4e kmol/(m3 s kPa^1.5); k/k_project at 588.5 C = %.2f" % (E, k0, kf(Tmix)/tt.k_2002(Tmix)))
    for dT in (-20.0, 0.0, 20.0, 40.0):
        x, Tout, tau = tt.pfr(kf, tt.MIX, Tmix+dT, 2500.0, 100.0, 41.5)
        print("   mixed inlet %.1f C: X = %.1f %%, outlet %.0f C" % (Tmix+dT-273.15, 100*x, Tout-273.15))
    for P in (2000.0, 3000.0):
        x, Tout, tau = tt.pfr(kf, tt.MIX, Tmix, P, 100.0, 41.5)
        print("   inlet pressure %.0f kPa: X = %.1f %%" % (P, 100*x))
