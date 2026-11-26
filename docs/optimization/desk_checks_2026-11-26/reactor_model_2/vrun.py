"""vrun.py - the verifier's recomputation of the p-reactor lens with vmodel.py (own code, own numerics).
Writes verify_results.json next to this file and prints a comparison with the first investigator's results.json
(read only to compare numbers; nothing of it enters the calculation)."""
import json
import math
import os
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import vmodel as m  # noqa: E402

K0 = 273.15
t_start = time.time()
OUT = {}
FIRST = json.load(open(os.path.join(os.path.dirname(HERE), "p-reactor", "results.json"), encoding="utf-8"))
CMP = []   # (label, mine, first, abs diff)


def cmp_(label, mine, first, unit=""):
    CMP.append({"what": label, "mine": mine, "first": first, "diff": mine - first, "unit": unit})


def say(*a):
    print(*a)
    sys.stdout.flush()


th = m.svna()

# ------------------------------------------------------------------------------------------------ inputs
PSI = 6.894757293168361
F1 = 5000.0 * 0.45359237                                   # kmol/h
X1 = {"h2": 0.4169, "ch4": 0.4922, "bz": 0.0080, "tol": 0.0829}
FEED1 = {s: F1 * X1[s] for s in m.SP}
T1 = (1150.0 - 32.0) / 1.8 + K0
P1 = 521.0 * PSI
V1 = math.pi / 4.0 * (9.53 * 0.3048) ** 2 * (57.0 * 0.3048)
DP1 = 17.0 * PSI
SWEEP = [0.5, 0.75, 1.0, 1.25, 1.5, 1.75, 2.0]
# HYSYS, typed by me from results/probe10_20261112_182030.jsonl, record 'T3.verdict' (sweep_X1_pct, sweep_T_out_C)
HX1 = [34.842019088878196, 53.66546335037742, 70.56305469568278, 83.17709209505229, 91.05213575812253, 95.39613713875723, 97.64656399116916]
HT1 = [642.2143742214939, 653.6005317514503, 663.8110752262304, 671.426800432907, 676.1787117837545, 678.7991206175553, 680.1566033781029]

# oracle, typed by me from results/probe11_cs4_oracle.json (snapshot.streams, snapshot.reactor)
HOT = {"tol": 144.19084781982937, "h2": 735.063641451957, "ch4": 318.5292108902805, "bz": 7.682795976800263}
QUE = {"tol": 0.04499969243781018, "h2": 25.211005700913773, "ch4": 17.04051711113067, "bz": 0.3914525780890304}
THOT, TQ = 600.0 + K0, 44.99698546493357 + K0
VOR, PIN, DP = 198.85227732851965, 2500.0, 100.0
HX2, HT2 = 75.00000164303807, 653.8899972114144
TOLFED = HOT["tol"] + QUE["tol"]
VVES, VBED = 59.0, 41.5

# ------------------------------------------------------------------------------------------------ 0. constants / numerics
say("=" * 100)
say("0. constants and numerics")
c0 = {"A_SI": m.A_SI, "E_SI": m.E_SI, "E_over_R": m.E_SI / m.R, "dHr298": m.dHr(th, 298.15), "dHr873": m.dHr(th, 873.15),
      "cp298_over_R": {s: th.cp(s, 298.15) / m.R for s in m.SP}}
say("   A = %.6f, E = %.4f, E/R = %.3f K; dHr(298.15) = %.1f, dHr(873.15) = %.1f J/mol" % (m.A_SI, m.E_SI, m.E_SI / m.R, c0["dHr298"], c0["dHr873"]))
say("   Cp(298.15)/R from the polynomials: " + ", ".join("%s %.4f" % kv for kv in c0["cp298_over_R"].items()))
# the analytic enthalpy integral against a numerical quadrature of Cp
xs, ws = m.gl(24)
worst = 0.0
for s in m.SP:
    for T in (318.15, 600.0, 861.6, 927.0, 1000.0):
        mid, half = 0.5 * (m.T0 + T), 0.5 * (T - m.T0)
        num = half * sum(w * th.cp(s, mid + half * x) for x, w in zip(xs, ws))
        worst = max(worst, abs(num - (th.h(s, T) - th.hf[s])) / abs(num))
c0["analytic_enthalpy_integral_vs_quadrature_max_rel"] = worst
say("   analytic enthalpy integral against 24-point quadrature of Cp: max relative difference %.1e" % worst)
# quadrature (Q) against Bulirsch-Stoer (B) at the two base points
rq = m.vessel(th, FEED1, T1, None, None, V1, P1, DP1, method="Q")
rb = m.vessel(th, FEED1, T1, None, None, V1, P1, DP1, method="B")
_, _, ns, nf = m.section_B(th, FEED1, T1, 0.0, V1, lambda v: P1 - DP1 * v / V1)
oq = m.vessel(th, HOT, THOT, QUE, TQ, VOR, PIN, DP, method="Q")
ob = m.vessel(th, HOT, THOT, QUE, TQ, VOR, PIN, DP, method="B")
c0["Q_vs_B"] = {"set1_X_Q": 100 * rq["X"], "set1_X_B": 100 * rb["X"], "set1_T_Q": rq["T_out"] - K0, "set1_T_B": rb["T_out"] - K0, "BS_steps": ns, "BS_rate_evaluations": nf,
                "oracle_X_Q": 100 * oq["X"], "oracle_X_B": 100 * ob["X"], "oracle_T_Q": oq["T_out"] - K0, "oracle_T_B": ob["T_out"] - K0}
