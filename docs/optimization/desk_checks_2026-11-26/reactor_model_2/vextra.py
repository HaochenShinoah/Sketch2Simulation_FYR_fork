"""vextra.py - verifier's extra checks: thermodynamic data sets, an own Peng-Robinson enthalpy departure, uniqueness of
the segment solutions, and the pressure-drop split of a two-block representation. Standard library only."""
import json
import math
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import vmodel as m  # noqa: E402

K0 = 273.15
OUT = {}
FIRST = json.load(open(os.path.join(os.path.dirname(HERE), "p-reactor", "results.json"), encoding="utf-8"))


def say(*a):
    print(*a)
    sys.stdout.flush()


PSI = 6.894757293168361
F1 = 5000.0 * 0.45359237
X1 = {"h2": 0.4169, "ch4": 0.4922, "bz": 0.0080, "tol": 0.0829}
FEED1 = {s: F1 * X1[s] for s in m.SP}
T1 = (1150.0 - 32.0) / 1.8 + K0
P1 = 521.0 * PSI
V1 = math.pi / 4.0 * (9.53 * 0.3048) ** 2 * (57.0 * 0.3048)
DP1 = 17.0 * PSI
SWEEP = [0.5, 0.75, 1.0, 1.25, 1.5, 1.75, 2.0]
HX1 = [34.842019088878196, 53.66546335037742, 70.56305469568278, 83.17709209505229, 91.05213575812253, 95.39613713875723, 97.64656399116916]
HT1 = [642.2143742214939, 653.6005317514503, 663.8110752262304, 671.426800432907, 676.1787117837545, 678.7991206175553, 680.1566033781029]
HOT = {"tol": 144.19084781982937, "h2": 735.063641451957, "ch4": 318.5292108902805, "bz": 7.682795976800263}
QUE = {"tol": 0.04499969243781018, "h2": 25.211005700913773, "ch4": 17.04051711113067, "bz": 0.3914525780890304}
THOT, TQ = 600.0 + K0, 44.99698546493357 + K0
VOR, PIN, DP = 198.85227732851965, 2500.0, 100.0
HX2, HT2 = 75.00000164303807, 653.8899972114144
TOLFED = HOT["tol"] + QUE["tol"]

# ------------------------------------------------------------------------------------------------ data sets
# NIST WebBook values AS TRANSCRIBED BY THE FIRST INVESTIGATOR (hda_pfr.py lines 168-177); the Shomate coefficients of
# H2 and CH4 agree with the verifier's memory of the WebBook pages; the benzene and toluene Cp tables could not be
# re-opened by the verifier (no DNS for webbook.nist.gov in this session) - see the report.
H2_LO = (33.066178, -11.363417, 11.432816, -2.772874, -0.158558, -9.980797, 172.707974, 0.0)
CH4_SH = (-0.703029, 108.4773, -42.52157, 5.862788, 0.678565, -76.84376, 158.7163, -74.87310)
TT = (298.15, 400.0, 500.0, 600.0, 700.0, 800.0, 900.0, 1000.0, 1100.0, 1200.0, 1300.0, 1400.0, 1500.0)
CPT = {"ch4": (35.69, 40.63, 46.63, 52.74, 58.60, 64.08, 69.14, 73.75, 77.92, 81.68, 85.07, 88.11, 90.86),
       "bz": (82.44, 113.52, 139.35, 160.09, 176.78, 190.45, 201.82, 211.41, 219.56, 226.52, 232.49, 237.65, 242.11),
       "tol": (103.7, 139.9, 170.8, 196.2, 217.0, 234.3, 248.9, 261.2, 271.8, 280.8, 288.5, 295.2, 301.0)}
HF_NIST = {"tol": 50100.0, "bz": 82900.0, "ch4": -74870.0, "h2": 0.0}


def nist(methane):
    cpf, hf = {}, {}
    cpf["h2"], hf["h2"] = m.shomate(H2_LO, 0.0)
    if methane == "chase":
        cpf["ch4"], hf["ch4"] = m.shomate(CH4_SH, HF_NIST["ch4"])
    else:
        cpf["ch4"], hf["ch4"] = m.table_cp(TT, CPT["ch4"], HF_NIST["ch4"])
    for s in ("bz", "tol"):
        cpf[s], hf[s] = m.table_cp(TT, CPT[s], HF_NIST[s])
    return m.Mixed(cpf, hf, "NIST (%s methane)" % methane)


