"""Runs the independent cs4 reactor model (hda_pfr.py) through the validation points and the questions Q1-Q5,
prints a report and writes results.json next to this file.

HYSYS numbers appear here ONLY as the things the model is compared with (typed from the probe logs named beside
them); no HYSYS temperature or enthalpy enters the model. One clearly marked diagnostic uses HYSYS's own
temperature rise per unit conversion to take thermodynamics out of a numerical-scheme test.
"""

from __future__ import annotations

import json
import math
import os
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import hda_pfr as m  # noqa: E402

K = 273.15
STEPS = 400  # RK4 steps per section in bulk runs (converged to 1e-9 in conversion; checked below at 250-8000)
T_START = time.time()
OUT = {}


def c(t_k):
    return t_k - K


def say(*a):
    print(*a)
    sys.stdout.flush()


# =============================================================================================== inputs
# ---- validation set 1: probe 10 (hysys_kinetic_pfr_probe.py lines 91-100; results/probe10_20261112_182030.jsonl, step T3.verdict)
F1 = 5000.0 * m.LBMOL / 3600.0  # 2267.96 kgmole/h in kmol/s
X1 = {"hydrogen": 0.4169, "methane": 0.4922, "benzene": 0.0080, "toluene": 0.0829}
FEED1 = {sp: F1 * X1[sp] for sp in m.SPECIES}
T1 = (1150.0 - 32.0) / 1.8 + K  # 621.11 C
P1 = 521.0 * m.PSI  # 3592.2 kPa
V1 = math.pi / 4.0 * (9.53 * m.FT) ** 2 * (57.0 * m.FT)  # 115.13 m3
DP1 = 17.0 * m.PSI  # 117.21 kPa
SWEEP = [0.5, 0.75, 1.0, 1.25, 1.5, 1.75, 2.0]
HYSYS_X1 = {0.5: 34.842019088878196, 0.75: 53.66546335037742, 1.0: 70.56305469568278, 1.25: 83.17709209505229, 1.5: 91.05213575812253, 1.75: 95.39613713875723, 2.0: 97.64656399116916}
HYSYS_T1 = {0.5: 642.2143742214939, 0.75: 653.6005317514503, 1.0: 663.8110752262304, 1.25: 671.426800432907, 1.5: 676.1787117837545, 1.75: 678.7991206175553, 2.0: 680.1566033781029}

# ---- validation set 2: probe 11 oracle (results/probe11_cs4_oracle.json, snapshot.streams and snapshot.reactor)
HOT_H = {"toluene": 144.19084781982937, "hydrogen": 735.063641451957, "methane": 318.5292108902805, "benzene": 7.682795976800263}  # kgmole/h
QUENCH_H = {"toluene": 0.04499969243781018, "hydrogen": 25.211005700913773, "methane": 17.04051711113067, "benzene": 0.3914525780890304}
HOT = {k: v / 3600.0 for k, v in HOT_H.items()}
QUENCH = {k: v / 3600.0 for k, v in QUENCH_H.items()}
T_HOT, T_Q = 600.0 + K, 44.99698546493357 + K
P_HOT, P_Q = 2500.0, 2550.0
V_OR, P_IN, DP = 198.85227732851965, 2500.0, 100.0
HYSYS_X2, HYSYS_T2 = 75.00000164303807, 653.8899972114144
TOL_FED = HOT["toluene"] + QUENCH["toluene"]
TURTON_VESSEL, TURTON_BED = 59.0, 41.5

# ---- supplementary set 3: probe 11 phase C, open loop (results/probe11_20261113_011736.jsonl, step C.volume).
# The reactor feeds of the open loop are NOT logged; they are reconstructed here from the probe's specifications
# (hysys_cs4_oracle.py lines 78-83 and 579-596): S1 108.7 toluene; S3 286 H2 + 15 CH4; tear estimates 801.4 kmol/h of
# Turton's S8 composition and 35.7 kmol/h of S11; quench share 42.6/801.4. Quench temperature taken as 45.0 C.
S8 = {"hydrogen": 651.9, "methane": 438.3, "benzene": 9.55, "toluene": 1.05}
S8_TOT = sum(S8.values())
REC = {k: 801.4 * v / S8_TOT for k, v in S8.items()}
SPLIT_Q = 42.6 / 801.4
QUENCH3 = {k: SPLIT_Q * v / 3600.0 for k, v in REC.items()}
HOT3_H = {"toluene": 108.7 + 34.6 + (1 - SPLIT_Q) * REC["toluene"], "hydrogen": 286.0 + (1 - SPLIT_Q) * REC["hydrogen"],
          "methane": 15.0 + (1 - SPLIT_Q) * REC["methane"], "benzene": 1.1 + (1 - SPLIT_Q) * REC["benzene"]}
HOT3 = {k: v / 3600.0 for k, v in HOT3_H.items()}
HYSYS_SET3 = [(150.0, 52.34800574473926), (197.5611, 74.73942510128773), (198.1772, 75.00219181910115), (198.9711, 75.3357685416014), (205.4599, 78.00142569590344), (240.0, 89.10755486120062)]

EN = {key: m.Energy(th) for key, th in m.THERMO.items()}
PR0 = m.PengRobinson()
PRK = m.PengRobinson({("hydrogen", "methane"): 0.2, ("hydrogen", "benzene"): 0.3, ("hydrogen", "toluene"): 0.3})
EN_PR = {key: m.Energy(th, PR0) for key, th in m.THERMO.items()}
BASE = EN["svna"]  # the model of the task: SVNA data, ideal gas

OUT["meta"] = {
    "what": "independent adiabatic PFR model of the cs4 (HDA) reactor; toluene + H2 -> benzene + CH4; r = A exp(-E/RT) p_T p_H2^0.5 per m3 of reactor",
    "A_kgmole_per_m3_s_kPa1.5": m.A1, "E_kJ_per_kgmole": m.E1, "E_over_R_K": m.E1 / m.R_GAS, "R_J_per_mol_K": m.R_GAS,
    "base_model": "SVNA Table C.1 heat capacities and C.4 heats of formation, ideal gas, classical RK4 with %d steps per section, temperature from the adiabatic enthalpy balance" % STEPS,
    "variants": {k: e.name for k, e in EN.items()},
    "hysys_reference": {"set1": "tools/hysys_probes/results/probe10_20261112_182030.jsonl (T1.first_solve, T3.verdict)", "set2": "tools/hysys_probes/results/probe11_cs4_oracle.json (snapshot)",
                        "set3": "tools/hysys_probes/results/probe11_20261113_011736.jsonl (C.volume); feeds reconstructed, not logged"},
    "date": "2026-11-25", "python": sys.version.split()[0],
}

# =============================================================================================== 0. constants
say("=" * 110)
say("0. CONSTANTS")
say("A = %.6g kgmole/(m3 s kPa^1.5); E = %.6g kJ/kgmole; E/R = %.2f K" % (m.A1, m.E1, m.E1 / m.R_GAS))
hand_A = 3.686e6 * 0.45359237 / (0.028316846592 * 60.0 * 6.894757293168361**1.5)
say("   A recomputed with ft3 = 0.028316846592 m3: %.6g" % hand_A)
chk = {"cp298_over_R_svna": {sp: m.THERMO["svna"].cp(sp, 298.15) / m.R_GAS for sp in m.SPECIES}, "cp_J_mol_K": {}, "dh_rxn_kJ_mol": {}, "hf_kJ_mol": {}}
say("   SVNA Cp(298.15)/R: " + ", ".join("%s %.3f" % (sp, v) for sp, v in chk["cp298_over_R_svna"].items()) + "   (the printed table's own column: CH4 4.217, C6H6 10.259)")
for key, th in m.THERMO.items():
    chk["cp_J_mol_K"][key] = {sp: {str(T): th.cp(sp, T) for T in (298.15, 400.0, 500.0, 600.0, 700.0, 800.0, 900.0, 1000.0)} for sp in m.SPECIES}
    chk["dh_rxn_kJ_mol"][key] = {str(T): m.dh_rxn(th, T) / 1e3 for T in (298.15, 861.63, 873.15, 927.04)}
    chk["hf_kJ_mol"][key] = {sp: th.h(sp, 298.15) / 1e3 for sp in m.SPECIES}
say("   Cp (J/mol/K): SVNA against the NIST WebBook tables (deviation in %)")
say("   %-9s %s" % ("", "  ".join("%7.0fK" % T for T in (298.15, 400, 500, 600, 700, 800, 900, 1000))))
dev = {}
for sp in m.SPECIES:
    a = [m.THERMO["svna"].cp(sp, T) for T in (298.15, 400.0, 500.0, 600.0, 700.0, 800.0, 900.0, 1000.0)]
    b = [m.THERMO["nist"].cp(sp, T) for T in (298.15, 400.0, 500.0, 600.0, 700.0, 800.0, 900.0, 1000.0)]
    d = [100.0 * (x - y) / y for x, y in zip(a, b)]
    dev[sp] = d
    say("   %-9s %s" % (sp, "  ".join("%+7.2f%%" % x for x in d)))
chk["svna_minus_nist_cp_pct"] = dev
chk["svna_minus_nist_chase_methane_cp_pct"] = [100.0 * (m.THERMO["svna"].cp("methane", T) - m.THERMO["nist_chase_ch4"].cp("methane", T)) / m.THERMO["nist_chase_ch4"].cp("methane", T) for T in (298.15, 400.0, 500.0, 600.0, 700.0, 800.0, 900.0, 1000.0)]
say("   methane, SVNA against NIST's Shomate fit (Chase 1998): " + "  ".join("%+.2f%%" % x for x in chk["svna_minus_nist_chase_methane_cp_pct"]))
say("   heat of reaction at 298.15 K (kJ/mol): " + ", ".join("%s %.2f" % (k, v["298.15"]) for k, v in chk["dh_rxn_kJ_mol"].items()))
say("   heat of reaction at 873.15 K (kJ/mol): " + ", ".join("%s %.2f" % (k, v["873.15"]) for k, v in chk["dh_rxn_kJ_mol"].items()))
OUT["constants_check"] = chk