say("   set 1 base: quadrature X %.10f %% T %.8f C | Bulirsch-Stoer X %.10f %% T %.8f C (%d steps, %d rate evaluations)" % (100 * rq["X"], rq["T_out"] - K0, 100 * rb["X"], rb["T_out"] - K0, ns, nf))
say("   oracle    : quadrature X %.10f %% T %.8f C | Bulirsch-Stoer X %.10f %% T %.8f C" % (100 * oq["X"], oq["T_out"] - K0, 100 * ob["X"], ob["T_out"] - K0))
cmp_("set1 base X plug flow %", 100 * rq["X"], FIRST["validation_set1"]["numerics"]["rk4_steps"]["8000"]["X_pct"])
# isothermal closed form (my own derivation check): flat thermo -> isothermal
flat = m.Mixed({s: (lambda T: 30.0) for s in m.SP}, {s: (lambda T: 30.0 * (T - m.T0)) for s in m.SP}, "flat")
ri = m.vessel(flat, HOT, 900.0, None, None, 150.0, 3000.0, 0.0, method="Q")
rib = m.vessel(flat, HOT, 900.0, None, None, 150.0, 3000.0, 0.0, method="B")
# closed form: dX/dV = kk (1-X) sqrt(theta - X);  with s = sqrt(theta - X), c = sqrt(theta - 1):  kk V = (1/c) [ln((s+c)/(s-c))]_{s0}^{s}
ftot = m.total(HOT)
theta = HOT["h2"] / HOT["tol"]
kk = 3600.0 * m.kT(900.0) * 3000.0 ** 1.5 * math.sqrt(HOT["tol"]) / ftot ** 1.5
cc = math.sqrt(theta - 1.0)
Fprim = lambda X: math.log((math.sqrt(theta - X) + cc) / (math.sqrt(theta - X) - cc)) / cc
x_exact = m.brent(lambda X: Fprim(X) - Fprim(0.0) - kk * 150.0, 0.0, 1.0 - 1e-13, tol=1e-15)
c0["isothermal"] = {"X_Q": ri["X"], "X_B": rib["X"], "X_closed_form": x_exact}
say("   isothermal isobaric case (900 K, 3000 kPa, 150 m3, hot feed): Q %.12f, B %.12f, closed form %.12f" % (ri["X"], rib["X"], x_exact))
cmp_("isothermal closed-form X", x_exact, FIRST["extra_checks"]["isothermal_closed_form"]["X_closed_form"])
# balances at the oracle point
Hin = m.Hflow(th, HOT, THOT) + m.Hflow(th, QUE, TQ)
Hout = m.Hflow(th, oq["F_out"], oq["T_out"])
atoms = lambda F: (7 * F["tol"] + 6 * F["bz"] + F["ch4"], 8 * F["tol"] + 6 * F["bz"] + 4 * F["ch4"] + 2 * F["h2"])
tin = {s: HOT[s] + QUE[s] for s in m.SP}
c0["balances_oracle"] = {"enthalpy_rel": (Hout - Hin) / abs(Hin), "C_rel": atoms(oq["F_out"])[0] / atoms(tin)[0] - 1, "H_rel": atoms(oq["F_out"])[1] / atoms(tin)[1] - 1}
say("   oracle balances: enthalpy %.1e, C %.1e, H %.1e (relative)" % (c0["balances_oracle"]["enthalpy_rel"], c0["balances_oracle"]["C_rel"], c0["balances_oracle"]["H_rel"]))
OUT["0_constants_numerics"] = c0

# ------------------------------------------------------------------------------------------------ 1. validation set 1
say("=" * 100)
say("1. validation set 1 (probe 10): F %.2f kmol/h, T %.2f C, P %.1f kPa, V %.2f m3, dP %.2f kPa" % (F1, T1 - K0, P1, V1, DP1))
set1 = []
H1 = m.Hflow(th, FEED1, T1)
for i, f in enumerate(SWEEP):
    v = f * V1
    q = m.vessel(th, FEED1, T1, None, None, v, P1, DP1, method="Q")
    b = m.vessel(th, FEED1, T1, None, None, v, P1, DP1, method="B")
    s = m.vessel(th, FEED1, T1, None, None, v, P1, DP1, method="S", n=20)
    teb = m.T_of_H(th, m.react(FEED1, HX1[i] / 100.0 * FEED1["tol"]), H1, T1) - K0
    row = {"f": f, "hysys_X": HX1[i], "hysys_T": HT1[i], "pf_X": 100 * q["X"], "pf_T": q["T_out"] - K0, "pf_dX": 100 * q["X"] - HX1[i], "pf_dT": q["T_out"] - K0 - HT1[i],
           "pf_X_BS": 100 * b["X"], "s20_X": 100 * s["X"], "s20_T": s["T_out"] - K0, "s20_dX": 100 * s["X"] - HX1[i], "s20_dT": s["T_out"] - K0 - HT1[i], "eb_only_dT": teb - HT1[i]}
    set1.append(row)
    fp = FIRST["validation_set1"]["points"][i]
    cmp_("set1 %.2f pf X" % f, row["pf_X"], fp["model_X_pct"], "%")
    cmp_("set1 %.2f pf T" % f, row["pf_T"], fp["model_Tout_C"], "C")
    cmp_("set1 %.2f s20 X" % f, row["s20_X"], fp["seg20_X_pct"], "%")
    cmp_("set1 %.2f s20 T" % f, row["s20_T"], fp["seg20_Tout_C"], "C")
    cmp_("set1 %.2f EB-only T" % f, teb, fp["Tout_at_hysys_X_C"], "C")
    say("   %.2f | HYSYS %.3f %% %.3f C | plug flow %.3f (%+.3f) %.3f (%+.3f) [BS %.6f] | 20 seg %.3f (%+.3f) %.3f (%+.3f) | EB only %+.3f K" % (
        f, HX1[i], HT1[i], row["pf_X"], row["pf_dX"], row["pf_T"], row["pf_dT"], row["pf_X_BS"], row["s20_X"], row["s20_dX"], row["s20_T"], row["s20_dT"], row["eb_only_dT"]))
OUT["1_set1"] = set1

# ------------------------------------------------------------------------------------------------ fingerprint of the HYSYS scheme
say("   --- numerical scheme of the HYSYS PFR (model minus HYSYS, points, 7 volumes)")
fpn = {}


def sweep_S(n, rwhere="outlet", pwhere="outlet", Tfun_of=None):
    d = []
    for i, f in enumerate(SWEEP):
        v = f * V1
        Pf = lambda vv, v=v: P1 - DP1 * vv / v
        Tf = Tfun_of(i) if Tfun_of else None
        Fo, To = m.section_S(th, FEED1, T1, 0.0, v, Pf, n, m.A_SI, m.E_SI, pwhere, rwhere, Tf)
        d.append(100 * (1 - Fo["tol"] / FEED1["tol"]) - HX1[i])
    return d


for (n, rw, pw) in ((10, "outlet", "outlet"), (19, "outlet", "outlet"), (20, "outlet", "outlet"), (21, "outlet", "outlet"), (40, "outlet", "outlet"),
                    (20, "outlet", "inlet"), (20, "outlet", "mid"), (19, "outlet", "mid"), (21, "outlet", "mid"), (19, "outlet", "inlet"), (21, "outlet", "inlet"),
                    (20, "inlet", "inlet"), (20, "mean", "outlet")):
    d = sweep_S(n, rw, pw)
    fpn["own_EB rate@%s P@%s N=%d" % (rw, pw, n)] = {"dX": d, "max": max(abs(x) for x in d)}
    say("       own energy balance, rate at %-6s, P at %-6s, N=%2d: %s | max %.3f" % (rw, pw, n, " ".join("%+.3f" % x for x in d), max(abs(x) for x in d)))
# diagnostic: HYSYS's own T-X slope (removes thermodynamics)
slope_T = lambda i: (lambda xi, i=i: T1 + (HT1[i] + K0 - T1) / (HX1[i] / 100.0) * xi / FEED1["tol"])
for (n, pw) in ((18, "outlet"), (19, "outlet"), (20, "outlet"), (21, "outlet"), (22, "outlet"), (19, "mid"), (20, "mid"), (21, "mid"), (19, "inlet"), (20, "inlet"), (21, "inlet")):
    d = sweep_S(n, "outlet", pw, slope_T)
    fpn["hysys_slope rate@outlet P@%s N=%d" % (pw, n)] = {"dX": d, "max": max(abs(x) for x in d)}
    say("       HYSYS T-X slope,     rate at outlet, P at %-6s, N=%2d: %s | max %.3f" % (pw, n, " ".join("%+.3f" % x for x in d), max(abs(x) for x in d)))
