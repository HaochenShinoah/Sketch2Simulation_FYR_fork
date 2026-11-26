"""Run 1: validation against the oracle, the ratio of B10, segments (B12), quench position (B9 b)."""
import json, math
from rt_model import *

d = json.load(open(r"C:\work\Sketch2Simulation_FYR_fork\tools\hysys_probes\results\probe11_cs4_oracle.json"))
s = d["snapshot"]["streams"]
hf, qg = s["Heated Feed"]["flows_kgmole_h"], s["Quench Gas"]["flows_kgmole_h"]
print("== B10: hydrogen-to-aromatics ratio from the oracle JSON")
ar_h = hf["Toluene"] + hf["Benzene"]
ar_q = qg["Toluene"] + qg["Benzene"]
print("  Heated Feed: H2 %.4f, toluene %.4f, benzene %.4f -> H2/(T+B) = %.4f ; H2/T = %.4f" % (
    hf["Hydrogen"], hf["Toluene"], hf["Benzene"], hf["Hydrogen"] / ar_h, hf["Hydrogen"] / hf["Toluene"]))
rc = (hf["Hydrogen"] + qg["Hydrogen"]) / (ar_h + ar_q)
print("  Heated Feed + Quench Gas: H2/(T+B) = %.4f ; slack vs 5 = %.4f ; scaled by 5 = %.5f" % (rc, rc - 5, (rc - 5) / 5))
print("  H2 needed on the combined feed for exactly 5: %.3f kmol/h more" % (5 * (ar_h + ar_q) - hf["Hydrogen"] - qg["Hydrogen"]))
t = d["turton_comparison"]["streams"]
s6, s7 = t["S6"]["flows"], t["S7"]["flows"]
print("  Turton S6: %.4f ; S6+S7: %.4f" % (s6["Hydrogen"][0] / (s6["Toluene"][0] + s6["Benzene"][0]),
      (s6["Hydrogen"][0] + s7["Hydrogen"][0]) / (s6["Toluene"][0] + s6["Benzene"][0] + s7["Toluene"][0] + s7["Benzene"][0])))

print("== validation at the oracle (fixed feed)")
F0, Tm = mix(HEATED, 873.15, QUENCH, T_QUENCH)
tol_in = F0[3]
print("  mixed inlet %.3f C" % (Tm - 273.15))
Fo, To, _ = pfr(F0, Tm, P_IN, V_OR, DP)
print("  plug flow: X = %.4f %%, T_out = %.3f C" % (100 * (1 - Fo[3] / tol_in), To - 273.15))
res = {}
for n in (20, 40, 80, 160, 320):
    Fo, To = segments(F0, Tm, P_IN, V_OR, DP, n)
    res[n] = 100 * (1 - Fo[3] / tol_in)
    print("  %3d segments: X = %.4f %%, T_out = %.3f C" % (n, res[n], To - 273.15))
print("  HYSYS: X = 75.0000 %, T_out = 653.890 C")
print("== B12: shift when NumberOfSegments goes 20 -> 40 -> 80 (fixed reactor feed)")
for n in (40, 80):
    print("  %d: %.3f points -> %.4f if applied to HYSYS's 0.7500" % (n, res[n] - res[20], 0.75 + (res[n] - res[20]) / 100))
# open-loop and closed-loop slopes from the model / the oracle record
def X_of_V(V, n=20):
    Fo, To = segments(F0, Tm, P_IN, V, DP, n)
    return 100 * (1 - Fo[3] / tol_in)
sl_open = (X_of_V(V_OR * 1.01) - X_of_V(V_OR * 0.99)) / (0.02 * V_OR)
vt = d["volume_tuning"]
sl_closed = 100 * (vt[1]["X"] - vt[0]["X"]) / (vt[1]["V"] - vt[0]["V"])
print("  fixed-feed dX/dV (model, 20 seg) = %.4f points/m3 ; closed-loop dX/dV (HYSYS 180 and 220 m3) = %.4f ; record 'tightened' = %.4f" % (
    sl_open, sl_closed, 100 * d["acceptance_tolerance"]["dX_dV_per_m3"]["tightened"]))
for n in (40, 80):
    dv = (res[n] - res[20]) / sl_open
    print("  %d segments ~ %.2f m3 of volume ; closed-loop shift ~ %.3f points -> about %.4f on the closed oracle" % (
        n, dv, dv * sl_closed, 0.75 + dv * sl_closed / 100))

print("== B9(b): quench position, volume for 75 % of all toluene fed (plug flow; pressure linear over the whole vessel)")
FH, FQ = HEATED, QUENCH
tol_all = FH[3] + FQ[3]

def conv_split(V, frac, n=600, seg=None):
    """Heated Feed alone through frac*V, then the quench is mixed in, then (1-frac)*V."""
    if frac <= 0:
        F, T = mix(FH, 873.15, FQ, T_QUENCH)
        if seg:
            Fo, To = segments(F, T, P_IN, V, DP, seg)
        else:
            Fo, To, _ = pfr(F, T, P_IN, V, DP, n=n)
        return 1 - Fo[3] / tol_all, To, To
    V1 = V * frac
    if seg:
        F1, T1 = segments(FH, 873.15, P_IN, V1, DP * frac, seg)
    else:
        F1, T1, _ = pfr(FH, 873.15, P_IN, V1, DP * frac, n=n)
    if frac >= 1:
        F2, T2 = mix(F1, T1, FQ, T_QUENCH)
        return 1 - F2[3] / tol_all, T2, T1
    F2, T2 = mix(F1, T1, FQ, T_QUENCH)
    if seg:
        Fo, To = segments(F2, T2, P_IN - DP * frac, V - V1, DP * (1 - frac), seg)
    else:
        Fo, To, _ = pfr(F2, T2, P_IN - DP * frac, V - V1, DP * (1 - frac), n=n)
    return 1 - Fo[3] / tol_all, To, max(T1, To)

base = None
out = {}
for frac in (0.0, 0.25, 0.5, 0.75, 1.0):
    V75 = bisect(lambda V: conv_split(V, frac)[0], 0.75, 60.0, 320.0, 45)
    X, To, Tpk = conv_split(V75, frac)
    V75s = bisect(lambda V: conv_split(V, frac, seg=20)[0], 0.75, 60.0, 320.0, 45)
    out[frac] = (V75, V75s)
    if base is None:
        base = (V75, V75s)
    print("  quench at %3.0f %%: V75 = %.2f m3 (plug flow), %.2f m3 (20 seg per block); outlet %.2f C; peak %.2f C" % (
        100 * frac, V75, V75s, To - 273.15, Tpk - 273.15))
for frac in (0.25, 0.5, 0.75):
    v, vs = out[frac]
    print("  vs quench at %2.0f %%: inlet-quench volume is +%.1f %% larger (staged volume is %.1f %% smaller); 20-seg basis +%.1f %% / -%.1f %%; on HYSYS's 198.85 basis %.1f m3" % (
        100 * frac, 100 * (base[0] / v - 1), 100 * (1 - v / base[0]), 100 * (base[1] / vs - 1), 100 * (1 - vs / base[1]), V_OR * vs / base[1]))