# =============================================================================================== 1. validation set 1
say("=" * 110)
say("1. VALIDATION SET 1 (probe 10, single feed): %.2f kgmole/h, %.2f C, %.1f kPa, V = %.2f m3, dP = %.2f kPa" % (F1 * 3600, c(T1), P1, V1, DP1))
set1 = {"inputs": {"F_kgmole_h": F1 * 3600, "T_C": c(T1), "P_kPa": P1, "x": X1, "V_base_m3": V1, "dP_kPa": DP1}, "points": []}
say("   V/Vbase | HYSYS X%  Tout C | model (plug flow) X%   dX    Tout    dT | model as 20 implicit segments X%  dX   Tout   dT | Tout at HYSYS's X (energy balance only)  dT")
for f in SWEEP:
    v = f * V1
    r = m.run_reactor(BASE, FEED1, T1, None, None, v, P1, DP1, steps=STEPS)
    s = m.run_reactor(BASE, FEED1, T1, None, None, v, P1, DP1, method="segments", n_seg=20)
    xi = HYSYS_X1[f] / 100.0 * FEED1["toluene"]
    t_eb = BASE.solve_t(m.flows_at(FEED1, xi), BASE.h_flow(FEED1, T1, P1), P1 - DP1, T1)
    row = {"V_over_Vbase": f, "V_m3": v, "hysys_X_pct": HYSYS_X1[f], "hysys_Tout_C": HYSYS_T1[f],
           "model_X_pct": 100 * r["X"], "model_Tout_C": c(r["T_out_K"]), "dX_points": 100 * r["X"] - HYSYS_X1[f], "dT_K": c(r["T_out_K"]) - HYSYS_T1[f],
           "seg20_X_pct": 100 * s["X"], "seg20_Tout_C": c(s["T_out_K"]), "seg20_dX_points": 100 * s["X"] - HYSYS_X1[f], "seg20_dT_K": c(s["T_out_K"]) - HYSYS_T1[f],
           "Tout_at_hysys_X_C": c(t_eb), "energy_balance_dT_K": c(t_eb) - HYSYS_T1[f]}
    set1["points"].append(row)
    say("   %5.2f   | %7.3f %8.3f | %7.3f %+6.3f %8.3f %+6.3f | %7.3f %+6.3f %8.3f %+6.3f | %8.3f %+6.3f" % (
        f, HYSYS_X1[f], HYSYS_T1[f], row["model_X_pct"], row["dX_points"], row["model_Tout_C"], row["dT_K"], row["seg20_X_pct"], row["seg20_dX_points"], row["seg20_Tout_C"], row["seg20_dT_K"], row["Tout_at_hysys_X_C"], row["energy_balance_dT_K"]))
set1["max_abs_dX_points"] = max(abs(p["dX_points"]) for p in set1["points"])
set1["max_abs_dT_K"] = max(abs(p["dT_K"]) for p in set1["points"])
set1["seg20_max_abs_dX_points"] = max(abs(p["seg20_dX_points"]) for p in set1["points"])
set1["seg20_max_abs_dT_K"] = max(abs(p["seg20_dT_K"]) for p in set1["points"])
say("   max |dX|: plug flow %.3f points, 20 segments %.3f points; max |dT|: %.3f K and %.3f K" % (set1["max_abs_dX_points"], set1["seg20_max_abs_dX_points"], set1["max_abs_dT_K"], set1["seg20_max_abs_dT_K"]))

# numerical accuracy
num = {"rk4_steps": {}, "note": "set 1, base volume, SVNA ideal gas"}
for n in (250, 500, 1000, 2000, 4000, 8000):
    r = m.run_reactor(BASE, FEED1, T1, None, None, V1, P1, DP1, steps=n)
    num["rk4_steps"][str(n)] = {"X_pct": 100 * r["X"], "Tout_C": c(r["T_out_K"])}
fl, t, nacc = m.pfr_section_ode45(m.THERMO["svna"], FEED1, T1, 0.0, V1, m.linear_p(P1, DP1, V1))
num["ode45_two_ode_formulation"] = {"accepted_steps": nacc, "X_pct": 100 * (1 - fl["toluene"] / FEED1["toluene"]), "Tout_C": c(t)}
num["rk4_400_minus_8000_X_points"] = 100 * m.run_reactor(BASE, FEED1, T1, None, None, V1, P1, DP1, steps=400)["X"] - num["rk4_steps"]["8000"]["X_pct"]
num["ode45_minus_rk4_X_points"] = num["ode45_two_ode_formulation"]["X_pct"] - num["rk4_steps"]["8000"]["X_pct"]
num["ode45_minus_rk4_T_K"] = num["ode45_two_ode_formulation"]["Tout_C"] - num["rk4_steps"]["8000"]["Tout_C"]
say("   numerics: RK4 250 -> 8000 steps X = %.10f -> %.10f %%; adaptive Dormand-Prince on the (xi, T) ODE pair: X = %.10f %%, Tout differs by %.2e K" % (
    num["rk4_steps"]["250"]["X_pct"], num["rk4_steps"]["8000"]["X_pct"], num["ode45_two_ode_formulation"]["X_pct"], num["ode45_minus_rk4_T_K"]))
set1["numerics"] = num

# the numerical scheme of the HYSYS PFR: fingerprint
say("   --- which numerical scheme does the HYSYS PFR (NumberOfSegments = 20) follow?  model minus HYSYS, conversion points, at the 7 volumes")
fp = {"with_model_energy_balance": {}, "with_hysys_T_slope_diagnostic": {}}
for where in ("outlet", "inlet", "mean"):
    for n in (10, 19, 20, 21, 25, 40, 100, 400):
        d = []
        for f in SWEEP:
            s = m.run_reactor(BASE, FEED1, T1, None, None, f * V1, P1, DP1, method="segments", n_seg=n, where=where)
            d.append(100 * s["X"] - HYSYS_X1[f])
        fp["with_model_energy_balance"]["%s_%d" % (where, n)] = {"dX_points": d, "max_abs": max(abs(x) for x in d)}
        if where == "outlet" or n in (20, 400):
            say("       rate at segment %-6s N = %3d : %s | max %.3f" % (where, n, " ".join("%+.3f" % x for x in d), max(abs(x) for x in d)))


def diag_slope(f, scheme, n=20):
    """DIAGNOSTIC ONLY (not the model): T = T_in + slope * X with the slope from HYSYS's own outlet point, so that
    thermodynamic differences cannot affect the comparison of numerical schemes."""
    v_tot = f * V1
    slope = (HYSYS_T1[f] + K - T1) / (HYSYS_X1[f] / 100.0)
    ft0 = FEED1["toluene"]

    def r_of(v, xi):
        return m.rate(T1 + slope * xi / ft0, P1 - DP1 * v / v_tot, m.flows_at(FEED1, xi))

    if scheme == "rk4":
        steps = 2000
        h = v_tot / steps
        xi = v = 0.0
        for _ in range(steps):
            k1 = r_of(v, xi)
            k2 = r_of(v + h / 2, xi + h / 2 * k1)
            k3 = r_of(v + h / 2, xi + h / 2 * k2)
            k4 = r_of(v + h, xi + h * k3)
            xi += h / 6 * (k1 + 2 * k2 + 2 * k3 + k4)
            v += h
        return 100 * xi / ft0
    dv = v_tot / n
    xi = 0.0
    for j in range(n):
        vb = (j + 1) * dv
        lo, hi = xi, ft0
        for _ in range(200):
            mid = 0.5 * (lo + hi)
            if mid - xi - dv * r_of(vb, mid) > 0:
                hi = mid
            else:
                lo = mid
        xi = 0.5 * (lo + hi)
    return 100 * xi / ft0


for scheme, n in (("rk4", 0), ("seg", 18), ("seg", 19), ("seg", 20), ("seg", 21), ("seg", 22), ("seg", 25)):
    d = [diag_slope(f, scheme, n) - HYSYS_X1[f] for f in SWEEP]
    fp["with_hysys_T_slope_diagnostic"]["plug_flow_rk4" if scheme == "rk4" else "outlet_%d" % n] = {"dX_points": d, "max_abs": max(abs(x) for x in d)}
    say("       diagnostic with HYSYS's own T-X slope, %-22s: %s | max %.3f" % ("plug flow (RK4)" if scheme == "rk4" else "%d implicit segments" % n, " ".join("%+.3f" % x for x in d), max(abs(x) for x in d)))
set1["hysys_scheme_fingerprint"] = fp

# thermodynamic variants
say("   --- thermodynamic variants at set 1 (20 implicit segments, so that the numerical scheme is the same as HYSYS's): dX points / dT K at the 7 volumes; and the energy balance alone")
tv = {}
for label, table in (("ideal gas", EN), ("with Peng-Robinson departure (own implementation, kij = 0)", EN_PR)):
    for key, en in table.items():
        dx, dt, deb = [], [], []
        for f in SWEEP:
            s = m.run_reactor(en, FEED1, T1, None, None, f * V1, P1, DP1, method="segments", n_seg=20)
            xi = HYSYS_X1[f] / 100.0 * FEED1["toluene"]
            t_eb = en.solve_t(m.flows_at(FEED1, xi), en.h_flow(FEED1, T1, P1), P1 - DP1, T1)
            dx.append(100 * s["X"] - HYSYS_X1[f])
            dt.append(c(s["T_out_K"]) - HYSYS_T1[f])
            deb.append(c(t_eb) - HYSYS_T1[f])
        tv["%s | %s" % (key, label)] = {"seg20_dX_points": dx, "seg20_dT_K": dt, "energy_balance_dT_K": deb}
        say("       %-15s %-58s dX %+.3f..%+.3f  dT %+.3f..%+.3f  energy balance dT %+.3f..%+.3f" % (key, label, min(dx), max(dx), min(dt), max(dt), min(deb), max(deb)))