# Yaws polynomials as transcribed by the first investigator (hda_pfr.py lines 63-68): Cp = A + B T + C T^2 + D T^3 + E T^4, J/mol/K
YAWS = {"h2": (25.399, 2.0178e-02, -3.8549e-05, 3.1880e-08, -8.7585e-12), "ch4": (34.942, -3.9957e-02, 1.9184e-04, -1.5303e-07, 3.9321e-11),
        "bz": (-31.368, 4.7460e-01, -3.1137e-04, 8.5237e-08, -5.0524e-12), "tol": (-24.097, 5.2187e-01, -2.9827e-04, 6.1220e-08, 1.2576e-12)}
HF_YAWS = {"tol": 50000.0, "bz": 82930.0, "ch4": -74850.0, "h2": 0.0}


def yaws():
    cpf, hf = {}, {}
    for s in m.SP:
        c = YAWS[s]
        cpf[s] = (lambda T, c=c: c[0] + c[1] * T + c[2] * T ** 2 + c[3] * T ** 3 + c[4] * T ** 4)
        prim = (lambda T, c=c: c[0] * T + c[1] * T ** 2 / 2 + c[2] * T ** 3 / 3 + c[3] * T ** 4 / 4 + c[4] * T ** 5 / 5)
        hf[s] = (lambda T, prim=prim, s=s: HF_YAWS[s] + prim(T) - prim(m.T0))
    return m.Mixed(cpf, hf, "Yaws")


SETS = {"svna": m.svna(), "nist_gurvich": nist("gurvich"), "nist_chase": nist("chase"), "yaws": yaws()}
FKEY = {"svna": "svna", "nist_gurvich": "nist", "nist_chase": "nist_chase_ch4", "yaws": "yaws"}

say("=" * 100)
say("thermodynamic data sets, ideal gas (data of the three alternative sets as transcribed by the first investigator; own interpolation and own solvers)")
tv = {}
for key, th in SETS.items():
    Fm, Tm = m.mix(th, [(HOT, THOT), (QUE, TQ)])
    q = m.vessel(th, HOT, THOT, QUE, TQ, VOR, PIN, DP, method="Q")
    s = m.vessel(th, HOT, THOT, QUE, TQ, VOR, PIN, DP, method="S", n=20)
    v75 = m.V_for_X(th, HOT, THOT, QUE, TQ, PIN, DP, 0.75, method="Q", lo=50.0, hi=600.0)
    v75s = m.V_for_X(th, HOT, THOT, QUE, TQ, PIN, DP, 0.75, method="S", n=20, lo=50.0, hi=600.0)
    d1 = []
    for i, f in enumerate(SWEEP):
        r = m.vessel(th, FEED1, T1, None, None, f * V1, P1, DP1, method="S", n=20)
        d1.append(100 * r["X"] - HX1[i])
    ff = FIRST["validation_set2"]["variants"]["%s | ideal gas" % FKEY[key]]
    row = {"T_mix_C": Tm - K0, "dHr298": m.dHr(th, 298.15), "dHr873": m.dHr(th, 873.15), "cp900": {sp: th.cp(sp, 900.0) for sp in m.SP},
           "pf_dX": 100 * q["X"] - HX2, "pf_dT": q["T_out"] - K0 - HT2, "s20_dX": 100 * s["X"] - HX2, "s20_dT": s["T_out"] - K0 - HT2, "V75_pf": v75, "V75_s20": v75s,
           "set1_s20_dX_min": min(d1), "set1_s20_dX_max": max(d1),
           "first": {"T_mix_C": ff["T_mixed_inlet_C"], "pf_dX": ff["plug_flow"]["dX_points"], "s20_dX": ff["seg20"]["dX_points"], "s20_dT": ff["seg20"]["dT_K"], "V75_pf": ff["plug_flow"]["V75_m3"], "V75_s20": ff["seg20"]["V75_m3"]}}
    tv[key] = row
    say("   %-13s dHr298 %.0f  dHr873 %.0f  Cp900 CH4 %.2f | T_mix %.3f (first %.3f) | pf dX %+.3f (first %+.3f) | 20 seg dX %+.3f dT %+.3f (first %+.3f %+.3f) | V75 %.2f / %.2f (first %.2f / %.2f) | set 1 20 seg dX %+.3f..%+.3f" % (
        key, row["dHr298"], row["dHr873"], row["cp900"]["ch4"], row["T_mix_C"], ff["T_mixed_inlet_C"], row["pf_dX"], ff["plug_flow"]["dX_points"], row["s20_dX"], row["s20_dT"], ff["seg20"]["dX_points"], ff["seg20"]["dT_K"],
        v75, v75s, ff["plug_flow"]["V75_m3"], ff["seg20"]["V75_m3"], min(d1), max(d1)))