# plug flow with HYSYS's slope: 1 ODE by Bulirsch-Stoer
d = []
for i, f in enumerate(SWEEP):
    v = f * V1
    Tf = slope_T(i)
    y, _, _ = m.bulirsch_stoer(lambda vv, y: [m.rate(m.react(FEED1, y[0]), Tf(y[0]), P1 - DP1 * vv / v)], 0.0, [0.0], v)
    d.append(100 * y[0] / FEED1["tol"] - HX1[i])
fpn["hysys_slope plug flow"] = {"dX": d, "max": max(abs(x) for x in d)}
say("       HYSYS T-X slope, plug flow (Bulirsch-Stoer)            : %s | max %.3f" % (" ".join("%+.3f" % x for x in d), max(abs(x) for x in d)))
ff = FIRST["validation_set1"]["hysys_scheme_fingerprint"]
cmp_("fingerprint own EB N=20 max", fpn["own_EB rate@outlet P@outlet N=20"]["max"], ff["with_model_energy_balance"]["outlet_20"]["max_abs"], "pt")
cmp_("fingerprint own EB explicit N=20 max", fpn["own_EB rate@inlet P@inlet N=20"]["max"], ff["with_model_energy_balance"]["inlet_20"]["max_abs"], "pt")
cmp_("fingerprint own EB trapezoid N=20 max", fpn["own_EB rate@mean P@outlet N=20"]["max"], ff["with_model_energy_balance"]["mean_20"]["max_abs"], "pt")
for n in (19, 20, 21):
    cmp_("fingerprint HYSYS slope N=%d max" % n, fpn["hysys_slope rate@outlet P@outlet N=%d" % n]["max"], ff["with_hysys_T_slope_diagnostic"]["outlet_%d" % n]["max_abs"], "pt")
cmp_("fingerprint HYSYS slope plug flow max", fpn["hysys_slope plug flow"]["max"], ff["with_hysys_T_slope_diagnostic"]["plug_flow_rk4"]["max_abs"], "pt")
OUT["1b_scheme_fingerprint"] = fpn

# ------------------------------------------------------------------------------------------------ 2. validation set 2
say("=" * 100)
say("2. validation set 2 (oracle): V %.3f m3, HYSYS X %.3f %%, T %.2f C" % (VOR, HX2, HT2))
Fm, Tm = m.mix(th, [(HOT, THOT), (QUE, TQ)])
s2 = {"T_mix_C": Tm - K0}
q = m.vessel(th, HOT, THOT, QUE, TQ, VOR, PIN, DP, method="Q")
s = m.vessel(th, HOT, THOT, QUE, TQ, VOR, PIN, DP, method="S", n=20)
teb = m.T_of_H(th, m.react(Fm, HX2 / 100.0 * TOLFED), m.Hflow(th, Fm, Tm), Tm) - K0
v75 = m.V_for_X(th, HOT, THOT, QUE, TQ, PIN, DP, 0.75, method="Q", lo=50.0, hi=600.0)
v75b = m.V_for_X(th, HOT, THOT, QUE, TQ, PIN, DP, 0.75, method="B", lo=50.0, hi=600.0)
v75s = m.V_for_X(th, HOT, THOT, QUE, TQ, PIN, DP, 0.75, method="S", n=20, lo=50.0, hi=600.0)
s2.update(pf_X=100 * q["X"], pf_T=q["T_out"] - K0, pf_dX=100 * q["X"] - HX2, pf_dT=q["T_out"] - K0 - HT2, s20_X=100 * s["X"], s20_T=s["T_out"] - K0, s20_dX=100 * s["X"] - HX2,
          s20_dT=s["T_out"] - K0 - HT2, eb_only_dT=teb - HT2, V75_pf=v75, V75_pf_BS=v75b, V75_s20=v75s, tol_out_pf=q["F_out"]["tol"])
fv = FIRST["validation_set2"]["variants"]["svna | ideal gas"]
cmp_("oracle T_mix", s2["T_mix_C"], fv["T_mixed_inlet_C"], "C")
cmp_("oracle pf X", s2["pf_X"], fv["plug_flow"]["X_pct"], "%")
cmp_("oracle pf T", s2["pf_T"], fv["plug_flow"]["Tout_C"], "C")
cmp_("oracle s20 X", s2["s20_X"], fv["seg20"]["X_pct"], "%")
cmp_("oracle s20 T", s2["s20_T"], fv["seg20"]["Tout_C"], "C")
cmp_("oracle EB-only dT", s2["eb_only_dT"], fv["energy_balance_dT_K"], "K")
cmp_("oracle V75 pf", v75, fv["plug_flow"]["V75_m3"], "m3")
cmp_("oracle V75 s20", v75s, fv["seg20"]["V75_m3"], "m3")
say("   T_mix %.3f C | plug flow X %.3f (%+.3f) T %.3f (%+.3f) | 20 seg X %.3f (%+.3f) T %.3f (%+.3f) | EB only %+.3f K | V75 %.2f (BS %.2f) / 20 seg %.2f m3" % (
    s2["T_mix_C"], s2["pf_X"], s2["pf_dX"], s2["pf_T"], s2["pf_dT"], s2["s20_X"], s2["s20_dX"], s2["s20_T"], s2["s20_dT"], s2["eb_only_dT"], v75, v75b, v75s))
# segment count at the oracle, and pressure placement
seg = {}
for n in (10, 20, 40, 80, 160, 320):
    r = m.vessel(th, HOT, THOT, QUE, TQ, VOR, PIN, DP, method="S", n=n)
    seg[str(n)] = 100 * r["X"] - s2["pf_X"]
s2["segments_minus_pf_points"] = seg
for pw in ("inlet", "mid"):
    r = m.vessel(th, HOT, THOT, QUE, TQ, VOR, PIN, DP, method="S", n=20, pwhere=pw)
    s2["s20_X_P_at_" + pw] = 100 * r["X"]
say("   implicit segments minus plug flow: " + "; ".join("N=%s %+.3f" % kv for kv in seg.items()) + " | 20 seg with P at inlet %.3f, mid %.3f (outlet %.3f)" % (s2["s20_X_P_at_inlet"], s2["s20_X_P_at_mid"], s2["s20_X"]))
for x in FIRST["extra_checks"]["segments_at_oracle"]["scan"]:
    if str(x["segments"]) in seg:
        cmp_("oracle seg N=%d minus pf" % x["segments"], seg[str(x["segments"])], x["X_minus_plug_flow_points"], "pt")
# supplementary open-loop sweep (feeds rebuilt as the first investigator describes, from the probe's specifications)
S8 = {"h2": 651.9, "ch4": 438.3, "bz": 9.55, "tol": 1.05}
REC = {k: 801.4 * v / sum(S8.values()) for k, v in S8.items()}
SQ = 42.6 / 801.4
QUE3 = {k: SQ * v for k, v in REC.items()}
HOT3 = {"tol": 108.7 + 34.6 + (1 - SQ) * REC["tol"], "h2": 286.0 + (1 - SQ) * REC["h2"], "ch4": 15.0 + (1 - SQ) * REC["ch4"], "bz": 1.1 + (1 - SQ) * REC["bz"]}
HSET3 = [(150.0, 52.34800574473926), (197.5611, 74.73942510128773), (198.1772, 75.00219181910115), (198.9711, 75.3357685416014), (205.4599, 78.00142569590344), (240.0, 89.10755486120062)]
set3 = []
for i, (v, hx) in enumerate(HSET3):
    q = m.vessel(th, HOT3, THOT, QUE3, 45.0 + K0, v, PIN, DP, method="Q")
    s = m.vessel(th, HOT3, THOT, QUE3, 45.0 + K0, v, PIN, DP, method="S", n=20)
    set3.append({"V": v, "hysys_X": hx, "pf_dX": 100 * q["X"] - hx, "s20_dX": 100 * s["X"] - hx})
    fp3 = FIRST["validation_set3_supplementary"]["points"][i]
    cmp_("set3 V=%.1f pf dX" % v, 100 * q["X"] - hx, fp3["dX_points"], "pt")
    cmp_("set3 V=%.1f s20 dX" % v, 100 * s["X"] - hx, fp3["seg20_dX_points"], "pt")