set1["thermo_variants"] = tv
OUT["validation_set1"] = set1

# =============================================================================================== 2. validation set 2
say("=" * 110)
say("2. VALIDATION SET 2 (probe 11 oracle, two feeds mixed at the inlet): V = %.3f m3, 2500 -> 2400 kPa; HYSYS X = %.3f %%, Tout = %.2f C" % (V_OR, HYSYS_X2, HYSYS_T2))
set2 = {"inputs": {"hot_kgmole_h": HOT_H, "T_hot_C": 600.0, "quench_kgmole_h": QUENCH_H, "T_quench_C": c(T_Q), "V_m3": V_OR, "P_in_kPa": P_IN, "dP_kPa": DP}, "hysys": {"X_pct": HYSYS_X2, "Tout_C": HYSYS_T2}, "variants": {}}
for label, table, kw in (("ideal gas", EN, {}), ("PR departure", EN_PR, {"p_hot": P_HOT, "p_quench": P_Q})):
    for key, en in table.items():
        r = m.run_reactor(en, HOT, T_HOT, QUENCH, T_Q, V_OR, P_IN, DP, steps=STEPS, **kw)
        s = m.run_reactor(en, HOT, T_HOT, QUENCH, T_Q, V_OR, P_IN, DP, method="segments", n_seg=20, **kw)
        fl0, t0 = en.mix([(HOT, T_HOT, P_HOT), (QUENCH, T_Q, P_Q)], P_IN)
        xi = HYSYS_X2 / 100.0 * TOL_FED
        t_eb = en.solve_t(m.flows_at(fl0, xi), en.h_flow(fl0, t0, P_IN), P_IN - DP, t0)
        v75 = m.volume_for_conversion(en, HOT, T_HOT, QUENCH, T_Q, P_IN, DP, 0.75, steps=STEPS, lo=50.0, hi=600.0, **kw)
        v75s = m.volume_for_conversion(en, HOT, T_HOT, QUENCH, T_Q, P_IN, DP, 0.75, method="segments", n_seg=20, lo=50.0, hi=600.0, **kw)
        row = {"T_mixed_inlet_C": c(r["T_mixed_inlet_K"]), "plug_flow": {"X_pct": 100 * r["X"], "dX_points": 100 * r["X"] - HYSYS_X2, "Tout_C": c(r["T_out_K"]), "dT_K": c(r["T_out_K"]) - HYSYS_T2, "V75_m3": v75, "V75_vs_hysys_pct": 100 * (v75 / V_OR - 1)},
               "seg20": {"X_pct": 100 * s["X"], "dX_points": 100 * s["X"] - HYSYS_X2, "Tout_C": c(s["T_out_K"]), "dT_K": c(s["T_out_K"]) - HYSYS_T2, "V75_m3": v75s, "V75_vs_hysys_pct": 100 * (v75s / V_OR - 1)},
               "Tout_at_hysys_X_C": c(t_eb), "energy_balance_dT_K": c(t_eb) - HYSYS_T2}
        set2["variants"]["%s | %s" % (key, label)] = row
        say("   %-15s %-13s T_mix %.3f C | plug flow: X %.3f %% (%+.3f) Tout %.3f (%+.3f) V75 %.2f m3 (%+.2f %%) | 20 seg: X %.3f %% (%+.3f) Tout %.3f (%+.3f) V75 %.2f m3 (%+.2f %%) | energy balance at HYSYS X: %+.3f K" % (
            key, label, row["T_mixed_inlet_C"], row["plug_flow"]["X_pct"], row["plug_flow"]["dX_points"], row["plug_flow"]["Tout_C"], row["plug_flow"]["dT_K"], v75, row["plug_flow"]["V75_vs_hysys_pct"],
            row["seg20"]["X_pct"], row["seg20"]["dX_points"], row["seg20"]["Tout_C"], row["seg20"]["dT_K"], v75s, row["seg20"]["V75_vs_hysys_pct"], row["energy_balance_dT_K"]))
en_k = m.Energy(m.THERMO["svna"], PRK)
r = m.run_reactor(en_k, HOT, T_HOT, QUENCH, T_Q, V_OR, P_IN, DP, steps=STEPS, p_hot=P_HOT, p_quench=P_Q)
set2["pr_kij_sensitivity_svna"] = {"kij": "H2-CH4 0.2, H2-benzene 0.3, H2-toluene 0.3", "X_pct": 100 * r["X"], "Tout_C": c(r["T_out_K"]), "T_mixed_inlet_C": c(r["T_mixed_inlet_K"])}
say("   PR with k_ij(H2-CH4) 0.2 and k_ij(H2-aromatics) 0.3 (SVNA, plug flow): X %.3f %%, Tout %.3f C (k_ij = 0: %.3f %%, %.3f C)" % (
    100 * r["X"], c(r["T_out_K"]), set2["variants"]["svna | PR departure"]["plug_flow"]["X_pct"], set2["variants"]["svna | PR departure"]["plug_flow"]["Tout_C"]))
z_in, h_in = PR0.z_and_hres(m.flows_at({sp: HOT[sp] + QUENCH[sp] for sp in m.SPECIES}, 0.0), 861.63, 2500.0)
z_out, h_out = PR0.z_and_hres(m.flows_at({sp: HOT[sp] + QUENCH[sp] for sp in m.SPECIES}, 0.75 * TOL_FED), 927.04, 2400.0)
z_q, h_q = PR0.z_and_hres(QUENCH, T_Q, P_Q)
set2["pr_departure_J_per_mol"] = {"mixed_inlet_861.63K_2500kPa": {"Z": z_in, "Hres": h_in}, "outlet_927.04K_2400kPa_X0.75": {"Z": z_out, "Hres": h_out}, "quench_gas_318.15K_2550kPa": {"Z": z_q, "Hres": h_q},
                                  "heat_release_reduction_pct": 100.0 * (h_out - h_in) * sum(HOT[sp] + QUENCH[sp] for sp in m.SPECIES) / (0.75 * TOL_FED * (-m.dh_rxn(m.THERMO["svna"], 900.0)))}
say("   PR departure (own, kij 0): mixed inlet Z %.4f, H-Hig %.1f J/mol; outlet Z %.4f, %.1f J/mol; quench gas Z %.4f, %.1f J/mol -> the reaction releases %.2f %% less heat than in the ideal gas" % (
    z_in, h_in, z_out, h_out, z_q, h_q, set2["pr_departure_J_per_mol"]["heat_release_reduction_pct"]))
OUT["validation_set2"] = set2

# supplementary set 3
say("   --- supplementary set 3 (probe 11 phase C, open loop; reactor feeds reconstructed from the probe's specifications, quench at 45.0 C)")
set3 = {"hot_kgmole_h": HOT3_H, "quench_kgmole_h": {k: v * 3600 for k, v in QUENCH3.items()}, "T_quench_C_assumed": 45.0, "points": []}
for v, hx in HYSYS_SET3:
    r = m.run_reactor(BASE, HOT3, T_HOT, QUENCH3, 45.0 + K, v, P_IN, DP, steps=STEPS)
    s = m.run_reactor(BASE, HOT3, T_HOT, QUENCH3, 45.0 + K, v, P_IN, DP, method="segments", n_seg=20)
    set3["points"].append({"V_m3": v, "hysys_X_pct": hx, "model_X_pct": 100 * r["X"], "dX_points": 100 * r["X"] - hx, "seg20_X_pct": 100 * s["X"], "seg20_dX_points": 100 * s["X"] - hx})
    say("       V %8.4f m3: HYSYS %.3f %% | plug flow %.3f (%+.3f) | 20 segments %.3f (%+.3f)" % (v, hx, 100 * r["X"], 100 * r["X"] - hx, 100 * s["X"], 100 * s["X"] - hx))
OUT["validation_set3_supplementary"] = set3

# =============================================================================================== Q1
say("=" * 110)
say("Q1. quench mixed at the inlet (the oracle's configuration)")
q1 = {}
fl0, t0 = BASE.mix([(HOT, T_HOT, P_HOT), (QUENCH, T_Q, P_Q)], P_IN)
q1["T_mixed_inlet_C"] = {k: c(e.mix([(HOT, T_HOT, P_HOT), (QUENCH, T_Q, P_Q)], P_IN)[1]) for k, e in EN.items()}
q1["T_mixed_inlet_C"]["svna + PR departure"] = c(EN_PR["svna"].mix([(HOT, T_HOT, P_HOT), (QUENCH, T_Q, P_Q)], P_IN)[1])
q1["cooling_by_quench_K"] = 600.0 - c(t0)
q1["rate_constant_ratio_600C_over_mixed"] = math.exp(-m.E1 / m.R_GAS * (1 / T_HOT - 1 / t0))
q1["V75_m3"] = {"plug_flow_svna": set2["variants"]["svna | ideal gas"]["plug_flow"]["V75_m3"], "seg20_svna": set2["variants"]["svna | ideal gas"]["seg20"]["V75_m3"], "hysys": V_OR,
                "range_over_thermo_variants_plug_flow": [min(v["plug_flow"]["V75_m3"] for v in set2["variants"].values()), max(v["plug_flow"]["V75_m3"] for v in set2["variants"].values())],
                "range_over_thermo_variants_seg20": [min(v["seg20"]["V75_m3"] for v in set2["variants"].values()), max(v["seg20"]["V75_m3"] for v in set2["variants"].values())]}
