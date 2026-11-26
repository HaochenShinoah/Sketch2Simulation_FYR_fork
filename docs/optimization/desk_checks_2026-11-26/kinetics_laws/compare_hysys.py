import importlib.util, sys, io, contextlib
spec = importlib.util.spec_from_file_location("kc", sys.argv[1])
kc = importlib.util.module_from_spec(spec)
with contextlib.redirect_stdout(io.StringIO()):
    spec.loader.exec_module(kc)
print("open loop (fixed feeds), HYSYS values from HYSYS_COM_OPTIMIZATION_FACTS.md line 231")
for V, xh in ((150.0, 0.523), (240.0, 0.891), (198.18, 0.7500)):
    x, _, _ = kc.pfr(kc.base, kc.MIXED, kc.T_MIX, kc.dT, 2500.0, 100.0, V)
    print(f"  V = {V:8.2f} m3: this script X = {100*x:5.2f} %, HYSYS X = {100*xh:5.2f} %, difference {100*(x-xh):+5.2f} points")
print("closed loop (feeds move with the recycles), HYSYS values from probe11_cs4_oracle.json volume_tuning")
for V, xh in ((180.0, 0.696148), (220.0, 0.801639), (200.4196, 0.754097), (198.85, 0.750000)):
    x, _, _ = kc.pfr(kc.base, kc.MIXED, kc.T_MIX, kc.dT, 2500.0, 100.0, V)
    print(f"  V = {V:8.2f} m3: this script X = {100*x:5.2f} %, HYSYS X = {100*xh:5.2f} %, difference {100*(x-xh):+5.2f} points")