say("   open-loop sweep (rebuilt feeds; hot toluene %.2f, H2 %.2f, CH4 %.2f, benzene %.2f): " % (HOT3["tol"], HOT3["h2"], HOT3["ch4"], HOT3["bz"]) + "; ".join("V %.1f: pf %+.3f, 20 seg %+.3f" % (x["V"], x["pf_dX"], x["s20_dX"]) for x in set3))
s2["set3"] = set3
OUT["2_set2"] = s2

# ------------------------------------------------------------------------------------------------ Q1
say("=" * 100)
q1 = {"T_mix_C": Tm - K0, "cooling_K": THOT - Tm, "k_ratio": math.exp(-m.E_SI / m.R * (1 / THOT - 1 / Tm)), "V75_pf": v75, "V75_s20": v75s}
r75 = m.vessel(th, HOT, THOT, QUE, TQ, v75, PIN, DP, method="Q")
q1["T_out_at_V75_C"] = r75["T_out"] - K0
# hand check of the mixing balance (two separate enthalpy differences)
q1["quench_heat_uptake_MJ_h"] = (m.Hflow(th, QUE, Tm) - m.Hflow(th, QUE, TQ)) / 1e3
q1["hot_heat_release_MJ_h"] = (m.Hflow(th, HOT, THOT) - m.Hflow(th, HOT, Tm)) / 1e3
say("Q1. T_mix %.3f C (cooling %.3f K, k ratio %.4f); V75 %.2f m3 plug flow, %.2f m3 as 20 segments; outlet at V75 %.2f C; quench takes up %.1f MJ/h, hot feed gives up %.1f MJ/h" % (
    q1["T_mix_C"], q1["cooling_K"], q1["k_ratio"], v75, v75s, q1["T_out_at_V75_C"], q1["quench_heat_uptake_MJ_h"], q1["hot_heat_release_MJ_h"]))
cmp_("Q1 cooling K", q1["cooling_K"], FIRST["Q1"]["cooling_by_quench_K"], "K")
cmp_("Q1 k ratio", q1["k_ratio"], FIRST["Q1"]["rate_constant_ratio_600C_over_mixed"])
cmp_("Q1 Tout at V75", q1["T_out_at_V75_C"], FIRST["Q1"]["at_V75"]["Tout_C"], "C")
OUT["Q1"] = q1

# ------------------------------------------------------------------------------------------------ Q2
say("=" * 100)
say("Q2. staged quench (75 % of all toluene fed)")
q2 = {"cases": []}
for i, fq in enumerate((0.0, 0.25, 0.5, 0.75, 1.0)):
    v = m.V_for_X(th, HOT, THOT, QUE, TQ, PIN, DP, 0.75, fq=fq, method="Q", lo=20.0, hi=600.0)
    vb = m.V_for_X(th, HOT, THOT, QUE, TQ, PIN, DP, 0.75, fq=fq, method="B", lo=20.0, hi=600.0)
    vs = m.V_for_X(th, HOT, THOT, QUE, TQ, PIN, DP, 0.75, fq=fq, method="S", n=20, lo=20.0, hi=600.0)
    r = m.vessel(th, HOT, THOT, QUE, TQ, v, PIN, DP, fq=fq, method="Q")
    rf = m.vessel(th, HOT, THOT, QUE, TQ, VOR, PIN, DP, fq=fq, method="Q")
    rfs = m.vessel(th, HOT, THOT, QUE, TQ, VOR, PIN, DP, fq=fq, method="S", n=20)
    row = {"fq": fq, "V75_pf": v, "V75_pf_BS": vb, "V75_s20": vs, "T_before_C": (r["T_before"] - K0) if "T_before" in r else None,
           "T_after_C": (r["T_after"] - K0) if "T_after" in r else (r["T_mix"] - K0), "T_peak_C": r["T_peak"] - K0, "T_out_C": r["T_out"] - K0,
           "fixedV_X": 100 * rf["X"], "fixedV_peak_C": rf["T_peak"] - K0, "fixedV_out_C": rf["T_out"] - K0, "fixedV_s20_X": 100 * rfs["X"]}
    q2["cases"].append(row)
    fc = FIRST["Q2"]["cases"][i]
    ff2 = FIRST["Q2"]["fixed_volume_198.85_m3"][i]
    cmp_("Q2 fq=%.2f V75 pf" % fq, v, fc["V75_m3"], "m3")
    cmp_("Q2 fq=%.2f V75 s20" % fq, vs, fc["V75_seg20_per_section_m3"], "m3")
    if row["T_before_C"] is not None:
        cmp_("Q2 fq=%.2f T before" % fq, row["T_before_C"], fc["T_before_quench_C"], "C")
    cmp_("Q2 fq=%.2f T after" % fq, row["T_after_C"], fc["T_after_quench_C"], "C")
    cmp_("Q2 fq=%.2f T peak" % fq, row["T_peak_C"], fc["T_peak_C"], "C")
    cmp_("Q2 fq=%.2f T out" % fq, row["T_out_C"], fc["T_out_C"], "C")
    cmp_("Q2 fq=%.2f fixed-V X" % fq, row["fixedV_X"], ff2["X_pct"], "%")
    cmp_("Q2 fq=%.2f fixed-V X s20" % fq, row["fixedV_s20_X"], ff2["seg20_per_section_X_pct"], "%")
    cmp_("Q2 fq=%.2f fixed-V peak" % fq, row["fixedV_peak_C"], ff2["T_peak_C"], "C")
    cmp_("Q2 fq=%.2f fixed-V out" % fq, row["fixedV_out_C"], ff2["T_out_C"], "C")
    say("   fq %.2f: V75 %.2f (BS %.2f; 20 seg/section %.2f) | T before %s after %.2f peak %.2f out %.2f | at 198.85 m3: X %.2f %% (20 seg %.2f), peak %.2f, out %.2f" % (
        fq, v, vb, vs, ("%.2f" % row["T_before_C"]) if row["T_before_C"] is not None else "  -   ", row["T_after_C"], row["T_peak_C"], row["T_out_C"], row["fixedV_X"], row["fixedV_s20_X"], row["fixedV_peak_C"], row["fixedV_out_C"]))