v75_check = m.volume_for_conversion(BASE, HOT, T_HOT, QUENCH, T_Q, P_IN, DP, 0.75, steps=4000, lo=50.0, hi=600.0)
q1["V75_m3"]["plug_flow_svna_4000_steps"] = v75_check
r75 = m.run_reactor(BASE, HOT, T_HOT, QUENCH, T_Q, q1["V75_m3"]["plug_flow_svna"], P_IN, DP, steps=STEPS)
q1["at_V75"] = {"X_pct": 100 * r75["X"], "Tout_C": c(r75["T_out_K"]), "toluene_out_kgmole_h": r75["flows_out_kmol_s"]["toluene"] * 3600}
say("   mixed inlet temperature: %.2f C (SVNA; %.2f-%.2f C over the data sets; %.2f C with the PR departure): the quench cools the feed by %.2f K, k(600 C)/k(mixed) = %.3f" % (
    c(t0), min(q1["T_mixed_inlet_C"].values()), max(q1["T_mixed_inlet_C"].values()), q1["T_mixed_inlet_C"]["svna + PR departure"], q1["cooling_by_quench_K"], q1["rate_constant_ratio_600C_over_mixed"]))
say("   volume for 75 %%: %.2f m3 plug flow (%.2f m3 at 4000 steps), %.2f m3 as 20 implicit segments; HYSYS %.2f m3; over all thermo variants %.1f-%.1f (plug flow), %.1f-%.1f (20 segments); outlet %.2f C" % (
    q1["V75_m3"]["plug_flow_svna"], v75_check, q1["V75_m3"]["seg20_svna"], V_OR, *q1["V75_m3"]["range_over_thermo_variants_plug_flow"], *q1["V75_m3"]["range_over_thermo_variants_seg20"], q1["at_V75"]["Tout_C"]))
OUT["Q1"] = q1

# =============================================================================================== Q2
say("=" * 110)
say("Q2. staged quench in one vessel (two PFR sections, quench mixed in between); 75 % of all toluene fed")
q2 = {"cases": [], "note": "quench_at = fraction of the total volume upstream of the quench; 0 = inlet (oracle), 1 = after the outlet (no quench in the reaction zone)"}
V_REF = q1["V75_m3"]["plug_flow_svna"]
say("   quench at | V75 m3 (plug flow) | / inlet case | T before quench | T after quench | peak T | outlet T (after all mixing) | V75 as 20 segments per section")
for f in (0.0, 0.25, 0.5, 0.75, 1.0):
    v = m.volume_for_conversion(BASE, HOT, T_HOT, QUENCH, T_Q, P_IN, DP, 0.75, quench_at=f, steps=STEPS, lo=20.0, hi=600.0)
    r = m.run_reactor(BASE, HOT, T_HOT, QUENCH, T_Q, v, P_IN, DP, quench_at=f, steps=STEPS)
    vs = m.volume_for_conversion(BASE, HOT, T_HOT, QUENCH, T_Q, P_IN, DP, 0.75, quench_at=f, method="segments", n_seg=20, lo=20.0, hi=600.0)
    row = {"quench_at": f, "V75_m3": v, "ratio_to_inlet_case": v / V_REF, "T_before_quench_C": c(r["T_before_quench_K"]) if "T_before_quench_K" in r else None,
           "T_after_quench_C": c(r["T_after_quench_K"]) if "T_after_quench_K" in r else (c(r["T_mixed_inlet_K"]) if f == 0.0 else c(r["T_out_K"])),
           "X_before_quench_pct": 100 * r["X_before_quench"] if "X_before_quench" in r else None,
           "T_peak_C": c(r["T_peak_K"]), "T_out_C": c(r["T_out_K"]), "X_pct": 100 * r["X"], "V75_seg20_per_section_m3": vs}
    q2["cases"].append(row)
    say("   %5.2f     | %8.2f           | %.3f        | %s          | %8.2f       | %7.2f | %7.2f                     | %8.2f" % (
        f, v, v / V_REF, ("%7.2f" % row["T_before_quench_C"]) if row["T_before_quench_C"] is not None else "   -   ", row["T_after_quench_C"], row["T_peak_C"], row["T_out_C"], vs))
v_in, v_after = q2["cases"][0]["V75_m3"], q2["cases"][-1]["V75_m3"]
q2["gap"] = {
    "V75_inlet_m3": v_in, "V75_no_quench_in_zone_m3": v_after, "max_volume_reduction_m3": v_in - v_after, "max_volume_reduction_pct": 100 * (1 - v_after / v_in), "max_factor": v_in / v_after,
    "share_of_gap_to_vessel_59_m3_pct_model": 100 * (v_in - v_after) / (v_in - TURTON_VESSEL), "share_of_gap_to_bed_41.5_m3_pct_model": 100 * (v_in - v_after) / (v_in - TURTON_BED),
    "hysys_volume_scaled_by_model_ratio_m3": V_OR * v_after / v_in,
    "share_of_gap_to_vessel_pct_on_hysys_198.85": 100 * (V_OR - V_OR * v_after / v_in) / (V_OR - TURTON_VESSEL), "share_of_gap_to_bed_pct_on_hysys_198.85": 100 * (V_OR - V_OR * v_after / v_in) / (V_OR - TURTON_BED),
    "factor_needed_vessel": V_OR / TURTON_VESSEL, "factor_needed_bed": V_OR / TURTON_BED,
    "factor_left_after_best_quench_vessel": (V_OR * v_after / v_in) / TURTON_VESSEL, "factor_left_after_best_quench_bed": (V_OR * v_after / v_in) / TURTON_BED,
    "share_of_log_factor_vessel_pct": 100 * math.log(v_in / v_after) / math.log(V_OR / TURTON_VESSEL), "share_of_log_factor_bed_pct": 100 * math.log(v_in / v_after) / math.log(V_OR / TURTON_BED),
}
g = q2["gap"]
say("   the quench position can remove at most %.1f m3 of the model's %.1f m3 (%.1f %%, a factor %.3f): %.0f %% of the gap to the 59.0 m3 vessel and %.0f %% of the gap to the 41.5 m3 bed;" % (
    g["max_volume_reduction_m3"], v_in, g["max_volume_reduction_pct"], g["max_factor"], g["share_of_gap_to_vessel_59_m3_pct_model"], g["share_of_gap_to_bed_41.5_m3_pct_model"]))
say("   applied to HYSYS's 198.85 m3: %.1f m3 at best, still %.2f times the vessel and %.2f times the bed (needed factors %.2f and %.2f; the quench supplies %.0f %% and %.0f %% of them on a log scale)" % (
    g["hysys_volume_scaled_by_model_ratio_m3"], g["factor_left_after_best_quench_vessel"], g["factor_left_after_best_quench_bed"], g["factor_needed_vessel"], g["factor_needed_bed"], g["share_of_log_factor_vessel_pct"], g["share_of_log_factor_bed_pct"]))
# fine scan of the position
q2["scan"] = []
for i in range(0, 21):
    f = i / 20.0
    v = m.volume_for_conversion(BASE, HOT, T_HOT, QUENCH, T_Q, P_IN, DP, 0.75, quench_at=f, steps=200, lo=20.0, hi=600.0)
    r = m.run_reactor(BASE, HOT, T_HOT, QUENCH, T_Q, v, P_IN, DP, quench_at=f, steps=200)
    q2["scan"].append({"quench_at": f, "V75_m3": v, "T_peak_C": c(r["T_peak_K"]), "T_before_quench_C": c(r["T_before_quench_K"]) if "T_before_quench_K" in r else None, "T_out_C": c(r["T_out_K"])})
q2["scan_monotone_decreasing_for_f_gt_0"] = all(q2["scan"][i + 1]["V75_m3"] < q2["scan"][i]["V75_m3"] for i in range(1, 20))
say("   position scan 0.05..1.00: V75 falls monotonically with a later quench: %s; V75 at 0.05: %.2f m3 (inlet case %.2f m3)" % (q2["scan_monotone_decreasing_for_f_gt_0"], q2["scan"][1]["V75_m3"], q2["scan"][0]["V75_m3"]))


def _excess_before_quench(f):
    v = m.volume_for_conversion(BASE, HOT, T_HOT, QUENCH, T_Q, P_IN, DP, 0.75, quench_at=f, steps=200, lo=20.0, hi=600.0)
    r = m.run_reactor(BASE, HOT, T_HOT, QUENCH, T_Q, v, P_IN, DP, quench_at=f, steps=200)
    return r["T_before_quench_K"] - r["T_out_K"]


q2["quench_position_above_which_the_peak_is_upstream_of_the_outlet"] = m.solve_for(_excess_before_quench, 0.0, 0.5, 0.99, tol=1e-7)
say("   the temperature just before the quench exceeds the outlet temperature only when the quench sits after %.1f %% of the volume (at 75 %% conversion)" % (100 * q2["quench_position_above_which_the_peak_is_upstream_of_the_outlet"]))
# temperature profiles at V75 (for the record)
q2["profiles_at_V75"] = {}
for row in q2["cases"]:
    prof = []
    m.run_reactor(BASE, HOT, T_HOT, QUENCH, T_Q, row["V75_m3"], P_IN, DP, quench_at=row["quench_at"], steps=20, profile=prof)
    q2["profiles_at_V75"]["quench_at_%.2f" % row["quench_at"]] = [{"V_over_Vtotal": round(v / row["V75_m3"], 4), "T_C": round(c(t), 3)} for v, t, _ in prof]
