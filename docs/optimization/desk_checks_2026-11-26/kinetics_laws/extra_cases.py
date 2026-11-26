import math, importlib.util, sys, io, contextlib
spec = importlib.util.spec_from_file_location("kc", sys.argv[1])
kc = importlib.util.module_from_spec(spec)
with contextlib.redirect_stdout(io.StringIO()):
    spec.loader.exec_module(kc)
base = kc.base
print("S6 alone at 600 C (no quench inside), 2500 -> 2400 kPa, project rate law")
for V in (16.6, 41.5, 59.0):
    x, _, tau = kc.pfr(base, kc.S6, 600.0, kc.dT6, 2500.0, 100.0, V)
    print(f"  V = {V:5.1f} m3 -> X = {100*x:5.1f} %, outlet {600.0 + kc.dT6*x:6.1f} C, residence {tau:5.1f} s")
for V in (41.5, 59.0):
    lo, hi = 1.0, 100.0
    for _ in range(60):
        mid = 0.5 * (lo + hi)
        x, _, _ = kc.pfr(lambda T, m=mid: m * base(T), kc.S6, 600.0, kc.dT6, 2500.0, 100.0, V, n=1500)
        lo, hi = (mid, hi) if x < 0.75 else (lo, mid)
    print(f"  rate multiplier for 75 % in {V} m3 without inlet quench: {0.5*(lo+hi):.2f}")
print("range over the published thermal laws, inlet quench layout, conversion in 41.5 and 59.0 m3")
for name, f in kc.LAWS.items():
    xs = [kc.pfr(f, kc.MIXED, kc.T_MIX, kc.dT, 2500.0, 100.0, V)[0] for V in (41.5, 59.0)]
    print(f"  {name:40s} X(41.5) = {100*xs[0]:4.1f} %  X(59.0) = {100*xs[1]:4.1f} %")
print("sensitivity of the mixed-inlet estimate: T_MIX +/- 3 K")
for d in (-3.0, 0.0, 3.0):
    tm = kc.T_MIX + d
    dT = (654.0 - tm) / 0.75
    print(f"  T_mix = {tm:6.1f} C -> V(75 %) = {kc.volume_for(base, kc.MIXED, tm, dT, 2500.0, 100.0):6.1f} m3")
print("d ln k / dT at 900 K for E/R = 25402 K:", 25402 / 900**2, "per K -> doubling every", math.log(2) / (25402 / 900**2), "K")
print("space-time yields, kmol toluene converted per h per m3:")
print("  Luyben reactor 115.13 m3:", 0.0829*2267.96*0.696/115.13, " Turton bed 41.5:", 108.03/41.5, " vessel 59.0:", 108.03/59.0, " cs4 oracle 198.85:", 108.03/198.85)
print("Gulf US3340318 reactors, ft3 -> m3:", [round(v*0.0283168, 1) for v in (1125, 625, 850)], "sum", round(2600*0.0283168, 1))
print("pressures: 400-600 psig =", [(p+14.7)*0.0689476 for p in (400, 600)], "bar abs; 300-1000 psig =", [(p+14.7)*0.0689476 for p in (300, 1000)], "; 500 psia =", 500*0.0689476, "; 521 psia =", 521*0.0689476, "; 800 psig =", (800+14.7)*0.0689476)
print("temps: 1100-1350 F =", [(t-32)/1.8 for t in (1100, 1350)], "; 1150, 1300, 1346 F =", [(t-32)/1.8 for t in (1150, 1300, 1346)])
print("H2/toluene at Turton inlet (S6):", 735.4/144.0, " H2/aromatics:", 735.4/(144.0+7.6), " mixed:", 760.6/144.04)