vin, vaf = q2["cases"][0]["V75_pf"], q2["cases"][-1]["V75_pf"]
q2["gap"] = {"max_factor": vin / vaf, "max_reduction_m3": vin - vaf, "max_reduction_pct": 100 * (1 - vaf / vin), "share_gap_vessel_pct": 100 * (vin - vaf) / (vin - VVES), "share_gap_bed_pct": 100 * (vin - vaf) / (vin - VBED),
             "hysys_scaled_m3": VOR * vaf / vin, "left_vessel": VOR * vaf / vin / VVES, "left_bed": VOR * vaf / vin / VBED, "needed_vessel": VOR / VVES, "needed_bed": VOR / VBED,
             "log_share_vessel_pct": 100 * math.log(vin / vaf) / math.log(VOR / VVES), "log_share_bed_pct": 100 * math.log(vin / vaf) / math.log(VOR / VBED),
             "mid_vessel_on_hysys_basis_m3": VOR * q2["cases"][2]["V75_pf"] / vin}
g, fg = q2["gap"], FIRST["Q2"]["gap"]
cmp_("Q2 max factor", g["max_factor"], fg["max_factor"])
cmp_("Q2 share gap vessel %", g["share_gap_vessel_pct"], fg["share_of_gap_to_vessel_59_m3_pct_model"], "%")
cmp_("Q2 share gap bed %", g["share_gap_bed_pct"], fg["share_of_gap_to_bed_41.5_m3_pct_model"], "%")
cmp_("Q2 HYSYS scaled m3", g["hysys_scaled_m3"], fg["hysys_volume_scaled_by_model_ratio_m3"], "m3")
cmp_("Q2 left vessel", g["left_vessel"], fg["factor_left_after_best_quench_vessel"])
cmp_("Q2 left bed", g["left_bed"], fg["factor_left_after_best_quench_bed"])
cmp_("Q2 log share vessel", g["log_share_vessel_pct"], fg["share_of_log_factor_vessel_pct"], "%")
cmp_("Q2 log share bed", g["log_share_bed_pct"], fg["share_of_log_factor_bed_pct"], "%")
say("   max factor %.4f (%.1f m3, %.1f %%); share of the gap in m3: vessel %.1f %%, bed %.1f %%; on HYSYS's 198.85: best %.1f m3, left x%.2f (vessel) x%.2f (bed); log shares %.1f %% / %.1f %%; mid-vessel on HYSYS basis %.1f m3" % (
    g["max_factor"], g["max_reduction_m3"], g["max_reduction_pct"], g["share_gap_vessel_pct"], g["share_gap_bed_pct"], g["hysys_scaled_m3"], g["left_vessel"], g["left_bed"], g["log_share_vessel_pct"], g["log_share_bed_pct"], g["mid_vessel_on_hysys_basis_m3"]))
# scan of the position, monotonicity, and the two crossing positions
scan = []
for i in range(0, 21):
    fq = i / 20.0
    v = m.V_for_X(th, HOT, THOT, QUE, TQ, PIN, DP, 0.75, fq=fq, method="Q", lo=20.0, hi=600.0)
    scan.append((fq, v))
q2["scan"] = scan
q2["monotone_for_fq_gt_0"] = all(scan[i + 1][1] < scan[i][1] for i in range(1, 20))
q2["monotone_from_0"] = all(scan[i + 1][1] < scan[i][1] for i in range(0, 20))


def excess(fq, ref):
    v = m.V_for_X(th, HOT, THOT, QUE, TQ, PIN, DP, 0.75, fq=fq, method="Q", lo=20.0, hi=600.0)
    r = m.vessel(th, HOT, THOT, QUE, TQ, v, PIN, DP, fq=fq, method="Q")
    return r["T_before"] - (r["T_out"] if ref is None else ref)


q2["fq_peak_upstream"] = m.brent(lambda x: excess(x, None), 0.5, 0.99, tol=1e-9)
q2["fq_T_before_660C"] = m.brent(lambda x: excess(x, 660.0 + K0), 0.5, 0.999, tol=1e-9)
cmp_("Q2 fq above which peak upstream", q2["fq_peak_upstream"], FIRST["Q2"]["quench_position_above_which_the_peak_is_upstream_of_the_outlet"])
cmp_("fq at which T before quench = 660 C", q2["fq_T_before_660C"], FIRST["extra_checks"]["quench_position_at_which_T_before_quench_is_660C"])
say("   scan: V75 falls with a later quench for fq 0.05..1: %s, from fq 0: %s (V75 at 0.05: %.2f); peak upstream of the outlet for fq > %.4f; T before quench = 660 C at fq %.4f" % (
    q2["monotone_for_fq_gt_0"], q2["monotone_from_0"], scan[1][1], q2["fq_peak_upstream"], q2["fq_T_before_660C"]))
OUT["Q2"] = q2

# ------------------------------------------------------------------------------------------------ Q3
say("=" * 100)
say("Q3. Turton's volumes; multiplier on A")
q3 = {"X": [], "mult": []}
k = 0
for v in (VVES, VBED):
    for fq in (0.0, 0.5, 1.0):
        r = m.vessel(th, HOT, THOT, QUE, TQ, v, PIN, DP, fq=fq, method="Q")
        q3["X"].append({"V": v, "fq": fq, "X": 100 * r["X"], "T_out_C": r["T_out"] - K0})
        fx = FIRST["Q3"]["conversion_at_turton_volumes"][k]
        cmp_("Q3 X at V=%.1f fq=%.1f" % (v, fq), 100 * r["X"], fx["X_pct"], "%")
        cmp_("Q3 Tout at V=%.1f fq=%.1f" % (v, fq), r["T_out"] - K0, fx["T_out_C"], "C")
        k += 1
        say("   V %.1f, fq %.1f: X %.3f %%, outlet %.2f C" % (v, fq, 100 * r["X"], r["T_out"] - K0))
k = 0
for v in (VBED, VVES):
    for fq in (0.0, 0.5, 1.0):
        mult = m.brent(lambda a: m.vessel(th, HOT, THOT, QUE, TQ, v, PIN, DP, fq=fq, method="Q", A=m.A_SI * a)["X"] - 0.75, 1.0, 50.0, tol=1e-12)
        v75c = [c["V75_pf"] for c in q2["cases"] if c["fq"] == fq][0]
        q3["mult"].append({"V": v, "fq": fq, "multiplier": mult, "V75_over_V": v75c / v, "hysys_basis": VOR * v75c / vin / v})
        fm = FIRST["Q3"]["A_multiplier_for_75pct"][k]
        cmp_("Q3 multiplier V=%.1f fq=%.1f" % (v, fq), mult, fm["multiplier"])
        cmp_("Q3 multiplier HYSYS basis V=%.1f fq=%.1f" % (v, fq), VOR * v75c / vin / v, fm["multiplier_on_hysys_basis"])
        k += 1
        say("   V %.1f, fq %.1f: A x %.4f (V75/V = %.4f; HYSYS basis %.3f)" % (v, fq, mult, v75c / v, VOR * v75c / vin / v))
OUT["Q3"] = q3