# fixed-volume comparison at the oracle's volume (the plan's "fixed geometry before equal performance")
q2["fixed_volume_198.85_m3"] = []
for f in (0.0, 0.25, 0.5, 0.75, 1.0):
    r = m.run_reactor(BASE, HOT, T_HOT, QUENCH, T_Q, V_OR, P_IN, DP, quench_at=f, steps=STEPS)
    s20 = m.run_reactor(BASE, HOT, T_HOT, QUENCH, T_Q, V_OR, P_IN, DP, quench_at=f, method="segments", n_seg=20)
    q2["fixed_volume_198.85_m3"].append({"quench_at": f, "X_pct": 100 * r["X"], "T_peak_C": c(r["T_peak_K"]), "T_out_C": c(r["T_out_K"]),
                                         "seg20_per_section_X_pct": 100 * s20["X"], "seg20_per_section_T_peak_C": c(s20["T_peak_K"]), "seg20_per_section_T_out_C": c(s20["T_out_K"])})
say("   at the fixed oracle volume 198.85 m3: " + "; ".join("quench at %.2f: X %.1f %% (20 segments per section %.1f %%), peak %.1f C, outlet %.1f C" % (x["quench_at"], x["X_pct"], x["seg20_per_section_X_pct"], x["T_peak_C"], x["T_out_C"]) for x in q2["fixed_volume_198.85_m3"]))
OUT["Q2"] = q2

# =============================================================================================== Q3
say("=" * 110)
say("Q3. Turton's volumes with this rate law; multiplier on A for 75 %")
q3 = {"conversion_at_turton_volumes": [], "A_multiplier_for_75pct": []}
for v in (TURTON_VESSEL, TURTON_BED):
    for f in (0.0, 0.5, 1.0):
        r = m.run_reactor(BASE, HOT, T_HOT, QUENCH, T_Q, v, P_IN, DP, quench_at=f, steps=STEPS)
        s = m.run_reactor(BASE, HOT, T_HOT, QUENCH, T_Q, v, P_IN, DP, quench_at=f, method="segments", n_seg=20)
        q3["conversion_at_turton_volumes"].append({"V_m3": v, "quench_at": f, "X_pct": 100 * r["X"], "T_out_C": c(r["T_out_K"]), "T_peak_C": c(r["T_peak_K"]), "seg20_X_pct": 100 * s["X"]})
        say("   V = %.1f m3, quench at %.1f: X = %.2f %% (20 segments: %.2f %%), outlet %.1f C" % (v, f, 100 * r["X"], 100 * s["X"], c(r["T_out_K"])))
for v in (TURTON_BED, TURTON_VESSEL):
    for f in (0.0, 0.5, 1.0):
        fun = lambda k: m.run_reactor(BASE, HOT, T_HOT, QUENCH, T_Q, v, P_IN, DP, quench_at=f, a=m.A1 * k, steps=STEPS)["X"]
        k = m.solve_for(fun, 0.75, 1.0, 50.0)
        v75 = [x for x in q2["cases"] if x["quench_at"] == f][0]["V75_m3"]
        q3["A_multiplier_for_75pct"].append({"V_m3": v, "quench_at": f, "multiplier": k, "V75_over_V": v75 / v, "identity_error": k - v75 / v, "multiplier_on_hysys_basis": (V_OR * v75 / v_in) / v})
        say("   V = %.1f m3, quench at %.1f: A must be multiplied by %.3f (the volume ratio V75/V = %.3f; with HYSYS's 198.85 m3 as the base: %.3f)" % (v, f, k, v75 / v, (V_OR * v75 / v_in) / v))
q3["identity"] = "the model depends on A and V only through the product A*V (the pressure profile is linear in V/V_total), so the multiplier equals V75/V exactly"
OUT["Q3"] = q3

# =============================================================================================== Q4
say("=" * 110)
say("Q4. reactor-only map: conversion (%) against heater outlet temperature and inlet pressure, quench mixed at the inlet, oracle feeds, dP 100 kPa")
T_GRID = [560.0, 580.0, 600.0, 620.0, 640.0, 660.0, 680.0, 700.0]
P_GRID = [1500.0, 2000.0, 2500.0, 3000.0, 3500.0]
q4 = {"T_heater_outlet_C": T_GRID, "P_inlet_kPa": P_GRID, "maps": {}}
for v in (V_OR, TURTON_VESSEL):
    xs, ts = [], []
    say("   V = %.2f m3    P (bar): %s" % (v, "  ".join("%7.0f" % (p / 100) for p in P_GRID)))
    for tc in T_GRID:
        rowx, rowt = [], []
        for p in P_GRID:
            r = m.run_reactor(BASE, HOT, tc + K, QUENCH, T_Q, v, p, DP, steps=STEPS)
            rowx.append(100 * r["X"])
            rowt.append(c(r["T_out_K"]))
        xs.append(rowx)
        ts.append(rowt)
        say("      T = %.0f C: X %%   %s   | outlet C %s" % (tc, "  ".join("%7.2f" % x for x in rowx), " ".join("%6.1f" % x for x in rowt)))
    SAT = 99.995  # a conversion printed as 100.00 %: complete within the table's resolution
    nondec_t = all(xs[i + 1][j] >= xs[i][j] - 1e-9 for i in range(len(T_GRID) - 1) for j in range(len(P_GRID)))
    nondec_p = all(xs[i][j + 1] >= xs[i][j] - 1e-9 for i in range(len(T_GRID)) for j in range(len(P_GRID) - 1))
    strict_t = all(xs[i + 1][j] > xs[i][j] for i in range(len(T_GRID) - 1) for j in range(len(P_GRID)) if xs[i][j] < SAT)
    strict_p = all(xs[i][j + 1] > xs[i][j] for i in range(len(T_GRID)) for j in range(len(P_GRID) - 1) if xs[i][j] < SAT)
    n_sat = sum(1 for row in xs for x in row if x >= SAT)
    q4["maps"]["V_%.2f_m3" % v] = {"X_pct": xs, "T_out_C": ts, "never_decreasing_in_T": nondec_t, "never_decreasing_in_P": nondec_p,
                                   "strictly_increasing_in_T_below_complete_conversion": strict_t, "strictly_increasing_in_P_below_complete_conversion": strict_p,
                                   "cells_at_complete_conversion": n_sat, "interior_maximum": not (nondec_t and nondec_p)}
    say("      never decreasing in T: %s, in P: %s; strictly increasing wherever X < %.3f %%: in T %s, in P %s; %d of %d cells at complete conversion; interior maximum: %s" % (
        nondec_t, nondec_p, SAT, strict_t, strict_p, n_sat, len(T_GRID) * len(P_GRID), not (nondec_t and nondec_p)))
say("   volume (m3) for 75 % on the same grid:")
v75map = []
for tc in T_GRID:
    row = [m.volume_for_conversion(BASE, HOT, tc + K, QUENCH, T_Q, p, DP, 0.75, steps=200, lo=0.05, hi=60000.0) for p in P_GRID]
    v75map.append(row)
    say("      T = %.0f C: %s" % (tc, "  ".join("%9.2f" % x for x in row)))
q4["V75_m3"] = v75map
q4["V75_decreasing_in_T_and_P"] = all(v75map[i + 1][j] < v75map[i][j] for i in range(len(T_GRID) - 1) for j in range(len(P_GRID))) and all(v75map[i][j + 1] < v75map[i][j] for i in range(len(T_GRID)) for j in range(len(P_GRID) - 1))
q4["V75_ratio_coldest_lowest_over_hottest_highest"] = v75map[0][0] / v75map[-1][-1]
say("      V75 falls with T and with P everywhere: %s; corner ratio %.0f" % (q4["V75_decreasing_in_T_and_P"], q4["V75_ratio_coldest_lowest_over_hottest_highest"]))
# local sensitivities at the oracle point
x0 = m.run_reactor(BASE, HOT, T_HOT, QUENCH, T_Q, V_OR, P_IN, DP, steps=STEPS)["X"]
xp = m.run_reactor(BASE, HOT, T_HOT + 5, QUENCH, T_Q, V_OR, P_IN, DP, steps=STEPS)["X"]
xm = m.run_reactor(BASE, HOT, T_HOT - 5, QUENCH, T_Q, V_OR, P_IN, DP, steps=STEPS)["X"]
sp_ = m.run_reactor(BASE, HOT, T_HOT + 5, QUENCH, T_Q, V_OR, P_IN, DP, method="segments", n_seg=20)["X"]
sm_ = m.run_reactor(BASE, HOT, T_HOT - 5, QUENCH, T_Q, V_OR, P_IN, DP, method="segments", n_seg=20)["X"]
q4["heater_outlet_plus_minus_5K_at_oracle_volume"] = {"model_plug_flow_X_pct": [100 * xm, 100 * x0, 100 * xp], "model_seg20_X_pct_595_605": [100 * sm_, 100 * sp_],
                                                      "hysys_closed_loop_X_pct_595_600_605": [66.40780033326629, 75.0, 82.68544677171961],
                                                      "note": "HYSYS values are closed-loop (the recycle changes the feed), the model's are at the fixed oracle feed: indicative only"}
say("   heater outlet 595 / 600 / 605 C at 198.85 m3, fixed feed: X = %.2f / %.2f / %.2f %% (20 segments: %.2f / - / %.2f); HYSYS closed loop (probe 11, E.warm): 66.41 / 75.00 / 82.69 %%" % (100 * xm, 100 * x0, 100 * xp, 100 * sm_, 100 * sp_))


# what a temperature ceiling does (energy balance only, no kinetics): Turton's Table 1.7 lists 660 C for R-101
def _tout_75(t_hot_c, quench_in_zone=True):
    if quench_in_zone:
        fl0_, t0_ = BASE.mix([(HOT, t_hot_c + K, P_HOT), (QUENCH, T_Q, P_Q)], P_IN)
        return c(BASE.solve_t(m.flows_at(fl0_, 0.75 * TOL_FED), BASE.h_flow(fl0_, t0_, P_IN), P_IN - DP, t0_))
    return c(BASE.solve_t(m.flows_at(HOT, 0.75 * TOL_FED), BASE.h_flow(HOT, t_hot_c + K, P_IN), P_IN - DP, t_hot_c + K))


