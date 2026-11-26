"""vextra2.py - verifier's further checks: SVNA against the NIST data the verifier opened itself (2026-11-25), the size of the
20-segment error over the search window, the temperature sensitivity at the oracle, and the thermal law at Turton's against
Luyben's conditions. Standard library only."""
import json
import math
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import vmodel as m  # noqa: E402

K0 = 273.15
OUT = {}


def say(*a):
    print(*a)
    sys.stdout.flush()


HOT = {"tol": 144.19084781982937, "h2": 735.063641451957, "ch4": 318.5292108902805, "bz": 7.682795976800263}
QUE = {"tol": 0.04499969243781018, "h2": 25.211005700913773, "ch4": 17.04051711113067, "bz": 0.3914525780890304}
THOT, TQ = 600.0 + K0, 44.99698546493357 + K0
VOR, PIN, DP = 198.85227732851965, 2500.0, 100.0
HX2, HT2 = 75.00000164303807, 653.8899972114144
TOLFED = HOT["tol"] + QUE["tol"]
th = m.svna()

# ---- 1. SVNA against NIST (values read by the verifier from the saved WebBook pages web_nist/*.html)
TT = (298.15, 400.0, 500.0, 600.0, 700.0, 800.0, 900.0, 1000.0)
NIST_TAB = {"tol": (103.7, 139.9, 170.8, 196.2, 217.0, 234.3, 248.9, 261.2), "bz": (82.44, 113.52, 139.35, 160.09, 176.78, 190.45, 201.82, 211.41),
            "ch4": (35.69, 40.63, 46.63, 52.74, 58.60, 64.08, 69.14, 73.75)}
H2_SH = (33.066178, -11.363417, 11.432816, -2.772874, -0.158558, -9.980797, 172.707974, 0.0)
CH4_SH = (-0.703029, 108.4773, -42.52157, 5.862788, 0.678565, -76.84376, 158.7163, -74.87310)
cp_h2, _ = m.shomate(H2_SH, 0.0)
cp_ch4, _ = m.shomate(CH4_SH, -74870.0)
dev = {}
for s in ("tol", "bz", "ch4"):
    dev[s] = [100.0 * (th.cp(s, T) / c - 1.0) for T, c in zip(TT, NIST_TAB[s])]
dev["h2"] = [100.0 * (th.cp("h2", T) / cp_h2(T) - 1.0) for T in TT]
dev["ch4_chase"] = [100.0 * (th.cp("ch4", T) / cp_ch4(T) - 1.0) for T in TT]
say("1. Cp, SVNA polynomial minus NIST WebBook (%), at " + " ".join("%.0f" % T for T in TT) + " K")
for k, v in dev.items():
    say("   %-10s %s   | range %+.2f .. %+.2f" % (k, " ".join("%+6.2f" % x for x in v), min(v), max(v)))
say("   Shomate check: H2 Cp(298.15) = %.3f, CH4 Cp(298.15) = %.3f, CH4 Cp(900) = %.3f J/mol/K" % (cp_h2(298.15), cp_ch4(298.15), cp_ch4(900.0)))
hf = {"svna": (50.17, 82.93, -74.52), "nist_review": (50.1, 82.9, -74.87), "nist_alt": (50.00, 82.93, -74.6), "yaws": (50.00, 82.93, -74.85)}
OUT["cp_dev_pct"] = dev
OUT["dHr298_kJ"] = {k: v[1] + v[2] - v[0] for k, v in hf.items()}
say("   heat of reaction at 298 K (kJ/mol): " + ", ".join("%s %.2f" % kv for kv in OUT["dHr298_kJ"].items()) + "; HYSYS -41.952")

# ---- 2. the 20-segment error over a search window
say("2. 20 implicit segments minus plug flow (conversion points), quench at the inlet, dP 100 kPa")
TG = [590.0, 600.0, 610.0, 620.0, 630.0, 640.0, 650.0]
PG = [2500.0, 3000.0, 3500.0]
grid = {}
for V in (100.0, VOR, 300.0):
    rows = []
    for tc in TG:
        row = []
        for p in PG:
            a = m.vessel(th, HOT, tc + K0, QUE, TQ, V, p, DP, method="Q")
            b = m.vessel(th, HOT, tc + K0, QUE, TQ, V, p, DP, method="S", n=20)
            row.append((100 * a["X"], 100 * (b["X"] - a["X"]), b["T_out"] - a["T_out"]))
        rows.append(row)
        say("   V %.1f m3, heater %.0f C: " % (V, tc) + " | ".join("P %.0f: X_pf %.2f, d %+.2f pt, %+.2f K" % (p, r[0], r[1], r[2]) for p, r in zip(PG, row)))
    grid["V_%.1f" % V] = rows
allv = [r[1] for rows in grid.values() for row in rows for r in row]
OUT["seg20_minus_pf"] = {"grid": grid, "max": max(allv), "min": min(allv)}
say("   over these 63 points: 20 segments minus plug flow from %+.2f to %+.2f points" % (min(allv), max(allv)))
# finer scan of the worst case in heater outlet temperature at the oracle volume and pressure
worst = (0.0, None)
scan = []
for i in range(0, 61):
    tc = 590.0 + i
    a = m.vessel(th, HOT, tc + K0, QUE, TQ, VOR, PIN, DP, method="Q")
    b = m.vessel(th, HOT, tc + K0, QUE, TQ, VOR, PIN, DP, method="S", n=20)
    d = 100 * (b["X"] - a["X"])
    scan.append((tc, 100 * a["X"], d))
    if abs(d) > abs(worst[0]):
        worst = (d, tc)
