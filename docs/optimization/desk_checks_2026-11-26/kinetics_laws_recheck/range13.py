import math, importlib.util, io, contextlib, os
here = os.path.dirname(os.path.abspath(__file__))
spec = importlib.util.spec_from_file_location("tt", os.path.join(here, "turton_table231.py"))
tt = importlib.util.module_from_spec(spec)
with contextlib.redirect_stdout(io.StringIO()):
    spec.loader.exec_module(tt)
R = tt.R
def kc(k0, Ecal): return lambda T: k0*math.exp(-Ecal/(1.987*T))/(R*T)**1.5
laws = {"Luyben 2002": tt.k_2002, "LTL 1999": tt.k_1999, "Silsby-Sawyer central": kc(10**10.5, 50000.0),
        "Turton Table 23.1": tt.k_turton, "Tsuchiya 1959": lambda T: 3.55e5*1e3/101.325**1.5*math.exp(-54500.0/(1.987*T)),
        "Shull-Hixson via COMSOL": lambda T: 5.67e9*math.sqrt(1000.0)*math.exp(-228.2e3/(R*T))/(R*T)**1.5}
for name, kf in laws.items():
    a = [100*tt.pfr(kf, tt.MIX, tt.Tmix, 2500.0, 100.0, V)[0] for V in (41.5, 59.0)]
    b = [100*tt.pfr(kf, tt.S6, 873.15, 2500.0, 100.0, V)[0] for V in (41.5, 59.0)]
    print("%-26s inlet quench: %.1f / %.1f %%   no quench in reactor (S6 at 600 C): %.1f / %.1f %%  (bed 41.5 / vessel 59.0 m3)" % (name, a[0], a[1], b[0], b[1]))