OUT["thermo_sets"] = tv
# SVNA against the NIST numbers at 900 K
say("   Cp at 900 K, SVNA minus NIST (%%): " + ", ".join("%s %+.2f" % (sp, 100 * (SETS["svna"].cp(sp, 900.0) / SETS["nist_gurvich"].cp(sp, 900.0) - 1)) for sp in m.SP)
    + "; methane against the Chase fit %+.2f" % (100 * (SETS["svna"].cp("ch4", 900.0) / SETS["nist_chase"].cp("ch4", 900.0) - 1)))
Fm, Tm = m.mix(SETS["svna"], [(HOT, THOT), (QUE, TQ)])
cpshare = {sp: Fm[sp] * SETS["svna"].cp(sp, 900.0) / m.Cpflow(SETS["svna"], Fm, 900.0) for sp in m.SP}
cpshare1 = {sp: FEED1[sp] * SETS["svna"].cp(sp, 900.0) / m.Cpflow(SETS["svna"], FEED1, 900.0) for sp in m.SP}
OUT["cp_share_900K"] = {"oracle_mixed_inlet": cpshare, "set1_feed": cpshare1}
say("   share of the mixture heat capacity at 900 K: oracle inlet %s; set 1 feed %s" % (", ".join("%s %.3f" % kv for kv in cpshare.items()), ", ".join("%s %.3f" % kv for kv in cpshare1.items())))


# ------------------------------------------------------------------------------------------------ Peng-Robinson departure (own)
class PR:
    """Peng-Robinson 1976, one-fluid van der Waals mixing, k_ij = 0 unless given. Cubic solved in closed form (largest real root)."""
    def __init__(self, crit, kij=None):
        self.kij = kij or {}
        self.p = {}
        for s, (tc, pc, w) in crit.items():
            self.p[s] = (0.45724 * (m.R * tc) ** 2 / (pc * 1e3), 0.07780 * m.R * tc / (pc * 1e3), 0.37464 + 1.54226 * w - 0.26992 * w * w, tc)

    def zh(self, F, T, PkPa):
        ft = m.total(F)
        y = {s: F[s] / ft for s in m.SP}
        ai, dai = {}, {}
        for s in m.SP:
            a0, b, kap, tc = self.p[s]
            g = 1.0 + kap * (1.0 - math.sqrt(T / tc))
            ai[s] = a0 * g * g
            dai[s] = -a0 * kap * g / math.sqrt(T * tc)
        a = da = 0.0
        for i in m.SP:
            for j in m.SP:
                if y[i] <= 0.0 or y[j] <= 0.0:
                    continue
                kk = 1.0 - self.kij.get((i, j), self.kij.get((j, i), 0.0))
                rt = math.sqrt(ai[i] * ai[j])
                a += y[i] * y[j] * kk * rt
                da += y[i] * y[j] * kk * (ai[j] * dai[i] + ai[i] * dai[j]) / (2.0 * rt)
        b = sum(y[s] * self.p[s][1] for s in m.SP)
        P = PkPa * 1e3
        A, B = a * P / (m.R * T) ** 2, b * P / (m.R * T)
        # Z^3 + c2 Z^2 + c1 Z + c0 = 0, closed form
        c2, c1, c0 = -(1.0 - B), A - 3.0 * B * B - 2.0 * B, -(A * B - B * B - B ** 3)
        p_ = c1 - c2 * c2 / 3.0
        q_ = 2.0 * c2 ** 3 / 27.0 - c2 * c1 / 3.0 + c0
        disc = q_ * q_ / 4.0 + p_ ** 3 / 27.0
        if disc > 0.0:
            sq = math.sqrt(disc)
            cbrt = lambda x: math.copysign(abs(x) ** (1.0 / 3.0), x)
            z = cbrt(-q_ / 2.0 + sq) + cbrt(-q_ / 2.0 - sq) - c2 / 3.0
        else:
            rr = 2.0 * math.sqrt(-p_ / 3.0)
            ph = math.acos(max(-1.0, min(1.0, 3.0 * q_ / (p_ * rr)))) / 3.0
            z = max(rr * math.cos(ph - 2.0 * math.pi * k / 3.0) for k in range(3)) - c2 / 3.0
        s2 = math.sqrt(2.0)
        hres = m.R * T * (z - 1.0) + (T * da - a) / (2.0 * s2 * b) * math.log((z + (1.0 + s2) * B) / (z + (1.0 - s2) * B))
        return z, hres