OUT["seg20_minus_pf_scan_at_oracle_V_P"] = scan
say("   at 198.85 m3 and 25 bar, heater outlet 590..650 C in 1 K steps: largest |20 seg - plug flow| = %+.2f points at %.0f C; at 600 C %+.2f" % (worst[0], worst[1], [s for s in scan if s[0] == 600.0][0][2]))
# volume scan at the oracle temperature
vs = []
for V in (60.0, 100.0, 150.0, 198.85, 250.0, 300.0, 400.0):
    a = m.vessel(th, HOT, THOT, QUE, TQ, V, PIN, DP, method="Q")
    b = m.vessel(th, HOT, THOT, QUE, TQ, V, PIN, DP, method="S", n=20)
    vs.append((V, 100 * a["X"], 100 * (b["X"] - a["X"])))
OUT["seg20_minus_pf_volume_scan"] = vs
say("   volume scan at 600 C, 25 bar: " + "; ".join("V %.0f: X_pf %.1f, d %+.2f" % x for x in vs))

# ---- 3. temperature sensitivity at the oracle
x0 = m.vessel(th, HOT, THOT, QUE, TQ, VOR, PIN, DP, method="S", n=20)
xp = m.vessel(th, HOT, THOT + 0.5, QUE, TQ, VOR, PIN, DP, method="S", n=20)
xm = m.vessel(th, HOT, THOT - 0.5, QUE, TQ, VOR, PIN, DP, method="S", n=20)
Fm, Tm = m.mix(th, [(HOT, THOT), (QUE, TQ)])
_, Tmp = m.mix(th, [(HOT, THOT + 0.5), (QUE, TQ)])
_, Tmm = m.mix(th, [(HOT, THOT - 0.5), (QUE, TQ)])
dXdTh = 100 * (xp["X"] - xm["X"])
dTmdTh = Tmp - Tmm
OUT["sensitivity"] = {"dX_points_per_K_heater": dXdTh, "dTmix_per_K_heater": dTmdTh, "dX_points_per_K_mixed_inlet": dXdTh / dTmdTh,
                      "mixed_inlet_shift_equal_to_oracle_residual_K": (100 * x0["X"] - HX2) / (dXdTh / dTmdTh)}
say("3. oracle, 20 segments: dX/dT(heater outlet) = %.2f points/K; dT_mix/dT_heater = %.3f; dX/dT_mix = %.2f points/K; the residual of %+.3f points equals %.3f K of mixed inlet temperature" % (
    dXdTh, dTmdTh, dXdTh / dTmdTh, 100 * x0["X"] - HX2, (100 * x0["X"] - HX2) / (dXdTh / dTmdTh)))
# quench enthalpy uptake: what share of the quench Cp integral would shift T_mix by that much
Hq = m.Hflow(th, QUE, Tm) - m.Hflow(th, QUE, TQ)
Cpm = m.Cpflow(th, Fm, Tm)
OUT["sensitivity"]["quench_uptake_kJ_h"] = Hq
OUT["sensitivity"]["pct_of_quench_uptake_per_0.1K_Tmix"] = 100 * 0.1 * Cpm / Hq
say("   the quench takes up %.1f MJ/h; 0.1 K of mixed inlet temperature is %.2f %% of that" % (Hq / 1e3, 100 * 0.1 * Cpm / Hq))

# ---- 4. the thermal law at Turton's against Luyben's conditions
T_L, P_L = (1150.0 - 32.0) / 1.8 + K0, 521.0 * 6.894757293168361
rr = (m.kT(T_L) / m.kT(Tm)) * (P_L / PIN) ** 1.5
rr600 = (m.kT(T_L) / m.kT(THOT)) * (P_L / PIN) ** 1.5
OUT["conditions"] = {"k_ratio_621C_over_mixed_588C": m.kT(T_L) / m.kT(Tm), "P_ratio_pow_1.5": (P_L / PIN) ** 1.5, "rate_ratio_luyben_inlet_over_oracle_inlet": rr, "rate_ratio_vs_600C": rr600}
say("4. same composition: rate at Luyben's inlet (621.1 C, 3592 kPa) / rate at the oracle's mixed inlet (%.1f C, 2500 kPa) = %.2f x %.2f = %.2f (against 600 C unmixed: %.2f)" % (
    Tm - K0, m.kT(T_L) / m.kT(Tm), (P_L / PIN) ** 1.5, rr, rr600))
# A in concentration units, and the temperature at which Luyben's A equals 3.5e10 (l/mol)^0.5/s / (RT)^1.5
A_lb = 3.686e6
conv = (0.45359237 / (0.3048 ** 3 * 60.0)) / 6.894757293168361 ** 1.5      # lbmol/(ft3 min psia^1.5) -> kmol/(m3 s kPa^1.5)
Tm_ = ((3.5e10 / (A_lb * conv)) ** (1.0 / 1.5)) / m.R
OUT["conditions"]["T_at_which_3.5e10_matches_K"] = Tm_
OUT["conditions"]["A_conc_units_at_900K"] = A_lb * conv * (m.R * 900.0) ** 1.5
say("   Luyben's A in concentration units: %.4g (m3/kmol)^0.5/s at 900 K; it equals 3.5e10 at T = %.1f K (%.0f F); 25,616 K x 1.98720 cal/(mol K) = %.0f cal/mol; 90,800 Btu/lbmol = %.0f cal(IT)/mol" % (
    OUT["conditions"]["A_conc_units_at_900K"], Tm_, (Tm_ - K0) * 1.8 + 32.0, 25616.0 * 1.98720425864083, 90800.0 * 2.326 / 4.1868))

json.dump(OUT, open(os.path.join(HERE, "verify_extra2.json"), "w", encoding="utf-8"), indent=1)
say("written verify_extra2.json")
