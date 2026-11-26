"""vextra4.py - verifier: which operating shift (heater outlet temperature or pressure) would bring the volume for 75 % down to
Turton's 59.0 / 41.5 m3 with the unchanged rate law, and what the effluent temperature is there."""
import math, sys, os, json
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import vmodel as m
K0 = 273.15
HOT = {"tol": 144.19084781982937, "h2": 735.063641451957, "ch4": 318.5292108902805, "bz": 7.682795976800263}
QUE = {"tol": 0.04499969243781018, "h2": 25.211005700913773, "ch4": 17.04051711113067, "bz": 0.3914525780890304}
THOT, TQ = 600.0 + K0, 44.99698546493357 + K0
PIN, DP = 2500.0, 100.0
th = m.svna()
out = {}
v75 = lambda tc, p, fq=0.0: m.V_for_X(th, HOT, tc + K0, QUE, TQ, p, DP, 0.75, fq=fq, method="Q", lo=0.05, hi=60000.0)
for target in (59.0, 41.5):
    for fq in (0.0, 1.0):
        tc = m.brent(lambda t: v75(t, PIN, fq) - target, 600.0, 700.0, tol=1e-9)
        r = m.vessel(th, HOT, tc + K0, QUE, TQ, target, PIN, DP, fq=fq, method="Q")
        out["T_for_%.1f_fq%.0f" % (target, fq)] = {"heater_C": tc, "X": 100 * r["X"], "T_out_C": r["T_out"] - K0, "T_peak_C": r["T_peak"] - K0}
        print("25 bar, quench at %.0f: V75 = %.1f m3 needs heater outlet %.1f C (+%.1f K); outlet %.1f C, peak %.1f C" % (fq, target, tc, tc - 600.0, r["T_out"] - K0, r["T_peak"] - K0))
    p = m.brent(lambda p: v75(600.0, p) - target, 2500.0, 12000.0, tol=1e-9)
    out["P_for_%.1f" % target] = p
    print("600 C, quench at inlet: V75 = %.1f m3 needs inlet pressure %.0f kPa" % (target, p))
TL, PL = (1150.0 - 32.0) / 1.8, 521.0 * 6.894757293168361
for fq in (0.0, 1.0):
    v = v75(TL, PL, fq)
    r = m.vessel(th, HOT, TL + K0, QUE, TQ, v, PL, DP, fq=fq, method="Q")
    out["luyben_conditions_fq%.0f" % fq] = {"V75": v, "T_out_C": r["T_out"] - K0, "T_peak_C": r["T_peak"] - K0}
    print("oracle feeds at Luyben's conditions (heater outlet %.1f C, inlet %.0f kPa), quench at %.0f: V75 = %.1f m3; outlet %.1f C, peak %.1f C" % (TL, PL, fq, v, r["T_out"] - K0, r["T_peak"] - K0))
# the project's own example window: heater 600..650 C, 2500..3500 kPa, effluent <= 700 C: range of V75
rows = []
for tc in (600.0, 610.0, 620.0, 630.0, 640.0, 650.0):
    for p in (2500.0, 3000.0, 3500.0):
        v = v75(tc, p)
        r = m.vessel(th, HOT, tc + K0, QUE, TQ, v, p, DP, method="Q")
        rows.append((tc, p, v, r["T_out"] - K0))
out["window"] = rows
feas = [x for x in rows if x[3] <= 700.0]
print("example window (heater 600-650 C, 25-35 bar): V75 from %.1f to %.1f m3; with effluent <= 700 C: %.1f to %.1f m3 (%d of %d points feasible); effluent at 75 %% by heater outlet: %s" % (
    min(x[2] for x in rows), max(x[2] for x in rows), min(x[2] for x in feas), max(x[2] for x in feas), len(feas), len(rows),
    ", ".join("%.0f C -> %.1f C" % (x[0], x[3]) for x in rows if x[1] == 2500.0)))
json.dump(out, open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "verify_extra4.json"), "w"), indent=1)