CRIT_POLING = {"tol": (591.75, 4108.0, 0.264), "bz": (562.05, 4895.0, 0.210), "ch4": (190.56, 4599.0, 0.011), "h2": (33.19, 1313.0, -0.216)}   # recalled handbook values
CRIT_FIRST = {"tol": (591.75, 4126.3, 0.2657), "bz": (562.02, 4907.277, 0.211), "ch4": (190.564, 4599.2, 0.01142), "h2": (33.145, 1296.4, -0.219)}  # the first investigator's (NIST fluid pages)


def Hreal(th, eos, F, T, P):
    return m.Hflow(th, F, T) + m.total(F) * eos.zh(F, T, P)[1]


def Treal(th, eos, F, H, P, Tg):
    T = Tg
    for _ in range(80):
        dT = (Hreal(th, eos, F, T, P) - H) / m.Cpflow(th, F, T)
        T -= dT
        if abs(dT) < 1e-10:
            return T
    raise RuntimeError("Treal")


def run_real(th, eos, hot, Thot, Phot, que, Tq, Pq, V, Pin, dP, scheme="pf", n=20):
    """Quench at the inlet. scheme 'pf': Bulirsch-Stoer on d(xi)/dV with the algebraic real-gas enthalpy balance; 'seg': n implicit segments."""
    if que is None:
        F0, H0 = dict(hot), Hreal(th, eos, hot, Thot, Phot)
    else:
        F0 = {s: hot[s] + que[s] for s in m.SP}
        H0 = Hreal(th, eos, hot, Thot, Phot) + Hreal(th, eos, que, Tq, Pq)
    Tin = Treal(th, eos, F0, H0, Pin, Thot)
    Pf = lambda v: Pin - dP * v / V
    guess = [Tin]

    def Tat(xi, v):
        guess[0] = Treal(th, eos, m.react(F0, xi), H0, Pf(v), guess[0])
        return guess[0]

    if scheme == "pf":
        y, _, _ = m.bulirsch_stoer(lambda v, y: [m.rate(m.react(F0, y[0]), Tat(y[0], v), Pf(v))], 0.0, [0.0], V, rtol=1e-10, atol=1e-12)
        xi = y[0]
    else:
        xi = 0.0
        dV = V / n
        for j in range(n):
            vb = (j + 1) * dV
            xin = xi
            xi = m.brent(lambda x: x - xin - dV * m.rate(m.react(F0, x), Tat(x, vb), Pf(vb)), xin, F0["tol"])
    Tout = Treal(th, eos, m.react(F0, xi), H0, Pin - dP, guess[0])
    return {"X": xi / F0["tol"], "T_out": Tout, "T_in": Tin, "F0": F0, "H0": H0}