q4["temperature_ceiling_660C"] = {
    "outlet_C_at_75pct_heater_600C_quench_in_zone": _tout_75(600.0), "reactor_exit_C_at_75pct_heater_600C_no_quench_in_zone": _tout_75(600.0, False),
    "max_heater_outlet_C_quench_in_zone": m.solve_for(lambda t: _tout_75(t), 660.0, 560.0, 700.0, tol=1e-9),
    "max_heater_outlet_C_no_quench_in_zone": m.solve_for(lambda t: _tout_75(t, False), 660.0, 560.0, 700.0, tol=1e-9),
    "note": "at 75 % conversion the hottest point is fixed by the energy balance alone; a 660 C ceiling (the temperature Turton's Table 1.7 lists for R-101) caps the heater outlet at these values whatever the kinetics"}
say("   with a 660 C ceiling at 75 %% conversion the heater outlet can be at most %.1f C (quench ahead of the hottest point) or %.1f C (no quench in the reaction zone): the bound, not the kinetics, fixes the 'optimum'" % (
    q4["temperature_ceiling_660C"]["max_heater_outlet_C_quench_in_zone"], q4["temperature_ceiling_660C"]["max_heater_outlet_C_no_quench_in_zone"]))
# the schema example's own limit: reactor_T_max = 700 C on the Reactor Effluent, heater window 600-650 C (MANIFEST_SCHEMAS.md lines 54-58 and 205-207)
q4["effluent_700C_limit_at_oracle_volume"] = {
    "heater_outlet_C_plug_flow": m.solve_for(lambda t: c(m.run_reactor(BASE, HOT, t + K, QUENCH, T_Q, V_OR, P_IN, DP, steps=STEPS)["T_out_K"]), 700.0, 600.0, 650.0, tol=1e-8),
    "heater_outlet_C_20_segments": m.solve_for(lambda t: c(m.run_reactor(BASE, HOT, t + K, QUENCH, T_Q, V_OR, P_IN, DP, method="segments", n_seg=20)["T_out_K"]), 700.0, 600.0, 650.0, tol=1e-8),
    "note": "at 198.85 m3 and 2500 kPa, fixed oracle feed: above this heater outlet the effluent exceeds the 700 C limit of the schema example"}
_r = m.run_reactor(BASE, HOT, q4["effluent_700C_limit_at_oracle_volume"]["heater_outlet_C_plug_flow"] + K, QUENCH, T_Q, V_OR, P_IN, DP, steps=STEPS)
q4["effluent_700C_limit_at_oracle_volume"]["X_pct_there"] = 100 * _r["X"]
say("   at 198.85 m3 and 25 bar the effluent reaches the schema example's 700 C limit at a heater outlet of %.1f C (20 segments: %.1f C), where X = %.2f %%: the upper part of the example window 600-650 C is infeasible at this volume" % (
    q4["effluent_700C_limit_at_oracle_volume"]["heater_outlet_C_plug_flow"], q4["effluent_700C_limit_at_oracle_volume"]["heater_outlet_C_20_segments"], q4["effluent_700C_limit_at_oracle_volume"]["X_pct_there"]))
OUT["Q4"] = q4

# =============================================================================================== Q5
say("=" * 110)
say("Q5. sensitivity of the volume for 75 % (quench at the inlet, plug flow, SVNA)")
q5 = {}
E_ALT = 25616.0 * m.R_GAS
v_e = m.volume_for_conversion(BASE, HOT, T_HOT, QUENCH, T_Q, P_IN, DP, 0.75, e=E_ALT, steps=STEPS, lo=50.0, hi=2000.0)
v_a2 = m.volume_for_conversion(BASE, HOT, T_HOT, QUENCH, T_Q, P_IN, DP, 0.75, a=2 * m.A1, steps=STEPS, lo=20.0, hi=2000.0)
v_a05 = m.volume_for_conversion(BASE, HOT, T_HOT, QUENCH, T_Q, P_IN, DP, 0.75, a=0.5 * m.A1, steps=STEPS, lo=50.0, hi=2000.0)
x_e = m.run_reactor(BASE, HOT, T_HOT, QUENCH, T_Q, V_OR, P_IN, DP, e=E_ALT, steps=STEPS)["X"]
x_a2 = m.run_reactor(BASE, HOT, T_HOT, QUENCH, T_Q, V_OR, P_IN, DP, a=2 * m.A1, steps=STEPS)["X"]
x_a05 = m.run_reactor(BASE, HOT, T_HOT, QUENCH, T_Q, V_OR, P_IN, DP, a=0.5 * m.A1, steps=STEPS)["X"]
q5["base_V75_m3"] = V_REF
q5["E_over_R_25616K"] = {"E_kJ_per_kgmole": E_ALT, "E_increase_pct": 100 * (E_ALT / m.E1 - 1), "V75_m3": v_e, "ratio": v_e / V_REF, "X_pct_at_198.85_m3": 100 * x_e}
q5["A_times_2"] = {"V75_m3": v_a2, "ratio": v_a2 / V_REF, "X_pct_at_198.85_m3": 100 * x_a2}
q5["A_times_0.5"] = {"V75_m3": v_a05, "ratio": v_a05 / V_REF, "X_pct_at_198.85_m3": 100 * x_a05}
vt = {}
for dT in (-10.0, -5.0, 5.0, 10.0):
    vt[str(dT)] = m.volume_for_conversion(BASE, HOT, T_HOT + dT, QUENCH, T_Q, P_IN, DP, 0.75, steps=STEPS, lo=20.0, hi=2000.0)
q5["heater_outlet_shift_K_to_V75_m3"] = vt
q5["equivalent_temperature_shift_of_E_change_K"] = None
fun = lambda dT: -m.volume_for_conversion(BASE, HOT, T_HOT + dT, QUENCH, T_Q, P_IN, DP, 0.75, e=E_ALT, steps=200, lo=20.0, hi=3000.0)
q5["equivalent_temperature_shift_of_E_change_K"] = m.solve_for(fun, -V_REF, 0.0, 30.0, tol=1e-6)
# thermodynamic data
q5["V75_m3_by_thermo_plug_flow"] = {k: v["plug_flow"]["V75_m3"] for k, v in set2["variants"].items()}
# heat of reaction +-1 %: shift toluene's heat of formation
class _Shift(m.ThermoSVNA):
    def __init__(self, d):
        self.HF = dict(m.ThermoSVNA.HF)
        self.HF["toluene"] += d
        self.name = "SVNA with toluene Hf shifted by %+.0f J/mol" % d
dh900 = -m.dh_rxn(m.THERMO["svna"], 900.0)
q5["heat_of_reaction_plus_minus_1pct_V75_m3"] = {}
for sgn in (-1.0, 1.0):
    en = m.Energy(_Shift(sgn * 0.01 * dh900))
    q5["heat_of_reaction_plus_minus_1pct_V75_m3"]["%+.0f%%" % sgn] = m.volume_for_conversion(en, HOT, T_HOT, QUENCH, T_Q, P_IN, DP, 0.75, steps=STEPS, lo=50.0, hi=600.0)
say("   base: %.2f m3" % V_REF)
say("   E/R 25,616 K instead of 25,402 K (E +%.2f %%): %.2f m3 (x %.3f); at 198.85 m3 the conversion falls to %.2f %%; a heater outlet %.2f K higher would compensate" % (q5["E_over_R_25616K"]["E_increase_pct"], v_e, v_e / V_REF, 100 * x_e, q5["equivalent_temperature_shift_of_E_change_K"]))
say("   A x 2: %.2f m3 (x %.4f), X at 198.85 m3 = %.2f %%;  A x 0.5: %.2f m3 (x %.4f), X at 198.85 m3 = %.2f %%" % (v_a2, v_a2 / V_REF, 100 * x_a2, v_a05, v_a05 / V_REF, 100 * x_a05))
say("   heater outlet -10 / -5 / +5 / +10 K: " + " / ".join("%.1f" % vt[k] for k in ("-10.0", "-5.0", "5.0", "10.0")) + " m3")
say("   heat of reaction -1 %% / +1 %%: %.2f / %.2f m3" % (q5["heat_of_reaction_plus_minus_1pct_V75_m3"]["-1%"], q5["heat_of_reaction_plus_minus_1pct_V75_m3"]["+1%"]))
say("   thermodynamic data sets (plug flow): " + "; ".join("%s %.1f" % (k, v) for k, v in q5["V75_m3_by_thermo_plug_flow"].items()))
OUT["Q5"] = q5

# =============================================================================================== extra checks
say("=" * 110)
say("EXTRA CHECKS")
extra = {}


# (a) limiting case with a closed form: isothermal, isobaric, the same rate law
class _Flat:
    """Every species has the same enthalpy function, so the heat of reaction is zero and the reactor is isothermal."""
    name = "flat (isothermal test)"

    def cp(self, sp, T):
        return 30.0

    def h(self, sp, T):
        return 30.0 * (T - m.T_REF)


en_flat = m.Energy(_Flat())
t_iso, p_iso, v_iso = 900.0, 3000.0, 150.0
r_iso = m.run_reactor(en_flat, HOT, t_iso, None, None, v_iso, p_iso, 0.0, steps=STEPS)
f_tot = sum(HOT.values())
theta = HOT["hydrogen"] / HOT["toluene"]
kk = m.A1 * math.exp(-m.E1 / (m.R_GAS * t_iso)) * p_iso**1.5 * math.sqrt(HOT["toluene"]) / f_tot**1.5  # dX/dV = kk (1-X) sqrt(theta-X)
cc = math.sqrt(theta - 1.0)
u0 = math.sqrt(theta)
big = lambda u: math.log((u + cc) / (u - cc)) / cc
x_exact = m.solve_for(lambda x: big(math.sqrt(theta - x)) - big(u0), kk * v_iso, 0.0, 1.0 - 1e-12, tol=1e-14)
extra["isothermal_closed_form"] = {"T_K": t_iso, "P_kPa": p_iso, "V_m3": v_iso, "X_model": r_iso["X"], "X_closed_form": x_exact, "difference": r_iso["X"] - x_exact, "T_out_minus_T_in_K": r_iso["T_out_K"] - t_iso,
                                   "closed_form": "K V = F(u) - F(u0), F(u) = ln((u+c)/(u-c))/c, u = sqrt(theta - X), c = sqrt(theta - 1), theta = F_H2,0/F_T,0, K = A exp(-E/RT) P^1.5 sqrt(F_T,0)/F_total^1.5"}