# ------------------------------------------------------------------------------------------------ Q4
say("=" * 100)
say("Q4. reactor-only maps (heater outlet T x inlet P, quench at the inlet, dP 100 kPa)")
TG = [560.0, 580.0, 600.0, 620.0, 640.0, 660.0, 680.0, 700.0]
PG = [1500.0, 2000.0, 2500.0, 3000.0, 3500.0]
q4 = {"maps": {}}
for v, key in ((VOR, "V_198.85_m3"), (VVES, "V_59.00_m3")):
    xs_, ts_ = [], []
    for tc in TG:
        rx, rt = [], []
        for p in PG:
            r = m.vessel(th, HOT, tc + K0, QUE, TQ, v, p, DP, method="Q")
            rx.append(100 * r["X"])
            rt.append(r["T_out"] - K0)
        xs_.append(rx)
        ts_.append(rt)
        say("   V %.2f, T %.0f: X %s | out %s" % (v, tc, " ".join("%7.3f" % x for x in rx), " ".join("%6.1f" % x for x in rt)))
    fxm = FIRST["Q4"]["maps"][key]["X_pct"]
    ftm = FIRST["Q4"]["maps"][key]["T_out_C"]
    dmax = max(abs(xs_[i][j] - fxm[i][j]) for i in range(len(TG)) for j in range(len(PG)))
    dtmax = max(abs(ts_[i][j] - ftm[i][j]) for i in range(len(TG)) for j in range(len(PG)))
    mono_t = all(xs_[i + 1][j] >= xs_[i][j] - 1e-9 for i in range(len(TG) - 1) for j in range(len(PG)))
    mono_p = all(xs_[i][j + 1] >= xs_[i][j] - 1e-9 for i in range(len(TG)) for j in range(len(PG) - 1))
    q4["maps"][key] = {"X": xs_, "T_out": ts_, "max_abs_diff_X_vs_first": dmax, "max_abs_diff_T_vs_first": dtmax, "nondecreasing_T": mono_t, "nondecreasing_P": mono_p}
    CMP.append({"what": "Q4 map %s max |dX| over 40 cells" % key, "mine": dmax, "first": 0.0, "diff": dmax, "unit": "pt"})
    CMP.append({"what": "Q4 map %s max |dTout| over 40 cells" % key, "mine": dtmax, "first": 0.0, "diff": dtmax, "unit": "K"})
    say("      non-decreasing in T: %s, in P: %s; max |X - first| %.2e points, max |Tout - first| %.2e K" % (mono_t, mono_p, dmax, dtmax))
v75map = [[m.V_for_X(th, HOT, tc + K0, QUE, TQ, p, DP, 0.75, method="Q", lo=0.05, hi=60000.0) for p in PG] for tc in TG]
q4["V75_map"] = v75map
fvm = FIRST["Q4"]["V75_m3"]
q4["V75_map_max_rel_diff_vs_first"] = max(abs(v75map[i][j] / fvm[i][j] - 1) for i in range(len(TG)) for j in range(len(PG)))
q4["V75_decreasing"] = all(v75map[i + 1][j] < v75map[i][j] for i in range(len(TG) - 1) for j in range(len(PG))) and all(v75map[i][j + 1] < v75map[i][j] for i in range(len(TG)) for j in range(len(PG) - 1))
q4["corner_ratio"] = v75map[0][0] / v75map[-1][-1]
q4["halving_per_20K_at_25bar"] = [v75map[i][2] / v75map[i + 1][2] for i in range(len(TG) - 1)]
cmp_("Q4 V75 corner 560C/15bar", v75map[0][0], fvm[0][0], "m3")
cmp_("Q4 V75 corner 700C/35bar", v75map[-1][-1], fvm[-1][-1], "m3")
for row, tc in zip(v75map, TG):
    say("   V75 at T %.0f: %s" % (tc, " ".join("%9.2f" % x for x in row)))
say("   V75 falls with T and P everywhere: %s; corner ratio %.1f; max relative difference from the first map %.1e; V75 ratio per +20 K at 25 bar: %s" % (
    q4["V75_decreasing"], q4["corner_ratio"], q4["V75_map_max_rel_diff_vs_first"], " ".join("%.2f" % x for x in q4["halving_per_20K_at_25bar"])))
# 595 / 605 C at fixed feed
xm = m.vessel(th, HOT, THOT - 5, QUE, TQ, VOR, PIN, DP, method="Q")["X"]
xp = m.vessel(th, HOT, THOT + 5, QUE, TQ, VOR, PIN, DP, method="Q")["X"]
q4["X_595_605_fixed_feed"] = [100 * xm, 100 * xp]
cmp_("Q4 X at 595 C fixed feed", 100 * xm, FIRST["Q4"]["heater_outlet_plus_minus_5K_at_oracle_volume"]["model_plug_flow_X_pct"][0], "%")
cmp_("Q4 X at 605 C fixed feed", 100 * xp, FIRST["Q4"]["heater_outlet_plus_minus_5K_at_oracle_volume"]["model_plug_flow_X_pct"][2], "%")


# temperature ceilings (energy balance only)
def tout75(tc, in_zone=True):
    if in_zone:
        F_, T_ = m.mix(th, [(HOT, tc + K0), (QUE, TQ)])
        return m.T_of_H(th, m.react(F_, 0.75 * TOLFED), m.Hflow(th, F_, T_), T_) - K0
    return m.T_of_H(th, m.react(HOT, 0.75 * TOLFED), m.Hflow(th, HOT, tc + K0), tc + K0) - K0


q4["ceiling_660"] = {"max_heater_in_zone": m.brent(lambda t: tout75(t) - 660.0, 560.0, 700.0, tol=1e-10), "max_heater_no_quench": m.brent(lambda t: tout75(t, False) - 660.0, 560.0, 700.0, tol=1e-10)}
q4["T700_heater_pf"] = m.brent(lambda t: m.vessel(th, HOT, t + K0, QUE, TQ, VOR, PIN, DP, method="Q")["T_out"] - K0 - 700.0, 600.0, 650.0, tol=1e-9)
q4["T700_heater_s20"] = m.brent(lambda t: m.vessel(th, HOT, t + K0, QUE, TQ, VOR, PIN, DP, method="S", n=20)["T_out"] - K0 - 700.0, 600.0, 650.0, tol=1e-9)
q4["X_at_T700"] = 100 * m.vessel(th, HOT, q4["T700_heater_pf"] + K0, QUE, TQ, VOR, PIN, DP, method="Q")["X"]
cmp_("Q4 660 C ceiling heater max (quench in zone)", q4["ceiling_660"]["max_heater_in_zone"], FIRST["Q4"]["temperature_ceiling_660C"]["max_heater_outlet_C_quench_in_zone"], "C")
cmp_("Q4 660 C ceiling heater max (no quench)", q4["ceiling_660"]["max_heater_no_quench"], FIRST["Q4"]["temperature_ceiling_660C"]["max_heater_outlet_C_no_quench_in_zone"], "C")
cmp_("Q4 heater outlet for 700 C effluent", q4["T700_heater_pf"], FIRST["Q4"]["effluent_700C_limit_at_oracle_volume"]["heater_outlet_C_plug_flow"], "C")
say("   595/605 C fixed feed: X %.2f / %.2f %%; 660 C ceiling at 75 %%: heater <= %.2f C (quench in zone), %.2f C (no quench); effluent 700 C at heater %.2f C (20 seg %.2f), X there %.2f %%" % (
    100 * xm, 100 * xp, q4["ceiling_660"]["max_heater_in_zone"], q4["ceiling_660"]["max_heater_no_quench"], q4["T700_heater_pf"], q4["T700_heater_s20"], q4["X_at_T700"]))