say("=" * 100)
say("Peng-Robinson departure, own implementation (k_ij = 0), SVNA ideal-gas part")
thS = SETS["svna"]
pr = {}
for name, crit in (("handbook constants (recalled)", CRIT_POLING), ("first investigator's NIST constants", CRIT_FIRST)):
    eos = PR(crit)
    r = run_real(thS, eos, HOT, THOT, 2500.0, QUE, TQ, 2550.0, VOR, PIN, DP, "pf")
    s = run_real(thS, eos, HOT, THOT, 2500.0, QUE, TQ, 2550.0, VOR, PIN, DP, "seg")
    v75 = m.brent(lambda v: run_real(thS, eos, HOT, THOT, 2500.0, QUE, TQ, 2550.0, v, PIN, DP, "pf")["X"] - 0.75, 150.0, 260.0, tol=1e-8)
    Fmix = r["F0"]
    z_in, h_in = eos.zh(Fmix, 861.63, 2500.0)
    z_out, h_out = eos.zh(m.react(Fmix, 0.75 * TOLFED), 927.04, 2400.0)
    z_q, h_q = eos.zh(QUE, TQ, 2550.0)
    z_m, h_m = eos.zh({"ch4": 1.0, "tol": 0.0, "h2": 0.0, "bz": 0.0}, 318.15, 2500.0)
    less = 100.0 * (h_out - h_in) * m.total(Fmix) / (0.75 * TOLFED * (-m.dHr(thS, 900.0)))
    d1 = []
    for i, f in enumerate(SWEEP):
        rr = run_real(thS, eos, FEED1, T1, P1, None, None, None, f * V1, P1, DP1, "seg")
        d1.append(100 * rr["X"] - HX1[i])
    pr[name] = {"T_mix_C": r["T_in"] - K0, "pf_X": 100 * r["X"], "pf_T": r["T_out"] - K0, "s20_X": 100 * s["X"], "s20_T": s["T_out"] - K0, "V75_pf": v75,
                "Z_in": z_in, "Hres_in": h_in, "Z_out": z_out, "Hres_out": h_out, "Z_quench": z_q, "Hres_quench": h_q, "heat_release_reduction_pct": less,
                "methane_318K_25bar": {"Z": z_m, "Hres": h_m}, "set1_s20_dX": d1}
    say("   %s: T_mix %.3f C; plug flow X %.3f %% T %.3f C; 20 seg X %.3f %% (%+.3f vs HYSYS) T %.3f (%+.3f); V75 %.2f m3" % (name, r["T_in"] - K0, 100 * r["X"], r["T_out"] - K0, 100 * s["X"], 100 * s["X"] - HX2, s["T_out"] - K0, s["T_out"] - K0 - HT2, v75))
    say("      inlet Z %.4f Hres %.1f; outlet Z %.4f Hres %.1f; quench Z %.4f Hres %.1f J/mol; heat release reduced by %.2f %%; pure CH4 318.15 K 25 bar: Z %.4f, Hres %.0f J/mol; set 1 20 seg dX %+.3f..%+.3f" % (
        z_in, h_in, z_out, h_out, z_q, h_q, less, z_m, h_m, min(d1), max(d1)))
ig = m.vessel(thS, HOT, THOT, QUE, TQ, VOR, PIN, DP, method="Q")
for name in pr:
    pr[name]["effect_on_X_points"] = pr[name]["pf_X"] - 100 * ig["X"]
    pr[name]["effect_on_T_K"] = pr[name]["pf_T"] - (ig["T_out"] - K0)
    say("   %s: PR minus ideal gas at the oracle (plug flow): %+.3f points, %+.3f K; T_mix %+.3f K" % (name, pr[name]["effect_on_X_points"], pr[name]["effect_on_T_K"], pr[name]["T_mix_C"] - (m.mix(thS, [(HOT, THOT), (QUE, TQ)])[1] - K0)))