say("   (a) isothermal, isobaric limiting case (900 K, 3000 kPa, 150 m3, oracle hot feed): model X = %.12f, closed form X = %.12f, difference %.1e" % (r_iso["X"], x_exact, r_iso["X"] - x_exact))

# (b) balances at the oracle point
r = m.run_reactor(BASE, HOT, T_HOT, QUENCH, T_Q, V_OR, P_IN, DP, steps=STEPS)
h_in = BASE.h_flow(HOT, T_HOT, P_HOT) + BASE.h_flow(QUENCH, T_Q, P_Q)
h_out = BASE.h_flow(r["flows_out_kmol_s"], r["T_out_K"], P_IN - DP)
fo = r["flows_out_kmol_s"]
atoms = lambda fl: (7 * fl["toluene"] + 6 * fl["benzene"] + fl["methane"], 8 * fl["toluene"] + 6 * fl["benzene"] + 4 * fl["methane"] + 2 * fl["hydrogen"])
tot_in = {sp: HOT[sp] + QUENCH[sp] for sp in m.SPECIES}
extra["balances_at_oracle"] = {"enthalpy_in_kW": h_in, "enthalpy_out_kW": h_out, "relative_enthalpy_residual": (h_out - h_in) / abs(h_in),
                               "carbon_residual_rel": (atoms(fo)[0] - atoms(tot_in)[0]) / atoms(tot_in)[0], "hydrogen_atom_residual_rel": (atoms(fo)[1] - atoms(tot_in)[1]) / atoms(tot_in)[1]}
fl2, t2, n2 = m.pfr_section_ode45(m.THERMO["svna"], tot_in, r["T_mixed_inlet_K"], 0.0, V_OR, m.linear_p(P_IN, DP, V_OR))
extra["oracle_two_formulations"] = {"rk4_enthalpy_balance": {"X_pct": 100 * r["X"], "Tout_C": c(r["T_out_K"])}, "dormand_prince_two_odes": {"X_pct": 100 * (1 - fl2["toluene"] / TOL_FED), "Tout_C": c(t2), "accepted_steps": n2},
                                    "ode45_enthalpy_residual_rel": (BASE.h_flow(fl2, t2, P_IN) - h_in) / abs(h_in)}
say("   (b) oracle point: enthalpy residual %.1e (relative), carbon %.1e, hydrogen atoms %.1e; two formulations: X %.8f / %.8f %%, Tout %.6f / %.6f C" % (
    extra["balances_at_oracle"]["relative_enthalpy_residual"], extra["balances_at_oracle"]["carbon_residual_rel"], extra["balances_at_oracle"]["hydrogen_atom_residual_rel"],
    100 * r["X"], 100 * (1 - fl2["toluene"] / TOL_FED), c(r["T_out_K"]), c(t2)))

# (c) size of the 20-segment discretisation at the oracle, and how many segments would remove it
x_pf = 100 * r["X"]
scan = []
for n in (10, 20, 40, 80, 160, 320, 640):
    s = m.run_reactor(BASE, HOT, T_HOT, QUENCH, T_Q, V_OR, P_IN, DP, method="segments", n_seg=n)
    scan.append({"segments": n, "X_pct": 100 * s["X"], "X_minus_plug_flow_points": 100 * s["X"] - x_pf, "Tout_C": c(s["T_out_K"])})
extra["segments_at_oracle"] = {"plug_flow_X_pct": x_pf, "scan": scan,
                               "V75_plug_flow_over_V75_20_segments": q1["V75_m3"]["plug_flow_svna"] / q1["V75_m3"]["seg20_svna"],
                               "hysys_oracle_volume_times_that_ratio_m3": V_OR * q1["V75_m3"]["plug_flow_svna"] / q1["V75_m3"]["seg20_svna"]}
say("   (c) oracle, implicit segments against plug flow (%.3f %%): " % x_pf + "; ".join("N=%d %+.3f" % (x["segments"], x["X_minus_plug_flow_points"]) for x in scan) + " points")
say("       so the plug-flow limit of HYSYS's own model would need about %.1f m3 for 75 %% (198.85 x %.4f)" % (extra["segments_at_oracle"]["hysys_oracle_volume_times_that_ratio_m3"], extra["segments_at_oracle"]["V75_plug_flow_over_V75_20_segments"]))

# (d) indicative: the closed-loop temperature response of probe 11 (E.warm, sensitivity 1), emulated by letting the toluene in the hot feed
#     follow the recycle: toluene converted per pass stays at the oracle's 108.18 kgmole/h, every other flow unchanged
xi_ss = HYSYS_X2 / 100.0 * TOL_FED
cl = {}
for tc, hx in ((595.0, 66.40780033326629), (605.0, 82.68544677171961)):
    for meth, kw in (("plug_flow", {"steps": STEPS}), ("seg20", {"method": "segments", "n_seg": 20})):
        def gap(xg):
            hot = dict(HOT)
            hot["toluene"] = xi_ss / xg - QUENCH["toluene"]
            return xg - m.run_reactor(BASE, hot, tc + K, QUENCH, T_Q, V_OR, P_IN, DP, **kw)["X"]
        xs_ = m.solve_for(gap, 0.0, 0.3, 0.999, tol=1e-9)
        cl["%s_%.0fC" % (meth, tc)] = {"X_pct": 100 * xs_, "hysys_closed_loop_X_pct": hx, "dX_points": 100 * xs_ - hx, "toluene_in_hot_feed_kgmole_h": (xi_ss / xs_ - QUENCH["toluene"]) * 3600}
extra["closed_loop_temperature_response_indicative"] = cl
say("   (d) indicative closed-loop emulation (toluene recycle follows the conversion): 595 C: plug flow %.2f %%, 20 segments %.2f %% (HYSYS 66.41 %%); 605 C: %.2f %%, %.2f %% (HYSYS 82.69 %%)" % (
    cl["plug_flow_595C"]["X_pct"], cl["seg20_595C"]["X_pct"], cl["plug_flow_605C"]["X_pct"], cl["seg20_605C"]["X_pct"]))

# (e) the Peng-Robinson routine against the NIST reference equation for methane (page read 2026-11-25: 318.15 K, H(0 bar) 15.336, H(25 bar) 14.984 kJ/mol, density 0.97719 mol/l)
z_m, h_m = PR0.z_and_hres({"methane": 1.0, "toluene": 0.0, "hydrogen": 0.0, "benzene": 0.0}, 318.15, 2500.0)
extra["pr_check_methane_318K_25bar"] = {"Z_pr": z_m, "Z_nist": 2.5e6 / (977.19 * m.R_GAS * 318.15), "Hres_pr_J_mol": h_m, "Hres_nist_J_mol": (14.984 - 15.336) * 1000.0}
say("   (e) own PR routine, pure methane at 318.15 K and 25 bar: Z %.4f (NIST %.4f), H - Hig %.0f J/mol (NIST %.0f)" % (z_m, extra["pr_check_methane_318K_25bar"]["Z_nist"], h_m, extra["pr_check_methane_318K_25bar"]["Hres_nist_J_mol"]))

# (f) a second published thermal rate law as a scenario (constants from COMSOL's documentation, citing Shull & Hixson 1966)
mixed = {sp: HOT[sp] + QUENCH[sp] for sp in m.SPECIES}
alt = {"source": "COMSOL documentation, 'Hydrodealkylation in a Membrane Reactor' (doc.comsol.com/6.4/doc/com.comsol.help.chem/thermodynamics_introduction.04.02.html), citing Shull & Hixson (1966): 5.67e9 1/s, 228.2 kJ/mol, first order in toluene and half order in hydrogen concentration",
       "rate_ratio_luyben_over_alt": {}}
for tk in (861.63, 900.0, 927.04):
    alt["rate_ratio_luyben_over_alt"]["%.2f K" % tk] = m.rate(tk, 2500.0, mixed) / m.rate_thermal_alt(tk, 2500.0, mixed)
ra = m.run_reactor(BASE, HOT, T_HOT, QUENCH, T_Q, V_OR, P_IN, DP, a=m.rate_thermal_alt, steps=STEPS)
alt["X_pct_at_198.85_m3"] = 100 * ra["X"]
alt["V75_m3_quench_at_inlet"] = m.volume_for_conversion(BASE, HOT, T_HOT, QUENCH, T_Q, P_IN, DP, 0.75, a=m.rate_thermal_alt, steps=STEPS, lo=50.0, hi=5000.0)
alt["V75_m3_no_quench_in_zone"] = m.volume_for_conversion(BASE, HOT, T_HOT, QUENCH, T_Q, P_IN, DP, 0.75, quench_at=1.0, a=m.rate_thermal_alt, steps=STEPS, lo=50.0, hi=5000.0)
alt["X_pct_at_59.0_m3"] = 100 * m.run_reactor(BASE, HOT, T_HOT, QUENCH, T_Q, TURTON_VESSEL, P_IN, DP, a=m.rate_thermal_alt, steps=STEPS)["X"]
extra["alternative_thermal_rate_law"] = alt
say("   (f) second published thermal rate law (COMSOL documentation / Shull & Hixson 1966): Luyben's rate is %.2f / %.2f / %.2f times it at 861.6 / 900 / 927 K; with it, X at 198.85 m3 = %.2f %%, V75 = %.1f m3 (quench at the inlet), %.1f m3 (no quench in the zone); X at 59.0 m3 = %.2f %%" % (
    alt["rate_ratio_luyben_over_alt"]["861.63 K"], alt["rate_ratio_luyben_over_alt"]["900.00 K"], alt["rate_ratio_luyben_over_alt"]["927.04 K"], alt["X_pct_at_198.85_m3"], alt["V75_m3_quench_at_inlet"], alt["V75_m3_no_quench_in_zone"], alt["X_pct_at_59.0_m3"]))