# closed-loop emulation as the first investigator defines it (toluene in the hot feed follows the conversion; other flows held)
xi_ss = HX2 / 100.0 * TOLFED
cl = {}
for tc, hx in ((595.0, 66.40780033326629), (605.0, 82.68544677171961)):
    for meth, kw in (("pf", {"method": "Q"}), ("s20", {"method": "S", "n": 20})):
        def gap(xg, tc=tc, kw=kw):
            hot = dict(HOT)
            hot["tol"] = xi_ss / xg - QUE["tol"]
            return xg - m.vessel(th, hot, tc + K0, QUE, TQ, VOR, PIN, DP, **kw)["X"]
        cl["%s_%.0f" % (meth, tc)] = 100 * m.brent(gap, 0.3, 0.999, tol=1e-11)
q4["closed_loop_emulation"] = cl
fcl = FIRST["extra_checks"]["closed_loop_temperature_response_indicative"]
cmp_("closed-loop emulation 595 pf", cl["pf_595"], fcl["plug_flow_595C"]["X_pct"], "%")
cmp_("closed-loop emulation 595 s20", cl["s20_595"], fcl["seg20_595C"]["X_pct"], "%")
cmp_("closed-loop emulation 605 pf", cl["pf_605"], fcl["plug_flow_605C"]["X_pct"], "%")
cmp_("closed-loop emulation 605 s20", cl["s20_605"], fcl["seg20_605C"]["X_pct"], "%")
say("   closed-loop emulation (toluene recycle follows conversion): 595 C pf %.2f, 20 seg %.2f (HYSYS 66.41); 605 C pf %.2f, 20 seg %.2f (HYSYS 82.69)" % (cl["pf_595"], cl["s20_595"], cl["pf_605"], cl["s20_605"]))
OUT["Q4"] = q4

# ------------------------------------------------------------------------------------------------ Q5
say("=" * 100)
q5 = {"base": v75}
EALT = 25616.0 * m.R
q5["E_alt"] = {"E": EALT, "pct": 100 * (EALT / m.E_SI - 1), "V75": m.V_for_X(th, HOT, THOT, QUE, TQ, PIN, DP, 0.75, method="Q", E=EALT, lo=50.0, hi=2000.0),
               "X_at_VOR": 100 * m.vessel(th, HOT, THOT, QUE, TQ, VOR, PIN, DP, method="Q", E=EALT)["X"]}
q5["E_alt"]["ratio"] = q5["E_alt"]["V75"] / v75
q5["E_alt"]["dT_heater_to_compensate"] = m.brent(lambda d: m.V_for_X(th, HOT, THOT + d, QUE, TQ, PIN, DP, 0.75, method="Q", E=EALT, lo=20.0, hi=3000.0) - v75, 0.0, 30.0, tol=1e-9)
for lab, a in (("A_x2", 2.0), ("A_x0.5", 0.5)):
    vv = m.V_for_X(th, HOT, THOT, QUE, TQ, PIN, DP, 0.75, method="Q", A=m.A_SI * a, lo=20.0, hi=2000.0)
    q5[lab] = {"V75": vv, "ratio": vv / v75, "X_at_VOR": 100 * m.vessel(th, HOT, THOT, QUE, TQ, VOR, PIN, DP, method="Q", A=m.A_SI * a)["X"]}
q5["heater_shift"] = {str(d): m.V_for_X(th, HOT, THOT + d, QUE, TQ, PIN, DP, 0.75, method="Q", lo=20.0, hi=2000.0) for d in (-10.0, -5.0, 5.0, 10.0)}
dh900 = -m.dHr(th, 900.0)
q5["dH_pm1pct"] = {}
for sg in (-1.0, 1.0):
    hf = dict(m.SVNA_HF)
    hf["tol"] += sg * 0.01 * dh900
    q5["dH_pm1pct"]["%+.0f%%" % sg] = m.V_for_X(m.svna(hf), HOT, THOT, QUE, TQ, PIN, DP, 0.75, method="Q", lo=50.0, hi=600.0)
f5 = FIRST["Q5"]
cmp_("Q5 E alt V75", q5["E_alt"]["V75"], f5["E_over_R_25616K"]["V75_m3"], "m3")
cmp_("Q5 E alt ratio", q5["E_alt"]["ratio"], f5["E_over_R_25616K"]["ratio"])
cmp_("Q5 E alt X at VOR", q5["E_alt"]["X_at_VOR"], f5["E_over_R_25616K"]["X_pct_at_198.85_m3"], "%")
cmp_("Q5 E alt heater shift", q5["E_alt"]["dT_heater_to_compensate"], f5["equivalent_temperature_shift_of_E_change_K"], "K")
cmp_("Q5 A x2 V75", q5["A_x2"]["V75"], f5["A_times_2"]["V75_m3"], "m3")
cmp_("Q5 A x0.5 V75", q5["A_x0.5"]["V75"], f5["A_times_0.5"]["V75_m3"], "m3")
cmp_("Q5 A x2 X at VOR", q5["A_x2"]["X_at_VOR"], f5["A_times_2"]["X_pct_at_198.85_m3"], "%")
cmp_("Q5 A x0.5 X at VOR", q5["A_x0.5"]["X_at_VOR"], f5["A_times_0.5"]["X_pct_at_198.85_m3"], "%")
for d in ("-10.0", "-5.0", "5.0", "10.0"):
    cmp_("Q5 heater %s K V75" % d, q5["heater_shift"][d], f5["heater_outlet_shift_K_to_V75_m3"][d], "m3")
cmp_("Q5 dH -1% V75", q5["dH_pm1pct"]["-1%"], f5["heat_of_reaction_plus_minus_1pct_V75_m3"]["-1%"], "m3")
cmp_("Q5 dH +1% V75", q5["dH_pm1pct"]["+1%"], f5["heat_of_reaction_plus_minus_1pct_V75_m3"]["+1%"], "m3")
say("Q5. base %.2f; E/R 25616 K (E %+.3f %%): %.2f m3 (x%.4f), X at 198.85 %.2f %%, heater +%.2f K compensates; A x2 %.2f (x%.4f, X %.2f); A x0.5 %.2f (x%.4f, X %.2f)" % (
    v75, q5["E_alt"]["pct"], q5["E_alt"]["V75"], q5["E_alt"]["ratio"], q5["E_alt"]["X_at_VOR"], q5["E_alt"]["dT_heater_to_compensate"], q5["A_x2"]["V75"], q5["A_x2"]["ratio"], q5["A_x2"]["X_at_VOR"],
    q5["A_x0.5"]["V75"], q5["A_x0.5"]["ratio"], q5["A_x0.5"]["X_at_VOR"]))
say("    heater -10/-5/+5/+10 K: " + " / ".join("%.1f" % q5["heater_shift"][d] for d in ("-10.0", "-5.0", "5.0", "10.0")) + "; dH -1/+1 %%: %.2f / %.2f" % (q5["dH_pm1pct"]["-1%"], q5["dH_pm1pct"]["+1%"]))
OUT["Q5"] = q5