ffp = FIRST["validation_set2"]["variants"]["svna | PR departure"]
say("   first investigator: T_mix %.3f; plug flow X %.3f, T %.3f; 20 seg X %.3f; V75 %.2f" % (ffp["T_mixed_inlet_C"], ffp["plug_flow"]["X_pct"], ffp["plug_flow"]["Tout_C"], ffp["seg20"]["X_pct"], ffp["plug_flow"]["V75_m3"]))
eosk = PR(CRIT_FIRST, {("h2", "ch4"): 0.2, ("h2", "bz"): 0.3, ("h2", "tol"): 0.3})
rk = run_real(thS, eosk, HOT, THOT, 2500.0, QUE, TQ, 2550.0, VOR, PIN, DP, "pf")
pr["kij_0.2_0.3"] = {"pf_X": 100 * rk["X"], "pf_T": rk["T_out"] - K0}
say("   k_ij(H2-CH4) 0.2, k_ij(H2-aromatics) 0.3: plug flow X %.3f %%, T %.3f C (first: %.3f, %.3f)" % (100 * rk["X"], rk["T_out"] - K0, FIRST["validation_set2"]["pr_kij_sensitivity_svna"]["X_pct"], FIRST["validation_set2"]["pr_kij_sensitivity_svna"]["Tout_C"]))
OUT["peng_robinson"] = pr

# ------------------------------------------------------------------------------------------------ uniqueness of the segment roots
say("=" * 100)
worst = None
for (F0, Tin, V, Pin_, dP_, lab) in ((FEED1, T1, 2.0 * V1, P1, DP1, "set 1, 2.0 x V"), (m.mix(thS, [(HOT, THOT), (QUE, TQ)])[0], m.mix(thS, [(HOT, THOT), (QUE, TQ)])[1], VOR, PIN, DP, "oracle"),
                                 (m.mix(thS, [(HOT, 640.0 + K0), (QUE, TQ)])[0], m.mix(thS, [(HOT, 640.0 + K0), (QUE, TQ)])[1], VOR, 3500.0, DP, "oracle feed at 640 C, 35 bar")):
    H0 = m.Hflow(thS, F0, Tin)
    for n in (10, 20):
        dV = V / n
        xi = 0.0
        nroots_max = 1
        for j in range(n):
            P = Pin_ - dP_ * (j + 1) / n
            xin = xi
            g = lambda x: x - xin - dV * m.rate(m.react(F0, x), m.T_of_H(thS, m.react(F0, x), H0, Tin), P)
            grid = [xin + (F0["tol"] - xin) * k / 400.0 for k in range(401)]
            vals = [g(x) for x in grid]
            nroots = sum(1 for a, b in zip(vals[:-1], vals[1:]) if a < 0.0 <= b or a >= 0.0 > b)
            nroots_max = max(nroots_max, nroots)
            xi = m.brent(g, xin, F0["tol"])
        say("   sign changes of the segment balance on a 400-point grid, %s, N=%d: at most %d per segment" % (lab, n, nroots_max))
        OUT.setdefault("segment_root_count", {})["%s N=%d" % (lab, n)] = nroots_max

# ------------------------------------------------------------------------------------------------ dP split of a two-block copy
say("=" * 100)
say("two-block representation at the fixed 198.85 m3: how much does the split of the 100 kPa between the two blocks matter? (20 segments per block)")


def two_block(fq, dp1, dp2, n=20):
    Va = fq * VOR
    F1_, T1_ = m.section_S(thS, HOT, THOT, 0.0, Va, lambda v: PIN - dp1 * v / Va, n)
    F2_, T2_ = m.mix(thS, [(F1_, T1_), (QUE, TQ)])
    Fo, To = m.section_S(thS, F2_, T2_, 0.0, VOR - Va, lambda v: PIN - dp1 - dp2 * v / (VOR - Va), n)
    return 100 * (1 - Fo["tol"] / TOLFED), To - K0


tb = {}
for fq in (0.25, 0.5, 0.75):
    a = two_block(fq, 100.0 * fq, 100.0 * (1 - fq))
    b = two_block(fq, 0.0, 100.0)
    c = two_block(fq, 100.0, 0.0)
    d = two_block(fq, 50.0, 50.0)
    tb[str(fq)] = {"proportional": a, "all_in_block2": b, "all_in_block1": c, "half_half": d}
    say("   quench at %.2f: dP proportional to volume X %.2f %%; all in block 2: %.2f; all in block 1: %.2f; 50/50: %.2f" % (fq, a[0], b[0], c[0], d[0]))
OUT["two_block_dP_split"] = tb

json.dump(OUT, open(os.path.join(HERE, "verify_extra.json"), "w", encoding="utf-8"), indent=1)
say("written verify_extra.json")