# (g) Turton's Table 1.7 lists 660 C for R-101: where would the temperature just before the quench reach it?
def _excess_660(f):
    v = m.volume_for_conversion(BASE, HOT, T_HOT, QUENCH, T_Q, P_IN, DP, 0.75, quench_at=f, steps=200, lo=20.0, hi=600.0)
    return m.run_reactor(BASE, HOT, T_HOT, QUENCH, T_Q, v, P_IN, DP, quench_at=f, steps=200)["T_before_quench_K"] - (660.0 + K)
extra["quench_position_at_which_T_before_quench_is_660C"] = m.solve_for(_excess_660, 0.0, 0.5, 0.999, tol=1e-7)
say("   (g) at 75 %% conversion the temperature just before the quench reaches Turton's listed 660 C when the quench sits at %.1f %% of the volume" % (100 * extra["quench_position_at_which_T_before_quench_is_660C"]))

# (h) DIAGNOSTIC ONLY, outside the model: HYSYS's own heat of reaction at 25 C, -41,952 kJ/kgmole (HeatOfReactionValue, read by probe 10;
#     docs/optimization/HYSYS_COM_OPTIMIZATION_FACTS.md line 201), imposed on the published heat-capacity sets by shifting toluene's heat of formation.
#     It shows how much of the remaining residual is a 0.3-0.5 % difference in the heat of reaction. The model and Q1-Q5 do not use it.
HYSYS_DH25 = -41952.0
diag = {"hysys_heat_of_reaction_25C_J_per_mol": HYSYS_DH25, "note": "diagnostic outside the model; uses one HYSYS-reported enthalpy datum", "variants": {}}
for key, cls, kw in (("svna", m.ThermoSVNA, {}), ("nist_chase_ch4", m.ThermoNIST, {"methane": "chase"}), ("nist", m.ThermoNIST, {"methane": "gurvich"}), ("yaws", m.ThermoYaws, {})):
    th = cls(**kw)
    th.HF = dict(th.HF)
    shift = m.dh_rxn(th, 298.15) - HYSYS_DH25
    th.HF["toluene"] += shift
    for label, eos in (("ideal gas", None), ("PR departure", PR0)):
        en = m.Energy(th, eos)
        dx = []
        for f in SWEEP:
            s = m.run_reactor(en, FEED1, T1, None, None, f * V1, P1, DP1, method="segments", n_seg=20)
            dx.append(100 * s["X"] - HYSYS_X1[f])
        s2 = m.run_reactor(en, HOT, T_HOT, QUENCH, T_Q, V_OR, P_IN, DP, method="segments", n_seg=20, p_hot=P_HOT, p_quench=P_Q)
        diag["variants"]["%s | %s" % (key, label)] = {"toluene_Hf_shift_J_per_mol": shift, "heat_of_reaction_change_pct": 100 * shift / (-HYSYS_DH25), "set1_seg20_dX_points": dx,
                                                       "set2_seg20_dX_points": 100 * s2["X"] - HYSYS_X2, "set2_seg20_dT_K": c(s2["T_out_K"]) - HYSYS_T2}
extra["diagnostic_with_hysys_heat_of_reaction"] = diag
dv = diag["variants"]
say("   (h) diagnostic outside the model: with HYSYS's own heat of reaction at 25 C (-41,952 kJ/kgmole; SVNA has -41,760) and 20 segments: SVNA ideal gas: set 1 dX %+.3f..%+.3f, oracle %+.3f points / %+.3f K;" % (
    min(dv["svna | ideal gas"]["set1_seg20_dX_points"]), max(dv["svna | ideal gas"]["set1_seg20_dX_points"]), dv["svna | ideal gas"]["set2_seg20_dX_points"], dv["svna | ideal gas"]["set2_seg20_dT_K"]))
say("       NIST with JANAF methane, ideal gas: set 1 %+.3f..%+.3f, oracle %+.3f points / %+.3f K; the same two with the PR departure: oracle %+.3f and %+.3f points" % (
    min(dv["nist_chase_ch4 | ideal gas"]["set1_seg20_dX_points"]), max(dv["nist_chase_ch4 | ideal gas"]["set1_seg20_dX_points"]), dv["nist_chase_ch4 | ideal gas"]["set2_seg20_dX_points"], dv["nist_chase_ch4 | ideal gas"]["set2_seg20_dT_K"],
    dv["svna | PR departure"]["set2_seg20_dX_points"], dv["nist_chase_ch4 | PR departure"]["set2_seg20_dX_points"]))
OUT["extra_checks"] = extra

OUT["sources_opened_2026-11-25"] = {
    "NIST WebBook gas-phase thermochemistry": ["https://webbook.nist.gov/cgi/cbook.cgi?ID=C108883&Units=SI&Mask=1", "https://webbook.nist.gov/cgi/cbook.cgi?ID=C71432&Units=SI&Mask=1",
                                               "https://webbook.nist.gov/cgi/cbook.cgi?ID=C74828&Units=SI&Mask=1", "https://webbook.nist.gov/cgi/cbook.cgi?ID=C1333740&Units=SI&Mask=1"],
    "NIST WebBook fluid pages (Tc, Pc, acentric factor; methane isotherm at 318.15 K)": "https://webbook.nist.gov/cgi/fluid.cgi (IDs C108883, C71432, C74828, C1333740)",
    "Yaws tables in an Elsevier appendix": "https://mathscinotes.com/wp-content/uploads/2016/01/Appendix_C.pdf (Tables C-4 and C-11)",
    "Turton et al., 4th ed., sample chapter (Tables 1.5 and 1.7, Examples 1.3 and 1.7)": "https://ptgmedia.pearsoncmg.com/images/9780132618120/samplepages/0132618125.pdf",
    "second thermal rate law": "https://doc.comsol.com/6.4/doc/com.comsol.help.chem/thermodynamics_introduction.04.02.html",
    "not opened": "the printed Smith, Van Ness & Abbott Tables C.1 and C.4 (only search-result snippets of a Scribd copy were seen: methane row '1500 4.217 1.702 9.081 -2.164', benzene row with 10.259, 39.064, -13.301; toluene 50,170 J/mol)",
}
OUT["answers"] = {
    "validation": {"set1_max_abs_dX_points_plug_flow": set1["max_abs_dX_points"], "set1_max_abs_dT_K_plug_flow": set1["max_abs_dT_K"], "set1_max_abs_dX_points_20_segments": set1["seg20_max_abs_dX_points"],
                   "set1_max_abs_dT_K_20_segments": set1["seg20_max_abs_dT_K"], "set2_dX_points_plug_flow": set2["variants"]["svna | ideal gas"]["plug_flow"]["dX_points"],
                   "set2_dT_K_plug_flow": set2["variants"]["svna | ideal gas"]["plug_flow"]["dT_K"], "set2_dX_points_20_segments": set2["variants"]["svna | ideal gas"]["seg20"]["dX_points"],
                   "set2_dT_K_20_segments": set2["variants"]["svna | ideal gas"]["seg20"]["dT_K"]},
    "Q1": {"T_mixed_inlet_C": c(t0), "V75_m3_plug_flow": q1["V75_m3"]["plug_flow_svna"], "V75_m3_20_segments": q1["V75_m3"]["seg20_svna"], "V75_m3_hysys": V_OR},
    "Q2": {"V75_m3_by_quench_position": {str(x["quench_at"]): x["V75_m3"] for x in q2["cases"]}, "T_peak_C": {str(x["quench_at"]): x["T_peak_C"] for x in q2["cases"]},
           "T_out_C": {str(x["quench_at"]): x["T_out_C"] for x in q2["cases"]}, "max_factor_from_quench_position": q2["gap"]["max_factor"],
           "factor_left_vs_vessel": q2["gap"]["factor_left_after_best_quench_vessel"], "factor_left_vs_bed": q2["gap"]["factor_left_after_best_quench_bed"]},
    "Q3": {"X_pct_at_59.0_m3": q3["conversion_at_turton_volumes"][0]["X_pct"], "X_pct_at_41.5_m3": q3["conversion_at_turton_volumes"][3]["X_pct"],
           "A_multiplier": {"%.1f m3, quench at %.1f" % (x["V_m3"], x["quench_at"]): x["multiplier"] for x in q3["A_multiplier_for_75pct"]}},
    "Q4": {"interior_optimum": False, "V75_m3_at_560C_15bar": v75map[0][0], "V75_m3_at_700C_35bar": v75map[-1][-1]},
    "Q5": {"V75_ratio_E_plus_0.84pct": q5["E_over_R_25616K"]["ratio"], "V75_ratio_A_times_2": q5["A_times_2"]["ratio"], "V75_ratio_A_times_0.5": q5["A_times_0.5"]["ratio"]},
}
OUT["meta"]["run_seconds"] = round(time.time() - T_START, 1)
with open(os.path.join(HERE, "results.json"), "w", encoding="utf-8") as fh:
    json.dump(OUT, fh, indent=1)
say("=" * 110)
say("written: %s (%.0f s)" % (os.path.join(HERE, "results.json"), time.time() - T_START))