# ------------------------------------------------------------------------------------------------ alternative thermal law (#11)
say("=" * 100)
# r = 5.67e9 exp(-228200/RT) c_T c_H2^0.5 [mol/(m3 s)] with c in mol/m3 (the first investigator's reading of the COMSOL page):
# c = y P / (R T) with P in Pa -> r [kmol/(m3 s)] = 1e-3 * 5.67e9 exp(..) (1e3/(R T))^1.5 * p_T p_H^0.5 with p in kPa
kalt = lambda T: 1e-3 * 5.67e9 * math.exp(-228.2e3 / (m.R * T)) * (1e3 / (m.R * T)) ** 1.5
alt = {"ratio": {str(T): m.kT(T) / kalt(T) for T in (861.63, 900.0, 927.04)}}
alt["X_at_VOR"] = 100 * m.vessel(th, HOT, THOT, QUE, TQ, VOR, PIN, DP, method="Q", kfun=kalt)["X"]
alt["V75_inlet"] = m.V_for_X(th, HOT, THOT, QUE, TQ, PIN, DP, 0.75, method="Q", kfun=kalt, lo=50.0, hi=5000.0)
alt["V75_no_quench"] = m.V_for_X(th, HOT, THOT, QUE, TQ, PIN, DP, 0.75, fq=1.0, method="Q", kfun=kalt, lo=50.0, hi=5000.0)
alt["X_at_59"] = 100 * m.vessel(th, HOT, THOT, QUE, TQ, VVES, PIN, DP, method="Q", kfun=kalt)["X"]
fa = FIRST["extra_checks"]["alternative_thermal_rate_law"]
cmp_("alt law ratio 861.63", alt["ratio"]["861.63"], fa["rate_ratio_luyben_over_alt"]["861.63 K"])
cmp_("alt law ratio 900", alt["ratio"]["900.0"], fa["rate_ratio_luyben_over_alt"]["900.00 K"])
cmp_("alt law ratio 927.04", alt["ratio"]["927.04"], fa["rate_ratio_luyben_over_alt"]["927.04 K"])
cmp_("alt law X at VOR", alt["X_at_VOR"], fa["X_pct_at_198.85_m3"], "%")
cmp_("alt law V75 inlet", alt["V75_inlet"], fa["V75_m3_quench_at_inlet"], "m3")
cmp_("alt law V75 no quench", alt["V75_no_quench"], fa["V75_m3_no_quench_in_zone"], "m3")
cmp_("alt law X at 59", alt["X_at_59"], fa["X_pct_at_59.0_m3"], "%")
# Zimmerman & York (1964) thermal law, constants as recalled by the verifier (3.5e10 (l/mol)^0.5/s, 50,900 cal/mol): what A in Luyben's units does it give?
RCAL = 1.98720425864083   # cal/(mol K)
zy = {}
for TK in (866.48, 894.26, 900.0, 922.04):
    kc = 3.5e10 * math.exp(-50900.0 / (RCAL * TK))                      # (l/mol)^0.5 / s == (m3/kmol)^0.5 / s
    kp = kc / (m.R * TK) ** 1.5                                         # kmol/(m3 s kPa^1.5)
    zy[str(TK)] = {"A_equiv_lbmol_ft3_min_psia1.5": 3.5e10 / (m.R * TK) ** 1.5 / (0.45359237 / (0.3048 ** 3 * 60.0)) * PSI ** 1.5, "luyben_over_ZY_rate": m.kT(TK) / kp}
alt["zimmerman_york_recalled"] = zy
alt["E_over_R_of_50900_cal"] = 50900.0 / RCAL
say("#11 alt law: Luyben/alt = %.3f / %.3f / %.3f at 861.63 / 900 / 927.04 K; X at 198.85 = %.2f %%; V75 %.1f (inlet quench), %.1f (no quench); X at 59 m3 = %.2f %%" % (
    alt["ratio"]["861.63"], alt["ratio"]["900.0"], alt["ratio"]["927.04"], alt["X_at_VOR"], alt["V75_inlet"], alt["V75_no_quench"], alt["X_at_59"]))
say("    Zimmerman-York (recalled constants 3.5e10 (l/mol)^0.5/s, 50,900 cal/mol; E/R = %.1f K): pre-exponential in Luyben's units at 866.5/894.3/900/922 K: %s; Luyben rate / ZY rate: %s" % (
    alt["E_over_R_of_50900_cal"], " ".join("%.4g" % zy[k]["A_equiv_lbmol_ft3_min_psia1.5"] for k in zy), " ".join("%.3f" % zy[k]["luyben_over_ZY_rate"] for k in zy)))
OUT["alt_law"] = alt

# ------------------------------------------------------------------------------------------------ diagnostic with HYSYS's heat of reaction
say("=" * 100)
hf = dict(m.SVNA_HF)
hf["tol"] += m.dHr(th, 298.15) - (-41952.0)
thh = m.svna(hf)
dg = {"dHr298": m.dHr(thh, 298.15), "set1_s20_dX": [], "set1_s20_dT": []}
for i, f in enumerate(SWEEP):
    s = m.vessel(thh, FEED1, T1, None, None, f * V1, P1, DP1, method="S", n=20)
    dg["set1_s20_dX"].append(100 * s["X"] - HX1[i])
    dg["set1_s20_dT"].append(s["T_out"] - K0 - HT1[i])
s = m.vessel(thh, HOT, THOT, QUE, TQ, VOR, PIN, DP, method="S", n=20)
dg["oracle_s20_dX"], dg["oracle_s20_dT"] = 100 * s["X"] - HX2, s["T_out"] - K0 - HT2
fd = FIRST["extra_checks"]["diagnostic_with_hysys_heat_of_reaction"]["variants"]["svna | ideal gas"]
for i, f in enumerate(SWEEP):
    cmp_("HYSYS-dH diagnostic set1 %.2f dX" % f, dg["set1_s20_dX"][i], fd["set1_seg20_dX_points"][i], "pt")
cmp_("HYSYS-dH diagnostic oracle dX", dg["oracle_s20_dX"], fd["set2_seg20_dX_points"], "pt")
cmp_("HYSYS-dH diagnostic oracle dT", dg["oracle_s20_dT"], fd["set2_seg20_dT_K"], "K")
say("diagnostic (HYSYS's -41,952 J/mol at 25 C imposed, 20 segments): set 1 dX %s; dT %s; oracle %+.3f points, %+.3f K" % (
    " ".join("%+.3f" % x for x in dg["set1_s20_dX"]), " ".join("%+.3f" % x for x in dg["set1_s20_dT"]), dg["oracle_s20_dX"], dg["oracle_s20_dT"]))
OUT["hysys_dH_diagnostic"] = dg

OUT["comparison_with_first"] = CMP
OUT["run_seconds"] = time.time() - t_start
json.dump(OUT, open(os.path.join(HERE, "verify_results.json"), "w", encoding="utf-8"), indent=1)
say("=" * 100)
worst = sorted(CMP, key=lambda c: -abs(c["diff"]))[:25]
say("largest absolute differences from the first investigator's results.json (of %d compared numbers):" % len(CMP))
for c in worst:
    say("   %-45s mine %.8g  first %.8g  diff %+.3e %s" % (c["what"], c["mine"], c["first"], c["diff"], c["unit"]))
say("written verify_results.json (%.1f s)" % (time.time() - t_start))
